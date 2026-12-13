"""Tests for seir_ward.montecarlo and seir_ward.experiments.common."""

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from seir_ward.data import COLUMNS, node_roles
from seir_ward.experiments.common import (
    ExperimentConfig,
    calibrated_params,
    figures_dir,
    load_network,
    results_dir,
)
from seir_ward.montecarlo import (
    LARGE_OUTBREAK_FRACTION,
    bootstrap_mean,
    calibrate_beta_window,
    contact_rate_per_day,
    describe,
    run_monte_carlo,
    stack_compartment,
    summarise,
    wilson_interval,
)
from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import NO_INFECTOR, NetworkSEIRParams, NetworkSEIRResult
from tests.conftest import MINI_CONTACTS

PARAMS = NetworkSEIRParams(0.5, latent_mean_days=0.05, infectious_mean_days=0.5)


@pytest.fixture
def network(contacts: pd.DataFrame) -> TemporalNetwork:
    return TemporalNetwork.from_contacts(contacts)


def fake_result(n: int, infected: list[tuple[int, int]], i_counts: list[int]) -> NetworkSEIRResult:
    """A result with given (infector, infectee) events and I counts on an hourly grid."""
    times = np.arange(len(i_counts)) / 24
    zeros = np.zeros(len(i_counts), dtype=np.int64)
    events = pd.DataFrame(
        {
            "time": np.arange(len(infected), dtype=float),
            "infector": [a for a, _ in infected],
            "infectee": [b for _, b in infected],
        }
    )
    return NetworkSEIRResult(
        times=times,
        s=zeros,
        e=zeros,
        i=np.array(i_counts, dtype=np.int64),
        r=zeros,
        events=events,
        node_ids=np.arange(n, dtype=np.int64),
        exposed_at=np.zeros(n),
        infectious_at=np.zeros(n),
        removed_at=np.zeros(n),
        truncated=False,
    )


def test_same_seed_gives_the_same_batch(network: TemporalNetwork) -> None:
    first = summarise(run_monte_carlo(network, PARAMS, 12, seed=5, max_days=20))
    second = summarise(run_monte_carlo(network, PARAMS, 12, seed=5, max_days=20))

    pd.testing.assert_frame_equal(first, second)
    assert (
        summarise(run_monte_carlo(network, PARAMS, 12, seed=6, max_days=20)).ne(first).any().any()
    )


def test_serial_and_parallel_runs_agree(network: TemporalNetwork) -> None:
    serial = run_monte_carlo(network, PARAMS, 6, seed=2, max_days=20, workers=1)
    parallel = run_monte_carlo(network, PARAMS, 6, seed=2, max_days=20, workers=2)

    for a, b in zip(serial, parallel, strict=True):
        pd.testing.assert_frame_equal(a.events, b.events)
        np.testing.assert_array_equal(a.i, b.i)


def test_index_cases_are_never_vaccinated(network: TemporalNetwork) -> None:
    vaccinated = frozenset(range(6))

    results = run_monte_carlo(network, PARAMS, 20, seed=1, max_days=20, vaccinated=vaccinated)

    index_ids = {int(result.events["infectee"].iloc[0]) for result in results}
    assert index_ids <= {int(network.node_ids[6]), int(network.node_ids[7])}


def test_index_candidates_restrict_the_index_case(network: TemporalNetwork) -> None:
    results = run_monte_carlo(network, PARAMS, 10, seed=1, max_days=20, index_candidates=[3])

    assert {int(result.events["infectee"].iloc[0]) for result in results} == {
        int(network.node_ids[3])
    }


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ({"n_runs": 0}, "n_runs"),
        ({"workers": 0}, "workers"),
        ({"index_candidates": [0], "vaccinated": frozenset({0})}, "index case"),
    ],
)
def test_invalid_batches(
    network: TemporalNetwork, options: dict[str, object], message: str
) -> None:
    arguments: dict[str, object] = {"n_runs": 2, "seed": 0, "max_days": 5.0} | options
    with pytest.raises(ValueError, match=message):
        run_monte_carlo(network, PARAMS, **arguments)  # type: ignore[arg-type]


def test_summarise_hand_made_results() -> None:
    small = fake_result(10, [(NO_INFECTOR, 0)], [1, 1, 0])
    large = fake_result(10, [(NO_INFECTOR, 2), (2, 3), (2, 4), (3, 5)], [1, 2, 3, 1])

    table = summarise([small, large])

    assert table["final_size"].tolist() == [0.1, 0.4]
    assert table["peak_prevalence"].tolist() == [0.1, 0.3]
    assert table["peak_time"].tolist() == pytest.approx([0.0, 2 / 24])
    assert table["secondary_cases"].tolist() == [0, 2]
    assert table["large_outbreak"].tolist() == [False, True]


def test_large_outbreak_cut_off_is_strict() -> None:
    at_cut_off = fake_result(10, [(NO_INFECTOR, 0)], [1])

    assert LARGE_OUTBREAK_FRACTION == 0.1
    assert not summarise([at_cut_off])["large_outbreak"].item()


def test_describe_gives_intervals_and_probability() -> None:
    table = pd.DataFrame(
        {
            "final_size": [0.0, 0.5, 1.0, 0.5],
            "peak_prevalence": [0.1, 0.2, 0.3, 0.2],
            "peak_time": [1.0, 2.0, 3.0, 2.0],
            "secondary_cases": [0, 1, 2, 1],
            "large_outbreak": [False, True, True, True],
        }
    )

    stats = describe(table)

    assert stats.loc["final_size", "mean"] == 0.5
    assert stats.loc["final_size", "median"] == 0.5
    assert stats.loc["final_size", "q2.5"] == pytest.approx(np.quantile([0, 0.5, 1, 0.5], 0.025))
    assert stats.loc["secondary_cases", "q97.5"] == pytest.approx(np.quantile([0, 1, 2, 1], 0.975))
    assert stats.loc["large_outbreak_probability", "mean"] == 0.75
    assert (stats["n_runs"] == 4).all()


def two_person_network(windows_per_day: int, days: int) -> TemporalNetwork:
    """Two nurses in contact during ``windows_per_day`` windows every day."""
    rows = [
        (day * 86_400 + 20 * (k + 1), 1, 2, "NUR", "NUR")
        for day in range(days)
        for k in range(windows_per_day)
    ]
    contacts = pd.DataFrame(rows, columns=list(COLUMNS))
    return TemporalNetwork.from_contacts(contacts, t_start=0, t_end=days * 86_400)


def test_contact_rate_on_a_hand_computed_network() -> None:
    network = two_person_network(windows_per_day=30, days=4)

    # 120 windows, each counted for both people, over 2 people and 4 days.
    assert contact_rate_per_day(network) == pytest.approx(30.0)


def test_calibration_matches_the_hazard() -> None:
    network = two_person_network(windows_per_day=30, days=4)

    p = calibrate_beta_window(network, r0=1.5, infectious_days=5.0)

    assert p == pytest.approx(1 - math.exp(-(1.5 / 5.0) / 30.0))
    assert 0 < p < 1


def test_calibration_increases_with_r0(network: TemporalNetwork) -> None:
    values = [calibrate_beta_window(network, r0, 4.8) for r0 in (0.0, 0.5, 1.28, 3.0)]

    assert values[0] == 0.0
    assert values == sorted(values)


def test_calibration_rejects_invalid_input(
    network: TemporalNetwork, contacts: pd.DataFrame
) -> None:
    with pytest.raises(ValueError, match="r0"):
        calibrate_beta_window(network, -1.0, 4.8)
    empty = TemporalNetwork.from_contacts(contacts.iloc[0:0], node_roles(contacts))
    with pytest.raises(ValueError, match="no recording"):
        contact_rate_per_day(empty)


def test_presets() -> None:
    assert ExperimentConfig.FULL.n_runs >= 1000
    assert ExperimentConfig.FAST.n_runs < 20
    assert ExperimentConfig.FULL.thresholds_s == (20, 40, 60, 120, 300)
    with pytest.raises(ValueError, match="baseline"):
        ExperimentConfig(n_runs=1, seed=0, max_days=1.0, thresholds_s=(40,), workers=1)
    with pytest.raises(ValueError, match="n_runs"):
        ExperimentConfig(n_runs=0, seed=0, max_days=1.0, thresholds_s=(20,), workers=1)


def test_load_network_keeps_population_and_period() -> None:
    full = load_network(path=MINI_CONTACTS)
    strict = load_network(120, path=MINI_CONTACTS)

    assert strict.n_nodes == full.n_nodes == 8
    assert strict.period == full.period
    assert len(strict.pair_i) == 6


def test_calibrated_params_use_literature_periods() -> None:
    from seir_ward import parameters

    params = calibrated_params(load_network(path=MINI_CONTACTS))

    assert params.infectious_mean_days == parameters.INFECTIOUS_PERIOD.default
    assert 0 < params.beta_window < 1


def test_output_folders_are_created(tmp_path: Path) -> None:
    assert results_dir("exp0", root=tmp_path / "results").is_dir()
    assert figures_dir(root=tmp_path / "figures").is_dir()


def test_stack_compartment_pads_with_the_last_value() -> None:
    short = fake_result(4, [(NO_INFECTOR, 0)], [1, 0])
    long = fake_result(4, [(NO_INFECTOR, 1)], [1, 2, 2, 1])

    stacked = stack_compartment([short, long], "i")

    assert stacked.tolist() == [[1, 0, 0, 0], [1, 2, 2, 1]]
    with pytest.raises(ValueError, match="no results"):
        stack_compartment([], "i")


def test_wilson_interval() -> None:
    low, high = wilson_interval(50, 100)

    assert low == pytest.approx(0.4038, abs=1e-4)
    assert high == pytest.approx(0.5962, abs=1e-4)
    assert wilson_interval(0, 10)[0] == pytest.approx(0.0, abs=1e-12)
    with pytest.raises(ValueError, match="trial"):
        wilson_interval(0, 0)


def test_bootstrap_mean_brackets_the_mean() -> None:
    values = np.array([0.0, 0.1, 0.2, 0.5, 0.9])

    low, high = bootstrap_mean(values, 500, np.random.default_rng(0))

    assert low <= values.mean() <= high


def test_wilson_interval_stays_within_zero_and_one() -> None:
    for successes, trials in ((0, 1000), (1000, 1000), (0, 3)):
        low, high = wilson_interval(successes, trials)
        assert 0.0 <= low <= high <= 1.0
    assert wilson_interval(0, 1000)[0] == 0.0

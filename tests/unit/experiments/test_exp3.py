"""Experiment 3 (vaccination strategies) on the fixture network."""

from pathlib import Path

import numpy as np
import pytest

from seir_ward.experiments import exp3_vaccination as exp3
from seir_ward.experiments.common import ExperimentConfig, calibrated_params, load_network
from seir_ward.montecarlo import run_monte_carlo
from seir_ward.network import TemporalNetwork
from tests.conftest import MINI_CONTACTS


@pytest.fixture(scope="module")
def network() -> TemporalNetwork:
    return load_network(path=MINI_CONTACTS)


def ids(network: TemporalNetwork, chosen: frozenset[int]) -> set[int]:
    return {int(network.node_ids[node]) for node in chosen}


def test_degree_and_strength_match_the_fixture_table(network: TemporalNetwork) -> None:
    degree, windows = exp3.degree_and_strength(network)

    by_id = dict(
        zip(
            network.node_ids.tolist(),
            zip(degree.tolist(), windows.tolist(), strict=True),
            strict=True,
        )
    )
    # Strength in the fixture README is in seconds; windows are 20 s each.
    assert by_id == {
        101: (2, 5),
        102: (3, 6),
        103: (2, 5),
        201: (2, 8),
        301: (1, 6),
        401: (2, 4),
        402: (3, 7),
        403: (1, 1),
    }


@pytest.mark.parametrize("name", list(exp3.STRATEGIES))
@pytest.mark.parametrize("k", [0, 1, 3, 5, 8])
def test_every_strategy_returns_k_distinct_people(
    network: TemporalNetwork, name: str, k: int
) -> None:
    chosen = exp3.STRATEGIES[name](network, k, np.random.default_rng(k))

    assert len(chosen) == k
    assert all(0 <= node < network.n_nodes for node in chosen)


@pytest.mark.parametrize("name", list(exp3.STRATEGIES))
def test_strategies_reject_impossible_dose_counts(network: TemporalNetwork, name: str) -> None:
    with pytest.raises(ValueError, match="k must be"):
        exp3.STRATEGIES[name](network, 9, np.random.default_rng(0))


def test_degree_and_strength_pick_the_expected_people(network: TemporalNetwork) -> None:
    rng = np.random.default_rng(0)

    assert ids(network, exp3.choose_degree(network, 2, rng)) == {102, 402}
    assert ids(network, exp3.choose_strength(network, 1, rng)) == {201}
    assert ids(network, exp3.choose_strength(network, 2, rng)) == {201, 402}


def test_ties_are_broken_at_random(network: TemporalNetwork) -> None:
    # 102 and 402 have degree 3; the third place is shared by 101, 103, 201 and 401.
    thirds = {
        frozenset(ids(network, exp3.choose_degree(network, 3, np.random.default_rng(s))))
        - {102, 402}
        for s in range(40)
    }

    assert thirds == {frozenset({p}) for p in (101, 103, 201, 401)}


def test_nurses_strategy_returns_nurses_then_other_staff(network: TemporalNetwork) -> None:
    rng = np.random.default_rng(1)
    roles = dict(zip(network.node_ids.tolist(), network.roles, strict=True))

    assert {roles[p] for p in ids(network, exp3.choose_nurses(network, 3, rng))} == {"NUR"}
    five = ids(network, exp3.choose_nurses(network, 5, rng))
    assert sorted(roles[p] for p in five) == ["ADM", "MED", "NUR", "NUR", "NUR"]
    six = ids(network, exp3.choose_nurses(network, 6, rng))
    assert sorted(roles[p] for p in six).count("PAT") == 1


def test_index_case_is_never_vaccinated(network: TemporalNetwork) -> None:
    vaccinated = exp3.choose_degree(network, 5, np.random.default_rng(0))

    results = run_monte_carlo(
        network, calibrated_params(network), 20, 3, max_days=10, vaccinated=vaccinated
    )

    vaccinated_ids = ids(network, vaccinated)
    for result in results:
        assert int(result.events["infectee"].iloc[0]) not in vaccinated_ids
        assert vaccinated_ids.isdisjoint(result.events["infectee"].tolist())


def test_bootstrap_mean_brackets_the_mean() -> None:
    values = np.array([0.0, 0.1, 0.2, 0.5, 0.9])

    low, high = exp3.bootstrap_mean(values, 500, np.random.default_rng(0))

    assert low <= values.mean() <= high


def test_run_and_main_on_the_fixture(network: TemporalNetwork, tmp_path: Path) -> None:
    table = exp3.run(network, ExperimentConfig.FAST)["vaccination"]

    # On 8 people only 0 and 5 doses fit; k = 0 appears once as the reference.
    assert table[["strategy", "doses"]].values.tolist() == [
        ["none", 0],
        ["random", 5],
        ["nurses", 5],
        ["degree", 5],
        ["strength", 5],
    ]
    assert (table["n_runs"] == ExperimentConfig.FAST.n_runs).all()
    assert table.loc[0, "final_size_reduction"] == 0

    arguments = [
        "--contacts",
        str(MINI_CONTACTS),
        "--fast",
        "--results-root",
        str(tmp_path / "results"),
        "--figures-root",
        str(tmp_path / "figures"),
    ]
    assert exp3.main(arguments) == 0
    assert (tmp_path / "results" / "exp3" / "vaccination.csv").is_file()
    assert (tmp_path / "figures" / "exp3_vaccination.pdf").read_bytes().startswith(b"%PDF")

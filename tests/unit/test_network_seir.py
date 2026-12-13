"""Tests for the stochastic SEIR model on the temporal network.

The fixture network is described in tests/fixtures/README.md.
"""

import numpy as np
import pandas as pd
import pytest

from seir_ward.data import RESOLUTION_S, node_roles
from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import (
    NO_INFECTOR,
    SECONDS_PER_DAY,
    NetworkSEIRParams,
    NetworkSEIRResult,
    draw_periods,
    simulate,
)

WINDOW_DAYS = RESOLUTION_S / SECONDS_PER_DAY
# Nearly instant latent period and an infectious period far longer than the run: with
# beta_window = 1 every contact of an infectious person with a susceptible one transmits.
INSTANT = NetworkSEIRParams(beta_window=1.0, latent_mean_days=1e-9, infectious_mean_days=1e4)


@pytest.fixture
def network(contacts: pd.DataFrame) -> TemporalNetwork:
    return TemporalNetwork.from_contacts(contacts)


def node(network: TemporalNetwork, person: int) -> int:
    return int(np.flatnonzero(network.node_ids == person)[0])


def run(
    network: TemporalNetwork,
    params: NetworkSEIRParams,
    seed: int = 0,
    index_person: int = 101,
    **options: object,
) -> NetworkSEIRResult:
    return simulate(
        network,
        params,
        node(network, index_person),
        np.random.default_rng(seed),
        **{"max_days": 30.0, **options},  # type: ignore[arg-type]
    )


def test_no_transmission_infects_only_the_index_case(network: TemporalNetwork) -> None:
    result = run(network, NetworkSEIRParams(0.0))

    assert result.final_size == 1
    assert result.events.to_dict("records") == [
        {"time": 0.0, "infector": NO_INFECTOR, "infectee": 101}
    ]
    assert result.i[0] == 1
    assert result.r[-1] == 1
    assert not result.truncated


def test_certain_transmission_follows_the_contacts(network: TemporalNetwork) -> None:
    result = run(network, INSTANT)

    chain = list(zip(result.events["infector"], result.events["infectee"], strict=True))
    seconds = (result.events["time"] * SECONDS_PER_DAY).round().astype(int).tolist()
    # From the fixture: 101 meets 401 at t = 20 s and 201 at t = 40 s, 201 meets 301 at
    # t = 200 s, 401 meets 402 at t = 10800 s; the rest happens in the replayed recording.
    assert chain[:5] == [(NO_INFECTOR, 101), (101, 401), (101, 201), (201, 301), (401, 402)]
    assert seconds[:5] == [0, 20, 40, 200, 10800]
    assert result.final_size == 8
    assert result.truncated


def test_replay_continues_after_the_recording(network: TemporalNetwork) -> None:
    result = run(network, INSTANT)

    infected_102 = result.events.loc[result.events["infectee"] == 102, "time"].item()
    # 102 meets 402 at t = 100 s, but 402 is only infected at the end of the first cycle.
    assert infected_102 * SECONDS_PER_DAY == pytest.approx(network.period + 100)


def test_same_seed_gives_identical_results(network: TemporalNetwork) -> None:
    params = NetworkSEIRParams(0.3, latent_mean_days=0.05, infectious_mean_days=0.5)

    first, second = run(network, params, seed=7), run(network, params, seed=7)

    pd.testing.assert_frame_equal(first.events, second.events)
    np.testing.assert_array_equal(first.i, second.i)
    np.testing.assert_array_equal(first.removed_at, second.removed_at)


def test_different_seeds_give_different_results(network: TemporalNetwork) -> None:
    params = NetworkSEIRParams(0.3, latent_mean_days=0.05, infectious_mean_days=0.5)

    outcomes = {tuple(run(network, params, seed=seed).events["infectee"]) for seed in range(20)}

    assert len(outcomes) > 1


@pytest.mark.parametrize("seed", range(5))
def test_population_is_conserved(network: TemporalNetwork, seed: int) -> None:
    result = run(network, NetworkSEIRParams(0.5, 0.05, 0.5), seed=seed)

    total = result.s + result.e + result.i + result.r
    assert (total == network.n_nodes).all()
    assert (np.diff(result.s) <= 0).all()


@pytest.mark.parametrize(("seed", "start_window"), [(seed, seed % 19) for seed in range(8)])
def test_every_infection_has_a_valid_infector(
    network: TemporalNetwork, contacts: pd.DataFrame, seed: int, start_window: int
) -> None:
    result = run(
        network,
        NetworkSEIRParams(0.5, 0.05, 0.5),
        seed=seed,
        index_person=int(network.node_ids[seed % 8]),
        start_window=start_window,
    )
    in_contact = set(zip(contacts["t"], contacts["i"], contacts["j"], strict=True))
    origin = int(network.window_times[start_window]) - RESOLUTION_S
    position = {int(person): k for k, person in enumerate(result.node_ids)}

    events = result.events.iloc[1:]
    for time, infector, infectee in zip(
        events["time"].tolist(),
        events["infector"].tolist(),
        events["infectee"].tolist(),
        strict=True,
    ):
        source, target = position[infector], position[infectee]
        window_start = time - WINDOW_DAYS
        assert result.infectious_at[source] <= window_start + 1e-12
        assert window_start < result.removed_at[source]
        # Map the end of the window back onto the recording to find the contact.
        offset = (origin + round(time * SECONDS_PER_DAY) - network.t_start) % network.period
        data_time = network.t_start + (offset or network.period)
        assert (data_time, min(infector, infectee), max(infector, infectee)) in in_contact
        assert result.exposed_at[target] == pytest.approx(time)


def test_vaccinated_people_are_never_infected(network: TemporalNetwork) -> None:
    # 201 is the only contact of 301, so vaccinating 201 also protects 301.
    result = run(network, INSTANT, vaccinated=frozenset({node(network, 201)}))

    assert set(result.events["infectee"]) == {101, 102, 103, 401, 402, 403}
    assert result.r[0] == 1
    assert result.exposed_at[node(network, 201)] == -np.inf


def test_mean_durations_match_parameters() -> None:
    params = NetworkSEIRParams(0.1, latent_mean_days=1.0, infectious_mean_days=4.8)

    latent, infectious = draw_periods(np.random.default_rng(3), params, 200_000)

    assert latent.mean() / SECONDS_PER_DAY == pytest.approx(1.0, rel=0.01)
    assert infectious.mean() / SECONDS_PER_DAY == pytest.approx(4.8, rel=0.01)
    assert latent.min() > 0


def test_defaults_come_from_the_parameter_table() -> None:
    from seir_ward import parameters

    params = NetworkSEIRParams(0.01)

    assert params.latent_mean_days == parameters.LATENT_PERIOD.default
    assert params.infectious_mean_days == parameters.INFECTIOUS_PERIOD.default


def test_empty_network_only_has_the_index_case(contacts: pd.DataFrame) -> None:
    empty = TemporalNetwork.from_contacts(contacts.iloc[0:0], node_roles(contacts))

    result = simulate(empty, NetworkSEIRParams(1.0), 0, np.random.default_rng(0), max_days=60)

    assert result.final_size == 1


def test_grid_spans_the_epidemic(network: TemporalNetwork) -> None:
    result = run(network, NetworkSEIRParams(0.0, 1.0, 2.0), grid_step_days=0.5)

    assert result.times[0] == 0.0
    assert np.allclose(np.diff(result.times), 0.5)
    assert result.times[-1] >= result.removed_at.max(
        where=np.isfinite(result.removed_at), initial=0
    )


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ({"index_case": 99}, "index_case"),
        ({"vaccinated": frozenset({0})}, "cannot be vaccinated"),
        ({"vaccinated": frozenset({42})}, "node indices"),
        ({"start_window": 19}, "start_window"),
        ({"max_days": 0.0}, "max_days"),
    ],
)
def test_invalid_arguments(
    network: TemporalNetwork, options: dict[str, object], message: str
) -> None:
    arguments: dict[str, object] = {"index_case": 0, "max_days": 10.0} | options
    index_case = arguments.pop("index_case")

    with pytest.raises(ValueError, match=message):
        simulate(network, NetworkSEIRParams(0.1), index_case, np.random.default_rng(0), **arguments)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("beta", "latent", "infectious"),
    [(-0.1, 1.0, 1.0), (1.5, 1.0, 1.0), (0.1, 0.0, 1.0), (0.1, 1.0, -1.0)],
)
def test_invalid_parameters(beta: float, latent: float, infectious: float) -> None:
    with pytest.raises(ValueError, match=r"probability|positive"):
        NetworkSEIRParams(beta, latent, infectious)

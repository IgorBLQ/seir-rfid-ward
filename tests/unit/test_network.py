"""Tests for seir_ward.network on hand-built contacts and the fixture (tests/fixtures/README.md)."""

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from seir_ward.data import COLUMNS, node_roles
from seir_ward.network import (
    DETECTION_THRESHOLDS_S,
    TemporalNetwork,
    contact_episodes,
    degree_and_windows,
    filter_by_min_duration,
    summary_stats,
)

# (pair, window end times, duration) for every episode of the fixture.
FIXTURE_EPISODES = [
    ((101, 401), (20,), 20),
    ((101, 201), (40, 60), 40),
    ((102, 402), (100, 120, 140), 60),
    ((201, 301), (200, 220, 240, 260, 280, 300), 120),
    ((102, 103), (220, 240), 40),
    ((101, 401), (400, 420), 40),
    ((102, 403), (500,), 20),
    ((103, 402), (7200, 7220, 7240), 60),
    ((401, 402), (10800,), 20),
]
DEGREE = {101: 2, 102: 3, 103: 2, 201: 2, 301: 1, 401: 2, 402: 3, 403: 1}
STRENGTH = {101: 100, 102: 120, 103: 100, 201: 160, 301: 120, 401: 80, 402: 140, 403: 20}


def windows(*rows: tuple[int, int, int]) -> pd.DataFrame:
    """Contact windows (t, i, j) between two nurses."""
    return pd.DataFrame(
        [(t, i, j, "NUR", "NUR") for t, i, j in rows], columns=list(COLUMNS)
    ).astype({"t": "int64", "i": "int64", "j": "int64"})


def as_set(frame: pd.DataFrame) -> set[tuple[int, int, int]]:
    return set(zip(frame["t"], frame["i"], frame["j"], strict=True))


def test_gap_splits_an_episode() -> None:
    episodes = contact_episodes(windows((20, 1, 2), (40, 1, 2), (80, 1, 2), (40, 1, 3)))

    assert episodes.to_dict("records") == [
        {"i": 1, "j": 2, "start": 0, "end": 40, "duration": 40},
        {"i": 1, "j": 3, "start": 20, "end": 40, "duration": 20},
        {"i": 1, "j": 2, "start": 60, "end": 80, "duration": 20},
    ]


def test_episodes_of_the_fixture(contacts: pd.DataFrame) -> None:
    episodes = contact_episodes(contacts)

    found = sorted(
        zip(episodes["i"], episodes["j"], episodes["end"], episodes["duration"], strict=True)
    )
    expected = sorted((i, j, times[-1], d) for (i, j), times, d in FIXTURE_EPISODES)
    assert found == expected
    assert (episodes["duration"] % 20 == 0).all()
    assert (episodes["end"] - episodes["start"] == episodes["duration"]).all()


def test_threshold_of_20_s_keeps_everything(contacts: pd.DataFrame) -> None:
    pd.testing.assert_frame_equal(filter_by_min_duration(contacts, 20), contacts)


@pytest.mark.parametrize("threshold", [40, 60, 120, 300])
def test_filter_removes_exactly_the_short_episodes(contacts: pd.DataFrame, threshold: int) -> None:
    kept = filter_by_min_duration(contacts, threshold)

    expected = sorted(
        (t, i, j) for (i, j), times, d in FIXTURE_EPISODES if d >= threshold for t in times
    )
    assert sorted(zip(kept["t"], kept["i"], kept["j"], strict=True)) == expected
    assert list(kept.columns) == list(contacts.columns)
    assert kept["t"].is_monotonic_increasing


def test_filter_judges_each_episode_of_a_pair_separately(contacts: pd.DataFrame) -> None:
    kept = filter_by_min_duration(contacts, 40)

    pair = kept[(kept["i"] == 101) & (kept["j"] == 401)]
    assert pair["t"].tolist() == [400, 420]


def test_filter_rejects_non_positive_threshold(contacts: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="positive"):
        filter_by_min_duration(contacts, 0)


def test_tested_thresholds_start_at_the_baseline() -> None:
    assert DETECTION_THRESHOLDS_S[0] == 20
    assert list(DETECTION_THRESHOLDS_S) == sorted(DETECTION_THRESHOLDS_S)


contact_rows = st.lists(
    st.tuples(
        st.integers(min_value=1, max_value=30).map(lambda k: 20 * k),
        st.sampled_from([(1, 2), (1, 3), (2, 3)]),
    ),
    min_size=1,
    max_size=40,
    unique=True,
)


@settings(max_examples=60, deadline=None)
@given(rows=contact_rows, low=st.integers(1, 15), extra=st.integers(0, 15))
def test_stricter_threshold_keeps_a_subset(
    rows: list[tuple[int, tuple[int, int]]], low: int, extra: int
) -> None:
    contacts = windows(*[(t, i, j) for t, (i, j) in rows])

    loose = filter_by_min_duration(contacts, 20 * low)
    strict = filter_by_min_duration(contacts, 20 * (low + extra))

    assert as_set(strict) <= as_set(loose) <= as_set(contacts)


def test_temporal_network_of_the_fixture(contacts: pd.DataFrame) -> None:
    network = TemporalNetwork.from_contacts(contacts)

    assert network.node_ids.tolist() == sorted(DEGREE)
    assert network.roles == tuple(node_roles(contacts)[node] for node in sorted(DEGREE))
    assert network.n_nodes == 8
    assert network.n_windows == 19  # 21 windows, two times (220 and 240) have two contacts
    assert (network.t_start, network.t_end, network.period) == (0, 10800, 10800)
    assert network.pair_offsets[-1] == len(contacts)


def test_pairs_at_returns_node_indices(contacts: pd.DataFrame) -> None:
    network = TemporalNetwork.from_contacts(contacts)
    index = {int(node): k for k, node in enumerate(network.node_ids)}

    window = int(np.flatnonzero(network.window_times == 220)[0])
    pair_i, pair_j = network.pairs_at(window)

    pairs = {
        (int(network.node_ids[a]), int(network.node_ids[b]))
        for a, b in zip(pair_i, pair_j, strict=True)
    }
    assert pairs == {(102, 103), (201, 301)}
    assert pair_i.dtype == np.int64
    assert index[102] in pair_i.tolist()


def test_filtered_network_keeps_population_and_period(contacts: pd.DataFrame) -> None:
    roles = node_roles(contacts)
    strict = filter_by_min_duration(contacts, 120)

    network = TemporalNetwork.from_contacts(strict, roles, t_start=0, t_end=10800)

    assert network.n_nodes == 8
    assert network.period == 10800
    assert network.n_windows == 6


def test_network_rejects_unknown_people(contacts: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="without a role"):
        TemporalNetwork.from_contacts(contacts, {101: "NUR", 401: "PAT"})


def test_network_rejects_contacts_outside_the_span(contacts: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="outside"):
        TemporalNetwork.from_contacts(contacts, t_start=0, t_end=600)


def test_empty_network_keeps_the_population(contacts: pd.DataFrame) -> None:
    network = TemporalNetwork.from_contacts(contacts.iloc[0:0], node_roles(contacts))

    assert network.n_nodes == 8
    assert network.n_windows == 0
    assert network.period == 0


def test_summary_of_the_fixture(contacts: pd.DataFrame) -> None:
    stats = summary_stats(contacts)

    assert stats.nodes_per_role == {"ADM": 1, "MED": 1, "NUR": 3, "PAT": 3}
    assert (stats.n_windows, stats.n_episodes, stats.n_pairs) == (21, 9, 8)
    assert stats.mean_episode_s == pytest.approx(420 / 9)
    assert stats.median_episode_s == 40
    assert stats.degree.to_dict() == DEGREE
    assert stats.strength.to_dict() == STRENGTH


def test_summary_counts_people_without_contacts(contacts: pd.DataFrame) -> None:
    roles = node_roles(contacts)

    stats = summary_stats(filter_by_min_duration(contacts, 120), roles)

    assert stats.degree.to_dict() == {node: (1 if node in (201, 301) else 0) for node in roles}
    assert stats.strength[201] == 120
    assert sum(stats.nodes_per_role.values()) == 8


def test_degree_and_windows_match_the_fixture_table(contacts: pd.DataFrame) -> None:
    network = TemporalNetwork.from_contacts(contacts)
    degree, windows = degree_and_windows(network)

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


def test_to_contacts_round_trips(contacts: pd.DataFrame) -> None:
    network = TemporalNetwork.from_contacts(contacts)

    rebuilt = network.to_contacts()

    expected = contacts.sort_values(["t", "i", "j"], ignore_index=True)
    pd.testing.assert_frame_equal(rebuilt, expected, check_dtype=False)


@pytest.mark.parametrize("threshold", [40, 60, 120, 300])
def test_with_min_duration_matches_filtering_the_contacts(
    contacts: pd.DataFrame, threshold: int
) -> None:
    roles = node_roles(contacts)
    full = TemporalNetwork.from_contacts(contacts, roles)
    expected = TemporalNetwork.from_contacts(
        filter_by_min_duration(contacts, threshold), roles, t_start=full.t_start, t_end=full.t_end
    )

    filtered = full.with_min_duration(threshold)

    for field in ("node_ids", "window_times", "pair_offsets", "pair_i", "pair_j"):
        np.testing.assert_array_equal(getattr(filtered, field), getattr(expected, field))
    assert (filtered.roles, filtered.t_start, filtered.t_end) == (
        full.roles,
        full.t_start,
        full.t_end,
    )


def test_with_min_duration_at_the_resolution_is_the_same_network(contacts: pd.DataFrame) -> None:
    full = TemporalNetwork.from_contacts(contacts)

    assert full.with_min_duration(20) is full
    with pytest.raises(ValueError, match="positive"):
        full.with_min_duration(0)

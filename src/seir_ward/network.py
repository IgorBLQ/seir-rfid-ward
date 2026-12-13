"""Contact episodes, the detection-threshold filter and the temporal network.

The badges report a contact for every 20-second window in which two people face each other.
Consecutive windows of the same pair form a *contact episode*; its duration is the number of
windows times 20 s. A detector that needs a longer contact before reporting one is emulated by
discarding episodes shorter than a threshold. At 20 s resolution a 20 s threshold keeps every
contact, so it is the baseline. Without signal strength in the data, detection can only be made
stricter, never looser.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from seir_ward.data import RESOLUTION_S, ROLES, node_roles

IntArray = NDArray[np.int64]

DETECTION_THRESHOLDS_S: tuple[int, ...] = (20, 40, 60, 120, 300)
"""Minimum contact durations tested in the paper, in seconds (20 s keeps every contact)."""


def _with_episode_ids(contacts: pd.DataFrame) -> pd.DataFrame:
    """Sort by pair and time and number the episodes: a new one starts after any gap."""
    ordered = contacts.sort_values(["i", "j", "t"], ignore_index=True)
    same_pair = (ordered["i"] == ordered["i"].shift()) & (ordered["j"] == ordered["j"].shift())
    consecutive = ordered["t"].diff() == RESOLUTION_S
    ordered["episode"] = (~(same_pair & consecutive)).cumsum() - 1
    return ordered


def contact_episodes(contacts: pd.DataFrame) -> pd.DataFrame:
    """Group contact windows into episodes.

    Returns one row per episode with ``i``, ``j``, ``start`` (beginning of the first window),
    ``end`` (end of the last window) and ``duration`` in seconds, sorted by start time.
    """
    windows = _with_episode_ids(contacts)
    episodes = windows.groupby("episode").agg(
        i=("i", "first"), j=("j", "first"), first=("t", "min"), end=("t", "max"), n=("t", "size")
    )
    episodes["start"] = episodes["first"] - RESOLUTION_S
    episodes["duration"] = episodes["n"] * RESOLUTION_S
    columns = ["i", "j", "start", "end", "duration"]
    return episodes[columns].sort_values(["start", "i", "j"], ignore_index=True).astype("int64")


def filter_by_min_duration(contacts: pd.DataFrame, min_duration_s: int) -> pd.DataFrame:
    """Keep only the windows of episodes lasting at least ``min_duration_s`` seconds.

    Returns the same columns as ``contacts``, sorted by time. A threshold of 20 s returns every
    contact.
    """
    if min_duration_s <= 0:
        raise ValueError(f"threshold must be positive, got {min_duration_s}")
    windows = _with_episode_ids(contacts)
    duration = windows.groupby("episode")["t"].transform("size") * RESOLUTION_S
    kept = windows.loc[duration >= min_duration_s, list(contacts.columns)]
    return kept.sort_values(["t", "i", "j"], ignore_index=True)


@dataclass(frozen=True)
class TemporalNetwork:
    """Contacts as integer node indices grouped by 20-second window.

    ``node_ids[k]`` and ``roles[k]`` describe node index ``k``. The pairs active in window ``w``
    (ending at ``window_times[w]``) are ``pair_i[pair_offsets[w]:pair_offsets[w + 1]]`` and the
    same slice of ``pair_j``; ``pairs_at(w)`` returns them. Only windows with at least one
    contact are stored.

    The recording covers ``[t_start, t_end]``. To replay it in a loop, window ``w`` of cycle
    ``c`` happens at ``window_times[w] + c * period``, with ``period = t_end - t_start``.
    """

    node_ids: IntArray
    roles: tuple[str, ...]
    window_times: IntArray
    pair_offsets: IntArray
    pair_i: IntArray
    pair_j: IntArray
    t_start: int
    t_end: int

    @property
    def n_nodes(self) -> int:
        """Number of people in the network."""
        return len(self.node_ids)

    @property
    def n_windows(self) -> int:
        """Number of 20-second windows with at least one contact."""
        return len(self.window_times)

    @property
    def period(self) -> int:
        """Length of the recording in seconds, used to replay it in a loop."""
        return self.t_end - self.t_start

    def pairs_at(self, window: int) -> tuple[IntArray, IntArray]:
        """Node indices of the pairs in contact during stored window ``window``."""
        start, stop = self.pair_offsets[window], self.pair_offsets[window + 1]
        return self.pair_i[start:stop], self.pair_j[start:stop]

    @classmethod
    def from_contacts(
        cls,
        contacts: pd.DataFrame,
        roles: dict[int, str] | None = None,
        *,
        t_start: int | None = None,
        t_end: int | None = None,
    ) -> "TemporalNetwork":
        """Build the network from contact windows.

        ``roles`` defines the population; pass the roles of the unfiltered data so that people
        who lose every contact under a strict threshold stay in the ward. ``t_start`` and
        ``t_end`` default to the span of ``contacts``; pass those of the unfiltered data to keep
        the same replay period for every threshold.
        """
        if roles is None:
            roles = node_roles(contacts)
        node_ids = np.array(sorted(roles), dtype=np.int64)
        index = {int(node): k for k, node in enumerate(node_ids)}
        missing = set(contacts["i"]).union(contacts["j"]) - index.keys()
        if missing:
            raise ValueError(f"contacts include people without a role: {sorted(missing)}")

        ordered = contacts.sort_values(["t", "i", "j"])
        times = ordered["t"].to_numpy(dtype=np.int64)
        window_times, counts = np.unique(times, return_counts=True)
        offsets = np.concatenate([[0], np.cumsum(counts)]).astype(np.int64)

        if t_start is None:
            t_start = int(times.min()) - RESOLUTION_S if len(times) else 0
        if t_end is None:
            t_end = int(times.max()) if len(times) else 0
        if len(times) and (times.min() - RESOLUTION_S < t_start or times.max() > t_end):
            raise ValueError("contacts fall outside [t_start, t_end]")

        return cls(
            node_ids=node_ids,
            roles=tuple(roles[int(node)] for node in node_ids),
            window_times=window_times.astype(np.int64),
            pair_offsets=offsets,
            pair_i=np.asarray(ordered["i"].map(index).to_numpy(), dtype=np.int64),
            pair_j=np.asarray(ordered["j"].map(index).to_numpy(), dtype=np.int64),
            t_start=int(t_start),
            t_end=int(t_end),
        )

    def to_contacts(self) -> pd.DataFrame:
        """The contact windows as a table with the columns of the data file."""
        counts = np.diff(self.pair_offsets)
        ids = self.node_ids
        roles = np.array(self.roles, dtype=object)
        return pd.DataFrame(
            {
                "t": np.repeat(self.window_times, counts),
                "i": ids[self.pair_i],
                "j": ids[self.pair_j],
                "role_i": roles[self.pair_i],
                "role_j": roles[self.pair_j],
            }
        )

    def with_min_duration(self, min_duration_s: int) -> "TemporalNetwork":
        """The same ward keeping only contact episodes of at least ``min_duration_s`` seconds.

        Population and recording period stay those of this network, so people who lose every
        contact remain in the ward and the replay period does not change.
        """
        if min_duration_s <= 0:
            raise ValueError(f"threshold must be positive, got {min_duration_s}")
        if min_duration_s <= RESOLUTION_S:
            return self
        kept = filter_by_min_duration(self.to_contacts(), min_duration_s)
        roles = dict(zip(self.node_ids.tolist(), self.roles, strict=True))
        return TemporalNetwork.from_contacts(kept, roles, t_start=self.t_start, t_end=self.t_end)


@dataclass(frozen=True)
class NetworkSummary:
    """Descriptive statistics of a contact list (durations in seconds)."""

    nodes_per_role: dict[str, int]
    n_windows: int
    n_episodes: int
    n_pairs: int
    mean_episode_s: float
    median_episode_s: float
    degree: "pd.Series[int]"
    strength: "pd.Series[int]"


def summary_stats(contacts: pd.DataFrame, roles: dict[int, str] | None = None) -> NetworkSummary:
    """Nodes per role, windows, episodes, pairs, episode durations, degree and strength.

    Degree is the number of distinct partners and strength the total contact time of each
    person; both are indexed by person id and include people with no contact (value 0).
    """
    if roles is None:
        roles = node_roles(contacts)
    episodes = contact_episodes(contacts)
    pairs = contacts[["i", "j"]].drop_duplicates()
    people = pd.Index(sorted(roles), name="id")

    ends = pd.concat([pairs["i"], pairs["j"]])
    degree = ends.value_counts().reindex(people, fill_value=0).astype("int64")
    windows_per_person = pd.concat([contacts["i"], contacts["j"]]).value_counts()
    strength = (windows_per_person.reindex(people, fill_value=0) * RESOLUTION_S).astype("int64")

    counts = pd.Series(list(roles.values())).value_counts()
    return NetworkSummary(
        nodes_per_role={role: int(counts.get(role, 0)) for role in ROLES},
        n_windows=len(contacts),
        n_episodes=len(episodes),
        n_pairs=len(pairs),
        mean_episode_s=float(episodes["duration"].mean()),
        median_episode_s=float(episodes["duration"].median()),
        degree=degree.rename("degree"),
        strength=strength.rename("strength"),
    )


def degree_and_windows(
    network: TemporalNetwork,
) -> tuple[NDArray[np.int64], NDArray[np.int64]]:
    """Distinct partners and contact windows of every person of ``network``, in node order."""
    n = network.n_nodes
    pairs = np.unique(np.column_stack([network.pair_i, network.pair_j]), axis=0)
    degree = np.bincount(pairs.ravel(), minlength=n).astype(np.int64)
    windows = np.bincount(network.pair_i, minlength=n) + np.bincount(network.pair_j, minlength=n)
    return degree, windows.astype(np.int64)

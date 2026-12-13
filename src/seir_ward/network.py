"""Contact episodes, the detection-threshold filter and the temporal network.

The badges report a contact for every 20-second window in which two people face each other.
Consecutive windows of the same pair form a *contact episode*; its duration is the number of
windows times 20 s. A detector that needs a longer contact before reporting one is emulated by
discarding episodes shorter than a threshold. At 20 s resolution a 20 s threshold keeps every
contact, so it is the baseline. Without signal strength in the data, detection can only be made
stricter, never looser.
"""

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from seir_ward.data import RESOLUTION_S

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

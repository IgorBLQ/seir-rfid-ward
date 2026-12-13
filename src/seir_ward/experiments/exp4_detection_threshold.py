"""Experiment 4: how the sensor's contact-detection threshold shapes the simulated outbreak.

A stricter detector is emulated by discarding contact episodes shorter than a threshold
(``filter_by_min_duration``). The badges report a contact every 20 s, so 20 s keeps every
contact; 40 s, 60 s, 120 s and 300 s keep only longer encounters.

The per-window transmission probability is calibrated once, on the 20 s network, and kept fixed
for every threshold. The question is what a stricter sensor would hide from the model, not what
epidemic a recalibrated model would produce.

Effective reproduction number, measured from the infection events of each run:

* ``R_index``: number of people infected by the index case, averaged over runs. The index case
  is a random person who is not vaccinated, introduced at a random time of the recording.
* ``R_gen1``: number of people infected by the cases of the first generation (those infected by
  the index case), pooled over runs: their secondary cases over their number. Runs with no
  first generation do not contribute.

Both are intervals from 2000 bootstrap resamples of whole runs.

Run with ``uv run python -m seir_ward.experiments.exp4_detection_threshold``.
"""

from collections.abc import Sequence

import numpy as np
import pandas as pd

from seir_ward.montecarlo import bootstrap_mean
from seir_ward.network import TemporalNetwork, degree_and_windows
from seir_ward.network_seir import NO_INFECTOR

NAME = "exp4"
N_BOOTSTRAP = 2000


def contacts_kept(baseline: TemporalNetwork, network: TemporalNetwork) -> dict[str, float]:
    """Share of contact windows and of pairs of ``baseline`` still present in ``network``,
    and the mean number of distinct partners per person."""
    pairs = np.unique(np.column_stack([network.pair_i, network.pair_j]), axis=0)
    baseline_pairs = np.unique(np.column_stack([baseline.pair_i, baseline.pair_j]), axis=0)
    degree, _ = degree_and_windows(network)
    return {
        "windows_kept": len(network.pair_i) / len(baseline.pair_i),
        "pairs_kept": len(pairs) / len(baseline_pairs),
        "mean_degree": float(degree.mean()),
        "isolated_people": int((degree == 0).sum()),
    }


def generations(events: pd.DataFrame) -> tuple[int, int]:
    """Size of the first generation (the secondary cases of the index case) and the number of
    people the first generation infected, for one run."""
    index = events.loc[events["infector"] == NO_INFECTOR, "infectee"]
    if len(index) != 1:
        raise ValueError("each run must have exactly one index case")
    first = events.loc[events["infector"] == index.iloc[0], "infectee"]
    return len(first), int(events["infector"].isin(first).sum())


def effective_r(
    events_by_run: Sequence[pd.DataFrame], n_bootstrap: int, rng: np.random.Generator
) -> dict[str, float]:
    """``R_index`` and ``R_gen1`` (see the module docstring) with 95 % bootstrap intervals."""
    counts = np.array([generations(events) for events in events_by_run], dtype=float)
    first_size, first_secondary = counts.T
    low, high = bootstrap_mean(first_size, n_bootstrap, rng)
    picks = rng.integers(0, len(counts), size=(n_bootstrap, len(counts)))
    with np.errstate(invalid="ignore", divide="ignore"):
        boot = first_secondary[picks].sum(axis=1) / first_size[picks].sum(axis=1)
    finite = boot[np.isfinite(boot)]
    total = float(first_size.sum())
    gen1 = float(first_secondary.sum()) / total if total > 0 else float("nan")
    gen1_low = gen1_high = float("nan")
    if finite.size:
        gen1_low, gen1_high = (float(q) for q in np.quantile(finite, [0.025, 0.975]))
    return {
        "r_index": float(first_size.mean()),
        "r_index_q2.5": low,
        "r_index_q97.5": high,
        "r_gen1": gen1,
        "r_gen1_q2.5": gen1_low,
        "r_gen1_q97.5": gen1_high,
        "first_generation_cases": int(total),
    }

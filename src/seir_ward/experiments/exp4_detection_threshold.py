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

import numpy as np

from seir_ward.network import TemporalNetwork, degree_and_windows

NAME = "exp4"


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

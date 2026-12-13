"""Configuration and helpers shared by every experiment.

Each experiment module has ``run(network, config)``, which does the computation and is what the
tests call with the fixture network and ``ExperimentConfig.FAST``, and ``main()``, which loads
the real network, runs with ``ExperimentConfig.FULL`` and writes CSV files to
``results/<experiment>/`` and figures to ``paper/figures/``.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from seir_ward import parameters
from seir_ward.data import DEFAULT_CONTACTS_PATH, RESOLUTION_S, load_contacts, node_roles
from seir_ward.montecarlo import calibrate_beta_window
from seir_ward.network import DETECTION_THRESHOLDS_S, TemporalNetwork, filter_by_min_duration
from seir_ward.network_seir import NetworkSEIRParams

REPO_ROOT = Path(__file__).resolve().parents[3]
RESULTS_ROOT = REPO_ROOT / "results"
FIGURES_ROOT = REPO_ROOT / "paper" / "figures"


@dataclass(frozen=True)
class ExperimentConfig:
    """Number of Monte Carlo runs, seed, time limit, thresholds and worker processes.

    ``FULL`` produces the results of the paper; ``FAST`` keeps tests quick. The seed is an
    arbitrary fixed integer: its only role is to make every result reproducible.
    """

    n_runs: int
    seed: int
    max_days: float
    thresholds_s: tuple[int, ...]
    workers: int

    FULL: ClassVar["ExperimentConfig"]
    FAST: ClassVar["ExperimentConfig"]

    def __post_init__(self) -> None:
        if self.n_runs < 1 or self.workers < 1 or self.max_days <= 0:
            raise ValueError("need n_runs >= 1, workers >= 1 and max_days > 0")
        if not self.thresholds_s or self.thresholds_s[0] != RESOLUTION_S:
            raise ValueError(f"thresholds must start at the {RESOLUTION_S} s baseline")


ExperimentConfig.FULL = ExperimentConfig(
    n_runs=1000,
    seed=20101206,
    max_days=365.0,
    thresholds_s=DETECTION_THRESHOLDS_S,
    workers=min(8, os.cpu_count() or 1),
)
ExperimentConfig.FAST = ExperimentConfig(
    n_runs=8, seed=1, max_days=60.0, thresholds_s=(20, 40, 120), workers=1
)


def load_network(
    min_duration_s: int = RESOLUTION_S, path: str | Path = DEFAULT_CONTACTS_PATH
) -> TemporalNetwork:
    """Load the contact data and keep only contacts of at least ``min_duration_s`` seconds.

    The filtered network keeps the population and the recording period of the full data, so
    people who lose every contact stay in the ward and the replay period does not change.
    """
    contacts = load_contacts(path)
    roles = node_roles(contacts)
    full = TemporalNetwork.from_contacts(contacts, roles)
    if min_duration_s <= RESOLUTION_S:
        return full
    filtered = filter_by_min_duration(contacts, min_duration_s)
    return TemporalNetwork.from_contacts(filtered, roles, t_start=full.t_start, t_end=full.t_end)


def calibrated_params(network: TemporalNetwork) -> NetworkSEIRParams:
    """Literature periods and the per-window probability calibrated to R0 on ``network``."""
    beta_window = calibrate_beta_window(
        network, parameters.R0.default, parameters.INFECTIOUS_PERIOD.default
    )
    return NetworkSEIRParams(beta_window)


def results_dir(name: str, root: Path = RESULTS_ROOT) -> Path:
    """Folder for the CSV files of experiment ``name``, created if needed."""
    path = root / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def figures_dir(root: Path = FIGURES_ROOT) -> Path:
    """Folder for the figures of the paper, created if needed."""
    root.mkdir(parents=True, exist_ok=True)
    return root

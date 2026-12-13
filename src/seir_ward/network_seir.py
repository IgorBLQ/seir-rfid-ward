"""Stochastic, individual-based SEIR model on the temporal contact network.

Each person is susceptible (S), exposed (E, infected but not yet infectious), infectious (I)
or removed (R). Time runs over the 20-second contact windows of a ``TemporalNetwork``:

- in each window, every contact between an infectious and a susceptible person transmits the
  infection with probability ``beta_window``, independently of the other contacts;
- a person infected in a window becomes exposed at the end of that window, draws a latent and
  an infectious duration, becomes infectious after the first and removed after both;
- states are read at the start of each window, so a person infected in a window cannot
  transmit in the same window;
- when the epidemic outlasts the recording, the recording is replayed in a loop: stored window
  ``w`` of cycle ``c`` happens at ``window_times[w] + c * period``.

Latent and infectious durations are exponential with the means of ``NetworkSEIRParams``, the
same assumption as the ODE model, so both models share the same natural history. The index
case starts infectious at the beginning of ``start_window``.

Simulation time is measured from the start of ``start_window``; results report it in days.
"""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from seir_ward import parameters

SECONDS_PER_DAY = 86_400
NO_INFECTOR = -1
"""Infector recorded for the index case."""

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]


@dataclass(frozen=True)
class NetworkSEIRParams:
    """Per-window transmission probability and mean latent and infectious periods (days)."""

    beta_window: float
    latent_mean_days: float = parameters.LATENT_PERIOD.default
    infectious_mean_days: float = parameters.INFECTIOUS_PERIOD.default

    def __post_init__(self) -> None:
        if not 0 <= self.beta_window <= 1:
            raise ValueError(f"beta_window must be a probability, got {self.beta_window}")
        if self.latent_mean_days <= 0 or self.infectious_mean_days <= 0:
            raise ValueError("latent and infectious periods must be positive")


@dataclass(frozen=True)
class NetworkSEIRResult:
    """Outcome of one simulation.

    ``times`` (days) is a regular grid; ``s``, ``e``, ``i`` and ``r`` count people in each
    state at those times. ``events`` has one row per infection: ``time`` (days), ``infector``
    and ``infectee`` (person ids, ``NO_INFECTOR`` for the index case). ``exposed_at``,
    ``infectious_at`` and ``removed_at`` give each person's transition times in days, indexed
    like ``node_ids`` (``inf`` if never infected).
    ``truncated`` is true when ``max_days`` ended the run with people still in E or I.
    """

    times: FloatArray
    s: IntArray
    e: IntArray
    i: IntArray
    r: IntArray
    events: pd.DataFrame
    node_ids: IntArray
    exposed_at: FloatArray
    infectious_at: FloatArray
    removed_at: FloatArray
    truncated: bool
    n: int = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "n", len(self.node_ids))

    @property
    def final_size(self) -> int:
        """Number of people ever infected, index case included."""
        return len(self.events)


def draw_periods(
    rng: np.random.Generator, params: NetworkSEIRParams, size: int
) -> tuple[FloatArray, FloatArray]:
    """Draw exponential latent and infectious durations, in seconds."""
    latent = rng.exponential(params.latent_mean_days * SECONDS_PER_DAY, size)
    infectious = rng.exponential(params.infectious_mean_days * SECONDS_PER_DAY, size)
    return latent, infectious


def _counts_on_grid(
    grid: FloatArray, exposed: FloatArray, infectious: FloatArray, removed: FloatArray
) -> tuple[IntArray, IntArray, IntArray, IntArray]:
    """Number of people in each state at every grid time (all times in seconds)."""
    at = grid[:, None]
    e = ((exposed <= at) & (at < infectious)).sum(axis=1)
    i = ((infectious <= at) & (at < removed)).sum(axis=1)
    r = (removed <= at).sum(axis=1)
    s = exposed.size - e - i - r
    return (
        s.astype(np.int64),
        e.astype(np.int64),
        i.astype(np.int64),
        r.astype(np.int64),
    )

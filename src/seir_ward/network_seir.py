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
same assumption as the ODE model, so both models share the same natural history. Vaccinated
people start in R. The index case starts infectious at the beginning of ``start_window``.

Simulation time is measured from the start of ``start_window``; results report it in days.
"""

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from seir_ward import parameters
from seir_ward.data import RESOLUTION_S
from seir_ward.network import TemporalNetwork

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
    like ``node_ids`` (``inf`` if never infected, ``-inf`` for vaccinated people).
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


def simulate(
    network: TemporalNetwork,
    params: NetworkSEIRParams,
    index_case: int,
    rng: np.random.Generator,
    *,
    max_days: float,
    vaccinated: frozenset[int] = frozenset(),
    start_window: int = 0,
    grid_step_days: float = 1 / 24,
) -> NetworkSEIRResult:
    """Run one epidemic started by ``index_case`` (a node index) at ``start_window``.

    ``vaccinated`` holds node indices that start in R. ``max_days`` bounds the simulated time.
    Results are reproducible for a given state of ``rng``.
    """
    n = network.n_nodes
    if not 0 <= index_case < n:
        raise ValueError(f"index_case must be a node index in [0, {n}), got {index_case}")
    if index_case in vaccinated:
        raise ValueError("the index case cannot be vaccinated")
    if any(not 0 <= v < n for v in vaccinated):
        raise ValueError("vaccinated people must be node indices")
    if network.n_windows and not 0 <= start_window < network.n_windows:
        raise ValueError(f"start_window must be in [0, {network.n_windows})")
    if max_days <= 0:
        raise ValueError(f"max_days must be positive, got {max_days}")

    horizon = max_days * SECONDS_PER_DAY
    exposed = [math.inf] * n
    infectious = [math.inf] * n
    removed = [math.inf] * n
    for person in vaccinated:
        exposed[person] = infectious[person] = removed[person] = -math.inf

    events: list[tuple[float, int, int]] = []

    def infect(person: int, at: float, infector: int, latent_s: float, infectious_s: float) -> None:
        exposed[person] = at
        infectious[person] = at + latent_s
        removed[person] = at + latent_s + infectious_s
        events.append((at, infector, person))

    _, index_duration = draw_periods(rng, params, 1)
    infect(index_case, 0.0, NO_INFECTOR, 0.0, float(index_duration[0]))
    last_removal = removed[index_case]

    n_windows = network.n_windows
    times = network.window_times.tolist()
    offsets = network.pair_offsets.tolist()
    pair_i = network.pair_i.tolist()
    pair_j = network.pair_j.tolist()
    beta = params.beta_window
    origin = times[start_window] - RESOLUTION_S if n_windows else 0

    step = start_window
    while n_windows:
        window = step % n_windows
        cycle = step // n_windows
        window_start = times[window] + cycle * network.period - RESOLUTION_S - origin
        if window_start >= last_removal or window_start >= horizon:
            break
        window_end = window_start + RESOLUTION_S
        for k in range(offsets[window], offsets[window + 1]):
            a, b = pair_i[k], pair_j[k]
            for source, target in ((a, b), (b, a)):
                if (
                    exposed[target] == math.inf
                    and infectious[source] <= window_start < removed[source]
                    and rng.random() < beta
                ):
                    latent_s, infectious_s = draw_periods(rng, params, 1)
                    infect(target, window_end, source, float(latent_s[0]), float(infectious_s[0]))
                    last_removal = max(last_removal, removed[target])
        step += 1

    end = min(last_removal, horizon)
    truncated = last_removal > horizon
    grid_step = grid_step_days * SECONDS_PER_DAY
    grid = np.arange(0.0, end + grid_step, grid_step)
    exposed_a, infectious_a, removed_a = (np.array(x) for x in (exposed, infectious, removed))
    s, e, i, r = _counts_on_grid(grid, exposed_a, infectious_a, removed_a)

    ids = network.node_ids
    event_frame = pd.DataFrame(
        {
            "time": [at / SECONDS_PER_DAY for at, _, _ in events],
            "infector": [
                int(ids[src]) if src != NO_INFECTOR else NO_INFECTOR for _, src, _ in events
            ],
            "infectee": [int(ids[dst]) for _, _, dst in events],
        }
    )
    return NetworkSEIRResult(
        times=grid / SECONDS_PER_DAY,
        s=s,
        e=e,
        i=i,
        r=r,
        events=event_frame,
        node_ids=ids.copy(),
        exposed_at=exposed_a / SECONDS_PER_DAY,
        infectious_at=infectious_a / SECONDS_PER_DAY,
        removed_at=removed_a / SECONDS_PER_DAY,
        truncated=bool(truncated),
    )

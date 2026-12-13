"""Monte Carlo batches of network simulations, their summaries and the beta calibration.

Every run gets its own random generator from ``numpy.random.SeedSequence(seed).spawn(n_runs)``,
so a batch is reproducible from one seed and does not depend on how many processes run it.
Each run draws its index case (among non-vaccinated people, or among given candidates) and its
start window from its own generator, which averages over who starts the outbreak and over the
time of day and day of the week it starts.
"""

import math
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import (
    SECONDS_PER_DAY,
    NetworkSEIRParams,
    NetworkSEIRResult,
    simulate,
)

LARGE_OUTBREAK_FRACTION = 0.1
"""A run whose final size exceeds this fraction of the population counts as a large outbreak."""

SUMMARY_MEASURES = ("final_size", "peak_prevalence", "peak_time", "secondary_cases")


@dataclass(frozen=True)
class _Run:
    """Everything one worker needs to run one simulation."""

    network: TemporalNetwork
    params: NetworkSEIRParams
    seed: np.random.SeedSequence
    candidates: tuple[int, ...]
    vaccinated: frozenset[int]
    max_days: float


def _run_one(run: _Run) -> NetworkSEIRResult:
    rng = np.random.default_rng(run.seed)
    index_case = run.candidates[int(rng.integers(len(run.candidates)))]
    start_window = int(rng.integers(run.network.n_windows)) if run.network.n_windows else 0
    return simulate(
        run.network,
        run.params,
        index_case,
        rng,
        max_days=run.max_days,
        vaccinated=run.vaccinated,
        start_window=start_window,
    )


def run_monte_carlo(
    network: TemporalNetwork,
    params: NetworkSEIRParams,
    n_runs: int,
    seed: int,
    *,
    max_days: float,
    index_candidates: Sequence[int] | None = None,
    vaccinated: frozenset[int] = frozenset(),
    workers: int = 1,
) -> list[NetworkSEIRResult]:
    """Run ``n_runs`` independent simulations; results come back in run order.

    ``index_candidates`` restricts the index case to these node indices (default: everyone not
    vaccinated). ``workers > 1`` spreads the runs over processes without changing the results.
    """
    if n_runs < 1:
        raise ValueError(f"n_runs must be at least 1, got {n_runs}")
    if workers < 1:
        raise ValueError(f"workers must be at least 1, got {workers}")
    pool = range(network.n_nodes) if index_candidates is None else index_candidates
    candidates = tuple(int(k) for k in pool if k not in vaccinated)
    if not candidates:
        raise ValueError("no person can be the index case")

    runs = [
        _Run(network, params, child, candidates, vaccinated, max_days)
        for child in np.random.SeedSequence(seed).spawn(n_runs)
    ]
    if workers == 1:
        return [_run_one(run) for run in runs]
    with ProcessPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(_run_one, runs, chunksize=max(1, n_runs // (4 * workers))))


def stack_compartment(
    results: Sequence[NetworkSEIRResult], compartment: str
) -> NDArray[np.float64]:
    """Counts of one compartment (``"s"``, ``"e"``, ``"i"`` or ``"r"``) for every run.

    Returns an array of shape ``(runs, times)`` on the grid of the longest run. Runs that end
    earlier keep their last value, since nothing changes once the epidemic is over.
    """
    if not results:
        raise ValueError("no results to stack")
    length = max(len(result.times) for result in results)
    rows = np.empty((len(results), length))
    for k, result in enumerate(results):
        values = np.asarray(getattr(result, compartment), dtype=float)
        rows[k, : len(values)] = values
        rows[k, len(values) :] = values[-1]
    return rows


def summarise(results: Sequence[NetworkSEIRResult]) -> pd.DataFrame:
    """One row per run: final size and peak prevalence (fractions of N), day of the peak,
    secondary cases of the index case and whether the run is a large outbreak."""
    rows = []
    for result in results:
        index_case = int(result.events["infectee"].iloc[0])
        peak = int(np.argmax(result.i))
        final_size = result.final_size / result.n
        rows.append(
            {
                "final_size": final_size,
                "peak_prevalence": float(result.i[peak]) / result.n,
                "peak_time": float(result.times[peak]),
                "secondary_cases": int((result.events["infector"] == index_case).sum()),
                "large_outbreak": final_size > LARGE_OUTBREAK_FRACTION,
            }
        )
    return pd.DataFrame(rows, columns=[*SUMMARY_MEASURES, "large_outbreak"])


def describe(table: pd.DataFrame) -> pd.DataFrame:
    """Mean, median and 2.5 % and 97.5 % quantiles of each measure over the runs.

    Adds a ``large_outbreak_probability`` row (same value in every column but ``n_runs``).
    """
    measures = table[list(SUMMARY_MEASURES)].astype(float)
    stats = pd.DataFrame(
        {
            "mean": measures.mean(),
            "median": measures.median(),
            "q2.5": measures.quantile(0.025),
            "q97.5": measures.quantile(0.975),
        }
    )
    probability = float(table["large_outbreak"].mean())
    stats.loc["large_outbreak_probability"] = probability
    stats["n_runs"] = len(table)
    return stats


def contact_rate_per_day(network: TemporalNetwork) -> float:
    """Mean number of 20-second contact windows per person per day over the recording."""
    days = network.period / SECONDS_PER_DAY
    if days <= 0 or network.n_nodes == 0:
        raise ValueError("the network has no recording period or no people")
    return 2 * len(network.pair_i) / (network.n_nodes * days)


def calibrate_beta_window(network: TemporalNetwork, r0: float, infectious_days: float) -> float:
    """Per-window transmission probability matched to the mass-action ODE.

    In the ODE a susceptible person is infected at rate ``beta I / N`` with
    ``beta = r0 / infectious_days``. On the network the same person has, on average, ``c``
    contact windows per day (``contact_rate_per_day``), a share ``I / N`` of them with
    infectious people under random mixing, and each transmits with probability ``p``. Equating
    the hazards, ``-ln(1 - p) c I / N = beta I / N``, gives ``p = 1 - exp(-beta / c)``.
    The network keeps the measured contact rate but not random mixing, so its outbreak can
    differ from the ODE: that difference is what experiment 1 measures.
    """
    if r0 < 0 or infectious_days <= 0:
        raise ValueError("need r0 >= 0 and a positive infectious period")
    beta = r0 / infectious_days
    return -math.expm1(-beta / contact_rate_per_day(network))


def wilson_interval(successes: int, trials: int, z: float = 1.959964) -> tuple[float, float]:
    """95 % Wilson score interval for a binomial proportion."""
    if trials < 1:
        raise ValueError("need at least one trial")
    p = successes / trials
    centre = (p + z**2 / (2 * trials)) / (1 + z**2 / trials)
    half = z * np.sqrt(p * (1 - p) / trials + z**2 / (4 * trials**2)) / (1 + z**2 / trials)
    low = 0.0 if successes == 0 else max(0.0, float(centre - half))
    high = 1.0 if successes == trials else min(1.0, float(centre + half))
    return low, high


def bootstrap_mean(
    values: NDArray[np.float64], n_bootstrap: int, rng: np.random.Generator
) -> tuple[float, float]:
    """95 % bootstrap interval of the mean."""
    picks = rng.integers(0, len(values), size=(n_bootstrap, len(values)))
    low, high = np.quantile(values[picks].mean(axis=1), [0.025, 0.975])
    return float(low), float(high)

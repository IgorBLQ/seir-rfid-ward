"""Monte Carlo batches of network simulations and their summaries.

Every run gets its own random generator from ``numpy.random.SeedSequence(seed).spawn(n_runs)``,
so a batch is reproducible from one seed and does not depend on how many processes run it.
Each run draws its index case (among non-vaccinated people, or among given candidates) and its
start window from its own generator, which averages over who starts the outbreak and over the
time of day and day of the week it starts.
"""

from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np
import pandas as pd

from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import (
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

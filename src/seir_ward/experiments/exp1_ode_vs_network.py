"""Experiment 1: homogeneous-mixing ODE versus the stochastic model on the real network.

Both models use the same R0 and the same latent and infectious periods (``docs/parameters.md``).
The ODE has ``beta = R0 / D_I``; the network uses the per-window probability that gives the same
per-capita hazard at the measured contact rate (``calibrate_beta_window``). Any difference
between the two therefore comes from who meets whom and when, not from the parameters.

The ODE never goes extinct by chance, while many network runs stop after a few cases, so the
network is summarised both over all runs and over large outbreaks only.

Run with ``uv run python -m seir_ward.experiments.exp1_ode_vs_network``.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from seir_ward import parameters
from seir_ward.data import DEFAULT_CONTACTS_PATH
from seir_ward.experiments.common import (
    RESULTS_ROOT,
    ExperimentConfig,
    calibrated_params,
    load_network,
    results_dir,
)
from seir_ward.montecarlo import (
    contact_rate_per_day,
    describe,
    run_monte_carlo,
    stack_compartment,
    summarise,
)
from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import NetworkSEIRResult
from seir_ward.ode_seir import SEIRParams, epidemic_summary, simulate_seir

NAME = "exp1"
ODE_STEP_DAYS = 0.1
MEASURES = ("final_size", "peak_prevalence", "peak_time")
QUANTILES = (0.025, 0.5, 0.975)
STATS = ("mean", "median", "q2.5", "q97.5")

FloatColumns = dict[str, NDArray[np.float64]]


def _quantile_curves(results: Sequence[NetworkSEIRResult], n_days: int) -> FloatColumns:
    """Daily 2.5 %, 50 % and 97.5 % quantiles of the share of the ward in I."""
    stacked = stack_compartment(results, "i") / results[0].n
    steps_per_day = round(1 / (results[0].times[1] - results[0].times[0]))
    daily = np.full((stacked.shape[0], n_days + 1), np.nan)
    sampled = stacked[:, ::steps_per_day][:, : n_days + 1]
    daily[:, : sampled.shape[1]] = sampled
    daily[:, sampled.shape[1] :] = sampled[:, -1:]
    low, median, high = np.quantile(daily, QUANTILES, axis=0)
    return {"q2.5": low, "median": median, "q97.5": high}


def run(network: TemporalNetwork, config: ExperimentConfig) -> dict[str, pd.DataFrame]:
    """Compute the comparison. Returns the tables ``calibration``, ``summary`` and ``curves``
    and, under ``final_sizes``, the final size of every network run."""
    n = network.n_nodes
    ode_params = SEIRParams.default()
    trajectory = simulate_seir(ode_params, n, i0=1, days=config.max_days, h=ODE_STEP_DAYS)
    ode = epidemic_summary(trajectory)

    params = calibrated_params(network)
    results = run_monte_carlo(
        network,
        params,
        config.n_runs,
        config.seed,
        max_days=config.max_days,
        workers=config.workers,
    )
    table = summarise(results)
    large = table["large_outbreak"].to_numpy()

    rows = []
    for measure in MEASURES:
        value = getattr(ode, measure)
        rows.append(
            {
                "measure": measure,
                "model": "ode",
                "subset": "deterministic",
                "mean": value,
                "median": value,
                "q2.5": value,
                "q97.5": value,
                "n_runs": 1,
            }
        )
    for subset, mask in (("all", np.ones_like(large, dtype=bool)), ("large", large)):
        if not mask.any():
            continue
        stats = describe(table[mask])
        for measure in MEASURES:
            rows.append(
                {
                    "measure": measure,
                    "model": "network",
                    "subset": subset,
                    **dict(
                        zip(
                            STATS,
                            stats.loc[measure, list(STATS)].to_numpy(dtype=float).tolist(),
                            strict=True,
                        )
                    ),
                    "n_runs": int(mask.sum()),
                }
            )
    rows.append(
        {
            "measure": "large_outbreak_probability",
            "model": "network",
            "subset": "all",
            "mean": float(large.mean()),
            "median": np.nan,
            "q2.5": np.nan,
            "q97.5": np.nan,
            "n_runs": len(table),
        }
    )
    summary = pd.DataFrame(rows)

    calibration = pd.DataFrame(
        [
            {"quantity": "people", "value": float(n)},
            {"quantity": "r0", "value": parameters.R0.default},
            {"quantity": "latent_days", "value": parameters.LATENT_PERIOD.default},
            {"quantity": "infectious_days", "value": parameters.INFECTIOUS_PERIOD.default},
            {"quantity": "ode_beta_per_day", "value": ode_params.beta},
            {
                "quantity": "contact_windows_per_person_per_day",
                "value": contact_rate_per_day(network),
            },
            {"quantity": "beta_window", "value": params.beta_window},
            {
                "quantity": "mean_secondary_cases_index",
                "value": float(table["secondary_cases"].mean()),
            },
        ]
    )

    n_days = int(config.max_days)
    ode_daily = np.interp(np.arange(n_days + 1), trajectory.times, trajectory.i / n)
    curves = pd.DataFrame({"day": np.arange(n_days + 1), "ode": ode_daily})
    for subset, mask in (("all", np.ones_like(large, dtype=bool)), ("large", large)):
        if mask.any():
            chosen = [result for result, keep in zip(results, mask, strict=True) if keep]
            for name, values in _quantile_curves(chosen, n_days).items():
                curves[f"network_{subset}_{name}"] = values

    final_sizes = table[["final_size", "large_outbreak"]].rename_axis("run").reset_index()
    return {
        "calibration": calibration,
        "summary": summary,
        "curves": curves,
        "final_sizes": final_sizes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Experiment 1: ODE versus network")
    parser.add_argument("--contacts", type=Path, default=DEFAULT_CONTACTS_PATH)
    parser.add_argument("--results-root", type=Path, default=RESULTS_ROOT)
    parser.add_argument("--fast", action="store_true", help="few runs, for checks")
    args = parser.parse_args(argv)

    config = ExperimentConfig.FAST if args.fast else ExperimentConfig.FULL
    tables = run(load_network(path=args.contacts), config)
    out = results_dir(NAME, args.results_root)
    for name, table in tables.items():
        table.to_csv(out / f"{name}.csv", index=False, float_format="%.6g")
    print(tables["summary"].round(4).to_string(index=False))
    print(f"tables: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

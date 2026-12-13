"""Experiment 5: sensitivity of the outbreak to R0, the latent period and the infectious period.

One parameter at a time moves across its documented range (``docs/parameters.md``) while the
others stay at their defaults. The ODE uses a fine grid; the network model uses five points per
range, each a Monte Carlo batch with the same seed. On the network the per-window probability is
recalibrated at every point from R0 and the infectious period, as in the other experiments, so
changing the infectious period at fixed R0 lowers the probability per window.

The two-way ODE map covers R0 and the infectious period. The final size of the ODE depends on R0
alone (final-size relation), so the map reports the peak prevalence and the day of the peak,
which also depend on the infectious period. R0 stays above 1 over its documented range, so the
epidemic threshold does not appear on the map.

Run with ``uv run python -m seir_ward.experiments.exp5_sensitivity``.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from seir_ward import parameters
from seir_ward.data import DEFAULT_CONTACTS_PATH
from seir_ward.experiments.common import (
    RESULTS_ROOT,
    ExperimentConfig,
    load_network,
    results_dir,
)
from seir_ward.montecarlo import (
    bootstrap_mean,
    calibrate_beta_window,
    run_monte_carlo,
    summarise,
    wilson_interval,
)
from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import NetworkSEIRParams
from seir_ward.ode_seir import SEIRParams, epidemic_summary, simulate_seir
from seir_ward.parameters import Parameter

NAME = "exp5"
ODE_POINTS = 41
NETWORK_POINTS = 5
MAP_POINTS = 25
ODE_STEP_DAYS = 0.1
N_BOOTSTRAP = 2000
SWEPT = {
    "r0": parameters.R0,
    "latent_days": parameters.LATENT_PERIOD,
    "infectious_days": parameters.INFECTIOUS_PERIOD,
}


def grid(parameter: Parameter, points: int) -> NDArray[np.float64]:
    """``points`` evenly spaced values from ``low`` to ``high``, both included."""
    if points < 2:
        raise ValueError("a grid needs at least two points")
    return np.linspace(parameter.low, parameter.high, points)


def defaults() -> dict[str, float]:
    """Default value of every swept parameter."""
    return {key: parameter.default for key, parameter in SWEPT.items()}


def ode_summary(values: dict[str, float], n: int, max_days: float) -> dict[str, float]:
    """Final size, peak prevalence and day of the peak of the ODE for one parameter set."""
    params = SEIRParams.from_periods(values["r0"], values["latent_days"], values["infectious_days"])
    summary = epidemic_summary(simulate_seir(params, n, i0=1, days=max_days, h=ODE_STEP_DAYS))
    return {
        "final_size": summary.final_size,
        "peak_prevalence": summary.peak_prevalence,
        "peak_time": summary.peak_time,
    }


def ode_sweeps(n: int, max_days: float) -> pd.DataFrame:
    """ODE measures along the fine grid of each parameter, the others at default."""
    rows = []
    for key, parameter in SWEPT.items():
        for value in grid(parameter, ODE_POINTS):
            values = defaults() | {key: float(value)}
            rows.append(
                {
                    "parameter": key,
                    "value": float(value),
                    "model": "ode",
                    **ode_summary(values, n, max_days),
                }
            )
    return pd.DataFrame(rows)


def network_sweeps(network: TemporalNetwork, config: ExperimentConfig) -> pd.DataFrame:
    """Network Monte Carlo along the coarse grid of each parameter, the others at default."""
    rng = np.random.default_rng(config.seed)
    rows = []
    for key, parameter in SWEPT.items():
        for value in grid(parameter, NETWORK_POINTS):
            values = defaults() | {key: float(value)}
            beta_window = calibrate_beta_window(network, values["r0"], values["infectious_days"])
            params = NetworkSEIRParams(
                beta_window, values["latent_days"], values["infectious_days"]
            )
            table = summarise(
                run_monte_carlo(
                    network,
                    params,
                    config.n_runs,
                    config.seed,
                    max_days=config.max_days,
                    workers=config.workers,
                )
            )
            sizes = table["final_size"].to_numpy(dtype=float)
            low, high = bootstrap_mean(sizes, N_BOOTSTRAP, rng)
            large = int(table["large_outbreak"].sum())
            large_low, large_high = wilson_interval(large, len(table))
            rows.append(
                {
                    "parameter": key,
                    "value": float(value),
                    "model": "network",
                    "beta_window": beta_window,
                    "final_size": float(sizes.mean()),
                    "final_size_q2.5": low,
                    "final_size_q97.5": high,
                    "large_outbreak_probability": large / len(table),
                    "large_q2.5": large_low,
                    "large_q97.5": large_high,
                    "n_runs": len(table),
                }
            )
    return pd.DataFrame(rows)


def ode_map(n: int, max_days: float) -> pd.DataFrame:
    """ODE measures over R0 x infectious period, latent period at default."""
    rows = []
    for r0 in grid(parameters.R0, MAP_POINTS):
        for infectious in grid(parameters.INFECTIOUS_PERIOD, MAP_POINTS):
            values = defaults() | {"r0": float(r0), "infectious_days": float(infectious)}
            rows.append(
                {
                    "r0": float(r0),
                    "infectious_days": float(infectious),
                    **ode_summary(values, n, max_days),
                }
            )
    return pd.DataFrame(rows)


def run(network: TemporalNetwork, config: ExperimentConfig) -> dict[str, pd.DataFrame]:
    """Tables ``oat`` (one-at-a-time sweeps, ODE and network) and ``ode_map``."""
    n = network.n_nodes
    oat = pd.concat(
        [ode_sweeps(n, config.max_days), network_sweeps(network, config)], ignore_index=True
    )
    return {"oat": oat, "ode_map": ode_map(n, config.max_days)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Experiment 5: parameter sensitivity")
    parser.add_argument("--contacts", type=Path, default=DEFAULT_CONTACTS_PATH)
    parser.add_argument("--results-root", type=Path, default=RESULTS_ROOT)
    parser.add_argument("--fast", action="store_true", help="few runs, for checks")
    args = parser.parse_args(argv)

    config = ExperimentConfig.FAST if args.fast else ExperimentConfig.FULL
    tables = run(load_network(path=args.contacts), config)
    out = results_dir(NAME, args.results_root)
    for name, table in tables.items():
        table.to_csv(out / f"{name}.csv", index=False, float_format="%.6g")
    network_rows = tables["oat"].query("model == 'network'")
    print(network_rows.round(4).to_string(index=False))
    print(f"tables: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

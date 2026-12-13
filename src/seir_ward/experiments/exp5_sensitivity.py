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
    FIGURES_ROOT,
    RESULTS_ROOT,
    ExperimentConfig,
    figures_dir,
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
from seir_ward.plotting import NETWORK_COLOR, ODE_COLOR, paper_figure, save_figure, use_paper_style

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


LABELS = {
    "r0": "$R_0$",
    "latent_days": "Latent period (days)",
    "infectious_days": "Infectious period (days)",
}


def plot_oat(oat: pd.DataFrame, path: Path) -> Path:
    """Final size against each parameter: ODE line and network means with 95 % intervals."""
    use_paper_style()
    figure = paper_figure(columns=2, height_in=2.2)
    figure.set_layout_engine("constrained")
    axes = figure.subplots(1, 3, sharey=True)
    for ax, (key, parameter), letter in zip(axes, SWEPT.items(), "abc", strict=True):
        ode = oat.query("model == 'ode' and parameter == @key")
        net = oat.query("model == 'network' and parameter == @key")
        ax.plot(ode["value"], ode["final_size"], color=ODE_COLOR, label="ODE")
        ax.errorbar(
            net["value"],
            net["final_size"],
            yerr=[
                net["final_size"] - net["final_size_q2.5"],
                net["final_size_q97.5"] - net["final_size"],
            ],
            color=NETWORK_COLOR,
            fmt="o",
            markersize=3,
            capsize=2,
            label="Network (mean)",
        )
        ax.axvline(parameter.default, color="grey", linewidth=0.8, linestyle=":")
        ax.set_xlabel(LABELS[key])
        ax.set_ylim(bottom=0)
        ax.set_title(letter, loc="left", fontweight="bold")
    axes[0].set_ylabel("Final size (share of the ward)")
    axes[1].legend(loc="center right")
    return save_figure(figure, path)


def plot_ode_map(table: pd.DataFrame, path: Path) -> Path:
    """Peak prevalence and day of the peak of the ODE over R0 and the infectious period."""
    use_paper_style()
    figure = paper_figure(columns=2, height_in=2.4)
    figure.set_layout_engine("constrained")
    axes = figure.subplots(1, 2)
    r0 = np.sort(table["r0"].unique())
    infectious = np.sort(table["infectious_days"].unique())
    for ax, column, label, letter in (
        (axes[0], "peak_prevalence", "Peak prevalence (share of the ward)", "a"),
        (axes[1], "peak_time", "Day of the peak", "b"),
    ):
        values = table.pivot(index="infectious_days", columns="r0", values=column)
        step_r0, step_infectious = r0[1] - r0[0], infectious[1] - infectious[0]
        extent = (
            r0[0] - step_r0 / 2,
            r0[-1] + step_r0 / 2,
            infectious[0] - step_infectious / 2,
            infectious[-1] + step_infectious / 2,
        )
        mesh = ax.imshow(
            values.loc[infectious, r0].to_numpy(),
            origin="lower",
            extent=extent,
            aspect="auto",
            cmap="viridis",
            interpolation="nearest",
        )
        ax.plot(
            parameters.R0.default,
            parameters.INFECTIOUS_PERIOD.default,
            marker="+",
            color="white",
            markersize=8,
        )
        figure.colorbar(mesh, ax=ax, label=label)
        ax.set_xlabel("$R_0$")
        ax.set_ylabel("Infectious period (days)")
        ax.set_title(letter, loc="left", fontweight="bold")
    return save_figure(figure, path)


def main(argv: list[str] | None = None) -> int:
    """Run experiment 5 from the command line and write its tables and figures."""
    parser = argparse.ArgumentParser(description="Experiment 5: parameter sensitivity")
    parser.add_argument("--contacts", type=Path, default=DEFAULT_CONTACTS_PATH)
    parser.add_argument("--results-root", type=Path, default=RESULTS_ROOT)
    parser.add_argument("--figures-root", type=Path, default=FIGURES_ROOT)
    parser.add_argument("--fast", action="store_true", help="few runs, for checks")
    args = parser.parse_args(argv)

    config = ExperimentConfig.FAST if args.fast else ExperimentConfig.FULL
    tables = run(load_network(path=args.contacts), config)
    out = results_dir(NAME, args.results_root)
    for name, table in tables.items():
        table.to_csv(out / f"{name}.csv", index=False, float_format="%.6g")
    figures = figures_dir(args.figures_root)
    plot_oat(tables["oat"], figures / "exp5_oat.pdf")
    plot_ode_map(tables["ode_map"], figures / "exp5_ode_map.pdf")
    network_rows = tables["oat"].query("model == 'network'")
    print(network_rows.round(4).to_string(index=False))
    print(f"tables: {out}\nfigures: {figures}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

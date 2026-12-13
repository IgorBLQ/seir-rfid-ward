"""Experiment 2: which roles spread influenza the most in the simulated ward.

Uses the infection events (who infected whom) of a Monte Carlo batch with the calibrated
parameters and the index case drawn from everyone, then repeats the batch with the index case
drawn only from one role at a time.

Run with ``uv run python -m seir_ward.experiments.exp2_spreaders_by_role``.
"""

import argparse
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.axes import Axes

from seir_ward.data import DEFAULT_CONTACTS_PATH
from seir_ward.experiments.common import (
    FIGURES_ROOT,
    RESULTS_ROOT,
    ExperimentConfig,
    calibrated_params,
    figures_dir,
    load_network,
    results_dir,
)
from seir_ward.montecarlo import describe, run_monte_carlo, summarise
from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import NO_INFECTOR
from seir_ward.plotting import ROLE_COLORS, paper_figure, save_figure, use_paper_style

NAME = "exp2"
ROLE_ORDER = ("NUR", "MED", "ADM", "PAT")
N_BOOTSTRAP = 2000


def role_of(network: TemporalNetwork) -> dict[int, str]:
    """Role of every person, keyed by person id."""
    return dict(zip(network.node_ids.tolist(), network.roles, strict=True))


def infections_by_role(
    events_by_run: Sequence[pd.DataFrame], roles: Mapping[int, str]
) -> pd.DataFrame:
    """People infected and secondary cases they caused, per run and role.

    Every infectee counts as infected, the index case included; every event with an infector
    counts as one secondary case of the infector's role. Returns one row per run and role, with
    zeros where a role had no infection.
    """
    rows = []
    for run, events in enumerate(events_by_run):
        infected = events["infectee"].map(roles).value_counts()
        caused = events.loc[events["infector"] != NO_INFECTOR, "infector"].map(roles)
        secondary = caused.value_counts()
        for role in ROLE_ORDER:
            rows.append(
                {
                    "run": run,
                    "role": role,
                    "infected": int(infected.get(role, 0)),
                    "secondary": int(secondary.get(role, 0)),
                }
            )
    return pd.DataFrame(rows)


def secondary_by_role(table: pd.DataFrame, n_bootstrap: int, seed: int) -> pd.DataFrame:
    """Mean secondary cases per infected person of each role, with a 95 % bootstrap interval.

    The mean pools all runs (secondary cases over infected people). The interval resamples whole
    runs with replacement, so infections that happen in the same outbreak stay together.
    """
    infected = table.pivot(index="run", columns="role", values="infected")[list(ROLE_ORDER)]
    secondary = table.pivot(index="run", columns="role", values="secondary")[list(ROLE_ORDER)]
    infected_np = infected.to_numpy(dtype=float)
    secondary_np = secondary.to_numpy(dtype=float)
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(infected_np), size=(n_bootstrap, len(infected_np)))
    with np.errstate(invalid="ignore", divide="ignore"):
        boot = secondary_np[picks].sum(axis=1) / infected_np[picks].sum(axis=1)
        mean = secondary_np.sum(axis=0) / infected_np.sum(axis=0)
    low = np.full(len(ROLE_ORDER), np.nan)
    high = np.full(len(ROLE_ORDER), np.nan)
    for k in range(len(ROLE_ORDER)):
        finite = boot[:, k][np.isfinite(boot[:, k])]
        if finite.size:  # a role nobody of which was ever infected has no interval
            low[k], high[k] = np.quantile(finite, [0.025, 0.975])
    return pd.DataFrame(
        {
            "role": ROLE_ORDER,
            "infected": infected_np.sum(axis=0).astype(int),
            "secondary": secondary_np.sum(axis=0).astype(int),
            "mean": mean,
            "q2.5": low,
            "q97.5": high,
        }
    )


def role_matrix(events_by_run: Sequence[pd.DataFrame], roles: Mapping[int, str]) -> pd.DataFrame:
    """Infections from role A (rows) to role B (columns) per infected person of role A.

    Each row sums to the mean number of secondary cases of role A, so the matrix splits that
    number by the role of the people infected.
    """
    counts = pd.DataFrame(0.0, index=list(ROLE_ORDER), columns=list(ROLE_ORDER))
    infected = pd.Series(0, index=list(ROLE_ORDER))
    for events in events_by_run:
        infected = infected.add(events["infectee"].map(roles).value_counts(), fill_value=0)
        caused = events[events["infector"] != NO_INFECTOR]
        pairs = pd.crosstab(caused["infector"].map(roles), caused["infectee"].map(roles))
        counts = counts.add(pairs, fill_value=0)
    counts = counts.reindex(index=list(ROLE_ORDER), columns=list(ROLE_ORDER), fill_value=0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        matrix = counts.div(infected.reindex(list(ROLE_ORDER)), axis=0)
    matrix.index.name = "infector_role"
    matrix.columns.name = "infectee_role"
    return matrix


def run(network: TemporalNetwork, config: ExperimentConfig) -> dict[str, pd.DataFrame]:
    """Compute the tables ``secondary_by_role``, ``role_matrix`` and ``index_role``."""
    params = calibrated_params(network)
    roles = role_of(network)
    results = run_monte_carlo(
        network,
        params,
        config.n_runs,
        config.seed,
        max_days=config.max_days,
        workers=config.workers,
    )
    events = [result.events for result in results]
    secondary = secondary_by_role(infections_by_role(events, roles), N_BOOTSTRAP, config.seed)
    matrix = role_matrix(events, roles).reset_index()

    rows = []
    for role in ROLE_ORDER:
        candidates = [k for k, r in enumerate(network.roles) if r == role]
        if not candidates:
            continue
        batch = run_monte_carlo(
            network,
            params,
            config.n_runs,
            config.seed,
            max_days=config.max_days,
            index_candidates=candidates,
            workers=config.workers,
        )
        table = summarise(batch)
        stats = describe(table)
        large = int(table["large_outbreak"].sum())
        low, high = wilson_interval(large, config.n_runs)
        rows.append(
            {
                "index_role": role,
                "people": len(candidates),
                "final_size_mean": stats.loc["final_size", "mean"],
                "final_size_q97.5": stats.loc["final_size", "q97.5"],
                "secondary_cases_mean": stats.loc["secondary_cases", "mean"],
                "large_outbreak_probability": large / config.n_runs,
                "large_q2.5": low,
                "large_q97.5": high,
                "n_runs": config.n_runs,
            }
        )
    return {"secondary_by_role": secondary, "role_matrix": matrix, "index_role": pd.DataFrame(rows)}


def wilson_interval(successes: int, trials: int, z: float = 1.959964) -> tuple[float, float]:
    """95 % Wilson score interval for a binomial proportion."""
    if trials < 1:
        raise ValueError("need at least one trial")
    p = successes / trials
    centre = (p + z**2 / (2 * trials)) / (1 + z**2 / trials)
    half = z * np.sqrt(p * (1 - p) / trials + z**2 / (4 * trials**2)) / (1 + z**2 / trials)
    return float(centre - half), float(centre + half)


def plot_role_matrix(matrix: pd.DataFrame, path: Path) -> Path:
    """Heatmap of the role-to-role matrix with the value in each cell."""
    use_paper_style()
    figure = paper_figure(columns=1, height_in=2.6)
    ax = figure.add_subplot()
    values = matrix.set_index("infector_role")[list(ROLE_ORDER)].to_numpy(dtype=float)
    image = ax.imshow(np.nan_to_num(values), cmap="Blues", vmin=0)
    top = np.nanmax(values) if np.isfinite(values).any() else 0.0
    for (row, column), value in np.ndenumerate(values):
        text = "\N{EN DASH}" if np.isnan(value) else f"{value:.2f}"
        dark = np.isfinite(value) and top > 0 and value > 0.6 * top
        ax.text(
            column,
            row,
            text,
            ha="center",
            va="center",
            fontsize=7,
            color="white" if dark else "black",
        )
    ax.set_xticks(range(len(ROLE_ORDER)), ROLE_ORDER)
    ax.set_yticks(range(len(ROLE_ORDER)), ROLE_ORDER)
    ax.set_xlabel("Role of the person infected")
    ax.set_ylabel("Role of the infector")
    ax.spines[:].set_visible(False)
    figure.colorbar(image, ax=ax, label="Infections per infected person")
    return save_figure(figure, path)


def plot_index_role(tables: dict[str, pd.DataFrame], path: Path) -> Path:
    """a: secondary cases per infected person by role; b: large outbreaks by index-case role."""
    use_paper_style()
    figure = paper_figure(columns=2, height_in=2.2)
    left, right = figure.subplots(1, 2)

    secondary = tables["secondary_by_role"].set_index("role").reindex(list(ROLE_ORDER))
    _bars(left, secondary["mean"], secondary["q2.5"], secondary["q97.5"])
    left.set_ylabel("Secondary cases per case")

    index = tables["index_role"].set_index("index_role").reindex(list(ROLE_ORDER))
    _bars(right, index["large_outbreak_probability"], index["large_q2.5"], index["large_q97.5"])
    right.set_ylabel("Probability of a large outbreak")
    right.set_xlabel("Role of the index case")
    left.set_xlabel("Role of the infector")
    for ax, letter in ((left, "a"), (right, "b")):
        ax.set_title(letter, loc="left", fontweight="bold")
    return save_figure(figure, path)


def _bars(ax: Axes, mean: pd.Series, low: pd.Series, high: pd.Series) -> None:
    positions = np.arange(len(ROLE_ORDER))
    heights = mean.fillna(0).to_numpy(dtype=float)
    errors = np.vstack(
        [
            heights - low.fillna(0).to_numpy(dtype=float),
            high.fillna(0).to_numpy(dtype=float) - heights,
        ]
    )
    ax.bar(positions, heights, color=[ROLE_COLORS[role] for role in ROLE_ORDER])
    ax.errorbar(
        positions,
        heights,
        yerr=np.clip(errors, 0, None),
        fmt="none",
        color="black",
        capsize=2,
        linewidth=0.8,
    )
    ax.set_xticks(positions, ROLE_ORDER)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Experiment 2: spreaders by role")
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
    plot_role_matrix(tables["role_matrix"], figures / "exp2_role_matrix.pdf")
    plot_index_role(tables, figures / "exp2_index_role.pdf")
    for name, table in tables.items():
        print(f"\n{name}\n{table.round(4).to_string(index=False)}")
    print(f"\ntables: {out}\nfigures: {figures}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

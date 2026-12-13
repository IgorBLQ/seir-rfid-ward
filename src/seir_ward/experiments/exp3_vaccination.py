"""Experiment 3: vaccination strategies that use the same number of doses.

Assumption: the vaccine gives perfect protection, so vaccinated people start in R and never
take part in transmission. Real influenza vaccines protect only part of the people vaccinated;
an efficacy parameter is outside the scope of this experiment, so the reductions it reports are an
upper bound for each strategy.

Strategies choose exactly ``k`` people:

* ``nurses``: ``k`` nurses at random. If ``k`` exceeds the number of nurses, the remaining doses
  go to other staff at random, then to patients.
* ``random``: ``k`` people at random.
* ``degree``: the ``k`` people with the most distinct contacts.
* ``strength``: the ``k`` people with the longest total contact time.

Ties are broken at random. Strategies with a random part are drawn again for every group of
runs, so the result averages over many choices of people.

Run with ``uv run python -m seir_ward.experiments.exp3_vaccination``.
"""

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.typing import NDArray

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
from seir_ward.montecarlo import run_monte_carlo, summarise, wilson_interval
from seir_ward.network import TemporalNetwork
from seir_ward.plotting import ROLE_COLORS, paper_figure, save_figure, use_paper_style

NAME = "exp3"
DOSES = (0, 5, 10, 15, 20)
STAFF_ROLES = ("NUR", "MED", "ADM")
N_SETS = 20
"""Number of groups of runs; each group draws its own set of vaccinated people."""
N_BOOTSTRAP = 2000

Strategy = Callable[[TemporalNetwork, int, np.random.Generator], frozenset[int]]
STRATEGY_COLORS = {
    "random": "#999999",
    "nurses": ROLE_COLORS["NUR"],
    "degree": "#E69F00",
    "strength": "#000000",
}


def degree_and_strength(
    network: TemporalNetwork,
) -> tuple[NDArray[np.int64], NDArray[np.int64]]:
    """Distinct partners and contact windows of every person, in node order."""
    n = network.n_nodes
    pairs = np.unique(np.column_stack([network.pair_i, network.pair_j]), axis=0)
    degree = np.bincount(pairs.ravel(), minlength=n).astype(np.int64)
    windows = np.bincount(network.pair_i, minlength=n) + np.bincount(network.pair_j, minlength=n)
    return degree, windows.astype(np.int64)


def _check(network: TemporalNetwork, k: int) -> None:
    if not 0 <= k <= network.n_nodes:
        raise ValueError(f"k must be between 0 and {network.n_nodes}, got {k}")


def _top(values: NDArray[np.int64], k: int, rng: np.random.Generator) -> frozenset[int]:
    """The ``k`` largest values, ties broken at random."""
    order = rng.permutation(len(values))
    ranked = order[np.argsort(-values[order], kind="stable")]
    return frozenset(int(node) for node in ranked[:k])


def choose_random(network: TemporalNetwork, k: int, rng: np.random.Generator) -> frozenset[int]:
    """``k`` people at random."""
    _check(network, k)
    return frozenset(int(node) for node in rng.choice(network.n_nodes, size=k, replace=False))


def choose_nurses(network: TemporalNetwork, k: int, rng: np.random.Generator) -> frozenset[int]:
    """``k`` nurses at random; extra doses go to other staff, then to patients."""
    _check(network, k)
    roles = np.array(network.roles)
    chosen: list[int] = []
    for group in (roles == "NUR", np.isin(roles, STAFF_ROLES) & (roles != "NUR"), roles == "PAT"):
        nodes = rng.permutation(np.flatnonzero(group))
        chosen.extend(int(node) for node in nodes[: k - len(chosen)])
    return frozenset(chosen)


def choose_degree(network: TemporalNetwork, k: int, rng: np.random.Generator) -> frozenset[int]:
    """The ``k`` people with the most distinct contacts."""
    _check(network, k)
    return _top(degree_and_strength(network)[0], k, rng)


def choose_strength(network: TemporalNetwork, k: int, rng: np.random.Generator) -> frozenset[int]:
    """The ``k`` people with the longest total contact time."""
    _check(network, k)
    return _top(degree_and_strength(network)[1], k, rng)


STRATEGIES: dict[str, Strategy] = {
    "random": choose_random,
    "nurses": choose_nurses,
    "degree": choose_degree,
    "strength": choose_strength,
}


def bootstrap_mean(
    values: NDArray[np.float64], n_bootstrap: int, rng: np.random.Generator
) -> tuple[float, float]:
    """95 % bootstrap interval of the mean."""
    picks = rng.integers(0, len(values), size=(n_bootstrap, len(values)))
    low, high = np.quantile(values[picks].mean(axis=1), [0.025, 0.975])
    return float(low), float(high)


def run(network: TemporalNetwork, config: ExperimentConfig) -> dict[str, pd.DataFrame]:
    """Final size and large outbreaks for every strategy and number of doses.

    The runs are split into groups; each group draws its own vaccinated set and uses the same
    Monte Carlo seed for every strategy, so strategies are compared on the same random numbers.
    """
    params = calibrated_params(network)
    doses = [k for k in DOSES if k < network.n_nodes]
    n_sets = min(N_SETS, config.n_runs)
    runs_per_set = config.n_runs // n_sets
    rng = np.random.default_rng(config.seed)
    rows = []
    for k in doses:
        for strategy_index, (name, choose) in enumerate(STRATEGIES.items()):
            if k == 0 and strategy_index > 0:
                continue  # no doses: every strategy is the same reference
            final_sizes: list[float] = []
            large = 0
            for group in range(n_sets):
                choice_rng = np.random.default_rng([config.seed, strategy_index, k, group])
                vaccinated = choose(network, k, choice_rng)
                results = run_monte_carlo(
                    network,
                    params,
                    runs_per_set,
                    config.seed * N_SETS + group,
                    max_days=config.max_days,
                    vaccinated=vaccinated,
                    workers=config.workers,
                )
                table = summarise(results)
                final_sizes.extend(table["final_size"].tolist())
                large += int(table["large_outbreak"].sum())
            sizes = np.array(final_sizes)
            low, high = bootstrap_mean(sizes, N_BOOTSTRAP, rng)
            large_low, large_high = wilson_interval(large, len(sizes))
            rows.append(
                {
                    "strategy": "none" if k == 0 else name,
                    "doses": k,
                    "final_size_mean": float(sizes.mean()),
                    "final_size_q2.5": low,
                    "final_size_q97.5": high,
                    "large_outbreak_probability": large / len(sizes),
                    "large_q2.5": large_low,
                    "large_q97.5": large_high,
                    "n_runs": len(sizes),
                }
            )
    table = pd.DataFrame(rows)
    reference = table.loc[table["doses"] == 0].iloc[0]
    for column in ("final_size_mean", "large_outbreak_probability"):
        base = reference[column]
        reduction = 1 - table[column] / base if base > 0 else np.nan
        table[column.replace("_mean", "") + "_reduction"] = reduction
    return {"vaccination": table}


def plot(table: pd.DataFrame, path: Path) -> Path:
    """a: mean final size and b: probability of a large outbreak against doses, per strategy.

    The k = 0 reference starts every line; bands are 95 % intervals.
    """
    use_paper_style()
    figure = paper_figure(columns=2, height_in=2.3)
    size_ax, large_ax = figure.subplots(1, 2)
    reference = table[table["doses"] == 0]
    panels = (
        (size_ax, "final_size_mean", "final_size_q2.5", "final_size_q97.5", "Mean final size"),
        (
            large_ax,
            "large_outbreak_probability",
            "large_q2.5",
            "large_q97.5",
            "Probability of a large outbreak",
        ),
    )
    for name, color in STRATEGY_COLORS.items():
        rows = pd.concat([reference, table[table["strategy"] == name]]).sort_values("doses")
        for ax, mean, low, high, _ in panels:
            ax.fill_between(
                rows["doses"], rows[low], rows[high], color=color, alpha=0.15, linewidth=0
            )
            ax.plot(rows["doses"], rows[mean], color=color, marker="o", markersize=3, label=name)
    for (ax, *_, label), letter in zip(panels, "ab", strict=True):
        ax.set_xlabel("Doses")
        ax.set_ylabel(label)
        ax.set_ylim(bottom=0)
        ax.set_xticks(sorted(table["doses"].unique()))
        ax.set_title(letter, loc="left", fontweight="bold")
    size_ax.legend()
    return save_figure(figure, path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Experiment 3: vaccination strategies")
    parser.add_argument("--contacts", type=Path, default=DEFAULT_CONTACTS_PATH)
    parser.add_argument("--results-root", type=Path, default=RESULTS_ROOT)
    parser.add_argument("--figures-root", type=Path, default=FIGURES_ROOT)
    parser.add_argument("--fast", action="store_true", help="few runs, for checks")
    args = parser.parse_args(argv)

    config = ExperimentConfig.FAST if args.fast else ExperimentConfig.FULL
    table = run(load_network(path=args.contacts), config)["vaccination"]
    out = results_dir(NAME, args.results_root)
    table.to_csv(out / "vaccination.csv", index=False, float_format="%.6g")
    figure = plot(table, figures_dir(args.figures_root) / "exp3_vaccination.pdf")
    print(table.round(4).to_string(index=False))
    print(f"table: {out}\nfigure: {figure}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

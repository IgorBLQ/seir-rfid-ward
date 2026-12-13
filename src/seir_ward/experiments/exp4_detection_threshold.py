"""Experiment 4: how the sensor's contact-detection threshold shapes the simulated outbreak.

A stricter detector is emulated by discarding contact episodes shorter than a threshold
(``filter_by_min_duration``). The badges report a contact every 20 s, so 20 s keeps every
contact; 40 s, 60 s, 120 s and 300 s keep only longer encounters.

The per-window transmission probability is calibrated once, on the 20 s network, and kept fixed
for every threshold. The question is what a stricter sensor would hide from the model, not what
epidemic a recalibrated model would produce.

Effective reproduction number, measured from the infection events of each run:

* ``R_index``: number of people infected by the index case, averaged over runs. The index case
  is a random person who is not vaccinated, introduced at a random time of the recording.
* ``R_gen1``: number of people infected by the cases of the first generation (those infected by
  the index case), pooled over runs: their secondary cases over their number. Runs with no
  first generation do not contribute.

Both are intervals from 2000 bootstrap resamples of whole runs.

Run with ``uv run python -m seir_ward.experiments.exp4_detection_threshold``.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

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
from seir_ward.montecarlo import bootstrap_mean, run_monte_carlo, summarise, wilson_interval
from seir_ward.network import TemporalNetwork, degree_and_windows
from seir_ward.network_seir import NO_INFECTOR
from seir_ward.plotting import NETWORK_COLOR, ODE_COLOR, paper_figure, save_figure, use_paper_style

NAME = "exp4"
N_BOOTSTRAP = 2000


def contacts_kept(baseline: TemporalNetwork, network: TemporalNetwork) -> dict[str, float]:
    """Share of contact windows and of pairs of ``baseline`` still present in ``network``,
    and the mean number of distinct partners per person."""
    pairs = np.unique(np.column_stack([network.pair_i, network.pair_j]), axis=0)
    baseline_pairs = np.unique(np.column_stack([baseline.pair_i, baseline.pair_j]), axis=0)
    degree, _ = degree_and_windows(network)
    return {
        "windows_kept": len(network.pair_i) / len(baseline.pair_i),
        "pairs_kept": len(pairs) / len(baseline_pairs),
        "mean_degree": float(degree.mean()),
        "isolated_people": int((degree == 0).sum()),
    }


def generations(events: pd.DataFrame) -> tuple[int, int]:
    """Size of the first generation (the secondary cases of the index case) and the number of
    people the first generation infected, for one run."""
    index = events.loc[events["infector"] == NO_INFECTOR, "infectee"]
    if len(index) != 1:
        raise ValueError("each run must have exactly one index case")
    first = events.loc[events["infector"] == index.iloc[0], "infectee"]
    return len(first), int(events["infector"].isin(first).sum())


def effective_r(
    events_by_run: Sequence[pd.DataFrame], n_bootstrap: int, rng: np.random.Generator
) -> dict[str, float]:
    """``R_index`` and ``R_gen1`` (see the module docstring) with 95 % bootstrap intervals."""
    counts = np.array([generations(events) for events in events_by_run], dtype=float)
    first_size, first_secondary = counts.T
    low, high = bootstrap_mean(first_size, n_bootstrap, rng)
    picks = rng.integers(0, len(counts), size=(n_bootstrap, len(counts)))
    with np.errstate(invalid="ignore", divide="ignore"):
        boot = first_secondary[picks].sum(axis=1) / first_size[picks].sum(axis=1)
    finite = boot[np.isfinite(boot)]
    total = float(first_size.sum())
    gen1 = float(first_secondary.sum()) / total if total > 0 else float("nan")
    gen1_low = gen1_high = float("nan")
    if finite.size:
        gen1_low, gen1_high = (float(q) for q in np.quantile(finite, [0.025, 0.975]))
    return {
        "r_index": float(first_size.mean()),
        "r_index_q2.5": low,
        "r_index_q97.5": high,
        "r_gen1": gen1,
        "r_gen1_q2.5": gen1_low,
        "r_gen1_q97.5": gen1_high,
        "first_generation_cases": int(total),
    }


def run(network: TemporalNetwork, config: ExperimentConfig) -> dict[str, pd.DataFrame]:
    """One row per threshold of ``config``: contacts kept, outbreak measures and effective R.

    ``network`` is the baseline with every contact; each threshold filters it. Every threshold
    uses the probability calibrated on the baseline and the same Monte Carlo seed.
    """
    params = calibrated_params(network)
    rng = np.random.default_rng(config.seed)
    rows = []
    for threshold in config.thresholds_s:
        filtered = network.with_min_duration(threshold)
        results = run_monte_carlo(
            filtered,
            params,
            config.n_runs,
            config.seed,
            max_days=config.max_days,
            workers=config.workers,
        )
        table = summarise(results)
        sizes = table["final_size"].to_numpy(dtype=float)
        size_low, size_high = bootstrap_mean(sizes, N_BOOTSTRAP, rng)
        large = int(table["large_outbreak"].sum())
        large_low, large_high = wilson_interval(large, len(table))
        rows.append(
            {
                "threshold_s": threshold,
                **contacts_kept(network, filtered),
                "beta_window": params.beta_window,
                "final_size_mean": float(sizes.mean()),
                "final_size_q2.5": size_low,
                "final_size_q97.5": size_high,
                "large_outbreak_probability": large / len(table),
                "large_q2.5": large_low,
                "large_q97.5": large_high,
                "peak_prevalence_mean": float(table["peak_prevalence"].mean()),
                "peak_time_large_median": float(
                    table.loc[table["large_outbreak"], "peak_time"].median()
                )
                if large
                else np.nan,
                **effective_r([result.events for result in results], N_BOOTSTRAP, rng),
                "n_runs": len(table),
            }
        )
    return {"threshold": pd.DataFrame(rows)}


def plot(table: pd.DataFrame, path: Path) -> Path:
    """a: contacts kept, b: effective R and c: outbreak size against the threshold."""
    use_paper_style()
    figure = paper_figure(columns=2, height_in=2.2)
    figure.set_layout_engine("constrained")
    kept_ax, r_ax, size_ax = figure.subplots(1, 3)
    x = table["threshold_s"]

    kept_ax.plot(
        x,
        table["windows_kept"],
        color=NETWORK_COLOR,
        marker="o",
        markersize=3,
        label="Contact windows",
    )
    kept_ax.plot(x, table["pairs_kept"], color=ODE_COLOR, marker="s", markersize=3, label="Pairs")
    kept_ax.set_ylabel("Share kept")
    kept_ax.legend()

    for column, color, marker, label in (
        ("r_index", NETWORK_COLOR, "o", "Index case"),
        ("r_gen1", ODE_COLOR, "s", "First generation"),
    ):
        r_ax.fill_between(
            x,
            table[f"{column}_q2.5"],
            table[f"{column}_q97.5"],
            color=color,
            alpha=0.2,
            linewidth=0,
        )
        r_ax.plot(x, table[column], color=color, marker=marker, markersize=3, label=label)
    r_ax.axhline(1, color="grey", linewidth=0.8, linestyle=":")
    r_ax.set_ylabel("Effective R")
    r_ax.legend(loc="lower left")

    for mean, low, high, color, marker, label in (
        (
            "final_size_mean",
            "final_size_q2.5",
            "final_size_q97.5",
            NETWORK_COLOR,
            "o",
            "Mean final size",
        ),
        (
            "large_outbreak_probability",
            "large_q2.5",
            "large_q97.5",
            ODE_COLOR,
            "s",
            "Large outbreak",
        ),
    ):
        size_ax.fill_between(x, table[low], table[high], color=color, alpha=0.2, linewidth=0)
        size_ax.plot(x, table[mean], color=color, marker=marker, markersize=3, label=label)
    size_ax.set_ylabel("Share or probability")
    size_ax.legend()

    for ax, letter in zip((kept_ax, r_ax, size_ax), "abc", strict=True):
        ax.set_xscale("log")
        ax.set_xticks(list(x), [str(t) for t in x])
        ax.minorticks_off()
        ax.set_xlabel("Detection threshold (s)")
        ax.set_ylim(bottom=0)
        ax.set_title(letter, loc="left", fontweight="bold")
    return save_figure(figure, path)


def main(argv: list[str] | None = None) -> int:
    """Run experiment 4 from the command line and write its table and figure."""
    parser = argparse.ArgumentParser(description="Experiment 4: detection threshold")
    parser.add_argument("--contacts", type=Path, default=DEFAULT_CONTACTS_PATH)
    parser.add_argument("--results-root", type=Path, default=RESULTS_ROOT)
    parser.add_argument("--figures-root", type=Path, default=FIGURES_ROOT)
    parser.add_argument("--fast", action="store_true", help="few runs, for checks")
    args = parser.parse_args(argv)

    config = ExperimentConfig.FAST if args.fast else ExperimentConfig.FULL
    table = run(load_network(path=args.contacts), config)["threshold"]
    out = results_dir(NAME, args.results_root)
    table.to_csv(out / "threshold.csv", index=False, float_format="%.6g")
    figure = plot(table, figures_dir(args.figures_root) / "exp4_threshold.pdf")
    print(table.round(4).to_string(index=False))
    print(f"table: {out}\nfigure: {figure}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

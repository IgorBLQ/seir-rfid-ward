"""Figures for the paper.

Figures are built with ``matplotlib.figure.Figure`` directly, without pyplot, so they work
with any backend and do not keep global state. PDF output omits the creation date, so the same
data always gives the same file.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Literal

import matplotlib as mpl
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.typing import RcKeyType
from numpy.typing import ArrayLike, NDArray

from seir_ward.network_seir import NetworkSEIRResult

# Okabe-Ito colour-blind-safe palette; each role keeps its colour in every figure.
ROLE_COLORS = {"NUR": "#0072B2", "MED": "#D55E00", "ADM": "#009E73", "PAT": "#CC79A7"}
ODE_COLOR = "#000000"
NETWORK_COLOR = "#56B4E9"

# Figure widths of the journal: one column (89 mm) or two columns (183 mm), in inches.
COLUMN_WIDTH_IN = {1: 89 / 25.4, 2: 183 / 25.4}

PAPER_STYLE: dict[RcKeyType, float | bool] = {
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "legend.frameon": False,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "lines.linewidth": 1.2,
    "pdf.fonttype": 42,
}


def use_paper_style() -> None:
    """Apply the font sizes and axes style used by every figure of the paper."""
    mpl.rcParams.update(PAPER_STYLE)


def paper_figure(columns: Literal[1, 2] = 1, height_in: float = 2.4) -> Figure:
    """Empty figure one or two journal columns wide."""
    return Figure(figsize=(COLUMN_WIDTH_IN[columns], height_in))


def save_figure(figure: Figure, path: str | Path) -> Path:
    """Save the figure (format from the extension), creating the folder if needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = {"CreationDate": None} if path.suffix == ".pdf" else None
    figure.savefig(path, bbox_inches="tight", metadata=metadata)
    return path


def plot_duration_ccdf(ax: Axes, durations: ArrayLike, thresholds: Sequence[int] = ()) -> None:
    """Complementary cumulative distribution of contact durations, on log-log axes.

    Each point gives the share of episodes lasting at least that long. Dashed vertical lines
    mark the detection thresholds.
    """
    values = np.sort(np.asarray(durations, dtype=float))
    if values.size == 0:
        raise ValueError("no durations to plot")
    unique, first_index = np.unique(values, return_index=True)
    share_at_least = 1 - first_index / values.size

    ax.step(unique, share_at_least, where="post", color="black", linewidth=1.2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Contact duration $d$ (s)")
    ax.set_ylabel("Share of contacts lasting at least $d$")
    for threshold in thresholds:
        ax.axvline(threshold, color="tab:red", linestyle="--", linewidth=0.8)
        ax.annotate(
            f"{threshold} s",
            xy=(threshold, 0),
            xycoords=("data", "axes fraction"),
            xytext=(2, 3),
            textcoords="offset points",
            rotation=90,
            verticalalignment="bottom",
            fontsize=7,
            color="tab:red",
        )


def _stack(results: Sequence[NetworkSEIRResult], compartment: str) -> NDArray[np.float64]:
    """Counts of one compartment for every run, padded with each run's last value."""
    length = max(len(result.times) for result in results)
    rows = np.empty((len(results), length))
    for k, result in enumerate(results):
        values = np.asarray(getattr(result, compartment), dtype=float)
        rows[k, : len(values)] = values
        rows[k, len(values) :] = values[-1]
    return rows


def plot_epidemic_band(
    ax: Axes,
    results: Sequence[NetworkSEIRResult],
    compartment: Literal["s", "e", "i", "r"] = "i",
    *,
    color: str = NETWORK_COLOR,
    label: str | None = None,
    as_fraction: bool = True,
) -> None:
    """Median over runs and its 95 % band for one compartment over time.

    Runs must share the same time step. Runs that end early keep their last value (the
    epidemic is over), so the band covers the longest run.
    """
    if not results:
        raise ValueError("no results to plot")
    longest = max(results, key=lambda result: len(result.times))
    step = np.diff(longest.times[:2])
    for result in results:
        if len(result.times) > 1 and not np.allclose(np.diff(result.times[:2]), step):
            raise ValueError("all runs must use the same time step")

    values = _stack(results, compartment)
    if as_fraction:
        values = values / results[0].n
    low, median, high = np.quantile(values, [0.025, 0.5, 0.975], axis=0)
    ax.fill_between(longest.times, low, high, color=color, alpha=0.3, linewidth=0)
    ax.plot(longest.times, median, color=color, label=label)
    ax.set_xlabel("Time (days)")
    ax.set_ylabel(f"Share of the ward in {compartment.upper()}" if as_fraction else "People")

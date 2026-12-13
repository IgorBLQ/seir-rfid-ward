"""Figures for the paper.

Figures are built with ``matplotlib.figure.Figure`` directly, without pyplot, so they work
with any backend and do not keep global state. PDF output omits the creation date, so the same
data always gives the same file.
"""

from collections.abc import Sequence
from pathlib import Path

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from numpy.typing import ArrayLike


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

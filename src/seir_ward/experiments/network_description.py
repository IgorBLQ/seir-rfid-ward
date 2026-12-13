"""Description of the contact network: statistics and the distribution of contact durations.

Writes ``results/network/summary.csv`` (people per role, contact windows, episodes, pairs,
episode durations, degree, strength and the share of contact windows each detection threshold
keeps) and ``paper/figures/contact_durations.pdf``.

Run with ``uv run python -m seir_ward.experiments.network_description``.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from seir_ward.data import DEFAULT_CONTACTS_PATH, ROLES, load_contacts, node_roles
from seir_ward.experiments.common import FIGURES_ROOT, RESULTS_ROOT, figures_dir, results_dir
from seir_ward.network import (
    DETECTION_THRESHOLDS_S,
    contact_episodes,
    filter_by_min_duration,
    summary_stats,
)
from seir_ward.plotting import paper_figure, plot_duration_ccdf, save_figure, use_paper_style

NAME = "network"


def describe_contacts(contacts: pd.DataFrame) -> pd.DataFrame:
    """One row per statistic: ``quantity`` and ``value``."""
    roles = node_roles(contacts)
    stats = summary_stats(contacts, roles)
    rows: list[tuple[str, float]] = [("people", len(roles))]
    rows += [(f"people_{role}", stats.nodes_per_role.get(role, 0)) for role in ROLES]
    rows += [
        ("contact_windows", stats.n_windows),
        ("episodes", stats.n_episodes),
        ("pairs", stats.n_pairs),
        ("episode_mean_s", stats.mean_episode_s),
        ("episode_median_s", stats.median_episode_s),
        ("degree_mean", float(stats.degree.mean())),
        ("strength_mean_s", float(stats.strength.mean())),
        ("recording_days", (contacts["t"].max() - contacts["t"].min() + 20) / 86_400),
    ]
    for threshold in DETECTION_THRESHOLDS_S:
        kept = len(filter_by_min_duration(contacts, threshold)) / len(contacts)
        rows.append((f"windows_kept_{threshold}s", kept))
    return pd.DataFrame(rows, columns=["quantity", "value"])


def plot(contacts: pd.DataFrame, path: Path) -> Path:
    """Complementary cumulative distribution of episode durations with the thresholds marked."""
    use_paper_style()
    figure = paper_figure(columns=1, height_in=2.6)
    figure.set_layout_engine("constrained")
    durations = contact_episodes(contacts)["duration"]
    plot_duration_ccdf(figure.add_subplot(), durations, DETECTION_THRESHOLDS_S)
    return save_figure(figure, path)


def main(argv: list[str] | None = None) -> int:
    """Describe the contact network from the command line: statistics and figure."""
    parser = argparse.ArgumentParser(description="Description of the contact network")
    parser.add_argument("--contacts", type=Path, default=DEFAULT_CONTACTS_PATH)
    parser.add_argument("--results-root", type=Path, default=RESULTS_ROOT)
    parser.add_argument("--figures-root", type=Path, default=FIGURES_ROOT)
    parser.add_argument("--fast", action="store_true", help="accepted for a uniform interface")
    args = parser.parse_args(argv)

    contacts = load_contacts(args.contacts)
    table = describe_contacts(contacts)
    out = results_dir(NAME, args.results_root)
    table.to_csv(out / "summary.csv", index=False, float_format="%.6g")
    figure = plot(contacts, figures_dir(args.figures_root) / "contact_durations.pdf")
    print(table.to_string(index=False))
    print(f"table: {out}\nfigure: {figure}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Plot the distribution of contact durations and print the network statistics.

Writes paper/figures/contact_durations.pdf with the tested detection thresholds marked, and
prints people per role, contact windows, episodes, pairs, episode durations and the share of
contact windows each threshold keeps.

Usage: python scripts/plot_contact_durations.py [--contacts FILE] [--output FILE]
"""

import argparse
import sys
from pathlib import Path

from matplotlib.figure import Figure

from seir_ward.data import DEFAULT_CONTACTS_PATH, load_contacts, node_roles
from seir_ward.network import (
    DETECTION_THRESHOLDS_S,
    contact_episodes,
    filter_by_min_duration,
    summary_stats,
)
from seir_ward.plotting import plot_duration_ccdf, save_figure

DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "paper" / "figures"
DEFAULT_OUTPUT = DEFAULT_OUTPUT / "contact_durations.pdf"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--contacts", type=Path, default=DEFAULT_CONTACTS_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    contacts = load_contacts(args.contacts)
    roles = node_roles(contacts)
    stats = summary_stats(contacts, roles)
    episodes = contact_episodes(contacts)

    figure = Figure(figsize=(3.4, 2.6))
    plot_duration_ccdf(figure.add_subplot(), episodes["duration"], DETECTION_THRESHOLDS_S)
    path = save_figure(figure, args.output)

    print(f"people per role: {stats.nodes_per_role} (total {len(roles)})")
    print(
        f"contact windows: {stats.n_windows}, episodes: {stats.n_episodes}, pairs: {stats.n_pairs}"
    )
    print(
        f"episode duration: mean {stats.mean_episode_s:.1f} s, "
        f"median {stats.median_episode_s:.0f} s"
    )
    print(f"degree: mean {stats.degree.mean():.1f}, strength: mean {stats.strength.mean():.0f} s")
    for threshold in DETECTION_THRESHOLDS_S:
        kept = len(filter_by_min_duration(contacts, threshold)) / len(contacts)
        print(f"threshold {threshold:>3} s keeps {kept:6.1%} of contact windows")
    print(f"figure: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

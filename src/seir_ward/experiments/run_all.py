"""Run the network description and the five experiments in order, writing every output.

Run with ``uv run python -m seir_ward.experiments.run_all [--fast]`` or ``make figures``.
"""

import argparse
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from seir_ward.data import DEFAULT_CONTACTS_PATH
from seir_ward.experiments import (
    exp1_ode_vs_network,
    exp2_spreaders_by_role,
    exp3_vaccination,
    exp4_detection_threshold,
    exp5_sensitivity,
    network_description,
)
from seir_ward.experiments.common import FIGURES_ROOT, RESULTS_ROOT

Step = tuple[str, Callable[[list[str] | None], int]]

STEPS: tuple[Step, ...] = (
    ("network description", network_description.main),
    ("exp1 ODE vs network", exp1_ode_vs_network.main),
    ("exp2 spreaders by role", exp2_spreaders_by_role.main),
    ("exp3 vaccination", exp3_vaccination.main),
    ("exp4 detection threshold", exp4_detection_threshold.main),
    ("exp5 parameter sensitivity", exp5_sensitivity.main),
)


def run_pipeline(
    contacts: Path,
    results_root: Path,
    figures_root: Path,
    *,
    fast: bool = False,
    steps: Sequence[Step] = STEPS,
) -> None:
    """Run every step with the same data and output folders; stop at the first failure."""
    arguments = [
        "--contacts",
        str(contacts),
        "--results-root",
        str(results_root),
        "--figures-root",
        str(figures_root),
    ]
    if fast:
        arguments.append("--fast")
    for name, step in steps:
        start = time.perf_counter()
        print(f"== {name}", flush=True)
        if step(arguments) != 0:
            raise RuntimeError(f"step failed: {name}")
        print(f"== {name}: {time.perf_counter() - start:.1f} s", flush=True)


def main(argv: list[str] | None = None) -> int:
    """Run every step of the pipeline from the command line; return 0 on success."""
    parser = argparse.ArgumentParser(description="Run every experiment")
    parser.add_argument("--contacts", type=Path, default=DEFAULT_CONTACTS_PATH)
    parser.add_argument("--results-root", type=Path, default=RESULTS_ROOT)
    parser.add_argument("--figures-root", type=Path, default=FIGURES_ROOT)
    parser.add_argument("--fast", action="store_true", help="few runs, for checks")
    args = parser.parse_args(argv)
    run_pipeline(args.contacts, args.results_root, args.figures_root, fast=args.fast)
    return 0


if __name__ == "__main__":
    sys.exit(main())

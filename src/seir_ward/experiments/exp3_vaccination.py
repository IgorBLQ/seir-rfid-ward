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

from collections.abc import Callable

import numpy as np
from numpy.typing import NDArray

from seir_ward.network import TemporalNetwork
from seir_ward.plotting import ROLE_COLORS

NAME = "exp3"
DOSES = (0, 5, 10, 15, 20)
STAFF_ROLES = ("NUR", "MED", "ADM")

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

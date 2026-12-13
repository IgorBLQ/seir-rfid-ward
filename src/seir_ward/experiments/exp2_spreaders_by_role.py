"""Experiment 2: which roles spread influenza the most in the simulated ward.

Uses the infection events (who infected whom) of a Monte Carlo batch with the calibrated
parameters and the index case drawn from everyone, then repeats the batch with the index case
drawn only from one role at a time.

Run with ``uv run python -m seir_ward.experiments.exp2_spreaders_by_role``.
"""

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd

from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import NO_INFECTOR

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

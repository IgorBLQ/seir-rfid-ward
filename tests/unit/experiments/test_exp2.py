"""Experiment 2 (spreaders by role): hand-made events and the fixture network."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from seir_ward.experiments import exp2_spreaders_by_role as exp2
from seir_ward.experiments.common import ExperimentConfig, calibrated_params, load_network
from seir_ward.montecarlo import run_monte_carlo
from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import NO_INFECTOR
from tests.conftest import MINI_CONTACTS

ROLES = {1: "NUR", 2: "NUR", 3: "MED", 4: "PAT", 5: "PAT", 6: "ADM"}


def events(pairs: list[tuple[int, int]]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": np.arange(len(pairs), dtype=float),
            "infector": [a for a, _ in pairs],
            "infectee": [b for _, b in pairs],
        }
    )


# Run 0: nurse 1 is the index and infects nurse 2 and patient 4; nurse 2 infects doctor 3.
# Run 1: patient 5 is the index and infects nurse 1.
RUNS = [
    events([(NO_INFECTOR, 1), (1, 2), (1, 4), (2, 3)]),
    events([(NO_INFECTOR, 5), (5, 1)]),
]


def test_infections_by_role_counts_per_run() -> None:
    table = exp2.infections_by_role(RUNS, ROLES).set_index(["run", "role"])

    assert table.loc[(0, "NUR"), "infected"] == 2
    assert table.loc[(0, "NUR"), "secondary"] == 3
    assert table.loc[(0, "MED"), "infected"] == 1
    assert table.loc[(0, "MED"), "secondary"] == 0
    assert table.loc[(1, "PAT"), "infected"] == 1
    assert table.loc[(1, "PAT"), "secondary"] == 1
    assert table.loc[(1, "ADM"), "infected"] == 0
    assert len(table) == 2 * len(exp2.ROLE_ORDER)


def test_secondary_by_role_pools_runs() -> None:
    table = exp2.infections_by_role(RUNS, ROLES)

    result = exp2.secondary_by_role(table, n_bootstrap=200, seed=0).set_index("role")

    # Nurses: 3 infected (1, 2 in run 0; 1 in run 1) caused 3 cases.
    assert result.loc["NUR", "infected"] == 3
    assert result.loc["NUR", "mean"] == pytest.approx(1.0)
    # Patients: 2 infected (4 and 5) caused 1 case.
    assert result.loc["PAT", "mean"] == pytest.approx(0.5)
    assert result["mean"].isna().loc["ADM"]
    nurses = result.loc["NUR", ["q2.5", "mean", "q97.5"]].to_numpy(dtype=float)
    assert nurses[0] <= nurses[1] <= nurses[2]


def test_role_matrix_rows_sum_to_secondary_cases() -> None:
    matrix = exp2.role_matrix(RUNS, ROLES)

    assert matrix.loc["NUR", "NUR"] == pytest.approx(1 / 3)
    assert matrix.loc["NUR", "MED"] == pytest.approx(1 / 3)
    assert matrix.loc["NUR", "PAT"] == pytest.approx(1 / 3)
    assert matrix.loc["PAT", "NUR"] == pytest.approx(1 / 2)
    assert matrix.loc["MED"].sum() == 0
    assert matrix.loc["ADM"].isna().all()
    assert matrix.loc["NUR"].sum() == pytest.approx(1.0)


def test_wilson_interval() -> None:
    low, high = exp2.wilson_interval(50, 100)

    assert low == pytest.approx(0.4038, abs=1e-4)
    assert high == pytest.approx(0.5962, abs=1e-4)
    assert exp2.wilson_interval(0, 10)[0] == pytest.approx(0.0, abs=1e-12)
    with pytest.raises(ValueError, match="trial"):
        exp2.wilson_interval(0, 0)


def test_role_restricted_index_cases_have_the_role() -> None:
    network = load_network(path=MINI_CONTACTS)
    nurses = [k for k, role in enumerate(network.roles) if role == "NUR"]

    results = run_monte_carlo(
        network, calibrated_params(network), 15, 2, max_days=10, index_candidates=nurses
    )

    roles = exp2.role_of(network)
    assert {roles[int(result.events["infectee"].iloc[0])] for result in results} == {"NUR"}


def test_run_and_main_on_the_fixture(tmp_path: Path) -> None:
    tables = exp2.run(load_network(path=MINI_CONTACTS), ExperimentConfig.FAST)

    assert set(tables) == {"secondary_by_role", "role_matrix", "index_role"}
    assert list(tables["index_role"]["index_role"]) == list(exp2.ROLE_ORDER)
    assert (tables["index_role"]["n_runs"] == ExperimentConfig.FAST.n_runs).all()

    arguments = [
        "--contacts",
        str(MINI_CONTACTS),
        "--fast",
        "--results-root",
        str(tmp_path / "results"),
        "--figures-root",
        str(tmp_path / "figures"),
    ]
    assert exp2.main(arguments) == 0
    for name in tables:
        assert (tmp_path / "results" / "exp2" / f"{name}.csv").is_file()
    for name in ("exp2_role_matrix", "exp2_index_role"):
        assert (tmp_path / "figures" / f"{name}.pdf").read_bytes().startswith(b"%PDF")


def test_plots_handle_empty_rows(tmp_path: Path) -> None:
    matrix = exp2.role_matrix(RUNS, ROLES).reset_index()

    assert exp2.plot_role_matrix(matrix, tmp_path / "m.pdf").is_file()


def test_roles_absent_from_the_network_are_skipped(contacts: pd.DataFrame) -> None:
    without_admin = contacts[(contacts["role_i"] != "ADM") & (contacts["role_j"] != "ADM")]
    network = TemporalNetwork.from_contacts(without_admin)
    config = ExperimentConfig(n_runs=3, seed=0, max_days=5.0, thresholds_s=(20,), workers=1)

    tables = exp2.run(network, config)

    assert list(tables["index_role"]["index_role"]) == ["NUR", "MED", "PAT"]

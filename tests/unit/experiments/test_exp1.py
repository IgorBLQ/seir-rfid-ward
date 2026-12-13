"""Experiment 1 (ODE versus network) on the fixture network with the fast preset."""

from pathlib import Path

import pandas as pd
import pytest

from seir_ward import montecarlo
from seir_ward.experiments import exp1_ode_vs_network as exp1
from seir_ward.experiments.common import ExperimentConfig, load_network
from seir_ward.ode_seir import SEIRParams, epidemic_summary, simulate_seir
from tests.conftest import MINI_CONTACTS

CONFIG = ExperimentConfig.FAST


@pytest.fixture(scope="module")
def tables() -> dict[str, pd.DataFrame]:
    return exp1.run(load_network(path=MINI_CONTACTS), CONFIG)


def test_returns_the_expected_tables(tables: dict[str, pd.DataFrame]) -> None:
    assert set(tables) == {"calibration", "summary", "curves", "final_sizes"}
    assert list(tables["summary"].columns) == [
        "measure",
        "model",
        "subset",
        "mean",
        "median",
        "q2.5",
        "q97.5",
        "n_runs",
    ]
    assert len(tables["final_sizes"]) == CONFIG.n_runs
    assert len(tables["curves"]) == int(CONFIG.max_days) + 1


def test_ode_rows_match_epidemic_summary(tables: dict[str, pd.DataFrame]) -> None:
    trajectory = simulate_seir(SEIRParams.default(), 8, i0=1, days=CONFIG.max_days, h=0.1)
    expected = epidemic_summary(trajectory)

    ode = tables["summary"].query("model == 'ode'").set_index("measure")["mean"]
    assert ode["final_size"] == pytest.approx(expected.final_size)
    assert ode["peak_prevalence"] == pytest.approx(expected.peak_prevalence)
    assert ode["peak_time"] == pytest.approx(expected.peak_time)


def test_both_models_share_r0_and_periods(tables: dict[str, pd.DataFrame]) -> None:
    calibration = tables["calibration"].set_index("quantity")["value"]

    assert calibration["ode_beta_per_day"] == pytest.approx(
        calibration["r0"] / calibration["infectious_days"]
    )
    assert 0 < calibration["beta_window"] < 1


def test_large_outbreak_rows_use_only_large_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    # With 8 people one case is already 12.5 %, so raise the cut-off to split the runs.
    monkeypatch.setattr(montecarlo, "LARGE_OUTBREAK_FRACTION", 0.3)
    config = ExperimentConfig(n_runs=30, seed=3, max_days=30.0, thresholds_s=(20,), workers=1)

    tables = exp1.run(load_network(path=MINI_CONTACTS), config)

    sizes = tables["final_sizes"]
    large = sizes.loc[sizes["final_size"] > 0.3, "final_size"]
    assert 0 < len(large) < len(sizes)
    row = tables["summary"].query("model == 'network' and subset == 'large'").set_index("measure")
    assert row.loc["final_size", "n_runs"] == len(large)
    assert row.loc["final_size", "median"] == pytest.approx(large.median())
    probability = tables["summary"].query("measure == 'large_outbreak_probability'")["mean"].item()
    assert probability == pytest.approx(len(large) / len(sizes))


def test_main_writes_tables_and_figure(tmp_path: Path) -> None:
    arguments = [
        "--contacts",
        str(MINI_CONTACTS),
        "--fast",
        "--results-root",
        str(tmp_path / "results"),
        "--figures-root",
        str(tmp_path / "figures"),
    ]

    assert exp1.main(arguments) == 0

    for name in ("calibration", "summary", "curves", "final_sizes"):
        assert (tmp_path / "results" / "exp1" / f"{name}.csv").stat().st_size > 0
    assert (tmp_path / "figures" / "exp1_ode_vs_network.pdf").read_bytes().startswith(b"%PDF")


def test_without_large_outbreaks_only_all_runs_are_reported(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(montecarlo, "LARGE_OUTBREAK_FRACTION", 1.0)

    tables = exp1.run(load_network(path=MINI_CONTACTS), CONFIG)

    assert set(tables["summary"]["subset"]) == {"deterministic", "all"}
    assert not any(str(column).startswith("network_large") for column in tables["curves"])
    assert exp1.plot(tables, tmp_path / "exp1.pdf").is_file()

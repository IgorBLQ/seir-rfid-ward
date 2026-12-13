"""Experiment 5 (parameter sensitivity): grids, monotonicity and the fixture network."""

from pathlib import Path

import numpy as np
import pytest

from seir_ward import parameters
from seir_ward.experiments import exp5_sensitivity as exp5
from seir_ward.experiments.common import ExperimentConfig, load_network
from seir_ward.montecarlo import calibrate_beta_window
from tests.conftest import MINI_CONTACTS


@pytest.mark.parametrize("parameter", parameters.ALL_PARAMETERS, ids=lambda p: p.symbol)
@pytest.mark.parametrize("points", [2, 5, 41])
def test_grid_spans_exactly_the_documented_range(
    parameter: parameters.Parameter, points: int
) -> None:
    values = exp5.grid(parameter, points)

    assert len(values) == points
    assert values[0] == parameter.low
    assert values[-1] == parameter.high
    assert np.all(np.diff(values) > 0)


def test_grid_needs_two_points() -> None:
    with pytest.raises(ValueError, match="two points"):
        exp5.grid(parameters.R0, 1)


def test_every_documented_parameter_is_swept() -> None:
    assert set(exp5.SWEPT.values()) == set(parameters.ALL_PARAMETERS)
    assert exp5.defaults() == {"r0": 1.28, "latent_days": 1.0, "infectious_days": 4.8}


def test_ode_final_size_grows_with_r0_only() -> None:
    sweeps = exp5.ode_sweeps(75, 365.0)

    by_r0 = sweeps.query("parameter == 'r0'")["final_size"].to_numpy()
    assert np.all(np.diff(by_r0) >= 0)
    assert by_r0[-1] > by_r0[0]
    for key in ("latent_days", "infectious_days"):
        others = sweeps.loc[sweeps["parameter"] == key, "final_size"].to_numpy()
        np.testing.assert_allclose(others, others[0], rtol=1e-3)


def test_network_sweeps_recalibrate_the_probability() -> None:
    network = load_network(path=MINI_CONTACTS)
    config = ExperimentConfig(n_runs=2, seed=0, max_days=5.0, thresholds_s=(20,), workers=1)

    table = exp5.network_sweeps(network, config)

    assert len(table) == 3 * exp5.NETWORK_POINTS
    r0_rows = table.query("parameter == 'r0'")
    expected = [calibrate_beta_window(network, r0, 4.8) for r0 in r0_rows["value"]]
    np.testing.assert_allclose(r0_rows["beta_window"], expected)
    latent = table.query("parameter == 'latent_days'")["beta_window"]
    assert latent.nunique() == 1


def test_run_and_main_on_the_fixture(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(exp5, "ODE_POINTS", 5)
    monkeypatch.setattr(exp5, "MAP_POINTS", 3)

    tables = exp5.run(load_network(path=MINI_CONTACTS), ExperimentConfig.FAST)

    assert set(tables) == {"oat", "ode_map"}
    assert set(tables["oat"]["model"]) == {"ode", "network"}
    assert len(tables["oat"]) == 3 * 5 + 3 * exp5.NETWORK_POINTS
    assert len(tables["ode_map"]) == 9
    assert tables["ode_map"]["r0"].min() == parameters.R0.low
    assert tables["ode_map"]["infectious_days"].max() == parameters.INFECTIOUS_PERIOD.high

    arguments = [
        "--contacts",
        str(MINI_CONTACTS),
        "--fast",
        "--results-root",
        str(tmp_path / "results"),
        "--figures-root",
        str(tmp_path / "figures"),
    ]
    assert exp5.main(arguments) == 0
    for name in ("oat", "ode_map"):
        assert (tmp_path / "results" / "exp5" / f"{name}.csv").is_file()
    for name in ("exp5_oat", "exp5_ode_map"):
        assert (tmp_path / "figures" / f"{name}.pdf").read_bytes().startswith(b"%PDF")

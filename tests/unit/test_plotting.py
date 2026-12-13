"""Tests for seir_ward.plotting and the contact-duration script (Agg backend, no display)."""

from pathlib import Path

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import plot_contact_durations
from seir_ward.data import load_contacts
from seir_ward.montecarlo import run_monte_carlo
from seir_ward.network import TemporalNetwork
from seir_ward.network_seir import NetworkSEIRParams, NetworkSEIRResult, simulate
from seir_ward.plotting import (
    ROLE_COLORS,
    paper_figure,
    plot_duration_ccdf,
    plot_epidemic_band,
    save_figure,
    use_paper_style,
)
from tests.conftest import MINI_CONTACTS


def test_ccdf_starts_at_one_and_decreases() -> None:
    figure = Figure()
    ax = figure.add_subplot()

    plot_duration_ccdf(ax, [20, 20, 40, 60, 60, 60], thresholds=(20, 40))

    x, y = ax.lines[0].get_data()
    assert np.asarray(x).tolist() == [20, 40, 60]
    assert np.asarray(y).tolist() == pytest.approx([1.0, 4 / 6, 3 / 6])
    assert len(ax.lines) == 3  # the curve and one line per threshold
    assert ax.get_xscale() == "log"


def test_ccdf_rejects_empty_input() -> None:
    with pytest.raises(ValueError, match="no durations"):
        plot_duration_ccdf(Figure().add_subplot(), [])


def test_save_figure_is_reproducible(tmp_path: Path) -> None:
    def draw(path: Path) -> bytes:
        figure = Figure()
        plot_duration_ccdf(figure.add_subplot(), [20, 40, 40, 120], (40,))
        return save_figure(figure, path).read_bytes()

    first = draw(tmp_path / "a" / "figure.pdf")
    second = draw(tmp_path / "b" / "figure.pdf")

    assert first == second
    assert first.startswith(b"%PDF")


def test_save_figure_png(tmp_path: Path) -> None:
    figure = Figure()
    figure.add_subplot().plot([0, 1], [0, 1])

    assert save_figure(figure, tmp_path / "line.png").read_bytes().startswith(b"\x89PNG")


def test_duration_script_on_fixture(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    output = tmp_path / "durations.pdf"

    assert (
        plot_contact_durations.main(["--contacts", str(MINI_CONTACTS), "--output", str(output)])
        == 0
    )

    printed = capsys.readouterr().out
    assert output.is_file()
    assert "episodes: 9, pairs: 8" in printed
    assert "threshold 120 s keeps" in printed


def band_results() -> list[NetworkSEIRResult]:
    network = TemporalNetwork.from_contacts(load_contacts(MINI_CONTACTS))
    params = NetworkSEIRParams(0.5, latent_mean_days=0.05, infectious_mean_days=0.5)
    return run_monte_carlo(network, params, 10, seed=4, max_days=10)


def test_epidemic_band_covers_the_longest_run(tmp_path: Path) -> None:
    results = band_results()
    figure = paper_figure(columns=2)
    ax = figure.add_subplot()

    plot_epidemic_band(ax, results, "r", color=ROLE_COLORS["NUR"], label="R")

    longest = max(len(result.times) for result in results)
    x, y = ax.lines[0].get_data()
    assert len(np.asarray(x)) == longest
    assert np.all((np.asarray(y) >= 0) & (np.asarray(y) <= 1))
    assert save_figure(figure, tmp_path / "band.pdf").is_file()


def test_epidemic_band_in_people() -> None:
    ax = Figure().add_subplot()

    plot_epidemic_band(ax, band_results(), as_fraction=False)

    assert ax.get_ylabel() == "People"


def test_epidemic_band_rejects_bad_input() -> None:
    results = band_results()
    ax = Figure().add_subplot()
    with pytest.raises(ValueError, match="no results"):
        plot_epidemic_band(ax, [])
    network = TemporalNetwork.from_contacts(load_contacts(MINI_CONTACTS))
    coarse = simulate(
        network,
        NetworkSEIRParams(0.0, 1.0, 2.0),
        0,
        np.random.default_rng(0),
        max_days=5,
        grid_step_days=0.5,
    )
    with pytest.raises(ValueError, match="same time step"):
        plot_epidemic_band(ax, [*results, coarse])


def test_paper_style_and_widths() -> None:
    use_paper_style()

    assert matplotlib.rcParams["font.size"] == 8
    assert paper_figure(1).get_figwidth() == pytest.approx(89 / 25.4)
    assert paper_figure(2).get_figwidth() == pytest.approx(183 / 25.4)
    assert len(set(ROLE_COLORS.values())) == 4

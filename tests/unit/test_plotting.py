"""Tests for seir_ward.plotting and the contact-duration script (Agg backend, no display)."""

from pathlib import Path

import numpy as np
import pytest
from matplotlib.figure import Figure

import plot_contact_durations
from seir_ward.plotting import plot_duration_ccdf, save_figure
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

"""Description of the contact network on the fixture."""

from pathlib import Path

import pytest

from seir_ward.data import load_contacts
from seir_ward.experiments import network_description
from tests.conftest import MINI_CONTACTS


def test_statistics_match_the_fixture_table() -> None:
    table = network_description.describe_contacts(load_contacts(MINI_CONTACTS))

    values = dict(zip(table["quantity"], table["value"], strict=True))
    assert values["people"] == 8
    assert (values["people_NUR"], values["people_MED"], values["people_ADM"]) == (3, 1, 1)
    assert values["people_PAT"] == 3
    assert (values["contact_windows"], values["episodes"], values["pairs"]) == (21, 9, 8)
    assert values["episode_mean_s"] == pytest.approx(21 * 20 / 9)
    assert values["windows_kept_20s"] == 1.0
    assert values["windows_kept_120s"] == pytest.approx(6 / 21)
    assert values["recording_days"] == pytest.approx(10_800 / 86_400)


def test_main_writes_the_table_and_figure(tmp_path: Path) -> None:
    arguments = [
        "--contacts",
        str(MINI_CONTACTS),
        "--results-root",
        str(tmp_path / "results"),
        "--figures-root",
        str(tmp_path / "figures"),
    ]

    assert network_description.main(arguments) == 0

    assert (tmp_path / "results" / "network" / "summary.csv").stat().st_size > 0
    assert (tmp_path / "figures" / "contact_durations.pdf").read_bytes().startswith(b"%PDF")

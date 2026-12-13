"""Tests for seir_ward.data on the synthetic fixture (see tests/fixtures/README.md)."""

from pathlib import Path

import pandas as pd
import pytest

from seir_ward.data import COLUMNS, RESOLUTION_S, ROLES, load_contacts, node_roles
from tests.conftest import MINI_CONTACTS

EXPECTED_ROLES = {
    101: "NUR",
    102: "NUR",
    103: "NUR",
    201: "MED",
    301: "ADM",
    401: "PAT",
    402: "PAT",
    403: "PAT",
}


def write(tmp_path: Path, *lines: str) -> Path:
    path = tmp_path / "contacts.dat"
    path.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    return path


def test_fixture_has_documented_shape(contacts: pd.DataFrame) -> None:
    assert list(contacts.columns) == list(COLUMNS)
    assert len(contacts) == 21
    assert contacts[["i", "j"]].drop_duplicates().shape[0] == 8


def test_column_types(contacts: pd.DataFrame) -> None:
    for column in ("t", "i", "j"):
        assert contacts[column].dtype == "int64"
    for column in ("role_i", "role_j"):
        assert pd.api.types.is_string_dtype(contacts[column])


def test_pairs_are_ordered_and_reversed_line_is_swapped(contacts: pd.DataFrame) -> None:
    assert (contacts["i"] < contacts["j"]).all()
    swapped = contacts[contacts["t"] == 500].iloc[0]
    assert (swapped["i"], swapped["j"]) == (102, 403)
    assert (swapped["role_i"], swapped["role_j"]) == ("NUR", "PAT")


def test_times_on_grid_and_sorted(contacts: pd.DataFrame) -> None:
    assert (contacts["t"] % RESOLUTION_S == 0).all()
    assert contacts["t"].is_monotonic_increasing
    assert contacts["t"].min() == 20
    assert contacts["t"].max() == 10800


def test_simultaneous_contacts_are_kept(contacts: pd.DataFrame) -> None:
    at_220 = contacts[contacts["t"] == 220]
    assert set(zip(at_220["i"], at_220["j"], strict=True)) == {(102, 103), (201, 301)}


def test_node_roles_match_fixture_description(contacts: pd.DataFrame) -> None:
    roles = node_roles(contacts)

    assert roles == EXPECTED_ROLES
    assert list(roles) == sorted(roles)
    assert set(roles.values()) == set(ROLES)


def test_node_roles_rejects_conflicting_roles(contacts: pd.DataFrame) -> None:
    broken = contacts.copy()
    broken.loc[0, "role_i"] = "MED"

    with pytest.raises(ValueError, match="more than one role"):
        node_roles(broken)


def test_blank_lines_are_ignored(tmp_path: Path) -> None:
    path = write(tmp_path, "20\t1\t2\tNUR\tPAT", "", "40\t1\t2\tNUR\tPAT")

    assert len(load_contacts(path)) == 2


def test_accepts_str_path() -> None:
    assert len(load_contacts(str(MINI_CONTACTS))) == 21


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("20\t1\t2\tNUR", "expected 5 fields"),
        ("20\t1\tx\tNUR\tPAT", "must be integers"),
        ("30\t1\t2\tNUR\tPAT", "multiple of 20"),
        ("0\t1\t2\tNUR\tPAT", "multiple of 20"),
        ("20\t1\t1\tNUR\tNUR", "itself"),
        ("20\t1\t2\tNUR\tDOC", "unknown role"),
    ],
)
def test_malformed_line_raises_with_line_number(tmp_path: Path, line: str, message: str) -> None:
    path = write(tmp_path, "20\t1\t2\tNUR\tPAT", line)

    with pytest.raises(ValueError, match=message) as error:
        load_contacts(path)
    assert "line 2" in str(error.value)


def test_person_with_two_roles_raises(tmp_path: Path) -> None:
    path = write(tmp_path, "20\t1\t2\tNUR\tPAT", "40\t1\t3\tMED\tPAT")

    with pytest.raises(ValueError, match="person 1 has role MED but was NUR"):
        load_contacts(path)


def test_repeated_contact_raises(tmp_path: Path) -> None:
    path = write(tmp_path, "20\t1\t2\tNUR\tPAT", "20\t2\t1\tPAT\tNUR")

    with pytest.raises(ValueError, match="repeated"):
        load_contacts(path)


def test_empty_file_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no contacts"):
        load_contacts(write(tmp_path, ""))


def test_missing_file_points_to_make_data(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="make data"):
        load_contacts(tmp_path / "absent.dat")

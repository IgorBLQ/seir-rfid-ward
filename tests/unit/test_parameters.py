"""Keep seir_ward.parameters, docs/parameters.md and paper/references.bib consistent."""

import re
from pathlib import Path

import pytest

from seir_ward.parameters import ALL_PARAMETERS, Parameter

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "docs" / "parameters.md"
BIBLIOGRAPHY = ROOT / "paper" / "references.bib"


def table_rows() -> dict[str, list[str]]:
    """Map each symbol in the parameter table to the cells of its row."""
    rows: dict[str, list[str]] = {}
    for line in TABLE.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        match = re.fullmatch(r"`(\w+)`", cells[0]) if cells else None
        if match:
            rows[match[1]] = cells
    return rows


def bib_keys() -> set[str]:
    return set(re.findall(r"@\w+\{(\w+),", BIBLIOGRAPHY.read_text(encoding="utf-8")))


@pytest.mark.parametrize("parameter", ALL_PARAMETERS, ids=lambda p: p.symbol)
def test_default_inside_positive_range(parameter: Parameter) -> None:
    assert 0 < parameter.low <= parameter.default <= parameter.high


@pytest.mark.parametrize("parameter", ALL_PARAMETERS, ids=lambda p: p.symbol)
def test_table_matches_module(parameter: Parameter) -> None:
    row = table_rows()[parameter.symbol]

    assert row[2] == f"{parameter.default:g}"
    assert row[3] == f"{parameter.low:g}\N{EN DASH}{parameter.high:g}"
    assert row[4] == parameter.unit
    assert set(re.findall(r"`(\w+)`", row[5])) == set(parameter.source_keys)


def test_table_has_no_parameter_missing_from_module() -> None:
    assert set(table_rows()) == {parameter.symbol for parameter in ALL_PARAMETERS}


@pytest.mark.parametrize("parameter", ALL_PARAMETERS, ids=lambda p: p.symbol)
def test_sources_exist_in_bibliography(parameter: Parameter) -> None:
    assert set(parameter.source_keys) <= bib_keys()


def test_every_bib_entry_has_a_doi() -> None:
    entries = BIBLIOGRAPHY.read_text(encoding="utf-8").split("@")[1:]

    assert entries
    for entry in entries:
        assert re.search(r"doi\s*=\s*\{10\.\d{4,}/", entry), entry.splitlines()[0]


@pytest.mark.parametrize(
    ("low", "default", "high"),
    [(0.0, 1.0, 2.0), (1.0, 0.5, 2.0), (1.0, 3.0, 2.0)],
)
def test_invalid_range_is_rejected(low: float, default: float, high: float) -> None:
    with pytest.raises(ValueError, match="low <= default <= high"):
        Parameter("x", "X", default, low, high, "days", ("carrat2008",))


def test_parameter_without_source_is_rejected() -> None:
    with pytest.raises(ValueError, match="source"):
        Parameter("x", "X", 1.0, 0.5, 2.0, "days", ())

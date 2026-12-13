"""End-to-end run of every experiment on the fixture network with the fast preset."""

import filecmp
from pathlib import Path

import pytest

from seir_ward.experiments import run_all
from tests.conftest import MINI_CONTACTS

EXPECTED_TABLES = {
    "network": ["summary"],
    "exp1": ["calibration", "summary", "curves", "final_sizes"],
    "exp2": ["secondary_by_role", "role_matrix", "index_role"],
    "exp3": ["vaccination"],
    "exp4": ["threshold"],
    "exp5": ["oat", "ode_map"],
}
EXPECTED_FIGURES = [
    "contact_durations",
    "exp1_ode_vs_network",
    "exp2_role_matrix",
    "exp2_index_role",
    "exp3_vaccination",
    "exp4_threshold",
    "exp5_oat",
    "exp5_ode_map",
]

pytestmark = pytest.mark.integration


def run(root: Path) -> tuple[Path, Path]:
    results, figures = root / "results", root / "figures"
    assert (
        run_all.main(
            [
                "--fast",
                "--contacts",
                str(MINI_CONTACTS),
                "--results-root",
                str(results),
                "--figures-root",
                str(figures),
            ]
        )
        == 0
    )
    return results, figures


@pytest.fixture(scope="module")
def first_run(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    return run(tmp_path_factory.mktemp("first"))


def test_pipeline_writes_every_output(first_run: tuple[Path, Path]) -> None:
    results, figures = first_run

    written = {path.relative_to(results).as_posix() for path in results.rglob("*.csv")}
    expected = {
        f"{folder}/{name}.csv" for folder, names in EXPECTED_TABLES.items() for name in names
    }
    assert written == expected
    for name in expected:
        assert (results / name).stat().st_size > 0
    assert {path.stem for path in figures.glob("*.pdf")} == set(EXPECTED_FIGURES)
    for name in EXPECTED_FIGURES:
        assert (figures / f"{name}.pdf").read_bytes().startswith(b"%PDF")


def test_same_seed_gives_identical_files(first_run: tuple[Path, Path], tmp_path: Path) -> None:
    results, figures = first_run
    again_results, again_figures = run(tmp_path)

    for folder, names in EXPECTED_TABLES.items():
        for name in names:
            relative = Path(folder) / f"{name}.csv"
            assert filecmp.cmp(results / relative, again_results / relative, shallow=False)
    for name in EXPECTED_FIGURES:
        assert filecmp.cmp(figures / f"{name}.pdf", again_figures / f"{name}.pdf", shallow=False)


def test_a_failing_step_stops_the_pipeline(tmp_path: Path) -> None:
    calls: list[str] = []

    def ok(argv: list[str] | None) -> int:
        calls.append("ok")
        return 0

    def broken(argv: list[str] | None) -> int:
        return 1

    with pytest.raises(RuntimeError, match="broken step"):
        run_all.run_pipeline(
            MINI_CONTACTS,
            tmp_path,
            tmp_path,
            steps=[("ok", ok), ("broken step", broken), ("never", ok)],
        )
    assert calls == ["ok"]

"""Tests for the commit message linter in scripts/commit_msg_lint.py."""

from pathlib import Path

import pytest

from commit_msg_lint import lint, main


@pytest.mark.parametrize(
    "message",
    [
        "feat(solver): add hand-written rk4 step",
        "test(ode): check population conservation",
        "feat!: change the contact file format",
        "docs: explain the data licence\n\nAdds a section to the README.",
        "Merge pull request #3 from IgorBLQ/feat/3-rk4-solver",
        'Revert "feat(solver): add hand-written rk4 step"',
        "fix: short title\n\n# Please enter the commit message for your changes.",
    ],
)
def test_valid_messages(message: str) -> None:
    assert lint(message) == []


@pytest.mark.parametrize(
    ("message", "expected_error"),
    [
        ("", "empty"),
        ("Adiciona o solver", "must look like"),
        ("fixed: something", 'type "fixed"'),
        ("fix: Stop at the final time", "lowercase"),
        ("fix: stop at the final time.", "period"),
        ("fix: corrige a integração", "ASCII"),
        ("fix: " + "a" * 80, "maximum is 72"),
        ("fix: title\nbody without blank line", "blank line"),
        ("fix: title\n\n" + "b" * 101, "line 3"),
    ],
)
def test_invalid_messages(message: str, expected_error: str) -> None:
    errors = lint(message)

    assert any(expected_error in error for error in errors), errors


def test_main_reads_the_message_file(tmp_path: Path) -> None:
    good = tmp_path / "good.txt"
    good.write_text("chore: add smoke test\n", encoding="utf-8")
    bad = tmp_path / "bad.txt"
    bad.write_text("Added stuff.\n", encoding="utf-8")

    assert main(["lint", str(good)]) == 0
    assert main(["lint", str(bad)]) == 1
    assert main(["lint"]) == 2

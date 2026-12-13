"""Smoke test: the package installs and imports."""

import seir_ward


def test_package_exposes_version() -> None:
    assert seir_ward.__version__ == "0.1.0"

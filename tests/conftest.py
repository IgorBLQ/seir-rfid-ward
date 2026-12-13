"""Shared test fixtures."""

from pathlib import Path

import pandas as pd
import pytest

from seir_ward.data import load_contacts

FIXTURES = Path(__file__).parent / "fixtures"
MINI_CONTACTS = FIXTURES / "mini_contacts.dat"


@pytest.fixture
def contacts() -> pd.DataFrame:
    """Contact windows of the synthetic network described in tests/fixtures/README.md."""
    return load_contacts(MINI_CONTACTS)

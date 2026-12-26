"""Find the datasheet PDFs and build the catalog once for the tests that need them.

The PDFs are not in the repo. Set DATASHEETS_DIR, or put them in ./datasheets or ../datasheets.
Tests that need them are skipped when they cannot be found.
"""

import os
from pathlib import Path

import pytest

from ingest.build import build_catalog
from ingest.pdf_reader import read_datasheet
from ingest.schema import load_schema

REPO = Path(__file__).resolve().parent.parent


def _pdf_dir() -> Path | None:
    candidates = [os.environ.get("DATASHEETS_DIR"), REPO / "datasheets", REPO.parent / "datasheets"]
    for candidate in candidates:
        if candidate and any(Path(candidate).glob("*.pdf")):
            return Path(candidate)
    return None


@pytest.fixture(scope="session")
def pdf_dir() -> Path:
    found = _pdf_dir()
    if found is None:
        pytest.skip("datasheet PDFs not found (set DATASHEETS_DIR)")
    return found


@pytest.fixture(scope="session")
def catalog(pdf_dir):
    return build_catalog([read_datasheet(p) for p in sorted(pdf_dir.glob("*.pdf"))], load_schema())


@pytest.fixture(scope="session")
def products(catalog):
    return {p.id: p for p in catalog.products}

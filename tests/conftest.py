import csv
import shutil
from pathlib import Path

import pytest

from src.ingest import load_dataset

DATA = Path("data")


@pytest.fixture(scope="session")
def ds():
    return load_dataset(DATA)


@pytest.fixture
def make_data(tmp_path):
    """Copy data/ to a temp dir, set cells (file, row_id, field) -> value, return the dir."""

    def _make(edits: dict[tuple[str, str, str], str]) -> Path:
        out = tmp_path / "data"
        shutil.copytree(DATA, out)
        for (name, row_id, field), value in edits.items():
            path = out / name
            with path.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            key = next(iter(rows[0]))  # first column is the ID
            hit = [r for r in rows if r[key] == row_id]
            assert hit, f"{row_id} not in {name}"
            hit[0][field] = value
            with path.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
        return out

    return _make

"""The raw CSVs must stay byte-for-byte as White Spaces sent them. Every fix happens in code."""
import hashlib
from pathlib import Path

import pytest

# SHA-256 recorded on 2026-12-20 from toolA_coaching.zip
EXPECTED = {
    "coachees.csv": "16909177a627b0c71c716e34ab7e9dfdbd1a041dfd477507d2d53393f3658d4c",
    "coaches.csv": "0e295a01b2e2b13a6ed86b379a5e9b90524e7feb54ba6ecf17b325577b11d300",
    "goals.csv": "0ec7714cbefdfe3d47bb26ee09a78e787edd0dd7aae9c9cf055f42e59ba592c6",
    "sessions.csv": "9b81a4b6db3e77804f53a551f6e5f79d81c9667bfb4e8e2debcc715197c591ab",
}


@pytest.mark.parametrize("name,digest", EXPECTED.items())
def test_raw_csv_unchanged(name, digest):
    assert hashlib.sha256(Path("data", name).read_bytes()).hexdigest() == digest

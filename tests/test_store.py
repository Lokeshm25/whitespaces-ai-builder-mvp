import json

import pytest

from src import store


@pytest.fixture
def path(tmp_path):
    return tmp_path / "approvals.json"


LEVELS = {"-2": "a", "-1": "b", "0": "c", "+1": "d", "+2": "e"}


def test_missing_file_means_no_records(path):
    assert store.list_records(path=path) == []


def test_draft_then_approve(path):
    rid = store.save_draft("gas_levels", "G001", LEVELS, "groq", path=path)
    draft = store.list_records(path=path)[0]
    assert draft["label"] == "Draft" and draft["status"] == "draft" and draft["approved_by"] is None

    edited = {**LEVELS, "0": "c edited by coach"}
    rec = store.approve(rid, "Coach Amal", edited, path=path)
    assert rec["status"] == "approved" and rec["label"] == "Approved"
    assert rec["approved_by"] == "Coach Amal" and rec["approved_at"]
    assert rec["payload"] == LEVELS  # what the AI wrote is kept...
    assert rec["final_payload"] == edited  # ...next to what the human approved


def test_approve_twice_rejected(path):
    rid = store.save_draft("gas_levels", "G001", LEVELS, "groq", path=path)
    store.approve(rid, "Coach Amal", LEVELS, path=path)
    with pytest.raises(ValueError):
        store.approve(rid, "Coach Amal", LEVELS, path=path)


def test_unknown_id_raises(path):
    with pytest.raises(KeyError):
        store.approve("nope", "Coach Amal", LEVELS, path=path)


def test_store_survives_reload(path):
    store.save_draft("gas_levels", "G001", LEVELS, "ollama", path=path)
    store.save_draft("gas_levels", "G002", LEVELS, "groq", path=path)
    assert len(json.loads(path.read_text(encoding="utf-8"))) == 2
    assert [r["subject_id"] for r in store.list_records("G002", path=path)] == ["G002"]

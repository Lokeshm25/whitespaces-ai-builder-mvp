"""Drafts and approvals for AI output. The ONLY code that touches storage.

shortcut: one JSON file, one user, one laptop. To move to SQLite or Postgres, rewrite these
3 functions; callers and tests stay the same (decision D4).
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

DEFAULT = Path("var/approvals.json")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def _save(records: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)  # atomic: a crash mid-write never leaves a half file


def save_draft(kind: str, subject_id: str, payload: dict, provider: str, path: Path = DEFAULT) -> str:
    records = _load(path)
    rid = uuid.uuid4().hex[:8]
    records.append({
        "id": rid, "kind": kind, "subject_id": subject_id,
        "status": "draft", "label": "Draft",
        "payload": payload, "final_payload": None, "provider": provider,
        "created_at": _now(), "approved_by": None, "approved_at": None,
    })
    _save(records, path)
    return rid


def approve(record_id: str, approver: str, final_payload: dict, path: Path = DEFAULT) -> dict:
    records = _load(path)
    rec = next((r for r in records if r["id"] == record_id), None)
    if rec is None:
        raise KeyError(record_id)
    if rec["status"] == "approved":
        raise ValueError(f"{record_id} is already approved")
    rec.update(status="approved", label="Approved", final_payload=final_payload,
               approved_by=approver, approved_at=_now())
    _save(records, path)
    return rec


def list_records(subject_id: str | None = None, path: Path = DEFAULT) -> list[dict]:
    return [r for r in _load(path) if subject_id is None or r["subject_id"] == subject_id]

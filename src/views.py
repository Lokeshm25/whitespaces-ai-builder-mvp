"""What each role may see. Pure functions over a Dataset; the UI only renders their output.

Rules (from the brief): only the coach sees private notes and escalations; the sponsor sees
goals and progress, never notes; the partner sees everyone's caseload without escalation detail.
"""
from __future__ import annotations

from src import metrics as m
from src.ingest import GAS_LEVELS, Dataset

ROLES = ["Partner", "Coach", "Sponsor", "Coachee"]
LEVEL_KEYS = ["-2", "-1", "0", "+1", "+2"]

# Session columns each role may see
_SESSION_FIELDS = {
    "Coach": ["session_date", "gas_rating", "commitments_made", "commitments_kept", "sponsor_checkin", "private_note"],
    "Coachee": ["session_date", "gas_rating", "commitments_made", "commitments_kept"],
    "Sponsor": ["session_date", "gas_rating"],
    "Partner": ["session_date", "gas_rating"],
}


def can_see_issues(role: str) -> bool:
    return role in ("Partner", "Coach")


def can_use_ai(role: str) -> bool:
    return role == "Coach"


def pathway_view(ds: Dataset, coachee_id: str, role: str) -> dict:
    c = ds.coachees[coachee_id]
    fields = _SESSION_FIELDS[role]
    ratings = m.goal_ratings(ds)
    goals = []
    for gid in m.coachee_goals(ds, coachee_id):
        g = ds.goals[gid]
        sessions = [{k: s[k] for k in fields} for s in ds.sessions if s["goal_id"] == gid]
        goals.append({
            "goal_id": gid, "statement": g["goal_statement"], "competency": g["competency"],
            "levels": {k: g[col] or "(not written)" for k, col in zip(LEVEL_KEYS, GAS_LEVELS)},
            "baseline": g["baseline_rating"], "latest": m.latest_rating(ds, gid),
            "trend": ratings.get(gid, []), "sessions": sessions,
        })
    alerts = []
    if role == "Coach" and (reason := m.flag_escalation(ds, coachee_id)):
        alerts.append(reason)
    return {
        "coachee_id": coachee_id, "name": c["display_name"], "role_type": c["role_type"],
        "function": c["function"], "bank": c["bank"], "location": c["location"],
        "track": c["nationalisation_track"], "coach": _coach_name(ds, c["coach_id"]),
        "gas": m.coachee_gas(ds, coachee_id), "goals": goals, "alerts": alerts,
    }


def caseload_view(ds: Dataset, role: str, coach_id: str | None = None) -> list[dict]:
    if role not in ("Coach", "Partner"):
        raise PermissionError(f"{role} cannot see the caseload")
    coach_view = role == "Coach"
    rows = []
    for cid, c in ds.coachees.items():
        if coach_view and c["coach_id"] != coach_id:
            continue
        flags = m.coachee_flags(ds, cid, include_coach_only=coach_view)
        gas = m.coachee_gas(ds, cid)
        rows.append({
            "coachee_id": cid, "name": c["display_name"], "coach": _coach_name(ds, c["coach_id"]),
            "gas": None if gas is None else round(gas, 2),
            "flags": "; ".join(reason for _, reason in flags),
        })
    return rows


def _coach_name(ds: Dataset, coach_id: str) -> str:
    coach = ds.coaches.get(coach_id)
    return coach["coach_name"] if coach else f"Unknown ({coach_id})"

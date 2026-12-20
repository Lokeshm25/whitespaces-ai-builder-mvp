"""Pure maths on a validated Dataset: GAS scores, caseload flags, splits. No I/O, no AI."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from statistics import mean
from typing import Callable

from src.ingest import AS_OF, Dataset

NO_SESSION_DAYS = 28
FLAT_WINDOW = 3
MIN_COMMITMENT_RATE = 0.5

GAS_FORMULA = (
    "Coachee GAS = mean of the latest rating on each of their goals (equal weights; ratings -2 to +2). "
    "Cohort GAS = mean of coachee GAS. "
    "Share at 0 or above = coachees with GAS ≥ 0 ÷ coachees with at least one rated goal. "
    f"Only sessions on or before {AS_OF} count."
)


# ---------- GAS ----------

def goal_ratings(ds: Dataset) -> dict[str, list[tuple[date, int]]]:
    """Valid (date, rating) pairs per goal, oldest first. Blank or blocked ratings are skipped."""
    out: dict[str, list[tuple[date, int]]] = defaultdict(list)
    for s in ds.sessions:  # already sorted by (goal_id, date)
        if s["gas_rating"] is not None:
            out[s["goal_id"]].append((s["session_date"], s["gas_rating"]))
    return out


def latest_rating(ds: Dataset, goal_id: str) -> int | None:
    trend = goal_ratings(ds).get(goal_id)
    return trend[-1][1] if trend else None


def coachee_goals(ds: Dataset, coachee_id: str) -> list[str]:
    return [gid for gid, g in ds.goals.items() if g["coachee_id"] == coachee_id]


def coachee_gas(ds: Dataset, coachee_id: str) -> float | None:
    ratings = goal_ratings(ds)
    latest = [ratings[g][-1][1] for g in coachee_goals(ds, coachee_id) if ratings.get(g)]
    return mean(latest) if latest else None


def _scores(ds: Dataset) -> dict[str, float]:
    return {cid: g for cid in ds.coachees if (g := coachee_gas(ds, cid)) is not None}


def cohort_summary(ds: Dataset) -> dict:
    scores = _scores(ds)
    n = len(scores)
    above = sum(v >= 0 for v in scores.values())
    return {"mean": mean(scores.values()) if n else None, "n": n,
            "at_or_above_0": above, "share": above / n if n else None}


def split_summary(ds: Dataset, field: str) -> dict[str, dict]:
    groups: dict[str, list[float]] = defaultdict(list)
    for cid, score in _scores(ds).items():
        groups[ds.coachees[cid][field]].append(score)
    return {k: {"n": len(v), "mean": mean(v)} for k, v in sorted(groups.items())}


# ---------- Flags: each returns a plain-English reason, or None ----------

def _sessions(ds: Dataset, coachee_id: str) -> list[dict]:
    return [s for s in ds.sessions if s["coachee_id"] == coachee_id]


def flag_no_recent_session(ds: Dataset, coachee_id: str) -> str | None:
    dates = [s["session_date"] for s in _sessions(ds, coachee_id)]
    if not dates:
        return "No sessions recorded"
    days = (AS_OF - max(dates)).days
    return f"Last session {max(dates)} ({days} days ago)" if days > NO_SESSION_DAYS else None


def flag_flat_rating(ds: Dataset, coachee_id: str) -> str | None:
    ratings = goal_ratings(ds)
    flat = [g for g in coachee_goals(ds, coachee_id)
            if len(r := [v for _, v in ratings.get(g, [])]) >= FLAT_WINDOW and len(set(r[-FLAT_WINDOW:])) == 1]
    return f"No rating change over the last {FLAT_WINDOW} sessions on {', '.join(flat)}" if flat else None


def flag_low_commitments(ds: Dataset, coachee_id: str) -> str | None:
    rows = [s for s in _sessions(ds, coachee_id) if s["commitments_made"] is not None]
    made = sum(s["commitments_made"] for s in rows)
    kept = sum(s["commitments_kept"] for s in rows)
    if made and kept / made < MIN_COMMITMENT_RATE:
        return f"Kept {kept} of {made} commitments ({kept / made:.0%})"
    return None


def flag_no_known_coach(ds: Dataset, coachee_id: str) -> str | None:
    c = ds.coachees[coachee_id]
    return None if c["coach_known"] else f"Coach {c['coach_id']} isn't in coaches.csv: assign a coach"


def flag_escalation(ds: Dataset, coachee_id: str) -> str | None:
    hits = [s["session_id"] for s in _sessions(ds, coachee_id) if s["escalation"]]
    return f"Refer under the wellbeing protocol (session {', '.join(hits)})" if hits else None


@dataclass(frozen=True)
class Flag:
    key: str
    label: str
    check: Callable[[Dataset, str], str | None]
    coach_only: bool = False


# To add a flag: write one function above, then add one line here.
FLAGS = [
    Flag("no_recent_session", f"No session in {NO_SESSION_DAYS} days", flag_no_recent_session),
    Flag("flat_rating", f"No rating change over last {FLAT_WINDOW} sessions", flag_flat_rating),
    Flag("low_commitments", f"Under {MIN_COMMITMENT_RATE:.0%} of commitments kept", flag_low_commitments),
    Flag("no_known_coach", "No known coach", flag_no_known_coach),
    Flag("escalation", "Escalation", flag_escalation, coach_only=True),
]


def coachee_flags(ds: Dataset, coachee_id: str, include_coach_only: bool) -> list[tuple[str, str]]:
    """(flag key, reason) for every flag that fires. Coach-only flags need include_coach_only=True."""
    return [(f.key, reason) for f in FLAGS
            if (include_coach_only or not f.coach_only) and (reason := f.check(ds, coachee_id))]


# ---------- Coach caseload ----------

def coach_name(ds: Dataset, coach_id: str) -> str:
    coach = ds.coaches.get(coach_id)
    return coach["coach_name"] if coach else f"Unknown ({coach_id})"


def coach_caseload(ds: Dataset) -> list[dict]:
    active: dict[str, list[str]] = defaultdict(list)
    for cid, c in ds.coachees.items():
        if c["engagement_start"] <= AS_OF <= c["engagement_end"]:
            active[c["coach_id"]].append(cid)
    rows = []
    for coach_id in [*ds.coaches, *sorted(set(active) - set(ds.coaches))]:
        coach = ds.coaches.get(coach_id)
        cap = coach["max_active_coachees"] if coach else None
        n = len(active[coach_id])
        rows.append({
            "coach_id": coach_id,
            "name": coach_name(ds, coach_id),
            "active": n, "max": cap, "over_max": cap is not None and n > cap,
            "coachees": sorted(active[coach_id]),
        })
    return rows

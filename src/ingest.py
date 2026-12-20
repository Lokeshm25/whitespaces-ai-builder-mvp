"""Load the 4 coaching CSVs, validate every value, and log each problem as an Issue.

Rules are generic (never keyed to a row ID). Blocked rows are left out of the Dataset;
flagged and corrected rows stay in, with bad values set to None.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date, datetime
from functools import partial
from pathlib import Path

AS_OF = date(2026, 12, 10)  # every calculation is "as of" this date (from the brief)
GAS_LEVELS = ("level_minus2", "level_minus1", "level_0", "level_plus1", "level_plus2")
LEVEL_KEYS = ("-2", "-1", "0", "+1", "+2")  # the same 5 levels, as shown and as the AI returns them
_YES = {"Y", "YES", "TRUE", "1"}
_NO = {"N", "NO", "FALSE", "0"}


@dataclass(frozen=True)
class Issue:
    file: str
    line: int  # 1-based CSV line, header = 1
    record_id: str
    field: str  # column name, or "*" for the whole row
    problem: str
    action: str  # "block" | "flag" | "correct"
    note: str
    coachee_id: str = ""  # set when the issue is about one coachee's session
    coach_only: bool = False  # escalation detail: shown only to that coachee's coach


@dataclass
class Dataset:
    coaches: dict[str, dict] = field(default_factory=dict)
    coachees: dict[str, dict] = field(default_factory=dict)
    goals: dict[str, dict] = field(default_factory=dict)
    sessions: list[dict] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)


def _read(path: Path, log):
    """Yield (line_number, row) with every cell as a stripped string. Rows with too many or too few fields are blocked."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if None in row or None in row.values():  # DictReader: extra fields go under key None, missing ones are None
                log(reader.line_num, next(iter(row.values())), "*", "row has a different number of fields from the header",
                    "block", "Row ignored (likely an unquoted comma)")
                continue
            yield reader.line_num, {k: (v or "").strip() for k, v in row.items()}


def _parse_date(text: str) -> tuple[date | None, bool]:
    """Return (date, corrected). ISO is accepted as is; DD/MM/YYYY is read and marked corrected."""
    try:
        return date.fromisoformat(text), False
    except ValueError:
        pass
    try:
        return datetime.strptime(text, "%d/%m/%Y").date(), True
    except ValueError:
        return None, False


def _parse_int(text: str) -> int | None:
    try:
        return int(text)
    except ValueError:
        return None


def load_dataset(data_dir: Path = Path("data")) -> Dataset:
    ds = Dataset()
    _load_coaches(ds, data_dir / "coaches.csv")
    _load_coachees(ds, data_dir / "coachees.csv")
    _load_goals(ds, data_dir / "goals.csv")
    _load_sessions(ds, data_dir / "sessions.csv")
    ds.sessions.sort(key=lambda s: (s["goal_id"], s["session_date"]))
    return ds


def _load_coaches(ds: Dataset, path: Path) -> None:
    log = _logger(ds, path.name)
    for line, r in _read(path, log):
        cid = r["coach_id"]
        if cid in ds.coaches:
            log(line, cid, "*", f"duplicate coach_id {cid}", "block", "Later row ignored")
            continue
        cap = _parse_int(r["max_active_coachees"])
        if cap is None or cap <= 0:
            log(line, cid, "max_active_coachees", f"max_active_coachees is '{r['max_active_coachees']}'",
                "flag", "Treated as no limit")
            cap = None
        ds.coaches[cid] = {**r, "max_active_coachees": cap}


def _load_coachees(ds: Dataset, path: Path) -> None:
    log = _logger(ds, path.name)
    raw: dict[str, dict] = {}
    for line, r in _read(path, log):
        cid = r["coachee_id"]
        if cid in raw:
            same = "exact duplicate" if raw[cid] == r else "conflicting duplicate"
            log(line, cid, "*", f"{same} of coachee {cid}", "block",
                "Second row ignored so the coachee is counted once")
            continue
        raw[cid] = r
        start, c1 = _parse_date(r["engagement_start"])
        end, c2 = _parse_date(r["engagement_end"])
        if start is None or end is None:
            log(line, cid, "engagement_start/end", "engagement date cannot be read", "block",
                "Coachee left out")
            continue
        if c1 or c2:
            log(line, cid, "engagement_start/end", "engagement date not in YYYY-MM-DD", "correct",
                f"Read as {start} to {end}")
        if start > end:
            log(line, cid, "engagement_end", "engagement ends before it starts", "flag", "Kept as given")
        known = r["coach_id"] in ds.coaches
        if not known:
            log(line, cid, "coach_id", f"coach {r['coach_id']} is not in coaches.csv", "flag",
                f"Coachee kept; coach shown as 'Unknown ({r['coach_id']})'")
        ds.coachees[cid] = {**r, "engagement_start": start, "engagement_end": end, "coach_known": known}


def _load_goals(ds: Dataset, path: Path) -> None:
    log = _logger(ds, path.name)
    for line, r in _read(path, log):
        gid = r["goal_id"]
        if gid in ds.goals:
            log(line, gid, "*", f"duplicate goal_id {gid}", "block", "Later row ignored")
            continue
        if r["coachee_id"] not in ds.coachees:
            log(line, gid, "coachee_id", f"coachee {r['coachee_id']} is not in coachees.csv", "block",
                "Goal left out of every view and score")
            continue
        base = _parse_int(r["baseline_rating"])
        if r["baseline_rating"] == "":
            log(line, gid, "baseline_rating", "baseline rating is blank", "flag",
                "Baseline shown as 'not recorded'; session ratings still used")
        elif base is None or not -2 <= base <= 2:
            log(line, gid, "baseline_rating", f"baseline rating '{r['baseline_rating']}' is outside -2..+2",
                "flag", "Baseline shown as 'not recorded'")
            base = None
        blank = [k for k in GAS_LEVELS if not r[k]]
        if blank:
            log(line, gid, ",".join(blank), "GAS level text is blank", "flag", "Shown as '(not written)'")
        ds.goals[gid] = {**r, "baseline_rating": base}


def _load_sessions(ds: Dataset, path: Path) -> None:
    log = _logger(ds, path.name)
    seen: set[str] = set()
    for line, r in _read(path, log):
        sid = r["session_id"]
        if sid in seen:
            log(line, sid, "*", f"duplicate session_id {sid}", "block", "Later row ignored")
            continue
        seen.add(sid)

        when, corrected = _parse_date(r["session_date"])
        if when is None:
            log(line, sid, "session_date", f"date '{r['session_date']}' cannot be read", "block",
                "Session left out")
            continue
        if corrected:
            log(line, sid, "session_date", f"date '{r['session_date']}' is not YYYY-MM-DD", "correct",
                f"Read as {when}")
        if when > AS_OF:
            log(line, sid, "session_date", f"dated {when}, after the as-of date {AS_OF}", "block",
                "Session left out of every calculation")
            continue

        goal = ds.goals.get(r["goal_id"])
        coachee = ds.coachees.get(r["coachee_id"])
        if goal is None or coachee is None or goal["coachee_id"] != r["coachee_id"]:
            log(line, sid, "goal_id/coachee_id",
                f"goal {r['goal_id']} / coachee {r['coachee_id']} is unknown or does not match", "block",
                "Session left out")
            continue
        if not coachee["engagement_start"] <= when <= coachee["engagement_end"]:
            log(line, sid, "session_date",
                f"dated {when}, outside the engagement {coachee['engagement_start']} to "
                f"{coachee['engagement_end']}", "flag", "Kept; needs a human check")

        rating = _parse_int(r["gas_rating"])
        if r["gas_rating"] == "":
            log(line, sid, "gas_rating", "GAS rating is blank", "flag",
                "Session kept; left out of the rating trend")
        elif rating is None or not -2 <= rating <= 2:
            log(line, sid, "gas_rating", f"GAS rating '{r['gas_rating']}' is outside -2..+2", "block",
                "Rating ignored; session date and commitments still used")
            rating = None

        made, kept = _parse_int(r["commitments_made"]), _parse_int(r["commitments_kept"])
        if made is None or kept is None or made < 0 or kept < 0 or kept > made:
            log(line, sid, "commitments_made/kept",
                f"commitments kept {r['commitments_kept']} vs made {r['commitments_made']} is impossible",
                "block", "Both values left out of the commitment rate")
            made = kept = None

        escalation = _yes_no(partial(log, coachee_id=r["coachee_id"], coach_only=True), line, sid, "escalation_flag", r["escalation_flag"], unknown=True,
                             unknown_note="Treated as Y (fail safe: never miss a wellbeing case)")
        checkin = _yes_no(log, line, sid, "sponsor_checkin", r["sponsor_checkin"], unknown=False,
                          unknown_note="Treated as N")

        ds.sessions.append({
            **r, "line": line, "session_date": when, "gas_rating": rating,
            "commitments_made": made, "commitments_kept": kept,
            "escalation": escalation, "sponsor_checkin": checkin,
        })


def _yes_no(log, line, sid, column, text, *, unknown: bool, unknown_note: str) -> bool:
    if text in ("Y", "N"):
        return text == "Y"
    up = text.upper()
    if up in _YES or up in _NO:
        value = up in _YES
        log(line, sid, column, f"{column} is '{text}', expected Y or N", "correct",
            f"Read as {'Y' if value else 'N'}" + ("; escalation raised for the coach" if value and column == "escalation_flag" else ""))
        return value
    log(line, sid, column, f"{column} is '{text}', expected Y or N", "flag", unknown_note)
    return unknown


def _logger(ds: Dataset, file: str):
    def log(line, record_id, column, problem, action, note, **extra):
        ds.issues.append(Issue(file, line, record_id, column, problem, action, note, **extra))
    return log

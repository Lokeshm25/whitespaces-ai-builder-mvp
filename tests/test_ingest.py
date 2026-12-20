"""Every planted error in toolA_coaching must be caught, logged and handled (docs/findings/01-data-audit.md)."""
from datetime import date

import pytest

from src.ingest import load_dataset

# (file, line, record_id, action) — the 11 planted errors, verified against the raw CSVs
PLANTED = [
    ("coachees.csv", 23, "CE07", "block"),    # exact duplicate of line 8
    ("coachees.csv", 22, "CE21", "flag"),     # coach C05 does not exist
    ("goals.csv", 6, "G005", "flag"),         # baseline blank
    ("goals.csv", 51, "G050", "block"),       # coachee CE99 does not exist
    ("sessions.csv", 15, "S0014", "correct"), # escalation "yes"
    ("sessions.csv", 24, "S0023", "block"),   # rating 3, outside -2..+2
    ("sessions.csv", 59, "S0058", "flag"),    # rating blank
    ("sessions.csv", 93, "S0092", "block"),   # kept 5 > made 3
    ("sessions.csv", 126, "S0125", "block"),  # after the as-of date
    ("sessions.csv", 162, "S0161", "flag"),   # before engagement start
    ("sessions.csv", 213, "S0212", "correct"),# 22/09/2026, not ISO
]


def _session(ds, sid):
    return next((s for s in ds.sessions if s["session_id"] == sid), None)


@pytest.mark.parametrize("file,line,record_id,action", PLANTED)
def test_all_planted_errors_found(ds, file, line, record_id, action):
    hits = [i for i in ds.issues if (i.file, i.line, i.record_id) == (file, line, record_id)]
    assert hits, f"no issue logged for {file} line {line} ({record_id})"
    assert hits[0].action == action
    assert hits[0].problem and hits[0].note  # plain-English explanation, never blank


def test_no_unexpected_issues(ds):
    # A 12th issue means a rule misfires on clean data, or a new finding to add to the audit.
    assert len(ds.issues) == len(PLANTED), [(i.file, i.line, i.problem) for i in ds.issues]


def test_duplicate_coachee_counted_once(ds):
    assert len(ds.coachees) == 21


def test_orphan_goal_blocked(ds):
    assert "G050" not in ds.goals
    assert len(ds.goals) == 49


def test_yes_escalation_normalised(ds):
    # Guards the trap: a strict == "Y" check would silently miss this wellbeing escalation.
    assert _session(ds, "S0014")["escalation"] is True


def test_real_escalation_kept(ds):
    assert _session(ds, "S0190")["escalation"] is True


def test_unknown_escalation_value_fails_safe(make_data):
    d = load_dataset(make_data({("sessions.csv", "S0001", "escalation_flag"): "maybe"}))
    assert _session(d, "S0001")["escalation"] is True
    hit = [i for i in d.issues if i.record_id == "S0001"]
    assert hit and hit[0].action == "flag"


def test_non_iso_date_corrected(ds):
    assert _session(ds, "S0212")["session_date"] == date(2026, 9, 22)


def test_unparseable_date_blocked(make_data):
    d = load_dataset(make_data({("sessions.csv", "S0001", "session_date"): "sometime"}))
    assert _session(d, "S0001") is None
    assert any(i.record_id == "S0001" and i.action == "block" for i in d.issues)


def test_future_session_blocked(ds):
    assert _session(ds, "S0125") is None
    assert all(s["session_date"] <= date(2026, 12, 10) for s in ds.sessions)
    assert len(ds.sessions) == 244


def test_bad_values_nulled_not_dropped(ds):
    s23 = _session(ds, "S0023")
    assert s23 is not None and s23["gas_rating"] is None
    s92 = _session(ds, "S0092")
    assert s92 is not None and s92["commitments_made"] is None and s92["commitments_kept"] is None


def test_missing_baseline_is_none(ds):
    assert ds.goals["G005"]["baseline_rating"] is None
    assert ds.goals["G001"]["baseline_rating"] == -1


def test_unknown_coach_kept(ds):
    assert ds.coachees["CE21"]["coach_known"] is False
    assert ds.coachees["CE01"]["coach_known"] is True


def test_session_before_engagement_kept(ds):
    assert _session(ds, "S0161") is not None


def test_types_converted(ds):
    s = _session(ds, "S0001")
    assert s["gas_rating"] == 0 and s["commitments_made"] == 4 and s["commitments_kept"] == 3
    assert s["sponsor_checkin"] is True and s["escalation"] is False
    assert ds.coaches["C04"]["max_active_coachees"] == 4
    assert ds.coachees["CE01"]["engagement_start"] == date(2026, 6, 22)


def test_row_with_extra_fields_blocked(make_data):
    """An unquoted comma (e.g. in a private note) gives a row too many fields: block it, don't crash."""
    out = make_data({})
    with (out / "sessions.csv").open("a", encoding="utf-8", newline="") as f:
        f.write("S9999" + "," * 12 + "\r\n")
    ds = load_dataset(out)
    hit = [i for i in ds.issues if i.record_id == "S9999"]
    assert len(hit) == 1 and hit[0].action == "block"
    assert not any(s["session_id"] == "S9999" for s in ds.sessions)


def test_row_with_missing_fields_blocked(make_data):
    out = make_data({})
    with (out / "sessions.csv").open("a", encoding="utf-8", newline="") as f:
        f.write("S9998,G001\r\n")
    hit = [i for i in load_dataset(out).issues if i.record_id == "S9998"]
    assert len(hit) == 1 and hit[0].action == "block"

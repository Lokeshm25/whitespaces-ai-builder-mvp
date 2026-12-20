"""Expected values come from the independent audit (docs/findings/01-data-audit.md)."""
from datetime import date

import pytest

from src import metrics as m
from src.ingest import Dataset


def flagged(ds, fn):
    return {cid for cid in ds.coachees if fn(ds, cid)}


def test_cohort_gas(ds):
    s = m.cohort_summary(ds)
    assert s["mean"] == pytest.approx(1.167, abs=0.001)
    assert s["n"] == 21 and s["at_or_above_0"] == 21 and s["share"] == 1.0


def test_gas_formula_by_hand(ds):
    # CE01 has goals G001, G002; GAS = mean of each goal's latest valid rating
    latest = [m.goal_ratings(ds)[g][-1][1] for g in ("G001", "G002")]
    assert m.coachee_gas(ds, "CE01") == pytest.approx(sum(latest) / 2)


def test_future_session_excluded_from_gas(ds):
    # S0125 (2026-12-18, rating 2) is blocked; with it CE11 would be 1.0
    assert m.coachee_gas(ds, "CE11") == pytest.approx(0.5)


def test_missing_rating_skipped_in_trend(ds):
    trend = m.goal_ratings(ds)["G012"]
    assert len(trend) == 4  # S0058's blank rating left out
    assert m.latest_rating(ds, "G012") == 0  # from S0060


def test_blank_latest_rating_falls_back():
    ds = Dataset(
        coachees={"X": {"coachee_id": "X"}},
        goals={"G": {"goal_id": "G", "coachee_id": "X"}},
        sessions=[
            {"goal_id": "G", "coachee_id": "X", "session_date": date(2026, 11, 1), "gas_rating": 1},
            {"goal_id": "G", "coachee_id": "X", "session_date": date(2026, 12, 1), "gas_rating": None},
        ],
    )
    assert m.latest_rating(ds, "G") == 1


def test_splits(ds):
    role = m.split_summary(ds, "role_type")
    assert (role["Finance"]["n"], round(role["Finance"]["mean"], 2)) == (11, 1.32)
    assert (role["Non-finance"]["n"], round(role["Non-finance"]["mean"], 2)) == (10, 1.00)
    track = m.split_summary(ds, "nationalisation_track")
    assert {k: (v["n"], round(v["mean"], 2)) for k, v in track.items()} == {
        "None": (11, 1.35), "Emiratisation": (6, 1.03), "Saudisation": (4, 0.88)}


def test_flag_no_recent_session(ds):
    assert flagged(ds, m.flag_no_recent_session) == {"CE05", "CE12"}
    assert "40 days" in m.flag_no_recent_session(ds, "CE05")


def test_flag_flat_rating(ds):
    assert flagged(ds, m.flag_flat_rating) == {"CE08"}


def test_flag_low_commitments(ds):
    assert flagged(ds, m.flag_low_commitments) == {"CE14"}
    assert "5 of 35" in m.flag_low_commitments(ds, "CE14")


def test_flag_escalation(ds):
    assert flagged(ds, m.flag_escalation) == {"CE02", "CE17"}


def test_coach_over_max(ds):
    rows = {r["coach_id"]: r for r in m.coach_caseload(ds)}
    assert [c for c, r in rows.items() if r["over_max"]] == ["C04"]
    assert (rows["C04"]["active"], rows["C04"]["max"]) == (6, 4)
    assert rows["C02"]["active"] == 5  # duplicate CE07 not counted twice
    assert rows["C05"]["name"] == "Unknown (C05)" and rows["C05"]["active"] == 1


def test_escalation_hidden_without_coach_scope(ds):
    names = lambda inc: {n for n, _ in m.coachee_flags(ds, "CE17", include_coach_only=inc)}
    assert "escalation" in names(True)
    assert "escalation" not in names(False)


def test_every_flag_registered(ds):
    assert {f.key for f in m.FLAGS} == {"no_recent_session", "flat_rating", "low_commitments", "no_known_coach", "escalation"}
    assert [f.key for f in m.FLAGS if f.coach_only] == ["escalation"]


def test_formula_text_present():
    assert "mean" in m.GAS_FORMULA and "equal weights" in m.GAS_FORMULA


def test_flag_no_known_coach(ds):
    """CE21's coach C05 isn't in coaches.csv, so no coach would ever see their flags: the partner must."""
    assert m.flag_no_known_coach(ds, "CE21") == "Coach C05 isn't in coaches.csv: assign a coach"
    assert ("no_known_coach", m.flag_no_known_coach(ds, "CE21")) in m.coachee_flags(ds, "CE21", include_coach_only=False)
    assert m.flag_no_known_coach(ds, "CE01") is None

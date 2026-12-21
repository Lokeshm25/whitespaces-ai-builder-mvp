import json

import pytest

from src import views as v


def _text(obj) -> str:
    return json.dumps(obj, default=str)


def test_sponsor_never_sees_private_note(ds):
    for cid in ds.coachees:
        page = v.pathway_view(ds, cid, "Sponsor")
        assert "private_note" not in _text(page) and "Private coach note" not in _text(page)


def test_only_coach_sees_private_note(ds):
    assert "Private coach note" in _text(v.pathway_view(ds, "CE01", "Coach"))
    for role in ("Coachee", "Sponsor", "Partner"):
        assert "Private coach note" not in _text(v.pathway_view(ds, "CE01", role))


def test_only_coach_sees_escalation(ds):
    assert any("wellbeing protocol" in a for a in v.pathway_view(ds, "CE17", "Coach")["alerts"])
    for role in ("Coachee", "Sponsor", "Partner"):
        page = v.pathway_view(ds, "CE17", role)
        assert page["alerts"] == [] and "wellbeing" not in _text(page).lower()


def test_coachee_sees_commitments_sponsor_does_not(ds):
    assert "commitments_kept" in v.pathway_view(ds, "CE01", "Coachee")["goals"][0]["sessions"][0]
    assert "commitments_kept" not in v.pathway_view(ds, "CE01", "Sponsor")["goals"][0]["sessions"][0]


def test_pathway_shows_levels_baseline_latest_trend(ds):
    g = v.pathway_view(ds, "CE01", "Sponsor")["goals"][0]
    assert list(g["levels"]) == ["-2", "-1", "0", "+1", "+2"] and all(g["levels"].values())
    assert g["baseline"] == -1 and g["latest"] is not None and len(g["trend"]) >= 1


def test_missing_baseline_shown_not_hidden(ds):
    g = next(g for g in v.pathway_view(ds, "CE03", "Coach")["goals"] if g["goal_id"] == "G005")
    assert g["baseline"] is None


def test_coach_sees_only_own_caseload(ds):
    rows = v.caseload_view(ds, "Coach", coach_id="C01")
    assert [r["coachee_id"] for r in rows] == ["CE01", "CE02", "CE03", "CE04", "CE05"]
    assert any("wellbeing protocol" in r["flags"] for r in rows)  # CE02


def test_partner_sees_all_without_escalation(ds):
    rows = v.caseload_view(ds, "Partner")
    assert len(rows) == 21
    assert not any("wellbeing" in r["flags"].lower() for r in rows)


@pytest.mark.parametrize("role", ["Sponsor", "Coachee"])
def test_caseload_refused_for_other_roles(ds, role):
    with pytest.raises(PermissionError):
        v.caseload_view(ds, role)


def test_issue_and_ai_access():
    assert v.can_see_issues("Partner") and v.can_see_issues("Coach")
    assert not v.can_see_issues("Sponsor") and not v.can_see_issues("Coachee")
    assert v.can_use_ai("Coach") and not any(v.can_use_ai(r) for r in ("Partner", "Sponsor", "Coachee"))


def _s0014(rows):
    return [r for r in rows if r["field"] == "escalation_flag"]


def test_partner_issues_hide_escalation_detail(ds):
    rows = v.issues_view(ds, "Partner")
    assert len(rows) == len(ds.issues)  # still counted, so the total stays honest
    text = _text(_s0014(rows))
    assert "S0014" not in text and "escalation raised" not in text
    assert rows[-1]["record_id"] == "(hidden)" and rows[-1]["action"] == "(hidden)"  # no position or action hint
    assert rows[-1]["line"] == ""  # blank, not "None", in the table


def test_coach_sees_own_escalation_issue_only(ds):
    assert "escalation raised" in _text(_s0014(v.issues_view(ds, "Coach", "C01")))  # CE02 is Amal's
    assert "S0014" not in _text(_s0014(v.issues_view(ds, "Coach", "C04")))


def test_issues_refused_for_other_roles(ds):
    with pytest.raises(PermissionError):
        v.issues_view(ds, "Sponsor")

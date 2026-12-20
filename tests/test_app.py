"""Drive the real Streamlit app headless: every role renders, and the privacy rules hold on screen."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("AI_ENABLED", "false")  # never call a real model from tests

    def _run(role, coach=None, coachee=None):
        at = AppTest.from_file(APP, default_timeout=30).run()
        at.sidebar.selectbox[0].select(role).run()
        if coach:
            at.sidebar.selectbox[1].select(coach).run()
        if coachee:
            at.sidebar.selectbox[-1].select(coachee).run()
        assert not at.exception, at.exception
        return at

    return _run


def page_text(at) -> str:
    parts = []
    for kind in ("markdown", "caption", "error", "warning", "info", "subheader", "metric"):
        parts += [str(getattr(e, "value", "")) + str(getattr(e, "label", "")) for e in getattr(at, kind)]
    parts += [e.value.to_string() for e in at.dataframe]
    return "\n".join(parts)


@pytest.mark.parametrize("role", ["Partner", "Coach", "Sponsor", "Coachee"])
def test_every_role_renders(app, role):
    app(role)


def test_partner_outcomes_show_formula_and_score(app):
    text = page_text(app("Partner"))
    assert "+1.17" in text and "100%" in text and "equal weights" in text
    assert "11 data issues found" in text


def test_partner_never_sees_wellbeing(app):
    text = page_text(app("Partner", coachee="CE17")).lower()
    assert "wellbeing" not in text and "escalation raised" not in text  # incl. the Data issues tab


def test_coach_sees_wellbeing_alert(app):
    text = page_text(app("Coach", coach="C04", coachee="CE17"))
    assert "Refer under the wellbeing protocol" in text
    assert "Private coach note" in text  # positive control: the collector does see session tables


def test_sponsor_sees_no_note_or_alert(app):
    text = page_text(app("Sponsor", coachee="CE17"))
    assert "Private coach note" not in text and "wellbeing" not in text.lower()
    assert "CE17" in text and "Baseline" in text  # the pathway did render


def test_ai_off_disables_drafting(app):
    at = app("Coach", coach="C01")
    assert "AI:** off" in page_text(at)
    draft = [b for b in at.button if b.label == "Draft with AI"]
    assert draft and draft[0].disabled

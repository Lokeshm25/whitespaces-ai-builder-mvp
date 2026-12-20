import json
import urllib.request

import pytest

from src import ai

GOAL = "Improve delegation so that: team closes reconciliations without escalation"
GOOD = {"-2": "Worse than today", "-1": "No change", "0": "Expected", "+1": "Better", "+2": "Best"}


@pytest.fixture
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network call made")
    monkeypatch.setattr(urllib.request, "urlopen", boom)


def test_ai_off_by_default(monkeypatch):
    monkeypatch.delenv("AI_ENABLED", raising=False)
    monkeypatch.setattr(ai, "_dotenv", lambda: {})
    assert ai.is_enabled() is False


def test_ai_off_makes_no_call(monkeypatch, no_network):
    monkeypatch.setenv("AI_ENABLED", "false")
    with pytest.raises(ai.AIDisabled):
        ai.draft_gas_levels(GOAL, "Delegation")


def test_prompt_contains_only_goal_and_competency():
    # A neutral goal, so any banned word could only come from our own fixed prompt text.
    # (A keyword check on GOAL itself would trip on business "escalation": see ai_log entry 4.)
    msgs = ai.build_gas_prompt("Run monthly 1:1s", "Developing others")
    fixed = json.dumps(msgs[:-1]).lower()
    for banned in ("private", "note", "escalation", "wellbeing", "coachee", "ce0", "session"):
        assert banned not in fixed
    assert msgs[-1] == {"role": "user", "content": "Goal: Run monthly 1:1s\nCompetency: Developing others"}


def test_prompt_states_level_convention():
    text = json.dumps(ai.build_gas_prompt(GOAL, "Delegation"))
    assert "No change from baseline" in text and "Best plausible" in text


def test_draft_signature_cannot_take_notes():
    # Structural guard: the only inputs are the goal text and the competency.
    import inspect
    assert list(inspect.signature(ai.draft_gas_levels).parameters) == ["goal_statement", "competency"]


def test_parse_valid_json():
    assert ai.parse_gas_levels(json.dumps(GOOD)) == GOOD


def test_parse_fenced_json():
    assert ai.parse_gas_levels("```json\n" + json.dumps(GOOD) + "\n```") == GOOD


def test_parse_accepts_unsigned_keys():
    raw = {"-2": "a", "-1": "b", "0": "c", "1": "d", "2": "e"}
    assert list(ai.parse_gas_levels(json.dumps(raw))) == ["-2", "-1", "0", "+1", "+2"]


def test_parse_missing_level_raises():
    with pytest.raises(ai.AIBadOutput):
        ai.parse_gas_levels(json.dumps({k: v for k, v in GOOD.items() if k != "+2"}))


def test_parse_duplicate_levels_raises():
    with pytest.raises(ai.AIBadOutput):
        ai.parse_gas_levels(json.dumps({k: "same" for k in GOOD}))


def test_parse_not_json_raises():
    with pytest.raises(ai.AIBadOutput):
        ai.parse_gas_levels("Sure! Here are your levels:")


def test_warns_when_levels_overlap():
    # Real qwen2.5:7b output (2026-12-21): -1 restates the 0 outcome. See ai_log entry 5.
    ollama_draft = {
        "-2": "Worse than today: AML concerns raised in the following week",
        "-1": "No change from baseline: AML concerns raised within the same week as planned",
        "0": "Expected: AML concerns raised within the same week",
        "+1": "Better than expected: AML concerns raised within the same week and often proactively",
        "+2": "Best plausible: AML concerns not only raised but also resolved within the same week",
    }
    warnings = ai.level_warnings(ollama_draft)
    assert any("-1 and 0" in w for w in warnings)


def test_warns_on_invented_number():
    # Real Groq gpt-oss-120b output (2026-12-21) invented "2-3 days" despite the prompt. See ai_log entry 6.
    groq_draft = {
        "-2": "Worse than today: AML concerns are often not raised within a week",
        "-1": "No change from baseline: AML concerns are raised after a week or later",
        "0": "Expected: AML concerns are raised within the same week",
        "+1": "Better than expected: AML concerns are raised within 2\u20113 days of identification",
        "+2": "Best plausible: AML concerns are raised on the same day they are identified",
    }
    goal = "Improve raising conduct issues early so that: AML concerns raised within the same week"
    warnings = ai.level_warnings(groq_draft, goal)
    assert len(warnings) == 1 and "Level +1" in warnings[0] and "2, 3" in warnings[0]


def test_number_from_goal_is_fine():
    levels = {**ai._EXAMPLE, "0": "Expected: monthly 1:1s held with all 6 direct reports"}
    assert ai.level_warnings(levels, "Monthly 1:1s with all 6 direct reports") == []


def test_no_warning_for_house_style_levels():
    assert ai.level_warnings(ai._EXAMPLE) == []


def test_falls_back_to_second_provider(monkeypatch):
    monkeypatch.setenv("AI_ENABLED", "true")
    monkeypatch.setattr(ai, "providers", lambda: [{"name": "groq"}, {"name": "ollama"}])

    def fake_call(p, messages):
        if p["name"] == "groq":
            raise OSError("HTTP 401")
        return json.dumps(GOOD)

    monkeypatch.setattr(ai, "_call", fake_call)
    levels, used = ai.draft_gas_levels(GOAL, "Delegation")
    assert used == "ollama" and levels == GOOD


def test_all_providers_fail_says_why(monkeypatch):
    monkeypatch.setenv("AI_ENABLED", "true")
    monkeypatch.setattr(ai, "providers", lambda: [{"name": "groq"}, {"name": "ollama"}])

    def fail(p, messages):
        raise OSError(f"{p['name']} down")

    monkeypatch.setattr(ai, "_call", fail)
    with pytest.raises(ai.AIUnavailable, match="groq down.*ollama down"):
        ai.draft_gas_levels(GOAL, "Delegation")


def test_groq_skipped_without_key(monkeypatch):
    monkeypatch.setattr(ai, "_dotenv", lambda: {})
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert [p["name"] for p in ai.providers()] == ["ollama"]


def test_malformed_response_falls_back(monkeypatch):
    """A reasoning model can return content=None; that must fall back, not crash the page."""
    monkeypatch.setenv("AI_ENABLED", "true")
    monkeypatch.setattr(ai, "providers", lambda: [{"name": "groq"}, {"name": "ollama"}])
    monkeypatch.setattr(ai, "_call", lambda p, m: None if p["name"] == "groq" else json.dumps(GOOD))
    assert ai.draft_gas_levels(GOAL, "Delegation") == (GOOD, "ollama")

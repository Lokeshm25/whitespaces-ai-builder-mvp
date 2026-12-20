"""The ONLY place that calls an LLM.

- Off unless AI_ENABLED=true. When off, no network call is ever made.
- Providers speak the OpenAI-style /chat/completions; tried in order (Groq, then local Ollama).
  To add a UAE- or Saudi-hosted model, add one entry in providers().
- Inputs are a goal statement and a competency only: private notes and escalations
  cannot reach the model. Output is a Draft until a human approves it (src/store.py).
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

from src.ingest import LEVEL_KEYS

_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class AIDisabled(Exception):
    pass


class AIUnavailable(Exception):
    pass


class AIBadOutput(Exception):
    pass


def _dotenv() -> dict[str, str]:
    if not _ENV_FILE.exists():
        return {}
    pairs = (ln.split("=", 1) for ln in _ENV_FILE.read_text(encoding="utf-8").splitlines()
             if "=" in ln and not ln.lstrip().startswith("#"))
    return {k.strip(): v.strip() for k, v in pairs}


def _get(name: str, default: str = "") -> str:
    return os.environ.get(name) or _dotenv().get(name) or default


def is_enabled() -> bool:
    return _get("AI_ENABLED", "false").lower() in ("1", "true", "yes")


def providers() -> list[dict]:
    out = []
    if key := _get("GROQ_API_KEY"):
        out.append({"name": "groq", "base_url": "https://api.groq.com/openai/v1", "key": key,
                    "model": _get("GROQ_MODEL", "openai/gpt-oss-120b"), "timeout": 20,
                    "extra": {"reasoning_effort": "low", "include_reasoning": False}})
    out.append({"name": "ollama", "base_url": _get("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1"),
                "key": None, "model": _get("OLLAMA_MODEL", "qwen2.5:7b"), "timeout": 60, "extra": {}})
    return out


def active_provider_names() -> list[str]:
    return [p["name"] for p in providers()] if is_enabled() else []


def _call(p: dict, messages: list[dict]) -> str:
    body = {"model": p["model"], "messages": messages, "temperature": 0.3,
            "response_format": {"type": "json_object"}, **p["extra"]}
    headers = {"Content-Type": "application/json", "User-Agent": "coaching-tracker"}
    if p["key"]:
        headers["Authorization"] = f"Bearer {p['key']}"
    req = urllib.request.Request(f"{p['base_url']}/chat/completions", json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=p["timeout"]) as resp:
        data = json.load(resp)
    try:
        return data["choices"][0]["message"]["content"] or ""  # reasoning models can return content=None
    except (KeyError, IndexError, TypeError) as e:
        raise AIBadOutput(f"unexpected response shape: {str(data)[:80]}") from e


# One example in this dataset's own wording (goals.csv, G001), so drafts match the house style.
_EXAMPLE = {
    "-2": "Worse than today: credit papers accepted first time happens less than now",
    "-1": "No change from baseline",
    "0": "Expected: Credit papers accepted first time most of the time",
    "+1": "Better than expected: Credit papers accepted first time consistently, and others notice",
    "+2": "Best plausible: Credit papers accepted first time every time and coaches peers to do the same",
}


def build_gas_prompt(goal_statement: str, competency: str) -> list[dict]:
    system = (
        "You help a leadership coach write Goal Attainment Scaling (GAS) levels for a BFSI manager's goal. "
        "Write 5 levels describing observable outcomes at work (not plans, not 'I will'). Use this convention: "
        "-2 = Worse than today; -1 = No change from baseline; 0 = Expected outcome; "
        "+1 = Better than expected; +2 = Best plausible outcome. "
        "One short sentence each, starting with that label. Do not invent numbers or names. "
        'Return only JSON with exactly the keys "-2", "-1", "0", "+1", "+2".'
    )
    example_user = "Goal: Improve decision quality so that: credit papers accepted first time\nCompetency: Decision quality"
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": example_user},
        {"role": "assistant", "content": json.dumps(_EXAMPLE)},
        {"role": "user", "content": f"Goal: {goal_statement}\nCompetency: {competency}"},
    ]


def parse_gas_levels(text: str) -> dict[str, str]:
    if not isinstance(text, str):
        raise AIBadOutput(f"no text in the response: {text!r}")
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        data = json.loads(cleaned)
    except ValueError as e:
        raise AIBadOutput(f"not JSON: {text[:80]!r}") from e
    if not isinstance(data, dict):
        raise AIBadOutput("expected a JSON object")
    data = {("+" + k if k in ("1", "2") else k): v for k, v in data.items()}
    levels = {k: str(data.get(k, "")).strip() for k in LEVEL_KEYS}
    if missing := [k for k, v in levels.items() if not v]:
        raise AIBadOutput(f"missing levels {missing}")
    if len(set(levels.values())) < len(LEVEL_KEYS):
        raise AIBadOutput("levels repeat each other")
    return levels


def _body(text: str) -> str:
    """Level text without its label ('Expected: X' -> 'x')."""
    return text.split(":", 1)[-1].strip().lower().rstrip(".")


def level_warnings(levels: dict[str, str], goal: str = "") -> list[str]:
    """Cheap checks shown to the coach next to a Draft. Code can't judge meaning; the human approval can."""
    warnings = []
    goal_numbers = set(re.findall(r"\d+", goal))
    for k in LEVEL_KEYS:
        if added := sorted(set(re.findall(r"\d+", levels[k])) - goal_numbers):
            warnings.append(f"Level {k} contains a number not in the goal ({', '.join(added)}). "
                            "Targets are the coach's call. Check before approving.")
    for lo, hi in zip(LEVEL_KEYS, LEVEL_KEYS[1:]):
        a, b = _body(levels[lo]), _body(levels[hi])
        if a and b and (a in b or b in a):
            warnings.append(f"Levels {lo} and {hi} may describe the same outcome. Check before approving.")
    return warnings


def draft_gas_levels(goal_statement: str, competency: str) -> tuple[dict[str, str], str]:
    """Return (levels, provider name). Raises AIDisabled, AIUnavailable."""
    if not is_enabled():
        raise AIDisabled("AI is switched off (AI_ENABLED=false)")
    if not goal_statement.strip():
        raise ValueError("goal statement is empty")
    messages = build_gas_prompt(goal_statement.strip(), competency.strip())
    errors = []
    for p in providers():
        try:
            return parse_gas_levels(_call(p, messages)), p["name"]
        except (OSError, ValueError, KeyError, AIBadOutput) as e:  # URLError/HTTPError are OSError
            errors.append(f"{p['name']}: {e}")
    raise AIUnavailable("; ".join(errors))

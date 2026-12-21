# 01 — Scope and Stack

- **Date:** 2026-12-20
- **Decider:** Lokesh
- **Status:** Accepted

## D1 — Build Tool A (Coaching Pathway Tracker)

**Context:** three briefs, pick one, about 3 hours, then a 30-minute live round extending it.
**Decision:** Tool A.
**Why:** coaching is the core of the White Spaces model (B measures it, C schedules it); the domain is easy to explain live; all 11 planted errors and every expected number are verified (`findings/01-data-audit.md`); adding a flag live is one function plus one test.
**Rejected:** B (debatable ROI and dropout maths, the highest risk of wrong numbers in 3 hours); C (a strong option, but the calendar and working-day logic takes longer to explain and verify).

## D2 — Python 3.11 + Streamlit + pytest

**Decision:** Streamlit for the UI and pytest for the tests. Python is Lokesh's main language.
**Why:** one language, `streamlit run app.py` makes the 3-command setup easy, and viewing needs no paid service.
**Rejected:** FastAPI + React (two codebases, too slow for the time box).

## D3 — Ingest with stdlib `csv`, not pandas

**Decision:** read every cell as a string with `csv.DictReader`, validate each value, then convert it.
**Why:** pandas silently turns "yes", blanks and 22/09/2026 into types or NaN, which hides exactly the planted errors we must catch. With `csv`, every line number is exact. Pandas (and Altair, for the trend chart) are used only for display in `app.py`; both are pinned in `requirements.txt` because the app imports them directly.

## D4 — Store drafts and approvals in a JSON file, behind one module

**Context:** AI drafts need a "Draft" label plus who approved them and when, saved between runs.
**Decision:** `var/approvals.json`, read and written **only** by `src/store.py` (`save_draft`, `approve`, `list_records`). Writes are atomic (temporary file, then `os.replace`).
**Why:** a few dozen records, one user, one laptop. No install, so the app still runs in 3 commands, and the file is readable in the demo.
**Moving to a database:** swap the body of `src/store.py` for SQLite (built into Python, so no new dependency) or Postgres. The app and tests call the same 3 functions, so nothing else changes. That's about an hour of work.
**Revisit if:** several coaches edit at once, there are real users, or a full audit history is needed.

## D5 — AI: Groq first, local Ollama as backup, through one module

**Context:** no Anthropic API credits. Gulf clients may need models hosted in the UAE or Saudi Arabia.
**Decision:** `src/ai.py` keeps an ordered list of providers that all speak the OpenAI-style `POST /v1/chat/completions`: Groq (`GROQ_API_KEY` in `.env`), then Ollama (`http://127.0.0.1:11434/v1`). It uses a plain HTTP call (stdlib `urllib`), with no SDK. If every provider fails, the UI shows "AI unavailable" and everything else works.
**The switch:** `AI_ENABLED=false` by default. When it's off, `ai.py` never makes a network call.
**Why:** both providers are free. Adding a Gulf-hosted model means adding one entry to the list.

## D6 — Should-haves: AI-drafted GAS levels + splits

**Decision:** (1) the AI drafts the 5 GAS levels from a goal statement and competency; the coach edits and approves; the draft is saved as "Draft" until approved, with the approver and time shown. (2) Splits by finance vs non-finance role and by nationalisation track.
**Why:** (1) shows every AI rule in one feature; (2) costs about 10 minutes because the numbers already exist.

## D7 — Left out on purpose

The pre-session coach brief, the Arabic RTL toggle, login (the brief says a role switch is enough), charts beyond a simple trend line, a database (D4), and deployment. Each is named in the README with its reason.

## D8 — Metric and flag definitions

- **Valid session:** a parseable date on or before AS_OF (2026-12-10), a known goal and coachee, and the goal belongs to that coachee.
- **Latest rating of a goal:** the rating of its most recent valid session that has a valid rating (−2..+2). A goal with none is "not rated yet" and left out.
- **Coachee GAS:** the mean of their goals' latest ratings, with equal weights. **Cohort GAS:** the mean over coachees with at least 1 rated goal. **Share at 0 or above:** coachees with GAS ≥ 0, divided by those coachees.
- **No session in 28 days:** days from the last valid session to AS_OF > 28.
- **Flat rating:** any goal whose last 3 valid ratings are equal.
- **Commitments kept < 50%:** total kept ÷ total made across valid sessions, excluding blocked commitment values.
- **Escalation:** any valid session with escalation = Y after normalising ("yes", "y", "true" → Y; "no", "n", "false" → N). **Any other value is treated as Y and flagged** (fail safe: never miss a wellbeing case). On the Data issues tab, an escalation row's details are shown only to that coachee's coach. Everyone else sees the row counted, with its details hidden.
- **No known coach:** the coachee's `coach_id` isn't in coaches.csv. This flag is visible to the partner, because no coach's caseload lists the coachee, so nobody else would see their flags, an escalation included.
- **Coach over maximum:** unique active coachees (start ≤ AS_OF ≤ end) > `max_active_coachees`. Coachees with an unknown coach are counted under "Unknown (C05)".

## D9 — Models: Groq `openai/gpt-oss-120b`, Ollama `qwen2.5:7b`

- **Date:** 2026-12-21
- **Context:** the plan assumed Llama 3.3 on Groq, but Groq's live model list (checked 2026-12-21) no longer offers it. Groq has `openai/gpt-oss-120b`, `openai/gpt-oss-20b` and `qwen/qwen3.8-27b`. Locally, Ollama has `qwen2.5:7b`, `qwen2.5:3b`, `qwen2.5:1.5b` and `llama3.2:1b`.
- **Test:** the same GAS-levels prompt, in JSON mode, sent to each model.
- **Decision:** Groq `openai/gpt-oss-120b` with `reasoning_effort: "low"` and `include_reasoning: false` (0.7 s; clean, observable levels). Ollama backup `qwen2.5:7b` (about 11 s on a cold start; good levels). Both use `response_format: {"type": "json_object"}`, which both support according to their docs (Context7, 2026-12-21).
- **Rejected:** `qwen/qwen3.8-27b`, which wrote the levels as first-person action plans ("I will delegate…") instead of outcomes someone could observe; `gpt-oss-20b`, because 120b is just as fast on Groq; the smaller local models, which are weaker at following the format.
- **Prompt fix found in testing:** none of the models followed this dataset's level wording on their own (in `goals.csv`, −1 = "No change from baseline"). The prompt states the 5-level convention and includes one example taken from `goals.csv` (G001).
- **Next step for the Gulf:** Groq also hosts `allam-2-7b`, built in Saudi Arabia by SDAIA. It's a candidate for clients who need an Arabic-capable or Saudi-made model, behind the same provider list.

# Coaching Pathway Tracker — instructions for Claude Code

White Spaces AI Builder Intern, build round, **Tool A: 1:1 Coaching Pathway Tracker**. Built by Lokesh.
Deadline: **Tue 22 Dec 2026, 11:59 PM IST** (submit to jyoti@whitespaces.com, subject "Tool A – Lokesh Maheshwari").

## Read first
- Build plan and the single source of truth for tasks: `docs/implementation/01-implementation-plan.md`. Work one phase at a time and tick its boxes.
- Why things are the way they are: `docs/decisions/` (D1, D2, …).
- Verified facts about the data (11 planted errors, expected numbers): `docs/findings/01-data-audit.md`.
- If the plan and the code disagree, stop and ask. Don't silently pick one.

## Architecture in one breath
Python 3.11 · stdlib `csv` ingest → `src/ingest.py` (clean rows + an issue list; defines `AS_OF = 2026-12-10`) → `src/metrics.py` (pure maths) → `src/views.py` (what each role may see) → `app.py` (Streamlit, a role switcher with no login) · `src/ai.py` is the **only** LLM caller (Groq, then local Ollama, both through the OpenAI-style `/v1/chat/completions`; off by default) · `src/store.py` is the **only** storage code (a JSON file in `var/`).

## Hard rules (from the brief; breaking one costs points)
- **Raw CSVs in `data/` are never edited.** Every fix happens in code and is logged as an issue.
- **No bad row used silently.** Every problem becomes an `Issue(file, line, record_id, field, problem, action, note)` with the action `block`, `flag` or `correct`. Validation is rule-based, never hard-coded to a row ID.
- **The LLM never computes or types a number** shown as a metric. Numbers come from `metrics.py` only.
- **All LLM calls go through `src/ai.py`.** The app must work fully with `AI_ENABLED=false` (the default) or with no provider reachable.
- **Every AI output is labelled "Draft"** and records who approved it and when (`src/store.py`).
- **Escalations and private notes never reach the AI.** `ai.py` functions take only a goal statement and a competency. Only the coach sees "Refer under the wellbeing protocol".
- **Access by role:** the sponsor never sees private notes or escalations; the partner sees no escalation details; the coachee sees only their own data. Enforced in `src/views.py` and tested.
- **Synthetic data only.** No real people, clients or companies.
- **No secrets in git.** The Groq key lives in `.env` (git-ignored); `.env.example` holds placeholders.

## Commands
- Setup: `python -m venv .venv` · `.venv\Scripts\activate` (Windows) · `pip install -r requirements.txt` (streamlit, pandas, altair and pytest in one file)
- `data/*.csv` is `-text` in `.gitattributes`: never let git or an editor change its line endings
- Run: `streamlit run app.py`
- Test: `pytest -q`
- Ollama check: `curl http://127.0.0.1:11434/api/version`

## Testing
- Tests first for pure logic: ingest rules, metrics, flags, views (role filtering), store, AI guards and response parsing.
- The UI: run the app and click through every role before saying a phase is done.
- Never claim done without running `pytest -q` and showing the output.

## Workflow
- **Phase loop:** finish a phase (exit check passes, committed) → review **only the next phase** in the plan against the current code, update it if anything changed, and record that under its "Review notes" → then implement it.
- Commit messages: `feat:`, `fix:`, `test:`, `docs:`, `chore:`, with a scope (`feat(ingest): …`).
- Log AI mistakes in `docs/ai_log.md` **when they happen**, with the test that now prevents each one.
- For library code (Streamlit, the Groq and Ollama APIs), check the docs with Context7 first. Don't guess.

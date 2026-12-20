# Coaching Pathway Tracker (Tool A)

A small working tool for White Spaces' 1:1 coaching programme. For each of 21 BFSI managers, it tracks their goals, a Goal Attainment Scaling (GAS) rating every session, and their commitments. It tells a partner who needs attention this week, and shows every coach, sponsor and coachee only what their role should see.

The three build-round briefs read as slices of one platform. I audited all three datasets and started with coaching, because 1:1 expert time is the core of the model: Tool C would schedule those hours, and Tool B would measure whether they worked.

## Run it (3 commands)

Python 3.11 or later.

```bash
pip install -r requirements.txt
streamlit run app.py
pytest -q
```

A virtual environment is optional: run `python -m venv .venv`, then activate it (`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` elsewhere) before the commands above.

The app needs no API key. AI is **off by default**, and everything except AI drafting works without it.

**To turn AI on:** copy `.env.example` to `.env` and set `AI_ENABLED=true`. Then either:
- add a free Groq key (`GROQ_API_KEY`), or
- run Ollama locally (`ollama pull qwen2.5:7b`).

If both are set up, the tool tries Groq first and falls back to Ollama.

## What it does

Choose a role in the sidebar under "View as". There is no login: the brief says a role switch is enough.

| Brief's must-have | Where it is |
|---|---|
| Load the 4 CSVs and catch bad data | All 11 planted errors are found. Each is blocked, flagged or corrected, with its file and line, on the **Data issues** tab. The raw CSVs are never edited. |
| Pathway per coachee | **Pathway** tab: each goal's 5 levels, the baseline, the latest rating, and a trend chart. |
| One way of scoring progress | **Outcomes** tab: the cohort GAS score, the share at or above expected, and the formula on screen. |
| Who needs attention | **Caseload** tab. A coachee is flagged for: no session in more than 28 days, a flat rating over the last 3 sessions, or under 50% of commitments kept. A coachee whose coach isn't on file is flagged for the partner to assign one. A coach is flagged when over their maximum caseload. |
| Wellbeing escalation | Only the coach sees "Refer under the wellbeing protocol". It is never shown to the sponsor or partner, and never sent to the AI. |
| Access by role | The partner sees everything except escalation details. The coach sees their own coachees, including private notes. The sponsor sees goals and progress only. The coachee sees their own data only. |

**Should-haves built:**
- **AI-drafted GAS levels:** the coach types a goal, the AI drafts 5 levels in the house style, and the draft is labelled **Draft** with warnings if two levels overlap or a number was invented. The coach edits and approves it, and the record keeps who approved it, when, and both versions.
- **Outcome splits** by role type and nationalisation track, each with its group size.

**Numbers on 2026-12-10 (the as-of date):** cohort GAS +1.17 across 21 coachees, all 21 at or above expected. Every figure comes from `src/metrics.py` and is asserted in the tests. The AI never computes a number.

## How it's built

```
data/*.csv → src/ingest.py   rule-based checks → clean records + issue list
           → src/metrics.py  GAS score, flags, splits (pure functions)
           → src/views.py    what each role may see
           → app.py          Streamlit
src/ai.py     the only code that calls an LLM (Groq, then Ollama)
src/store.py  the only code that saves anything (var/approvals.json)
```

**Tests:** `pytest -q` runs 93 tests in about 5 seconds, with no network. They cover:
- every planted error, by file, line and action
- the GAS score and every flag
- role filtering (a sponsor never sees a private note)
- AI prompt guards and output parsing
- the store
- the app itself, run headless with Streamlit's AppTest

A hash test fails if anything changes a raw CSV.

## Why a JSON file, not a database

Approved AI drafts are saved to `var/approvals.json`. That suits a few dozen records, one user and one laptop: there is nothing to install, so the tool still runs in 3 commands, and the file is easy to read in the demo.

All storage goes through three functions in `src/store.py`: `save_draft`, `approve` and `list_records`. Moving to a database means rewriting those three function bodies for SQLite (built into Python, so no new dependency) or Postgres. The app and the tests don't change. That's about an hour of work, and it becomes worth doing once several coaches edit at the same time or a full audit trail is needed. See decision D4.

## Left out, and why

| Left out | Why |
|---|---|
| Pre-session coach brief | It would need the AI to read session history, which holds private notes. I'd add it only with notes stripped and the coach approving each brief. |
| Arabic / RTL toggle | It needs translated level text, which isn't in the data. A display toggle without real Arabic content would be cosmetic. |
| Login | The brief says a role switch is enough. Access rules live in one tested module (`src/views.py`), so real login can sit in front of it. |
| Charts beyond one trend line | The partner needs to act, and a table with reasons does that better. |
| Database | See above. |
| Deployment | It runs locally in 3 commands. Hosting would add setup for no gain in a review. |

## More detail

- `docs/partner_memo.md`: the one-page memo for a partner
- `docs/data_issues_log.md`: the 11 data issues, how each is handled, and the test for each
- `docs/ai_log.md`: the AI tools used, and where AI was wrong, how that was caught, and the test that now prevents it
- `docs/decisions/`: decisions D1–D9 (scope, stack, storage, models, metric definitions)
- `docs/implementation/01-implementation-plan.md`: the phase-by-phase build plan

All data is synthetic.

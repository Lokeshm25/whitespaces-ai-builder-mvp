# How the Coaching Pathway Tracker works, end to end

This document walks through the tool the way a user meets it: you start it, pick a role, click a tab or a button, and each step says what happens in the code, which file and function does it, and what you see as a result. All numbers come from the real data in `data/`, as of **2026-12-10**.

---

## 1. The big picture

```
                  ┌───────────────────────── once, at start-up ─────────────────────────┐
data/*.csv ──► src/ingest.py ──► Dataset (clean coaches, coachees, goals, sessions)
 (4 files,       rule-based       + issues (11 problems, each block / flag / correct)
 never edited)   checks           └── cached in memory by Streamlit ──────────────────────┘
                                                  │
                     on every click ──────────────┼─────────────────────────────────────
                                                  ▼
                                         src/metrics.py   pure maths: GAS scores, flags, splits
                                                  │
                                                  ▼
                                         src/views.py     what this role may see
                                                  │
                                                  ▼
                                         app.py           Streamlit draws the page

   AI draft only:  app.py ──► src/ai.py ──► Groq (cloud) ─┐ fallback ─► Ollama (your laptop)
                          ◄── 5 levels + provider name ◄──┘
                   app.py ──► src/store.py ──► var/approvals.json   (Draft → Approved)
```

**Rules that hold everywhere:**

| Rule | Where it's enforced | Proven by |
|---|---|---|
| Raw CSVs are never edited | Nothing writes to `data/` | `tests/test_data_unchanged.py` (SHA-256 of each file) |
| No bad row is used silently | `src/ingest.py` logs every problem as an `Issue` | `tests/test_ingest.py` |
| Numbers come only from code, never from the AI | `src/metrics.py` | `tests/test_metrics.py` |
| Only `ai.py` calls an LLM, and it sees only the goal text and competency | `src/ai.py` | `tests/test_ai.py` |
| Only `store.py` saves anything | `src/store.py` | `tests/test_store.py` |
| Each role sees only what it should | `src/views.py` | `tests/test_views.py`, `tests/test_app.py` |

---

## 2. Start-up: `streamlit run app.py`

1. **Streamlit starts a local web server** (default http://localhost:8501) and runs `app.py` from top to bottom. `.streamlit/config.toml` turns off usage statistics and hides the "Deploy" button.
2. **`get_dataset()` runs once.** It is wrapped in `@st.cache_resource`, so the CSVs are read and checked a single time. Every later click reuses the same in-memory `Dataset`; restart the app to re-read the files.
3. **`load_dataset()` (`src/ingest.py`) reads the 4 files in a fixed order.** Each step checks references against the step before, so the order matters:

| Step | File | What is checked | What happens to a bad row |
|---|---|---|---|
| 1 | `coaches.csv` (4 rows) | duplicate ID; `max_active_coachees` must be a positive number | duplicate → **block**; bad maximum → **flag**, treated as no limit |
| 2 | `coachees.csv` (22 rows) | duplicate ID; readable engagement dates; start ≤ end; coach exists | duplicate → **block** (CE07, line 23); unknown coach → **flag**, kept as "Unknown (C05)" (CE21) |
| 3 | `goals.csv` (50 rows) | duplicate ID; coachee exists; baseline −2..+2; all 5 level texts written | unknown coachee → **block** (G050 → CE99); blank baseline → **flag**, shown "not recorded" (G005) |
| 4 | `sessions.csv` (245 rows) | duplicate ID; date readable and on or before 2026-12-10; goal and coachee exist and match; date inside the engagement; rating −2..+2; commitments kept ≤ made; escalation and sponsor check-in are Y/N | see the session rules below |

Before any of these checks, `_read()` blocks a row whose number of fields doesn't match the header (for example, an unquoted comma inside a note), so one broken line can't crash the load.

**Session rules (step 4), in order:**

| Problem | Action | Example in the data |
|---|---|---|
| Date can't be read at all | block: session left out | (none) |
| Date written DD/MM/YYYY | **correct**: read as ISO, noted | S0212 `22/09/2026` → 2026-09-22 |
| Date after 2026-12-10 | **block**: left out of every calculation | S0125 dated 2026-12-18 |
| Goal or coachee unknown, or they don't belong together | block | (none) |
| Date outside the coachee's engagement | **flag**: kept for a human to check | S0161 |
| Rating blank | **flag**: session kept, left out of the trend | S0058 |
| Rating outside −2..+2 | **block the rating** only; date and commitments still used | S0023 rating 3 |
| Commitments impossible (kept > made, negative, unreadable) | **block both values** from the commitment rate | S0092 kept 5 of 3 |
| Escalation written "yes" / "true" / "1" (or "no" / "false" / "0") | **correct** to Y (or N) | S0014 "yes" → Y |
| Escalation is anything else ("maybe", blank) | **flag**, and treated as **Y**: never miss a wellbeing case | (none) |
| Sponsor check-in is anything else | flag, treated as N | (none) |

4. **The result** is a `Dataset` holding 4 coaches, 21 coachees, 49 goals and 244 sessions, plus `issues`: **11 entries** (5 block, 4 flag, 2 correct). Sessions are sorted by goal, then date, so a goal's ratings come out oldest first.
5. Each `Issue` records `file, line, record_id, field, problem, action, note`. An escalation issue also carries `coachee_id` and `coach_only=True`, so the Data issues tab knows whose coach may see it.

---

## 3. How Streamlit reacts to a click

Streamlit has no separate "click handlers". **Every interaction (picking a role, switching tabs inside the page, pressing a button) reruns `app.py` from the top**, with the widget values kept in the browser session. In practice:

- The dataset is not re-read (cached). The maths in `metrics.py` is recomputed each time; it takes milliseconds on this data.
- `views.py` is called again with the new role, so what you see always comes from the same tested rules.
- Saved AI drafts live in `var/approvals.json`, so they survive reruns and restarts.

---

## 4. The sidebar

### "View as" (role switch)
- **You pick** Partner, Coach, Sponsor or Coachee (`views.ROLES`). There is no login: the brief says a role switch is enough.
- **Behind it:** the value becomes `role`, which decides two things below: which tabs exist, and what every `views.*` function returns.

### "Coach" (Coach role only)
- **You pick** one of the 4 coaches, for example "Coach Omar (C04)".
- **Behind it:** `coach_id` is set, and `my_coachees` becomes only that coach's coachees (`coach_id` match in `coachees.csv`). Every coach-level screen is limited to this list.

### "Coachee" / "I am" / "Coachee I sponsor"
- The label changes with the role. For Partner, Sponsor and Coachee the list holds all 21 coachees (with no login, you choose who you are). For a Coach it holds only their own coachees.
- **Behind it:** `coachee_id` is set and feeds the Pathway tab.

### "AI on" toggle and the AI badge
- **The real switch is `AI_ENABLED` in `.env`** (default `false`). `ai.is_enabled()` reads it at every rerun; a value set in the environment beats `.env`.
- If `.env` says off: there is no toggle, and the badge says "**AI:** off. Everything except AI drafts still works."
- If `.env` says on: you get a toggle, on by default. Turning it off disables AI **for your browser session only**; other users are not affected. The badge then lists the providers in order, for example "**AI:** on (groq → ollama)". Groq only appears if `GROQ_API_KEY` is set.

---

## 5. The tabs, by role

| Role | Tabs |
|---|---|
| Partner | Outcomes · Caseload · Pathway · Data issues |
| Coach | Caseload · Pathway · AI draft · Data issues |
| Sponsor | Pathway |
| Coachee | My pathway |

The AI draft tab appears only where `views.can_use_ai(role)` is true (Coach). Data issues appears only where `views.can_see_issues(role)` is true (Partner, Coach).

### 5.1 Outcomes (Partner)
**You see:** "Cohort GAS score **+1.17**", "Coachees at 0 or above **100%**", the formula in a blue box, and two tables split by group.

**Behind it:**
1. `metrics.cohort_summary(ds)` → `_scores()` → `coachee_gas()` for each coachee.
2. `coachee_gas()` takes each of the coachee's goals (`coachee_goals`) and that goal's **latest valid rating** (`goal_ratings`, which skips blank or blocked ratings), then averages them with equal weights.
   - Example, CE11: goal G024's latest rating is 0 (2026-12-01) and G025's is +1 (2026-11-03), so the score is (0 + 1) ÷ 2 = **+0.50**.
   - If the future-dated S0125 (rating +2 on G025, dated 2026-12-18) had been let in, G025's latest would be +2 and CE11 would score (0 + 2) ÷ 2 = 1.00: double. That's why it is blocked.
3. The cohort score is the mean of the 21 coachee scores = 1.1667, shown as **+1.17**. All 21 are ≥ 0, so the share is 100%.
4. The formula text is the constant `metrics.GAS_FORMULA`, so what's on screen is exactly what the code does.
5. `metrics.split_summary(ds, "role_type")` and `split_summary(ds, "nationalisation_track")` group the same scores:
   - Finance +1.32 (n=11), Non-finance +1.00 (n=10)
   - Saudisation +0.88 (4), Emiratisation +1.03 (6), None +1.35 (11)

   The caption warns that groups of 4 to 11 people are signals, not proof.

### 5.2 Caseload (Partner and Coach)
**You see:** a line such as "5 of 21 coachees need action", then a table of every coachee (ID, name, coach, GAS score, flags) with the flagged ones first, and below it a coach capacity table.

**Behind it:**
1. `views.caseload_view(ds, role, coach_id)`:
   - **Partner:** every coachee; coach-only flags (the escalation) are left out.
   - **Coach:** only that coach's coachees, with every flag, including the escalation.
   - **Sponsor or Coachee:** refused with `PermissionError`; they never get this tab anyway.
2. For each coachee, `metrics.coachee_flags()` runs every check in the `FLAGS` list. Each check returns a reason sentence, or nothing:

| Flag | Function | Rule | Fires for |
|---|---|---|---|
| No session in 28 days | `flag_no_recent_session` | last valid session more than 28 days before 2026-12-10 | CE05, CE12: "Last session 2026-10-31 (40 days ago)" |
| Flat rating | `flag_flat_rating` | any goal whose last 3 valid ratings are equal | CE08: G017, G018 |
| Low commitments | `flag_low_commitments` | kept ÷ made < 50%, leaving out blocked values | CE14: "Kept 5 of 35 commitments (14%)" |
| No known coach | `flag_no_known_coach` | coach ID not in coaches.csv | CE21: "Coach C05 isn't in coaches.csv: assign a coach" |
| Escalation (**coach only**) | `flag_escalation` | any valid session with escalation = Y | CE02 (S0014), CE17 (S0190) |

3. **Coach only:** above the table, a red banner for each escalated coachee, for example "Coachee 17 (CE17): Refer under the wellbeing protocol (session S0190)". For Coach Amal this includes CE02, whose escalation came from the "yes" that ingest corrected to Y. A strict check that accepted only "Y" would have missed it.
4. **Coach capacity:** `metrics.coach_caseload(ds)` counts *active* coachees (engagement start ≤ 2026-12-10 ≤ end) per coach against `max_active_coachees`. Coach Omar has 6 against a maximum of 4, so "Over max: YES". CE21 is counted under "Unknown (C05)". The partner sees every coach; a coach sees only their own row.

### 5.3 Pathway / My pathway (every role)
**You see:** the coachee's name and details, their GAS score, then for each goal: the statement, a 5-level table marking *baseline* and *latest*, a trend chart from −2 to +2, and a sessions table.

**Behind it:** `views.pathway_view(ds, coachee_id, role)` builds the whole page. The role decides what goes in:

| Item | Coach | Coachee | Sponsor | Partner |
|---|---|---|---|---|
| Goals, levels, baseline, latest, trend, score | ✓ | ✓ | ✓ | ✓ |
| Session date and rating | ✓ | ✓ | ✓ | ✓ |
| Commitments made and kept | ✓ | ✓ | – | – |
| Sponsor check-in | ✓ | – | – | – |
| **Private note** | ✓ | – | – | – |
| **"Refer under the wellbeing protocol" alert** | ✓ | – | – | – |

- The columns each role gets are set in `views._SESSION_FIELDS`. Fields that aren't allowed are never put into the dictionary at all, rather than hidden later, so the UI can't show them by mistake. `test_sponsor_never_sees_private_note` searches the whole sponsor output for the note.
- The baseline and latest markers are placed with `LEVEL_KEYS[rating + 2]`, so rating −2 maps to row "−2", and so on.
- A blank baseline shows "not recorded" (G005). A goal with no valid rating shows "not rated yet" and is left out of the score.
- The red alert says "Visible to the coach only; never sent to the AI."

### 5.4 Data issues (Partner and Coach)
**You see:** "11 data issues found: 5 blocked (left out), 4 flagged (kept, shown with a warning), 2 corrected (in code, never in the file)", and a table with every issue's file, line, record, field, problem, action and note.

**Behind it:**
1. The count line uses `ds.issues` directly, so the total is always honest.
2. The table comes from `views.issues_view(ds, role, coach_id)`:
   - Escalation issues (`coach_only=True`) are shown in full **only** to the coach of that coachee. Example: S0014 belongs to CE02, so Coach Amal sees "escalation_flag is 'yes' … escalation raised for the coach".
   - **Everyone else** (the partner, other coaches) sees that row moved to the end, with the line left blank, record, action and details replaced by "(hidden)" and "Details are visible to the coachee's coach only".
   - **Sponsor and Coachee:** refused (`PermissionError`).
3. The table is sized to show all rows without scrolling.

### 5.5 AI draft (Coach)
This is the one place the AI is used. Step by step:

1. **You pick** a coachee (only your own), type a **goal statement** (for example "Improve delegation so that: team closes month-end without escalation") and a **competency**.
2. **The "Draft with AI" button** is disabled if AI is off (with the reason shown) or the goal is empty.
3. **You click it** → `ai.draft_gas_levels(goal, competency)`:
   1. It checks `is_enabled()` again; if off, it refuses without any network call.
   2. `build_gas_prompt()` builds the messages:
      - **System:** the 5-level house convention (−2 Worse than today, −1 No change from baseline, 0 Expected, +1 Better than expected, +2 Best plausible), "observable outcomes, not 'I will' plans", "Do not invent numbers or names", and "return JSON with keys −2…+2".
      - **One worked example:** goal G001 from the real data, as a user and assistant pair.
      - **Your goal and competency:** nothing else. The function cannot even receive a note or an escalation (`test_draft_signature_cannot_take_notes`).
   3. It tries each provider in order (`providers()`):
      - **Groq** `openai/gpt-oss-120b` (only if `GROQ_API_KEY` is set), with a 20-second timeout, low reasoning effort, and the reasoning hidden.
      - **Ollama** `qwen2.5:7b` at `http://127.0.0.1:11434/v1`, with a 60-second timeout.

      Both get the same plain HTTP `POST /chat/completions` (stdlib `urllib`, no SDK), with temperature 0.3 and JSON mode on.
   4. `_call()` checks the reply's shape. `parse_gas_levels()` removes code fences, accepts "1"/"2" as "+1"/"+2", and requires all 5 levels, non-empty and all different. A bad reply raises `AIBadOutput`, and the next provider is tried.
   5. If every provider fails, you see "AI unavailable: groq: …; ollama: …", and the rest of the app works as normal.
4. **On success:** `store.save_draft("gas_levels", coachee_id, {goal, competency, 5 levels}, provider)` appends a record to `var/approvals.json` with `status: "draft"`, `label: "Draft"` and a UTC timestamp.
5. **The page reruns and shows the pending draft:** "Draft · from groq · 2026-12-21 10:15 UTC · not yet approved".
6. **`ai.level_warnings()` shows yellow warnings**, which never block:
   - a level contains a number that isn't in your goal ("2–3 days": targets are the coach's decision);
   - two neighbouring levels describe the same outcome (a coach couldn't tell them apart).
7. **You edit any of the 5 boxes** and click **"Approve as Coach Omar"** → `store.approve(id, "Coach Omar", final levels)` sets `status: "approved"`, `label: "Approved"`, `approved_by` and `approved_at`, and keeps **both** the AI's original (`payload`) and your final version (`final_payload`). Approving twice is refused.
8. **History** lists every draft with provider, created time, approver and approval time. Each approved draft opens to show the final levels, with "*(edited by coach)*" next to every line you changed.

A record in `var/approvals.json` looks like this:
```json
{"id": "3f9c2a1b", "kind": "gas_levels", "subject_id": "CE17",
 "status": "approved", "label": "Approved",
 "payload":       {"goal": "…", "competency": "…", "-2": "…", "-1": "…", "0": "…", "+1": "…raised within 2-3 days…", "+2": "…"},
 "final_payload": {"goal": "…", "competency": "…", "-2": "…", "-1": "…", "0": "…", "+1": "…raised within the same week, consistently…", "+2": "…"},
 "provider": "groq", "created_at": "2026-12-21T10:15:02+00:00",
 "approved_by": "Coach Omar", "approved_at": "2026-12-21T10:16:40+00:00"}
```
Writes are atomic: the file is written to `approvals.tmp` first, then swapped in with `os.replace`, so a crash never leaves half a file. To start the demo with a clean history, delete `var/approvals.json`.

---

## 6. Three traces from data row to screen

**A. The "yes" that became a wellbeing alert**
`sessions.csv` line 15: `S0014,G003,CE02,2026-11-13,1,3,3,Y,…,yes`
1. `_yes_no()` sees "yes" → it's not exactly "Y", but "YES" is in the accepted set → corrected to **True**, and an Issue is logged (correct, coach-only, coachee CE02).
2. `flag_escalation(ds, "CE02")` finds S0014 → "Refer under the wellbeing protocol (session S0014)".
3. Coach Amal: red banner on Caseload and Pathway, and the full row on Data issues. Partner: no banner, no flag, and a "(hidden)" row on Data issues. Sponsor: nothing.

**B. The session from the future**
`sessions.csv` line 126: `S0125,G025,CE11,2026-12-18,2,…`
1. The date is after 2026-12-10 → **block**, and the session is never added to `ds.sessions`.
2. G025's latest valid rating stays +1 (S0124), so CE11 scores +0.50, not 1.00.
3. Data issues: "dated 2026-12-18, after the as-of date 2026-12-10 · block · Session left out of every calculation".

**C. The coachee with no coach**
`coachees.csv` line 22: CE21 with coach C05, who isn't in `coaches.csv`.
1. **Flag**: kept, with `coach_known = False`.
2. No coach's caseload lists CE21, so `flag_no_known_coach` makes it visible to the partner: "Coach C05 isn't in coaches.csv: assign a coach".
3. Capacity table: "Unknown (C05)", 1 active.

---

## 7. Configuration and files on disk

| File | Purpose | In git? |
|---|---|---|
| `data/*.csv` | the 4 source files, byte-for-byte as given (`.gitattributes` stops line-ending changes) | yes |
| `.env` | `AI_ENABLED`, `GROQ_API_KEY`, `GROQ_MODEL`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | **no** (holds the key) |
| `.env.example` | the same keys with safe defaults | yes |
| `.streamlit/config.toml` | no usage statistics, Deploy button hidden | yes |
| `var/approvals.json` | AI drafts and approvals | no (runtime data) |
| `CLAUDE.md` | rules and commands for Claude Code when working on this repo | yes |

---

## 8. Tests: `pytest -q` (93 tests, about 5 seconds, no network)

| File | What it proves |
|---|---|
| `test_data_unchanged.py` | the 4 CSVs still match their SHA-256 fingerprints |
| `test_ingest.py` | all 11 planted errors are found with the right file, line and action; nothing else is flagged; counts are 21 / 49 / 244; "yes" → Y; an unknown value → Y and flagged; malformed rows are blocked |
| `test_metrics.py` | cohort +1.167 with 21 of 21; CE11 = 0.5; the blank-rating fallback; splits; every flag fires for exactly the expected coachees; the escalation is hidden without coach scope; coach capacity |
| `test_views.py` | the sponsor never sees a note; only the coach sees the escalation; a coach sees only their own caseload; the partner sees everyone without escalation; the issues tab hides escalation detail except from the owning coach |
| `test_ai.py` | the prompt holds the convention and only the goal and competency; JSON parsing and its failures; warnings for invented numbers and overlapping levels; Groq → Ollama fallback, including a reply with no content; AI off means no call |
| `test_store.py` | save → approve → list; approving twice is refused; an unknown ID raises an error; a missing file means no records |
| `test_app.py` | the real app, run headless with Streamlit's AppTest: every role renders; the partner sees +1.17 and the formula, and never sees wellbeing detail on any tab; the coach does see the alert and notes (a control test); the sponsor sees no note; AI off disables the draft button |

Tests that need the network fake it: `test_ai.py` replaces the HTTP call, so the suite runs offline and costs nothing.

---

## 9. How to change things

| Change | Where | Steps |
|---|---|---|
| New caseload flag | `src/metrics.py` | write `flag_x(ds, coachee_id) -> str or None`, add one `Flag(...)` line to `FLAGS`, add a test listing the exact coachees it should fire for. The Caseload tab picks it up on its own. |
| Different threshold | `src/metrics.py` | change `NO_SESSION_DAYS`, `FLAT_WINDOW` or `MIN_COMMITMENT_RATE`; the tests show which expectations move |
| New data check | `src/ingest.py` | add a rule in the right loader that calls `log(…, "block" / "flag" / "correct", note)` |
| Who sees what | `src/views.py` | `_SESSION_FIELDS`, `can_see_issues`, `can_use_ai`, or the `*_view` functions, plus a test |
| Another AI model | `src/ai.py` | add one entry to `providers()`, or change `GROQ_MODEL` / `OLLAMA_MODEL` in `.env` |
| A real database | `src/store.py` | rewrite `save_draft`, `approve` and `list_records` for SQLite or Postgres; nothing else changes |

# 01 — Implementation Plan: Coaching Pathway Tracker

> **Phase loop (Lokesh's rule):** finish phase N (exit check passes, committed) → **review phase N+1 only**: check it against the code as it now is, and update its tasks, signatures, tests or expected values if anything changed → note what changed under that phase's "Review notes" → then implement it.
>
> **For Claude Code:** work one phase per session. Before starting a phase, read **Global constraints** and that phase only. Tick boxes in the same commit as the work. Tests come first for every pure-logic task. A phase is done only when its **Exit check** passes and its output has been shown.

**Goal:** a Streamlit app that loads the 4 Tool A CSVs, validates them (all 11 planted errors caught and listed), computes GAS scores and 5 caseload flags, shows 4 role views with correct access, and offers an AI-drafted, human-approved set of GAS levels. It runs in 3 commands and works fully with AI off.

**Time budget:** about 3 hours of build (Phases 1–5) plus docs and submission (Phases 6–7). Deadline Tue 22 Dec 2026, 11:59 PM IST.

---

## Global constraints (apply to every phase)

- Python 3.11, Streamlit, pytest. Runtime dependencies: `streamlit` only (pandas comes with it). Dev: `pytest`. **No other dependencies** without a decision entry.
- `AS_OF = date(2026, 12, 10)` is defined once, in `src/ingest.py` (moved from metrics in the Phase 2 review), and imported everywhere else.
- `data/` holds the 4 CSVs **byte-for-byte unchanged**. Phase 1 adds a test that checks their SHA-256 hashes.
- Every data problem becomes an `Issue`. Validation is **rule-based**: no `if id == "S0014"` anywhere in `src/`. Tests may name IDs; source code may not.
- Only `src/ai.py` makes network calls. Only `src/store.py` touches `var/`.
- Never show a number that `metrics.py` didn't compute.
- Commit style: `feat(ingest): …`, `test(metrics): …`, `docs: …`. Commit at the end of each phase, after `pytest -q` passes (only when Lokesh says to commit).
- When an AI tool (Claude Code, Gemini, Groq) produces something wrong, add a `docs/ai_log.md` entry **straight away**, with the test that now catches it.

## Final file map

```
whitespaces-ai-builder-mvp/
├── app.py                    # Streamlit entry: sidebar role switch → render view
├── src/
│   ├── __init__.py
│   ├── ingest.py             # load_dataset(data_dir) -> Dataset (clean rows + issues)
│   ├── metrics.py            # AS_OF, gas scores, flags, splits (pure functions)
│   ├── views.py              # role → what that role may see (pure, tested)
│   ├── store.py              # JSON drafts and approvals (the only storage)
│   └── ai.py                 # the only LLM caller; AI_ENABLED switch; providers
├── tests/
│   ├── conftest.py           # fixture: dataset loaded once from data/
│   ├── test_data_unchanged.py
│   ├── test_ingest.py
│   ├── test_metrics.py
│   ├── test_views.py
│   ├── test_store.py
│   └── test_ai.py
├── data/                     # 4 raw CSVs (unchanged)
├── var/                      # approvals.json (git-ignored, created at runtime)
├── docs/                     # this folder
├── .env.example  .gitignore  .gitattributes  requirements.txt  pytest.ini
├── CLAUDE.md  README.md
```

## Shared data shapes (defined in `src/ingest.py`, used everywhere)

```python
@dataclass(frozen=True)
class Issue:
    file: str          # "sessions.csv"
    line: int          # 1-based CSV line (header = 1)
    record_id: str     # "S0014"
    field: str         # "escalation_flag" or "*" for the whole row
    problem: str       # plain English: "escalation_flag is 'yes', expected Y or N"
    action: str        # "block" | "flag" | "correct"
    note: str          # what the tool did: "Treated as Y; escalation raised"

@dataclass
class Dataset:
    coaches: dict[str, dict]      # coach_id -> row (typed: max_active_coachees: int)
    coachees: dict[str, dict]     # coachee_id -> row (dates as date; coach_known: bool)
    goals: dict[str, dict]        # goal_id -> row (baseline: int | None)
    sessions: list[dict]          # valid sessions only, sorted by (goal_id, date);
                                  # gas_rating: int | None; made/kept: int | None;
                                  # escalation: bool; sponsor_checkin: bool; line: int
    issues: list[Issue]
```

Blocked rows are **not** in `Dataset` (they appear only in `issues`). Flagged and corrected rows **are** in `Dataset`, with the problem value set to `None` where needed.

---

## Phase 0 — Docs ✅
- [x] `CLAUDE.md`, `CLAUDE.local.md`, `.gitignore`
- [x] `docs/README.md`, plans 01–03, findings 01–02, decisions D1–D8, this plan
- [x] `docs/ai_log.md` (started), `docs/data_issues_log.md` (draft), `docs/partner_memo.md` (placeholder)

## Phase 1 — Scaffold (≈ 10 min) ✅

**Review notes (2026-12-20, before implementing):**
- This repo has `core.autocrlf=true` and the CSVs use LF line endings. A Windows clone would turn them into CRLF and break the hash test (the data would look edited). Added task 1.0: `.gitattributes` with `data/*.csv -text`, so git keeps the bytes exact.
- "3 commands" doesn't fit venv activation, which differs by operating system. Dropped `requirements-dev.txt`: one `requirements.txt` with streamlit and pytest. README commands: `pip install -r requirements.txt` → `streamlit run app.py` → `pytest -q`, with a venv as an optional extra. The final file map is updated to match.
- `tests/conftest.py` moves to Phase 2: there's no dataset to load until then.

**Files:** `.gitattributes`, `requirements.txt`, `pytest.ini`, `.env.example`, `src/__init__.py`, `data/*.csv`, `tests/test_data_unchanged.py`, `app.py` (stub)

- [x] 1.0 `.gitattributes`: `data/*.csv -text` (byte-exact on every operating system)
- [x] 1.1 Copy the 4 CSVs from `Given Task Details/toolA_coaching/toolA_coaching/` to `data/` (copy, never open and re-save in Excel).
- [x] 1.2 `requirements.txt`: `streamlit` and `pytest`, each pinned to the version installed.
- [x] 1.3 `pytest.ini`: `testpaths = tests`, `pythonpath = .`
- [x] 1.4 `.env.example`:
  ```
  AI_ENABLED=false
  GROQ_API_KEY=
  GROQ_MODEL=          # set in Phase 4 after checking Groq's model list
  OLLAMA_BASE_URL=http://127.0.0.1:11434/v1
  OLLAMA_MODEL=qwen2.5:7b
  ```
- [x] 1.5 `tests/test_data_unchanged.py`: SHA-256 of each `data/*.csv` equals the hash recorded today, so we can prove the raw files were never edited.
- [x] 1.6 `app.py` stub: `st.title("Coaching Pathway Tracker")`.
- [x] 1.7 Create `.venv`, `pip install -r requirements.txt`, `pytest -q` → 4 passed; `streamlit run app.py` shows the title.

**Exit check:** `pytest -q` is green and the app opens. Commit `chore: scaffold`.

## Phase 2 — Ingest and validation (TDD, ≈ 35 min) ✅

**Review notes (2026-12-20, before implementing):**
- `AS_OF` moves from `metrics.py` to `ingest.py`. Rule S2 needs it and `metrics` imports `ingest`, so keeping it in metrics would create a circular import. `metrics.py` imports it from ingest (still defined in one place). The global constraint is updated.
- Line numbers come from `csv.DictReader.line_num` (the physical line), not from counting rows, so they stay right if a quoted field ever spans several lines.
- Files are read with `encoding="utf-8-sig"`, so a file re-saved in Excel with a BOM still loads.
- `tests/conftest.py` (moved from Phase 1) provides a `ds` fixture loaded once per session, plus a `make_data(tmp_path, edits)` helper that copies `data/` and changes one cell, for the fail-safe tests.

**File:** `src/ingest.py` · **Tests:** `tests/test_ingest.py`, `tests/conftest.py`

Public API: `load_dataset(data_dir: Path = Path("data")) -> Dataset`. Helpers are private (`_read`, `_parse_date`, `_parse_rating`, `_norm_yn`).

Rules, in this order (each rule produces one `Issue` with the given action):

**coaches.csv**
- [x] C1 duplicate `coach_id` → block the later row
- [x] C2 `max_active_coachees` not a positive int → flag; treated as no limit

**coachees.csv**
- [x] CE1 duplicate `coachee_id` → block the later row; the note says "exact duplicate" if every field matches
- [x] CE2 `coach_id` not in coaches → flag; keep the row, `coach_known=False`
- [x] CE3 `engagement_start` / `engagement_end` not parseable → block
- [x] CE4 start > end → flag

**goals.csv**
- [x] G1 `coachee_id` not in (valid) coachees → block
- [x] G2 `baseline_rating` blank → flag, baseline = None; not an int in −2..2 → flag, baseline = None
- [x] G3 any of the 5 level texts blank → flag

**sessions.csv** (needs coachees and goals loaded first)
- [x] S1 date: ISO → ok; `DD/MM/YYYY` → correct with a note "read as YYYY-MM-DD"; anything else → block
- [x] S2 date > AS_OF → block ("after the as-of date 2026-12-10")
- [x] S3 `goal_id` unknown or blocked → block; `coachee_id` unknown → block; the goal's coachee ≠ the row's coachee → block
- [x] S4 date outside the coachee's engagement window → flag, keep
- [x] S5 `gas_rating` blank → flag, rating = None; not an int in −2..2 → block the value, rating = None, row kept
- [x] S6 made/kept not non-negative ints, or kept > made → block the values, both = None, row kept
- [x] S7 `escalation_flag` normalised: Y/YES/TRUE/1 → True; N/NO/FALSE/0 → False; anything other than exact "Y"/"N" → correct with a note. **Unknown values → True plus a flag (fail safe)**
- [x] S8 `sponsor_checkin`: same normalisation as S7, but unknown → False plus a flag
- [x] S9 duplicate `session_id` → block the later row

**Tests (write first, see them fail, then implement):**
- [x] `test_all_planted_errors_found` — a parametrised table of the 11 rows from `findings/01-data-audit.md`: (file, line, record_id, action). Each must exist in `issues`.
- [x] `test_no_unexpected_issues` — `len(issues) == 11`. (If a rule fires on clean data, that's a bug, or a 12th finding to add to the audit.)
- [x] `test_duplicate_coachee_counted_once` — `len(ds.coachees) == 21`
- [x] `test_orphan_goal_blocked` — `"G050" not in ds.goals`; `len(ds.goals) == 49`
- [x] `test_yes_escalation_normalised` — the S0014 session has `escalation is True` ← **guards the "strict == 'Y'" trap**
- [x] `test_unknown_escalation_value_fails_safe` — a tiny temporary CSV with `escalation_flag="maybe"` → True plus a flag issue
- [x] `test_non_iso_date_corrected` — S0212's date is `date(2026, 9, 22)`
- [x] `test_future_session_blocked` — no session dated after AS_OF; `len(ds.sessions) == 244`
- [x] `test_bad_values_nulled_not_dropped` — S0023 is present with rating None; S0092 is present with made/kept None
- [x] `test_unknown_coach_kept` — CE21 is present with `coach_known is False`

- [x] (added) `test_real_escalation_kept`, `test_unparseable_date_blocked`, `test_missing_baseline_is_none`, `test_session_before_engagement_kept`, `test_types_converted`

**Result:** 29 passed; the issue log matches the audit exactly (11 issues: 5 block, 4 flag, 2 correct). Dataset: 4 coaches, 21 coachees, 49 goals, 244 sessions.

**Exit check:** `pytest -q` is green; `issues` has exactly 11 entries matching the audit table. Commit `feat(ingest): validation with issue log`.

## Phase 3 — Metrics and flags (TDD, ≈ 35 min) ✅

**Review notes (2026-12-20, before implementing):**
- `AS_OF` is imported from `src.ingest` (the Phase 2 change), not defined here.
- `ds.sessions` is already sorted by (goal_id, date), so trend and latest-rating need no extra sorting.
- "Coach over maximum" describes a coach, not a coachee, so it stays in `coach_caseload()` and not in the per-coachee `FLAGS` list.
- Flat rating needs at least `FLAT_WINDOW` valid ratings on a goal; blank or blocked ratings are skipped, not treated as a change.
- `goal_ratings()` also serves the Phase 5 trend chart, so nothing extra is needed for it.

**File:** `src/metrics.py` · **Tests:** `tests/test_metrics.py`

```python
AS_OF = date(2026, 12, 10)
GAS_FORMULA = "Coachee GAS = mean of the latest rating on each goal (equal weights). Cohort GAS = mean of coachee GAS. Share ≥ 0 = coachees with GAS ≥ 0 ÷ coachees rated."

def goal_ratings(ds) -> dict[str, list[tuple[date, int]]]      # valid ratings in date order
def latest_rating(ds, goal_id) -> int | None
def coachee_gas(ds, coachee_id) -> float | None
def cohort_summary(ds) -> dict   # {"mean": 1.167, "n": 21, "at_or_above_0": 21, "share": 1.0}
def split_summary(ds, field) -> dict[str, dict]  # field in {"role_type", "nationalisation_track"} -> {value: {"n", "mean"}}

# Flags: one small function each, all registered in FLAGS (the live round adds one here)
def flag_no_recent_session(ds, coachee_id) -> str | None   # returns a reason string or None
def flag_flat_rating(ds, coachee_id) -> str | None
def flag_low_commitments(ds, coachee_id) -> str | None
def flag_escalation(ds, coachee_id) -> str | None          # marked coach_only=True
FLAGS = [Flag("no_recent_session", "No session in 28 days", flag_no_recent_session, coach_only=False), ...]
def coachee_flags(ds, coachee_id, include_coach_only: bool) -> list[tuple[str, str]]
def coach_caseload(ds) -> list[dict]  # coach_id, name, active, max, over_max: bool (includes "Unknown (C05)")
```

Thresholds are named constants at the top: `NO_SESSION_DAYS = 28`, `FLAT_WINDOW = 3`, `MIN_COMMITMENT_RATE = 0.5`.

**Tests (expected values from `findings/01-data-audit.md`):**
- [x] `test_cohort_gas` — mean == approx(1.167, abs=0.001), n == 21, share == 1.0
- [x] `test_gas_formula_by_hand` — CE01's GAS equals a hand-computed mean of its goals' latest ratings
- [x] `test_future_session_excluded_from_gas` — CE11's GAS == 0.5 (it would be 1.0 if S0125 leaked through)
- [x] `test_missing_rating_skipped_in_trend` — S0058 (blank rating) is left out of G012's trend (4 points, not 5) and doesn't stop the session counting for its date and commitments; G012's latest is still 0 from S0060. *(The original plan expected a "fallback" here; that was wrong, because S0058 isn't G012's latest session. See ai_log entry 2.)*
- [x] `test_blank_latest_rating_falls_back` — a tiny temporary dataset where the newest session's rating is blank → latest = the previous valid rating
- [x] `test_splits` — Finance 1.32 / 11, Non-finance 1.00 / 10; None 1.35 / 11, Emiratisation 1.03 / 6, Saudisation 0.88 / 4 (rounded to 2 decimal places)
- [x] `test_flag_no_recent_session` — exactly {CE05, CE12}
- [x] `test_flag_flat_rating` — exactly {CE08}
- [x] `test_flag_low_commitments` — exactly {CE14}, reason shows "5 of 35"
- [x] `test_flag_escalation` — exactly {CE02, CE17}
- [x] `test_coach_over_max` — only C04 is over (6 > 4); C02 has 5 active (not 6)
- [x] `test_escalation_hidden_without_coach_scope` — `coachee_flags(..., include_coach_only=False)` never returns the escalation flag

- [x] (added) `test_every_flag_registered`, `test_formula_text_present`; `pyrightconfig.json` so the editor resolves `src` imports (clean screen share in the live round)

**Result:** 43 passed. Cohort GAS 1.167 (n=21, 21/21 at 0 or above). Flags: CE02 and CE17 escalation, CE05 and CE12 gone quiet (40 days), CE08 flat (G017, G018), CE14 commitments 5 of 35. C04 has 6 active against a maximum of 4; Unknown (C05) has 1.

**Exit check:** green; the numbers match the audit exactly. Commit `feat(metrics): GAS score, flags, splits`.

## Phase 4 — Store and AI layer (TDD, ≈ 30 min) ✅

**Review notes (2026-12-21, before implementing):**
- Models: Llama 3.3 is gone from Groq. A live comparison picked `openai/gpt-oss-120b` (Groq) and `qwen2.5:7b` (Ollama); see D9. Groq gets `reasoning_effort: "low"` and `include_reasoning: false`, so only the JSON answer comes back.
- The prompt must state this dataset's level wording (−2 worse than today, −1 no change from baseline, 0 expected, +1 better than expected, +2 best plausible) and include one example from `goals.csv`. In the trial, no model followed the wording unprompted. Added test `test_prompt_states_level_convention`.
- `.env` loading: a 6-line reader in `ai.py` (`os.environ` wins), instead of a `python-dotenv` dependency.
- `is_enabled()` reads the environment **at call time**, not at import, so tests and the app can turn AI off without restarting.
- Timeouts per provider: Groq 20 s, Ollama 60 s (a cold start took 11 s in the trial).
- Every provider's error text is collected, so `AIUnavailable` says *why* (for example "groq: HTTP 401; ollama: connection refused"), never just "failed".
- Parsing also checks that the 5 levels are different from each other (`test_parse_duplicate_levels_raises`): a cheap guard against a model repeating itself.

### 4a `src/store.py`
```python
def save_draft(kind: str, subject_id: str, payload: dict, provider: str, path=DEFAULT) -> str  # returns record id
def approve(record_id: str, approver: str, final_payload: dict, path=DEFAULT) -> dict
def list_records(subject_id: str | None = None, path=DEFAULT) -> list[dict]
```
Record: `{id, kind, subject_id, status: "draft"|"approved", label: "Draft"|"Approved", payload, final_payload, provider, created_at, approved_by, approved_at}`. Atomic write (`tmp` + `os.replace`). A missing file means no records yet.
- [x] `test_draft_then_approve` — the status, label, approver and timestamp are set; the original draft payload is kept next to the edited final one (an audit trail of the human edit)
- [x] `test_approve_twice_rejected` / `test_unknown_id_raises`
- [x] `test_store_survives_reload` — write, then read with a fresh call (uses `tmp_path`)

### 4b `src/ai.py`
```python
AI_ENABLED: bool   # from the environment, default False
class AIDisabled(Exception); class AIUnavailable(Exception); class AIBadOutput(Exception)
def providers() -> list[dict]          # [{"name": "groq", "base_url", "model", "key"}, {"name": "ollama", ...}]; skips Groq if there's no key
def build_gas_prompt(goal_statement: str, competency: str) -> list[dict]   # messages
def parse_gas_levels(text: str) -> dict[str, str]   # keys "-2","-1","0","+1","+2"; all non-empty; else AIBadOutput
def draft_gas_levels(goal_statement: str, competency: str) -> tuple[dict, str]  # (levels, provider name)
```
- The function signatures accept **only** goal text and competency, so private notes and escalations structurally cannot reach the model.
- Ask for JSON only (`response_format: {"type": "json_object"}` where supported); strip code fences before `json.loads`.
- Timeout of 20 s per provider; try the next on any error; if all fail → `AIUnavailable`.
- Before writing the call: **Context7** for Groq's chat completions + current model IDs, and Ollama's OpenAI-compatible endpoint. Record the chosen models in a D9 decision.
- [x] `test_ai_off_makes_no_call` — with `AI_ENABLED=False` → `AIDisabled`, and no HTTP call (urllib monkeypatched to fail if called)
- [x] `test_prompt_contains_only_goal_and_competency` — no "private", "note" or "escalation" text in the messages
- [x] `test_parse_valid_json` / `test_parse_fenced_json` / `test_parse_missing_level_raises`
- [x] `test_falls_back_to_second_provider` — the first provider raises, the second returns valid JSON → the provider name is "ollama"
- [x] Manual: with Ollama running, draft levels for G001 and check that the result reads sensibly

- [x] (added) `level_warnings()`, which flags adjacent levels describing the same outcome (found in a live Ollama draft, ai_log entry 5), plus tests `test_warns_when_levels_overlap` and `test_no_warning_for_house_style_levels`; also `test_ai_off_by_default`, `test_parse_accepts_unsigned_keys`, `test_parse_not_json_raises`, `test_all_providers_fail_says_why`, `test_groq_skipped_without_key`, `test_draft_signature_cannot_take_notes`, `test_missing_file_means_no_records`

**Result:** 64 passed. Live drafts: Groq `gpt-oss-120b` in 0.7 s (clean levels); Ollama `qwen2.5:7b` in 1.5 s when warm (−1 overlapped 0, now warned).

**Exit check:** green; one real draft produced by Groq or Ollama. Commit `feat(ai): swappable provider layer with draft store`.

## Phase 5 — Views and Streamlit UI (≈ 45 min) ✅

**Review notes (2026-12-21, before implementing):**
- Streamlit 1.68 docs (Context7): `use_container_width` is deprecated; use the defaults or `width="stretch"`. `streamlit.testing.v1.AppTest` can drive the app from pytest. Added `tests/test_app.py`, so the role-by-tab smoke test is automated (sponsor page text never contains the note; only the coach page shows the wellbeing alert; AI off disables the draft button). The manual click-through stays for visual checks.
- The AI switch: the sidebar toggle sets `os.environ["AI_ENABLED"]`, which `ai.is_enabled()` already prefers over `.env`. There's still one switch, enforced inside `ai.py`. shortcut: a process-wide setting, fine for one local user.
- Session detail by role: Coach sees date, rating, commitments, sponsor check-in and the private note; Coachee sees date, rating and commitments; Sponsor and Partner see date and rating only.
- `caseload_view` raises `PermissionError` for the Sponsor and the Coachee (stricter than returning an empty list); a test covers it.
- AI drafts are saved against the coachee ID (a new goal has no goal ID yet), and `ai.level_warnings()` is shown next to the Draft label.

### 5a `src/views.py` (pure, tested)
```python
ROLES = ["Coachee", "Coach", "Sponsor", "Partner"]
def pathway_view(ds, coachee_id, role) -> dict   # goals, levels, baseline, latest, trend; private notes only if role == "Coach"; commitments for Coachee and Coach
def caseload_view(ds, role, coach_id=None) -> list[dict]  # Coach: own coachees, all flags incl. escalation; Partner: everyone, no escalation
def can_see_issues(role) -> bool               # Partner and Coach
```
- [x] `test_sponsor_never_sees_private_note` — no `private_note` key anywhere in the sponsor pathway (checked recursively)
- [x] `test_only_coach_sees_escalation` — for CE17: Coach → alert; Sponsor, Partner, Coachee → none
- [x] `test_coach_sees_only_own_caseload` — C01 sees CE01–CE05 only
- [x] `test_partner_sees_all_without_escalation`

### 5b `app.py`
Sidebar: role select → a second select (Coachee: which coachee; Coach: which coach; Sponsor: which coachee they sponsor; Partner: none) · AI status badge ("AI: off" / "AI: Groq" / "AI: Ollama").

Pages (`st.tabs`, shown per role):
- [x] **Pathway** — per goal: statement, competency, a 5-level table (latest level highlighted), baseline, latest, a `st.line_chart` trend; commitments (Coachee/Coach); the private note (Coach only)
- [x] **Caseload** (Coach, Partner) — a table of coachees × flags with reasons; for the Coach, a red banner per escalated coachee: **"Refer under the wellbeing protocol"**; a coach capacity table with over-max highlighted
- [x] **Outcomes** (Partner) — the cohort GAS, share at 0 or above, **the formula text from `GAS_FORMULA`**, and the two split tables with n
- [x] **Data issues** (Partner, Coach) — the `issues` table (file, line, ID, field, problem, action, note) with action counts
- [x] **AI draft** (Coach) — goal statement + competency → "Draft with AI" (disabled with the reason when AI is off) → editable 5 fields labelled **Draft** → "Approve as <coach name>" → saved; the history shows approver and time
- [x] Manual smoke test: click every role × tab, with AI off and on; restart the app and check the approvals persist

- [x] (added) `tests/test_app.py`: 9 AppTest tests (every role renders; formula and score shown; partner never sees wellbeing; coach sees the alert and private notes as a positive control; sponsor sees no note; AI off disables drafting); `test_caseload_refused_for_other_roles`, `test_coachee_sees_commitments_sponsor_does_not`, `test_missing_baseline_shown_not_hidden`
- [x] (added from the smoke test) number warning in `level_warnings` (ai_log entry 5, merged); trend chart on a fixed −2..+2 axis (Altair); plain column headers; readable UTC timestamps; approved levels shown with "(edited by coach)" marks; Deploy button hidden (`toolbarMode = "minimal"`)

**Result:** 86 passed. Browser smoke test (Playwright, 2026-12-21): Partner outcomes/issues, Coach Omar caseload with the CE17 alert and over-capacity, Sponsor CE17 with no note or alert, a live Groq draft → coach edit → approval saved with both versions, and the AI toggle turning off.

**Exit check:** `pytest -q` green; the smoke test is done and noted in the PR or commit. Commit `feat(ui): role views, caseload, outcomes, issues, AI draft`.

## Phase 6 — Submission docs (≈ 30 min) ✅

**Review notes (2026-12-21, before implementing):**
- Every test name in the data issues and AI logs exists (checked with grep). Row 7 (S0058) now points to `test_missing_rating_skipped_in_trend`, the test that proves its effect, not only the generic planted-errors test.
- The AI log has 6 entries but the brief asks for 3–5: merge entries 5 and 6 (both are output problems caught by reading live drafts and fixed in `level_warnings`).
- The memo goes to a partner, and the tool hides escalation details from the partner. So the memo gives the count of open wellbeing referrals only, with no names or IDs, and says the coach holds them. This keeps the memo consistent with our own access rule.
- Memo numbers are printed from `metrics.py` (cohort 1.17, n=21, 21/21 at or above 0; splits; flags; caseloads), not typed from memory.

- [x] `README.md`: what it is (2 lines + the one-platform story), **3 commands to run**, how to turn AI on (Groq key or Ollama), a feature list mapped to must-haves, what was left out and why (D7), the JSON-vs-database note (D4), tests (`pytest -q`, with the count)
- [x] `docs/data_issues_log.md`: final table (issue, file and line, how the tool handles it, the test that proves it)
- [x] `docs/ai_log.md`: tools used + 3–5 entries; at least one "AI was wrong → how caught → test name"
- [x] `docs/partner_memo.md`: one page, leading with the answer: the cohort result, who needs attention now (CE02/CE17 escalations, C04 over capacity, CE05/CE12 gone quiet, CE14 commitments), 11 data issues found, top 3 risks, what to build next (B and C on a shared data model; SQLite; Gulf-hosted model)

**Result:** README (3 commands, must-have map, JSON-vs-database, left out and why); AI log at 5 entries (5 and 6 merged); data issues log row 7 points to its specific test; partner memo on one page (~580 words), every number printed from `metrics.py`. 86 tests still pass.

## Phase 7 — Verify and submit

**Review notes (2026-12-21, before implementing):**
- The repo already has its remote, `github.com/Lokeshm25/whitespaces-ai-builder-mvp`, which is public and still empty. Push `main` there.
- Before pushing, a scan of the full git history found no API key and no `.env`, and `Given Task Details/` is not tracked.
- The fresh-clone check uses a clean virtual environment in a temporary folder, so it proves that `requirements.txt` is complete.
- The code review runs over the whole build, from the first commit to now, not just the last diff.
- Order: clone check → code review and simplify → push → demo (recorded by Lokesh against the pushed code) → email draft.

- [x] Fresh clone into a temporary folder → the 3 commands → app runs; `pytest -q` green
- [x] `code-review` (medium) + `simplify`; fix the real findings
- [ ] Record the demo (≤ 2 min) following the demo script (kept locally, not in the repo)
- [x] Push to a public GitHub repo; check the README renders
- [x] (added) `views.issues_view`, `metrics.flag_no_known_coach`, malformed-row blocking in `_read`, malformed AI responses fall back, per-session AI toggle; 7 new tests
- [ ] Draft the email to jyoti@whitespaces.com (subject "Tool A – Lokesh Maheshwari") with the 5 items; **Lokesh sends it himself**

**Result:** fresh clone in a clean venv: install OK, 86 tests green, app serves (before the review fixes). The code review found 5 real issues; all are fixed with tests (93 pass). The worst was that the partner could see escalation detail on the Data issues tab (now ai_log entry 4). Simplify applied: `LEVEL_KEYS` and the coach-name fallback are each defined once, tabs are built from `views.can_*`, issues carry `coach_only` and `coachee_id` from ingest, and the AI `except` is narrow with the response shape checked in `_call`. Skipped: per-coachee indexes for 10,000+ coachees (fine at 21; a live-round talking point), caching `.env` reads, and deriving `label` from `status` (CLAUDE.md wants the label stored). Browser check: the partner sees the escalation issue hidden; Coach Amal sees it in full.

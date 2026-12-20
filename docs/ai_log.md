# AI Log

## Tools used
- **Claude Code (Claude Opus)**: reading the briefs, an independent audit of all three datasets, planning, writing code and tests.
- **Gemini**: the first reading of the email and briefs, and a first audit of all three datasets.
- **Groq / Ollama** (inside the app): drafting the 5 GAS levels from a goal statement. Every output is labelled Draft, and a human approves it.

## Entries

### 1 — Gemini's data audits missed planted issues; caught by an independent re-audit
- **Delegated:** Gemini audited the CSVs for Tools A, B and C and listed the planted errors.
- **Checked how:** Claude Code re-ran rule-based Python scans on the raw CSVs (duplicates, foreign keys, ranges, dates, cross-file joins) and compared the results line by line.
- **Result:** Tool A matched exactly (11 of 11). **Gemini missed things in the other two:** in Tool B, every *manager* rater group has only 1 rater (300 rows), so the brief's "hide groups under 3" rule applies to manager scores too, not just direct reports; in Tool C, RAID IDs R001 and R007 clash with 1:1 request IDs, and X005 reuses the number of A005.
- **Lesson:** an AI audit is a starting list, not proof. In this build, every planted error is a pytest assertion (`tests/test_ingest.py::test_all_planted_errors_found`), and `test_no_unexpected_issues` fails if the count changes.

### 2 — Claude wrote a test plan that would have tested nothing; caught by checking the raw rows
- **Delegated:** Claude Code drafted the implementation plan, including test cases for each planted error.
- **What went wrong:** for S0058 (blank GAS rating), it planned a test that "G012's latest rating falls back to the previous session". In the raw data, S0058 is G012's 3rd of 5 sessions, so the latest rating comes from S0060 either way. The test would have passed even with no fallback logic at all.
- **Caught how:** before finalising the plan, every expected value was re-checked against the raw rows (`grep G012 sessions.csv`).
- **Fix:** split it into two tests: `test_missing_rating_skipped_in_trend` (the real effect on the data) and `test_blank_latest_rating_falls_back` (a small fixture where the blank rating really is the latest).

### 3 — Model choice: one model misread the task, and none followed the house style unprompted
- **Delegated:** drafting 5 GAS levels from a goal statement. The same prompt was sent to Groq `gpt-oss-120b`, Groq `qwen3.8-27b` and local `qwen2.5:7b`.
- **What went wrong:** `qwen3.8-27b` wrote the levels as first-person action plans ("I will delegate one simple task…"), not outcomes someone could observe. GAS levels describe what success looks like, not what to do. None of the three followed this dataset's convention either (−1 = "No change from baseline").
- **Caught how:** reading the drafts side by side against the 49 real goals in `goals.csv`.
- **Fix:** `qwen3.8-27b` dropped (decision D9); the prompt now states the 5-level convention and includes one real example (G001). `test_prompt_states_level_convention` keeps that wording in the prompt.

### 4 — Claude's escalation privacy had two gaps: a test that tested the wrong thing, and a real leak
- **Delegated:** Claude Code wrote the privacy rules and their tests: escalations and private notes never reach the AI, and only the coachee's coach sees escalation details.
- **What went wrong (1), a test:** the test that the AI prompt holds no private data banned words such as "escalation". Its own sample goal was "team closes reconciliations *without escalation*", a business escalation, so it failed for the wrong reason. A keyword check can't tell a work escalation from a wellbeing one.
- **What went wrong (2), a leak:** the role rules covered the Pathway and Caseload tabs, but the **Data issues** tab listed every issue to the partner. One row read "escalation_flag is 'yes' … escalation raised for the coach" for session S0014. All 86 tests passed, because none checked that tab.
- **Caught how:** (1) the test ran red before the feature was finished, and reading the failure showed that the word came from the goal text. (2) A code review pass over the whole build (Claude Code `/code-review`, before submission) read the issue log against the access rules.
- **Fix:** (1) the test now checks that the fixed prompt text holds no note or escalation data and that the only user input is the goal and competency; `test_draft_signature_cannot_take_notes` asserts the function can't even receive a note. (2) Ingest now marks escalation issues as coach-only and records the coachee. `views.issues_view` still counts every issue, but it hides the details from anyone except that coachee's coach. Tests: `test_partner_issues_hide_escalation_detail`, `test_coach_sees_own_escalation_issue_only`, and `test_partner_never_sees_wellbeing`, which now also covers the Data issues tab.
- **Lesson:** a privacy rule needs a test on every screen, not only on the screens it was designed for.

### 5 — Both models produced levels a coach couldn't use as written
- **Delegated:** live drafts of the 5 levels for the goal "AML concerns raised within the same week", once from local `qwen2.5:7b` (Ollama) and once from Groq `gpt-oss-120b` in the app.
- **What went wrong:** two different failures.
  - Ollama's −1 level ("No change from baseline: AML concerns raised within the same week **as planned**") meant the same as its 0 level ("raised within the same week"). A coach rating against these couldn't tell −1 from 0. The texts differ, so the "levels repeat each other" check passed it.
  - Groq's +1 level said "raised within **2‑3 days** of identification", although the prompt says "Do not invent numbers". A target like that is for the coach and coachee to agree, not the model.
- **Caught how:** reading the live output, first in a terminal trial and then in the browser smoke test of the AI draft tab.
- **Fix:** `ai.level_warnings(levels, goal)` warns when adjacent levels contain each other's outcome text, and when a level has a number that isn't in the goal. The coach sees the warnings next to the **Draft** label. It warns rather than blocks, because only the human approval can judge meaning. In the demo, the coach edits that line before approving, and the record keeps both versions. Tests: `test_warns_when_levels_overlap` and `test_warns_on_invented_number` (each uses the exact live output), plus `test_number_from_goal_is_fine`.

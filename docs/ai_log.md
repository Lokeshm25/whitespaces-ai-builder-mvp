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

<!-- Add entries as they happen in Phases 1–5: what was delegated, what went wrong, how it was caught, which test now prevents it. Aim for 3–5 in total. -->

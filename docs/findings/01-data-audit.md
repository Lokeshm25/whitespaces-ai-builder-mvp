# 01 — Data Audit (toolA_coaching)

- **Date:** 2026-12-20
- **Method:** independent Python scans of the raw CSVs (rule-based, not by eye), cross-checked against a Gemini audit. Every item below was reproduced from the raw files.
- **As-of date:** 2026-12-10 (from the brief).
- **Line numbers** are 1-based CSV lines, with the header as line 1.

## Dataset
| File | Rows | Notes |
|---|---|---|
| coaches.csv | 4 | C01–C04, max caseload 6, 6, 5, 4 |
| coachees.csv | 22 | 21 unique (CE01–CE21) plus 1 duplicate |
| goals.csv | 50 | 49 valid (2–3 per coachee) plus 1 orphan |
| sessions.csv | 245 | 5 sessions per valid goal, 2026-06-26 to 2026-12-18 |

## The 11 planted errors
| # | File, line | ID | Problem | Handling |
|---|---|---|---|---|
| 1 | coachees L23 (copy of L8) | CE07 | Exact duplicate row; would push C02's caseload from 5 to 6 and double-count CE07 | **Block** the second row |
| 2 | coachees L22 | CE21 | coach_id C05 is not in coaches.csv | **Flag**; keep CE21, show the coach as "Unknown (C05)" |
| 3 | goals L6 | G005 (CE03) | baseline_rating is blank | **Flag**; baseline shown as "not recorded", session ratings still used |
| 4 | goals L51 | G050 | coachee_id CE99 is not in coachees.csv; no sessions | **Block** |
| 5 | sessions L15 | S0014 (CE02) | escalation_flag = "yes", not Y/N. A strict `== "Y"` check **misses a wellbeing escalation** | **Correct** to Y with a note, which triggers the escalation |
| 6 | sessions L24 | S0023 (CE03/G005) | gas_rating = 3, outside −2..+2 | **Block** the rating; the session's date and commitments still count |
| 7 | sessions L59 | S0058 (CE06/G012) | gas_rating is blank | **Flag**; rating left out of the trend, session kept. (Not G012's latest session, so the GAS score is unaffected) |
| 8 | sessions L93 | S0092 (CE09/G019) | commitments_kept 5 > commitments_made 3 | **Block** both commitment values (excluded from the commitment rate) |
| 9 | sessions L126 | S0125 (CE11/G025) | dated 2026-12-18, after the as-of date | **Block** the whole row. If used, CE11's GAS would wrongly rise from 0.50 to 1.00 |
| 10 | sessions L162 | S0161 (CE15/G033) | dated 2026-06-26, before CE15's engagement_start of 2026-07-06 | **Flag**; keep it |
| 11 | sessions L213 | S0212 (CE19/G043) | date written 22/09/2026 (not ISO) | **Correct** to 2026-09-22 with a note |

**Not an error:** S0190 (CE17) has escalation_flag = Y and a note saying "wellbeing concern raised". It's a real escalation. Also checked and clean: duplicate session IDs, duplicate goal and date pairs, goals whose coachee differs from the session's coachee, sponsor_checkin values, private notes (all placeholders).

## Expected numbers after handling (these become test assertions)
- **GAS score:** for each goal, take the latest valid rating on or before 2026-12-10. Each coachee's score is the mean of their goals' latest ratings. The cohort score is the mean over coachees.
  - Cohort mean = **1.167** (n = 21); share at 0 or above = **21/21 = 100%**; lowest coachee = 0.00
- **Splits:** Finance 1.32 (n=11), Non-finance 1.00 (n=10); nationalisation track: None 1.35 (n=11), Emiratisation 1.03 (n=6), Saudisation 0.88 (n=4)
- **Flags:**
  - No session in 28 days: **CE05, CE12** (last session 2026-10-31, 40 days earlier)
  - No rating change over the last 3 sessions: **CE08** (G017 and G018 both stuck at 0, 0, 0)
  - Under 50% of commitments kept: **CE14** (5 of 35 = 14.3%)
  - Escalation: **CE02** (S0014, after the "yes" correction) and **CE17** (S0190)
  - Coach over maximum: **C04** (6 active coachees, CE15–CE20, against a maximum of 4). C02 is 5 of 6 after removing the duplicate (it would be 6 of 6 with it)

## Notes
- Everything was verified on 2026-12-20 by re-running the scans. The scripts are in the session scratchpad and are not part of the repo; the tests in `tests/` replace them.
- Gemini's Tool A audit matched exactly. For Tools B and C, Gemini missed one item each (see `docs/ai_log.md`, entry 1).

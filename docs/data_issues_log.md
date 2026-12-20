# Data Issues Log

Draft from the audit (`findings/01-data-audit.md`). The "Test" column gets filled in Phase 2, once each handling is proven by a test.

Line numbers are 1-based CSV lines (header = line 1). **Block** = left out of every calculation; **Flag** = kept and shown with a warning; **Correct** = fixed in code (never in the file) with a note.

| # | File, line | ID | Issue | How the tool handles it | Test |
|---|---|---|---|---|---|
| 1 | coachees.csv L23 | CE07 | Exact duplicate of L8 | Block the second row; C02's caseload stays at 5 | |
| 2 | coachees.csv L22 | CE21 | Coach C05 doesn't exist | Flag; CE21 kept, coach shown as "Unknown (C05)" | |
| 3 | goals.csv L6 | G005 | Baseline rating blank | Flag; baseline "not recorded", session ratings still used | |
| 4 | goals.csv L51 | G050 | Coachee CE99 doesn't exist | Block | |
| 5 | sessions.csv L15 | S0014 | Escalation written "yes", not Y/N | Correct to Y; the escalation is raised for the coach | |
| 6 | sessions.csv L24 | S0023 | GAS rating 3 (allowed −2..+2) | Block the rating; date and commitments kept | |
| 7 | sessions.csv L59 | S0058 | GAS rating blank | Flag; rating left out of the trend, session kept for date and commitments | |
| 8 | sessions.csv L93 | S0092 | 5 commitments kept of 3 made | Block both values from the commitment rate | |
| 9 | sessions.csv L126 | S0125 | Dated 2026-12-18, after the as-of date 2026-12-10 | Block the row (it would have doubled CE11's score) | |
| 10 | sessions.csv L162 | S0161 | Dated before the coachee's engagement start | Flag; kept for a human to review | |
| 11 | sessions.csv L213 | S0212 | Date 22/09/2026, not ISO | Correct to 2026-09-22 | |

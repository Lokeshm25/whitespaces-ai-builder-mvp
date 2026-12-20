# Data Issues Log

Rows with more fields than the header (for example, an unquoted comma in a note) are also blocked and logged; none are in this data (`test_row_with_extra_fields_blocked`). Every row is also covered by `tests/test_ingest.py::test_all_planted_errors_found` (file, line and action), and `test_no_unexpected_issues` fails if the tool logs anything beyond these 11. The tool shows this same list on its **Data issues** page.

Line numbers are 1-based CSV lines (header = line 1). **Block** = left out of every calculation; **Flag** = kept and shown with a warning; **Correct** = fixed in code (never in the file) with a note.

| # | File, line | ID | Issue | How the tool handles it | Test |
|---|---|---|---|---|---|
| 1 | coachees.csv L23 | CE07 | Exact duplicate of L8 | Block the second row; C02's caseload stays at 5 | `test_duplicate_coachee_counted_once` |
| 2 | coachees.csv L22 | CE21 | Coach C05 doesn't exist | Flag; CE21 kept, coach shown as "Unknown (C05)", and flagged on the caseload for the partner to assign a coach | `test_unknown_coach_kept`, `test_flag_no_known_coach` |
| 3 | goals.csv L6 | G005 | Baseline rating blank | Flag; baseline "not recorded", session ratings still used | `test_missing_baseline_is_none` |
| 4 | goals.csv L51 | G050 | Coachee CE99 doesn't exist | Block | `test_orphan_goal_blocked` |
| 5 | sessions.csv L15 | S0014 | Escalation written "yes", not Y/N | Correct to Y; the escalation is raised for the coach. In the app, only CE02's coach sees this row's details | `test_yes_escalation_normalised` |
| 6 | sessions.csv L24 | S0023 | GAS rating 3 (allowed −2..+2) | Block the rating; date and commitments kept | `test_bad_values_nulled_not_dropped` |
| 7 | sessions.csv L59 | S0058 | GAS rating blank | Flag; rating left out of the trend, session kept for date and commitments | `test_missing_rating_skipped_in_trend` |
| 8 | sessions.csv L93 | S0092 | 5 commitments kept of 3 made | Block both values from the commitment rate | `test_bad_values_nulled_not_dropped` |
| 9 | sessions.csv L126 | S0125 | Dated 2026-12-18, after the as-of date 2026-12-10 | Block the row (it would have doubled CE11's score) | `test_future_session_blocked` |
| 10 | sessions.csv L162 | S0161 | Dated before the coachee's engagement start | Flag; kept for a human to review | `test_session_before_engagement_kept` |
| 11 | sessions.csv L213 | S0212 | Date 22/09/2026, not ISO | Correct to 2026-09-22 | `test_non_iso_date_corrected` |

# Partner memo: 1:1 coaching cohort, as of 10 Dec 2026

**The answer:** the cohort is on track. All 21 coachees are at or above their expected outcome, with an average Goal Attainment Scaling (GAS) score of **+1.17** on a scale from −2 to +2. But five coachees and one coach need action this week, listed below.

## Act this week
1. **Coach Omar has 6 coachees against a maximum of 4.** Move two to Coach Amal or Coach Ravi, who each have one place free.
2. **Coachee 05 (Coach Amal) and Coachee 12 (Coach Leena) have had no session for 40 days.** Both last met on 31 Oct. Ask the coaches to book a session or confirm the engagement is paused.
3. **Coachee 14 (Coach Leena) has kept 5 of 35 commitments (14%).** Agreements are made in sessions but not kept between them. Coach Leena should review the commitments with them, and with the sponsor if needed.
4. **Coachee 08 (Coach Ravi) has been flat for 3 sessions** on two goals (G017, G018). The goals may need new levels, or a different approach.
5. **Coachee 21 has no coach on file.** Their record names coach C05, who isn't in the coach list, so no coach sees their alerts. Assign a coach this week.
6. **Two wellbeing referrals are open.** Their coaches hold them under the wellbeing protocol. The tool keeps the details with the coach and never shows them to partners or sponsors, so no action is needed from you beyond knowing they exist.

## What the data shows
- **Score:** each coachee's score is the average of the latest rating on each of their goals. The cohort score is the average across the 21 coachees.
- **Finance roles** score +1.32 (11 coachees) and **non-finance roles** score +1.00 (10).
- **By nationalisation track:** Saudisation +0.88 (4), Emiratisation +1.03 (6), none +1.35 (11). These groups are small, so read them as a prompt to look closer, not as a finding.
- **Data quality:** 11 problems were found in the data and handled in the tool, without editing the source files. One mattered most: a session dated after 10 Dec would have doubled one coachee's score. That session is left out. Each problem is listed with its row in the tool.

## Top 3 risks
1. **The scores are the coaches' own ratings.** Everyone at or above expected looks good, but there is no outside check. Next step: ask sponsors to confirm the latest level once a quarter.
2. **A wellbeing escalation could be missed if it is typed wrong.** One escalation was entered as "yes" instead of "Y". The tool catches this and treats anything unclear as an escalation, but the form that coaches fill in should only allow Y or N.
3. **AI in client work.** The tool's AI only drafts the 5 levels for a new goal, and a coach must approve every draft. It never sees notes or escalations. It is off by default, so it can be kept off for clients who don't allow it.

## What I'd build next
1. **Join the coaching, scheduling and 360 data on shared IDs** for coachees and coaches. Then the scheduling tool can book the overdue sessions above, and the 360 tool can check whether high GAS scores show up in how colleagues rate the person.
2. **A small database** in place of the current file, once several coaches use the tool at once. About an hour of work.
3. **A Gulf-hosted, Arabic-capable AI model** for clients who need data to stay in the region. The tool can add one as a single entry in its AI module, with nothing else changing.

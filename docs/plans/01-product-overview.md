# 01 — Product Overview

## What White Spaces is building
A learning platform for middle managers in banking and finance (BFSI), energy and defence, in Dubai, Abu Dhabi and Saudi Arabia. Managers learn through hands-on practice and **1:1 time with an expert coach**, not lectures. The build round gave three briefs, each a slice of that platform:

- **Tool A — Coaching Pathway Tracker** (this repo): is each manager progressing on their coaching goals?
- Tool B — Impact Assessor: did the programme work, compared with a waitlist?
- Tool C — PMO Lite: is the programme running on time?

**Why A first:** the 1:1 coaching is the core of the model. Tool C schedules those hours and Tool B measures whether they worked. If the coaching data is solid, the other two have something to plug into.

## The problem
Coaching progress lives in notes and spreadsheets. Goals are vague, and progress is scored differently every time. **Goal Attainment Scaling (GAS)** fixes this: for each goal, the coach and the manager write 5 levels, from −2 (worse than today) through 0 (the expected outcome) to +2 (the best plausible outcome), and rate the goal at every session.

## Who uses it
| User | Needs | Must never see |
|---|---|---|
| Coachee (BFSI manager) | Where I am on each goal, what I committed to | Other coachees, private coach notes |
| Coach (White Spaces expert) | Who needs attention before each session, and why | — |
| Sponsor (line manager or HR) | The agreed goals and progress | Private notes, escalations |
| White Spaces partner | Caseload and outcomes across all coachees | Escalation details (coach only) |

## Must-haves (all of them get built)
1. Load the 4 CSVs without editing them by hand.
2. A pathway for each coachee: every goal with its 5 written levels, the baseline, the latest rating and a trend.
3. GAS score: the mean of each coachee's latest goal ratings (equal weights), plus the share of coachees at 0 or above. **The formula is shown on screen.**
4. Coach caseload flags: no session in 28 days; no rating change over the last 3 sessions; under 50% of commitments kept; escalation flag set; coach over their maximum caseload.
5. A role switch: coachee, coach, sponsor, partner. The sponsor never sees the private note.
6. Escalation: only the coach sees "Refer under the wellbeing protocol". The AI never reads that note.
7. Data checks: bad rows are listed, never used silently and never allowed to crash the app.

## Should-haves (we pick two)
- **AI drafts the 5 GAS levels from a goal statement; the coach edits and approves** (the main AI feature)
- **Splits by finance vs non-finance role and by nationalisation track** (cheap, because the data is already computed)
- Not doing: the pre-session coach brief, the Arabic RTL toggle (see D7)

## Will not have (from the brief)
AI coaching chat, video calls, booking or payments, a login system, HR system integration.

## Rules that apply everywhere
One AI switch (works with AI off), AI calls in one place, the Draft label plus who approved it and when, access by role, ICF coaching ethics (transparency, consent, the boundary between coaching and therapy), synthetic data only, and no bad row used silently.

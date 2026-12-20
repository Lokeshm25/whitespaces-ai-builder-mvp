# Coaching Pathway Tracker — Project Docs

Everything about the project that isn't code goes here.

| Folder | What goes in it | When it's written |
|---|---|---|
| [`plans/`](plans/) | What we build, the demo script, live-round prep | Early, updated as scope changes |
| [`findings/`](findings/) | What we learned: the data audit, the brief and scoring | Any time we learn something |
| [`decisions/`](decisions/) | One entry per decision: what we chose, what we didn't, and why | When a choice is settled |
| [`implementation/`](implementation/) | The step-by-step build plan with checkboxes | After plans and decisions are settled |

## Current docs

- [plans/01-product-overview.md](plans/01-product-overview.md) — the brief in plain words, users, must-haves, the one-platform story
- [plans/02-demo-script.md](plans/02-demo-script.md) — the 2-minute demo, shot by shot
- [plans/03-live-round-prep.md](plans/03-live-round-prep.md) — the 30-minute live round: likely asks and how to do each
- [findings/01-data-audit.md](findings/01-data-audit.md) — all 11 planted errors and the expected numbers, verified against the raw CSVs
- [findings/02-brief-and-scoring.md](findings/02-brief-and-scoring.md) — the scoring rubric mapped to features
- [decisions/README.md](decisions/README.md) — decision log and template
- [decisions/01-scope-and-stack.md](decisions/01-scope-and-stack.md) — D1–D8: tool, stack, ingest, storage, AI provider, what's skipped
- [implementation/01-implementation-plan.md](implementation/01-implementation-plan.md) — the full build plan, Phase 0 → Phase 7

## Submission documents (sent to White Spaces)

- [partner_memo.md](partner_memo.md) — one page for the partners (written in Phase 6)
- [ai_log.md](ai_log.md) — the AI tools used, plus entries, including where the AI was wrong (kept up to date as we go)
- [data_issues_log.md](data_issues_log.md) — every planted error, its row, and how the tool handles it

Claude Code reads [`CLAUDE.md`](../CLAUDE.md) at the repo root: hard rules and commands on one page.

## Source of truth

- The brief: *Tool A – 1:1 Coaching Pathway Tracker Brief.docx* (from White Spaces' Drive, kept locally in `Given Task Details/`, not committed)
- The data: `data/*.csv`, copied unchanged from `toolA_coaching.zip`

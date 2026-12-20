# Decision Log

One entry per decision, numbered D1, D2, … across files. Never edit an accepted decision's meaning: add a new one that supersedes it, and say so on the old one.

## Template

```markdown
## Dn — <short title>

**Context:** what forced the choice.
**Decision:** what we chose.
**Rejected:** what we didn't choose, and why.
**Revisit if:** the condition that would change it.
```

## Index
- [01-scope-and-stack.md](01-scope-and-stack.md) — D1 Tool A · D2 Streamlit + pytest · D3 stdlib csv ingest · D4 JSON storage behind one module · D5 Groq + Ollama · D6 the two should-haves · D7 what's skipped · D8 metric definitions

## Open questions
- Groq model name: confirm against Groq's current model list (Context7) in Phase 4.
- Ollama model on this laptop: pick one in Phase 4 (for example `qwen2.5:7b`).

---
name: add-guardrail
description: Add a new input or output guardrail rule to app/guardrails.py with a unit test and a metric.
---

# Add a guardrail

1. Add a regex/rule to the right list in `app/guardrails.py`:
   - `SECRET_PATTERNS` → redacted before text reaches the LLM (input side).
   - `INJECTION_PATTERNS` → request rejected.
   - `DANGEROUS_COMMANDS` → line stripped from the agent's answer (output side).
2. Each hit must increment `guardrail_hits_total{kind=...}` — reuse the existing helper.
3. Add a case to `tests/test_guardrails.py` (positive and negative example).
4. `uv run pytest tests -q` must pass. Document in `docs/06-guardrails.md`.

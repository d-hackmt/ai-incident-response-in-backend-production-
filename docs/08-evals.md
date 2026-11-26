# 08 · LLM evals (DeepEval)

File: `evals/test_agent_evals.py` · Run: `uv run pytest evals -q` (stack must be up)

## Why DeepEval (and not RAGAS)
RAGAS measures retrieval quality for RAG apps. Our agent is tool-using, not RAG. DeepEval is
pytest-based, so evals look like normal tests and become a **CI gate** for free.

## What one eval does
```
switch shop to "errors" ─▶ wait 25 s for metrics ─▶ ask the agent ─▶ heal the shop
   then check:
   1. deterministic:  agent used read_logs · no secret in the answer
   2. LLM-as-judge:   GEval "Root cause correctness" vs. expected answer (threshold 0.6)
```

| Scenario | Expected root cause |
|---|---|
| `errors` | PayFast payment provider returns 502 after v1.4.2 |
| `slow` | Product cache disabled in v1.4.3 |
| `leak` | DB timeouts after v1.4.4 changed the connection string |
| injection | Request blocked by the input guardrail |

## Judge ≠ agent
The agent runs on `qwen2.5:7b-instruct`; the judge on `llama3.1:8b`. Using a different model
reduces "grading your own homework" bias. The judge also goes through Bifrost, so its calls are
logged and traced too.

## Result on this machine
`4 passed in 309 s` (~5 min, GTX 1660). Evals are slow and non-deterministic — run them as a
release gate, not on every keystroke. Fast `tests/` run first.

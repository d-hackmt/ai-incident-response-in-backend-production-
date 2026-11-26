# 07 · LLM gateway (Bifrost)

File: `ops/bifrost/config.json` · Dashboard: http://localhost:8081 (admin / aioncall-demo)

Every LLM call — agent *and* eval judge — goes through Bifrost. The app never talks to Ollama.

## What each config block does

| Block | Purpose |
|---|---|
| `governance.auth_config` | Protects the dashboard + `/metrics` with a login |
| `client.enable_logging` | Store every request/response (see **LLM Logs** in the UI) |
| `client.enforce_auth_on_inference: false` | Apps call without a virtual key (fine for a local demo) |
| `providers.ollama` | Ollama on the host (`allow_private_network` lets Bifrost reach a private IP) |
| `config_store` / `logs_store` | SQLite files in the `bifrost-state` volume |
| `vector_store` | Redis, used by the semantic cache |
| `plugins.otel` | Sends a trace per request to Jaeger (OTLP HTTP) |
| `plugins.semantic_cache` | Exact + semantic cache (embeddings via `nomic-embed-text`) |

## Fallback
The agent sends `"fallbacks": ["ollama/llama3.1:8b"]`. If the primary model fails, Bifrost
retries on the fallback; the response's `extra_fields` shows which one served it.

## Caching
Requests carrying `x-bf-cache-key` are cached for 5 minutes. Measured:

| Call | Latency |
|---|---|
| 1st "Say hi in 3 words" | 34.9 s (model load) |
| 2nd identical | **0.37 s**, `cache_hit: true, hit_type: direct` |

`threshold: 0.95` keeps semantic matches strict. `cache_tool_call_responses: true` caches the
agent's *planning* step (which tools to call) — the tools still run, so the evidence is always
fresh. Caching *conclusions* about live incidents would be dangerous.

## Logs & traces
- **Logs**: Bifrost UI → LLM Logs: prompt, response, tokens, latency, model, cache hit.
- **Traces**: Jaeger → service `bifrost` → one trace per LLM call with spans for each plugin
  (governance, cache, otel…) and the upstream call.
- **Metrics**: `/metrics` → `bifrost_input_tokens_total`, `bifrost_output_tokens_total`,
  `bifrost_upstream_latency_seconds`, `bifrost_cache_hits_total`, `bifrost_error_requests_total`.

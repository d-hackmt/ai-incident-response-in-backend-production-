---
name: add-mcp-tool
description: Add a new read-only tool to the on-call agent's MCP server (mcp_server/server.py) on Google Cloud — tool, IAM role, prompt hint, eval, docs.
---

# Add an MCP tool

1. Add a function with `@mcp.tool()` in `mcp_server/server.py`. Use `get()`/`post()` from
   `mcp_server/gcp.py` (Google REST APIs, authenticated as `mcp-sa`). Simple-words docstring:
   the AI reads it to decide when to call the tool. Return short text (<= MAX_CHARS).
   Catch `requests.HTTPError` and return the error text so the AI can correct itself.
2. Read-only only. If the API needs a new permission, grant a *viewer* role to `mcp-sa`
   in `infra/01-foundation.sh` (and run that one grant).
3. Mention it in `app/prompts.py` if the AI should prefer it. Remember the 6-tool budget.
4. Rebuild + deploy: `gcloud builds submit --config=cloudbuild/images.yaml --region=us-central1 .`
   then `gcloud run deploy mcp --image=$IMAGE_PREFIX/agent:latest --region=us-central1`.
5. Check: `bash .claude/scripts/ops.sh ask "<question needing the tool>"`.
6. Add an eval case in `evals/test_agent_evals.py`, a line in `commands.md`.

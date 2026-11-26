---
name: add-mcp-tool
description: Add a new tool to the on-call agent's MCP server (mcp_server/server.py) end to end — tool, prompt hint, test, docs.
---

# Add an MCP tool

1. Add a function in `mcp_server/server.py` decorated with `@mcp.tool()`.
   - Clear docstring: the LLM reads it to decide when to call the tool.
   - Typed args, return a short `str` (agents handle text best). Cap output size (~2 KB).
   - Read-only. Tools must never mutate production (that is the guardrail contract).
2. If the agent should prefer it, mention it in the system prompt in `app/agent.py`.
3. Rebuild: `docker compose up -d --build mcp agent`.
4. Verify in the UI that the tool shows up in the "tools used" list of an answer.
5. Add an eval case in `evals/test_agent_evals.py` that needs the tool.
6. Document it in `docs/05-mcp-tools.md`.

"""PreToolUse hook: block edits to secrets and generated files."""

import json
import sys

BLOCKED = (".env", "uv.lock", ".venv", "logs.db", "config.db")

event = json.load(sys.stdin)
path = event.get("tool_input", {}).get("file_path", "").replace("\\", "/")

if any(part in path.split("/") for part in BLOCKED):  # exact file/dir names only
    print(f"Blocked: {path} is protected (secret or generated file).", file=sys.stderr)
    sys.exit(2)

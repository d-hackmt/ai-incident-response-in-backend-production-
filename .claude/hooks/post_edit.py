"""PostToolUse hook: auto-format Python files and warn when a file exceeds 100 lines."""

import json
import subprocess
import sys
from pathlib import Path

MAX_LINES = 100

event = json.load(sys.stdin)
path = Path(event.get("tool_input", {}).get("file_path", ""))

if path.suffix == ".py" and path.exists():
    subprocess.run(["uv", "run", "ruff", "format", "-q", str(path)], check=False)
    subprocess.run(["uv", "run", "ruff", "check", "--fix", "-q", str(path)], check=False)
    lines = len(path.read_text(encoding="utf-8").splitlines())
    if lines > MAX_LINES:
        # exit code 2 feeds stderr back to Claude so it fixes the file
        print(f"{path.name} has {lines} lines (limit {MAX_LINES}). Split it.", file=sys.stderr)
        sys.exit(2)

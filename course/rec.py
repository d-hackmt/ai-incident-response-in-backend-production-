"""Teaching-moment recorder: runs a command and saves it for the course video.

Usage:  uv run python course/rec.py "what this teaches" -- gcloud run services list
Saves command + real output + time to course/journey.jsonl, and prints the output.
Private values (billing account, emails) are hidden before saving.
"""

import json
import re
import subprocess
import sys
import time
from pathlib import Path

JOURNEY = Path(__file__).parent / "journey.jsonl"
# On Windows use Git Bash (plain "bash" may start WSL instead)
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")
BASH = str(GIT_BASH) if GIT_BASH.exists() else "bash"
PRIVATE = [
    (re.compile(r"\b[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}\b"), "XXXXXX-XXXXXX-XXXXXX"),
    (re.compile(r"[\w.+-]+@gmail\.com"), "you@example.com"),
]


def hide(text: str) -> str:
    for pattern, mask in PRIVATE:
        text = pattern.sub(mask, text)
    return text


def main() -> None:
    split = sys.argv.index("--")
    note, command = " ".join(sys.argv[1:split]), " ".join(sys.argv[split + 1 :])
    started = time.time()
    run = subprocess.run([BASH, "-c", command], check=False, capture_output=True, text=True)
    output = (run.stdout + run.stderr).strip()
    print(output)
    entry = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(started)),
        "note": note,
        "command": hide(command),
        "output": hide(output)[-4000:],
        "seconds": round(time.time() - started, 1),
        "exit": run.returncode,
    }
    with JOURNEY.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    sys.exit(run.returncode)


if __name__ == "__main__":
    main()

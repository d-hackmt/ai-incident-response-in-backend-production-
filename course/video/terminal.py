"""Turns recorded teaching moments (course/journey.jsonl) into sharp terminal pictures.

Usage: uv run --with playwright python course/video/terminal.py OUT_DIR
Writes term-01.png, term-02.png ... (2880 x 1620, i.e. 1440 x 810 at 2x) and terms.txt (index).
"""

import html
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

JOURNEY = Path(__file__).parents[1] / "journey.jsonl"
CSS = """body{margin:0;width:1440px;height:810px;background:#0b1020;display:grid;place-items:center;
font-family:'Segoe UI',sans-serif}.win{width:1340px;border-radius:18px;overflow:hidden;background:#0f172a;
box-shadow:0 30px 80px #0008;border:1px solid #26304a}.bar{background:#1e293b;padding:14px 18px;color:#94a3b8;
font-size:17px;display:flex;gap:9px;align-items:center}.bar i{width:14px;height:14px;border-radius:50%}
pre{margin:0;padding:26px 30px 30px;font:22px/1.5 'Cascadia Code',Consolas,monospace;color:#e2e8f0;
white-space:pre-wrap;word-break:break-word;max-height:640px;overflow:hidden}.p{color:#5eead4}.c{color:#a78bfa}
.e{color:#fca5a5}.ok{color:#86efac}"""


def shorten(text: str, lines: int = 14) -> str:
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)  # drop terminal colour codes
    rows = [r[:118] for r in text.strip().splitlines() if r.strip()]
    return "\n".join(rows if len(rows) <= lines else rows[:4] + ["  ..."] + rows[-(lines - 5) :])


def color(line: str) -> str:
    safe = html.escape(line)
    if "ERROR" in line or "denied" in line:
        return f'<span class="e">{safe}</span>'
    if "SUCCESS" in line or "approved" in line or "Done" in line or "passed" in line:
        return f'<span class="ok">{safe}</span>'
    return safe


def page(entry: dict) -> str:
    cmd = html.escape(shorten(entry["command"], 6))
    out = "\n".join(color(r) for r in shorten(entry["output"]).splitlines())
    return (
        f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="win">'
        f'<div class="bar"><i style="background:#ef4444"></i><i style="background:#f59e0b"></i>'
        f'<i style="background:#22c55e"></i>&nbsp; Cloud Shell</div><pre><span class="c"># '
        f'{html.escape(entry["note"])}</span>\n<span class="p">$</span> {cmd}\n\n{out}</pre></div></body></html>'
    )


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    entries = [
        json.loads(line) for line in JOURNEY.read_text(encoding="utf-8").splitlines() if line
    ]
    index = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        tab = browser.new_page(viewport={"width": 1440, "height": 810}, device_scale_factor=2)
        for n, entry in enumerate(entries, 1):
            tab.set_content(page(entry))
            tab.screenshot(path=out / f"term-{n:02d}.png")
            index.append(f"term-{n:02d}.png  {entry['note'][:90]}")
        browser.close()
    (out / "terms.txt").write_text("\n".join(index), encoding="utf-8")
    print("\n".join(index))


if __name__ == "__main__":
    main()

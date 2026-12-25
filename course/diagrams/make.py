"""Draws the HLD and LLD as clean, icon-first PNGs (white background, big icons, few words).

Usage: uv run --with playwright python course/diagrams/make.py
Each diagram (hld.json, lld.json) = zones (coloured background boxes) + nodes (icon + label) + arrows.
"""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

W, H = 1600, 900  # drawing size; rendered at 2x -> 3200 x 1800 PNG
OUT = Path(__file__).parent
DIAGRAMS = {n: json.loads((OUT / f"{n}.json").read_text(encoding="utf-8")) for n in ("hld", "lld")}


def zone(z: dict) -> str:
    x, y, w, h, title, color = z["box"] + [z["title"], z["color"]]
    return (
        f'<div class="zone" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;'
        f'background:{color}22;border-color:{color}"><span style="color:{color}">{title}</span></div>'
    )


def node(n: dict) -> str:
    x, y = n["at"]
    big = " big" if n.get("big") else ""
    sub = f"<small>{n['sub']}</small>" if n.get("sub") else ""
    return (
        f'<div class="node{big}" style="left:{x}px;top:{y}px"><div class="icon">{n["icon"]}</div>'
        f"<b>{n['label']}</b>{sub}</div>"
    )


def arrow(a: list, nodes: dict) -> str:
    """A line from icon edge to icon edge (never through the icons or their labels)."""
    (x1, y1), (x2, y2) = nodes[a[0]]["at"], nodes[a[1]]["at"]
    dx, dy = x2 - x1, y2 - y1
    length = max((dx * dx + dy * dy) ** 0.5, 1)
    trim = 70  # icon radius + a little gap
    x1, y1 = x1 + dx / length * trim, y1 + dy / length * trim
    x2, y2 = x2 - dx / length * trim, y2 - dy / length * trim
    label = a[2] if len(a) > 2 else ""
    dashed = 'stroke-dasharray="10 8"' if len(a) > 3 and a[3] == "dashed" else ""
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    text = f'<text x="{mx}" y="{my - 10}" text-anchor="middle">{label}</text>' if label else ""
    line = f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" {dashed} marker-end="url(#tip)"/>'
    return line + text


def html(d: dict) -> str:
    nodes = {n["id"]: n for n in d["nodes"]}
    css = (Path(__file__).parent / "style.css").read_text(encoding="utf-8")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head>
<body><h1>{d["title"]}</h1>{"".join(zone(z) for z in d["zones"])}
<svg width="{W}" height="{H}"><defs><marker id="tip" markerUnits="userSpaceOnUse" markerWidth="18" markerHeight="18" refX="16" refY="9" orient="auto"><path d="M0,0 L18,9 L0,18 z" fill="#475569"/></marker></defs>
{"".join(arrow(a, nodes) for a in d["arrows"])}</svg>
{"".join(node(n) for n in d["nodes"])}</body></html>"""


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        for name, d in DIAGRAMS.items():
            page.set_content(html(d))
            page.wait_for_timeout(400)
            page.screenshot(path=OUT / f"{name}.png")
            print("drew", OUT / f"{name}.png")
        browser.close()


if __name__ == "__main__":
    main()

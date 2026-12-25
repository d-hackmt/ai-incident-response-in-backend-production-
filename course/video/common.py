"""Shared bits for every part's film.py: where pictures live, their real sizes, small helpers."""

import os

from PIL import Image

SHOTS = os.path.join(os.path.dirname(__file__), "shots").replace("\\", "/")
VOICE, RATE = "en-US-AndrewNeural", "-6%"  # calm and clear, but not too slow

# Pictures we captured at 2x (our pages, terminals, diagrams, console tiles): page size = half.
HALF = (
    "shop-",
    "console-",
    "bifrost-",
    "term-",
    "hld",
    "lld",
    "gcp-apis-tile",
    "gcp-iam-tile",
    "gcp-run-tile",
    "gcp-secrets",
    "gcp-alerts",
    "gcp-build",
)
# Console base pictures were saved at half size: page size = double.
DOUBLE = ("gcp-apis-base", "gcp-iam-base", "gcp-run-base")


def _size(name: str) -> tuple:
    w, h = Image.open(os.path.join(SHOTS, name)).size
    if name.startswith(DOUBLE):
        return (w * 2, h * 2)
    return (w // 2, h // 2) if name.startswith(HALF) else (w, h)


FRAMES = {n: _size(n) for n in os.listdir(SHOTS) if n.endswith((".png", ".jpg"))}


def N(icon, name, sub, at=None, **k):
    """One box in a flow picture. `at` = (beat number, phrase that makes it appear)."""
    return dict(icon=icon, name=name, sub=sub, at=at, **k)


def T(n: int, chip: str, beats: list, box=None) -> dict:
    """A terminal picture (real command + real output) from course/journey.jsonl."""
    return dict(
        img=f"term-{n:02d}.png",
        chip=chip,
        sound="whoosh",
        beats=[(b, box) if isinstance(b, str) else b for b in beats],
    )


def title(kicker, big, sub, beats):
    return dict(
        card=dict(type="title", kicker=kicker, big=big, sub=sub), beats=[(b, None) for b in beats]
    )


def lst(kicker, big, rows, beats):
    return dict(
        card=dict(type="list", kicker=kicker, big=big, rows=rows), beats=[(b, None) for b in beats]
    )


def flow(kicker, big, nodes, points, beats):
    c = dict(type="flow", kicker=kicker, big=big, nodes=nodes, points=points)
    return dict(card=c, beats=[(b, None) for b in beats])

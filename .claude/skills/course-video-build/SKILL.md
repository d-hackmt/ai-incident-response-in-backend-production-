---
name: course-video-build
description: Make a multi-part narrated crash-course video (no face, AI voice-over, transcript for a human re-record) from a live project: real terminal moments, sharp screenshots, diagrams, white part cards, demo clips. Use when the user wants a YouTube tutorial/crash course video of a project, or to redo/extend this one.
---

# Narrated crash-course video (the flow that worked)

Tools live in `course/video/`: `tour.py` (renderer copy, own palette), `common.py`, `partN/film.py`,
`terminal.py`, `shoot_app.py`, `assemble.py`. Base skill: `console-tour-video` (read its SKILL.md once).

## 1. Story first (user's preferred teaching flow)
Intro (agenda, "all on cloud" rule) → **Part 1** what/why system design (everyday analogy, the six
questions: parts, talking, failure, growth, cost, safety) + the client's problem shown live WITHOUT AI
(break it, then the slow manual hunt) → **Part 2** solution, wishes→decisions, HLD walk, "AI not in the
customer's path", back-of-envelope maths, LLD, tech stack → **Part 3** build it on the cloud step by step
(command + console page per step; keep real errors as lessons) → **Part 4** same incident solved by the AI
with no clicks, guardrails incident, gateway logs/traces/dashboard, safe releases, cost → **Wrap-up**
answer the six questions, "this was AI system design". ~5–8 min per part; white 3 s card between parts.

## 2. Capture (real data only)
- Terminal moments: run commands through `course/rec.py "<lesson>" -- <cmd>` while building; render with
  `uv run --with playwright python course/video/terminal.py course/video/shots`. Show clean commands
  (strip `| grep`/`2>&1`), never helper scripts.
- Our own web pages: `shoot_app.py` (Playwright, device_scale_factor=2, full_page for long pages).
  Measure highlight boxes with `locator.bounding_box()` instead of guessing.
- Cloud console (needs the user's Chrome login, `authuser=<n>`): base `zoom` scale 0.5 + 2x tile via the
  CSS `T(x,y)` trick, scale 1, `save_to_disk`. Scaled saves are saved small, so tiles must be scale 1.
- Diagrams: `course/diagrams/make.py` (JSON specs, icon-first, white background).
- Blur emails in the FILES before committing, and with `blur=` in the film.

## 3. Write films
`from common import *` (SHOTS, FRAMES auto: 2x pictures → half size, console bases → double).
Helpers: `title`, `lst`, `flow`, `N`, `T(n, chip, beats)`. Rules: titles ≤ ~22 chars; list row names and
flow `at` phrases must be spoken words exactly ("ten thousand", not "10,000"); simple words; check every
spoken fact against the screenshot (we caught a wrong "Status: down" and wrong token numbers this way).

## 4. Render
`uv run --with edge-tts --with pillow --with numpy python tour.py partN stills` → read only `sheet.jpg`,
then `... video`. Voice `en-US-AndrewNeural`, **RATE -6%** (-14% felt way too slow), LEAD/GAP 0.3/0.6.
edge-tts can time out: just rerun (voice lines are cached). Render parts one after another.
GPU encoding does not help here (driver < 570 can't use NVENC with ffmpeg 8; libx264 veryfast is as fast).

## 5. Assemble + hand-off
`uv run --with edge-tts --with pillow python course/video/assemble.py` → white cards, demo clip spliced
before the Part 1 shop tour, one mp4 in `videos/`, and `course/video/TRANSCRIPT.md` (every line, by scene)
for the human to record. Later: replace the voice per part with the user's recording (faster-whisper on
GPU works well for word timings/sync).

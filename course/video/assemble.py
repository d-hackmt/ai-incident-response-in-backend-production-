"""Join all parts into one crash course: white title cards between parts, a real demo clip, subtitles,
and a transcript for the human voice-over.

Usage: uv run --with edge-tts python course/video/assemble.py
Out:   videos/ai-system-design-crash-course.mp4 (+ .srt) and course/video/TRANSCRIPT.md
"""

import asyncio
import importlib.util
import re
import subprocess
from pathlib import Path

import edge_tts

HERE = Path(__file__).parent
OUT = HERE.parents[1] / "videos"
FF, FP = "C:/ffmpeg/ffmpeg.exe", "C:/ffmpeg/ffprobe.exe"

def _video_codec() -> list:
    """Use the NVIDIA GPU encoder when the driver supports it, else a fast CPU preset."""
    test = subprocess.run([FF, "-v", "error", "-f", "lavfi", "-i", "color=black:s=256x256:d=0.2",
                           "-c:v", "h264_nvenc", "-f", "null", "-"], check=False, capture_output=True)
    if test.returncode == 0:
        return ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "21"]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"]


ENC = [*_video_codec(), "-pix_fmt", "yuv420p", "-r", "25", "-c:a", "aac", "-ar", "48000", "-ac", "1", "-b:a", "128k"]
PARTS = [("part0", None), ("part1", "Part 1 · System design & the problem"),
         ("part2", "Part 2 · The solution & the architecture"), ("part3", "Part 3 · Building it on Google Cloud"),
         ("part4", "Part 4 · The AI responders at work"), ("part5", "Wrap-up · AI system design")]
DEMO_LINE = ("Before we look closely, here is the real shop, moving. A customer browses the menu, searches "
             "for chai, fills the cart... and places an order.")
DEMO_AT = "This is the real ChaiCart website."  # the demo clip plays right before this sentence


def run(*args):
    subprocess.run([*args], check=True, capture_output=True)


def length(f) -> float:
    return float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                check=False, capture_output=True, text=True).stdout)


def white_card(text: str, f: Path):
    """3 seconds, white, the part's name in big dark letters, silent audio."""
    safe = text.replace(":", r"\:").replace("'", "")
    draw = (f"drawtext=fontfile='C\\:/Windows/Fonts/segoeuib.ttf':text='{safe}':fontcolor=0x0b3b3a:"
            "fontsize=78:x=(w-tw)/2:y=(h-th)/2")
    run(FF, "-y", "-f", "lavfi", "-i", "color=white:s=1920x1080:d=3:r=25", "-f", "lavfi", "-i",
        "anullsrc=r=48000:cl=mono", "-t", "3", "-vf", draw, *ENC, str(f))


def demo_clip(f: Path):
    """Real footage from our earlier product demo (ChaiCart shopping), sped up, with one narration line."""
    voice = HERE / "demo_voice.mp3"
    asyncio.run(edge_tts.Communicate(DEMO_LINE, "en-US-AndrewNeural", rate="-6%").save(str(voice)))
    dur = length(voice) + 1.2
    run(FF, "-y", "-ss", "5.5", "-t", str(dur * 1.6), "-i", str(OUT / "01-product-demo.mp4"), "-i", str(voice),
        "-filter_complex", "[0:v]setpts=PTS/1.6,scale=1920:1080,fps=25[v];[1:a]adelay=500,apad[a]",
        "-map", "[v]", "-map", "[a]", "-t", str(dur), *ENC, str(f))


def split_part1(f: Path, demo: Path) -> Path:
    """Insert the demo clip into part 1, right before the shop tour starts."""
    srt = (HERE / "part1" / "tour.srt").read_text(encoding="utf-8")
    stamp = re.search(r"(\d\d):(\d\d):(\d\d),(\d\d\d) --> [^\n]+\n" + re.escape(DEMO_AT[:20]), srt)
    h, m, s, ms = map(int, stamp.groups())
    t = h * 3600 + m * 60 + s + ms / 1000 - 0.3
    a, b = HERE / "p1a.mp4", HERE / "p1b.mp4"
    run(FF, "-y", "-i", str(f), "-t", f"{t:.2f}", *ENC, str(a))
    run(FF, "-y", "-ss", f"{t:.2f}", "-i", str(f), *ENC, str(b))
    joined = HERE / "p1-with-demo.mp4"
    concat([a, demo, b], joined)
    return joined


def concat(files: list, f: Path):
    lst = HERE / "concat.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in files), encoding="utf-8")
    run(FF, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), *ENC, str(f))


def transcript() -> str:
    """Every spoken line, part by part, scene by scene: the script for the human voice-over."""
    out = ["# Voice-over transcript — AI System Design crash course\n",
           "Read each scene's lines in order. Pause slightly between lines.\n"]
    for folder, name in PARTS:
        spec = importlib.util.spec_from_file_location("film", HERE / folder / "film.py")
        film = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(film)
        out.append(f"\n## {name or 'Intro'}\n")
        for n, scene in enumerate(film.SCENES, 1):
            if folder == "part1" and any(DEMO_AT in b[0] for b in scene["beats"]):
                out.append(f"\n**Demo clip (real footage)**\n\n{DEMO_LINE}\n")
            label = scene.get("chip") or scene.get("card", {}).get("big", "").replace("**", "")
            out.append(f"\n**Scene {n} — {label}**\n")
            out += [f"\n{b[0]}" for b in scene["beats"]]
            out.append("")
    return "\n".join(out) + "\n"


def main():
    pieces = []
    demo = HERE / "demo.mp4"
    demo_clip(demo)
    for k, (folder, name) in enumerate(PARTS):
        if name:
            card = HERE / f"card{k}.mp4"
            white_card(name, card)
            pieces.append(card)
        video = HERE / folder / "tour.mp4"
        pieces.append(split_part1(video, demo) if folder == "part1" else video)
    final = OUT / "ai-system-design-crash-course.mp4"
    concat(pieces, final)
    (HERE / "TRANSCRIPT.md").write_text(transcript(), encoding="utf-8")
    print(f"{final}  {length(final) / 60:.1f} min")


if __name__ == "__main__":
    main()

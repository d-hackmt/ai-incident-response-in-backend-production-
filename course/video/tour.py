"""Turn screenshots plus a short script into a slow narrated 1080p tour video.

    python tour.py FILM_DIR stills   voice + one still per beat -> sheet.jpg (check this first)
    python tour.py FILM_DIR video    voice + render + join      -> tour.mp4, tour.srt
    python tour.py FILM_DIR video 4,31  redo only these scenes, then join again (same number of scenes)

FILM_DIR/film.py holds the content; see SKILL.md. Needs: edge-tts, pillow, numpy, ffmpeg.
"""
import asyncio, functools, hashlib, importlib.util, json, os, shutil, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

D, MODE = os.path.abspath(sys.argv[1]), sys.argv[2]
_s = importlib.util.spec_from_file_location("film", os.path.join(D, "film.py"))
film = importlib.util.module_from_spec(_s); _s.loader.exec_module(film)
SCENES, SHOTS = film.SCENES, film.SHOTS
VOICE, RATE = getattr(film, "VOICE", "en-US-AndrewNeural"), getattr(film, "RATE", "-14%")
FF = shutil.which("ffmpeg") or "C:/ffmpeg/ffmpeg.exe"
W, H, FPS, SR = 1920, 1080, 25, 48000
LEAD, GAP = 0.3, 0.6
# Our palette (deep ocean teal): highlight lime, title gradient cyan -> lime, kicker mint
YEL, ORANGE, PINK = (163, 230, 53), (34, 211, 238), (163, 230, 53)
MINT = (52, 211, 153)
p_ = lambda *a: os.path.join(D, "build", *a)

def font(size, name="segoeuib.ttf"): return ImageFont.truetype("C:/Windows/Fonts/" + name, size)
def clip(text): return p_("a", hashlib.md5((VOICE + RATE + text).encode()).hexdigest()[:12])
def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def seconds(text): return os.path.getsize(clip(text) + ".pcm") / 2 / SR

# ---------- voice (cached by text, so only changed lines are made again)
async def voice():
    import edge_tts
    sem = asyncio.Semaphore(5)
    async def one(t):
        f = clip(t)
        if os.path.exists(f + ".json"): return
        async with sem:
            for k in range(4):
                try:
                    subs = []
                    with open(f + ".mp3", "wb") as o:
                        async for c in edge_tts.Communicate(t, VOICE, rate=RATE, boundary="SentenceBoundary").stream():
                            if c["type"] == "audio": o.write(c["data"])
                            else: subs.append((c["offset"] / 1e7, c["duration"] / 1e7, c["text"]))
                    subprocess.run([FF, "-y", "-v", "error", "-i", f + ".mp3", "-ac", "1", "-ar", str(SR), "-f", "s16le", f + ".pcm"], check=True)
                    json.dump(subs, open(f + ".json", "w")); return
                except Exception:
                    if k == 3: raise
                    await asyncio.sleep(2)
    await asyncio.gather(*[one(t) for t in {b[0] for s in SCENES for b in s["beats"]}])

# ---------- soft sounds, meant to be barely noticed
def sound(name):
    q = lambda s: np.arange(int(s * SR)) / SR
    if name == "whoosh":
        t = q(.45); n = np.convolve(np.random.default_rng(7).standard_normal(len(t)), np.ones(24) / 24, "same"); x, g = n * np.sin(np.pi * t / .45) ** 2, -24
    if name == "pop": t = q(.09); x, g = np.sin(2 * np.pi * np.cumsum(620 * np.exp(-t * 14) + 240) / SR) * np.exp(-t * 46), -28
    if name == "tick": t = q(.035); x, g = np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 170), -31
    if name == "thud": t = q(.36); x, g = np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t * 9) + 46) / SR) * np.exp(-t * 11), -20
    if name == "ding": t = q(.7); x, g = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((880, .6, 7), (1320, .4, 9))), -28
    return x / np.abs(x).max() * 10 ** (g / 20) * 32767

def said_at(text, phrase):
    """Second at which a phrase is spoken, estimated inside its sentence."""
    for o, d, line in json.load(open(clip(text) + ".json")):
        k = line.lower().find(phrase.lower())
        if k >= 0: return LEAD + o + d * k / len(line)
    raise SystemExit(f'phrase not spoken: "{phrase}" in "{text[:60]}..."')

# ---------- pictures
@functools.lru_cache(4)
def _backdrop(w, h):
    """Deep ocean teal, faint grid, cyan glow top left, emerald glow bottom right."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); x /= w; y /= h
    g = lambda cx, cy: np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / .12)[..., None]
    a = np.array([4, 22, 28]) + g(.05, 0) * np.array([0, 60, 80]) + g(1, 1) * np.array([6, 70, 52])
    s = max(24, w // 32); a[::s] += 7; a[:, ::s] += 7
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))

def backdrop(w, h): return _backdrop(w, h).copy()

def title(im, x, y, text, size):
    """White title; the part between ** gets the orange-to-pink gradient."""
    f = font(size); d = ImageDraw.Draw(im)
    for k, part in enumerate(text.split("**")):
        if k % 2:
            m = Image.new("L", im.size); ImageDraw.Draw(m).text((x, y), part, font=f, fill=255); w = max(1, f.getlength(part))
            t = np.clip((np.arange(im.width) - x) / w, 0, 1)[None, :, None]; row = np.array(ORANGE) * (1 - t) + np.array(PINK) * t
            im.paste(Image.fromarray(np.broadcast_to(row, (im.height, im.width, 3)).astype(np.uint8)), (0, 0), m)
        else: d.text((x, y), part, font=f, fill="white")
        x += f.getlength(part)

Z = 2   # screenshots are rebuilt at twice their size, from sharp tiles
def x2(b): return tuple(v * Z for v in b) if b else None

@functools.lru_cache(8)
def _page(img, tiles, blur):
    """Base picture plus 2x tiles. A tile is (file, x, y, width[, part of its height to keep]) in base pixels."""
    im = Image.open(os.path.join(SHOTS, img)).convert("RGB"); w, h = film.FRAMES.get(img, im.size) if hasattr(film, "FRAMES") else im.size
    im = im.resize((w * Z, h * Z), Image.LANCZOS)
    for f, x, y, tw, *keep in tiles:
        t = Image.open(os.path.join(SHOTS, f)).convert("RGB"); k = tw * Z / t.width
        if keep: t = t.crop((0, 0, t.width, int(t.height * keep[0])))
        im.paste(t.resize((round(t.width * k), round(t.height * k)), Image.LANCZOS), (round(x * Z), round(y * Z)))
    for b in map(x2, blur):
        bw, bh = b[2] - b[0], b[3] - b[1]
        im.paste(im.crop(b).resize((max(1, bw // 28), max(1, bh // 28))).resize((bw, bh), Image.BILINEAR), b[:2])
    return im
def page(s): return _page(s["img"], tuple(map(tuple, s.get("tiles", []))), tuple(map(tuple, s.get("blur", []))))

def load(s):
    """Float the page as a rounded window on the backdrop, 16:9."""
    im = page(s); cx, cy = 0, 0
    if "crop" in s: q = x2(s["crop"]); im = im.crop(tuple(map(round, q))); cx, cy = q[:2]
    w, h = im.size; cw = round(max(w * 1.05, h * 1.05 * 16 / 9)); ch = round(cw * 9 / 16)
    pad = backdrop(cw, ch); off = ((cw - w) // 2, (ch - h) // 2)
    m = Image.new("L", (w, h)); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 22, fill=255); pad.paste(im, off, m)
    ImageDraw.Draw(pad).rounded_rectangle((off[0], off[1], off[0] + w, off[1] + h), 22, outline=(40, 120, 125), width=2)
    return pad, (off[0] - cx, off[1] - cy)

def pointer(fr, c, xy, click):
    """The mouse arrow; click 0..1 draws the ripple."""
    k = W / c[2]; x, y = (xy[0] - c[0] + c[2] / 2) * k, (xy[1] - c[1] + c[2] * 9 / 32) * k; d = ImageDraw.Draw(fr, "RGBA")
    if 0 < click < 1: r = 12 + 46 * click; d.ellipse((x - r, y - r, x + r, y + r), outline=YEL + (int(255 * (1 - click)),), width=7)
    d.polygon([(x + a * 1.5, y + b * 1.5) for a, b in ((0, 0), (0, 29), (7, 23), (12, 34), (17, 32), (12, 21), (21, 21))], fill="white", outline=(20, 20, 20), width=3)
    return fr

def camera(P, off, b, least=.5):
    """Frame the highlight box by itself; no box means the full view."""
    if not b: return (P.width / 2, P.height / 2, P.width)
    w = min(P.width, max((b[2] - b[0]) * 1.25, (b[3] - b[1]) * 1.35 * 16 / 9, P.width * least)); h = w * 9 / 16
    x, y = (b[0] + b[2]) / 2 + off[0], (b[1] + b[3]) / 2 + off[1]
    return (min(max(x, w / 2), P.width - w / 2), min(max(y, h / 2), P.height - h / 2), w)

def on_screen(c, off, b):
    k, x0, y0 = W / c[2], c[0] - c[2] / 2, c[1] - c[2] * 9 / 32
    r = [(b[0] + off[0] - x0) * k - 8, (b[1] + off[1] - y0) * k - 8, (b[2] + off[0] - x0) * k + 8, (b[3] + off[1] - y0) * k + 8]
    return r

def highlight(fr, c, off, b, a):
    a = max(0, min(1, a))
    if not b or not a: return fr
    r = on_screen(c, off, b)
    m = Image.new("L", (W, H), int(105 * a)); ImageDraw.Draw(m).rounded_rectangle(r, 14, fill=0)
    fr = Image.composite(Image.new("RGB", (W, H)), fr, m)
    o = Image.new("L", (W, H)); ImageDraw.Draw(o).rounded_rectangle(r, 14, outline=int(255 * a), width=5)
    fr.paste(YEL, (0, 0), o); return fr

def chip(fr, text, y):
    if not text: return fr
    f = font(30); d = ImageDraw.Draw(fr)
    d.rounded_rectangle((40, y, 88 + f.getlength(text), y + 58), 16, fill=(28, 36, 56), outline=(120, 160, 240), width=2)
    d.text((64, y + 8), text, font=f, fill=(240, 244, 255)); return fr

def shown(s, j, t, at):
    """0..1: how visible a thing is. at = (beat, phrase): it appears when the phrase is spoken."""
    if at is None or j > at[0]: return 1
    return 0 if j < at[0] else ease((t - said_at(s["beats"][j][0], at[1])) / .35)

def wrap(text, f, w):
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            if line and f.getlength(line + " " + word) > w: out.append(line); line = word
            else: line = (line + " " + word).strip()
        out.append(line)
    return out

def put(im, el, xy, a):
    if a <= 0: return
    im.paste(el, (round(xy[0]), round(xy[1] + 14 * (1 - a))), el.getchannel("A").point(lambda v: int(v * a)))

@functools.lru_cache(256)
def emoji(ch, size):
    e = Image.new("RGBA", (size * 2, size * 2)); ImageDraw.Draw(e).text((size, size), ch, font=ImageFont.truetype("C:/Windows/Fonts/seguiemj.ttf", size), embedded_color=True, anchor="mm"); return e

@functools.lru_cache(256)
def node(w, h, icon, name, sub, col):
    e = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(e); d.rounded_rectangle((2, 2, w - 3, h - 3), 26, fill=(22, 28, 52, 255), outline=col, width=4)
    ic = emoji(icon, 92); e.alpha_composite(ic, ((w - ic.width) // 2, 2)) if ic.width <= w else e.alpha_composite(ic.crop(((ic.width - w) // 2, 0, (ic.width + w) // 2, ic.height)), (0, 2))
    d.text((w / 2, 182), name, font=font(38 if font(38).getlength(name) < w - 24 else 30), fill="white", anchor="mm")
    for n, l in enumerate(wrap(sub, font(27, "segoeui.ttf"), w - 30)): d.text((w / 2, 226 + n * 34), l, font=font(27, "segoeui.ttf"), fill=(180, 192, 218), anchor="mm")
    return e

@functools.lru_cache(256)
def text_row(text, w, size=38):
    f = font(size, "segoeui.ttf"); ls = wrap(text, f, w - 50); lh = int(size * 1.35); e = Image.new("RGBA", (w, lh * len(ls) + 8)); d = ImageDraw.Draw(e)
    d.ellipse((6, lh // 2 - 6, 20, lh // 2 + 8), fill=ORANGE)
    for n, l in enumerate(ls): d.text((44, n * lh), l, font=f, fill=(228, 234, 246))
    return e

@functools.lru_cache(64)
def bubble(text, time, w):
    f = font(28, "segoeui.ttf"); ls = wrap(text, f, w - 40); e = Image.new("RGBA", (w, 36 * len(ls) + 96)); d = ImageDraw.Draw(e)
    d.rounded_rectangle((0, 0, w - 1, e.height - 1), 20, fill=(43, 82, 120, 255)); e.alpha_composite(emoji("\U0001F4F0", 26), (6, 2))
    d.text((56, 12), "Your Daily Digest", font=font(25), fill="white")
    for n, l in enumerate(ls): d.text((20, 54 + n * 36), l, font=f, fill=(235, 242, 250))
    d.text((w - 18, e.height - 14), time, font=font(19, "segoeui.ttf"), fill=(160, 190, 220), anchor="rs"); return e

def points(im, s, j, t, x, y, w, size=38):
    for text, at in s["card"].get("points", []):
        e = text_row(text, w, size); put(im, e, (x, y), shown(s, j, t, at)); y += e.height + 12

def flow(im, s, j, t):
    c = s["card"]; N = c["nodes"]; n = len(N); gap = 84; d = ImageDraw.Draw(im); w = min(440, (1600 - gap * (n - 1)) // n); h = 312; y0 = 300
    X = [160 + k * (w + gap) for k in range(n)]; vis = [shown(s, j, t, q.get("at")) for q in N]
    for k, q in enumerate(N):
        bad = shown(s, j, t, q["bad"]) if "bad" in q else 0
        put(im, node(w, h, q["icon"], q["name"], q["sub"], (255, 110, 100) if bad > .5 else (110, 214, 140) if q.get("good") else (88, 120, 210)), (X[k], y0), vis[k])
        if k and vis[k] > .5:
            a, b, y = X[k] - gap + 10, X[k] - 12, y0 + h // 2; broke = any("bad" in p and shown(s, j, t, p["bad"]) > .5 for p in N[:k]); col = (255, 110, 100) if broke else (150, 172, 230)
            d.line((a, y, b - 10, y), fill=col, width=6); d.polygon([(b, y), (b - 20, y - 13), (b - 20, y + 13)], fill=col)
            if broke: d.line((a + 14, y - 24, b - 24, y + 24), fill=col, width=8); d.line((a + 14, y + 24, b - 24, y - 24), fill=col, width=8)
            else: u = (t * .9 - k * .25) % 1; z = a + (b - 14 - a) * u; d.ellipse((z - 9, y - 9, z + 9, y + 9), fill=YEL)
    points(im, s, j, t, 160, 662, 1600)

def phone(im, s, j, t):
    c = s["card"]; d = ImageDraw.Draw(im); x, y, w, h = 160, 290, 560, 740
    d.rounded_rectangle((x - 10, y - 10, x + w + 10, y + h + 10), 48, fill=(6, 8, 14), outline=(110, 124, 160), width=3)
    p = Image.new("RGBA", (w, h), (14, 22, 33, 255)); q = ImageDraw.Draw(p); my = 116
    for m in c["msgs"]:
        a = shown(s, j, t, m.get("at"))
        if "quiet" in m:
            f = font(26, "segoeui.ttf"); lw = f.getlength(m["quiet"]) + 44; e = Image.new("RGBA", (int(lw), 44)); g = ImageDraw.Draw(e)
            g.rounded_rectangle((0, 0, lw - 1, 43), 21, fill=(70, 34, 44, 255) if m.get("bad") else (34, 46, 62, 255)); g.text((lw / 2, 21), m["quiet"], font=f, fill=(255, 190, 180) if m.get("bad") else (170, 186, 206), anchor="mm")
            put(p, e, ((w - lw) / 2, my), a); my += 60
        else: e = bubble(m["text"], m["time"], w - 50); put(p, e, (16, my), a); my += e.height + 16
    q.rectangle((0, 0, w, 96), fill=(23, 33, 43)); q.ellipse((22, 18, 82, 78), fill=(60, 140, 220)); e = emoji("\U0001F916", 34); p.alpha_composite(e, (18, 14))
    q.text((100, 16), "News Digest Bot", font=font(30), fill="white"); q.text((100, 54), c.get("note", "Telegram"), font=font(22, "segoeui.ttf"), fill=(120, 150, 180))
    m = Image.new("L", (w, h)); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 38, fill=255); im.paste(p, (x, y), m)
    px, py, pw = 800, 290, 1000
    if "back" in c:
        b = c["back"]; a = shown(s, j, t, b.get("at")); el = backend(b["scene"], tuple(b["box"]), pw)
        put(im, el, (px, py), a); py += el.height + 26
    points(im, s, j, t, px, py, pw, 36)

@functools.lru_cache(16)
def backend(k, box, w):
    """A sharp cut-out of another scene's page, to stand next to the phone."""
    c = page(SCENES[k] if isinstance(k, int) else next(z for z in SCENES if z.get("id") == k)).crop(x2(box)); h = min(420, round(c.height * w / c.width)); c = c.resize((w, round(c.height * w / c.width)), Image.LANCZOS).crop((0, 0, w, h))
    e = Image.new("RGBA", (w, h + 46)); d = ImageDraw.Draw(e); d.text((2, 0), "WHAT THE BACKEND SHOWS", font=font(28), fill=ORANGE)
    m = Image.new("L", (w, h)); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 18, fill=255); e.paste(c, (0, 46), m); d.rounded_rectangle((0, 46, w - 1, h + 45), 18, outline=YEL, width=3); return e

def events(s):
    """Every timed thing on a card: (beat, phrase, sound)."""
    c = s.get("card", {}); out = [(*q["at"], "pop") for q in c.get("nodes", []) if q.get("at")] + [(*q["bad"], "thud") for q in c.get("nodes", []) if q.get("bad")]
    out += [(*at, "pop") for _, at in c.get("points", []) if at] + [(*m["at"], "thud" if m.get("bad") else "pop" if "quiet" in m else "ding") for m in c.get("msgs", []) if m.get("at")]
    if c.get("back", {}).get("at"): out.append((*c["back"]["at"], "pop"))
    if c.get("type") == "list": out += [(1, r[0].lstrip("0123456789. ").rstrip("?"), "pop") for r in c["rows"]]
    return out

def card(s, j, t):
    """title: kicker, big, sub | list: kicker, big, rows[(name, meaning)] | compare: kicker, big, good, bad, note, end"""
    c = s["card"]; im = backdrop(W, H); d = ImageDraw.Draw(im); T = s["beats"][j][0]
    if c["type"] == "title":
        d.text((160, 330), c["kicker"].upper(), font=font(38), fill=MINT); title(im, 156, 400, c["big"], 130)
        d.text((160, 600), c["sub"], font=font(50, "segoeui.ttf"), fill=(185, 225, 222)); return im
    if c["type"] in ("flow", "phone"):
        d.text((160, 90), c["kicker"].upper(), font=font(34), fill=MINT); title(im, 157, 134, c["big"], 80)
        (flow if c["type"] == "flow" else phone)(im, s, j, t); return im
    d.text((160, 110), c["kicker"].upper(), font=font(34), fill=MINT); title(im, 157, 160, c["big"], 88)
    if j >= 1 and c["type"] == "list":
        for n, (x, y) in enumerate(c["rows"]):
            if j > 1 or t >= row_time(T, x):
                step = min(150, 700 // len(c["rows"])); yy = 320 + n * step; d.rounded_rectangle((160, yy, 1500, yy + step - 18), 20, fill=(8, 40, 46), outline=(30, 130, 130), width=2)
                mid = yy + (step - 18) // 2; d.text((200, mid), x, font=font(46), fill=YEL, anchor="lm"); d.text((720, mid), y, font=font(46, "segoeui.ttf"), fill=(225, 232, 245), anchor="lm")
    if j >= 1 and c["type"] == "compare":
        f = font(64, "consola.ttf"); good, bad = c["good"], c["bad"]
        for y, (label, v), col in ((350, good, (130, 220, 150)), (570, bad, (255, 140, 130))):
            d.rounded_rectangle((160, y, 1640, y + 180), 20, fill=(8, 40, 46), outline=col, width=2)
            d.text((200, y + 18), label, font=font(34, "segoeui.ttf"), fill=(170, 182, 205)); d.text((200, y + 75), v, font=f, fill=col)
        x = 200 + f.getlength(bad[1][:len(os.path.commonprefix([good[1], bad[1]]))])
        d.polygon([(x, 722), (x - 18, 752), (x + 18, 752)], fill=YEL); d.text((x, 762), c["note"], font=font(40), fill=YEL, anchor="ma")
    if j >= 2 and c.get("end"): d.text((160, 880), c["end"], font=font(48), fill="white")
    return im

def row_time(text, name): return said_at(text, name.lstrip("0123456789. ").rstrip("?"))

def scene(i):
    s, B, img = SCENES[i], SCENES[i]["beats"], "img" in SCENES[i]; warn = []
    if img:
        P, off = load(s); B = [(b[0], x2(b[1]), *b[2:]) for b in B]; cams = [camera(P, off, b[1], s.get("zoom", .74 if "crop" in s else .5)) for b in B]; y = H - 84
        spots, last = [], (P.width * .55, P.height * .6)
        for b in B:
            if b[1]: q = b[1]; click = "click" in b[2:]; last = (q[0] + off[0] + (q[2] - q[0]) * .6, off[1] + (q[1] + (q[3] - q[1]) * .5 if click else q[3] - 2))
            spots.append(last)
        first = (P.width * .55, P.height * .6)
        rects = [on_screen(c, off, b[1]) for c, b in zip(cams, B) if b[1]]
        if any(r[3] > H - 90 and r[0] < 900 for r in rects): y = 26
        for r in rects:
            if min(r[0], r[1]) < -9 or r[2] > W + 9 or r[3] > H + 9: warn.append(f"scene {i}: highlight cut off {r}")
    def frame(j, t):
        if not img:
            new = card(s, j, t); return new if j == 0 or t >= .4 else Image.blend(card(s, j - 1, 99), new, ease(t / .4))
        a = cams[j - 1] if j else camera(P, off, None); e = ease((t - .15) / 1.4)
        c = tuple(p + (q - p) * e for p, q in zip(a, cams[j])); h = c[2] * 9 / 16
        f = P.resize((W, H), Image.BICUBIC, box=(max(0, c[0] - c[2] / 2), max(0, c[1] - h / 2), min(P.width, c[0] + c[2] / 2), min(P.height, c[1] + h / 2)))
        if j: f = highlight(f, c, off, B[j - 1][1], 1 - t / .3)
        f = highlight(f, c, off, B[j][1], (t - 1.35) / .4); u = ease((t - .3) / 1.1); p0 = spots[j - 1] if j else first
        f = pointer(f, c, tuple(p + (q - p) * u for p, q in zip(p0, spots[j])), (t - 1.45) / .45 if "click" in B[j][2:] else 0)
        return chip(f, s.get("chip"), y)
    if MODE == "stills":
        for j in range(len(B)): frame(j, 99).resize((480, 270), Image.LANCZOS).save(p_("st", f"{i:02d}_{j}.png"))
        return warn
    enc = subprocess.Popen([FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-threads", "2", "-pix_fmt", "yuv420p", p_("v", f"{i:02d}.mp4")], stdin=subprocess.PIPE)
    pcm = b""; ev = events(s); busy = [max([said_at(B[j][0], p) for b, p, _ in ev if b == j], default=0) for j in range(len(B))]
    for j, b in enumerate(B):
        n = frames(b[0])
        for k in range(n):
            t = k / FPS
            if (t <= 1.95 if img else k <= 11 or k % 2 == 0 and (s["card"]["type"] == "flow" or t <= busy[j] + .5)): im = frame(j, k / FPS); raw = im.tobytes()   # after 1.9 s the picture holds still
            a = min(1, (k + 1) / 8 if j == 0 else 1, (n - k) / 8 if j == len(B) - 1 else 1)
            enc.stdin.write(raw if a == 1 else ImageEnhance.Brightness(im).enhance(a).tobytes())
        x = b"\0" * (int(LEAD * SR) * 2) + open(clip(b[0]) + ".pcm", "rb").read(); x = np.frombuffer(x.ljust(n * SR // FPS * 2, b"\0"), np.int16).astype(np.float32)
        cues = [(0, s.get("sound", "whoosh"))] if j == 0 else [(.1, "pop")] if not img else []
        if img and b[1]: cues.append((1.4, "tick"))
        if any(e[0] == j for e in ev): cues = cues[:j == 0] + [(said_at(b[0], p), n_) for q, p, n_ in ev if q == j]
        for at, name in cues:
            z = sound(name); k = int(at * SR); z = z[:len(x) - k]; x[k:k + len(z)] += z
        pcm += x.clip(-32768, 32767).astype(np.int16).tobytes()
    enc.stdin.close(); assert enc.wait() == 0, i
    open(p_("v", f"{i:02d}.pcm"), "wb").write(pcm); return warn

def frames(text): return round((LEAD + seconds(text) + GAP) * FPS)

def srt():
    out, t = [], 0
    tm = lambda x: f"{int(x // 3600):02d}:{int(x // 60 % 60):02d}:{int(x % 60):02d},{int(x % 1 * 1000):03d}"
    for s in SCENES:
        for b in s["beats"]:
            lines = json.load(open(clip(b[0]) + ".json"))
            for n, (o, d, text) in enumerate(lines):
                if n + 1 < len(lines): d = min(d, lines[n + 1][0] - o - .02)   # never overlap the next line
                out.append(f"{len(out) + 1}\n{tm(t + LEAD + o)} --> {tm(t + LEAD + o + d)}\n{text}\n")
            t += frames(b[0]) / FPS
    open(os.path.join(D, "tour.srt"), "w", encoding="utf-8").write("\n".join(out)); return t

def main():
    for x in ("a", "v", "st"): os.makedirs(p_(x), exist_ok=True)
    asyncio.run(voice()); N = range(len(SCENES))
    for s in SCENES:
        for b, p, _ in events(s): said_at(s["beats"][b][0], p)
    with Pool(6) as q: warn = sum(q.map(scene, [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else N, chunksize=1), [])
    print("\n".join(warn) or "no highlight is cut off")
    if MODE == "stills":
        fs = [p_("st", f"{i:02d}_{j}.png") for i in N for j in range(len(SCENES[i]["beats"]))]; cols = 6
        sheet = Image.new("RGB", (cols * 320, -(-len(fs) // cols) * 180))
        for k, f in enumerate(fs): sheet.paste(Image.open(f).resize((320, 180), Image.LANCZOS), (k % cols * 320, k // cols * 180))
        sheet.save(os.path.join(D, "sheet.jpg"), quality=88); print(len(fs), "beats -> sheet.jpg"); return
    total = srt()
    open(p_("list.txt"), "w").writelines(f"file 'v/{i:02d}.mp4'\n" for i in N)
    with open(p_("all.pcm"), "wb") as o: [o.write(open(p_("v", f"{i:02d}.pcm"), "rb").read()) for i in N]
    subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-i", p_("list.txt"), "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", p_("all.pcm"),
        "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5", "-ar", str(SR), "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", os.path.join(D, "tour.mp4")], check=True)
    print(f"tour.mp4 should be {total:.1f} s")

if __name__ == "__main__": main()

"""Scene renderer: turns a scene dict into a 1280x720 PNG with fixed, reviewed templates.

The LLM (or curated script) only supplies data; layout and drawing are deterministic,
so every run looks the same and stays scientifically correct.
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
BG = (15, 23, 42)
PANEL = (30, 41, 59)
TEXT = (241, 245, 249)
MUTED = (148, 163, 184)
ACCENT = (56, 189, 248)
WARM = (251, 146, 60)
GOOD = (74, 222, 128)
PINK = (244, 114, 182)

_FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/Library/Fonts", "C:/Windows/Fonts", "/System/Library/Fonts/Supplemental"]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    names = (["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"] if bold else ["DejaVuSans.ttf", "Arial.ttf", "arial.ttf"])
    for d in _FONT_DIRS:
        for n in names:
            p = Path(d) / n
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size)


def _base(scene: dict, idx: int, total: int, topic_title: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 6], fill=ACCENT)
    if scene["type"] != "title":
        d.text((60, 48), scene["title"], font=font(42, True), fill=TEXT)
        d.rectangle([60, 110, 160, 114], fill=ACCENT)
    d.text((60, H - 44), topic_title, font=font(18), fill=MUTED)
    for i in range(total):
        x = W - 60 - (total - 1 - i) * 22
        d.ellipse([x - 5, H - 36, x + 5, H - 26], fill=ACCENT if i <= idx else PANEL)
    return img, d


def _center(d, text, y, f, fill=TEXT):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)


def _atom(d, cx, cy, r, symbol, electrons, color, start_angle=0.0, skip=(), angles=None):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=4)
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=color)
    f = font(30, True)
    w = d.textlength(symbol, font=f)
    d.text((cx - w / 2, cy - 19), symbol, font=f, fill=BG)
    if angles is None:
        angles = [start_angle + 2 * math.pi * k / max(electrons, 1) for k in range(electrons)]
    pts = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angles]
    for i, (x, y) in enumerate(pts):
        if i in skip:
            continue
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=WARM)
    return pts


def draw_title(scene, d):
    _center(d, scene["title"], 270, font(56, True))
    _center(d, scene.get("subtitle", ""), 360, font(30), MUTED)
    d.rectangle([W / 2 - 60, 430, W / 2 + 60, 434], fill=ACCENT)


def draw_bullets(scene, d):
    y = 180
    for b in scene["bullets"]:
        d.rounded_rectangle([60, y, W - 60, y + 110], radius=18, fill=PANEL)
        d.ellipse([92, y + 43, 116, y + 67], fill=ACCENT)
        d.text((145, y + 36), b, font=font(32), fill=TEXT)
        y += 135


def draw_ph_scale(scene, d):
    x0, x1, y0, y1 = 100, W - 100, 300, 380
    step = (x1 - x0) / 15
    for i in range(15):
        t = i / 14
        if t < 0.5:
            c = (int(239 - 60 * t * 2), int(68 + 150 * t * 2), int(68))
        else:
            u = (t - 0.5) * 2
            c = (int(179 - 120 * u), int(218 - 120 * u), int(68 + 180 * u))
        if i == 7:
            c = (74, 222, 128)
        d.rectangle([x0 + i * step, y0, x0 + (i + 1) * step - 3, y1], fill=c)
        f = font(26, True)
        s = str(i)
        d.text((x0 + i * step + step / 2 - d.textlength(s, font=f) / 2, y0 + 24), s, font=f, fill=BG)
    d.text((x0, 220), "\u2190 ACIDIC", font=font(30, True), fill=(248, 113, 113))
    _center(d, "NEUTRAL", 220, font(30, True), GOOD)
    t = "BASIC \u2192"
    d.text((x1 - d.textlength(t, font=font(30, True)), 220), t, font=font(30, True), fill=(129, 140, 248))
    for k, (ph, label) in enumerate(scene["markers"]):
        cx = x0 + ph * step + step / 2
        yy = 420 + (k % 2) * 70
        d.line([cx, y1, cx, yy], fill=MUTED, width=2)
        f = font(24)
        d.text((cx - d.textlength(label, font=f) / 2, yy + 4), label, font=f, fill=TEXT)


def draw_log_bars(scene, d):
    bars = scene["bars"]
    mx = max(v for _, v in bars)
    y = 190
    for label, v in bars:
        d.text((90, y + 22), label, font=font(32, True), fill=TEXT)
        wbar = max(30, (W - 420) * v / mx)
        d.rounded_rectangle([250, y, 250 + wbar, y + 80], radius=12, fill=ACCENT)
        d.text((270 + wbar, y + 22), f"{v}\u00d7 H\u207a", font=font(30), fill=MUTED)
        y += 130
    _center(d, "1 step on the scale = 10 \u00d7 more hydrogen ions", 590, font(28, True), WARM)


def draw_share(scene, d):
    (ls, le), (rs, re_) = scene["left"], scene["right"]
    r = 120
    lc, rc, cy = W / 2 - 95, W / 2 + 95, 380
    def outer(n, facing):
        # n unshared electrons, kept away from the side facing the partner atom
        if n == 0:
            return []
        span = math.radians(240)
        start = facing + math.radians(60)
        return [start + span * (k + 0.5) / n for k in range(n)]
    _atom(d, lc, cy, r, ls, 0, ACCENT, angles=outer(le - 1, 0.0))
    _atom(d, rc, cy, r, rs, 0, PINK, angles=outer(re_ - 1, math.pi))
    d.ellipse([W / 2 - 50, cy - 50, W / 2 + 50, cy + 50], outline=GOOD, width=4)
    for dy in (-16, 16):
        d.ellipse([W / 2 - 10, cy + dy - 10, W / 2 + 10, cy + dy + 10], fill=GOOD)
    _center(d, "shared pair = covalent bond", 545, font(28, True), GOOD)
    _center(d, f"{ls} + {rs} \u2192 {scene['result']}", 600, font(32, True), TEXT)


def draw_water(scene, d):
    cx, cy = W / 2, 330
    # 6 valence electrons: two lone pairs drawn on top, one electron in each O-H bond
    _atom(d, cx, cy, 120, "O", 0, PINK, angles=[math.radians(a) for a in (-150, -125, -55, -30)])
    for ang, label in ((math.radians(140), "H"), (math.radians(40), "H")):
        hx, hy = cx + 220 * math.cos(ang), cy + 220 * math.sin(ang)
        d.line([cx + 120 * math.cos(ang), cy + 120 * math.sin(ang), hx - 60 * math.cos(ang), hy - 60 * math.sin(ang)], fill=GOOD, width=6)
        d.ellipse([hx - 60, hy - 60, hx + 60, hy + 60], outline=ACCENT, width=4)
        d.ellipse([hx - 30, hy - 30, hx + 30, hy + 30], fill=ACCENT)
        f = font(28, True)
        d.text((hx - d.textlength(label, font=f) / 2, hy - 17), label, font=f, fill=BG)
        mx, my = cx + 150 * math.cos(ang), cy + 150 * math.sin(ang)
        for off in (-12, 12):
            d.ellipse([mx + off - 9, my - 9, mx + off + 9, my + 9], fill=GOOD)
    _center(d, "O now has 8 outer electrons \u2022 each H has 2", 600, font(28, True), TEXT)


def draw_transfer(scene, d):
    cy = 340
    _atom(d, 330, cy, 110, "Na", 1, ACCENT, start_angle=0)
    # chlorine has 7 outer electrons; the empty slot faces sodium
    _atom(d, W - 330, cy, 130, "Cl", 8, PINK, start_angle=math.pi, skip=(0,))
    d.line([460, cy - 10, W - 480, cy - 10], fill=WARM, width=5)
    d.polygon([(W - 480, cy - 24), (W - 452, cy - 10), (W - 480, cy + 4)], fill=WARM)
    _center(d, "1 electron moves", cy - 60, font(26, True), WARM)
    f = font(34, True)
    d.text((330 - 40, 500), "Na\u207a", font=f, fill=ACCENT)
    d.text((W - 330 - 40, 500), "Cl\u207b", font=f, fill=PINK)
    _center(d, "opposite charges attract \u2192 NaCl", 590, font(30, True), TEXT)


def draw_table(scene, d):
    headers, rows = scene["headers"], scene["rows"]
    cols = [60, 380, 830]
    widths = [320, 450, 390]
    y = 170
    for j, h in enumerate(headers):
        if h:
            d.rounded_rectangle([cols[j], y, cols[j] + widths[j] - 10, y + 70], radius=12, fill=ACCENT if j == 1 else PINK)
            d.text((cols[j] + 24, y + 18), h, font=font(32, True), fill=BG)
    y += 90
    for row in rows:
        d.rounded_rectangle([60, y, W - 60, y + 80], radius=12, fill=PANEL)
        for j, cell in enumerate(row):
            d.text((cols[j] + 24, y + 22), cell, font=font(30, j == 0), fill=MUTED if j == 0 else TEXT)
        y += 95


DRAWERS = {"title": draw_title, "bullets": draw_bullets, "ph_scale": draw_ph_scale, "log_bars": draw_log_bars,
           "share": draw_share, "water": draw_water, "transfer": draw_transfer, "table": draw_table}


def render_scene(scene: dict, idx: int, total: int, topic_title: str, out: Path) -> Path:
    if scene["type"] not in DRAWERS:
        raise ValueError(f"unknown scene type {scene['type']}")
    img, d = _base(scene, idx, total, topic_title)
    DRAWERS[scene["type"]](scene, d)
    img.save(out)
    return out

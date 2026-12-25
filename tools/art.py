"""Digitz artwork that is not part of the rendered panel, drawn from code (Pillow + NumPy).

What shows in the big window: the four lanes, the pictures of the 214 waves (from build/waves.json, which the engine
probe writes from the real tables and samples), the level bars and the playing meters. Also the small pictures of the
LFO shapes and the Sounds mode tile's background. The panel itself is tools/panel_paint.py + tools/render_plates.py.

Colours: everything on the glass is the liquid crystal's own dark green-black; only its strength changes.
"""
import json
import math
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import panel
import panel_geom as G

HERE = Path(__file__).resolve().parent
INK = (14, 34, 30)                # what is written on the glass
FAINT = (104, 146, 124)           # a segment that is off
MID = (52, 88, 74)                # small captions
LCD = (164, 208, 180)
MINT = (158, 218, 194)
CORAL = (255, 128, 98)
WHITE = (250, 251, 252)


@lru_cache(None)
def font(size, kind="semi"):
    name = {"semi": "BarlowSemiCondensed-SemiBold.ttf", "medium": "BarlowSemiCondensed-Medium.ttf",
            "black": "TitilliumWeb-Black.ttf", "bold": "TitilliumWeb-Bold.ttf"}[kind]
    return ImageFont.truetype(str(HERE / "fonts" / name), size)


def text(im, xy, s, size=24, col=INK, anchor="lm", kind="semi", track=0.0):
    d = ImageDraw.Draw(im)
    f = font(size, kind)
    if not track:
        d.text(xy, s, font=f, fill=col, anchor=anchor)
        return
    widths = [d.textlength(ch, font=f) for ch in s]
    total = sum(widths) + track * (len(s) - 1)
    x, y = xy
    x -= total / 2 if anchor[0] == "m" else total if anchor[0] == "r" else 0
    for ch, w in zip(s, widths):
        d.text((x, y), ch, font=f, fill=col, anchor="l" + anchor[1])
        x += w + track


def strip(frames):
    w, h = frames[0].size
    im = Image.new("RGBA", (w, h * len(frames)))
    for i, f in enumerate(frames):
        im.paste(f, (0, i * h))
    return im


def canvas(size, s=4):
    w, h = size
    im = Image.new("RGBA", (w * s, h * s))
    return im, ImageDraw.Draw(im), s


def small(im, size):
    return im.resize(size, Image.LANCZOS)


def glow(im, radius, gain=1.0):
    """The picture with a soft halo of itself underneath."""
    halo = im.filter(ImageFilter.GaussianBlur(radius))
    if gain != 1.0:
        halo.putalpha(halo.getchannel("A").point(lambda v: min(255, int(v * gain))))
    out = Image.new("RGBA", im.size)
    out.alpha_composite(halo)
    out.alpha_composite(im)
    return out


# ---- the waves, as the engine built them ---------------------------------------------------------------------------
@lru_cache(None)
def waves():
    path = HERE.parent / "build" / "waves.json"
    if not path.exists():
        raise SystemExit("build/waves.json is missing: run python tools/probe.py --waves build/waves.json first (tools/build_all.py does)")
    w = json.loads(path.read_text())
    assert len(w) == len(panel.WAVES)
    return w


def wave_picture(k, size=G.WAVE, colour=INK):
    """A cyclic wave as one cycle, a sample as its loudness over the first second, DRAWN as sixteen bars and a pencil."""
    w, h = size
    im, d, s = canvas(size)
    d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=5 * s, outline=FAINT + (255,), width=int(1.4 * s))
    ys = waves()[k]
    mid = h / 2.0
    if k == len(panel.CYCLES) - 1:
        for n in range(16):
            x, top = 9 + n * 8.3, h - 6 - 30 * (0.62 ** n * 0.9 + 0.1 * ((n * 7) % 5) / 5)
            d.rectangle([x * s, top * s, (x + 5) * s, (h - 6) * s], fill=colour + (255,))
        d.line([150 * s, 28 * s, 164 * s, 8 * s], fill=colour + (255,), width=5 * s)
        d.polygon([(146.5 * s, 33 * s), (147.7 * s, 26.2 * s), (152.3 * s, 29.6 * s)], fill=colour + (255,))
    elif len(ys) > 100:                                   # a cycle comes as 129 points, a sample as 56 levels
        d.line([5 * s, mid * s, (w - 5) * s, mid * s], fill=FAINT + (255,), width=s)
        top = max(max(abs(y) for y in ys), 1e-6)
        n = len(ys)
        pts = [((7 + i / (n - 1.0) * (w - 14)) * s, (mid - ys[i] / top * (mid - 6)) * s) for i in range(n)]
        d.line(pts, fill=colour + (255,), width=int(2.4 * s), joint="curve")
    else:
        top = max(max(ys), 1e-6)
        for n, y in enumerate(ys):
            x, r = 8 + n * (w - 16) / len(ys), max(0.7, (y / top) ** 0.7 * (mid - 6))
            d.rectangle([x * s, (mid - r) * s, (x + 1.9) * s, (mid + r) * s], fill=colour + (255,))
    return small(im, size)


def wave_strip():
    return strip([wave_picture(k) for k in range(len(panel.WAVES))])


def lanes():
    """What is drawn on the big window and never changes. Clear everywhere else: the glass is part of the plate."""
    x0, y0, x1, y1 = G.GLASS
    im, d, s = canvas((x1 - x0, y1 - y0), 3)
    P = lambda x, y: ((x - x0) * s, (y - y0) * s)
    for n in range(4):
        q = G.lane_parts(n)
        a, b, c, e = q["box"]
        if n:
            d.line([P(a, b - 3), P(c, b - 3)], fill=FAINT + (255,), width=int(1.6 * s))
        x, y, size = q["chip"]
        d.rounded_rectangle([P(x, y), P(x + size, y + size)], radius=5 * s, fill=INK + (255,))
        d.text(P(x + size / 2.0, y + size / 2.0 - 0.5), str(n + 1), font=font(int(23 * s), "bold"), fill=LCD + (255,), anchor="mm")
        d.text(P(*q["caption"]), "LEVEL", font=font(22 * s), fill=MID + (255,), anchor="lm")
    return small(im, (x1 - x0, y1 - y0))


def level_strip():
    """A source's level, 0 to 100 in 26 pictures: a row of twenty-five blocks."""
    w, h = G.LEVEL
    frames = []
    for f in range(G.BAR_FRAMES):
        im, d, s = canvas((w, h))
        for k in range(G.BAR_FRAMES - 1):
            x = k * w / (G.BAR_FRAMES - 1.0)
            d.rectangle([x * s, 2 * s, (x + 5) * s, (h - 3) * s], fill=(INK if k < f else FAINT) + (255 if k < f else 150,))
        frames.append(small(im, (w, h)))
    return strip(frames)


def meter_strip():
    """What a source is playing: twelve segments."""
    w, h = G.METER
    frames = []
    for f in range(panel.METERS + 1):
        im, d, s = canvas((w, h))
        for k in range(panel.METERS):
            x = k * w / float(panel.METERS)
            d.rounded_rectangle([x * s, s, (x + w / panel.METERS - 4) * s, (h - 2) * s], radius=2 * s, fill=(INK if k < f else FAINT) + (255 if k < f else 120,))
        frames.append(small(im, (w, h)))
    return strip(frames)


# ---- small pictures of the choices ------------------------------------------------------------------------------
def _rand(i):
    x = (i * 2654435761 + 12345) & 0xffffffff
    x ^= x >> 16; x = (x * 0x7feb352d) & 0xffffffff; x ^= x >> 15
    return (x & 0xffff) / 32767.5 - 1


def curve_icon(ys, size, colour, steps=False):
    s = 4
    im = Image.new("RGBA", (size * s, size * s))
    d = ImageDraw.Draw(im)
    n = len(ys)
    lo, hi = min(min(ys), 0), max(max(ys), 1e-6)
    pad = 8 * s
    pts = [(pad + i * (size * s - 2 * pad) / (n - 1), size * s - pad - (y - lo) / (hi - lo) * (size * s - 2 * pad)) for i, y in enumerate(ys)]
    if steps:
        pts = [q for a, b in zip(pts, pts[1:]) for q in (a, (b[0], a[1]))] + [pts[-1]]
    d.line(pts, fill=colour + (255,), width=int(2.2 * s), joint="curve")
    return im.resize((size, size), Image.Resampling.LANCZOS)


def icons(kind, size, colour):
    """A film strip of pictures, one per choice of the parameter `kind`."""
    m = 64
    if kind == "lshape":
        tri = lambda p: 4 * p if p < 0.25 else 2 - 4 * p if p < 0.75 else 4 * p - 4
        f = [curve_icon([tri(i / m) for i in range(m + 1)], size, colour),
             curve_icon([1 - 2 * ((2 * i / m) % 1) for i in range(m + 1)], size, colour),
             curve_icon([1.0 if (2 * i / m) % 1 < 0.5 else -1.0 for i in range(m + 1)], size, colour),
             curve_icon([_rand(k + 3) for k in range(7)], size, colour, steps=True)]
    return strip(f)


# ---- the Sounds mode tile ------------------------------------------------------------------------------------------
def tile_art(w=810, h=330):
    """Background for the Sounds mode tile: the slate panel round a lit window with four waves and their meters."""
    s = 2
    big = Image.new("RGB", (w * s, h * s), (72, 81, 94))
    d = ImageDraw.Draw(big)
    for x in (0, w - 26):                                        # the cheeks
        for k in range(26 * s):
            t = 0.5 + 0.5 * math.sin(k * 0.55 + 2.2 * math.sin(k * 0.13))
            d.line([x * s + k, 0, x * s + k, h * s], fill=tuple(int(a + (b - a) * t) for a, b in zip((60, 38, 25), (124, 82, 52))))
    d.rounded_rectangle([42 * s, 16 * s, (w - 42) * s, (h - 16) * s], radius=12 * s, fill=(14, 16, 18))
    d.rounded_rectangle([52 * s, 26 * s, (w - 52) * s, (h - 26) * s], radius=6 * s, fill=LCD)
    for n, (k, lit) in enumerate(((panel.WAVES.index("Synced 3"), 9), (panel.WAVES.index("House Grand"), 12), (panel.WAVES.index("Bell 2"), 5), (panel.WAVES.index("Choir"), 7))):
        y = 36 + n * 66
        ys = waves()[k]
        top = max(abs(v) for v in ys)
        if k < len(panel.CYCLES):
            pts = [((66 + i / (len(ys) - 1.0) * 210) * s, (y + 28 - ys[i] / top * 24) * s) for i in range(len(ys))]
            d.line(pts, fill=(84, 126, 106), width=4 * s, joint="curve")
        else:
            for i, v in enumerate(ys):
                r = max(1, (v / top) ** 0.7 * 24)
                d.rectangle([(66 + i * 210 / len(ys)) * s, (y + 28 - r) * s, (68.2 + i * 210 / len(ys)) * s, (y + 28 + r) * s], fill=(84, 126, 106))
        for i in range(12):
            x = w - 66 - (12 - i) * 17.5
            d.rounded_rectangle([x * s, (y + 12) * s, (x + 13) * s, (y + 44) * s], radius=2 * s, fill=(84, 126, 106) if i < lit else (142, 186, 160))
    return big.resize((w, h), Image.LANCZOS)

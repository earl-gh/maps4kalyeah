"""Paint every sign of the map as real artwork and pack them into two sheets.

Run: python corner/sign_art.py   (after a build has written build/sign_sizes.json, then build again)
Real Manila signs are paintings: a graded ground, a border, a picture, a second line, and letters with two tones, an outline
and a drop shadow. The relief map carries the same shapes, so gilt and enamel letters catch the light without heavy models.
"""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import sign_specs as D

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "Assets/_Project/Maps/BRANCH_V10/Textures"
SIZES = HERE.parent / "build/sign_sizes.json"
PX = 240      # pixels in a metre
SHEET = 2048
Q = 2         # drawn at twice the size, then made smaller, so every line is clean


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tone(h, f, to=None):
    """Lighter colours lean to yellow, darker ones to wine, as paint does."""
    c = np.array(rgb(h), float)
    t = np.array(to or ((255, 236, 190) if f > 0 else (40, 14, 36)), float)
    return tuple(int(v) for v in c + (t - c) * abs(f))


def key(spec, w, h):
    return f"{spec['make']}|{spec['text']}|{round(w, 2)}|{round(h, 2)}"


def grade(size, a, b, turn=0.0):
    w, h = size
    y, x = np.mgrid[0:h, 0:w].astype("f4")
    t = np.clip(y / max(h - 1, 1) * (1 - turn) + x / max(w - 1, 1) * turn, 0, 1)[..., None]
    return Image.fromarray((np.array(a) * (1 - t) + np.array(b) * t).astype("u1"))


class Art:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGB", (w, h))
        self.up = Image.new("L", (w, h), 60)   # relief: 60 is the board itself

    def fill(self, mask, paint, rise=None):
        """paint is a colour or a picture of the same size."""
        src = paint if isinstance(paint, Image.Image) else Image.new("RGB", self.im.size, paint)
        self.im.paste(src, (0, 0), mask)
        if rise is not None:
            self.up.paste(rise, (0, 0), mask)

    def mask(self, draw):
        m = Image.new("L", (self.w, self.h), 0)
        draw(ImageDraw.Draw(m))
        return m


def lettering(text, font, height, most, stroke=0, bend=0.0, swell=0.0):
    """One line as (letters, letters with stroke). bend lifts the middle, swell makes the ends taller, the jeepney way."""
    f = ImageFont.truetype(str(HERE / "fonts" / f"{font}.ttf"), 200)
    box = f.getbbox(text)
    pad = 60
    w, h = box[2] - box[0] + pad * 2, box[3] - box[1] + pad * 2
    k = min(height / (box[3] - box[1]), most / (box[2] - box[0]))
    sheets = []
    for s in (0, stroke / k if stroke else 0):
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).text((pad - box[0], pad - box[1]), text, font=f, fill=255, stroke_width=int(round(min(s, pad - 4))), stroke_fill=255)
        if bend or swell:
            a = np.asarray(m)
            t = np.linspace(-1, 1, w)
            size = 1 + swell * (t ** 2 - 0.35)
            lift = bend * h * (1 - t ** 2)
            up = int(abs(bend) * h + abs(swell) * h) + 4
            yy = np.arange(h + 2 * up)[:, None] - up
            src = (yy + lift - h / 2) / size + h / 2
            y0 = np.floor(src).astype(int)
            fr = src - y0
            pick = lambda y: np.where((y >= 0) & (y < h), a[np.clip(y, 0, h - 1), np.arange(w)[None]], 0)
            m = Image.fromarray((pick(y0) * (1 - fr) + pick(y0 + 1) * fr).astype("u1"))
        sheets.append(m.resize((max(1, int(m.width * k)), max(1, int(m.height * k))), Image.LANCZOS))
    return sheets


def put(art, m, cx, cy):
    full = Image.new("L", (art.w, art.h), 0)
    full.paste(m, (int(cx - m.width / 2), int(cy - m.height / 2)))
    return full


def title(art, spec, cx, cy, height, most, style):
    """Shadow, outline, two-tone fill, top light: the order in which a sign painter works."""
    k = height
    stroke = {"tarp": 0.10, "visor": 0.09, "painted": 0.055, "flank": 0.08}.get(style, 0.0) * k
    bend = {"visor": 0.0, "flank": 0.05, "tarp": 0.05}.get(style, 0.0)
    swell = {"visor": 0.22, "flank": 0.2, "painted": 0.10}.get(style, 0.0) if spec["text"].isupper() else 0.0
    plain, wide = lettering(spec["text"], spec["font"], height, most, stroke, bend, swell)
    body, edge = put(art, plain, cx, cy), put(art, wide, cx, cy)
    box = body.getbbox()
    if not box:
        return
    h = box[3] - box[1]
    ink, line, back = spec["ink"], spec["line"], spec["back"]
    dark = tone(back, -0.62)
    if style in ("painted", "visor", "flank", "tarp", "gilt", "wood"):
        d = max(2, int(h * (0.085 if style != "gilt" else 0.05)))
        cast = Image.new("L", art.im.size, 0)
        for i in range(1, d + 1):  # a block shadow, painted solid down and to the right
            cast = ImageChops.lighter(cast, ImageChops.offset(edge, i, i))
        art.fill(cast, dark, 60)
    if stroke:
        art.fill(edge, rgb(line), 110)
        if style in ("visor", "flank"):
            thin = put(art, lettering(spec["text"], spec["font"], height, most, stroke * 0.45, bend, swell)[1], cx, cy)
            art.fill(thin, tone(back, -0.72), 120)
    hi, lo = tone(ink, 0.34), tone(ink, -0.22)
    g = Image.new("RGB", art.im.size, rgb(ink))
    g.paste(grade((art.w, h), hi, lo), (0, box[1]))
    if style in ("visor", "flank", "painted") and spec["text"].isupper():  # split fill: light sky over a darker foot
        foot = grade((art.w, h - int(h * 0.54)), tone(ink, -0.30), rgb(ink))
        g.paste(foot, (0, box[1] + int(h * 0.54)))
    if style in ("gilt", "wood") and "gilt":  # gold leaf: horizon line, dark belly, bright foot
        y = np.linspace(0, 1, h)[:, None]
        gold = np.interp(y[:, 0], [0, .28, .5, .56, .78, 1], [1.12, 1.3, .98, .62, .9, 1.16])[:, None, None]
        px = np.clip(np.array(rgb(ink))[None, None] * gold, 0, 255).astype("u1")
        g.paste(Image.fromarray(np.repeat(px, art.w, 1)), (0, box[1]))
    art.fill(body, g, 190)
    lit = ImageChops.subtract(body, ImageChops.offset(body, max(1, int(h * 0.022)), max(1, int(h * 0.03))))
    art.fill(lit.point(lambda v: int(v * 0.6)), tone(ink, 0.75, (255, 255, 246)))
    if style in ("light", "station"):
        glow = edge.filter(ImageFilter.GaussianBlur(h * 0.1))
        art.im = Image.composite(art.im, ImageChops.screen(art.im, Image.new("RGB", art.im.size, tone(back, 0.2))), ImageChops.invert(ImageChops.subtract(glow, body)).point(lambda v: min(255, v + 150)))


def small(art, text, font, cx, cy, height, most, colour, rise=130):
    m = lettering(text, font, height, most)[0]
    art.fill(put(art, m, cx, cy), rgb(colour) if isinstance(colour, str) else colour, rise)


def rays(art, cx, cy, colour, n=22, alpha=60, phase=0.0):
    r = art.w + art.h

    def go(d):
        for i in range(n):
            a = 2 * math.pi * (i + phase) / n
            b = a + math.pi / n
            d.polygon([(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a)), (cx + r * math.cos(b), cy + r * math.sin(b))], fill=alpha)
    art.fill(art.mask(go), colour)


def dots(art, colour, x0, x1, step):
    """Printed halftone that fades across the board."""
    def go(d):
        for i, x in enumerate(np.arange(x0, x1, step)):
            r = step * 0.42 * (1 - (x - x0) / max(x1 - x0, 1))
            for y in np.arange((i % 2) * step / 2, art.h + step, step):
                d.ellipse((x - r, y - r, x + r, y + r), fill=130)
    art.fill(art.mask(go), colour)


def frame(art, m, t, colour, corner="round", rise=150):
    """A border line m from the edge, t thick, with notched or scrolled corners."""
    r = min(art.w, art.h) * 0.12

    def go(d):
        a, b, c, e = m, m, art.w - m, art.h - m
        if corner == "round":
            d.rounded_rectangle((a, b, c, e), r, outline=255, width=int(t))
        else:  # corners bite inward, the sign painter's ticket shape
            pts = []
            for cx, cy, s in ((a, b, 0), (c, b, 1), (c, e, 2), (a, e, 3)):
                for k in range(9):
                    q = math.pi / 2 * (1 - k / 8) + s * math.pi / 2
                    pts.append((cx + r * math.cos(q), cy + r * math.sin(q)))
            d.line(pts + pts[:2], fill=255, width=int(t), joint="curve")
    art.fill(art.mask(go), colour, rise)


def scroll(art, cx, cy, s, turn, colour):
    """Two leaves and a curl beside the title."""
    def go(d):
        p = []
        for k in range(26):
            a = k / 25 * 4.4
            r = s * (0.16 + 0.10 * a)
            p.append((cx + turn * (s * 0.55 - r * math.cos(a)), cy - r * math.sin(a) * 0.8))
        for (x, y), k in zip(p, range(26)):
            q = s * (0.035 + 0.055 * k / 25)
            d.ellipse((x - q, y - q, x + q, y + q), fill=255)
        d.polygon([(cx - turn * s * 0.05, cy), (cx - turn * s * 0.75, cy - s * 0.16), (cx - turn * s * 1.35, cy), (cx - turn * s * 0.75, cy + s * 0.16)], fill=255)
    art.fill(art.mask(go), colour, 150)


# Pictures: each is drawn in a box from -1 to 1. A tuple is (colour slot, shape). Slots: a main, b light, c dark.
def icon(name, d, S, C):
    a, b, c = C
    if name == "coin":
        a, b = (240, 190, 72), (255, 236, 170)
    P = lambda *q: [S(x, y) for x, y in q]
    E = lambda x, y, r, f, ry=None: d.ellipse((*S(x - r, y - (ry or r)), *S(x + r, y + (ry or r))), fill=f)
    R = lambda x0, y0, x1, y1, f, q=0.0: d.rounded_rectangle((*S(x0, y0), *S(x1, y1)), S.k * q, fill=f)
    L = lambda pts, f, t: d.line(P(*pts), fill=f, width=max(1, int(S.k * t)), joint="curve")
    pg = lambda f, *q: d.polygon(P(*q), fill=f)
    arc = lambda x, y, r, s, e, f, t: d.arc((*S(x - r, y - r), *S(x + r, y + r)), s, e, fill=f, width=max(1, int(S.k * t)))
    if name == "wrench":
        L([(-0.5, 0.6), (0.45, -0.45)], a, 0.26); E(0.55, -0.55, 0.36, a); pg(c, (0.5, -0.62), (0.95, -0.95), (1.0, -0.55), (0.66, -0.42)); E(-0.55, 0.62, 0.24, a); E(-0.55, 0.62, 0.1, c)
        L([(-0.62, -0.62), (0.5, 0.6)], b, 0.16); pg(b, (-0.85, -0.5), (-0.4, -0.92), (-0.18, -0.68), (-0.62, -0.26))
    elif name == "cross":
        R(-0.28, -0.85, 0.28, 0.85, b, 0.08); R(-0.85, -0.28, 0.85, 0.28, b, 0.08); R(-0.14, -0.7, 0.14, 0.7, a, 0.05); R(-0.7, -0.14, 0.7, 0.14, a, 0.05)
    elif name in ("bowl", "mortar"):
        d.pieslice((*S(-0.85, -0.75), *S(0.85, 0.85)), 0, 180, fill=a); R(-0.92, -0.02, 0.92, 0.14, b, 0.06); R(-0.36, 0.76, 0.36, 0.92, a, 0.04); L([(-0.6, 0.36), (0.6, 0.36)], b, 0.06)
        if name == "bowl":
            for x in (-0.4, 0.0, 0.4):
                L([(x, -0.16), (x + 0.1, -0.36), (x - 0.06, -0.56), (x + 0.06, -0.8)], b, 0.09)
        else:
            L([(0.1, 0.0), (0.62, -0.85)], b, 0.18)
    elif name == "phone":
        R(-0.45, -0.92, 0.45, 0.92, c, 0.16); R(-0.36, -0.7, 0.36, 0.62, b, 0.05); E(0, 0.77, 0.08, b); L([(-0.2, 0.2), (-0.02, 0.38), (0.24, -0.1)], a, 0.12); arc(0.45, -0.75, 0.4, -80, 10, b, 0.08)
    elif name == "scissors":
        L([(-0.45, 0.5), (0.5, -0.85)], b, 0.15); L([(0.45, 0.5), (-0.5, -0.85)], a, 0.15)
        for x, f in ((-0.52, b), (0.52, a)):
            E(x, 0.64, 0.3, f); E(x, 0.64, 0.15, c)
        E(0, -0.12, 0.08, c)
    elif name == "drop":
        pg(a, (0, -0.95), (0.44, -0.12), (-0.44, -0.12)); E(0, 0.3, 0.6, a); arc(0, 0.3, 0.4, 100, 190, b, 0.12)
    elif name == "shirt":
        pg(a, (-0.35, -0.75), (0.35, -0.75), (0.95, -0.35), (0.7, 0.05), (0.48, -0.1), (0.48, 0.85), (-0.48, 0.85), (-0.48, -0.1), (-0.7, 0.05), (-0.95, -0.35)); d.pieslice((*S(-0.28, -1.0), *S(0.28, -0.48)), 0, 180, fill=c); L([(-0.48, 0.3), (0.48, 0.3)], b, 0.14)
    elif name in ("basket", "sack"):
        if name == "basket":
            arc(0, -0.05, 0.62, 180, 360, b, 0.12); pg(a, (-0.9, -0.05), (0.9, -0.05), (0.62, 0.85), (-0.62, 0.85))
            for x in (-0.45, -0.15, 0.15, 0.45):
                L([(x * 1.25, 0.05), (x, 0.8)], b, 0.06)
            L([(-0.78, 0.4), (0.78, 0.4)], b, 0.06)
        else:
            E(0, 0.25, 0.72, a); pg(a, (-0.3, -0.35), (-0.5, -0.9), (0.5, -0.9), (0.3, -0.35)); L([(-0.36, -0.42), (0.36, -0.42)], b, 0.14); pg(b, (0, -0.02), (0.3, 0.32), (0, 0.66), (-0.3, 0.32))
    elif name in ("coin", "balls"):
        if name == "coin":
            E(0, 0, 0.88, a); E(0, 0, 0.68, c); E(0, 0, 0.6, a); L([(-0.18, 0.45), (-0.18, -0.42)], b, 0.14); arc(-0.05, -0.2, 0.3, -100, 100, b, 0.13); L([(-0.42, -0.28), (0.36, -0.28)], b, 0.07); L([(-0.42, -0.1), (0.36, -0.1)], b, 0.07)
        else:
            for x, y, f in ((-0.45, 0.3, a), (0.45, 0.35, (214, 66, 52)), (0, -0.42, (70, 160, 92))):
                E(x, y, 0.46, f); E(x, y, 0.25, (255, 252, 240)); E(x - 0.18, y - 0.26, 0.08, (255, 255, 255))
    elif name == "gem":
        pg(a, (-0.9, -0.2), (-0.5, -0.7), (0.5, -0.7), (0.9, -0.2), (0, 0.9)); pg(b, (-0.35, -0.2), (0, -0.7), (0.35, -0.2), (0, 0.9)); L([(-0.9, -0.2), (0.9, -0.2)], c, 0.05)
    elif name == "screen":
        R(-0.92, -0.75, 0.92, 0.42, a, 0.1); R(-0.78, -0.62, 0.78, 0.28, c, 0.04); L([(-0.5, -0.4), (-0.2, -0.17), (-0.5, 0.06)], b, 0.1); L([(-0.05, 0.08), (0.4, 0.08)], b, 0.1); R(-0.15, 0.42, 0.15, 0.7, a); R(-0.5, 0.68, 0.5, 0.82, a, 0.05)
    elif name == "egg":
        E(0, 0.05, 0.9, (255, 250, 236), 0.7); E(-0.45, 0.35, 0.42, (255, 250, 236)); E(0.05, 0.0, 0.4, (246, 168, 40)); E(-0.08, -0.12, 0.11, (255, 226, 140))
    elif name == "banana":
        for t in range(3):
            arc(-0.25 + 0.2 * t, -0.55 + 0.06 * t, 1.0, 20, 110, (250, 206, 62) if t % 2 == 0 else (224, 158, 40), 0.26)
        L([(0.62, -0.32), (0.75, -0.62)], (110, 72, 34), 0.16)
    elif name == "ice":
        pg((255, 255, 255), (-0.55, -0.05), (0.55, -0.05), (0.36, 0.95), (-0.36, 0.95)); pg((224, 86, 128), (-0.5, 0.2), (0.5, 0.2), (0.44, 0.45), (-0.44, 0.45)); pg((120, 82, 160), (-0.44, 0.45), (0.44, 0.45), (0.36, 0.95), (-0.36, 0.95)); E(0, -0.18, 0.62, (236, 250, 252), 0.42); E(-0.18, -0.5, 0.28, (140, 98, 180)); E(0.24, -0.45, 0.17, (248, 200, 70)); L([(0.35, -0.5), (0.7, -1.0)], (214, 66, 52), 0.08)
    elif name == "tire":
        E(0, 0, 0.94, (44, 42, 50))
        for k in range(18):
            q = k * math.pi / 9
            L([(0.78 * math.cos(q), 0.78 * math.sin(q)), (0.94 * math.cos(q + 0.1), 0.94 * math.sin(q + 0.1))], (96, 94, 104), 0.06)
        E(0, 0, 0.5, b); E(0, 0, 0.36, a); E(0, 0, 0.12, (44, 42, 50))
    elif name == "paper":
        pg(a, (-0.75, -0.55), (0.3, -0.85), (0.72, 0.6), (-0.35, 0.92)); pg(b, (-0.5, -0.85), (0.6, -0.8), (0.55, 0.75), (-0.55, 0.7))
        for y in (-0.5, -0.2, 0.05, 0.3):
            L([(-0.35, y), (0.4, y + 0.02)], c, 0.08 if y > -0.4 else 0.18)
    elif name == "clock":
        E(0, 0.08, 0.86, a); E(0, 0.08, 0.68, (255, 250, 232)); R(-0.14, -0.98, 0.14, -0.72, a, 0.05); L([(0, 0.08), (0, -0.38)], (40, 36, 44), 0.1); L([(0, 0.08), (0.34, 0.24)], (40, 36, 44), 0.1)
        for k in range(12):
            q = k * math.pi / 6
            E(0.56 * math.cos(q), 0.08 + 0.56 * math.sin(q), 0.045, (40, 36, 44))
    elif name == "bread":
        for x, y in ((-0.42, 0.3), (0.42, 0.3), (0, -0.25)):
            E(x, y, 0.5, (150, 82, 36), 0.42); E(x, y - 0.05, 0.46, (222, 150, 74), 0.36); E(x - 0.12, y - 0.18, 0.2, (250, 208, 140), 0.1)
    elif name == "fish":
        E(-0.12, 0, 0.68, a, 0.4); pg(a, (0.42, 0), (0.95, -0.45), (0.85, 0), (0.95, 0.45)); pg(b, (-0.3, -0.36), (0.2, -0.72), (0.3, -0.3)); E(-0.5, -0.08, 0.1, (255, 255, 255)); E(-0.5, -0.08, 0.05, (20, 20, 30)); arc(-0.42, 0, 0.32, -60, 60, b, 0.07); arc(-0.08, 0, 0.32, -60, 60, b, 0.06)
    elif name == "wifi":
        for r in (0.95, 0.65, 0.35):
            arc(0, 0.55, r, 222, 318, a if r != 0.65 else b, 0.17)
        E(0, 0.55, 0.13, a)
    elif name in ("flower", "star"):
        if name == "flower":
            for k in range(6):
                q = k * math.pi / 3
                E(0.5 * math.cos(q), 0.5 * math.sin(q), 0.38, b if k % 2 else a)
            E(0, 0, 0.27, (246, 190, 52))
        else:
            for r, f in ((0.96, c), (0.8, a), (0.42, b)):
                pg(f, *[((r if k % 2 == 0 else r * 0.45) * math.sin(k * math.pi / 5), -(r if k % 2 == 0 else r * 0.45) * math.cos(k * math.pi / 5)) for k in range(10)])
    elif name == "leaf":
        for x, t in ((-0.35, -1), (0.35, 1)):
            pg(a if t < 0 else b, (0, 0.8), (x * 2.4, 0.2), (x * 2.0, -0.6), (x * 0.4, -0.3)); L([(0, 0.8), (x * 1.8, -0.35)], c, 0.05)
        pg(a, (0, 0.8), (-0.32, -0.2), (0, -0.98), (0.32, -0.2)); L([(0, 0.9), (0, -0.7)], c, 0.06)
    elif name == "cup":
        R(-0.65, -0.1, 0.45, 0.75, a, 0.2); arc(0.5, 0.25, 0.3, -90, 90, a, 0.14); E(-0.1, -0.08, 0.55, b, 0.13); R(-0.85, 0.78, 0.7, 0.9, b, 0.05)
        for x in (-0.35, 0.1):
            L([(x, -0.3), (x + 0.12, -0.52), (x - 0.04, -0.72), (x + 0.08, -0.95)], b, 0.09)
    elif name in ("train", "jeep"):
        if name == "train":
            R(-0.62, -0.88, 0.62, 0.55, b, 0.22); R(-0.46, -0.6, 0.46, -0.02, c, 0.06); R(-0.25, -0.79, 0.25, -0.69, c, 0.03); E(-0.36, 0.28, 0.11, c); E(0.36, 0.28, 0.11, c); L([(-0.35, 0.6), (-0.62, 0.95)], b, 0.12); L([(0.35, 0.6), (0.62, 0.95)], b, 0.12)
        else:
            R(-0.95, -0.55, 0.45, 0.4, a, 0.1); pg(a, (0.4, -0.05), (0.95, 0.05), (0.95, 0.4), (0.4, 0.4)); R(-0.85, -0.42, 0.32, -0.05, c, 0.04); L([(-0.95, 0.15), (0.95, 0.18)], b, 0.08)
            for x in (-0.6, 0.62):
                E(x, 0.46, 0.25, c); E(x, 0.46, 0.11, b)
    elif name == "arrow":
        pg(b, (-0.85, -0.2), (0.1, -0.2), (0.1, -0.65), (0.9, 0), (0.1, 0.65), (0.1, 0.2), (-0.85, 0.2))
    elif name == "bolt":
        pg(b, (0.25, -0.95), (-0.6, 0.12), (-0.08, 0.12), (-0.28, 0.95), (0.6, -0.2), (0.08, -0.2))
    elif name == "umbrella":
        d.pieslice((*S(-0.95, -0.85), *S(0.95, 0.95)), 180, 360, fill=a); d.pieslice((*S(-0.4, -0.85), *S(0.4, 0.95)), 180, 360, fill=b); L([(0, 0), (0, 0.65)], c, 0.09); arc(0.17, 0.66, 0.2, 0, 180, c, 0.09)
    elif name == "book":
        pg(a, (-0.95, -0.55), (0, -0.35), (0, 0.75), (-0.95, 0.55)); pg(b, (0.95, -0.55), (0, -0.35), (0, 0.75), (0.95, 0.55))
        for y in (-0.15, 0.1, 0.35):
            L([(-0.75, y - 0.12), (-0.18, y)], c, 0.05); L([(0.75, y - 0.12), (0.18, y)], c, 0.05)
    elif name == "horse":  # the chrome horse of a jeepney hood, running
        pg(b, (-0.95, -0.1), (-0.55, -0.32), (0.1, -0.28), (0.42, -0.72), (0.6, -0.92), (0.66, -0.74), (0.96, -0.5), (0.88, -0.34), (0.62, -0.42), (0.46, -0.02), (0.42, 0.12), (0.9, 0.3), (0.98, 0.62), (0.84, 0.6), (0.74, 0.4), (0.3, 0.3), (-0.25, 0.22), (-0.6, 0.42), (-0.92, 0.86), (-1.0, 0.72), (-0.76, 0.3), (-0.72, 0.0))
        pg(a, (0.38, -0.7), (0.05, -0.62), (0.18, -0.48), (-0.12, -0.4), (0.12, -0.28))


def picture(art, name, cx, cy, r, ink, light, dark):
    class S:
        k = r

        def __call__(self, x, y):
            return cx + x * r, cy + y * r
    pic = Image.new("RGB", art.im.size, (1, 2, 3))
    icon(name, ImageDraw.Draw(pic), S(), (ink, light, dark))
    m = Image.fromarray((np.abs(np.asarray(pic).astype(int) - (1, 2, 3)).sum(2) > 0).astype("u1") * 255)
    cast = ImageChops.offset(m, max(1, int(r * 0.08)), max(1, int(r * 0.08)))
    art.fill(cast.point(lambda v: v // 2), dark)
    art.fill(m, pic, 160)


# By hand ----------------------------------------------------------------------
def field(size, cell, seed):
    """Smooth random numbers from -1 to 1."""
    n = np.random.default_rng(seed)
    w, h = size
    g = n.random((max(3, int(h / cell[1]) + 2), max(3, int(w / cell[0]) + 2))).astype("f4")
    return np.asarray(Image.fromarray(g, "F").resize((w, h), Image.BICUBIC)) * 2 - 1


def wobble(m, amount, seed):
    """No hand draws a perfect line: bend a mask a little, slowly along its length."""
    a = np.asarray(m, "f4")
    h, w = a.shape
    dx, dy = field((w, h), (h * 0.28, h * 0.28), seed) * amount, field((w, h), (h * 0.34, h * 0.3), seed + 1) * amount
    x = np.clip(np.arange(w)[None] + dx, 0, w - 1.01)
    y = np.clip(np.arange(h)[:, None] + dy, 0, h - 1.01)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = x - x0, y - y0
    out = (a[y0, x0] * (1 - fx) + a[y0, x0 + 1] * fx) * (1 - fy) + (a[y0 + 1, x0] * (1 - fx) + a[y0 + 1, x0 + 1] * fx) * fy
    return Image.fromarray(np.clip(out, 0, 255).astype("u1"))


def letters_by_hand(text, font, height, most, seed, space=0.03):
    """Every letter is set by eye: a slightly different size, height and lean."""
    f = ImageFont.truetype(str(HERE / "fonts" / f"{font}.ttf"), 200)
    n = random.Random(seed)
    cap = f.getbbox("H")
    base = cap[3] - cap[1]
    glyphs, x = [], 0.0
    for ch in text:
        if ch == " ":
            x += base * 0.42
            continue
        b = f.getbbox(ch)
        g = Image.new("L", (b[2] - b[0] + 60, 420), 0)
        ImageDraw.Draw(g).text((30 - b[0], 90), ch, font=f, fill=255)
        q = n.uniform(0.965, 1.035)
        g = g.rotate(n.uniform(-1.4, 1.4), Image.BICUBIC).resize((int(g.width * q), int(420 * q)), Image.LANCZOS)
        glyphs.append((g, x - 30, n.uniform(-0.02, 0.02) * base - 420 * (q - 1) / 2))
        x += (b[2] - b[0]) * q + base * (space + 0.09 + n.uniform(-0.015, 0.015))
    sheet = Image.new("L", (int(x) + 80, 480), 0)
    for g, gx, gy in glyphs:
        at = Image.new("L", sheet.size, 0)
        at.paste(g, (int(gx) + 40, int(gy) + 20))
        sheet = ImageChops.lighter(sheet, at)
    box = sheet.getbbox()
    sheet = sheet.crop((box[0] - 6, box[1] - 6, box[2] + 6, box[3] + 6))
    k = min(height / (box[3] - box[1]), most / (box[2] - box[0]))
    return sheet.resize((max(1, int(sheet.width * k)), max(1, int(sheet.height * k))), Image.LANCZOS)


def brushed(art, mask, colour, seed, thin=0.16, rise=None):
    """Enamel from a flat brush: full in the middle of the stroke, thin where the brush ran dry. No gradient."""
    w, h = art.w, art.h
    dry = np.clip(field((w, h), (h * 0.7, h * 0.018), seed) * 0.6 + field((w, h), (h * 0.5, h * 0.4), seed + 3) * 0.6, 0, 1) * thin
    m = np.asarray(mask, "f4") / 255 * (1 - dry)
    c = np.array(colour, "f4")[None, None] * (1 + field((w, h), (h * 0.9, h * 0.03), seed + 5)[..., None] * 0.045)
    base = np.asarray(art.im, "f4")
    art.im = Image.fromarray(np.clip(base * (1 - m[..., None]) + c * m[..., None], 0, 255).astype("u1"))
    if rise is not None:
        art.up.paste(rise, (0, 0), mask)


def planks(art, back, seed, rows=3, grain=0.17):
    """Sawn boards joined side by side, brushed with thin paint so the grain shows."""
    w, h = art.w, art.h
    g = field((w, h), (h * 1.6, h * 0.022), seed) * 0.6 + field((w, h), (h * 2.4, h * 0.07), seed + 1) * 0.5
    n = np.random.default_rng(seed)
    a = np.array(rgb(back), "f4")[None, None] * (1 + g[..., None] * grain * np.array([1.0, 0.95, 0.85]))
    cut = [int(h * (i / rows + (n.uniform(-0.03, 0.03) if 0 < i < rows else 0))) for i in range(rows + 1)]
    for y0, y1 in zip(cut, cut[1:]):
        a[y0:y1] *= n.uniform(0.93, 1.06)
    art.im = Image.fromarray(np.clip(a, 0, 255).astype("u1"))
    for y in cut[1:-1]:
        art.fill(wobble(art.mask(lambda d: d.rectangle((0, y - h * 0.006, w, y + h * 0.006), fill=255)), h * 0.006, seed), tone(back, -0.55), 10)


def old_sign(spec, w, h):
    """1896: a carver, a lime-wash painter or an enamel works. One idea, few colours, no picture, no shine that a kiln did not give."""
    art = Art(w, h)
    kind, seed = spec["make"], sum(map(ord, spec["text"])) * 3
    back, ink = spec["back"], spec["ink"]
    room = w * 0.78
    tall = h * (0.44 if not spec["sub"] else 0.36)
    cy = h * (0.5 if not spec["sub"] else 0.42)
    if spec["lines"]:
        body = Image.new("L", (w, h), 0)
        f = 0.72 / len(spec["lines"])
        for i, t in enumerate(spec["lines"]):
            body = ImageChops.lighter(body, put(art, letters_by_hand(t, spec["font"], h * f * 0.66, room, seed + i, 0.06), w / 2, h * (0.14 + f * (i + 0.5))))
    else:
        body = put(art, letters_by_hand(spec["text"], spec["font"], tall, room, seed, 0.06), w / 2, cy)
    body = wobble(body, h * 0.006, seed)
    if kind == "carved":
        planks(art, back, seed, 3 if h > w * 0.4 else 2)
        line = wobble(art.mask(lambda d: d.rounded_rectangle((h * 0.09, h * 0.09, w - h * 0.09, h - h * 0.09), h * 0.05, outline=255, width=max(2, int(h * 0.02)))), h * 0.008, seed + 2)
        art.fill(ImageChops.offset(line, 0, 2), tone(back, -0.5), 24)
        brushed(art, line, tone(ink, -0.18), seed, 0.5, 30)
        wall = ImageChops.lighter(body, ImageChops.offset(body, -max(1, int(h * 0.012)), -max(1, int(h * 0.016))))
        art.fill(wall, tone(back, -0.62), 8)     # the cut side stays in shade
        brushed(art, body, rgb(ink), seed + 4, 0.34, 26)
        lit = ImageChops.subtract(body, ImageChops.offset(body, -max(1, int(h * 0.01)), -max(1, int(h * 0.012))))
        brushed(art, lit.point(lambda v: v // 2), tone(ink, 0.4), seed + 6, 0.5)
    elif kind == "mural":
        a = np.array(rgb(back), "f4")[None, None] * (1 + field((w, h), (h * 0.5, h * 0.4), seed)[..., None] * 0.045 + field((w, h), (h * 0.5, h * 0.03), seed + 1)[..., None] * 0.02)
        art.im = Image.fromarray(np.clip(a, 0, 255).astype("u1"))
        wash = Image.fromarray(np.clip(np.asarray(body, "f4") * (0.74 + 0.20 * field((w, h), (h * 0.6, h * 0.5), seed + 2)), 0, 255).astype("u1"))
        brushed(art, wash, rgb(ink), seed + 3, 0.42)
        line = wobble(art.mask(lambda d: (d.line((w * 0.06, h * 0.13, w * 0.94, h * 0.13), fill=190, width=max(2, int(h * 0.022))), d.line((w * 0.06, h * 0.87, w * 0.94, h * 0.87), fill=190, width=max(2, int(h * 0.022))))), h * 0.012, seed)
        brushed(art, line, rgb(ink), seed + 5, 0.55)
    else:  # enamel on iron: even colour, a plain line, four screws
        art.im = Image.new("RGB", (w, h), rgb(back))
        art.fill(art.mask(lambda d: d.rounded_rectangle((h * 0.07, h * 0.07, w - h * 0.07, h - h * 0.07), h * 0.09, outline=255, width=max(2, int(h * 0.025)))), rgb(ink), 66)
        art.fill(body, rgb(ink), 70)
        for x, y in ((0.14, 0.17), (0.14, 0.83)):
            for q in (h * x, w - h * x):
                art.fill(art.mask(lambda d: d.ellipse((q - h * 0.03, h * y - h * 0.03, q + h * 0.03, h * y + h * 0.03), fill=255)), (92, 84, 78), 130)
    if spec["sub"]:
        m = wobble(put(art, letters_by_hand(spec["sub"], spec["font"], h * 0.11, room * 0.8, seed + 9, 0.05), w / 2, h * 0.72), h * 0.004, seed)
        brushed(art, m, rgb(ink), seed + 8, 0.4)
    return finish(art, spec)


def street_1896(spec, w, h):
    """Signs of the old Escolta, from photographs: long names along a balcony, a tall narrow board, a painted cloth."""
    art = Art(w, h)
    seed = sum(map(ord, spec["text"])) * 3
    back, ink = spec["back"], spec["ink"]
    if spec["make"] == "cloth":
        t = field((w, h), (3, 3), seed) * 0.03 + field((w, h), (h * 0.35, h * 1.5), seed + 1) * 0.035
        art.im = Image.fromarray(np.clip(np.array(rgb(back), "f4")[None, None] * (1 + t[..., None]), 0, 255).astype("u1"))
    else:
        planks(art, back, seed, 1 if spec["make"] == "fascia" else 2, 0.13)
    edge = max(2, int(min(w, h) * 0.035))
    if spec["make"] != "cloth":
        m = int(min(w, h) * 0.10)
        brushed(art, wobble(art.mask(lambda d: d.rectangle((m, m, w - m, h - m), outline=255, width=edge)), 1.5, seed), rgb(ink), seed + 1, 0.4, 66)
    if spec["make"] == "stack":  # one letter under the other
        n = len(spec["text"])
        for i, ch in enumerate(spec["text"]):
            g = letters_by_hand(ch, spec["font"], h * 0.80 / n * 0.70, w * 0.56, seed + i)
            brushed(art, wobble(put(art, g, w / 2, h * (0.10 + 0.80 * (i + 0.5) / n)), 1.2, seed + i), rgb(ink), seed + i, 0.22, 74)
    else:
        rows = spec["lines"] or [spec["text"]]
        for i, t in enumerate(rows):
            f = 0.72 / len(rows) if len(rows) > 1 else 0.50
            g = letters_by_hand(t, spec["font"], h * f * (0.72 if len(rows) > 1 else 1), w * (0.86 if not i else 0.6), seed + i, 0.05)
            y = h * (0.5 if len(rows) == 1 else 0.14 + 0.72 * (i + 0.5) / len(rows))
            brushed(art, wobble(put(art, g, w / 2, y), 1.4, seed + i), rgb(ink if not i else spec["line"]), seed + i, 0.24, 74)
    return finish(art, spec)


def brush_sign(spec, w, h):
    """2026 by hand: house enamel on plywood or tin. Flat colours, a one-stroke shadow, a line that is almost straight."""
    art = Art(w, h)
    seed = sum(map(ord, spec["text"])) * 5
    back, ink, line = spec["back"], spec["ink"], spec["line"]
    art.im = Image.new("RGB", (w, h), rgb(back))
    brushed(art, Image.new("L", (w, h), 255), tone(back, 0.05), seed, 0.5)
    n = random.Random(seed)
    lay = spec["lay"] or "solo"
    how = seed % 4 if lay in ("solo", "under") else 3
    second = rgb(line) if abs(sum(rgb(line)) - sum(rgb(back))) > 120 else tone(back, -0.35)
    if how == 0:
        brushed(art, wobble(art.mask(lambda d: d.rectangle((0, h * 0.86, w, h), fill=255)), h * 0.012, seed), second, seed + 1, 0.12)
    elif how == 1:
        brushed(art, wobble(art.mask(lambda d: d.rounded_rectangle((h * 0.07, h * 0.07, w - h * 0.07, h * 0.93), h * 0.09, outline=255, width=int(h * 0.03))), h * 0.012, seed), rgb(ink), seed + 2, 0.3)
    elif how == 2:
        def tri(d):
            for x, s in ((0, 1), (w, -1)):
                d.polygon([(x, 0), (x + s * h * 0.45, 0), (x, h * 0.45)], fill=255)
                d.polygon([(x, h), (x + s * h * 0.3, h), (x, h * 0.7)], fill=255)
        brushed(art, wobble(art.mask(tri), h * 0.012, seed), second, seed + 3, 0.12)
    left, right = h * 0.24, w - h * 0.24

    def word(text, x, y, tall, room, colour, shadow=True, k=0):
        m = letters_by_hand(text, spec["font"], tall, room, seed + k) if text.isupper() else lettering(text, spec["font"], tall * 1.12, room)[0]
        body = wobble(put(art, m, x, y), h * 0.009, seed + k)
        if shadow:  # one loose stroke, with a gap of ground beside the letter
            t = max(2, int(tall * 0.06))
            gap = body.filter(ImageFilter.MaxFilter(2 * max(1, t // 3) + 1))
            brushed(art, ImageChops.subtract(ImageChops.offset(body, -t - t // 2, t + t // 3), gap), second, seed + 5, 0.3)
        brushed(art, body, colour, seed + 6 + k, 0.12, 74)
    if lay == "list":  # equal lines in columns: what the shop does is its name
        rows = spec["lines"]
        cols = 1 if w < h * 1.6 else 2 if len(rows) == 4 else 3
        deep = math.ceil(len(rows) / cols)
        for i, t in enumerate(rows):
            c, r = i % cols, i // cols
            word(t, w * (0.06 + 0.88 * (c + 0.5) / cols), h * (0.10 + 0.80 * (r + 0.5) / deep), h * 0.62 / deep, w * 0.88 / cols * 0.84, rgb(ink) if (c + r) % 2 == 0 or abs(sum(second) - sum(rgb(back))) < 260 else second, False, i)
        return finish(art, spec)
    if lay == "sides":  # the sponsor paints both ends, the owner's name goes in the middle
        e = min(h * 1.25, w * 0.24)
        for x0, x1 in ((0, e), (w - e, w)):
            brushed(art, wobble(art.mask(lambda d: d.rectangle((x0, 0, x1, h), fill=255)), h * 0.008, seed), rgb(line), seed + 2, 0.1)
            cx = (x0 + x1) / 2
            brushed(art, art.mask(lambda d: d.ellipse((cx - h * 0.3, h * 0.2, cx + h * 0.3, h * 0.8), fill=255)), (246, 201, 69), seed + 3, 0.08)
            icon_mask = wobble(art.mask(lambda d: d.polygon([(cx - h * 0.13, h * 0.32), (cx + h * 0.13, h * 0.32), (cx + h * 0.09, h * 0.70), (cx - h * 0.09, h * 0.70)], fill=255)), h * 0.004, seed)
            brushed(art, icon_mask, rgb(line), seed + 4, 0.1)
        word(spec["text"], w / 2, h * 0.5, h * 0.46, (w - e * 2) * 0.9, rgb(ink), False)
        return finish(art, spec)
    if spec["icon"] and w > h * 2.6:
        q = h * 0.28
        tmp = Art(w, h)
        tmp.im = art.im.copy()
        picture(tmp, spec["icon"], left + q * 1.1, h * 0.5, q, rgb(ink), tone(ink, 0.6, (255, 252, 240)), tone(back, -0.6))
        diff = Image.fromarray((np.abs(np.asarray(tmp.im, int) - np.asarray(art.im, int)).sum(2) > 12).astype("u1") * 255)
        art.fill(wobble(diff, h * 0.01, seed), tmp.im)
        left += q * 2.5
    if lay == "arrow":
        x = right - h * 0.75
        brushed(art, wobble(art.mask(lambda d: d.polygon([(x, h * 0.42), (x + h * 0.4, h * 0.42), (x + h * 0.4, h * 0.26), (x + h * 0.78, h * 0.5), (x + h * 0.4, h * 0.74), (x + h * 0.4, h * 0.58), (x, h * 0.58)], fill=255)), h * 0.014, seed), rgb(ink), seed + 4, 0.2)
        right = x - h * 0.15
    mid, room = (left + right) / 2, right - left
    if lay == "under":
        word(spec["text"], mid, h * 0.42, h * 0.40, room * 0.94, rgb(ink))
        word(spec["sub"], mid, h * 0.765, h * 0.12, room * 0.7, rgb(ink), False, 3)
    else:
        word(spec["text"], mid, h * (0.5 if how != 0 else 0.44), h * 0.52, room * 0.94, rgb(ink), seed % 3 != 1)
    return finish(art, spec)


def card_sign(spec, w, h):
    """Marker on cardboard or bond paper."""
    art = Art(w, h)
    seed = sum(map(ord, spec["text"])) * 7
    a = np.array(rgb(spec["back"]), "f4")[None, None] * (1 + field((w, h), (h * 0.012, h * 3), seed)[..., None] * (0.03 if spec["back"] == "C9A878" else 0.008) + field((w, h), (h * 0.5, h * 0.5), seed + 1)[..., None] * 0.03)
    art.im = Image.fromarray(np.clip(a, 0, 255).astype("u1"))
    rows = spec["lines"]
    for i, t in enumerate(rows):
        f = 0.80 / len(rows)
        m = letters_by_hand(t, spec["font"], h * f * 0.72, w * 0.86, seed + i, 0.02).rotate(random.Random(seed + i).uniform(-2.2, 2.2), Image.BICUBIC, expand=True)
        brushed(art, put(art, m, w / 2, h * (0.10 + f * (i + 0.5))), rgb(spec["ink"]), seed + i, 0.25)
    for x in (0.5,) if h < w else (0.2, 0.8):
        tape = art.mask(lambda d: d.rectangle((w * x - h * 0.09, 0, w * x + h * 0.09, h * 0.07), fill=150))
        art.fill(tape, (236, 226, 196))
    return art


# Makes -----------------------------------------------------------------------
def paint(spec, w, h):
    import sign_layouts
    if spec["text"] in sign_layouts.DESIGN:
        return sign_layouts.compose(spec, w, h)
    if spec["make"] in ("fascia", "stack", "cloth"):
        return street_1896(spec, w, h)
    if spec["make"] in ("carved", "mural", "enamel"):
        return old_sign(spec, w, h)
    if spec["make"] == "card":
        return card_sign(spec, w, h)
    if spec["make"] == "painted":
        return brush_sign(spec, w, h)
    art = Art(w, h)
    kind = spec["make"]
    back, ink, line = spec["back"], spec["ink"], spec["line"]
    r = random.Random(spec["text"])
    pic = bool(spec["icon"])
    m = h * 0.07
    art.im = grade((w, h), tone(back, 0.13), tone(back, -0.17))
    if kind == "tarp":
        rays(art, w * (0.16 if pic else 0.5), h * 0.62, tone(back, 0.36), 26, 95)
        dots(art, tone(back, -0.25), w * 0.55, w, h * 0.09)

        def swoosh(d):
            d.polygon([(0, h * 0.86)] + [(w * k / 30, h * (0.80 + 0.07 * math.sin(k / 30 * 5.5))) for k in range(31)] + [(w, h), (0, h)], fill=255)
        art.fill(art.mask(swoosh), tone(line if sum(rgb(line)) < 420 else back, -0.3), 60)
    elif kind in ("painted", "flank", "visor"):
        if kind == "flank":
            art.im = grade((w, h), tone(back, 0.2), tone(back, -0.35))
            for k, c in enumerate(("F6C23C", "F0862B", "FFF1D0")):  # airbrushed speed flames
                def flame(d, k=k):
                    for q in range(5):  # long licks that thin out towards the back
                        y, long = h * (0.12 + 0.19 * q), w * (0.42 + 0.13 * ((q * 2) % 3)) * (1 - 0.26 * k)
                        t = h * (0.115 - 0.032 * k)
                        up = [(long * u, y + h * 0.05 * math.sin(u * 7 + q) - t * (1 - u) ** 0.7) for u in np.linspace(0, 1, 24)]
                        dn = [(long * u, y + h * 0.05 * math.sin(u * 7 + q) + t * (1 - u) ** 0.7) for u in np.linspace(1, 0, 24)]
                        d.polygon(up + dn, fill=235)
                art.fill(art.mask(flame), rgb(c), 70)
        else:
            rays(art, w / 2, h * 1.5, tone(back, 0.2), 40, 55)
        frame(art, m, max(2, h * 0.018), tone(ink, 0.1) if kind != "visor" else rgb("F6C945"), "ticket")
        frame(art, m * 1.75, max(1, h * 0.008), tone(back, 0.45), "ticket")
    elif kind == "light":
        glow = Image.new("RGB", (w, h), tone(back, 0.45, (255, 250, 225)))
        x = np.linspace(-1, 1, w)[None]; y = np.linspace(-1, 1, h)[:, None]
        g = np.clip(1 - (x ** 2 * 0.8 + y ** 2 * 0.75), 0, 1) * 120
        art.im = Image.composite(glow, art.im, Image.fromarray(g.astype("u1")))
        art.fill(art.mask(lambda d: d.rectangle((0, h * 0.8, w, h), fill=255)), tone(line if sum(rgb(line)) < 420 else back, -0.15), 70)
        art.fill(art.mask(lambda d: d.rectangle((0, h * 0.785, w, h * 0.81), fill=255)), tone(ink, 0.2), 80)
    elif kind == "station":
        art.im = grade((w, h), tone(back, 0.07), tone(back, -0.08))
        art.fill(art.mask(lambda d: d.rectangle((0, h * 0.87, w, h), fill=255)), rgb(line), 60)
    elif kind in ("gilt", "wood"):
        if kind == "wood":  # planks and grain below the paint
            g = np.random.default_rng(len(spec["text"])).standard_normal((h, 40)).cumsum(1)
            g = np.asarray(Image.fromarray(((g - g.min()) / (np.ptp(g) + 1e-6) * 255).astype("u1")).resize((w, h), Image.BICUBIC), float)[..., None]
            art.im = Image.fromarray(np.clip(np.asarray(art.im) * (0.9 + g / 255 * 0.2), 0, 255).astype("u1"))
        frame(art, m, max(3, h * 0.028), rgb(ink), "ticket", 190)
        frame(art, m * 1.9, max(1, h * 0.01), tone(ink, -0.25), "ticket", 140)
    # Where things go: a picture on the left, the title, a second line below, sometimes a name above.
    pad = h * 0.16
    left, right = pad, w - pad
    if pic and w > h * 2.3:
        q = h * (0.30 if kind != "station" else 0.32)
        cy = h * (0.5 if kind in ("painted", "station", "gilt", "wood", "visor") else 0.42)
        cx = left + q
        if kind in ("painted", "visor", "light"):  # a round field behind the picture
            art.fill(art.mask(lambda d: d.ellipse((cx - q * 1.18, cy - q * 1.18, cx + q * 1.18, cy + q * 1.18), fill=255)), rgb(line) if kind != "light" else tone(back, -0.35), 120)
            art.fill(art.mask(lambda d: d.ellipse((cx - q * 1.08, cy - q * 1.08, cx + q * 1.08, cy + q * 1.08), fill=255)), tone(back, -0.28) if kind != "painted" else tone(back, 0.3 if sum(rgb(back)) > 400 else -0.35), 100)
            picture(art, spec["icon"], cx, cy, q * 0.74, rgb(ink), tone(ink, 0.55, (255, 252, 240)), tone(back, -0.6))
        else:
            picture(art, spec["icon"], cx, cy, q, rgb(ink), tone(ink, 0.6, (255, 252, 240)), tone(back, -0.6))
        left = cx + q * (1.4 if kind != "gilt" else 1.3)
        if w > h * 4.6 and kind in ("tarp", "light", "painted", "gilt"):  # wide boards carry it on both ends
            picture(art, spec["icon"], w - pad - q, cy, q * 0.8, rgb(ink), tone(ink, 0.6, (255, 252, 240)), tone(back, -0.6))
            right = w - pad - q * 2.2
    mid, most = (left + right) / 2, right - left
    top = bool(spec["top"]) and h > 60
    sub = bool(spec["sub"])
    if spec["make"] == "strip":
        art.im = grade((w, h), tone(back, 0.1), tone(back, -0.06))
        art.fill(art.mask(lambda d: d.rectangle((0, 0, w - 1, h - 1), outline=255, width=max(2, int(h * 0.06)))), rgb(line))
        small(art, spec["text"], spec["font"], w / 2, h / 2, h * 0.56, w * 0.93, ink)
        return finish(art, spec)
    if kind in ("tarp", "light"):
        tall, cy, sy = 0.50, 0.42, 0.895
    elif kind == "station":
        tall, cy, sy = 0.44, 0.45, 0
    elif kind == "visor":
        tall, cy, sy = 0.56, 0.5, 0
    else:
        tall, cy, sy = (0.42, 0.42, 0.80) if sub else (0.54, 0.5, 0)
        if top:
            tall, cy = 0.34, 0.49
            small(art, spec["top"], "LondrinaSolid", mid, h * 0.235, h * 0.09, most * 0.8, tone(ink, 0.3))
    if sub:
        hue = tone(ink, 0.35) if kind in ("tarp", "light") else (tone(ink, 0.2) if sum(rgb(back)) < 430 else tone(line if sum(rgb(line)) < 420 else ink, -0.1))
        if kind in ("tarp", "light"):  # read the band itself, then choose dark or light paint
            spot = np.asarray(art.im)[int(h * 0.92), w // 2]
            hue = tone(ink if sum(rgb(ink)) < 400 else line if sum(rgb(line)) < 400 else back, -0.45) if spot.sum() > 430 else tone(ink, 0.45) if sum(rgb(ink)) > 480 else (255, 248, 226)
        small(art, spec["sub"], "LondrinaSolid" if kind != "wood" else "Rye", w / 2 if kind in ("tarp", "light") else mid, h * sy, h * 0.115, (w - pad * 2 if kind in ("tarp", "light") else most) * 0.92, hue)
    if kind == "wood":  # trade boards are nearly square: picture above, name below
        if w < h * 2.3:
            picture(art, spec["icon"], w / 2, h * 0.285, h * 0.15, rgb(ink), tone(ink, 0.5, (255, 244, 210)), tone(back, -0.6))
            cy, tall, sy = 0.575, 0.22, 0.80
            mid, most = w / 2, w * 0.76
    title(art, spec, mid, h * cy, h * tall, most * 0.95, kind)
    if kind in ("gilt",) and most > h * 3:
        for t in (-1, 1):
            scroll(art, mid + t * most * 0.47, h * 0.78, h * 0.12, -t, rgb(ink))
    return finish(art, spec)


def finish(art, spec):
    """Soft hand variation and a slightly darker rim. The paint stays whole: these shops look after their signs."""
    a = np.asarray(art.im, float)
    n = np.random.default_rng(sum(map(ord, spec["text"])))
    w, h = art.w, art.h
    wash = Image.fromarray((n.random((max(2, h // 60), max(2, w // 60))) * 255).astype("u1")).resize((w, h), Image.BICUBIC)
    a *= (0.965 + np.asarray(wash, float) / 255 * 0.07)[..., None]
    x = np.minimum(np.arange(w), np.arange(w)[::-1])[None] / (h * 0.10)
    y = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None] / (h * 0.10)
    a *= (0.84 + 0.16 * np.clip(np.minimum(x, y), 0, 1))[..., None]
    art.im = Image.fromarray(np.clip(a, 0, 255).astype("u1"))
    return art


def main():
    specs = {(s["make"], s["text"]): s for s in D.every()}
    want = sorted({(m, t, w, h) for m, t, w, h in json.loads(SIZES.read_text(encoding="utf-8"))}, key=lambda q: (-q[3], -q[2], q[1]))
    x = y = row = page = 0
    place = {}
    for m, t, w, h in want:  # shelves, tallest first
        pw, ph = round(w * PX), round(h * PX)
        if pw > SHEET - 8:
            pw, ph = SHEET - 8, round(ph * (SHEET - 8) / pw)
        if x + pw + 8 > SHEET:
            x, y, row = 0, y + row, 0
        if y + ph + 8 > SHEET:
            x = y = row = 0
            page += 1
        place[(m, t, w, h)] = (page, x + 4, y + 4, pw, ph)
        x += pw + 8
        row = max(row, ph + 8)
    if page > 1:
        raise SystemExit(f"Signs need {page + 1} sheets. Lower PX.")
    pages = [(Image.new("RGB", (SHEET, SHEET), (90, 84, 92)), Image.new("L", (SHEET, SHEET), 60)) for _ in range(page + 1)]
    rects = {}
    for (m, t, w, h), (p, px, py, pw, ph) in place.items():
        art = paint(specs[(m, t)], pw * Q, ph * Q)
        for sheet, im in zip(pages[p], (art.im, art.up)):
            im = im.resize((pw, ph), Image.LANCZOS)
            for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4)):  # bleed, so small mip levels keep their colour
                sheet.paste(im, (px + dx, py + dy))
            sheet.paste(im, (px, py))
        rects[f"{m}|{t}|{w}|{h}"] = [p, px / SHEET, 1 - (py + ph) / SHEET, pw / SHEET, ph / SHEET]
    for i, (c, up) in enumerate(pages):
        n = f"T_V10_Signage{'AB'[i]}"
        c.save(OUT / f"{n}_BC.png", optimize=True)
        g = np.asarray(up.filter(ImageFilter.GaussianBlur(1.2)), float) / 255
        dx, dy = (np.roll(g, -1, 1) - np.roll(g, 1, 1)) * 2.6, (np.roll(g, 1, 0) - np.roll(g, -1, 0)) * 2.6
        k = 1 / np.sqrt(dx ** 2 + dy ** 2 + 1)
        nm = np.stack([-dx * k, -dy * k, k], 2) * 0.5 + 0.5
        Image.fromarray((nm * 255).astype("u1")).resize((1024, 1024), Image.BOX).save(OUT / f"{n}_N.png", optimize=True)
        orm = np.stack([np.ones_like(g), np.clip(0.62 - g * 0.5, 0, 1), np.zeros_like(g)], 2)
        Image.fromarray((orm * 255).astype("u1")).resize((512, 512), Image.BOX).save(OUT / f"{n}_ORM.png", optimize=True)
    (HERE / "sign_rects.json").write_text(json.dumps(rects, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("SIGNS", len(rects), "on", page + 1, "sheets")


if __name__ == "__main__":
    main()

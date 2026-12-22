"""Paint the corner's tileable textures stroke by stroke: no photos, no generated pictures.

Run: python corner/paint_textures.py [--only plaster,wood]
Each texture starts from a calm base, then takes hundreds of soft brush strokes from a hand-picked palette.
Then layers.py adds cavities, worn edges, hue drift and painted shine.
Writes colour (_BC), normal (_N) and shine (_ORM) maps into the Unity project, plus build/corner/textures.jpg to look at.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image

import layers

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "Assets/_Project/Maps/BRANCH_V10/Textures"
S = 512


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


class Canvas:
    def __init__(self, base, seed):
        self.c = np.tile(rgb(base), (S, S, 1))
        self.h = np.zeros((S, S))
        self.r = np.random.default_rng(seed)

    def dab(self, x, y, long, wide, angle, colour, alpha, lift=0.0, hard=2.0, bristle=0.35):
        """One brush stroke: soft at the edge, streaky along its length, wrapped round the tile."""
        n = int(math.ceil(max(long, wide))) + 2
        yy, xx = np.mgrid[-n:n + 1, -n:n + 1].astype(float)
        fx, fy = x - round(x), y - round(y)
        c, s = math.cos(angle), math.sin(angle)
        u, v = ((xx - fx) * c + (yy - fy) * s) / long, (-(xx - fx) * s + (yy - fy) * c) / wide
        m = np.clip((1 - (np.abs(u) ** 2.6 + np.abs(v) ** 2.6)) * hard, 0, 1)
        if bristle:
            lines = self.r.uniform(1 - bristle, 1, 64)
            m = m * lines[np.clip(((v + 1) * 31).astype(int), 0, 63)]
        ix, iy = (xx.astype(int) + round(x)) % S, (yy.astype(int) + round(y)) % S
        if 2 * n + 1 > S:
            raise ValueError("Stroke larger than the tile")
        a = (m * alpha)[..., None]
        self.c[iy, ix] = self.c[iy, ix] * (1 - a) + np.asarray(colour) * a
        self.h[iy, ix] += m * lift

    def wash(self, n, long, wide, palette, alpha, angle=(0, math.pi), lift=0.0, bristle=0.35, hard=2.0):
        cols = [rgb(p) for p in palette]
        for _ in range(n):
            q = self.r.uniform(0.6, 1.3)
            self.dab(*self.r.uniform(0, S, 2), long * q, wide * self.r.uniform(0.6, 1.3), self.r.uniform(*angle),
                     cols[self.r.integers(len(cols))], alpha * self.r.uniform(0.5, 1), self.r.uniform(-lift, lift), hard, bristle)

    def line(self, pts, wide, colour, alpha, lift):
        """A thin wandering line: a crack, a vein or a chisel cut."""
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = math.dist((x0, y0), (x1, y1))
            for k in range(max(1, int(L / 3))):
                t = k / max(1, int(L / 3))
                self.dab((x0 + (x1 - x0) * t) % S, (y0 + (y1 - y0) * t) % S, 3.4, wide, math.atan2(y1 - y0, x1 - x0), colour, alpha, lift, 1.5, 0)

    def wander(self, x, y, angle, steps, step, bend):
        pts = [(x, y)]
        for _ in range(steps):
            angle += self.r.uniform(-bend, bend)
            x, y = x + math.cos(angle) * step, y + math.sin(angle) * step
            pts.append((x, y))
        return pts


def plaster(k):
    """Lime wash brushed on by hand: broad, calm, a few old repairs."""
    k.wash(260, 74, 40, ["EFE3CB", "E6D6B8", "F4EBD8", "E9DCC2"], 0.34, lift=0.15)
    k.wash(16, 60, 30, ["DCC7A2", "F6EFE0"], 0.34, lift=0.3)
    k.wash(180, 34, 7, ["F6EEDD", "E2D1B0"], 0.22, (-0.5, 0.5), 0.35)
    for _ in range(3):
        x, y = k.r.uniform(0, S, 2)
        k.line(k.wander(x, y, k.r.uniform(0, 6.3), 7, 13, 0.7), 0.9, rgb("C2AB87"), 0.3, -0.5)


def tuff(k):
    """Volcanic tuff: buff grey, dressed with a pointed tool, small pits."""
    k.wash(240, 46, 30, ["B9A88C", "A89778", "C6B79C", "B0A08A", "9F917C"], 0.42, lift=0.3)
    k.wash(420, 13, 3, ["8E7F68", "CDBFA5"], 0.36, (0.6, 1.0), 0.8, 0.1)
    for _ in range(90):
        q = k.r.uniform(1.6, 4.6)
        k.dab(*k.r.uniform(0, S, 2), q * 1.4, q, k.r.uniform(0, 3), rgb("776852"), 0.6, -1.2, 1.6, 0)


def marble(k):
    """Cream stone polished by water and hands: slow clouds, few warm veins."""
    k.wash(170, 90, 50, ["F5EEDF", "EDE3CF", "FAF6EB", "E8DDC8"], 0.3, lift=0.0, bristle=0.1)
    k.wash(60, 60, 14, ["E3D3B6", "F9F5EC"], 0.24, (0.4, 0.9), 0.0, 0.2)
    for _ in range(6):
        x, y = k.r.uniform(0, S, 2)
        p = k.wander(x, y, k.r.uniform(0.3, 1.0), 12, 22, 0.45)
        k.line(p, 3.2, rgb("DDCBAA"), 0.12, 0)
        k.line(p, 1.0, rgb("CDB996"), 0.1, 0)


def wood(k):
    """Philippine hardwood, oiled dark: long strokes along the board, two knots, grain runs along U."""
    k.wash(260, 150, 11, ["7E563C", "6C452F", "8E6346", "5F3D2A", "865D42"], 0.5, (-0.03, 0.03), 0.35)
    k.wash(420, 95, 2.4, ["573823", "9C7050", "4C3020"], 0.42, (-0.03, 0.03), 0.7, 0.1)
    for x, y in ((130, 160), (390, 420)):
        for r in range(6, 0, -1):
            k.dab(x, y, 9 + r * 6, 2.5 + r * 2.4, 0.0, rgb("57382A" if r % 2 else "8A5F44"), 0.5, -0.2, 2, 0)


def crate(k):
    """Rough sawn packing wood, sun-bleached, saw marks across the grain."""
    k.wash(260, 140, 15, ["B58C5C", "A67D4F", "C39B6B", "9A7349"], 0.45, (-0.03, 0.03), 0.4)
    k.wash(240, 80, 2.6, ["7E5B37", "D0AC7E"], 0.4, (-0.03, 0.03), 0.8, 0.1)
    k.wash(150, 24, 1.6, ["8A663F"], 0.3, (1.45, 1.6), 0.5, 0)


def teja(k):
    """Fired clay: every tile a slightly different day in the kiln."""
    k.wash(240, 46, 28, ["B4583A", "C46A46", "A34D33", "CB7A52", "95442F"], 0.46, lift=0.35)
    k.wash(170, 22, 6, ["D98F66", "843B2A"], 0.32, (-0.4, 0.4), 0.4)
    k.wash(24, 26, 16, ["77705A", "8A5A40"], 0.34, lift=0.2)


def granite(k):
    """Piedra china: cool grey granite worn smooth by a century of feet and hooves."""
    k.wash(220, 60, 36, ["8E8C8A", "9C9995", "7F7F82", "A5A09A"], 0.42, lift=0.2)
    k.wash(900, 3.2, 2.2, ["6B6A6E", "B7B2AA", "77757A"], 0.5, lift=0.35, bristle=0)
    k.wash(60, 34, 4, ["AFA9A0", "757479"], 0.26, lift=0.5)


def capiz(k):
    """Windowpane oyster shell: milky, warm behind, a faint fan of growth lines."""
    k.wash(200, 40, 26, ["F3E6C6", "EAD7AE", "FBF3DD", "F0DDB6", "E4D2B4"], 0.42, lift=0.1, bristle=0.15)
    for cx, cy in [(64 + 128 * i, 128 * j + 118) for i in range(4) for j in range(4)]:
        for r in range(20, 100, 13):
            pts = [(cx + r * math.cos(a), cy - r * math.sin(a)) for a in np.linspace(0.7, 2.4, 7)]
            k.line(pts, 1.1, rgb("DCC79E"), 0.12, 0.2)


def canvas(k):
    """Cotton awning, once deep red, faded by the sun in long folds."""
    k.wash(200, 70, 26, ["A8433A", "B65246", "983A34", "C2675A"], 0.4, (1.4, 1.75), 0.3)
    k.wash(220, 30, 3, ["CB7B6C", "86322D"], 0.24, (1.4, 1.75), 0.4, 0.1)


def paper(k):
    """One printed sheet: a masthead rule, a woodcut of the bay at sunset, three columns of type."""
    k.wash(60, 80, 50, ["F2E8D2", "EADDC2"], 0.3, bristle=0.1)
    ink = rgb("3A332E")
    bar = lambda x0, x1, y, w, a=0.85: [k.dab(x, y + k.r.uniform(-0.6, 0.6), 7, w, 0, ink, a, 0, 3, 0.2) for x in np.arange(x0, x1, 7)]
    for y, w in ((40, 3), (52, 1.5), (128, 1.5), (136, 3)):
        bar(40, 474, y, w)
    x = 78
    for wide in (30, 44, 30, 32, 28, 36, 30, 34):  # masthead: heavy letter blocks, read as print from the street
        k.dab(x, 90, 6, 25, 0, ink, 0.95, 0, 6, 0)
        k.dab(x + wide * 0.42, 72, wide * 0.4, 6, 0, ink, 0.95, 0, 6, 0)
        k.dab(x + wide * 0.42, 106, wide * 0.4, 6, 0, ink, 0.95, 0, 6, 0)
        x += wide + 17
    for a in np.linspace(0.12, math.pi - 0.12, 13):  # woodcut
        k.dab(256 + 92 * math.cos(a), 262 - 84 * math.sin(a), 32, 3.4, -a, ink, 0.85, 0, 3, 0)
    for r in range(0, 34, 2):
        k.dab(256, 262 - r, math.sqrt(max(1, 34 ** 2 - r ** 2)), 1.8, 0, rgb("B4452F"), 0.8, 0, 3, 0)
    for r in range(6):
        bar(120 + r * 9, 392 - r * 9, 272 + r * 8, 2.0)
    for c in range(3):
        for r in range(12):
            bar(46 + c * 146, 46 + c * 146 + (122 if r % 5 else 84), 336 + r * 12.5, 2.2, 0.6)


PAINT = {"plaster": (plaster, "EBDDC2", 11, 0.7), "tuff": (tuff, "B5A488", 12, 1.6), "marble": (marble, "F2EADA", 13, 0.3),
         "wood": (wood, "523422", 14, 1.4), "crate": (crate, "AF8657", 15, 1.4), "teja": (teja, "B25A3C", 16, 0.9),
         "granite": (granite, "908E8C", 17, 0.9), "capiz": (capiz, "F1E3C2", 18, 0.8), "canvas": (canvas, "AA463C", 19, 0.8), "paper": (paper, "F0E5CD", 20, 0.0)}


def soft(h):
    for _ in range(2):
        h = (h * 4 + np.roll(h, 1, 0) + np.roll(h, -1, 0) + np.roll(h, 1, 1) + np.roll(h, -1, 1)) / 8
    return h


def normal(h, strength):
    h = soft(h)
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength / 2
    n = np.dstack([-dx, dy, np.ones_like(h)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default=",".join(PAINT))
    names = a.parse_args().only.split(",")
    unknown = [n for n in names if n not in PAINT]
    if unknown:
        raise SystemExit(f"Unknown texture: {unknown}")
    OUT.mkdir(parents=True, exist_ok=True)
    for n in names:
        fn, base, seed, strength = PAINT[n]
        k = Canvas(base, seed)
        fn(k)
        to8 = lambda q: Image.fromarray((np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8))
        colour, shine = layers.finish(k.c, k.h, seed, n)
        to8(colour).save(OUT / f"T_V10_{n}_BC.png", optimize=True)
        to8(shine).resize((256, 256), Image.BOX).save(OUT / f"T_V10_{n}_ORM.png", optimize=True)
        to8(normal(k.h, strength)).resize((256, 256), Image.BOX).save(OUT / f"T_V10_{n}_N.png", optimize=True)
        print("PAINTED", n)
    sheet = Image.new("RGB", (5 * 400, 2 * 400))
    for i, n in enumerate(PAINT):
        p = OUT / f"T_V10_{n}_BC.png"
        if p.exists():
            t = Image.open(p).resize((200, 200))
            for q in range(4):  # shown twice each way, so a repeat or a seam is easy to see
                sheet.paste(t, (i % 5 * 400 + q % 2 * 200, i // 5 * 400 + q // 2 * 200))
    look = HERE.parent / "build/corner/textures.jpg"
    look.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(look, quality=90)


if __name__ == "__main__":
    main()

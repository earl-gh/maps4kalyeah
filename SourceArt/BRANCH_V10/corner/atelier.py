"""Paint every tiling surface of the map: crisp, calm and true to its material.

Run: python corner/atelier.py [--only wood,earth] [--jobs 4]
Rules, from the VALORANT material notes in Docs:
- Structure first. Grain, weave, panes, aggregate and tool marks are drawn as sharp shapes with a real size.
- Broad planes of nearly equal value lie under them, with one hard and one soft side, like a flat brush.
- Detail sits in groups with calm between. Nothing is blurred along its length, and no noise fills a gap.
- Light is never painted in. Relief comes only from the height map, and shine follows the material.
"""
import argparse
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "Assets/_Project/Maps/BRANCH_V10/Textures"
N = 1024
Y, X = np.mgrid[0:N, 0:N].astype("f4") / N


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], "f4")


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Tile:
    """Colour, height (in pixels of relief) and roughness offset, all of them seamless."""

    def __init__(self, base, seed):
        self.r = np.random.default_rng(seed)
        self.c = np.ones((N, N, 3), "f4") * rgb(base)
        self.h = np.zeros((N, N), "f4")
        self.g = np.zeros((N, N), "f4")
        self.a = None

    def noise(self, wide, tall=None):
        """Smooth seamless noise; a blob is about wide by tall pixels. Spread is one."""
        n = nd.gaussian_filter(self.r.standard_normal((N, N)).astype("f4"), ((tall or wide) / 2.6, wide / 2.6), mode="wrap")
        return (n - n.mean()) / (n.std() + 1e-9)

    def bend(self, a, dx, dy=0):
        y, x = np.mgrid[0:N, 0:N].astype("f4")
        return nd.map_coordinates(a, [y + dy, x + dx], order=1, mode="wrap")

    def mul(self, k):
        self.c *= k[..., None] if k.ndim == 2 else k

    def mix(self, m, colour, rise=None, rough=None):
        """Lay an opaque coat where the mask is one."""
        col = rgb(colour) if isinstance(colour, str) else colour
        self.c = self.c * (1 - m[..., None]) + col * m[..., None]
        if rise is not None:
            self.h += m * rise
        if rough is not None:
            self.g = self.g * (1 - m) + rough * m

    def planes(self, wide, tall=None, amount=0.05, tint=(1.0, 0.98, 0.92), n=3):
        """Flat brush dabs, long along x (or y when tall is larger). Each has one hard side and one that melts out.

        Dabs overlap at random and stay close in value, so no contour lines or swirls can form."""
        tall = tall or wide * 0.6
        long, short = max(wide, tall) * 0.9, max(min(wide, tall) * 0.42, 26)
        up = tall > wide
        total = np.zeros((N, N), "f4")
        for _ in range(int(n * 9)):
            cx, cy = self.r.uniform(0, 1, 2)
            a = self.r.normal(0, 0.16) + (np.pi / 2 if up else 0)
            dx, dy = ((X - cx + 0.5) % 1 - 0.5) * N, ((Y - cy + 0.5) % 1 - 0.5) * N
            u, v = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
            L, W = long * self.r.uniform(0.32, 0.55), short * self.r.uniform(0.6, 1.3)
            ends = 1 - step(L * 0.55, L, np.abs(u))
            side = step(-W, -W * 0.80, v) * (1 - step(-W * 0.4, W, v))
            total += ends * side * self.r.choice([-1.0, 1.0])
        total = np.clip(total, -1.6, 1.6)
        self.c *= 1 + total[..., None] * amount * 0.42 * np.array(tint, "f4")
        self.g += total * 0.03

    def drift(self, amount=0.04):
        """Warm and cool pigment, very wide."""
        w = self.noise(380)[..., None]
        self.c *= 1 + np.clip(w, -2, 2) * np.array([amount, amount * 0.25, -amount], "f4") * 0.5

    def draw(self, paint, k=2):
        """Sharp shapes as a mask. Shapes that cross an edge come back on the other side."""
        im = Image.new("L", (N * k, N * k), 0)
        d = ImageDraw.Draw(im)

        def poly(pts, v=255):
            pts = [(x * k, y * k) for x, y in pts]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            for ox in (-N * k, 0, N * k):
                for oy in (-N * k, 0, N * k):
                    if max(xs) + ox >= 0 and min(xs) + ox < N * k and max(ys) + oy >= 0 and min(ys) + oy < N * k:
                        d.polygon([(x + ox, y + oy) for x, y in pts], fill=v)
        paint(poly)
        return np.asarray(im.resize((N, N), Image.BOX), "f4") / 255

    def chips(self, count, size, stretch=1.0, turn=(0, 6.28), clump=0.0, sides=6):
        """Small angular shapes: stone chips, pits, tool marks. clump gathers them in groups."""
        r = self.r
        where = self.noise(150) if clump else None

        def paint(poly):
            for _ in range(count):
                for _try in range(12):
                    x, y = r.uniform(0, N, 2)
                    if where is None or where[int(y), int(x)] > clump:
                        break
                a, s = r.uniform(*turn), r.uniform(0.55, 1.3) * size
                co, si = np.cos(a), np.sin(a)
                t = np.sort(r.uniform(0, 6.28, sides)) if sides < 9 else np.linspace(0, 6.28, sides, endpoint=False)
                u, v = np.cos(t) * s * stretch, np.sin(t) * s
                poly([(x + p * co - q * si, y + p * si + q * co) for p, q in zip(u, v)])
        return self.draw(paint)

    def relief(self, m, deep):
        self.h += nd.gaussian_filter(m, 0.8, mode="wrap") * deep

    def rim(self, m, amount=0.2):
        """A lit lower lip under a pit, one pixel or two wide."""
        lip = np.clip(np.roll(m, 3, 0) - m, 0, 1)
        self.c = np.clip(self.c * (1 + lip[..., None] * amount), 0, 1)


# Wood ------------------------------------------------------------------------
def grain(t, base, dark, light, rings=26, knots=1, bands=0.07, figure=1.0, lines=0.5):
    """Sawn timber along x: growth lines that flow around a knot, vessels as short sharp dashes."""
    t.c[:] = rgb(base)
    v = Y * rings
    flow = t.noise(900, 90) * 0.85 * figure + t.noise(500, 34) * 0.16
    v = v + flow
    for _ in range(knots):
        kx, ky = t.r.uniform(0.15, 0.85, 2)
        dx, dy = (X - kx + 0.5) % 1 - 0.5, (Y - ky + 0.5) % 1 - 0.5
        v = v + np.sign(dy) * 2.1 * np.exp(-(dx / 0.10) ** 2 - (np.abs(dy) / 0.045))
    saw = v - np.floor(v)
    late = step(0.55, 0.93, saw) * (1 - step(0.955, 1.0, saw))        # each ring darkens slowly and stops sharp
    which = np.floor(v).astype(int) % 97
    weight = t.r.uniform(0.25, 1.0, 97)[which]
    t.mix(late * weight * lines, dark, -0.5)
    tone = t.r.uniform(-1, 1, 97)[(np.floor(v / 5)).astype(int) % 97]
    t.mul(1 + tone * bands)
    ves = t.draw(lambda poly: [poly([(x, y), (x + w, y + 0.2), (x + w + 5, y + 1.0), (x + w * 0.4, y + 1.7)]) for x, y, w in
                               zip(t.r.uniform(0, N, 420), t.r.uniform(0, N, 420), t.r.uniform(14, 62, 420))])
    t.mix(ves * 0.42, dark, -0.7)
    hi = step(0.05, 0.16, saw) * (1 - step(0.16, 0.5, saw))
    t.mix(hi * weight * 0.20, light)
    t.planes(420, 60, 0.05, n=2)
    t.g += late * 0.05 - hi * 0.06


def oiled(base, dark, light, **k):
    return lambda t: (grain(t, base, dark, light, **k), t.drift(0.05))


def coated(colour):
    """Oil paint over wood: the colour is flat, the grain only shows as relief, a few brush ridges run along."""
    def f(t):
        t.c[:] = rgb(colour)
        v = Y * 22 + t.noise(900, 90) * 0.7
        saw = v - np.floor(v)
        line = step(0.8, 0.95, saw) * (1 - step(0.96, 1.0, saw)) * (t.r.uniform(0, 1, 64)[np.floor(v).astype(int) % 64] > 0.55)
        t.mul(1 - line * 0.13)
        t.h -= line * 0.9
        ridge = t.noise(700, 5)
        t.mul(1 + np.clip(ridge, -1.6, 1.6) * 0.016)
        t.h += ridge * 0.16
        t.planes(520, 150, 0.055, n=2)
        t.drift(0.03)
    return f


# Stone -----------------------------------------------------------------------
def pits(t, count, size, dark, deep=-2.4, clump=0.35, stretch=1.5, sides=7, lip=0.16, alpha=0.7):
    m = t.chips(count, size, stretch, (-0.4, 0.4), clump, sides)
    t.mix(m * alpha, dark)
    t.relief(m, deep)
    t.rim(m, lip)


def tooth(t, count, length, turn, colour, alpha=0.22, deep=-1.0):
    """Chisel marks: short parallel cuts that change direction from patch to patch."""
    side = np.where(t.noise(260) > 0, 1, -1)

    def paint(poly):
        for _ in range(count):
            x, y = t.r.uniform(0, N, 2)
            a = turn * side[int(y), int(x)] + t.r.normal(0, 0.08)
            n = t.r.integers(3, 6)
            for k in range(n):
                q = length * t.r.uniform(0.7, 1.15)
                x0, y0 = x - np.sin(a) * k * 9, y + np.cos(a) * k * 9
                c, s = np.cos(a) * q, np.sin(a) * q
                poly([(x0, y0), (x0 + c * 0.5 - s * 0.05, y0 + s * 0.5 + c * 0.05), (x0 + c, y0 + s), (x0 + c * 0.5 + s * 0.02, y0 + s * 0.5 - c * 0.02)])
    m = t.draw(paint)
    t.mix(m * alpha, colour)
    t.relief(m, deep)
    t.rim(m, 0.10)


def limestone(t):
    t.planes(300, 200, 0.045, (1.0, 0.97, 0.9))
    tooth(t, 34, 46, 0.7, "D9D0BC", 0.35, -0.8)
    pits(t, 60, 3.2, "C2B59A", -1.2, 0.5, 2.0, lip=0.1)
    t.drift(0.03)


def granite(t):
    t.planes(260, 180, 0.075, (1.0, 0.99, 0.97))
    for col, n, s, a in (("66635F", 900, 2.6, 0.34), ("B9B7B4", 800, 2.4, 0.45), ("7E6F6A", 260, 3.0, 0.30)):
        t.mix(t.chips(n, s, 1.3) * a, col)
    tooth(t, 46, 40, 0.8, "6A6661", 0.30, -1.2)
    pits(t, 90, 3.4, "5C5854", -1.6, 0.4)
    t.drift(0.03)


def tuff(t):
    """Guadalupe tuff: soft volcanic ash with pumice, sawn and then dressed with an adze."""
    t.planes(300, 170, 0.075, (1.0, 0.95, 0.84))
    tooth(t, 60, 60, 0.55, "8E7A5A", 0.30, -1.7)
    t.mix(t.chips(130, 7, 1.4, clump=0.2) * 0.42, "D9C8A2", 0.5)
    pits(t, 170, 4.6, "6F5B40", -2.6, 0.25)
    t.drift(0.06)


def hollow(t):
    t.planes(300, 180, 0.05)
    t.mix(t.chips(2600, 2.2) * 0.32, "7E7C77", -0.6)
    t.mix(t.chips(1500, 2.0) * 0.36, "C9C6BE", 0.5)
    pits(t, 200, 3.6, "6C6A66", -2.2, 0.0)


# Coats of lime, paint and cement -----------------------------------------------
def lime(colour="E8DCC2"):
    """Lime plaster on a hand float: long shallow sweeps, close in value, a few grains and pin holes."""
    def f(t):
        t.c[:] = rgb(colour)
        t.planes(520, 230, 0.050, (1.0, 0.96, 0.88), 3)
        t.planes(240, 110, 0.022, (1.0, 0.97, 0.9), 2)
        pits(t, 34, 2.4, "BCAE90", -1.0, 0.6, lip=0.08)
        t.h += t.noise(190, 90) * 0.7 + t.noise(6) * 0.10
        t.drift(0.022)
    return f


def rolled(colour="DCDDD9"):
    """House paint from a roller: nearly flat."""
    def f(t):
        t.c[:] = rgb(colour)
        t.planes(520, 420, 0.026, (1, 1, 1), 2)
        t.h += t.noise(5) * 0.16 + t.noise(200) * 0.4
        t.drift(0.02)
    return f


def cast(t):
    """Concrete from plywood forms: one joint each way, four tie holes, a few air holes near the joint."""
    t.planes(420, 260, 0.045, (1, 1, 1.02))
    for f, w in ((Y, 0.5), (X, 1.0)):
        d = np.abs((f / w) % 1 - 0.5) * w * N
        j = 1 - step(1.0, 2.4, d)
        t.mix(j * 0.45, "85858A", -1.3)
        t.mul(1 + (step(1.5, 2.6, d) * (1 - step(2.6, 9, d))) * 0.04)
    near = (np.abs((Y * 2) % 1 - 0.5) < 0.16)
    m = t.chips(150, 3.0, 1.2, sides=9) * near
    t.mix(m * 0.6, "7C7C82", -1.6)
    t.rim(m, 0.12)
    for x in (0.25, 0.75):
        for y in (0.125, 0.375, 0.625, 0.875):
            d = np.hypot(X - x, Y - y) * N
            t.mix((1 - step(8, 9.5, d)) * 0.7, "77777D", -2.2)
            t.mul(1 + step(9, 10, d) * (1 - step(11, 13, d)) * 0.07)
    t.h += t.noise(4) * 0.12
    t.drift(0.03)


def asphalt(t):
    t.planes(460, 460, 0.035, (1, 1, 1), 2)
    for col, n, s, a in (("5B595E", 5200, 2.7, 0.5), ("8C8986", 3000, 2.5, 0.5), ("A29D96", 700, 2.7, 0.5)):
        m = t.chips(n, s, 1.2)
        t.mix(m * a, col, 0.7)
    t.h += t.noise(5) * 0.22


def earth(t):
    """The street of 1896: trodden clay and river sand, with pebbles, chaff and straw in drifts."""
    t.planes(360, 240, 0.085, (1.0, 0.93, 0.80), 3)
    f = t.noise(170) + t.noise(34) * 0.45 + t.noise(9) * 0.22
    t.mix(step(0.2, 1.5, f) * 0.42, "BFA37A", 0.5)
    g = t.noise(150) + t.noise(30) * 0.45 + t.noise(8) * 0.25
    t.mix(step(0.5, 1.7, g) * 0.34, "82664C", -0.7)
    for col, n, s, a, up in (("C9B797", 420, 4.4, 0.85, 1.5), ("8A7B6C", 460, 4.6, 0.8, 1.5), ("6B5847", 1500, 2.0, 0.5, 0.5), ("D6C19A", 900, 1.9, 0.5, 0.4)):
        m = t.chips(n, s, 1.25, clump=0.15, sides=8)
        shade = np.clip(np.roll(np.roll(m, 3, 0), 2, 1) - m, 0, 1)
        t.mul(1 - shade * 0.28)
        t.mix(m * a, col, up)
    straw = t.draw(lambda poly: [poly([(x, y), (x + np.cos(a) * q, y + np.sin(a) * q), (x + np.cos(a) * q - np.sin(a) * 1.7, y + np.sin(a) * q + np.cos(a) * 1.7), (x - np.sin(a) * 1.7, y + np.cos(a) * 1.7)])
                                 for x, y, a, q in zip(t.r.uniform(0, N, 130), t.r.uniform(0, N, 130), t.r.normal(0.5, 0.7, 130), t.r.uniform(14, 40, 130))])
    t.mix(straw * 0.75, "D9BE83", 0.8)
    t.h += t.noise(60) * 0.9
    t.drift(0.05)


# Metal -----------------------------------------------------------------------
def enamel(colour, marks=16):
    """Factory or brushed enamel: flat colour, faint orange peel, a few short scratches with a bright lip."""
    def f(t):
        t.c[:] = rgb(colour)
        t.planes(560, 460, 0.030, (1, 1, 1), 2)
        t.h += t.noise(9) * 0.10
        m = t.draw(lambda poly: [poly([(x, y), (x + np.cos(a) * q, y + np.sin(a) * q), (x + np.cos(a) * q * 0.5 - np.sin(a) * 1.6, y + np.sin(a) * q * 0.5 + np.cos(a) * 1.6)])
                                 for x, y, a, q in zip(t.r.uniform(0, N, marks), t.r.uniform(0, N, marks), t.r.normal(0.15, 0.35, marks), t.r.uniform(18, 60, marks))])
        t.mix(m * 0.30, np.clip(rgb(colour) * 1.35 + 0.06, 0, 1), -0.4)
        t.drift(0.02)
    return f


def forged(t):
    """Black iron from the hammer: soft shallow facets, no outlines, a little scale."""
    f = t.noise(46) * 0.7 + t.noise(24) * 0.3
    t.mul(1 + np.clip(f, -1.6, 1.6) * 0.045)
    t.h += f * 1.0
    t.planes(300, 240, 0.06, (1, 1, 1.03), 2)
    m = t.chips(120, 3.0, 1.6, clump=0.3)
    t.mix(m * 0.35, "5E5A5E", 0.3)


def rust(t, cover, colours=("85502F", "9C6238", "6B4030"), size=70):
    """Rust starts at an edge or a nail and runs down. Hard outside, darker heart."""
    f = t.noise(size, size * 1.7) + t.noise(size / 4) * 0.45 + t.noise(7) * 0.22
    q = np.quantile(f, 1 - cover)
    t.mix(step(q - 0.25, q + 0.05, f) * 0.8, colours[1], -0.4, 0.3)
    t.mix(step(q + 0.12, q + 0.2, f), colours[0], -0.5, 0.35)
    t.mix(step(q + 0.5, q + 0.6, f) * 0.8, colours[2], -0.6, 0.4)


def moss(t, cover, colours=("7C7E58", "8C8C66", "686A4A"), size=110):
    f = t.noise(size) + t.noise(size / 6) * 0.42
    q = np.quantile(f, 1 - cover)
    t.mix(step(q - 0.05, q + 0.02, f) * 0.6, colours[0], 0.8, 0.25)
    t.mix(step(q + 0.25, q + 0.32, f + t.noise(10) * 0.18) * 0.8, colours[1], 0.6)


def runs(t, colour, n=12, alpha=0.2, length=(260, 700)):
    """Rain streaks: hard side edges, one start line, fading as the water runs out."""
    for _ in range(n):
        x0, y0, w, L = t.r.uniform(0, 1), t.r.uniform(0, 1), t.r.uniform(3, 11) / N, t.r.uniform(*length) / N
        dy = (Y - y0) % 1
        wob = 0.004 * np.sin(dy * 19 + x0 * 40)
        d = np.abs((X - x0 + wob + 0.5) % 1 - 0.5)
        t.mix((1 - step(w * 0.75, w, d)) * step(0, 0.006, dy) * (1 - step(L * 0.2, L, dy)) * alpha * t.r.uniform(0.5, 1), colour)


def yero(colour):
    """Corrugated sheet: 16 round waves in a tile, a lap joint with a row of nails."""
    def f(t):
        t.c[:] = rgb(colour)
        t.planes(500, 700, 0.05, (1, 1, 1), 2)
        w = np.sin(X * 2 * np.pi * 16)
        t.h += w * 9
        t.mul(1 + np.clip(w, -1, 1) * 0.045)
        d = (Y - 0.5) * N
        t.mul(1 - step(0, 1.5, d) * (1 - step(1.5, 16, d)) * 0.24)
        t.h += step(-1, 1, -d) * 0 - (1 - step(0, 3, np.abs(d))) * 2
        for k in range(0, 16, 2):
            q = np.hypot(((X - (k + 0.25) / 16 + 0.5) % 1 - 0.5), Y - 0.47) * N
            t.mix(1 - step(5, 6.5, q), np.clip(rgb(colour) * 0.72, 0, 1), 1.5)
            t.mul(1 + step(6, 7, q) * (1 - step(7, 9, q)) * 0.15)
    return f


def bronze(t):
    t.planes(320, 300, 0.10, (1, 0.9, 0.7))
    f = t.noise(120) + t.noise(20) * 0.3
    t.mix(step(0.75, 0.95, f) * 0.8, "6E9C88", 0.3, 0.3)
    t.h += t.noise(50) * 0.4


def brushed(t):
    """Brushed silver along one diagonal: hair lines, no fog."""
    hair = t.r.standard_normal(N * 4)
    hair = nd.gaussian_filter(hair, 1.2, mode="wrap")
    k = ((X + Y) * N * 2).astype(int) % (N * 4)
    a = hair[k] / hair.std()
    keep = step(-0.6, 0.6, t.noise(420, 420))
    t.mul(1 + np.clip(a, -2, 2) * 0.028 * keep)
    t.h += a * 0.12
    t.planes(500, 500, 0.05, (0.97, 1.0, 1.03), 2)


# Cloth -----------------------------------------------------------------------
def weave(t, colour, threads, amount, deep=0.9):
    t.c[:] = colour if isinstance(colour, np.ndarray) else rgb(colour)
    u, v = X * threads, Y * threads
    over = ((np.floor(u) + np.floor(v)) % 2).astype(bool)
    a, b = np.abs(u % 1 - 0.5) * 2, np.abs(v % 1 - 0.5) * 2
    d = np.where(over, a, b)
    n = t.r.uniform(-1, 1, (2, threads))
    slub = np.where(over, n[0][np.floor(u).astype(int) % threads], n[1][np.floor(v).astype(int) % threads])
    t.mul(1 + slub * amount * 0.55 - step(0.55, 1.0, d) * amount * 1.5)
    t.h += (1 - d ** 2) * deep


def duck(colour, stripe=None, n=4):
    """Canvas with a visible weave. Stripes are woven, so their edges are clean."""
    def f(t):
        weave(t, colour, 256, 0.055, 0.6)
        if stripe:
            s = np.abs((X * n) % 1 - 0.5) < 0.24
            t.c = np.where(s[..., None], t.c / rgb(colour) * rgb(stripe), t.c)
        t.planes(300, 620, 0.055, (1, 0.97, 0.92), 2)
        t.h += t.noise(200, 520) * 0.9
    return f


def trapal(colour):
    """Laminated tarpaulin: a coarse tape weave and flat folds from being packed."""
    def f(t):
        weave(t, colour, 128, 0.05, 0.5)
        for g, k in ((X, 2), (Y, 2)):
            d = ((g * k) % 1 - 0.5) / k * N
            t.mul(1 + (1 - step(0, 5, np.abs(d))) * np.sign(d) * 0.10)
            t.h += (1 - step(0, 9, np.abs(d))) * 1.6
        t.planes(420, 420, 0.05, (1, 1, 1), 2)
    return f


def sacking(t):
    weave(t, "BE9F6E", 64, 0.13, 2.6)
    t.planes(300, 300, 0.05, (1, 0.95, 0.85), 2)


# Panes, tiles and paper ----------------------------------------------------------
def capiz(tone):
    """Windowpane oyster: squares of shell about 8 cm wide in a thin lattice. Every shell has its own growth arcs."""
    def f(t):
        q, n = 8, 8
        i, j = np.floor(X * n).astype(int), np.floor(Y * n).astype(int)
        u, v = X * n - i, Y * n - j
        r = t.r
        val, warm = r.uniform(-1, 1, (n, n))[j, i], r.uniform(0, 1, (n, n))[j, i]
        t.c[:] = rgb(tone)
        t.mul(1 + val * 0.07)
        t.mul(1 + (warm[..., None] - 0.5) * np.array([0.06, 0.0, -0.14]))
        cx, cy = r.choice([-0.15, 1.15], (n, n))[j, i], r.choice([-0.15, 1.15], (n, n))[j, i]
        d = np.hypot(u - cx, v - cy) + t.noise(60) * 0.012
        ring = d * 9
        saw = ring - np.floor(ring)
        t.mul(1 + (step(0, 0.1, saw) * (1 - step(0.1, 1, saw)) - 0.4) * 0.09)
        t.mul(1 + step(0.75, 1.25, d)[..., None] * np.array([0.02, 0.05, 0.08]))
        e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
        t.mul(1 - (1 - step(0.045, 0.12, e)) * 0.16)
        t.mix(1 - step(0.035, 0.05, e), "7A5638", 2.2, 0.3)
    return f


def glazed(t):
    n = 8
    i, j = np.floor(X * n).astype(int), np.floor(Y * n).astype(int)
    u, v = X * n - i, Y * n - j
    t.c[:] = rgb("E4E4DE")
    t.mul(1 + t.r.uniform(-1, 1, (n, n))[j, i] * 0.035)
    e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    t.h += step(0.03, 0.09, e) * 3
    t.h += (t.r.uniform(-1, 1, (n, n))[j, i] * (u - 0.5) + t.r.uniform(-1, 1, (n, n))[j, i] * (v - 0.5)) * 1.4
    t.mix(1 - step(0.022, 0.032, e), "A8A294", 0, 0.4)
    t.mul(1 + step(0.032, 0.04, e) * (1 - step(0.05, 0.08, e)) * 0.05)
    t.g -= step(0.03, 0.05, e) * 0.12


def clay(colour):
    """Barrel tile from a hand mould: wiping marks across, kiln tone in flat planes, lime grains."""
    def f(t):
        t.c[:] = rgb(colour)
        t.planes(300, 190, 0.11, (1.0, 0.8, 0.62), 3)
        ridge = t.noise(520, 7)
        t.mul(1 + np.clip(ridge, -1.5, 1.5) * 0.022)
        t.h += ridge * 0.4
        t.mix(t.chips(110, 2.6) * 0.6, "E6C6A0", 0.3)
        pits(t, 90, 3.0, "7E3B27", -1.5, 0.3)
        f_ = t.noise(260) + t.noise(40) * 0.3
        t.mix(step(0.6, 1.9, f_) * 0.26, "8A4A38")
    return f


def press(size, lines, field, ink, spot, seed=0):
    """A letterpress bill from the Imprenta: mixed wood type, thick and thin rules, a woodcut, uneven ink."""
    def f(t):
        t.c[:] = rgb(field)
        t.planes(500, 500, 0.05, (1, 0.96, 0.86), 2)
        im = Image.new("L", (N, N), 0)
        red = Image.new("L", (N, N), 0)
        d, dr = ImageDraw.Draw(im), ImageDraw.Draw(red)
        for a, w in ((26, 9), (42, 3)):
            d.rectangle((a, a, N - a, N - a), outline=255, width=w)
        y = 66
        total = sum(q[2] for q in lines)
        k = (N - 132 - 13 * (len(lines) - 1)) / total
        for text, font, h, colour in lines:
            h = h * k
            if text == "-":
                d.rectangle((90, y + h * 0.35, N - 90, y + h * 0.5), fill=255)
                d.rectangle((90, y + h * 0.62, N - 90, y + h * 0.66), fill=255)
            elif text in CUTS:
                CUTS[text](d, dr, N / 2, y + h / 2, h)
            else:
                g = ImageFont.truetype(str(HERE / "fonts" / f"{font}.ttf"), 200)
                b = g.getbbox(text)
                m = Image.new("L", (b[2] - b[0] + 4, b[3] - b[1] + 4), 0)
                ImageDraw.Draw(m).text((2 - b[0], 2 - b[1]), text, font=g, fill=255)
                w = min(N - 150, m.width * h / m.height * 1.5)  # printers chose a wider face to fill the line
                m = m.resize((max(8, int(w)), max(6, int(h))), Image.LANCZOS)
                (red if colour else im).paste(255, (int(N / 2 - w / 2), int(y)), m)
            y += h + 13
        wear = 0.82 + 0.18 * step(-1.6, 0.4, t.noise(9) + t.noise(160) * 0.8)
        t.mix(np.asarray(im, "f4") / 255 * wear, ink)
        t.mix(np.asarray(red, "f4") / 255 * wear, spot)
        t.mul(1 - (1 - step(0, 0.05, np.minimum(np.minimum(X, 1 - X), np.minimum(Y, 1 - Y)))) * 0.10)
    return f


def ship(d, dr, x, y, h):
    s = h / 2
    d.polygon([(x - s * 1.7, y + s * 0.25), (x + s * 1.8, y + s * 0.15), (x + s * 1.45, y + s * 0.72), (x - s * 1.4, y + s * 0.72)], fill=255)
    d.rectangle((x - s * 0.9, y - s * 0.02, x + s * 0.7, y + s * 0.2), fill=255)
    d.rectangle((x - s * 0.22, y - s * 0.62, x + s * 0.08, y), fill=255)
    for m in (-1.05, 0.95):
        d.line((x + s * m, y + s * 0.2, x + s * m, y - s * 0.95), fill=255, width=6)
        for q in (-0.7, 0.7):
            d.line((x + s * m, y - s * 0.9, x + s * (m + q), y + s * 0.18), fill=255, width=2)
    for k in range(5):
        d.line((x - s * (2.1 - 0.12 * k), y + s * (0.8 + 0.045 * k), x + s * (2.1 - 0.2 * k), y + s * (0.8 + 0.045 * k)), fill=255, width=3)
    for k in range(4):
        d.ellipse((x - s * (0.4 + 0.42 * k), y - s * (0.80 + 0.05 * k), x - s * (0.02 + 0.36 * k), y - s * (0.58 + 0.03 * k)), outline=255, width=4)


def mask(d, dr, x, y, h):
    s = h / 2
    for q, up in ((-1.05, 1), (1.05, -1)):
        c = x + q * s
        d.ellipse((c - s * 0.72, y - s * 0.95, c + s * 0.72, y + s * 0.95), outline=255, width=9)
        for e in (-0.3, 0.3):
            d.chord((c + s * (e - 0.18), y - s * 0.4, c + s * (e + 0.18), y - s * 0.05), 180, 360, fill=255)
        dr.chord((c - s * 0.42, y + s * (0.05 if up > 0 else 0.3), c + s * 0.42, y + s * (0.62 if up > 0 else 0.86)), 0 if up > 0 else 180, 180 if up > 0 else 360, fill=255)


def columns(d, dr, x, y, h):
    """Four columns of news set in small type, read as grey from any play distance."""
    r = np.random.default_rng(4)
    for c in range(4):
        x0 = 78 + c * 220
        for k in range(int(h / 13)):
            w = 200 * (1 if r.random() > 0.16 else r.uniform(0.3, 0.8))
            q = x0
            while q < x0 + w - 6:
                e = min(q + r.uniform(8, 34), x0 + w)
                d.rectangle((q, y - h / 2 + k * 13, e, y - h / 2 + k * 13 + 6), fill=190)
                q = e + 6
        if c:
            d.line((x0 - 10, y - h / 2, x0 - 10, y + h / 2), fill=255, width=2)


CUTS = {"*ship": ship, "*mask": mask, "*columns": columns}
NEWS = [("LA BRUJULA", "OldStandard", 16, 0), ("DIARIO DE LA TARDE   MANILA   JUEVES 16 DE JULIO DE 1896", "OldStandard", 3.4, 0), ("-", "", 3, 0), ("*columns", "", 34, 0), ("-", "", 3, 0), ("*ship", "", 15, 0), ("SALIDA DE VAPORES", "Bevan", 6, 0), ("*columns", "", 13, 0)]
TEATRO = [("GRAN TEATRO DEL PUENTE", "OldStandard", 6, 0), ("-", "", 3, 0), ("HOY", "AlfaSlab", 14, 1), ("DOMINGO 12 DE JULIO", "Bevan", 6, 0), ("*mask", "", 21, 0), ("LA VIUDA ALEGRE", "Sancreek", 11, 1), ("ZARZUELA EN TRES ACTOS", "OldStandard", 5, 0), ("-", "", 3, 0), ("BUTACA 4 REALES", "Bevan", 5, 0), ("A LAS OCHO Y MEDIA", "OldStandard", 5, 0)]
BODEGA = [("VAPORES CORREOS", "Bevan", 9, 0), ("*ship", "", 27, 0), ("PARA ILOILO Y CEBU", "AlfaSlab", 10, 1), ("SALDRA EL MARTES", "OldStandard", 6, 0), ("-", "", 3, 0), ("ADMITE CARGA Y PASAJE", "Bevan", 6, 0), ("DARAN RAZON EN LA BODEGA", "OldStandard", 5, 0)]

# Bills of today, printed at the corner copy shop. No phone number and no real name on any of them.
ROOM = [("PAUPAHAN", "Anton", 20, 1), ("-", "", 3, 0), ("KUWARTO", "LondrinaSolid", 15, 0), ("PARA SA DALAWA", "BarlowBold", 7, 0), ("MAY SARILING CR", "BarlowBold", 7, 0), ("-", "", 3, 0), ("MAGTANONG SA TINDAHAN", "BarlowBold", 6, 1)]
LIGA = [("LIGA NG BARANGAY", "Anton", 13, 0), ("BASKETBOL", "Chango", 17, 1), ("-", "", 3, 0), ("TUWING SABADO", "BarlowBold", 8, 0), ("COVERED COURT", "LondrinaSolid", 11, 0), ("LIBRE ANG PASOK", "BarlowBold", 7, 1)]
JOB = [("WANTED", "Anton", 20, 1), ("TINDERA", "LondrinaSolid", 18, 0), ("-", "", 3, 0), ("STAY IN  LIBRENG KAIN", "BarlowBold", 7, 0), ("MASIPAG AT MAAGANG GUMISING", "BarlowBold", 5, 0), ("PUMASOK SA LOOB", "BarlowBold", 7, 1)]


# Leaves ----------------------------------------------------------------------
def foliage(kind):
    """One leafy branch end of a real species on a clear ground. It grows from the foot of the picture to the top."""
    def f(t):
        r = t.r
        S = N / 1024
        plan = {  # ground colour, leaf tones from deep to lit
            "rain": ("3C5A2C", ("355226", "466B30", "5F893B", "7FA64B")),
            "flame": ("4F7430", ("456A2B", "5B8536", "78A443", "9DC258")),
            "narra": ("45682F", ("36592A", "4B7533", "68943F", "93B653")),
            "talisay": ("4A6E34", ("3B6130", "52803A", "719E45", "99BC58")),
            "mango": ("33502A", ("28452A", "386032", "4E7C3A", "769D48")),
            "bougain": ("9A2F6A", ("3F6A30", "5C8B3C", "C23A83", "E85FA6")),
            "vine": ("4B7034", ("3B6130", "55853A", "78A94A", "A2C964")),
            "bloom_flame": ("B4432A", ("9C3322", "C94A28", "E0672F", "F0904A")),
            "bloom_narra": ("C99A2E", ("B9862A", "D9A834", "EBC24B", "F6DC7C")),
        }[kind]
        items = []   # layer, x, y, angle, length, width share, where the leaf is widest, tone or None

        def frond(layer, x, y, a, L, pairs, size, wide, spread, bend, belly=1.0, alternate=False, lone=True):
            """A curved stalk with leaflets on both sides, the build of rain tree, flame tree and narra leaves."""
            pts, p = [], np.array([x, y])
            for k in range(pairs + 1):
                b = a + bend * k / pairs
                pts.append((p.copy(), b))
                p = p + np.array([np.cos(b), np.sin(b)]) * L / pairs
            stalks.append((layer, [tuple(q[0]) for q in pts]))
            for k, (p, b) in enumerate(pts[1:], 1):
                grown = np.sin(np.pi * min(0.94, (k + 0.8) / (pairs + 1.6))) ** 0.6
                for side in (-1, 1):
                    o = p - np.array([np.cos(b), np.sin(b)]) * (L / pairs * 0.5 if alternate and side > 0 else 0)
                    items.append((layer, o[0], o[1], b + side * spread * r.uniform(0.9, 1.1), size * grown * r.uniform(0.92, 1.08), wide, belly, None))
            if lone:
                items.append((layer, *pts[-1][0], pts[-1][1], size * 0.8, wide, belly, None))
        stalks = []
        up = -np.pi / 2
        cx, foot = N / 2, N * 0.985
        if kind in ("rain", "flame"):   # twice-feathered: a main stalk, side stalks, many small leaflets
            for s, (lean, long) in enumerate(((-0.95, 0.60), (0.95, 0.60), (-0.48, 0.80), (0.48, 0.80), (0.02, 0.92))):
                a, L = up + lean + r.uniform(-0.06, 0.06), N * long
                bend = -lean * 0.45
                p = np.array([cx, foot])
                n = 6 if kind == "flame" else 5
                main = [tuple(p)]
                for k in range(n):
                    b = a + bend * k / n
                    p = p + np.array([np.cos(b), np.sin(b)]) * L / n
                    main.append(tuple(p))
                    grown = np.sin(np.pi * (k + 1.3) / (n + 1.5)) ** 0.7
                    for side in (-1, 1):
                        if kind == "flame":
                            frond(s, *p, b + side * r.uniform(0.75, 0.95), 215 * S * grown, 11, 40 * S, 0.40, 1.15, -side * 0.45)
                        else:
                            frond(s, *p, b + side * r.uniform(0.85, 1.05), 190 * S * grown, 5, 66 * S, 0.62, 1.05, -side * 0.35, belly=0.8)
                stalks.append((s, main))
        elif kind == "narra":   # drooping leaves with alternate, pointed, shining leaflets
            for s, (lean, long) in enumerate(((-1.15, 0.62), (1.15, 0.62), (-0.62, 0.78), (0.62, 0.78), (-0.2, 0.84), (0.25, 0.80))):
                frond(s, cx, foot, up + lean, N * long, 5, 215 * S, 0.50, 0.92, -lean * 0.35 + r.uniform(-0.12, 0.12), belly=1.15, alternate=True)
        elif kind == "talisay":   # a whorl of broad leaves, widest near the tip; old ones turn red before they fall
            for ring, count, L, y in ((0, 9, 500, 0.52), (1, 7, 400, 0.52), (2, 4, 260, 0.52)):
                for k in range(count):
                    a = 6.283 * (k + 0.5 * ring) / count + r.uniform(-0.12, 0.12)
                    old = "A8402B" if (ring, k) in ((0, 2),) else "C98A35" if (ring, k) in ((1, 5),) else None
                    items.append((ring * 2, cx + 14 * S * np.cos(a), N * y + 14 * S * np.sin(a), a, L * S * r.uniform(0.92, 1.06), 0.50, 0.62, old))
        elif kind == "mango":   # long narrow leaves that hang round the twig end; new ones are copper
            for s in range(4):
                for k in range(8):
                    lean = (k - 3.5) / 3.5 * 1.45 + r.uniform(-0.12, 0.12)
                    items.append((s, cx + lean * 40 * S, foot - (60 + 150 * s) * S * (1 - 0.25 * abs(lean)), up + lean * 0.85, r.uniform(400, 500) * S * (1 - 0.10 * s), 0.21, 0.95,
                                  "9A5A3A" if s == 3 and k in (3, 4) else None))
        elif kind == "bougain":   # an arching shoot: leaves near the root, papery bracts in threes near the end
            for s, (lean, long) in enumerate(((-0.85, 0.62), (0.85, 0.62), (-0.42, 0.80), (0.45, 0.78), (0.0, 0.90))):
                p, a = np.array([cx, foot]), up + lean
                line = [tuple(p)]
                for k in range(11):
                    a -= lean * 0.05
                    p = p + np.array([np.cos(a), np.sin(a)]) * N * long / 11
                    line.append(tuple(p))
                    for side in (-1, 1):
                        items.append((s * 2, *p, a + side * r.uniform(0.8, 1.2), r.uniform(105, 140) * S, 0.62, 0.95, "4A7A35" if r.random() < 0.6 else "6E9C42"))
                    if k > 2:   # a bunch of bracts
                        o = p + r.uniform(-34, 34, 2) * S
                        turn = r.uniform(0, 6.28)
                        tone = ("C23A83", "D94C96", "E766AA", "B23078")[r.integers(4)]
                        for q in range(3):
                            items.append((s * 2 + 1, *o, turn + 2.094 * q, r.uniform(98, 128) * S, 0.80, 0.95, tone))
                stalks.append((s * 2, line))
        elif kind == "vine":   # cadena de amor: heart leaves on a thin runner, sprays of small pink flowers at the ends
            for s, (lean, long) in enumerate(((-0.80, 0.66), (0.80, 0.66), (-0.36, 0.82), (0.40, 0.80), (0.02, 0.92))):
                p, a = np.array([cx, foot]), up + lean
                line = [tuple(p)]
                for k in range(9):
                    a += (0.16 if k % 2 else -0.16) - lean * 0.05
                    p = p + np.array([np.cos(a), np.sin(a)]) * N * long / 9
                    line.append(tuple(p))
                    side = -1 if k % 2 else 1
                    items.append((s * 2, *p, a + side * r.uniform(0.7, 1.1), r.uniform(165, 215) * S * (1 - 0.04 * k), 0.78, 0.62 if False else 0.80, None))
                    items.append((s * 2, *p, a - side * r.uniform(0.9, 1.3), r.uniform(120, 160) * S * (1 - 0.04 * k), 0.78, 0.80, None))
                for q in range(9):
                    o = p + np.array([r.uniform(-60, 60), r.uniform(-20, 120)]) * S
                    for e in range(4):
                        items.append((s * 2 + 1, *o, 1.57 * e + q, 34 * S, 0.85, 0.9, "E98BB0" if q % 2 else "D96A98"))
                stalks.append((s * 2, line))
        else:   # flowers in open bunches
            for q in range(15):
                a, d = q * 2.4, np.sqrt((q + 0.6) / 15) * 400 * S
                x, y = cx + np.cos(a) * d, N * 0.5 + np.sin(a) * d
                for k in range(5 if kind == "bloom_flame" else 7):
                    e = 6.283 * k / (5 if kind == "bloom_flame" else 7) + q
                    items.append((q, x, y, e, (150 if kind == "bloom_flame" else 100) * S * r.uniform(0.85, 1.1), 0.62, 0.62, "F6D9A8" if kind == "bloom_flame" and k == 0 else None))
        k, oy = {"rain": (0.80, foot), "flame": (0.80, foot), "narra": (0.76, foot), "talisay": (0.95, N * 0.5), "mango": (1.02, foot), "bougain": (0.84, foot), "vine": (0.82, foot)}.get(kind, (1.0, N * 0.5))
        fit = lambda x, y: (cx + (x - cx) * k, oy + (y - oy) * k)   # nothing may touch the edge of the picture
        items = [(q[0], *fit(q[1], q[2]), q[3], q[4] * k, *q[5:]) for q in items]
        stalks = [(q, [fit(*v) for v in line]) for q, line in stalks]
        items.sort(key=lambda q: q[0])
        im, al, hi = Image.new("RGB", (N, N), tuple(int(v * 255) for v in rgb(plan[0]))), Image.new("L", (N, N), 0), Image.new("L", (N, N), 100)
        d, da, dh = ImageDraw.Draw(im), ImageDraw.Draw(al), ImageDraw.Draw(hi)
        top = max(q[0] for q in items) or 1
        for layer, line in stalks:
            w = max(3, int(7 * S))
            d.line(line, fill=tuple(int(v * 255) for v in rgb("6B7A3C")), width=w)
            da.line(line, fill=255, width=w)
        for s, x, y, a, L, w, belly, own in items:
            co, si = np.cos(a), np.sin(a)
            u = np.linspace(0, 1, 11)
            half = w * L * np.sin(np.pi * u ** (1 / belly if belly < 1 else belly * 0.8)) ** 0.85 * 0.5
            half[0] = half[-1] = 0
            bow = L * 0.05 * np.sin(np.pi * u) * r.uniform(-1, 1)
            pt = lambda k, o: (x + co * L * u[k] - si * (o + bow[k]), y + si * L * u[k] + co * (o + bow[k]))
            base = rgb(own or plan[1][int(np.clip(r.normal(0.4 + 2.5 * s / top, 0.45), 0, 3))]) * r.uniform(0.94, 1.06)
            left, right, mid = ([pt(k, half[k] * q) for k in range(11)] for q in (-1, 1, 0))
            col = lambda k: tuple(int(v) for v in np.clip(base * k * 255, 0, 255))
            sun = 1 if -co - si > 0 else -1      # light falls from the upper left, so one half of each blade is lit
            d.polygon(left + mid[::-1], fill=col(1.10 if sun > 0 else 0.86))
            d.polygon(right + mid[::-1], fill=col(0.86 if sun > 0 else 1.10))
            if L > 90 * S:
                d.line(mid, fill=col(1.34), width=max(2, int(L * 0.016)))
            if L > 220 * S and kind != "bloom_flame":   # side veins only where a leaf is big enough to show them
                for k in range(2, 9, 2):
                    for q in (-0.8, 0.8):
                        d.line([pt(k, 0), pt(min(10, k + 1), half[min(10, k + 1)] * q)], fill=col(1.18), width=max(1, int(3 * S)))
            da.polygon(left + right[::-1], fill=255)
            dh.polygon(left + mid[::-1], fill=150)
            dh.polygon(right + mid[::-1], fill=70)
        t.c = np.asarray(im, "f4") / 255
        t.a = np.asarray(al, "f4") / 255
        t.h = np.asarray(hi, "f4") / 40
    return f


def bark_flaky(t):
    """Narra and old mango: small thick scales of every size that lift at the lower edge, dark red brown below."""
    n = 210
    px, py = t.r.uniform(0, N, n), t.r.uniform(0, N, n)
    wx, wy = t.noise(70) * 9, t.noise(70) * 9
    gy, gx = np.mgrid[0:N, 0:N].astype("f4")
    first, second, who = np.full((N, N), 9e9, "f4"), np.full((N, N), 9e9, "f4"), np.zeros((N, N), int)
    for i in range(n):   # nearest and second nearest scale; scales are taller than wide
        dx = np.abs(gx + wx - px[i]) % N
        dy = np.abs(gy + wy - py[i]) % N
        d = np.hypot(np.minimum(dx, N - dx) * 1.55, np.minimum(dy, N - dy) * 0.85)
        near = d < first
        second = np.where(near, first, np.minimum(second, d))
        who = np.where(near, i, who)
        first = np.where(near, d, first)
    e = second - first + t.noise(9) * 3
    low = ((gy + wy - py[who] + N / 2) % N - N / 2) / 60
    t.mul(1 + t.r.uniform(-1, 1, n)[who] * 0.14)
    t.mix((1 - step(3, 15, e)) * 0.80, "3A2A23")
    t.mix(step(10, 26, e) * step(0.1, 1.0, low) * 0.40, "A88C74")
    t.h += step(2, 20, e) * (3 + 2.5 * np.clip(low + 0.5, 0, 1.5))


def bark_smooth(t):
    """Flame tree, talisay and kalachuchi: tight grey skin, faint rings, pale lichen and small corky dots."""
    ring = t.noise(420, 26)
    t.mul(1 + np.clip(ring, -1.5, 1.5) * 0.028)
    t.mix(step(0.7, 1.7, t.noise(100, 70) + t.noise(16) * 0.35) * 0.45, "C2BCA8", 0.4)
    t.mix(step(1.1, 2.2, t.noise(150, 200)) * 0.35, "7C6E60")
    dots = nd.gaussian_filter(t.r.standard_normal((N, N)).astype("f4"), (2.2, 6), mode="wrap")
    m = step(2.5, 3.2, dots / dots.std())
    t.mix(m * 0.65, "6A5B4E")
    t.h += m * 2 + ring * 0.6


def bark(t):
    """Rain tree bark: long plates that break at staggered cracks. Each plate has its own tone and a lit side."""
    cols = 11
    bend = t.noise(300, 260) * 0.16 + t.noise(60, 80) * 0.05
    u = X * cols + bend
    i = np.floor(u).astype(int) % cols
    row = 5
    v = Y * row + t.r.uniform(0, 1, cols)[i] + t.noise(60, 40) * 0.05
    j = np.floor(v).astype(int) % row
    e = np.minimum(np.minimum(u % 1, 1 - u % 1) / cols, np.minimum(v % 1, 1 - v % 1) / row * 1.5) * N
    t.mul(1 + t.r.uniform(-1, 1, (row, cols))[j, i] * 0.10)
    e = e + t.noise(12, 26) * 1.6
    t.mix((1 - step(2.0, 7.5, e)) * 0.72, "54432F")
    t.h += step(1, 13, e) * 6
    ridge = t.noise(9, 150)
    t.mul(1 + np.clip(ridge, -1.6, 1.6) * 0.045)
    t.h += ridge * 0.7
    t.mix(step(0.9, 2.0, t.noise(110) + t.noise(12) * 0.4) * 0.28, "A9A78C", 0.3)


def liquid(t, turns=5):
    """Seamless marbling: a field that is folded into itself again and again, the way two thick paints flow round each other."""
    y, x = np.mgrid[0:N, 0:N] * (2 * math.pi / N)
    for k in range(1, turns + 1):
        a, b = t.r.uniform(0, 6.28, 2)
        f = 1 + k // 2
        x, y = x + 0.95 / f * np.sin(f * y + a), y + 0.95 / f * np.cos(f * x + b)
    return x, y


def block_wall(t):
    """Raw hollow blocks as a mason lays them, 40 by 20 cm in half bond: rough grey faces, mortar that squeezed out and dried proud in places."""
    r, cols, rows = t.r, 4, 8
    w, h = N // cols, N // rows
    grit = t.noise(5) * 0.5 + t.noise(14) * 0.5
    t.mul(1 + grit * 0.035 + t.noise(190) * 0.03)
    y, x = np.mgrid[0:N, 0:N]
    joint = np.zeros((N, N), "f4")
    for j in range(rows):
        off = (j % 2) * w // 2
        for i in range(cols):
            tone = r.uniform(-0.085, 0.085)
            u = (x - i * w - off) % N
            m = (u < w) & (y // h == j)
            t.c[m] *= 1 + tone + np.array([0.012, 0.0, -0.016]) * r.uniform(-1, 1)
        du = np.minimum((x - off) % w, w - (x - off) % w)
        dv = np.minimum(y % h, h - y % h)
        joint = np.where(y // h == j, np.minimum(du, dv), joint)
    edge = joint + t.noise(24) * 1.5 + t.noise(9) * 0.8
    line = step(8.0, 5.0, edge)
    t.h += step(5.0, 13.0, edge) * 5
    t.mix(line, "A7A198", 1.2)
    blob = step(0.9, 1.7, t.noise(46, 26)) * step(20, 9, joint)      # mortar that ran over the edge and stayed
    t.mix(blob * 0.9, "B4AEA4", 5.5)
    pits = step(1.9, 2.5, t.noise(9)) * (1 - line)
    t.mix(pits * 0.55, "5E5A56", -2.0)
    t.g[:] = 0.1


RIFT = {"sky": ("5CBDFF", 0.75), "cyan": ("16E0F2", 0.15), "violet": ("8E55FF", 0.10)}   # colour and share. There is no black in the rift


def rift_void(t):
    """The rift itself, a thick bright liquid: a sky blue body, folds of bluish cyan and thin currents of violet, in measured shares."""
    x, y = liquid(t)
    a, b = np.sin(x * 2 + y), np.sin(y - x + 1.3) + 0.35 * np.sin(x + 2.1)
    rank = lambda f: (np.argsort(np.argsort(f.ravel(), kind="stable"), kind="stable") / (N * N)).reshape(N, N)
    violet = rank(a)
    cyan = rank(np.where(violet > 0.88, -9.0, b + 0.0001 * a))
    t.c[:] = rgb(RIFT["sky"][0])
    fold = nd.gaussian_filter(np.sin(x * 3 + 0.6 * y), 1.5, mode="wrap")
    t.mul(1 + 0.055 * fold)                                              # thick paint: soft light on every fold, never dark
    t.mix(step(0.55, 1.0, fold) * 0.30, "A9E0FF")
    t.mix(step(1 - RIFT["cyan"][1] - 0.012, 1 - RIFT["cyan"][1] + 0.012, cyan), RIFT["cyan"][0])
    t.mix(step(1 - RIFT["violet"][1] - 0.012, 1 - RIFT["violet"][1] + 0.012, violet), RIFT["violet"][0])


def lerp3(a, b, k):
    return np.asarray(a) * (1 - k[..., None]) + np.asarray(b) * k[..., None]


def rift_aura(t):
    """Light that stands on a seam: clear at the foot, thinner all the way up, gone at the top. Its edge is even, so it never looks like fire."""
    up = np.linspace(1, 0, N)[:, None] * np.ones((1, N))        # 0 at the foot
    x = np.linspace(0, 1, N, endpoint=False)[None] * np.ones((N, 1))
    t.a = 0.62 * step(0, 1, 1 - up) * (1 - up) ** 1.1 * (0.92 + 0.08 * np.sin(2 * math.pi * x))
    t.c[:] = rgb(RIFT["sky"][0])
    near = lambda m, w: step(w / 2 + 0.03, w / 2 - 0.03, np.abs(x - m))
    t.mix(near(0.28, RIFT["cyan"][1]), RIFT["cyan"][0])
    t.mix(near(0.74, RIFT["violet"][1]), RIFT["violet"][0])


# The list --------------------------------------------------------------------
def also(*fs):
    return lambda t: [f(t) for f in fs] and None


SMALL, LARGE = 512, 1024
V = {  # name: (painter, base colour, size on the phone, relief strength)
    "wood": (oiled("7A4C33", "54321F", "8F6143", rings=13, bands=0.035, lines=0.30), "7A4C33", SMALL, 1.0),
    "joinery_plain": (oiled("8E6140", "6B442B", "A17350", rings=12, bands=0.03, lines=0.28), "8E6140", SMALL, 0.9),
    "joinery_worn": (also(oiled("866042", "4E3222", "A98259", rings=20, knots=2), lambda t: runs(t, "5B4736", 8, 0.25)), "866042", SMALL, 1.1),
    "crate": (oiled("B58A56", "7C5631", "D3AB74", rings=15, knots=2, bands=0.06, lines=0.45), "B58A56", SMALL, 1.0),
    "shutter_green": (coated("5F7F67"), "5F7F67", SMALL, 0.8),
    "shutter_blue": (coated("6A8798"), "6A8798", SMALL, 0.8),
    "shutter_cream": (coated("CDBB96"), "CDBB96", SMALL, 0.8),
    "shutter_oxide": (coated("8F4F3D"), "8F4F3D", SMALL, 0.8),
    "tram_green": (coated("4C7059"), "4C7059", SMALL, 0.6),
    "tram_ochre": (coated("D7A443"), "D7A443", SMALL, 0.6),
    "marble": (limestone, "F1EDE4", LARGE, 0.8),
    "stone_lichen": (also(limestone, lambda t: moss(t, 0.07, ("A9A98A", "C6C5A6", "8E9072"), 90), lambda t: runs(t, "A79B80", 10, 0.22)), "EFEADF", SMALL, 0.8),
    "granite": (granite, "938F89", LARGE, 0.9),
    "granite_polished": (also(granite, lambda t: t.mix(np.full((N, N), 0.16, "f4"), "B4AFA6")), "9C978F", SMALL, 0.7),
    "granite_mossy": (also(granite, lambda t: moss(t, 0.10)), "8F8C85", SMALL, 0.9),
    "tuff": (tuff, "B39C74", LARGE, 1.0),
    "tuff_mossy": (also(tuff, lambda t: moss(t, 0.16), lambda t: runs(t, "6E6A50", 8, 0.2)), "A89A7C", SMALL, 1.0),
    "hollow_block": (hollow, "A5A29C", SMALL, 1.0),
    "plaster": (lime(), "E8DCC2", LARGE, 0.7),
    "plaster_worn": (also(lime(), lambda t: runs(t, "BBA98A", 14, 0.22)), "E8DCC2", SMALL, 0.7),
    "plaster_mossy": (also(lime("E2D8BF"), lambda t: runs(t, "9C987A", 14, 0.22), lambda t: moss(t, 0.05)), "E2D8BF", SMALL, 0.7),
    "paint_clean": (rolled(), "DCDDD9", SMALL, 0.6),
    "paint_chalky": (also(rolled("DFDFDA"), lambda t: runs(t, "BDBAB2", 9, 0.2)), "DFDFDA", SMALL, 0.6),
    "paint_stained": (also(rolled("DADAD5"), lambda t: runs(t, "96928A", 16, 0.26)), "DADAD5", SMALL, 0.6),
    "concrete_clean": (cast, "B4B4B2", LARGE, 0.8),
    "concrete_stained": (also(cast, lambda t: runs(t, "7F7D79", 16, 0.28)), "B0B0AE", SMALL, 0.8),
    "asphalt": (asphalt, "716E71", LARGE, 0.8),
    "earth": (earth, "A2845F", LARGE, 1.0),
    "enamel_red": (enamel("B8433A"), "B8433A", SMALL, 0.5),
    "enamel_white": (enamel("E6E3DA", 8), "E6E3DA", SMALL, 0.5),
    "enamel_green": (enamel("6F9088"), "6F9088", SMALL, 0.5),
    "enamel_oxide": (enamel("9C5F54"), "9C5F54", SMALL, 0.5),
    "steel_painted": (enamel("6E8494", 22), "6E8494", SMALL, 0.5),
    "rolap_clean": (enamel("D5D9DB", 10), "D5D9DB", SMALL, 0.5),
    "rolap_scratched": (also(enamel("CBCFD1", 60), lambda t: runs(t, "85868A", 9, 0.24)), "CBCFD1", SMALL, 0.6),
    "plastic_red": (enamel("BD4E43", 26), "BD4E43", SMALL, 0.4),
    "plastic_yellow": (enamel("DDAB45", 26), "DDAB45", SMALL, 0.4),
    "plastic_blue": (enamel("4B79A6", 26), "4B79A6", SMALL, 0.4),
    "glass_dusty": (enamel("4F6A79", 4), "4F6A79", SMALL, 0.3),
    "iron_black": (forged, "45434A", SMALL, 0.8),
    "iron_rust": (also(forged, lambda t: rust(t, 0.22)), "4A464A", SMALL, 0.9),
    "bronze_green": (bronze, "94713A", SMALL, 0.6),
    "silver": (brushed, "C6CDD3", SMALL, 0.5),
    "tin_clean": (yero("B9C0C3"), "B9C0C3", SMALL, 1.0),
    "tin_green": (yero("7E9C8B"), "7E9C8B", SMALL, 1.0),
    "tin_rust": (also(yero("ADB1B1"), lambda t: rust(t, 0.24, size=130)), "ADB1B1", SMALL, 1.0),
    "canvas": (duck("AE4238"), "AE4238", SMALL, 0.8),
    "canvas_ecru": (duck("D9C9A7"), "D9C9A7", SMALL, 0.8),
    "canvas_blue": (duck("6E8DA3"), "6E8DA3", SMALL, 0.8),
    "canvas_stripe": (duck("E2D6BC", "A8483F"), "E2D6BC", SMALL, 0.8),
    "tarp_blue": (trapal("3F78B0"), "3F78B0", SMALL, 0.8),
    "jute": (sacking, "BE9F6E", SMALL, 1.0),
    "capiz": (capiz("EFE3C8"), "EFE3C8", SMALL, 0.8),
    "capiz_amber": (capiz("E9CC92"), "E9CC92", SMALL, 0.8),
    "teja": (clay("B25C3C"), "B25C3C", SMALL, 0.9),
    "teja_new": (clay("C06E4C"), "C06E4C", SMALL, 0.8),
    "tile_white": (glazed, "E4E4DE", SMALL, 0.8),
    "paper": (press(0, NEWS, "E9DFC6", "2E2826", "9E3B2E"), "E9DFC6", SMALL, 0.2),
    "paper_teatro": (press(0, TEATRO, "E8D6B0", "2F2522", "A23A2B"), "E8D6B0", SMALL, 0.2),
    "paper_bodega": (press(0, BODEGA, "DDD9C6", "24384A", "A23A2B"), "DDD9C6", SMALL, 0.2),
    "paper_torn": (press(0, TEATRO[::-1], "CDB98F", "4B3C34", "8A4A3C"), "CDB98F", SMALL, 0.2),
    "paper_room": (press(0, ROOM, "F3EAD2", "20304A", "C23A2C"), "F3EAD2", SMALL, 0.2),
    "paper_liga": (press(0, LIGA, "F2C23E", "1D2F57", "B92F28"), "F2C23E", SMALL, 0.2),
    "paper_job": (press(0, JOB, "BFE0E6", "20262E", "B92F28"), "BFE0E6", SMALL, 0.2),
    "block_wall": (block_wall, "96918B", LARGE, 1.0),
    "rift_void": (rift_void, "5CBDFF", SMALL, 0.1),
    "rift_aura": (rift_aura, "5CBDFF", SMALL, 0.1),
    "bark": (bark, "8B7560", SMALL, 1.2),
    "bark_flaky": (bark_flaky, "6E5243", SMALL, 1.2),
    "bark_smooth": (bark_smooth, "9A9080", SMALL, 0.7),
    "foliage_rain": (foliage("rain"), "3C5A2C", SMALL, 0.6),
    "foliage_flame": (foliage("flame"), "4F7430", SMALL, 0.6),
    "foliage_narra": (foliage("narra"), "45682F", SMALL, 0.8),
    "foliage_talisay": (foliage("talisay"), "4A6E34", SMALL, 0.8),
    "foliage_mango": (foliage("mango"), "33502A", SMALL, 0.8),
    "foliage_bougain": (foliage("bougain"), "9A2F6A", SMALL, 0.6),
    "foliage_vine": (foliage("vine"), "4B7034", SMALL, 0.7),
    "foliage_bloom_flame": (foliage("bloom_flame"), "B4432A", SMALL, 0.6),
    "foliage_bloom_narra": (foliage("bloom_narra"), "C99A2E", SMALL, 0.6),
}


def normal(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength / 2
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength / 2
    n = np.dstack([-dx, dy, np.ones_like(h)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def make(name):
    """Colour, height and shine of one surface as arrays, before saving."""
    fn, base, size, strength = V[name]
    t = Tile(base, 700 + sum(map(ord, name)) * 13)
    fn(t)
    wide = nd.gaussian_filter(t.h, 9, mode="wrap")
    cavity = np.clip((wide - t.h) / 5.0, 0, 1)
    edge = np.clip((t.h - nd.gaussian_filter(t.h, 2.4, mode="wrap")) / 2.4, 0, 1)
    if t.a is None:
        t.c = t.c * (1 - cavity[..., None] * np.array([0.26, 0.31, 0.24])) * (1 + edge[..., None] * np.array([0.14, 0.12, 0.08]))
    orm = np.stack([1 - cavity * 0.55, np.clip(0.5 + t.g + cavity * 0.2 - edge * 0.12, 0, 1), np.zeros((N, N))], 2)
    return np.clip(t.c, 0, 1), orm, normal(t.h, strength), t.a, size


def paint(name):
    c, orm, nrm, alpha, size = make(name)
    to8 = lambda q: Image.fromarray((np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8))
    im = to8(np.dstack([c, alpha]) if alpha is not None else c)
    if size != N:
        im = im.resize((size, size), Image.LANCZOS if alpha is None else Image.BOX)
    im.save(OUT / f"T_V10_{name}_BC.png", optimize=True)
    to8(orm).resize((256, 256), Image.BOX).save(OUT / f"T_V10_{name}_ORM.png", optimize=True)
    n = min(size, 512)
    to8(nrm).resize((n, n), Image.BOX).save(OUT / f"T_V10_{name}_N.png", optimize=True)
    return name


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only")
    a.add_argument("--jobs", type=int, default=4)
    a = a.parse_args()
    names = a.only.split(",") if a.only else list(V)
    unknown = [n for n in names if n not in V]
    if unknown:
        raise SystemExit(f"Unknown surface: {unknown}")
    with ProcessPoolExecutor(a.jobs) as pool:
        print("PAINTED", len(list(pool.map(paint, names))))
    w = 8
    sheet = Image.new("RGB", (w * 240, (len(names) + w - 1) // w * 240), "#445")
    for i, n in enumerate(names):
        im = Image.open(OUT / f"T_V10_{n}_BC.png")
        q = min(im.width, 512)
        im = im.crop((0, 0, q, q)).resize((238, 238), Image.LANCZOS)
        sheet.paste(im, (i % w * 240, i // w * 240), im if im.mode == "RGBA" else None)
    look = HERE.parent / "build/corner/atelier.jpg"
    look.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(look, quality=90)


if __name__ == "__main__":
    main()

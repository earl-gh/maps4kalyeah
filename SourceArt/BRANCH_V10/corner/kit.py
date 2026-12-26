"""Shapes for the V10 finished corner: carved, chamfered and mitred parts with a locked material on each.

Everything is built from the approved footprint. Detail may lean over a lane only above HEAD height.
"""
import contextlib
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build_greybox as G  # noqa: E402  (runs inside Blender)

G.COVERS = list(G.SPEC["covers"])   # every prop with its place. The build takes finished props out of SPEC, so ask this list what stands somewhere
from mathutils import Vector  # noqa: E402
from mathutils.geometry import tessellate_polygon  # noqa: E402

DATA = json.loads((HERE / "material_cards.json").read_text(encoding="utf-8"))
HEAD = 2.6
parts = {}   # (piece@house, material) -> (verts, faces)
groups = {}  # same key -> one number per face: faces of one stone or board share it
_card = None
zone = ""     # the house being built, so each can have its own lime wash
_stone = 0


class CardError(ValueError):
    """A piece uses a material that its card does not allow."""


def piece(name):
    global _card
    if name not in DATA["cards"]:
        raise CardError(f"No material card for '{name}'")
    _card = name


def stone():
    """Start a new stone, board or tile: it gets its own tone and its own place on the texture."""
    global _stone
    _stone += not _whole


_whole = False


@contextlib.contextmanager
def whole():
    """Everything made inside is one piece: the clean-up keeps or drops it together, so nothing is left hanging without its legs."""
    global _whole
    stone()
    _whole = True
    try:
        yield
    finally:
        _whole = False


def put(material, verts, faces):
    if material not in DATA["cards"][_card]["allow"]:
        raise CardError(f"'{material}' is not on the card of '{_card}'")
    key = (f"{_card}@{zone}" if zone else _card, material)
    v, f = parts.setdefault(key, ([], []))
    groups.setdefault(key, []).extend([_stone] * len(faces))
    n = len(v)
    v.extend(tuple(p) for p in verts)
    f.extend(tuple(i + n for i in q) for q in faces)


def face(material, pts, hint):
    """One polygon turned to look along hint."""
    n = Vector((0, 0, 0))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n += Vector(a).cross(Vector(b))
    put(material, pts if n.dot(Vector(hint)) >= 0 else pts[::-1], [tuple(range(len(pts)))])


LAMPS = []  # every lit lamp: place (x, y, z), colour, reach, strength. Unity bakes its pool of light.


class Wall(G.Frame):
    """Local axes on a wall: u along, y up, d outward."""

    def p(self, u, y, d):
        x, z = self.at(u, d)
        return (x, z, y)

    def dir(self, u, y, d):
        return (self.u[0] * u + self.n[0] * d, self.u[1] * u + self.n[1] * d, y)

    def slab(self, m, line, d0, d1, c=0.02, back=False):
        """A flat stone or board of any outline in (u, y), with a chamfered front edge."""
        stone()
        cu, cy = sum(q[0] for q in line) / len(line), sum(q[1] for q in line) / len(line)
        if c and min(max(q[0] for q in line) - min(q[0] for q in line), max(q[1] for q in line) - min(q[1] for q in line)) < 0.075:
            c = 0   # on a strip thinner than a hand a bevel is less than one pixel from two metres
        if c:
            size = max(max(abs(q[0] - cu), abs(q[1] - cy)) for q in line)
            inner = inset(line, min(c, size * 0.4))
        else:
            inner = line
        n = len(line)
        s = 1 if d1 >= d0 else -1
        face(m, [self.p(*q, d1) for q in inner], self.dir(0, 0, s))
        edge = d1 - s * min(c, abs(d1 - d0) * 0.6)
        for i in range(n):
            a, b, a2, b2 = line[i], line[(i + 1) % n], inner[i], inner[(i + 1) % n]
            mu, my = (a[0] + b[0]) / 2 - cu, (a[1] + b[1]) / 2 - cy
            e = (b[1] - a[1], -(b[0] - a[0]))
            if e[0] * mu + e[1] * my < 0:
                e = (-e[0], -e[1])
            face(m, [self.p(*a, d0), self.p(*b, d0), self.p(*b, edge), self.p(*a, edge)], self.dir(e[0], e[1], 0))
            if c:
                k = math.hypot(*e) or 1
                face(m, [self.p(*a, edge), self.p(*b, edge), self.p(*b2, d1), self.p(*a2, d1)], self.dir(e[0] / k, e[1] / k, s))
        if back:
            face(m, [self.p(*q, d0) for q in line], self.dir(0, 0, -s))

    def block(self, m, u0, u1, y0, y1, d0, d1, c=0.02, back=False):
        self.slab(m, [(u0, y0), (u1, y0), (u1, y1), (u0, y1)], d0, d1, c, back)

    def run(self, m, u0, u1, profile):
        """Sweep a (d, y) profile along the wall, closed at both ends."""
        stone()
        a, b = [self.p(u0, y, d) for d, y in profile], [self.p(u1, y, d) for d, y in profile]
        cd, cy = sum(q[0] for q in profile) / len(profile), sum(q[1] for q in profile) / len(profile)
        n = len(profile)
        for i in range(n):
            j = (i + 1) % n
            e = (profile[j][1] - profile[i][1], -(profile[j][0] - profile[i][0]))
            turn = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(profile, profile[1:] + profile[:1]))
            e = e if turn > 0 else (-e[0], -e[1])
            face(m, [a[i], a[j], b[j], b[i]], self.dir(0, e[1], e[0]))
        face(m, a, self.dir(-1, 0, 0))
        face(m, b, self.dir(1, 0, 0))

    def panel(self, m, line, holes, d):
        """A flat wall face with openings cut through it."""
        loops = [[Vector((u, y, 0)) for u, y in q] for q in [line] + holes]
        flat = [q for loop in [line] + holes for q in loop]
        for t in tessellate_polygon(loops):
            face(m, [self.p(*flat[i], d) for i in t], self.dir(0, 0, 1))

    def strip(self, m, u0, u1, y0, y1, d):
        """Face-on batten for thin bars whose sides nobody can see on a phone."""
        face(m, [self.p(u0, y0, d), self.p(u1, y0, d), self.p(u1, y1, d), self.p(u0, y1, d)], self.dir(0, 0, 1))

    def reveal(self, m, line, d0, d1, closed=True):
        """The thickness of the wall around an opening, looking inward."""
        cu, cy = sum(q[0] for q in line) / len(line), sum(q[1] for q in line) / len(line)
        for i in range(len(line) if closed else len(line) - 1):
            a, b = line[i], line[(i + 1) % len(line)]
            hint = (cu - (a[0] + b[0]) / 2, cy - (a[1] + b[1]) / 2)
            face(m, [self.p(*a, d0), self.p(*b, d0), self.p(*b, d1), self.p(*a, d1)], self.dir(*hint, 0))

    def bar(self, m, a, b, r, sides=6):
        tube(m, self.p(*a), self.p(*b), r, sides)


def inset(line, c):
    """Move every edge of an outline inward by c."""
    turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(line, line[1:] + line[:1]))
    return G.offset(line, [-c] * len(line)) if turn > 0 else G.offset(line[::-1], [-c] * len(line))[::-1]


def tube(m, a, b, r, sides=6, r2=None):
    stone()
    sides = max(sides, 10 if r >= 0.04 and _card != "vista" else sides)
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    s = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized()
    t = ax.cross(s)
    r2 = r if r2 is None else r2
    ring = lambda c, q: [c + (s * math.cos(2 * math.pi * i / sides) + t * math.sin(2 * math.pi * i / sides)) * q for i in range(sides)]
    p, q = ring(a, r), ring(b, r2)
    for i in range(sides):
        j = (i + 1) % sides
        face(m, [p[i], p[j], q[j], q[i]], (p[i] + p[j] + q[i] + q[j]) / 4 - (a + b) / 2 - ax * ((p[i] + p[j] + q[i] + q[j]) / 4 - (a + b) / 2).dot(ax))
    face(m, p, -ax)
    face(m, q, ax)


def turned(m, ctr, profile, n=8, shape=None, cap=True):
    """A lathe whose radius may ripple: shape(angle, step, r) returns the carved radius."""
    stone()
    if not shape and _card != "vista":  # round things are round: about one side every 12 cm, never fewer than 10
        n = max(n, min(40, max(7 if max(q[0] for q in profile) < 0.05 else 10, round(52 * max(q[0] for q in profile)))))
    v = []
    for k, (r, h) in enumerate(profile):
        for i in range(n):
            a = 2 * math.pi * i / n
            q = shape(a, k, r) if shape else (r, h)
            rr, hh = q if isinstance(q, tuple) else (q, h)
            v.append((ctr[0] + rr * math.cos(a), ctr[1] + rr * math.sin(a), hh))
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(profile) - 1) for i in range(n)]
    if cap:
        f.append(tuple(range((len(profile) - 1) * n, len(profile) * n)))
    if profile[-1][1] < profile[0][1]:   # drawn from the top down: its faces would look inward and the clean-up would take them for buried
        f = [q[::-1] for q in f]
    put(m, v, f)


def prism(m, poly, y0, y1, c=0.0):
    stone()
    p = G.ccw(poly)
    n = len(p)
    q = G.offset(p, [-c] * n) if c else p
    v = [(x, z, y0) for x, z in p] + [(x, z, y1 - c) for x, z in p] + [(x, z, y1) for x, z in q]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(2 if c else 1) for i in range(n)]
    f.append(tuple(range(2 * n, 3 * n)) if c else tuple(range(n, 2 * n)))
    f.append(tuple(range(n))[::-1])
    put(m, v, f)


def band(m, poly, flags, profile):
    """A moulding (d, y) carried round the exposed edges of a block with true mitred corners, bottom to top."""
    # On a wall towards a neighbour the moulding ends 6 mm before the wall: in one plane with it, the two would flicker
    loops = [[(x, z, y) for x, z in G.offset(poly, [d if f else 0.006 for f in flags])] for d, y in profile]
    n = len(poly)
    v = [p for q in loops for p in q]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
         for k in range(len(loops) - 1) for i in range(n) if flags[i] or flags[i - 1] or flags[(i + 1) % n]]
    put(m, v, f)


def arch_line(u0, u1, y0, y1, rise=None, steps=18):
    """Outline of an opening, counter-clockwise from the lower left. rise is the height of the curved head."""
    r = (u1 - u0) / 2
    rise = r if rise is None else rise
    m, s = (u0 + u1) / 2, y1 - rise
    return [(u0, y0), (u1, y0)] + [(m + r * math.cos(math.pi * k / steps), s + rise * math.sin(math.pi * k / steps)) for k in range(steps + 1)]


def surround(w, u0, u1, y0, y1, rise, rng, width=0.24, d=0.07, m="stone", stones=9):
    """Dressed stones round an arched opening: long and short jambs, wedges and a proud keystone."""
    r, c, s = (u1 - u0) / 2, (u0 + u1) / 2, y1 - rise
    n = max(3, round((s - y0) / 0.38))
    for side in (-1, 1):
        for k in range(n):
            a, b = y0 + (s - y0) * k / n, y0 + (s - y0) * (k + 1) / n
            q = width * (1.35 if k % 2 == 0 else 0.95) + rng.uniform(0, 0.03)
            e = c + side * r
            w.block(m, min(e, e + side * q), max(e, e + side * q), a + 0.008, b - 0.008, -0.02, d + rng.uniform(-0.012, 0.012), 0.022)
    for k in range(stones):
        a0, a1 = math.pi * k / stones + 0.012, math.pi * (k + 1) / stones - 0.012
        key = k == stones // 2
        q = width * (1.45 if key else 1.0)
        pt = lambda a, e: (c + (r + e) * math.cos(a), s + (rise + e) * math.sin(a))
        am = (a0 + a1) / 2
        line = [pt(a0, 0), pt(a0, q), pt(am, q), pt(a1, q), pt(a1, 0), pt(am, 0)]
        w.slab(m, line, -0.02, d + (0.06 if key else rng.uniform(-0.01, 0.012)), 0.022)


def plank_door(w, line, d, rng, straps=True):
    """Heavy double doors that fill an arched outline: planks, rails, iron straps and studs."""
    u0, u1 = min(q[0] for q in line), max(q[0] for q in line)
    y0, y1 = min(q[1] for q in line), max(q[1] for q in line)
    head = lambda u: max(top_at(line, u) - 0.03, y0 + 0.4)
    n = max(4, round((u1 - u0) / 0.23))
    w.panel("joinery", line, [], d - 0.03)   # ledgers behind the planks: the wall must not shine through the gaps
    for k in range(n):
        a, b = u0 + (u1 - u0) * k / n + 0.008, u0 + (u1 - u0) * (k + 1) / n - 0.008
        w.slab("joinery", [(a, y0 + 0.03), (b, y0 + 0.03), (b, head(b)), (a, head(a))], d - 0.05, d + rng.uniform(-0.008, 0.008), 0.014)
    mid = (u0 + u1) / 2
    w.block("joinery", mid - 0.05, mid + 0.05, y0 + 0.03, head(mid), d, d + 0.06, 0.02)
    if straps:
        for y in (y0 + 0.38, y0 + (y1 - y0) * 0.56):
            for a, b in ((u0 + 0.03, mid - 0.09), (mid + 0.09, u1 - 0.03)):
                w.block("joinery", a, b, y - 0.09, y + 0.09, d, d + 0.045, 0.015)
                w.block("iron", a, a + (b - a) * 0.82, y - 0.028, y + 0.028, d + 0.045, d + 0.06, 0.006)
                for q in range(3):
                    x = a + (b - a) * (0.15 + 0.3 * q)
                    turned_out(w, "iron", x, y, d + 0.055, 0.03, 0.03)
        for s in (-1, 1):
            turned_out(w, "iron", mid + s * 0.17, y0 + 1.02, d + 0.02, 0.05, 0.05)


def turned_out(w, m, u, y, d, r, h, n=6):
    """A small round stud that sticks out of a wall."""
    n = max(n, 20 if r > 0.09 else n)
    base = [w.p(u + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), d) for i in range(n)]
    top = [w.p(u + r * 0.5 * math.cos(2 * math.pi * i / n), y + r * 0.5 * math.sin(2 * math.pi * i / n), d + h) for i in range(n)]
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        face(m, [base[i], base[(i + 1) % n], top[(i + 1) % n], top[i]], w.dir(math.cos(a), math.sin(a), 0.5))
    face(m, top, w.dir(0, 0, 1))


def top_at(line, u):
    """Height of an outline's upper edge at u."""
    best = 0
    for a, b in zip(line, line[1:] + line[:1]):
        lo, hi = min(a[0], b[0]), max(a[0], b[0])
        if lo - 1e-6 <= u <= hi + 1e-6 and hi - lo > 1e-6:
            best = max(best, a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0]))
    return best


def grille(w, u0, u1, y0, line, d, belly=0.0):
    """Wrought iron reja. The belly stays inside the stone frame below head height."""
    n = max(4, round((u1 - u0) / 0.17))
    y1 = max(q[1] for q in line)
    for k in range(n):  # each bar stops at the curved head
        u = u0 + (u1 - u0) * (k + 0.5) / n
        w.bar("iron", (u, y0, d + belly), (u, top_at(line, u), d + belly), 0.016, 5)
    for t in (0.13, 0.48, 0.80):
        y = y0 + (y1 - y0) * t
        w.block("iron", u0, u1, y - 0.018, y + 0.018, d + belly - 0.012, d + belly + 0.022, 0)
    y = y0 + (y1 - y0) * 0.64  # forged crosses between two rails keep it from reading as a jail
    for k in range(1, n):
        u = u0 + (u1 - u0) * k / n
        w.slab("iron", [(u + 0.05, y), (u, y + 0.075), (u - 0.05, y), (u, y - 0.075)], d + belly - 0.008, d + belly + 0.012, 0)


# Letters: drawn by hand as wedge-serif strokes for this map, no font file. Units: cap height 1.
STROKES = {
    "I": (0.42, [((0.21, 0), (0.21, 1), 0.2)], [(0.21, 0), (0.21, 1)]),
    "M": (1.02, [((0.14, 0), (0.16, 1), 0.12), ((0.18, 1), (0.51, 0.12), 0.2), ((0.51, 0.12), (0.84, 1), 0.1), ((0.86, 1), (0.88, 0), 0.2)], [(0.14, 0), (0.88, 0), (0.12, 1), (0.9, 1)]),
    "P": (0.72, [((0.2, 0), (0.2, 1), 0.2), "bowl"], [(0.2, 0)]),
    "R": (0.80, [((0.2, 0), (0.2, 1), 0.2), "bowl", ((0.36, 0.48), (0.68, 0.03), 0.19)], [(0.2, 0), (0.68, 0)]),
    "E": (0.68, [((0.2, 0), (0.2, 1), 0.2), ((0.2, 0.94), (0.6, 0.94), 0.12), ((0.2, 0.52), (0.5, 0.52), 0.11), ((0.2, 0.06), (0.63, 0.06), 0.12),
                 ((0.58, 0.99), (0.58, 0.76), 0.07), ((0.49, 0.64), (0.49, 0.4), 0.06), ((0.6, 0.01), (0.6, 0.27), 0.07)], []),
    "N": (0.86, [((0.16, 0), (0.16, 1), 0.12), ((0.18, 0.98), (0.7, 0.04), 0.21), ((0.71, 0), (0.71, 1), 0.12)], [(0.16, 0), (0.12, 1), (0.71, 1)]),
    "T": (0.76, [((0.38, 0), (0.38, 1), 0.2), ((0.05, 0.94), (0.71, 0.94), 0.12), ((0.08, 0.99), (0.08, 0.74), 0.07), ((0.68, 0.99), (0.68, 0.74), 0.07)], [(0.38, 0)]),
    "A": (0.86, [((0.13, 0), (0.43, 1), 0.11), ((0.43, 1), (0.73, 0), 0.21), ((0.24, 0.32), (0.6, 0.32), 0.09)], [(0.13, 0), (0.73, 0)]),
}


def letters(w, text, u, y, h, d, gap=0.13, m="gilt"):
    """Carve raised letters. Each stroke has a ridge, so it catches light like a chisel cut."""
    for ch in text:
        width, strokes, serifs = STROKES[ch]
        at = lambda q: (u + q[0] * h, y + q[1] * h)
        for s in strokes:
            if s == "bowl":
                ring_out(w, m, u + 0.34 * h, y + 0.725 * h, 0.275 * h, 0.11 * h, 0.2 * h, d)
                continue
            (a, b, t) = s
            ridge(w, m, at(a), at(b), t * h, d)
        for q in serifs:
            a, b = at((q[0] - 0.19, abs(q[1] - 0.035))), at((q[0] + 0.19, abs(q[1] - 0.035)))
            ridge(w, m, a, b, 0.075 * h, d)
        u += (width + gap) * h
    return u


def text_width(text, h, gap=0.13):
    return sum((STROKES[c][0] + gap) * h for c in text) - gap * h


def ridge(w, m, a, b, t, d, proud=0.035):
    k = math.dist(a, b)
    nx, ny = -(b[1] - a[1]) / k * t / 2, (b[0] - a[0]) / k * t / 2
    base = [(a[0] + nx, a[1] + ny), (a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny), (b[0] + nx, b[1] + ny)]
    lift = d + proud
    for i in (0, 2):  # the two long flanks meet on the ridge
        p, q = base[i], base[i + 1]
        o = base[(i + 2) % 4], base[(i + 3) % 4]
    A, B = w.p(*a, lift + 0.022), w.p(*b, lift + 0.022)
    f = [w.p(*q, lift) for q in base]
    r = [w.p(*q, d - 0.01) for q in base]
    side = w.dir(nx / (t / 2), ny / (t / 2), 0.6)
    face(m, [f[0], A, B, f[3]], side)
    face(m, [f[1], A, B, f[2]], w.dir(-nx / (t / 2), -ny / (t / 2), 0.6))
    along = ((b[0] - a[0]) / k, (b[1] - a[1]) / k)
    face(m, [f[0], f[1], A], w.dir(-along[0], -along[1], 0.4))
    face(m, [f[3], f[2], B], w.dir(along[0], along[1], 0.4))
    hints = [(-along[0], -along[1]), (-nx, -ny), along, (nx, ny)]
    for i in range(4):
        j = (i + 1) % 4
        face(m, [r[i], r[j], f[j], f[i]], w.dir(*hints[i], 0))


def ring_out(w, m, u, y, r, thin, thick, d, proud=0.035, n=10):
    """The round bowl of P and R: thin where it joins the stem, thick at the side."""
    pts = []
    for k in range(n + 1):
        a = math.pi / 2 - math.pi * k / n
        t = thin + (thick - thin) * math.cos(a) ** 2
        c, s = math.cos(a), math.sin(a)
        pts.append(((u + r * c * 1.05, y + r * s), (u + (r - t / 2) * c * 1.05, y + (r - t / 2) * s), (u + (r - t) * c * 1.05, y + (r - t) * s), (c, s)))
    pts = [((u - 0.14 * r / 0.275, p[0][1]), (u - 0.14 * r / 0.275, p[1][1]), (u - 0.14 * r / 0.275, p[2][1]), p[3]) for p in pts[:1]] + pts \
        + [((u - 0.14 * r / 0.275, p[0][1]), (u - 0.14 * r / 0.275, p[1][1]), (u - 0.14 * r / 0.275, p[2][1]), p[3]) for p in pts[-1:]]
    for p, q in zip(pts, pts[1:]):
        c, s = (p[3][0] + q[3][0]) / 2, (p[3][1] + q[3][1]) / 2
        L = d + proud
        face(m, [w.p(*p[0], L), w.p(*q[0], L), w.p(*q[1], L + 0.022), w.p(*p[1], L + 0.022)], w.dir(c, s, 0.6))
        face(m, [w.p(*p[2], L), w.p(*q[2], L), w.p(*q[1], L + 0.022), w.p(*p[1], L + 0.022)], w.dir(-c, -s, 0.6))
        face(m, [w.p(*p[0], d), w.p(*q[0], d), w.p(*q[0], L), w.p(*p[0], L)], w.dir(c, s, 0))
        face(m, [w.p(*p[2], d), w.p(*q[2], d), w.p(*q[2], L), w.p(*p[2], L)], w.dir(-c, -s, 0))


def teja_roof(poly, y, rise, sides, step=0.34, rafters=None):
    """A hipped roof of barrel tiles: every row runs from eave to ridge and is laid by course."""
    p = G.offset(G.ccw(poly), sides)
    n = len(p)
    cx, cz = sum(q[0] for q in p) / n, sum(q[1] for q in p) / n
    k = max(range(n), key=lambda i: math.dist(p[i], p[(i + 1) % n]))
    a, b = p[k], p[(k + 1) % n]
    L = math.dist(a, b)
    ax, az = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    along = [(q[0] - cx) * ax + (q[1] - cz) * az for q in p]
    across = [-(q[0] - cx) * az + (q[1] - cz) * ax for q in p]
    if max(across) - min(across) > max(along) - min(along):
        ax, az = -az, ax
        along, across = across, [-v for v in along]
    half, mid = (max(across) - min(across)) / 2, (max(across) + min(across)) / 2
    lo, hi = min(along) + half * 0.9, max(along) - half * 0.9
    if lo > hi:
        lo = hi = (min(along) + max(along)) / 2
    top = []
    for v in along:
        s = min(max(v, lo), hi)
        top.append((cx + ax * s - az * mid, cz + az * s + ax * mid))
    yt = y + rise
    put("hardwood", [(q[0], q[1], y - 0.1) for q in p] + [(q[0], q[1], y + 0.02) for q in p],
        [tuple(range(n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    rng = random.Random(int(abs(cx * 31 + cz * 17)))
    for i in range(n):
        A, B, C, D = Vector(p[i]), Vector(p[(i + 1) % n]), Vector(top[(i + 1) % n]), Vector(top[i])
        quad = [(*A, y + 0.02), (*B, y + 0.02), (*C, yt), (*D, yt)]
        if (C - D).length < 0.02:
            quad = quad[:3]
        face("teja", quad, (0, 0, 1))
        e = (B - A).length
        if e < 0.5 or sides[i] < 0.2:
            continue
        t = (B - A) / e
        inn = Vector((-t.y, t.x))
        rows = max(2, round(e / step))
        for r in range(rows):
            o = A + t * (e * (r + 0.5) / rows)
            end = None
            for P, Q, yp, yq in ((A, D, y, yt), (D, C, yt, yt), (C, B, yt, y)):
                s = Q - P
                det = inn.x * -s.y + inn.y * s.x
                if abs(det) < 1e-6:
                    continue
                w = P - o
                h = (w.x * -s.y + w.y * s.x) / det
                g = (inn.x * w.y - inn.y * w.x) / det
                if h > 0.02 and -0.001 <= g <= 1.001 and (end is None or h < end[0]):
                    end = (h, yp + (yq - yp) * g)
            if not end or end[0] < 0.35:
                continue
            barrel(o - inn * 0.07, y + 0.02, o + inn * end[0], end[1] + 0.02, t, e / rows * 0.36, rng)
        if rafters:
            for r in range(max(2, round(e / 0.62))):
                o = A + t * (e * (r + 0.5) / max(2, round(e / 0.62)))
                f = Wall(tuple(o), tuple(o + inn), outward=(t.x, t.y))
                f.run("hardwood", 0.05, max(sides[i], 0.3), [(-0.05, y - 0.24), (0.05, y - 0.24), (0.05, y - 0.1), (-0.05, y - 0.1)])
    for i in range(n):  # hips and ridge
        if math.dist(p[i], top[i]) > 0.5:
            tube("teja", (*p[i], y + 0.06), (*top[i], yt + 0.05), 0.13, 6)
    ends = [(cx + ax * s - az * mid, cz + az * s + ax * mid) for s in (lo, hi)]
    if hi - lo > 0.4:
        tube("teja", (*ends[0], yt + 0.06), (*ends[1], yt + 0.06), 0.16, 6)


def barrel(o, y0, e, y1, t, r, rng):
    """One row of overlapping half-round tiles."""
    L = (e - o).length
    n = max(1, round(L / 0.62))
    up = Vector((0, 0, 1))
    for k in range(n):
        a, b = k / n, (k + 1) / n
        p, q = o.lerp(e, a), o.lerp(e, b)
        ya, yb = y0 + (y1 - y0) * a, y0 + (y1 - y0) * b
        stone()
        j = rng.uniform(-0.012, 0.012)
        rows = []
        for (c, h, rad) in ((p, ya + 0.03, r * 1.12), (q, yb, r * 0.92)):
            rows.append([Vector((c.x + t.x * (rad * math.cos(s) + j), c.y + t.y * (rad * math.cos(s) + j), h + rad * 0.85 * math.sin(s)))
                         for s in (0, math.pi / 3, 2 * math.pi / 3, math.pi)])
        for i in range(3):
            s = math.pi / 3 * (i + 0.5)
            face("teja", [rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]], (t.x * math.cos(s), t.y * math.cos(s), math.sin(s)))
        d = (o - e).normalized()
        face("teja", rows[0], (d.x, d.y, 0))


def triangles():
    return {k: sum(len(f) - 2 for f in fs) for k, (_, fs) in parts.items()}

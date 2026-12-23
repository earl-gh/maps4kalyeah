"""Build the greybox in Blender from layout.json.

Run: blender -b --factory-startup -P build_greybox.py
Writes build/greybox.blend. Landmarks of this map belong in landmarks.py.
Everything is shape only: grey values separate era, cover and landmark, no final art.
"""
import math
import random
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import landmarks  # noqa: E402
import layout_core as lc  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "build"
SPEC = lc.load()

# Grey values, dark to light. The names are material groups, not final materials.
GREY = {"ground": 0.30, "walk": 0.40, "track": 0.16, "water": 0.10, "stone": 0.55, "plaster": 0.68, "wood": 0.20,
        "capiz": 0.80, "tile": 0.34, "concrete": 0.50, "panel": 0.40, "dark": 0.08, "steel": 0.24, "canopy": 0.30,
        "cover": 0.62, "hero": 0.74, "leaf": 0.26, "far": 0.60, "sign": 0.74}
parts = {}
solid_steps = True  # whole blocks for collision; the finished art draws its own steps without buried faces


# Mesh helpers ----------------------------------------------------------------
def put(group, verts, faces):
    v, f = parts.setdefault(group, ([], []))
    n = len(v)
    v.extend(verts)
    f.extend(tuple(i + n for i in face) for face in faces)


def area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def ccw(poly):
    poly = [tuple(p) for p in poly]
    return poly if area(poly) > 0 else poly[::-1]


def prism(group, poly, y0, y1, bottom=False, top_poly=None):
    p = ccw(poly)
    q = ccw(top_poly) if top_poly else p
    n = len(p)
    v = [(x, z, y0) for x, z in p] + [(x, z, y1) for x, z in q]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))]
    if bottom:
        f.append(tuple(range(n))[::-1])
    put(group, v, f)


def rect(center, size, yaw=0.0):
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    return [(center[0] + u * size[0] / 2 * c + v * size[1] / 2 * s, center[1] - u * size[0] / 2 * s + v * size[1] / 2 * c)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def ring(center, r, n=16, turn=0.5):
    return [(center[0] + r * math.cos(2 * math.pi * (i + turn) / n), center[1] + r * math.sin(2 * math.pi * (i + turn) / n)) for i in range(n)]


def lathe(group, center, profile, n=16):
    """profile: list of (radius, height) from bottom to top."""
    v = [(x, z, h) for r, h in profile for x, z in ring(center, max(r, 0.01), n)]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(profile) - 1) for i in range(n)]
    f.append(tuple(range((len(profile) - 1) * n, len(profile) * n)))
    put(group, v, f)


class Frame:
    """Local axes: u along a wall, d outward from it, y up."""

    def __init__(self, a, b, outward=None):
        self.a = a
        self.len = math.dist(a, b)
        self.u = ((b[0] - a[0]) / self.len, (b[1] - a[1]) / self.len)
        self.n = outward or (self.u[1], -self.u[0])

    def at(self, u, d):
        return (self.a[0] + self.u[0] * u + self.n[0] * d, self.a[1] + self.u[1] * u + self.n[1] * d)

    def box(self, group, u0, u1, y0, y1, d0, d1):
        prism(group, [self.at(u0, d0), self.at(u1, d0), self.at(u1, d1), self.at(u0, d1)], y0, y1, bottom=True)

    def wedge(self, group, u0, u1, y_in, y_out, d0, d1, thick=0.06):
        """A sloping sheet, for awnings and eaves."""
        p = [self.at(u0, d0), self.at(u1, d0), self.at(u1, d1), self.at(u0, d1)]
        h = [y_in, y_in, y_out, y_out]
        v = [(x, z, y) for (x, z), y in zip(p, h)] + [(x, z, y + thick) for (x, z), y in zip(p, h)]
        put(group, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def arch(self, group, u0, u1, y0, y1, d0, d1, steps=8):
        """A filled round-headed panel."""
        r = (u1 - u0) / 2
        m = (u0 + u1) / 2
        spring = max(y1 - r, y0)
        rise = y1 - spring
        line = [(u0, y0), (u1, y0)] + [(m + r * math.cos(math.pi * k / steps), spring + rise * math.sin(math.pi * k / steps)) for k in range(steps + 1)]
        n = len(line)
        v = [(*self.at(u, d1), y) for u, y in line] + [(*self.at(u, d0), y) for u, y in line]
        put(group, v, [tuple(range(n))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)])


def inside(p, poly):
    r = False
    for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
        if (az > p[1]) != (bz > p[1]) and p[0] < (bx - ax) * (p[1] - az) / (bz - az) + ax:
            r = not r
    return r


def offset(poly, dist):
    """Move each edge outward by its own distance and rejoin the corners."""
    n = len(poly)
    lines = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        k = math.dist(a, b)
        nx, nz = (b[1] - a[1]) / k, -(b[0] - a[0]) / k
        lines.append(((a[0] + nx * dist[i], a[1] + nz * dist[i]), ((b[0] - a[0]) / k, (b[1] - a[1]) / k)))
    out = []
    for i in range(n):
        (p, d), (q, e) = lines[i - 1], lines[i]
        det = d[0] * e[1] - d[1] * e[0]
        if abs(det) < 0.05:
            out.append(q)
        else:
            t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / det
            out.append((p[0] + d[0] * t, p[1] + d[1] * t))
    return out


BLOCKS = [(b["id"], ccw(b["poly"]), b.get("base", 0), b["top"]) for b in SPEC["buildings"] if not b.get("clip")]
X0, X1, Z0, Z1 = SPEC["bounds"]


def exposed(poly, me):
    """Which edges face open ground, judged at three points along each edge."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        k = max(math.dist(a, b), 0.01)
        nx, nz = (b[1] - a[1]) / k, -(b[0] - a[0]) / k
        free = 0
        for t in (0.2, 0.5, 0.8):
            p = (a[0] + (b[0] - a[0]) * t + nx * 0.35, a[1] + (b[1] - a[1]) * t + nz * 0.35)
            if X0 + 1 < p[0] < X1 - 1 and Z0 + 1 < p[1] < Z1 - 1 and not any(i != me and base < 1 and inside(p, q) for i, q, base, _ in BLOCKS):
                free += 1
        out.append(free >= 2)
    return out


def hip_roof(poly, y, rise, group="tile", eave=0.75, sides=None):
    p = offset(ccw(poly), sides or [eave] * len(poly))
    # Ridge along the longest axis of the block.
    cx, cz = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
    k = max(range(len(p)), key=lambda i: math.dist(p[i], p[(i + 1) % len(p)]))
    a, b = p[k], p[(k + 1) % len(p)]
    L = math.dist(a, b)
    ax, az = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    along = [(q[0] - cx) * ax + (q[1] - cz) * az for q in p]
    across = [-(q[0] - cx) * az + (q[1] - cz) * ax for q in p]
    if max(across) - min(across) > max(along) - min(along):
        ax, az = -az, ax
        along, across = across, [-v for v in along]
    half = (max(across) - min(across)) / 2
    mid = (max(across) + min(across)) / 2
    lo, hi = min(along) + half * 0.9, max(along) - half * 0.9
    if lo > hi:
        lo = hi = (min(along) + max(along)) / 2
    n = len(p)
    top = []
    for v in along:
        s = min(max(v, lo), hi)
        top.append((cx + ax * s - az * mid, cz + az * s + ax * mid, y + 0.18 + rise))
    base = [(q[0], q[1], y) for q in p]
    lip = [(q[0], q[1], y + 0.18) for q in p]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)]
    faces.append(tuple(range(n))[::-1])
    put(group, base + lip + top, faces)


# Buildings -------------------------------------------------------------------
def bays(length, want, rng):
    n = max(1, round(length / want))
    w = [rng.uniform(0.85, 1.15) for _ in range(n)]
    s = sum(w)
    at, out = 0, []
    for k in w:
        out.append((at, at + k / s * length))
        at += k / s * length
    return out


def house(b, rng):
    """Bahay na bato: heavy stone ground floor, timber floor above that leans out over the street."""
    poly, top, base = ccw(b["poly"]), b["top"], b.get("base", 0)
    face = exposed(poly, b["id"])
    sill = min(4.2 if top > 9 else 3.6, top - 1.0)
    jut = rng.choice([0.55, 0.7, 0.85]) if top > 6 else 0.35
    prism("plaster", poly, base, sill)
    upper = offset(poly, [jut if f else 0 for f in face])
    prism("wood", upper, sill, top, bottom=True)
    prism("plaster", offset(poly, [jut + 0.1 if f else 0 for f in face]), sill - 0.05, sill + 0.22, bottom=True)
    if b.get("roof") == "hip":
        hip_roof(upper, top, rng.uniform(1.7, 2.6), sides=[0.8 if f else 0.1 for f in face])
    else:
        prism("tile", offset(upper, [0.25 if f else 0 for f in face]), top, top + 0.22, bottom=True)
    n = len(poly)
    for i in range(n):
        if not face[i]:
            continue
        lower = Frame(poly[i], poly[(i + 1) % n])
        lower.box("stone", 0, lower.len, base, 0.55, 0, 0.09)
        cells = bays(lower.len, 3.6, rng)
        for k, (u0, u1) in enumerate(cells):
            w = u1 - u0
            lower.box("stone", u0 - 0.16, u0 + 0.16, base, sill, 0, 0.13)
            if w < 1.7:
                continue
            m, door = (u0 + u1) / 2, (k + i) % 3 != 1
            r = min(w * 0.31, 1.15)
            if door:
                lower.arch("stone", m - r - 0.2, m + r + 0.2, 0, min(sill - 0.35, 3.1), 0, 0.1)
                lower.arch("dark", m - r, m + r, 0, min(sill - 0.55, 2.9), 0, 0.12)
                lower.box("wood", m - r * 0.92, m - 0.03, 0.05, 1.75, 0.1, 0.17)
                lower.box("wood", m + 0.03, m + r * 0.92, 0.05, 1.75, 0.1, 0.17)
            else:
                lower.box("stone", m - r - 0.15, m + r + 0.15, 1.0, 2.75, 0, 0.12)
                lower.box("dark", m - r, m + r, 1.15, 2.6, 0, 0.14)
                for q in range(5):
                    x = m - r + 2 * r * (q + 0.5) / 5
                    lower.box("steel", x - 0.03, x + 0.03, 1.15, 2.6, 0.14, 0.24)
        a, c = upper[i], upper[(i + 1) % n]
        wall = Frame(a, c)
        floors = [(sill + 0.22, top)] if top - sill < 5.4 else [(sill + 0.22, (sill + top) / 2), ((sill + top) / 2, top)]
        for y0, y1 in floors:
            h = y1 - y0
            if h < 1.6:
                continue
            for u0, u1 in bays(wall.len, 2.9, rng):
                wall.box("wood", u0 - 0.1, u0 + 0.1, y0, y1, 0, 0.12)
                if u1 - u0 < 1.2:
                    continue
                s0, s1 = y0 + 0.28 * h, y0 + 0.80 * h
                gap = 0.18
                shut = rng.random() < 0.3
                wall.box("capiz", u0 + gap, u1 - gap, s0, s1, 0, 0.05)
                if not shut:
                    x = u0 + gap + (u1 - u0 - 2 * gap) * rng.choice([0.0, 0.5])
                    wall.box("dark", x, x + (u1 - u0 - 2 * gap) / 2, s0, s1, 0.02, 0.07)
                for q in range(1, 4):
                    x = u0 + gap + (u1 - u0 - 2 * gap) * q / 4
                    wall.box("wood", x - 0.025, x + 0.025, s0, s1, 0.03, 0.10)
                wall.box("wood", u0, u1, (s0 + s1) / 2 - 0.025, (s0 + s1) / 2 + 0.025, 0.03, 0.10)
                wall.box("wood", u0, u1, s0 - 0.12, s0, 0, 0.2)
                wall.box("wood", u0, u1, s1, s1 + 0.12, 0, 0.16)
                for q in range(6):  # ventanillas under the sill
                    x = u0 + gap + (u1 - u0 - 2 * gap) * (q + 0.5) / 6
                    wall.box("stone", x - 0.04, x + 0.04, y0 + 0.08, s0 - 0.14, 0.02, 0.09)


def shop(b, rng):
    """Concrete shophouse: roll-up shutters and tin awnings below, plain slabs and window units above."""
    poly, top, base = ccw(b["poly"]), b["top"], b.get("base", 0)
    face = exposed(poly, b["id"])
    first = min(3.5, top)
    prism("concrete", poly, base, first)
    back = rng.choice([0.0, 0.0, -0.5]) if top > 7 else 0
    body = offset(poly, [(0.45 if back == 0 else back) if f else 0 for f in face]) if top > 5 else poly
    if top > first + 0.4:
        prism("panel", body, first, top, bottom=True)
        for y in [first + 3.1 * k for k in range(1, 5) if first + 3.1 * k < top - 0.6]:
            prism("concrete", offset(body, [0.18 if f else 0 for f in face]), y - 0.14, y + 0.14, bottom=True)
    prism("concrete", offset(body, [0.2 if f else 0 for f in face]), top - 0.1, top + 0.5, bottom=True)
    cx, cz = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
    if top > 6:
        lathe("steel", (cx + 1, cz), [(0.8, top + 0.5), (0.8, top + 2.3), (0.3, top + 2.6)], 12)
        prism("concrete", rect((cx - 2, cz + 0.8), (2.6, 2.2)), top + 0.4, top + 2.7)
    n = len(poly)
    for i in range(n):
        if not face[i]:
            continue
        w = Frame(poly[i], poly[(i + 1) % n])
        w.box("concrete", 0, w.len, 0, 0.3, 0, 0.07)
        for k, (u0, u1) in enumerate(bays(w.len, 3.4, rng)):
            w.box("concrete", u0 - 0.14, u0 + 0.14, 0, first, 0, 0.12)
            if u1 - u0 < 1.5:
                continue
            kind = rng.choice(["rolap", "rolap", "glass", "gate"])
            a0, a1 = u0 + 0.22, u1 - 0.22
            if kind == "rolap":
                w.box("panel", a0, a1, 0.05, 2.45, 0, 0.05)
                for q in range(9):
                    w.box("concrete", a0, a1, 0.12 + q * 0.26, 0.28 + q * 0.26, 0.05, 0.085)
            elif kind == "glass":
                w.box("dark", a0, a1, 0.5, 2.45, 0, 0.05)
                w.box("steel", (a0 + a1) / 2 - 0.04, (a0 + a1) / 2 + 0.04, 0.3, 2.45, 0.03, 0.1)
            else:
                w.box("dark", a0, a1, 0.05, 2.45, 0, 0.04)
                for q in range(8):
                    x = a0 + (a1 - a0) * (q + 0.5) / 8
                    w.box("steel", x - 0.025, x + 0.025, 0.05, 2.45, 0.05, 0.1)
            if first >= 3.4 and rng.random() < 0.65:
                w.wedge("canopy", u0 + 0.05, u1 - 0.05, 3.25, 2.95, 0, rng.uniform(0.7, 1.05))
            else:
                w.box("sign", u0 + 0.25, u1 - 0.25, 2.6, 3.35, 0.02, 0.2)
        if top < first + 2:
            continue
        v = Frame(body[i], body[(i + 1) % n])
        for y in [first + 3.1 * k for k in range(4) if first + 3.1 * k + 2.4 < top]:
            for u0, u1 in bays(v.len, 2.8, rng):
                if u1 - u0 < 1.3:
                    continue
                v.box("dark", u0 + 0.35, u1 - 0.35, y + 0.85, y + 2.15, 0, 0.04)
                v.box("steel", (u0 + u1) / 2 - 0.03, (u0 + u1) / 2 + 0.03, y + 0.85, y + 2.15, 0.02, 0.09)
                v.box("concrete", u0 + 0.2, u1 - 0.2, y + 2.2, y + 2.32, 0, 0.42)
                if rng.random() < 0.4:
                    v.box("capiz", u0 + 0.45, u0 + 1.05, y + 0.45, y + 0.85, 0, 0.45)


def civic(b, rng):
    """The seam between eras: Escolta art deco, tall pilasters and a stepped crown."""
    poly, top = ccw(b["poly"]), b["top"]
    face = exposed(poly, b["id"])
    prism("plaster", poly, 0, top)
    prism("stone", offset(poly, [0.35 if f else 0 for f in face]), 3.7, 4.0, bottom=True)
    prism("stone", offset(poly, [0.4 if f else 0 for f in face]), top - 0.5, top, bottom=True)
    prism("plaster", offset(poly, [-0.7] * len(poly)), top, top + 0.9)
    n = len(poly)
    for i in range(n):
        if not face[i]:
            continue
        w = Frame(poly[i], poly[(i + 1) % n])
        if b["id"] == "S_Teatro" and 4.1 < w.len < 4.3 and poly[i][1] < -29:  # the prow at the fork
            w.arch("dark", 0.9, w.len - 0.9, 0, 2.9, 0, 0.05)
            w.box("canopy", -0.5, w.len + 0.5, 3.2, 3.45, 0, 1.5)
            w.box("hero", -0.4, w.len + 0.4, 3.45, 4.35, 0.1, 1.4)
            for q in range(7):
                w.box("dark", 0.2 + q * 0.56, 0.56 + q * 0.56, 3.65, 4.15, 1.38, 1.44)
            for u in (0.25, w.len - 0.25):
                w.box("stone", u - 0.25, u + 0.25, 0, top + 1.2, 0, 0.3)
            w.box("dark", 0.8, w.len - 0.8, 5.0, 9.0, 0, 0.05)
            if abs(poly[i][1] - poly[(i + 1) % n][1]) > 0.1:
                continue
            w.box("hero", w.len / 2 - 0.28, w.len / 2 + 0.28, 4.6, top + 3.6, 0, 1.1)
            w.box("stone", w.len / 2 - 0.45, w.len / 2 + 0.45, top + 1.8, top + 2.2, -0.4, 1.25)
            continue
        w.box("stone", 0, w.len, 0, 0.6, 0, 0.1)
        for u0, u1 in bays(w.len, 3.1, rng):
            w.box("stone", u0 - 0.24, u0 + 0.24, 0, top - 0.5, 0, 0.2)
            if u1 - u0 < 1.5:
                continue
            w.arch("dark", u0 + 0.5, u1 - 0.5, 0.0, 3.1, 0, 0.05)
            w.box("dark", u0 + 0.6, u1 - 0.6, 4.6, top - 1.3, 0, 0.04)
            for q in range(1, 4):
                y = 4.6 + (top - 5.9) * q / 4
                w.box("stone", u0 + 0.6, u1 - 0.6, y - 0.04, y + 0.04, 0.02, 0.1)
            w.box("steel", (u0 + u1) / 2 - 0.03, (u0 + u1) / 2 + 0.03, 4.6, top - 1.3, 0.02, 0.09)


STYLE = {"house": house, "shop": shop, "civic": civic}


def buildings():
    for k, b in enumerate(SPEC["buildings"]):
        if b["style"] == "parapet":
            prism("stone", b["poly"], -1.4, b["top"])
        elif b["style"] == "slab":  # hangs over the street: a lintel, a gantry, a tunnel roof
            prism("panel", b["poly"], b["base"], b["top"], bottom=True)
        else:
            STYLE[b["style"]](b, random.Random(100 + k))
    for r in SPEC["roofs"]:  # rooms above passages
        prism("wood", r["poly"], r["y"], r["top"], bottom=True)


# Landmarks -------------------------------------------------------------------
def cover(c):
    k = c["kind"]
    base = c.get("base", 0)
    top = c["top"]
    ctr = c.get("center")
    if k in ("pole", "farola", "trunk"):
        lathe({"pole": "concrete", "farola": "steel", "trunk": "wood"}[k], ctr, [(c["radius"], base), (c["radius"], top)], 10)
    elif k in ("planter", "cart", "counter", "barrier"):
        p = rect(ctr, c["size"], c.get("yaw", 0))
        prism({"planter": "stone", "cart": "cover", "counter": "concrete", "barrier": "concrete"}[k], p, 0, top - 0.1)
        prism("cover", offset(ccw(p), [0.05] * 4), top - 0.1, top, bottom=True)
        if k == "planter":
            prism("leaf", offset(ccw(p), [-0.15] * 4), top, top + 0.12)
    elif k in ("rail", "truss"):
        p = ccw(c["poly"])
        i = max(range(4), key=lambda q: math.dist(p[q], p[(q + 1) % 4]))
        f = Frame(p[i], p[(i + 1) % 4])
        d = -math.dist(p[(i + 1) % 4], p[(i + 2) % 4])
        solid = "steel"
        f.box(solid, 0, f.len, base, base + 0.18, d, 0)
        f.box(solid, 0, f.len, top - 0.14, top, d - 0.04, 0.04)
        f.box("dark", 0, f.len, base + 0.18, top - 0.14, d * 0.62, d * 0.38)
        q = 0.2
        while q < f.len:
            f.box("steel", q - 0.04, q + 0.04, base, top, d, 0)
            q += 1.1
    else:  # a plain block of the right size: its shape is designed later, its cover is judged now
        prism("cover", ccw(lc.poly_of(c)), base, top, bottom=base > 0)


def platforms_and_stairs():
    for p in SPEC["platforms"]:
        prism("plaster", p["poly"], 0, p["y"] - 0.02)
        prism("walk", p["poly"], p["y"] - 0.02, p["y"])
    for d in SPEC["decks"]:
        prism("concrete", d["poly"], d["y"] - d["thick"], d["y"] - 0.02, bottom=True)
        prism("walk", d["poly"], d["y"] - 0.02, d["y"])
    for s in SPEC["stairs"]:
        a, b = s["from"], s["to"]
        rise = s["y1"] - s["y0"]
        n = max(3, round(abs(rise) / 0.17))
        f = Frame(tuple(a), tuple(b))
        w = s["width"] / 2
        side = "concrete"
        for i in range(n if solid_steps else 0):
            u0, u1 = f.len * i / n, f.len * (i + 1) / n
            y = s["y0"] + rise * (i + (1 if rise > 0 else 0)) / n
            f.box("walk", u0, u1, min(s["y0"], s["y1"], 0) - 0.05, y, -w, w)
            f.box(side, u0 if rise > 0 else u1 - 0.05, u0 + 0.05 if rise > 0 else u1, y - 0.05, y + 0.004, -w, w)
        if rise > 0:  # sloping side walls, 0.85 m above the tread
            for d in (-w, w - 0.14):
                p = [f.at(0.25, d), f.at(f.len, d), f.at(f.len, d + 0.14), f.at(0.25, d + 0.14)]
                y0 = s["y0"]
                put(side, [(p[0][0], p[0][1], y0), (p[1][0], p[1][1], y0), (p[2][0], p[2][1], y0), (p[3][0], p[3][1], y0),
                           (p[0][0], p[0][1], y0 + 0.95), (p[1][0], p[1][1], s["y1"] + 0.85), (p[2][0], p[2][1], s["y1"] + 0.85), (p[3][0], p[3][1], y0 + 0.95)],
                    [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])


def ground():
    def slab(x0, x1, z0, z1, y=0.0, g="ground"):
        if x1 > x0 and z1 > z0:
            prism(g, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y - 0.3, y)
    holes = []  # pits and the stairs that lead down to them, as upright rectangles
    for p in [q["poly"] for q in SPEC["pits"]] + [lc.stair_poly(q) for q in SPEC["stairs"] if min(q["y0"], q["y1"]) < 0]:
        xs, zs = [q[0] for q in p], [q[1] for q in p]
        holes.append((min(xs), max(xs), min(zs), max(zs)))
    xs, zs = sorted({X0, X1, *(v for h in holes for v in h[:2])}), sorted({Z0, Z1, *(v for h in holes for v in h[2:])})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            x, z = (a + b) / 2, (c + d) / 2
            if not any(h[0] < x < h[1] and h[2] < z < h[3] for h in holes):
                slab(a, b, c, d)
    for p in SPEC["pits"]:
        prism("walk", p["poly"], p["y"] - 0.3, p["y"])
    for x0, x1, z0, z1 in holes:  # walls of the cut
        y = min(p["y"] for p in SPEC["pits"])
        for a, b, out in (((x0, z0), (x0, z1), (1, 0)), ((x1, z0), (x1, z1), (-1, 0)), ((x0, z0), (x1, z0), (0, 1)), ((x0, z1), (x1, z1), (0, -1))):
            mid = ((a[0] + b[0]) / 2 - out[0] * 0.2, (a[1] + b[1]) / 2 - out[1] * 0.2)
            if not any(h[0] < mid[0] < h[1] and h[2] < mid[1] < h[3] for h in holes):
                f = Frame(a, b, outward=out)
                f.box("panel", 0, f.len, y - 0.05, 0.0, 0, 0.05)
    prism("ground", rect(((X0 + X1) / 2, (Z0 + Z1) / 2), (440, 440)), -2.6, -2.3)
    for site in SPEC["sites"].values():  # flush plates that mark the plant zones
        for p in site["plants"].values():
            prism("sign", ring(p, 1.5, 24), 0, 0.012)
            prism("walk", ring(p, 1.32, 24), 0, 0.016)


def tree(x, z, h, r, seed):
    rng = random.Random(seed)
    lathe("wood", (x, z), [(0.42, 0), (0.24, 0.8), (0.18, h * 0.55), (0.1, h * 0.75)], 8)
    for _ in range(7):
        a, d = rng.uniform(0, 6.28), rng.uniform(0.2, 0.75) * r
        cx, cz, q = x + d * math.cos(a), z + d * math.sin(a), rng.uniform(0.45, 0.7) * r
        y = h * rng.uniform(0.7, 0.95)
        lathe("leaf", (cx, cz), [(q * 0.3, y - q * 0.5), (q * 0.9, y - q * 0.25), (q, y), (q * 0.75, y + q * 0.35), (q * 0.2, y + q * 0.55)], 9)


def palm(x, z, h, seed):
    rng = random.Random(seed)
    lathe("wood", (x, z), [(0.2, -1), (0.14, h * 0.5), (0.11, h)], 8)
    for i in range(11):
        a = 2 * math.pi * i / 11 + rng.uniform(-0.2, 0.2)
        L = rng.uniform(1.9, 2.5)
        pts = [(0, 0), (0.45, 0.35), (0.8, 0.15), (1.0, -0.45)]
        ca, sa = math.cos(a), math.sin(a)
        v = []
        for k, (t, y) in enumerate(pts):
            w = (0.08, 0.34, 0.28, 0.03)[k]
            for s in (-1, 1):
                v.append((x + ca * t * L - sa * w * s, z + sa * t * L + ca * w * s, h + y * L * 0.55 - abs(s) * w * 0.3))
        put("leaf", v, [f for k in range(3) for f in ((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2), (2 * k + 2, 2 * k + 3, 2 * k + 1, 2 * k))])


def distance():
    """Plain blocks for the skyline and the roofs that hide the edge of the map."""
    rng = random.Random(42)
    cx, cz, reach = (X0 + X1) / 2, (Z0 + Z1) / 2, max(X1 - X0, Z1 - Z0) / 2
    for i in range(70):  # bay skyline
        a = rng.uniform(0, 2 * math.pi)
        r = reach + rng.uniform(76, 126)
        w = rng.uniform(7, 16)
        h = rng.uniform(10, 26) + (34 * rng.random() ** 2 if 0 < a < 1.7 else 0)
        prism("far", rect((cx + r * math.cos(a), cz + r * math.sin(a)), (w, w * rng.uniform(0.6, 1)), rng.uniform(0, 90)), -2, h)
    for i in range(46):  # nearer roofs hide the edge of the map
        a = 2 * math.pi * i / 46
        r = reach * 1.2 + rng.uniform(10, 26)
        h = rng.uniform(5, 10)
        q = rect((cx + r * math.cos(a), cz + r * math.sin(a)), (rng.uniform(8, 13), rng.uniform(7, 10)), math.degrees(-a))
        prism("panel", q, -2, h)
        if i % 2:
            hip_roof(q, h, 2.2)


# Blender output --------------------------------------------------------------
def make():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for g, (v, f) in parts.items():
        me = bpy.data.meshes.new(g)
        me.from_pydata(v, [], f)
        me.validate()
        me.update()
        ob = bpy.data.objects.new("GB_" + g, me)
        scene.collection.objects.link(ob)
        m = bpy.data.materials.new("Grey_" + g)
        m.diffuse_color = (GREY[g],) * 3 + (1,)
        try:
            m.use_nodes = True
        except AttributeError:
            pass
        s = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        s.inputs["Base Color"].default_value = (GREY[g] ** 1.6,) * 3 + (1,)
        s.inputs["Roughness"].default_value = 0.25 if g == "water" else 0.85
        me.materials.append(m)
    return scene


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    ground()
    buildings()
    platforms_and_stairs()
    for item in SPEC["covers"]:
        cover(item)
    landmarks.add(sys.modules["__main__"])
    distance()
    make()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "greybox.blend"), compress=True)
    print(f"GREYBOX {sum(len(f) for _, f in parts.values())} faces in {len(parts)} groups")

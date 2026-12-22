"""Build the BRANCH V10 greybox in Blender from branch_layout_spec_v3.json.

Run: blender -b --factory-startup -P build_greybox.py
Writes build/greybox.blend and build/greybox_mesh.json (the web walk page reads the second).
Everything is shape only: grey values separate era, cover and landmark, no final art.
"""
import json
import math
import random
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
OUT = HERE / "build"
SPEC = json.loads((HERE / "branch_layout_spec_v3.json").read_text(encoding="utf-8-sig"))

# Grey values, dark to light. The names are material groups, not final materials.
GREY = {"ground": 0.30, "walk": 0.40, "track": 0.16, "water": 0.10, "stone": 0.55, "plaster": 0.68, "wood": 0.20,
        "capiz": 0.80, "tile": 0.34, "concrete": 0.50, "panel": 0.40, "dark": 0.08, "steel": 0.24, "canopy": 0.30,
        "cover": 0.62, "hero": 0.74, "leaf": 0.26, "far": 0.60, "sign": 0.74}
parts = {}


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


def house_1896(b, rng):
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


def shop_2026(b, rng):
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


def civic_fork(b, rng):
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


def buildings():
    for k, b in enumerate(SPEC["buildings"]):
        rng = random.Random(100 + k)
        if b.get("kind") == "parapet":
            prism("stone", b["poly"], -1.4, b["top"])
            prism("stone", offset(ccw(b["poly"]), [0.12] * len(b["poly"])), b["top"] - 0.12, b["top"], bottom=True)
        elif b["id"].startswith("Lintel"):
            prism("sign", b["poly"], b["base"], 3.5, bottom=True)
            if b["id"] == "Lintel_EateryS":  # board sign, deep awning, lamps and shelves name the eatery
                f = Frame((19.2, -5.1), (23.8, -5.1), outward=(0, -1))
                f.wedge("canopy", 0.05, 4.55, 3.75, 3.35, 0, 1.3)
                f.box("dark", 0.35, 4.25, 4.1, 5.5, 0, 0.12)
                f.box("hero", 0.5, 4.1, 4.25, 5.35, 0.1, 0.24)
                for u in (0.9, 1.5, 2.1, 2.7, 3.3):
                    f.box("dark", u, u + 0.34, 4.5, 5.1, 0.22, 0.27)
                for z in (-3.6, -1.2, 1.2):
                    for x in (20.4, 22.4):
                        lathe("sign", (x, z), [(0.04, 3.4), (0.05, 2.95), (0.26, 2.72), (0.24, 2.68)], 10)
        elif b["id"].startswith("Gantry"):
            prism("steel", b["poly"], b["base"], b["top"], bottom=True)
            p = ccw(b["poly"])
            Frame(p[0], p[1]).box("sign", 0.5, 4.6, b["base"] + 0.35, b["top"] - 0.3, 0.02, 0.14)
        elif b["id"] == "E_TunnelRoof":
            prism("panel", b["poly"], b["base"], b["top"], bottom=True)
        else:
            {"1896": house_1896, "2026": shop_2026, "fork": civic_fork}[b["era"]](b, rng)
    for r in SPEC["roofs"]:  # rooms above passages
        if r["id"] in ("Imprenta_Passage", "Zaguan"):
            p = ccw(r["poly"])
            prism("wood", p, r["y"], r["top"], bottom=True)
            hip_roof(p, r["top"], 1.6, eave=0.5)
            for a, b in zip(p, p[1:] + p[:1]):
                f = Frame(a, b)
                for u0, u1 in bays(f.len, 1.7, random.Random(7)):
                    f.box("capiz", u0 + 0.12, u1 - 0.12, r["y"] + 1.0, r["y"] + 2.6, 0, 0.06)
                    f.box("wood", (u0 + u1) / 2 - 0.03, (u0 + u1) / 2 + 0.03, r["y"] + 1.0, r["y"] + 2.6, 0.05, 0.12)
            for y in (0.9, 2.5, 4.1):  # ceiling beams
                f = Frame(p[0], p[3])
                if y < f.len:
                    prism("wood", [f.at(y, 0), f.at(y + 0.2, 0), Frame(p[1], p[2]).at(min(y + 0.2, 4), 0), Frame(p[1], p[2]).at(min(y, 4), 0)], r["y"] - 0.22, r["y"], bottom=True)
        elif r["id"] == "Karinderya":
            prism("panel", r["poly"], r["y"], r["top"], bottom=True)
            prism("concrete", offset(ccw(r["poly"]), [0.2] * len(r["poly"])), r["top"], r["top"] + 0.4, bottom=True)


# Landmarks -------------------------------------------------------------------
def church():
    """Seen over the A Site arcade. Baroque front with an eight-sided bell tower."""
    x, z = -25.5, 40.0
    prism("plaster", rect((x, z + 6), (13, 12)), -1, 11.5)
    hip_roof(rect((x, z + 6), (13, 12)), 11.5, 3.4, eave=0.5)
    f = Frame((x - 7.2, z), (x + 7.2, z), outward=(0, -1))
    f.box("plaster", 0, 14.4, -1, 11.6, -0.6, 0.3)
    f.box("stone", 0, 14.4, 6.3, 6.8, 0.2, 0.75)
    f.box("stone", 0, 14.4, 11.3, 11.9, 0.2, 0.85)
    for u in (0.8, 4.4, 10.0, 13.6):
        for y0, y1 in ((0, 6.3), (6.8, 11.3)):
            lathe("stone", f.at(u - 0.35, 0.55), [(0.32, y0), (0.26, y0 + 0.4), (0.24, y1 - 0.5), (0.36, y1)], 10)
            lathe("stone", f.at(u + 0.4, 0.55), [(0.32, y0), (0.26, y0 + 0.4), (0.24, y1 - 0.5), (0.36, y1)], 10)
    f.arch("dark", 5.8, 8.6, 0, 4.9, 0, 0.35)
    f.arch("dark", 6.1, 8.3, 7.4, 10.6, 0, 0.35)
    for u in (2.6, 11.8):
        f.arch("dark", u - 0.7, u + 0.7, 7.6, 10.0, 0, 0.35)
        f.arch("dark", u - 0.7, u + 0.7, 1.6, 4.6, 0, 0.35)
    # Curved gable
    line = [(1.2, 11.9), (13.2, 11.9), (12.6, 12.7), (10.6, 13.3), (9.9, 14.9), (8.4, 16.0), (7.2, 16.5), (6.0, 16.0), (4.5, 14.9), (3.8, 13.3), (1.8, 12.7)]
    n = len(line)
    v = [(*f.at(u, 0.3), y) for u, y in line] + [(*f.at(u, -0.5), y) for u, y in line]
    put("plaster", v, [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)])
    lathe("dark", f.at(7.2, 0.33), [(0.01, 13.0), (0.02, 13.0)], 12)
    f.box("stone", 7.05, 7.35, 16.4, 18.3, -0.2, 0.1)
    f.box("stone", 6.6, 7.8, 17.4, 17.7, -0.2, 0.1)
    tx, tz = x + 10.6, z + 2.4
    y = -1
    for r, h in ((3.3, 8.6), (3.0, 5.0), (2.7, 4.4), (2.3, 3.6)):
        prism("plaster", ring((tx, tz), r, 8), y, y + h)
        prism("stone", ring((tx, tz), r + 0.35, 8), y + h - 0.35, y + h, bottom=True)
        p = ring((tx, tz), r, 8)
        for i in range(8):
            g = Frame(p[i], p[(i + 1) % 8])
            g.arch("dark", g.len / 2 - 0.55, g.len / 2 + 0.55, y + h * 0.3, y + h * 0.82, 0, 0.05)
            g.box("stone", -0.14, 0.14, y, y + h, -0.05, 0.14)
        y += h
    lathe("tile", (tx, tz), [(2.6, y), (2.3, y + 0.8), (1.4, y + 1.9), (0.5, y + 2.6), (0.35, y + 3.4), (0.05, y + 4.2)], 16)


def viaduct():
    v = next(r for r in SPEC["roofs"] if r["id"] == "LRT_Viaduct")
    (x0, z0), (x1, _), (_, z1), _ = v["poly"]
    c = (x0 + x1) / 2
    for a, b, y0, y1 in ((c - 1.7, c + 1.7, 6.0, 6.9), (x0, x1, 6.9, 7.3), (x0, x0 + 0.25, 7.3, 8.25), (x1 - 0.25, x1, 7.3, 8.25)):
        prism("concrete", [(a, z0), (b, z0), (b, z1), (a, z1)], y0, y1, bottom=True)
    for x in (c - 1.6, c - 0.4, c + 0.5, c + 1.7):
        prism("steel", [(x, z0), (x + 0.1, z0), (x + 0.1, z1), (x, z1)], 7.3, 7.45)
    for z in range(-38, 10, 12):  # catenary posts
        prism("steel", rect((x0 + 0.1, z), (0.18, 0.18)), 7.3, 11.4)
        prism("steel", rect((c - 1, z), (4.4, 0.1)), 11.0, 11.15, bottom=True)
    # Barrel canopy of the station, the landmark that leads to B
    a, b, s = 11.0, 36.0, 12
    arc = [(c + 5.0 * math.cos(math.pi * k / s), 9.6 + 2.5 * math.sin(math.pi * k / s)) for k in range(s + 1)]
    n = s + 1
    for lift, flip in ((0, True), (0.16, False)):
        vs = [(x, a, y + lift) for x, y in arc] + [(x, b, y + lift) for x, y in arc]
        put("canopy", vs, [((i, i + 1, n + i + 1, n + i) if flip else (n + i, n + i + 1, i + 1, i)) for i in range(s)])
    face = [(x, a, y) for x, y in arc]
    put("sign", face + [(x, a - 0.3, y) for x, y, in arc] + [(x, a - 0.3, y - 1.0) for x, y in arc],
        [(n + i, n + i + 1, 2 * n + i + 1, 2 * n + i) for i in range(s)] + [(2 * n + i, 2 * n + i + 1, n + i + 1, n + i) for i in range(s)])
    for z in (13, 18.6, 24, 30, 35):
        for x in (c - 4.7, c + 4.7):
            top = 9.8
            prism("steel", rect((x * 0.35 + (c + (3.0 if x > c else -3.0)) * 0.65, z), (0.22, 0.3)), 7.3, top)


def cover(c):
    k = c["kind"]
    base = c.get("base", 0)
    top = c["top"]
    ctr = c.get("center")
    if k == "fountain":
        r = c["radius"]
        prism("hero", ring(ctr, r + 0.18, 8), 0, 0.16)
        lathe("hero", ctr, [(r, 0.16), (r - 0.12, 0.3), (r - 0.12, 0.62), (r + 0.02, 0.74), (r + 0.02, top), (r - 0.34, top), (r - 0.4, 0.55)], 8)
        prism("water", ring(ctr, r - 0.38, 8), 0.5, 0.58)
    elif k == "fountain_core":
        lathe("hero", ctr, [(1.38, 0.3), (1.38, 0.95), (1.05, 1.15), (0.95, 1.6), (1.12, 1.85), (1.4, 2.2), (1.4, 2.32), (0.62, 2.36),
                            (0.42, 2.6), (0.42, 3.0), (0.85, 3.3), (0.85, 3.4), (0.3, 3.44), (0.22, 3.75), (0.36, 3.95), (0.2, 4.2), (0.02, 4.5)], 24)
    elif k == "tranvia":
        w, L = c["size"]
        P = lambda u, v, a, b: rect((ctr[0] + v * math.sin(math.radians(c["yaw"])) + u * math.cos(math.radians(c["yaw"])),
                                     ctr[1] + v * math.cos(math.radians(c["yaw"])) - u * math.sin(math.radians(c["yaw"]))), (a, b), c["yaw"])
        prism("dark", P(0, 0, w - 0.5, L - 0.8), 0, 0.5)
        prism("wood", P(0, 0, w, L), 0.42, 1.35, bottom=True)
        prism("wood", P(0, 0, w + 0.12, L + 0.1), 0.42, 0.56, bottom=True)
        prism("dark", P(0, 0, w - 0.16, L - 0.16), 1.35, 2.35)
        for i in range(8):
            v = -L / 2 + 0.06 + (L - 0.12) * i / 7
            for s in (-1, 1):
                prism("wood", P(s * (w / 2 - 0.05), v, 0.12, 0.14), 1.35, 2.4)
        for u in (-0.55, 0.55):
            for s in (-1, 1):
                prism("wood", P(u, s * (L / 2 - 0.05), 0.1, 0.12), 1.35, 2.4)
        prism("canopy", P(0, 0, w + 0.3, L + 0.7), 2.38, 2.55, bottom=True)
        prism("canopy", P(0, 0, w * 0.55, L * 0.8), 2.55, 2.95)
        prism("canopy", P(0, 0, w * 0.65, L * 0.84), 2.95, 3.05, bottom=True)
        for v in (-1.7, 1.7):
            for s in (-1, 1):
                prism("steel", P(s * (w / 2 - 0.14), v, 0.16, 0.8), 0, 0.7)
    elif k == "jeepney":
        w, L = c["size"]
        P = lambda u, v, a, b: rect((ctr[0] + v * math.sin(math.radians(c["yaw"])) + u * math.cos(math.radians(c["yaw"])),
                                     ctr[1] + v * math.cos(math.radians(c["yaw"])) - u * math.sin(math.radians(c["yaw"]))), (a, b), c["yaw"])
        prism("dark", P(0, 0, w - 0.3, L - 0.2), 0, 0.5)
        prism("hero", P(0, 0.75, w, L - 1.5), 0.42, 1.2, bottom=True)
        prism("hero", P(0, -L / 2 + 0.75, w * 0.62, 1.5), 0.42, 1.22, bottom=True)
        prism("steel", P(0, -L / 2 + 0.04, w * 0.66, 0.1), 0.4, 1.1, bottom=True)
        for s in (-1, 1):
            prism("panel", P(s * w * 0.41, -L / 2 + 0.7, w * 0.17, 1.1), 0.3, 0.86, bottom=True)
            for v in (-L / 2 + 0.75, L / 2 - 1.0):
                prism("dark", P(s * (w / 2 - 0.12), v, 0.26, 0.82), 0, 0.78)
        prism("dark", P(0, 0.75, w - 0.18, L - 1.7), 1.2, 1.95)
        for i in range(7):
            v = -L / 2 + 1.6 + (L - 1.7) * i / 6
            for s in (-1, 1):
                prism("hero", P(s * (w / 2 - 0.05), v, 0.1, 0.12), 1.2, 1.98)
        prism("hero", P(0, 0.7, w + 0.16, L - 1.25), 1.95, 2.14, bottom=True)
        for s in (-1, 1):
            prism("steel", P(s * (w / 2 - 0.15), 0.8, 0.07, L - 2.2), 2.38, 2.5, bottom=True)
        prism("sign", P(0, -L / 2 + 1.4, w, 0.2), 2.05, 2.5, bottom=True)
        prism("canopy", P(0.1, 1.2, w * 0.7, 1.9), 2.14, 2.46)
    elif k == "pier":
        r = c["radius"]
        prism("concrete", ring(ctr, r + 0.0, 8), 0, 0.9)
        prism("sign", ring(ctr, r + 0.02, 8), 0.55, 0.9)
        lathe("concrete", ctr, [(r - 0.14, 0.9), (r - 0.14, 4.4), (r + 0.1, 5.0)], 16)
        x = 28.5
        put("concrete", [(ctr[0] - 1.0, ctr[1] - 0.8, 4.6), (ctr[0] + 1.0, ctr[1] - 0.8, 4.6), (ctr[0] + 1.0, ctr[1] + 0.8, 4.6), (ctr[0] - 1.0, ctr[1] + 0.8, 4.6),
                         (x - 2.9, ctr[1] - 0.8, 6.0), (x + 2.9, ctr[1] - 0.8, 6.0), (x + 2.9, ctr[1] + 0.8, 6.0), (x - 2.9, ctr[1] + 0.8, 6.0)],
            [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    elif k == "crates":
        w, d = c["size"]
        rng = random.Random(3)
        u = -w / 2
        for cw, hs in ((1.5, (1.3, 1.2)), (1.3, (0.9, 1.6)), (1.7, (1.45, 1.05)), (1.5, (1.0, 1.5))):
            y = 0
            for h in hs:
                j = rng.uniform(0, 0.06)
                prism("cover", rect((ctr[0] + u + cw / 2, ctr[1]), (cw - 0.04 - j, d - j)), y, y + h - 0.03)
                for s in (-1, 1):
                    prism("panel", rect((ctr[0] + u + cw / 2 + s * (cw / 2 - 0.16), ctr[1]), (0.14, d + 0.05)), y, y + h - 0.03)
                y += h
            u += cw
    elif k == "stall":
        w, d = c["size"]
        yaw = c.get("yaw", 0)
        prism("wood", rect(ctr, (w, d), yaw), 0, 0.95)
        prism("cover", rect(ctr, (w - 0.2, d - 0.2), yaw), 0.95, 2.05)
        prism("canopy", rect(ctr, (w + 0.7, d + 0.7), yaw), 2.05, 2.16, bottom=True)
        prism("canopy", rect(ctr, (w + 0.7, d + 0.7), yaw), 2.16, 2.75, top_poly=rect(ctr, (0.3, 0.3), yaw))
        for i in range(5):
            u = -w / 2 + w * (i + 0.5) / 5
            a = math.radians(yaw)
            for s in (-1, 1):
                p = (ctr[0] + u * math.cos(a) + s * (d / 2 + 0.05) * math.sin(a), ctr[1] - u * math.sin(a) + s * (d / 2 + 0.05) * math.cos(a))
                lathe("leaf", p, [(0.1, 0.95), (0.22, 1.1), (0.24, 1.3), (0.08, 1.45)], 8)
    elif k == "kiosk":
        w, d = c["size"]
        prism("concrete", rect(ctr, (w, d)), 0, 1.0)
        prism("dark", rect(ctr, (w - 0.24, d - 0.24)), 1.0, 2.0)
        for u in (-1, -0.33, 0.33, 1):
            for v in (-1, 1):
                prism("steel", rect((ctr[0] + u * (w / 2 - 0.08), ctr[1] + v * (d / 2 - 0.08)), (0.14, 0.14)), 1.0, 2.05)
        prism("cover", rect(ctr, (w + 0.1, d + 0.1)), 2.0, 2.65, bottom=True)
        prism("canopy", rect(ctr, (w + 0.9, d + 0.9)), 2.65, 2.82, bottom=True)
        prism("sign", rect(ctr, (w - 0.3, 0.5)), 2.82, top, bottom=True)
    elif k == "pylon":
        prism("concrete", c["poly"], 0, 3.8)
        prism("sign", offset(ccw(c["poly"]), [-0.1] * len(c["poly"])), 3.8, top)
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
        solid = "stone" if k == "rail" and ctr is None and p[0][0] < 0 else "steel"
        f.box(solid, 0, f.len, base, base + 0.18, d, 0)
        f.box(solid, 0, f.len, top - 0.14, top, d - 0.04, 0.04)
        f.box("dark" if solid == "steel" else "plaster", 0, f.len, base + 0.18, top - 0.14, d * 0.62, d * 0.38)
        q = 0.2
        while q < f.len:
            if solid == "stone":
                lathe("stone", f.at(q, d / 2), [(0.1, base + 0.18), (0.13, base + 0.34), (0.06, base + 0.55), (0.1, top - 0.14)], 8)
                q += 0.36
            else:
                f.box("steel", q - 0.04, q + 0.04, base, top, d, 0)
                q += 1.1
    elif k == "screen":
        p = c["poly"]
        if base == 0:
            prism("plaster", p, 0, 4.7)
            prism("stone", offset(ccw(p), [0.08] * 4), 4.7, top, bottom=True)
        else:
            prism("steel", p, base, top)
            prism("sign", offset(ccw(p), [0.04] * 4), base + 1.0, top - 0.3, bottom=True)


def platforms_and_stairs():
    walls = {"1896": ("plaster", "stone"), "2026": ("concrete", "panel")}
    for p in SPEC["platforms"]:
        side, cap = walls[p["era"]]
        prism(side, p["poly"], 0, p["y"] - 0.02)
        prism("walk", p["poly"], p["y"] - 0.02, p["y"])
    for d in SPEC["decks"]:
        side, cap = walls[d["era"]]
        prism("steel" if d["id"] == "Footbridge" else side, d["poly"], d["y"] - d["thick"], d["y"] - 0.02, bottom=True)
        prism("walk", d["poly"], d["y"] - 0.02, d["y"])
    # Arched mouth of A Hell and square mouth of B Hell read as shadow from the plaza.
    f = Frame((-16.5, 18.5), (-16.5, 13.5))
    f.box("stone", 0, f.len, 3.4, 3.8, 0, 0.16)
    for u in (0.0, 5.0):
        f.box("stone", u - 0.22, u + 0.22, 0, 3.4, 0, 0.14)
    for s in SPEC["stairs"]:
        a, b = s["from"], s["to"]
        rise = s["y1"] - s["y0"]
        n = max(3, round(abs(rise) / 0.17))
        f = Frame(tuple(a), tuple(b))
        w = s["width"] / 2
        side = "stone" if s["era"] == "1896" else "concrete"
        for i in range(n):
            u0, u1 = f.len * i / n, f.len * (i + 1) / n
            y = s["y0"] + rise * (i + (1 if rise > 0 else 0)) / n
            f.box("walk", u0, u1, min(s["y0"], s["y1"], 0) - 0.05, y, -w, w)
            f.box(side, u0 if rise > 0 else u1 - 0.05, u0 + 0.05 if rise > 0 else u1, y - 0.05, y + 0.004, -w, w)
        if rise > 0 and not s["id"].endswith("Rear"):  # sloping side walls, 0.85 m above the tread
            for d in (-w, w - 0.14):
                p = [f.at(0.25, d), f.at(f.len, d), f.at(f.len, d + 0.14), f.at(0.25, d + 0.14)]
                y0 = s["y0"]
                put(side, [(p[0][0], p[0][1], y0), (p[1][0], p[1][1], y0), (p[2][0], p[2][1], y0), (p[3][0], p[3][1], y0),
                           (p[0][0], p[0][1], y0 + 0.95), (p[1][0], p[1][1], s["y1"] + 0.85), (p[2][0], p[2][1], s["y1"] + 0.85), (p[3][0], p[3][1], y0 + 0.95)],
                    [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])
    # Footbridge truss and curved roof
    x0, x1, z0, z1 = -6, 3, 13, 17.5
    for z in (z0 + 0.12, z1 - 0.12):
        for i in range(7):
            x = x0 + (x1 - x0) * i / 6
            prism("steel", rect((x, z), (0.16, 0.16)), 3.45, 6.7)
            if i < 6:
                a, b = (x, 4.7), (x + 1.5, 6.6)
                if i % 2:
                    a, b = (x, 6.6), (x + 1.5, 4.7)
                if z > 15 or x + 1.5 < -0.4:
                    put("steel", [(a[0], z - 0.05, a[1]), (b[0], z - 0.05, b[1]), (b[0], z + 0.05, b[1]), (a[0], z + 0.05, a[1]),
                                  (a[0], z - 0.05, a[1] + 0.13), (b[0], z - 0.05, b[1] + 0.13), (b[0], z + 0.05, b[1] + 0.13), (a[0], z + 0.05, a[1] + 0.13)],
                        [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        prism("steel", [(x0, z - 0.1), (x1, z - 0.1), (x1, z + 0.1), (x0, z + 0.1)], 6.6, 6.8, bottom=True)
        prism("sign", [(x0, z - 0.14), (x1, z - 0.14), (x1, z + 0.14), (x0, z + 0.14)], 3.1, 3.78, bottom=True)
    s = 10
    arc = [(15.25 + 2.6 * math.cos(math.pi * k / s), 6.75 + 1.0 * math.sin(math.pi * k / s)) for k in range(s + 1)]
    n = s + 1
    for lift, flip in ((0, False), (0.12, True)):
        v = [(x0 - 0.3, z, y + lift) for z, y in arc] + [(x1 + 0.3, z, y + lift) for z, y in arc]
        put("canopy", v, [((i, i + 1, n + i + 1, n + i) if flip else (n + i, n + i + 1, i + 1, i)) for i in range(s)])


def ground():
    def slab(x0, x1, z0, z1, y=0.0, g="ground"):
        prism(g, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y - 0.3, y)
    slab(X0, 35, Z0, -4.5); slab(35, 39.5, Z0, -4.5); slab(39.5, X1, Z0, Z1)
    slab(X0, 35, -4.5, 33); slab(35, 39.5, 18.5, 33)
    slab(-16, 39.5, 33, Z1)
    slab(35, 39.5, -1, 15, -1.8, "walk")
    for x, s in ((35, 1), (39.5, -1)):
        f = Frame((x, -4.5), (x, 18.5), outward=(s, 0))
        f.box("panel", 0, f.len, -1.85, 0.0, 0, 0.05)
    prism("water", [(-60, 33), (-16, 33), (-16, 37.4), (-60, 37.4)], -1.5, -1.3)
    prism("stone", [(-60, 37.2), (-16, 37.2), (-16, 60), (-60, 60)], -1.5, -0.9)
    prism("ground", [(-220, -220), (220, -220), (220, 220), (-220, 220)], -2.6, -2.3)
    # Tram rails follow A Long, painted lines follow B Long.
    line = [(-6, -30.2), (-12, -26.6), (-20.4, -22.6), (-24.8, -17.2), (-30.6, -7.8), (-30.9, -2), (-28.9, 6), (-27.6, 11.5)]
    for off in (-0.62, 0.62):
        for a, b in zip(line, line[1:]):
            f = Frame(a, b)
            f.box("track", -0.05, f.len + 0.05, 0.0, 0.012, off - 0.06, off + 0.06)
    for a, b in zip([(28.7, -20.5), (32.2, -8.4)], [(32.0, -9.0), (27.0, 6.4)]):
        f = Frame(a, b)
        u = 0.0
        while u < f.len - 1.4:
            f.box("sign", u, u + 1.3, 0, 0.012, -0.07, 0.07)
            u += 2.6
    for x0, z0, x1 in ((6.9, -23.4, 13.1), (19.4, -22.6, 24.6)):
        x = x0
        while x < x1:
            slab(x, x + 0.45, z0 - 0.9, z0 + 0.9, 0.012, "sign")
            x += 0.95
    for s, site in SPEC["sites"].items():  # flush plates that mark the plant zones
        for p in site["plants"].values():
            prism("sign", ring(p, 1.5, 24), 0, 0.012)
            prism("walk", ring(p, 1.32, 24), 0, 0.016)


def dress():
    """Large silhouettes only: trees, posts and wires, banners, distance."""
    def tree(x, z, h, r, seed):
        rng = random.Random(seed)
        lathe("wood", (x, z), [(0.42, 0), (0.24, 0.8), (0.18, h * 0.55), (0.1, h * 0.75)], 8)
        for _ in range(7):
            a, d = rng.uniform(0, 6.28), rng.uniform(0.2, 0.75) * r
            cx, cz, q = x + d * math.cos(a), z + d * math.sin(a), rng.uniform(0.45, 0.7) * r
            y = h * rng.uniform(0.7, 0.95)
            lathe("leaf", (cx, cz), [(q * 0.3, y - q * 0.5), (q * 0.9, y - q * 0.25), (q, y), (q * 0.75, y + q * 0.35), (q * 0.2, y + q * 0.55)], 9)
    tree(-46, 29, 10, 3.4, 1); tree(-46, 12, 12, 3.4, 3); tree(47, 20, 13, 3.4, 4); tree(-35.6, 42.5, 9.5, 3.0, 2)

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
    for x, z, h, s in ((-34.6, 38.6, 8, 1), (-33.2, 38.0, 9.5, 2), (-17.6, 38.8, 10, 3), (47, -8, 13, 5)):
        palm(x, z, h, s)

    def wire(a, b, ya, yb, sag, n=8):
        p = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, ya + (yb - ya) * i / n - sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]
        for q, r in zip(p, p[1:]):
            put("dark", [(q[0], q[1], q[2]), (r[0], r[1], r[2]), (r[0], r[1], r[2] + 0.035), (q[0], q[1], q[2] + 0.035)], [(0, 1, 2, 3), (3, 2, 1, 0)])
    # Posts stand inside the building line so they never pinch a lane.
    posts = [(13.35, -21.2, 9.2), (19.15, -20.9, 9.0), (24.7, -20.0, 8.6), (3.3, 4.2, 9.4), (12.7, 3.9, 9.0), (6.7, -20.9, 9.6), (-6.7, -21.8, 9.0)]
    for x, z, h in posts:
        lathe("concrete", (x, z), [(0.15, 0), (0.1, h)], 8)
        prism("wood", rect((x, z), (1.7, 0.1)), h - 0.7, h - 0.58, bottom=True)
    for (i, j) in ((0, 1), (1, 2), (3, 4), (5, 0), (6, 5)):
        for k in range(3):
            wire(posts[i][:2], posts[j][:2], posts[i][2] - 0.4 - 0.3 * k, posts[j][2] - 0.5 - 0.3 * k, 0.5 + 0.25 * k)
    for a, b, y in (((-26.2, -9), (-33, -11.5), 6.4), ((-27, 0), (-34.3, 0.5), 5.9), ((-16.4, -10), (-11.6, -10), 5.8), ((-16.9, -13), (-12.2, -13.5), 6.2)):
        wire(a, b, y, y, 0.5, 12)
        for i in range(1, 12):  # banderitas, high above play
            t = i / 12
            x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            h = y - 0.5 * 4 * t * (1 - t)
            put("sign", [(x - 0.16, z, h), (x + 0.16, z, h), (x, z, h - 0.42)], [(0, 1, 2), (2, 1, 0)])


def distance():
    """Plain blocks for the skyline and the roofs that hide the edge of the map."""
    rng = random.Random(42)
    for i in range(70):  # bay skyline
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(120, 170)
        w = rng.uniform(7, 16)
        h = rng.uniform(10, 26) + (34 * rng.random() ** 2 if 0 < a < 1.7 else 0)
        prism("far", rect((r * math.cos(a), r * math.sin(a)), (w, w * rng.uniform(0.6, 1)), rng.uniform(0, 90)), -2, h)
    for i in range(46):  # nearer roofs hide the edge of the map
        a = 2 * math.pi * i / 46
        r = rng.uniform(62, 78)
        h = rng.uniform(5, 10)
        q = rect((r * math.cos(a), r * math.sin(a) + 2), (rng.uniform(8, 13), rng.uniform(7, 10)), math.degrees(-a))
        prism("panel", q, -2, h)
        if math.cos(a) < 0.1:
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


def dump_mesh():
    """Triangles for the web page: whole centimetres keep the file small."""
    out = {}
    tris = 0
    for g in parts:
        if g == "far":
            pass
        me = bpy.data.objects["GB_" + g].data
        me.calc_loop_triangles()
        seen, v, idx = {}, [], []
        for t in me.loop_triangles:
            for i in t.vertices:
                c = tuple(round(q * 100) for q in me.vertices[i].co)
                if c not in seen:
                    seen[c] = len(v) // 3
                    v += [c[0], c[2], c[1]]
                idx.append(seen[c])
        tris += len(idx) // 3
        out[g] = {"grey": GREY[g], "v": v, "i": idx}
    (OUT / "greybox_mesh.json").write_text(json.dumps(out, separators=(",", ":")))
    return tris


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    ground()
    buildings()
    platforms_and_stairs()
    for item in SPEC["covers"]:
        cover(item)
    church()
    viaduct()
    dress()
    distance()
    make()
    n = dump_mesh()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "greybox.blend"), compress=True)
    print(f"GREYBOX {n} triangles in {len(parts)} groups")

"""Everything around the finished corner: closed openings, blocking props, city blocks, landmarks, vehicles and the vista.

Nothing here changes where a player may walk. Every doorway that is not a route is shut, boarded, walled up or stacked with goods.
"""
import math
import random

import bpy

import bridge as R
import kit as K
import sculpt as C
import signs as N
import vehicles
from mathutils import Vector
import look as L
from kit import G, Wall, piece



# Closed openings -------------------------------------------------------------
def shutters(w, line, d, rng):
    """Two louvred leaves shut across a window."""
    u0, u1 = min(q[0] for q in line), max(q[0] for q in line)
    y0 = min(q[1] for q in line)
    mid = (u0 + u1) / 2
    w.panel("shutter", line, [], d)
    for a, b in ((u0 + 0.02, mid - 0.015), (mid + 0.015, u1 - 0.02)):
        top = min(K.top_at(line, a + 0.02), K.top_at(line, b - 0.02)) - 0.03
        for x0, x1, h0, h1 in ((a, a + 0.07, y0, top), (b - 0.07, b, y0, top), (a + 0.07, b - 0.07, y0, y0 + 0.09), (a + 0.07, b - 0.07, top - 0.08, top)):
            w.block("shutter", x0, x1, h0, h1, d, d + 0.045, 0.01)
        n = max(3, round((top - y0) / 0.16))
        for k in range(1, n):
            y = y0 + 0.09 + (top - y0 - 0.17) * k / n
            K.face("shutter", [w.p(a + 0.07, y, d + 0.035), w.p(b - 0.07, y, d + 0.035), w.p(b - 0.07, y + 0.1, d + 0.004), w.p(a + 0.07, y + 0.1, d + 0.004)], w.dir(0, 0.4, 1))


def sack(w, u, y, d, r=0.32, h=0.2, m="jute"):
    """A full rice sack lying flat: round in the middle, pinched and tied at both ends."""
    K.stone()
    half, n = 0.15, 8
    rows = []
    for t, q in ((-1.0, 0.25), (-0.93, 0.62), (-0.6, 0.96), (0.0, 1.0), (0.6, 0.96), (0.93, 0.62), (1.0, 0.25)):
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            c, e = math.cos(a), math.sin(a)
            sq = lambda v: math.copysign(abs(v) ** 0.7, v)  # flatter than a circle, because the next sack presses on it
            ring.append(w.p(u + t * r, y + h * 0.5 + sq(e) * h * 0.52 * q, d - half + sq(c) * half * q))
        rows.append(ring)
    for p, q in zip(rows, rows[1:]):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            K.face(m, [p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]], w.dir(0, math.sin(a), math.cos(a)))
    K.face(m, rows[0], w.dir(-1, 0, 0))
    K.face(m, rows[-1], w.dir(1, 0, 0))


def barrel(w, u, d, r=0.24, h=0.78, y=0.0):
    c = w.at(u, d)
    K.turned("crate", c, [(r * 0.82, y), (r, y + h * 0.35), (r, y + h * 0.65), (r * 0.82, y + h)], 10)
    for t in (0.1, 0.3, 0.7, 0.9):
        q = r * (0.82 + 0.18 * min(1, min(t, 1 - t) / 0.35)) + 0.008
        K.turned("iron", c, [(q, y + h * t - 0.02), (q, y + h * t + 0.02)], 10, cap=False)


def box(w, u0, u1, y0, y1, d0, d1):
    """A nailed packing case."""
    w.block("crate", u0, u1, y0, y1, d0, d1 - 0.03, 0.01)
    for a, b, c, e in ((u0, u0 + 0.08, y0, y1), (u1 - 0.08, u1, y0, y1), (u0 + 0.08, u1 - 0.08, y0, y0 + 0.08), (u0 + 0.08, u1 - 0.08, y1 - 0.08, y1)):
        w.block("crate", a, b, c, e, d1 - 0.03, d1, 0.008)


def blocked(w, line, d, how, rng):
    """Fill an arch so nobody expects to walk through it. d is the back of the recess, 0 the wall face."""
    keep = K._card
    u0, u1 = min(q[0] for q in line), max(q[0] for q in line)
    y1 = max(q[1] for q in line)
    piece("blockers")
    K.plank_door(w, line, d + 0.06, rng, straps=how == "door")
    if how == "boards":
        for k, y in enumerate((0.75, 1.35, 1.95)):
            t = rng.uniform(-0.1, 0.1)
            w.slab("crate", [(u0 + 0.05, y - t), (u1 - 0.05, y + t), (u1 - 0.05, y + t + 0.19), (u0 + 0.05, y - t + 0.19)], d + 0.12, d + 0.17, 0.012)
            for u in (u0 + 0.16, u1 - 0.16):
                K.turned_out(w, "iron", u, y + (t if u > (u0 + u1) / 2 else -t) + 0.095, d + 0.165, 0.022, 0.015)
    elif how == "cargo":
        m = u0 + (u1 - u0) * 0.56
        box(w, u0 + 0.05, m - 0.02, 0.0, 0.82, d + 0.12, 0.02)
        box(w, m + 0.02, u1 - 0.05, 0.0, 0.62, d + 0.12, -0.04)
        box(w, u0 + 0.2, m + 0.12, 0.83, 1.45, d + 0.12, -0.05)
        sack(w, m + (u1 - m) / 2, 0.62, -0.06, (u1 - m) * 0.4)
    elif how == "sacks":
        r = (u1 - u0) / 4 - 0.02
        for row in range(4):
            for k in range(2 if row % 2 == 0 else 1):
                u = u0 + (u1 - u0) * (0.27 + 0.46 * k if row % 2 == 0 else 0.5)
                sack(w, u + rng.uniform(-0.03, 0.03), 0.205 * row, 0.0 - 0.02 * row, r)
        barrel(w, u1 - 0.27, -0.17) if u1 - u0 > 2.2 else None
    if keep:
        piece(keep)


# City blocks of 2026 ---------------------------------------------------------
def rolap(w, a, b, y0, y1, d):
    """A roll-up steel shutter, always down. The slats are one folded sheet."""
    n = max(5, round((y1 - y0 - 0.12) / 0.17))
    K.stone()
    y, h = y0 + 0.1, (y1 - y0 - 0.1) / n
    for k in range(n):
        p = [(y + h * k, d), (y + h * (k + 0.2), d + 0.035), (y + h * (k + 0.85), d + 0.035), (y + h * (k + 1), d)]
        for (q, e), (r, f) in zip(p, p[1:]):
            K.face("rolap", [w.p(a, q, e), w.p(b, q, e), w.p(b, r, f), w.p(a, r, f)], w.dir(0, (e - f) / 0.035, 1))
    w.block("steel", a, b, y0, y0 + 0.1, d, d + 0.06, 0.012)
    for u in (a, b - 0.07):
        w.block("steel", u, u + 0.07, y0, y1, d, d + 0.08, 0.01)
    w.block("rolap", a, b, y1 - 0.02, y1 + 0.3, d - 0.1, d + 0.16, 0.03)
    w.block("iron", (a + b) / 2 - 0.06, (a + b) / 2 + 0.06, y0 + 0.03, y0 + 0.13, d + 0.06, d + 0.09, 0.01)


def walled(w, a, b, y0, y1, d, rng):
    """A shopfront closed for good with hollow blocks."""
    rows, y = max(1, round((y1 - y0) / 0.29)), y0
    h = (y1 - y0) / rows
    for r in range(rows):
        u = a - (0.24 if r % 2 else 0)
        while u < b - 0.01:
            e = min(u + 0.48, b)
            if e - max(u, a) > 0.05:
                w.block("chb", max(u, a) + 0.006, e - 0.006, y + 0.006, y + h - 0.006, d - 0.05, d + rng.uniform(-0.008, 0.01), 0)
            u += 0.48
        y += h


def gate(w, a, b, y0, y1, d):
    """Sheeted steel gate: nobody sees or shoots through it."""
    m = (a + b) / 2
    w.block("paint2", a, b, y0, y1, d - 0.04, d, 0)
    for u0, u1 in ((a, m - 0.012), (m + 0.012, b)):
        for x0, x1, h0, h1 in ((u0, u0 + 0.06, y0, y1), (u1 - 0.06, u1, y0, y1), (u0, u1, y0, y0 + 0.07), (u0, u1, y1 - 0.07, y1), (u0, u1, y0 + 0.95, y0 + 1.02)):
            w.block("steel", x0, x1, h0, h1, d, d + 0.045, 0.008)
        n = max(3, round((u1 - u0) / 0.16))
        for k in range(1, n):
            u = u0 + (u1 - u0) * k / n
            w.block("steel", u - 0.014, u + 0.014, y0 + 1.02, y1 - 0.07, d, d + 0.03, 0)


def awning(w, a, b, y, reach, rng):
    """Corrugated sheet on two struts, above head height."""
    m = rng.choice(("tin", "tarp", "tin"))
    n = max(6, round((b - a) / 0.16)) if m == "tin" else 4
    for k in range(n):
        u0, u1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        um, up = (u0 + u1) / 2, 0.035 if m == "tin" else 0.0
        for p, q, s, t in ((u0, um, 0, up), (um, u1, up, 0)):
            quad = [w.p(p, y + s, 0), w.p(q, y + t, 0), w.p(q, y - 0.32 + t, reach), w.p(p, y - 0.32 + s, reach)]
            K.face(m, quad, w.dir((s - t) * 6, 1, 0.3))
            K.face(m, quad, w.dir((t - s) * 6, -1, -0.3))
    if m == "tarp":
        for k in range(8):
            u0, u1 = a + (b - a) * k / 8, a + (b - a) * (k + 1) / 8
            w.slab("tarp", [(u0, y - 0.31), (u0, y - 0.46), ((u0 + u1) / 2, y - 0.53), (u1, y - 0.46), (u1, y - 0.31)], reach - 0.012, reach, 0, back=True)
    for u in (a + 0.12, b - 0.12):
        w.bar("steel", (u, y - 0.62, 0.02), (u, y - 0.32, reach * 0.85), 0.016, 4)


_next = {}


def board(w, a, b, y0, y1, rng, d=0.02):
    """Each bay of a building is another business, in the order listed in signs.py."""
    names = N.SIGNS.get(K.zone, N.SPARE)
    k = _next[K.zone] = _next.get(K.zone, -1) + 1
    spec = names[k % len(names)]
    if spec:  # many small shops have no sign at all
        long = min(b - a, 3.4)   # a board is as long as its shop could pay for, not as long as the wall
        m = (a + b) / 2
        N.board(w, m - long / 2, m + long / 2, y0, y1, spec, d)


def shop(bid, spec):
    """Concrete shophouse, matte and lived in: shutters down below, framed windows and window units above."""
    K.zone = bid
    rng = random.Random(sum(map(ord, bid)))
    poly, top, base = G.ccw(spec["poly"]), spec["top"], spec.get("base", 0)
    flags = G.exposed(poly, bid)
    piece("shop_2026")
    first = min(3.5, top - 0.9)
    n = len(poly)
    K.prism("concrete", G.offset(poly, [-0.34 if f else 0 for f in flags]), base, first)
    K.band("concrete", poly, flags, [(-0.34, first - 0.32), (0.0, first - 0.32), (0.06, first - 0.26), (0.06, first - 0.04), (0.12, first), (-0.34, first)])
    out = 0.4 if top > 6 else 0.0
    body = G.offset(poly, [out if f else 0 for f in flags])
    K.prism("paint", body, first, top)
    K.band("concrete", body, flags, [(-0.05, top - 0.15), (0.12, top - 0.1), (0.12, top + 0.02), (0.05, top + 0.06), (0.05, top + 0.5), (0.1, top + 0.54), (0.1, top + 0.62), (-0.14, top + 0.62), (-0.14, top)])
    floors = [first + 3.1 * k for k in range(4) if first + 3.1 * k + 2.3 < top]
    for y in floors[1:]:
        K.band("concrete", body, flags, [(-0.02, y - 0.16), (0.14, y - 0.12), (0.14, y + 0.04), (0.08, y + 0.08), (-0.02, y + 0.08)])
    for i in range(n):
        if not flags[i]:
            continue
        w = Wall(poly[i], poly[(i + 1) % n])
        k = max(1, round(w.len / 3.3))
        for q in range(k + 1):
            u = min(max(w.len * q / k, 0.17), max(w.len - 0.17, 0.17))
            w.block("concrete", u - 0.17, u + 0.17, base, first - 0.3, -0.34, 0.07, 0.025)
            w.block("concrete", u - 0.2, u + 0.2, base, 0.42, -0.02, 0.1, 0.025) if base < 0.1 else None
        for q in range(k):
            a, b = w.len * q / k + 0.17, w.len * (q + 1) / k - 0.17
            h1 = min(2.55, first - 0.55)
            if b - a < 0.9 or base > 0.1:
                w.panel("concrete", [(a, base), (b, base), (b, first - 0.3), (a, first - 0.3)], [], 0)
                continue
            w.panel("concrete", [(a, h1), (b, h1), (b, first - 0.3), (a, first - 0.3)], [], 0)
            w.block("concrete", a, b, 0, 0.09, -0.34, 0.04, 0.02)
            kind = rng.choice(("rolap", "stock", "gate", "rolap", "stock", "walled", "gate"))
            if kind == "gate":
                gate(w, a, b, 0.09, h1, -0.2)
            elif kind == "walled":
                walled(w, a, b, 0.09, h1, -0.1, rng)
                for q_ in range(rng.randint(1, 3)):  # theatre bills and notices, one group per wall
                    u, y = a + 0.4 + 0.62 * q_ + rng.uniform(-0.05, 0.05), 1.25 + rng.uniform(-0.1, 0.25)
                    if u + 0.5 < b:
                        K.face("poster", [w.p(u, y, -0.085), w.p(u + 0.5, y, -0.085), w.p(u + 0.5, y + 0.68, -0.085), w.p(u, y + 0.68, -0.085)], w.dir(0, 0, 1))
            else:
                rolap(w, a, b, 0.09, h1 - 0.02, -0.22)
            if kind == "stock":  # goods left against the shutter
                piece("blockers")
                u = a + 0.32
                while u < b - 0.3:
                    if rng.random() < 0.5:
                        for r in range(rng.randint(2, 4)):
                            w.block("plastic", u - 0.26, u + 0.26, 0.09 + 0.3 * r, 0.375 + 0.3 * r, -0.2, 0.08 - rng.uniform(0, 0.04), 0.03)
                    else:
                        for r in range(rng.randint(2, 3)):
                            sack(w, u, 0.09 + 0.2 * r, 0.06, 0.28)
                    u += 0.6
                piece("shop_2026")
            if kind in ("rolap", "walled") and rng.random() < 0.4:
                N.card_on(w, (a + b) / 2 + rng.uniform(-0.3, 0.3), 1.35, -0.13 if kind == "rolap" else -0.08, rng.choice(N.CARDS))
            if first >= 3.4 and rng.random() < 0.5:
                awning(w, a, b, 3.42, rng.uniform(0.7, 1.0), rng)
            elif first >= 3.4 and b - a > 1.6:
                board(w, a + 0.15, b - 0.15, 2.68, 3.4, rng)
        if not floors:
            continue
        v = Wall(body[i], body[(i + 1) % n])
        k = max(1, round(v.len / 2.8))
        for y in floors:
            for q in range(k):
                a, b = v.len * q / k, v.len * (q + 1) / k
                if b - a < 1.3:
                    continue
                window(v, a + 0.42, b - 0.42, y + 0.85, y + 2.2, rng)
        for u in (0.12, v.len - 0.12):
            v.block("concrete", u - 0.12, u + 0.12, first, top - 0.1, -0.02, 0.06, 0.02)
        u = v.len * 0.5 / k if k > 1 else v.len - 0.35
        v.bar("steel", (v.len / k + 0.02 if k > 1 else u, first, 0.07), (v.len / k + 0.02 if k > 1 else u, top, 0.07), 0.045, 6)  # rain pipe
    cx, cz = sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n
    if top > 6 and any(flags):
        K.turned("steel", (cx + 1, cz), [(0.8, top + 0.5), (0.84, top + 1.1), (0.8, top + 1.2), (0.84, top + 1.8), (0.8, top + 2.2), (0.25, top + 2.5)], 14)
        for s in ((-0.6, -0.6), (0.6, -0.6), (0.6, 0.6), (-0.6, 0.6)):
            K.tube("steel", (cx + 1 + s[0], cz + s[1], top), (cx + 1 + s[0], cz + s[1], top + 0.55), 0.05, 4)
        K.prism("paint", G.rect((cx - 1.8, cz + 0.6), (2.4, 2.0)), top, top + 2.2)
        K.prism("tin", G.rect((cx - 1.8, cz + 0.6), (2.9, 2.5)), top + 2.2, top + 2.3)


def window(v, a, b, y0, y1, rng):
    """Aluminium sliding window behind bars, with a sill, a hood and sometimes a window unit. The glass is solid."""
    v.panel("glass", [(a, y0), (b, y0), (b, y1), (a, y1)], [], 0.015)
    m = (a + b) / 2
    for x0, x1, h0, h1 in ((a - 0.05, a + 0.02, y0, y1), (b - 0.02, b + 0.05, y0, y1), (a, b, y0 - 0.02, y0 + 0.05), (a, b, y1 - 0.05, y1 + 0.02), (m - 0.03, m + 0.03, y0, y1)):
        v.block("white", x0, x1, h0, h1, 0, 0.06, 0)
    v.block("concrete", a - 0.12, b + 0.12, y0 - 0.12, y0 - 0.02, 0, 0.16, 0.02)
    v.block("concrete", a - 0.12, b + 0.12, y1 + 0.06, y1 + 0.16, 0, 0.42, 0.025)
    t = rng.random()
    if t < 0.4:  # window unit on a bracket
        v.block("white", a + 0.08, a + 0.72, y0 + 0.02, y0 + 0.46, 0, 0.42, 0.03)
        for k in range(5):
            v.strip("steel", a + 0.13, a + 0.67, y0 + 0.08 + 0.075 * k, y0 + 0.105 + 0.075 * k, 0.424)
    if t > 0.3:
        n = max(4, round((b - a) / 0.2))
        for k in range(n + 1):
            u = a + (b - a) * k / n
            v.strip("steel", u - 0.011, u + 0.011, y0, y1, 0.13 if t > 0.4 else 0.08)
        for y in (y0 + 0.1, (y0 + y1) / 2, y1 - 0.1):
            v.block("steel", a, b, y - 0.013, y + 0.013, 0.1 if t > 0.4 else 0.05, 0.14 if t > 0.4 else 0.09, 0)


# The seam between eras ---------------------------------------------------------
def civic(bid, spec):
    """Escolta art deco: stepped piers, tall windows with closed louvres, shut bronze-studded doors."""
    K.zone = bid
    rng = random.Random(sum(map(ord, bid)) + 5)
    poly, top = G.ccw(spec["poly"]), spec["top"]
    flags = G.exposed(poly, bid)
    piece("civic")
    n = len(poly)
    K.prism("plaster", G.offset(poly, [-0.32 if f else 0 for f in flags]), 0, 3.6)
    K.prism("plaster", poly, 3.6, top)
    K.prism("plaster", G.offset(poly, [-0.7] * n), top, top + 0.8)
    K.band("stone", poly, flags, [(-0.32, 3.5), (0.05, 3.5), (0.05, 3.6), (0.2, 3.72), (0.32, 3.76), (0.32, 3.94), (0.1, 4.02), (-0.05, 4.02)])
    K.band("stone", poly, flags, [(-0.05, top - 0.75), (0.08, top - 0.75), (0.08, top - 0.55), (0.18, top - 0.45), (0.18, top - 0.25), (0.34, top - 0.12), (0.34, top + 0.06), (-0.1, top + 0.06)])
    for i in range(n):
        if not flags[i]:
            continue
        w = Wall(poly[i], poly[(i + 1) % n])
        k = max(1, round(w.len / 3.1))
        prow = bid == "S_Teatro" and 4.1 < w.len < 4.3 and poly[i][1] < -29
        if prow:
            k = 1
        for q in range(k + 1):
            u = min(max(w.len * q / k, 0.26), max(w.len - 0.26, 0.26))
            w.block("stone", u - 0.26, u + 0.26, 0, 0.62, -0.05, 0.12, 0.03)
            w.block("stone", u - 0.24, u + 0.24, 0.62, top - 0.75, -0.05, 0.07, 0.025)
            for e in (-0.12, 0.0, 0.12):  # flutes stop at a stepped head
                w.block("stone", u + e - 0.04, u + e + 0.04, 4.15, top - 0.85, 0.06, 0.12, 0.018)
            w.block("stone", u - 0.17, u + 0.17, top + 0.06, top + 0.55, -0.3, 0.1, 0.04)
        for q in range(k):
            a, b = w.len * q / k + 0.26, w.len * (q + 1) / k - 0.26
            box_ = [(a, 0), (b, 0), (b, 3.52), (a, 3.52)]
            if b - a < 1.2:
                w.panel("plaster", box_, [], 0)
                continue
            m, r = (a + b) / 2, min((b - a) * 0.38, 1.05)
            line = K.arch_line(m - r, m + r, 0, 3.0, rise=r * 0.8)
            arch = line[1:] + line[:1]
            w.panel("plaster", [(a, 0)] + arch[::-1] + [(b, 0), (b, 3.52), (a, 3.52)], [], 0)
            w.reveal("stone", arch, 0, -0.32, closed=False)
            K.surround(w, m - r, m + r, 0, 3.0, r * 0.8, rng, width=0.18)
            blocked(w, line, -0.32, "door" if prow else rng.choice(("door", "door", "boards", "sacks", "cargo")), rng)
            y0, y1 = 4.45, top - 1.05
            if y1 - y0 < 0.9:
                continue
            tall = [(m - r, y0), (m + r, y0), (m + r, y1), (m - r, y1)]
            shutters(w, tall, 0.02, rng)
            for x0, x1, h0, h1 in ((m - r - 0.12, m - r, y0 - 0.1, y1 + 0.12), (m + r, m + r + 0.12, y0 - 0.1, y1 + 0.12), (m - r, m + r, y1, y1 + 0.12)):
                w.block("stone", x0, x1, h0, h1, 0, 0.12, 0.02)
            w.run("stone", m - r - 0.2, m + r + 0.2, [(0, y0 - 0.16), (0.12, y0 - 0.16), (0.2, y0 - 0.06), (0.2, y0), (0, y0)])
            for t in range(3):  # sunburst panel over the window
                h = 0.34 - 0.09 * t
                w.block("stone", m - r * (0.7 - 0.2 * t), m + r * (0.7 - 0.2 * t), y1 + 0.16, y1 + 0.2 + h * 0.4, 0, 0.05 + 0.03 * t, 0.012)
        if prow:  # the theatre fin, seen first from the attackers' spawn
            c = w.len / 2
            w.block("signboard", -0.3, w.len + 0.3, 3.5, 4.35, 0.1, 1.35, 0.05, back=True)
            w.block("steel", -0.4, w.len + 0.4, 3.32, 3.5, 0.05, 1.45, 0.03, back=True)
            f = Wall(w.at(-0.3, 1.35), w.at(w.len + 0.3, 1.35), outward=w.n)
            if abs(w.n[0]) < 0.1:
                N.write(f, "TEATRO", "Limelight", f.len / 2, 3.67, 0.54, 0, "gilt", "ink_black", 0.05)
            for s, h in ((0.5, 1.6), (0.34, 2.6), (0.18, 3.5)):
                w.block("stone", c - s, c + s, 4.6, top + h, 0, 0.5 + (0.5 - s) * 1.8, 0.04)


# Landmarks -------------------------------------------------------------------
def church():
    """The baroque front that leads to A, with a bell tower. Seen over the arcade, so relief is deep and simple."""
    piece("church")
    K.zone = ""
    rng = random.Random(1)
    x, z = -25.5, 40.0
    K.prism("plaster", G.rect((x, z + 6.2), (13, 11.6)), -1, 11.4)
    piece("roof_1896")
    K.teja_roof(G.rect((x, z + 6.2), (13, 11.6)), 11.4, 3.4, [0.4] * 4, step=0.55)
    piece("church")
    f = Wall((x - 7.2, z), (x + 7.2, z), outward=(0, -1))
    f.block("plaster", 0, 14.4, -1, 11.6, -0.6, 0.3, 0.04)
    d = 0.3
    ent = lambda y: [(0.2, y), (d + 0.1, y), (d + 0.1, y + 0.16), (d + 0.18, y + 0.2), (d + 0.18, y + 0.42), (d + 0.5, y + 0.56), (d + 0.5, y + 0.68), (0.2, y + 0.72)]
    for y in (6.0, 11.0):
        f.run("stone", -0.1, 14.5, ent(y))
        for k in range(36):  # dentils
            u = 0.2 + 14.0 * k / 35
            f.block("stone", u - 0.09, u + 0.09, y + 0.24, y + 0.42, d + 0.15, d + 0.34, 0)
    f.block("stone", -0.1, 14.5, -1, 0.7, 0, d + 0.3, 0.06)
    for u in (0.8, 4.35, 10.05, 13.6):
        for y0, y1 in ((0.7, 6.0), (6.72, 11.0)):
            for s in (-0.37, 0.37):
                h = y1 - y0
                K.turned("stone", f.at(u + s, d + 0.3), [(0.36, y0), (0.36, y0 + 0.16), (0.29, y0 + 0.26), (0.31, y0 + 0.36), (0.25, y0 + 0.44), (0.265, y0 + h * 0.4), (0.22, y1 - 0.62),
                                                          (0.27, y1 - 0.58), (0.24, y1 - 0.5), (0.36, y1 - 0.18), (0.4, y1 - 0.14), (0.4, y1)], 10)
            f.block("stone", u - 0.78, u + 0.78, y0, y0 + 0.14, d, d + 0.72, 0.03)

    def opening(m, r, y0, y1, door):
        line = K.arch_line(m - r, m + r, y0, y1)
        if door:
            K.plank_door(f, line, d + 0.03, rng)
        else:
            shutters(f, line, d + 0.02, rng)
        K.surround(f, m - r, m + r, y0, y1, r, rng, width=0.28, d=d + 0.16, stones=9)
        f.run("stone", m - r - 0.4, m + r + 0.4, [(d, y1 + 0.5), (d + 0.2, y1 + 0.5), (d + 0.34, y1 + 0.64), (d + 0.34, y1 + 0.74), (d, y1 + 0.78)])
    opening(7.2, 1.35, 0.7, 4.9, True)
    opening(7.2, 1.05, 7.5, 10.1, False)
    for u in (2.6, 11.8):
        opening(u, 0.72, 7.6, 9.8, False)
        opening(u, 0.72, 1.4, 4.4, False)
    y = 8.0
    for u in (5.5, 8.9):  # saints in shell niches
        K.turned("stone", f.at(u, d + 0.16), [(0.22, y), (0.24, y + 0.1), (0.2, y + 0.5), (0.2, y + 0.95), (0.23, y + 1.1), (0.08, y + 1.25), (0.13, y + 1.38), (0.1, y + 1.52), (0.02, y + 1.58)], 8)
        f.block("stone", u - 0.3, u + 0.3, y - 0.2, y, d, d + 0.4, 0.04)
    gable = [(1.2, 11.7), (13.2, 11.7), (12.9, 12.5), (12.0, 12.9), (11.0, 13.2), (10.5, 14.1), (9.9, 15.0), (8.7, 15.9), (7.2, 16.4), (5.7, 15.9), (4.5, 15.0), (3.9, 14.1), (3.4, 13.2), (2.4, 12.9), (1.5, 12.5)]
    f.slab("plaster", gable, -0.5, d, 0.05, back=True)
    for a, b in zip(gable[2:-1], gable[3:]):
        k = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / k * 0.17, (b[0] - a[0]) / k * 0.17
        f.slab("stone", [(a[0] + nx, a[1] + ny), (a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny), (b[0] + nx, b[1] + ny)], -0.55, d + 0.16, 0.04, back=True)
    rose = lambda r, n: [(7.2 + r * math.cos(2 * math.pi * k / n), 13.5 + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    f.panel("capiz", rose(0.85, 16), [], d + 0.03)
    for k in range(16):
        a, b = rose(0.85, 16)[k], rose(0.85, 16)[(k + 1) % 16]
        c, e = rose(1.12, 16)[(k + 1) % 16], rose(1.12, 16)[k]
        f.slab("stone", [a, b, c, e], d, d + 0.17, 0.03)
    for k in range(8):
        t = math.pi * k / 4
        f.slab("stone", [(7.2 + 0.2 * math.cos(t) - 0.04 * math.sin(t), 13.5 + 0.2 * math.sin(t) + 0.04 * math.cos(t)), (7.2 + 0.2 * math.cos(t) + 0.04 * math.sin(t), 13.5 + 0.2 * math.sin(t) - 0.04 * math.cos(t)),
                         (7.2 + 0.86 * math.cos(t) + 0.04 * math.sin(t), 13.5 + 0.86 * math.sin(t) - 0.04 * math.cos(t)), (7.2 + 0.86 * math.cos(t) - 0.04 * math.sin(t), 13.5 + 0.86 * math.sin(t) + 0.04 * math.cos(t))], d + 0.03, d + 0.1, 0.01)
    f.block("iron", 7.11, 7.29, 16.3, 18.3, -0.2, -0.02, 0.02, back=True)
    f.block("iron", 6.55, 7.85, 17.4, 17.58, -0.2, -0.02, 0.02, back=True)
    for u in (0.5, 13.9):
        K.turned("stone", f.at(u, 0), [(0.36, 11.7), (0.36, 12.1), (0.16, 12.2), (0.34, 12.6), (0.36, 12.9), (0.14, 13.2), (0.2, 13.4), (0.02, 13.8)], 10)
    tx, tz, y = x + 10.6, z + 2.4, -1.0
    for k, (r, h) in enumerate(((3.3, 8.6), (3.0, 5.0), (2.7, 4.4), (2.3, 3.6))):
        p = G.ring((tx, tz), r, 8)
        K.prism("plaster", p, y, y + h)
        K.band("stone", p, [True] * 8, [(-0.02, y + h - 0.6), (0.1, y + h - 0.6), (0.1, y + h - 0.42), (0.34, y + h - 0.24), (0.34, y + h - 0.06), (0.1, y + h), (-0.02, y + h)])
        for i in range(8):
            g = Wall(p[i], p[(i + 1) % 8])
            for u, s in ((0, 1), (g.len, -1)):
                g.block("stone", min(u, u + s * 0.26), max(u, u + s * 0.26), y, y + h - 0.6, -0.02, 0.1, 0.02)
            m = g.len / 2
            line = K.arch_line(m - 0.52, m + 0.52, y + h * 0.3, y + h * 0.8, steps=6)
            shutters(g, line, 0.01, rng)
            K.surround(g, m - 0.52, m + 0.52, y + h * 0.3, y + h * 0.8, 0.52, rng, width=0.17, d=0.1, stones=5)
            if k in (1, 2) and g.n[1] < 0.5:
                b = g.at(m, 0.12)
                q = y + h * 0.42
                K.turned("bronze", b, [(0.36, q), (0.33, q + 0.08), (0.24, q + 0.3), (0.2, q + 0.55), (0.08, q + 0.68)], 10)
        y += h
    K.turned("teja", (tx, tz), [(2.62, y), (2.5, y + 0.7), (2.05, y + 1.5), (1.3, y + 2.15), (0.7, y + 2.4)], 16, lambda a, k, r: r * (1 + 0.03 * abs(math.cos(a * 4))))
    K.turned("stone", (tx, tz), [(0.62, y + 2.35), (0.62, y + 3.1), (0.78, y + 3.2), (0.5, y + 3.5), (0.12, y + 4.0)], 8)
    K.tube("iron", (tx, tz, y + 3.9), (tx, tz, y + 5.3), 0.05, 4)
    K.tube("iron", (tx - 0.4, tz, y + 4.8), (tx + 0.4, tz, y + 4.8), 0.05, 4)


def viaduct():
    """The LRT line: box girder, sound walls in panels, a train on the track and the ribbed station canopy."""
    piece("lrt")
    K.zone = ""
    v = next(r for r in G.SPEC["roofs"] if r["id"] == "LRT_Viaduct")
    (x0, z0), (x1, _), (_, z1), _ = v["poly"]
    c = (x0 + x1) / 2
    for s in range(11):  # one span each, so far ones can be skipped
        K.zone = f"span{s}"
        a, b = z0 + (z1 - z0) * s / 11, z0 + (z1 - z0) * (s + 1) / 11
        w = Wall((c, b), (c, a), outward=(-1, 0))
        w.run("concrete", 0.02, w.len - 0.02, [(-1.5, 6.0), (1.5, 6.0), (1.9, 6.75), (3.2, 6.95), (3.2, 7.3), (-3.2, 7.3), (-3.2, 6.95), (-1.9, 6.75)])
        for side in (1, -1):
            g = Wall((x0, b), (x0, a)) if side > 0 else Wall((x1, a), (x1, b))
            for k in range(4):
                p, q = g.len * k / 4, g.len * (k + 1) / 4
                g.block("concrete", p + 0.02, q - 0.02, 7.0, 8.2, -0.22, 0.04, 0.03, back=True)
                g.block("lrtblue", p + 0.14, q - 0.14, 7.62, 7.86, 0.03, 0.06, 0.01)
            g.run("concrete", 0, g.len, [(-0.28, 8.2), (0.1, 8.2), (0.1, 8.28), (-0.28, 8.28)])
            g.bar("steel", (0, 6.82, 0.05), (g.len, 6.82, 0.05), 0.05, 6)
        for x in (c - 1.55, c - 0.45, c + 0.55, c + 1.65):
            K.prism("steel", [(x, a), (x + 0.09, a), (x + 0.09, b), (x, b)], 7.3, 7.44)
        if b < 11:
            K.prism("steel", G.rect((x0 + 0.1, b - 0.4), (0.2, 0.2)), 7.3, 11.4)
            K.prism("steel", G.rect((c - 1, b - 0.4), (4.4, 0.1)), 11.0, 11.12)
            K.tube("steel", (x0 + 0.1, b - 0.4, 10.0), (c - 1, b - 0.4, 11.0), 0.035, 4)
    K.zone = "canopy"
    a, b, s = 11.0, 36.0, 14
    arc = lambda r: [(c + (4.9 + r) * math.cos(math.pi * k / s), 9.6 + (2.45 + r) * math.sin(math.pi * k / s)) for k in range(s + 1)]
    n = 10
    for k in range(n):
        p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        for lift, hint in ((0.0, -1), (0.12, 1)):
            pts = arc(lift)
            K.stone()
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                mid = ((xa + xb) / 2 - c, (ya + yb) / 2 - 9.6)
                K.face("lrtblue" if lift else "white", [(xa, p, ya), (xb, p, yb), (xb, q, yb), (xa, q, ya)], (mid[0] * hint, 0, mid[1] * hint * 3))
        inner, outer = arc(-0.16), arc(0.0)
        for j in range(s):  # ribs
            K.face("steel", [(*inner[j][:1], p, inner[j][1]), (*inner[j + 1][:1], p, inner[j + 1][1]), (*outer[j + 1][:1], p, outer[j + 1][1]), (*outer[j][:1], p, outer[j][1])], (0, -1, 0))
            K.face("steel", [(inner[j][0], p, inner[j][1]), (inner[j + 1][0], p, inner[j + 1][1]), (inner[j + 1][0], p + 0.14, inner[j + 1][1]), (inner[j][0], p + 0.14, inner[j][1])], (c - inner[j][0], 0, -1))
        for sx in (-1, 1):
            K.tube("steel", (c + sx * 3.05, p, 7.3), (c + sx * 4.7, p, 9.75), 0.09, 6)
    f = Wall((c - 4.9, a), (c + 4.9, a), outward=(0, -1))
    out, inn = arc(0.14), arc(-0.75)
    for j in range(s):
        f.slab("lrtyellow", [(p[0] - c + 4.9, p[1]) for p in (out[j], out[j + 1], inn[j + 1], inn[j])], 0, 0.28, 0, back=True)
    K.zone = "train"
    for k in range(3):
        train(c - 1.0, -36.5 + 10.6 * k, 10.2, first=k == 2)


def train(x, z, length, first):
    y, w2 = 7.55, 1.22
    for s, w in ((1, Wall((x - w2, z + length), (x - w2, z))), (-1, Wall((x + w2, z), (x + w2, z + length)))):
        w.run("silver", 0, w.len, [(-w2, y), (0.0, y), (0.05, y + 0.5), (0.05, y + 1.9), (-0.12, y + 2.45), (-0.5, y + 2.7), (-w2, y + 2.76)])
        w.block("lrtblue", 0.02, w.len - 0.02, y + 0.42, y + 0.66, 0.04, 0.06, 0)
        w.block("lrtyellow", 0.02, w.len - 0.02, y + 0.7, y + 0.78, 0.04, 0.06, 0)
        for k in range(6):
            a = 0.4 + (w.len - 0.8) * k / 6
            b = a + (w.len - 0.8) / 6 - 0.2
            w.block("glass", a, b, y + (0.2 if k % 2 else 1.0), y + 1.8, 0.03, 0.065, 0.02)
    for zz, out in ((z, (0, -1)), (z + length, (0, 1))):
        e = Wall((x - w2, zz), (x + w2, zz), outward=out)
        e.slab("silver", [(0, y), (2 * w2, y), (2 * w2, y + 1.9), (2 * w2 - 0.17, y + 2.45), (2 * w2 - 0.5, y + 2.7), (0.5, y + 2.7), (0.17, y + 2.45), (0, y + 1.9)], -0.02, 0.1 if not first else 0.3, 0.08)
        e.block("glass", 0.25, 2 * w2 - 0.25, y + 1.05, y + 1.95, 0.0, 0.32 if first else 0.12, 0.05)


# Vehicles --------------------------------------------------------------------
def sides(ctr, size, yaw, grow=0.0):
    """Walls round a turned box: front (local -v), right, back, left."""
    q = G.ccw(G.rect(ctr, (size[0] + grow, size[1] + grow), yaw))
    return [Wall(q[i], q[(i + 1) % 4]) for i in range(4)]


def wheel(w, u, r, d, spokes=False):
    K.turned_out(w, "iron" if spokes else "rubber", u, r, d - 0.12, r, 0.0001, 16)
    ring_ = lambda q: [(u + q * math.cos(2 * math.pi * k / 16), r + q * math.sin(2 * math.pi * k / 16)) for k in range(16)]
    w.slab("iron" if spokes else "rubber", ring_(r), d - 0.3, d, 0.04)
    w.slab("iron" if spokes else "silver", ring_(r * 0.55), d, d + 0.02, 0.03)
    K.turned_out(w, "iron", u, r, d + 0.01, r * 0.2, 0.04)


def tranvia(c):
    """The 1896 tram, parked for good: canvas curtains are down on every side, so nobody sees through it."""
    piece("tranvia")
    K.zone = ""
    ctr, (W, D), yaw = c["center"], c["size"], c["yaw"]
    ws = sides(ctr, (W - 0.1, D - 0.1), yaw)
    K.prism("iron", G.rect(ctr, (W - 0.7, D - 1.0), yaw), 0.22, 0.5)
    K.prism("tram", G.rect(ctr, (W - 0.26, D - 0.26), yaw), 0.42, 2.45)
    K.prism("hardwood", G.rect(ctr, (W + 0.02, D + 0.02), yaw), 0.4, 0.5, 0.02)
    for w in ws:
        long = w.len > 3
        n = 6 if long else 2
        w.run("tram", 0.02, w.len - 0.02, [(-0.1, 0.5), (0.0, 0.5), (-0.03, 0.62), (0.03, 1.02), (0.03, 1.24), (-0.1, 1.24)])
        w.run("hardwood", -0.01, w.len + 0.01, [(-0.1, 1.24), (0.06, 1.24), (0.07, 1.29), (0.04, 1.34), (-0.1, 1.34)])
        w.block("gilt", 0.14, w.len - 0.14, 0.9, 0.925, 0, 0.04, 0)
        w.block("gilt", 0.14, w.len - 0.14, 1.15, 1.175, 0, 0.045, 0)
        for k in range(n + 1):
            u = 0.06 + (w.len - 0.12) * k / n
            w.block("hardwood", u - 0.055, u + 0.055, 0.5, 2.42, -0.08, 0.05, 0.02)
            for s in (-1, 1):
                if 0 <= k + (s - 1) / 2 < n:
                    w.slab("hardwood", [(u + s * 0.055, 2.18), (u + s * 0.055, 2.4), (u + s * 0.3, 2.4), (u + s * 0.22, 2.32)], -0.02, 0.03, 0.01)
        for k in range(n):
            a, b = 0.06 + (w.len - 0.12) * k / n + 0.06, 0.06 + (w.len - 0.12) * (k + 1) / n - 0.06
            down = 1.36
            for f in range(5):  # canvas hangs in soft folds and ends in a roll
                u0, u1 = a + (b - a) * f / 5, a + (b - a) * (f + 1) / 5
                p, q = (-0.05, -0.02) if f % 2 else (-0.02, -0.05)
                K.face("curtain", [w.p(u0, down, p), w.p(u1, down, q), w.p(u1, 2.4, -0.04), w.p(u0, 2.4, -0.04)], w.dir(0, 0, 1))
            w.bar("curtain", (a, down + 0.05, -0.01), (b, down + 0.05, -0.01), 0.05, 6)
            for u in (a + 0.16, b - 0.16):
                w.block("hardwood", u - 0.015, u + 0.015, down, down + 0.24, 0.02, 0.045, 0)
        w.run("hardwood", -0.16, w.len + 0.16, [(-0.1, 2.4), (0.12, 2.42), (0.2, 2.48), (0.2, 2.55), (-0.1, 2.62)])
        if long:
            w.block("hardwood", 0.35, w.len - 0.35, 0.3, 0.36, -0.1, 0.09, 0.015)
            for u in (w.len * 0.3, w.len * 0.7):
                wheel(w, u, 0.33, -0.1, True)
                w.block("iron", u - 0.55, u + 0.55, 0.36, 0.46, -0.2, -0.06, 0.02)
            K.piece("signs")
            m = w.len / 2
            N.art(w, [(m - 1.1, 0.56), (m + 1.1, 0.56), (m + 1.1, 0.90), (m - 1.1, 0.90)], N.ONES["tram"], m - 1.1, m + 1.1, 0.56, 0.90, 0.012)
            K.piece("tranvia")
        else:
            K.turned_out(w, "bronze", w.len / 2, 1.05, 0.03, 0.17, 0.13, 12)
            K.turned_out(w, "capiz", w.len / 2, 1.05, 0.155, 0.12, 0.02, 12)
            w.block("iron", 0.1, w.len - 0.1, 0.5, 0.62, 0.02, 0.1, 0.02)
    side = max(ws, key=lambda w: w.len)
    L_, m = side.len, -(W - 0.1) / 2
    arc = [(m + (W / 2 + 0.12) * math.cos(math.pi * k / 10), 2.55 + 0.26 * math.sin(math.pi * k / 10)) for k in range(11)]
    side.run("teal", -0.3, L_ + 0.3, arc)
    for s in (-1, 1):
        for k in range(8):
            u = 0.7 + (L_ - 1.4) * k / 8
            f = side if s > 0 else min((w for w in ws if w.len > 3), key=lambda w: w is side)
            f.block("capiz", u + 0.05, u + (L_ - 1.4) / 8 - 0.05, 2.76, 2.94, -W / 2 + 0.05, -W / 2 + 0.5, 0)
    side.block("hardwood", 0.6, L_ - 0.6, 2.7, 2.95, m - 0.47, m + 0.47, 0)
    side.run("teal", 0.45, L_ - 0.45, [(m + 0.62 * math.cos(math.pi * k / 6), 2.94 + 0.13 * math.sin(math.pi * k / 6)) for k in range(7)])
    side.bar("iron", (L_ * 0.5, 3.05, m), (L_ * 0.95, 4.6, m), 0.025, 5)


jeepney = vehicles.jeepney


def planter(c):
    """Tuff planter with a rolled stone rim, crowded with gumamela."""
    piece("planter")
    K.zone = ""
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    rng = random.Random(9)
    K.prism("adobe", G.offset(p, [-0.05] * 4), 0, c["top"] - 0.2)
    K.band("stone", p, [True] * 4, [(-0.05, 0), (0.03, 0), (0.03, 0.12), (-0.04, 0.18), (-0.05, 0.18)])
    K.band("stone", p, [True] * 4, [(-0.05, 0.6), (0.0, 0.62), (0.05, 0.7), (0.05, 0.8), (0.0, 0.85), (-0.14, 0.85), (-0.14, 0.75)])
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        n = max(2, round(w.len / 0.45))
        for r in range(2):
            for k in range(n):
                w.block("adobe", w.len * k / n + 0.004, w.len * (k + 1) / n - 0.004, 0.18 + 0.21 * r, 0.385 + 0.21 * r, -0.06, 0.0 + rng.uniform(-0.01, 0.01), 0.02)
    w = max((Wall(p[i], p[(i + 1) % 4]) for i in range(4)), key=lambda q: q.len)
    for k in range(7):
        ctr = w.at(w.len * (k + 0.5) / 7, -c["size"][0] / 2 + rng.uniform(-0.12, 0.12))
        shrub(ctr, 0.74, rng.uniform(0.22, 0.29), rng)


def shrub(c, y, r, rng, flowers=True):
    for k in range(13):
        a, up = rng.uniform(0, 6.28), rng.uniform(0.2, 1.0)
        co, si = math.cos(a), math.sin(a)
        reach = r * (1.25 - 0.6 * up)
        h = y + r * 1.5 * up
        pt = lambda f, o, q: (c[0] + f * co - o * si, c[1] + f * si + o * co, q)
        for side in (1, -1):
            K.face("leaf", [pt(reach * 0.15, 0, h - 0.12), pt(reach * 0.65, 0.075, h), pt(reach * 1.1, 0, h - 0.04), pt(reach * 0.65, -0.075, h)], (0, 0, side))
    if flowers:
        for k in range(3):
            a, q = rng.uniform(0, 6.28), rng.uniform(0.3, 0.9) * r
            K.turned("petal_red", (c[0] + q * math.cos(a), c[1] + q * math.sin(a)), [(0.015, y + r * 1.35), (0.085, y + r * 1.35 + 0.05), (0.03, y + r * 1.35 + 0.04)], 6)


# Cover on the new side ---------------------------------------------------------
def booth(c):
    """LRT ticket booth, closed for the day: one rounded steel shell, tiled base, shutters down, a bent canopy and a sign box."""
    piece("booth")
    K.zone = "booth"
    top = c["top"]
    p = G.ccw(G.rect(c["center"], c["size"]))
    q = C.round_poly(p, 0.34, 6)
    n = len(q)
    every = [True] * n
    ring = lambda poly, y: [(x, z, y) for x, z in poly]
    K.prism("concrete", G.offset(p, [-0.16] * 4), 0, 2.7)
    K.band("concrete", q, every, [(-0.14, 0), (0.05, 0), (0.05, 0.10), (0.02, 0.15), (-0.02, 0.17)])
    K.band("tile", q, every, [(-0.14, 0.15), (0.0, 0.15), (0.0, 0.92), (-0.14, 0.92)])
    K.band("steel", q, every, [(-0.14, 0.90), (0.05, 0.90), (0.10, 0.93), (0.115, 0.97), (0.10, 1.01), (0.05, 1.03), (-0.14, 1.04)])
    for i in range(4):  # corner posts: quarter-round pressed steel
        a = Wall(p[i], p[(i + 1) % 4])
        x, z = p[i]
        cx, cz = [sum(v[k] for v in p) / 4 for k in (0, 1)]
        sx, sz = math.copysign(0.30, cx - x), math.copysign(0.30, cz - z)
        K.turned("lrtblue", (x + sx, z + sz), [(0.29, 1.03), (0.29, 2.42)], 24, cap=False)
        m = 2 if a.len > 3 else 1
        for k in range(m):
            u0, u1 = 0.36 + (a.len - 0.72) * k / m, 0.36 + (a.len - 0.72) * (k + 1) / m
            rolap(a, u0 + 0.05, u1 - 0.05, 1.04, 2.1, -0.10)
            N.rim(a, N.outline(u0 + 0.03, u1 - 0.03, 1.05, 2.36, "round"), "steel", -0.12, 0.0, 0.06)
    K.band("lrtblue", q, every, [(-0.2, 2.36), (0.02, 2.36), (0.06, 2.40), (0.06, 2.66), (0.02, 2.70), (-0.2, 2.70)])
    K.band("lrtyellow", q, every, [(0.05, 2.45), (0.075, 2.46), (0.075, 2.52), (0.05, 2.53)])
    # Canopy: one bent sheet with a soft nose, thicker in the middle
    C.skin("white", [ring(G.offset(q, [o] * n), y) for o, y in ((-0.25, 2.70), (0.10, 2.70), (0.40, 2.76), (0.47, 2.81), (0.47, 2.86), (0.42, 2.90), (0.10, 2.96), (-0.40, 3.02))])
    a, b = c["center"][0] - 1.6, c["center"][0] + 1.6
    for z, out in ((c["center"][1] - 0.24, (0, -1)), (c["center"][1] + 0.24, (0, 1))):
        w = Wall((a, z), (b, z), outward=out)
        line = N.outline(0, w.len, 3.14, top, "round")
        w.slab("lrtblue", line, -0.24, 0.0, 0.0)
        N.rim(w, line, "lrtblue", -0.05, 0.03, 0.06)
        K.piece("signs")
        N.art(w, K.inset(line, 0.04), N.ONES["ticket"], 0, w.len, 3.14, top, 0.012)
        K.piece("booth")
        for u in (0.4, w.len - 0.4):
            w.bar("steel", (u, 2.92, -0.2), (u, 3.2, -0.2), 0.05, 10)


def pier(c):
    """Viaduct pier: a bumper ring, a fluted shaft and a hammerhead with chamfered ends."""
    piece("lrt")
    K.zone = c["id"]
    ctr, r = c["center"], c["radius"]
    flute = lambda a, k, q: q * (1 - 0.05 * (abs(math.cos(a * 6)) ** 5)) if 2 <= k <= 3 else q
    K.turned("concrete", ctr, [(r, 0), (r, 0.82), (r - 0.13, 0.95), (r - 0.13, 4.2), (r - 0.02, 4.7), (r + 0.1, 5.0)], 24, flute)
    for y, m in ((0.3, "lrtyellow"), (0.56, "iron"), (0.62, "lrtyellow")):
        K.turned(m, ctr, [(r + 0.012, y), (r + 0.012, y + (0.2 if m != "iron" else 0.06))], 24, cap=False)
    x = 28.5
    w = Wall((x - 3.0, ctr[1] - 0.85), (x + 3.0, ctr[1] - 0.85), outward=(0, -1))
    m = ctr[0] - x + 3.0
    w.slab("concrete", [(m - 1.0, 4.5), (m + 1.0, 4.5), (6.0, 5.45), (6.0, 6.0), (0.0, 6.0), (0.0, 5.45)], -1.7, 0.0, 0.06, back=True)
    w.bar("steel", (m + r - 0.1, 0.9, -0.85), (m + r - 0.1, 4.6, -0.85), 0.06, 6)


def barrier(c):
    piece("booth")
    K.zone = "barrier"
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    w = max((Wall(p[i], p[(i + 1) % 4]) for i in range(4)), key=lambda q: q.len)
    d = min(c["size"])
    n = 2
    for k in range(n):  # two cast units with a joint
        a, b = w.len * k / n + 0.02, w.len * (k + 1) / n - 0.02
        w.run("concrete", a, b, [(-d, 0), (0, 0), (0, 0.18), (-0.18, 0.4), (-0.22, 0.8), (-0.27, 0.85), (-d + 0.27, 0.85), (-d + 0.22, 0.8), (-d + 0.18, 0.4), (-d, 0.18)])
        for t in range(3):
            u = a + (b - a) * (t + 0.5) / 3
            K.face("lrtyellow", [w.p(u - 0.13, 0.46, -0.185), w.p(u + 0.02, 0.46, -0.185), w.p(u + 0.13, 0.72, -0.21), w.p(u - 0.02, 0.72, -0.21)], w.dir(0, 0, 1))


def pylon(c):
    piece("booth")
    K.zone = "pylon"
    p = G.ccw(c["poly"])
    K.prism("concrete", G.offset(p, [-0.05] * len(p)), 0, 3.8)
    K.band("tile", p, [True] * len(p), [(-0.05, 0.12), (0, 0.12), (0, 1.0), (-0.05, 1.04)])
    K.band("concrete", p, [True] * len(p), [(-0.05, 0), (0.03, 0), (0.03, 0.12), (-0.05, 0.16)])
    K.band("steel", p, [True] * len(p), [(-0.05, 3.7), (0.08, 3.7), (0.08, 3.9), (-0.1, 3.9)])
    q = G.offset(p, [-0.1] * len(p))
    K.prism("lrtblue", q, 3.9, c["top"], 0.05)
    K.band("lrtyellow", q, [True] * len(q), [(0, 4.1), (0.03, 4.1), (0.03, 4.3), (0, 4.3)])
    w = Wall(q[0], q[1]) if Wall(q[0], q[1]).len > 0.8 else Wall(q[1], q[2])
    for i in range(len(q)):
        w = Wall(q[i], q[(i + 1) % len(q)])
        if w.len > 0.85:
            K.piece("signs")
            N.art(w, [(0.06, 4.6), (w.len - 0.06, 4.6), (w.len - 0.06, 5.2), (0.06, 5.2)], N.ONES["tren"], 0.06, w.len - 0.06, 4.6, 5.2, 0.012)
            K.piece("booth")


def low_cover(c):
    """A vendor cart or an eatery counter: tiled or boarded front, steel top, stock underneath."""
    piece("booth")
    K.zone = c["id"]
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    top = c["top"]
    m = "tile" if c["kind"] == "counter" else "crate"
    K.prism("concrete" if m == "tile" else "crate", G.offset(p, [-0.05] * 4), 0.0, top - 0.06)
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        if m == "tile":
            w.block("tile", 0, w.len, 0.1, top - 0.1, -0.05, 0, 0.01)
        else:
            n = max(3, round(w.len / 0.26))
            for k in range(n):
                w.block("crate", w.len * k / n + 0.005, w.len * (k + 1) / n - 0.005, 0.14, top - 0.12, -0.05, 0.0, 0.012)
            w.block("steel", 0, w.len, 0.1, 0.15, -0.05, 0.02, 0)
            for u in (0.35, w.len - 0.35):
                if w.len > 2:
                    wheel(w, u, 0.24, 0.03)
    K.band("steel", p, [True] * 4, [(-0.05, top - 0.1), (0.05, top - 0.08), (0.05, top - 0.01), (0.02, top), (-0.6, top)])
    K.prism("steel", G.offset(p, [-0.04] * 4), top - 0.05, top - 0.001)


def newsstand(c):
    """Mid kiosk: a shut newspaper stand with turned posts and a sagging cloth roof, high enough to hide a player."""
    piece("newsstand")
    K.zone = "newsstand"
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    rng = random.Random(12)
    K.prism("joinery", G.offset(p, [-0.09] * 4), 0, 2.45)
    K.band("hardwood", p, [True] * 4, [(-0.09, 0), (0.03, 0), (0.03, 0.10), (0.0, 0.15), (-0.03, 0.18), (-0.09, 0.19)])
    K.band("hardwood", p, [True] * 4, [(-0.09, 0.90), (0.02, 0.92), (0.06, 0.95), (0.07, 0.985), (0.05, 1.02), (-0.09, 1.03)])
    K.band("hardwood", p, [True] * 4, [(-0.09, 2.14), (0.0, 2.16), (0.04, 2.22), (0.04, 2.27), (0.09, 2.33), (0.09, 2.38), (-0.09, 2.40)])
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        C.post("hardwood", *w.at(0.05, -0.05), 0.19, 0.91, 0.052)
        C.post("hardwood", *w.at(0.05, -0.05), 1.03, 2.16, 0.052)
        shutters(w, [(0.14, 1.06), (w.len - 0.14, 1.06), (w.len - 0.14, 2.12), (0.14, 2.12)], -0.05, rng)
        for k in range(3):  # raised and fielded panels
            a, b = 0.14 + (w.len - 0.28) * k / 3 + 0.03, 0.14 + (w.len - 0.28) * (k + 1) / 3 - 0.03
            N.rim(w, [(a, 0.25), (b, 0.25), (b, 0.85), (a, 0.85)], "joinery", -0.09, -0.02, 0.05)
            w.block("joinery", a + 0.06, b - 0.06, 0.31, 0.79, -0.09, -0.035, 0.03)
    C.canopy(p, 2.40, 0.62, 0.45, 0.45, ["tarp"], 5)
    K.turned("hardwood", c["center"], [(0.50, 2.90), (0.46, 2.98), (0.20, 3.05), (0.10, 3.10), (0.13, 3.16), (0.05, 3.24), (0.012, 3.32)], 16)
    K.piece("signs")
    w = max((Wall(p[i], p[(i + 1) % 4]) for i in range(4)), key=lambda q: q.n[0])
    N.board(w, 0.12, w.len - 0.12, 2.42, 2.80, N.ONES["diyaryo"], 0.47)


def guard(c):
    """Footbridge and concourse guards: painted posts, a round handrail and closed sheet panels."""
    piece("booth")
    K.zone = "guards"
    p = G.ccw(c["poly"])
    base, top = c["base"], c["top"]
    i = max(range(len(p)), key=lambda q: math.dist(p[q], p[(q + 1) % len(p)]))
    f, g = Wall(p[i], p[(i + 1) % len(p)]), Wall(p[(i + 2) % len(p)], p[(i + 3) % len(p)])
    d = math.dist(p[(i + 1) % len(p)], p[(i + 2) % len(p)])
    n = max(1, round(f.len / 1.5))
    f.block("concrete", 0, f.len, base, base + 0.12, -d, 0, 0.02, back=True)
    for w in (f, g):
        for k in range(n + 1):
            u = min(max(w.len * k / n, 0.05), w.len - 0.05)
            w.block("steel", u - 0.05, u + 0.05, base + 0.12, top - 0.04, -d / 2, -0.03, 0.012)
        for k in range(n):
            a, b = w.len * k / n + 0.07, w.len * (k + 1) / n - 0.07
            if b - a < 0.2:
                continue
            w.block("lrtblue", a, b, base + 0.18, top - 0.13, -d / 2, -0.09, 0.02)
            w.block("steel", a, b, base + 0.4, base + 0.43, -0.09, -0.07, 0)
            if top - base > 1.5:  # tall screens carry one yellow band above eye level
                w.block("lrtyellow", a, b, top - 0.5, top - 0.3, -0.09, -0.07, 0)
        w.block("steel", 0, w.len, top - 0.13, top - 0.06, -d / 2, -0.03, 0.01)
    f.bar("steel", (0, top - 0.04, -d / 2), (f.len, top - 0.04, -d / 2), 0.045, 8)


def undercroft():
    """Faces below the raised floors. They were blank; now each one is a closed shop or a tuff wall of its own year."""
    decks = [G.ccw(q["poly"]) for q in G.SPEC["platforms"]] + [G.ccw(q["poly"]) for q in G.SPEC["decks"]]
    solid = decks + [q for _, q, base, _ in G.BLOCKS if base < 1]
    for q in G.SPEC["platforms"]:
        old, K.zone = q["era"] == "1896", q["id"]
        rng = random.Random(sum(map(ord, q["id"])))
        p = G.ccw(q["poly"])
        for a, b in zip(p, p[1:] + p[:1]):
            w = Wall(a, b)
            if w.len < 1 or (old and max(a[0], b[0]) < -11.4) or any(G.inside(w.at(w.len * t, 0.3), s) for t in (0.3, 0.7) for s in solid):
                continue
            if old:
                piece("azotea")
                for r in range(4):
                    u = -(0.3 if r % 2 else 0)
                    while u < w.len - 0.01:
                        e = u + rng.uniform(0.55, 0.85)
                        if min(e, w.len) - max(u, 0) > 0.06:
                            w.block("adobe", max(u, 0) + 0.005, min(e, w.len) - 0.005, 0.33 * r + 0.005, 0.33 * (r + 1) - 0.005, -0.02, 0.035 + rng.uniform(-0.01, 0.012), 0.022)
                        u = e
                w.run("stone", 0, w.len, [(-0.02, 1.32), (0.07, 1.32), (0.07, 1.39), (0.0, 1.46), (-0.02, 1.46)])
                n = max(1, round(w.len / 2.6))
                for k in range(n):
                    m = w.len * (k + 0.5) / n
                    line = K.arch_line(m - 0.7, m + 0.7, 1.5, 3.0, rise=0.7)
                    w.panel("adobe", line, [], 0.01)
                    K.surround(w, m - 0.7, m + 0.7, 1.5, 3.0, 0.7, rng, width=0.17, d=0.075)
                w.run("stone", 0, w.len, [(-0.05, 3.4), (0.06, 3.4), (0.1, 3.5), (0.2, 3.58), (0.2, 3.7), (0.12, 3.78), (-0.05, 3.78)])
                continue
            piece("shop_2026")
            n = max(1, round(w.len / 3.0))
            for k in range(n + 1):
                u = min(max(w.len * k / n, 0.16), w.len - 0.16)
                w.block("concrete", u - 0.16, u + 0.16, 0, 3.4, -0.02, 0.1, 0.025)
            for k in range(n):
                u0, u1 = w.len * k / n + 0.18, w.len * (k + 1) / n - 0.18
                if u1 - u0 < 0.8:
                    continue
                (gate if rng.random() < 0.3 else rolap)(w, u0, u1, 0.06, 2.4, -0.03)
                if u1 - u0 > 1.5:
                    board(w, u0 + 0.05, u1 - 0.05, 2.76, 3.34, rng, 0.0)
            w.run("concrete", 0, w.len, [(-0.05, 3.4), (0.12, 3.4), (0.12, 3.7), (0.05, 3.78), (-0.05, 3.78)])
    K.zone = ""


def stairs():
    """Cheeks for the plain stair blocks: tuff courses on the old side, poured panels and a round rail on the new side."""
    for q in G.SPEC["stairs"]:
        if q["y1"] < q["y0"]:
            continue
        old, half = q["era"] == "1896", q["width"] / 2
        f = Wall(q["from"], q["to"])
        rng = random.Random(q["id"])
        rear = q["id"].endswith("Rear")
        n = max(3, round(q["y1"] / 0.17))
        K.zone = q["id"]
        for side in (-1, 1):
            w = Wall(f.at(0, side * half), f.at(f.len, side * half), outward=(f.n[0] * side, f.n[1] * side))
            lift = 0.12 if rear else 0.92
            top = lambda u: max(0.0, u - 0.25) / (f.len - 0.25) * q["y1"] + lift
            piece("azotea" if old else "booth")
            start = 0.0 if rear else 0.25
            if old:
                for r in range(16):
                    y0, y1 = 0.33 * r, 0.33 * (r + 1)
                    u = start - (0.3 if r % 2 else 0)
                    while u < w.len - 0.02:
                        e = u + rng.uniform(0.55, 0.85)
                        a, b = max(u, start) + 0.005, min(e, w.len) - 0.005
                        u = e
                        t0, t1 = min(y1, top(a)) - 0.005, min(y1, top(b)) - 0.005
                        if b - a < 0.08 or t1 < y0 + 0.05:
                            continue
                        line = [(a, y0 + 0.005), (b, y0 + 0.005), (b, t1), (a, max(t0, y0 + 0.02))]
                        if t0 < y0 + 0.02:
                            c = a + (b - a) * (y0 + 0.02 - t0) / (t1 - t0)
                            line = [(c, y0 + 0.005), (b, y0 + 0.005), (b, t1)]
                        w.slab("adobe", line, -0.02, 0.03 + rng.uniform(-0.008, 0.01), 0.018)
            else:
                k = round(w.len / 1.4)
                for i in range(k):
                    a, b = max(start, w.len * i / k) + 0.012, w.len * (i + 1) / k - 0.012
                    w.slab("concrete", [(a, 0.01), (b, 0.01), (b, top(b) - 0.02), (a, top(a) - 0.02)], -0.02, 0.03, 0.02)
                    for u, y in ((a + 0.2, 0.24), (b - 0.2, 0.24), (b - 0.2, top(b) - 0.42)):  # form ties
                        K.turned_out(w, "iron", u, y, 0.028, 0.022, 0.004, 10)
            if rear:
                continue
            a, b, d0 = start - 0.03, w.len, -0.17
            m = "stone" if old else "concrete"   # coping
            sec = [(d0, 0.0), (0.06, 0.0), (0.075, 0.03), (0.06, 0.08), (0.0, 0.10), (d0 + 0.03, 0.10), (d0 - 0.03, 0.05)]
            C.skin(m, [[w.p(u, top(u) + h - 0.03, d) for d, h in sec] for u in (a, b)])
            if not old:
                C.pipe("steel", [w.p(a + 0.1, top(a), -0.07), w.p(a + 0.1, top(a) + 0.2, -0.07), w.p(b - 0.1, top(b - 0.1) + 0.2, -0.07), w.p(b - 0.1, top(b - 0.1), -0.07)], 0.028, 8)
        if not old:   # yellow edge on every step: safer, and it leads the eye up
            piece("booth")
            for i in range(n):
                u, y = f.len * i / n, q["y1"] * (i + 1) / n + 0.0055
                K.face("lrtyellow", [f.p(u, y, -half + 0.16), f.p(u + 0.045, y, -half + 0.16), f.p(u + 0.045, y, half - 0.16), f.p(u, y, half - 0.16)], (0, 0, 1))
    K.zone = ""


def eatery_sign():
    """The carinderia sign over the way into B Short."""
    piece("shop_2026")
    K.zone = "Karinderya"
    w = Wall((19.2, -5.1), (23.8, -5.1), outward=(0, -1))
    N.board(w, 0.5, 4.1, 4.35, 5.25, N.ONES["karinderya"], 0.0)
    awning(w, 0.05, 2.28, 3.8, 1.2, random.Random(3))
    awning(w, 2.32, 4.55, 3.8, 1.2, random.Random(3))
    K.zone = ""


def leaf_blade(tip, base, wide, up, m="leaf"):
    """One folded leaf, seen from both sides."""
    a, b = Vector(base), Vector(tip)
    side = (b - a).cross(up).normalized() * wide
    mid = a.lerp(b, 0.45)
    lift = up * wide * 0.35
    for s in (1, -1):
        K.face(m, [a, mid + side + lift, b], up * s)
        K.face(m, [a, b, mid - side + lift], up * s)


def tree(x, z, h, r, seed):
    """Rain tree: flared trunk, five limbs, and round leaf masses. Each mass runs from a deep foot to a sunny head."""
    piece("tree")
    rng = random.Random(seed)
    flare = lambda a, k, q: q * (1 + (0.28 * abs(math.cos(a * 2.5)) if k < 2 else 0.05 * math.cos(a * 5)))
    K.turned("hardwood", (x, z), [(0.52, -0.1), (0.36, 0.35), (0.27, 1.2), (0.24, h * 0.35), (0.22, h * 0.5)], 14, flare, cap=False)
    for i in range(8):
        a, d = 2 * math.pi * i / 8 + rng.uniform(-0.3, 0.3), (0.2 if i == 7 else rng.uniform(0.5, 0.95)) * r
        c = Vector((x + d * math.cos(a), z + d * math.sin(a), h * (0.95 if i == 7 else rng.uniform(0.7, 0.88))))
        q = rng.uniform(0.42, 0.6) * r
        K.tube("hardwood", (x, z, h * 0.48), c - Vector((0, 0, q * 0.2)), 0.13, 8, 0.05)
        K.stone()
        turn = [rng.uniform(0, 6.28) for _ in range(3)]
        bump = lambda a_, e: q * (0.86 + 0.09 * math.sin(3 * a_ + turn[0]) + 0.07 * math.sin(5 * a_ + 4 * e + turn[1]))
        at = lambda a_, e, k=1.0: c + Vector((math.cos(a_) * math.cos(e), math.sin(a_) * math.cos(e), math.sin(e) * 0.62)) * bump(a_, e) * k
        n, m = 14, 7
        v = [tuple(at(2 * math.pi * u / n, -math.pi / 2 + math.pi * w / m)) for w in range(m + 1) for u in range(n)]
        K.put("leaf", v, [(w * n + u, w * n + (u + 1) % n, (w + 1) * n + (u + 1) % n, (w + 1) * n + u) for w in range(m) for u in range(n)])
        for _ in range(85):  # leaf sprays break the outline
            a_, e = rng.uniform(0, 6.28), math.asin(rng.uniform(-0.55, 1))
            p = at(a_, e, 0.93)
            out = (p - c).normalized()
            tip = p + (out + Vector((rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7), rng.uniform(-0.5, 0.2)))).normalized() * rng.uniform(0.28, 0.5)
            leaf_blade(tip, p, rng.uniform(0.09, 0.14), out)


def palm(x, z, h, seed):
    """Coconut palm: ringed leaning trunk, a crown shaft, nuts and feathered fronds."""
    piece("tree")
    rng = random.Random(seed)
    rings = []
    for k in range(int(h / 0.45) + 1):
        y = -1 + (h + 1) * k / int(h / 0.45)
        q = 0.13 + 0.1 * max(0, 1 - (y + 1) / 1.6) ** 2
        rings += [(q, y), (q * 1.13, y + 0.06)]
    K.turned("hardwood", (x, z), rings, 12, lambda a, k, q: q)
    for i in range(6):
        a = 6.28 * i / 6
        K.turned("hardwood", (x + 0.2 * math.cos(a), z + 0.2 * math.sin(a)), [(0.02, h - 0.34), (0.11, h - 0.25), (0.11, h - 0.13), (0.02, h - 0.05)], 8)
    count = 15
    for i in range(count):
        a, L = 2 * math.pi * i / count * 2 + rng.uniform(-0.15, 0.15), rng.uniform(2.0, 2.7)
        rise = rng.uniform(0.15, 1.15) if i % 2 else rng.uniform(-0.35, 0.3)
        flat = Vector((math.cos(a), math.sin(a), 0))
        rib = lambda t: Vector((x, z, h)) + flat * L * (t - 0.12 * t * t) + Vector((0, 0, rise * t - (0.75 + rise * 0.8) * t * t * L * 0.5))
        K.stone()
        cross = Vector((-flat.y, flat.x, 0))
        n = 13
        for k in range(n):
            t = 0.12 + 0.86 * k / n
            p, ahead = rib(t), (rib(t + 0.05) - rib(t)).normalized()
            size = 0.62 * math.sin(math.pi * min(1, t * 0.85 + 0.18)) + 0.1
            for s in (-1, 1):
                tip = p + (cross * s * 0.9 + ahead * 0.65 + Vector((0, 0, -0.42))).normalized() * size
                leaf_blade(tip, p, 0.055, Vector((0, 0, 1)))
        for k in range(5):
            K.tube("leaf", rib(k / 5), rib((k + 1) / 5), 0.032 * (1 - k / 7), 4, 0.032 * (1 - (k + 1) / 7))


def rails():
    """Tram rails: two slim grooves of iron set flush in the stone, bent in soft curves."""
    piece("tram_track")
    K.zone = ""
    p = [(-6, -30.2), (-12, -26.6), (-20.4, -22.6), (-24.8, -17.2), (-30.6, -7.8), (-30.9, -2), (-28.9, 6), (-27.9, 9.6)]
    for _ in range(3):  # round every corner
        p = [p[0]] + [q for a, b in zip(p, p[1:]) for q in ((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25), (a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))] + [p[-1]]
    n = []
    for i in range(len(p)):
        a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]
        k = math.dist(a, b)
        n.append(((b[1] - a[1]) / k, -(b[0] - a[0]) / k))
    for off in (-0.62, 0.62):
        for lo, hi, y, m in ((-0.035, 0.035, 0.0155, "iron"), (0.035, 0.06, 0.0125, "groove")):
            for i in range(len(p) - 1):
                at = lambda j, o: (p[j][0] + n[j][0] * (off + o), p[j][1] + n[j][1] * (off + o), y)
                K.face(m, [at(i, lo), at(i + 1, lo), at(i + 1, hi), at(i, hi)], (0, 0, 1))


# The bridge ------------------------------------------------------------------
def bridges():
    """The rift below each plant site. Everything that stands on it gets a footing in the deep."""
    R.build({"A": [((-26.2, 16.6), 2.5, "adobe"), ((-21.4, 14.2), 1.25, "adobe"), ((-29.6, 20.9), 0.7, "adobe"), ((-27.7, 20.9), 0.7, "adobe")],
             "B": [((28.5, 18.6), 1.05, "concrete"), ((24.2, 15.6), 1.5, "concrete")]})
    K.zone = ""


# Vista -----------------------------------------------------------------------
def vista():
    """Three layers behind the map. Near roofs carry real windows, landmarks tell each side's story, far shapes only make a skyline."""
    piece("vista")
    rng = random.Random(42)
    for i in range(46):
        a = 2 * math.pi * i / 46
        K.zone = f"near{i // 6}"
        r = rng.uniform(62, 74)
        c = (r * math.cos(a), r * math.sin(a) + 2)
        old = c[0] < 4
        yaw = math.degrees(-a) + rng.uniform(-6, 6)
        if old:
            far_house(c, (rng.uniform(9, 13), rng.uniform(8, 10)), yaw, rng)
        else:
            far_block(c, (rng.uniform(8, 13), rng.uniform(8, 11)), yaw, rng.uniform(8, 20), rng)
    K.zone = "mid"
    for k in range(12):  # second row, looser and taller, so roofs overlap
        a = math.radians(rng.uniform(100, 260))
        far_house((rng.uniform(84, 100) * math.cos(a), 92 * math.sin(a)), (12, 10), math.degrees(-a), rng, lift=rng.uniform(1.5, 4))
    for k in range(12):
        a = math.radians(rng.uniform(-75, 80))
        far_block((rng.uniform(84, 104) * math.cos(a), 94 * math.sin(a)), (rng.uniform(10, 15), 12), math.degrees(-a), rng.uniform(20, 38), rng)
    K.zone = "landmarks"
    dome((-84, 34), 1.7)
    dome((-70, -72), 0.8)
    for x, z, s in ((-92, 8, 1.5), (-104, -8, 1.9), (-90, -26, 1.35)):
        masts(x, z, s)
    crane((78, 52), 42, 215)
    crane((96, -30), 50, 150)
    billboard((58, 30), 13, 100)
    billboard((55, -28), 12, 70)
    for x, z, t in ((-40, 35.1, 4), (-27, 35.4, -7), (-19.5, 34.9, 10)):
        banca(x, z, t)
    K.zone = "sky"
    for i in range(64):
        a = 2 * math.pi * i / 64 + rng.uniform(-0.04, 0.04)
        r, w = rng.uniform(125, 170), rng.uniform(8, 15)
        new = math.cos(a) > -0.05
        h = rng.uniform(16, 30) + (rng.uniform(5, 38) if new else 0)
        c, yaw = (r * math.cos(a), r * math.sin(a)), rng.uniform(0, 90)
        if new:
            K.prism("far", G.rect(c, (w, w * 0.8), yaw), -2, h * 0.75)
            K.prism("far", G.rect(c, (w * 0.72, w * 0.58), yaw), h * 0.75, h)
            K.prism("far", G.rect(c, (w * 0.2, w * 0.2), yaw), h, h + rng.uniform(1, 6))
        else:
            K.prism("far", G.rect(c, (w * 1.3, w), yaw), -2, h * 0.4)
    ridge([(-215, -120, 14), (-205, -80, 26), (-212, -45, 40), (-205, -20, 30), (-210, 10, 22), (-205, 45, 34), (-212, 80, 24), (-200, 120, 12)])
    ridge([(-110, 205, 14), (-70, 212, 27), (-30, 205, 46), (-5, 210, 58), (18, 206, 40), (60, 212, 24), (110, 204, 12)])
    K.zone = ""


def ridge(pts):
    """Bataan across the bay and Arayat inland: one soft line each."""
    fine = []
    for (a, b, h), (c, d, k) in zip(pts, pts[1:]):
        for t in range(4):
            s = t / 4
            e = s * s * (3 - 2 * s)
            fine.append((a + (c - a) * s, b + (d - b) * s, h + (k - h) * e + 1.6 * math.sin(a + 9 * s)))
    fine.append(pts[-1])
    for p, q in zip(fine, fine[1:]):
        K.face("haze", [(p[0], p[1], -3), (q[0], q[1], -3), (q[0], q[1], q[2]), (p[0], p[1], p[2])], (-p[0], -p[1], 0))


def far_house(c, size, yaw, rng, lift=0.0):
    """Stone below, timber gallery above, clay roof: the shape of the old city."""
    p = G.ccw(G.rect(c, size, yaw))
    s, t = 3.4 + lift, 6.4 + lift + rng.uniform(0, 1.2)
    K.prism("plaster", p, -2, s)
    q = G.offset(p, [0.5] * 4)
    K.prism("hardwood", q, s, t)
    K.band("stone", q, [True] * 4, [(0, s - 0.05), (0.12, s), (0.12, s + 0.2), (0, s + 0.25)])
    for i in range(4):
        w = Wall(q[i], q[(i + 1) % 4])
        if w.n[0] * c[0] + w.n[1] * c[1] > 0:
            continue
        n = max(2, round(w.len / 1.7))
        for k in range(n):
            a, b = w.len * k / n + 0.14, w.len * (k + 1) / n - 0.14
            w.strip("capiz" if rng.random() < 0.7 else "joinery", a, b, s + 1.0, t - 0.6, 0.03)
            w.strip("hardwood", (a + b) / 2 - 0.05, (a + b) / 2 + 0.05, s + 1.0, t - 0.6, 0.06)
        g = Wall(p[i], p[(i + 1) % 4])
        for k in range(max(1, round(g.len / 3.6))):
            m = g.len * (k + 0.5) / max(1, round(g.len / 3.6))
            g.panel("joinery", K.arch_line(m - 0.7, m + 0.7, -1, 2.4 + lift, steps=6), [], 0.04)
    G_eave = G.offset(q, [0.8] * 4)
    a, b, d, e = G_eave
    mid = lambda u, v, t: (u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t)
    long = math.dist(a, b) > math.dist(b, d)
    r0, r1 = (mid(mid(a, e, 0.5), mid(b, d, 0.5), f) for f in (0.28, 0.72)) if long else (mid(mid(a, b, 0.5), mid(e, d, 0.5), f) for f in (0.28, 0.72))
    R = t + 2.5
    up = lambda v, y: (v[0], v[1], y)
    quads = [(a, b, r1, r0), (b, d, r1), (d, e, r0, r1), (e, a, r0)] if long else [(a, b, r0), (b, d, r1, r0), (d, e, r1), (e, a, r0, r1)]
    for f in quads:
        K.face("teja", [up(v, t if k < 2 else R) for k, v in enumerate(f)], (0, 0, 1))
    K.tube("teja", up(r0, R), up(r1, R), 0.16, 5)
    K.face("hardwood", [up(v, t - 0.02) for v in G_eave], (0, 0, -1))


def far_block(c, size, yaw, h, rng):
    """A 2026 block: floor lines, window bays, a tank and sometimes a tin room on the roof."""
    p = G.ccw(G.rect(c, size, yaw))
    m = rng.choice(("concrete", "paint", "paint2"))
    K.prism(m, p, -2, h)
    K.prism("concrete", G.offset(p, [0.2] * 4), h, h + 0.5)
    floors = int((h - 1) // 3.1)
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        if w.n[0] * c[0] + w.n[1] * c[1] > 0:
            continue
        n = max(2, round(w.len / 2.6))
        for f in range(floors):
            y = 1.2 + 3.1 * f
            w.block("concrete", 0, w.len, y - 0.5, y - 0.28, 0, 0.35, 0)
            for k in range(n):
                a, b = w.len * k / n + 0.35, w.len * (k + 1) / n - 0.35
                w.strip("glass" if rng.random() < 0.82 else "capiz", a, b, y, y + 1.5, 0.03)
    t = G.rect(c, (2.6, 2.2), yaw)
    K.prism("tin", t, h, h + 2.4)
    K.turned("steel", (c[0] + 3 * math.cos(yaw), c[1] + 2), [(0.9, h + 0.5), (0.9, h + 2.4), (0.2, h + 2.8)], 10)


def dome(c, s):
    """Another parish on the horizon, so the old city does not end at the plaza."""
    K.prism("plaster", G.rect(c, (18 * s, 14 * s)), -2, 11 * s)
    K.turned("plaster", c, [(5.4 * s, 11 * s), (5.4 * s, 14 * s)], 12)
    K.turned("teja", c, [(5.8 * s, 14 * s), (5.6 * s, 15.6 * s), (4.6 * s, 18 * s), (2.6 * s, 20 * s), (0.9 * s, 20.8 * s)], 32)
    K.turned("stone", c, [(0.8 * s, 20.6 * s), (0.8 * s, 22.4 * s), (1.0 * s, 22.6 * s), (0.05, 24.6 * s)], 8)
    for k in (-1, 1):
        t = (c[0] + 8 * s * k, c[1] - 7 * s)
        K.prism("plaster", G.rect(t, (4 * s, 4 * s)), -2, 17 * s)
        K.turned("teja", t, [(2.6 * s, 17 * s), (1.4 * s, 19 * s), (0.1, 21 * s)], 8)


def masts(x, z, s):
    """Inter-island ships at the river mouth: masts and furled sails over the roofs."""
    for k, h in ((-7, 21), (0, 26), (7, 19)):
        a = (x + k * 0.25 * s, z + k * s)
        K.tube("hardwood", (*a, 0), (*a, h * s), 0.24 * s, 5, 0.08 * s)
        for t, w in ((0.45, 5.4), (0.66, 4.2), (0.84, 2.8)):
            y = h * s * t
            K.tube("canvas", (a[0] - 0.3 * w * s, a[1] - w * s * 0.9, y), (a[0] + 0.3 * w * s, a[1] + w * s * 0.9, y), 0.3 * s, 5)
        K.tube("iron", (*a, h * s * 0.95), (a[0], a[1] + 6 * s, 6), 0.05, 3)


def crane(c, h, turn):
    a = math.radians(turn)
    u = (math.cos(a), math.sin(a))
    K.tube("yellow", (*c, 0), (*c, h + 4), 0.75, 4)
    K.tube("yellow", (c[0] - u[0] * 9, c[1] - u[1] * 9, h), (c[0] + u[0] * 27, c[1] + u[1] * 27, h), 0.55, 4)
    K.prism("concrete", G.rect((c[0] - u[0] * 8, c[1] - u[1] * 8), (3, 3), -turn), h - 2.6, h)
    for t in (-8, 14, 25):
        K.tube("iron", (*c, h + 4), (c[0] + u[0] * t, c[1] + u[1] * t, h), 0.09, 3)
    K.tube("iron", (c[0] + u[0] * 19, c[1] + u[1] * 19, h), (c[0] + u[0] * 19, c[1] + u[1] * 19, h - 14), 0.07, 3)


def billboard(c, y, turn):
    """The frame over every Manila avenue. Its face is one flat colour field, so it never competes with a player."""
    a = math.radians(turn)
    w = Wall((c[0] - 5 * math.sin(a), c[1] + 5 * math.cos(a)), (c[0] + 5 * math.sin(a), c[1] - 5 * math.cos(a)), outward=(-math.copysign(1, c[0]), 0))
    w.block("white", 0, w.len, y, y + 6, -0.2, 0, 0.05)
    w.block("lrtblue", 0.4, w.len - 0.4, y + 0.4, y + 3.0, 0, 0.06, 0)
    w.block("lrtyellow", 0.4, w.len - 0.4, y + 3.1, y + 5.6, 0, 0.06, 0)
    for u in (1, w.len / 2, w.len - 1):
        w.bar("steel", (u, -1, -0.5), (u, y + 6, -0.5), 0.16, 4)
        w.bar("steel", (u, y - 3, -0.5), (u, y + 2, -2.2), 0.1, 4)


def banca(x, z, turn):
    """A river boat tied up in the estero, with bamboo outriggers."""
    a = math.radians(turn)
    at = lambda u, v, y: (x + u * math.cos(a) - v * math.sin(a), z + u * math.sin(a) + v * math.cos(a), y)
    st = [(-3.0, 0.03, 0.55), (-2.1, 0.3, 0.12), (0, 0.44, 0.0), (2.1, 0.3, 0.12), (3.0, 0.03, 0.6)]
    y = -1.36
    for p, q in zip(st, st[1:]):
        for s in (-1, 1):
            K.face("joinery", [at(p[0], 0, y + p[2]), at(q[0], 0, y + q[2]), at(q[0], s * q[1], y + 0.42 + q[2] * 0.5), at(p[0], s * p[1], y + 0.42 + p[2] * 0.5)], (-s * math.sin(a), s * math.cos(a), -0.4))
        K.face("hardwood", [at(p[0], -p[1], y + 0.34 + p[2] * 0.5), at(q[0], -q[1], y + 0.34 + q[2] * 0.5), at(q[0], q[1], y + 0.34 + q[2] * 0.5), at(p[0], p[1], y + 0.34 + p[2] * 0.5)], (0, 0, 1))
    for s in (-1, 1):
        K.tube("crate", at(-1.9, s * 1.25, y + 0.1), at(1.9, s * 1.25, y + 0.1), 0.05, 5)
        for u in (-1.2, 1.2):
            K.tube("crate", at(u, 0, y + 0.5), at(u, s * 1.25, y + 0.12), 0.035, 4)


COVERS = {"kiosk": booth, "pier": pier, "barrier": barrier, "pylon": pylon, "cart": low_cover, "counter": low_cover}
GUARDS = {"Bridge_RailS", "Bridge_ScreenS", "Bridge_RailN", "Azotea_ScreenE", "Concourse_RailW", "Concourse_RailS", "Concourse_RailE", "Concourse_RailE2"}

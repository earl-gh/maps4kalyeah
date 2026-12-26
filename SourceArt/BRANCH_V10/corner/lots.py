"""Two sights of every Manila street: a two-storey house of hollow blocks that waits for money, and an idle lot that became a dump.

Both stand on ground that the approved layout keeps solid, so nobody walks there and the lanes keep their width. Drawn from photographs of
building sites in the Philippines: raw blocks with open joints, cast columns with bars that wait for the next floor, timber props, bamboo.
"""
import math
import random

import kit as K
import sculpt as C
import signs as N
import street as T
import vehicles
from kit import G, Wall, piece
from mathutils import Vector

TAU = 2 * math.pi
HOUSE = [(18.0, -33.7), (26.0, -33.7), (26.0, -25.6), (18.0, -25.7)]
LOT = [(26.0, -33.7), (32.2, -33.7), (32.2, -23.4), (26.0, -25.6)]
SLAB, TOP = 2.88, 5.60


def reshape(outer):
    """Take the two plots out of the solid row. Only the picture changes: the collision comes from another file."""
    outer.pop("SE_UnderLine")
    row = outer["SE_Hardware"] = dict(outer["SE_Hardware"])
    row["poly"] = [p if p[0] < 18 else (18.0, -25.7 if p[1] > -30 else p[1]) for p in row["poly"]]
    G.BLOCKS[:] = [b for b in G.BLOCKS if b[0] not in ("SE_UnderLine", "SE_Hardware")] + [
        ("SE_Hardware", G.ccw(row["poly"]), 0, row["top"]), ("SE_Bahay", HOUSE, 0, TOP + 0.6), ("SE_Likod", G.ccw([(18.0, -42.0), (32.2, -42.0), (32.2, -33.7), (18.0, -33.7)]), 0, 5.4), ("SE_Lote", LOT, 0, 0.9)]


def courses(w, u0, u1, y0, y1, d0, d1, rng, ragged=0.0, holes=()):
    """A wall of hollow blocks, 40 by 20 cm, half bond. The last courses may be open, with the cores showing on top."""
    rows = round((y1 - y0) / 0.2)
    steps = [rng.randint(0, 2) for _ in range(40)]
    line, top = [(u0, y0), (u1, y0)], []
    n = max(1, round((u1 - u0) / 0.4))
    for k in range(n):   # stepped top edge, whole blocks only
        lack = 0
        if ragged:
            t = (k + 0.5) / n
            lack = min(rows - 1, int(ragged * (0.5 + 0.5 * math.sin(t * 5.1 + steps[0])) + 0.45 * steps[k % 40]))
        top.append((u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n, y0 + 0.2 * (rows - lack)))
    for a, b, h in top[::-1]:
        line += [(b, h), (a, h)]
    line = [p for i, p in enumerate(line) if i == 0 or p != line[i - 1]]
    clean = []
    for i, p in enumerate(line):
        a, b = line[i - 1], line[(i + 1) % len(line)]
        if abs((p[0] - a[0]) * (b[1] - p[1]) - (p[1] - a[1]) * (b[0] - p[0])) > 1e-6:
            clean.append(p)
    K.stone()
    holes = [h for h in holes]
    w.panel("chbwall", clean, [list(h) for h in holes], d1)
    f = Wall(w.at(w.len, 0), w.at(0, 0), outward=(-w.n[0], -w.n[1]))
    f.panel("chbwall", [(w.len - u, y) for u, y in clean][::-1], [[(w.len - u, y) for u, y in h][::-1] for h in holes], -d0)
    for h in holes:
        w.reveal("chbwall", list(h), d1, d0)
    for i, (a, b, h) in enumerate(top):   # tops: some cores are open, the others were filled with mortar
        K.face("chbwall", [w.p(a, h, d0), w.p(b, h, d0), w.p(b, h, d1), w.p(a, h, d1)], (0, 0, 1))
        if h > 0.5 and (i * 5 + steps[1]) % 3 == 0:
            m = (a + b) / 2
            for c in (-0.09, 0.09):
                K.face("dark", [w.p(m + c - 0.045, h + 0.003, d0 + 0.045), w.p(m + c + 0.045, h + 0.003, d0 + 0.045), w.p(m + c + 0.045, h + 0.003, d1 - 0.045), w.p(m + c - 0.045, h + 0.003, d1 - 0.045)], (0, 0, 1))
    for (a, b, h), (a2, b2, h2) in zip(top, top[1:]):
        if h != h2:
            K.face("chbwall", [w.p(b, min(h, h2), d0), w.p(b, max(h, h2), d0), w.p(b, max(h, h2), d1), w.p(b, min(h, h2), d1)], w.dir(1 if h > h2 else -1, 0, 0))
    for a, b, h in top[::2]:   # upright bars stand in every second core and wait for the next course
        if ragged and h < y1 - 0.05:
            for c in (0.09,):
                K.tube("iron", w.p((a + b) / 2 + c, h - 0.05, (d0 + d1) / 2), w.p((a + b) / 2 + c + 0.02, h + rng.uniform(0.35, 0.75), (d0 + d1) / 2), 0.007, 5)
    return top


def column(x, z, y0, y1, bars, rng, half=0.125):
    """Cast concrete with the grain of the boards on it, and four bars with their ties left standing."""
    K.prism("concrete", G.rect((x, z), (half * 2, half * 2)), y0, y1, 0.012)
    if bars:
        q = half - 0.045
        tips = []
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            e = (x + sx * q + rng.uniform(-0.03, 0.03), z + sz * q + rng.uniform(-0.03, 0.03), y1 + bars * rng.uniform(0.85, 1.1))
            C.pipe("iron", [(x + sx * q, z + sz * q, y1 - 0.05), (x + sx * q, z + sz * q, y1 + bars * 0.5), e], 0.009, 5)
            tips.append((x + sx * q, z + sz * q))
        for h in (0.12, 0.30):
            C.pipe("iron", [(*p, y1 + h) for p in tips + tips[:1]], 0.005, 4)


def house():
    piece("chb_house")
    K.zone = "SE_Bahay"
    rng = random.Random(77)
    p = HOUSE
    front, east = Wall(p[3], p[2], outward=(0, 1)), Wall(p[2], p[1], outward=(1, 0))
    back = Wall(p[1], p[0], outward=(0, 1))      # its inner face, seen through the openings
    L = front.len
    us = (0.13, 2.75, 5.30, L - 0.13)
    # Ground floor: footing beam, columns, ring beam and the slab
    front.block("concrete", 0, L, 0, 0.12, -0.24, 0.02, 0.015)
    east.block("concrete", 0, east.len, 0, 0.12, -0.24, 0.02, 0.015)
    for u in us:
        column(*front.at(u, -0.125), 0, SLAB, 0, rng)
        column(*front.at(u, -0.125), SLAB + 0.12, TOP, 0.72, rng)
    for v in (2.7, 5.4, east.len - 0.13):
        column(*east.at(v, -0.125), 0, SLAB, 0, rng)
        column(*east.at(v, -0.125), SLAB + 0.12, TOP, 0.72 if v < 5 else 0.5, rng)
    for w in (front, east):
        w.block("concrete", 0, w.len, SLAB - 0.30, SLAB, -0.25, 0.012, 0.015, back=True)
    K.prism("concrete", G.offset(G.ccw(p), [0.0, 0.10, 0.45, 0.0]), SLAB, SLAB + 0.12, 0.012)   # the slab leans over the street as a balcony to be
    # Bay 1: a wall with an empty window, its lintel and a sheet of plywood behind
    a, b = us[0] + 0.125, us[1] - 0.125
    win = [(a + 0.55, 1.0), (b - 0.55, 1.0), (b - 0.55, 2.2), (a + 0.55, 2.2)]
    courses(front, a, b, 0, SLAB - 0.28, -0.175, -0.025, rng, holes=[win])
    front.block("concrete", a + 0.40, b - 0.40, 2.2, 2.38, -0.18, -0.015, 0.01)
    front.block("concrete", a + 0.48, b - 0.48, 0.93, 1.0, -0.19, 0.03, 0.01)
    for k in range(4):   # planks nailed across against thieves
        y = 1.06 + 0.29 * k
        t = rng.uniform(-0.03, 0.03)
        front.slab("crate", [(a + 0.5, y - t), (b - 0.5, y + t), (b - 0.5, y + 0.19 + t), (a + 0.5, y + 0.19 - t)], -0.205, -0.18, 0.006, back=True)
    # Bay 2: the doorway. Red oxide frame, a corrugated sheet wired across it, the permit board beside
    a, b = us[1] + 0.125, us[2] - 0.125
    d0, d1 = a + 0.62, a + 1.62
    courses(front, a, b, 0, SLAB - 0.28, -0.175, -0.025, rng, holes=[[(d0, 0.001), (d1, 0.001), (d1, 2.2), (d0, 2.2)]])
    front.block("concrete", d0 - 0.15, d1 + 0.15, 2.2, 2.38, -0.18, -0.015, 0.01)
    for u0, u1, y0, y1 in ((d0, d0 + 0.07, 0.12, 2.2), (d1 - 0.07, d1, 0.12, 2.2), (d0, d1, 2.12, 2.2)):
        front.block("bd_wine", u0, u1, y0, y1, -0.16, 0.0, 0.006, back=True)
    corrugated(front, d0 + 0.06, d1 - 0.06, 0.13, 2.02, -0.10, "tin")
    for y in (0.62, 1.55):
        front.block("crate", d0 + 0.02, d1 - 0.02, y, y + 0.07, -0.085, -0.05, 0.005)
    K.piece("signs")
    N.art(front, [(a + 0.04, 1.22), (a + 0.56, 1.22), (a + 0.56, 1.60), (a + 0.04, 1.60)], N.ONES["permiso"], a + 0.04, a + 0.56, 1.22, 1.60, 0.002)
    K.piece("chb_house")
    # Bay 3: the wall that stopped. Steps of blocks, bars in the cores, timber props and form boards behind
    a, b = us[2] + 0.125, us[3] - 0.125
    courses(front, a, b, 0, SLAB - 0.28, -0.175, -0.025, rng, ragged=4.6)
    for k in range(3):   # level bars that tie the wall to its columns
        front.bar("iron", (a, 1.92 + 0.2 * k, -0.10), (a + 0.55 - 0.1 * k, 1.90 + 0.2 * k, -0.10), 0.007, 5)
    for k in range(4):   # coconut props under the slab
        u = a + 0.25 + 0.55 * k
        front.bar("postwood", (u, 0.12, -0.75), (u + rng.uniform(-0.05, 0.05), SLAB - 0.16, -0.75), 0.045, 8)
        front.bar("postwood", (u + 0.2, 0.12, -1.9), (u + 0.15, SLAB - 0.16, -1.9), 0.045, 8)
    for d in (-0.75, -1.9):
        front.block("postwood", a - 0.1, b + 0.1, SLAB - 0.16, SLAB - 0.06, d - 0.05, d + 0.05, 0.008, back=True)
        front.bar("postwood", (a, 0.9, d + 0.05), (b, 1.5, d + 0.05), 0.026, 6)
    for k in range(9):
        front.block("crate", a - 0.05 + 0.27 * k, a + 0.19 + 0.27 * k, SLAB - 0.06, SLAB - 0.03, -2.6, -0.28, 0, back=True)
    front.panel("chbwall", [(a - 0.2, 0.12), (b + 0.2, 0.12), (b + 0.2, SLAB), (a - 0.2, SLAB)], [], -2.62)   # the room ends at an inner wall
    for r in range(3):   # cement, stacked under the slab where it stays dry
        for k in range(3 - (r == 2)):
            sackful(front, a + 0.42 + 0.56 * k + 0.2 * (r == 2), 0.12 + 0.13 * r, -1.35, rng, "bd_tan")
    # East side towards the lot: a firewall with a missing corner, and orange pipe for wires
    for (v0, v1, rag) in ((0.255, 2.575, 0), (2.825, 5.275, 2.2), (5.525, east.len - 0.26, 0)):
        courses(east, v0, v1, 0, SLAB - 0.28 if not rag else SLAB - 0.48, -0.175, -0.025, rng, ragged=rag)
    for v in (1.2, 4.1):
        C.pipe("bd_orange", [east.p(v, 0.4, 0.0), east.p(v + 0.02, 1.6, 0.012), east.p(v, SLAB - 0.3, 0.0)], 0.014, 6)
        east.block("bd_orange", v - 0.06, v + 0.06, 1.15, 1.27, -0.02, 0.012, 0.004)
    # Upper floor: some bays closed, some only a sill, formwork still on one beam
    y0 = SLAB + 0.12
    a, b = us[0] + 0.125, us[1] - 0.125
    courses(front, a, b, y0, TOP - 0.20, -0.175, -0.025, rng, holes=[[(a + 0.5, y0 + 0.9), (b - 0.5, y0 + 0.9), (b - 0.5, y0 + 1.9), (a + 0.5, y0 + 1.9)]])
    a, b = us[1] + 0.125, us[2] - 0.125
    courses(front, a, b, y0, y0 + 1.2, -0.175, -0.025, rng, ragged=2.4)
    a, b = us[2] + 0.125, us[3] - 0.125
    courses(front, a, b, y0, y0 + 0.8, -0.175, -0.025, rng, ragged=1.6)
    courses(east, 0.255, 2.575, y0, y0 + 1.4, -0.175, -0.025, rng, ragged=3.0)
    courses(east, 2.825, 5.275, y0, TOP - 0.20, -0.175, -0.025, rng)
    courses(east, 5.525, east.len - 0.26, y0, TOP - 0.20, -0.175, -0.025, rng)
    front.block("concrete", 0, us[1] + 0.12, TOP - 0.30, TOP, -0.25, 0.0, 0.012, back=True)
    east.block("concrete", 2.6, east.len, TOP - 0.30, TOP, -0.25, 0.0, 0.012, back=True)
    for d in (-0.29, 0.012):   # boards of a beam that will be cast some day
        front.block("crate", us[1] + 0.10, us[2] + 0.14, TOP - 0.34, TOP + 0.02, d, d + 0.03, 0.004, back=True)
    front.block("crate", us[1] + 0.10, us[2] + 0.14, TOP - 0.37, TOP - 0.34, -0.29, 0.04, 0.004, back=True)
    for k in range(4):
        front.bar("postwood", (us[1] + 0.35 + 0.62 * k, y0, -0.13), (us[1] + 0.35 + 0.62 * k, TOP - 0.36, -0.13), 0.036, 7)
    for k in range(4):
        front.bar("iron", (us[1] + 0.05, TOP - 0.05 - 0.06 * (k // 2), -0.22 + 0.16 * (k % 2)), (us[3] - 0.4, TOP - 0.07 - 0.06 * (k // 2) - 0.10 * (k % 2), -0.22 + 0.16 * (k % 2)), 0.009, 5)
    back.panel("chbwall", [(0, y0), (back.len, y0), (back.len, TOP), (0, TOP)], [], -0.02)
    # Bamboo scaffold: its feet stand against the wall, its platforms begin above every head
    posts = [front.len * t for t in (0.40, 0.56, 0.72, 0.88)]
    for u in posts:
        bamboo(front.p(u, 0.0, 0.085), front.p(u + rng.uniform(-0.04, 0.04), TOP + rng.uniform(0.1, 0.8), 0.085), rng)
        bamboo(front.p(u, 3.05, 0.085), front.p(u, 3.02, 0.98), rng, 0.026)
        bamboo(front.p(u, 3.02, 0.92), front.p(u + 0.02, TOP - 0.05, 0.90), rng, 0.028)
        bamboo(front.p(u, 4.62, 0.05), front.p(u, 4.60, 0.98), rng, 0.026)
        bamboo(front.p(u, SLAB - 0.25, 0.07), front.p(u, 3.02, 0.90), rng, 0.022)   # a strut carries the outer pole
    for y, d in ((3.09, 0.12), (3.07, 0.90), (3.95, 0.93), (4.67, 0.12), (4.65, 0.90), (5.40, 0.93)):
        bamboo(front.p(posts[0] - 0.35, y, d), front.p(posts[-1] + 0.35, y + 0.03, d), rng, 0.026)
    bamboo(front.p(posts[0], 3.1, 0.96), front.p(posts[1], 4.6, 0.96), rng, 0.022)
    bamboo(front.p(posts[3], 3.1, 0.96), front.p(posts[2], 4.6, 0.96), rng, 0.022)
    for y, us_ in ((3.125, (0, 1, 2)), (4.70, (0, 2))):
        for k in us_:
            front.block("crate", posts[0] - 0.25, posts[-1] + 0.25 - 0.3 * (k % 2), y, y + 0.03, 0.20 + 0.23 * k, 0.41 + 0.23 * k, 0.004, back=True)
    bucket(front.p(posts[1] + 0.35, 3.155, 0.55), "bd_blue")
    # A line of washing says that the family already lives upstairs
    C.pipe("cable", C.curve([front.p(us[0] + 0.3, TOP - 0.55, 0.05), front.p(1.4, TOP - 0.72, 0.30), front.p(us[1], TOP - 0.55, 0.05)], 5), 0.006, 4)
    K.zone = ""


def sackful(w, u, y, d, rng, m="jute"):
    import surroundings as S
    S.sack(w, u, y, d - 0.2, 0.27, 0.13, m, 0.36)


def bucket(at, m):
    x, z, y = at
    K.turned(m, (x, z), [(0.10, y), (0.13, y + 0.22), (0.142, y + 0.225), (0.142, y + 0.245), (0.12, y + 0.24), (0.10, y + 0.05), (0.0, y + 0.05)], 14)
    C.pipe("silver", C.curve([(x - 0.135, z, y + 0.235), (x, z + 0.02, y + 0.40), (x + 0.135, z, y + 0.235)], 5), 0.005, 4)


def bamboo(a, b, rng, r=0.034):
    """A pole with its nodes."""
    a, b = Vector(a), Vector(b)
    n = max(2, round((b - a).length / 0.42))
    K.tube("bd_tan", tuple(a), tuple(b), r, 8, r * 0.86)
    ax = (b - a).normalized()
    for k in range(1, n):
        c = a.lerp(b, (k + rng.uniform(-0.12, 0.12)) / n)
        K.tube("bd_brown", tuple(c - ax * 0.008), tuple(c + ax * 0.008), r * 1.10, 8)


def corrugated(w, u0, u1, y0, y1, d, m="tin", lean=0.0):
    """Sheet iron with real waves, seen from both sides."""
    n = max(4, round((u1 - u0) / 0.038))
    K.stone()
    f = lambda k: (u0 + (u1 - u0) * k / n, d + 0.009 * math.cos(math.pi * k))
    for k in range(n):
        (a, p), (b, q) = f(k), f(k + 1)
        v = [w.p(a, y0, p), w.p(b, y0, q), w.p(b + lean, y1, q), w.p(a + lean, y1, p)]
        K.face(m, v, w.dir(0, 0, 1))
        K.face(m, [tuple(Vector(c) - Vector(w.dir(0, 0, 0.003))) for c in v], w.dir(0, 0, -1))


def bag(at, r, h, m, rng):
    """A tied rubbish bag: it sags wide at the foot, folds towards the knot, and no two are alike."""
    x, z, y = at
    ph = [rng.uniform(0, TAU) for _ in range(3)]
    n = 14
    rows = []
    for t, q in ((0.0, 0.62), (0.06, 0.92), (0.28, 1.05), (0.52, 0.94), (0.72, 0.66), (0.86, 0.30), (0.92, 0.12), (0.97, 0.15), (1.06, 0.24)):
        fold = 0.05 + 0.16 * max(0, t - 0.45)
        rows.append([(x + r * q * (1 + 0.10 * math.sin(2 * a + ph[0]) + fold * math.sin(7 * a + ph[1])) * math.cos(a) + 0.04 * t * math.sin(ph[2]),
                      z + r * q * (1 + 0.10 * math.cos(3 * a + ph[1]) + fold * math.sin(7 * a + ph[1])) * math.sin(a), y + h * t) for a in [TAU * k / n for k in range(n)]])
    C.skin(m, rows)


def tyre_flat(at, r, m="rubber", tip=(0, 0)):
    """An old tyre on its side. tip leans it on the pile."""
    x, z, y = at
    n = 22
    ring = lambda q, h: [(x + q * math.cos(TAU * k / n), z + q * math.sin(TAU * k / n), y + h + tip[0] * q * math.cos(TAU * k / n) + tip[1] * q * math.sin(TAU * k / n)) for k in range(n)]
    C.skin(m, [ring(r * 0.60, 0.02), ring(r * 0.90, 0.0), ring(r, 0.04), ring(r, 0.13), ring(r * 0.90, 0.17), ring(r * 0.60, 0.15), ring(r * 0.60, 0.02)], caps=(False, False))


def heap(m, ctr, rx, rz, h, rng, n=20):
    """A soft pile: sand, gravel or loose dirt. It meets the ground in a thin edge."""
    ph = [rng.uniform(0, TAU) for _ in range(3)]
    rows = []
    for t in (0.0, 0.22, 0.45, 0.68, 0.86):
        wob = lambda a: 1 + 0.10 * math.sin(2 * a + ph[0]) + 0.06 * math.sin(5 * a + ph[1] + 3 * t)
        rows.append([(ctr[0] + rx * (1 - t) * wob(a) * math.cos(a), ctr[1] + rz * (1 - t) * wob(a) * math.sin(a), ctr[2] + h * (1 - (1 - t) ** 1.5) * (1 + 0.05 * math.sin(4 * a + ph[2])) * (t > 0)) for a in [TAU * k / n for k in range(n)]])
    rows.append([(ctr[0] + 0.02 * math.cos(TAU * k / n), ctr[1] + 0.02 * math.sin(TAU * k / n), ctr[2] + h) for k in range(n)])
    C.skin(m, rows)


def lot():
    """The idle lot: a low wall that somebody began, wire on crooked posts, the owner's trapal, and everybody's rubbish."""
    piece("empty_lot")
    K.zone = "SE_Lote"
    rng = random.Random(5)
    p = LOT
    front = Wall(p[3], p[2], outward=tuple(Vector((p[3][1] - p[2][1], p[2][0] - p[3][0])).normalized()))
    back, east = Wall(p[0], p[1], outward=(0, 1)), Wall(p[1], p[2], outward=(-1, 0))
    L = front.len
    ground = [(*q, 0.02) for q in p]
    K.stone()
    K.face("earth", ground, (0, 0, 1))
    # Neighbours: a firewall of blocks behind, the bare plastered flank of the tower on the right with its pipes
    courses(back, 0, back.len, 0, 5.4, -0.15, 0, rng)
    for u in (0.12, 2.1, 4.1, back.len - 0.12):
        back.block("concrete", u - 0.12, u + 0.12, 0, 5.4, -0.16, 0.035, 0.012)
    back.block("concrete", 0, back.len, 2.6, 2.85, -0.16, 0.04, 0.012)
    back.block("concrete", 0, back.len, 5.38, 5.52, -0.20, 0.07, 0.015)
    far = Wall((18.0, -33.72), (26.0, -33.72), outward=(0, 1))
    far.panel("chbwall", [(0, 0), (8, 0), (8, 5.4), (0, 5.4)], [], 0)
    K.prism("tin", [(18.0, -42.0), (32.2, -42.0), (32.2, -33.8), (18.0, -33.8)], 5.2, 5.3)
    east.panel("paint", [(0, 0), (east.len, 0), (east.len, 13.4), (0, 13.4)], [], 0.02)
    east.block("dado", 0, east.len, 0, 1.3, -0.02, 0.035, 0)
    for y in (3.4, 6.5, 9.6, 12.6):
        east.block("concrete", 0, east.len, y - 0.1, y + 0.1, -0.02, 0.07, 0.015)
    for v in (2.4, 6.6):
        east.bar("steel", (v, 0.1, 0.08), (v, 13.2, 0.08), 0.05, 10)
        for y in (1.6, 4.6, 7.6, 10.6):
            east.block("iron", v - 0.08, v + 0.08, y, y + 0.05, 0, 0.14, 0.004)
    # The train line passes overhead, so one of its piers stands in the lot
    v = next(r for r in G.SPEC["roofs"] if r["id"] == "LRT_Viaduct")["poly"]
    cx = (min(q[0] for q in v) + max(q[0] for q in v)) / 2
    K.prism("concrete", C.round_poly(G.ccw(G.rect((cx, -30.4), (1.5, 1.3))), 0.22, 4), 0, 4.7, 0.02)
    cap = Wall((cx - 2.6, -30.4), (cx + 2.6, -30.4), outward=(0, 1))
    cap.slab("concrete", [(1.85, 4.6), (3.35, 4.6), (4.7, 5.6), (4.7, 6.02), (0.5, 6.02), (0.5, 5.6)], -0.62, 0.62, 0.03, back=True)
    # Front: five courses of blocks, one bay already robbed, wooden posts and four strands of barbed wire
    gap = (L * 0.40, L * 0.62)
    courses(front, 0.0, gap[0], 0, 0.8, -0.17, -0.02, rng, ragged=1.4)
    courses(front, gap[1], L, 0, 0.8, -0.17, -0.02, rng, ragged=0.9)
    for k, u in enumerate((0.12, L * 0.20, gap[0] - 0.08, gap[1] + 0.08, L * 0.82, L - 0.12)):
        t = rng.uniform(-0.04, 0.04)
        front.bar("postwood", (u, 0, -0.24), (u + t, rng.uniform(1.95, 2.2), -0.24), 0.045, 8)
    for y in (1.10, 1.38, 1.66, 1.92):
        for a, b in ((0.12, gap[0] - 0.08), (gap[1] + 0.08, L - 0.12)):
            pts = C.curve([front.p(a, y, -0.19), front.p((a + b) / 2, y - 0.05, -0.19), front.p(b, y + 0.02, -0.19)], 5)
            C.pipe("iron", pts, 0.004, 4)
            for k in range(1, int((b - a) / 0.22)):
                u = a + 0.22 * k
                h = y - 0.05 * math.sin(math.pi * (u - a) / (b - a))
                front.bar("iron", (u - 0.018, h - 0.018, -0.19), (u + 0.018, h + 0.018, -0.175), 0.003, 3)
    # The gate: two sheets of iron on a timber frame, chained
    a, b = gap
    m = (a + b) / 2
    corrugated(front, a + 0.02, m + 0.03, 0.05, 2.0, -0.12)
    corrugated(front, m - 0.03, b - 0.02, 0.08, 1.93, -0.095, "tin", 0.03)
    for y in (0.45, 1.55):
        front.block("crate", a + 0.02, m - 0.02, y, y + 0.08, -0.105, -0.07, 0.006)
        front.block("crate", m + 0.02, b - 0.02, y - 0.02, y + 0.06, -0.08, -0.045, 0.006)
    C.pipe("silver", C.curve([front.p(m - 0.10, 1.10, -0.07), front.p(m, 1.0, -0.03), front.p(m + 0.10, 1.09, -0.05)], 5), 0.011, 6)
    front.block("bd_yellow", m - 0.03, m + 0.03, 0.93, 1.0, -0.05, -0.02, 0.006)
    K.piece("signs")
    n0, n1 = a - 1.02, a - 0.36   # the warning is wired to the fence, so it faces everyone who comes to throw
    N.art(front, [(n0, 1.10), (n1, 1.10), (n1, 1.66), (n0, 1.66)], N.ONES["basura"], n0, n1, 1.10, 1.66, -0.135)
    K.piece("empty_lot")
    front.block("crate", n0 - 0.01, n1 + 0.01, 1.09, 1.67, -0.16, -0.14, 0.003, back=True)
    N.board(back, 3.35, 6.05, 2.95, 4.25, N.ONES["lote"], 0.02)
    K.piece("empty_lot")
    # The rubbish: it lies highest behind the wall, where people throw it over, and thins towards the back
    heap("earth", (*front.at(L * 0.20, -1.35), 0.0), 1.75, 1.20, 1.02, rng)
    heap("earth", (*front.at(L * 0.80, -1.45), 0.0), 1.55, 1.15, 0.92, rng)
    tone = ("bd_black", "bd_black", "bd_white", "bd_black", "plastic", "bd_green", "bd_black", "bd_cyan")
    crest = lambda u, d: max(1.02 * (1 - (((u - L * 0.20) / 1.75) ** 2 + ((d + 1.35) / 1.20) ** 2) ** 0.75), 0.92 * (1 - (((u - L * 0.80) / 1.55) ** 2 + ((d + 1.45) / 1.15) ** 2) ** 0.75), 0.0)   # the same curve as heap(), or things hover over the slope
    for k in range(46):
        side = L * (0.20 if k % 2 else 0.80)
        u, d = side + rng.gauss(0, 0.66), -1.20 + rng.gauss(0, 0.50)
        u, d = min(max(u, 0.45), L - 0.45), min(max(d, -3.6), -0.58)
        r = rng.uniform(0.19, 0.31)
        y = max(0.0, crest(u, d) - 0.05) + (0.16 if k > 30 else 0.0)
        bag((*front.at(u, d), y), r, r * rng.uniform(1.25, 1.6), tone[k % len(tone)], rng)
    for u, d, r, y, tip in ((L * 0.36, -0.82, 0.31, 0.0, (0, 0)), (L * 0.36, -0.84, 0.30, 0.17, (0.10, 0.02)), (L * 0.645, -1.0, 0.33, 0.0, (0, 0)), (L * 0.47, -2.3, 0.31, 0.02, (0.0, 0.0))):
        tyre_flat((*front.at(u, d), y), r, tip=tip)
    # A mattress against the pier, a chair without a seat, a dead television, a rusty sink, cartons
    f = Wall((cx - 0.75, -29.73), (cx + 0.75, -29.73), outward=(0, 1))
    f.slab("canvas", C.round_poly([(0.05, 0.10), (1.00, 0.02), (1.12, 1.62), (0.17, 1.70)], 0.10, 4), 0.02, 0.19, 0.03, back=True)
    for k in range(3):
        f.block("bd_blue", 0.14 + 0.03 * k, 1.06 + 0.02 * k, 0.40 + 0.42 * k, 0.45 + 0.42 * k, 0.185, 0.195, 0)
    o = front.at(L * 0.50, -1.75)
    chair(o, 0.5, rng)
    tv = Wall(front.at(L * 0.90 - 0.30, -0.95), front.at(L * 0.90 + 0.30, -0.85), outward=front.n)
    y = 0.80
    tv.slab("bd_brown", C.round_poly([(0, y), (0.6, y), (0.6, y + 0.44), (0, y + 0.44)], 0.04, 3), -0.32, 0.0, 0.02, back=True)
    tv.slab("glass", C.round_poly([(0.05, y + 0.06), (0.44, y + 0.06), (0.44, y + 0.38), (0.05, y + 0.38)], 0.06, 4), 0.0, 0.015, 0.012)
    for k in range(2):
        K.turned_out(tv, "silver", 0.52, y + 0.15 + 0.13 * k, 0.0, 0.025, 0.02, 10)
    for u, d, y, q, a in ((L * 0.10, -0.95, 0.72, 0.42, 0.3), (L * 0.27, -0.85, 0.86, 0.34, -0.4), (L * 0.73, -0.92, 0.80, 0.40, 0.2), (L * 0.55, -2.9, 0.02, 0.46, 0.8)):
        carton(front.at(u, d), y, q, a, rng)
    for k in range(26):   # bottles, cups and tins that roll to the front
        u, d = rng.uniform(0.3, L - 0.3), -rng.uniform(0.4, 3.8)
        x, z = front.at(u, d)
        y = crest(u, d) + 0.035
        t = rng.uniform(0, TAU)
        e = Vector((math.cos(t), math.sin(t), 0)) * 0.11
        K.tube(("bd_white", "bd_green", "bd_cyan", "silver", "bd_red")[k % 5], (x - e.x, z - e.y, y), (x + e.x, z + e.y, y + rng.uniform(-0.01, 0.03)), 0.032, 8, 0.020)
    # What the builders next door keep here: sand, gravel, blocks on their side, a drum mixer
    heap("bd_tan", (28.0 - 0.6, -31.9, 0.0), 1.1, 0.9, 0.75, rng)
    for r in range(4):
        for k in range(5 - (r == 3) * 2):
            x, z = 26.45, -28.6 - 0.42 * k
            K.stone()
            K.prism("chb", G.rect((x, z), (0.16, 0.40), rng.uniform(-3, 3)), 0.02 + 0.2 * r, 0.215 + 0.2 * r, 0.006)
            K.prism("chb", G.rect((x + 0.19, z), (0.16, 0.40), rng.uniform(-3, 3)), 0.02 + 0.2 * r, 0.215 + 0.2 * r, 0.006)
    mixer((30.9, -27.6), 0.6)
    # Weeds win in the end: grass along the walls, broad leaves in the corners
    for k in range(70):
        u, d = rng.uniform(0.2, L - 0.2), -rng.choice((rng.uniform(0.32, 0.5), rng.uniform(2.5, 7.5)))
        x, z = front.at(u, d)
        if 26.2 < x < 32.0 and z > -33.5:
            weed((x, z, crest(u, d)), rng.uniform(0.22, 0.62), rng)
    for x, z, h in ((26.6, -32.9, 1.7), (31.5, -32.6, 2.0), (31.6, -25.6, 1.25)):
        banana((x, z), h, rng)
    K.zone = ""


def chair(o, a, rng):
    """A monobloc chair on its side with one leg gone."""
    c, s = math.cos(a), math.sin(a)
    at = lambda x, l, y: (o[0] + x * c - l * s, o[1] + x * s + l * c, y)
    C.skin("bd_white", [[at(x, 0.02 + 0.03 * k, y) for x, y in ((-0.20, 0.05), (0.20, 0.05), (0.22, 0.45), (0.12, 0.52), (-0.12, 0.52), (-0.22, 0.45))] for k in (0, 1)])
    C.skin("bd_white", [[at(x, l, y) for x, y in ((-0.21, 0.02), (0.21, 0.02), (0.21, 0.055), (-0.21, 0.055))] for l in (0.04, 0.24, 0.44)])
    for x, l in ((-0.19, 0.42), (0.19, 0.42), (-0.19, 0.08)):
        K.tube("bd_white", at(x, l, 0.04), at(x * 1.15, l + 0.05, 0.42), 0.020, 7, 0.026)


def carton(o, y, q, a, rng):
    c, s = math.cos(a), math.sin(a)
    at = lambda x, l: (o[0] + x * c - l * s, o[1] + x * s + l * c)
    b = [at(-q / 2, -q * 0.36), at(q / 2, -q * 0.36), at(q / 2, q * 0.36), at(-q / 2, q * 0.36)]
    K.prism("bd_tan", b, y, y + q * 0.62, 0.004)
    top = y + q * 0.62
    for i, lift in ((0, 0.10), (2, 0.05), (1, 0.12)):   # flaps stand open
        p, r = b[i], b[(i + 1) % 4]
        m = ((p[0] + r[0]) / 2 - o[0], (p[1] + r[1]) / 2 - o[1])
        e = [(p[0] + m[0] * 0.55, p[1] + m[1] * 0.55, top + lift), (r[0] + m[0] * 0.55, r[1] + m[1] * 0.55, top + lift)]
        for g in (1, -1):
            K.face("bd_tan", [(*p, top), (*r, top), e[1], e[0]], (0, 0, g))


def mixer(o, a):
    """A one-bagger: a steel drum on a tilted axle, two wheels, an engine box."""
    x, z = o
    c, s = math.cos(a), math.sin(a)
    at = lambda u, d, y: (x + u * c - d * s, z + u * s + d * c, y)
    ax = (Vector(at(0.45, 0, 0.75)) - Vector(at(0, 0, 0))).normalized()
    u_ = Vector(at(0, 1, 0)) - Vector(at(0, 0, 0))
    v_ = ax.cross(u_)
    mid = Vector(at(0, 0, 0.80))
    ring = lambda r, h: [tuple(mid + ax * h + u_ * r * math.cos(TAU * k / 18) + v_ * r * math.sin(TAU * k / 18)) for k in range(18)]
    C.skin("bd_orange", [ring(0.05, -0.34), ring(0.24, -0.32), ring(0.40, -0.10), ring(0.41, 0.08), ring(0.27, 0.40), ring(0.28, 0.42), ring(0.25, 0.41), ring(0.36, 0.06), ring(0.0, -0.02)])
    C.pipe("iron", ring(0.425, -0.02) + ring(0.425, -0.02)[:1], 0.022, 6)
    for d in (-0.52, 0.52):
        K.tube("steel", at(-0.35, d, 0.05), at(0.0, d, 0.80), 0.03, 8)
        K.tube("steel", at(0.42, d, 0.05), at(0.0, d, 0.80), 0.03, 8)
        w = Wall(at(-0.62, d, 0)[:2], at(-0.08, d, 0)[:2])
        vehicles_tyre(w, 0.27, 0.21)
    K.tube("steel", at(0.0, -0.55, 0.80), at(0.0, 0.55, 0.80), 0.026, 8)
    K.prism("bd_orange", [at(u, d, 0)[:2] for u, d in ((-0.62, -0.24), (-0.28, -0.24), (-0.28, 0.24), (-0.62, 0.24))], 0.34, 0.74, 0.02)


def vehicles_tyre(w, u, r):
    n = 18
    ring = lambda q, e: [w.p(u + q * math.cos(TAU * i / n), r + q * math.sin(TAU * i / n), e) for i in range(n)]
    C.skin("rubber", [ring(r * 0.55, -0.05), ring(r * 0.94, -0.055), ring(r, -0.02), ring(r, 0.02), ring(r * 0.94, 0.055), ring(r * 0.55, 0.05)])


def weed(at, h, rng):
    """Tall grass: arched blades from one root, seen from both sides."""
    K.stone()
    b = Vector(at)
    for _ in range(rng.randint(5, 8)):
        a, r = rng.uniform(0, TAU), h * rng.uniform(0.25, 0.55)
        way, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)) * 0.016
        mid, tip = b + way * r * 0.45 + Vector((0, 0, h * 0.72)), b + way * r + Vector((0, 0, h * rng.uniform(0.75, 1.0)))
        for g in (1, -1):
            n = (way * -0.6 + Vector((0, 0, 0.5))) * g
            K.face("leaf", [b - side, b + side, mid + side, mid - side], n)
            K.face("leaf", [mid - side, mid + side, tip], n)


def banana(o, h, rng):
    """A banana plant: it grows on every idle lot. Long ragged leaves on a soft stem."""
    x, z = o
    K.turned("leaf", o, [(0.10, 0), (0.085, h * 0.3), (0.06, h * 0.62)], 10)
    for k in range(7):
        a = TAU * k / 7 + rng.uniform(-0.2, 0.2)
        way = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-way.y, way.x, 0))
        L_ = h * rng.uniform(0.55, 0.75)
        rib = [Vector((x, z, h * 0.58)) + way * L_ * t + Vector((0, 0, L_ * (1.0 * t - 1.15 * t * t))) for t in (0.05, 0.25, 0.45, 0.65, 0.85, 1.0)]
        rib = [T.outdoors(q, -0.75) if False else q for q in rib]
        K.stone()
        for i in range(5):
            w0, w1 = [0.17 * math.sin(math.pi * min(1, 0.16 + 0.84 * t)) + 0.015 for t in (i / 5, (i + 1) / 5)]
            for s in (1, -1):
                q = [rib[i], rib[i + 1], rib[i + 1] + side * s * w1 + Vector((0, 0, 0.05)), rib[i] + side * s * w0 + Vector((0, 0, 0.05))]
                for g in (1, -1):
                    K.face("leaf", q, (0, 0, g))


def build():
    house()
    lot()

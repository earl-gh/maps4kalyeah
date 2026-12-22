"""The plant sites: a broken silver bridge that hangs over the rift between 1896 and 2026.

The ground is gone. What is left is a deck of cracked silver plates on girders and cables, open grating where plates have fallen,
and ten metres of nothing below, lit from the bottom. The walking surface stays flat and solid, exactly as approved.
"""
import math
import random

import bpy
from mathutils import Vector

from kit import G
import kit as K
import sculpt as C

PIT = {"A": (-30.84, -19.56, 10.54, 22.26), "B": (20.75, 31.25, 10.7, 22.1)}
DEEP = -10.0
# Where the ground tore open, as a line across each site (0 to 1). It winds round the cover, so every route crosses it.
CHASM = {"A": ((-0.1, 0.12), (0.2, 0.22), (0.42, 0.10), (0.62, 0.22), (0.68, 0.58), (0.92, 0.72), (0.70, 0.94), (0.36, 0.92), (0.10, 0.66), (-0.1, 0.62)),
         "B": ((1.1, 0.10), (0.80, 0.18), (0.56, 0.12), (0.30, 0.22), (0.10, 0.44), (0.12, 0.76), (0.40, 0.88), (0.64, 0.80), (0.80, 0.50), (1.1, 0.56))}


def away(p, a, b):
    d = (b[0] - a[0], b[1] - a[1])
    t = max(0, min(1, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / (d[0] ** 2 + d[1] ** 2)))
    return math.dist(p, (a[0] + d[0] * t, a[1] + d[1] * t))


def minus(poly, box):
    """Cut a rectangle out of a flat polygon. Returns the pieces outside it."""
    def clip(p, axis, at, keep_low):
        out = []
        for a, b in zip(p, p[1:] + p[:1]):
            ia, ib = (a[axis] <= at) == keep_low or a[axis] == at, (b[axis] <= at) == keep_low or b[axis] == at
            if ia:
                out.append(a)
            if ia != ib:
                t = (at - a[axis]) / (b[axis] - a[axis])
                out.append(tuple(p + (q - p) * t for p, q in zip(a, b)))
        return out if len(out) > 2 else []
    x0, x1, z0, z1 = box
    out, rest = [], list(poly)
    for axis, at, low in ((0, x0, True), (0, x1, False), (1, z0, True), (1, z1, False)):
        if rest:
            piece = clip(rest, axis, at, low)
            if piece:
                out.append(piece)
            rest = clip(rest, axis, at, not low)
    return out


def touches(poly, box):
    x0, x1, z0, z1 = box
    return max(p[0] for p in poly) > x0 and min(p[0] for p in poly) < x1 and max(p[1] for p in poly) > z0 and min(p[1] for p in poly) < z1


def outside(poly):
    """Pieces of a paving stone that still have ground below them."""
    parts = [list(poly)]
    for box in PIT.values():
        parts = [q for p in parts for q in (minus(p, box) if touches(p, box) else [p])]
    return [q for q in parts if abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) > 0.02]


def open_ground():
    """Take the greybox ground away above the rift. Only the picture changes: the collision shape is another file."""
    for ob in list(bpy.data.objects):
        if not ob.name.startswith(("GB_ground", "GB_walk")):
            continue
        v, f = [], []
        for q in ob.data.polygons:
            p = [tuple(ob.data.vertices[i].co) for i in q.vertices]
            flat = abs(q.normal.z) > 0.9 and p[0][2] < 0.1 and any(touches(p, b) for b in PIT.values())
            if flat:
                parts = [p]
                for b in PIT.values():
                    parts = [r for s in parts for r in (minus(s, b) if touches(s, b) else [s])]
            else:
                parts = [p]
            for r in parts:
                f.append(tuple(range(len(v), len(v) + len(r))))
                v.extend(r)
        me = bpy.data.meshes.new(ob.name)
        me.from_pydata(v, [], f)
        me.update()
        ob.data = me


def build(solids):
    for site in "AB":
        deck(site)
        pit(site, solids)
    debris()


def deck(site):
    K.piece("rift_plate")
    K.zone = f"deck_{site}"
    x0, x1, z0, z1 = PIT[site]
    rng = random.Random(site)
    nx, nz = 8, 8
    # Shared, shaken corner points, so the plates fit like a broken plate
    pt = [[(x0 + (x1 - x0) * i / nx + (rng.uniform(-0.36, 0.36) if 0 < i < nx else 0), z0 + (z1 - z0) * j / nz + (rng.uniform(-0.36, 0.36) if 0 < j < nz else 0)) for j in range(nz + 1)] for i in range(nx + 1)]
    line = CHASM[site]
    for i in range(nx):
        for j in range(nz):
            cell = [pt[i][j], pt[i + 1][j], pt[i + 1][j + 1], pt[i][j + 1]]
            c = ((i + 0.5) / nx, (j + 0.5) / nz)
            far = min(away(c, a, b) for a, b in zip(line, line[1:]))
            if far < 0.095:      # the chasm: nothing here but bars, or boards that somebody laid across
                (boards if rng.random() < 0.22 else grating)(cell, rng, site)
                continue
            cut = [cell]
            if rng.random() < 0.35 or far < 0.2:  # plates crack where the chasm pulls at them
                a, b = rng.uniform(0.3, 0.7), rng.uniform(0.3, 0.7)
                mid = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                e, g = mid(cell[0], cell[1], a), mid(cell[3], cell[2], b)
                c = ((e[0] + g[0]) / 2 + rng.uniform(-0.2, 0.2), (e[1] + g[1]) / 2)
                cut = [[cell[0], e, c, g, cell[3]], [e, cell[1], cell[2], g, c]]
            for p in cut:
                plate(p, rng)
    for k in range(7):   # plates that fell, caught on the beams or still falling
        t = rng.random() * (len(line) - 1)
        a, b = line[int(t)], line[int(t) + 1]
        u, v = a[0] + (b[0] - a[0]) * (t % 1), a[1] + (b[1] - a[1]) * (t % 1)
        c = Vector((x0 + (x1 - x0) * u, z0 + (z1 - z0) * v, -1.3 - 0.75 * k))
        e = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.7, 0.7))).normalized()
        g = e.cross(Vector((0.3, 0.2, 1))).normalized()
        h = e.cross(g)
        out = [(0.75, 0.1), (0.35, 0.6), (-0.45, 0.5), (-0.7, -0.15), (-0.1, -0.6), (0.5, -0.45)]
        C.skin("silver", [[c + e * q * n + g * r * n + h * d for q, r in out] for d, n in ((-0.04, 0.97), (-0.025, 1.0), (0.025, 1.0), (0.04, 0.97))])
    # Girders below the plates, seen through every gap
    for k in range(4):
        z = z0 + (z1 - z0) * (k + 0.5) / 4
        girder((x0 - 0.1, z), (x1 + 0.1, z), -0.16, -0.62)
    for k in range(3):
        x = x0 + (x1 - x0) * (k + 0.5) / 3
        girder((x, z0 - 0.1), (x, z1 + 0.1), -0.62, -0.98, 0.09)
    # Cables run from the girders down into the dark; some have snapped
    for k in range(9):
        a = Vector((rng.uniform(x0 + 1, x1 - 1), rng.uniform(z0 + 1, z1 - 1), -0.9))
        if k % 3 == 0:
            pts = [a, a + Vector((0.1, 0.0, -1.0)), a + Vector((rng.uniform(-0.5, 0.5), 0.2, -2.1)), a + Vector((rng.uniform(-0.9, 0.9), 0.5, -2.6))]
        else:
            b = Vector((x0 if rng.random() < 0.5 else x1, a.y + rng.uniform(-3, 3), rng.uniform(-6.5, -4)))
            pts = [a, a.lerp(b, 0.33) + Vector((0, 0, -0.5)), a.lerp(b, 0.66) + Vector((0, 0, -0.5)), b]
        C.pipe("iron", C.curve([tuple(p) for p in pts], 5), 0.035, 6)
    # A kerb of silver holds the plates to the street
    for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
        w = K.Wall(a, b)
        for k in range(int(w.len / 0.5) if site == "B" else 0):   # the city painted a warning before it gave up
            if k % 2:
                K.face("lrtyellow", [w.p(0.5 * k, 0.0275, 0.0), w.p(0.5 * k + 0.4, 0.0275, 0.0), w.p(0.5 * k + 0.3, 0.0275, 0.115), w.p(0.5 * k - 0.1, 0.0275, 0.115)], (0, 0, 1))
        w.run("silver", -0.1, w.len + 0.1, [(-0.05, -0.2), (0.16, -0.2), (0.16, 0.012), (0.12, 0.025), (0.0, 0.026), (-0.05, 0.02)])
        for k in range(int(w.len / 0.55)):
            c = w.at(0.3 + 0.55 * k, 0.07)
            K.turned("iron", c, [(0.03, 0.02), (0.026, 0.032), (0.01, 0.036)], 8)


def plate(p, rng):
    p = G.ccw(p)
    q = K.inset(p, rng.uniform(0.035, 0.10))
    t = 0.018 + rng.uniform(-0.004, 0.006)
    n = len(q)
    C.skin("silver", [[(x, z, -0.12) for x, z in K.inset(q, 0.03)], [(x, z, -0.05) for x, z in K.inset(q, 0.004)], [(x, z, t - 0.016) for x, z in q], [(x, z, t) for x, z in K.inset(q, 0.018)]], caps=(True, True))
    r = K.inset(q, 0.11)
    for i in range(n):   # rivets along each side
        a, b = r[i], r[(i + 1) % n]
        k = max(1, int(math.dist(a, b) / 0.55))
        for j in range(k):
            s = (j + 0.5) / k
            K.turned("iron", (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s), [(0.026, t - 0.002), (0.014, t + 0.012)], 6)
    for i in range(n):   # the broken edge still burns, down in the gap, so the drop between plates stays open
        a, b = q[i], q[(i + 1) % n]
        K.stone()
        mx, mz = sum(v[0] for v in q) / n, sum(v[1] for v in q) / n
        K.face("spark", [(*a, -0.055), (*b, -0.055), (*b, -0.10), (*a, -0.10)], ((a[0] + b[0]) / 2 - mx, (a[1] + b[1]) / 2 - mz, 0))


def boards(p, rng, site):
    """Someone had to cross: old planks on the plaza side, a yellow road plate on the city side."""
    p = K.inset(G.ccw(p), 0.04)
    if site == "B":
        q = K.inset(p, 0.10)
        K.prism("steel", q, -0.04, 0.018, 0.006)
        e = K.inset(q, 0.03)
        for a, b in zip(e, e[1:] + e[:1]):   # worn warning dashes along the edge
            d = Vector(b) - Vector(a)
            n = Vector((-d.y, d.x)).normalized() * 0.09
            m = max(1, int(d.length / 0.3))
            for k in range(m):
                o, w = Vector(a) + d * ((k + 0.35) / m), d * (0.45 / m)
                K.stone()
                K.face("lrtyellow", [(*v, 0.0195) for v in (o, o + w, o + w + n - d.normalized() * 0.05, o + n - d.normalized() * 0.05)], (0, 0, 1))
        return
    a = Vector(p[1]) - Vector(p[0])
    a.normalize()
    b = Vector((-a.y, a.x))
    c = sum((Vector(q) for q in p), Vector((0, 0))) / len(p)
    lo, hi = min((Vector(q) - c).dot(b) for q in p), max((Vector(q) - c).dot(b) for q in p)
    u = lo + 0.05
    while u < hi - 0.15:
        w = rng.uniform(0.17, 0.25)
        n = rng.uniform(-0.07, 0.07)
        l0, l1 = -0.82 + rng.uniform(-0.12, 0.08), 0.82 + rng.uniform(-0.08, 0.12)
        q = [c + a * l0 + b * (u - n), c + a * l1 + b * (u + n), c + a * l1 + b * (u + n + w), c + a * l0 + b * (u - n + w)]
        top = rng.uniform(0.012, 0.024)
        K.prism("hardwood", [tuple(v) for v in q], top - 0.05, top, 0.008)
        for s in (l0 + 0.08, l1 - 0.08):
            K.turned("iron", tuple(c + a * s + b * (u + w / 2)), [(0.013, top), (0.004, top + 0.006)], 6)
        u += w + rng.uniform(0.04, 0.13)


def grating(p, rng, site=""):
    """Steel bar grating: the only floor over the open rift. You see straight down."""
    p = G.ccw(p)
    q = K.inset(p, 0.03)
    n = len(q)
    inner = K.inset(q, 0.07)
    for i in range(n):
        j = (i + 1) % n
        K.stone()
        for a, b, y0, y1, hint in ((q, inner, 0.02, 0.02, (0, 0, 1)),):
            K.face("steel", [(*a[i], y0), (*a[j], y0), (*b[j], y1), (*b[i], y1)], hint)
        m = ((q[i][0] + q[j][0]) / 2 - sum(v[0] for v in q) / n, (q[i][1] + q[j][1]) / 2 - sum(v[1] for v in q) / n)
        K.face("steel", [(*inner[i], 0.02), (*inner[j], 0.02), (*inner[j], -0.07), (*inner[i], -0.07)], (-m[0], -m[1], 0))
        K.face("steel", [(*q[i], 0.02), (*q[j], 0.02), (*q[j], -0.10), (*q[i], -0.10)], (m[0], m[1], 0))
    a = Vector(q[1]) - Vector(q[0])
    a.normalize()
    b = Vector((-a.y, a.x))
    for along, across, step, half, top, low in ((a, b, 0.24, 0.013, 0.018, -0.022), (b, a, 0.62, 0.009, 0.012, -0.008)):
        lo, hi = min(Vector(v).dot(across) for v in inner), max(Vector(v).dot(across) for v in inner)
        k = int((hi - lo) / step)
        for s in range(1, k + 1):
            c = lo + (hi - lo) * s / (k + 1)
            ends = []
            for u, w in zip(inner, inner[1:] + inner[:1]):
                du, dw = Vector(u).dot(across) - c, Vector(w).dot(across) - c
                if du * dw < 0:
                    ends.append(Vector(u).lerp(Vector(w), du / (du - dw)))
            if len(ends) != 2 or (ends[0] - ends[1]).length < 0.05:
                continue
            e, g = ends
            o = across * half
            K.stone()
            K.face("steel", [(*(e - o), top), (*(g - o), top), (*(g + o), top), (*(e + o), top)], (0, 0, 1))
            for t in (-1, 1):
                K.face("steel", [(*(e + o * t), low), (*(g + o * t), low), (*(g + o * t), top), (*(e + o * t), top)], (across.x * t, across.y * t, 0))


def girder(a, b, top, low, t=0.11):
    w = K.Wall(a, b)
    s = [(-t, top), (t, top), (t, top - 0.035), (0.018, top - 0.05), (0.018, low + 0.05), (t, low + 0.035), (t, low), (-t, low), (-t, low + 0.035), (-0.018, low + 0.05), (-0.018, top - 0.05), (-t, top - 0.035)]
    w.run("silver", 0, w.len, s)
    for k in range(int(w.len / 1.4)):
        u = 0.7 + 1.4 * k
        for d in (0.02, -0.02):
            w.block("silver", u - 0.012, u + 0.012, low + 0.05, top - 0.05, d, d * 4.4, 0)


def pit(site, solids):
    """The walls of the rift: this year's street on top, older ground below, then raw rock that thins into light."""
    x0, x1, z0, z1 = PIT[site]
    K.zone = f"pit_{site}"
    rng = random.Random(site + "pit")
    old = site == "A"
    phase = [rng.uniform(0, 6.28) for _ in range(8)]
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
        w = K.Wall(a, b)
        if (w.at(w.len / 2, 1)[0] - cx) ** 2 + (w.at(w.len / 2, 1)[1] - cz) ** 2 > (w.at(w.len / 2, 0)[0] - cx) ** 2 + (w.at(w.len / 2, 0)[1] - cz) ** 2:
            w = K.Wall(a, b, outward=(-w.n[0], -w.n[1]))   # d now runs into the pit
        y = -0.12
        for r, h in enumerate((0.42, 0.5, 0.46, 0.55, 0.5)):  # built courses, more broken the deeper they go
            u = -rng.uniform(0, 0.5)
            while u < w.len:
                e = u + rng.uniform(0.7, 1.3)
                if rng.random() > 0.10 * r:
                    out = rng.uniform(-0.05, 0.10) - 0.10 * r
                    w.block(("adobe" if r else "granite") if old else ("concrete" if r != 1 else "asphalt"), max(u, 0) + 0.01, min(e, w.len) - 0.01, y - h + 0.01, y - 0.01, -0.9, out, 0.04)
                u = e
            y -= h
        if not old:   # reinforcing bars and pipes stick out where the slab broke
            for k in range(9):
                u = rng.uniform(0.4, w.len - 0.4)
                C.pipe("iron", [w.p(u, -0.35 - 0.5 * (k % 3), -0.3), w.p(u + 0.02, -0.36 - 0.5 * (k % 3), 0.25), w.p(u + 0.1, -0.55 - 0.5 * (k % 3), rng.uniform(0.4, 0.7))], 0.016, 5)
            u = w.len * rng.uniform(0.3, 0.7)
            K.tube("steel", w.p(u, -1.9, -0.6), w.p(u, -1.95, 0.35), 0.24, 16)
        else:         # roots hang from the plaza trees
            for k in range(8):
                u = rng.uniform(0.4, w.len - 0.4)
                L = rng.uniform(1.0, 2.6)
                C.sweep("hardwood", C.curve([w.p(u, -0.5, -0.1), w.p(u + 0.1, -0.7, 0.18), w.p(u - 0.08, -0.7 - L * 0.5, 0.26), w.p(u + rng.uniform(-0.3, 0.3), -0.7 - L, 0.12)], 4), [(0.03 * math.cos(t), 0.03 * math.sin(t)) for t in (0, 1.26, 2.5, 3.77, 5.0)], scale=lambda t: 1.15 - t)
        nu, nv = 22, 13   # carved rock face
        grid = []
        for j in range(nv + 1):
            h = y + 0.25 + (DEEP - y - 0.25) * j / nv
            row = []
            for i in range(nu + 1):
                u = w.len * i / nu
                X, Z = w.at(u, 0)
                q = X * 0.9 + Z * 0.7
                bulge = 0.40 * math.sin(q * 1.1 + h * 0.8 + phase[0]) + 0.28 * math.sin(q * 2.3 - h * 1.7 + phase[1]) + 0.16 * math.sin(q * 5.1 + h * 3.3 + phase[2])
                ledge = 0.35 * abs(math.sin(h * 1.35 + 0.5 * math.sin(q * 0.8) + phase[3]))
                row.append(w.p(u, h, -0.75 + bulge * min(1, 4 * min(i, nu - i) / nu + 0.3) + ledge + 0.10 * j / nv * 2))
            grid.append(row)
        K.stone()
        n = nu + 1
        inward = Vector(w.dir(0, 0, 1))
        v = [p for r in grid for p in r]
        f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(nv) for i in range(nu)]
        nn = (Vector(v[f[0][1]]) - Vector(v[f[0][0]])).cross(Vector(v[f[0][3]]) - Vector(v[f[0][0]]))
        K.put("adobe" if old else "rock", v, f if nn.dot(inward) > 0 else [q[::-1] for q in f])
        for k in range(5):   # veins of light in the rock
            u, h = rng.uniform(1, w.len - 1), rng.uniform(-9, -4.5)
            line = [(u, h)]
            for _ in range(5):
                line.append((line[-1][0] + rng.uniform(-0.5, 0.5), line[-1][1] + rng.uniform(0.3, 0.8)))
            C.pipe("spark", [w.p(max(0.2, min(w.len - 0.2, a)), b_, 0.10 - 0.08 * i) for i, (a, b_) in enumerate(line)], 0.035, 5)
    K.stone()
    K.face("abyss", [(x0 - 2, z0 - 2, DEEP), (x1 + 2, z0 - 2, DEEP), (x1 + 2, z1 + 2, DEEP), (x0 - 2, z1 + 2, DEEP)], (0, 0, 1))
    for k in range(9):   # rock that has come loose and does not fall
        rock((rng.uniform(x0 + 1.2, x1 - 1.2), rng.uniform(z0 + 1.2, z1 - 1.2), rng.uniform(-8, -3)), rng.uniform(0.35, 0.95), rng, "adobe" if old else "rock")
    # What stands on the bridge has its own footing in the deep
    for ctr, r, m in solids[site]:
        K.turned(m, ctr, [(r * 0.45, DEEP), (r * 0.5, -6.5), (r * 0.62, -4.0), (r * 0.62, -1.9), (r * 0.8, -1.3), (r * 0.8, -1.05), (r, -0.6), (r, -0.12)], 20)


def rock(c, r, rng, m):
    """A chipped boulder: a ball cut by random planes."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    cuts = [(Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized(), rng.uniform(0.55, 0.85)) for _ in range(10)]
    s = Vector((rng.uniform(0.7, 1.2), rng.uniform(0.7, 1.2), rng.uniform(0.6, 1.0))) * r
    for v in bm.verts:
        for n, d in cuts:
            e = v.co.dot(n) - d
            if e > 0:
                v.co -= n * e
        v.co = Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z))
    bmesh.ops.dissolve_limit(bm, angle_limit=0.06, verts=bm.verts, edges=bm.edges)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r * 0.035, segments=1, affect="EDGES")
    bm.verts.index_update()
    K.stone()
    K.put(m, [tuple(v.co + Vector(c)) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces])
    bm.free()


def torn(x, z, y, rng, top, under):
    """A piece of street pulled apart: tilted broken slabs, thin at the rim, with crumbs that trail below them."""
    way = rng.uniform(0, 6.28)
    for k, (reach, size) in enumerate(((0.0, 0.95), (1.25, 0.55), (-1.15, 0.42))):
        cx, cz, cy = x + reach * math.cos(way), z + reach * math.sin(way), y + rng.uniform(-0.35, 0.35) * (k > 0)
        lean, turn = rng.uniform(0.18, 0.42), rng.uniform(0, 6.28)
        edge = [(a + rng.uniform(-0.2, 0.2), size * rng.uniform(0.72, 1.15)) for a in (0.0, 0.9, 1.8, 2.7, 3.6, 4.5, 5.4)]

        def ring(q, h):
            out = []
            for a, r in edge:
                u, v = r * q * math.cos(a), r * q * math.sin(a)
                rise = lean * (u * math.cos(turn) + v * math.sin(turn))
                out.append((cx + u, cz + v, cy + h + rise))
            return out
        C.skin(top, [ring(0.96, 0.0), ring(1.0, 0.03), ring(0.99, 0.13), ring(0.95, 0.16)])
        C.skin(under, [ring(0.12, -size * 0.55), ring(0.45, -size * 0.40), ring(0.80, -size * 0.17), ring(0.93, 0.0)])
    for _ in range(4):
        rock((x + rng.uniform(-1.2, 1.2), z + rng.uniform(-1.2, 1.2), y - rng.uniform(0.7, 1.5)), rng.uniform(0.07, 0.17), rng, under)


def debris():
    """Above the walls: pieces of both years torn up by the rift, hanging in the air. Always far over a player's head."""
    rng = random.Random(77)
    for site, spots in {"A": ((-33.9, 22.0, 7.4), (-32.6, 9.6, 8.6)), "B": ((32.9, 21.6, 8.6), (33.2, 11.0, 7.4), (19.6, 11.2, 8.8), (27.6, 23.8, 9.8))}.items():
        for k, (x, z, y) in enumerate(spots):
            K.zone = f"debris_{site}"
            torn(x, z, y, rng, *(("granite", "adobe") if site == "A" else ("asphalt", "concrete")))

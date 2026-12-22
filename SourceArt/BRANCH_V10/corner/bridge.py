"""The plant sites: thick metal panels that hold the rift between 1896 and 2026 shut.

The breakers come here to break it, so at the start of a round it still holds. There are only large forged panels, their nails and the
cracks that the strain has opened. The rift is a thick liquid of sky blue, some bluish cyan and a little violet. It presses against the
underside of the panels, so every seam and every crack looks straight into it, and a clear light rises from there and fades.
The walking surface stays flat and solid, exactly as approved.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

from kit import G
import kit as K
import sculpt as C
import smart

PIT = {"A": (-30.84, -19.56, 10.54, 22.26), "B": (20.75, 31.25, 10.7, 22.1)}
VOID = -0.016   # the liquid presses against the panels, so a seam shows it even at a flat angle
GAP = 0.042     # half the width of a seam
TOP = 0.018
SEAMS = {"A": [], "B": []}   # every line that lets light through, for the painted glow on the plates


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


def build():
    for site in "AB":
        deck(site)


def deck(site):
    """Staggered courses of large panels. The seams between them are open slots over the rift."""
    K.piece("rift_plate")
    K.zone = f"deck_{site}"
    x0, x1, z0, z1 = PIT[site]
    rng = random.Random("deck" + site)
    # The bridge runs with the site: along x. The kerb stands on the street, then comes a lit joint, then the plates.
    a0, a1, b0, b1 = x0 + 0.04, x1 - 0.04, z0 + 0.04, z1 - 0.04
    seams = SEAMS[site]
    seams[:] = [((a0, b0), (a1, b0)), ((a1, b0), (a1, b1)), ((a1, b1), (a0, b1)), ((a0, b1), (a0, b0))]
    wide = [2.55, 3.05, 3.05, 2.55]
    k = (b1 - b0) / sum(wide)
    cells, old, z = [], [], b0
    for n, w in enumerate(wide):
        z_ = z + w * k
        if n:
            seams.append(((a0, z), (a1, z)))
        while True:   # joints never line up with the course before
            cuts, u = [], a0 + rng.uniform(2.6, 4.6)
            while u < a1 - 2.3:
                cuts.append(u)
                u += rng.uniform(3.4, 4.9)
            if all(abs(p - q) > 0.7 for p in cuts for q in old):
                break
        old = cuts
        for p, q in zip([a0] + cuts, cuts + [a1]):
            cells.append((p, q, z, z_, "steel" if n % 2 else "silver"))   # every second course is darker, so the deck reads as bands
        seams += [((u, z), (u, z_)) for u in cuts]
        z = z_
    stands = [shape(c) for c in G.COVERS if c.get("base", 0) < 0.5 and c["kind"] != "pole"]
    K.stone()
    K.face("abyss", [(x0 - 0.02, z0 - 0.02, VOID), (x1 + 0.02, z0 - 0.02, VOID), (x1 + 0.02, z1 + 0.02, VOID), (x0 - 0.02, z1 + 0.02, VOID)], (0, 0, 1))
    for c in cells:
        slabbed(*c)
    joints = list(seams)
    fractures(site, (a0, a1, b0, b1), stands, rng)
    K.piece("rift_glow")
    for a, b in joints:   # light rises out of every seam, but not through what stands on it
        n = max(1, round(math.dist(a, b) / 0.5))
        at = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
        inside = lambda k, t: (at[k][0] + (at[k + 1][0] - at[k][0]) * t, at[k][1] + (at[k + 1][1] - at[k][1]) * t)
        open_ = [all(clear_of(inside(k, t), stands, 0.06) for t in (0, 0.2, 0.4, 0.6, 0.8, 1)) for k in range(n)]
        for k in range(n):
            if open_[k]:   # the light sinks before it meets a stall, so it never ends in a cut
                p, q = at[k], at[k + 1]
                if k + 1 < n and not open_[k + 1]:
                    aura(p, q, 0.40, VOID + 0.004, last=True)
                elif k and not open_[k - 1]:
                    aura(q, p, 0.40, VOID + 0.004, last=True)
                else:
                    aura(p, q, 0.40, VOID + 0.004)
    K.piece("rift_plate")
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


def clear_of(p, boxes, gap):
    return all(p[0] < b[0] - gap or p[0] > b[1] + gap or p[1] < b[2] - gap or p[1] > b[3] + gap for b in boxes)


def aura(a, b, high, low=0.012, last=False, end=None):
    """A clear sheet of light on a line. Its shader fades it to nothing at the top. The last one on a crack runs out to a point."""
    K.stone()
    if last:
        K.put("aura", [(*a, low), (*b, low), (*a, low + high)], [(0, 1, 2)])
    else:
        K.put("aura", [(*a, low), (*b, low), (*b, low + (end or high)), (*a, low + high)], [(0, 1, 2, 3)])


def halo(a, b, wide, end):
    """The same light lying on the plate, one strip on each side of a crack. The inner edge is the lower one: the fade reads the height."""
    d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
    s = Vector((-d.y, d.x)) * wide
    e = Vector((-d.y, d.x)) * max(end, 0.004)   # the light narrows with the crack and ends in a point
    for g in (1, -1):
        K.stone()
        p = [(*a, TOP + 0.0050), (*b, TOP + 0.0050), (b[0] + e.x * g, b[1] + e.y * g, TOP + 0.0062), (a[0] + s.x * g, a[1] + s.y * g, TOP + 0.0062)]
        K.put("aura", p if g > 0 else p[::-1], [(0, 1, 2, 3)])


def shape(c):
    """Box around a cover, as x0, x1, z0, z1."""
    if "poly" in c:
        xs, zs = [p[0] for p in c["poly"]], [p[1] for p in c["poly"]]
        return min(xs), max(xs), min(zs), max(zs)
    x, z = c["center"]
    a, b = (c["radius"], c["radius"]) if "radius" in c else (c["size"][0] / 2, c["size"][1] / 2)
    return x - a, x + a, z - b, z + b


SKY, CYAN, VIOLET = (0.62, 1.20, 1.62), (0.46, 1.46, 1.58), (1.08, 0.80, 1.80)   # the light of the rift on metal, as painted tints


def hue(x, z):
    """Share of cyan and of violet in the light at a place. Over a whole site it is about 75 sky blue, 15 cyan and 10 violet."""
    w = 0.5 + 0.5 * np.sin(x * 0.85 + z * 0.55 + 0.8 * np.sin(z * 0.7))
    ease = lambda a, b: np.clip((w - a) / (b - a), 0, 1) ** 2
    return ease(0.10, 0.02), ease(0.955, 0.99)


def slabbed(x0, x1, z0, z1, m):
    """One forged panel: a thick rolled edge, a border that carries the nails and a floor that sits a little lower."""
    box = lambda i: [(x0 + i, z0 + i), (x1 - i, z0 + i), (x1 - i, z1 - i), (x0 + i, z1 - i)]
    ring = lambda i, y: [(x, z, y) for x, z in box(i)]
    e = 0.21
    C.skin(m, [ring(GAP, -0.03), ring(GAP, -0.004), ring(GAP + 0.007, TOP - 0.008), ring(GAP + 0.022, TOP), ring(e, TOP), ring(e + 0.012, TOP - 0.007), ring(e + 0.10, TOP - 0.007)], caps=(False, True))
    for a, b in zip(box(0.125), box(0.125)[1:] + box(0.125)[:1]):
        k = max(2, round(math.dist(a, b) / 0.52))
        for j in range(k):
            s = j / k
            K.turned("iron", (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s), [(0.034, TOP - 0.002), (0.020, TOP + 0.011), (0.0, TOP + 0.013)], 8)


def fractures(site, box, stands, rng):
    """Cracks under strain, at random places: each starts at a heart and forks as it runs. The rift stands open in every one."""
    x0, x1, z0, z1 = box
    spots, seen = [], stands
    for _ in range(600):   # far from each other and from whatever stands here
        p = (rng.uniform(x0 + 0.9, x1 - 0.9), rng.uniform(z0 + 0.9, z1 - 0.9))
        if clear_of(p, seen, 0.40):
            spots.append(p)
    hearts = [max(spots, key=lambda p: -math.dist(p, ((x0 + x1) / 2, (z0 + z1) / 2)))]
    while len(hearts) < 6:
        hearts.append(max(spots, key=lambda p: min(math.dist(p, h) for h in hearts) * rng.uniform(0.55, 1.0)))

    def run(a, b, wide, fork):
        a, b = Vector(a), Vector(b)
        n = max(3, round((b - a).length / 0.30))
        side = Vector((-(b - a).y, (b - a).x)).normalized()
        pts = [a + (b - a) * (i / n) + side * (rng.uniform(-0.085, 0.085) if 0 < i < n else 0) for i in range(n + 1)]
        stop = next((i for i, p in enumerate(pts) if not clear_of(p, seen, 0.04) or not (x0 + 0.1 < p.x < x1 - 0.1 and z0 + 0.1 < p.y < z1 - 0.1)), n + 1)
        pts = pts[:stop]
        if len(pts) < 3:
            return
        n = len(pts) - 1
        for w, y in ((0.030, TOP + 0.0034), (0.0, TOP + 0.0046)):   # a torn lip of bare metal, then the rift itself
            left, right = [], []
            for i, p in enumerate(pts):
                d = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
                h = (wide * (1 - 0.88 * i / n) * (1.25 if i % 2 else 0.8) + w) / 2
                left.append(p + Vector((-d.y, d.x)) * h)
                right.append(p - Vector((-d.y, d.x)) * h)
            K.stone()
            for i in range(n):
                K.face("steel" if w else "abyss", [(*left[i], y), (*right[i], y), (*right[i + 1], y), (*left[i + 1], y)], (0, 0, 1))
        SEAMS[site].extend((tuple(p), tuple(q)) for p, q in zip(pts, pts[1:]))
        K.piece("rift_glow")
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            tall = lambda j: (0.36 if fork else 0.24) * (1 - (j / n) ** 2)
            aura(tuple(p), tuple(q), tall(i), TOP, last=i == n - 1, end=tall(i + 1))
            halo(tuple(p), tuple(q), 0.20 * (1 - (i / n) ** 2), 0.20 * (1 - ((i + 1) / n) ** 2))
        K.piece("rift_plate")
        if fork:
            for i in range(2, n - 1, 3):
                d = (pts[i + 1] - pts[i]).normalized()
                t = rng.choice((-1, 1)) * rng.uniform(0.6, 1.0)
                d = Vector((d.x * math.cos(t) - d.y * math.sin(t), d.x * math.sin(t) + d.y * math.cos(t)))
                run(pts[i], pts[i] + d * rng.uniform(0.7, 1.4), wide * 0.55, False)
    for k, h in enumerate(hearts):   # some are stars, some a single long split
        turn, rays = rng.uniform(0, 6.28), (5, 2, 4, 2, 3, 2)[k]
        for r in range(rays):
            t = turn + 6.283 * r / rays + rng.uniform(-0.35, 0.35)
            reach = rng.uniform(1.3, 2.7) * (1.2 if k == 0 else 1)
            run(h, (h[0] + reach * math.cos(t), h[1] + reach * math.sin(t)), 0.085 if k < 3 else 0.065, True)


def glow(p):
    """Colour of the light on whatever stands on, in or over the rift. p holds points as x, z, height."""
    out = np.ones((len(p), 3))
    for site, (x0, x1, z0, z1) in PIT.items():
        near = (p[:, 0] > x0 - 0.7) & (p[:, 0] < x1 + 0.7) & (p[:, 1] > z0 - 0.7) & (p[:, 1] < z1 + 0.7) & (p[:, 2] < 1.2) & (p[:, 2] > -0.13)
        if not near.any():
            continue
        q = p[near]
        d = np.full(len(q), 9.0)
        for a, b in SEAMS[site]:
            a, e = np.array(a), np.array(b) - np.array(a)
            t = np.clip(((q[:, :2] - a) @ e) / max(e @ e, 1e-9), 0, 1)
            d = np.minimum(d, np.hypot(*(q[:, :2] - a - t[:, None] * e).T))
        flat = np.clip(1 - d / 0.15, 0, 1) * (q[:, 2] < 0.03)            # a halo beside every joint
        rise = np.clip(1 - q[:, 2] / 1.0, 0, 1) ** 1.7 * (q[:, 2] >= 0.03) * 0.75   # and light that climbs the things that stand here
        k = np.maximum(flat, rise)[:, None]
        c, v = (h[:, None] for h in hue(q[:, 0], q[:, 1]))
        tint = np.array(SKY) * (1 - c - v) + np.array(CYAN) * c + np.array(VIOLET) * v
        out[near] = 1 + k * (tint - 1)
    return out


smart.TINTS.append(("V10_", "", glow))

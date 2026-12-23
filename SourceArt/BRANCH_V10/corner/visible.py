"""Work out what a camera can see from each part of the map, so the phone never draws what stands behind a wall.

The map is cut in cells of 4 m on two levels. Many eyes in each cell look in all directions; whatever a look meets is visible there.
The eyes stand a little past the borders too, and what a neighbour cell sees counts too, so nothing pops in. A cell without eyes has no list, and the game then draws all.
"""
import base64
import json
import math
import time

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from cores import spread
from kit import G

CELL, SPLIT_Y, LOOKS = 4.0, 3.35, 700
AIMED, AGAIN = 10, 60   # looks sent straight at a model that the looks all round did not meet
HEIGHTS = ((0.35, 1.0, 1.7, 2.5, 3.2), (3.5, 4.4, 5.4, 6.6, 8.0))
PULLED = 4.6   # the pulled-back view of an area skill rises this high over any street, not only near terraces
CLEAR = ("foliage", "glass", "cable", "spark", "aura")   # a look goes on behind these


def grid():
    x0, x1, z0, z1 = G.SPEC["bounds"]
    return x0 - 4, z0 - 4, math.ceil((x1 - x0 + 8) / CELL), math.ceil((z1 - z0 + 8) / CELL)


def sphere(n):
    """Even directions all round (a sunflower spiral on a ball)."""
    k = np.arange(n) + 0.5
    y = 1 - 2 * k / n
    r, a = np.sqrt(1 - y * y), k * 2.399963
    return np.stack([r * np.cos(a), r * np.sin(a), y], 1)


def turned(d, a, b):
    """Every eye uses its own turn of the same directions, so together they leave no gaps."""
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    m = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]])
    return d @ m.T


def eyes(cell, level, near_floor):
    i, j = cell
    x0, z0, _, _ = grid()
    lo, hi = G.SPEC["bounds"][0::2], G.SPEC["bounds"][1::2]
    out = []
    for a in (-0.12, 0.5, 1.12):
        for b in (-0.12, 0.5, 1.12):
            x, z = x0 + (i + a) * CELL, z0 + (j + b) * CELL
            if not (lo[0] < x < hi[0] and lo[1] < z < hi[1]):
                continue
            for y in HEIGHTS[level]:
                if y > PULLED and not near_floor(x, z):
                    continue
                if not any(base < y < top + 0.2 and G.inside((x, z), q) for _, q, base, top in G.BLOCKS):
                    out.append((x, z, y))
    return out


def high_places():
    """Where a normal camera can be above head height: terraces, decks and stairs, with the length of the camera boom round them."""
    s = G.SPEC
    spots = [np.array(q["poly"], float) for q in s["platforms"] + s["decks"]] + [np.array([q["from"], q["to"]], float) for q in s["stairs"]]
    boxes = [(p[:, 0].min() - 3.2, p[:, 0].max() + 3.2, p[:, 1].min() - 3.2, p[:, 1].max() + 3.2) for p in spots]
    return lambda x, z: any(a < x < b and c < z < d for a, b, c, d in boxes)


def targets(v, f, own, count):
    """For each model: corners and normals of its faces, and how likely each face is picked (by the root of its size, so small ones count too)."""
    v, own = np.array(v, "f8"), np.array(own)
    a, b, c = (v[[p[k] for p in f]] for k in (0, 1, 2))
    n = np.cross(b - a, c - a)
    size = np.sqrt(np.linalg.norm(n, axis=1)) + 1e-9
    out = []
    for k in range(count):
        at = np.nonzero(own == k)[0]
        out.append((a[at], b[at], c[at], n[at], np.cumsum(size[at]) / size[at].sum()) if len(at) else None)
    return out


def aim(world, own, clear, faces, spots, got, rng, only=None, looks=AIMED):
    """Looks round a cell miss what shows through a narrow gap. So each model not met yet is looked at directly, from many eyes."""
    spots, rays = np.array(spots), 0
    for k, face in enumerate(faces):
        if k in got or face is None or (only is not None and k not in only):
            continue
        a, b, c, n, share = face
        pick = np.minimum(np.searchsorted(share, rng.random(looks * 3)), len(share) - 1)
        s, t = rng.random((2, len(pick), 1))
        over = s + t > 1
        s, t = np.where(over, 1 - s, s), np.where(over, 1 - t, t)
        at = a[pick] + (b[pick] - a[pick]) * s + (c[pick] - a[pick]) * t
        eye = spots[rng.integers(len(spots), size=len(pick))]
        front = np.nonzero(((eye - at) * n[pick]).sum(1) > 0)[0][:looks]
        for e, q in zip(eye[front].tolist(), at[front].tolist()):
            o, d, left = Vector(e), Vector(q) - Vector(e), 5
            while left:
                hit, _, m, _ = world.ray_cast(o, d)
                rays += 1
                if hit is None:
                    break
                got.add(own[m])
                if not clear[own[m]]:
                    break
                o, left = hit + d.normalized() * 0.01, left - 1
            if k in got:
                break
    return rays


def table(objects):
    t0 = time.time()
    v, f, own, clear = [], [], [], []
    for k, ob in enumerate(objects):
        n = len(v)
        co = np.empty(len(ob.data.vertices) * 3, "f4")
        ob.data.vertices.foreach_get("co", co)
        v.extend(map(tuple, co.reshape(-1, 3).tolist()))
        f.extend([n + i for i in p.vertices] for p in ob.data.polygons)
        own += [k] * len(ob.data.polygons)
        clear.append(any(w in ob.name for w in CLEAR))
    world = BVHTree.FromPolygons(v, f)
    faces = targets(v, f, own, len(objects))
    x0, z0, nx, nz = grid()
    ball, near_floor = sphere(LOOKS), high_places()
    cast = world.ray_cast

    def around(cell):
        """What one cell sees, from where, and how many looks that took."""
        rng, got, rays = np.random.default_rng([3, *cell]), set(), 0
        spots = eyes(cell[1:], cell[0], near_floor)
        if len(spots) > 18:
            spots = [spots[k] for k in rng.choice(len(spots), 18, replace=False)]
        for e in map(Vector, spots):
            for d in map(Vector, turned(ball, *rng.uniform(0, 6.28, 2)).tolist()):
                o, left = e, 5
                while left:
                    at, _, face, _ = cast(o, d)
                    rays += 1
                    if at is None:
                        break
                    k = own[face]
                    got.add(k)
                    if not clear[k]:
                        break
                    o, left = at + d * 0.01, left - 1
        return got, spots, rays + (aim(world, own, clear, faces, spots, got, rng) if spots else 0)

    def again(cell):
        """What a neighbour cell sees is the most likely gap, so it gets many more looks."""
        l, i, j = cell
        got = set(seen[cell])
        near = set().union(*(seen.get((l, i + a, j + b), ()) for a in (-1, 0, 1) for b in (-1, 0, 1)))
        return got, aim(world, own, clear, faces, places[cell], got, np.random.default_rng([5, *cell]), near - got, AGAIN)

    cells = [(l, i, j) for l in (0, 1) for i in range(nx) for j in range(nz)]
    found = {c: r for c, r in zip(cells, spread(around, cells)) if r[1]}
    seen, places = {c: r[0] for c, r in found.items()}, {c: r[1] for c, r in found.items()}
    more = dict(zip(seen, spread(again, seen)))
    seen = {c: r[0] for c, r in more.items()}
    rays = sum(r[2] for r in found.values()) + sum(r[1] for r in more.values())
    tris = np.array([sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objects])
    # Cheap models stay on from two cells away. So do leaves, glass and the skyline: they show through narrow gaps that looks can miss.
    cheap = {k for k, o in enumerate(objects) if tris[k] < 600 or clear[k] or o.name.startswith("V10_vista")}
    skyline = {k for k, o in enumerate(objects) if o.name.startswith("V10_vista")}
    whole = {}   # every material of one skyline building, so it never shows with a part missing
    for k in skyline:
        whole.setdefault(objects[k].name.split("__")[0], set()).add(k)
    whole = {k: g for g in whole.values() for k in g}
    # The light in a crack is thin enough for every look to miss it, so it goes on with the panel around it.
    named = {o.name: k for k, o in enumerate(objects)}
    lit = {k: {named[n] for n in (name.replace("__deckmetal", "__abyss"), name.replace("rift_plate", "rift_glow").replace("__deckmetal", "__aura")) if n in named}
           for name, k in named.items() if name.startswith("V10_rift_plate") and name.endswith("__deckmetal")}
    wide = {}
    for (l, i, j), got in seen.items():
        near = set().union(*(seen.get((l, i + a, j + b), ()) for a in (-1, 0, 1) for b in (-1, 0, 1)))
        far = set().union(*(seen.get((l, i + a, j + b), ()) for a in range(-2, 3) for b in range(-2, 3)))
        sky = set().union(*(seen.get((l, i + a, j + b), ()) for a in range(-4, 5) for b in range(-4, 5)))   # small and far off, so it shows in slits
        wide[l, i, j] = got | near | (far & cheap) | set().union(*(whole[k] for k in sky & skyline))
        wide[l, i, j] |= set().union(*(lit[k] for k in wide[l, i, j] & lit.keys()))
    print(f"VISIBLE {len(seen)} cells, {rays / 1e6:.1f} million looks, {time.time() - t0:.0f} s;",
          "never seen:", sum(1 for k in range(len(objects)) if not any(k in s for s in wide.values())))
    budget(objects, tris, wide)
    cells = []
    for l in (0, 1):
        for i in range(nx):
            for j in range(nz):
                got = wide.get((l, i, j))
                bits = np.zeros(len(objects), bool)
                if got:
                    bits[list(got)] = True
                cells.append(base64.b64encode(np.packbits(bits, bitorder="little").tobytes()).decode() if got else "")
    return {"cell": CELL, "splitY": SPLIT_Y, "x0": x0, "z0": z0, "nx": nx, "nz": nz, "names": [o.name for o in objects], "cells": cells}


def budget(objects, tris, wide):
    """Triangles in front of a hip camera (56 degrees, 16 to 9), in the worst direction of every cell."""
    box = np.array([[[f(q.co[a] for q in o.data.vertices) for a in range(3)] for f in (min, max)] for o in objects])
    corner = np.array([[box[:, (k >> a) & 1, a] for a in range(3)] for k in range(8)]).transpose(2, 0, 1)
    x0, z0, _, _ = grid()
    tall, broad = math.tan(math.radians(28)), math.tan(math.radians(28)) * 16 / 9
    worst = []
    for (l, i, j), got in wide.items():
        ids = np.array(sorted(got))
        eye = np.array([x0 + (i + 0.5) * CELL, z0 + (j + 0.5) * CELL, 1.6 if l == 0 else 5.0])
        d = corner[ids] - eye
        for h in range(8):
            a = h * math.pi / 4
            ahead, side = d[..., 0] * math.cos(a) + d[..., 1] * math.sin(a), -d[..., 0] * math.sin(a) + d[..., 1] * math.cos(a)
            out = (ahead < 0).all(1) | (side > ahead * broad).all(1) | (side < -ahead * broad).all(1) | (d[..., 2] > ahead * tall).all(1) | (d[..., 2] < -ahead * tall).all(1)
            worst.append((int(tris[ids[~out]].sum()), l, i, j, h * 45))
    n = np.array([q[0] for q in worst])
    print("BUDGET triangles at full detail: middle", int(np.median(n)), "nine in ten under", int(np.percentile(n, 90)), "worst", sorted(worst)[-3:])
    s = sorted(worst)[-1]
    ids = sorted(wide[s[1], s[2], s[3]], key=lambda k: -tris[k])[:16]
    print("BUDGET heaviest there", [(objects[k].name, int(tris[k])) for k in ids])


def write(objects, path):
    path.write_text(json.dumps(table(objects), separators=(",", ":")), encoding="utf-8", newline="\n")
    print("VISIBLE table", round(path.stat().st_size / 1e3), "kB")

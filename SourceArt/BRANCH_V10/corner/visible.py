"""Work out what a camera can see from each part of the map, so the phone never draws what stands behind a wall.

The map is cut in cells of 4 m on two levels. Many eyes in each cell look in all directions; whatever a look meets is visible there.
The eyes stand a little past the borders too, and small things also count when a neighbour sees them, so nothing pops in. A cell without eyes has no list, and the game then draws all.
"""
import base64
import json
import math
import time

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from kit import G

CELL, SPLIT_Y, LOOKS, SMALL = 4.0, 3.35, 1800, 5.0
HEIGHTS = ((0.35, 1.0, 1.7, 2.5, 3.2), (3.5, 4.4, 5.4, 6.6))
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
            if level and not near_floor(x, z):
                continue
            for y in HEIGHTS[level]:
                if not any(base < y < top + 0.2 and G.inside((x, z), q) for _, q, base, top in G.BLOCKS):
                    out.append((x, z, y))
    return out


def high_places():
    """Where a camera can be above head height: terraces, decks and stairs, with the length of the camera boom round them."""
    s = G.SPEC
    spots = [np.array(q["poly"], float) for q in s["platforms"] + s["decks"]] + [np.array([q["from"], q["to"]], float) for q in s["stairs"]]
    boxes = [(p[:, 0].min() - 3.2, p[:, 0].max() + 3.2, p[:, 1].min() - 3.2, p[:, 1].max() + 3.2) for p in spots]
    return lambda x, z: any(a < x < b and c < z < d for a, b, c, d in boxes)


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
    x0, z0, nx, nz = grid()
    ball, near_floor = sphere(LOOKS), high_places()
    rng = np.random.default_rng(3)
    seen = {}
    cast, rays = world.ray_cast, 0
    for level in (0, 1):
        for i in range(nx):
            for j in range(nz):
                spots = eyes((i, j), level, near_floor)
                if not spots:
                    continue
                got = set()
                if len(spots) > 18:
                    spots = [spots[k] for k in rng.choice(len(spots), 18, replace=False)]
                for e in spots:
                    e = Vector(e)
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
                seen[level, i, j] = got
    small = {k for k, o in enumerate(objects) if max(o.dimensions) < SMALL}
    wide = {}
    for (l, i, j), got in seen.items():
        near = set().union(*(seen.get((l, i + a, j + b), ()) for a in (-1, 0, 1) for b in (-1, 0, 1)))
        wide[l, i, j] = got | (near & small)
    tris = np.array([sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objects])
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

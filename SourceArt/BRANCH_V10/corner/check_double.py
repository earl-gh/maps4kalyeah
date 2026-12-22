"""Finds surfaces drawn twice in the same place. They flicker through each other as a speckled pattern in the game.

Run on build/export.blend:  blender -b build/export.blend -P corner/check_double.py
"""
import collections
import json
import math
import pathlib
import random

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

NEAR = 0.0025      # two surfaces closer than this fight for the same pixel
STEP = 0.18        # metres between test points
MIXED = 5.0        # square metres on the whole map where two materials may still meet
LIMIT = 0.02       # square metres that may stay doubled in one place
SOFT = ("__foliage", "__aura", "__abyss", "__rift", "_COL")


TABLE = pathlib.Path(__file__).resolve().parents[3] / "Assets/_Project/Maps/BRANCH_V10/V10_Visibility.json"
REACH = ((-46, 46), (-46, 50), (-6, 9))   # where a player can come close: x, z, height


def drawn():
    names = set(json.loads(TABLE.read_text())["names"])   # only what the game loads
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.name in names and not any(s in o.name for s in SOFT):
            yield o


def stuff(name):
    """The material in a model's name. Blocks of the surroundings end in a number: GB_stone__5."""
    return name.removeprefix("GB_").split("__")[0] if name.startswith("GB_") else name.split("__")[-1].split(".")[0]


def scan(objects):
    rng = random.Random(4)
    verts, tris, owner = [], [], []
    for o in objects:
        base, m = len(verts), o.matrix_world
        verts += [m @ v.co for v in o.data.vertices]
        o.data.calc_loop_triangles()
        for t in o.data.loop_triangles:
            tris.append(tuple(base + i for i in t.vertices))
            owner.append(o.name)
    tree = BVHTree.FromPolygons(verts, tris, epsilon=0.0)
    found = collections.defaultdict(lambda: [0.0, Vector()])
    for k, (a, b, c) in enumerate(tris):
        a, b, c = verts[a], verts[b], verts[c]
        n = (b - a).cross(c - a)
        area = n.length / 2
        if area < 0.0004:
            continue
        if any(max(q[i] for q in (a, b, c)) < lo or min(q[i] for q in (a, b, c)) > hi for i, (lo, hi) in enumerate(REACH)):
            continue
        n.normalize()
        count = max(1, math.ceil(area / STEP ** 2))
        for _ in range(count):
            u, v = rng.random(), rng.random()
            if u + v > 1:
                u, v = 1 - u, 1 - v
            p = a + (b - a) * u + (c - a) * v
            if any(not lo < p[i] < hi for i, (lo, hi) in enumerate(REACH)):
                continue
            start = p + n * NEAR
            left = 2 * NEAR
            while left > 0:
                hit, hn, i, d = tree.ray_cast(start, -n, left)
                if hit is None:
                    break
                if i > k and hn.dot(n) > 0.995:
                    f = found[(owner[k], owner[i], *(round(q / 3) for q in p))]
                    f[0] += area / count
                    f[1] = p.copy()
                    break
                start = hit - n * 1e-5
                left -= d + 1e-5
    bad = sorted(((s, p, key) for key, (s, p) in found.items() if s > LIMIT), key=lambda r: -r[0])
    for s, p, key in sorted(bad, key=lambda r: stuff(r[2][0]) == stuff(r[2][1]))[:40]:   # mixed ones first
        print(f"DOUBLE {s:.2f} m2 at x {p.x:.1f} z {p.y:.1f} height {p.z:.1f}: {key[0]} + {key[1]}")
    mixed = sum(b[0] for b in bad if stuff(b[2][0]) != stuff(b[2][1]))   # two materials in one place are what the eye sees
    print(f"doubled places: {len(bad)}, {sum(b[0] for b in bad):.1f} m2, two materials {mixed:.1f} m2, limit {MIXED}")
    return mixed <= MIXED


if __name__ == "__main__":
    print("DOUBLES", "passed" if scan(drawn()) else "FAILED")

"""Give a back to every thin sheet that a player can see from behind.

The phone draws only the front of a face. An awning, a tarp or an open pipe made of single faces would vanish from below or from inside.
Closed shapes never show their inside, so only parts with an open edge are looked at. A back is a turned copy of the face, a hair behind it.
"""
import time
from collections import Counter

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from cores import spread
from cull import SEE_THROUGH, eyes

LEAST, REACH, GAP, HAIR = 0.003, 45.0, 0.06, 0.003   # square metres, metres of look, metres to what shows through, metres behind the front
NOTICED = 60 / (360 / 0.5317) ** 2   # a hole of 60 pixels on a phone picture 720 pixels high, as seen at 56 degrees
LOOKS = 60


def tree(objects):
    v, f = [], []
    for o in objects:
        if any(k in o.name.split("__")[-1] for k in SEE_THROUGH):
            continue
        n = len(v)
        v.extend(q.co for q in o.data.vertices)
        f.extend([n + i for i in p.vertices] for p in o.data.polygons)
    return BVHTree.FromPolygons(v, f)


def in_the_open(world, spots):
    """Leaves out spots inside a wall or a closed house: from there many looks meet the back of a face."""
    k = np.arange(60) + 0.5
    y, a = 1 - 2 * k / 60, k * 2.399963
    r = np.sqrt(1 - y * y)
    ball = [Vector(d) for d in np.stack([r * np.cos(a), r * np.sin(a), y], 1).tolist()]

    def fine(e):
        back = 0
        for d in ball:
            at, n, _, _ = world.ray_cast(Vector(e), d)
            back += at is not None and n.dot(d) > 0.01
        return back <= 5
    return spots[np.array(spread(fine, spots.tolist()), bool)]


def open_parts(me):
    """For each face: True when its part has an edge that only one face uses. Corners count by place, because shading splits them."""
    key = [tuple(round(c, 3) for c in q.co) for q in me.vertices]
    up, uses = {}, Counter()

    def root(a):
        while up.setdefault(a, a) != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    for p in me.polygons:
        q = [key[i] for i in p.vertices]
        for a, b in zip(q, q[1:] + q[:1]):
            if a != b:
                uses[frozenset((a, b))] += 1
                up[root(a)] = root(b)
    loose = {root(next(iter(e))) for e, n in uses.items() if n == 1}
    return [root(key[p.vertices[0]]) in loose for p in me.polygons]


def shown(objects):
    """Per model, the faces whose back a player can see with something else far enough behind it."""
    world, base = tree(objects), eyes()
    see = in_the_open(world, np.concatenate([base, base + (0, 0, 0.6)]))

    def look(k):
        o, me = objects[k], objects[k].data
        if any(s in o.name.split("__")[-1] for s in SEE_THROUGH):
            return []
        loose, rng, out = open_parts(me), np.random.default_rng([6, k]), []
        for p in me.polygons:
            if p.area < LEAST or not loose[p.index]:
                continue
            n, c = np.array(p.normal), np.array(p.center)
            d = see - c
            dist = np.linalg.norm(d, axis=1)
            behind = np.flatnonzero((p.area * -(d @ n) > NOTICED * dist ** 3) & (d @ n < -0.05 * dist) & (dist < REACH))
            if not len(behind):
                continue
            near = behind[np.argsort(dist[behind])[: LOOKS // 2]]
            pick = np.unique(np.concatenate([near, rng.choice(behind, min(LOOKS // 2, len(behind)), replace=False)]))
            spots = [c] + [c + (np.array(me.vertices[j].co) - c) * 0.85 for j in p.vertices]
            for i, m in enumerate(pick):
                spot = Vector(spots[i % len(spots)])
                ray = Vector(see[m]) - spot
                way = ray.normalized()
                if world.ray_cast(spot + way * 0.001, way, ray.length - 0.051)[0] is not None:
                    continue
                past = world.ray_cast(spot - way * 0.004, -way, GAP)
                if past[0] is None or past[1].dot(way) < 0:   # nothing solid right behind it: a hole
                    out.append(p.index)
                    break
        return out
    return spread(look, range(len(objects))), len(see)


def backs(objects):
    t0, added, area, by = time.time(), 0, 0.0, Counter()
    found, count = shown(objects)
    for o, ids in zip(objects, found):
        if not ids:
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        old = [bm.faces[i] for i in ids]
        m = sum(f.calc_area() for f in old)
        added += sum(len(f.verts) - 2 for f in old)
        area += m
        by[o.name.split("__")[-1] if "__" in o.name else o.name] += m
        new = [g for g in bmesh.ops.duplicate(bm, geom=old)["geom"] if isinstance(g, bmesh.types.BMFace)]
        way = {}
        for f in new:
            for v in f.verts:
                way[v] = way.get(v, Vector()) - f.normal
        for v, w in way.items():
            v.co += w.normalized() * HAIR if w.length > 1e-6 else w
        bmesh.ops.reverse_faces(bm, faces=new)
        bm.to_mesh(o.data)
        bm.free()
    print(f"BACKS {sum(map(len, found))} faces seen from behind got a back, {area:.0f} square metres, {added} triangles, {count} eyes, {time.time() - t0:.0f} s", by.most_common(12))

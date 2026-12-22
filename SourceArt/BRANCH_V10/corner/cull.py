"""Take away what no player can ever see. The phone then draws only what counts.

Eyes stand on every walkable spot, low and as high as the camera boom can reach. A small part goes only when no eye has a clear line to
any of its faces. Large shapes stay, because they still throw shadows and stop light. The skyline throws none, so it is cut face by face.
"""
import math
import random
import time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import kit as K
from kit import G

GRID, SMALL, RAYS = 2.6, 1.6, 70
SEE_THROUGH = ("foliage", "cable", "spark", "glass", "aura")
KEEP = ("V10_rift_plate", "V10_rift_glow", "V10_paving", "V10_street", "GB_")   # floors: always near a player


def eyes():
    s = G.SPEC
    floors = [(p["poly"], p.get("y", p.get("top"))) for p in s["platforms"] + s["decks"]]
    x0, x1, z0, z1 = s["bounds"]
    out = []
    x = x0 + GRID / 2
    while x < x1:
        z = z0 + GRID / 2
        while z < z1:
            if not any(base < 1.5 and G.inside((x, z), q) for _, q, base, _ in G.BLOCKS):
                out += [(x, z, 0.7), (x, z, 2.5)]
            out += [(x, z, y + h) for q, y in floors if G.inside((x, z), q) for h in (0.7, 2.5)]
            z += GRID
        x += GRID
    return np.array(out)


def cull(objects):
    t0 = time.time()
    see = eyes()
    v, f = [], []
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.name.startswith(("V10_", "GB_")) or any(k in ob.name.split("__")[-1] for k in SEE_THROUGH) or ob.name.startswith("V10_vista"):
            continue
        n = len(v)
        v.extend(q.co for q in ob.data.vertices)
        f.extend([n + i for i in p.vertices] for p in ob.data.polygons)
    world = BVHTree.FromPolygons(v, f)
    rng = np.random.default_rng(4)
    before = after = 0
    for ob in objects:
        me = ob.data
        tri = sum(len(p.vertices) - 2 for p in me.polygons)
        before += tri
        if ob.name.startswith(KEEP):
            after += tri
            continue
        sky = ob.name.startswith("V10_vista")
        stone = [d.value for d in me.attributes["stone"].data]
        parts = {}
        for i, s in enumerate(stone):
            parts.setdefault((s, i if sky else 0), []).append(i)
        gone = []
        for ids in parts.values():
            if not sky:
                q = np.array([me.vertices[j].co for i in ids for j in me.polygons[i].vertices])
                if np.linalg.norm(q.max(0) - q.min(0)) > SMALL:
                    continue
            if len(ids) > 24:
                ids_ = [ids[k] for k in rng.choice(len(ids), 24, replace=False)]
            else:
                ids_ = ids
            if not any(visible(me.polygons[i], see, world, rng, max(12, RAYS // max(1, len(ids_) // 3))) for i in ids_):
                gone += ids
        after += tri - sum(len(me.polygons[i].vertices) - 2 for i in gone)
        if gone:
            drop(ob, gone)
    print(f"CULL {len(see)} eyes, {before} triangles before, {after} after, {time.time() - t0:.0f} s")


def visible(p, see, world, rng, rays):
    n = np.array(p.normal)
    c = np.array(p.center) + n * 0.02
    d = see - c
    dist = np.linalg.norm(d, axis=1)
    front = np.flatnonzero((d @ n) > 0.02 * dist)
    if not len(front):
        return False
    if len(front) > rays:
        w = front[np.argsort(dist[front])[: rays // 2]]
        front = np.concatenate([w, rng.choice(front, rays - len(w), replace=False)])
    o = Vector(c)
    for i in front:
        if world.ray_cast(o, Vector(d[i] / dist[i]), dist[i] - 0.05)[0] is None:
            return True
    return False


def drop(ob, ids):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in ids], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()

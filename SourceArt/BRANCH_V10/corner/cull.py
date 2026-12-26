"""Take away what no player can ever see. The phone then draws only what counts.

Eyes stand on every walkable spot, low and as high as the camera boom can reach. A small part goes only when no eye has a clear line to
any of its faces. Large shapes stay, because they still throw shadows and stop light. The skyline throws none, so it is cut face by face.
"""
import math
import random
import time
from collections import Counter

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import kit as K
from cores import spread
from kit import G

GRID, SMALL, RAYS = 2.6, 1.6, 70
SEE_THROUGH = ("foliage", "cable", "spark", "glass", "aura")
KEEP = ("V10_rift_plate", "V10_rift_glow", "V10_paving", "V10_street", "GB_")   # floors: always near a player


HEIGHTS = (0.7, 2.5, 4.1)   # metres over the floor: a low camera, the highest normal one, and the pulled-back view of an area skill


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
                out += [(x, z, h) for h in HEIGHTS]
            out += [(x, z, y + h) for q, y in floors if G.inside((x, z), q) for h in HEIGHTS]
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

    def unseen(k):
        """Faces of one model that nobody can see."""
        ob, me, rng = objects[k], objects[k].data, np.random.default_rng([4, k])
        if ob.name.startswith(KEEP):
            return []
        if ob.name.startswith("V10_vista"):
            return unseen_skyline(me, see, world, rng)
        stone = [d.value for d in me.attributes["stone"].data]
        parts = {}
        for i, s in enumerate(stone):
            parts.setdefault(s, []).append(i)
        gone, found = [], []
        for ids in parts.values():
            q = np.array([me.vertices[j].co for i in ids for j in me.polygons[i].vertices])
            if np.linalg.norm(q.max(0) - q.min(0)) > SMALL:
                continue
            if len(ids) > 24:
                ids_ = [ids[k] for k in rng.choice(len(ids), 24, replace=False)]
            else:
                ids_ = ids
            if not any(visible(me, me.polygons[i], see, world, rng, max(60, RAYS // max(1, len(ids_) // 3)), found) for i in ids_):
                gone.append(ids)
        spots = favourites(found)   # a hidden-looking part gets a second chance from the places that saw its neighbours
        return [i for ids in gone if not (len(spots) and any(visible(me, me.polygons[i], spots, world, rng, len(spots), every=True) for i in ids)) for i in ids]

    count = lambda: sum(len(p.vertices) - 2 for ob in objects for p in ob.data.polygons)
    before = count()
    for ob, gone in zip(objects, together(objects, spread(unseen, range(len(objects))))):
        drop(ob, gone)
    print(f"CULL {len(see)} eyes, {before} triangles before, {count()} after, {time.time() - t0:.0f} s")


def together(objects, gone):
    """A piece that touches a small piece in view stays with it: slats without their box, or a tile without the next, would hang in the air."""
    seen, hidden = [], []
    for k, ob in enumerate(objects):
        if ob.name.startswith("V10_vista") or not gone[k] and not len(ob.data.polygons):
            continue
        me, off, parts = ob.data, set(gone[k]), {}
        for i, d in enumerate(me.attributes["stone"].data):
            parts.setdefault(d.value, []).append(i)
        for ids in parts.values():
            q = np.array([me.vertices[j].co for i in ids for j in me.polygons[i].vertices])
            box = (*(q.min(0) - 0.005), *(q.max(0) + 0.005))
            if ids[0] in off:
                hidden.append((box, k, ids))
            elif np.linalg.norm(q.max(0) - q.min(0)) <= SMALL:
                seen.append(box)
    if not seen or not hidden:
        return gone
    seen, keep = np.array(seen), [set() for _ in objects]
    seen = seen[np.argsort(seen[:, 0])]
    for box, k, ids in hidden:
        near = seen[np.searchsorted(seen[:, 0], box[0] - SMALL):np.searchsorted(seen[:, 0], box[3])]
        if ((near[:, 3:] > box[:3]) & (near[:, :3] < box[3:])).all(1).any():
            keep[k].update(ids)
    print("CULL", sum(len(q) for q in keep), "hidden faces stay beside a piece in view")
    return [[i for i in g if i not in q] for g, q in zip(gone, keep)]


def favourites(found, most=40):
    """The places that saw this model most often."""
    return np.array([e for e, _ in Counter(found).most_common(most)])


def unseen_skyline(me, see, world, rng):
    """The skyline is cut face by face. A face also stays when it touches one that is seen, so a missed look never opens a hole."""
    found = []
    high = see[see[:, 2] > 4]   # the skyline shows most from the decks, and those are few among all eyes
    shown, at = np.zeros(len(me.polygons), bool), {}
    for p in me.polygons:
        for j in p.vertices:   # by place, because parts are split where the shading breaks
            at.setdefault(tuple(round(c, 2) for c in me.vertices[j].co), []).append(p.index)
        shown[p.index] = visible(me, p, high, world, rng, 90, found) or visible(me, p, see, world, rng, 90, found)
    spots = favourites(found)
    for i in np.flatnonzero(~shown) if len(spots) else ():
        shown[i] = visible(me, me.polygons[int(i)], spots, world, rng, len(spots), every=True)
    safe = shown.copy()
    for ids in at.values():
        if shown[ids].any():
            safe[ids] = True
    return np.flatnonzero(~safe).tolist()


def places(me, p):
    """The middle of a face and a spot near each corner, because a wall with a covered middle can still show its edge."""
    n, c = np.array(p.normal), np.array(p.center)
    return [c + n * 0.02] + [c + (np.array(me.vertices[j].co) - c) * 0.9 + n * 0.02 for j in p.vertices]


def visible(me, p, see, world, rng, rays, found=None, every=False):
    """True when an eye has a clear line to the face. found collects the eyes that did. every tries each spot of the face from each eye."""
    n, spots = np.array(p.normal), places(me, p)
    d = see - spots[0]
    dist = np.linalg.norm(d, axis=1)
    front = np.flatnonzero((d @ n) > 0.02 * dist)
    if not len(front):
        return False
    if len(front) > rays:
        w = front[np.argsort(dist[front])[: rays // 2]]
        front = np.concatenate([w, rng.choice(front, rays - len(w), replace=False)])
    for k, i in enumerate(front):
        for c in spots if every else (spots[k % len(spots)],):
            look = Vector(see[i] - c)
            if world.ray_cast(Vector(c), look.normalized(), look.length - 0.05)[0] is None:
                if found is not None:
                    found.append(tuple(see[i]))
                return True
    return False


def drop(ob, ids):
    import bmesh
    if not ids:
        return
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in ids], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()

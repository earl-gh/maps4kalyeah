"""Paint light, shade, edges and gradients into the models, the way a smart material does.

Substance Painter reads baked maps of a model (shade, edges, position, facing) and paints with them. This does the same
in Blender: Cycles bakes the shade, the bevels give the edges, and each corner of each face stores the resulting colour.
Phones read it with no extra texture. The stored colour is half of the multiplier, so 0.5 means no change.
"""
import time

import bpy
import numpy as np

WARM = np.array([0.46, 0.31, 0.33])  # shade on warm stone and wood leans to wine
COOL = np.array([0.33, 0.35, 0.47])  # shade on concrete and paint leans to blue
TINTS = []  # (object prefix, object suffix, function of world points) for colour that follows a place, such as wheel ruts
CUT = "__foliage"  # leaf cards: they get their own light and never darken what stands below them


def lerp(a, b, t):
    return a + (b - a) * t[:, None]


def gather(objects):
    """Read every mesh into flat arrays, one row per face corner."""
    out = {k: [] for k in ("co", "vi", "start", "total", "stone", "wear", "ob")}
    nv = nl = ns = 0
    for n, ob in enumerate(objects):
        me = ob.data
        co = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", co)
        vi = np.empty(len(me.loops), "i4"); me.loops.foreach_get("vertex_index", vi)
        st = np.empty(len(me.polygons), "i4"); me.polygons.foreach_get("loop_start", st)
        to = np.empty(len(me.polygons), "i4"); me.polygons.foreach_get("loop_total", to)
        stone = np.zeros(len(me.polygons), "i4")
        if "stone" in me.attributes:
            me.attributes["stone"].data.foreach_get("value", stone)
        wear = np.empty(len(me.loops) * 4, "f4"); me.color_attributes["Col"].data.foreach_get("color", wear)
        _, stone = np.unique(stone, return_inverse=True)
        out["co"].append(co.reshape(-1, 3)); out["vi"].append(vi + nv); out["start"].append(st + nl); out["total"].append(to)
        out["stone"].append(stone + ns); out["wear"].append(wear.reshape(-1, 4)[:, 1]); out["ob"].append(np.full(len(vi), n))
        nv += len(me.vertices); nl += len(vi); ns += stone.max() + 1
    return {k: np.concatenate(v) for k, v in out.items()}


def bake(a, distances, samples):
    """Shade from nearby shapes, one value per face corner and distance."""
    me = bpy.data.meshes.new("smart")
    me.vertices.add(len(a["co"])); me.vertices.foreach_set("co", a["co"].ravel())
    me.loops.add(len(a["vi"])); me.loops.foreach_set("vertex_index", a["vi"])
    me.polygons.add(len(a["start"])); me.polygons.foreach_set("loop_start", a["start"])
    me.update(calc_edges=True)
    layer = me.color_attributes.new("AO", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = layer
    ob = bpy.data.objects.new("smart", me)
    s = bpy.context.scene
    s.collection.objects.link(ob)
    hidden = [(o, o.hide_render) for o in s.objects if o is not ob]
    for o, _ in hidden:
        o.hide_render = True
    engine, count, clean_ = s.render.engine, s.cycles.samples, s.cycles.use_denoising
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = samples, False
    world, s.world = s.world, bpy.data.worlds.new("bake")  # the pictures keep their own world and settings
    s.render.bake.target = "VERTEX_COLORS"
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    out = []
    for d in distances:
        s.world.light_settings.distance = d
        bpy.ops.object.bake(type="AO")
        got = np.empty(len(a["vi"]) * 4, "f4")
        me.color_attributes["AO"].data.foreach_get("color", got)
        out.append(np.clip(got.reshape(-1, 4)[:, 0], 0, 1))
    for o, was in hidden:
        o.hide_render = was
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.worlds.remove(s.world)
    s.world, s.render.engine, s.cycles.samples, s.cycles.use_denoising = world, engine, count, clean_
    return out


def facing(a):
    """Newell normal, centre and area of every face."""
    p = a["co"][a["vi"]]
    f = np.repeat(np.arange(len(a["start"])), a["total"])
    nxt = np.arange(len(p)) + 1
    nxt[a["start"] + a["total"] - 1] = a["start"]
    c = np.cross(p, p[nxt])
    n = np.stack([np.bincount(f, c[:, i]) for i in range(3)], 1)
    size = np.linalg.norm(n, axis=1)
    mid = np.stack([np.bincount(f, p[:, i]) for i in range(3)], 1) / a["total"][:, None]
    return p, f, nxt, n / np.maximum(size, 1e-9)[:, None], mid, size / 2


def bevels(a, p, f, nxt, n, mid, area):
    """Narrow faces that turn away on two sides: the worn edge of a stone, a board or a letter."""
    q = np.round(p * 2000).astype(np.int64)
    key = (q[:, 0] * 73856093) ^ (q[:, 1] * 19349663) ^ (q[:, 2] * 83492791) ^ (a["stone"][f].astype(np.int64) * 2654435761)
    _, v = np.unique(key, return_inverse=True)
    lo, hi = np.minimum(v, v[nxt]), np.maximum(v, v[nxt])
    e = lo.astype(np.int64) * (v.max() + 1) + hi
    order = np.argsort(e, kind="stable")
    same = np.flatnonzero(e[order][1:] == e[order][:-1])
    l0, l1 = order[same], order[same + 1]
    f0, f1 = f[l0], f[l1]
    dot = (n[f0] * n[f1]).sum(1)
    out = ((mid[f1] - mid[f0]) * n[f0]).sum(1) < -1e-5
    turn = out & (dot < 0.95) & (dot > 0.2)
    count = np.bincount(f0[turn], minlength=len(n)) + np.bincount(f1[turn], minlength=len(n))
    long = np.zeros(len(n))
    np.maximum.at(long, f, np.linalg.norm(p[nxt] - p, axis=1))
    return (count >= 2) & (area / np.maximum(long, 1e-6) < 0.075)


def wave(p, size, seed):
    """Slow smooth drift through the world, about -1 to 1."""
    r = np.random.default_rng(seed)
    return sum(np.sin(p @ (d / np.linalg.norm(d)) * 6.28 / (size * s) + o) for d, s, o in
               zip(r.standard_normal((5, 3)), (1, 1.37, 0.71, 1.9, 0.53), r.uniform(0, 6.28, 5))) / 3.2


def paint(objects, warm, samples=16):
    """warm: one flag per object, true for stone and wood, false for concrete and factory paint."""
    clock = [time.time()]
    a = gather(objects)
    clock.append(time.time())
    near, wide = bake(a, (0.35, 2.4), samples)
    clock.append(time.time())
    p, f, nxt, n, mid, area = facing(a)
    gone = buried(a, near, n, mid)
    clock.append(time.time())
    lone = ((np.bincount(f, near > 0.04) == 0) & ~gone)[f]  # all corners touch something, yet the face shows: treat it as a normal recess
    near[lone], wide[lone] = 0.75, 0.7
    for ao in (near, wide):  # a corner buried in another piece must not stain the visible part of its face
        ok = ao > 0.04
        mean = np.bincount(f, ao * ok) / np.maximum(np.bincount(f, ok), 1)
        ao[~ok] = np.maximum(mean[f][~ok] * 0.8, 0.3)
    # A plastered wall is one coat of paint. Only stones, boards and tiles get a tone of their own.
    coat = np.array([o.name.endswith(("__plaster", "__paint", "__paint2", "__concrete", "__asphalt", "__earth")) for o in objects])
    _, stone = np.unique(np.where(coat[a["ob"]], a["stone"].max() + 1 + a["ob"], a["stone"][f]), return_inverse=True)
    up = n[f][:, 2]
    z = p[:, 2].astype(float)
    # Cavities first: complementary colour, never black.
    shade = np.clip((1 - near) * 0.42 + np.clip(0.72 - wide, 0, 1) * 0.5, 0, 0.75) * np.array([0.45 if o.name.endswith(("__plaster", "__paint")) else 1.0 for o in objects])[a["ob"]]  # large plain walls stay calm, so no rays show. A plain street wall is half open, and that counts as no shade
    col = lerp(np.ones((len(p), 3)), np.where(np.asarray(warm)[a["ob"]][:, None], WARM, COOL), shade)
    # Edges: light and broken, only where the shape really turns.
    edge = bevels(a, p, f, nxt, n, mid, area)[f] * np.clip(0.62 + 0.55 * wave(p, 0.7, 5), 0.1, 1) * np.clip(0.45 + 0.8 * near, 0, 1)
    col *= 1 + edge[:, None] * np.array([0.44, 0.38, 0.27])
    # Every stone, board and letter runs from a cool foot to a warm head.
    k = stone.max() + 1
    lo, hi = np.full(k, 1e9), np.full(k, -1e9)
    np.minimum.at(lo, stone, z); np.maximum.at(hi, stone, z)
    tall = (hi - lo)[stone]
    t = np.where(tall > 0.05, (z - lo[stone]) / np.maximum(tall, 1e-6), 0.6)
    col *= lerp(np.array([0.86, 0.84, 0.91]), np.array([1.10, 1.07, 1.0]), t)
    # No two stones are mixed from the same pot.
    r = np.random.default_rng(3)
    pot = r.uniform(-1, 1, (k, 2))[stone]
    col *= 1 + pot[:, :1] * 0.055 + pot[:, 1:] * np.array([0.03, 0.0, -0.035])
    # Broad washes over walls, dust from the street, sky on top and bounce below.
    w = wave(p, 5.5, 9)[:, None]
    col *= 1 + w * np.array([0.05, 0.012, -0.045])
    foot = np.clip(1 - z / 1.1, 0, 1) ** 1.6 * (np.abs(up) < 0.6)
    col *= lerp(np.ones(3), np.array([0.84, 0.78, 0.74]), foot)
    col *= np.where(up[:, None] > 0.6, np.array([1.05, 1.04, 1.0]), np.where(up[:, None] < -0.6, np.array([0.84, 0.80, 0.90]), 1.0))
    col *= lerp(np.ones(3), np.array([0.40, 0.34, 0.30]), np.clip(a["wear"], 0, 1) * 0.55)
    names = [o.name for o in objects]
    for head, tail, fn in TINTS:
        mine = np.array([n.startswith(head) and n.endswith(tail) for n in names])[a["ob"]]
        if mine.any():
            col[mine] *= fn(p[mine])
    col = np.concatenate([np.clip(col / 2, 0.02, 1), np.ones((len(col), 1))], 1).astype("f4")
    at = 0
    for ob in objects:
        layer = ob.data.color_attributes["Col"].data
        layer.foreach_set("color", col[at:at + len(layer)].ravel())
        at += len(layer)
    clock.append(time.time())
    clean(objects, gone)
    clock.append(time.time())
    print("CLOCK read, bake, buried, colour, clean:", *[round(b - c) for c, b in zip(clock, clock[1:])])
    print("SMART", len(objects), "objects", len(a["start"]), "faces", len(col), "corners, edges", int((edge > 0).sum()), "shade", round(float(shade.mean()), 3), "range", col[:, :3].min().round(2), col[:, :3].max().round(2))


# Mesh quality ------------------------------------------------------------------
def weld(v, f, stones):
    """Join points that belong to one stone, so its bevels can shade as a soft curve. Two-sided sheets keep both sides."""
    index, out, faces, keep, seen = {}, [], [], [], set()

    def point(key, p):
        if key not in index:
            index[key] = len(out)
            out.append(p)
        return index[key]
    for n, (q, s) in enumerate(zip(f, stones)):
        ring = []
        for i in q:
            p = v[i]
            k = point((s, round(p[0], 4), round(p[1], 4), round(p[2], 4)), p)
            if k not in ring:
                ring.append(k)
        if len(ring) < 3:
            continue
        if frozenset(ring) in seen:
            ring = [point((n, "back", k), out[k]) for k in ring]
        seen.add(frozenset(ring))
        faces.append(tuple(ring))
        keep.append(s)
    return out, faces, keep


def buried(a, near, n, mid):
    """Faces no one can ever see, because other pieces press against them on all sides."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dark = np.minimum.reduceat(-near, a["start"]) > -0.02  # every corner is black
    polys = np.split(a["vi"], a["start"][1:])
    tree = BVHTree.FromPolygons(a["co"].tolist(), [q.tolist() for q in polys])
    r = np.random.default_rng(1)
    rays = r.standard_normal((14, 3))
    rays /= np.linalg.norm(rays, axis=1, keepdims=True)
    many = r.standard_normal((48, 3))
    many /= np.linalg.norm(many, axis=1, keepdims=True)
    gone = np.zeros(len(n), bool)
    for i in np.flatnonzero(dark):
        nn, c = n[i], mid[i]
        q = a["co"][polys[i]]
        if np.linalg.norm(np.cross(q - q[0], np.roll(q, -1, 0) - q[0]).sum(0)) / 2 > 0.6:   # three spots prove nothing about a large face
            continue
        spots = [c, c * 0.55 + a["co"][polys[i][0]] * 0.45, c * 0.55 + a["co"][polys[i][len(polys[i]) // 2]] * 0.45]
        dirs = [d if d @ nn > 0 else -d for d in rays]
        gone[i] = all(tree.ray_cast(Vector(p + nn * 0.002), Vector(d), 0.35)[0] is not None for p in spots for d in dirs)
        if gone[i]:   # a few looks can all miss a narrow opening: before a face is thrown away, look again from its middle and near every corner
            sure = many * np.sign(many @ nn)[:, None]
            gone[i] = all(tree.ray_cast(Vector(p + nn * 0.002), Vector(d), 0.35)[0] is not None for p in (c, *(q * 0.85 + c * 0.15)) for d in sure)
    return gone


def soften(ob):
    """Large faces decide the direction of the light on their bevels, so edges look rounded without extra triangles."""
    me = ob.data
    a = {"co": np.empty(len(me.vertices) * 3, "f4"), "vi": np.empty(len(me.loops), "i4"), "start": np.empty(len(me.polygons), "i4"), "total": np.empty(len(me.polygons), "i4")}
    me.vertices.foreach_get("co", a["co"]); me.loops.foreach_get("vertex_index", a["vi"])
    me.polygons.foreach_get("loop_start", a["start"]); me.polygons.foreach_get("loop_total", a["total"])
    a["co"] = a["co"].reshape(-1, 3)
    p, f, nxt, n, mid, area = facing(a)
    order = np.argsort(a["vi"], kind="stable")
    v, g = a["vi"][order], f[order]
    total = n[g] * area[g][:, None]
    for s in range(1, 64):
        same = np.flatnonzero(v[s:] == v[:-s])
        if not len(same):
            break
        i, j = same, same + s
        near = (n[g[i]] * n[g[j]]).sum(1) > 0.62
        i, j = i[near], j[near]
        np.add.at(total, i, n[g[j]] * area[g[j]][:, None])
        np.add.at(total, j, n[g[i]] * area[g[i]][:, None])
    size = np.linalg.norm(total, axis=1, keepdims=True)
    out = np.empty_like(total)
    out[order] = np.where(size > 1e-9, total / np.maximum(size, 1e-9), n[g])
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.normals_split_custom_set(out.astype("f4"))


def clean(objects, gone):
    import bmesh
    at = 0
    for ob in objects:
        k = len(ob.data.polygons)
        drop = gone[at:at + k]
        at += k
        if drop.any():
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(drop)], context="FACES")
            bm.to_mesh(ob.data)
            bm.free()
    for ob in objects:
        if len(ob.data.polygons):
            soften(ob)
        else:  # Unity cannot light an object without a shape
            bpy.data.objects.remove(ob)
    print("CLEAN", int(gone.sum()), "buried faces removed")


def foliage(objects):
    """Leaf cards shade as one round mass: normals leave its middle, the crown is warm and light, the belly is cool and deep."""
    r = np.random.default_rng(12)
    for ob in objects:
        me = ob.data
        co = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", co)
        vi = np.empty(len(me.loops), "i4"); me.loops.foreach_get("vertex_index", vi)
        total = np.empty(len(me.polygons), "i4"); me.polygons.foreach_get("loop_total", total)
        stone = np.empty(len(me.polygons), "i4"); me.attributes["stone"].data.foreach_get("value", stone)
        p = co.reshape(-1, 3)[vi].astype(float)
        f = np.repeat(np.arange(len(total)), total)
        _, g = np.unique(stone, return_inverse=True)
        g = g[f]
        size = np.bincount(g)
        mid = np.stack([np.bincount(g, p[:, i]) / size for i in range(3)], 1)
        card = np.stack([np.bincount(f, p[:, i]) / total for i in range(3)], 1)[f]
        d = p - mid[g]
        reach = np.sqrt(np.bincount(g, (d ** 2).sum(1)) / size)[g]
        n = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6) + np.array([0, 0, 0.35])
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        t = np.clip(0.5 + 0.55 * (card - mid[g])[:, 2] / np.maximum(reach * 0.55, 1e-6), 0, 1)
        col = lerp(np.array([0.62, 0.72, 0.80]), np.array([1.62, 1.46, 1.04]), t)
        col *= (1 + r.uniform(-0.09, 0.09, len(total)))[f][:, None]
        col *= 1 + (r.uniform(-1, 1, (len(size), 1)) * np.array([[0.08, 0.02, -0.05]]))[g]
        me.color_attributes["Col"].data.foreach_set("color", np.concatenate([np.clip(col / 2, 0, 1), np.ones((len(col), 1))], 1).astype("f4").ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.normals_split_custom_set(n.astype("f4"))

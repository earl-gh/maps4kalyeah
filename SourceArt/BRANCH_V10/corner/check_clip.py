"""Prove that no sack, crate, barrel or basket cuts into a wall, a door or another prop, that no branch or leaf enters a building, and that
no large prop (jeepney, tram, cart, stall, booth, post, lamp) stands in a wall or in another prop.

Run: blender -b build/corner.blend -P corner/check_clip.py
Each loose part shrinks by SKIN towards its own middle, so parts that only touch still pass.
"""
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SKIN = 0.012
LOOSE = ("jute", "crate", "plastic")            # the materials that goods are made of
FIXED = ("plaster", "stone", "adobe", "granite", "concrete", "paint", "chb", "slab", "joinery", "hardwood", "rolap", "steel", "iron", "tile", "glass", "wood")
PIECES = ("V10_blockers", "V10_cargo")


def material(ob):
    return ob.name.split("__")[-1].split(".")[0]


def parts(ob):
    me = ob.data
    up = list(range(len(me.vertices)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for e in me.edges:
        a, b = root(e.vertices[0]), root(e.vertices[1])
        up[a] = b
    tag = [root(i) for i in range(len(up))]
    faces = {}
    for p in me.polygons:
        faces.setdefault(tag[p.vertices[0]], []).append(tuple(p.vertices))
    for fs in faces.values():
        ids = sorted({i for f in fs for i in f})
        new = {i: k for k, i in enumerate(ids)}
        v = [me.vertices[i].co.copy() for i in ids]
        yield v, [tuple(new[i] for i in f) for f in fs]


def shrink(v):
    lo = Vector([min(p[i] for p in v) for i in range(3)])
    hi = Vector([max(p[i] for p in v) for i in range(3)])
    mid, half = (lo + hi) / 2, (hi - lo) / 2
    k = [max(0.05, 1 - SKIN / max(h, 1e-4)) for h in half]
    return [Vector([mid[i] + (p[i] - mid[i]) * k[i] for i in range(3)]) for p in v]


walls, goods = [], []
for ob in bpy.data.objects:
    if ob.type != "MESH" or not ob.name.startswith("V10_") or ob.name.startswith(("V10_vista", "V10_tree")):
        continue
    if material(ob).split("_")[0] in LOOSE and ob.name.startswith(PIECES):
        goods.append(ob)
    elif material(ob).split("_")[0] in FIXED:
        walls.append((ob, BVHTree.FromPolygons([v.co for v in ob.data.vertices], [p.vertices for p in ob.data.polygons])))
bad = {}
count = 0
for ob in goods:
    for v, f in parts(ob):
        count += 1
        tree = BVHTree.FromPolygons(shrink(v), f)
        for w, solid in walls:
            hit = tree.overlap(solid)
            if hit:
                c = sum(v, Vector()) / len(v)
                bad.setdefault((ob.name, w.name), []).append(tuple(round(q, 2) for q in c))
print(f"CLIP {count} loose parts, {sum(map(len, bad.values()))} cuts")

# Plants and large props against what is built. A plant may touch its own box; a climber lives on its wall, so only its wood is judged.
BUILT = ("V10_house", "V10_shop", "V10_civic", "V10_roof", "V10_church", "V10_azotea", "V10_lrt", "V10_chb", "V10_arcade", "V10_passage", "V10_undercroft", "V10_stair", "V10_vista")
PROPS = ("V10_jeepney", "V10_tranvia", "V10_cart", "V10_newsstand", "V10_flower_stall", "V10_booth", "V10_pole", "V10_lamp", "V10_planter", "V10_farola", "V10_pylon", "V10_barrier", "V10_counter", "V10_fountain")
mesh = lambda ob: BVHTree.FromPolygons([v.co for v in ob.data.vertices], [p.vertices for p in ob.data.polygons])
every = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("V10_") and len(o.data.polygons)]
built = [(o, mesh(o)) for o in every if o.name.startswith(BUILT) and material(o) not in ("tubeglow", "cable")]
plants = [o for o in every if o.name.startswith("V10_tree") and not o.name.split("@")[-1].startswith("c")]
props = {}
for o in every:
    joined = ("V10_booth@St_", "V10_booth@guards", "V10_pole@cables", "V10_lamp__")   # stairs, rails, wall hooks and wall lamps are fixed to what they touch
    if o.name.startswith(PROPS) and not o.name.startswith(joined) and material(o) != "cable":
        props.setdefault(o.name.split("__")[0], []).append((o, mesh(o)))


def cuts(a, tree, b, solid):
    hit = {i for i, _ in tree.overlap(solid)}
    return [tuple(round(q, 1) for q in a.data.polygons[i].center) for i in hit if a.data.polygons[i].center.z > 0.06]   # feet touch the ground


for o in plants:
    t = mesh(o)
    for b, solid in built + [m for name, g in props.items() if "planter" not in name for m in g]:
        w = cuts(o, t, b, solid)
        if w:
            bad.setdefault((o.name, b.name), []).extend(w)
names = sorted(props)
for i, n in enumerate(names):
    for a, t in props[n]:
        for b, solid in built + [m for k in names[i + 1:] for m in props[k]]:
            w = cuts(a, t, b, solid)
            if w:
                bad.setdefault((a.name, b.name), []).extend(w)
print(f"PLANTS {len(plants)} meshes, PROPS {len(names)}")
for (a, b), where in sorted(bad.items(), key=lambda q: -len(q[1])):
    print("  CUT", len(where), a, "into", b, where[:3])
sys.exit(1 if bad else 0)

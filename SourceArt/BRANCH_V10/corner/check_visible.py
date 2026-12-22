"""Prove that the visibility table hides nothing a player can see.

Run: blender -b build/export.blend --python-exit-code 1 -P corner/check_visible.py
It looks through the cameras of the Unity review, pixel by pixel, and names every model that the camera meets but the table leaves out.
It also compares the depth with the full model of build/corner.blend, so a face that was taken away can never leave a hole.
"""
import base64
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import visible  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
WIDE, HIGH, LIMIT = 320, 180, 0.05


def cameras():
    """The close cameras as written in the review script, and the hip, shoulder and ADS cameras behind each hero place."""
    text = (REPO / "Assets/_Project/Scripts/Editor/BranchV10Review.cs").read_text(encoding="utf-8")
    num = r"\s*(-?[\d.]+)f?\s*"
    vec = r"new Vector3\(" + ",".join([num] * 3) + r"\)"
    for q in re.findall(r'\("(\w+)",\s*' + vec + r",\s*" + vec + r"(?:,\s*([\d.]+)f)?\)", text):
        a, b = Vector((float(q[1]), float(q[3]), float(q[2]))), Vector((float(q[4]), float(q[6]), float(q[5])))
        if q[7]:
            yield q[0], a, b, float(q[7])
        else:
            hero = a + Vector((0, 0, 1.18))
            d = (b - hero).normalized()
            for kind, boom, fov in (("", 2.4, 56.0), ("_shoulder", 1.9, 48.0), ("_ads", 1.5, 40.0)):
                yield q[0] + kind, hero - d * boom + Vector((d.y, -d.x, 0)).normalized() * 0.4, b, fov


def whole():
    """The model before anything was taken away."""
    with bpy.data.libraries.load(str(REPO / "SourceArt/BRANCH_V10/build/corner.blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith(("V10_", "GB_")) and not any(w in n for w in visible.CLEAR)]
    v, f, own = [], [], []
    for ob in dst.objects:
        n = len(v)
        v.extend(tuple(q.co) for q in ob.data.vertices)
        f.extend([n + i for i in p.vertices] for p in ob.data.polygons)
        own += [ob.name] * len(ob.data.polygons)
    return BVHTree.FromPolygons(v, f), own


def main():
    table = json.loads((REPO / "Assets/_Project/Maps/BRANCH_V10/V10_Visibility.json").read_text(encoding="utf-8"))
    names = {n: k for k, n in enumerate(table["names"])}
    v, f, own, cv, cf, cown = [], [], [], [], [], []   # the second three: leaves, glass and cables, which a look goes through
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob.name not in names:
            continue
        if any(w in ob.name for w in visible.CLEAR):
            m = len(cv)
            cv.extend(tuple(ob.matrix_world @ q.co) for q in ob.data.vertices)
            cf.extend([m + i for i in p.vertices] for p in ob.data.polygons)
            cown += [names[ob.name]] * len(ob.data.polygons)
            continue
        n = len(v)
        v.extend(tuple(ob.matrix_world @ q.co) for q in ob.data.vertices)
        f.extend([n + i for i in p.vertices] for p in ob.data.polygons)
        own += [names[ob.name]] * len(ob.data.polygons)
    world, bad = BVHTree.FromPolygons(v, f), 0
    thin = BVHTree.FromPolygons(cv, cf)
    (full, names_), holes = whole(), 0
    for id_, eye, at, fov in cameras():
        i, j = math.floor((eye.x - table["x0"]) / table["cell"]), math.floor((eye.y - table["z0"]) / table["cell"])
        cell = table["cells"][((table["nx"] if eye.z > table["splitY"] else 0) + i) * table["nz"] + j]
        if not cell:
            continue
        bits = base64.b64decode(cell)
        d = (at - eye).normalized()
        side = Vector((d.y, -d.x, 0)).normalized()
        up, t, lost, gap = side.cross(d), math.tan(math.radians(fov / 2)), Counter(), 0
        torn = Counter()
        for y in range(HIGH):
            for x in range(WIDE):
                look = d + side * ((x + 0.5) / WIDE * 2 - 1) * t * WIDE / HIGH + up * ((y + 0.5) / HIGH * 2 - 1) * t
                _, _, hit, far = world.ray_cast(eye, look)
                _, _, k, was = full.ray_cast(eye, look)
                if (far or 999) - (was or 999) > 0.03:
                    gap += 1
                    torn[names_[k]] += 1
                _, _, leaf, near = thin.ray_cast(eye, look)
                if leaf is not None and near < (far or 999) and not bits[cown[leaf] >> 3] >> (cown[leaf] & 7) & 1:
                    lost[cown[leaf]] += 1
                elif hit is not None and not bits[own[hit] >> 3] >> (own[hit] & 7) & 1:
                    lost[own[hit]] += 1
        tris = Counter()
        for name, k in names.items():
            ob = bpy.data.objects.get(name)
            if ob is None or not bits[k >> 3] >> (k & 7) & 1:
                continue
            box = [ob.matrix_world @ Vector(c) - eye for c in ob.bound_box]
            ahead, right, high = [q.dot(d) for q in box], [q.dot(side) for q in box], [q.dot(up) for q in box]
            w = t * WIDE / HIGH
            if max(ahead) < 0 or all(r > a * w for r, a in zip(right, ahead)) or all(-r > a * w for r, a in zip(right, ahead)) or all(h > a * t for h, a in zip(high, ahead)) or all(-h > a * t for h, a in zip(high, ahead)):
                continue
            tris[name] = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        if sum(tris.values()) > 195000:
            print(f"HEAVY {id_}", tris.most_common(14))
        share = 100 * sum(lost.values()) / (WIDE * HIGH)
        bad += share > LIMIT
        holes += gap * 100 / (WIDE * HIGH) > LIMIT
        print(f"SEEN {id_} {share:.3f}% missing, {gap * 100 / (WIDE * HIGH):.3f}% holes, {sum(tris.values()) // 1000}k triangles", [(table["names"][k], n) for k, n in lost.most_common(5)], "HOLES", torn.most_common(4))
    print("SEEN views with missing parts:", bad)
    print("SEEN views with holes:", holes)
    if bad or holes:
        raise SystemExit(1)


main()

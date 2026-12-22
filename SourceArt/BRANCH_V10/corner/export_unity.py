"""Export the corner, its unfinished surroundings and the approved collision shape for Unity.

Run: blender -b build/corner.blend --python-exit-code 1 -P corner/export_unity.py
The collision shape is the greybox from Review 1, so detail can never change where a player may walk.
The only addition is the low bridge plate on each plant site.
"""
import json
import sys
from pathlib import Path

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bridge import PIT  # noqa: E402
from cull import cull  # noqa: E402
import visible  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parents[1] / "Assets/_Project/Maps/BRANCH_V10/Models"
AIR = {"GB_leaf", "GB_far", "GB_sign", "GB_dark", "GB_capiz", "GB_water"}  # never blocks a player or the camera


def slim(me):
    """Round paint and texture places to steps no eye can see. The file packs much smaller, which matters on mobile data."""
    import numpy as np
    for layer, field, width, step in [(q.data, "uv", 2, 512) for q in me.uv_layers] + [(q.data, "color", 4, 256) for q in me.color_attributes]:
        v = np.empty(len(layer) * width, "f4")
        layer.foreach_get(field, v)
        layer.foreach_set(field, np.round(v * step) / step)
    co = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_set("co", np.round(co * 4096) / 4096)


def save(name, objects):
    for ob in objects:
        slim(ob.data)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(filepath=str(OUT / name), use_selection=True, object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="OFF", use_tspace=False, use_triangles=True,
                             colors_type="LINEAR", bake_anim=False, add_leaf_bones=False)
    print("EXPORTED", name, len(objects), "objects", sum(len(o.data.polygons) for o in objects), "faces", round((OUT / name).stat().st_size / 1e6, 2), "MB")


def in_blocks(ob, size=24):
    """Cut a map-wide mesh into square blocks, so far ones can be skipped and each fits a lightmap. The material stays last in the name."""
    cell = lambda f: tuple(int(c // size) for c in f.calc_center_median()[:2])
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    cells = sorted({cell(f) for f in bm.faces})
    bm.free()
    out = []
    for n, want in enumerate(cells):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if cell(f) != want], context="FACES")
        part = ob.copy()
        part.data = ob.data.copy()
        bm.to_mesh(part.data)
        bm.free()
        head, mat = ob.name.rsplit("__", 1) if "__" in ob.name else (ob.name, "")
        part.name = f"{head}#{n}__{mat}" if mat else f"{head}__{n}"
        bpy.context.scene.collection.objects.link(part)
        out.append(part)
    return out


def block_size(o):
    """Metres of the blocks for a mesh, or 0 to leave it whole. A big house in one piece would draw its hidden back walls with its front."""
    long, heavy = max(o.dimensions[:2]), len(o.data.polygons)
    if o.name.startswith("V10_vista"):
        return 90 if heavy > 2500 and long > 120 else 0
    if heavy > 1800 and long > 7:
        return 6
    return 16 if long > 26 and heavy > 400 else 0


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    art = [o for o in bpy.data.objects if o.name.startswith("V10_")]
    around = [o for o in bpy.data.objects if o.name.startswith("GB_")]
    if not art or not around:
        sys.exit("Open build/corner.blend first")
    looks = {k["name"] for k in json.loads((ROOT / "corner/looks.json").read_text(encoding="utf-8"))["looks"]}
    wrong = [o.name for o in art + around if not o.data.polygons or not o.data.materials or o.data.materials[0].name.removeprefix("M_") not in looks]
    if wrong:  # found here in seconds, not on the runner after five minutes
        sys.exit(f"No shape or unknown material: {wrong}")
    cull(art)
    for o in [o for o in art if not o.data.polygons]:
        art.remove(o)
        bpy.data.objects.remove(o)
    whole = art
    art = []
    for o in whole:   # a mesh that spans half the map would be drawn from everywhere
        size = block_size(o)
        art += in_blocks(o, size) if size else [o]
    around = [part for o in around for part in (in_blocks(o, 16) if o.name != "GB_far" else [o])]  # small enough that every block gets a lightmap
    visible.write(art + around, OUT.parent / "V10_Visibility.json")
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "build/export.blend"), copy=True)   # check_visible.py looks at exactly what the game gets
    save("SM_V10_Corner.fbx", art)
    save("SM_V10_Around.fbx", around)
    with bpy.data.libraries.load(str(ROOT / "build/greybox.blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("GB_") and n not in AIR]
    solids = [o for o in dst.objects if o]
    for o in solids:
        bpy.context.scene.collection.objects.link(o)
    for site in "AB":  # the bridge plate: a 4 cm slab with sloping edges, so feet stand on the silver and never trip
        (x0, x1, y0, y1), top = PIT[site], 0.024
        e = 0.3
        v = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), (x0 + e, y0 + e, top), (x1 - e, y0 + e, top), (x1 - e, y1 - e, top), (x0 + e, y1 - e, top)]
        me = bpy.data.meshes.new(f"plate_{site}")
        me.from_pydata(v, [], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        o = bpy.data.objects.new(f"plate_{site}", me)
        bpy.context.scene.collection.objects.link(o)
        solids.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in solids:
        o.select_set(True)
        o.data.materials.clear()
    bpy.context.view_layer.objects.active = solids[0]
    bpy.ops.object.join()
    solids[0].name = "V10_Approved_COL"
    save("SM_V10_NoAutoLOD_COL.fbx", [solids[0]])


main()

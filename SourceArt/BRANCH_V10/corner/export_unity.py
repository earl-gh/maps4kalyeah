"""Export the corner, its unfinished surroundings and the approved collision shape for Unity.

Run: blender -b build/corner.blend --python-exit-code 1 -P corner/export_unity.py
The collision shape is the greybox from Review 1, so detail can never change where a player may walk.
"""
import sys
from pathlib import Path

import bmesh
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parents[1] / "Assets/_Project/Maps/BRANCH_V10/Models"
AIR = {"GB_leaf", "GB_far", "GB_sign", "GB_dark", "GB_capiz", "GB_water"}  # never blocks a player or the camera


def save(name, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(filepath=str(OUT / name), use_selection=True, object_types={"MESH"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="OFF", use_tspace=False, use_triangles=True,
                             colors_type="LINEAR", bake_anim=False, add_leaf_bones=False)
    print("EXPORTED", name, len(objects), "objects", sum(len(o.data.polygons) for o in objects), "faces", round((OUT / name).stat().st_size / 1e6, 2), "MB")


def in_blocks(ob, size=24):
    """Cut a map-wide mesh into square blocks, so far ones can be skipped and each fits a lightmap."""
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
        part.name = f"{ob.name}__{n}"
        bpy.context.scene.collection.objects.link(part)
        out.append(part)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    art = [o for o in bpy.data.objects if o.name.startswith("V10_")]
    around = [o for o in bpy.data.objects if o.name.startswith("GB_")]
    if not art or not around:
        sys.exit("Open build/corner.blend first")
    save("SM_V10_Corner.fbx", art)
    save("SM_V10_Around.fbx", [part for o in around for part in (in_blocks(o) if o.name != "GB_far" else [o])])
    with bpy.data.libraries.load(str(ROOT / "build/greybox.blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("GB_") and n not in AIR]
    solids = [o for o in dst.objects if o]
    for o in solids:
        bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in solids:
        o.select_set(True)
        o.data.materials.clear()
    bpy.context.view_layer.objects.active = solids[0]
    bpy.ops.object.join()
    solids[0].name = "V10_Approved_COL"
    save("SM_V10_NoAutoLOD_COL.fbx", [solids[0]])


main()

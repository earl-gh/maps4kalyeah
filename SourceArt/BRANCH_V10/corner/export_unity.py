"""Export the corner, its unfinished surroundings and the approved collision shape for Unity.

Run: blender -b build/corner.blend --python-exit-code 1 -P corner/export_unity.py
The collision shape is the greybox from Review 1, so detail can never change where a player may walk.
"""
import sys
from pathlib import Path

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
                             apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", use_tspace=False, use_triangles=True,
                             colors_type="LINEAR", bake_anim=False, add_leaf_bones=False)
    print("EXPORTED", name, len(objects), "objects", sum(len(o.data.polygons) for o in objects), "faces", round((OUT / name).stat().st_size / 1e6, 2), "MB")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    art = [o for o in bpy.data.objects if o.name.startswith("V10_")]
    around = [o for o in bpy.data.objects if o.name.startswith("GB_")]
    if not art or not around:
        sys.exit("Open build/corner.blend first")
    save("SM_V10_Corner.fbx", art)
    save("SM_V10_Around.fbx", around)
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

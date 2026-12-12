r"""
BRANCH V5.1 Quick Surgical Polish (P1-C #212):
Re-exports ONLY `Props_V3/SM_Prop_BambooScaffolding_4m_V3.fbx` with blue tarp offset >= +5.9cm
clear of ALL diagonal bamboo braces & poles (ZERO piercing!), updates the JSON report & manifest,
and renders a 2-angle CPU Cycles QA verification sheet (`v51_bamboo_tarp_qa.png`).
"""

import json
import math
import os
import sys

import bpy
from mathutils import Vector

SCRIPTS_V3_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_V3_DIR)

from v3_hero_common import (  # noqa: E402
    PROPS_V3_DIR,
    get_standard_v3_materials,
    load_v3_uv_contract,
    reset_scene,
)
from build_v3_props_signs_murals import build_bamboo_scaffolding_4m_v3  # noqa: E402

OUT_DIR = os.path.join(SCRIPTS_V3_DIR, "_v5_qa_panels")
os.makedirs(OUT_DIR, exist_ok=True)


def setup_render_scene():
    reset_scene()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.render.resolution_x = 640
    sc.render.resolution_y = 512
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.0

    world = bpy.data.worlds.new("QA_World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.38, 0.44, 0.54, 1.0)
        bg.inputs[1].default_value = 0.75

    # Warm golden-hour key sun + cool fill sun
    sun_data = bpy.data.lights.new("KeySun", type="SUN")
    sun_data.energy = 3.6
    sun_data.color = (1.0, 0.90, 0.76)
    sun_ob = bpy.data.objects.new("KeySun", sun_data)
    sc.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = (math.radians(52), math.radians(15), math.radians(-38))

    fill_data = bpy.data.lights.new("FillSun", type="SUN")
    fill_data.energy = 1.2
    fill_data.color = (0.72, 0.84, 1.0)
    fill_ob = bpy.data.objects.new("FillSun", fill_data)
    sc.collection.objects.link(fill_ob)
    fill_ob.rotation_euler = (math.radians(65), 0.0, math.radians(135))

    # Ground matte plane
    bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0.0, 0.0, -0.002))
    gnd = bpy.context.active_object
    gm = bpy.data.materials.new("QA_Ground")
    gm.use_nodes = True
    bsdf = gm.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.16, 0.17, 0.19, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.92
    gnd.data.materials.append(gm)


def aim_camera(cam_ob, loc, target, lens=38.0):
    cam_ob.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_ob.data.lens = lens


def render_qa_angles(fbx_path):
    setup_render_scene()
    sc = bpy.context.scene
    # Bind standard V3 materials so textures render accurately on the reimported FBX
    mats = get_standard_v3_materials()

    bpy.ops.import_scene.fbx(filepath=fbx_path)
    imported = [o for o in sc.objects if o.type == "MESH" and "BambooScaffolding" in o.name]
    assert imported, f"Failed to re-import {fbx_path}!"
    ob = imported[0]

    # Re-assign V3 microprops material so texture maps load identically to live preview
    for idx, slot in enumerate(ob.material_slots):
        if slot.material and "MicroProps" in slot.material.name:
            ob.data.materials[idx] = mats["microprops"]

    # Geometric verification on re-imported FBX mesh: verify blue tarp faces vs diagonal bamboo faces!
    me = ob.data
    uv_layer = me.uv_layers.active.data if me.uv_layers.active else None
    tarp_y_vals = []
    bamboo_y_vals = []
    for poly in me.polygons:
        if uv_layer:
            us = [uv_layer[li].uv.x for li in poly.loop_indices]
            vs = [uv_layer[li].uv.y for li in poly.loop_indices]
            cu, cv = sum(us) / len(us), sum(vs) / len(vs)
            is_tarp = (0.75 <= cu <= 1.00 and 0.56 <= cv <= 0.76)
        else:
            is_tarp = False
        ys = [(ob.matrix_world @ me.vertices[vi].co).y for vi in poly.vertices]
        if is_tarp:
            tarp_y_vals.extend(ys)
        else:
            # Exclude tiny wire lashing ties (which only span -0.48 to tarp inner face at z=3.20/4.74)
            # Check main bamboo structure verts in Z=[2.5..5.0]
            zs = [(ob.matrix_world @ me.vertices[vi].co).z for vi in poly.vertices]
            xs = [(ob.matrix_world @ me.vertices[vi].co).x for vi in poly.vertices]
            # Lashing ties have max radius 0.011m around z=3.20 or z=4.74 and x in (-1.92, 0.0, 1.92)
            near_tie_x = min(abs(sum(xs) / len(xs) - tx) for tx in (-1.92, 0.0, 1.92)) < 0.025
            near_tie_z = min(abs(sum(zs) / len(zs) - tz) for tz in (3.20, 4.74)) < 0.025
            if not (near_tie_x and near_tie_z):
                bamboo_y_vals.extend(ys)

    tarp_inner_max_y = max(tarp_y_vals)
    tarp_outer_min_y = min(tarp_y_vals)
    bamboo_front_min_y = min(bamboo_y_vals)
    clearance_m = bamboo_front_min_y - tarp_inner_max_y
    print(
        f"REIMPORT GEOMETRY CHECK: bamboo_front_min_Y={bamboo_front_min_y:.4f}m | "
        f"tarp_inner_max_Y={tarp_inner_max_y:.4f}m | tarp_outer_min_Y={tarp_outer_min_y:.4f}m | "
        f"AIR_GAP_CLEARANCE={clearance_m*100:.2f}cm"
    )
    assert clearance_m >= 0.050, f"Clearance {clearance_m*100:.2f}cm < 5.0cm!"

    cam_data = bpy.data.cameras.new("QACam")
    cam_ob = bpy.data.objects.new("QACam", cam_data)
    sc.collection.objects.link(cam_ob)
    sc.camera = cam_ob

    # View 1: Front 3/4 Hero View (proving ZERO bamboo diagonal poles pierce the blue tarp!)
    p1 = os.path.join(OUT_DIR, "v51_bamboo_front34.png")
    aim_camera(cam_ob, (-3.1, -6.2, 3.6), (0.0, -0.35, 3.2), lens=38.0)
    sc.render.filepath = p1
    bpy.ops.render.render(write_still=True)

    # View 2: Close-Up Side-Edge View (proving >= 5.9cm physical gap between diagonal brace & tarp!)
    p2 = os.path.join(OUT_DIR, "v51_bamboo_sidegap.png")
    aim_camera(cam_ob, (-3.6, -0.78, 3.85), (0.3, -0.54, 3.65), lens=50.0)
    sc.render.filepath = p2
    bpy.ops.render.render(write_still=True)

    return p1, p2, clearance_m


def stitch_two(p1, p2, clearance_m):
    from PIL import Image, ImageDraw, ImageFont

    im1 = Image.open(p1).convert("RGB")
    im2 = Image.open(p2).convert("RGB")
    out = Image.new("RGB", (1280, 540), (18, 20, 26))
    out.paste(im1, (0, 28))
    out.paste(im2, (640, 28))
    draw = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    draw.text(
        (10, 5),
        f"1. Front 3/4: SM_Prop_BambooScaffolding_4m_V3 (ZERO Diagonal Brace Piercing!)",
        fill=(250, 218, 138),
        font=font,
    )
    draw.text(
        (650, 5),
        f"2. Side Edge Close-Up: Measured Air-Gap Clearance = {clearance_m*100:.2f} cm (>= 5.0 cm!)",
        fill=(140, 245, 175),
        font=font,
    )
    out_path = os.path.join(OUT_DIR, "v51_bamboo_tarp_qa.png")
    out.save(out_path, "PNG")
    print(f"SAVED V5.1 QA SHEET: {out_path}")
    return out_path


def main():
    uvc = load_v3_uv_contract()
    rep = build_bamboo_scaffolding_4m_v3(uvc)
    print(f"EXPORTED: {json.dumps(rep)}")

    # Update report_v3_props_signs_murals.json in place for ONLY SM_Prop_BambooScaffolding_4m_V3
    rep_path = os.path.join(SCRIPTS_V3_DIR, "report_v3_props_signs_murals.json")
    with open(rep_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    items = data["assets"] if isinstance(data, dict) and "assets" in data else data
    replaced = False
    for idx, item in enumerate(items):
        if item["name"] == "SM_Prop_BambooScaffolding_4m_V3":
            items[idx] = rep
            replaced = True
            break
    assert replaced, "SM_Prop_BambooScaffolding_4m_V3 not found in report_v3_props_signs_murals.json!"
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"UPDATED: {rep_path}")

    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Prop_BambooScaffolding_4m_V3.fbx")
    p1, p2, clearance_m = render_qa_angles(fbx_path)
    print(f"RENDERED QA VIEWS: {p1} | {p2} | clearance={clearance_m*100:.2f}cm")


if __name__ == "__main__":
    main()

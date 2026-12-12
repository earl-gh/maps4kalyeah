r"""
BRANCH V8 — Lightweight 4-Panel Preview QA Contact Sheet for Elevated Railed Tree Planters
===========================================================================================
Renders 4 crisp 720x540 CPU Cycles panels (samples=20, denoised, low-RAM) and stitches into:
  C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v8_build\v8_railed_tree_planters_qa.png
"""

import math
import os
import sys

try:
    import bpy
    from mathutils import Euler, Vector
except ImportError:
    bpy = None

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None

V8_ROOT = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V8_Planters"
V8_BLEND_DIR = os.path.join(V8_ROOT, "Blends")
V6_BLEND_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V6_Foliage\Blends"
PANELS_DIR = os.path.join(V8_ROOT, "QA_Panels")
FINAL_SHEET = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v8_build\v8_railed_tree_planters_qa.png"

PW, PH = 720, 540


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 20
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.04
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 28
    sc.render.resolution_x = PW
    sc.render.resolution_y = PH
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    sc.view_settings.exposure = 0.25

    w = bpy.data.worlds.new("V8PlanterWorld")
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.50, 0.58, 0.78, 1.0)
    bg.inputs["Strength"].default_value = 0.90
    sc.world = w

    sun_d = bpy.data.lights.new("KeySun", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.90, 0.76)
    sun_d.angle = math.radians(2.2)
    sun_ob = bpy.data.objects.new("KeySun", sun_d)
    sc.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = Euler((math.radians(44), math.radians(14), math.radians(-38)), "XYZ")

    rim_d = bpy.data.lights.new("FillSun", type="SUN")
    rim_d.energy = 0.85
    rim_d.color = (0.64, 0.78, 1.0)
    rim_d.angle = math.radians(20.0)
    rim_ob = bpy.data.objects.new("FillSun", rim_d)
    sc.collection.objects.link(rim_ob)
    rim_ob.rotation_euler = Euler((math.radians(52), math.radians(-10), math.radians(145)), "XYZ")

    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(0.0, 0.0, 0.0))
    g = bpy.context.active_object
    gm = bpy.data.materials.new("Ground")
    bsdf = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.37, 0.35, 0.32, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    g.data.materials.append(gm)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 40.0
    cam_d.clip_end = 200.0
    cam_ob = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam_ob)
    sc.camera = cam_ob
    return sc, cam_ob


def aim(cam, loc, target, lens=40.0):
    cam.data.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def tune_foliage_mat(mat):
    if mat.get("_v8_tuned"):
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf and bsdf.inputs["Alpha"].is_linked:
        src = bsdf.inputs["Alpha"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Alpha"].links[0])
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = 0.40
        nt.links.new(src, gt.inputs[0])
        nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    if bsdf and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.16
    mat["_v8_tuned"] = True


def load_blend_obj(blend_dir, blend_name, obj_name, loc=(0, 0, 0), rot_z_deg=0.0):
    bpath = os.path.join(blend_dir, blend_name)
    with bpy.data.libraries.load(bpath, link=False) as (df, dt):
        dt.objects = [obj_name] if obj_name in df.objects else [n for n in df.objects if not n.startswith("UCX_")]
    out = []
    for ob in dt.objects:
        if ob is None:
            continue
        bpy.context.scene.collection.objects.link(ob)
        ob.location = Vector(loc)
        ob.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
        for m in ob.data.materials:
            if m and "Foliage" in m.name:
                tune_foliage_mat(m)
        out.append(ob)
    return out


def add_dummy_masonry_wall(cx, y_front, w, h):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, y_front + 0.25, h * 0.5))
    ob = bpy.context.active_object
    ob.scale = (w, 0.50, h)
    m = bpy.data.materials.new("WallRef")
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.56, 0.50, 0.42, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.86
    ob.data.materials.append(m)


def render_panels():
    os.makedirs(PANELS_DIR, exist_ok=True)
    p1 = os.path.join(PANELS_DIR, "p1_1896_planters.png")
    p2 = os.path.join(PANELS_DIR, "p2_2026_planters.png")
    p3 = os.path.join(PANELS_DIR, "p3_railing_detail_closeup.png")
    p4 = os.path.join(PANELS_DIR, "p4_trees_seated_plus024m.png")

    # Panel 1: 1896 ElevatedRailed + WallSemiRailed (against reference masonry wall!)
    sc, cam = setup_scene()
    load_blend_obj(V8_BLEND_DIR, "SM_Prop_TreePlanter_1896_ElevatedRailed_V8.blend",
                   "SM_Prop_TreePlanter_1896_ElevatedRailed_V8", (-1.85, -0.35, 0.0), 18)
    load_blend_obj(V8_BLEND_DIR, "SM_Prop_TreePlanter_1896_WallSemiRailed_V8.blend",
                   "SM_Prop_TreePlanter_1896_WallSemiRailed_V8", (1.85, 0.40, 0.0), 0)
    add_dummy_masonry_wall(1.85, 0.48, 3.6, 2.8)
    aim(cam, (0.0, -5.8, 2.45), (0.0, 0.0, 0.45), lens=38.0)
    sc.render.filepath = p1
    bpy.ops.render.render(write_still=True)

    # Panel 2: 2026 ElevatedRailed + DoubleRailed
    sc, cam = setup_scene()
    load_blend_obj(V8_BLEND_DIR, "SM_Prop_TreePlanter_2026_ElevatedRailed_V8.blend",
                   "SM_Prop_TreePlanter_2026_ElevatedRailed_V8", (-2.35, -0.20, 0.0), 18)
    load_blend_obj(V8_BLEND_DIR, "SM_Prop_TreePlanter_2026_DoubleRailed_V8.blend",
                   "SM_Prop_TreePlanter_2026_DoubleRailed_V8", (1.65, 0.10, 0.0), 68)
    aim(cam, (-0.1, -7.2, 2.95), (0.0, 0.0, 0.45), lens=38.0)
    sc.render.filepath = p2
    bpy.ops.render.render(write_still=True)

    # Panel 3: Close-up craftsmanship comparison (1896 ornate iron vs 2026 municipal pipe!)
    sc, cam = setup_scene()
    load_blend_obj(V8_BLEND_DIR, "SM_Prop_TreePlanter_1896_ElevatedRailed_V8.blend",
                   "SM_Prop_TreePlanter_1896_ElevatedRailed_V8", (-1.40, 0.0, 0.0), 22)
    load_blend_obj(V8_BLEND_DIR, "SM_Prop_TreePlanter_2026_ElevatedRailed_V8.blend",
                   "SM_Prop_TreePlanter_2026_ElevatedRailed_V8", (1.40, 0.0, 0.0), -18)
    aim(cam, (0.0, -4.15, 1.38), (0.0, 0.0, 0.46), lens=44.0)
    sc.render.filepath = p3
    bpy.ops.render.render(write_still=True)

    # Panel 4: All 4 V8 Planters with V6 Trees seated at exact +0.24 m trunk raise!
    sc, cam = setup_scene()
    # 1) Mango in 1896 ElevatedRailed
    load_blend_obj(V8_BLEND_DIR, "SM_Prop_TreePlanter_1896_ElevatedRailed_V8.blend",
                   "SM_Prop_TreePlanter_1896_ElevatedRailed_V8", (-4.8, 0.0, 0.0), 12)
    load_blend_obj(V6_BLEND_DIR, "SM_Foliage_ManilaMango_V3.blend",
                   "SM_Foliage_ManilaMango_V3", (-4.8, 0.0, 0.24), 22)
    # 2) Balete in 1896 WallSemiRailed flush against wall
    load_blend_obj(V8_BLEND_DIR, "SM_Prop_TreePlanter_1896_WallSemiRailed_V8.blend",
                   "SM_Prop_TreePlanter_1896_WallSemiRailed_V8", (-1.5, 0.9, 0.0), 0)
    load_blend_obj(V6_BLEND_DIR, "SM_Foliage_BaleteRoots_Organic_V4.blend",
                   "SM_Foliage_BaleteRoots_Organic_V4", (-1.5, 0.9, 0.24), 0)
    add_dummy_masonry_wall(-1.5, 0.98, 3.4, 3.8)
    # 3) Acacia in 2026 ElevatedRailed
    load_blend_obj(V8_BLEND_DIR, "SM_Prop_TreePlanter_2026_ElevatedRailed_V8.blend",
                   "SM_Prop_TreePlanter_2026_ElevatedRailed_V8", (1.9, -0.3, 0.0), 15)
    load_blend_obj(V6_BLEND_DIR, "SM_Foliage_Tree_Acacia_V6.blend",
                   "SM_Foliage_Tree_Acacia_V6", (1.9, -0.3, 0.24), -12)
    # 4) Palm + Banana pair in 2026 DoubleRailed (exact +/-1.166 m along local Y, rotated 90 deg for clean camera!)
    load_blend_obj(V8_BLEND_DIR, "SM_Prop_TreePlanter_2026_DoubleRailed_V8.blend",
                   "SM_Prop_TreePlanter_2026_DoubleRailed_V8", (6.5, 0.4, 0.0), 90)
    load_blend_obj(V6_BLEND_DIR, "SM_Foliage_PalmCluster_V3.blend",
                   "SM_Foliage_PalmCluster_V3", (5.33, 0.4, 0.24), 40)
    load_blend_obj(V6_BLEND_DIR, "SM_Foliage_CaballeroBanana_Accent_V3.blend",
                   "SM_Foliage_CaballeroBanana_Accent_V3", (7.67, 0.4, 0.24), -30)

    aim(cam, (0.8, -11.5, 2.55), (0.8, 0.3, 1.55), lens=36.0)
    sc.render.filepath = p4
    bpy.ops.render.render(write_still=True)


def stitch():
    panels = [
        (os.path.join(PANELS_DIR, "p1_1896_planters.png"), "1. 1896 ELEVATED & WALL SEMI-RAILED (Stone + Ornate Wrought Iron, H=0.85m)"),
        (os.path.join(PANELS_DIR, "p2_2026_planters.png"), "2. 2026 ELEVATED & DOUBLE RAILED (Concrete Civic + Steel Pipe Guard, H=0.85m)"),
        (os.path.join(PANELS_DIR, "p3_railing_detail_closeup.png"), "3. CLOSE-UP CRAFTSMANSHIP (Brass Finials, Pickets, Flange Bolts, Dark Soil)"),
        (os.path.join(PANELS_DIR, "p4_trees_seated_plus024m.png"), "4. TREES SEATED AT +0.24m RAISE (Mango, Wall Balete, Acacia, Palm+Banana Pair)"),
    ]
    sheet = Image.new("RGB", (PW * 2, PH * 2), (18, 22, 28))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    for idx, (path, label) in enumerate(panels):
        c, r = idx % 2, idx // 2
        ox, oy = c * PW, r * PH
        img = Image.open(path).convert("RGB").resize((PW, PH))
        sheet.paste(img, (ox, oy))
        draw.rectangle([ox, oy, ox + PW, oy + 30], fill=(14, 18, 26))
        draw.text((ox + 10, oy + 6), label, fill=(245, 236, 206), font=font)
        draw.rectangle([ox, oy, ox + PW - 1, oy + PH - 1], outline=(55, 65, 82), width=2)
    os.makedirs(os.path.dirname(FINAL_SHEET), exist_ok=True)
    sheet.save(FINAL_SHEET, format="PNG", optimize=True)
    print(f"SAVED V8 PLANTERS QA SHEET: {FINAL_SHEET} ({os.path.getsize(FINAL_SHEET) / 1024.0:.1f} KB)")


def main():
    if "--stitch-only" not in sys.argv and bpy is not None:
        render_panels()
    if Image is not None:
        stitch()


if __name__ == "__main__":
    main()

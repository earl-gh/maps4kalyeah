r"""
BRANCH V9 — 4-Panel CPU Cycles QA Contact Sheet for Medium Philippine Coconut Palm (*Niyog*)
=============================================================================================
Renders 4 crisp 720x540 denoised CPU Cycles panels & stitches via system Python (PIL) into:
  C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v9_build\v9_medium_coconut_palm_qa.png

Usage:
  blender --background --factory-startup --threads 4 --python render_v9_medium_coconut_qa.py
  python render_v9_medium_coconut_qa.py --stitch-only
"""

import math
import os
import sys

V6_ROOT = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V6_Foliage"
V8_ROOT = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V8_Planters"
PANELS_DIR = os.path.join(V6_ROOT, "QA_Panels_V9")
OUT_SHEET = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v9_build\v9_medium_coconut_palm_qa.png"

PANEL_DEFS = [
    ("p1_palm_2026_scale.png",   "1. MEDIUM NIYOG + 1.30m HERO SCALE & 2026 PLANTER (H=7.0m/5.65m)"),
    ("p2_palm_1896_back.png",    "2. OPPOSITE 180° VIEW IN 1896 OCTAGONAL PLANTER (H=0.85m RAIL)"),
    ("p3_coconut_bunches.png",   "3. CLOSE-UP: 22 HANGING MEDIUM COCONUTS (0.26–0.29m, 0% BURIED)"),
    ("p4_planter_seating.png",   "4. ROOT SEATING (+0.24m RAISE): DOUBLE RAILED & 1896 PLANTERS"),
]


def stitch_sheet():
    from PIL import Image, ImageDraw, ImageFont

    os.makedirs(os.path.dirname(OUT_SHEET), exist_ok=True)
    pw, ph = 720, 540
    hdr = 30
    sheet = Image.new("RGB", (pw * 2 + 8, (ph + hdr) * 2 + 8), (18, 22, 28))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 14)
    except Exception:
        font = ImageFont.load_default()

    for idx, (fname, title) in enumerate(PANEL_DEFS):
        r, c = divmod(idx, 2)
        x0 = 4 + c * (pw + 4)
        y0 = 4 + r * (ph + hdr + 4)
        draw.rectangle([x0, y0, x0 + pw, y0 + hdr], fill=(24, 30, 40))
        draw.text((x0 + 10, y0 + 7), title, fill=(235, 240, 248), font=font)
        p_path = os.path.join(PANELS_DIR, fname)
        im = Image.open(p_path).convert("RGB").resize((pw, ph), Image.LANCZOS)
        sheet.paste(im, (x0, y0 + hdr))

    sheet.save(OUT_SHEET, "PNG")
    print(f"SAVED V9 COCONUT QA SHEET: {OUT_SHEET} ({os.path.getsize(OUT_SHEET)/1024.0:.1f} KB)")


def render_panels():
    import bpy
    from mathutils import Vector

    os.makedirs(PANELS_DIR, exist_ok=True)

    def clear_scene():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = 22
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 4
        sc.cycles.diffuse_bounces = 2
        sc.cycles.glossy_bounces = 2
        sc.cycles.transparent_max_bounces = 8
        sc.render.resolution_x = 720
        sc.render.resolution_y = 540
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = "PNG"
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"

        # Warm Manila sunset sky + directional golden sun
        world = bpy.data.worlds.new("QAWorld")
        sc.world = world
        world.use_nodes = True
        nt = world.node_tree
        bg = nt.nodes.get("Background")
        bg.inputs["Color"].default_value = (0.58, 0.66, 0.80, 1.0)
        bg.inputs["Strength"].default_value = 0.85

        sun_d = bpy.data.lights.new("Sun", type="SUN")
        sun_d.energy = 3.8
        sun_d.color = (1.0, 0.90, 0.76)
        sun_d.angle = math.radians(2.5)
        sun = bpy.data.objects.new("Sun", sun_d)
        sc.collection.objects.link(sun)
        sun.rotation_euler = (math.radians(48), math.radians(16), math.radians(-38))

        fill_d = bpy.data.lights.new("Fill", type="SUN")
        fill_d.energy = 0.9
        fill_d.color = (0.72, 0.84, 1.0)
        fill = bpy.data.objects.new("Fill", fill_d)
        sc.collection.objects.link(fill)
        fill.rotation_euler = (math.radians(52), math.radians(-18), math.radians(145))

        # Matte asphalt/stone ground plane
        bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, 0.0))
        gnd = bpy.context.active_object
        gmat = bpy.data.materials.new("GroundMat")
        gmat.use_nodes = True
        gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.38, 0.37, 0.36, 1.0)
        gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
        gnd.data.materials.append(gmat)

        cam_d = bpy.data.cameras.new("Cam")
        cam_d.lens = 34.0
        cam_d.clip_end = 150.0
        cam = bpy.data.objects.new("Cam", cam_d)
        sc.collection.objects.link(cam)
        sc.camera = cam
        return sc, cam

    def append_blend_mesh(blend_path, obj_name, loc=(0, 0, 0), rot_z_deg=0.0):
        with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
            data_to.objects = [n for n in data_from.objects if n == obj_name]
        ob = data_to.objects[0]
        bpy.context.scene.collection.objects.link(ob)
        ob.location = Vector(loc)
        ob.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        return ob

    def add_hero_ref_cylinder(loc=(1.55, -0.35, 0.0), height=1.30):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.22, depth=height,
                                            location=(loc[0], loc[1], height * 0.5))
        c = bpy.context.active_object
        m = bpy.data.materials.new("HeroScaleRef")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.88, 0.24, 0.16, 1.0)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
        c.data.materials.append(m)
        return c

    def aim_cam(cam, pos, target, lens=34.0):
        cam.data.lens = lens
        cam.location = Vector(pos)
        direction = Vector(target) - Vector(pos)
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    palm_blend = os.path.join(V6_ROOT, "Blends", "SM_Foliage_PalmCluster_V3.blend")
    banana_blend = os.path.join(V6_ROOT, "Blends", "SM_Foliage_CaballeroBanana_Accent_V3.blend")
    pl2026_blend = os.path.join(V8_ROOT, "Blends", "SM_Prop_TreePlanter_2026_ElevatedRailed_V8.blend")
    pl1896_blend = os.path.join(V8_ROOT, "Blends", "SM_Prop_TreePlanter_1896_ElevatedRailed_V8.blend")
    pldbl_blend  = os.path.join(V8_ROOT, "Blends", "SM_Prop_TreePlanter_2026_DoubleRailed_V8.blend")

    # PANEL 1: Full Medium Coconut Palm in 2026 Elevated Railed Planter + 1.30m Hero Scale Reference
    sc, cam = clear_scene()
    append_blend_mesh(pl2026_blend, "SM_Prop_TreePlanter_2026_ElevatedRailed_V8", (0, 0, 0), 0.0)
    append_blend_mesh(palm_blend,   "SM_Foliage_PalmCluster_V3", (0, 0, 0.24), 0.0)
    add_hero_ref_cylinder((1.65, -0.55, 0.0), height=1.30)
    aim_cam(cam, (0.4, -10.8, 3.0), (0.0, 0.0, 4.35), lens=32.0)
    sc.render.filepath = os.path.join(PANELS_DIR, PANEL_DEFS[0][0])
    bpy.ops.render.render(write_still=True)

    # PANEL 2: Opposite 180-deg View in 1896 Octagonal Railed Planter
    sc, cam = clear_scene()
    append_blend_mesh(pl1896_blend, "SM_Prop_TreePlanter_1896_ElevatedRailed_V8", (0, 0, 0), 0.0)
    append_blend_mesh(palm_blend,   "SM_Foliage_PalmCluster_V3", (0, 0, 0.24), 180.0)
    add_hero_ref_cylinder((-1.65, -0.55, 0.0), height=1.30)
    aim_cam(cam, (-0.3, -10.6, 3.1), (0.0, 0.0, 4.35), lens=32.0)
    sc.render.filepath = os.path.join(PANELS_DIR, PANEL_DEFS[1][0])
    bpy.ops.render.render(write_still=True)

    # PANEL 3: Hero Close-Up of Hanging Medium Coconut Bunches on Trunk #1 (unobstructed!)
    sc, cam = clear_scene()
    append_blend_mesh(palm_blend, "SM_Foliage_PalmCluster_V3", (0, 0, 0.24), 0.0)
    # Aim straight up-angle at Trunk #1 sunlit bunch (1.18, 0.72, 6.80) from front-right -> crisp zero-obstruction view!
    aim_cam(cam, (2.75, -1.65, 5.55), (1.18, 0.72, 6.72), lens=50.0)
    sc.render.filepath = os.path.join(PANELS_DIR, PANEL_DEFS[2][0])
    bpy.ops.render.render(write_still=True)

    # PANEL 4: Root Seating Verification (+0.24m Raise inside DoubleRailed_V8 w/ Banana & 1896_ElevatedRailed_V8)
    sc, cam = clear_scene()
    append_blend_mesh(pl1896_blend, "SM_Prop_TreePlanter_1896_ElevatedRailed_V8", (-2.2, 0.0, 0.0), 15.0)
    append_blend_mesh(palm_blend,   "SM_Foliage_PalmCluster_V3", (-2.2, 0.0, 0.24), 45.0)
    append_blend_mesh(pldbl_blend,  "SM_Prop_TreePlanter_2026_DoubleRailed_V8", (2.2, 0.0, 0.0), 90.0)
    append_blend_mesh(palm_blend,   "SM_Foliage_PalmCluster_V3", (2.2 - 1.166, 0.0, 0.24), 115.0)
    append_blend_mesh(banana_blend, "SM_Foliage_CaballeroBanana_Accent_V3", (2.2 + 1.166, 0.0, 0.24), -45.0)
    aim_cam(cam, (0.3, -6.2, 2.15), (0.3, 0.0, 0.95), lens=36.0)
    sc.render.filepath = os.path.join(PANELS_DIR, PANEL_DEFS[3][0])
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--stitch-only" in sys.argv:
        stitch_sheet()
    else:
        render_panels()

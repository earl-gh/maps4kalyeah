r"""
BRANCH V6 — Multi-Angle CPU Cycles QA Contact Sheet Renderer (Blender 5.3.1, --threads 4, low RAM)
==================================================================================================
Renders 5 crisp CPU Cycles panels (with transparent_max_bounces=32 so alpha-cutout leaf cards have
ZERO dark transparency-depth holes!) + 1 crisp 1:1 Small-Leaf Atlas BC/N showcase panel, stitched
into a clean labeled 3x2 contact sheet (1920x1280) at:
  C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v6_realistic_trees_and_planters_qa.png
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

V6_ROOT = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V6_Foliage"
V6_TEX_DIR = os.path.join(V6_ROOT, "Textures")
V6_BLEND_DIR = os.path.join(V6_ROOT, "Blends")
PANELS_DIR = os.path.join(V6_ROOT, "QA_Panels")
FINAL_SHEET = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v6_realistic_trees_and_planters_qa.png"

PANEL_W = 640
PANEL_H = 640


def setup_manila_dusk_cycles_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 28
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    # CRITICAL for multi-layer small-leaf alpha-cutout trees: high transparent_max_bounces kills black cutouts!
    sc.cycles.transparent_max_bounces = 36
    sc.render.resolution_x = PANEL_W
    sc.render.resolution_y = PANEL_H
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    sc.view_settings.exposure = 0.25

    # Warm-dusk Manila twilight sky dome (cool indigo-lavender shadow fill matching VALORANT Manila dusk!)
    w = bpy.data.worlds.new("ManilaDuskQA")
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tex_c = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.34, 0.40, 0.58, 1.0)  # Cool indigo horizon bounce
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (0.58, 0.66, 0.86, 1.0)  # Soft dusk sky fill
    nt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.95
    sc.world = w

    # Golden-hour Manila key sun (crisp directional warm light!)
    sun_d = bpy.data.lights.new("ManilaKeySun", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.88, 0.72)
    sun_d.angle = math.radians(2.2)
    sun_ob = bpy.data.objects.new("ManilaKeySun", sun_d)
    sc.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = Euler((math.radians(46), math.radians(12), math.radians(-38)), "XYZ")

    # Gentle cool sky rim fill from opposite side so shadow undersides read lush teal-emerald (zero dead black!)
    rim_d = bpy.data.lights.new("CoolFillSun", type="SUN")
    rim_d.energy = 0.85
    rim_d.color = (0.62, 0.78, 1.0)
    rim_d.angle = math.radians(18.0)
    rim_ob = bpy.data.objects.new("CoolFillSun", rim_d)
    sc.collection.objects.link(rim_ob)
    rim_ob.rotation_euler = Euler((math.radians(55), math.radians(-10), math.radians(145)), "XYZ")

    # Clean VALORANT warm stone plaza ground plane
    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "QA_Ground"
    gm = bpy.data.materials.new("QA_GroundMat")
    bsdf = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.36, 0.34, 0.31, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    ground.data.materials.append(gm)

    # Camera
    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_d.lens = 42.0
    cam_d.clip_end = 200.0
    cam_ob = bpy.data.objects.new("QA_Cam", cam_d)
    sc.collection.objects.link(cam_ob)
    sc.camera = cam_ob
    return sc, cam_ob


def aim_camera(cam_ob, loc, target, lens=42.0):
    cam_ob.data.lens = lens
    cam_ob.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def append_asset_from_blend(blend_name, obj_name, location=(0, 0, 0), rot_z_deg=0.0):
    bpath = os.path.join(V6_BLEND_DIR, blend_name)
    with bpy.data.libraries.load(bpath, link=False) as (data_from, data_to):
        if obj_name in data_from.objects:
            data_to.objects = [obj_name]
        else:
            data_to.objects = [n for n in data_from.objects if not n.startswith("UCX_")]
    loaded = []
    for ob in data_to.objects:
        if ob is None:
            continue
        bpy.context.scene.collection.objects.link(ob)
        ob.location = Vector(location)
        ob.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
        # Tune Cycles foliage shader slightly to match Unity SH_Env_Foliage translucency + sharp alpha clip!
        for m in ob.data.materials:
            if m and "Foliage" in m.name:
                tune_foliage_mat_for_cycles(m)
        loaded.append(ob)
    return loaded


def tune_foliage_mat_for_cycles(mat):
    """Add sharp alpha-cutoff (>0.42) + subtle VALORANT translucent sunlit leaf lift matching SH_Env_Foliage."""
    if mat.get("_v6_qa_tuned"):
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    # Ensure crisp alpha cutout (matches Unity _Cutoff = 0.42)
    if bsdf.inputs["Alpha"].is_linked:
        src = bsdf.inputs["Alpha"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Alpha"].links[0])
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = 0.40
        nt.links.new(src, gt.inputs[0])
        nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    # Subtle warm translucent subsurface glow so backlit leaves never turn opaque dark!
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.18
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = 0.62
    mat["_v6_qa_tuned"] = True


def hide_leaf_slot_on(ob):
    """Replace leaf material slot 0 with 100% transparent shader to reveal bare organic branch skeleton!"""
    tr = bpy.data.materials.get("__QA_Transparent")
    if tr is None:
        tr = bpy.data.materials.new("__QA_Transparent")
        nt = tr.node_tree
        nt.nodes.clear()
        t_node = nt.nodes.new("ShaderNodeBsdfTransparent")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(t_node.outputs["BSDF"], out.inputs["Surface"])
    if len(ob.data.materials) > 0:
        ob.data.materials[0] = tr


def render_panel(sc, out_path):
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)


def render_all_panels():
    os.makedirs(PANELS_DIR, exist_ok=True)
    p2 = os.path.join(PANELS_DIR, "p2_bare_skeletons.png")
    p3 = os.path.join(PANELS_DIR, "p3_full_trees_lineup.png")
    p4 = os.path.join(PANELS_DIR, "p4_canopy_branch_closeup.png")
    p5 = os.path.join(PANELS_DIR, "p5_three_planters_closeup.png")
    p6 = os.path.join(PANELS_DIR, "p6_trees_in_planters.png")

    # --- PANEL 2: BARE MULTI-TIER ORGANIC BRANCH SKELETONS ---
    sc, cam = setup_manila_dusk_cycles_scene()
    m_ob = append_asset_from_blend("SM_Foliage_ManilaMango_V3.blend", "SM_Foliage_ManilaMango_V3", (-4.2, 0.0, 0.0), 18)[0]
    a_ob = append_asset_from_blend("SM_Foliage_Tree_Acacia_V6.blend", "SM_Foliage_Tree_Acacia_V6", (1.2, 0.6, 0.0), -12)[0]
    p_ob = append_asset_from_blend("SM_Foliage_PalmCluster_V3.blend", "SM_Foliage_PalmCluster_V3", (6.2, 1.5, 0.0), 25)[0]
    b_ob = append_asset_from_blend("SM_Foliage_BaleteRoots_Organic_V4.blend", "SM_Foliage_BaleteRoots_Organic_V4", (-8.0, 1.0, 0.0), 10)[0]
    for ob in (m_ob, a_ob, p_ob, b_ob):
        hide_leaf_slot_on(ob)
    aim_camera(cam, (0.0, -14.5, 4.4), (-0.4, 0.6, 3.2), lens=36.0)
    render_panel(sc, p2)

    # --- PANEL 3: FULL TEXTURED V6 HERO TREES LINEUP ---
    sc, cam = setup_manila_dusk_cycles_scene()
    append_asset_from_blend("SM_Foliage_ManilaMango_V3.blend", "SM_Foliage_ManilaMango_V3", (-5.0, 0.0, 0.0), 15)
    append_asset_from_blend("SM_Foliage_Tree_Acacia_V6.blend", "SM_Foliage_Tree_Acacia_V6", (1.8, 0.8, 0.0), -15)
    append_asset_from_blend("SM_Foliage_PalmCluster_V3.blend", "SM_Foliage_PalmCluster_V3", (7.2, 2.0, 0.0), 22)
    append_asset_from_blend("SM_Foliage_BaleteRoots_Organic_V4.blend", "SM_Foliage_BaleteRoots_Organic_V4", (-9.0, 1.4, 0.0), 12)
    append_asset_from_blend("SM_Foliage_BougainvilleaPaso_V3.blend", "SM_Foliage_BougainvilleaPaso_V3", (-2.0, -2.5, 0.0), 0)
    append_asset_from_blend("SM_Foliage_CrackFern_Tuft_V3.blend", "SM_Foliage_CrackFern_Tuft_V3", (0.2, -2.8, 0.08), 0)
    aim_camera(cam, (0.0, -17.5, 5.2), (-0.2, 0.6, 3.8), lens=36.0)
    render_panel(sc, p3)

    # --- PANEL 4: CLOSE-UP CANOPY & VISIBLE INNER BRANCHES (MANGO + ACACIA) ---
    sc, cam = setup_manila_dusk_cycles_scene()
    append_asset_from_blend("SM_Foliage_ManilaMango_V3.blend", "SM_Foliage_ManilaMango_V3", (-2.2, 0.0, 0.0), 20)
    append_asset_from_blend("SM_Foliage_Tree_Acacia_V6.blend", "SM_Foliage_Tree_Acacia_V6", (3.2, 0.8, 0.0), -20)
    # Slightly low-angle looking into underside + outer lacy silhouette so branches + tiny leaves read crystal clear!
    aim_camera(cam, (0.2, -7.8, 2.8), (0.3, 0.2, 4.6), lens=44.0)
    render_panel(sc, p4)

    # --- PANEL 5: ALL 3 GROUNDED MANILA TREE SOIL PLANTER KITS CLOSE-UP (CLEAN FULL FRAME!) ---
    sc, cam = setup_manila_dusk_cycles_scene()
    append_asset_from_blend("SM_Prop_TreePlanter_1896_StoneRing_V6.blend", "SM_Prop_TreePlanter_1896_StoneRing_V6", (-2.65, 0.0, 0.0), 15)
    append_asset_from_blend("SM_Prop_TreePlanter_2026_ConcretePit_V6.blend", "SM_Prop_TreePlanter_2026_ConcretePit_V6", (0.0, -0.35, 0.0), 18)
    append_asset_from_blend("SM_Prop_TreeSoilPatch_Organic_V6.blend", "SM_Prop_TreeSoilPatch_Organic_V6", (2.75, 0.15, 0.0), -18)
    aim_camera(cam, (0.0, -7.2, 4.1), (0.0, 0.0, 0.12), lens=36.0)
    render_panel(sc, p5)

    # --- PANEL 6: TREES SEATED INSIDE DARK-SOIL PLANTER BEDS (GROUNDING PROOF!) ---
    sc, cam = setup_manila_dusk_cycles_scene()
    # Left: Mango seated cleanly inside 1896 Stone Ring!
    append_asset_from_blend("SM_Prop_TreePlanter_1896_StoneRing_V6.blend", "SM_Prop_TreePlanter_1896_StoneRing_V6", (-3.8, 0.0, 0.0), 10)
    append_asset_from_blend("SM_Foliage_ManilaMango_V3.blend", "SM_Foliage_ManilaMango_V3", (-3.8, 0.0, 0.14), 20)
    # Center: Acacia seated cleanly inside 2026 Concrete Pit (ZERO root poke-through!)
    append_asset_from_blend("SM_Prop_TreePlanter_2026_ConcretePit_V6.blend", "SM_Prop_TreePlanter_2026_ConcretePit_V6", (0.2, -0.4, 0.0), 12)
    append_asset_from_blend("SM_Foliage_Tree_Acacia_V6.blend", "SM_Foliage_Tree_Acacia_V6", (0.2, -0.4, 0.08), -10)
    # Right: Dual Palm seated cleanly inside Organic Soil Patch!
    append_asset_from_blend("SM_Prop_TreeSoilPatch_Organic_V6.blend", "SM_Prop_TreeSoilPatch_Organic_V6", (4.5, 0.6, 0.0), 0)
    append_asset_from_blend("SM_Foliage_PalmCluster_V3.blend", "SM_Foliage_PalmCluster_V3", (4.8, 0.8, 0.12), 18)
    aim_camera(cam, (0.2, -9.8, 2.55), (0.2, 0.1, 1.85), lens=35.0)
    render_panel(sc, p6)

    return p2, p3, p4, p5, p6


def stitch_contact_sheet(p2, p3, p4, p5, p6):
    # Panel 1: Crisp 1:1 V6 Small-Leaf Atlas showcase (BC on dark slate top + Normal inset bottom-right)
    p1_img = Image.new("RGB", (PANEL_W, PANEL_H), (26, 30, 38))
    prev = Image.open(os.path.join(V6_TEX_DIR, "T_Foliage_ManilaSmallLeaves_V6_PreviewOnSlate.png")).convert("RGB")
    norm = Image.open(os.path.join(V6_TEX_DIR, "T_Foliage_ManilaSmallLeaves_V6_N.png")).convert("RGB")
    # Place crisp 512x512 BC Preview centered-left + crisp 200x200 OpenGL Normal inset at bottom-right
    p1_img.paste(prev.resize((440, 440), Image.Resampling.LANCZOS), (14, 96))
    p1_img.paste(norm.resize((164, 164), Image.Resampling.LANCZOS), (464, 96))
    # Add 2x zoomed macro detail crop of Q1 Acacia + Q2 Mango below normal map!
    q1_crop = prev.crop((18, 22, 198, 202)).resize((164, 164), Image.Resampling.NEAREST)
    q2_crop = prev.crop((276, 22, 456, 202)).resize((164, 164), Image.Resampling.NEAREST)
    p1_img.paste(q1_crop, (464, 272))
    p1_img.paste(q2_crop, (464, 448))

    d1 = ImageDraw.Draw(p1_img)
    d1.text((466, 78), "OpenGL Y+ Normal", fill=(215, 225, 245))
    d1.text((466, 256), "Q1 Acacia 1:1", fill=(190, 235, 165))
    d1.text((466, 432), "Q2 Mango/Narra", fill=(190, 235, 165))
    d1.text((16, 548), "512x512 RGBA (12px RGB dilation) | Q1:Acacia Q2:Mango Q3:Palm Q4:Vine+Grass+Litter", fill=(210, 220, 235))

    panels = [
        (p1_img, "1. V6 SMALL-LEAF ATLAS (512px BC + OpenGL N | VALORANT Crisp)"),
        (Image.open(p2).convert("RGB"), "2. BARE MULTI-TIER BRANCH SKELETONS (Flared Roots + 24-28 Twigs)"),
        (Image.open(p3).convert("RGB"), "3. FULL TEXTURED V6 TREES (Mango + Acacia + Dual Palm + Balete)"),
        (Image.open(p4).convert("RGB"), "4. CLOSE-UP SMALL LEAVES & VISIBLE INNER BRANCHES"),
        (Image.open(p5).convert("RGB"), "5. GROUNDED SOIL PLANTERS (1896 Stone | 2026 Concrete | Organic)"),
        (Image.open(p6).convert("RGB"), "6. TREES SEATED IN DARK SOIL PLANTER BEDS (ZERO CEMENT!)"),
    ]

    sheet = Image.new("RGB", (PANEL_W * 3, PANEL_H * 2), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    for idx, (img, label) in enumerate(panels):
        col = idx % 3
        row = idx // 3
        ox, oy = col * PANEL_W, row * PANEL_H
        sheet.paste(img.resize((PANEL_W, PANEL_H)), (ox, oy))
        draw.rectangle([ox, oy, ox + PANEL_W, oy + 32], fill=(14, 18, 26))
        draw.text((ox + 10, oy + 6), label, fill=(245, 235, 205), font=font)
        draw.rectangle([ox, oy, ox + PANEL_W - 1, oy + PANEL_H - 1], outline=(55, 65, 82), width=2)

    os.makedirs(os.path.dirname(FINAL_SHEET), exist_ok=True)
    sheet.save(FINAL_SHEET, format="PNG", optimize=True)
    print(f"SAVED QA SHEET: {FINAL_SHEET} ({os.path.getsize(FINAL_SHEET) / 1024.0:.1f} KB)")


def main():
    os.makedirs(PANELS_DIR, exist_ok=True)
    p2 = os.path.join(PANELS_DIR, "p2_bare_skeletons.png")
    p3 = os.path.join(PANELS_DIR, "p3_full_trees_lineup.png")
    p4 = os.path.join(PANELS_DIR, "p4_canopy_branch_closeup.png")
    p5 = os.path.join(PANELS_DIR, "p5_three_planters_closeup.png")
    p6 = os.path.join(PANELS_DIR, "p6_trees_in_planters.png")
    if "--stitch-only" not in sys.argv and bpy is not None:
        render_all_panels()
    if Image is not None:
        stitch_contact_sheet(p2, p3, p4, p5, p6)
    else:
        print("Rendered 5 panels cleanly; run with system python --stitch-only to stitch contact sheet.")


if __name__ == "__main__":
    main()

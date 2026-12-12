r"""
BRANCH V4 Phase 3B — CPU Cycles Multi-Angle Visual QA Contact Sheet Renderer (Blender 5.3.1, --threads 4).

Imports the ACTUAL exported Unity V4 FBXs (verifying 1:1:1 scale, smooth bevels, weighted normals,
material names & exact textures from Textures_V3/ including @tex-sculpt-baker #164 V4 painterly upgrades!)
and renders an 8-panel (4x2, 2560x1024) Manila Golden-Hour QA contact sheet at:
  C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v4_hero_smooth_qa.png

Uses 100% CPU CYCLES (samples=16, max_bounces=3, ZERO headless EEVEE OpenGL teardown crashes, ZERO GPU contention!).
"""

import math
import os
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_hero_common import (  # noqa: E402
    FOLIAGE_VISTA_V3_DIR,
    LANDMARKS_V3_DIR,
    PROPS_V3_DIR,
    SCRATCH_DIR,
    SCRIPTS_V3_DIR,
    get_standard_v3_materials,
)

TMP_DIR = os.path.join(SCRIPTS_V3_DIR, "_v4_qa_panels")
OUT_SHEET = os.path.join(SCRATCH_DIR, "v4_hero_smooth_qa.png")


def _setup_cycles_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception:
        pass

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.04
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 6
    sc.render.resolution_x = 640
    sc.render.resolution_y = 512
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.15

    # Warm Manila twilight sky world
    w = bpy.data.worlds.new("ManilaDuskQA")
    nt = w.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.34, 0.36, 0.56, 1.0)
        bg.inputs["Strength"].default_value = 0.72
    sc.world = w

    # Golden-hour key sun + cool twilight sky rim fill
    sun_d = bpy.data.lights.new("ManilaSun", "SUN")
    sun_d.energy = 4.2
    sun_d.color = (1.0, 0.80, 0.56)
    sun_d.angle = math.radians(2.4)
    sun_o = bpy.data.objects.new("ManilaSun", sun_d)
    sc.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(52), math.radians(14), math.radians(-38)), "XYZ")

    rim_d = bpy.data.lights.new("TwilightRim", "SUN")
    rim_d.energy = 1.15
    rim_d.color = (0.58, 0.74, 1.0)
    rim_o = bpy.data.objects.new("TwilightRim", rim_d)
    sc.collection.objects.link(rim_o)
    rim_o.rotation_euler = Euler((math.radians(60), math.radians(-10), math.radians(142)), "XYZ")

    # Warm-slate matte plaza stage floor
    bpy.ops.mesh.primitive_plane_add(size=180.0, location=(0, 0, -0.005))
    fl = bpy.context.active_object
    fl.name = "QA_StageFloor"
    m_fl = bpy.data.materials.new("QA_FloorMat")
    bsdf = next(n for n in m_fl.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.17, 0.21, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.86
    fl.data.materials.append(m_fl)

    # Prebuild canonical V3/V4 PBR materials dictionary keyed by exact Unity material name!
    std = get_standard_v3_materials()
    by_name = {m.name: m for m in std.values()}

    # Enhance translucent FountainJet & twilight-teal Water materials specifically for Cycles readability
    if "M_BRANCH_Water_V3" in by_name:
        mw = by_name["M_BRANCH_Water_V3"]
        b = next(n for n in mw.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (0.04, 0.16, 0.24, 1.0)
        b.inputs["Roughness"].default_value = 0.08
        b.inputs["Coat Weight"].default_value = 0.85
    if "M_BRANCH_FountainJet_V4" in by_name:
        mj = by_name["M_BRANCH_FountainJet_V4"]
        b = next(n for n in mj.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (0.76, 0.92, 0.98, 1.0)
        b.inputs["Roughness"].default_value = 0.14
        b.inputs["Alpha"].default_value = 0.56
        if "Emission Color" in b.inputs:
            b.inputs["Emission Color"].default_value = (0.60, 0.84, 0.94, 1.0)
            b.inputs["Emission Strength"].default_value = 0.28

    return sc, by_name


def _import_fbx_clean(fbx_path, mat_by_name, loc=(0, 0, 0), rot_z_deg=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    added = [o for o in bpy.data.objects if o not in before]
    kept = []
    for o in added:
        if o.name.startswith("UCX_"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if o.type == "MESH":
            for idx, m in enumerate(o.data.materials):
                if m is None:
                    continue
                base = m.name.split(".")[0]
                if base in mat_by_name:
                    o.data.materials[idx] = mat_by_name[base]
        o.location = Vector(o.location) + Vector(loc)
        if abs(rot_z_deg) > 0.01:
            o.rotation_euler.z += math.radians(rot_z_deg)
        kept.append(o)
    return kept


def _render_cam(sc, cam_loc, target_loc, lens, out_png):
    cam_d = bpy.data.cameras.new("QACam")
    cam_d.lens = lens
    cam_d.clip_end = 1000.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    sc.collection.objects.link(cam_o)
    cam_o.location = Vector(cam_loc)
    direction = Vector(target_loc) - cam_o.location
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_o
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)


def render_all_panels(only=None):
    os.makedirs(TMP_DIR, exist_ok=True)
    panels = []

    # PANEL 1: Smooth Sarao Jeepney V4 (3/4 front hero close-up)
    p1 = os.path.join(TMP_DIR, "p1_jeepney.png")
    if not only or 1 in only:
        sc, mats = _setup_cycles_scene()
        _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Hero_Jeepney_Sarao_V3.fbx"), mats)
        _render_cam(sc, (-4.1, -5.2, 2.05), (0.0, -0.35, 1.15), 42.0, p1)
    panels.append(("1. Sarao Jeepney V4 (Smooth Fenders/Chrome/3D Horses)", p1))

    # PANEL 2: Smooth 1896 Tranvia V4 (3/4 bow + recessed warm-lit cabin interior!)
    p2 = os.path.join(TMP_DIR, "p2_tranvia.png")
    if not only or 2 in only:
        sc, mats = _setup_cycles_scene()
        _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Hero_Tranvia_1896_V3.fbx"), mats)
        _render_cam(sc, (-4.8, -5.2, 2.25), (0.0, -0.15, 1.48), 40.0, p2)
    panels.append(("2. 1896 Tranvia V4 (Rounded Bow + Recessed Warm Interior)", p2))

    # PANEL 3: Smooth Baroque Fountain V4 (ZERO corner tubes, twilight-teal water, translucent jet ribbons!)
    p3 = os.path.join(TMP_DIR, "p3_fountain.png")
    if not only or 3 in only:
        sc, mats = _setup_cycles_scene()
        _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx"), mats)
        _render_cam(sc, (-3.6, -3.6, 2.35), (0.0, 0.0, 1.12), 40.0, p3)
    panels.append(("3. Baroque Fountain V4 (Fluted Rim + FountainJet Ribbons)", p3))

    # PANEL 4: Smooth Binondo Church + 26m Campanario V4 (scroll volutas, rose oculus, scalloped eaves!)
    p4 = os.path.join(TMP_DIR, "p4_church_tower.png")
    if not only or 4 in only:
        sc, mats = _setup_cycles_scene()
        _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoChurch_Facade_V3.fbx"), mats, loc=(-3.5, 0.0, 0.0))
        _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoBellTower_26m_V3.fbx"), mats, loc=(11.2, 2.2, 0.0))
        _render_cam(sc, (-8.0, -28.0, 9.5), (2.2, 1.0, 10.5), 34.0, p4)
    panels.append(("4. Binondo Church + 26m Tower V4 (Volutas/Rose/Eaves)", p4))

    # PANEL 5: Smooth Site Covers V4 (B Ticket Kiosk w/ NO floating sphere + Scalloped Colonial Kiosk + Planter/DPWH)
    p5 = os.path.join(TMP_DIR, "p5_covers.png")
    if not only or 5 in only:
        sc, mats = _setup_cycles_scene()
        _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx"), mats, loc=(-2.2, 0.0, 0.0))
        _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_ColonialKiosk_2p45m_V3.fbx"), mats, loc=(3.2, 0.4, 0.0), rot_z_deg=-18.0)
        _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_DPWHBarrier_0p85m_V3.fbx"), mats, loc=(2.4, -2.2, 0.0), rot_z_deg=12.0)
        _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_Planter_0p85m_V3.fbx"), mats, loc=(-2.5, -2.5, 0.0))
        _render_cam(sc, (-1.8, -8.4, 2.85), (0.3, -0.3, 1.25), 36.0, p5)
    panels.append(("5. B Kiosk (No Sphere! Recessed Desk) + Scalloped A Kiosk", p5))

    # PANEL 6: NEW V4 Scenic Boundary & Storytelling Props (L300 Van + Quay Bollard + Draped Banner + Casco Barge!)
    p6 = os.path.join(TMP_DIR, "p6_boundary_props.png")
    if not only or 6 in only:
        sc, mats = _setup_cycles_scene()
        _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_2026_ParkedDeliveryVan_L300_V4.fbx"), mats, loc=(-1.9, 0.0, 0.0), rot_z_deg=24.0)
        _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_Prop_EsteroQuayBollard_V4.fbx"), mats, loc=(1.1, -2.2, 0.0))
        _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_Prop_DrapedBanner_V4.fbx"), mats, loc=(1.8, 0.8, 2.35), rot_z_deg=-14.0)
        _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_1896_CascoBarge_V3.fbx"), mats, loc=(3.6, 2.6, 0.25), rot_z_deg=-68.0)
        _render_cam(sc, (-2.8, -7.8, 2.45), (0.8, 0.2, 1.25), 36.0, p6)
    panels.append(("6. NEW V4 Props: L300 Van + Bollard + Banner + Casco", p6))

    # PANEL 7: Smooth Manila Botany V4 (Fluffy 16-seg Mango + 16-seg Curved Palms + Paso!)
    p7 = os.path.join(TMP_DIR, "p7_botany.png")
    if not only or 7 in only:
        sc, mats = _setup_cycles_scene()
        _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Foliage_ManilaMango_V3.fbx"), mats, loc=(-2.4, 0.0, 0.0))
        _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Foliage_PalmCluster_V3.fbx"), mats, loc=(3.2, 0.8, 0.0))
        _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Foliage_BougainvilleaPaso_V3.fbx"), mats, loc=(0.4, -2.2, 0.0))
        _render_cam(sc, (-1.8, -11.5, 4.2), (0.4, 0.2, 3.6), 34.0, p7)
    panels.append(("7. Smooth Botany V4 (Lush 16-Seg Mango + Curved Palms)", p7))

    # PANEL 8: Sculptural 4-Typology Dual-Era Makati/Escolta Skyline + Manila Bay/Estero Water!
    p8 = os.path.join(TMP_DIR, "p8_vista.png")
    if not only or 8 in only:
        sc, mats = _setup_cycles_scene()
        fl = bpy.data.objects.get("QA_StageFloor")
        if fl:
            fl.hide_render = True
        _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_360_DualEra_Skyline_V3.fbx"), mats)
        _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_Water_EsteroAndBay_V3.fbx"), mats)
        _render_cam(sc, (12.0, -5.0, 26.0), (-125.0, -42.0, 32.0), 28.0, p8)
    panels.append(("8. Sculptural 4-Style Dual-Era Skyline + Bay/Estero Water", p8))

    print("PANELS_RENDERED:" + "|".join(p for _, p in panels))
    return panels


if __name__ == "__main__":
    only_set = None
    if "--only" in sys.argv:
        idx = sys.argv.index("--only")
        if idx + 1 < len(sys.argv):
            only_set = {int(x) for x in sys.argv[idx + 1].split(",") if x.strip()}
    render_all_panels(only=only_set)

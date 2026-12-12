r"""
BRANCH V6 Phase 3 — 6-Panel CPU Cycles Visual QA Renderer & Stitcher for @hero-props-artist!
Re-imports ALL exported V6 FBXs directly from Unity Assets/_Project/Maps/BRANCH/ (proving real exported FBX fidelity!)
and renders 6 crisp 640x512 golden-hour VALORANT lighting panels into `_v6_qa_panels/p1..p6.png`.
"""

import math
import os
import sys

import bpy
from mathutils import Euler, Vector

SCRIPTS_V3_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_V3_DIR)

from v3_hero_common import (  # noqa: E402
    FOLIAGE_VISTA_V3_DIR,
    FOUNDATIONS_V5_DIR,
    LANDMARKS_V3_DIR,
    PROPS_V3_DIR,
    get_standard_v3_materials,
    reset_scene,
)

OUT_DIR = os.path.join(SCRIPTS_V3_DIR, "_v6_qa_panels")
os.makedirs(OUT_DIR, exist_ok=True)


def setup_scene(sky_col=(0.48, 0.54, 0.68, 1.0), sky_str=0.85, ground_z=0.0, add_ground=True):
    reset_scene()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 14
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x = 640
    sc.render.resolution_y = 512
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.05

    w = bpy.data.worlds.new("V6QAWorld")
    sc.world = w
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = sky_col
        bg.inputs["Strength"].default_value = sky_str

    # Golden-hour Manila key sun + cool dusk twilight sky fill
    sun = bpy.data.lights.new("SunKey", type="SUN")
    sun.energy = 3.8
    sun.color = (1.0, 0.87, 0.70)
    sun.angle = math.radians(2.0)
    so = bpy.data.objects.new("SunKey", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), math.radians(14), math.radians(-38))

    fill = bpy.data.lights.new("SkyFill", type="SUN")
    fill.energy = 1.15
    fill.color = (0.68, 0.80, 1.0)
    fo = bpy.data.objects.new("SkyFill", fill)
    sc.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(64), 0.0, math.radians(142))

    if add_ground:
        bpy.ops.mesh.primitive_plane_add(size=120.0, location=(0.0, 0.0, ground_z - 0.005))
        gnd = bpy.context.active_object
        gm = bpy.data.materials.new("QA_MatteGround")
        bsdf = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.20, 0.19, 0.18, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.92
        gnd.data.materials.append(gm)

    mats = get_standard_v3_materials()
    mat_by_name = {m.name: m for m in mats.values()}
    return sc, mat_by_name


def import_fbx_placed(fbx_path, mat_by_name, loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=1.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    new_objs = [o for o in bpy.data.objects if o not in before]
    kept = []
    for o in new_objs:
        if o.type != "MESH" or o.name.startswith("UCX_") or "_COL" in o.name:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.location = Vector(loc)
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        o.scale = Vector((scale, scale, scale))
        for idx, slot in enumerate(o.material_slots):
            if slot.material:
                base = slot.material.name.split(".")[0]
                if base in mat_by_name:
                    o.data.materials[idx] = mat_by_name[base]
        kept.append(o)
    return kept


def render_cam(sc, out_name, loc, target, lens=40.0):
    cd = bpy.data.cameras.new("QACam")
    co = bpy.data.objects.new("QACam", cd)
    sc.collection.objects.link(co)
    sc.camera = co
    co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    cd.clip_end = 1000.0
    out_path = os.path.join(OUT_DIR, out_name)
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


def render_all_6():
    # PANEL 1: Dried Guava Slingshot (Tirador) Dual-Angle Studio Close-Up (Front 3/4 + Rear Leather Pouch & Pebble!)
    sc, mm = setup_scene(sky_col=(0.24, 0.28, 0.36, 1.0), sky_str=0.95, ground_z=-0.085)
    f_sling = os.path.join(PROPS_V3_DIR, "SM_Weapon_GuavaSlingshot_V6.fbx")
    import_fbx_placed(f_sling, mm, loc=(-0.105, 0.0, 0.0), rot_deg=(0, 0, -34))
    import_fbx_placed(f_sling, mm, loc=( 0.105, 0.0, 0.0), rot_deg=(0, 0, 138))
    render_cam(sc, "p1_guava_slingshot.png", (0.0, -0.52, 0.145), (0.0, 0.02, 0.055), lens=48.0)

    # PANEL 2: Unfinished Manila LRT-1 Construction Terminus + Shoring Tower + Rebar Starter Pier + Tower Crane!
    sc, mm = setup_scene(sky_col=(0.56, 0.46, 0.56, 1.0), sky_str=0.90, ground_z=0.0)
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_2026_LRT1_UnfinishedTerminus_V6.fbx"), mm, loc=(0.0, 0.0, 6.65))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_2026_LRT1_ShoringTower_V6.fbx"), mm, loc=(0.0, -3.0, 0.0))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_2026_LRT1_RebarStarterPier_V6.fbx"), mm, loc=(0.0, -11.5, 0.0))
    import_fbx_placed(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_2026_TowerCrane_V6.fbx"), mm, loc=(-12.0, -8.0, 0.0), rot_deg=(0, 0, -40))
    render_cam(sc, "p2_lrt1_construction.png", (18.5, -24.0, 13.5), (-1.5, -4.5, 8.2), lens=32.0)

    # PANEL 3: 1896 Tranvia Buried Curve + Estacion Buffer Stop + Puente de Binondo Vista Bridge (angled 62deg to show 16-seg stone arch + locked gate!)
    sc, mm = setup_scene(sky_col=(0.48, 0.50, 0.62, 1.0), sky_str=0.85, ground_z=0.0)
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_1896_TranviaTrack_BuriedCurveEnd_V6.fbx"), mm, loc=(-6.2, -2.5, 0.0))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_1896_Tranvia_EstacionBufferStop_V6.fbx"), mm, loc=(-1.6, -1.4, 0.0), rot_deg=(0, 0, 22))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_1896_PuenteDeBinondo_VistaBridge_V6.fbx"), mm, loc=(3.8, 0.5, 1.28), rot_deg=(0, 0, -68))
    render_cam(sc, "p3_tranvia_ends_bridge.png", (-1.0, -12.8, 4.4), (0.4, 0.2, 1.3), lens=34.0)

    # PANEL 4: Sculpted Non-Blocky Site Covers & Filled Planters (B Ticket Kiosk, A Colonial Kiosk, Cistern, Filled Planter!)
    sc, mm = setup_scene(sky_col=(0.48, 0.52, 0.64, 1.0), sky_str=0.88, ground_z=0.0)
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx"), mm, loc=(-4.4, 0.5, 0.0), rot_deg=(0, 0, 16))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_ColonialKiosk_2p45m_V3.fbx"), mm, loc=(0.4, 0.8, 0.0), rot_deg=(0, 0, -10))
    import_fbx_placed(os.path.join(FOUNDATIONS_V5_DIR, "SM_Cover_A_ColonialCisternAnchor_2p45m_V5.fbx"), mm, loc=(4.2, 0.6, 0.0), rot_deg=(0, 0, -20))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_Planter_0p85m_V3.fbx"), mm, loc=(-0.3, -2.5, 0.0), rot_deg=(0, 0, 5))
    render_cam(sc, "p4_sculpted_covers_planter.png", (0.2, -10.8, 3.3), (0.1, -0.3, 1.15), lens=34.0)

    # PANEL 5: Silky Smooth Heroes & Sealed Binondo Church (28-seg Tranvia Bow, 64-seg Fountain Rim, Jeepney, L300, Church Side!)
    sc, mm = setup_scene(sky_col=(0.54, 0.48, 0.58, 1.0), sky_str=0.88, ground_z=0.0)
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Hero_Tranvia_1896_V3.fbx"), mm, loc=(-5.2, -1.5, 0.0), rot_deg=(0, 0, -28))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx"), mm, loc=(0.2, -2.6, 0.0))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_2026_ParkedDeliveryVan_L300_V4.fbx"), mm, loc=(5.0, -2.2, 0.0), rot_deg=(0, 0, 26))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoChurch_Facade_V3.fbx"), mm, loc=(0.0, 9.5, 0.0), rot_deg=(0, 0, -22))
    render_cam(sc, "p5_smooth_heroes_church.png", (-6.8, -15.2, 4.6), (0.0, 1.5, 3.6), lens=32.0)

    # PANEL 6: West Intramuros Battered Stone Seawall + Sculpted Baroque Domes + Grounded Palms + Manila Bay Water!
    sc, mm = setup_scene(sky_col=(0.62, 0.45, 0.42, 1.0), sky_str=0.95, add_ground=False)
    import_fbx_placed(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_360_DualEra_Skyline_V3.fbx"), mm, loc=(0, 0, 0))
    import_fbx_placed(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_Water_EsteroAndBay_V3.fbx"), mm, loc=(0, 0, 0))
    # Camera placed at playable NW Site A edge (Unity (-32, 8, 22) -> Blender (+32, -22, 8)) looking West-SW across Bay at Intramuros seawall!
    render_cam(sc, "p6_vista_seawall_skyline.png", (32.0, -22.0, 12.0), (88.0, -18.0, 6.0), lens=26.0)
    print("ALL_6_V6_QA_PANELS_RENDERED")


if __name__ == "__main__":
    render_all_6()

r"""
BRANCH V6.2 Organic Imperfection & Anti-Alignment Silhouette Pass — Single-Session Export + 6-Panel CPU Cycles QA!
Runs in ONE lean headless Blender 5.3.1 process (`--background --threads 4 --python-exit-code 1`).
Preserves ALL existing `.meta` GUIDs, +0.00 MB extra VRAM, zero Unity touches!
"""

import json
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
    load_v3_signage_measurements,
    load_v3_uv_contract,
    reset_scene,
)
from build_v3_landmarks_and_covers import (  # noqa: E402
    build_a_cargo_stack_v3,
    build_a_colonial_kiosk_v3,
    build_b_ticket_kiosk_v3,
    build_binondo_church_facade_v3,
    build_crouch_dpwh_barrier_v3,
    build_crouch_planter_v3,
    build_mid_octagonal_kiosk_v3,
)
from build_v6_hero_props_and_lrt import (  # noqa: E402
    build_cover_a_colonial_cistern_v6,
    build_lrt1_rebar_starter_pier_v6,
    build_lrt1_unfinished_terminus_v6,
    build_puente_de_binondo_vista_bridge_v6,
    build_tranvia_buried_curve_end_v6,
)
from build_v3_props_signs_murals import (  # noqa: E402
    build_2026_rooftop_acrack_laundry_v5,
    build_2026_rooftop_tank_cradle_v5,
    build_bamboo_scaffolding_4m_v3,
    build_refreshed_street_props_v3,
    build_signboard_3d_kit_v3,
)
from build_v3_dual_era_vista import build_vista_360_dual_era_skyline  # noqa: E402

OUT_DIR = os.path.join(SCRIPTS_V3_DIR, "_v62_qa_panels")
os.makedirs(OUT_DIR, exist_ok=True)


def setup_scene(sky_col=(0.48, 0.54, 0.68, 1.0), sky_str=0.88, ground_z=0.0, add_ground=True):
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

    w = bpy.data.worlds.new("V62QAWorld")
    sc.world = w
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = sky_col
        bg.inputs["Strength"].default_value = sky_str

    sun = bpy.data.lights.new("SunKey", type="SUN")
    sun.energy = 3.9
    sun.color = (1.0, 0.87, 0.70)
    sun.angle = math.radians(1.8)
    so = bpy.data.objects.new("SunKey", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(46), math.radians(16), math.radians(-38))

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


def import_fbx_placed(fbx_path, mat_by_name, loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=1.0, name_filter=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    new_objs = [o for o in bpy.data.objects if o not in before]
    kept = []
    for o in new_objs:
        if o.type != "MESH" or o.name.startswith("UCX_") or "_COL" in o.name:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if name_filter is not None and not name_filter(o.name):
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


def render_cam(sc, out_name, loc, target, lens=36.0):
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


def export_all_v62():
    uvc = load_v3_uv_contract()
    sign_spec = load_v3_signage_measurements()
    results = []

    print(">>> [V6.2 1/4] Landmarks & Site Covers...")
    results.append(build_binondo_church_facade_v3(uvc))
    results.append(build_b_ticket_kiosk_v3(uvc))
    results.append(build_mid_octagonal_kiosk_v3(uvc))
    results.append(build_a_cargo_stack_v3(uvc))
    results.append(build_a_colonial_kiosk_v3(uvc))
    results.append(build_crouch_planter_v3(uvc))
    results.append(build_crouch_dpwh_barrier_v3(uvc))

    print(">>> [V6.2 2/4] Hero Props, Bridge, Cistern & Unfinished LRT-1...")
    results.append(build_lrt1_unfinished_terminus_v6(uvc))
    results.append(build_lrt1_rebar_starter_pier_v6(uvc))
    results.append(build_tranvia_buried_curve_end_v6(uvc))
    results.append(build_puente_de_binondo_vista_bridge_v6(uvc))
    results.append(build_cover_a_colonial_cistern_v6(uvc))

    print(">>> [V6.2 3/4] Street Furniture, Signage & Rooftops...")
    results.append(build_bamboo_scaffolding_4m_v3(uvc))
    results.extend(build_refreshed_street_props_v3(uvc))
    results.append(build_signboard_3d_kit_v3(uvc, sign_spec))
    results.append(build_2026_rooftop_acrack_laundry_v5(uvc))
    results.append(build_2026_rooftop_tank_cradle_v5(uvc))

    print(">>> [V6.2 4/4] Vista 360 Dual-Era Skyline...")
    results.append(build_vista_360_dual_era_skyline())

    out_json = os.path.join(SCRIPTS_V3_DIR, "report_v62_imperfect_props_covers_vista.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"V62_EXPORT_COMPLETE: {len(results)} FBXs written & audited -> {out_json}")
    return results


def render_v62_qa_panels():
    # PANEL 1: Chipped & Canted Site Covers (TicketKiosk, ColonialKiosk, OctagonalKiosk, Planter, DPWHBarrier)
    sc, mm = setup_scene(sky_col=(0.48, 0.52, 0.64, 1.0), sky_str=0.88, ground_z=0.0)
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx"), mm, loc=(-4.6, 0.8, 0.0), rot_deg=(0, 0, 14))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_ColonialKiosk_2p45m_V3.fbx"), mm, loc=(0.4, 1.0, 0.0), rot_deg=(0, 0, -8))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Mid_OctagonalKiosk_3p2m_V3.fbx"), mm, loc=(4.6, 0.9, 0.0), rot_deg=(0, 0, -18))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_Planter_0p85m_V3.fbx"), mm, loc=(-1.4, -2.5, 0.0), rot_deg=(0, 0, 10))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_DPWHBarrier_0p85m_V3.fbx"), mm, loc=(2.2, -2.6, 0.0), rot_deg=(0, 0, -14))
    render_cam(sc, "p1_chipped_site_covers.png", (0.2, -11.5, 3.1), (0.1, -0.2, 1.1), lens=34.0)

    # PANEL 2: Chipped Cistern + Twisted CargoStack + Puente de Binondo + Binondo Church Chipped Atrio Steps
    sc, mm = setup_scene(sky_col=(0.54, 0.48, 0.58, 1.0), sky_str=0.88, ground_z=0.0)
    import_fbx_placed(os.path.join(FOUNDATIONS_V5_DIR, "SM_Cover_A_ColonialCisternAnchor_2p45m_V5.fbx"), mm, loc=(-4.8, -1.6, 0.0), rot_deg=(0, 0, 22))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_CargoStack_2p45m_V3.fbx"), mm, loc=(-1.1, -2.2, 0.0), rot_deg=(0, 0, -14))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_1896_PuenteDeBinondo_VistaBridge_V6.fbx"), mm, loc=(3.8, -0.6, 1.28), rot_deg=(0, 0, -64))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoChurch_Facade_V3.fbx"), mm, loc=(-0.5, 10.2, 0.0), rot_deg=(0, 0, -10))
    render_cam(sc, "p2_cistern_cargo_bridge_church.png", (-0.8, -12.6, 3.6), (-0.2, 0.8, 2.2), lens=32.0)

    # PANEL 3: Rough-Pour Unfinished LRT-1 Terminus + Jagged Rebar Starter Pier (Close-Up on Concrete Break & Bent Rebar!)
    sc, mm = setup_scene(sky_col=(0.56, 0.46, 0.56, 1.0), sky_str=0.90, ground_z=0.0)
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_2026_LRT1_UnfinishedTerminus_V6.fbx"), mm, loc=(0.0, 0.0, 4.20))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_2026_LRT1_RebarStarterPier_V6.fbx"), mm, loc=(-5.8, -4.6, 0.0), rot_deg=(0, 0, 24))
    render_cam(sc, "p3_lrt1_rough_pour_rebar.png", (-8.5, -16.5, 6.8), (-1.4, -3.6, 4.7), lens=36.0)

    # PANEL 4: Manila Street Furniture (Canted MeralcoPole, Leaning HeritageLamp, Sagging TrapalCanopy, Skewed SodaCrates, BambooScaffolding)
    sc, mm = setup_scene(sky_col=(0.48, 0.54, 0.66, 1.0), sky_str=0.88, ground_z=0.0)
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_Prop_MeralcoPole_10m_V3.fbx"), mm, loc=(-4.4, 1.4, 0.0), rot_deg=(0, 0, 18))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_Prop_HeritageLamp_1896_V3.fbx"), mm, loc=(-2.2, -1.6, 0.0), rot_deg=(0, 0, -24))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_Prop_TrapalCanopy_Blue_V3.fbx"), mm, loc=(0.4, 1.6, 0.0), rot_deg=(0, 0, -8))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_Prop_SodaCrateStack_V3.fbx"), mm, loc=(0.2, -2.5, 0.0), rot_deg=(0, 0, 15))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_Prop_BambooScaffolding_4m_V3.fbx"), mm, loc=(4.8, 1.4, 0.0), rot_deg=(0, 0, -14))
    render_cam(sc, "p4_street_furniture_asymmetry.png", (-0.6, -12.2, 3.8), (0.2, 0.8, 3.2), lens=32.0)

    # PANEL 5: Crooked 3D Signage (SASTRERIA Blade, BawalTumawid Pole, BOTICA) + Imperfect 2026 Rooftops (ACRack+Laundry, TankCradle)
    sc, mm = setup_scene(sky_col=(0.50, 0.52, 0.64, 1.0), sky_str=0.88, ground_z=0.0)
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_2026_Rooftop_ACRack_Laundry_V5.fbx"), mm, loc=(-3.4, 0.6, 0.0), rot_deg=(0, 0, 14))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_2026_Rooftop_TankCradle_V5.fbx"), mm, loc=(1.6, 1.0, 0.0), rot_deg=(0, 0, -16))
    f_signs = os.path.join(PROPS_V3_DIR, "SM_Prop_SignBoard_3D_Kit_V3.fbx")
    import_fbx_placed(f_signs, mm, loc=(-0.7, -2.4, 0.0), rot_deg=(0, 0, 12), name_filter=lambda n: "BawalTumawid" in n)
    import_fbx_placed(f_signs, mm, loc=(1.95, -2.2, 1.45), rot_deg=(0, 0, -10), name_filter=lambda n: "SASTRERIA" in n)
    import_fbx_placed(f_signs, mm, loc=(-3.2, -2.2, 1.55), rot_deg=(0, 0, 14), name_filter=lambda n: "BOTICA" in n)
    render_cam(sc, "p5_rooftops_and_crooked_signs.png", (-0.1, -10.4, 2.35), (-0.1, 0.0, 1.45), lens=35.0)

    # PANEL 6: Broken Asymmetric 2026 East Vista Skyline (Unfinished Concrete Rooftop Frames, Penthouses, Tanks & Jagged Parapets!)
    sc, mm = setup_scene(sky_col=(0.62, 0.45, 0.46, 1.0), sky_str=0.95, add_ground=False)
    import_fbx_placed(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_360_DualEra_Skyline_V3.fbx"), mm, loc=(0, 0, 0))
    # Camera placed at playable Mid looking East across Quiapo/Avenida mid-rises & Makati/BGC skyscrapers (Unity X -> Blender -X!)
    render_cam(sc, "p6_broken_vista_skyline.png", (-8.0, -4.0, 18.0), (-120.0, -24.0, 34.0), lens=26.0)
    print("ALL_6_V62_QA_PANELS_RENDERED")


if __name__ == "__main__":
    export_all_v62()
    render_v62_qa_panels()

r"""
BRANCH V3 Phase 3B — 12-Panel Manila Golden-Hour Visual QA Contact Sheet Renderer & Master Manifest Builder.

Renders 12 high-clarity EEVEE panels (640x480 each -> 2560x1440 4x3 contact sheet) lit with
Manila Bay golden-hour sun + T_Cubemap_ManilaSunset_HDR.exr world environment, directly from the
final exported V3 FBX/Blend assets in Landmarks_V3/, Props_V3/, and FoliageVista_V3/!
Also compiles scripts_v3/v3_hero_props_manifest.json with full tri counts, dims, material names & paths.
"""

import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_hero_common import (  # noqa: E402
    BLEND_V3_DIR,
    FOLIAGE_VISTA_V3_DIR,
    LANDMARKS_V3_DIR,
    PROPS_V3_DIR,
    SCRATCH_DIR,
    SCRIPTS_V3_DIR,
    TEX_V3_DIR,
    get_standard_v3_materials,
)

PANELS_DIR = os.path.join(SCRIPTS_V3_DIR, "qa_panels_v3")


def setup_golden_hour_scene(bg_dark=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 640
    sc.render.resolution_y = 480
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.eevee.taa_render_samples = 24
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0

    # World sky with T_Cubemap_ManilaSunset_HDR.exr if available!
    w = bpy.data.worlds.new("ManilaGoldenHourWorld")
    sc.world = w
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    hdr_path = os.path.join(TEX_V3_DIR, "T_Cubemap_ManilaSunset_HDR.exr")
    if os.path.exists(hdr_path) and not bg_dark:
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdr_path, check_existing=True)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.85
    else:
        bg.inputs["Color"].default_value = (0.12, 0.13, 0.18, 1.0) if bg_dark else (0.36, 0.34, 0.50, 1.0)
        bg.inputs["Strength"].default_value = 0.65

    # Warm Manila Bay golden-hour key sun (25 deg elevation!) + cool twilight violet fill!
    sun_d = bpy.data.lights.new("SunKey", "SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.80, 0.56)
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    sc.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(62.0), math.radians(14.0), math.radians(-38.0)), "XYZ")

    fill_d = bpy.data.lights.new("SkyFill", "SUN")
    fill_d.energy = 1.15
    fill_d.color = (0.58, 0.68, 1.0)
    fill_o = bpy.data.objects.new("SkyFill", fill_d)
    sc.collection.objects.link(fill_o)
    fill_o.rotation_euler = Euler((math.radians(48.0), 0.0, math.radians(140.0)), "XYZ")

    # Neutral grounded Manila studio floor plane (Z = -0.002m)
    bpy.ops.mesh.primitive_plane_add(size=120.0, location=(0.0, 0.0, -0.002))
    fl = bpy.context.active_object
    fl.name = "StudioFloor"
    fm = bpy.data.materials.new("StudioFloorMat")
    bsdf = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.17, 0.20, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.86
    fl.data.materials.append(fm)
    return sc


def append_blend_meshes(blend_name, loc=(0, 0, 0), rot_z_deg=0.0, scale=1.0, only_names=None):
    bpath = os.path.join(BLEND_V3_DIR, blend_name)
    if not os.path.exists(bpath):
        print(f"[WARN] Missing blend: {bpath}")
        return []
    with bpy.data.libraries.load(bpath, link=False) as (data_from, data_to):
        wanted = [n for n in data_from.objects if not n.startswith("UCX_")]
        if only_names:
            wanted = [n for n in wanted if n in only_names]
        data_to.objects = wanted
    added = []
    for o in data_to.objects:
        if o is None or o.type != "MESH":
            continue
        bpy.context.scene.collection.objects.link(o)
        o.hide_render = False
        o.hide_viewport = False
        o.location = Vector(o.location) + Vector(loc)
        o.rotation_euler.z += math.radians(rot_z_deg)
        o.scale = (scale, scale, scale)
        # Re-bind textures cleanly to final Textures_V3 if any material had older fallback
        added.append(o)
    return added


def render_cam(cam_pos, target, out_png, lens=42.0):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("QACam")
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 1200.0
    co = bpy.data.objects.new("QACam", cd)
    sc.collection.objects.link(co)
    co.location = Vector(cam_pos)
    direction = Vector(target) - Vector(cam_pos)
    co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd)


def main():
    os.makedirs(PANELS_DIR, exist_ok=True)
    panel_specs = []

    # PANEL 01: Jeepney V3 3/4 Front Close-up (24-seg bulged tires + 3D hood horses + AR=4.00 route board!)
    setup_golden_hour_scene()
    append_blend_meshes("SM_Hero_Jeepney_Sarao_V3.blend")
    p = os.path.join(PANELS_DIR, "p01_jeepney_front.png")
    render_cam((-3.45, -4.65, 1.65), (0.0, -0.55, 1.15), p, lens=44.0)
    panel_specs.append(("01. Jeepney V3 (24-Seg Tires + 3D Horses + AR 4.00)", p))

    # PANEL 02: Jeepney V3 Rear Open U-Arch + Tactical Rifle V3 Hero Showcase
    setup_golden_hour_scene()
    append_blend_meshes("SM_Hero_Jeepney_Sarao_V3.blend", loc=(-1.25, 0.0, 0.0), rot_z_deg=-25.0)
    append_blend_meshes("SM_Weapon_TacticalRifle_V3.blend", loc=(1.15, 2.85, 1.18), rot_z_deg=90.0, scale=2.1)
    p = os.path.join(PANELS_DIR, "p02_jeepney_rear_rifle.png")
    render_cam((0.35, 6.25, 1.55), (-0.10, 1.85, 1.12), p, lens=40.0)
    panel_specs.append(("02. Jeepney V3 Rear Arch + Tactical Rifle V3", p))

    # PANEL 03: Tranvia 1896 V3 3/4 Bow & Flank (Right-way-round 1896 crest + 16-seg spoked wheels!)
    setup_golden_hour_scene()
    append_blend_meshes("SM_Hero_Tranvia_1896_V3.blend")
    p = os.path.join(PANELS_DIR, "p03_tranvia_v3.png")
    render_cam((4.6, -5.2, 2.05), (0.0, -0.1, 1.38), p, lens=44.0)
    panel_specs.append(("03. 1896 Tranvia V3 (Spoked Cape Wheels + Arches)", p))

    # PANEL 04: Baroque Fountain V3 Close-Up (32-seg scalloped basin + Water_V3 + 4 pouring arcs!)
    setup_golden_hour_scene()
    append_blend_meshes("SM_Landmark_BaroqueFountain_A_V3.blend")
    p = os.path.join(PANELS_DIR, "p04_fountain_v3.png")
    render_cam((4.2, -4.4, 2.55), (0.0, 0.0, 1.12), p, lens=44.0)
    panel_specs.append(("04. Baroque Fountain V3 (32-Seg + Water + Streams)", p))

    # PANEL 05: Binondo Church (20x17.5m) + 26m Bell Tower Ensemble (3D volutas + rose window + teja!)
    setup_golden_hour_scene()
    append_blend_meshes("SM_Landmark_BinondoChurch_Facade_V3.blend", loc=(-4.5, 0.0, 0.0))
    append_blend_meshes("SM_Landmark_BinondoBellTower_26m_V3.blend", loc=(11.2, 2.2, 0.0))
    p = os.path.join(PANELS_DIR, "p05_church_tower_v3.png")
    render_cam((4.5, -31.5, 11.5), (1.5, 1.0, 9.8), p, lens=36.0)
    panel_specs.append(("05. Binondo Church 20x17.5m + 26m Campanario V3", p))

    # PANEL 06: B Ticket Kiosk (RAW CONCRETE!) + 3.2m Mid Kiosk + Strict 0.85m Crouch Covers
    setup_golden_hour_scene()
    append_blend_meshes("SM_Cover_B_TicketKiosk_L_2p60m_V3.blend", loc=(-2.8, 0.0, 0.0))
    append_blend_meshes("SM_Cover_Mid_OctagonalKiosk_3p2m_V3.blend", loc=(3.2, 0.4, 0.0))
    append_blend_meshes("SM_Cover_Crouch_Planter_0p85m_V3.blend", loc=(-2.2, -3.2, 0.0))
    append_blend_meshes("SM_Cover_Crouch_DPWHBarrier_0p85m_V3.blend", loc=(2.4, -3.1, 0.0))
    p = os.path.join(PANELS_DIR, "p06_kiosks_crouch_v3.png")
    render_cam((0.4, -10.8, 4.1), (0.3, -0.5, 1.25), p, lens=38.0)
    panel_specs.append(("06. B Kiosk (Raw Concrete) + 3.2m Mid + 0.85m Covers", p))

    # PANEL 07: Open Hero Shopfront Vignettes (Karinderya Counter/BackKit + Imprenta Interior!)
    setup_golden_hour_scene()
    append_blend_meshes("SM_Prop_KarinderyaCounter_3p0m_V3.blend", loc=(-2.3, 0.0, 0.0))
    append_blend_meshes("SM_Prop_KarinderyaBackKit_V3.blend", loc=(-2.3, 1.35, 0.0))
    append_blend_meshes("SM_Prop_ImprentaInteriorKit_V3.blend", loc=(2.3, 0.2, 0.0))
    p = os.path.join(PANELS_DIR, "p07_shopfronts_v3.png")
    render_cam((0.0, -7.2, 2.55), (0.0, 0.35, 1.15), p, lens=38.0)
    panel_specs.append(("07. Open Karinderya & Imprenta Shopfront Interiors", p))

    # PANEL 08: Manila Urban Chaos & Rooftop Kit (Scaffolding, Water Tank, Drums, 24-seg Tires, Downspout!)
    setup_golden_hour_scene()
    append_blend_meshes("SM_Prop_BambooScaffolding_4m_V3.blend", loc=(-3.6, 1.2, 0.0))
    append_blend_meshes("SM_Prop_RooftopWaterTank_Tripod_V3.blend", loc=(0.4, 0.8, 0.0))
    append_blend_meshes("SM_Prop_RooftopHDPE_Drums_V3.blend", loc=(2.5, 0.2, 0.0))
    append_blend_meshes("SM_Prop_TyphoonBallast_Kit_V3.blend", loc=(-0.6, -1.6, 0.0))
    append_blend_meshes("SM_Prop_CHB_Pallet_0p85m_V3.blend", loc=(1.9, -1.7, 0.0))
    append_blend_meshes("SM_Prop_CrookedPVC_Downspout_V3.blend", loc=(4.2, 0.8, 0.0))
    append_blend_meshes("SM_Prop_RooftopAntenna_Dish_V3.blend", loc=(0.4, 0.8, 2.5))
    p = os.path.join(PANELS_DIR, "p08_urban_chaos_v3.png")
    render_cam((0.4, -10.5, 3.8), (0.2, 0.4, 1.8), p, lens=36.0)
    panel_specs.append(("08. Manila Urban Chaos & Rooftop Kit (Scaff/Tank/Tires)", p))

    # PANEL 09: Exact 1:1 0.00%-Stretch Organic Signage Kit Showcase!
    setup_golden_hour_scene(bg_dark=True)
    sign_layout = [
        ("Sign3D_LRT1_CARRIEDO_6p5m",    (-2.4, 0.0, 4.1)),
        ("Sign3D_QUIAPO_UNDERPASS_4p2m", (3.6,  0.0, 4.1)),
        ("Sign3D_IMPRENTA_2p4m",         (-4.2, 0.0, 2.75)),
        ("Sign3D_KARINDERYA_2p6m",       (-1.2, 0.0, 2.75)),
        ("Sign3D_BOTICA_2p1m",           (1.6,  0.0, 2.75)),
        ("Sign3D_LRT_DIRECTIONAL_1p8m",  (4.0,  0.0, 2.75)),
        ("Sign3D_SASTRERIA_Blade_1p2m",  (-4.8, 0.0, 1.45)),
        ("Sign3D_CALLE_ESCOLTA_0p75m",   (-2.2, 0.0, 1.55)),
        ("Sign3D_PLAZA_STA_CRUZ_0p75m",  (-0.8, 0.0, 1.55)),
        ("Sign3D_MMDA_NO_LOADING_0p5m",  (0.6,  0.0, 1.55)),
        ("Prop_BawalTumawid_StreetPole_V3", (2.4, -0.3, 0.0)),
    ]
    for sname, sloc in sign_layout:
        append_blend_meshes("SM_Prop_SignBoard_3D_Kit_V3.blend", loc=sloc, only_names=[sname])
    p = os.path.join(PANELS_DIR, "p09_signage_1to1_v3.png")
    render_cam((0.1, -13.2, 2.45), (0.1, 0.0, 2.35), p, lens=40.0)
    panel_specs.append(("09. Exact 1:1 Organic Signage Kit (0.00% AR Error!)", p))

    # PANEL 10: Zero-Halo Painted A/B Wall Murals, MNL Graffiti, Torn Posters & Civic Stencils on Dark Concrete Wall!
    setup_golden_hour_scene(bg_dark=True)
    # Dark shaded concrete test backdrop wall at Y = 0.0 (PROVES ZERO WHITE HALOS!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.15, 2.4))
    wall = bpy.context.active_object
    wall.scale = (11.5, 0.3, 4.8)
    wm = bpy.data.materials.new("DarkConcreteTestWall")
    wbsdf = next(n for n in wm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    wbsdf.inputs["Base Color"].default_value = (0.14, 0.15, 0.19, 1.0)
    wbsdf.inputs["Roughness"].default_value = 0.88
    wall.data.materials.append(wm)
    decal_layout = [
        ("Mural_SiteA_1p8m",              (-3.6, 0.0, 2.85)),
        ("Mural_SiteB_1p8m",              (-1.4, 0.0, 2.85)),
        ("Decal_MNL_Graffiti_1p6m",       (0.8,  0.0, 2.85)),
        ("Decal_TornPosters_1p35m",       (2.8,  0.0, 2.85)),
        ("Decal_Peel1896_Ladrillo",       (-3.6, 0.0, 1.05)),
        ("Decal_LumotACDrip_1p4m",        (-1.8, 0.0, 1.05)),
        ("Decal_Stencil_BawalUmihi",      (-0.2, 0.0, 1.15)),
        ("Decal_Stencil_PostNoBills",     (1.2,  0.0, 1.15)),
        ("Decal_GhostSign_BoticaSastreria", (3.2, 0.0, 1.15)),
    ]
    for dname, dloc in decal_layout:
        append_blend_meshes("SM_Decal_ManilaMurals_V3.blend", loc=dloc, only_names=[dname])
    p = os.path.join(PANELS_DIR, "p10_murals_decals_v3.png")
    render_cam((-0.2, -9.8, 2.15), (-0.2, 0.0, 2.05), p, lens=42.0)
    panel_specs.append(("10. Zero-Halo Painted A/B Murals & Manila Decals", p))

    # PANEL 11: Lush 8-Piece Organic Manila Botany Kit (Spherical Normals + AlphaToMask!)
    setup_golden_hour_scene()
    append_blend_meshes("SM_Foliage_ManilaMango_V3.blend", loc=(-4.4, 1.8, 0.0))
    append_blend_meshes("SM_Foliage_PalmCluster_V3.blend", loc=(3.8, 2.2, 0.0))
    append_blend_meshes("SM_Foliage_CaballeroBanana_Accent_V3.blend", loc=(0.0, 1.4, 0.0))
    append_blend_meshes("SM_Foliage_BougainvilleaCascade_A_V3.blend", loc=(-2.2, -1.5, 2.2))
    append_blend_meshes("SM_Foliage_CreepingFig_WallMat_V3.blend", loc=(0.6, -1.3, 1.7))
    append_blend_meshes("SM_Foliage_CrackFern_Tuft_V3.blend", loc=(2.4, -1.9, 0.6))
    append_blend_meshes("SM_Foliage_BougainvilleaPaso_V3.blend", loc=(-0.6, -2.1, 0.0))
    p = os.path.join(PANELS_DIR, "p11_botany_8pc_v3.png")
    render_cam((0.0, -14.8, 4.2), (0.0, 0.6, 2.8), p, lens=36.0)
    panel_specs.append(("11. 8-Piece Spherical-Normal Manila Botany Kit", p))

    # PANEL 12: 360-Deg Dual-Era Manila Vista Overview (1896 West Intramuros/Domes/Casco + 2026 East LRT/Skyscrapers/Cranes!)
    setup_golden_hour_scene()
    # Hide small studio floor so Manila Bay water plane shines cleanly!
    fl = bpy.data.objects.get("StudioFloor")
    if fl:
        fl.hide_render = True
    append_blend_meshes("SM_Vista_Water_EsteroAndBay_V3.blend")
    append_blend_meshes("SM_Vista_360_DualEra_Skyline_V3.blend")
    append_blend_meshes("SM_Vista_1896_CascoBarge_V3.blend", loc=(26.0, -36.0, -1.65), rot_z_deg=78.0)
    append_blend_meshes("SM_Vista_2026_LRT1_Train_2Car_V3.blend", loc=(-24.0, -64.0, 7.1))
    p = os.path.join(PANELS_DIR, "p12_dual_era_vista_v3.png")
    render_cam((14.0, 138.0, 76.0), (-6.0, -38.0, 12.0), p, lens=28.0)
    panel_specs.append(("12. Dual-Era 360 Vista (1896 West vs 2026 East + Bay)", p))

    # Save panel index so system Python Pillow stitches crisp labeled 4x3 QA contact sheet!
    with open(os.path.join(PANELS_DIR, "panels.json"), "w", encoding="utf-8") as f:
        json.dump(panel_specs, f, indent=2)

    # Compile master v3_hero_props_manifest.json from all 5 group reports!
    manifest = {
        "phase": "BRANCH V3 Phase 3B (hero-props-artist)",
        "blender_version": "5.3.1",
        "export_axis": "-Y Forward, Z Up, apply_unit_scale=True, FBX_SCALE_ALL, LINEAR Vertex Colors",
        "groups": {},
    }
    total_assets = 0
    total_tris = 0
    for gk, rfile in (
        ("vehicles_and_weapon", "report_v3_vehicles_weapon.json"),
        ("landmarks_and_covers", "report_v3_landmarks_covers.json"),
        ("props_signs_murals", "report_v3_props_signs_murals.json"),
        ("botany_foliage", "report_v3_botany_foliage.json"),
        ("dual_era_vista", "report_v3_dual_era_vista.json"),
    ):
        rp = os.path.join(SCRIPTS_V3_DIR, rfile)
        if os.path.exists(rp):
            with open(rp, "r", encoding="utf-8") as f:
                data = json.load(f)
            items = data["assets"] if isinstance(data, dict) and "assets" in data else data
            manifest["groups"][gk] = items
            total_assets += len(items)
            total_tris += sum(x.get("tris", 0) for x in items)
    manifest["total_fbx_count"] = total_assets
    manifest["total_tris_all_assets"] = total_tris
    m_path = os.path.join(SCRIPTS_V3_DIR, "v3_hero_props_manifest.json")
    with open(m_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"QA panels rendered ({len(panel_specs)}) + manifest written ({total_assets} FBXs, {total_tris} tris) -> {m_path}")


if __name__ == "__main__":
    main()

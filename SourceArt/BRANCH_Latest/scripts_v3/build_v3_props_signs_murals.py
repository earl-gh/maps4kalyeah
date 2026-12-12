r"""
BRANCH V4 Phase 3B — Smooth High-Poly Shopfronts, Street Props, 1:1 Organic Signage, Murals
& NEW Scenic Boundary/Storytelling Props (Blender 5.3.1, 100% CPU, --threads 4 friendly).

Builds 22 clean 1:1:1 FBXs into Assets/_Project/Maps/BRANCH/Props_V3/ (preserving all 20 existing V3 .meta GUIDs
+ adding 2 NEW V4 boundary/storytelling props with +0.00 MB VRAM!):
  1-20. All existing V3 shopfronts, urban/rooftop kits, street props (upgraded w/ V4 smooth TRIM bevels &
        higher radial smoothness!), 1:1 SignBoard_3D_Kit_V3 (tier='NONE' protecting 0.00% AR error!),
        and Decal_ManilaMurals_V3 (tier='NONE' flat cards!).
  21. NEW SM_Prop_EsteroQuayBollard_V4.fbx (#160 North/NW Estero stone mooring bollard w/ coiled hemp rope, <= 0.85m H!)
  22. NEW SM_Prop_DrapedBanner_V4.fbx      (#156 Shot5 fix: billowing draped cloth banner on forged brackets replacing rigid blue wire box!)
"""

import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_hero_common import (  # noqa: E402
    HeroMeshBuilder,
    PROPS_V3_DIR,
    SCRIPTS_V3_DIR,
    add_ucx_box,
    add_ucx_cylinder,
    assert_sign_aspect_ratio,
    audit_buried_ao_and_geometry,
    band_rect,
    export_fbx_v3,
    finalize_v3_mesh,
    get_standard_v3_materials,
    load_v3_signage_measurements,
    load_v3_uv_contract,
    pad_rect,
    reset_scene,
)


def _mr(uvc):
    return {k: pad_rect(v, 0.008) for k, v in uvc["T_BRANCH_MicroProps_V3"]["grid_4x4_uv_rects"].items()}


def _tb1896(uvc):
    return {k: band_rect(v) for k, v in uvc["T_Trim_1896_Colonial_V3"]["v_bands"].items()}


def _tb2026(uvc):
    return {k: band_rect(v) for k, v in uvc["T_Trim_2026_Manila_V3"]["v_bands"].items()}


def _save_single(ob, name, ucx_list=None, allow_open=False, finalize=True, apply_bevel=True, tier="TRIM"):
    if finalize:
        finalize_v3_mesh(
            ob,
            apply_bevel=(apply_bevel and not allow_open),
            tier=tier if (apply_bevel and not allow_open) else "NONE",
            apply_weighted_normals=not allow_open,
            generate_lightmap_uv=True,
        )
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=allow_open)
    fbx_path = os.path.join(PROPS_V3_DIR, f"{name}.fbx")
    objs = [ob] + (ucx_list or [])
    rep["fbx_kb"] = export_fbx_v3(objs, fbx_path, save_blend_name=f"{name}.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 1-3. OPEN HERO SHOPFRONT INTERIORS (Karinderya Counter/BackKit + Imprenta!)
# =============================================================================
def build_karinderya_counter_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_sub = mats["tile_subway"]
    m_micro = mats["microprops"]
    mr = _mr(uvc)

    b = HeroMeshBuilder(tile_width=1.0)
    b.add_box(-1.50, 1.50, -0.32, 0.32, 0.0, 0.90, (0, 0, 1, 1), mat_idx=0, grime=0.7, world_tile=True, tile_scale=1.0, bevel_w=0.90)
    b.add_box(-1.54, 1.54, -0.35, 0.35, 0.90, 0.95, mr["brushed_stainless"], mat_idx=1, grime=0.0, bevel_w=0.50)

    esc_rings = [
        [(-1.36, -0.30, 0.95), (0.49, -0.30, 0.95), (0.49, 0.28, 0.95), (-1.36, 0.28, 0.95)],
        [(-1.36, -0.14, 1.50), (0.49, -0.14, 1.50), (0.49, 0.28, 1.50), (-1.36, 0.28, 1.50)],
    ]
    b.add_loft(esc_rings, mr["amber_capiz_glass"], mat_idx=1, grime=0.0, smooth=False, bevel_w=0.0)
    for ex in (-1.36, -0.44, 0.49):
        b.add_tube([(ex, -0.30, 0.95), (ex, -0.14, 1.51)], radius=0.015, segs=8, uv_rect=mr["brushed_stainless"], mat_idx=1)
        b.add_tube([(ex, 0.28, 0.95), (ex, 0.28, 1.51)], radius=0.015, segs=8, uv_rect=mr["brushed_stainless"], mat_idx=1)
    b.add_tube([(-1.37, -0.14, 1.51), (0.50, -0.14, 1.51)], radius=0.018, segs=8, uv_rect=mr["brushed_stainless"], mat_idx=1)

    tray_cols = [mr["plastic_crimson"], mr["plastic_golden_yellow"], mr["crate_wood_1896"],
                 mr["terracotta_paso"], mr["plastic_golden_yellow"], mr["plastic_crimson"]]
    for idx in range(6):
        c, r = idx % 3, idx // 3
        tx = -1.04 + c * 0.60
        ty = -0.12 + r * 0.24
        b.add_box(tx - 0.24, tx + 0.24, ty - 0.10, ty + 0.10, 0.955, 1.03, mr["brushed_stainless"], mat_idx=1, bevel_w=0.35)
        b.add_box(tx - 0.21, tx + 0.21, ty - 0.08, ty + 0.08, 1.025, 1.065, tray_cols[idx], mat_idx=1, bevel_w=0.0)

    b.add_box(0.68, 1.18, -0.20, 0.12, 0.95, 1.02, mr["plastic_royal_blue"], mat_idx=1, bevel_w=0.35)
    for bx, col_uv in ((0.78, mr["terracotta_paso"]), (0.92, mr["amber_capiz_glass"]), (1.06, mr["plastic_crimson"])):
        b.add_lathe([(0.0, 1.02), (0.036, 1.02), (0.036, 1.16), (0.016, 1.24), (0.0, 1.24)],
                    segs=10, center_xy=(bx, -0.04), uv_rect=col_uv, mat_idx=1)
    b.add_tube([(0.0, -0.05, 2.55), (0.0, -0.05, 2.18)], radius=0.010, segs=8, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1)
    b.add_lathe([(0.0, 2.18), (0.18, 2.12), (0.19, 2.15), (0.04, 2.22), (0.0, 2.22)],
                segs=16, center_xy=(0.0, -0.05), uv_rect=mr["trapal_blue_tarp"], mat_idx=1)
    b.add_lathe([(0.0, 2.04), (0.045, 2.08), (0.032, 2.14), (0.0, 2.15)],
                segs=12, center_xy=(0.0, -0.05), uv_rect=mr["amber_capiz_glass"], mat_idx=1)

    ob = b.to_object("SM_Prop_KarinderyaCounter_3p0m_V3", [m_sub, m_micro])
    ucx = add_ucx_box("SM_Prop_KarinderyaCounter_3p0m_V3", 1, -1.52, 1.52, -0.34, 0.34, 0.0, 1.52)
    return _save_single(ob, "SM_Prop_KarinderyaCounter_3p0m_V3", [ucx], tier="TRIM")


def build_karinderya_backkit_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    b.add_box(-1.10, 1.10, -0.22, 0.22, 0.82, 0.88, mr["crate_wood_1896"], mat_idx=0, bevel_w=0.50)
    for lx in (-1.02, 1.02):
        for ly in (-0.18, 0.18):
            b.add_box(lx - 0.035, lx + 0.035, ly - 0.035, ly + 0.035, 0.0, 0.83, mr["galvanized_steel"], mat_idx=0, bevel_w=0.0)
    for kx, kr, kh in ((-0.72, 0.18, 0.24), (-0.22, 0.22, 0.28), (0.34, 0.16, 0.22)):
        b.add_lathe([(0.0, 0.88), (kr, 0.88), (kr * 1.04, 0.88 + kh), (kr * 0.94, 0.88 + kh + 0.04), (0.0, 0.88 + kh + 0.05)],
                    segs=16, center_xy=(kx, 0.0), uv_rect=mr["brushed_stainless"], mat_idx=0)
    b.add_box(-0.78, 0.18, 0.14, 0.20, 1.45, 2.15, mr["cast_iron_tire_rubber"], mat_idx=0, bevel_w=0.35)
    b.add_box(-0.82, 0.22, 0.15, 0.21, 1.42, 1.47, mr["crate_wood_1896"], mat_idx=0, bevel_w=0.0)
    b.add_box(-0.82, 0.22, 0.15, 0.21, 2.13, 2.18, mr["crate_wood_1896"], mat_idx=0, bevel_w=0.0)
    b.add_lathe([(0.0, 0.18), (0.24, 0.18), (0.25, 0.04), (0.06, 0.02), (0.0, 0.02)],
                segs=16, center_xy=(0.78, 1.92), uv_rect=mr["plastic_royal_blue"], mat_idx=0, axis="Y")
    for si in range(4):
        sz = si * 0.12
        col = mr["plastic_crimson"] if si % 2 == 0 else mr["plastic_royal_blue"]
        b.add_box(1.18, 1.54, -0.18, 0.18, sz + 0.42, sz + 0.47, col, mat_idx=0, bevel_w=0.45)
        for lx in (1.20, 1.52):
            for ly in (-0.16, 0.16):
                b.add_tube([(lx, ly, sz), (lx, ly, sz + 0.43)], radius=0.018, segs=6, uv_rect=col, mat_idx=0)

    ob = b.to_object("SM_Prop_KarinderyaBackKit_V3", [m_micro])
    return _save_single(ob, "SM_Prop_KarinderyaBackKit_V3", tier="TRIM")


def build_imprenta_interior_kit_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_trim = mats["trim_1896"]
    m_micro = mats["microprops"]
    tb = _tb1896(uvc)
    mr = _mr(uvc)

    b = HeroMeshBuilder()
    b.add_box(-1.30, 1.30, -0.34, 0.34, 0.0, 1.00, tb["narra"], mat_idx=0, grime=0.7, bevel_w=0.80)
    b.add_box(-1.36, 1.36, -0.40, 0.40, 0.99, 1.05, tb["narra"], mat_idx=0, grime=0.0, bevel_w=0.55)
    for bx, bz in ((-0.75, 1.05), (-0.72, 1.21), (-0.18, 1.05)):
        b.add_box(bx - 0.22, bx + 0.22, -0.18, 0.18, bz, bz + 0.16, mr["sawali_bamboo_newsprint"], mat_idx=1, bevel_w=0.45)
        b.add_box(bx - 0.23, bx + 0.23, -0.02, 0.02, bz - 0.005, bz + 0.165, tb["narra"], mat_idx=0, bevel_w=0.0)
    for rx, ry in ((1.58, -0.10), (1.58, 0.28)):
        b.add_lathe([(0.0, 0.0), (0.15, 0.0), (0.15, 0.74), (0.0, 0.74)],
                    segs=16, center_xy=(rx, ry), uv_rect=mr["sawali_bamboo_newsprint"], mat_idx=1, grime=0.6)
    b.add_box(-0.55, 0.55, 0.65, 1.25, 0.0, 1.18, mr["cast_iron_tire_rubber"], mat_idx=1, grime=0.8, bevel_w=0.80)
    b.add_box(-0.46, 0.46, 0.74, 1.12, 1.18, 1.56, mr["cast_iron_tire_rubber"], mat_idx=1,
              rot_euler=Euler((math.radians(16.0), 0.0, 0.0), "XYZ"), bevel_w=0.65)
    fw_pts = [(0.62, 0.95 + 0.46 * math.cos(2 * math.pi * k / 20), 0.96 + 0.46 * math.sin(2 * math.pi * k / 20))
              for k in range(20)]
    b.add_tube(fw_pts, radius=0.042, segs=8, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1, closed_loop=True)
    for k in range(3):
        a = math.pi * k / 3.0
        b.add_tube([(0.62, 0.95 - 0.44 * math.cos(a), 0.96 - 0.44 * math.sin(a)),
                    (0.62, 0.95 + 0.44 * math.cos(a), 0.96 + 0.44 * math.sin(a))],
                   radius=0.022, segs=6, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1)
    b.add_tube([(0.0, 0.0, 2.80), (0.0, 0.0, 2.24)], radius=0.012, segs=8, uv_rect=mr["aged_brass"], mat_idx=1)
    b.add_lathe([(0.0, 2.02), (0.11, 2.10), (0.12, 2.22), (0.0, 2.25)],
                segs=14, center_xy=(0.0, 0.0), uv_rect=mr["amber_capiz_glass"], mat_idx=1)
    b.add_lathe([(0.0, 0.0), (0.24, 0.0), (0.28, 0.41), (0.24, 0.82), (0.0, 0.82)],
                segs=18, center_xy=(-1.68, -0.10), uv_rect=mr["oak_barrel_staves"], mat_idx=1, grime=0.9)
    b.add_box(-1.92, -1.40, 0.34, 0.86, 0.0, 0.56, mr["crate_wood_1896"], mat_idx=1, grime=0.8, bevel_w=0.65)

    ob = b.to_object("SM_Prop_ImprentaInteriorKit_V3", [m_trim, m_micro])
    ucx = add_ucx_box("SM_Prop_ImprentaInteriorKit_V3", 1, -1.36, 1.36, -0.40, 0.40, 0.0, 1.05)
    return _save_single(ob, "SM_Prop_ImprentaInteriorKit_V3", [ucx], tier="TRIM")


# =============================================================================
# 4-10. MANILA URBAN CHAOS & ROOFTOP KIT
# =============================================================================
def build_bamboo_scaffolding_4m_v3(uvc):
    """V6.2 Organic Hand-Lashed Bamboo Scaffolding (uneven pole heights/leans, skewed planks, sagging hem; STRICT >= 5.9cm tarp gap!)."""
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    # Hand-cut uneven bamboo vertical poles (varied heights 5.05..5.54m, gentle 1.3-2.1 deg sway strictly away from -Y tarp!)
    pole_specs = [
        (-2.00, -0.44, 5.14, -0.10,  0.05, 0.045),
        ( 0.00, -0.45, 5.52,  0.07,  0.04, 0.040),   # one uncut protruding tall center bamboo pole!
        ( 2.00, -0.44, 5.26,  0.12,  0.06, 0.046),
        (-2.00,  0.45, 5.38, -0.06,  0.08, 0.043),
        ( 0.00,  0.45, 5.10,  0.05, -0.03, 0.038),
        ( 2.00,  0.45, 5.44,  0.10,  0.05, 0.044),
    ]
    for px, py, ph, dx_top, dy_top, rad in pole_specs:
        # 3-station naturally bowed bamboo culm (stays >= Y=-0.45 so front face NEVER approaches tarp!)
        b.add_tube([(px, py, 0.0), (px + dx_top * 0.45, py + dy_top * 0.45, ph * 0.52), (px + dx_top, py + dy_top, ph)],
                   radius=rad, segs=8, uv_rect=mr["sawali_bamboo_newsprint"], grime=0.7)
    # Uneven protruding excess horizontal bamboo ledger tails & subtle height cant!
    for hi, (hz, l_ext, r_ext, cant_z) in enumerate(((1.60, -2.24, 2.14, 0.04), (3.20, -2.12, 2.36, -0.05), (4.80, -2.28, 2.18, 0.06))):
        for py in (-0.45, 0.45):
            b.add_tube([(l_ext, py, hz - cant_z), (0.0, py, hz - 0.025), (r_ext, py, hz + cant_z)],
                       radius=0.036 + 0.004 * (hi % 2), segs=8, uv_rect=mr["sawali_bamboo_newsprint"])
        for px in (-2.0, 0.0, 2.0):
            b.add_tube([(px, -0.48, hz), (px, 0.54, hz + 0.02)], radius=0.032, segs=8, uv_rect=mr["galvanized_steel"])
    b.add_tube([(-2.0, -0.47, 0.15), (0.04, -0.46, 3.22)], radius=0.030, segs=6, uv_rect=mr["sawali_bamboo_newsprint"])
    b.add_tube([(0.02, -0.46, 1.58), (2.06, -0.46, 4.84)], radius=0.030, segs=6, uv_rect=mr["sawali_bamboo_newsprint"])
    # Slightly skewed rough timber walk planks (different lengths & 1.6 deg cant!)
    b.add_box(-2.14, 2.04, -0.34, -0.06, 3.22, 3.28, mr["crate_wood_1896"],
              rot_euler=Euler((0.0, math.radians(-1.2), math.radians(1.6)), "XYZ"), bevel_w=0.45)
    b.add_box(-2.02, 2.22,  0.03,  0.30, 3.23, 3.29, mr["crate_wood_1896"],
              rot_euler=Euler((0.0, math.radians(0.9), math.radians(-1.5)), "XYZ"), bevel_w=0.45)

    # Furthest forward bamboo pole/brace face is Y = -0.47 - 0.030 = -0.500m (poles lean +Y away!).
    # Asymmetric sagging blue tarp hem (droops 10cm lower toward right corner + diagonal tropical breeze ripple, STRICT >= 5.9cm clearance!)
    uv_cobalt = (0.762, 0.580, 0.988, 0.740)
    tarp_rings = []
    tarp_max_y = -1e9
    tarp_y_in_by_k = {}
    for k in range(9):
        u = k / 8.0
        x = -1.92 + 3.84 * u
        wave = 0.036 * math.sin(k * 1.45 + 0.3)
        y_in_b = -0.610 + wave - 0.022 * u
        y_out_b = -0.640 + wave - 0.022 * u
        y_in_t = -0.608 - wave * 0.45
        y_out_t = -0.638 - wave * 0.45
        z_bot = 2.74 - 0.12 * u - 0.055 * math.sin(u * math.pi)
        z_top = 4.78 - 0.04 * u - 0.035 * math.sin(u * math.pi)
        tarp_max_y = max(tarp_max_y, y_in_b, y_in_t)
        tarp_y_in_by_k[k] = (x, y_in_b, y_in_t, z_bot, z_top)
        tarp_rings.append([
            (x, y_out_b, z_bot), (x, y_in_b, z_bot),
            (x, y_in_t, z_top), (x, y_out_t, z_top),
        ])
    assert tarp_max_y <= -0.560, f"Bamboo tarp too close to diagonal braces: tarp_max_y={tarp_max_y:.3f} > -0.560!"
    b.add_loft(tarp_rings, uv_cobalt, smooth=True, bevel_w=0.0)
    for k in (0, 4, 8):
        tx, yin_b, yin_t, zb, zt = tarp_y_in_by_k[k]
        for tz in (3.20, min(4.72, zt - 0.03)):
            t_frac = max(0.0, min(1.0, (tz - zb) / max(zt - zb, 0.1)))
            y_target = yin_b * (1.0 - t_frac) + yin_t * t_frac + 0.002
            b.add_tube([(tx, -0.47, tz), (tx, y_target, tz)], radius=0.009, segs=4, uv_rect=mr["galvanized_steel"])

    ob = b.to_object("SM_Prop_BambooScaffolding_4m_V3", [m_micro])
    return _save_single(ob, "SM_Prop_BambooScaffolding_4m_V3", tier="TRIM")


def build_rooftop_water_tank_tripod_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    for k in range(4):
        a = math.pi * 0.25 + k * math.pi * 0.5
        ca, sa = math.cos(a), math.sin(a)
        b.add_tube([(ca * 0.72, sa * 0.72, 0.0), (ca * 0.58, sa * 0.58, 1.12)], radius=0.036, segs=8, uv_rect=mr["galvanized_steel"], grime=0.9)
    ring_pts = [(0.58 * math.cos(2 * math.pi * k / 12), 0.58 * math.sin(2 * math.pi * k / 12), 1.08) for k in range(12)]
    b.add_tube(ring_pts, radius=0.034, segs=8, uv_rect=mr["galvanized_steel"], closed_loop=True)
    tank_p = [
        (0.0, 1.08), (0.62, 1.08), (0.64, 1.14), (0.64, 1.56), (0.66, 1.59), (0.64, 1.62),
        (0.64, 2.02), (0.66, 2.05), (0.64, 2.08), (0.64, 2.40), (0.50, 2.52), (0.22, 2.58),
        (0.22, 2.64), (0.0, 2.64),
    ]
    b.add_lathe(tank_p, segs=20, center_xy=(0.0, 0.0), uv_rect=mr["brushed_stainless"], smooth=True)
    b.add_tube([(0.44, 0.0, 1.12), (0.44, 0.0, 0.0)], radius=0.032, segs=8, uv_rect=mr["plastic_royal_blue"], grime=0.6)

    ob = b.to_object("SM_Prop_RooftopWaterTank_Tripod_V3", [m_micro])
    return _save_single(ob, "SM_Prop_RooftopWaterTank_Tripod_V3", apply_bevel=False, tier="NONE")


def build_rooftop_hdpe_drums_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    drum_p = [(0.0, 0.0), (0.28, 0.0), (0.29, 0.04), (0.29, 0.28), (0.305, 0.30), (0.29, 0.32),
              (0.29, 0.58), (0.305, 0.60), (0.29, 0.62), (0.29, 0.86), (0.26, 0.90), (0.0, 0.90)]
    b.add_lathe(drum_p, segs=20, center_xy=(-0.34, -0.14), uv_rect=mr["plastic_royal_blue"], grime=0.8)
    b.add_lathe(drum_p, segs=20, center_xy=(0.30, -0.06), uv_rect=mr["plastic_royal_blue"], grime=0.8)
    b.add_lathe(drum_p, segs=20, center_xy=(0.02, 0.44), uv_rect=mr["plastic_golden_yellow"], grime=0.8)

    ob = b.to_object("SM_Prop_RooftopHDPE_Drums_V3", [m_micro])
    return _save_single(ob, "SM_Prop_RooftopHDPE_Drums_V3", apply_bevel=False, tier="NONE")


def build_typhoon_ballast_kit_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    m_chb = mats["tile_chb"]
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    for tx, ty, tz in ((-0.65, -0.12, 0.115), (0.08, 0.18, 0.115), (0.14, 0.22, 0.345)):
        prof = [
            (0.21, tz - 0.110), (0.28, tz - 0.115), (0.34, tz - 0.095), (0.36, tz - 0.05),
            (0.365, tz), (0.36, tz + 0.05), (0.34, tz + 0.095), (0.28, tz + 0.115),
            (0.21, tz + 0.110), (0.21, tz - 0.110),
        ]
        b.add_lathe(prof, segs=24, center_xy=(tx, ty), uv_rect=mr["cast_iron_tire_rubber"], mat_idx=0, smooth=True, axis="Z")
    for bx, by, rot_d in ((0.68, -0.18, 12.0), (0.76, 0.14, -18.0), (-0.18, -0.42, 4.0), (-0.72, 0.38, 32.0)):
        b.add_box(bx - 0.20, bx + 0.20, by - 0.08, by + 0.08, 0.0, 0.20, (0, 0, 1, 1), mat_idx=1,
                  rot_euler=Euler((0, 0, math.radians(rot_d)), "XYZ"), world_tile=True, tile_scale=1.6, bevel_w=0.80)

    ob = b.to_object("SM_Prop_TyphoonBallast_Kit_V3", [m_micro, m_chb])
    return _save_single(ob, "SM_Prop_TyphoonBallast_Kit_V3", allow_open=True, apply_bevel=False, tier="NONE")


def build_chb_pallet_0p85m_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_chb = mats["tile_chb"]
    m_micro = mats["microprops"]
    mr = _mr(uvc)
    b = HeroMeshBuilder(tile_width=1.6)

    for sx in (-0.54, 0.0, 0.54):
        b.add_box(sx - 0.06, sx + 0.06, -0.46, 0.46, 0.0, 0.09, mr["crate_wood_1896"], mat_idx=1, grime=1.0, bevel_w=0.45)
    b.add_box(-0.62, 0.62, -0.48, 0.48, 0.09, 0.13, mr["crate_wood_1896"], mat_idx=1, grime=0.8, bevel_w=0.35)
    b.add_box(-0.58, 0.58, -0.44, 0.44, 0.13, 0.65, (0, 0, 1, 1), mat_idx=0, grime=0.8, world_tile=True, tile_scale=1.6, bevel_w=0.95)
    b.add_box(-0.56, 0.24, -0.42, 0.40, 0.65, 0.850, (0, 0, 1, 1), mat_idx=0, grime=0.2, world_tile=True, tile_scale=1.6, bevel_w=0.95)

    ob = b.to_object("SM_Prop_CHB_Pallet_0p85m_V3", [m_chb, m_micro])
    ucx = add_ucx_box("SM_Prop_CHB_Pallet_0p85m_V3", 1, -0.62, 0.62, -0.48, 0.48, 0.0, 0.85)
    rep = _save_single(ob, "SM_Prop_CHB_Pallet_0p85m_V3", [ucx], tier="HERO")
    assert rep["dims_xyz"][2] <= 0.855
    return rep


def build_crooked_pvc_downspout_v3(uvc):
    """V5 P1 FIX (#193 P-14): Lower spout elbow drops cleanly into a grounded concrete splash-block at Z=0.000m (ZERO 6.5cm float!)."""
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    pvc_pts = [
        (0.0, 0.0, 5.40), (0.0, -0.14, 5.20), (0.0, -0.14, 3.10),
        (0.24, -0.14, 2.84), (0.24, -0.14, 0.24), (0.24, -0.34, 0.068),
    ]
    b.add_tube(pvc_pts, radius=0.056, segs=12, uv_rect=mr["plastic_royal_blue"], grime=0.8)
    # Grounded concrete street gutter splash-block seated dead-flush at Z=0.000m!
    b.add_box(0.08, 0.40, -0.56, -0.06, 0.000, 0.058, mr["meralco_concrete"], grime=1.0, bevel_w=0.45)
    for sx in (0.08, 0.34):
        b.add_box(sx, sx + 0.06, -0.54, -0.08, 0.052, 0.092, mr["meralco_concrete"], grime=1.0, bevel_w=0.25)
    for cz in (1.1, 2.4, 4.1):
        px = 0.24 if cz < 2.9 else 0.0
        b.add_box(px - 0.08, px + 0.08, -0.21, 0.0, cz - 0.025, cz + 0.025, mr["galvanized_steel"], bevel_w=0.0)
    for ex in (-0.28, -0.20):
        b.add_tube([(ex, -0.04, 0.00), (ex, -0.04, 4.85)], radius=0.018, segs=8, uv_rect=mr["galvanized_steel"])
    b.add_box(-0.42, -0.10, -0.16, 0.0, 1.48, 1.92, mr["galvanized_steel"], bevel_w=0.60)
    b.add_lathe([(0.0, -0.16), (0.095, -0.16), (0.090, -0.25), (0.0, -0.26)],
                segs=16, center_xy=(-0.26, 1.70), uv_rect=mr["amber_capiz_glass"], axis="Y")

    ob = b.to_object("SM_Prop_CrookedPVC_Downspout_V3", [m_micro])
    rep = _save_single(ob, "SM_Prop_CrookedPVC_Downspout_V3", tier="TRIM")
    assert abs(rep["z_min_max"][0]) <= 0.005, f"Downspout still floats at z={rep['z_min_max'][0]}!"
    return rep


def build_rooftop_antenna_dish_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    b.add_tube([(0.0, 0.0, 0.0), (0.0, 0.0, 2.65)], radius=0.024, segs=10, uv_rect=mr["galvanized_steel"])
    b.add_tube([(0.0, -0.58, 2.52), (0.0, 0.58, 2.68)], radius=0.016, segs=8, uv_rect=mr["brushed_stainless"])
    for dy, span in ((-0.46, 0.42), (-0.16, 0.36), (0.16, 0.32), (0.44, 0.26)):
        b.add_tube([(-span, dy, 2.60 + dy * 0.14), (span, dy, 2.60 + dy * 0.14)],
                   radius=0.013, segs=6, uv_rect=mr["brushed_stainless"])
    dish_p = [(0.0, -0.02), (0.18, 0.0), (0.36, 0.06), (0.42, 0.12), (0.39, 0.14), (0.16, 0.04), (0.0, 0.02)]
    b.add_lathe(dish_p, segs=16, center_xy=(0.0, 1.25), uv_rect=mr["window_ac_housing"], axis="Y")
    b.add_tube([(0.0, 0.04, 1.25), (0.0, 0.42, 1.32)], radius=0.018, segs=8, uv_rect=mr["galvanized_steel"])

    ob = b.to_object("SM_Prop_RooftopAntenna_Dish_V3", [m_micro])
    return _save_single(ob, "SM_Prop_RooftopAntenna_Dish_V3", apply_bevel=False, tier="NONE")


# =============================================================================
# 11-18. REFRESHED MANILA STREET PROPS
# =============================================================================
def build_refreshed_street_props_v3(uvc):
    mr = _mr(uvc)
    tb2026 = _tb2026(uvc)
    reports = []

    # 11. SM_Prop_MeralcoPole_10m_V3 (V6.2 Manila 1.5-2.2 deg Cross-Arm Lean, Canted Transformer Bracket & Chipped Base!)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    # Chipped poured concrete sidewalk protection collar at pole base (`Z = 0.0..0.34m`)
    b.add_chipped_masonry_box(-0.26, 0.25, -0.25, 0.26, 0.00, 0.34, ch=0.06, corner_chips={0: (0.06, "top")},
                              uv_rect=mr["meralco_concrete"], mat_idx=0, grime=1.0, bevel_w=0.35)
    b.add_lathe([(0.0, 0.0), (0.21, 0.0), (0.13, 10.0), (0.0, 10.0)], segs=8, center_xy=(0.0, 0.0),
                uv_rect=mr["meralco_concrete"], mat_idx=0, grime=1.0, smooth=False, bevel_w=0.60)
    # Compact 0.62m Manila hazard bumper wrap
    b.add_lathe([(0.205, 0.90), (0.205, 1.52), (0.195, 1.52), (0.195, 0.90)], segs=8, center_xy=(0.0, 0.0),
                uv_rect=tb2026["curb_yb"], mat_idx=1, smooth=False, bevel_w=0.0)
    # Twin galvanized cross-arms w/ authentic 1.6-2.1 deg Manila sag/lean + diagonal steel V-braces + 1 slightly crooked insulator!
    for ai, (cz, roll_d, yaw_d, l_span, r_span) in enumerate(((8.35, 1.9, 2.4, -1.24, 1.14), (9.25, -1.6, -1.8, -1.14, 1.22))):
        arm_rot = Euler((0.0, math.radians(roll_d), math.radians(yaw_d)), "XYZ")
        piv_a = (0.0, 0.0, cz + 0.065)
        b.add_box(l_span, r_span, -0.07, 0.07, cz, cz + 0.13, mr["galvanized_steel"], mat_idx=0,
                  rot_euler=arm_rot, pivot=piv_a, bevel_w=0.50)
        # Diagonal galvanized steel V-braces anchoring cross-arm back to concrete shaft
        rm_a = arm_rot.to_matrix()
        for bx_s in (-0.68, 0.68):
            p_arm = Vector(piv_a) + rm_a @ Vector((bx_s, 0.0, -0.04))
            b.add_tube([(0.0, 0.0, cz - 0.56), tuple(p_arm)], radius=0.018, segs=6, uv_rect=mr["galvanized_steel"], mat_idx=0)
        for ii, ix in enumerate((-1.02, -0.48, 0.54, 1.04)):
            p_ins = Vector(piv_a) + rm_a @ Vector((ix, 0.0, 0.06))
            inf = b.add_lathe([(0.0, p_ins.z), (0.055, p_ins.z + 0.03), (0.045, p_ins.z + 0.16), (0.0, p_ins.z + 0.18)],
                              segs=12, center_xy=(p_ins.x, p_ins.y), uv_rect=mr["porcelain_transformer"], mat_idx=0)
            if ai == 0 and ii == 3:
                rm_i = Euler((math.radians(3.5), math.radians(-2.8), 0.0), "XYZ").to_matrix()
                for v in {v for f in inf for v in f.verts}:
                    v.co = p_ins + rm_i @ (v.co - p_ins)
    # Canted transformer drum (`2.1 deg` realistic outward weight sag) + heavy steel bracket & lower diagonal strut!
    tf_rot = Euler((math.radians(2.1), math.radians(-0.8), 0.0), "XYZ")
    tf_piv = (0.0, -0.18, 7.45)
    tf_f = b.add_lathe([(0.0, 6.95), (0.29, 6.95), (0.29, 7.92), (0.0, 7.92)], segs=16, center_xy=(0.0, -0.44),
                       uv_rect=mr["porcelain_transformer"], mat_idx=0)
    rm_tf = tf_rot.to_matrix()
    for v in {v for f in tf_f for v in f.verts}:
        v.co = Vector(tf_piv) + rm_tf @ (v.co - Vector(tf_piv))
    b.add_box(-0.10, 0.10, -0.32, -0.12, 7.06, 7.82, mr["galvanized_steel"], mat_idx=0, rot_euler=tf_rot, pivot=tf_piv, bevel_w=0.0)
    b.add_tube([(0.0, -0.15, 6.52), (0.0, -0.42, 6.96)], radius=0.022, segs=6, uv_rect=mr["galvanized_steel"], mat_idx=0)
    # Fiber cable coil strapped flush to pole shaft w/ subtly crooked (2.1 deg) mounting plate!
    coil_rot = Euler((0.0, math.radians(2.1), 0.0), "XYZ")
    coil_piv = (0.0, -0.17, 4.35)
    coil = [tuple(Vector(coil_piv) + coil_rot.to_matrix() @ Vector((0.11 * math.cos(2 * math.pi * k / 14), -0.025, 0.12 * math.sin(2 * math.pi * k / 14))))
            for k in range(14)]
    b.add_tube(coil, radius=0.019, segs=8, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=0, closed_loop=True)
    b.add_box(-0.14, 0.14, -0.20, -0.13, 4.20, 4.50, mr["galvanized_steel"], mat_idx=0, rot_euler=coil_rot, pivot=coil_piv, bevel_w=0.0)
    for clamp_z in (4.24, 4.46):
        b.add_lathe([(0.165, clamp_z - 0.022), (0.192, clamp_z - 0.022), (0.192, clamp_z + 0.022), (0.165, clamp_z + 0.022)],
                    segs=8, center_xy=(0.0, 0.0), uv_rect=mr["galvanized_steel"], mat_idx=0, smooth=False)
    ob = b.to_object("SM_Prop_MeralcoPole_10m_V3", [mats["microprops"], mats["trim_2026"]])
    ucx = add_ucx_box("SM_Prop_MeralcoPole_10m_V3", 1, -0.22, 0.22, -0.22, 0.22, 0.0, 10.0)
    reports.append(_save_single(ob, "SM_Prop_MeralcoPole_10m_V3", [ucx], tier="TRIM"))

    # 12. SM_Prop_MeralcoCableSpan_12m_V3
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    for xo, zo, sag, rad in ((-0.45, 0.22, 0.58, 0.022), (-0.12, 0.06, 0.72, 0.024),
                             (0.18, -0.05, 0.65, 0.020), (0.48, 0.16, 0.54, 0.019)):
        pts = [(xo, -6.0 + 12.0 * (i / 12.0), zo - sag * math.sin(math.pi * i / 12.0)) for i in range(13)]
        b.add_tube(pts, radius=rad, segs=8, uv_rect=mr["cast_iron_tire_rubber"])
    ob = b.to_object("SM_Prop_MeralcoCableSpan_12m_V3", [mats["microprops"]])
    reports.append(_save_single(ob, "SM_Prop_MeralcoCableSpan_12m_V3", apply_bevel=False, tier="NONE"))

    # 13. SM_Prop_HeritageLamp_1896_V3 (V6.2 Subtle 1.35 deg Colonial Age Lean, Scroll Brace, Canted Lantern & Chipped Base!)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    # Slightly chipped cast-iron/stone octagonal plinth base (`Z = 0.00..0.36m`)
    b.add_chipped_masonry_box(-0.24, 0.24, -0.24, 0.24, 0.00, 0.34, ch=0.08, corner_chips={1: (0.055, "top")},
                              uv_rect=mr["cast_iron_tire_rubber"], mat_idx=0, grime=0.9, bevel_w=0.0)
    post_p = [(0.0, 0.30), (0.21, 0.30), (0.14, 0.68), (0.095, 0.90),
              (0.068, 3.40), (0.115, 3.50), (0.075, 3.60), (0.0, 3.60)]
    pf = b.add_lathe(post_p, segs=16, center_xy=(0.0, 0.0), uv_rect=mr["cast_iron_tire_rubber"], grime=0.8)
    # Apply subtle 1.35 deg streetward vintage age lean above the base plinth (`Z >= 0.35m`)
    rm_lp = Euler((math.radians(1.35), math.radians(-0.65), 0.0), "XYZ").to_matrix()
    piv_lp = Vector((0.0, 0.0, 0.32))
    for v in {v for f in pf for v in f.verts}:
        if v.co.z > 0.34:
            v.co = piv_lp + rm_lp @ (v.co - piv_lp)
    def _lp(p):
        return tuple(piv_lp + rm_lp @ (Vector(p) - piv_lp))
    b.add_tube([_lp((0.0, 0.0, 3.55)), _lp((0.0, -0.18, 3.70)), _lp((0.0, -0.38, 3.82)),
                _lp((0.0, -0.55, 3.80)), _lp((0.0, -0.62, 3.66))],
               radius=0.025, segs=12, uv_rect=mr["cast_iron_tire_rubber"])
    # Hand-forged wrought-iron S-scroll under-brace anchoring swan neck back to post
    b.add_tube([_lp((0.0, -0.04, 3.12)), _lp((0.0, -0.22, 3.30)), _lp((0.0, -0.34, 3.62)), _lp((0.0, -0.44, 3.79))],
               radius=0.014, segs=8, uv_rect=mr["cast_iron_tire_rubber"])
    # Subtly canted (2.2 deg) hanging colonial amber capiz lantern head!
    lan_piv = Vector(_lp((0.0, -0.62, 3.66)))
    rm_lan = Euler((math.radians(-1.4), math.radians(2.2), 0.0), "XYZ").to_matrix()
    lf1 = b.add_lathe([(0.0, 3.16), (0.11, 3.24), (0.175, 3.54), (0.0, 3.56)],
                      segs=8, center_xy=(0.0, -0.62), uv_rect=mr["amber_capiz_glass"], smooth=False)
    lf2 = b.add_lathe([(0.0, 3.54), (0.215, 3.56), (0.12, 3.70), (0.0, 3.78)],
                      segs=8, center_xy=(0.0, -0.62), uv_rect=mr["aged_brass"], smooth=False)
    for v in {v for f in (lf1 + lf2) for v in f.verts}:
        p_tr = piv_lp + rm_lp @ (v.co - piv_lp)
        v.co = lan_piv + rm_lan @ (p_tr - lan_piv)
    ob = b.to_object("SM_Prop_HeritageLamp_1896_V3", [mats["microprops"]])
    ucx = add_ucx_box("SM_Prop_HeritageLamp_1896_V3", 1, -0.22, 0.22, -0.22, 0.22, 0.0, 3.80)
    reports.append(_save_single(ob, "SM_Prop_HeritageLamp_1896_V3", [ucx], apply_bevel=False, tier="NONE"))

    # 14. SM_Prop_CapizFarol_Hanging_V3
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    b.add_tube([(0.0, 0.0, 0.72), (0.0, 0.0, 0.42)], radius=0.015, segs=8, uv_rect=mr["cast_iron_tire_rubber"])
    b.add_lathe([(0.0, 0.04), (0.16, 0.14), (0.20, 0.36), (0.0, 0.38)], segs=8, center_xy=(0.0, 0.0),
                uv_rect=mr["amber_capiz_glass"], smooth=False)
    b.add_lathe([(0.0, 0.36), (0.24, 0.38), (0.14, 0.48), (0.0, 0.54)], segs=8, center_xy=(0.0, 0.0),
                uv_rect=mr["aged_brass"], smooth=False)
    ob = b.to_object("SM_Prop_CapizFarol_Hanging_V3", [mats["microprops"]])
    reports.append(_save_single(ob, "SM_Prop_CapizFarol_Hanging_V3", apply_bevel=False, tier="NONE"))

    # 15. SM_Prop_SodaCrateStack_V3 (V6.2 Skewed Sari-Sari Crate Stack + Varied Leaning Soda Bottles!)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    crate_stack = [
        (0.00,  0.000,  0.000, mr["plastic_crimson"],    3.5, 0.0),
        (0.28, -0.028,  0.022, mr["plastic_royal_blue"], -9.5, 0.0),
        (0.56,  0.032, -0.018, mr["plastic_crimson"],   11.2, 1.5),
    ]
    for ci, (z0, ox, oy, col, yaw, tilt) in enumerate(crate_stack):
        rot = Euler((math.radians(tilt * 0.5), math.radians(tilt), math.radians(yaw)), "XYZ")
        piv = (ox, oy, z0)
        b.add_box(ox - 0.22, ox + 0.22, oy - 0.17, oy + 0.17, z0, z0 + 0.24, col, grime=0.6 if ci == 0 else 0.0,
                  rot_euler=rot, pivot=piv, bevel_w=0.60)
        b.add_box(ox - 0.23, ox + 0.23, oy - 0.18, oy + 0.18, z0 + 0.24, z0 + 0.28, col, rot_euler=rot, pivot=piv, bevel_w=0.40)
        if ci == 2:
            b.add_box(ox - 0.19, ox + 0.19, oy - 0.14, oy + 0.14, z0 + 0.23, z0 + 0.25, mr["cast_iron_tire_rubber"],
                      rot_euler=rot, pivot=piv, bevel_w=0.0)
            rm_c = rot.to_matrix()
            # 5 varied glass soda bottles (1 missing slot for authentic lived-in sari-sari asymmetry!)
            for bi, (bx, by, h_ex) in enumerate(((-0.12, -0.06, 0.00), (0.00, -0.06, 0.025), (0.12, -0.06, -0.01),
                                                  (-0.12,  0.06, 0.015), (0.12,  0.06, 0.03))):
                bp = Vector(piv) + rm_c @ Vector((bx, by, 0.24))
                bf = b.add_lathe([(0.0, bp.z), (0.026, bp.z), (0.024, bp.z + 0.06 + h_ex * 0.4),
                                  (0.013, bp.z + 0.11 + h_ex), (0.014, bp.z + 0.13 + h_ex), (0.0, bp.z + 0.13 + h_ex)],
                                 segs=8, center_xy=(bp.x, bp.y), uv_rect=mr["amber_capiz_glass"])
                if bi in (1, 4):
                    rm_bt = Euler((math.radians(3.5 if bi == 1 else -4.0), math.radians(2.5), 0.0), "XYZ").to_matrix()
                    for v in {v for f in bf for v in f.verts}:
                        v.co = bp + rm_bt @ (v.co - bp)
    # Adjacent yellow crate skewed -14.5 deg & slightly offset!
    y_rot = Euler((0.0, 0.0, math.radians(-14.5)), "XYZ")
    y_piv = (0.50, -0.02, 0.0)
    b.add_box(0.28, 0.72, -0.19, 0.15, 0.0, 0.28, mr["plastic_golden_yellow"], grime=0.7, rot_euler=y_rot, pivot=y_piv, bevel_w=0.65)
    b.add_box(0.27, 0.73, -0.20, 0.16, 0.24, 0.285, mr["plastic_golden_yellow"], rot_euler=y_rot, pivot=y_piv, bevel_w=0.35)
    ob = b.to_object("SM_Prop_SodaCrateStack_V3", [mats["microprops"]])
    reports.append(_save_single(ob, "SM_Prop_SodaCrateStack_V3", tier="TRIM"))

    # 16. SM_Prop_WindowAC_Caged_V3
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    b.add_box(-0.34, 0.34, -0.26, 0.26, 0.04, 0.44, mr["window_ac_housing"], bevel_w=0.75)
    b.add_box(-0.38, 0.38, -0.30, 0.30, 0.0, 0.05, mr["galvanized_steel"], bevel_w=0.35)
    for cx in (-0.38, -0.13, 0.13, 0.38):
        b.add_tube([(cx, -0.30, 0.03), (cx, -0.30, 0.48)], radius=0.015, segs=8, uv_rect=mr["galvanized_steel"])
    b.add_tube([(-0.38, -0.30, 0.48), (0.38, -0.30, 0.48)], radius=0.016, segs=8, uv_rect=mr["galvanized_steel"])
    ob = b.to_object("SM_Prop_WindowAC_Caged_V3", [mats["microprops"]])
    reports.append(_save_single(ob, "SM_Prop_WindowAC_Caged_V3", tier="TRIM"))

    # 17. SM_Prop_TrapalCanopy_Blue_V3 (V6.2 Asymmetrically Sagging Tarp Hem, Leaning GI Post, Excess Pipe Tail & Chipped Shoe!)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    uv_cobalt = (0.762, 0.580, 0.988, 0.740)
    # 4 stitched cobalt trapal panels w/ asymmetric rain-pocket droop (deepest in bay 1, right front corner 6.5cm lower!)
    bay_sags = (0.042, 0.088, 0.062, 0.048)
    def _front_z(x):
        u = (x + 1.60) / 3.20
        return 2.575 - 0.068 * u - 0.028 * math.sin(u * 2.5 * math.pi)
    for pi in range(4):
        xa = -1.60 + pi * 0.80
        xb = xa + 0.80
        xm = 0.5 * (xa + xb)
        bs = bay_sags[pi]
        p_rings = []
        for vy, t_y, sag_m in ((0.0, 0.0, 0.0), (-0.68, 0.33, -bs * 1.05), (-1.36, 0.67, -bs * 0.90), (-2.06, 1.0, -bs * 0.35)):
            za = 3.05 * (1.0 - t_y) + _front_z(xa) * t_y
            zm = 3.05 * (1.0 - t_y) + _front_z(xm) * t_y + sag_m
            zb = 3.05 * (1.0 - t_y) + _front_z(xb) * t_y
            p_rings.append([
                (xa, vy, za), (xm, vy, zm), (xb, vy, zb),
                (xb, vy, zb + 0.042), (xm, vy, zm + 0.042), (xa, vy, za + 0.042),
            ])
        b.add_loft(p_rings, uv_cobalt, smooth=True, bevel_w=0.0)
    # Heavy wall-mounted galvanized ledger bar + slightly canted front header bar w/ excess +14cm protruding right pipe tail!
    b.add_box(-1.62, 1.66, -0.05, 0.00, 3.00, 3.10, mr["galvanized_steel"], bevel_w=0.0)
    b.add_tube([(-1.60, -1.98, _front_z(-1.60)), (1.74, -1.98, _front_z(1.60) - 0.005)],
               radius=0.024, segs=10, uv_rect=mr["galvanized_steel"])
    for rx in (-1.54, -0.80, 0.0, 0.80, 1.54):
        b.add_tube([(rx, -0.02, 3.03), (rx, -1.98, _front_z(rx))], radius=0.018, segs=8, uv_rect=mr["galvanized_steel"])
    # Wall diagonal knee-brace brackets + twin grounded GI front support posts (right post leans 1.8 deg into oversized chipped concrete shoe!)
    for sx, lean_x, shoe_w, has_chip in ((-1.52, -0.015, 0.09, False), (1.52, 0.075, 0.125, True)):
        zt_s = _front_z(sx)
        b.add_tube([(sx, -0.02, 2.22), (sx, -1.10, 0.5 * (3.03 + zt_s))], radius=0.020, segs=8, uv_rect=mr["galvanized_steel"])
        b.add_tube([(sx + lean_x, -1.96, 0.00), (sx, -1.96, zt_s + 0.02)], radius=0.026, segs=10, uv_rect=mr["galvanized_steel"], grime=0.8)
        b.add_chipped_masonry_box(sx + lean_x - shoe_w, sx + lean_x + shoe_w, -1.96 - shoe_w, -1.96 + shoe_w,
                                  0.000, 0.14 + (0.03 if has_chip else 0.0), ch=0.02,
                                  corner_chips=({0: (0.045, "top")} if has_chip else {}),
                                  uv_rect=mr["meralco_concrete"], grime=1.0, bevel_w=0.0)
    ob = b.to_object("SM_Prop_TrapalCanopy_Blue_V3", [mats["microprops"]])
    rep_trapal = _save_single(ob, "SM_Prop_TrapalCanopy_Blue_V3", apply_bevel=False, tier="NONE")
    assert abs(rep_trapal["z_min_max"][0]) <= 0.005, f"TrapalCanopy not grounded at Z=0: {rep_trapal['z_min_max']}"
    reports.append(rep_trapal)

    # 18. SM_Prop_MonoblocStack_V3
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    for si in range(4):
        sz = si * 0.14
        col = mr["plastic_crimson"] if si % 2 == 0 else mr["plastic_royal_blue"]
        b.add_box(-0.22, 0.22, -0.22, 0.22, sz + 0.42, sz + 0.47, col, bevel_w=0.40)
        b.add_box(-0.22, 0.22, 0.17, 0.23, sz + 0.46, sz + 0.84, col, bevel_w=0.40)
        for lx in (-0.20, 0.20):
            for ly in (-0.20, 0.20):
                b.add_tube([(lx, ly, sz), (lx, ly, sz + 0.44)], radius=0.018, segs=6, uv_rect=col)
    ob = b.to_object("SM_Prop_MonoblocStack_V3", [mats["microprops"]])
    reports.append(_save_single(ob, "SM_Prop_MonoblocStack_V3", tier="TRIM"))

    return reports


# =============================================================================
# 19. SM_Prop_SignBoard_3D_Kit_V3 (ALL 14 EXACT 1:1 0.00%-ERROR SIGNS — tier='NONE'!)
# =============================================================================
def build_signboard_3d_kit_v3(uvc, sign_spec):
    reset_scene()
    mats = get_standard_v3_materials()
    m_sign = mats["signage_v3"]
    m_micro = mats["microprops"]
    m_trim1896 = mats["trim_1896"]
    m_raw_conc = mats["tile_raw_concrete"]
    mr = _mr(uvc)
    tb18 = _tb1896(uvc)
    uv_rects = uvc["T_BRANCH_Signage_Master_V3"]["uv_rects_u0_v0_u1_v1"]

    objs = []
    reps = []

    def make_sign_obj(obj_name, slot_key, w_m, h_m, d_m, style="bolted_tin", double_sided=False):
        uv_r = tuple(uv_rects[slot_key])
        err_pct = assert_sign_aspect_ratio(obj_name, w_m, h_m, uv_r, tol=0.015)

        b = HeroMeshBuilder()
        hw, hh, hd = w_m * 0.5, h_m * 0.5, max(0.012, d_m * 0.5)

        if style == "street_pole":
            # V6.2 Chipped concrete footing + subtle 1.4 deg Manila pole lean + 1.9 deg crooked bolted tin sign!
            b.add_chipped_masonry_box(-0.15, 0.15, -0.15, 0.15, 0.00, 0.22, ch=0.04, corner_chips={0: (0.04, "top")},
                                      uv_rect=(0, 0, 1, 1), mat_idx=3, grime=1.0, world_tile=True, tile_scale=2.0, bevel_w=0.0)
            b.add_tube([(0.0, 0.0, 0.18), (0.058, -0.024, 2.50)], radius=0.038, segs=12,
                       uv_rect=mr["galvanized_steel"], mat_idx=1, grime=0.6)
            zc = 2.15
            px_s, py_s = 0.050, -0.020
            s_rot = Euler((0.0, math.radians(-1.9), math.radians(1.2)), "XYZ")
            rm_s = s_rot.to_matrix()
            piv_s = Vector((px_s, py_s, zc))
            b.add_box(px_s - hw, px_s + hw, py_s - 0.056, py_s - 0.040, zc - hh, zc + hh,
                      mr["galvanized_steel"], mat_idx=1, rot_euler=s_rot, pivot=tuple(piv_s), bevel_w=0.0)
            q_pts = [tuple(piv_s + rm_s @ Vector((dx, -0.059, dz)))
                     for dx, dz in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
            b.add_quad_card(q_pts, uv_r, mat_idx=0, smooth=False)
            for cz in (zc - hh * 0.55, zc + hh * 0.55):
                b.add_box(px_s - 0.07, px_s + 0.07, py_s - 0.042, py_s + 0.048, cz - 0.025, cz + 0.025,
                          mr["cast_iron_tire_rubber"], mat_idx=1, rot_euler=s_rot, pivot=tuple(piv_s), bevel_w=0.0)
        elif style == "hanging_blade":
            # V6.2 Subtly crooked hanging colonial blade sign (`2.3 deg` chain/board hang + hand-forged scroll brace!)
            b.add_box(-0.045, 0.045, -0.08, 0.08, -0.48, 0.62, mr["cast_iron_tire_rubber"], mat_idx=1, bevel_w=0.0)
            b.add_tube([(0.0, 0.0, 0.44), (w_m + 0.22, 0.0, 0.425)], radius=0.024, segs=10, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1)
            b.add_tube([(0.02, 0.0, -0.40), (0.36, 0.0, 0.04), (0.76, 0.0, 0.43)],
                       radius=0.017, segs=8, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1)
            b.add_tube([(0.02, 0.0, 0.56), (0.28, 0.0, 0.59), (0.56, 0.0, 0.44)],
                       radius=0.014, segs=8, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1)
            cx = 0.12 + hw
            bl_rot = Euler((0.0, math.radians(2.3), math.radians(-1.2)), "XYZ")
            rm_bl = bl_rot.to_matrix()
            piv_bl = Vector((cx, 0.0, 0.43))
            for rx, r_rad in ((cx - hw * 0.65, 0.013), (cx + hw * 0.65, 0.011)):
                p_bot = piv_bl + rm_bl @ Vector((rx - cx, 0.0, hh + 0.02 - 0.43))
                b.add_tube([(rx, 0.0, 0.43), tuple(p_bot)], radius=r_rad, segs=8, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1)
            b.add_box(cx - hw, cx + hw, -0.016, 0.016, -hh, hh, mr["cast_iron_tire_rubber"], mat_idx=1,
                      rot_euler=bl_rot, pivot=tuple(piv_bl), bevel_w=0.0)
            q_f = [tuple(piv_bl + rm_bl @ Vector((dx, -0.019, dz - 0.43)))
                   for dx, dz in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
            q_b = [tuple(piv_bl + rm_bl @ Vector((dx,  0.019, dz - 0.43)))
                   for dx, dz in ((hw, -hh), (-hw, -hh), (-hw, hh), (hw, hh))]
            b.add_quad_card(q_f, uv_r, mat_idx=0, smooth=False)
            b.add_quad_card(q_b, uv_r, mat_idx=0, smooth=False)
        else:
            # Subtle hand-mounted cant (`0.9-1.2 deg`) preserving EXACT rigid 1:1 quad dimensions & 0.00% AR error!
            cant_d = 1.1 if style == "lrt_suspended" else (-0.9 if style == "carved_narra" else (1.0 if style == "bolted_tin" else 0.0))
            sg_rot = Euler((0.0, math.radians(cant_d), 0.0), "XYZ") if abs(cant_d) > 0.05 else None
            rm_sg = sg_rot.to_matrix() if sg_rot else None
            if style == "carved_narra":
                b.add_box(-hw - 0.055, hw + 0.048, -hd, hd, -hh - 0.045, hh + 0.045, tb18["narra"], mat_idx=2, rot_euler=sg_rot, bevel_w=0.0)
                b.add_box(-hw - 0.105, hw + 0.072, -hd - 0.022, hd, hh + 0.02, hh + 0.072, tb18["moldura_zocalo"], mat_idx=2, rot_euler=sg_rot, bevel_w=0.0)
            elif style == "lrt_suspended":
                b.add_box(-hw - 0.04, hw + 0.04, -hd, hd, -hh - 0.03, hh + 0.03, mr["galvanized_steel"], mat_idx=1, rot_euler=sg_rot, bevel_w=0.0)
                for ti_r, tx in enumerate((-hw * 0.72, hw * 0.72)):
                    b.add_tube([(tx, 0.0, hh + 0.01), (tx + (0.02 if ti_r == 0 else -0.01), 0.0, hh + 0.85)],
                               radius=(0.026 if ti_r == 0 else 0.020), segs=8, uv_rect=mr["galvanized_steel"], mat_idx=1)
            elif style == "concrete_recess":
                b.add_box(-hw - 0.045, hw + 0.038, -hd, hd, -hh - 0.03, hh + 0.035, (0, 0, 1, 1), mat_idx=3,
                          world_tile=True, tile_scale=2.0, bevel_w=0.0)
            else:
                b.add_box(-hw - 0.012, hw + 0.008, -hd, hd, -hh, hh, mr["galvanized_steel"], mat_idx=1, rot_euler=sg_rot, bevel_w=0.0)
                for bx in (-hw + 0.05, hw - 0.05):
                    for bz in (-hh + 0.05, hh - 0.05):
                        b.add_box(bx - 0.012, bx + 0.012, -hd - 0.008, -hd + 0.002, bz - 0.012, bz + 0.012,
                                  mr["cast_iron_tire_rubber"], mat_idx=1, rot_euler=sg_rot, bevel_w=0.0)
            qf = [(-hw, -hd - 0.003, -hh), (hw, -hd - 0.003, -hh), (hw, -hd - 0.003, hh), (-hw, -hd - 0.003, hh)]
            if rm_sg is not None:
                qf = [tuple(rm_sg @ Vector(p)) for p in qf]
            b.add_quad_card(qf, uv_r, mat_idx=0, smooth=False)
            if double_sided:
                qb = [(hw, hd + 0.003, -hh), (-hw, hd + 0.003, -hh), (-hw, hd + 0.003, hh), (hw, hd + 0.003, hh)]
                if rm_sg is not None:
                    qb = [tuple(rm_sg @ Vector(p)) for p in qb]
                b.add_quad_card(qb, uv_r, mat_idx=0, smooth=False)

        ob = b.to_object(obj_name, [m_sign, m_micro, m_trim1896, m_raw_conc])
        finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=True)
        r = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
        r["ar_error_pct"] = err_pct
        r["slot_key"] = slot_key
        objs.append(ob)
        reps.append(r)

    make_sign_obj("Sign3D_LRT1_CARRIEDO_6p5m",    "LRT1_CARRIEDO",    6.50, 1.00, 0.12, "bolted_tin")
    make_sign_obj("Sign3D_LRT1_CARRIEDO_5p2m",    "LRT1_CARRIEDO",    5.20, 0.80, 0.12, "lrt_suspended", double_sided=True)
    make_sign_obj("Sign3D_LRT1_CARRIEDO_3p25m",   "LRT1_CARRIEDO",    3.25, 0.50, 0.10, "lrt_suspended", double_sided=True)
    make_sign_obj("Sign3D_QUIAPO_UNDERPASS_4p2m", "QUIAPO_UNDERPASS", 4.20, 0.70, 0.06, "concrete_recess")
    make_sign_obj("Sign3D_IMPRENTA_2p4m",         "IMPRENTA",         2.40, 0.60, 0.08, "carved_narra")
    make_sign_obj("Sign3D_IMPRENTA_2p2m",         "IMPRENTA",         2.20, 0.55, 0.08, "carved_narra")
    make_sign_obj("Sign3D_KARINDERYA_2p6m",       "KARINDERYA",       2.60, 0.65, 0.05, "bolted_tin")
    make_sign_obj("Sign3D_BOTICA_2p1m",           "BOTICA",           2.10, 0.60, 0.05, "carved_narra")
    make_sign_obj("Sign3D_SASTRERIA_Blade_1p2m",  "SASTRERIA",        1.20, 0.60, 0.04, "hanging_blade")
    make_sign_obj("Sign3D_CALLE_ESCOLTA_0p75m",   "CALLE_ESCOLTA",    0.75, 0.30, 0.015, "bolted_tin")
    make_sign_obj("Sign3D_PLAZA_STA_CRUZ_0p75m",  "PLAZA_STA_CRUZ",   0.75, 0.30, 0.015, "bolted_tin")
    make_sign_obj("Prop_BawalTumawid_StreetPole_V3", "BAWAL_TUMAWID", 0.84, 0.56, 0.025, "street_pole")
    make_sign_obj("Sign3D_MMDA_NO_LOADING_0p5m",  "MMDA_NO_LOADING",  0.50, 0.50, 0.015, "bolted_tin")
    make_sign_obj("Sign3D_LRT_DIRECTIONAL_1p8m",  "LRT_DIRECTIONAL",  1.80, 0.60, 0.04, "bolted_tin")

    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Prop_SignBoard_3D_Kit_V3.fbx")
    kb = export_fbx_v3(objs, fbx_path, save_blend_name="SM_Prop_SignBoard_3D_Kit_V3.blend")
    return {
        "name": "SM_Prop_SignBoard_3D_Kit_V3",
        "tris": sum(r["tris"] for r in reps),
        "sign_count": len(reps),
        "max_ar_error_pct": max(r["ar_error_pct"] for r in reps),
        "parts": reps,
        "fbx_kb": kb,
        "fbx_path": fbx_path,
    }


# =============================================================================
# 20. SM_Decal_ManilaMurals_V3 (ZERO-HALO DECAL CARDS — tier='NONE'!)
# =============================================================================
def build_decal_manila_murals_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_murals = mats["manila_decals_v3"]
    m_weather = mats["weather_decals_v3"]
    m_rects = uvc["T_BRANCH_ManilaDecals_V3"]["uv_rects_u0_v0_u1_v1"]
    w_rects = uvc["T_BRANCH_Weathering_Decals_V3"]["uv_rects_u0_v0_u1_v1"]

    objs = []
    reps = []

    def make_decal(obj_name, w_m, h_m, uv_r, mat_obj, orientation="wall"):
        b = HeroMeshBuilder()
        hw, hh = w_m * 0.5, h_m * 0.5
        if orientation == "wall":
            b.add_quad_card([(-hw, -0.016, -hh), (hw, -0.016, -hh), (hw, -0.016, hh), (-hw, -0.016, hh)],
                            uv_r, mat_idx=0, smooth=False)
        else:
            b.add_quad_card([(-hw, -hh, 0.016), (hw, -hh, 0.016), (hw, hh, 0.016), (-hw, hh, 0.016)],
                            uv_r, mat_idx=0, smooth=False)
        ob = b.to_object(obj_name, [mat_obj])
        finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=True)
        r = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
        objs.append(ob)
        reps.append(r)

    make_decal("Mural_SiteA_1p8m",        1.80, 1.80, m_rects["QUADRANT_TL_SITE_A"],  m_murals, "wall")
    make_decal("Mural_SiteA_1p6m",        1.60, 1.60, m_rects["QUADRANT_TL_SITE_A"],  m_murals, "wall")
    make_decal("Mural_SiteB_1p8m",        1.80, 1.80, m_rects["QUADRANT_TR_SITE_B"],  m_murals, "wall")
    make_decal("Mural_SiteB_1p6m",        1.60, 1.60, m_rects["QUADRANT_TR_SITE_B"],  m_murals, "wall")
    make_decal("Decal_MNL_Graffiti_1p6m", 1.60, 1.60, m_rects["QUADRANT_BL_MNL"],     m_murals, "wall")
    make_decal("Decal_TornPosters_1p35m", 1.35, 1.35, m_rects["QUADRANT_BR_POSTERS"], m_murals, "wall")
    make_decal("Decal_TornPosters_1p25m", 1.25, 1.25, m_rects["QUADRANT_BR_POSTERS"], m_murals, "wall")

    make_decal("Decal_RainStreak_A",       1.20, 2.20, w_rects["rain_streak_1"],    m_weather, "wall")
    make_decal("Decal_RainStreak_B",       1.20, 2.20, w_rects["rain_streak_2"],    m_weather, "wall")
    make_decal("Decal_LumotACDrip_1p4m",   0.85, 1.65, w_rects["lumot_ac_drip_1"],  m_weather, "wall")
    make_decal("Decal_Peel1896_Ladrillo",  1.60, 1.40, w_rects["peel_1896_ladrillo"], m_weather, "wall")
    make_decal("Decal_Peel1896_Adobe",     1.60, 1.40, w_rects["peel_1896_adobe"],  m_weather, "wall")
    make_decal("Decal_Peel2026_CHB",       1.60, 1.40, w_rects["peel_2026_chb_a"],  m_weather, "wall")
    make_decal("Decal_AsphaltPatch_2p4m",  2.40, 1.80, w_rects["asphalt_patch"],    m_weather, "ground")
    make_decal("Decal_OilPuddle_1p6m",     1.60, 1.60, w_rects["oil_drip_puddle"],  m_weather, "ground")
    make_decal("Decal_KanalGrate_1p0m",    1.00, 0.70, w_rects["kanal_drain_grate"], m_weather, "ground")
    make_decal("Decal_CrosswalkBars_3p2m", 3.20, 2.20, w_rects["crosswalk_bars"],   m_weather, "ground")
    make_decal("Decal_Stencil_BawalUmihi", 0.90, 0.72, w_rects["stencil_bawal_umihi"], m_weather, "wall")
    make_decal("Decal_Stencil_PostNoBills", 0.96, 0.72, w_rects["stencil_post_no_bills"], m_weather, "wall")
    make_decal("Decal_Stencil_BawalMagtapon", 0.96, 0.72, w_rects["stencil_bawal_magtapon_poles"], m_weather, "wall")
    make_decal("Decal_GhostSign_BoticaSastreria", 1.80, 1.20, w_rects["ghost_botica_sastreria_arrows"], m_weather, "wall")
    # V5 Diegetic VALORANT Site A / Site B Plant-Zone Ground Borders (#191 P0-3 + #200 @tex-sculpt-baker, +0.00 MB VRAM!)
    if "plant_zone_corner" in w_rects:
        make_decal("Decal_PlantZone_Corner_1p4m",      1.40, 1.00, w_rects["plant_zone_corner"],       m_weather, "ground")
    if "plant_zone_dashed_strip" in w_rects:
        make_decal("Decal_PlantZone_DashedStrip_2p4m", 2.40, 0.605, w_rects["plant_zone_dashed_strip"], m_weather, "ground")
    if "plant_zone_floor_A" in w_rects:
        make_decal("Decal_PlantZone_FloorA_1p6m",      1.60, 1.00, w_rects["plant_zone_floor_A"],      m_weather, "ground")
    if "plant_zone_floor_B" in w_rects:
        make_decal("Decal_PlantZone_FloorB_1p6m",      1.60, 1.00, w_rects["plant_zone_floor_B"],      m_weather, "ground")

    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Decal_ManilaMurals_V3.fbx")
    kb = export_fbx_v3(objs, fbx_path, save_blend_name="SM_Decal_ManilaMurals_V3.blend")
    return {
        "name": "SM_Decal_ManilaMurals_V3",
        "tris": sum(r["tris"] for r in reps),
        "decal_count": len(reps),
        "parts": reps,
        "fbx_kb": kb,
        "fbx_path": fbx_path,
    }


# =============================================================================
# 21. NEW SM_Prop_EsteroQuayBollard_V4 (#160 Scenic North/NW Estero Mooring Bollard!)
# =============================================================================
def build_estero_quay_bollard_v4(uvc):
    """
    NEW V4 Scenic Boundary Prop (#160): Weathered 1896 Spanish Manila volcanic-stone riverside mooring bollard
    (0.56m Ø x 0.850m H strict crouch-safe!) w/ beveled octagonal plinth, 24-seg mushroom stone crown,
    3 helical coils of braided hemp rope & forged-iron mooring ring! +0.00 MB VRAM!
    """
    reset_scene()
    mats = get_standard_v3_materials()
    m_trim = mats["trim_1896"]
    m_micro = mats["microprops"]
    tb = _tb1896(uvc)
    mr = _mr(uvc)

    b = HeroMeshBuilder()
    # 1. Stepped beveled octagonal volcanic-stone quay base (`Z = 0.0..0.18m`)
    b.add_lathe([(0.0, 0.0), (0.28, 0.0), (0.27, 0.14), (0.23, 0.18), (0.0, 0.18)],
                segs=8, center_xy=(0.0, 0.0), uv_rect=tb["stone"], mat_idx=0, grime=1.0, smooth=False, bevel_w=0.80)
    # 2. Silky 24-seg rounded colonial stone mooring bollard shaft & domed mushroom cap (`Z = 0.16..0.850m` EXACT!)
    bol_prof = [
        (0.0, 0.16), (0.20, 0.16), (0.185, 0.28), (0.162, 0.44), (0.158, 0.56),
        (0.195, 0.62), (0.228, 0.69), (0.220, 0.76), (0.172, 0.815),
        (0.095, 0.842), (0.00, 0.850),
    ]
    b.add_lathe(bol_prof, segs=24, center_xy=(0.0, 0.0), uv_rect=tb["moldura_zocalo"], mat_idx=0, grime=0.85, smooth=True)
    # 3. 3 tight helical wraps of thick braided Manila hemp mooring rope coiled around bollard waist (`Z = 0.34..0.55m`)!
    rope_pts = []
    n_rope = 36
    for k in range(n_rope):
        t = k / float(n_rope - 1)
        ang = 2.0 * math.pi * 2.85 * t
        r_r = 0.195 + 0.008 * math.sin(ang * 2.0)
        z_r = 0.34 + 0.20 * t
        rope_pts.append((r_r * math.cos(ang), r_r * math.sin(ang), z_r))
    # Trailing rope tail draping organically down onto the quay stone!
    rope_pts.extend([
        (0.24, -0.10, 0.31), (0.30, -0.18, 0.16), (0.34, -0.26, 0.03), (0.42, -0.32, 0.025),
    ])
    b.add_tube(rope_pts, radius=0.026, segs=10, uv_rect=mr["sawali_bamboo_newsprint"], mat_idx=1, grime=0.7)
    # 4. Forged-iron mooring ring hanging on riverside (-Y) face!
    ring_pts = [(0.085 * math.cos(2 * math.pi * k / 14), -0.205, 0.52 + 0.085 * math.sin(2 * math.pi * k / 14))
                for k in range(14)]
    b.add_tube(ring_pts, radius=0.015, segs=8, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1, closed_loop=True)

    ob = b.to_object("SM_Prop_EsteroQuayBollard_V4", [m_trim, m_micro])
    ucx = add_ucx_cylinder("SM_Prop_EsteroQuayBollard_V4", 1, 0.0, 0.0, 0.0, 0.85, 0.28, segs=8)
    rep = _save_single(ob, "SM_Prop_EsteroQuayBollard_V4", [ucx], tier="HERO")
    assert rep["dims_xyz"][2] <= 0.855, f"Quay Bollard height {rep['dims_xyz'][2]} > 0.85m!"
    return rep


# =============================================================================
# 22. NEW SM_Prop_DrapedBanner_V4 (#156 Shot5 Fix — Billowing Draped Cloth Banner!)
# =============================================================================
def build_draped_banner_v4(uvc):
    """
    NEW V4 Storytelling Prop (#156 Shot5 Fix): Replaces Shot5's rigid flat-blue wire rectangle in Attacker Spawn!
    2.60m W x 0.88m H smoothly catenary-draped & wind-billowing Manila cloth banner suspended from a
    forged-iron crossbar & scrolled wall brackets w/ brass grommets! +0.00 MB VRAM!
    """
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    mr = _mr(uvc)

    b = HeroMeshBuilder()
    # 1. Forged-iron wall brackets + rounded crossbar rod + brass finials (`X = -1.36..+1.36m, Z = +0.44m`)
    b.add_tube([(-1.38, -0.22, 0.44), (1.38, -0.22, 0.44)], radius=0.022, segs=12, uv_rect=mr["cast_iron_tire_rubber"])
    for sx in (-1.38, 1.38):
        b.add_lathe([(0.0, sx), (0.042, sx), (0.048, sx + (0.04 if sx > 0 else -0.04)), (0.0, sx + (0.08 if sx > 0 else -0.08))],
                    segs=12, center_xy=(-0.22, 0.44), uv_rect=mr["aged_brass"], axis="X")
    for bx in (-1.18, 1.18):
        b.add_tube([(bx, 0.0, 0.44), (bx, -0.24, 0.44)], radius=0.020, segs=10, uv_rect=mr["cast_iron_tire_rubber"])
        b.add_tube([(bx, 0.0, 0.10), (bx, -0.14, 0.28), (bx, -0.22, 0.43)], radius=0.014, segs=8, uv_rect=mr["cast_iron_tire_rubber"])
        b.add_box(bx - 0.055, bx + 0.055, -0.03, 0.02, 0.06, 0.50, mr["cast_iron_tire_rubber"], bevel_w=0.50)

    # 2. Brass hanging rings along top crossbar (`7` evenly spaced suspension rings)
    for k in range(7):
        rx = -1.16 + 2.32 * (k / 6.0)
        b.add_lathe([(0.024, rx - 0.012), (0.038, rx - 0.012), (0.038, rx + 0.012), (0.024, rx + 0.012)],
                    segs=12, center_xy=(-0.22, 0.44), uv_rect=mr["aged_brass"], axis="X")

    # 3. 14-station billowing draped Manila cloth banner mesh (`X = -1.24..+1.24m`, catenary top sag + organic bottom ripple!)
    cloth_rings = []
    n_st = 14
    for k in range(n_st):
        u = k / float(n_st - 1)
        x = -1.24 + 2.48 * u
        # Gentle top catenary drape between mounting rings + organic tropical breeze billow forward (-Y) along lower hem!
        sag_top = -0.045 * math.sin(u * math.pi)
        billow_mid = -0.095 * math.sin(u * math.pi) + 0.032 * math.sin(u * 3.0 * math.pi)
        billow_bot = -0.145 * math.sin(u * math.pi) + 0.055 * math.sin(u * 4.0 * math.pi + 0.4)
        z_top = 0.415 + sag_top
        z_mid = 0.02 + sag_top * 0.65
        z_bot = -0.40 + 0.045 * math.sin(u * 2.0 * math.pi) - 0.035 * math.sin(u * math.pi)
        # Closed sleek 6-pt double-sided thickness (`26mm`) so banner catches warm rim light cleanly from ALL angles!
        cloth_rings.append([
            (x, -0.235,               z_top),
            (x, -0.235 + billow_mid,  z_mid),
            (x, -0.235 + billow_bot,  z_bot),
            (x, -0.208 + billow_bot,  z_bot),
            (x, -0.208 + billow_mid,  z_mid),
            (x, -0.208,               z_top),
        ])
    # Restrict banner UV cleanly to pure rippled cobalt-blue trapal core (V=[0.58..0.74] — ZERO white bottom edge stripe!)
    uv_cobalt_cloth = (0.762, 0.580, 0.988, 0.740)
    b.add_loft(cloth_rings, uv_cobalt_cloth, smooth=True, bevel_w=0.0)
    # Subtle golden-amber stitched lower festival trim hem following the exact billowing bottom curve!
    hem_pts = [
        (-1.24 + 2.48 * (k / float(n_st - 1)),
         -0.222 - 0.145 * math.sin((k / float(n_st - 1)) * math.pi) + 0.055 * math.sin((k / float(n_st - 1)) * 4.0 * math.pi + 0.4),
         -0.405 + 0.045 * math.sin((k / float(n_st - 1)) * 2.0 * math.pi) - 0.035 * math.sin((k / float(n_st - 1)) * math.pi))
        for k in range(n_st)
    ]
    b.add_tube(hem_pts, radius=0.022, segs=8, uv_rect=mr["plastic_golden_yellow"])
    # V5 #191 POLISH: Cream horizontal festival stripe across banner center + corner Manila rope tie-downs to wall!
    mid_stripe_pts = [
        (-1.22 + 2.44 * (k / float(n_st - 1)),
         -0.242 - 0.095 * math.sin((k / float(n_st - 1)) * math.pi) + 0.032 * math.sin((k / float(n_st - 1)) * 3.0 * math.pi),
         0.02 - 0.029 * math.sin((k / float(n_st - 1)) * math.pi))
        for k in range(n_st)
    ]
    b.add_tube(mid_stripe_pts, radius=0.028, segs=8, uv_rect=mr["sawali_bamboo_newsprint"])
    for sx in (-1.22, 1.22):
        b.add_tube([(sx, -0.22, -0.39), (sx * 0.96, -0.10, -0.44), (sx * 0.94, 0.00, -0.46)],
                   radius=0.010, segs=6, uv_rect=mr["sawali_bamboo_newsprint"])

    ob = b.to_object("SM_Prop_DrapedBanner_V4", [m_micro])
    return _save_single(ob, "SM_Prop_DrapedBanner_V4", tier="TRIM")


# =============================================================================
# 23-27. NEW V5 ARCHITECTURAL DRESSING PROPS (#191 P0-4/6 + #194 Item 3, +0.00 MB VRAM!)
#   23. SM_1896_ShopfrontArchInsert_Lit_V5.fbx  (Opens sealed BOTICA/1896 blind arches w/ M_BRANCH_FakeInterior_1896_V5!)
#   24. SM_1896_ColonialAwning_Canvas_V5.fbx    (Striped Escolta colonial canvas shop awning w/ wrought-iron scrolls!)
#   25. SM_2026_Rooftop_ACRack_Laundry_V5.fbx   (Paired AC condensers + GI laundry clothesline + roof antenna!)
#   26. SM_2026_Rooftop_TankCradle_V5.fbx       (Heavy cross-braced rooftop steel tank cradle + horizontal stainless tank!)
#   27. SM_2026_Underpass_DisplayNiche_Light_V5.fbx (Shot7 Quiapo Underpass recessed lit display stall + caged light cove!)
# =============================================================================
def build_1896_shopfront_arch_insert_v5(uvc):
    """
    NEW V5 Blind-Arch Dressing (`1.92m W x 3.08m H x 0.44m D`, <= 1,100 tris, +0.00 MB VRAM):
    Opens sealed grey-plaster BOTICA / Escolta arches w/ recessed narra shopframe, warm backlit
    M_BRANCH_FakeInterior_1896_V5 arched glass & fanlight, bold 26mm Spanish wrought-iron rehas & stone threshold!
    Origin: bottom-center of wall plane (Y=0.00 sits flush on facade; -Y projects 0.24m proud, +Y tucks 0.20m in).
    """
    reset_scene()
    mats = get_standard_v3_materials()
    m_trim = mats["trim_1896"]
    m_win1896 = mats["fake_interior_1896_v5"]
    m_micro = mats["microprops"]
    tb = _tb1896(uvc)
    mr = _mr(uvc)

    b = HeroMeshBuilder(tile_width=2.0)
    # 1. Beveled stone threshold step (`Z = 0.00..0.14m`) + stone/moldura arch jamb pilasters
    b.add_box(-0.98, 0.98, -0.24, 0.20, 0.00, 0.14, tb["stone"], mat_idx=0, grime=1.0, tile_u=True, tile_scale=4.0, bevel_w=0.65)
    for sx in (-1, 1):
        jx0, jx1 = (0.76, 0.96) if sx > 0 else (-0.96, -0.76)
        b.add_z_banded_box(jx0, jx1, -0.18, 0.18, 0.14, 2.22, band_h=0.56, uv_rect=tb["narra"], mat_idx=0,
                           grime=0.6, tile_u=True, tile_scale=2.0, bevel_w=0.30)
    # 2. Lower carved narra shopfront kickplate / double-door dado (`Z = 0.14..0.96m`) + shelf sill
    b.add_z_banded_box(-0.78, 0.78, -0.02, 0.16, 0.14, 0.96, band_h=0.44, uv_rect=tb["narra"], mat_idx=0,
                       grime=0.5, tile_u=True, tile_scale=2.0, bevel_w=0.0)
    b.add_box(-0.84, 0.84, -0.20, 0.16, 0.94, 1.04, tb["moldura_zocalo"], mat_idx=0, tile_u=True, tile_scale=4.0, bevel_w=0.55)
    # 3. Recessed warm glowing M_BRANCH_FakeInterior_1896_V5 shopfront window & semicircular arched transom!
    # Clean [0..1] UVs on front face so SH_Env_FakeInteriorWindow renders 4x5 mullions + warm dusk parallax!
    b.add_quad_card([(-0.76, 0.08, 1.02), (0.76, 0.08, 1.02), (0.76, 0.08, 2.22), (-0.76, 0.08, 2.22)],
                    (0.0, 0.0, 1.0, 0.72), mat_idx=1, smooth=False)
    # Semicircular arched transom pane (`Z = 2.20..2.94m`)
    n_arc = 12
    for i in range(n_arc):
        a0 = math.pi * i / n_arc
        a1 = math.pi * (i + 1) / n_arc
        x0_a, z0_a = 0.76 * math.cos(a0), 2.20 + 0.74 * math.sin(a0)
        x1_a, z1_a = 0.76 * math.cos(a1), 2.20 + 0.74 * math.sin(a1)
        f = b.bm.faces.new((
            b.bm.verts.new((0.0, 0.08, 2.20)),
            b.bm.verts.new((x1_a, 0.08, z1_a)),
            b.bm.verts.new((x0_a, 0.08, z0_a)),
        ))
        f.material_index = 1
        f[b.layer_peel] = 0.0
        f[b.layer_tint] = 0.0
        f[b.layer_grime] = 0.0
        f.smooth = False
        for l, (uu, vv) in zip(f.loops, [
            (0.5, 0.72),
            (0.5 + 0.5 * math.cos(a1), 0.72 + 0.28 * math.sin(a1)),
            (0.5 + 0.5 * math.cos(a0), 0.72 + 0.28 * math.sin(a0)),
        ]):
            l[b.uv_layer].uv = (uu, vv)
    # Opaque warm-dark backing box behind glass (`Y = 0.14..0.20`) so zero see-through from behind
    b.add_box(-0.92, 0.92, 0.14, 0.20, 0.14, 2.98, tb["narra"], mat_idx=0, bevel_w=0.0)
    # 4. Bold 3D narra transom bar + wrought-iron Spanish rehas security grille (>=26mm anti-aliased!)
    b.add_box(-0.82, 0.82, -0.16, 0.14, 2.16, 2.26, tb["narra"], mat_idx=0, tile_u=True, tile_scale=2.0, bevel_w=0.45)
    for rx in (-0.54, -0.27, 0.0, 0.27, 0.54):
        b.add_tube([(rx, -0.06, 1.03), (rx, -0.06, 2.17)], radius=0.015, segs=6, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=2)
    for rz in (1.36, 1.84):
        b.add_tube([(-0.76, -0.06, rz), (0.76, -0.06, rz)], radius=0.014, segs=6, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=2)
    # 5. Sculpted semicircular stone/moldura arch hood surround (`Z = 2.20..3.08m`)
    b.add_arch_voussoirs((0.0, 2.20), -0.22, 0.18, 0.74, 0.96, segs=12, uv_rect=tb["moldura_zocalo"], mat_idx=0, keystone_proud=0.08)

    ob = b.to_object("SM_1896_ShopfrontArchInsert_Lit_V5", [m_trim, m_win1896, m_micro])
    return _save_single(ob, "SM_1896_ShopfrontArchInsert_Lit_V5", allow_open=True, tier="TRIM")


def build_1896_colonial_awning_canvas_v5(uvc):
    """
    NEW V5 1896 Escolta Striped Canvas Shopfront Awning (`2.44m W x 1.18m D x 0.88m H`, <= 650 tris, +0.00 MB VRAM):
    Alternating warm crimson & cream canvas stripes w/ scalloped valance, wrought-iron scrolled wall brackets & brass bar!
    Origin: back wall mount bottom center (`Y = 0.00` bolts flush on wall; awning projects `-Y` to `-1.18m`).
    """
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    m_trim = mats["trim_1896"]
    mr = _mr(uvc)
    tb = _tb1896(uvc)

    b = HeroMeshBuilder()
    # 1. Wall ledger mounting rail + twin scrolled wrought-iron brackets (`Y = 0.00..-1.12m`)
    b.add_box(-1.22, 1.22, -0.04, 0.02, 0.78, 0.88, tb["iron_alulod"], mat_idx=1, bevel_w=0.0)
    for sx in (-1.16, 1.16):
        b.add_box(sx - 0.035, sx + 0.035, -0.03, 0.02, 0.00, 0.86, tb["iron_alulod"], mat_idx=1, bevel_w=0.0)
        b.add_tube([(sx, -0.01, 0.82), (sx, -1.14, 0.28)], radius=0.018, segs=8, uv_rect=tb["iron_alulod"], mat_idx=1)
        b.add_tube([(sx, -0.01, 0.06), (sx, -0.58, 0.24), (sx, -1.12, 0.28)], radius=0.016, segs=8, uv_rect=tb["iron_alulod"], mat_idx=1)
    b.add_tube([(-1.22, -1.14, 0.28), (1.22, -1.14, 0.28)], radius=0.018, segs=8, uv_rect=tb["brass_bevel"], mat_idx=1)
    # 2. 6 alternating crimson & warm cream striped canvas slope panels + scalloped hanging front valance!
    n_stripes = 6
    w_tot = 2.40
    for si in range(n_stripes):
        xa = -w_tot * 0.5 + si * (w_tot / n_stripes)
        xb = xa + (w_tot / n_stripes)
        xm = 0.5 * (xa + xb)
        col_uv = mr["plastic_crimson"] if si % 2 == 0 else mr["sawali_bamboo_newsprint"]
        # Sloped canopy roof strip (`Y = -0.02..-1.16m`, `Z = 0.85..0.28m`)
        s_rings = [
            [(xa, -0.02, 0.85), (xb, -0.02, 0.85), (xb, -0.02, 0.81), (xa, -0.02, 0.81)],
            [(xa, -0.60, 0.55), (xb, -0.60, 0.55), (xb, -0.60, 0.51), (xa, -0.60, 0.51)],
            [(xa, -1.16, 0.29), (xb, -1.16, 0.29), (xb, -1.16, 0.25), (xa, -1.16, 0.25)],
        ]
        b.add_loft(s_rings, col_uv, mat_idx=0, smooth=False, bevel_w=0.0)
        # Hanging front scalloped valance flap (`Z = 0.27..0.04m`, arched bottom scallop)
        v_rings = [
            [(xa, -1.18, 0.28), (xm, -1.18, 0.28), (xb, -1.18, 0.28),
             (xb, -1.15, 0.28), (xm, -1.15, 0.28), (xa, -1.15, 0.28)],
            [(xa, -1.18, 0.10), (xm, -1.18, 0.03), (xb, -1.18, 0.10),
             (xb, -1.15, 0.10), (xm, -1.15, 0.03), (xa, -1.15, 0.10)],
        ]
        b.add_loft(v_rings, col_uv, mat_idx=0, smooth=False, bevel_w=0.0)

    ob = b.to_object("SM_1896_ColonialAwning_Canvas_V5", [m_micro, m_trim])
    return _save_single(ob, "SM_1896_ColonialAwning_Canvas_V5", apply_bevel=False, tier="NONE")


def build_2026_rooftop_acrack_laundry_v5(uvc):
    """
    NEW V5 2026 Rooftop Silhouette Dressing (`3.20m W x 1.32m D x 1.92m H`, <= 1,100 tris, +0.00 MB VRAM):
    Dresses bare 2026 East rooftops (#191 P0-6) w/ twin concrete-mounted AC condensers + steel rack + GI pipe
    laundry clothesline strung w/ draped fabric + rooftop TV antenna mast! Grounded strictly at Z=0.000m!
    """
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    m_conc = mats["tile_raw_concrete"]
    mr = _mr(uvc)

    b = HeroMeshBuilder(tile_width=2.40)
    # 1. Paired concrete rooftop equipment curb pad (chipped front-left corner!) + unevenly shimmed/canted twin AC units!
    b.add_chipped_masonry_box(-1.60, -0.16, -0.45, 0.44, 0.000, 0.145, ch=0.03, corner_chips={0: (0.075, "top")},
                              uv_rect=(0, 0, 1, 1), mat_idx=1, grime=1.0, world_tile=True, tile_scale=2.40, bevel_w=0.45)
    for ai, (ax, z_shim, tilt_d, yaw_d) in enumerate(((-1.24, 0.00, 0.0, 1.4), (-0.50, 0.04, 1.9, -2.6))):
        ac_rot = Euler((0.0, math.radians(tilt_d), math.radians(yaw_d)), "XYZ")
        ac_piv = (ax, 0.0, 0.32 + z_shim)
        for lx in (-0.30, 0.30):
            for ly in (-0.28, 0.28):
                b.add_box(ax + lx - 0.025, ax + lx + 0.025, ly - 0.025, ly + 0.025, 0.13, 0.34 + z_shim,
                          mr["galvanized_steel"], mat_idx=0, bevel_w=0.0)
        b.add_box(ax - 0.32, ax + 0.32, -0.26, 0.26, 0.32 + z_shim, 0.94 + z_shim, mr["window_ac_housing"], mat_idx=0,
                  grime=0.2, rot_euler=ac_rot, pivot=ac_piv, bevel_w=0.45)
        gf = b.add_lathe([(0.0, -0.26), (0.20, -0.26), (0.20, -0.295), (0.0, -0.295)],
                         segs=12, center_xy=(ax - 0.06, 0.63 + z_shim), uv_rect=mr["cast_iron_tire_rubber"], mat_idx=0, axis="Y", smooth=False)
        rm_ac = ac_rot.to_matrix()
        for v in {v for f in gf for v in f.verts}:
            v.co = Vector(ac_piv) + rm_ac @ (v.co - Vector(ac_piv))
        # Excess sagging black PVC condensate drain hose dropping cleanly vertically onto roof slab (`Z = 0.002m`)!
        b.add_tube([(ax + 0.32, 0.12, 0.56 + z_shim), (ax + 0.44, 0.16, 0.38), (ax + 0.46, -0.02, 0.12), (ax + 0.46, -0.02, 0.002)],
                   radius=0.018, segs=6, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=0)
    # 2. Imperfect Manila GI Pipe Rooftop Laundry Frame (right post leans 1.9 deg, asymmetric sagging lines, crooked TV antenna!)
    post_tops = []
    for pi_l, (px, lean_x, h_p) in enumerate(((0.10, -0.02, 1.88), (1.54, 0.062, 1.94))):
        b.add_chipped_masonry_box(px - 0.17, px + 0.16, -0.16, 0.16, 0.000, 0.16, ch=0.025,
                                  corner_chips=({1: (0.045, "top")} if pi_l == 1 else {}),
                                  uv_rect=(0, 0, 1, 1), mat_idx=1, grime=1.0, world_tile=True, tile_scale=2.40, bevel_w=0.35)
        b.add_tube([(px, 0.0, 0.14), (px + lean_x, 0.0, h_p)], radius=0.024, segs=8, uv_rect=mr["galvanized_steel"], mat_idx=0)
        b.add_tube([(px + lean_x, -0.44, h_p - 0.04), (px + lean_x, 0.42, h_p - 0.02)], radius=0.018, segs=8, uv_rect=mr["galvanized_steel"], mat_idx=0)
        post_tops.append((px + lean_x, h_p - 0.04))
    uv_cobalt = (0.762, 0.580, 0.988, 0.740)
    laundry_cols = [mr["sawali_bamboo_newsprint"], uv_cobalt, mr["plastic_crimson"], mr["plastic_golden_yellow"], mr["sawali_bamboo_newsprint"]]
    (xL, zL), (xR, zR) = post_tops
    for ly_i, (ly, sag_l) in enumerate(((-0.34, 0.15), (0.34, 0.085))):
        line_pts = [(xL + (xR - xL) * (k / 8.0), ly, zL + (zR - zL) * (k / 8.0) - sag_l * math.sin(math.pi * k / 8.0)) for k in range(9)]
        b.add_tube(line_pts, radius=0.008, segs=4, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=0)
        xs_cloth = (0.36, 0.84, 1.32) if ly_i == 0 else (0.56, 1.16)
        for ci, cx in enumerate(xs_cloth):
            u_l = (cx - xL) / max(xR - xL, 0.1)
            z_top = zL + (zR - zL) * u_l - sag_l * math.sin(math.pi * u_l)
            cw = 0.18 if ci % 2 == 0 else 0.135
            ch = (0.56 if ci == 0 else 0.44) if ly_i == 0 else 0.48
            twist = 0.045 * (1.0 if (ci % 2 == 0) else -1.0)
            col_c = laundry_cols[(ci + ly_i * 3) % len(laundry_cols)]
            c_rings = [
                [(cx - cw, ly - 0.014, z_top), (cx + cw, ly - 0.014, z_top),
                 (cx + cw, ly + 0.014, z_top), (cx - cw, ly + 0.014, z_top)],
                [(cx - cw, ly - 0.058 + twist, z_top - ch * 0.55), (cx + cw, ly - 0.036 - twist, z_top - ch * 0.55),
                 (cx + cw, ly - 0.008 - twist, z_top - ch * 0.55), (cx - cw, ly - 0.030 + twist, z_top - ch * 0.55)],
                [(cx - cw, ly - 0.110 + twist * 1.4, z_top - ch), (cx + cw, ly - 0.062 - twist * 1.4, z_top - ch),
                 (cx + cw, ly - 0.036 - twist * 1.4, z_top - ch), (cx - cw, ly - 0.082 + twist * 1.4, z_top - ch)],
            ]
            b.add_loft(c_rings, col_c, mat_idx=0, smooth=True, bevel_w=0.0)
    # Crooked (2.8 deg leaning) thin TV antenna mast lashed to right laundry post + slightly bent upper Yagi rod!
    b.add_tube([(xR, 0.0, zR - 0.04), (xR + 0.042, -0.025, 2.66)], radius=0.014, segs=6, uv_rect=mr["brushed_stainless"], mat_idx=0)
    b.add_tube([(xR - 0.32, -0.015, 2.34), (xR + 0.37, -0.015, 2.31)], radius=0.009, segs=4, uv_rect=mr["brushed_stainless"], mat_idx=0)
    b.add_tube([(xR - 0.21, -0.022, 2.55), (xR + 0.29, -0.022, 2.59)], radius=0.009, segs=4, uv_rect=mr["brushed_stainless"], mat_idx=0)

    ob = b.to_object("SM_2026_Rooftop_ACRack_Laundry_V5", [m_micro, m_conc])
    rep = _save_single(ob, "SM_2026_Rooftop_ACRack_Laundry_V5", tier="TRIM")
    assert abs(rep["z_min_max"][0]) <= 0.005
    return rep


def build_2026_rooftop_tank_cradle_v5(uvc):
    """
    V6.2 Imperfect Commercial Rooftop Water-Tank Cradle: chipped concrete footing pads w/ excess pour collar,
    slightly crooked 1.5 deg service ladder w/ uneven proud side-rail, canted manhole lid & angled PVC overflow stub!
    """
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    m_conc = mats["tile_raw_concrete"]
    mr = _mr(uvc)

    b = HeroMeshBuilder(tile_width=2.40)
    # 1. 4 concrete footing pads (2 chipped corners + oversized poured pad at front-left!) + structural steel H-column legs!
    for sx in (-0.95, 0.95):
        for sy in (-0.68, 0.68):
            pad_w = 0.25 if (sx < 0 and sy < 0) else 0.215
            p_chips = {0: (0.06, "top")} if (sx < 0 and sy < 0) else ({2: (0.055, "top")} if (sx > 0 and sy > 0) else {})
            b.add_chipped_masonry_box(sx - pad_w, sx + pad_w, sy - pad_w, sy + pad_w, 0.000, 0.18 + (0.025 if sx < 0 and sy < 0 else 0.0),
                                      ch=0.025, corner_chips=p_chips, uv_rect=(0, 0, 1, 1), mat_idx=1,
                                      grime=1.0, world_tile=True, tile_scale=2.40, bevel_w=0.35)
            b.add_box(sx - 0.05, sx + 0.05, sy - 0.05, sy + 0.05, 0.16, 1.50, mr["galvanized_steel"], mat_idx=0, bevel_w=0.0)
    # Upper platform beams (excess +8cm left cantilever end!) + X-cross bracing
    for sy in (-0.68, 0.68):
        b.add_box(-1.10, 1.02, sy - 0.055, sy + 0.055, 1.44, 1.54, mr["galvanized_steel"], mat_idx=0, bevel_w=0.0)
        b.add_tube([(-0.95, sy, 0.22), (0.95, sy, 1.44)], radius=0.022, segs=6, uv_rect=mr["galvanized_steel"], mat_idx=0)
        b.add_tube([(0.95, sy, 0.22), (-0.95, sy, 1.44)], radius=0.022, segs=6, uv_rect=mr["galvanized_steel"], mat_idx=0)
    for sx in (-0.95, 0.0, 0.95):
        b.add_box(sx - 0.05, sx + 0.05, -0.74, 0.74, 1.44, 1.54, mr["galvanized_steel"], mat_idx=0, bevel_w=0.0)
    # 2. Large Horizontal Ribbed Brushed-Stainless Cylindrical Water Tank (`L = 2.08m, Ø = 1.24m, Z = 1.54..2.80m`)
    tank_p = [
        (0.0, -1.04), (0.44, -1.01), (0.60, -0.88), (0.62, -0.52), (0.645, -0.49), (0.62, -0.46),
        (0.62, -0.03), (0.645, 0.00), (0.62, 0.03), (0.62, 0.46), (0.645, 0.49), (0.62, 0.52),
        (0.60, 0.88), (0.44, 1.01), (0.0, 1.04),
    ]
    b.add_lathe(tank_p, segs=20, center_xy=(0.0, 2.18), uv_rect=mr["brushed_stainless"], mat_idx=0, smooth=True, axis="X")
    # Subtly canted (1.8 deg) stainless manhole hatch lid hitting Z = 2.95m!
    hf = b.add_lathe([(0.0, 2.76), (0.22, 2.76), (0.22, 2.92), (0.25, 2.948), (0.0, 2.948)],
                     segs=14, center_xy=(0.04, 0.0), uv_rect=mr["brushed_stainless"], mat_idx=0, smooth=True)
    rm_h = Euler((math.radians(1.8), math.radians(-1.2), 0.0), "XYZ").to_matrix()
    piv_h = Vector((0.04, 0.0, 2.76))
    for v in {v for f in hf for v in f.verts}:
        v.co = piv_h + rm_h @ (v.co - piv_h)
    # Subtly leaning (1.5 deg) steel service ladder w/ one unevenly proud left rail (+14cm!) + angled blue PVC overflow stub!
    for lx, top_l in ((-0.22, 2.52), (0.22, 2.38)):
        b.add_tube([(lx, -0.78, 0.003), (lx + 0.055, -0.78, top_l)], radius=0.018, segs=6, uv_rect=mr["galvanized_steel"], mat_idx=0)
    for rz in (0.36, 0.74, 1.12, 1.50, 1.88, 2.26):
        dx_r = 0.055 * (rz / 2.40)
        b.add_tube([(-0.22 + dx_r, -0.78, rz), (0.22 + dx_r, -0.78, rz + 0.012)], radius=0.013, segs=6, uv_rect=mr["galvanized_steel"], mat_idx=0)
    b.add_tube([(0.68, -0.32, 1.78), (0.68, -0.32, 0.00)], radius=0.038, segs=8, uv_rect=mr["plastic_royal_blue"], mat_idx=0)
    b.add_tube([(0.68, -0.32, 0.84), (0.95, -0.68, 0.84)], radius=0.016, segs=6, uv_rect=mr["galvanized_steel"], mat_idx=0)
    # Asymmetric improvised blue PVC overflow elbow jutting from left tank shoulder
    b.add_tube([(-0.96, -0.20, 2.42), (-1.18, -0.26, 2.38), (-1.22, -0.26, 2.16)], radius=0.026, segs=6, uv_rect=mr["plastic_royal_blue"], mat_idx=0)

    ob = b.to_object("SM_2026_Rooftop_TankCradle_V5", [m_micro, m_conc])
    rep = _save_single(ob, "SM_2026_Rooftop_TankCradle_V5", apply_bevel=False, tier="NONE")
    assert abs(rep["z_min_max"][0]) <= 0.005
    return rep


def build_2026_underpass_display_niche_v5(uvc):
    """
    NEW V5 Quiapo Underpass Recessed Watch/Bookstall Display Niche + Caged Fluorescent Light Cove
    (`3.60m W x 2.18m H x 0.36m D`, <= 850 tris, +0.00 MB VRAM):
    Replaces Shot7's blank grey concrete wall rectangles above the SubwayTile dado w/ authentic Quiapo
    Underpass recessed lit kiosk showcases (M_BRANCH_FakeInterior_2026_V5) behind 26mm stainless security grilles
    + overhead industrial caged fluorescent lighting fixture! Origin: bottom-center of wall plane (Y=0.00).
    """
    reset_scene()
    mats = get_standard_v3_materials()
    m_conc = mats["tile_raw_concrete"]
    m_micro = mats["microprops"]
    m_win2026 = mats["fake_interior_2026_v5"]
    mr = _mr(uvc)

    b = HeroMeshBuilder(tile_width=2.40)
    # 1. Beveled raw-concrete wall niche frame (`X = -1.80..+1.80, Z = 0.00..1.48m`, projects -0.26m proud!)
    b.add_box(-1.80, 1.80, -0.26, 0.06, 0.00, 0.16, (0, 0, 1, 1), mat_idx=0, world_tile=True, tile_scale=2.40, bevel_w=0.65)
    b.add_box(-1.80, 1.80, -0.26, 0.06, 1.32, 1.48, (0, 0, 1, 1), mat_idx=0, world_tile=True, tile_scale=2.40, bevel_w=0.65)
    for sx in (-1.80, 1.60):
        b.add_box(sx, sx + 0.20, -0.26, 0.06, 0.14, 1.34, (0, 0, 1, 1), mat_idx=0, world_tile=True, tile_scale=2.40, bevel_w=0.65)
    # Brushed-stainless inner showcase bevel frame + central vertical mullion dividing 2 stall display windows!
    b.add_box(-1.60, 1.60, -0.20, 0.04, 0.14, 0.20, mr["brushed_stainless"], mat_idx=1, bevel_w=0.0)
    b.add_box(-1.60, 1.60, -0.20, 0.04, 1.26, 1.32, mr["brushed_stainless"], mat_idx=1, bevel_w=0.0)
    b.add_box(-0.06, 0.06, -0.20, 0.04, 0.18, 1.28, mr["brushed_stainless"], mat_idx=1, bevel_w=0.0)
    # 2. Recessed warm-fluorescent M_BRANCH_FakeInterior_2026_V5 watch/bookstall glass backdrops (`UV [0..1]`)!
    b.add_quad_card([(-1.58, -0.04, 0.20), (-0.06, -0.04, 0.20), (-0.06, -0.04, 1.26), (-1.58, -0.04, 1.26)],
                    (0.0, 0.0, 1.0, 1.0), mat_idx=2, smooth=False)
    b.add_quad_card([( 0.06, -0.04, 0.20), ( 1.58, -0.04, 0.20), ( 1.58, -0.04, 1.26), ( 0.06, -0.04, 1.26)],
                    (0.0, 0.0, 1.0, 1.0), mat_idx=2, smooth=False)
    b.add_box(-1.68, 1.68, 0.00, 0.06, 0.12, 1.36, mr["cast_iron_tire_rubber"], mat_idx=1, bevel_w=0.0)
    # 3. Bold >=26mm anti-aliased brushed-stainless security grille bars across showcase glass!
    for gx in (-1.26, -0.82, -0.38, 0.38, 0.82, 1.26):
        b.add_tube([(gx, -0.14, 0.19), (gx, -0.14, 1.27)], radius=0.014, segs=6, uv_rect=mr["brushed_stainless"], mat_idx=1)
    b.add_tube([(-1.58, -0.14, 0.73), (1.58, -0.14, 0.73)], radius=0.015, segs=6, uv_rect=mr["brushed_stainless"], mat_idx=1)
    # 4. Overhead Industrial Caged Fluorescent Light Cove (`Z = 1.72..2.18m`, projects -0.34m from wall!)
    b.add_box(-1.32, 1.32, -0.34, 0.04, 1.98, 2.18, mr["galvanized_steel"], mat_idx=1, bevel_w=0.35)
    b.add_box(-1.26, 1.26, -0.28, -0.04, 1.88, 1.99, mr["amber_capiz_glass"], mat_idx=1, bevel_w=0.0)
    # Fluorescent diffuser glowing panel on underside & front face (`M_BRANCH_FakeInterior_2026_V5`)
    b.add_quad_card([(-1.22, -0.29, 1.88), (1.22, -0.29, 1.88), (1.22, -0.29, 1.98), (-1.22, -0.29, 1.98)],
                    (0.15, 0.15, 0.85, 0.85), mat_idx=2, smooth=False)
    for lx in (-1.18, -0.60, 0.0, 0.60, 1.18):
        b.add_tube([(lx, -0.32, 2.02), (lx, -0.32, 1.84), (lx, -0.02, 1.84)], radius=0.011, segs=6, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1)

    ob = b.to_object("SM_2026_Underpass_DisplayNiche_Light_V5", [m_conc, m_micro, m_win2026])
    return _save_single(ob, "SM_2026_Underpass_DisplayNiche_Light_V5", allow_open=True, tier="TRIM")


def main():
    os.makedirs(PROPS_V3_DIR, exist_ok=True)
    uvc = load_v3_uv_contract()
    sign_spec = load_v3_signage_measurements()
    results = [
        build_karinderya_counter_v3(uvc),
        build_karinderya_backkit_v3(uvc),
        build_imprenta_interior_kit_v3(uvc),
        build_bamboo_scaffolding_4m_v3(uvc),
        build_rooftop_water_tank_tripod_v3(uvc),
        build_rooftop_hdpe_drums_v3(uvc),
        build_typhoon_ballast_kit_v3(uvc),
        build_chb_pallet_0p85m_v3(uvc),
        build_crooked_pvc_downspout_v3(uvc),
        build_rooftop_antenna_dish_v3(uvc),
    ]
    results.extend(build_refreshed_street_props_v3(uvc))
    results.append(build_signboard_3d_kit_v3(uvc, sign_spec))
    results.append(build_decal_manila_murals_v3(uvc))
    results.append(build_estero_quay_bollard_v4(uvc))
    results.append(build_draped_banner_v4(uvc))
    # NEW V5 Blind-Arch, Colonial Awning, Rooftop & Quiapo Underpass Dressing Props (+0.00 MB VRAM!)
    results.append(build_1896_shopfront_arch_insert_v5(uvc))
    results.append(build_1896_colonial_awning_canvas_v5(uvc))
    results.append(build_2026_rooftop_acrack_laundry_v5(uvc))
    results.append(build_2026_rooftop_tank_cradle_v5(uvc))
    results.append(build_2026_underpass_display_niche_v5(uvc))

    out_json = os.path.join(SCRIPTS_V3_DIR, "report_v3_props_signs_murals.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps([{"name": r["name"], "tris": r["tris"], "fbx_kb": r["fbx_kb"]} for r in results], indent=2))


if __name__ == "__main__":
    main()

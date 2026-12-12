r"""
BRANCH V6.2 Phase 3 — Organic Imperfection & Anti-Alignment Companion Variants (`kit_v62_imperfect.py` — 6 FBXs).

Strictly locked to `#222` Riot VALORANT Art Direction (clean hand-crafted macro/mid-scale asymmetry — ZERO
noisy vertex jitter!) and `#253` (6 NEW anti-alignment companion FBXs in `Foundations_V5/` with exact same
modular footprints + `+22 mm` watertight overlap flanges, broken skylines so adjacent bays NEVER align,
planar UV2 on curbs/floors, and 100% flat smooth UCX colliders!):
  1. `SM_1896_BahayNaBato_Std_4m_ImperfectB_V6.fbx`
  2. `SM_1896_BahayNaBato_Low_4m_ImperfectB_V6.fbx`
  3. `SM_2026_Shopfront_Low_SariSari_4m_ImperfectB_V6.fbx`
  4. `SM_2026_Shopfront_Std_HalfRolap_4m_ImperfectB_V6.fbx`
  5. `SM_2026_Shopfront_UnfinishedCHB_ImperfectB_V6.fbx`
  6. `SM_Street_CurbBullnose_Chipped_4m_V6.fbx`
"""

import math

from kit_1896_v3 import _add_2f_volada_curved
from kit_2026_v3 import _add_typhoon_tire
from v3_arch_lib import (
    EXPORT_V5_FOUND_DIR,
    V3ArchBuilder,
    add_ucx_box,
    export_and_audit_v3,
    finalize_v3_arch_mesh,
    reset_scene,
)

T1896 = "M_BRANCH_Trim1896_V3"
STUCCO = "M_BRANCH_Tile_Stucco1896_V3"
PIEDRA = "M_BRANCH_Tile_PiedraChina_V3"
TEJA = "M_BRANCH_Tile_Teja_V3"

T2026 = "M_BRANCH_Trim2026_V3"
CONC = "M_BRANCH_Tile_RawConcrete_V3"
CHB = "M_BRANCH_Tile_CHB_V3"
YERO = "M_BRANCH_Tile_Yero_V3"
LRT_BLUE = "M_BRANCH_LRT_BlueSteel_V3"

NEOPRENE_U = (0.02, 0.48)
STAINLESS_U = (0.52, 0.98)


# ===========================================================================
# 1. SM_1896_BahayNaBato_Std_4m_ImperfectB_V6
#    Stepped parapet (-24cm on right half), proud chipped stone quoin, slightly leaning balcony awning, ajar capiz!
# ===========================================================================
def build_bahay_std_imperfect_b_v6():
    name = "SM_1896_BahayNaBato_Std_4m_ImperfectB_V6"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, YERO])
    y0, y1 = 0.0, 0.65

    # 1F battered zocalo w/ proud chipped stone corner quoin on left (-2.00..-1.36) & asymmetric arch shift (-0.06m)
    b.add_battered_zocalo(-2.00, -0.94, y0, y1, 0.0, 0.76, proj=0.11, mat_name=T1896)
    b.add_battered_zocalo(0.84, 2.00, y0, y1, 0.0, 0.72, proj=0.10, mat_name=T1896)
    b.add_box(-0.96, 0.86, y0 + 0.02, y1, 0.0, 0.16, T1896, "stone", grime=1.0, ao_bias=0.86)
    # Proud chipped dressed-stone corner quoin stack along left pier (staggered >=15mm clear of zocalo/seam -> 0 coplanar!)
    b.add_chipped_corner_box(-1.98, -1.46, y0 - 0.16, y0 + 0.12, -0.018, 0.80, T1896, "stone",
                             chip_specs=[((-1, -1, 1), 0.115), ((1, -1, 1), 0.065)], grime=1.0, ao_bias=0.92)
    for qz in (1.18, 1.86, 2.54):
        b.add_chipped_corner_box(-1.98, -1.60, y0 - 0.055, y0 + 0.12, qz - 0.16, qz + 0.16, T1896, "stone",
                                 chip_specs=[((1, -1, 1), 0.050)] if qz < 2.0 else [], grime=0.0, ao_bias=0.93, bevel=False)

    b.add_box(-2.00, -0.94, y0, y1, 0.74, 2.13, STUCCO, "full", peel=0.82, grime=0.4, tint=0.52, ao_bias=0.96, subdiv_m=1.0)
    b.add_box(0.84, 2.00, y0, y1, 0.70, 2.13, STUCCO, "full", peel=0.78, grime=0.4, tint=0.48, ao_bias=0.96, subdiv_m=1.0)
    b.add_arch_opening(-0.05, r_in=0.89, r_out=1.24, z_spring=2.12, z_top=3.48,
                       x_min=-2.00, x_max=2.00, y0=y0, y1=y1,
                       mat_trim=T1896, mat_wall=STUCCO, n_seg=12, keystone=True, impost=True, wall_band="full")
    b.add_stucco_relief_patch(1.04, 1.78, y0, 1.05, 2.08, STUCCO, depth=0.028, seed=61.4)

    # Recessed narra door w/ one leaf slightly recessed/settled
    b.add_box(-0.96, 0.86, y0 + 0.36, y1, 0.14, 3.08, T1896, "narra", grime=0.8, ao_bias=0.72, subdiv_m=1.0)
    for dx in (-0.78, -0.05, 0.70):
        b.add_box(dx - 0.07, dx + 0.07, y0 + 0.30, y0 + 0.40, 0.16, 2.24, T1896, "narra", grime=0.5, ao_bias=0.78, bevel=False)
    for dz in (0.48, 1.32, 2.12):
        b.add_box(-0.88, 0.78, y0 + 0.31, y0 + 0.40, dz - 0.06, dz + 0.06, T1896, "narra", grime=0.2, ao_bias=0.80, bevel=False)

    # Stepped moldura belt + curved 2F volada w/ WIDE AJAR shutter & V8.2 roof-safe STEPPED PARAPET (<=7.76m, never pierces 7.80m HippedRoof!)
    b.add_ogee_moldura(-2.02, 2.02, y0, 3.44, 3.70, proj=0.16, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    _add_2f_volada_curved(b, -2.00, 2.00, y0, y1, z_base=3.68, z_top=7.48, open_shutter=True, cantilever=0.80, corner_tint=0.48)

    # Stepped taller colonial parapet crest on LEFT half ONLY (Z=7.46 -> 7.70m, +22cm step while staying <= 7.76m under overhanging HippedRoof!)
    b.add_box(-1.98, 0.22, -0.82, y1 - 0.015, 7.46, 7.70, STUCCO, "full", peel=0.45, grime=0.0, tint=0.48, ao_bias=0.94)
    b.add_ogee_moldura(-2.04, 0.28, -0.82, 7.62, 7.76, proj=0.12, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    # Slightly leaning (1.8 deg) corrugated metal rain awning sheltering the 2F capiz bay!
    b.add_uneven_yero_canopy(-1.68, 1.68, -1.48, -0.76, 6.72, 7.12, mat_name=YERO, sag_z=0.036, slant_z=-0.068, sheet_jut=0.062, n_sheets=3, seed=6.1)
    b.add_seam_backing_flanges(-2.00, 2.00, y0, y1, 0.0, 7.46, STUCCO, "full", ext_x=0.022, base_tuck=0.032)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, overhang_z=3.68, overhang_y_lt=0.25, grime_max_z=0.70, planar_uv2=True,
                          imperfect={"seed": 61, "sag_z": 0.044, "slant_deg": -1.25, "swell_y": 0.020, "top_slope_z": -0.042, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.0, 2.0, -0.05, 0.65, 0.0, 3.70),
        add_ucx_box(name, 2, -2.0, 2.0, -0.84, 0.65, 3.68, 7.76),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=4200, min_z_check=7.65, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 2. SM_1896_BahayNaBato_Low_4m_ImperfectB_V6
#    Stepped +22cm stucco corner turret cap, sagging overhanging timber eave, thicker asymmetric left pier!
# ===========================================================================
def build_bahay_low_imperfect_b_v6():
    name = "SM_1896_BahayNaBato_Low_4m_ImperfectB_V6"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, TEJA])
    y0, y1 = 0.0, 0.65

    b.add_battered_zocalo(-2.00, 2.00, y0, y1, 0.0, 0.72, proj=0.11, mat_name=T1896)
    # Thicker asymmetric left stone/stucco pier (X=-2.00..-0.62 -> +12cm wider than right pier +0.80..2.00!)
    b.add_box(-2.00, -0.62, y0 - 0.03, y1, 0.70, 3.22, STUCCO, "full", peel=0.80, grime=0.35, tint=0.62, ao_bias=0.96, subdiv_m=1.1)
    b.add_box(0.80, 2.00, y0, y1, 0.70, 3.22, STUCCO, "full", peel=0.72, grime=0.35, tint=0.65, ao_bias=0.96, subdiv_m=1.1)
    b.add_box(-0.66, 0.84, y0, y1, 0.70, 1.06, STUCCO, "full", peel=0.65, grime=0.3, tint=0.65, ao_bias=0.95)
    b.add_box(-0.66, 0.84, y0, y1, 2.52, 3.22, STUCCO, "full", peel=0.45, grime=0.0, tint=0.65, ao_bias=0.94)
    # Chipped thick left pier stone base + layered plaster break patch (staggered clear of zocalo X/Z -> 0 coplanar!)
    b.add_chipped_corner_box(-1.98, -1.42, y0 - 0.16, y0 + 0.12, -0.018, 0.78, T1896, "stone",
                             chip_specs=[((-1, -1, 1), 0.110)], grime=1.0, ao_bias=0.92)
    b.add_stucco_relief_patch(-1.76, -0.82, y0 - 0.03, 1.25, 2.55, STUCCO, depth=0.026, seed=62.3)

    # Off-center colonial 1F window w/ curved iron rejas na buntis
    b.add_ogee_moldura(-0.76, 0.94, y0, 0.94, 1.08, proj=0.12, mat_name=T1896, band="moldura_zocalo", y_back=y0 + 0.36)
    b.add_ogee_moldura(-0.76, 0.94, y0, 2.50, 2.70, proj=0.10, mat_name=T1896, band="moldura_zocalo", y_back=y0 + 0.36)
    b.add_box(-0.64, 0.82, y0 + 0.34, y1, 1.04, 2.54, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.72)
    for i in range(6):
        gx = -0.48 + i * (1.14 / 5.0)
        path = [(gx, y0 + 0.10, 2.52), (gx, y0 + 0.08, 1.98), (gx, y0 - 0.04, 1.68),
                (gx, y0 - 0.19, 1.44), (gx, y0 - 0.15, 1.24), (gx, y0 + 0.05, 1.05)]
        b.add_tube_path(path, radius=0.017, segs=6, mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.84)
    for gy, gz in ((y0 + 0.08, 2.16), (y0 - 0.18, 1.44)):
        b.add_box(-0.66, 0.84, gy - 0.022, gy + 0.022, gz - 0.024, gz + 0.024,
                  T1896, "wrought_iron_rejas", grime=0.0, ao_bias=0.84, bevel=False)

    b.add_ogee_moldura(-2.02, 2.02, y0, 3.18, 3.44, proj=0.16, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    _add_2f_volada_curved(b, -2.00, 2.00, y0, y1, z_base=3.42, z_top=6.78,
                          open_shutter=False, cantilever=0.68, jalousie_retrofit=False, corner_tint=0.60)

    # Stepped +22cm stucco corner turret parapet cap on LEFT corner (Z=6.76..7.06m) + Baroque finial + sagging timber eave skirt!
    b.add_box(-1.98, -0.58, -0.74, y1 - 0.015, 6.76, 7.04, STUCCO, "full", peel=0.40, grime=0.0, tint=0.58, ao_bias=0.95)
    b.add_ogee_moldura(-2.06, -0.54, -0.74, 6.96, 7.12, proj=0.12, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    b.add_baroque_urn(-1.82, -0.52, 7.10, height=0.34, r_belly=0.14, segs=10, mat_name=T1896, band="stone")
    # Sagging overhanging terracotta eave strip along right section (-0.56..2.02) w/ uneven protruding narra rafter tails!
    eave_yz = [(-1.32, 6.54), (-0.64, 6.96), (-0.64, 6.80), (-1.32, 6.42)]
    b.add_prism_yz(eave_yz, -0.58, 2.02, TEJA, "full", grime=0.0, ao_bias=0.93, bevel=False)
    for k, rx in enumerate((-0.40, 0.15, 0.72, 1.28, 1.82)):
        jut = 0.06 if k % 2 == 0 else -0.02
        b.add_box(rx - 0.045, rx + 0.045, -1.26 - jut, -0.60, 6.38, 6.52, T1896, "narra", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_seam_backing_flanges(-2.00, 2.00, y0, y1, 0.0, 6.74, STUCCO, "full", ext_x=0.022, base_tuck=0.032)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, overhang_z=3.42, overhang_y_lt=0.25, grime_max_z=0.70,
                          imperfect={"seed": 62, "sag_z": 0.048, "slant_deg": 1.15, "swell_y": 0.019, "top_slope_z": -0.038, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.0, 2.0, -0.05, 0.65, 0.0, 3.44),
        add_ucx_box(name, 2, -2.0, 2.0, -0.74, 0.65, 3.42, 7.12),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=4200, min_z_check=7.00, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 3. SM_2026_Shopfront_Low_SariSari_4m_ImperfectB_V6
#    Unfinished stepped CHB parapet on right w/ rebar stubs, slanted 2.0-deg yero canopy, thicker poured left col, excess beam lip!
# ===========================================================================
def build_shopfront_low_sarisari_imperfect_b_v6():
    name = "SM_2026_Shopfront_Low_SariSari_4m_ImperfectB_V6"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, CHB, YERO, T1896])

    # Noticeably thicker poured-concrete left column (0.24m) w/ chipped base vs slimmer right column (0.16m)!
    b.add_chipped_corner_box(-2.06, -1.54, -0.82, -0.28, 0.0, 0.44, T2026, "concrete_rc",
                             chip_specs=[((-1, -1, 1), 0.105)], grime=1.0, ao_bias=0.90)
    b.add_chamfered_column(-1.80, -0.55, 0.240, 0.240, 0.04, 0.42, 3.04, CONC, "full", grime=0.8, ao_bias=0.92)
    b.add_chamfered_column(-1.80, -0.55, 0.290, 0.290, 0.05, 3.02, 3.24, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_chamfered_column(1.82, -0.55, 0.190, 0.190, 0.05, 0.0, 0.44, T2026, "concrete_rc", grime=1.0, ao_bias=0.90)
    b.add_chamfered_column(1.82, -0.55, 0.160, 0.160, 0.04, 0.42, 3.04, CONC, "full", grime=0.8, ao_bias=0.92)
    b.add_chamfered_column(1.82, -0.55, 0.210, 0.210, 0.05, 3.02, 3.24, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_box(-2.00, 2.00, 0.10, 0.65, 0.0, 3.25, CONC, "full", peel=0.60, grime=1.0, tint=0.45, ao_bias=0.84, subdiv_m=1.2)

    # Battered serving counter w/ chipped right counter lip & steel rehas
    ctr_yz = [(-0.58, 0.0), (0.14, 0.0), (0.14, 1.04), (-0.50, 1.04), (-0.50, 0.34), (-0.58, 0.28)]
    b.add_prism_yz(ctr_yz, -1.62, 1.68, CHB, "full", grime=1.0, ao_bias=0.90)
    b.add_chipped_corner_box(-1.68, 1.74, -0.68, 0.14, 1.01, 1.11, T2026, "concrete_rc",
                             chip_specs=[((1, -1, 1), 0.068)], grime=0.0, ao_bias=0.95)
    for gx in (-1.32, -0.88, -0.44, 0.0, 0.44, 0.88, 1.32):
        b.add_cylinder((gx, -0.46, 1.08), (gx, -0.46, 2.58), 0.016, 0.016, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.84)
    for gz in (1.55, 2.05):
        b.add_box(-1.62, 1.68, -0.48, -0.44, gz - 0.018, gz + 0.018, T2026, "truss_steel", grime=0.0, ao_bias=0.84, bevel=False)

    # Slanted 2.0-deg corrugated yero canopy (noticeable downward slope right->left + proud jutting sheet!) + excess concrete beam lip!
    b.add_uneven_yero_canopy(-1.98, 1.98, -1.50, -0.40, 2.46, 3.12, mat_name=YERO, sag_z=0.040, slant_z=0.135, sheet_jut=0.075, n_sheets=3, seed=6.3)
    b.add_excess_pour_lip(-1.94, 1.94, -0.62, 3.24, T2026, band="concrete_rc", seed=63.1, max_proj=0.075, max_drop=0.084)
    for sx, sz_end in ((-1.74, 2.45), (1.74, 2.58)):
        b.add_cylinder((sx, -0.55, 2.15), (sx, -1.38, sz_end), 0.028, 0.024, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)

    # 2F Raw CHB wall (3.20..5.85m) w/ shifted window & tapered concrete drip-hood
    b.add_box(-2.00, 2.00, -0.60, 0.65, 3.20, 5.85, CHB, "full", peel=0.52, grime=0.0, tint=0.45, ao_bias=0.94, subdiv_m=1.25)
    b.add_box(-1.12, 0.68, -0.68, -0.54, 4.10, 4.22, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_box(-1.04, 0.60, -0.64, -0.52, 4.20, 5.30, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_prism_yz([(-0.92, 5.26), (-0.54, 5.26), (-0.54, 5.48), (-0.92, 5.36)], -1.16, 0.72, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, bevel=False)

    # V8.2 Roof-Piercing Fix: Trim sloped Yero roof cleanly to X=[-2.04, +0.44] so stepped CHB parapet (X=[+0.44, +1.98])
    # and upper formwork board (X=[+0.96, +1.96]) abut cleanly with 0.000m CHB/timber piercing through the roof!
    b.add_prism_yz([(-0.60, 5.80), (0.64, 5.80), (0.64, 6.41), (-0.60, 6.00)],
                   -1.98, 0.42, CHB, "full", peel=0.38, grime=0.0, tint=0.45, ao_bias=0.92, bevel=False)
    roof_yz = [(-1.34, 5.76), (0.72, 6.44), (0.72, 6.52), (-1.34, 5.84)]
    b.add_prism_yz(roof_yz, -2.04, 0.44, YERO, "full", grime=0.0, ao_bias=0.93, bevel=False)
    _add_typhoon_tire(b, -0.95, -0.52, 6.08)
    b.add_unfinished_chb_stepped_course(-0.62, 0.64, 5.84, [(0.44, 1.98, 0.56), (1.00, 1.98, 0.96)],
                                        mat_name=CHB, add_formwork=False, formwork_mat=T1896)
    # Clean wooden formwork board strictly on upper CHB step (X>=0.96 -> 0.52m clear of sloped Yero roof!)
    b.add_box(0.96, 1.96, -0.66, -0.58, 6.66, 6.82, T1896, "narra", grime=0.0, ao_bias=0.88, bevel=False)
    b.add_box(1.66, 2.00, -0.64, -0.28, 5.82, 6.90, CONC, "full", grime=0.0, ao_bias=0.94)
    b.add_abang_rebar_cage(1.83, -0.46, 6.88, height=0.88, mat_name=T2026, seed_idx=1)

    b.add_seam_backing_flanges(-2.00, 2.00, 0.10, 0.65, 0.0, 3.25, CONC, "full", ext_x=0.022, base_tuck=0.032)
    b.add_seam_backing_flanges(-2.00, 2.00, -0.60, 0.65, 3.20, 5.84, CHB, "full", ext_x=0.022, base_tuck=0.0)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, overhang_z=2.60, grime_max_z=0.70, planar_uv2=True,
                          imperfect={"seed": 63, "sag_z": 0.032, "slant_deg": -1.30, "swell_y": 0.018, "top_slope_z": 0.040, "x_seam_lock": 1.92})
    cols = [add_ucx_box(name, 1, -2.00, 2.00, -0.65, 0.65, 0.0, 6.90)]
    return export_and_audit_v3(name, ob, cols, tri_limit=3000, min_z_check=7.20, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 4. SM_2026_Shopfront_Std_HalfRolap_4m_ImperfectB_V6
#    Crooked lower partially-raised rolap shutter, asymmetric +18cm taller left parapet & slab lip, chipped base, left PVC!
# ===========================================================================
def build_shopfront_std_half_rolap_imperfect_b_v6():
    name = "SM_2026_Shopfront_Std_HalfRolap_4m_ImperfectB_V6"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, CHB, YERO])

    # Reversed asymmetric columns (right thicker 0.23m vs left 0.175m) + chipped lower-left plinth!
    for cx, hw_c in ((-1.80, 0.175), (1.80, 0.230)):
        b.add_chamfered_column(cx, -1.15, hw_c, hw_c, 0.04, 0.0, 3.55, CONC, "full", grime=1.0, ao_bias=0.92)
        b.add_chamfered_column(cx, -1.15, hw_c + 0.02, hw_c + 0.02, 0.04, 0.0, 0.80, T2026, "curb_yb", grime=1.0, ao_bias=0.94, bevel=False)
    b.add_chipped_corner_box(-2.00, -1.60, -1.36, -0.94, -0.01, 0.82, T2026, "curb_yb",
                             chip_specs=[((1, -1, 1), 0.105)], grime=1.0, ao_bias=0.92, bevel=False)
    b.add_box(-2.00, 2.00, 0.05, 0.55, 0.0, 3.55, CONC, "full", peel=0.58, grime=1.0, tint=0.45, ao_bias=0.84, subdiv_m=1.25)
    for jx in (-1.56, 1.56):
        b.add_box(jx - 0.04, jx + 0.04, -0.02, 0.12, 0.0, 3.25, T2026, "truss_steel", grime=1.0, ao_bias=0.82, bevel=False)

    # Crooked jammed half-raised rolap shutter (lowered to 1.65m & tilted 2.2 deg!) + curved drum shroud
    b.add_box(-1.54, 1.54, -0.02, 0.08, 1.65, 3.14, T2026, "rolap_steel", grime=0.0, ao_bias=0.82,
              rot_euler=(0.0, math.radians(-2.2), 0.0), pivot=(0.0, 0.03, 2.40), bevel=False)
    b.add_curved_vault_shell(span_half=0.22, rise_h=0.16, thickness=0.04, length_0=-1.62, length_1=1.62,
                             z_eave=3.14, segs=8, axis="X", mat_name=T2026, band="truss_steel", ao_bias=0.82)

    # Asymmetric cantilevered 2F slab lip (+16cm taller concrete fascia on left half!) + heavy excess pour drip-lip!
    b.add_box(-2.00, 2.00, -1.38, 0.55, 3.50, 3.88, CONC, "full", grime=0.0, ao_bias=0.88, subdiv_m=1.3)
    b.add_box(-2.00, 0.10, -1.44, -1.04, 3.12, 3.74, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_box(0.08, 2.00, -1.42, -1.04, 3.18, 3.58, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_excess_pour_lip(-1.90, 1.90, -1.44, 3.56, T2026, band="concrete_rc", seed=64.2, max_proj=0.072, max_drop=0.078)
    b.add_prism_yz([(-1.38, 3.56), (-2.30, 3.46), (-2.30, 3.56), (-1.82, 3.74), (-1.38, 3.84)],
                   -2.02, 2.02, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, bevel=False, smooth_deg=46.0)

    # 2F wall + V8.2 Roof-Piercing Fix: Left half (X=[-2.02, +0.18]) is a clean stepped flat concrete parapet roof terrace,
    # while Right half (X=[+0.18, +2.04]) carries the sloped Yero roof cleanly abutting the parapet wall (0.000m concrete piercing Yero!)
    b.add_box(-2.00, 2.00, -1.36, 0.55, 3.86, 5.05, CHB, "full", peel=0.48, grime=0.0, tint=0.50, ao_bias=0.92, subdiv_m=1.25)
    b.add_box(-2.00, 2.00, -1.36, 0.55, 5.03, 7.64, CONC, "full", peel=0.42, grime=0.0, tint=0.50, ao_bias=0.94, subdiv_m=1.25)
    # Left half stepped concrete parapet enclosure (X=-2.02..+0.18, Y=-1.40..+0.55, Z=7.62..8.12 + coping 8.06..8.20!)
    b.add_box(-2.02, 0.18, -1.40, 0.55, 7.62, 8.02, CONC, "full", grime=0.0, ao_bias=0.94)
    b.add_box(-2.02, 0.18, -1.40, -1.06, 8.00, 8.12, CONC, "full", grime=0.0, ao_bias=0.95)
    b.add_box(-2.04, 0.20, -1.45, -1.02, 8.08, 8.20, T2026, "concrete_rc", grime=0.0, ao_bias=0.96, bevel=False)
    for wx in (-0.95, 0.72):
        b.add_box(wx - 0.58, wx + 0.58, -1.44, -1.28, 4.92, 5.06, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, bevel=False)
        b.add_box(wx - 0.52, wx + 0.52, -1.40, -1.24, 5.04, 6.40, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)
        b.add_prism_yz([(-1.68, 6.36), (-1.28, 6.36), (-1.28, 6.58), (-1.68, 6.46)],
                       wx - 0.64, wx + 0.64, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, bevel=False)
    b.add_box(0.88, 1.48, -1.56, -1.32, 4.38, 4.86, T2026, "truss_steel", grime=0.0, ao_bias=0.84, bevel=False)

    # Right half (X=[+0.18, +2.04]): watertight concrete attic gable wedge + sloped Yero roof + proud replacement sheet!
    b.add_prism_yz([(-1.36, 7.60), (0.55, 7.60), (0.55, 8.44), (-1.36, 7.84)],
                   0.18, 1.98, CONC, "full", peel=0.30, grime=0.0, tint=0.48, ao_bias=0.92, bevel=False)
    b.add_prism_yz([(-2.06, 7.62), (0.60, 8.46), (0.60, 8.54), (-2.06, 7.70)], 0.18, 2.04, YERO, "full", grime=0.0, ao_bias=0.93, bevel=False)
    b.add_prism_yz([(-2.12, 7.59), (0.20, 8.34), (0.20, 8.39), (-2.12, 7.65)], 0.48, 1.78, YERO, "full", grime=0.0, ao_bias=0.96, bevel=False)
    b.add_alulod_gutter(0.18, 2.00, -2.14, 7.56, mat_name=T2026, band="truss_steel", downspout_x=None)
    pipe_pts = [(-1.82, -1.44, 7.62), (-1.82, -1.44, 3.84),
                (-1.82, -1.04, 3.44), (-1.82, -1.04, 0.16), (-1.82, -1.24, 0.06)]
    b.add_tube_path(pipe_pts, radius=0.046, segs=6, mat_name=T2026, band="truss_steel", grime=0.6, ao_bias=0.88)
    for sz_c, sy_c in ((6.20, -1.44), (4.60, -1.44), (2.40, -1.04), (1.00, -1.04)):
        b.add_box(-1.90, -1.74, sy_c - 0.06, sy_c + 0.06, sz_c - 0.025, sz_c + 0.025, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.86, bevel=False)
    b.add_box(-1.98, -1.66, -1.42, -0.98, 0.0, 0.10, T2026, "concrete_rc", grime=1.0, ao_bias=0.88)
    b.add_seam_backing_flanges(-2.00, 2.00, 0.05, 0.55, 0.0, 3.55, CONC, "full", ext_x=0.022, base_tuck=0.032)
    b.add_seam_backing_flanges(-2.00, 2.00, -1.36, 0.55, 3.86, 7.62, CONC, "full", ext_x=0.022, base_tuck=0.0)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, overhang_z=3.50, grime_max_z=0.70, planar_uv2=True,
                          imperfect={"seed": 64, "sag_z": 0.038, "slant_deg": 1.15, "swell_y": 0.017, "top_slope_z": -0.038, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, 0.0, 0.55, 0.0, 3.55),
        add_ucx_box(name, 2, -2.02, -1.58, -1.38, -0.92, 0.0, 3.55),
        add_ucx_box(name, 3, 1.58, 2.02, -1.38, -0.92, 0.0, 3.55),
        add_ucx_box(name, 4, -2.02, 2.02, -1.42, 0.55, 3.50, 8.54),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3800, min_z_check=8.40, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 5. SM_2026_Shopfront_UnfinishedCHB_ImperfectB_V6
#    Jagged half-built 2F/3F CHB right corner stub w/ protruding formwork boards, bent rebar cage & right-side draped tarp!
# ===========================================================================
def build_shopfront_unfinished_chb_imperfect_b_v6():
    name = "SM_2026_Shopfront_UnfinishedCHB_ImperfectB_V6"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, CHB, LRT_BLUE, T1896])

    # Asymmetric ground portico columns (right thicker 0.23m w/ chipped base plinth vs left 0.175m!)
    b.add_chamfered_column(-1.80, -1.10, 0.175, 0.175, 0.04, 0.0, 3.55, CONC, "full", grime=1.0, ao_bias=0.92)
    b.add_chipped_corner_box(1.55, 2.05, -1.35, -0.85, 0.0, 0.72, CONC, "full",
                             chip_specs=[((1, -1, 1), 0.115)], grime=1.0, ao_bias=0.90)
    b.add_chamfered_column(1.80, -1.10, 0.230, 0.230, 0.04, 0.70, 3.55, CONC, "full", grime=0.6, ao_bias=0.92)
    b.add_box(-2.00, 2.00, 0.0, 0.60, 0.0, 3.55, CONC, "full", peel=0.65, grime=1.0, tint=0.45, ao_bias=0.86, subdiv_m=1.2)
    b.add_box(-1.58, 1.58, -0.06, 0.06, 1.35, 3.16, T2026, "rolap_steel", grime=0.0, ao_bias=0.82,
              rot_euler=(0.0, math.radians(1.6), 0.0), pivot=(0.0, 0.0, 2.25), bevel=False)

    # Irregular poured concrete 'buhos' 2F slab w/ heavy excess concrete mortar drip-lip!
    b.add_box(-2.02, 2.02, -1.38, 0.60, 3.50, 3.74, CONC, "full", grime=0.0, ao_bias=0.88)
    b.add_excess_pour_lip(-1.92, 1.92, -1.38, 3.60, T2026, band="concrete_rc", seed=65.4, max_proj=0.080, max_drop=0.085)

    # 2F CHB half-built asymmetric facade (low unfinished left wall to 6.15m, tall stepped right corner tower to 8.45m!)
    b.add_box(-2.00, 2.00, -1.30, 0.60, 3.72, 6.20, CHB, "full", peel=0.40, grime=0.0, tint=0.50, ao_bias=0.93, subdiv_m=1.25)
    # Jagged stepped unfinished CHB masonry rising asymmetrically on RIGHT half (X=-0.35..+1.98 -> Z=6.18..8.25m!)
    b.add_unfinished_chb_stepped_course(-1.30, 0.58, 6.18,
                                        [(-0.35, 1.98, 0.92), (0.35, 1.98, 1.55), (0.98, 1.98, 2.05)],
                                        mat_name=CHB, add_formwork=True, formwork_mat=T1896)
    # Corner RC columns with mismatched unfinished pour heights (staggered 18mm inside ±2.02 slab -> 0 coplanar!)
    b.add_box(-1.99, -1.62, -1.34, -0.96, 3.74, 7.15, CONC, "full", grime=0.0, ao_bias=0.94)
    b.add_box( 1.62,  1.99, -1.34, -0.96, 3.74, 8.50, CONC, "full", grime=0.0, ao_bias=0.94)
    b.add_box(-1.99, -1.62,  0.22,  0.58, 3.74, 6.95, CONC, "full", grime=0.0, ao_bias=0.92)
    b.add_box( 1.62,  1.99,  0.22,  0.58, 3.74, 8.28, CONC, "full", grime=0.0, ao_bias=0.92)
    b.add_abang_rebar_cage(-1.82, -1.16, 7.13, height=1.28, mat_name=T2026, seed_idx=2)
    b.add_abang_rebar_cage( 1.82, -1.16, 8.48, height=1.18, mat_name=T2026, seed_idx=0)
    b.add_abang_rebar_cage(-1.82,  0.42, 6.93, height=1.05, mat_name=T2026, seed_idx=3)
    b.add_abang_rebar_cage( 1.82,  0.42, 8.26, height=1.12, mat_name=T2026, seed_idx=1)

    # Unfitted raw CHB window void on left + protruding wooden formwork board anchored 8cm deep into CHB wall at Z=6.24m!
    b.add_box(-1.32, -0.34, -1.36, -1.20, 4.65, 5.88, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.70, bevel=False)
    b.add_box(-2.14, 0.25, -1.42, -1.22, 6.08, 6.32, T1896, "narra", grime=0.0, ao_bias=0.88,
              rot_euler=(0.0, math.radians(1.9), 0.0), pivot=(-0.95, -1.32, 6.20), bevel=False)

    # Scaffolding & wind-draped royal-blue trapal on RIGHT half (reverses standard left tarp -> zero repetition!)
    for sx in (-0.15, 1.72):
        b.add_cylinder((sx, -1.84, 3.60), (sx - 0.04, -1.84, 7.60), 0.036, 0.034, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
        for hz in (3.70, 5.45, 7.18):
            b.add_cylinder((sx, -1.84, hz), (sx, -1.26, hz), 0.030, 0.030, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)
    for hz in (3.75, 5.45, 7.18):
        b.add_cylinder((-0.20, -1.84, hz), (1.76, -1.84, hz), 0.032, 0.032, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
    b.add_sculpted_draped_tarp(-0.12, 1.70, -1.90, 3.88, 7.05, mat_name=LRT_BLUE, nx=6, nz=8, billow_y=0.12, seed=4.7)

    b.add_seam_backing_flanges(-2.00, 2.00, 0.0, 0.60, 0.0, 3.55, CONC, "full", ext_x=0.022, base_tuck=0.032)
    b.add_seam_backing_flanges(-2.00, 2.00, -1.30, 0.60, 3.72, 6.18, CHB, "full", ext_x=0.022, base_tuck=0.0)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, overhang_z=3.50, grime_max_z=0.70,
                          imperfect={"seed": 65, "sag_z": 0.028, "slant_deg": -1.35, "swell_y": 0.019, "top_slope_z": 0.044, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, 0.0, 0.60, 0.0, 3.55),
        add_ucx_box(name, 2, -2.02, 2.02, -1.36, 0.60, 3.50, 8.50),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=4800, min_z_check=9.20, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 6. SM_Street_CurbBullnose_Chipped_4m_V6
#    2 broken/chipped 3D curb corners + subtle 1.5cm settled tilt across 4m stones, planar UV2, 100% flat UCX!
# ===========================================================================
def build_curb_bullnose_chipped_4m_v6():
    name = "SM_Street_CurbBullnose_Chipped_4m_V6"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, T1896])

    # 4 individual 1.0m Manila concrete/granite curb blocks with 2 prominent carved 3D broken/chipped corners
    # AND realistic 1.0-1.5cm settled height/tilt variation along the 4m run (UCX stays 100% smooth & flat at Z=0.18!)
    curb_blocks = [
        # (x0, x1, dz_settle, y_shift, chips)
        (-2.00, -1.01,  0.000,  0.000, []),
        (-0.99, -0.01, -0.014, -0.008, [((-1, -1, 1), 0.105), ((1, -1, 1), 0.068)]),
        ( 0.01,  0.99,  0.004,  0.006, [((1, -1, 1), 0.095)]),
        ( 1.01,  2.00, -0.008, -0.004, [((-1, -1, 1), 0.055)]),
    ]
    for x0, x1, dz_s, dy_s, chips in curb_blocks:
        # Chamfered/chipped curb block (`Y=0..0.30, Z=0..0.18+dz_s`) with clean beveled front lip!
        b.add_chipped_corner_box(x0, x1, 0.0 + dy_s, 0.30 + dy_s, -0.02, 0.18 + dz_s,
                                 T2026, "concrete_rc", chip_specs=chips, grime=1.0, ao_bias=0.93, bevel=True)
    # Recessed mortar joint spine sealing gaps between the 4 settled curb blocks (0 daylight cracks!)
    b.add_box(-2.00, 2.00, 0.05, 0.28, -0.03, 0.145, T1896, "stone", grime=1.0, ao_bias=0.84, bevel=False)
    # Street gutter apron (Y=-0.28..0.02) + walkable concrete sidewalk slab (Y=0.28..2.00, flush Z=0.180, planar UV2!)
    b.add_box(-2.00, 2.00, -0.28, 0.04, -0.04, 0.012, T2026, "concrete_rc", grime=1.0, ao_bias=0.86, bevel=False)
    b.add_box(-2.00, 2.00, 0.28, 2.00, -0.03, 0.180, CONC, "full", peel=0.45, grime=0.65, tint=0.45, ao_bias=0.95, subdiv_m=0.65, bevel=False)
    # Recessed +22mm X-end overlap tongues (zero 1px sidewalk/curb seams!)
    for ex0, ex1 in ((-2.022, -1.97), (1.97, 2.022)):
        b.add_box(ex0, ex1, 0.04, 1.98, -0.02, 0.162, CONC, "full", peel=0.45, grime=0.8, ao_bias=0.88, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, grime_max_z=0.30, is_floor=True, planar_uv2=True)
    # Strictly flat competitive UCX collider (0.000mm bump for CODM Slide-Jump & S3 foot grounding!)
    cols = [add_ucx_box(name, 1, -2.00, 2.00, 0.0, 2.00, 0.0, 0.18)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1200, out_dir=EXPORT_V5_FOUND_DIR)


BUILDERS_V62_IMPERFECT = [
    build_bahay_std_imperfect_b_v6,
    build_bahay_low_imperfect_b_v6,
    build_shopfront_low_sarisari_imperfect_b_v6,
    build_shopfront_std_half_rolap_imperfect_b_v6,
    build_shopfront_unfinished_chb_imperfect_b_v6,
    build_curb_bullnose_chipped_4m_v6,
]

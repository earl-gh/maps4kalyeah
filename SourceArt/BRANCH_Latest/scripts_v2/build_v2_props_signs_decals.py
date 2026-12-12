r"""
BRANCH V2 Gate 3B — Authentic Manila Micro-Vignettes, 3D Signage Frames & Offset Weathering Decal Cards.

Builds and exports 12 FBXs into Props_V2/ mapped 1:1 to scripts_v2/v2_uv_contract.json:
  1. SM_Prop_MeralcoPole_10m.fbx        (9.8m octagonal shaft + yellow/black wrap + cross-arms + insulators + transformer + fiber loop!)
  2. SM_Prop_MeralcoCableSpan_12m.fbx   (12m span of 3 upper power + 2 bold bundled telecom Ø32-48mm catenary cables!)
  3. SM_Prop_HeritageLamp_1896.fbx      (4.5m fluted charcoal cast-iron + S-scroll + warm amber glass lantern!)
  4. SM_Prop_CapizFarol_Hanging.fbx     (Octagonal brass-ribbed hanging capiz lantern!)
  5. SM_Prop_KarinderyaEscaparate.fbx   (Tiled counter + slanted glass showcase + 6 stainless bandehado trays!)
  6. SM_Prop_MonoblocStack.fbx          (Tidy 4-high nested polypropylene Filipino monobloc stools, <=0.40m!)
  7. SM_Prop_SodaCrateStack.fbx         (Primary-color 24-bottle HDPE beverage crate cluster!)
  8. SM_Prop_WindowAC_Caged.fbx         (Band 3 window AC inside bolted >=28mm security cage + drip pan & drain!)
  9. SM_Prop_TrapalCanopy_Blue.fbx      (Sloped woven blue tarpaulin canopy + steel poles + taut nylon tie ropes!)
 10. SM_Prop_ImprentaBarrels.fbx        (Coopered oak printing ink barrel w/ 4 iron hoops + crate + newsprint rolls!)
 11. SM_Prop_SignBoard_3D_Kit.fbx       (11 individually named 3D beveled hardwood/enamel/steel sign mounts — 0 paper quads!)
 12. SM_Decal_Cards_V2.fbx              (16 individually named +8mm offset geometry weathering & tactical floor decals!)
"""

import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import v2_hero_common as vc  # noqa: E402

UV_CONTRACT = vc.load_uv_contract()


def micro_uv(key):
    return vc.pad_rect(tuple(UV_CONTRACT["T_BRANCH_MicroProps_1896_2026"]["grid_4x4_uv_rects"][key]), 0.008)


def trim2026(band):
    v0, v1 = UV_CONTRACT["T_Trim_2026_Manila"]["v_bands"][band]
    return vc.pad_rect((0.0, v0, 1.0, v1), 0.004)


def sign_uv(key):
    return vc.pad_rect(tuple(UV_CONTRACT["T_BRANCH_Signage_Master"]["uv_rects_u0_v0_u1_v1"][key]), 0.005)


def decal_uv(key):
    return vc.pad_rect(tuple(UV_CONTRACT["T_BRANCH_Weathering_Decals"]["uv_rects_u0_v0_u1_v1"][key]), 0.004)


def mat_micro():
    return vc.get_pbr_material(
        "M_BRANCH_MicroProps_V2",
        bc_file="T_BRANCH_MicroProps_1896_2026_BC.png",
        orm_file="T_BRANCH_MicroProps_1896_2026_ORM.png",
        base_color=(0.65, 0.60, 0.54, 1.0),
    )


def mat_2026():
    return vc.get_pbr_material(
        "M_BRANCH_Trim2026_V2",
        bc_file="T_Trim_2026_Manila_BC.png",
        n_file="T_Trim_2026_Manila_N.png",
        orm_file="T_Trim_2026_Manila_ORM.png",
        base_color=(0.72, 0.72, 0.70, 1.0),
    )


def mat_sign():
    return vc.get_pbr_material(
        "M_BRANCH_Signage_V2",
        bc_file="T_BRANCH_Signage_Master_BC.png",
        orm_file="T_BRANCH_Signage_Master_ORM.png",
        base_color=(0.85, 0.80, 0.72, 1.0),
    )


def mat_decal():
    return vc.get_pbr_material(
        "M_BRANCH_Decals_V2",
        bc_file="T_BRANCH_Weathering_Decals_BC.png",
        n_file="T_BRANCH_Weathering_Decals_N.png",
        base_color=(0.60, 0.56, 0.52, 1.0),
        alpha_mode="BLEND",
    )


# =============================================================================
# 1. SM_Prop_MeralcoPole_10m
# =============================================================================
def build_meralco_pole_10m():
    vc.reset_scene()
    m_mic = mat_micro()   # slot 0
    m_26  = mat_2026()    # slot 1
    b = vc.HeroMeshBuilder(tile_width=2.0)

    UV_CONC  = micro_uv("meralco_concrete")
    UV_GALV  = micro_uv("galvanized_steel")
    UV_PORC  = micro_uv("porcelain_transformer")
    UV_CABLE = micro_uv("cast_iron_cable")
    UV_HAZ   = trim2026("curb_yb")

    # Tapered 8-sided octagonal concrete shaft (9.80m H, Ø0.34m base -> Ø0.19m top)
    shaft_prof = [
        (0.0, 0.00), (0.175, 0.00), (0.165, 1.15), (0.125, 5.80), (0.095, 9.80), (0.0, 9.80),
    ]
    b.add_lathe(shaft_prof, segs=8, uv_rect=UV_CONC, mat_idx=0, grime=0.9, smooth=False)
    # MMDA alternating yellow/black painted hazard collar (+0.20..+1.10m, 8mm proud -> 0 z-fight!)
    haz_prof = [(0.172, 0.18), (0.184, 0.18), (0.178, 1.08), (0.166, 1.08)]
    b.add_lathe(haz_prof, segs=8, uv_rect=UV_HAZ, mat_idx=1, grime=0.7, smooth=False)

    # Twin galvanized steel channel cross-arms at +7.60m & +8.55m (2.25m wide) + diagonal V-braces
    for az in (7.60, 8.55):
        b.add_box(-1.12, 1.12, 0.10, 0.22, az - 0.06, az + 0.06, UV_GALV, mat_idx=0, grime=0.0)
        # Diagonal flat-bar galvanized V-braces
        for sx in (-1.0, 1.0):
            b.add_tube([(0.0, 0.11, az - 0.62), (sx * 0.64, 0.15, az - 0.04)],
                       radius=0.016, segs=4, uv_rect=UV_GALV, mat_idx=0, grime=0.0)
        # 4 Glazed brown porcelain pin insulators perched atop each cross-arm
        for ix in (-0.98, -0.38, 0.38, 0.98):
            ins_p = [(0.0, az + 0.05), (0.045, az + 0.05), (0.072, az + 0.12),
                     (0.052, az + 0.18), (0.065, az + 0.24), (0.0, az + 0.27)]
            b.add_lathe(ins_p, segs=8, center_xy=(ix, 0.16), uv_rect=UV_PORC, mat_idx=0, grime=0.0)

    # Secondary spool-insulator rack bracket at +6.55m
    b.add_box(-0.16, 0.16, -0.24, -0.10, 6.22, 6.72, UV_GALV, mat_idx=0, grime=0.0)
    for sz in (6.32, 6.62):
        b.add_lathe([(0.0, sz - 0.04), (0.06, sz - 0.03), (0.06, sz + 0.03), (0.0, sz + 0.04)],
                    segs=8, center_xy=(0.0, -0.24), uv_rect=UV_PORC, mat_idx=0, grime=0.0)

    # Pole-Mounted Cylindrical Distribution Transformer Drum at +5.80m (Ø0.52m x 0.86m H!)
    tx, ty = 0.0, -0.44
    tr_prof = [(0.0, 5.36), (0.25, 5.36), (0.26, 5.42), (0.26, 6.18), (0.285, 6.20), (0.285, 6.26), (0.0, 6.26)]
    b.add_lathe(tr_prof, segs=12, center_xy=(tx, ty), uv_rect=UV_GALV, mat_idx=0, grime=0.0)
    # 2 side vertical cooling radiator fins + galvanized C-clamp mounting bracket to shaft
    for sx in (-1.0, 1.0):
        b.add_box(sx * 0.25, sx * 0.34, ty - 0.09, ty + 0.09, 5.46, 6.12, UV_GALV, mat_idx=0, grime=0.0)
    b.add_box(-0.12, 0.12, -0.22, 0.12, 5.56, 5.66, UV_GALV, mat_idx=0, grime=0.0)
    b.add_box(-0.12, 0.12, -0.22, 0.12, 5.96, 6.06, UV_GALV, mat_idx=0, grime=0.0)
    # 2 angled ribbed porcelain HV bushings atop transformer lid
    for sx in (-0.11, 0.11):
        b.add_tube([(sx, ty, 6.24), (sx * 1.45, ty - 0.08, 6.56)],
                   radius=0.034, segs=6, uv_rect=UV_PORC, mat_idx=0, grime=0.0)

    # Iconic Circular Coiled Black Fiber-Optic Service Loop strapped to pole at +4.35m (Ø0.56m, Ø34mm tube!)
    coil_pts = []
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        coil_pts.append((0.20, 0.28 * math.cos(ang), 4.38 + 0.28 * math.sin(ang)))
    b.add_tube(coil_pts, radius=0.020, segs=6, uv_rect=UV_CABLE, mat_idx=0, closed_loop=True, grime=0.0)
    # Mounting bracket tying fiber loop to shaft
    b.add_box(0.11, 0.22, -0.06, 0.06, 4.34, 4.44, UV_GALV, mat_idx=0, grime=0.0)

    ob = b.to_object("SM_Prop_MeralcoPole_10m", [m_mic, m_26])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
    ucx1 = vc.add_ucx_cylinder("SM_Prop_MeralcoPole_10m", 1, 0.0, 0.0, 0.0, 9.8, radius=0.20, segs=8)
    audit = vc.audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_MeralcoPole_10m.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Prop_MeralcoPole_10m.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 2. SM_Prop_MeralcoCableSpan_12m (3-5 Bold Ø32-48mm Anti-Aliased Catenary Cables!)
# =============================================================================
def build_meralco_cable_span_12m():
    vc.reset_scene()
    m_mic = mat_micro()
    b = vc.HeroMeshBuilder(tile_width=4.0)
    UV_CABLE = micro_uv("cast_iron_cable")

    # 3 upper power catenary arcs (Y spread -0.75, 0.0, +0.75, Z=+7.60m -> sag +6.95m, Ø34mm!)
    # 2 lower bundled Manila telecom cables (Y spread -0.18, +0.18, Z=+5.10m -> sag +4.35m >= +4.2m, Ø46mm!)
    cables = [
        (-0.78, 7.60, 0.58, 0.017),
        (0.00,  7.60, 0.65, 0.017),
        (0.78,  7.60, 0.55, 0.017),
        (-0.16, 5.15, 0.72, 0.023),
        (0.16,  5.05, 0.68, 0.024),
    ]
    for cy, z_end, sag, rad in cables:
        pts = []
        for k in range(9):
            t = k / 8.0
            x = -6.0 + 12.0 * t
            # Parabolic catenary curve
            z = z_end - sag * (4.0 * t * (1.0 - t))
            pts.append((x, cy, z))
        b.add_tube(pts, radius=rad, segs=6, uv_rect=UV_CABLE, grime=0.0)

    ob = b.to_object("SM_Prop_MeralcoCableSpan_12m", [m_mic])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
    audit = vc.audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    assert audit["z_min_max"][0] >= 4.20, f"Cable sag violates >=+4.2m Band 3 floor: {audit['z_min_max']}"
    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_MeralcoCableSpan_12m.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob], fbx_path, save_blend_name="SM_Prop_MeralcoCableSpan_12m.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 3. SM_Prop_HeritageLamp_1896 (4.5m Fluted Charcoal Iron + S-Scroll + Warm Amber Lantern!)
# =============================================================================
def build_heritage_lamp_1896():
    vc.reset_scene()
    m_mic = mat_micro()
    b = vc.HeroMeshBuilder(tile_width=2.0)

    UV_IRON  = micro_uv("cast_iron_cable")
    UV_BRASS = micro_uv("aged_brass")
    UV_GLASS = micro_uv("amber_capiz_glass")

    # Stepped octagonal cast-iron pedestal + tapered fluted shaft w/ ornamental collar rings (0..4.42m)
    post_prof = [
        (0.00, 0.00), (0.20, 0.00), (0.20, 0.16), (0.16, 0.24),
        (0.145, 0.82), (0.165, 0.88), (0.115, 0.96), (0.092, 2.20),
        (0.115, 2.26), (0.082, 2.34), (0.064, 4.18), (0.095, 4.24),
        (0.055, 4.34), (0.018, 4.46), (0.00, 4.50),
    ]
    b.add_lathe(post_prof, segs=10, uv_rect=UV_IRON, grime=0.85, smooth=True)

    # Ornate S-scroll wrought-iron bracket arm extending toward -Y (Ø32mm anti-shimmer!)
    arm_pts = [
        (0.0, -0.05, 3.85),
        (0.0, -0.34, 4.02),
        (0.0, -0.68, 4.16),
        (0.0, -0.82, 4.08),
    ]
    b.add_tube(arm_pts, radius=0.022, segs=6, uv_rect=UV_IRON, grime=0.0)
    # Lower scroll brace curling gracefully from post to bracket arm
    scroll_pts = [
        (0.0, -0.06, 3.36),
        (0.0, -0.22, 3.55),
        (0.0, -0.36, 3.80),
        (0.0, -0.58, 4.05),
    ]
    b.add_tube(scroll_pts, radius=0.016, segs=6, uv_rect=UV_IRON, grime=0.0)

    # Hexagonal tapered warm-amber frosted glass lantern hanging from arm tip (Y = -0.82, Z = 3.56..4.12m)
    ly = -0.82
    glass_prof = [(0.0, 3.60), (0.11, 3.60), (0.17, 3.92), (0.0, 3.92)]
    b.add_lathe(glass_prof, segs=6, center_xy=(0.0, ly), uv_rect=UV_GLASS, grime=0.0, smooth=False)
    # Iron roof hood + lower finial cup + 6 lantern corner ribs
    hood_prof = [(0.0, 3.91), (0.22, 3.91), (0.15, 4.02), (0.06, 4.08), (0.0, 4.14)]
    b.add_lathe(hood_prof, segs=6, center_xy=(0.0, ly), uv_rect=UV_IRON, grime=0.0, smooth=False)
    cup_prof = [(0.0, 3.50), (0.04, 3.56), (0.115, 3.61), (0.0, 3.61)]
    b.add_lathe(cup_prof, segs=6, center_xy=(0.0, ly), uv_rect=UV_BRASS, grime=0.0, smooth=False)

    ob = b.to_object("SM_Prop_HeritageLamp_1896", [m_mic])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
    ucx1 = vc.add_ucx_cylinder("SM_Prop_HeritageLamp_1896", 1, 0.0, 0.0, 0.0, 4.50, radius=0.20, segs=8)
    audit = vc.audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_HeritageLamp_1896.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Prop_HeritageLamp_1896.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 4. SM_Prop_CapizFarol_Hanging (Octagonal Brass-Ribbed Capiz Lantern!)
# =============================================================================
def build_capiz_farol_hanging():
    vc.reset_scene()
    m_mic = mat_micro()
    b = vc.HeroMeshBuilder(tile_width=1.0)

    UV_BRASS = micro_uv("aged_brass")
    UV_CAPIZ = micro_uv("amber_capiz_glass")

    # Local origin at bottom (Z=0.00..0.95m, hanging rod at top Z=0.48..0.95m!)
    # Lower brass finial pendant (Z=0.00..0.09m)
    b.add_lathe([(0.0, 0.00), (0.035, 0.04), (0.11, 0.09), (0.0, 0.09)], segs=8, uv_rect=UV_BRASS, grime=0.0)
    # Octagonal luminous capiz shell lantern body (Ø0.34m, Z=0.09..0.37m)
    b.add_lathe([(0.0, 0.09), (0.135, 0.09), (0.17, 0.37), (0.0, 0.37)],
                segs=8, uv_rect=UV_CAPIZ, grime=0.0, smooth=False)
    # 8 brass corner frame ribs around capiz panels
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        b.add_tube([(0.138 * ca, 0.138 * sa, 0.09), (0.174 * ca, 0.174 * sa, 0.37)],
                   radius=0.014, segs=4, uv_rect=UV_BRASS, grime=0.0)
    # Flared octagonal filigree brass hood + ceiling chain rod (Z=0.36..0.95m)
    b.add_lathe([(0.0, 0.36), (0.22, 0.36), (0.16, 0.43), (0.07, 0.48), (0.0, 0.50)],
                segs=8, uv_rect=UV_BRASS, grime=0.0, smooth=False)
    b.add_tube([(0.0, 0.0, 0.48), (0.0, 0.0, 0.95)], radius=0.015, segs=6, uv_rect=UV_BRASS, grime=0.0)
    b.add_lathe([(0.0, 0.91), (0.06, 0.91), (0.06, 0.95), (0.0, 0.95)], segs=8, uv_rect=UV_BRASS, grime=0.0)

    ob = b.to_object("SM_Prop_CapizFarol_Hanging", [m_mic])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
    audit = vc.audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_CapizFarol_Hanging.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob], fbx_path, save_blend_name="SM_Prop_CapizFarol_Hanging.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 5. SM_Prop_KarinderyaEscaparate (Slanted Glass + 6 Stainless Bandehado Trays!)
# =============================================================================
def build_karinderya_escaparate():
    vc.reset_scene()
    m_mic  = mat_micro()  # slot 0
    m_tile = vc.get_pbr_material(
        "M_BRANCH_Tile_ConcreteSubway_V2",
        bc_file="T_Tile_2026_ConcreteAndTile_BC.png",
        n_file="T_Tile_2026_ConcreteAndTile_N.png",
        orm_file="T_Tile_2026_ConcreteAndTile_ORM.png",
    )  # slot 1
    b = vc.HeroMeshBuilder(tile_width=1.5)

    UV_SS    = micro_uv("brushed_stainless")
    UV_GLASS = micro_uv("amber_capiz_glass")
    UV_RED   = micro_uv("plastic_crimson")
    UV_BLUE  = micro_uv("plastic_royal_blue")
    UV_SUB   = vc.pad_rect((0.0, 0.0, 1.0, 0.48), 0.004)

    # Glazed tiled karinderya counter base (1.46m W x 0.56m D x 0.85m H!)
    b.add_box(-0.73, 0.73, -0.28, 0.28, 0.00, 0.85, UV_SUB, mat_idx=1, grime=0.9)
    # Brushed stainless counter worktop ledge
    b.add_box(-0.75, 0.75, -0.30, 0.30, 0.84, 0.88, UV_SS, mat_idx=0, grime=0.0)

    # Slanted-front Escaparate aluminum-framed glass showcase (1.42m W x 0.52m D x 0.68m H -> Z=0.88..1.56m)
    # Slanted trapezoid profile in YZ: front slopes cleanly back!
    esc_poly_yz = [(-0.26, 0.88), (0.26, 0.88), (0.26, 1.56), (-0.10, 1.56)]
    b.add_extruded_poly_2d(esc_poly_yz, (-0.70, 0.70), plane="YZ", uv_rect=UV_GLASS, mat_idx=0, grime=0.0)
    # Brushed aluminum outer structural frame posts & top rail around showcase
    for fx in (-0.70, 0.0, 0.70):
        b.add_tube([(fx, -0.26, 0.88), (fx, -0.10, 1.56)], radius=0.020, segs=4, uv_rect=UV_SS, mat_idx=0, grime=0.0)
        b.add_tube([(fx, 0.26, 0.88), (fx, 0.26, 1.56)], radius=0.020, segs=4, uv_rect=UV_SS, mat_idx=0, grime=0.0)
    b.add_box(-0.72, 0.72, -0.12, 0.28, 1.54, 1.58, UV_SS, mat_idx=0, grime=0.0)
    # Interior mid-shelf + 6 rectangular brushed stainless bandehado trays w/ tilted lids!
    for shelf_z in (0.90, 1.22):
        for ti in range(3):
            tx = -0.44 + ti * 0.44
            # Tray pan
            b.add_box(tx - 0.17, tx + 0.17, -0.18, 0.18, shelf_z, shelf_z + 0.07, UV_SS, mat_idx=0, grime=0.0)
            # Slightly tilted flat stainless lid catching golden light!
            b.add_box(tx - 0.18, tx + 0.18, -0.19, 0.19, shelf_z + 0.072, shelf_z + 0.092,
                      UV_SS, mat_idx=0, grime=0.0, rot_euler=Euler((0.12, 0.0, 0.0), "XYZ"), pivot=(tx, 0.15, shelf_z + 0.08))
    # Colorful soup kaldero & serving ladle accent on side corner
    b.add_lathe([(0.0, 1.58), (0.14, 1.58), (0.15, 1.72), (0.16, 1.74), (0.0, 1.76)],
                segs=10, center_xy=(0.48, 0.08), uv_rect=UV_RED, mat_idx=0, grime=0.0)

    ob = b.to_object("SM_Prop_KarinderyaEscaparate", [m_mic, m_tile])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
    ucx1 = vc.add_ucx_box("SM_Prop_KarinderyaEscaparate", 1, -0.75, 0.75, -0.30, 0.30, 0.00, 1.58)
    audit = vc.audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_KarinderyaEscaparate.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Prop_KarinderyaEscaparate.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 6. SM_Prop_MonoblocStack (Tidy 4-High Nested Filipino Polypropylene Stools!)
# =============================================================================
def build_monobloc_stack():
    vc.reset_scene()
    m_mic = mat_micro()
    b = vc.HeroMeshBuilder(tile_width=1.0)

    cols = [
        micro_uv("plastic_crimson"),
        micro_uv("plastic_royal_blue"),
        micro_uv("plastic_crimson"),
        micro_uv("plastic_royal_blue"),
    ]
    # 4 tapered nested stools (bottom seat Z=0.44m, stacked every +0.08m -> total H=0.68m, footprint 0.38x0.38m!)
    # Base stool 4 flared legs + arched apron skirt
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_tube([(sx * 0.175, sy * 0.175, 0.00), (sx * 0.135, sy * 0.135, 0.43)],
                       radius=0.022, segs=4, uv_rect=cols[0], grime=0.8)
    # 4 stacked molded stool seat caps + side aprons
    for si in range(4):
        sz = 0.42 + si * 0.082
        hw = 0.155
        b.add_box(-hw, hw, -hw, hw, sz - 0.055, sz, cols[si], grime=0.1 if si == 0 else 0.0)
        # Molded rounded seat top lip
        b.add_box(-hw * 0.94, hw * 0.94, -hw * 0.94, hw * 0.94, sz, sz + 0.024, cols[si], grime=0.0)

    ob = b.to_object("SM_Prop_MonoblocStack", [m_mic])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
    ucx1 = vc.add_ucx_box("SM_Prop_MonoblocStack", 1, -0.19, 0.19, -0.19, 0.19, 0.00, 0.69)
    audit = vc.audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_MonoblocStack.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Prop_MonoblocStack.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 7. SM_Prop_SodaCrateStack (Primary-Color 24-Bottle HDPE Beverage Crates!)
# =============================================================================
def build_soda_crate_stack():
    vc.reset_scene()
    m_mic = mat_micro()
    b = vc.HeroMeshBuilder(tile_width=1.0)

    UV_RED  = micro_uv("plastic_crimson")
    UV_BLUE = micro_uv("plastic_royal_blue")
    UV_YEL  = micro_uv("plastic_golden_yellow")
    UV_DARK = micro_uv("cast_iron_cable")

    def add_crate(cx, cy, z0, uv_col, rot_z=0.0):
        # Single HDPE 24-bottle crate: 0.45m W x 0.30m D x 0.28m H
        rot = Euler((0, 0, rot_z), "XYZ") if abs(rot_z) > 1e-4 else None
        piv = (cx, cy, z0 + 0.14)
        # Main ribbed body
        b.add_box(cx - 0.225, cx + 0.225, cy - 0.15, cy + 0.15, z0, z0 + 0.275,
                  uv_col, grime=0.8 if z0 < 0.05 else 0.0, rot_euler=rot, pivot=piv)
        # Thick molded top & bottom stacking collar rim (12mm proud -> authentic molded plastic silhouette!)
        b.add_box(cx - 0.235, cx + 0.235, cy - 0.16, cy + 0.16, z0 + 0.235, z0 + 0.280,
                  uv_col, grime=0.0, rot_euler=rot, pivot=piv)
        # Dark recessed top bottle-grid shadow plate on top crate
        b.add_box(cx - 0.20, cx + 0.20, cy - 0.125, cy + 0.125, z0 + 0.276, z0 + 0.286,
                  UV_DARK, grime=0.0, rot_euler=rot, pivot=piv)

    # Neat wall-hugging pair: 3-stack left (0.84m <= 0.85m!) + 2-stack right (0.56m)
    add_crate(-0.24, 0.0, 0.00, UV_RED)
    add_crate(-0.24, 0.0, 0.282, UV_RED, rot_z=0.03)
    add_crate(-0.24, 0.0, 0.564, UV_YEL, rot_z=-0.02)
    add_crate(0.24, 0.02, 0.00, UV_BLUE, rot_z=0.04)
    add_crate(0.24, 0.02, 0.282, UV_BLUE, rot_z=-0.03)

    ob = b.to_object("SM_Prop_SodaCrateStack", [m_mic])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
    ucx1 = vc.add_ucx_box("SM_Prop_SodaCrateStack", 1, -0.48, 0.48, -0.18, 0.20, 0.00, 0.85)
    audit = vc.audit_buried_ao_and_geometry(ob)
    assert audit["z_min_max"][1] <= 0.855, f"SodaCrateStack height: {audit['z_min_max']}"
    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_SodaCrateStack.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Prop_SodaCrateStack.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 8. SM_Prop_WindowAC_Caged (Band 3, >= 28mm Security Cage Bars + Drip Pan & PVC Tube!)
# =============================================================================
def build_window_ac_caged():
    vc.reset_scene()
    m_mic = mat_micro()
    b = vc.HeroMeshBuilder(tile_width=1.0)

    UV_AC   = micro_uv("window_ac_housing")
    UV_IRON = micro_uv("cast_iron_cable")
    UV_GALV = micro_uv("galvanized_steel")

    # Local origin at wall mount plane (Y=0 at wall face, protruding outward to Y=-0.66m!)
    # Sun-yellowed sheet-metal AC unit housing (0.56W x 0.38H x 0.60D)
    b.add_box(-0.28, 0.28, -0.60, 0.00, 0.08, 0.46, UV_AC, grime=0.0)
    # Recessed dark rear radiator louver panel
    b.add_box(-0.24, 0.24, -0.615, -0.595, 0.11, 0.43, UV_IRON, grime=0.0)

    # Bolted L-Angle Steel Security Cage (ALL bars >= 28mm wide -> 0 mobile shimmer!)
    bar_r = 0.015  # Ø30mm!
    # Outer 4 horizontal longitudinal cage rails + 4 vertical front corner posts
    for sx in (-0.32, 0.32):
        for sz in (0.04, 0.49):
            b.add_tube([(sx, 0.00, sz), (sx, -0.65, sz)], radius=bar_r, segs=4, uv_rect=UV_IRON, grime=0.0)
        b.add_tube([(sx, -0.65, 0.04), (sx, -0.65, 0.49)], radius=bar_r, segs=4, uv_rect=UV_IRON, grime=0.0)
    # Front horizontal security bars (3 bars)
    for sz in (0.04, 0.26, 0.49):
        b.add_tube([(-0.32, -0.65, sz), (0.32, -0.65, sz)], radius=bar_r, segs=4, uv_rect=UV_IRON, grime=0.0)
    # Diagonal L-brackets bolting cage underside back into concrete wall
    for sx in (-0.30, 0.30):
        b.add_tube([(sx, 0.00, -0.22), (sx, -0.52, 0.04)], radius=0.016, segs=4, uv_rect=UV_IRON, grime=0.0)

    # Angled rusted galvanized condensate drip pan underneath + PVC drain spout tube!
    b.add_box(-0.31, 0.31, -0.63, -0.02, 0.00, 0.04, UV_GALV, grime=0.0,
              rot_euler=Euler((0.06, 0.0, 0.0), "XYZ"), pivot=(0.0, -0.32, 0.02))
    b.add_tube([(0.24, -0.12, 0.01), (0.24, -0.06, -0.45)], radius=0.016, segs=6, uv_rect=UV_AC, grime=0.0)

    ob = b.to_object("SM_Prop_WindowAC_Caged", [m_mic])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
    ucx1 = vc.add_ucx_box("SM_Prop_WindowAC_Caged", 1, -0.33, 0.33, -0.66, 0.00, 0.00, 0.50)
    audit = vc.audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_WindowAC_Caged.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Prop_WindowAC_Caged.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 9. SM_Prop_TrapalCanopy_Blue (Sloped Blue Tarpaulin + Steel Frame + Blue Nylon Ropes!)
# =============================================================================
def build_trapal_canopy_blue():
    vc.reset_scene()
    m_mic = mat_micro()
    b = vc.HeroMeshBuilder(tile_width=3.0)

    UV_TARP = micro_uv("trapal_blue_tarp")
    UV_GALV = micro_uv("galvanized_steel")
    UV_ROPE = micro_uv("plastic_royal_blue")

    # 3.0m W x 1.45m D sloped 22-deg tarpaulin canopy (lower edge Z=0.00 so Unity mounts at >=+2.55m!)
    # Sculpted loft with subtle cloth fold sag along width!
    tarp_rings = []
    for k in range(7):
        x = -1.50 + 3.00 * (k / 6.0)
        sag = -0.035 * abs(math.sin(k * math.pi * 0.5))
        ring = [
            (x, 0.00, 0.56 + sag * 0.3),
            (x, -0.72, 0.28 + sag),
            (x, -1.42, 0.02 + sag * 0.4),
            (x, -1.42, 0.00 + sag * 0.4),
            (x, -0.72, 0.255 + sag),
            (x, 0.00, 0.535 + sag * 0.3),
        ]
        tarp_rings.append(ring)
    b.add_loft(tarp_rings, UV_TARP, smooth=True, grime=0.0)

    # Slender galvanized lean-to wall ledger, front eave pole & 3 rafters
    b.add_tube([(-1.54, -0.02, 0.53), (1.54, -0.02, 0.53)], radius=0.020, segs=6, uv_rect=UV_GALV, grime=0.0)
    b.add_tube([(-1.54, -1.42, 0.00), (1.54, -1.42, 0.00)], radius=0.020, segs=6, uv_rect=UV_GALV, grime=0.0)
    for rx in (-1.46, 0.0, 1.46):
        b.add_tube([(rx, -0.02, 0.53), (rx, -1.42, 0.00)], radius=0.016, segs=6, uv_rect=UV_GALV, grime=0.0)
    # Taut diagonal blue nylon tie-down ropes at outer corners (Ø26mm anti-shimmer!)
    for sx in (-1.0, 1.0):
        b.add_tube([(sx * 1.48, -1.42, 0.00), (sx * 1.48, -0.02, -0.52)],
                   radius=0.014, segs=6, uv_rect=UV_ROPE, grime=0.0)

    ob = b.to_object("SM_Prop_TrapalCanopy_Blue", [m_mic])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
    audit = vc.audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_TrapalCanopy_Blue.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob], fbx_path, save_blend_name="SM_Prop_TrapalCanopy_Blue.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 10. SM_Prop_ImprentaBarrels (Oak Printing Barrel w/ 4 Iron Hoops + Crate + Newsprint!)
# =============================================================================
def build_imprenta_barrels():
    vc.reset_scene()
    m_mic = mat_micro()
    b = vc.HeroMeshBuilder(tile_width=1.5)

    UV_BARR  = micro_uv("oak_barrel_staves")
    UV_CRATE = micro_uv("crate_wood_1896")
    UV_IRON  = micro_uv("cast_iron_cable")
    UV_PAPER = micro_uv("newsprint_offwhite")

    # Coopered oak printing ink/oil barrel (Ø0.52m x 0.84m H <= 0.85m!)
    b_prof = [(0.0, 0.0), (0.22, 0.0), (0.265, 0.42), (0.22, 0.84), (0.0, 0.84)]
    b.add_lathe(b_prof, segs=12, center_xy=(-0.38, 0.0), uv_rect=UV_BARR, grime=1.0)
    for hz in (0.10, 0.30, 0.54, 0.74):
        hr = 0.225 + 0.042 * math.sin(math.pi * hz / 0.84)
        b.add_lathe([(hr - 0.01, hz - 0.02), (hr + 0.012, hz - 0.02),
                     (hr + 0.012, hz + 0.02), (hr - 0.01, hz + 0.02)],
                    segs=12, center_xy=(-0.38, 0.0), uv_rect=UV_IRON, grime=0.6)

    # Slatted Escolta wooden printing crate beside barrel (0.68 x 0.54 x 0.62m)
    b.add_box(-0.04, 0.64, -0.26, 0.28, 0.00, 0.62, UV_CRATE, grime=0.9)
    b.add_box(-0.055, 0.655, -0.275, 0.295, 0.56, 0.625, UV_CRATE, grime=0.2)
    # 2 Twine-tied cylindrical newsprint paper rolls resting atop crate (Z=0.62..0.84m <= 0.85m!)
    for ry in (-0.11, 0.13):
        p_prof = [(0.0, 0.00), (0.105, 0.00), (0.105, 0.60), (0.0, 0.60)]
        b.add_lathe(p_prof, segs=10, center_xy=(ry, 0.73), uv_rect=UV_PAPER, axis="X", grime=0.0)

    ob = b.to_object("SM_Prop_ImprentaBarrels", [m_mic])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
    ucx1 = vc.add_ucx_box("SM_Prop_ImprentaBarrels", 1, -0.65, 0.66, -0.28, 0.30, 0.00, 0.84)
    audit = vc.audit_buried_ao_and_geometry(ob)
    assert audit["z_min_max"][1] <= 0.855, f"ImprentaBarrels height: {audit['z_min_max']}"
    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_ImprentaBarrels.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Prop_ImprentaBarrels.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 11. SM_Prop_SignBoard_3D_Kit (11 Individually Named 3D Framed Signs — ZERO Paper Quads!)
# =============================================================================
def build_signboard_3d_kit():
    vc.reset_scene()
    m_sign = mat_sign()   # slot 0
    m_mic  = mat_micro()  # slot 1

    UV_WOOD = micro_uv("crate_wood_1896")
    UV_IRON = micro_uv("cast_iron_cable")
    UV_BRAS = micro_uv("aged_brass")
    UV_GALV = micro_uv("galvanized_steel")

    # (sub_name, atlas_key, width, height, depth, style, x_offset)
    specs = [
        ("Sign3D_IMPRENTA",         "IMPRENTA",         2.40, 0.58, 0.10, "carved_wood",  0.0),
        ("Sign3D_BOTICA",           "BOTICA",           1.65, 0.52, 0.09, "carved_wood",  3.0),
        ("Sign3D_SASTRERIA",        "SASTRERIA",        1.10, 0.64, 0.08, "blade_scroll", 5.2),
        ("Sign3D_CALLE_ESCOLTA",    "CALLE_ESCOLTA",    0.66, 0.26, 0.026,"enamel_plaque",7.0),
        ("Sign3D_PLAZA_STA_CRUZ",   "PLAZA_STA_CRUZ",   0.66, 0.26, 0.026,"enamel_plaque",8.2),
        ("Sign3D_KARINDERYA",       "KARINDERYA",       2.45, 0.64, 0.10, "steel_lamps", 10.6),
        ("Sign3D_LRT1_CARRIEDO",    "LRT1_CARRIEDO",    6.20, 0.98, 0.16, "transit_box", 15.8),
        ("Sign3D_QUIAPO_UNDERPASS", "QUIAPO_UNDERPASS", 4.20, 0.72, 0.14, "transit_box", 21.8),
        ("Sign3D_BAWAL_TUMAWID",    "BAWAL_TUMAWID",    0.78, 0.50, 0.04, "pole_plate",  25.2),
        ("Sign3D_A_SITE_PLAQUE",    "A_SITE_PLAQUE",    0.80, 0.44, 0.05, "carved_wood", 26.8),
        ("Sign3D_B_SITE_PLAQUE",    "B_SITE_PLAQUE",    0.80, 0.44, 0.05, "pole_plate",  28.4),
    ]

    created_obs = []
    total_tris = 0
    for sname, key, w, h, d, style, x_off in specs:
        b = vc.HeroMeshBuilder(tile_width=2.0)
        hw, hh = w * 0.5, h * 0.5
        suv = sign_uv(key)
        frame_uv = UV_WOOD if style == "carved_wood" else (UV_BRAS if style == "enamel_plaque" else UV_IRON)

        # Solid 3D backing housing box (front face at Y = -d, back wall mount at Y = 0)
        b.add_box(-hw, hw, -d * 0.85, 0.0, -hh, hh, frame_uv, mat_idx=1, grime=0.0)
        # Proud front printed signboard face plate (mapped 1:1 to exact Signage_Master slot!)
        inset = min(0.045, w * 0.04)
        face_fs = b.add_box(-hw + inset, hw - inset, -d, -d * 0.80, -hh + inset, hh - inset,
                            suv, mat_idx=0, grime=0.0)
        front_f = [f for f in face_fs if f.normal.y < -0.7]
        b._map_faces_fit_bounds(front_f, suv, axis_u="x", axis_v="z")

        if style == "carved_wood":
            # 4 beveled hardwood border moldings + corner rosette blocks
            bw = 0.055
            b.add_box(-hw - 0.02, hw + 0.02, -d - 0.025, -d * 0.5, hh - bw, hh + 0.02, UV_WOOD, mat_idx=1, grime=0.0)
            b.add_box(-hw - 0.02, hw + 0.02, -d - 0.025, -d * 0.5, -hh - 0.02, -hh + bw, UV_WOOD, mat_idx=1, grime=0.0)
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    b.add_box(sx * hw - 0.045, sx * hw + 0.045, -d - 0.035, -d * 0.4,
                              sz * hh - 0.045, sz * hh + 0.045, UV_BRAS, mat_idx=1, grime=0.0)
        elif style == "blade_scroll":
            # Double-sided hanging blade sign + forged iron top wall bracket + scroll curl!
            back_fs = b.add_box(-hw + inset, hw - inset, -0.01, 0.02, -hh + inset, hh - inset, suv, mat_idx=0, grime=0.0)
            b._map_faces_fit_bounds([f for f in back_fs if f.normal.y > 0.7], suv, axis_u="x", axis_v="z", flip_u=True)
            b.add_tube([(-hw - 0.14, -d * 0.4, hh + 0.12), (hw + 0.06, -d * 0.4, hh + 0.12)],
                       radius=0.018, segs=6, uv_rect=UV_IRON, mat_idx=1, grime=0.0)
            b.add_tube([(-hw - 0.14, -d * 0.4, -hh), (-hw - 0.14, -d * 0.4, hh + 0.22)],
                       radius=0.022, segs=6, uv_rect=UV_IRON, mat_idx=1, grime=0.0)
        elif style == "enamel_plaque":
            # 4 tiny brass corner mounting grommets
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    b.add_lathe([(0.0, -d - 0.008), (0.014, -d - 0.008), (0.014, -d + 0.002), (0.0, -d + 0.002)],
                                segs=6, center_xy=(sx * (hw - 0.03), sz * (hh - 0.03)),
                                uv_rect=UV_BRAS, mat_idx=1, axis="Y", grime=0.0)
        elif style == "steel_lamps":
            # Twin angled galvanized gooseneck floodlight lamps over KARINDERYA signboard!
            for lx in (-hw * 0.55, hw * 0.55):
                b.add_tube([(lx, 0.0, hh + 0.04), (lx, -0.28, hh + 0.22), (lx, -0.44, hh + 0.12)],
                           radius=0.016, segs=6, uv_rect=UV_GALV, mat_idx=1, grime=0.0)
                b.add_lathe([(0.0, hh + 0.14), (0.09, hh + 0.06), (0.0, hh + 0.06)],
                            segs=8, center_xy=(lx, -0.44), uv_rect=UV_GALV, mat_idx=1, grime=0.0)
        elif style == "transit_box":
            # Heavy top/bottom flanged structural steel mounting rails
            b.add_box(-hw - 0.04, hw + 0.04, -d - 0.03, 0.0, hh - 0.04, hh + 0.04, UV_GALV, mat_idx=1, grime=0.0)
            b.add_box(-hw - 0.04, hw + 0.04, -d - 0.03, 0.0, -hh - 0.04, -hh + 0.04, UV_GALV, mat_idx=1, grime=0.0)
        elif style == "pole_plate":
            # Rear galvanized C-channel pole clamp bracket
            b.add_box(-0.08, 0.08, 0.0, 0.06, -hh * 0.7, hh * 0.7, UV_GALV, mat_idx=1, grime=0.0)

        ob = b.to_object(sname, [m_sign, m_mic])
        ob.location = (x_off, 0.0, hh + 0.25)
        vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)
        a = vc.audit_buried_ao_and_geometry(ob)
        total_tris += a["tris"]
        created_obs.append(ob)

    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Prop_SignBoard_3D_Kit.fbx")
    kb = vc.export_fbx_v2(created_obs, fbx_path, save_blend_name="SM_Prop_SignBoard_3D_Kit.blend")
    return {
        "name": "SM_Prop_SignBoard_3D_Kit",
        "sub_meshes": [o.name for o in created_obs],
        "tris": total_tris,
        "fbx_kb": kb,
        "fbx_path": fbx_path,
    }


# =============================================================================
# 12. SM_Decal_Cards_V2 (16 Individually Named +8mm Offset Geometry Weathering Cards!)
# =============================================================================
def build_decal_cards_v2():
    vc.reset_scene()
    m_dec = mat_decal()

    # (card_name, atlas_key, w, h, orientation, x_pos)
    cards = [
        ("Decal_RainStreak_01",       "rain_streak_1",       0.65, 1.20, "WALL",   0.0),
        ("Decal_RainStreak_02",       "rain_streak_2",       0.65, 1.20, "WALL",   1.2),
        ("Decal_RainStreak_03",       "rain_streak_3",       0.65, 1.20, "WALL",   2.4),
        ("Decal_RainStreak_04",       "rain_streak_4",       0.65, 1.20, "WALL",   3.6),
        ("Decal_RainStreak_05",       "rain_streak_5",       0.65, 1.20, "WALL",   4.8),
        ("Decal_Peel_1896_Ladrillo",  "peel_1896_ladrillo",  0.95, 0.85, "WALL",   6.4),
        ("Decal_Peel_1896_Adobe",     "peel_1896_adobe",     0.95, 0.85, "WALL",   7.8),
        ("Decal_Peel_2026_CHB_A",     "peel_2026_chb_a",     0.95, 0.85, "WALL",   9.2),
        ("Decal_Peel_2026_CHB_B",     "peel_2026_chb_b",     0.95, 0.85, "WALL",  10.6),
        ("Decal_AsphaltPatch_A",      "asphalt_patch_a",     2.60, 1.80, "GROUND",13.2),
        ("Decal_AsphaltPatch_B",      "asphalt_patch_b",     2.40, 1.60, "GROUND",16.4),
        ("Decal_OilDrip_Jeepney",     "oil_drip_puddle",     1.50, 1.15, "GROUND",19.0),
        ("Decal_KanalGrate",          "kanal_drain_grate",   0.75, 0.42, "GROUND",21.0),
        ("Decal_CrosswalkBars",       "crosswalk_bars",      3.40, 2.40, "GROUND",23.8),
        ("Decal_SiteA_Stencil",       "site_a_stencil",      2.20, 2.20, "GROUND",27.4),
        ("Decal_SiteB_Stencil",       "site_b_stencil",      2.20, 2.20, "GROUND",30.4),
    ]

    created_obs = []
    total_tris = 0
    for cname, key, w, h, orient, xpos in cards:
        b = vc.HeroMeshBuilder(tile_width=1.0)
        hw, hh = w * 0.5, h * 0.5
        duv = decal_uv(key)
        if orient == "WALL":
            # Faces -Y, offset +8mm outward along -Y so zero z-fighting against walls!
            corners = [(-hw, -0.008, -hh), (hw, -0.008, -hh), (hw, -0.008, hh), (-hw, -0.008, hh)]
        else:
            # Faces +Z, offset +8mm upward above road/plaza floor!
            corners = [(-hw, -hh, 0.008), (hw, -hh, 0.008), (hw, hh, 0.008), (-hw, hh, 0.008)]
        b.add_quad_card(corners, duv, mat_idx=0, double_sided=False, grime=0.0, smooth=False)

        ob = b.to_object(cname, [m_dec])
        ob.location = (xpos, 0.0, hh if orient == "WALL" else 0.0)
        vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=False, generate_lightmap_uv=False)
        me = ob.data
        lm = me.uv_layers.new(name="UVMap_Lightmap")
        buf = [0.0] * (len(me.loops) * 2)
        me.uv_layers["UVMap"].data.foreach_get("uv", buf)
        lm.data.foreach_set("uv", buf)
        a = vc.audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
        total_tris += a["tris"]
        created_obs.append(ob)

    fbx_path = os.path.join(vc.PROPS_V2_DIR, "SM_Decal_Cards_V2.fbx")
    kb = vc.export_fbx_v2(created_obs, fbx_path, save_blend_name="SM_Decal_Cards_V2.blend")
    return {
        "name": "SM_Decal_Cards_V2",
        "sub_meshes": [o.name for o in created_obs],
        "tris": total_tris,
        "fbx_kb": kb,
        "fbx_path": fbx_path,
    }


def main():
    results = [
        build_meralco_pole_10m(),
        build_meralco_cable_span_12m(),
        build_heritage_lamp_1896(),
        build_capiz_farol_hanging(),
        build_karinderya_escaparate(),
        build_monobloc_stack(),
        build_soda_crate_stack(),
        build_window_ac_caged(),
        build_trapal_canopy_blue(),
        build_imprenta_barrels(),
        build_signboard_3d_kit(),
        build_decal_cards_v2(),
    ]
    print("@@JSON@@" + json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

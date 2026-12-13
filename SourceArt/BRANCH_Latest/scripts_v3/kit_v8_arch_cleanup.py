r"""
BRANCH V8 Phase 2 — Real-World Engineering & Zero Low-Poly Architecture Cleanup Kits (`kit_v8_arch_cleanup.py` — 15 FBXs).

Strictly locked to `#297` V8 Master Spec & `#222` Riot VALORANT Art Direction:
  - Exports to `C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\V8_ArchCleanup\*.fbx`
    (auto-processed by `ModelImportRules.cs`, preserving 100% of existing `ModularKit_V3/` & `Foundations_V5/` GUIDs!)
  - `+0.000 MB` extra texture VRAM (100% synced V3 material names!)
  - `planar_uv2=True` on ALL static architectural meshes, smooth weighted bevels, zero-snag UCX/`_COL` colliders!

Verified Blender -> Unity Axis Convention (yaw = 0 deg):
    Unity_X = +Blender_X   (West = -X, East = +X)
    Unity_Y = +Blender_Z   (Up   = +Z, Down = -Z)
    Unity_Z = +Blender_Y   (South = -Y, North = +Y)

15 New V8 FBXs:
  1. SM_2026_MidStair_WestPrivacyWall_V8   (0.35 x 7.00 x 6.25 m -> replaces raw cube Cover_MidArcade_StairPrivacyScreen)
  2. SM_1896_AAzotea_ThickDeck_V8          (0.42 m solid L-deck + joists + moldura -> replaces paper-thin A Azotea decks)
  3. SM_1896_Azotea_Balustrade_6p2m_V8     (6.20 m non-overlapping West balustrade -> replaces overlapping Azotea_Terrace_4m)
  4. SM_2026_BConcourse_ThickDeck_V8       (0.42 m solid L-deck + parapets + ribs -> replaces overlapping Concourse decks)
  5. SM_2026_BLong_StreetKiosk_V8          (4.90 x 2.40 x 4.20 m -> replaces 6-cube BLong_WestChokeSpur_Kiosk*)
  6. SM_Cover_Mid_BridgeGatePier_2p50m_V8  (1.70 x 1.70 x 2.50 m -> replaces raw cube Cover_BridgeGate_InnerPier_2p50m)
  7. SM_1896_ArchPier_V8                   (1.00 x 1.00 x 3.80 m modular 1896 portal pier)
  8. SM_1896_CornerQuoin_V8                (1.00 x 1.00 x 4.00 m smooth weighted quoin — kills Shot2 faceted BOTICA quoin!)
  9. SM_1896_SoffitBeam_V8                 (2.00 x 2.00 x 0.45 m modular 1896 timber-joist ceiling soffit)
 10. SM_1896_StepRamp_3Step_V8             (2.00 x 1.20 x 0.36 m Piedra China 3-step ramp w/ flush _COL)
 11. SM_2026_PortalPier_V8                 (1.00 x 1.00 x 3.80 m modular 2026 concrete portal pier)
 12. SM_2026_CornerColumn_V8               (1.00 x 1.00 x 4.00 m smooth chamfered RC corner column)
 13. SM_2026_SoffitBeam_V8                 (2.00 x 2.00 x 0.45 m modular 2026 concrete ribbed ceiling soffit)
 14. SM_2026_StepRamp_3Step_V8             (2.00 x 1.20 x 0.36 m raw concrete 3-step ramp w/ tactile nosing & flush _COL)
 15. SM_2026_ViaductShed_Fascia_V8         (7.60 x 13.90 x 4.30 m industrial DPWH/LRT depot -> replaces raw ViaductShed cube)
"""

import math

from v3_arch_lib import (
    EXPORT_V8_ARCH_DIR,
    V3ArchBuilder,
    add_col_prism_yz,
    add_ucx_box,
    export_and_audit_v3,
    finalize_v3_arch_mesh,
    reset_scene,
)

T1896 = "M_BRANCH_Trim1896_V3"
STUCCO = "M_BRANCH_Tile_Stucco1896_V3"
PIEDRA = "M_BRANCH_Tile_PiedraChina_V3"

T2026 = "M_BRANCH_Trim2026_V3"
CONC = "M_BRANCH_Tile_RawConcrete_V3"
CHB = "M_BRANCH_Tile_CHB_V3"
YERO = "M_BRANCH_Tile_Yero_V3"
LRT_BLUE = "M_BRANCH_LRT_BlueSteel_V3"

NEOPRENE_U = (0.02, 0.48)
STAINLESS_U = (0.52, 0.98)


# ===========================================================================
# 1. SM_2026_MidStair_WestPrivacyWall_V8 (0.35 X x 7.00 Y x 6.25 Z — Defect #2!)
#    Unity pos=(2.455, 0.00, 9.30), yaw=0 -> X=[2.28, 2.63], Z=[5.80, 12.80], Y=[0.00, 6.25]
# ===========================================================================
def build_mid_stair_west_privacy_wall_v8():
    name = "SM_2026_MidStair_WestPrivacyWall_V8"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, LRT_BLUE])

    # Lower DPWH hazard curb base (Z=0.00..0.72) + solid raw-concrete tactical screen (Z=0.70..2.46)
    b.add_box(-0.175, 0.175, -3.50, 3.50, -0.02, 0.72, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
    b.add_box(-0.160, 0.160, -3.48, 3.48, 0.70, 2.48, CONC, "full", peel=0.35, grime=0.3, tint=0.35, ao_bias=0.93, subdiv_m=1.4)
    # Horizontal concrete mid-belt coping ledge at Z=2.44..2.60
    b.add_box(-0.195, 0.195, -3.52, 3.52, 2.44, 2.60, T2026, "concrete_rc", grime=0.0, ao_bias=0.95)

    # Upper opaque transit steel privacy screen (Z=2.58..6.12) w/ safety-yellow transit band + louvered brushed-steel ribs on BOTH sides!
    b.add_box(-0.125, 0.125, -3.46, 3.46, 2.58, 6.12, LRT_BLUE, "full", grime=0.0, ao_bias=0.92, subdiv_m=1.75, bevel=False)
    b.add_box(-0.145, 0.145, -3.48, 3.48, 5.62, 5.84, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
    # Recessed horizontal architectural privacy louvers along both West (-X) and East (+X) upper faces (Z=2.86..5.40)
    for k in range(7):
        lz = 2.90 + k * 0.38
        b.add_box(-0.155, -0.120, -3.32, 3.32, lz - 0.045, lz + 0.045, T2026, "truss_steel", grime=0.0, ao_bias=0.88, bevel=False)
        b.add_box(0.120, 0.155, -3.32, 3.32, lz - 0.045, lz + 0.045, T2026, "truss_steel", grime=0.0, ao_bias=0.88, bevel=False)

    # 5 full-height chamfered concrete/steel structural stiffening pilasters dividing the 7.0m wall cleanly
    for py in (-3.38, -1.70, 0.0, 1.70, 3.38):
        b.add_chamfered_column(0.0, py, 0.195, 0.125, 0.035, 0.0, 6.14, T2026, "concrete_rc", grime=0.5, ao_bias=0.94)
    # Beveled concrete coping cap crowning wall at Z=6.10..6.25
    b.add_box(-0.205, 0.205, -3.54, 3.54, 6.10, 6.25, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, grime_max_z=0.70, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -0.18, 0.18, -3.50, 3.50, 0.0, 6.25)]
    return export_and_audit_v3(name, ob, cols, tri_limit=2200, min_z_check=6.15, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 2. SM_1896_AAzotea_ThickDeck_V8 (0.42m Solid L-Deck + Exposed Narra Joists + Stone Moldura — V9 ZERO Z-Fight!)
#    Unity pos=(-12.25, 3.80, 16.10), yaw=0:
#      North arm: world X=[-16.80, -7.95] (local [-4.55, +4.30]), world Z=[14.805, 21.00] (local [-1.295, +4.90])
#      SE arm:    world X=[-13.17, -7.95] (local [-0.92, +4.30]), world Z=[11.20, 14.805] (local [-4.90, -1.295])
#      V9 Z-Fight Lock:
#        - East edge trimmed cleanly to world X=-7.95 (0.000mm overlap w/ MidFootbridge_DPWH_16m!)
#        - All edge fascias dropped to z_top=-0.008m & placed strictly outside l_poly w/ mitered non-overlapping corners!
#        - Stairwell East edge & fascia clear Azotea_Stair coping (world -13.21 / local -0.96) cleanly; landing lip tucked below tread!
# ===========================================================================
def build_a_azotea_thick_deck_v8():
    name = "SM_1896_AAzotea_ThickDeck_V8"
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA, STUCCO])

    # Unified single L-polygon (world X_max=-7.95 flush w/ MidFootbridge; SE West edge local -0.92 clears stair cheek -0.96!)
    l_poly = [(-4.55, -1.295), (-0.92, -1.295), (-0.92, -4.90), (4.30, -4.90), (4.30, 4.90), (-4.55, 4.90)]
    # Top wearing stone deck (Z=-0.14..0.000, unified Piedra China!) + solid masonry soffit body (Z=-0.42..-0.144, 4mm internal separation!)
    b.add_prism_xy(l_poly, -0.140, 0.000, PIEDRA, "full", peel=0.58, grime=0.0, tint=0.35, ao_bias=0.94, bevel=False)
    b.add_prism_xy(l_poly, -0.420, -0.144, STUCCO, "full", peel=0.35, grime=0.0, tint=0.45, ao_bias=0.84, bevel=False)

    # Exposed carved Narra hardwood ceiling joists embedded 8mm into stucco underside (Z=-0.56..-0.412 -> 0 coplanar w/ -0.420!)
    for jy in (-4.40, -3.10, -1.80, -0.50, 0.85, 2.20, 3.55, 4.65):
        jx0 = -0.88 if jy < -1.295 else -4.48
        b.add_box(jx0, 4.24, jy - 0.09, jy + 0.09, -0.56, -0.412, T1896, "narra", grime=0.0, ao_bias=0.76)
    # Transverse perimeter & stairwell header timber tie-beams tucked cleanly under deck (clear of stair cheek!)
    b.add_box(-4.50, -0.92, -1.285, -1.10, -0.57, -0.410, T1896, "narra", grime=0.0, ao_bias=0.78)
    b.add_box(-0.91, -0.74, -4.86, -1.30, -0.57, -0.410, T1896, "narra", grime=0.0, ao_bias=0.78)

    # V9 Non-Overlapping Mitered 0.42m Stone Moldura Edge Fascias (ALL strictly z_top=-0.008m & >=2mm outside l_poly -> 0.0mm Z-fight!)
    # 1. West fascia (X=[-4.67, -4.552], Y=[-1.295, +4.90], Z=[-0.43, -0.008])
    b.add_box(-4.67, -4.552, -1.295, 4.90, -0.43, -0.008, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)
    # 2. Stairwell South landing soffit nose (tucked strictly below -0.14 tread nose -> zero top-step overlap!)
    b.add_box(-4.55, -0.92, -1.318, -1.297, -0.43, -0.148, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)
    # 3. Stairwell East cheek overhang fascia (X=[-0.950, -0.922] -> clears Azotea_Stair coping -0.96 by +10mm & l_poly by +2mm!)
    b.add_box(-0.950, -0.922, -4.90, -1.295, -0.43, -0.008, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)
    # 4. South overlook fascia (clean miter from X=-0.950..+4.30, Y=[-5.02, -4.902], Z=[-0.43, -0.008] -> 0 corner overlap!)
    b.add_box(-0.950, 4.30, -5.02, -4.902, -0.43, -0.008, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)
    # S-scroll carved hardwood mensula corbels under South exposed edge!
    for cx in (-0.25, 1.05, 2.35, 3.65):
        b.add_s_scroll_mensula(cx, -4.90, -5.36, -0.92, -0.38, width=0.14, mat_name=T1896)

    # Low 0.64m colonial parapet + open wrought-iron rejas ONLY along SE South overlook & SE stairwell East drop edge
    # (Bottom faces lifted +2mm to Z=0.002 -> 0 coplanar Z-fight w/ deck top Z=0.000; clean non-overlapping corner joint!)
    # 1. SE South overlook parapet (Y=-4.88..-4.62, X=-0.91..4.26)
    b.add_battered_zocalo(-0.91, 4.26, -4.88, -4.62, 0.002, 0.38, proj=0.05, mat_name=T1896)
    b.add_box(-0.91, 4.26, -4.88, -4.62, 0.36, 0.58, STUCCO, "full", peel=0.45, grime=0.0, tint=0.45, ao_bias=0.94, subdiv_m=1.4)
    b.add_box(-0.92, 4.28, -4.91, -4.59, 0.56, 0.64, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96, bevel=False)
    for rz in (0.76, 1.04):
        b.add_cylinder((-0.86, -4.75, rz), (4.22, -4.75, rz), 0.022 if rz > 0.9 else 0.015, 0.022 if rz > 0.9 else 0.015,
                       segs=8, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.92)
    for k in range(15):
        rx = -0.68 + k * 0.34
        b.add_cylinder((rx, -4.75, 0.63), (rx, -4.75, 1.04), 0.014, 0.014, segs=6, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.90)

    # 2. SE stairwell East drop parapet (X=-0.91..-0.65, Y=-4.58..-1.32 -> 4cm clear of South parapet -4.62!)
    b.add_box(-0.91, -0.65, -4.58, -1.32, 0.002, 0.58, STUCCO, "full", peel=0.45, grime=0.0, tint=0.45, ao_bias=0.94)
    b.add_box(-0.92, -0.64, -4.58, -1.30, 0.56, 0.64, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96, bevel=False)
    for rz in (0.76, 1.04):
        b.add_cylinder((-0.78, -4.60, rz), (-0.78, -1.36, rz), 0.022 if rz > 0.9 else 0.015, 0.022 if rz > 0.9 else 0.015,
                       segs=8, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.92)
    for k in range(10):
        ry = -4.40 + k * 0.33
        b.add_cylinder((-0.78, ry, 0.63), (-0.78, ry, 1.04), 0.014, 0.014, segs=6, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.90)
    # Corner stone newel bollards at (-0.78, -4.75) & (-0.78, -1.38)
    for px, py in ((-0.78, -4.75), (-0.78, -1.38)):
        b.add_chamfered_column(px, py, 0.17, 0.17, 0.04, 0.004, 1.12, T1896, "stone", grime=0.0, ao_bias=0.94)
        b.add_baroque_urn(px, py, 1.10, height=0.30, r_belly=0.13, segs=10, mat_name=T1896, band="moldura_zocalo")

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, grime_max_z=0.0, is_floor=True, planar_uv2=True)
    cols = [
        add_ucx_box(name, 1, -4.55, 4.30, -1.295, 4.90, -0.42, 0.000),
        add_ucx_box(name, 2, -0.92, 4.30, -4.90, -1.295, -0.42, 0.000),
        add_ucx_box(name, 3, -0.92, 4.28, -4.90, -4.60, 0.000, 0.64),
        add_ucx_box(name, 4, -0.92, -0.64, -4.60, -1.30, 0.000, 0.64),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3200, min_z_check=1.30, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 3. SM_1896_Azotea_Balustrade_6p2m_V8 (Exact 6.20m Non-Overlapping West Terrace Balustrade — V9 ZERO Z-Fight!)
#    Unity pos=(-16.64, 3.80, 17.90), yaw=0 -> spans world Z=[14.80, 21.00] (local Y=[-3.10, +3.10]), faces -X West!
# ===========================================================================
def build_azotea_balustrade_6p2m_v8():
    name = "SM_1896_Azotea_Balustrade_6p2m_V8"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])

    # V9 Z-Fight Lock: Lift bottom faces +2..+4mm above Z=0.000 deck surface -> ZERO coplanar bottom face w/ ThickDeck!
    b.add_box(-0.20, 0.18, -3.08, 3.08, 0.002, 0.36, T1896, "stone", grime=0.3, ao_bias=0.92)
    b.add_box(-0.17, 0.16, -3.08, 3.08, 0.34, 0.58, STUCCO, "full", peel=0.48, grime=0.0, tint=0.45, ao_bias=0.94, subdiv_m=1.5)
    b.add_box(-0.22, 0.21, -3.10, 3.10, 0.56, 0.64, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96, bevel=False)

    # Graceful open Colonial wrought-iron rejas railing (Z=0.64..1.05m) + arched scroll medallions
    b.add_cylinder((0.0, -3.02, 1.04), (0.0, 3.02, 1.04), 0.025, 0.025, segs=8, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.92)
    b.add_cylinder((0.0, -3.02, 0.74), (0.0, 3.02, 0.74), 0.016, 0.016, segs=6, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.88)
    for k in range(19):
        ry = -2.79 + k * 0.31
        if abs(ry) < 0.18:
            continue
        b.add_cylinder((0.0, ry, 0.63), (0.0, ry, 1.04), 0.014, 0.014, segs=6, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.90)
    for cy in (-2.10, -0.95, 0.95, 2.10):
        arc = [(0.0, cy + 0.22 * math.cos(math.pi * j / 6.0), 0.86 + 0.15 * math.sin(math.pi * j / 6.0)) for j in range(7)]
        b.add_tube_path(arc, radius=0.013, segs=5, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.88)

    # 3 sculpted chamfered colonial piers + lathed Baroque stone urn finials at South/Mid/North ends
    for py in (-2.94, 0.0, 2.94):
        b.add_chamfered_column(0.0, py, 0.23, 0.23, 0.05, 0.004, 0.42, T1896, "stone", grime=0.2, ao_bias=0.92)
        b.add_chamfered_column(0.0, py, 0.19, 0.19, 0.04, 0.40, 1.08, STUCCO, "full", peel=0.4, grime=0.0, tint=0.45, ao_bias=0.95)
        b.add_chamfered_column(0.0, py, 0.25, 0.25, 0.05, 1.06, 1.18, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
        b.add_baroque_urn(0.0, py, 1.16, height=0.36, r_belly=0.15, segs=10, mat_name=T1896, band="stone")

    # Carved overhanging corbel brackets along West (-X) face anchored solidly into stone plinth (+6cm embed -> 0 detached!)
    for cy in (-2.40, -1.20, 0.0, 1.20, 2.40):
        corbel_xz = [(-0.12, -0.44), (-0.12, 0.06), (-0.54, 0.06), (-0.54, -0.02), (-0.50, -0.14), (-0.34, -0.32), (-0.24, -0.44)]
        b.add_prism_xz(corbel_xz, cy - 0.075, cy + 0.075, T1896, "narra", grime=0.0, ao_bias=0.80, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, grime_max_z=0.0, planar_uv2=True)
    cols = [
        add_ucx_box(name, 1, -0.22, 0.20, -3.10, 3.10, 0.0, 0.64),
        add_ucx_box(name, 2, -0.24, 0.24, -3.16, -2.72, 0.0, 1.18),
        add_ucx_box(name, 3, -0.24, 0.24, 2.72, 3.16, 0.0, 1.18),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2400, min_z_check=1.45, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 4. SM_2026_BConcourse_ThickDeck_V8 (0.42m Solid Concrete L-Deck + Parapets + Ribs — V9 ZERO Z-Fight!)
#    Unity pos=(12.10, 3.80, 16.20), yaw=0:
#      North arm: world X=[8.05, 16.40] (local [-4.05, +4.30]), world Z=[17.605, 21.20] (local [+1.405, +5.00])
#      SW arm:    world X=[8.05, 12.84] (local [-4.05, +0.74]), world Z=[11.20, 17.605] (local [-5.00, +1.405])
#      V9 Z-Fight Lock:
#        - West edge trimmed cleanly to world X=+8.05 (0.000mm overlap w/ MidFootbridge_DPWH_16m!)
#        - All 4 royal-blue fascias dropped to z_top=-0.008m & strictly outside l_poly w/ mitered non-overlapping corners!
#        - Stairwell West edge (world 12.84) & fascia (world 12.87) clear Concourse_Stair coping (12.888) by +18mm!
# ===========================================================================
def build_b_concourse_thick_deck_v8():
    name = "SM_2026_BConcourse_ThickDeck_V8"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, LRT_BLUE])

    # Unified single 0.42m-thick concrete L-slab (local Z=-0.42..0.000 -> world Y=[3.38, 3.80])
    l_poly = [(-4.05, -5.00), (0.74, -5.00), (0.74, 1.405), (4.30, 1.405), (4.30, 5.00), (-4.05, 5.00)]
    b.add_prism_xy(l_poly, -0.42, 0.000, CONC, "full", peel=0.25, grime=0.0, tint=0.30, ao_bias=0.92, bevel=False)

    # Transverse structural concrete soffit ribs embedded 8mm into slab underside (Z=-0.58..-0.412 -> 0 coplanar w/ -0.42!)
    for ry in (-4.40, -2.75, -1.10, 0.55, 2.20, 3.85):
        rx1 = 0.70 if ry < 1.405 else 4.24
        b.add_box(-3.99, rx1, ry - 0.12, ry + 0.12, -0.58, -0.412, T2026, "concrete_rc", grime=0.0, ao_bias=0.80)
    b.add_cylinder((-3.55, -4.80, -0.46), (-3.55, 4.80, -0.46), 0.025, 0.025, segs=6,
                   mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.86)
    b.add_cylinder((0.15, -4.80, -0.46), (0.15, 4.80, -0.46), 0.025, 0.025, segs=6,
                   mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.86)

    # V9 Non-Overlapping Mitered Royal-Blue LRT-1 Fascia Aprons (ALL z_top=-0.008m & strictly outside l_poly -> 0.0mm Z-fight!)
    # 1. South fascia (X=[-4.05, +0.770], Y=[-5.08, -5.002], Z=[-0.43, -0.008])
    b.add_box(-4.05, 0.770, -5.08, -5.002, -0.43, -0.008, LRT_BLUE, "full", grime=0.0, ao_bias=0.92)
    # 2. Stairwell West fascia (X=[+0.742, +0.770] -> clears Concourse_Stair coping +0.788 by +18mm & l_poly by +2mm!)
    b.add_box(0.742, 0.770, -5.00, 1.405, -0.43, -0.008, LRT_BLUE, "full", grime=0.0, ao_bias=0.92)
    # 3. Stairwell North landing soffit nose (tucked strictly below -0.14 top tread nose -> zero stair-step overlap!)
    b.add_box(0.772, 4.30, 1.385, 1.403, -0.43, -0.148, LRT_BLUE, "full", grime=0.0, ao_bias=0.92)
    # 4. East Bridge-B overlook fascia (X=[+4.302, +4.38], Y=[+1.405, +5.00], Z=[-0.43, -0.008])
    b.add_box(4.302, 4.38, 1.405, 5.00, -0.43, -0.008, LRT_BLUE, "full", grime=0.0, ao_bias=0.92)

    # Non-overlapping 0.64m concrete knee-wall (Z_bot=+0.002m -> 0 coplanar w/ deck top!) + yellow safety coping + stainless rails
    # 1. South overlook edge (Y=-4.96..-4.70, X=-4.01..0.73)
    b.add_box(-4.01, 0.73, -4.96, -4.70, 0.002, 0.58, CONC, "full", grime=0.0, ao_bias=0.94, subdiv_m=1.4)
    b.add_box(-4.02, 0.74, -4.98, -4.68, 0.56, 0.64, T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)
    for rz, rr in ((0.84, 0.017), (1.04, 0.024)):
        b.add_cylinder((-3.96, -4.83, rz), (0.68, -4.83, rz), rr, rr, segs=8, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.96)
    for px in (-3.90, -2.75, -1.60, -0.45, 0.61):
        b.add_cylinder((px, -4.83, 0.62), (px, -4.83, 1.04), 0.020, 0.020, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.94)

    # 2. Stairwell West cheek guard edge (X=0.48..0.73, Y=-4.66..1.38 -> 4cm clear of South knee -4.70!)
    b.add_box(0.48, 0.73, -4.66, 1.38, 0.002, 0.58, CONC, "full", grime=0.0, ao_bias=0.94, subdiv_m=1.5)
    b.add_box(0.47, 0.74, -4.66, 1.39, 0.56, 0.64, T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)
    for rz, rr in ((0.84, 0.017), (1.04, 0.024)):
        b.add_cylinder((0.61, -4.68, rz), (0.61, 1.34, rz), rr, rr, segs=8, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.96)
    for py in (-4.48, -3.05, -1.60, -0.15, 1.26):
        b.add_cylinder((0.61, py, 0.62), (0.61, py, 1.04), 0.020, 0.020, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.94)

    # 3. East Bridge-B overlook edge on North arm (X=4.04..4.29, Y=1.42..4.96) — leaves Concourse_Stair entry 100% OPEN!
    b.add_box(4.04, 4.29, 1.42, 4.96, 0.002, 0.58, CONC, "full", grime=0.0, ao_bias=0.94, subdiv_m=1.2)
    b.add_box(4.02, 4.30, 1.41, 4.98, 0.56, 0.64, T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)
    for rz, rr in ((0.84, 0.017), (1.04, 0.024)):
        b.add_cylinder((4.17, 1.46, rz), (4.17, 4.92, rz), rr, rr, segs=8, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.96)
    for py in (1.56, 2.66, 3.76, 4.86):
        b.add_cylinder((4.17, py, 0.62), (4.17, py, 1.04), 0.020, 0.020, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.94)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, grime_max_z=0.0, is_floor=True, planar_uv2=True)
    cols = [
        add_ucx_box(name, 1, -4.05, 4.30, 1.405, 5.00, -0.42, 0.000),
        add_ucx_box(name, 2, -4.05, 0.74, -5.00, 1.405, -0.42, 0.000),
        add_ucx_box(name, 3, -4.02, 0.74, -4.98, -4.68, 0.000, 0.64),
        add_ucx_box(name, 4, 0.46, 0.74, -4.68, 1.40, 0.000, 0.64),
        add_ucx_box(name, 5, 4.02, 4.30, 1.41, 4.98, 0.000, 0.64),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2600, min_z_check=1.00, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 5. SM_2026_BLong_StreetKiosk_V8 (4.90 X x 2.40 Y x 4.20 Z — Replaces 6-Cube Kiosk Blockout!)
#    Unity pos=(20.35, 0.00, 0.60), yaw=0 -> East (+X) service counter & awning faces B Long!
# ===========================================================================
def build_blong_street_kiosk_v8():
    name = "SM_2026_BLong_StreetKiosk_V8"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, CHB, YERO, LRT_BLUE])

    # Chamfered battered concrete plinth (4.96 x 2.46 x 0.44m) w/ DPWH hazard strip along street-facing East/South base
    b.add_chamfered_column(0.0, 0.0, 2.48, 1.23, 0.12, -0.02, 0.44, T2026, "concrete_rc", grime=1.0, ao_bias=0.92)
    b.add_box(2.38, 2.50, -1.14, 1.14, 0.0, 0.34, T2026, "curb_yb", grime=1.0, ao_bias=0.94, bevel=False)
    b.add_box(-2.36, 2.38, -1.25, -1.14, 0.0, 0.34, T2026, "curb_yb", grime=1.0, ao_bias=0.94, bevel=False)

    # Main masonry kiosk shell (recessed East +X service bay at X=[2.04..2.44] for real 3D interior depth!)
    b.add_box(-2.44, 2.08, -1.18, 1.18, 0.42, 1.80, CHB, "full", peel=0.42, grime=0.6, tint=0.45, ao_bias=0.92, subdiv_m=1.2)
    b.add_box(-2.44, 2.44, -1.18, 1.18, 1.78, 3.98, CONC, "full", peel=0.35, grime=0.0, tint=0.42, ao_bias=0.94, subdiv_m=1.2)
    # East (+X) lower masonry counter wall + side flanking walls framing the recessed service window (Y=-0.82..+0.82, Z=1.06..2.46)
    b.add_box(2.04, 2.44, -1.18, 1.18, 0.42, 1.06, CHB, "full", peel=0.40, grime=0.7, tint=0.45, ao_bias=0.92)
    b.add_box(2.04, 2.44, -1.18, -0.82, 1.04, 2.48, CONC, "full", grime=0.0, ao_bias=0.92)
    b.add_box(2.04, 2.44, 0.82, 1.18, 1.04, 2.48, CONC, "full", grime=0.0, ao_bias=0.92)
    # Recessed dark kiosk interior backplate inside East service window + stainless counter shelf + security rehas bars!
    b.add_box(2.06, 2.18, -0.84, 0.84, 1.06, 2.46, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.74, bevel=False)
    b.add_box(2.14, 2.74, -0.92, 0.92, 1.00, 1.10, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96)
    for ky in (-0.64, -0.32, 0.0, 0.32, 0.64):
        b.add_cylinder((2.38, ky, 1.08), (2.38, ky, 2.46), 0.016, 0.016, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.86)
    for kz in (1.58, 2.04):
        b.add_box(2.36, 2.40, -0.82, 0.82, kz - 0.018, kz + 0.018, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)

    # Sloped corrugated royal-blue / yero East (+X) awning visor w/ steel brackets & safety-yellow fascia trim!
    awn_xz = [(2.42, 2.86), (3.06, 2.54), (3.06, 2.44), (2.42, 2.74)]
    b.add_prism_xz(awn_xz, -1.08, 1.08, YERO, "full", grime=0.0, ao_bias=0.94, bevel=False)
    b.add_box(2.98, 3.10, -1.10, 1.10, 2.40, 2.58, LRT_BLUE, "full", grime=0.0, ao_bias=0.94, bevel=False)
    b.add_box(3.04, 3.12, -1.10, 1.10, 2.35, 2.43, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
    for sy in (-0.96, 0.96):
        b.add_cylinder((2.42, sy, 2.06), (2.98, sy, 2.46), 0.028, 0.024, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.88)

    # 4 chamfered RC corner pilasters + South (-Y) shuttered side window & caged AC condenser + downspout!
    for px, py in ((-2.34, -1.08), (2.34, -1.08), (-2.34, 1.08), (2.34, 1.08)):
        b.add_chamfered_column(px, py, 0.16, 0.16, 0.04, 0.42, 3.98, T2026, "concrete_rc", grime=0.3, ao_bias=0.94)
    # South (-Y) recessed shuttered window + tapered concrete drip-hood + caged AC unit
    b.add_box(-1.42, 0.28, -1.24, -1.14, 1.38, 1.50, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_box(-1.34, 0.20, -1.22, -1.12, 1.48, 2.42, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_prism_yz([(-1.46, 2.38), (-1.14, 2.38), (-1.14, 2.58), (-1.46, 2.48)], -1.48, 0.34, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, bevel=False)
    # Wall-mounted AC condenser box & steel brackets on South face
    b.add_box(0.84, 1.66, -1.52, -1.18, 2.66, 3.22, T2026, "truss_steel", grime=0.0, ao_bias=0.86)
    b.add_box(0.92, 1.58, -1.56, -1.50, 2.74, 3.14, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.78, bevel=False)
    for ax in (0.94, 1.56):
        b.add_cylinder((ax, -1.18, 2.38), (ax, -1.50, 2.68), 0.024, 0.024, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.86)
    # Grounded galvanized rainwater downspout on SW corner
    b.add_cylinder((-2.16, -1.24, 0.04), (-2.16, -1.24, 3.96), 0.042, 0.042, segs=6, mat_name=T2026, band="truss_steel", grime=0.6, ao_bias=0.88)

    # Perimeter concrete drip coping parapet (Z=3.94..4.20) + sloped corrugated roof cap inside parapet
    b.add_box(-2.52, 2.52, -1.26, 1.26, 3.94, 4.20, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)
    b.add_box(-2.54, 2.54, -1.28, 1.28, 3.74, 3.96, LRT_BLUE, "full", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_prism_yz([(-1.08, 3.98), (1.08, 4.14), (1.08, 4.22), (-1.08, 4.06)], -2.32, 2.32, YERO, "full", grime=0.0, ao_bias=0.93, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, grime_max_z=0.70, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -2.46, 2.46, -1.22, 1.22, 0.0, 4.20)]
    return export_and_audit_v3(name, ob, cols, tri_limit=2600, min_z_check=4.15, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 6. SM_Cover_Mid_BridgeGatePier_2p50m_V8 (1.70 x 1.70 x 2.50m — Replaces Raw Cube InnerPier!)
#    Unity pos=(-3.40, 0.00, 23.60), yaw=0
# ===========================================================================
def build_cover_mid_bridgegate_pier_v8():
    name = "SM_Cover_Mid_BridgeGatePier_2p50m_V8"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])

    # Chamfered octagonal battered stone plinth (1.72 x 1.72 x 0.68m)
    b.add_chamfered_column(0.0, 0.0, 0.86, 0.86, 0.16, -0.02, 0.68, T1896, "stone", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 0.82, 0.82, 0.15, 0.66, 0.78, T1896, "moldura_zocalo", grime=0.4, ao_bias=0.94)
    # Recessed chamfered stucco core shaft + 4 proud dressed-stone corner pilasters framing shadow panels!
    b.add_chamfered_column(0.0, 0.0, 0.74, 0.74, 0.12, 0.76, 2.22, STUCCO, "full", peel=0.60, grime=0.2, tint=0.48, ao_bias=0.94)
    for sx in (-0.64, 0.64):
        for sy in (-0.64, 0.64):
            b.add_chamfered_column(sx, sy, 0.16, 0.16, 0.04, 0.76, 2.22, T1896, "stone", grime=0.0, ao_bias=0.93)
    # Sculpted stone cornice cap & beveled crown (Z=2.20..2.50)
    b.add_chamfered_column(0.0, 0.0, 0.86, 0.86, 0.16, 2.20, 2.38, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.95)
    b.add_chamfered_column(0.0, 0.0, 0.76, 0.76, 0.16, 2.36, 2.50, T1896, "stone", grime=0.0, ao_bias=0.96)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.018, grime_max_z=0.70, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -0.85, 0.85, -0.85, 0.85, 0.0, 2.50)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1200, min_z_check=2.45, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 7. SM_1896_ArchPier_V8 (1.00 x 1.00 x 3.80m — Modular 1896 Portal/Arch Pier!)
# ===========================================================================
def build_1896_arch_pier_v8():
    name = "SM_1896_ArchPier_V8"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])

    b.add_chamfered_column(0.0, 0.0, 0.50, 0.50, 0.08, -0.03, 0.78, T1896, "stone", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 0.45, 0.45, 0.07, 0.76, 3.48, STUCCO, "full", peel=0.55, grime=0.2, tint=0.48, ao_bias=0.95)
    for qz in (1.20, 1.92, 2.64, 3.22):
        b.add_chamfered_column(0.0, 0.0, 0.475, 0.475, 0.07, qz - 0.14, qz + 0.14, T1896, "stone", grime=0.0, ao_bias=0.93, bevel=False)
    b.add_chamfered_column(0.0, 0.0, 0.52, 0.52, 0.08, 3.46, 3.80, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.95)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.018, grime_max_z=0.70, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -0.50, 0.50, -0.50, 0.50, 0.0, 3.80)]
    return export_and_audit_v3(name, ob, cols, tri_limit=900, min_z_check=3.75, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 8. SM_1896_CornerQuoin_V8 (1.00 x 1.00 x 4.00m — Smooth Weighted Bevels, Kills Shot2 Faceted BOTICA Quoin!)
# ===========================================================================
def build_1896_corner_quoin_v8():
    name = "SM_1896_CornerQuoin_V8"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])

    # Smooth weighted-bevel octagonal battered stone base + alternating dressed-stone quoin courses + molded cornice cap!
    b.add_chamfered_column(0.0, 0.0, 0.50, 0.50, 0.14, -0.03, 0.80, T1896, "stone", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 0.44, 0.44, 0.12, 0.78, 3.70, STUCCO, "full", peel=0.50, grime=0.2, tint=0.48, ao_bias=0.94)
    # Alternating bold/slim chamfered granite quoins cleanly stepped up the 4m shaft
    for idx, qz in enumerate((1.06, 1.54, 2.02, 2.50, 2.98, 3.46)):
        hw = 0.485 if idx % 2 == 0 else 0.465
        b.add_chamfered_column(0.0, 0.0, hw, hw, 0.13, qz - 0.17, qz + 0.17, T1896, "stone", grime=0.0, ao_bias=0.93)
    b.add_chamfered_column(0.0, 0.0, 0.52, 0.52, 0.14, 3.68, 4.00, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.024, grime_max_z=0.70, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -0.50, 0.50, -0.50, 0.50, 0.0, 4.00)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1200, min_z_check=3.95, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 9. SM_1896_SoffitBeam_V8 (2.00 x 2.00 x 0.45m — Modular 1896 Timber-Joist Ceiling Soffit!)
# ===========================================================================
def build_1896_soffit_beam_v8():
    name = "SM_1896_SoffitBeam_V8"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])

    # Coffered limewash stucco ceiling slab (Z=-0.30..0.00) + 3 exposed carved Narra joists (Z=-0.45..-0.28) + perimeter moldura!
    b.add_box(-1.00, 1.00, -1.00, 1.00, -0.30, 0.00, STUCCO, "full", peel=0.28, grime=0.0, tint=0.45, ao_bias=0.86)
    for jx in (-0.82, 0.0, 0.82):
        b.add_box(jx - 0.10, jx + 0.10, -0.98, 0.98, -0.45, -0.28, T1896, "narra", grime=0.0, ao_bias=0.78)
    for ey in (-0.96, 0.96):
        b.add_box(-1.01, 1.01, ey - 0.05, ey + 0.05, -0.36, 0.00, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.90)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, grime_max_z=0.0, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -1.00, 1.00, -1.00, 1.00, -0.45, 0.00)]
    return export_and_audit_v3(name, ob, cols, tri_limit=700, min_z_check=None, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 10. SM_1896_StepRamp_3Step_V8 (2.00 W x 1.20 Run x 0.36 Rise — Piedra China 3-Step w/ Flush _COL!)
# ===========================================================================
def build_1896_step_ramp_3step_v8():
    name = "SM_1896_StepRamp_3Step_V8"
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA])

    n_steps = 3
    run_y, rise_z, hw = 1.20, 0.36, 1.00
    dy, dz = run_y / n_steps, rise_z / n_steps
    # Solid stone base carriage + 3 beveled Piedra China granite treads aligned cleanly to linear ramp
    b.add_prism_yz([(0.0, -0.04), (run_y, -0.04), (run_y, rise_z - 0.06), (0.0, 0.0)],
                   -hw, hw, T1896, "stone", grime=0.9, ao_bias=0.88, bevel=False)
    for i in range(n_steps):
        y0, y1 = i * dy, (i + 1) * dy + 0.02
        z1 = (i + 1) * dz
        z0 = max(-0.04, i * dz - 0.02)
        b.add_box(-hw + 0.06, hw - 0.06, y0, min(run_y, y1), z0, z1, PIEDRA, "full",
                  peel=0.68, grime=0.6 if i == 0 else 0.1, tint=0.35, ao_bias=0.94)
    # Low beveled stone cheek curbs framing both sides cleanly
    for sgn in (-1.0, 1.0):
        x0, x1 = (hw - 0.07, hw) if sgn > 0 else (-hw, -hw + 0.07)
        b.add_prism_yz([(0.0, -0.04), (run_y, -0.04), (run_y, rise_z + 0.05), (0.0, 0.05)],
                       x0, x1, T1896, "stone", grime=0.8, ao_bias=0.93)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, grime_max_z=0.36, is_floor=True, planar_uv2=True)
    # 100% smooth flush linear ramp _COL prism (ZERO snag for movement & CODM slide-jump!)
    cols = [add_col_prism_yz(name, [(0.0, 0.0), (run_y, 0.0), (run_y, rise_z), (0.0, 0.0)], -hw, hw)]
    return export_and_audit_v3(name, ob, cols, tri_limit=600, min_z_check=0.35, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 11. SM_2026_PortalPier_V8 (1.00 x 1.00 x 3.80m — Modular 2026 Concrete Portal Pier!)
# ===========================================================================
def build_2026_portal_pier_v8():
    name = "SM_2026_PortalPier_V8"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])

    b.add_chamfered_column(0.0, 0.0, 0.50, 0.50, 0.08, -0.03, 0.76, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 0.46, 0.46, 0.07, 0.74, 3.50, CONC, "full", peel=0.30, grime=0.0, tint=0.35, ao_bias=0.94)
    # Brushed-steel corner guards + horizontal concrete formwork reveals
    for sx in (-0.42, 0.42):
        for sy in (-0.42, 0.42):
            b.add_box(sx - 0.04, sx + 0.04, sy - 0.04, sy + 0.04, 0.76, 3.46,
                      T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.92, bevel=False)
    for rz in (1.65, 2.60):
        b.add_chamfered_column(0.0, 0.0, 0.48, 0.48, 0.07, rz - 0.05, rz + 0.05, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_chamfered_column(0.0, 0.0, 0.52, 0.52, 0.08, 3.48, 3.80, T2026, "concrete_rc", grime=0.0, ao_bias=0.95)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.018, grime_max_z=0.70, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -0.50, 0.50, -0.50, 0.50, 0.0, 3.80)]
    return export_and_audit_v3(name, ob, cols, tri_limit=900, min_z_check=3.75, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 12. SM_2026_CornerColumn_V8 (1.00 x 1.00 x 4.00m — Smooth Chamfered RC Corner Column!)
# ===========================================================================
def build_2026_corner_column_v8():
    name = "SM_2026_CornerColumn_V8"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, LRT_BLUE])

    b.add_chamfered_column(0.0, 0.0, 0.50, 0.50, 0.14, -0.03, 0.78, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 0.45, 0.45, 0.13, 0.76, 3.62, CONC, "full", peel=0.28, grime=0.0, tint=0.35, ao_bias=0.94)
    # Vertical Art-Deco fluted concrete relief ribs on all 4 cardinal faces
    for rx, ry in ((0.0, -0.45), (0.0, 0.45), (-0.45, 0.0), (0.45, 0.0)):
        hx, hy = (0.12, 0.04) if ry != 0 else (0.04, 0.12)
        b.add_box(rx - hx, rx + hx, ry - hy, ry + hy, 0.84, 3.56, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 0.48, 0.48, 0.14, 3.60, 3.74, LRT_BLUE, "full", grime=0.0, ao_bias=0.94, bevel=False)
    b.add_chamfered_column(0.0, 0.0, 0.52, 0.52, 0.14, 3.72, 4.00, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.022, grime_max_z=0.70, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -0.50, 0.50, -0.50, 0.50, 0.0, 4.00)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1000, min_z_check=3.95, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 13. SM_2026_SoffitBeam_V8 (2.00 x 2.00 x 0.45m — Modular 2026 Concrete Ribbed Ceiling Soffit!)
# ===========================================================================
def build_2026_soffit_beam_v8():
    name = "SM_2026_SoffitBeam_V8"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, LRT_BLUE])

    b.add_box(-1.00, 1.00, -1.00, 1.00, -0.30, 0.00, CONC, "full", peel=0.22, grime=0.0, tint=0.35, ao_bias=0.86)
    for jx in (-0.82, 0.0, 0.82):
        b.add_box(jx - 0.11, jx + 0.11, -0.98, 0.98, -0.45, -0.28, T2026, "concrete_rc", grime=0.0, ao_bias=0.80)
    for cx in (-0.42, 0.42):
        b.add_cylinder((cx, -0.98, -0.34), (cx, 0.98, -0.34), 0.024, 0.024, segs=6,
                       mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.88)
    for ey in (-0.96, 0.96):
        b.add_box(-1.01, 1.01, ey - 0.05, ey + 0.05, -0.36, 0.00, LRT_BLUE, "full", grime=0.0, ao_bias=0.90)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, grime_max_z=0.0, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -1.00, 1.00, -1.00, 1.00, -0.45, 0.00)]
    return export_and_audit_v3(name, ob, cols, tri_limit=800, min_z_check=None, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 14. SM_2026_StepRamp_3Step_V8 (2.00 W x 1.20 Run x 0.36 Rise — Concrete 3-Step + Yellow Nosings + Flush _COL!)
# ===========================================================================
def build_2026_step_ramp_3step_v8():
    name = "SM_2026_StepRamp_3Step_V8"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])

    n_steps = 3
    run_y, rise_z, hw = 1.20, 0.36, 1.00
    dy, dz = run_y / n_steps, rise_z / n_steps
    b.add_prism_yz([(0.0, -0.04), (run_y, -0.04), (run_y, rise_z - 0.06), (0.0, 0.0)],
                   -hw, hw, CONC, "full", grime=0.9, ao_bias=0.88, bevel=False)
    for i in range(n_steps):
        y0, y1 = i * dy, (i + 1) * dy + 0.02
        z1 = (i + 1) * dz
        z0 = max(-0.04, i * dz - 0.02)
        b.add_box(-hw + 0.06, hw - 0.06, y0, min(run_y, y1), z0, z1, CONC, "full",
                  grime=0.7 if i == 0 else 0.1, ao_bias=0.93)
        if i in (0, n_steps - 1):
            b.add_box(-hw + 0.09, hw - 0.09, y0 + 0.005, y0 + 0.065, z1 - 0.022, z1 + 0.004,
                      T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)
    for sgn in (-1.0, 1.0):
        x0, x1 = (hw - 0.07, hw) if sgn > 0 else (-hw, -hw + 0.07)
        b.add_prism_yz([(0.0, -0.04), (run_y, -0.04), (run_y, rise_z + 0.05), (0.0, 0.05)],
                       x0, x1, T2026, "concrete_rc", grime=0.8, ao_bias=0.94)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, grime_max_z=0.36, is_floor=True, planar_uv2=True)
    cols = [add_col_prism_yz(name, [(0.0, 0.0), (run_y, 0.0), (run_y, rise_z), (0.0, 0.0)], -hw, hw)]
    return export_and_audit_v3(name, ob, cols, tri_limit=700, min_z_check=0.35, out_dir=EXPORT_V8_ARCH_DIR)


# ===========================================================================
# 15. SM_2026_ViaductShed_Fascia_V8 (7.60 X x 5.00 Y x 3.80 Z — Trimmed Exact Match for Bldg_SE_SpawnFlank_East_ViaductShed!)
#     Unity pos=(24.40, 0.00, -28.10), yaw=0 -> X=[20.60, 28.20], Z=[-30.60, -25.60], Y=[0.00, 3.80] (+0.20m clear of ShoringTower!)
# ===========================================================================
def build_2026_viaduct_shed_fascia_v8():
    name = "SM_2026_ViaductShed_Fascia_V8"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, CHB, YERO, LRT_BLUE])

    hx, hy = 3.80, 2.50
    # Subterranean foundation skirt (Z=-0.50..0.02) + battered concrete plinth (0.00..0.78) + CHB mid-wall (0.76..2.66) + RC frieze (2.64..3.64)
    b.add_box(-hx - 0.02, hx + 0.02, -hy - 0.02, hy + 0.02, -0.50, 0.02, CONC, "full", grime=1.0, ao_bias=0.84, bevel=False)
    b.add_chamfered_column(0.0, 0.0, hx + 0.04, hy + 0.04, 0.14, -0.02, 0.78, T2026, "concrete_rc", grime=1.0, ao_bias=0.92)
    b.add_box(-hx, hx, -hy, hy, 0.76, 2.66, CHB, "full", peel=0.38, grime=0.4, tint=0.45, ao_bias=0.92, subdiv_m=1.8)
    b.add_box(-hx, hx, -hy, hy, 2.64, 3.64, CONC, "full", peel=0.30, grime=0.0, tint=0.40, ao_bias=0.94, subdiv_m=1.8)

    # Structural chamfered concrete pilasters along all 4 corners + mid-bays + DPWH corner hazard bumpers!
    for py in (-2.30, 0.0, 2.30):
        for sx in (-hx, hx):
            b.add_chamfered_column(sx, py, 0.18, 0.20, 0.05, 0.0, 3.66, T2026, "concrete_rc", grime=0.5, ao_bias=0.94)
            if abs(py) > 2.0:
                b.add_chamfered_column(sx, py, 0.21, 0.23, 0.05, 0.0, 0.76, T2026, "curb_yb", grime=1.0, ao_bias=0.95, bevel=False)
    for px in (-1.90, 0.0, 1.90):
        for sy in (-hy, hy):
            b.add_chamfered_column(px, sy, 0.20, 0.18, 0.05, 0.0, 3.66, T2026, "concrete_rc", grime=0.5, ao_bias=0.94)

    # Visible North (+Y, facing SE Spawn!) Hero Facade: wide rolled-steel depot garage shutter + personnel entry door w/ blue awning + upper louvers!
    b.add_box(-3.20, -0.60, hy - 0.04, hy + 0.10, 0.0, 2.60, T2026, "truss_steel", grime=0.6, ao_bias=0.86, bevel=False)
    b.add_box(-3.12, -0.68, hy - 0.04, hy + 0.06, 0.02, 2.52, T2026, "rolap_steel", grime=0.6, ao_bias=0.82, bevel=False)
    b.add_box(-3.26, -0.54, hy - 0.04, hy + 0.24, 2.56, 2.78, LRT_BLUE, "full", grime=0.0, ao_bias=0.92, bevel=False)
    # Recessed personnel door + royal-blue rain visor on right North bay
    b.add_box(0.55, 1.55, hy - 0.04, hy + 0.06, 0.02, 2.24, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.5, ao_bias=0.78, bevel=False)
    b.add_box(0.35, 1.75, hy - 0.02, hy + 0.58, 2.34, 2.50, LRT_BLUE, "full", grime=0.0, ao_bias=0.94)
    b.add_box(0.34, 1.76, hy + 0.52, hy + 0.61, 2.28, 2.36, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
    # Upper clerestory galvanized louvers along North (+Y) & South (-Y) walls (Z=2.92..3.44)
    for ey_sgn in (-1.0, 1.0):
        ey = ey_sgn * hy
        vy0, vy1 = (ey - 0.04, ey + 0.07) if ey_sgn > 0 else (ey - 0.07, ey + 0.04)
        for lx0, lx1 in ((-3.35, -2.18), (-1.62, -0.28), (0.28, 1.62), (2.18, 3.35)):
            b.add_box(lx0, lx1, vy0, vy1, 2.94, 3.44, T2026, "rolap_steel", grime=0.0, ao_bias=0.80, bevel=False)

    # Visible West (-X) Facade: rolled-steel side shutter + upper clerestory louvers!
    b.add_box(-hx - 0.08, -hx + 0.04, -1.75, -0.35, 0.02, 2.48, T2026, "rolap_steel", grime=0.6, ao_bias=0.82, bevel=False)
    b.add_box(-hx - 0.20, -hx + 0.04, -1.85, -0.25, 2.46, 2.66, LRT_BLUE, "full", grime=0.0, ao_bias=0.92, bevel=False)
    for ly0, ly1 in ((-1.95, -0.30), (0.30, 1.95)):
        b.add_box(-hx - 0.07, -hx + 0.04, ly0, ly1, 2.94, 3.44, T2026, "rolap_steel", grime=0.0, ao_bias=0.80, bevel=False)

    # Crisp concrete parapet coping crown (Z=3.58..3.80) + low-pitched corrugated Yero shed roof & steel exhaust vent!
    b.add_box(-hx - 0.12, hx + 0.12, -hy - 0.12, hy + 0.12, 3.58, 3.80, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)
    b.add_box(-hx - 0.14, hx + 0.14, -hy - 0.14, hy + 0.14, 3.44, 3.60, LRT_BLUE, "full", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_prism_yz([(-hy + 0.14, 3.62), (hy - 0.14, 3.74), (hy - 0.14, 3.82), (-hy + 0.14, 3.70)],
                   -hx + 0.14, hx - 0.14, YERO, "full", grime=0.0, ao_bias=0.93, bevel=False)
    for vx in (-1.40, 1.40):
        b.add_cylinder((vx, -0.30, 3.70), (vx, -0.30, 4.10), 0.34, 0.30, segs=10, mat_name=T2026, band="truss_steel", ao_bias=0.90)
        b.add_cylinder((vx, -0.30, 4.08), (vx, -0.30, 4.20), 0.42, 0.12, segs=10, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.94)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.018, grime_max_z=0.70, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -hx, hx, -hy, hy, 0.0, 3.80)]
    return export_and_audit_v3(name, ob, cols, tri_limit=3000, min_z_check=3.75, out_dir=EXPORT_V8_ARCH_DIR)


BUILDERS_V8_ARCH = [
    build_mid_stair_west_privacy_wall_v8,
    build_a_azotea_thick_deck_v8,
    build_azotea_balustrade_6p2m_v8,
    build_b_concourse_thick_deck_v8,
    build_blong_street_kiosk_v8,
    build_cover_mid_bridgegate_pier_v8,
    build_1896_arch_pier_v8,
    build_1896_corner_quoin_v8,
    build_1896_soffit_beam_v8,
    build_1896_step_ramp_3step_v8,
    build_2026_portal_pier_v8,
    build_2026_corner_column_v8,
    build_2026_soffit_beam_v8,
    build_2026_step_ramp_3step_v8,
    build_2026_viaduct_shed_fascia_v8,
]

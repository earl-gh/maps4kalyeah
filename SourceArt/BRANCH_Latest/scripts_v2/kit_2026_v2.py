r"""
BRANCH V2 Gate 3A — Group 4 & 5: Authentic 2026 Manila LRT-1 Viaduct, Carriedo Station, DPWH Footbridge,
Quiapo Underpass & Avenida/Karinderya RC Shopfront Kits (`kit_2026_v2.py`).

Enforces ALL 2026 @ph-macro-arch (#64) rules & #69/#75 TPS locks:
  - LRT-1 Hammerhead & Circular Site Piers with MANDATORY 0.35m SHADOW GAP (6.30..6.65m):
    4 concrete bearing pedestals + 4 black ribbed elastomeric neoprene pads + central seismic shear key + strapped 150mm PVC drain!
  - Precast Trapezoidal Box Girder (1.90m deep, cantilevered wing soffits, 1.25m acoustic parapet) & Ø32mm Catenary Mast!
  - Carriedo Canopy (14m L x 9.2m W — leaves 3.5-4.0m open skybox strips flanking viaduct!), arched open-web trusses + LRT-1 CARRIEDO fascia!
  - DPWH Mid Footbridge (16m span, +3.80m deck / 3.45m soffit, trapezoidal bolted Warren truss node gusset plates,
    <=0.85m solid kick-plate + open rail ends, 60% opaque 2.45m mid-span panels + central 2.45m BAWAL TUMAWID divider, curved 3-sheet yero vault w/ 0.25m eave gap!)
  - Quiapo Underpass (-1.80m floor, +1.80m [3.60m clear] portal hood soffit, 0.80m QUIAPO UNDERPASS fascia, 200x200mm subway tiles,
    center Ø50mm stainless stair double handrail, 0.30m galvanized floor trench drain grate, open middle West parapet <=0.85m solid!)
  - Karinderya & Avenida 2-Story RC+CHB Shopfronts (45-deg ochava corner, 3.50m clear portico, TUCKED 0.35m rolap box behind 0.45m RC lintel,
    0.85m cantilevered tapered media agua, 0.16m recessed 2F jalousies, rooftop cylindrical water tank on tripod stand, and destructible ClosedRolap!)
"""

import math

from v2_arch_lib import (
    V2ArchBuilder,
    add_col_prism_yz,
    add_ucx_box,
    export_and_audit_v2,
    finalize_v2_arch_mesh,
    reset_scene,
)

T2026 = "M_BRANCH_Trim2026_V2"
CONC_SUB = "M_BRANCH_Tile_ConcreteSubway_V2"
SIGN = "M_BRANCH_Signage_V2"

# 3-sheet weathered yero U-ranges (locked 1:1 with v2_uv_contract.json!)
YERO_CLEAN = (0.008, 0.325)
YERO_STREAK = (0.341, 0.659)
YERO_RUST = (0.675, 0.992)
NEOPRENE_U = (0.02, 0.48)
STAINLESS_U = (0.52, 0.98)


def _add_elastomeric_bearing_assembly(b, z_cap_top, xs_ped, y_half_ped=0.58):
    """MANDATORY 0.35m SHADOW GAP (z_cap_top .. z_cap_top+0.35m): 4 concrete pedestals + 4 ribbed neoprene pads + seismic key!"""
    z0 = z_cap_top
    z_ped1 = z0 + 0.14   # 14cm concrete bearing pedestal
    z_pad1 = z0 + 0.30   # 16cm laminated black elastomeric neoprene pad (with steel shim ribs!)
    z_top = z0 + 0.35    # 5cm upper steel sole plate receiving box girder!

    for px in xs_ped:
        for sy in (-y_half_ped, y_half_ped):
            # Concrete bearing pedestal
            b.add_box(px - 0.34, px + 0.34, sy - 0.32, sy + 0.32, z0 - 0.02, z_ped1,
                      T2026, "concrete_rc", grime=0.0, ao_bias=0.76)
            # Ribbed laminated black neoprene elastomeric bearing pad (2 stacked stepped layers = crisp shadow silhouette!)
            b.add_box(px - 0.28, px + 0.28, sy - 0.26, sy + 0.26, z_ped1 - 0.01, z_ped1 + 0.08,
                      T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.68)
            b.add_box(px - 0.25, px + 0.25, sy - 0.23, sy + 0.23, z_ped1 + 0.07, z_pad1,
                      T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.68)
            # Top steel girder sole plate
            b.add_box(px - 0.30, px + 0.30, sy - 0.28, sy + 0.28, z_pad1 - 0.01, z_top,
                      T2026, "truss_steel", grime=0.0, ao_bias=0.78)

    # Central concrete seismic shear key stopper block sitting in the shadow gap!
    b.add_chamfered_column(0.0, 0.0, 0.44, 0.44, 0.08, z0 - 0.02, z0 + 0.28,
                           T2026, "concrete_rc", grime=0.0, ao_bias=0.74)


# ===========================================================================
# 1. SM_2026_LRT1_HammerheadPier (Hero LRT-1 Manila Engineering Piece w/ 0.35m Shadow Gap & PVC Drain!)
# ===========================================================================
def build_lrt1_hammerhead_pier():
    name = "SM_2026_LRT1_HammerheadPier"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])

    # 1. 1.20m Yellow/Black DPWH Chamfered Crash Plinth (Z = 0.00..1.20m, 2.24 x 2.10m!)
    b.add_chamfered_column(0.0, 0.0, 1.12, 1.05, 0.24, 0.0, 1.12, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 1.04, 0.98, 0.22, 1.10, 1.24, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)

    # 2. Fluted Chamfered RC Shaft (Z = 1.20..4.82m, 1.90 x 1.80m!)
    b.add_chamfered_column(0.0, 0.0, 0.95, 0.90, 0.20, 1.20, 4.82, CONC_SUB, "formwork_concrete",
                           peel=0.25, grime=0.0, tint=0.35, ao_bias=0.94)
    # Architectural vertical concrete recess pilasters/ribs along ±X & ±Y shaft faces (eliminates flat pillar!)
    for sx in (-0.98, 0.98):
        for sy in (-0.42, 0.42):
            b.add_box(sx - 0.05, sx + 0.05, sy - 0.14, sy + 0.14, 1.35, 4.72,
                      T2026, "concrete_rc", grime=0.0, ao_bias=0.90)
    # Strapped Ø150mm gray PVC rainwater downpipe clamped along +X shaft face + stainless collar bands!
    b.add_cylinder((1.06, 0.0, 0.20), (1.06, 0.0, 5.10), 0.082, 0.082, segs=8,
                   mat_name=T2026, band="truss_steel", grime=0.9, ao_bias=0.88)
    b.add_cylinder((1.06, 0.0, 0.22), (1.28, 0.0, 0.08), 0.082, 0.082, segs=8,
                   mat_name=T2026, band="truss_steel", grime=1.0, ao_bias=0.86)
    for cz in (1.50, 2.75, 4.00):
        b.add_box(0.92, 1.16, -0.11, 0.11, cz - 0.035, cz + 0.035,
                  T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.86)

    # 3. Flaring Cantilevered Hammerhead Bent Cap (Soffit starts at +4.80m clear -> top at +6.30m, 7.80m W!)
    # Sculpted trapezoidal cantilevered profile in XZ extruded along Y = -1.04..+1.04m (2.08m deep!)
    cap_xz = [
        (-1.02, 4.80),
        (1.02,  4.80),
        (3.90,  5.58),
        (3.90,  6.30),
        (-3.90, 6.30),
        (-3.90, 5.58),
    ]
    b.add_prism_xz(cap_xz, -1.04, 1.04, CONC_SUB, "formwork_concrete", peel=0.20, grime=0.0, tint=0.4, ao_bias=0.90)
    # Proud chamfered top coping band around hammerhead cap rim (6.16..6.32m)
    b.add_box(-3.96, 3.96, -1.10, 1.10, 6.16, 6.32, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)

    # 4. MANDATORY 0.35m SHADOW GAP (6.30..6.65m): 4 Pedestals + 4 Ribbed Black Neoprene Pads + Seismic Shear Key!
    _add_elastomeric_bearing_assembly(b, z_cap_top=6.30, xs_ped=(-2.55, 2.55), y_half_ped=0.56)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.018, overhang_z=4.85, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -1.12, 1.12, -1.05, 1.05, 0.0, 4.82),
        add_ucx_box(name, 2, -3.94, 3.94, -1.08, 1.08, 4.80, 6.65),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2600, min_z_check=6.60)


# ===========================================================================
# 2. SM_2026_LRT1_CircularSitePier (2.10m Dia B-Site Circular Pier >= 4.80m Clear + 0.35m Bearing Cap!)
# ===========================================================================
def build_lrt1_circular_site_pier():
    name = "SM_2026_LRT1_CircularSitePier"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])

    # 1.20m yellow/black cylindrical crash collar (radius 1.14m -> 2.28m Ø base!)
    b.add_cylinder((0.0, 0.0, 0.0), (0.0, 0.0, 1.16), 1.14, 1.12, segs=12,
                   mat_name=T2026, band="curb_yb", grime=1.0, ao_bias=0.92)
    b.add_cylinder((0.0, 0.0, 1.14), (0.0, 0.0, 1.28), 1.12, 1.05, segs=12,
                   mat_name=T2026, band="concrete_rc", grime=0.0, ao_bias=0.94)

    # Main 2.10m Ø (r=1.05m) circular RC column shaft (1.24..4.84m!)
    b.add_cylinder((0.0, 0.0, 1.24), (0.0, 0.0, 4.84), 1.05, 1.05, segs=12,
                   mat_name=CONC_SUB, band="formwork_concrete", peel=0.25, grime=0.0, tint=0.35, ao_bias=0.94)
    # Strapped Ø150mm vertical rainwater drain pipe along +X flank + straps
    b.add_cylinder((1.14, 0.0, 0.20), (1.14, 0.0, 5.10), 0.082, 0.082, segs=8,
                   mat_name=T2026, band="truss_steel", grime=0.9, ao_bias=0.88)
    for cz in (1.50, 2.85, 4.15):
        b.add_box(1.00, 1.24, -0.10, 0.10, cz - 0.035, cz + 0.035,
                  T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.86)

    # Flaring octagonal circular-pier capital (4.80..6.30m) + 0.35m bearing shadow gap (6.30..6.65m)!
    b.add_cylinder((0.0, 0.0, 4.80), (0.0, 0.0, 5.75), 1.06, 1.95, segs=8,
                   mat_name=CONC_SUB, band="formwork_concrete", grime=0.0, ao_bias=0.90)
    b.add_chamfered_column(0.0, 0.0, 2.25, 1.55, 0.35, 5.72, 6.32, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)
    _add_elastomeric_bearing_assembly(b, z_cap_top=6.30, xs_ped=(-1.45, 1.45), y_half_ped=0.72)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.016, overhang_z=4.85, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -1.10, 1.10, -1.10, 1.10, 0.0, 4.82),
        add_ucx_box(name, 2, -2.25, 2.25, -1.55, 1.55, 4.80, 6.65),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2400, min_z_check=6.60)


# ===========================================================================
# 3. SM_2026_LRT1_BoxGirder_12m (12.0m L x 8.40m W x 1.90m Deep Trapezoidal Precast Girder + Acoustic Parapet!)
# ===========================================================================
def build_lrt1_box_girder():
    name = "SM_2026_LRT1_BoxGirder_12m"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    # Origin Z=0.0 = girder underside (snaps directly onto pier bearing sole plates at world Y=+6.65m!)
    # Runs along Y = -6.00..+6.00 (12.0m viaduct span!), Width X = -4.20..+4.20 (8.40m deck!)
    # Authentic trapezoidal precast concrete box girder profile in XZ:
    # Bottom belly 4.40m wide (-2.20..+2.20 at Z=0.0) -> flaring webs to ±3.10 at Z=1.42 -> cantilevered wing slabs ±4.20 at Z=1.62..1.90!
    girder_xz = [
        (-2.20, 0.00),
        (2.20,  0.00),
        (3.05,  1.42),
        (4.20,  1.62),
        (4.20,  1.90),
        (-4.20, 1.90),
        (-4.20, 1.62),
        (-3.05, 1.42),
    ]
    b.add_prism_xz(girder_xz, -6.00, 6.00, CONC_SUB, "formwork_concrete", peel=0.15, grime=0.0, tint=0.35, ao_bias=0.90)

    # Transverse precast concrete cantilever wing-rib stiffeners underneath overhangs every 3.0m!
    for ry in (-4.50, -1.50, 1.50, 4.50):
        for sgn in (-1.0, 1.0):
            rib_xz = [(sgn * 2.75, 1.02), (sgn * 4.10, 1.58), (sgn * 4.10, 1.66), (sgn * 2.95, 1.46)]
            b.add_prism_xz(rib_xz, ry - 0.12, ry + 0.12, T2026, "concrete_rc", grime=0.0, ao_bias=0.80)

    # Twin 1.25m tall ribbed concrete acoustic parapet walls (Z=1.88..3.13m) + top galvanized rail + fascia groove!
    for sgn in (-1.0, 1.0):
        x_in = sgn * 3.84
        x_out = sgn * 4.22
        xl, xh = min(x_in, x_out), max(x_in, x_out)
        b.add_box(xl, xh, -6.00, 6.00, 1.88, 3.08, CONC_SUB, "formwork_concrete", grime=0.0, ao_bias=0.92, subdiv_m=2.0)
        # Beveled concrete edge fascia band + steel pipe top rail
        b.add_box(xl - 0.04, xh + 0.04, -6.00, 6.00, 3.04, 3.16, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)
        # Ribbed acoustic vertical pilasters along outer parapet every 2.0m
        for py in (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0):
            px0 = 4.20 if sgn > 0 else -4.28
            px1 = 4.28 if sgn > 0 else -4.20
            b.add_box(px0, px1, py - 0.10, py + 0.10, 1.92, 3.05, T2026, "concrete_rc", grime=0.0, ao_bias=0.88)
        # Galvanized steel safety pipe rail atop acoustic parapet (Z=3.34m)
        rx = sgn * 4.03
        b.add_cylinder((rx, -5.95, 3.36), (rx, 5.95, 3.36), 0.025, 0.025, segs=6,
                       mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.94)
        for py in (-5.0, -2.5, 0.0, 2.5, 5.0):
            b.add_cylinder((rx, py, 3.14), (rx, py, 3.36), 0.022, 0.022, segs=6,
                           mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.92)

    # Twin railway steel running track beams atop viaduct deck (double-track LRT-1!)
    for tx in (-2.55, -1.12, 1.12, 2.55):
        b.add_box(tx - 0.06, tx + 0.06, -6.00, 6.00, 1.88, 2.04, T2026, "truss_steel", grime=0.0, ao_bias=0.86)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.018, grime_max_z=0.0)
    cols = [
        add_ucx_box(name, 1, -4.20, 4.20, -6.00, 6.00, 0.0, 1.90),
        add_ucx_box(name, 2, -4.25, -3.82, -6.00, 6.00, 1.90, 3.16),
        add_ucx_box(name, 3, 3.82, 4.25, -6.00, 6.00, 1.90, 3.16),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2600, min_z_check=3.20)


# ===========================================================================
# 4. SM_2026_LRT1_CatenaryMast (Galvanized H-Beam Mast + Cantilevered Arm + Insulators + Ø32mm Wires!)
# ===========================================================================
def build_lrt1_catenary_mast():
    name = "SM_2026_LRT1_CatenaryMast"
    reset_scene()
    b = V2ArchBuilder([T2026])
    # Origin Z=0.0 at girder center/curb base; 5.40m tall double-cantilever LRT-1 OCS mast + 6.0m Ø32mm twin wires!
    # Bolted steel baseplate + pedestal
    b.add_box(-0.26, 0.26, -0.26, 0.26, 0.0, 0.14, T2026, "truss_steel", grime=0.0, ao_bias=0.88)
    # Main H-beam steel vertical mast (0.12..5.40m)
    b.add_box(-0.14, 0.14, -0.14, -0.08, 0.12, 5.40, T2026, "truss_steel", grime=0.0, ao_bias=0.90)
    b.add_box(-0.14, 0.14, 0.08, 0.14, 0.12, 5.40, T2026, "truss_steel", grime=0.0, ao_bias=0.90)
    b.add_box(-0.04, 0.04, -0.09, 0.09, 0.12, 5.40, T2026, "truss_steel", grime=0.0, ao_bias=0.86)

    # Twin cantilevered registration/steady-arm brackets extending left & right over double tracks (±2.0m X!)
    for sgn in (-1.0, 1.0):
        # Upper diagonal tension rod + lower horizontal strut (all >=32mm anti-shimmer!)
        b.add_cylinder((0.0, 0.0, 5.25), (sgn * 2.15, 0.0, 4.42), 0.026, 0.026, segs=6,
                       mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.92)
        b.add_cylinder((0.0, 0.0, 4.18), (sgn * 2.15, 0.0, 4.42), 0.028, 0.028, segs=6,
                       mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.92)
        # Ribbed ceramic porcelain insulator stack at mast root
        for iz in (4.20, 5.18):
            b.add_cylinder((sgn * 0.22, 0.0, iz), (sgn * 0.52, 0.0, iz - (0.09 if iz > 4.5 else -0.04)),
                           0.055, 0.055, segs=6, mat_name=T2026, band="neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.86)
        # Drop steady-arm dropper down to contact wire height Z=3.85m (connects both upper & lower arms!)
        b.add_cylinder((sgn * 1.85, 0.0, 4.56), (sgn * 1.85, 0.0, 3.82), 0.022, 0.022, segs=6,
                       mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.92)
        # Anti-shimmer Ø32mm (r=0.016m) twin contact (3.85m) & messenger (4.44m) OCS wires running 6.0m along Y!
        b.add_cylinder((sgn * 1.85, -3.00, 3.85), (sgn * 1.85, 3.00, 3.85), 0.016, 0.016, segs=6,
                       mat_name=T2026, band="neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.88)
        b.add_cylinder((sgn * 1.85, -3.00, 4.44), (sgn * 1.85, 3.00, 4.44), 0.016, 0.016, segs=6,
                       mat_name=T2026, band="neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.88)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.0)
    cols = [add_ucx_box(name, 1, -0.26, 0.26, -0.26, 0.26, 0.0, 5.40)]
    return export_and_audit_v2(name, ob, cols, tri_limit=1200, min_z_check=5.20)


# ===========================================================================
# 5. SM_2026_CarriedoCanopy_14m (Arched Open-Web Steel Trusses + Barrel-Vault + Bold 1.0m LRT-1 CARRIEDO Fascia!)
# ===========================================================================
def build_carriedo_canopy():
    name = "SM_2026_CarriedoCanopy_14m"
    reset_scene()
    b = V2ArchBuilder([T2026, SIGN])
    # 14.0m L (Y = -7.00..+7.00), 9.20m W (X = -4.60..+4.60 -> leaves 3.5-4.0m open skybox strips flanking viaduct!)
    # Origin Z=0.0 = platform/parapet top level (place at world Y=+9.50m above viaduct track!); clear canopy height = 4.60m!
    # 4 pairs of galvanized WF steel portal columns along Y = -6.0, -2.0, +2.0, +6.0 at X = ±4.25m
    col_ys = (-6.0, -2.0, 2.0, 6.0)
    for cy in col_ys:
        for sgn in (-1.0, 1.0):
            cx = sgn * 4.25
            b.add_box(cx - 0.16, cx + 0.16, cy - 0.18, cy + 0.18, 0.0, 3.55, T2026, "truss_steel", grime=0.0, ao_bias=0.88)
            # Bolted steel column baseplate + gussets
            b.add_box(cx - 0.26, cx + 0.26, cy - 0.26, cy + 0.26, 0.0, 0.12, T2026, "truss_steel", grime=0.0, ao_bias=0.84)
            # Diagonal steel knee brace up to arch truss
            b.add_cylinder((cx, cy, 2.55), (cx - sgn * 1.15, cy, 3.65), 0.055, 0.055, segs=6,
                           mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)

        # Arched open-web Warren steel roof truss spanning X = -4.40..+4.40 (Z rises from 3.45m at eaves to 4.95m at crown!)
        n_arc = 8
        pts_bot, pts_top = [], []
        for i in range(n_arc + 1):
            t = -1.0 + 2.0 * (i / n_arc)
            ax = t * 4.35
            z_b = 3.45 + 1.15 * (1.0 - t * t)
            z_t = z_b + 0.42
            pts_bot.append((ax, z_b))
            pts_top.append((ax, z_t))
        for i in range(n_arc):
            x0, zb0 = pts_bot[i]
            x1, zb1 = pts_bot[i + 1]
            _, zt0 = pts_top[i]
            _, zt1 = pts_top[i + 1]
            # Bottom & top arch chords + alternating Warren truss diagonals!
            b.add_cylinder((x0, cy, zb0), (x1, cy, zb1), 0.055, 0.055, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.84)
            b.add_cylinder((x0, cy, zt0), (x1, cy, zt1), 0.055, 0.055, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)
            if i % 2 == 0:
                b.add_cylinder((x0, cy, zb0), (x1, cy, zt1), 0.036, 0.036, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.84)
            else:
                b.add_cylinder((x0, cy, zt0), (x1, cy, zb1), 0.036, 0.036, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.84)

    # Longitudinal C-purlin beams + segmented curved corrugated barrel-vault roof shell (3 weathered yero bands!)
    n_roof = 6
    yero_cycle = (YERO_CLEAN, YERO_STREAK, YERO_RUST)
    for i in range(n_roof):
        t0 = -1.0 + 2.0 * (i / n_roof)
        t1 = -1.0 + 2.0 * ((i + 1) / n_roof)
        x0, x1 = t0 * 4.55, t1 * 4.55
        z0 = 3.92 + 1.15 * (1.0 - t0 * t0)
        z1 = 3.92 + 1.15 * (1.0 - t1 * t1)
        # Longitudinal C-purlin beam beneath roof sheet
        b.add_box(x0 - 0.05, x0 + 0.05, -7.00, 7.00, z0 - 0.14, z0 + 0.02, T2026, "truss_steel", grime=0.0, ao_bias=0.82)
        # Curved galvanized/weathered roof panel (shingle-lapped +0.018m per alternating sheet -> zero coplanar edge!)
        z_lap = 0.018 if (i % 2 == 1) else 0.0
        p_xz = [(x0 - 0.03, z0 + z_lap), (x1 + 0.03, z1 + z_lap),
                (x1 + 0.03, z1 + z_lap + 0.12), (x0 - 0.03, z0 + z_lap + 0.12)]
        b.add_prism_xz(p_xz, -7.00, 7.00, T2026, "yero_3sheet", u_range=yero_cycle[i % 3], grime=0.0, ao_bias=0.92)

    # BOLD 1.00m TALL NAVY-BLUE & SAFETY-YELLOW 'LRT-1 CARRIEDO' FASCIA BEAMS ON BOTH OUTER SIDES (Z=2.92..3.92m)!
    for sgn in (-1.0, 1.0):
        fx0 = 4.38 if sgn > 0 else -4.64
        fx1 = 4.64 if sgn > 0 else -4.38
        # Structural steel fascia box frame mapped to LRT navy/yellow trim
        b.add_box(fx0, fx1, -7.00, 7.00, 2.90, 3.94, T2026, "lrt_fascia", grime=0.0, ao_bias=0.92)
        # Crisp signage panel inset proudly on the outer face mapped 1:1 to T_BRANCH_Signage_Master["LRT1_CARRIEDO"]!
        sx0 = 4.62 if sgn > 0 else -4.68
        sx1 = 4.68 if sgn > 0 else -4.62
        b.add_box(sx0, sx1, -4.60, 4.60, 2.98, 3.86, SIGN, "LRT1_CARRIEDO", grime=0.0, ao_bias=0.96)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.0)
    cols = [
        add_ucx_box(name, 1, -4.65, 4.65, -7.00, 7.00, 2.90, 5.20),
        add_ucx_box(name, 2, -4.45, -4.05, -6.20, 6.20, 0.0, 3.00),
        add_ucx_box(name, 3, 4.05, 4.45, -6.20, 6.20, 0.0, 3.00),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=3400, min_z_check=5.00)


# ===========================================================================
# 6. SM_2026_Concourse_Deck_4m (+3.80m Deck, 0.85m Solid Concrete Kick-Wall + Open Stainless Rail + 2.45m Anchor Wall!)
# ===========================================================================
def build_concourse_deck():
    name = "SM_2026_Concourse_Deck_4m"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    # Origin Z=0.0 = walkable concourse mezzanine deck (place at world Y=+3.80m!)
    # Ribbed concrete deck slab (4.0m W x 3.8m D, Z=-0.35..0.0) + underside concrete drop beams
    b.add_box(-2.00, 2.00, -1.90, 1.90, -0.35, 0.0, CONC_SUB, "formwork_concrete", grime=0.0, tint=0.30, ao_bias=0.92, subdiv_m=1.25)
    b.add_box(-2.02, 2.02, -1.98, -1.80, -0.38, 0.03, T2026, "lrt_fascia", grime=0.0, ao_bias=0.90)
    for bx in (-1.60, 0.0, 1.60):
        b.add_box(bx - 0.14, bx + 0.14, -1.88, 1.88, -0.58, -0.32, T2026, "concrete_rc", grime=0.0, ao_bias=0.80)

    # TPS LOCK #3: STRICT <=0.85m SOLID CHAMFERED CONCRETE KICK-WALL (Z=0.0..0.85m) along front (-Y) edge!
    b.add_box(-2.00, 1.56, -1.92, -1.64, -0.02, 0.85, T2026, "concrete_rc", grime=0.0, ao_bias=0.94, subdiv_m=1.2)
    # Yellow safety edge strip along concrete kick-wall cap
    b.add_box(-2.00, 1.56, -1.95, -1.61, 0.77, 0.85, T2026, "curb_yb", grime=0.0, ao_bias=0.96)

    # Open bullet-permeable stainless double pipe rail (Z=0.85..1.05m, Ø42mm anti-shimmer!)
    b.add_cylinder((-1.95, -1.78, 1.03), (1.56, -1.78, 1.03), 0.024, 0.024, segs=6,
                   mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96)
    for px in (-1.80, -0.90, 0.0, 0.90, 1.45):
        b.add_cylinder((px, -1.78, 0.83), (px, -1.78, 1.03), 0.022, 0.022, segs=6,
                       mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)

    # TPS LOCK #4: FULL 2.45m SOLID NORTH CONCRETE ANCHOR WALL at right end (X=1.54..2.00, Y=-1.92..+0.90, Z=0.0..2.48m!)
    b.add_box(1.54, 2.00, -1.94, 0.85, -0.02, 2.48, CONC_SUB, "formwork_concrete", peel=0.20, grime=0.0, tint=0.35, ao_bias=0.94, subdiv_m=1.1)
    # Beveled concrete coping cap on top of 2.45m anchor wall
    b.add_box(1.50, 2.04, -1.98, 0.89, 2.40, 2.50, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.015, grime_max_z=0.0, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, -1.92, 1.90, -0.35, 0.0),
        add_ucx_box(name, 2, -2.00, 1.56, -1.94, -1.62, 0.0, 0.85),  # Solid bullet cover caps at 0.85m!
        add_ucx_box(name, 3, 1.52, 2.02, -1.96, 0.87, 0.0, 2.50),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=1800, min_z_check=2.45)


# ===========================================================================
# 7. SM_2026_Concourse_Stair_2p6m (2.60m Clear Commuter Stair, +3.44m Rise, Yellow Nosings + Stainless Rail + *_COL!)
# ===========================================================================
def build_concourse_stair():
    name = "SM_2026_Concourse_Stair_2p6m"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    clear_w = 2.60
    hw = clear_w * 0.5
    run_y = 6.00
    rise_z = 3.44
    n_steps = 18
    dy = run_y / n_steps
    dz = rise_z / n_steps

    # Sloped concrete stair stringer slab underneath
    b.add_prism_yz([(0.0, 0.0), (run_y, 0.0), (run_y, rise_z - dz), (0.0, 0.02)],
                   -hw - 0.04, hw + 0.04, CONC_SUB, "formwork_concrete", grime=0.8, ao_bias=0.90)
    # 18 concrete commuter treads with high-contrast yellow safety abrasive nosings!
    for i in range(n_steps):
        y0 = i * dy
        y1 = (i + 1) * dy + 0.02
        z1 = (i + 1) * dz
        z0 = max(0.0, i * dz - 0.04)
        b.add_box(-hw - 0.01, hw + 0.01, y0, y1, z0, z1, CONC_SUB, "formwork_concrete",
                  grime=0.9 if z1 < 0.72 else 0.0, ao_bias=0.92)
        # Yellow safety nosing lip along front edge of every step!
        b.add_box(-hw + 0.02, hw - 0.02, y0 - 0.01, y0 + 0.06, z1 - 0.04, z1 + 0.008,
                  T2026, "curb_yb", grime=0.0, ao_bias=0.96)

    # Twin sloped concrete cheek walls (capped strictly <=0.85m!) + brushed stainless double pipe handrail (0.85..1.05m)!
    for sgn in (-1.0, 1.0):
        x0 = sgn * hw if sgn > 0 else sgn * (hw + 0.28)
        x1 = sgn * (hw + 0.28) if sgn > 0 else sgn * hw
        b.add_prism_yz([(0.0, 0.0), (run_y, 0.0), (run_y, rise_z + 0.83), (0.0, 0.83)],
                       x0, x1, T2026, "concrete_rc", grime=1.0, ao_bias=0.94)
        rx = sgn * (hw + 0.14)
        b.add_cylinder((rx, 0.08, 1.04), (rx, run_y - 0.08, rise_z + 1.04), 0.024, 0.024, segs=6,
                       mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96)
        for p in range(6):
            t = p / 5.0
            py = 0.20 + (run_y - 0.40) * t
            pz = rise_z * t
            b.add_cylinder((rx, py, pz + 0.81), (rx, py, pz + 1.04), 0.020, 0.020, segs=6,
                           mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.70, is_floor=True)
    cols = [
        add_col_prism_yz(name, [(0.0, 0.0), (run_y, 0.0), (run_y, rise_z), (0.0, 0.04)], -hw, hw),
        add_ucx_box(name, 1, -hw - 0.30, -hw, 0.0, run_y, 0.0, rise_z + 0.85),
        add_ucx_box(name, 2, hw, hw + 0.30, 0.0, run_y, 0.0, rise_z + 0.85),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2600, min_z_check=4.2)


# ===========================================================================
# 8. SM_2026_MidFootbridge_DPWH_16m (HERO MID LANDMARK! Bolted Node Gussets, 60% 2.45m Panels, Central Divider, Yero Vault!)
# ===========================================================================
def build_mid_footbridge_dpwh():
    name = "SM_2026_MidFootbridge_DPWH_16m"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB, SIGN])
    # Origin Z=0.0 = Mid Arcade street floor!
    # Span X = -8.00..+8.00 (16.0m), Clear walkway Y = -1.65..+1.65 (3.30m), Outer truss Y = ±1.85m!
    # Deck top = +3.80m, Girder soffit = +3.45m (>= 3.40m TPS floor!)
    z_sof = 3.45
    z_deck = 3.80
    z_top_chord = 6.10  # 2.30m deep Warren steel truss above deck!

    # 1. Four bolted steel WF portal legs (X = ±7.25m, Y = ±1.85m) on 1.10m yellow/black DPWH crash plinths!
    for lx in (-7.25, 7.25):
        for ly in (-1.85, 1.85):
            b.add_chamfered_column(lx, ly, 0.38, 0.38, 0.08, 0.0, 1.10, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
            # Bolted steel column baseplate
            b.add_box(lx - 0.28, lx + 0.28, ly - 0.28, ly + 0.28, 1.08, 1.18, T2026, "truss_steel", grime=0.0, ao_bias=0.88)
            # Galvanized WF H-column shaft (1.16..6.15m!)
            b.add_box(lx - 0.16, lx + 0.16, ly - 0.16, ly + 0.16, 1.16, z_top_chord + 0.06, T2026, "truss_steel", grime=0.0, ao_bias=0.90)
        # Transverse portal cross-girder underneath deck soffit (Z=3.45..3.76m)
        b.add_box(lx - 0.18, lx + 0.18, -2.02, 2.02, z_sof, z_deck - 0.02, T2026, "truss_steel", grime=0.0, ao_bias=0.84)

    # 2. Ribbed concrete-filled composite bridge deck slab (X=-8.0..+8.0, Y=-1.80..+1.80, Z=3.45..3.80m!)
    b.add_box(-8.00, 8.00, -1.80, 1.80, z_sof, z_deck, CONC_SUB, "formwork_concrete", grime=0.0, tint=0.25, ao_bias=0.90, subdiv_m=2.0)

    # 3. Twin 16.0m Warren Steel Trusses (Y = ±1.85m) WITH MODELED TRAPEZOIDAL BOLTED NODE GUSSET PLATES!
    n_bays = 8  # 2.0m bays from X=-8.0 to +8.0
    xs_nodes = [-8.0 + 2.0 * i for i in range(n_bays + 1)]
    for sgn in (-1.0, 1.0):
        ty = sgn * 1.85
        # Continuous bottom chord I-beam & top chord I-beam
        b.add_box(-8.04, 8.04, ty - 0.12, ty + 0.12, z_sof, z_deck + 0.02, T2026, "truss_steel", grime=0.0, ao_bias=0.88)
        b.add_box(-8.04, 8.04, ty - 0.12, ty + 0.12, z_top_chord - 0.18, z_top_chord + 0.04, T2026, "truss_steel", grime=0.0, ao_bias=0.90)

        for i in range(n_bays):
            x0, x1 = xs_nodes[i], xs_nodes[i + 1]
            # Vertical steel web post at every node (bevel=False keeps 16m bridge crisply under 3200 tris!)
            b.add_box(x0 - 0.08, x0 + 0.08, ty - 0.09, ty + 0.09, z_deck - 0.02, z_top_chord - 0.14,
                      T2026, "truss_steel", grime=0.0, ao_bias=0.88, bevel=False)
            # Alternating Warren diagonal steel brace
            if i % 2 == 0:
                b.add_cylinder((x0, ty, z_deck), (x1, ty, z_top_chord - 0.10), 0.065, 0.065, segs=6,
                               mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
            else:
                b.add_cylinder((x0, ty, z_top_chord - 0.10), (x1, ty, z_deck), 0.065, 0.065, segs=6,
                               mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
            # MANDATORY @ph-macro-arch MODELED TRAPEZOIDAL BOLTED NODE GUSSET PLATES at top & bottom joints!
            gx = x0
            gus_bot = [(gx - 0.28, z_deck - 0.04), (gx + 0.28, z_deck - 0.04),
                       (gx + 0.16, z_deck + 0.34), (gx - 0.16, z_deck + 0.34)]
            gus_top = [(gx - 0.16, z_top_chord - 0.48), (gx + 0.16, z_top_chord - 0.48),
                       (gx + 0.28, z_top_chord - 0.10), (gx - 0.28, z_top_chord - 0.10)]
            b.add_prism_xz(gus_bot, ty - 0.14, ty + 0.14, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)
            b.add_prism_xz(gus_top, ty - 0.14, ty + 0.14, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)

        # End post at X=+8.0
        b.add_box(7.92, 8.08, ty - 0.09, ty + 0.09, z_deck - 0.02, z_top_chord - 0.14, T2026, "truss_steel", grime=0.0, ao_bias=0.88, bevel=False)

        # TPS LOCK #3: Outer 40% ends (X=-8.0..-4.60 & +4.60..+8.0) -> 0.85m solid steel kick-plate + open rail to 1.05m!
        for ex0, ex1 in ((-8.00, -4.60), (4.60, 8.00)):
            b.add_box(ex0, ex1, ty - 0.042, ty + 0.042, z_deck - 0.01, z_deck + 0.85, T2026, "lrt_fascia", grime=0.0, ao_bias=0.90)
            b.add_cylinder((ex0, ty, z_deck + 1.04), (ex1, ty, z_deck + 1.04), 0.024, 0.024, segs=6,
                           mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)

        # TPS LOCK #4: 60% OPAQUE 2.45m MID-BRIDGE ANTI-SNIPE SIDE PANELS (proud ty±0.058 -> zero coplanar overlap!)
        b.add_box(-4.65, 4.65, ty - 0.058, ty + 0.058, z_deck - 0.025, z_deck + 2.45,
                  T2026, "lrt_fascia", grime=0.0, ao_bias=0.92, subdiv_m=3.1)

    # TPS LOCK #4: CENTRAL 2.45m ANTI-PEEK SIGNAGE DIVIDER AT BRIDGE MIDPOINT (X=-0.20..+0.20, Y=-1.68..+0.42 -> leaves right bypass lane!)
    # Wait: leave generous symmetric passage around central divider (centered Y=-0.75..+0.75 = 1.50m wide -> 0.90m lanes on both sides, OR wider offset screen!)
    # Better: Center pillar & signboard divider X=-0.22..+0.22, Y=-0.65..+0.65 (1.30m wide, leaves 1.00m wide clear lanes on BOTH sides!)
    b.add_box(-0.20, 0.20, -0.68, 0.68, z_deck - 0.02, z_deck + 2.45, T2026, "truss_steel", grime=0.0, ao_bias=0.90)
    # Iconic Manila 'BAWAL TUMAWID' DPWH signage mounted on BOTH faces of the central divider!
    b.add_box(-0.24, -0.19, -0.62, 0.62, z_deck + 0.95, z_deck + 2.25, SIGN, "BAWAL_TUMAWID", grime=0.0, ao_bias=0.96)
    b.add_box(0.19, 0.24, -0.62, 0.62, z_deck + 0.95, z_deck + 2.25, SIGN, "BAWAL_TUMAWID", grime=0.0, ao_bias=0.96)

    # 4. Curved Steel Arch Roof Ribs + C-Purlins + 3-Sheet Weathered Rusted Yero Barrel Vault w/ 0.25m Open Eave Vent Gap!
    # Eaves start at Z = z_top_chord + 0.25m = 6.35m (authentic 0.25m hot-air vent gap above 6.10m truss top chord!)
    z_eave = z_top_chord + 0.25
    for rx in (-8.0, -4.0, 0.0, 4.0, 8.0):
        # Short vertical riser stubs connecting top chord (6.10) across the 0.25m hot-air gap up to roof arch ribs (6.35)!
        for sgn in (-1.0, 1.0):
            b.add_cylinder((rx, sgn * 1.85, z_top_chord), (rx, sgn * 1.85, z_eave + 0.04), 0.042, 0.042, segs=6,
                           mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
        # 4-segment curved arch roof rib across Y = -2.10..+2.10
        for j in range(4):
            u0 = -1.0 + 2.0 * (j / 4.0)
            u1 = -1.0 + 2.0 * ((j + 1) / 4.0)
            y0, y1 = u0 * 2.10, u1 * 2.10
            z0 = z_eave + 0.68 * (1.0 - u0 * u0)
            z1 = z_eave + 0.68 * (1.0 - u1 * u1)
            b.add_cylinder((rx, y0, z0), (rx, y1, z1), 0.046, 0.046, segs=6,
                           mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)

    # 3-sheet weathered rusted yero barrel-vault sheets + longitudinal C-purlins!
    yero_seq = (YERO_RUST, YERO_STREAK, YERO_CLEAN, YERO_RUST)
    for j in range(4):
        u0 = -1.0 + 2.0 * (j / 4.0)
        u1 = -1.0 + 2.0 * ((j + 1) / 4.0)
        y0, y1 = u0 * 2.15, u1 * 2.15
        z0 = z_eave + 0.68 * (1.0 - u0 * u0) + 0.04
        z1 = z_eave + 0.68 * (1.0 - u1 * u1) + 0.04
        z_lap = 0.016 if (j % 2 == 1) else 0.0
        x_end = 8.10 if (j % 2 == 0) else 8.085
        b.add_prism_yz([(y0 - 0.03, z0 + z_lap), (y1 + 0.03, z1 + z_lap),
                        (y1 + 0.03, z1 + z_lap + 0.075), (y0 - 0.03, z0 + z_lap + 0.075)],
                       -x_end, x_end, T2026, "yero_3sheet", u_range=yero_seq[j], grime=0.0, ao_bias=0.92, bevel=False)
        b.add_box(-7.98, 7.98, y0 - 0.04, y0 + 0.04, z0 - 0.10, z0 + 0.02, T2026, "truss_steel", grime=0.0, ao_bias=0.84, bevel=False)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.010, overhang_z=3.45, grime_max_z=0.70, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -8.00, 8.00, -1.85, 1.85, z_sof, z_deck),
        add_ucx_box(name, 2, -4.65, 4.65, -1.92, -1.78, z_deck, z_deck + 2.45),
        add_ucx_box(name, 3, -4.65, 4.65, 1.78, 1.92, z_deck, z_deck + 2.45),
        add_ucx_box(name, 4, -8.00, -4.65, -1.92, -1.78, z_deck, z_deck + 0.85),
        add_ucx_box(name, 5, 4.65, 8.00, -1.92, -1.78, z_deck, z_deck + 0.85),
        add_ucx_box(name, 6, -8.00, -4.65, 1.78, 1.92, z_deck, z_deck + 0.85),
        add_ucx_box(name, 7, 4.65, 8.00, 1.78, 1.92, z_deck, z_deck + 0.85),
        add_ucx_box(name, 8, -0.22, 0.22, -0.68, 0.68, z_deck, z_deck + 2.45),
        add_ucx_box(name, 9, -7.65, -6.85, -2.25, -1.45, 0.0, z_deck),
        add_ucx_box(name, 10, 6.85, 7.65, -2.25, -1.45, 0.0, z_deck),
        add_ucx_box(name, 11, -7.65, -6.85, 1.45, 2.25, 0.0, z_deck),
        add_ucx_box(name, 12, 6.85, 7.65, 1.45, 2.25, 0.0, z_deck),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=3500, min_z_check=7.00)


# ===========================================================================
# 9. SM_2026_QuiapoUnderpass_PortalHood (5.2m W, +1.80m [3.60m Clear] Soffit, 0.80m QUIAPO UNDERPASS Fascia!)
# ===========================================================================
def build_quiapo_portal_hood():
    name = "SM_2026_QuiapoUnderpass_PortalHood"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB, SIGN])
    # Origin Z=0.0 = Street/Plaza surface!
    # Portal soffit at Z=+1.80m (= 3.60m clear headroom over -1.80m underpass floor!),
    # 0.80m charcoal QUIAPO UNDERPASS fascia (+1.80..+2.60m) + 12cm cantilevered concrete drip slab (+2.60..+2.72m)!
    # Twin 0.45m thick chamfered RC side portal walls (X = ±2.15..±2.60, Y = -1.70..+1.70, Z = 0.0..2.62m)
    for sgn in (-1.0, 1.0):
        xl = 2.15 if sgn > 0 else -2.60
        xh = 2.60 if sgn > 0 else -2.15
        b.add_box(xl, xh, -1.70, 1.70, 0.0, 2.62, CONC_SUB, "formwork_concrete", peel=0.25, grime=1.0, tint=0.30, ao_bias=0.92, subdiv_m=1.15)
        # Interior subway-tile wainscoting lining the portal entry throat (0.0..1.75m!)
        txl = 2.11 if sgn > 0 else -2.17
        txh = 2.17 if sgn > 0 else -2.11
        b.add_box(txl, txh, -1.66, 1.66, 0.0, 1.76, CONC_SUB, "subway_tile", grime=0.8, ao_bias=0.86)
        # Yellow/black chamfered DPWH safety corner bumper strip at front edges (-Y)
        b.add_box(xl - 0.02, xh + 0.02, -1.74, -1.42, 0.0, 1.15, T2026, "curb_yb", grime=1.0, ao_bias=0.94)

    # Monolithic overhead portal hood beam (Z = +1.80..+2.60m -> EXACT 3.60m clear above -1.80m floor!)
    b.add_box(-2.62, 2.62, -1.74, 1.74, 1.80, 2.60, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, subdiv_m=1.3)
    # 12cm projecting roof drip slab cap (Z = +2.60..+2.72m) w/ raised parapet curb
    b.add_box(-2.78, 2.78, -1.90, 1.86, 2.58, 2.72, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)
    # Crisp 0.80m charcoal 'QUIAPO UNDERPASS' signage fascia proud on the front (-Y) entrance beam!
    b.add_box(-2.22, 2.22, -1.80, -1.72, 1.84, 2.56, SIGN, "QUIAPO_UNDERPASS", grime=0.0, ao_bias=0.96)
    # Recessed underside twin fluorescent light housing trough along soffit (+1.74..1.82m)
    b.add_box(-1.60, 1.60, -0.35, 0.35, 1.74, 1.82, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.86)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.016, overhang_z=1.80, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -2.62, -2.14, -1.74, 1.74, 0.0, 2.72),
        add_ucx_box(name, 2, 2.14, 2.62, -1.74, 1.74, 0.0, 2.72),
        add_ucx_box(name, 3, -2.76, 2.76, -1.90, 1.86, 1.80, 2.72),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=1800, min_z_check=2.68)


# ===========================================================================
# 10. SM_2026_QuiapoUnderpass_Stairwell (3.40m Clear, 2.16m Rise, Center Ø50mm Double Rail + 0.30m Trench Grate!)
# ===========================================================================
def build_quiapo_stairwell():
    name = "SM_2026_QuiapoUnderpass_Stairwell"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    # Origin Z=0.0 = Underpass floor (-1.80m world!), bottom trench landing Y=-0.75..0.0, stairs Y=0.0..4.20 rising +2.16m!
    clear_w = 3.40
    hw = clear_w * 0.5  # 1.70m
    run_y = 4.20
    rise_z = 2.16
    n_steps = 12
    dy = run_y / n_steps
    dz = rise_z / n_steps

    # Bottom landing concrete slab (Y=-0.80..0.05) + MANDATORY 0.30m WALL-TO-WALL GALVANIZED FLOOR TRENCH DRAIN GRATE!
    b.add_box(-hw - 0.38, hw + 0.38, -0.82, 0.06, -0.18, 0.0, CONC_SUB, "formwork_concrete", grime=1.0, tint=0.75, ao_bias=0.88)
    # Recessed trench grate housing (Y=-0.42..-0.12 -> exact 0.30m wide!) + anti-shimmer Ø28mm steel grate bars!
    b.add_box(-hw, hw, -0.44, -0.10, -0.02, 0.015, T2026, "truss_steel", grime=1.0, ao_bias=0.76)
    for k in range(19):
        gx = -hw + 0.09 + k * ((clear_w - 0.18) / 18.0)
        b.add_box(gx - 0.015, gx + 0.015, -0.42, -0.12, -0.005, 0.020, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=1.0, ao_bias=0.82)

    # Sloped stair body + 12 concrete treads w/ yellow abrasive nosing strips!
    b.add_prism_yz([(0.0, 0.0), (run_y, 0.0), (run_y, rise_z - dz), (0.0, 0.02)],
                   -hw - 0.04, hw + 0.04, CONC_SUB, "formwork_concrete", grime=0.9, ao_bias=0.88)
    for i in range(n_steps):
        y0 = i * dy
        y1 = (i + 1) * dy + 0.02
        z1 = (i + 1) * dz
        z0 = max(0.0, i * dz - 0.04)
        b.add_box(-hw - 0.01, hw + 0.01, y0, y1, z0, z1, CONC_SUB, "formwork_concrete",
                  grime=1.0 if z1 < 0.72 else 0.0, ao_bias=0.92)
        b.add_box(-hw + 0.02, hw - 0.02, y0 - 0.01, y0 + 0.06, z1 - 0.035, z1 + 0.008,
                  T2026, "curb_yb", grime=0.0, ao_bias=0.96)

    # Twin glazed 200x200mm ceramic subway-tile side retaining walls (0.0..rise_z + 0.85m capped cleanly at street parapet!)
    for sgn in (-1.0, 1.0):
        xl = hw if sgn > 0 else -(hw + 0.38)
        xh = (hw + 0.38) if sgn > 0 else -hw
        # Concrete retaining wall outer backing
        b.add_prism_yz([(-0.82, 0.0), (run_y, 0.0), (run_y, rise_z + 0.85), (-0.82, rise_z + 0.85)],
                       xl, xh, CONC_SUB, "formwork_concrete", grime=1.0, ao_bias=0.90)
        # Inner glazed ceramic 200x200mm subway tile dado lining facing commuters!
        txl = hw - 0.04 if sgn > 0 else -hw
        txh = hw if sgn > 0 else -(hw - 0.04)
        b.add_prism_yz([(-0.80, 0.0), (run_y, 0.0), (run_y, rise_z + 0.65), (-0.80, 2.00)],
                       txl, txh, CONC_SUB, "subway_tile", grime=1.0, ao_bias=0.88)

    # MANDATORY CENTER Ø50mm (r=0.025m!) STAINLESS STEEL DOUBLE HANDRAIL DIVIDING UP/DOWN COMMUTER FLOW!
    b.add_cylinder((0.0, 0.08, 0.96), (0.0, run_y - 0.08, rise_z + 0.96), 0.025, 0.025, segs=8,
                   mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96)
    b.add_cylinder((0.0, 0.08, 0.66), (0.0, run_y - 0.08, rise_z + 0.66), 0.020, 0.020, segs=6,
                   mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)
    for p in range(5):
        t = p / 4.0
        py = 0.16 + (run_y - 0.32) * t
        pz = rise_z * t
        b.add_cylinder((0.0, py, pz + 0.02), (0.0, py, pz + 0.96), 0.025, 0.025, segs=8,
                       mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.6 if pz < 0.5 else 0.0, ao_bias=0.92)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.70, is_floor=True)
    cols = [
        add_col_prism_yz(name, [(-0.82, 0.0), (run_y, 0.0), (run_y, rise_z), (0.0, 0.03), (-0.82, 0.0)], -hw, hw),
        add_ucx_box(name, 1, -hw - 0.40, -hw, -0.82, run_y, 0.0, rise_z + 0.85),
        add_ucx_box(name, 2, hw, hw + 0.40, -0.82, run_y, 0.0, rise_z + 0.85),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2800, min_z_check=2.95)


# ===========================================================================
# 11. SM_2026_QuiapoUnderpass_TunnelBay (4.0m L x 4.4m W x 3.60m Clear, Subway Tile Dado, RC Drop-Beams & EMT Conduits!)
# ===========================================================================
def build_quiapo_tunnel_bay():
    name = "SM_2026_QuiapoUnderpass_TunnelBay"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    # Origin Z=0.0 = Underpass floor (-1.80m world!), clear width X = -2.20..+2.20 (4.40m), clear height = 3.60m!
    # Concrete floor deck (Z=-0.18..0.0) w/ recessed side gutter drainage channels!
    b.add_box(-2.60, 2.60, -2.00, 2.00, -0.18, 0.0, CONC_SUB, "formwork_concrete", grime=0.9, tint=0.65, ao_bias=0.88, subdiv_m=1.25)

    # Twin side walls: 0..2.00m glazed 200x200mm ceramic subway tile dado -> brushed stainless trim strip -> 2.00..3.95m concrete!
    for sgn in (-1.0, 1.0):
        xl = 2.20 if sgn > 0 else -2.60
        xh = 2.60 if sgn > 0 else -2.20
        b.add_box(xl, xh, -2.00, 2.00, -0.02, 2.00, CONC_SUB, "subway_tile", grime=1.0, ao_bias=0.88, subdiv_m=1.2)
        b.add_box(xl, xh, -2.00, 2.00, 2.00, 3.98, CONC_SUB, "formwork_concrete", peel=0.20, grime=0.0, tint=0.35, ao_bias=0.86, subdiv_m=1.2)
        # Stainless dado rail & base cove plinth facing interior
        ixl = 2.16 if sgn > 0 else -2.22
        ixh = 2.22 if sgn > 0 else -2.16
        b.add_box(ixl, ixh, -2.00, 2.00, 1.96, 2.04, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.90)
        b.add_box(ixl, ixh, -2.00, 2.00, -0.02, 0.14, T2026, "concrete_rc", grime=1.0, ao_bias=0.84)

    # Overhead ceiling slab (Z=3.92..4.22m) + 0.40m transverse RC drop-beams (soffit at Z=3.60m EXACTLY!)
    b.add_box(-2.62, 2.62, -2.00, 2.00, 3.92, 4.22, CONC_SUB, "formwork_concrete", grime=0.0, ao_bias=0.78, subdiv_m=1.35)
    for by in (-1.80, 0.0, 1.80):
        b.add_box(-2.24, 2.24, by - 0.18, by + 0.18, 3.60, 3.96, T2026, "concrete_rc", grime=0.0, ao_bias=0.76)

    # Exposed ceiling galvanized EMT electrical conduits (Ø36mm!) + twin-tube recessed fluorescent light fixtures!
    for ex in (-1.55, -1.35, 1.35, 1.55):
        b.add_cylinder((ex, -2.00, 3.86), (ex, 2.00, 3.86), 0.020, 0.020, segs=6,
                       mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.82)
    for fy in (-0.90, 0.90):
        b.add_box(-0.75, 0.75, fy - 0.16, fy + 0.16, 3.80, 3.94, T2026, "truss_steel", grime=0.0, ao_bias=0.86)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.014, overhang_z=3.60, grime_max_z=0.70, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -2.60, 2.60, -2.00, 2.00, -0.18, 0.0),
        add_ucx_box(name, 2, -2.60, -2.20, -2.00, 2.00, 0.0, 4.22),
        add_ucx_box(name, 3, 2.20, 2.60, -2.00, 2.00, 0.0, 4.22),
        add_ucx_box(name, 4, -2.60, 2.60, -2.00, 2.00, 3.60, 4.22),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2000, min_z_check=4.15)


# ===========================================================================
# 12. SM_2026_QuiapoUnderpass_OpenParapet (Open Middle-Third West Parapet: 0.85m Solid + Open Stainless Rail 0.85-1.05m!)
# ===========================================================================
def build_quiapo_open_parapet():
    name = "SM_2026_QuiapoUnderpass_OpenParapet"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    # Origin Z=0.0 = Plaza/B-Site edge! Allows Attacker flashes & mollies into B Underpass without Red-X muzzle block!
    # Concrete slab edge skirt descending cleanly below grade (-0.36..0.0)
    b.add_box(-2.00, 2.00, -0.22, 0.22, -0.36, 0.02, CONC_SUB, "formwork_concrete", grime=1.0, ao_bias=0.90)
    # TPS LOCK #3: STRICT <=0.85m solid chamfered concrete parapet wall (Z=0.0..0.85m)
    b.add_box(-2.00, 2.00, -0.18, 0.18, 0.0, 0.81, T2026, "concrete_rc", grime=1.0, ao_bias=0.94, subdiv_m=1.25)
    b.add_box(-2.02, 2.02, -0.21, 0.21, 0.78, 0.85, T2026, "curb_yb", grime=0.0, ao_bias=0.96)
    # Bullet-permeable open stainless steel pipe guardrail (0.85..1.05m, Ø42mm anti-shimmer!)
    b.add_cylinder((-1.96, 0.0, 1.03), (1.96, 0.0, 1.03), 0.024, 0.024, segs=6,
                   mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96)
    for px in (-1.80, -0.90, 0.0, 0.90, 1.80):
        b.add_cylinder((px, 0.0, 0.83), (px, 0.0, 1.03), 0.022, 0.022, segs=6,
                       mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -2.00, 2.00, -0.20, 0.20, -0.36, 0.85)]
    return export_and_audit_v2(name, ob, cols, tri_limit=900, min_z_check=1.02)


# ===========================================================================
# 13. SM_2026_RCShopfront_KarinderyaCorner (45-deg Ochava RC+CHB Corner Eatery, Tucked Rolap Box, Media Agua & Water Tank!)
# ===========================================================================
def build_rc_karinderya_corner():
    name = "SM_2026_RCShopfront_KarinderyaCorner"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB, SIGN])
    # 5.2x5.2m 45-deg ochava 2-story Manila RC+CHB shophouse (7.90m parapet + 9.60m rooftop water tank!)
    # 3.50m clear PD 1096 sidewalk portico with 0.40x0.40m chamfered RC structural columns!
    for cx, cy in ((-2.20, -2.20), (0.30, -2.20), (2.20, -0.30), (2.20, 2.20)):
        b.add_chamfered_column(cx, cy, 0.22, 0.22, 0.04, 0.0, 3.55, T2026, "concrete_rc", grime=1.0, ao_bias=0.92)
        # Yellow/black painted base bumper band on corner columns (0.0..0.95m)
        b.add_chamfered_column(cx, cy, 0.24, 0.24, 0.04, 0.0, 0.82, T2026, "curb_yb", grime=1.0, ao_bias=0.94)

    # Recessed 1F eatery core wall behind 1.4m deep portico (leaves generous open sidewalk arcade!)
    core_1f = [(-2.35, 2.35), (2.35, 2.35), (2.35, 0.65), (0.65, -0.95), (-0.95, -0.95), (-2.35, 0.45)]
    b.add_prism_xy(core_1f, 0.0, 3.55, CONC_SUB, "formwork_concrete", peel=0.65, grime=1.0, tint=0.45, ao_bias=0.88)
    # Recessed subway-tile karinderya counter backsplash sitting strictly flush on the -Y core wall!
    b.add_box(-0.90, 0.56, -1.00, -0.88, 0.0, 2.10, CONC_SUB, "subway_tile", grime=0.8, ao_bias=0.84)

    # MANDATORY @ph-macro-arch TUCKED 0.35m ROLAP SHUTTER HOUSING BEHIND 0.45m RC LINTEL BEAM (Z=3.08..3.54m)!
    # Outer RC portico fascia lintel wrapping South, 45-deg Ochava & East faces (Z=3.10..3.62m)
    lintel_xy = [(-2.44, 2.40), (2.40, 2.40), (2.40, -0.22), (0.22, -2.44), (-2.44, -2.44)]
    b.add_prism_xy(lintel_xy, 3.10, 3.62, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    # Tucked galvanized rolap shutter roll-box recessed cleanly BEHIND the RC lintel soffit (Z=3.02..3.38m!)
    b.add_box(-1.98, 0.08, -2.14, -1.80, 3.00, 3.36, T2026, "rolap_steel", grime=0.0, ao_bias=0.78)
    # Recessed U-channel jamb tracks flanking the corner portico openings!
    for jx in (-1.98, 0.06):
        b.add_box(jx - 0.04, jx + 0.04, -2.22, -2.08, 0.0, 3.12, T2026, "truss_steel", grime=1.0, ao_bias=0.84)

    # Cantilevered 0.85m tapered concrete 'Media Agua' rain eyebrow (Z=3.56..3.82m) wrapping all 3 outer faces!
    ma_xy = [(-2.65, 2.42), (3.15, 2.42), (3.15, -0.52), (0.52, -3.15), (-2.65, -3.15)]
    b.add_prism_xy(ma_xy, 3.58, 3.78, T2026, "concrete_rc", grime=0.0, ao_bias=0.90)

    # Crisp 'KARINDERYA' Manila signage board mounted solidly into the 2F 45-deg ochava wall (zero float!)
    piv45 = (1.28, -1.28, 0.0)
    r45 = (0.0, 0.0, math.radians(45.0))
    b.add_box(0.02, 2.54, -1.42, -1.20, 3.78, 4.58, SIGN, "KARINDERYA", grime=0.0, ao_bias=0.96, rot_euler=r45, pivot=piv45)

    # 2F RC+CHB shophouse body (3.60..7.56m): exposed CHB masonry dado + painted formwork concrete upper walls (zero UV stretch!)
    body_2f = [(-2.38, 2.38), (2.38, 2.38), (2.38, -0.18), (0.18, -2.38), (-2.38, -2.38)]
    b.add_prism_xy(body_2f, 3.60, 4.78, T2026, "chb_raw", peel=0.55, grime=0.0, tint=0.50, ao_bias=0.92)
    b.add_prism_xy(body_2f, 4.76, 7.56, CONC_SUB, "formwork_concrete", peel=0.40, grime=0.0, tint=0.55, ao_bias=0.94)
    # 2F recessed 0.16m jalousie window reveals & concrete sills on South & 45-deg Ochava faces!
    b.add_box(-1.82, -0.30, -2.44, -2.34, 4.90, 5.04, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_box(-1.74, -0.38, -2.42, -2.30, 5.02, 6.46, T2026, "rolap_steel", grime=0.0, ao_bias=0.78)
    b.add_box(-1.82, -0.30, -2.46, -2.34, 6.44, 6.62, T2026, "concrete_rc", grime=0.0, ao_bias=0.90)
    # 45-deg Ochava 2F window reveal
    b.add_box(0.45, 2.25, -1.44, -1.34, 4.90, 5.04, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, rot_euler=r45, pivot=piv45)
    b.add_box(0.55, 2.15, -1.42, -1.30, 5.02, 6.46, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, rot_euler=r45, pivot=piv45)
    b.add_box(0.45, 2.25, -1.46, -1.34, 6.44, 6.62, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, rot_euler=r45, pivot=piv45)

    # Stepped concrete parapet coping crowning 2F (Z=7.52..7.94m)
    par_xy = [(-2.46, 2.44), (2.44, 2.44), (2.44, -0.22), (0.22, -2.46), (-2.46, -2.46)]
    b.add_prism_xy(par_xy, 7.52, 7.94, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)

    # ICONIC MANILA ROOFTOP CYLINDRICAL STAINLESS WATER TANK ON WELDED ANGLE-IRON TRIPOD STAND (Z=7.55..9.55m)!
    tx, ty = -0.75, 0.75
    for a_deg in (0.0, 120.0, 240.0):
        ar = math.radians(a_deg)
        lx, ly = tx + 0.56 * math.cos(ar), ty + 0.56 * math.sin(ar)
        b.add_cylinder((lx, ly, 7.54), (tx + 0.42 * math.cos(ar), ty + 0.42 * math.sin(ar), 8.28),
                       0.042, 0.042, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
    # Tank cradle ring + stainless drum + conical top cap!
    b.add_cylinder((tx, ty, 8.22), (tx, ty, 8.32), 0.54, 0.54, segs=10, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)
    b.add_cylinder((tx, ty, 8.30), (tx, ty, 9.38), 0.50, 0.50, segs=10, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96)
    b.add_cylinder((tx, ty, 9.36), (tx, ty, 9.56), 0.50, 0.14, segs=10, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.98)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.015, overhang_z=3.55, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -2.42, 2.42, -2.42, 2.42, 3.10, 7.94),
        add_ucx_box(name, 2, -2.42, -1.96, -2.42, -1.96, 0.0, 3.55),
        add_ucx_box(name, 3, 0.08, 0.54, -2.42, -1.96, 0.0, 3.55),
        add_ucx_box(name, 4, 1.96, 2.42, -0.54, -0.08, 0.0, 3.55),
        add_ucx_box(name, 5, -2.35, 2.35, -0.95, 2.35, 0.0, 3.55),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=3400, min_z_check=9.30)


# ===========================================================================
# 14. SM_2026_RCShopfront_ArcadeBay (4.0m x 8.50m Avenida Bay: 3.50m Portico, Tucked Rolap, Media Agua, 3-Sheet Yero Roof!)
# ===========================================================================
def build_rc_arcade_bay():
    name = "SM_2026_RCShopfront_ArcadeBay"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    # 4.0m W (-2.0..+2.0), sidewalk portico Y = -1.35..0.0 (3.50m clear ceiling!), back shop wall Y = 0.0..0.55!
    # Twin 0.40x0.40m chamfered RC portico columns at X = ±1.80, Y = -1.15
    for cx in (-1.80, 1.80):
        b.add_chamfered_column(cx, -1.15, 0.20, 0.20, 0.04, 0.0, 3.55, T2026, "concrete_rc", grime=1.0, ao_bias=0.92)
        b.add_chamfered_column(cx, -1.15, 0.22, 0.22, 0.04, 0.0, 0.80, T2026, "curb_yb", grime=1.0, ao_bias=0.94)
    # Rear recessed 1F shopfront CHB masonry & half-raised rolap shutter bay (Y=0.0..0.55)
    b.add_box(-2.00, 2.00, 0.05, 0.55, 0.0, 3.55, CONC_SUB, "formwork_concrete", peel=0.60, grime=1.0, tint=0.45, ao_bias=0.86, subdiv_m=1.25)
    # Recessed U-channel jamb tracks + half-raised corrugated steel rolap curtain (Z=2.05..3.15m!)
    for jx in (-1.56, 1.56):
        b.add_box(jx - 0.04, jx + 0.04, -0.02, 0.12, 0.0, 3.25, T2026, "truss_steel", grime=1.0, ao_bias=0.82)
    b.add_box(-1.54, 1.54, -0.02, 0.08, 2.08, 3.16, T2026, "rolap_steel", grime=0.0, ao_bias=0.82)
    # TUCKED 0.35m ROLAP SHUTTER ROLL BOX neatly tucked behind 0.45m front RC lintel beam!
    b.add_box(-1.60, 1.60, -0.10, 0.24, 3.12, 3.48, T2026, "rolap_steel", grime=0.0, ao_bias=0.76)

    # Portico RC overhead slab (Y=-1.38..+0.55, Z=3.50..3.88m -> EXACT 3.50m clear PD 1096 portico!)
    b.add_box(-2.00, 2.00, -1.38, 0.55, 3.50, 3.88, CONC_SUB, "formwork_concrete", grime=0.0, ao_bias=0.88, subdiv_m=1.3)
    # Front 0.45m deep RC drop fascia lintel (Z=3.12..3.60m) hiding the tucked shutter pocket
    b.add_box(-2.00, 2.00, -1.42, -1.04, 3.12, 3.60, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    # Cantilevered 0.85m tapered concrete 'Media Agua' rain eyebrow projecting to Y=-2.22!
    ma_yz = [(-1.38, 3.58), (-2.24, 3.50), (-2.24, 3.62), (-1.38, 3.82)]
    b.add_prism_yz(ma_yz, -2.02, 2.02, T2026, "concrete_rc", grime=0.0, ao_bias=0.90)

    # 2F RC+CHB upper facade rising above portico (exposed CHB dado + painted concrete upper -> zero UV stretch!)
    b.add_box(-2.00, 2.00, -1.36, 0.55, 3.86, 4.92, T2026, "chb_raw", peel=0.55, grime=0.0, tint=0.50, ao_bias=0.92, subdiv_m=1.25)
    b.add_box(-2.00, 2.00, -1.36, 0.55, 4.90, 7.68, CONC_SUB, "formwork_concrete", peel=0.45, grime=0.0, tint=0.50, ao_bias=0.94, subdiv_m=1.25)
    for px0, px1 in ((-2.02, -1.66), (1.66, 2.02)):
        b.add_box(px0, px1, -1.42, -1.28, 3.86, 7.72, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)
    # Twin deeply recessed 0.16m 2F aluminum jalousie windows + concrete sun-hoods + window-type AC sleeve cutout!
    for wx in (-0.82, 0.82):
        b.add_box(wx - 0.62, wx + 0.62, -1.44, -1.28, 4.92, 5.06, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
        b.add_box(wx - 0.56, wx + 0.56, -1.40, -1.24, 5.04, 6.42, T2026, "rolap_steel", grime=0.0, ao_bias=0.78)
        b.add_box(wx - 0.66, wx + 0.66, -1.60, -1.28, 6.40, 6.58, T2026, "concrete_rc", grime=0.0, ao_bias=0.90)
    # Recessed box window-AC steel cage sleeve on lower left 2F window
    b.add_box(-1.38, -0.78, -1.56, -1.32, 4.38, 4.86, T2026, "truss_steel", grime=0.0, ao_bias=0.84)

    # Sloped rusted 3-sheet corrugated YERO roof on exposed steel C-purlins (shingle-lapped -> zero coplanar face!)
    for i, ux in enumerate(((-2.04, -0.64, YERO_CLEAN, 0.0), (-0.70, 0.70, YERO_STREAK, 0.018), (0.64, 2.04, YERO_RUST, 0.0))):
        dz = ux[3]
        yero_yz = [(-2.05, 7.64 + dz), (0.60, 8.50 + dz), (0.60, 8.58 + dz), (-2.05, 7.72 + dz)]
        b.add_prism_yz(yero_yz, ux[0], ux[1], T2026, "yero_3sheet", u_range=ux[2], grime=0.0, ao_bias=0.92)
    # Steel C-purlins firmly connected up into yero sheets & rafters into 2F parapet (zero floating parts!)
    for py, pz in ((-1.85, 7.68), (-0.65, 8.08), (0.45, 8.44)):
        b.add_box(-2.00, 2.00, py - 0.05, py + 0.05, pz - 0.14, pz + 0.06, T2026, "truss_steel", grime=0.0, ao_bias=0.82)
    for rx in (-1.85, 0.0, 1.85):
        b.add_cylinder((rx, -2.02, 7.66), (rx, 0.52, 8.46), 0.055, 0.055, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.82)
        b.add_box(rx - 0.04, rx + 0.04, -2.18, -1.96, 7.50, 7.68, T2026, "truss_steel", grime=0.0, ao_bias=0.84)
    b.add_cylinder((-2.02, -2.14, 7.58), (2.02, -2.14, 7.58), 0.075, 0.075, segs=6,
                   mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.015, overhang_z=3.50, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, 0.0, 0.55, 0.0, 3.55),
        add_ucx_box(name, 2, -2.02, -1.58, -1.38, -0.92, 0.0, 3.55),
        add_ucx_box(name, 3, 1.58, 2.02, -1.38, -0.92, 0.0, 3.55),
        add_ucx_box(name, 4, -2.02, 2.02, -1.42, 0.55, 3.50, 8.56),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2600, min_z_check=8.40)


# ===========================================================================
# 15. SM_2026_RCShopfront_ClosedRolap (4.20m W x 0.35m D x 3.40m H Destructible Corrugated Steel Rolap Shutter!)
# ===========================================================================
def build_rc_closed_rolap():
    name = "SM_2026_RCShopfront_ClosedRolap"
    reset_scene()
    b = V2ArchBuilder([T2026])
    # 4.20m W (-2.10..+2.10), 0.35m D (-0.175..+0.175), 3.40m H (0.0..3.40m)
    # Tucked top cylindrical steel roll-box housing (Z=3.02..3.40m, full 0.35m depth!)
    b.add_box(-2.10, 2.10, -0.175, 0.175, 3.02, 3.40, T2026, "truss_steel", grime=0.0, ao_bias=0.86)
    # Twin recessed steel U-channel side tracks (0.0..3.04m)
    for jx0, jx1 in ((-2.10, -1.96), (1.96, 2.10)):
        b.add_box(jx0, jx1, -0.14, 0.14, 0.0, 3.04, T2026, "truss_steel", grime=1.0, ao_bias=0.86)

    # Corrugated steel rolap curtain core + 12 physical stepped horizontal louver-slat ribs (zero flat plane!)
    b.add_box(-1.98, 1.98, -0.045, 0.045, 0.08, 3.04, T2026, "rolap_steel", grime=0.9, ao_bias=0.86, subdiv_m=1.1)
    for i in range(12):
        rz = 0.22 + i * 0.235
        b.add_box(-1.96, 1.96, -0.072, 0.072, rz - 0.035, rz + 0.035, T2026, "rolap_steel",
                  grime=1.0 if rz < 0.70 else 0.0, ao_bias=0.90)

    # Heavy galvanized T-bar bottom locking rail (Z=0.0..0.14m) + twin brass padlock hasps & pull-hook rings!
    b.add_box(-2.02, 2.02, -0.11, 0.11, 0.0, 0.14, T2026, "truss_steel", grime=1.0, ao_bias=0.88)
    for hx in (-1.45, 1.45):
        b.add_box(hx - 0.08, hx + 0.08, -0.15, -0.08, 0.02, 0.22, T2026, "curb_yb", grime=0.8, ao_bias=0.92)
    # Central pull handle recess
    b.add_box(-0.18, 0.18, -0.13, -0.06, 0.72, 0.86, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.88)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.008, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -2.10, 2.10, -0.175, 0.175, 0.0, 3.40)]
    return export_and_audit_v2(name, ob, cols, tri_limit=2200, min_z_check=3.35)


BUILDERS_2026 = [
    build_lrt1_hammerhead_pier,
    build_lrt1_circular_site_pier,
    build_lrt1_box_girder,
    build_lrt1_catenary_mast,
    build_carriedo_canopy,
    build_concourse_deck,
    build_concourse_stair,
    build_mid_footbridge_dpwh,
    build_quiapo_portal_hood,
    build_quiapo_stairwell,
    build_quiapo_tunnel_bay,
    build_quiapo_open_parapet,
    build_rc_karinderya_corner,
    build_rc_arcade_bay,
    build_rc_closed_rolap,
]

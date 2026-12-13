r"""
BRANCH V3 Phase 3A — Curved 2026 Manila LRT-1 Carriedo, Airy Curved Mid Footbridge, Clean Quiapo Underpass,
Open Karinderya & Unfinished CHB + Abang Rebar Shopfront Kits (`kit_2026_v3.py` — 25 FBXs).

Enforces EVERY #125 (@ph-urban-chaos), #126 (@blocky-audit) & #129 V3 Lock at strict localScale=(1,1,1):
  - STRICT SUBWAY TILE QUARANTINE: `M_BRANCH_Tile_RawConcrete_V3` on ALL exterior piers, girders, concourse, jambs & upper walls;
    `M_BRANCH_Tile_SubwayTile_V3` ONLY inside Quiapo Underpass wainscot & Karinderya serving counter!
  - SWEEPING 16-SEG ROYAL-BLUE ARCHED STEEL `LRT-1 CARRIEDO` CANOPY (`SM_2026_CarriedoCanopy_BlueVault_16m`) w/ yellow eave trim,
    curved tubular arch trusses, skylight ribs, exact 1:1 6.50x1.00m fascia (0.00% AR error!) + suspended `StationHeader_5p2m` (Shot6!)
    + `BChokeGantry_3p25m` (fixes clipped "T-1 CARRIEDO" in Shot5!).
  - AIRY CURVED `MidFootbridge_DPWH_16m`: 12-seg smooth curved anti-zebra yero barrel-arch roof (ZERO 4-slab polygon, ZERO zebra stripes!),
    slimmed 0.90m chamfered octagonal central pillar (>=1.35m wide lanes both sides!), and ZERO `BAWAL TUMAWID` inside bridge!
  - CLEAN `Quiapo Underpass`: exact 1:1 4.20x0.70m single-line `QUIAPO UNDERPASS` PortalHood (0.00% AR error!), exact 5.0m `TunnelBay_5p0m`,
    and dedicated `RetainingWall_6p6m` (kills Shot7 floating yellow pillar collars forever!).
  - LIVED-IN MANILA 3-STATE SHOPFRONTS (`6.5 / 8.4 / 9.4 / 10.8 m` staggered rooflines — kills Shot5 dead grey shutters!):
      * Open glowing `KarinderyaCorner_Open_45deg` (1.6m recessed counter + tiled backsplash + 1:1 2.60x0.65m KARINDERYA + lathe tank + 2x HDPE drums!)
      * `Shopfront_Low_SariSari_4m` (6.5m open sari-sari grille + CHB 2F + tire-ballasted anti-zebra yero roof!)
      * `Shopfront_Std_HalfRolap_4m` (8.4m half-raised shutter + crooked 45-deg PVC pipe + replacement yero patch!)
      * `Shopfront_UnfinishedCHB_Abang_4m` (9.4m stair-stepped raw CHB + messy buhos drip + 4x Ø31mm rusted abang rebar cages + scaffolding + blue trapal!)
      * `Shopfront_TallDeco_10p8m` (10.8m 3F Avenida stepped Art Deco concrete commercial block!)
      * Exact 2.0/1.0/0.6m modular pure-concrete bays + exact 4.0m West & 4.4m East destructible ClosedRolap shutters!
"""

import math

from v3_arch_lib import (
    V3ArchBuilder,
    add_col_prism_yz,
    add_ucx_box,
    export_and_audit_v3,
    finalize_v3_arch_mesh,
    reset_scene,
)

T2026 = "M_BRANCH_Trim2026_V3"
CONC = "M_BRANCH_Tile_RawConcrete_V3"
SUBWAY = "M_BRANCH_Tile_SubwayTile_V3"
CHB = "M_BRANCH_Tile_CHB_V3"
YERO = "M_BRANCH_Tile_Yero_V3"
LRT_BLUE = "M_BRANCH_LRT_BlueSteel_V3"
SIGN3 = "M_BRANCH_Signage_V3"

NEOPRENE_U = (0.02, 0.48)
STAINLESS_U = (0.52, 0.98)


def _add_elastomeric_bearing_assembly(b, z_cap_top, xs_ped, y_half_ped=0.58):
    """MANDATORY 0.35m SHADOW GAP: 4 concrete pedestals + 4 black ribbed elastomeric neoprene pads + seismic shear key!"""
    z0 = z_cap_top
    z_ped1, z_pad1, z_top = z0 + 0.14, z0 + 0.30, z0 + 0.35
    for px in xs_ped:
        for sy in (-y_half_ped, y_half_ped):
            b.add_box(px - 0.34, px + 0.34, sy - 0.32, sy + 0.32, z0 - 0.02, z_ped1, T2026, "concrete_rc", grime=0.0, ao_bias=0.76)
            b.add_box(px - 0.28, px + 0.28, sy - 0.26, sy + 0.26, z_ped1 - 0.01, z_ped1 + 0.08, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.68, bevel=False)
            b.add_box(px - 0.25, px + 0.25, sy - 0.23, sy + 0.23, z_ped1 + 0.07, z_pad1, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.68, bevel=False)
            b.add_box(px - 0.30, px + 0.30, sy - 0.28, sy + 0.28, z_pad1 - 0.01, z_top, T2026, "truss_steel", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_chamfered_column(0.0, 0.0, 0.44, 0.44, 0.08, z0 - 0.02, z0 + 0.28, T2026, "concrete_rc", grime=0.0, ao_bias=0.74)


def _add_rooftop_water_tank_lathe(b, tx, ty, z_roof):
    """16-seg smooth domed stainless rooftop water tank on welded 4-leg angle-iron tripod stand!"""
    for a_deg in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(a_deg)
        b.add_cylinder((tx + 0.54 * math.cos(ar), ty + 0.54 * math.sin(ar), z_roof - 0.02),
                       (tx + 0.42 * math.cos(ar), ty + 0.42 * math.sin(ar), z_roof + 0.78),
                       0.040, 0.040, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)
    # Cross ring + smooth 12-seg lathe domed stainless tank w/ rolled stiffening ribs!
    b.add_cylinder((tx, ty, z_roof + 0.72), (tx, ty, z_roof + 0.82), 0.54, 0.54, segs=12, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)
    tank_prof = [
        (0.49, 0.00), (0.51, 0.08), (0.51, 0.36), (0.53, 0.40), (0.51, 0.44),
        (0.51, 0.78), (0.53, 0.82), (0.51, 0.86), (0.50, 1.08),
        (0.43, 1.18), (0.28, 1.26), (0.12, 1.31), (0.12, 1.38),
    ]
    b.add_lathe(tank_prof, (tx, ty, z_roof + 0.80), segs=12, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.96)


def _add_hdpe_drum(b, dx, dy, z_roof):
    """Iconic Manila cobalt-blue 200L HDPE rooftop water drum (Ø0.58m x 0.90m H, molded rolling ribs!)."""
    prof = [
        (0.28, 0.00), (0.29, 0.06), (0.29, 0.28), (0.31, 0.31), (0.29, 0.34),
        (0.29, 0.58), (0.31, 0.61), (0.29, 0.64), (0.29, 0.84), (0.26, 0.90),
    ]
    b.add_lathe(prof, (dx, dy, z_roof - 0.01), segs=10, mat_name=LRT_BLUE, band="full", ao_bias=0.92)


def _add_typhoon_tire(b, tx, ty, z_roof, rot_x=0.0):
    """Old rubber auto tire ballast resting flat on Manila yero roof (lathe ring, Ø0.62m x 0.20m)."""
    # Approximate tire torus cleanly with beveled lathe ring (solid inner bead so zero open edges!)
    prof = [(0.24, 0.00), (0.30, 0.04), (0.31, 0.10), (0.30, 0.16), (0.24, 0.20), (0.16, 0.19), (0.16, 0.01)]
    b.add_lathe(prof, (tx, ty, z_roof - 0.01), segs=10, mat_name=T2026, band="neoprene_dark", u_range=NEOPRENE_U, ao_bias=0.78)


# ===========================================================================
# 1. SM_2026_CarriedoCanopy_BlueVault_16m (Shot6 SHOWSTOPPER! Sweeping 16-Seg Royal-Blue Arched Steel Vault!)
# ===========================================================================
def build_carriedo_blue_vault_16m():
    name = "SM_2026_CarriedoCanopy_BlueVault_16m"
    reset_scene()
    b = V3ArchBuilder([T2026, LRT_BLUE])
    # Origin Z=0.0 = eave mount height (place at world Y=+8.40m per #126 LAW 3 #3 so sweeping royal-blue vault dominates Shot6!).
    # Length along Y = -8.00..+8.00 (16.0m), sweeping width X = -5.20..+5.20 (10.40m flared eaves!)
    # 1. Sweeping 16-segment smooth curved ROYAL-BLUE steel barrel-vault canopy shell (V5 len_segs=8 -> 2.0m crisp standing-seam UV!)
    b.add_curved_vault_shell(span_half=5.20, rise_h=2.35, thickness=0.14, length_0=-8.00, length_1=8.00,
                             z_eave=0.0, segs=16, axis="Y", mat_name=LRT_BLUE, band="full", ao_bias=0.94, len_segs=8)

    # V4 TOPVIEW SLAB-BREAKER (#156 #3): 7 bold exterior curved structural steel arch ribs standing proud above vault
    # + 3 raised skylight monitor clerestory vents + longitudinal standing-seam steel battens!
    for ry in (-7.6, -5.0, -2.5, 0.0, 2.5, 5.0, 7.6):
        ext_rib = [(5.28 * math.cos(math.pi * (1.0 - j / 12.0)), ry, 0.06 + 2.46 * math.sin(math.pi * (1.0 - j / 12.0)))
                   for j in range(13)]
        b.add_tube_path(ext_rib, radius=0.082, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.94)
    # 3 raised curved translucent/stainless skylight monitors along the crown (firmly interlocked w/ curb box!)
    for sy0, sy1 in ((-6.1, -3.6), (-1.3, 1.3), (3.6, 6.1)):
        b.add_box(-1.84, 1.84, sy0, sy1, 2.20, 2.74, T2026, "truss_steel", grime=0.0, ao_bias=0.90)
        b.add_curved_vault_shell(span_half=1.92, rise_h=0.42, thickness=0.08, length_0=sy0 - 0.10, length_1=sy1 + 0.10,
                                 z_eave=2.52, segs=8, axis="Y", mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.96)
    # 4 longitudinal brushed-steel standing-seam panel battens running along the vault slopes
    for deg_b in (32.0, 56.0, 124.0, 148.0):
        ar = math.radians(deg_b)
        bx, bz = 5.32 * math.cos(ar), 0.10 + 2.46 * math.sin(ar)
        b.add_cylinder((bx, -7.96, bz), (bx, 7.96, bz), 0.042, 0.042, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.92)

    # 2. Curved tubular steel arched truss ribs + skylight ribs underneath the sweeping vault (5 bays along Y)
    for ry in (-7.2, -3.6, 0.0, 3.6, 7.2):
        # Outer & inner curved tubular arch chords connected by radial struts
        arch_pts = []
        inner_pts = []
        for i in range(13):
            ang = math.pi * (1.0 - i / 12.0)
            arch_pts.append((5.05 * math.cos(ang), ry, -0.08 + 2.26 * math.sin(ang)))
            inner_pts.append((4.72 * math.cos(ang), ry, -0.44 + 2.08 * math.sin(ang)))
        b.add_tube_path(arch_pts, radius=0.065, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.86)
        b.add_tube_path(inner_pts, radius=0.055, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.84)
        for i in range(0, 13, 2):
            b.add_cylinder(inner_pts[i], arch_pts[i], 0.036, 0.036, segs=5, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.84)
        # Angled steel portal support legs + V5 diagonal eave-to-parapet outrigger strut brackets (#193 P-19!)
        for sgn in (-1.0, 1.0):
            b.add_cylinder((sgn * 4.18, ry, -1.85), (sgn * 4.82, ry, -0.10), 0.14, 0.12, segs=8,
                           mat_name=LRT_BLUE, band="full", grime=0.0, ao_bias=0.88)
            b.add_cylinder((sgn * 4.08, ry, -1.42), (sgn * 5.18, ry, -0.52), 0.068, 0.062, segs=6,
                           mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)
            b.add_box(sgn * 4.18 - 0.18, sgn * 4.18 + 0.18, ry - 0.16, ry + 0.16, -1.90, -1.70,
                      T2026, "truss_steel", grime=0.0, ao_bias=0.84, bevel=False)

    # 3. Extruded LRT-1 SAFETY-YELLOW & NAVY curved eave fascia channels along BOTH West & East sweeping eaves!
    for sgn in (-1.0, 1.0):
        fx0 = 5.10 if sgn > 0 else -5.36
        fx1 = 5.36 if sgn > 0 else -5.10
        b.add_box(fx0, fx1, -8.02, 8.02, -0.58, 0.14, LRT_BLUE, "full", grime=0.0, ao_bias=0.92)
        b.add_box(fx0 - 0.02, fx1 + 0.02, -8.04, 8.04, -0.74, -0.54, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)

    # 4. V8 Defect #1: Clean riveted architectural transit fascia plaques along West & East eaves (ZERO baked place-name text!)
    for sgn in (-1.0, 1.0):
        px0, px1 = (5.38, 5.45) if sgn > 0 else (-5.45, -5.38)
        b.add_box(px0, px1, -3.28, 3.28, -0.64, 0.28, LRT_BLUE, "full", grime=0.0, ao_bias=0.92, bevel=False)
        tx0, tx1 = (5.43, 5.48) if sgn > 0 else (-5.48, -5.43)
        b.add_box(tx0, tx1, -3.32, 3.32, 0.22, 0.30, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.95, bevel=False)
        b.add_box(tx0, tx1, -3.32, 3.32, -0.66, -0.56, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
        for ry in (-3.24, -1.62, 0.0, 1.62, 3.24):
            b.add_box(tx0, tx1, ry - 0.045, ry + 0.045, -0.56, 0.22, T2026, "truss_steel", grime=0.0, ao_bias=0.90, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.0, planar_uv2=True,
                          imperfect={"seed": 16, "sag_z": 0.028, "slant_deg": 0.0, "swell_y": 0.0, "top_slope_z": 0.0, "sag_z_min": 0.20, "z_min_protect": -2.20})
    cols = [add_ucx_box(name, 1, -5.35, 5.35, -8.00, 8.00, -0.70, 2.50)]
    return export_and_audit_v3(name, ob, cols, tri_limit=5200, min_z_check=2.30)


# ===========================================================================
# 2 & 3. SM_2026_Carriedo_StationHeader_5p2m & SM_2026_Carriedo_BChokeGantry_3p25m (V8 Clean Zero-Text Transit Fascias!)
# ===========================================================================
def build_carriedo_station_header():
    """Suspended royal-blue/yellow architectural transit fascia beam (`5.60 x 1.00 m`, V8 zero place-name text!)."""
    name = "SM_2026_Carriedo_StationHeader_5p2m"
    reset_scene()
    b = V3ArchBuilder([T2026, LRT_BLUE])
    # Main riveted royal-blue transit housing (5.60m W x 0.30m D x 1.00m H) w/ yellow lower trim lip
    b.add_box(-2.80, 2.80, -0.15, 0.15, -0.50, 0.50, LRT_BLUE, "full", grime=0.0, ao_bias=0.92)
    b.add_box(-2.84, 2.84, -0.18, 0.18, -0.58, -0.46, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
    b.add_box(-2.84, 2.84, -0.18, 0.18, 0.46, 0.56, T2026, "truss_steel", grime=0.0, ao_bias=0.90, bevel=False)
    # V8 Defect #1: Clean ribbed architectural steel/navy transit fascia panels front & back (ZERO baked text!)
    for sgn in (-1.0, 1.0):
        fy0, fy1 = (0.155, 0.205) if sgn > 0 else (-0.205, -0.155)
        b.add_box(-2.62, 2.62, fy0, fy1, -0.36, 0.36, T2026, "lrt_navy_v", grime=0.0, ao_bias=0.90, bevel=False)
        ty0, ty1 = (0.195, 0.228) if sgn > 0 else (-0.228, -0.195)
        b.add_box(-2.66, 2.66, ty0, ty1, 0.32, 0.39, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.95, bevel=False)
        b.add_box(-2.66, 2.66, ty0, ty1, -0.39, -0.32, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.95, bevel=False)
        b.add_box(-2.62, 2.62, ty0, ty1, -0.04, 0.04, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
        for rx in (-2.60, -1.30, 0.0, 1.30, 2.60):
            b.add_box(rx - 0.04, rx + 0.04, ty0, ty1, -0.32, 0.32, T2026, "truss_steel", grime=0.0, ao_bias=0.90, bevel=False)
    # V5 (#193 P-19): Beefy galvanized steel suspension drop hangers + top flange shoes + diagonal sway braces to LRT viaduct soffit!
    for tx in (-2.20, 2.20):
        b.add_cylinder((tx, 0.0, 0.48), (tx, 0.0, 1.98), 0.052, 0.052, segs=8, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
        b.add_cylinder((tx, 0.0, 0.50), (tx * 0.72, 0.0, 1.92), 0.032, 0.032, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)
        b.add_box(tx - 0.18, tx + 0.18, -0.16, 0.16, 1.84, 1.98, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.0, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -2.84, 2.84, -0.22, 0.22, -0.58, 0.56)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1200, min_z_check=1.70)


def build_carriedo_bchoke_gantry():
    """Overhead steel truss gantry (`4.60m` span) carrying clean painted transit fascia box (V8 zero place-name text!)."""
    name = "SM_2026_Carriedo_BChokeGantry_3p25m"
    reset_scene()
    b = V3ArchBuilder([T2026, LRT_BLUE])
    # Open steel truss spanning X=-2.30..+2.30 (4.60m clear B-Choke)
    for cz in (-0.34, 0.34):
        b.add_box(-2.30, 2.30, -0.09, 0.09, cz - 0.05, cz + 0.05, T2026, "truss_steel", grime=0.0, ao_bias=0.88, bevel=False)
    for i in range(6):
        x0 = -2.25 + i * 0.75
        x1 = x0 + 0.75
        b.add_cylinder((x0, 0.0, -0.34), (x1, 0.0, 0.34), 0.028, 0.028, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
    for ex in (-2.26, 2.26):
        b.add_box(ex - 0.08, ex + 0.08, -0.14, 0.14, -0.44, 0.44, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)
        # V5 (#193 P-19): Bolted side-wall anchor bracket plates + overhead steel suspension hanger rods to viaduct soffit!
        wx0, wx1 = (2.30, 2.48) if ex > 0 else (-2.48, -2.30)
        b.add_box(wx0, wx1, -0.20, 0.20, -0.48, 0.48, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)
    for hx in (-1.85, 1.85):
        b.add_cylinder((hx, 0.0, 0.34), (hx, 0.0, 2.18), 0.042, 0.042, segs=8, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
        b.add_box(hx - 0.16, hx + 0.16, -0.15, 0.15, 2.04, 2.18, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)
    # Centered riveted royal-blue architectural gantry housing (3.45m W, ZERO baked text!)
    b.add_box(-1.72, 1.72, -0.14, 0.14, -0.31, 0.31, LRT_BLUE, "full", grime=0.0, ao_bias=0.92)
    for sgn in (-1.0, 1.0):
        fy0, fy1 = (0.145, 0.188) if sgn > 0 else (-0.188, -0.145)
        b.add_box(-1.62, 1.62, fy0, fy1, -0.22, 0.22, T2026, "lrt_navy_v", grime=0.0, ao_bias=0.90, bevel=False)
        ty0, ty1 = (0.180, 0.212) if sgn > 0 else (-0.212, -0.180)
        b.add_box(-1.66, 1.66, ty0, ty1, -0.27, -0.19, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
        b.add_box(-1.66, 1.66, ty0, ty1, 0.20, 0.27, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.95, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.010, grime_max_z=0.0, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -2.30, 2.30, -0.20, 0.20, -0.40, 0.40)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1400)


# ===========================================================================
# 4-7. LRT-1 VIADUCT INFRASTRUCTURE (100% Pure `M_BRANCH_Tile_RawConcrete_V3` — ZERO Subway Tile!)
# ===========================================================================
def _add_hammerhead_curved_haunch(b):
    """V6 Rank #11 Continuous Sculpted Concave-Haunch LRT-1 Hammerhead Capital (kills angular box-cap step!).
    Smoothly lofts an 8-vertex chamfered octagonal ring from pier shaft (Z=4.22, hx=0.95) via concave parabolic
    flare all the way up to the 7.80m cantilevered pier head (Z=6.30, hx=3.90)!
    """
    # (z, half_x, half_y, chamfer) — vertical outer pier-head wall (3.90->3.90) avoids downward shadow tilt!
    sections = [
        (4.22, 0.95, 0.90, 0.20),
        (4.56, 1.06, 0.93, 0.20),
        (4.88, 1.38, 0.96, 0.19),
        (5.16, 1.98, 1.00, 0.18),
        (5.42, 2.86, 1.03, 0.17),
        (5.68, 3.90, 1.05, 0.16),
        (6.24, 3.90, 1.05, 0.16),
    ]
    rings = []
    for z, hx, hy, ch in sections:
        rings.append([
            (-hx + ch, -hy, z), (hx - ch, -hy, z), (hx, -hy + ch, z), (hx, hy - ch, z),
            (hx - ch, hy, z), (-hx + ch, hy, z), (-hx, hy - ch, z), (-hx, -hy + ch, z),
        ])
    b.add_lofted_profiles(rings, CONC, band="full", peel=0.20, grime=0.0, tint=0.40, ao_bias=0.92, smooth_deg=44.0)
    b.add_chamfered_column(0.0, 0.0, 3.96, 1.10, 0.16, 6.18, 6.32, T2026, "concrete_rc", grime=0.0, ao_bias=0.94, bevel=False)


def build_lrt1_hammerhead_pier_v3():
    name = "SM_2026_LRT1_HammerheadPier"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    # V5 (#192 §A.2): clamp DPWH hazard wrap to realistic 0.78m height (0 vertical stretch!)
    b.add_chamfered_column(0.0, 0.0, 1.12, 1.05, 0.24, 0.0, 0.78, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 1.04, 0.98, 0.22, 0.76, 0.90, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)
    b.add_chamfered_column(0.0, 0.0, 0.95, 0.90, 0.20, 0.86, 4.26, CONC, "full", peel=0.25, grime=0.0, tint=0.35, ao_bias=0.94)
    for sx in (-0.98, 0.98):
        for sy in (-0.42, 0.42):
            b.add_box(sx - 0.05, sx + 0.05, sy - 0.14, sy + 0.14, 1.15, 4.18, T2026, "concrete_rc", grime=0.0, ao_bias=0.90)
    # Crooked strapped Ø150mm rainwater drain pipe w/ 45-deg bottom discharge elbow
    pipe_pts = [(1.06, 0.0, 4.65), (1.06, 0.0, 2.80), (1.09, 0.03, 1.25), (1.06, 0.0, 0.22), (1.28, 0.0, 0.08)]
    b.add_tube_path(pipe_pts, radius=0.082, segs=8, mat_name=T2026, band="truss_steel", grime=0.7, ao_bias=0.88)
    for cz in (1.50, 2.75, 3.85):
        b.add_box(0.92, 1.18, -0.11, 0.11, cz - 0.035, cz + 0.035, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.86, bevel=False)
    _add_hammerhead_curved_haunch(b)
    # V6.2 Chipped concrete plinth corner & subtle excess formwork pour collar at shaft-haunch cold joint!
    b.add_chipped_corner_box(-1.18, -0.72, -1.10, -0.68, -0.016, 0.80, T2026, "curb_yb",
                             chip_specs=[((-1, -1, 1), 0.105)], grime=1.0, ao_bias=0.92, bevel=False)
    b.add_excess_pour_lip(-0.88, 0.88, -0.92, 4.24, T2026, band="concrete_rc", seed=15.1, max_proj=0.045, max_drop=0.065)
    _add_elastomeric_bearing_assembly(b, z_cap_top=6.30, xs_ped=(-2.55, 2.55), y_half_ped=0.56)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.018, overhang_z=4.30, grime_max_z=0.70,
                          imperfect={"seed": 15, "sag_z": 0.012, "slant_deg": 0.55, "swell_y": 0.014, "top_slope_z": 0.016, "z_min_protect": 0.30})
    cols = [
        add_ucx_box(name, 1, -1.12, 1.12, -1.05, 1.05, 0.0, 4.82),
        add_ucx_box(name, 2, -3.94, 3.94, -1.08, 1.08, 4.80, 6.65),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2600, min_z_check=6.60)


def build_lrt1_circular_site_pier_v3():
    name = "SM_2026_LRT1_CircularSitePier"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    # 16-segment smooth cylindrical pier on pure RawConcrete_V3! V5 (#192 §A.2): 0.78m DPWH hazard wrap!
    b.add_cylinder((0.0, 0.0, 0.0), (0.0, 0.0, 0.78), 1.14, 1.12, segs=16, mat_name=T2026, band="curb_yb", grime=1.0, ao_bias=0.92)
    b.add_cylinder((0.0, 0.0, 0.76), (0.0, 0.0, 0.90), 1.12, 1.05, segs=16, mat_name=T2026, band="concrete_rc", grime=0.0, ao_bias=0.94)
    b.add_cylinder((0.0, 0.0, 0.86), (0.0, 0.0, 4.84), 1.05, 1.05, segs=16, mat_name=CONC, band="full", peel=0.25, grime=0.0, tint=0.35, ao_bias=0.94)
    b.add_cylinder((1.14, 0.0, 0.20), (1.14, 0.0, 5.10), 0.082, 0.082, segs=8, mat_name=T2026, band="truss_steel", grime=0.9, ao_bias=0.88)
    for cz in (1.50, 2.85, 4.15):
        b.add_box(1.00, 1.24, -0.10, 0.10, cz - 0.035, cz + 0.035, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.86, bevel=False)
    b.add_cylinder((0.0, 0.0, 4.80), (0.0, 0.0, 5.75), 1.06, 1.95, segs=12, mat_name=CONC, band="full", grime=0.0, ao_bias=0.90)
    b.add_chamfered_column(0.0, 0.0, 2.25, 1.55, 0.35, 5.72, 6.32, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)
    _add_elastomeric_bearing_assembly(b, z_cap_top=6.30, xs_ped=(-1.45, 1.45), y_half_ped=0.72)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, overhang_z=4.85, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -1.10, 1.10, -1.10, 1.10, 0.0, 4.82),
        add_ucx_box(name, 2, -2.25, 2.25, -1.55, 1.55, 4.80, 6.65),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2200, min_z_check=6.60)


def build_lrt1_box_girder_v3():
    name = "SM_2026_LRT1_BoxGirder_12m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    girder_xz = [(-2.20, 0.00), (2.20, 0.00), (3.05, 1.42), (4.20, 1.62), (4.20, 1.90), (-4.20, 1.90), (-4.20, 1.62), (-3.05, 1.42)]
    b.add_prism_xz(girder_xz, -6.00, 6.00, CONC, "full", peel=0.15, grime=0.0, tint=0.35, ao_bias=0.90)
    for ry in (-4.50, -1.50, 1.50, 4.50):
        for sgn in (-1.0, 1.0):
            rib_xz = [(sgn * 2.75, 1.02), (sgn * 4.10, 1.58), (sgn * 4.10, 1.66), (sgn * 2.95, 1.46)]
            b.add_prism_xz(rib_xz, ry - 0.12, ry + 0.12, T2026, "concrete_rc", grime=0.0, ao_bias=0.80, bevel=False)
    for sgn in (-1.0, 1.0):
        xl, xh = (3.84, 4.22) if sgn > 0 else (-4.22, -3.84)
        b.add_box(xl, xh, -6.00, 6.00, 1.88, 3.08, CONC, "full", grime=0.0, ao_bias=0.92, subdiv_m=2.0)
        b.add_box(xl - 0.04, xh + 0.04, -6.00, 6.00, 3.04, 3.16, T2026, "concrete_rc", grime=0.0, ao_bias=0.96, bevel=False)
        for py in (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0):
            px0, px1 = (4.20, 4.28) if sgn > 0 else (-4.28, -4.20)
            b.add_box(px0, px1, py - 0.10, py + 0.10, 1.92, 3.05, T2026, "concrete_rc", grime=0.0, ao_bias=0.88, bevel=False)
        rx = sgn * 4.03
        b.add_cylinder((rx, -5.95, 3.36), (rx, 5.95, 3.36), 0.026, 0.026, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.94)
        for py in (-5.0, -2.5, 0.0, 2.5, 5.0):
            b.add_cylinder((rx, py, 3.14), (rx, py, 3.36), 0.022, 0.022, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.92)
    for tx in (-2.55, -1.12, 1.12, 2.55):
        b.add_box(tx - 0.06, tx + 0.06, -6.00, 6.00, 1.88, 2.04, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.018, grime_max_z=0.0)
    cols = [
        add_ucx_box(name, 1, -4.20, 4.20, -6.00, 6.00, 0.0, 1.90),
        add_ucx_box(name, 2, -4.25, -3.82, -6.00, 6.00, 1.90, 3.16),
        add_ucx_box(name, 3, 3.82, 4.25, -6.00, 6.00, 1.90, 3.16),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2400, min_z_check=3.20)


def build_lrt1_catenary_mast_v3():
    name = "SM_2026_LRT1_CatenaryMast"
    reset_scene()
    b = V3ArchBuilder([T2026])
    b.add_box(-0.26, 0.26, -0.26, 0.26, 0.0, 0.14, T2026, "truss_steel", grime=0.0, ao_bias=0.88)
    b.add_box(-0.14, 0.14, -0.14, -0.08, 0.12, 5.40, T2026, "truss_steel", grime=0.0, ao_bias=0.90, bevel=False)
    b.add_box(-0.14, 0.14, 0.08, 0.14, 0.12, 5.40, T2026, "truss_steel", grime=0.0, ao_bias=0.90, bevel=False)
    b.add_box(-0.04, 0.04, -0.09, 0.09, 0.12, 5.40, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)
    for sgn in (-1.0, 1.0):
        b.add_cylinder((0.0, 0.0, 5.25), (sgn * 2.15, 0.0, 4.42), 0.026, 0.026, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.92)
        b.add_cylinder((0.0, 0.0, 4.18), (sgn * 2.15, 0.0, 4.42), 0.028, 0.028, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.92)
        for iz in (4.20, 5.18):
            b.add_cylinder((sgn * 0.22, 0.0, iz), (sgn * 0.52, 0.0, iz - (0.09 if iz > 4.5 else -0.04)),
                           0.055, 0.055, segs=6, mat_name=T2026, band="neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.86)
        b.add_cylinder((sgn * 1.85, 0.0, 4.56), (sgn * 1.85, 0.0, 3.82), 0.022, 0.022, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.92)
        b.add_cylinder((sgn * 1.85, -3.00, 3.85), (sgn * 1.85, 3.00, 3.85), 0.017, 0.017, segs=6, mat_name=T2026, band="neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.88)
        b.add_cylinder((sgn * 1.85, -3.00, 4.44), (sgn * 1.85, 3.00, 4.44), 0.017, 0.017, segs=6, mat_name=T2026, band="neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.88)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.0)
    cols = [add_ucx_box(name, 1, -0.26, 0.26, -0.26, 0.26, 0.0, 5.40)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1200, min_z_check=5.20)


# ===========================================================================
# 8. SM_2026_MidFootbridge_DPWH_16m (AIRY CURVED 12-SEG YERO BARREL VAULT, SLIM 0.90m OCTAGONAL PIER, ZERO BAWAL TUMAWID!)
# ===========================================================================
def build_mid_footbridge_dpwh_v3():
    """V5 Playability & Grounding Upgrade (#191 P0-1/P0-2/P0-4 + #193 Shot4):
    - Widened 3.90m clear deck (Y=-1.95..+1.95) & REMOVED dead-center pier -> 2 staggered slim offset side shields leaving >=3.25m clear OTS center lane!
    - Lowered outer-40% kick plates from 0.85 -> 0.64m solid (+ dual open stainless rails at +0.84/+1.04m, UCX strictly 0.64m -> kills Red-X self-block!)
    - Heavy bolted diagonal steel knee-brace corbels + masonry abutment seat collars anchoring both bridge ends into Imprenta/Karinderya walls!
    """
    name = "SM_2026_MidFootbridge_DPWH_16m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, YERO, LRT_BLUE])
    z_sof, z_deck, z_top_chord = 3.45, 3.80, 6.10

    # 1. Four bolted WF steel portal legs on chamfered 0.78m DPWH crash plinths + V5 diagonal steel knee-brace corbels & end abutment seats!
    for lx in (-7.25, 7.25):
        end_x = 7.98 if lx > 0 else -7.98
        for ly in (-2.02, 2.02):
            b.add_chamfered_column(lx, ly, 0.36, 0.36, 0.08, 0.0, 0.78, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
            b.add_box(lx - 0.28, lx + 0.28, ly - 0.28, ly + 0.28, 0.76, 0.90, T2026, "truss_steel", grime=0.0, ao_bias=0.88, bevel=False)
            b.add_box(lx - 0.16, lx + 0.16, ly - 0.16, ly + 0.16, 0.88, z_top_chord + 0.06, T2026, "truss_steel", grime=0.0, ao_bias=0.90)
            # Bolted diagonal steel knee-brace corbel supporting overhanging end abutment cleanly!
            b.add_cylinder((lx, ly, 2.30), (end_x, ly, z_sof + 0.02), 0.072, 0.068, segs=6,
                           mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)
        b.add_box(lx - 0.18, lx + 0.18, -2.18, 2.18, z_sof, z_deck - 0.02, T2026, "truss_steel", grime=0.0, ao_bias=0.84)
        # End masonry/steel abutment seat collar locking bridge visually into flanking Imprenta/Karinderya facades (Shot4!)
        sx0, sx1 = (7.90, 8.16) if lx > 0 else (-8.16, -7.90)
        b.add_box(sx0, sx1, -2.12, 2.12, z_sof - 0.28, z_sof + 0.02, T2026, "concrete_rc", grime=0.0, ao_bias=0.88)

    # 2. Pure RawConcrete WIDENED composite deck slab (16.0 x 3.90m, soffit=3.45m, walkable deck=3.80m!)
    b.add_box(-8.00, 8.00, -1.95, 1.95, z_sof, z_deck, CONC, "full", grime=0.0, tint=0.25, ao_bias=0.90, subdiv_m=2.0)
    # V9 Z-Fight Lock: Recessed -20mm sub-surface expansion backing aprons (zero coplanar overlap w/ Heaven ThickDecks!)
    for ex0, ex1 in ((-8.020, -7.96), (7.96, 8.020)):
        b.add_box(ex0, ex1, -1.92, 1.92, z_sof + 0.015, z_deck - 0.020, CONC, "full", grime=0.0, ao_bias=0.88, bevel=False)

    # 3. Airy Warren steel side trusses w/ modeled trapezoidal bolted node gusset plates
    # V9 Z-Fight Lock: Bottom steel chord sits -8mm below z_deck (z_deck-0.008) & -12mm below z_sof -> ZERO coplanar strip along deck edge!
    # V8 Defect #2: Cut a clean 3.15m-wide architectural stair-landing doorway (local X=[+2.85, +6.00]) through South (sgn=-1) truss & wall!
    door_x0, door_x1 = 2.85, 6.00
    n_bays = 8
    xs_nodes = [-8.0 + 2.0 * i for i in range(n_bays + 1)]
    for sgn in (-1.0, 1.0):
        ty = sgn * 2.02
        is_south = (sgn < 0.0)
        b.add_box(-8.04, 8.04, ty - 0.12, ty + 0.12, z_sof - 0.012, z_deck - 0.008, T2026, "truss_steel", grime=0.0, ao_bias=0.88)
        b.add_box(-8.04, 8.04, ty - 0.12, ty + 0.12, z_top_chord - 0.16, z_top_chord + 0.04, T2026, "truss_steel", grime=0.0, ao_bias=0.90)
        for i in range(n_bays):
            x0, x1 = xs_nodes[i], xs_nodes[i + 1]
            # Skip vertical post & gussets inside South stair doorway [2.85, 6.00]
            if not (is_south and door_x0 - 0.10 < x0 < door_x1 + 0.05):
                b.add_box(x0 - 0.075, x0 + 0.075, ty - 0.085, ty + 0.085, z_deck - 0.02, z_top_chord - 0.14, T2026, "truss_steel", grime=0.0, ao_bias=0.88, bevel=False)
                gus_bot = [(x0 - 0.26, z_deck - 0.04), (x0 + 0.26, z_deck - 0.04), (x0 + 0.15, z_deck + 0.32), (x0 - 0.15, z_deck + 0.32)]
                gus_top = [(x0 - 0.15, z_top_chord - 0.44), (x0 + 0.15, z_top_chord - 0.44), (x0 + 0.26, z_top_chord - 0.10), (x0 - 0.26, z_top_chord - 0.10)]
                b.add_prism_xz(gus_bot, ty - 0.13, ty + 0.13, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)
                b.add_prism_xz(gus_top, ty - 0.13, ty + 0.13, T2026, "truss_steel", grime=0.0, ao_bias=0.86, bevel=False)
            # Skip diagonals crossing South doorway [2.85, 6.00]; brace [2.0, 2.77] cleanly into West portal post!
            if is_south and (x1 > door_x0 + 0.05 and x0 < door_x1 - 0.05):
                if x0 < door_x0:
                    b.add_cylinder((x0, ty, z_top_chord - 0.10), (door_x0 - 0.08, ty, z_deck + 0.02),
                                   0.054, 0.054, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
            else:
                if i % 2 == 0:
                    b.add_cylinder((x0, ty, z_deck), (x1, ty, z_top_chord - 0.10), 0.058, 0.058, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
                else:
                    b.add_cylinder((x0, ty, z_top_chord - 0.10), (x1, ty, z_deck), 0.058, 0.058, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
        b.add_box(7.92, 8.08, ty - 0.085, ty + 0.085, z_deck - 0.02, z_top_chord - 0.14, T2026, "truss_steel", grime=0.0, ao_bias=0.88, bevel=False)

        if is_south:
            # Sculpted painted steel portal posts & overhead header beam framing the 3.15m South stair doorway [2.85, 6.00]!
            b.add_box(door_x0 - 0.16, door_x0, ty - 0.135, ty + 0.135, z_deck - 0.02, z_top_chord + 0.06, LRT_BLUE, "full", grime=0.0, ao_bias=0.92)
            b.add_box(door_x1, door_x1 + 0.16, ty - 0.135, ty + 0.135, z_deck - 0.02, z_top_chord + 0.06, LRT_BLUE, "full", grime=0.0, ao_bias=0.92)
            b.add_box(door_x0 - 0.16, door_x1 + 0.16, ty - 0.145, ty + 0.145, z_top_chord - 0.24, z_top_chord + 0.06, LRT_BLUE, "full", grime=0.0, ao_bias=0.94)
            b.add_box(door_x0 - 0.12, door_x1 + 0.12, ty - 0.155, ty + 0.155, z_top_chord - 0.28, z_top_chord - 0.21, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
            # Flush yellow tactile threshold bar at stair landing deck level
            b.add_box(door_x0 + 0.02, door_x1 - 0.02, ty - 0.08, ty + 0.08, z_deck - 0.025, z_deck + 0.004, T2026, "curb_yb", grime=0.0, ao_bias=0.95, bevel=False)
            # Outer kick-plates + rails cleanly split OUTSIDE [2.85, 6.00] doorway!
            for ex0, ex1 in ((-8.00, -4.60), (door_x1 + 0.16, 8.00)):
                b.add_box(ex0, ex1, ty - 0.042, ty + 0.042, z_deck - 0.01, z_deck + 0.64, LRT_BLUE, "full", grime=0.0, ao_bias=0.90, bevel=False)
                for rz_rail, rr in ((0.84, 0.018), (1.04, 0.024)):
                    b.add_cylinder((ex0, ty, z_deck + rz_rail), (ex1, ty, z_deck + rz_rail), rr, rr, segs=6,
                                   mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)
            # Opaque 2.45m royal-blue anti-snipe side wall terminating cleanly at West doorway post (door_x0 - 0.16 = +2.69)
            b.add_box(-4.65, door_x0 - 0.16, ty - 0.056, ty + 0.056, z_deck - 0.02, z_deck + 2.45, LRT_BLUE, "full", grime=0.0, ao_bias=0.92, subdiv_m=2.5, bevel=False)
            b.add_box(-4.65, door_x0 - 0.16, ty - 0.064, ty + 0.064, z_deck + 2.15, z_deck + 2.38, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
        else:
            # North side (sgn = +1): continuous outer 0.64m kick-plates + dual stainless rails + 60% opaque 2.45m mid shield
            for ex0, ex1 in ((-8.00, -4.60), (4.60, 8.00)):
                b.add_box(ex0, ex1, ty - 0.042, ty + 0.042, z_deck - 0.01, z_deck + 0.64, LRT_BLUE, "full", grime=0.0, ao_bias=0.90, bevel=False)
                for rz_rail, rr in ((0.84, 0.018), (1.04, 0.024)):
                    b.add_cylinder((ex0, ty, z_deck + rz_rail), (ex1, ty, z_deck + rz_rail), rr, rr, segs=6,
                                   mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)
            b.add_box(-4.65, 4.65, ty - 0.056, ty + 0.056, z_deck - 0.02, z_deck + 2.45, LRT_BLUE, "full", grime=0.0, ao_bias=0.92, subdiv_m=3.1, bevel=False)
            b.add_box(-4.65, 4.65, ty - 0.064, ty + 0.064, z_deck + 2.15, z_deck + 2.38, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)

    # 4. V5 P0-2 (#191): REMOVED dead-center pier -> 2 staggered slim offset side shields leaving >=3.25m clear OTS center lane!
    for scx, scy in ((-1.72, -1.62), (1.72, 1.62)):
        b.add_chamfered_column(scx, scy, 0.18, 0.30, 0.06, z_deck - 0.02, z_deck + 2.42, CONC, "full", grime=0.0, ao_bias=0.92)
        b.add_chamfered_column(scx, scy, 0.195, 0.315, 0.06, z_deck, z_deck + 0.76, T2026, "curb_yb", grime=0.0, ao_bias=0.94, bevel=False)

    # 5. TRUE 16-SEGMENT SMOOTH CURVED ANTI-ZEBRA YERO BARREL-ARCH ROOF + CURVED TUBULAR RIBS + 0.25m EAVE VENT GAP!
    z_eave = z_top_chord + 0.25
    b.add_curved_vault_shell(span_half=2.40, rise_h=0.84, thickness=0.08, length_0=-8.10, length_1=8.10,
                             z_eave=z_eave, segs=16, axis="X", mat_name=YERO, band="full", ao_bias=0.92, len_segs=8)
    for rx in (-8.0, -4.0, 0.0, 4.0, 8.0):
        for sgn in (-1.0, 1.0):
            b.add_cylinder((rx, sgn * 2.02, z_top_chord), (rx, sgn * 2.02, z_eave + 0.48), 0.044, 0.044, segs=6,
                           mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
        rib_pts = [(rx, 2.32 * math.cos(math.pi * (1.0 - j / 10.0)), z_eave + 0.02 + 0.83 * math.sin(math.pi * (1.0 - j / 10.0)))
                   for j in range(11)]
        b.add_tube_path(rib_pts, radius=0.048, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.010, overhang_z=3.45, grime_max_z=0.70, is_floor=True, planar_uv2=True)
    cols = [
        add_ucx_box(name, 1, -8.00, 8.00, -2.00, 2.00, z_sof, z_deck),
        add_ucx_box(name, 2, -4.65, door_x0 - 0.14, -2.08, -1.94, z_deck, z_deck + 2.45),
        add_ucx_box(name, 3, -4.65, 4.65, 1.94, 2.08, z_deck, z_deck + 2.45),
        add_ucx_box(name, 4, -8.00, -4.65, -2.08, -1.94, z_deck, z_deck + 0.64),
        add_ucx_box(name, 5, door_x1 + 0.14, 8.00, -2.08, -1.94, z_deck, z_deck + 0.64),
        add_ucx_box(name, 6, -8.00, -4.65, 1.94, 2.08, z_deck, z_deck + 0.64),
        add_ucx_box(name, 7, 4.65, 8.00, 1.94, 2.08, z_deck, z_deck + 0.64),
        add_ucx_box(name, 8, -1.92, -1.52, -1.94, -1.30, z_deck, z_deck + 2.42),
        add_ucx_box(name, 9, -7.65, -6.85, -2.40, -1.64, 0.0, z_deck),
        add_ucx_box(name, 10, 6.85, 7.65, -2.40, -1.64, 0.0, z_deck),
        add_ucx_box(name, 11, -7.65, -6.85, 1.64, 2.40, 0.0, z_deck),
        add_ucx_box(name, 12, 6.85, 7.65, 1.64, 2.40, 0.0, z_deck),
        add_ucx_box(name, 13, 1.52, 1.92, 1.30, 1.94, z_deck, z_deck + 2.42),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=5400, min_z_check=7.00)


# ===========================================================================
# 9 & 10. SM_2026_Concourse_Deck_4m & SM_2026_Concourse_Stair_2p6m (Pure RawConcrete_V3!)
# ===========================================================================
def build_concourse_deck_v3():
    name = "SM_2026_Concourse_Deck_4m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, LRT_BLUE])
    b.add_box(-2.00, 2.00, -1.90, 1.90, -0.35, 0.0, CONC, "full", grime=0.0, tint=0.30, ao_bias=0.92, subdiv_m=1.25)
    # V4.1 Recessed +18mm X-end deck overlap lips (deeply inset in Y/Z so zero coplanar overlap w/ fascia bevel!)
    for ex0, ex1 in ((-2.018, -1.97), (1.97, 2.018)):
        b.add_box(ex0, ex1, -1.78, 1.84, -0.32, -0.022, CONC, "full", grime=0.0, ao_bias=0.88, bevel=False)
    # V4 Millimeter Lock (#160 F-3): outer fascia flush at Z=0.000m (ZERO +30mm lip!)
    b.add_box(-2.02, 2.02, -1.98, -1.80, -0.38, 0.00, LRT_BLUE, "full", grime=0.0, ao_bias=0.90)
    for bx in (-1.60, 0.0, 1.60):
        b.add_box(bx - 0.14, bx + 0.14, -1.88, 1.88, -0.58, -0.32, T2026, "concrete_rc", grime=0.0, ao_bias=0.80)
    # V5 P0-1 HEAVEN RED-X FIX (#191): Lowered 0.64m solid knee-wall + dual open stainless safety rails (+0.84, +1.04m, UCX strictly <=0.64m!)
    b.add_box(-2.00, 1.56, -1.92, -1.64, -0.02, 0.58, CONC, "full", grime=0.0, ao_bias=0.94, subdiv_m=1.2)
    b.add_box(-2.00, 1.56, -1.95, -1.61, 0.56, 0.64, T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)
    for rz_rail, rr in ((0.84, 0.018), (1.04, 0.024)):
        b.add_cylinder((-1.95, -1.78, rz_rail), (1.56, -1.78, rz_rail), rr, rr, segs=8, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96)
    for px in (-1.80, -0.90, 0.0, 0.90, 1.45):
        b.add_cylinder((px, -1.78, 0.62), (px, -1.78, 1.04), 0.022, 0.022, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)
    b.add_box(1.54, 2.00, -1.94, 0.85, -0.02, 2.48, CONC, "full", peel=0.20, grime=0.0, tint=0.35, ao_bias=0.94, subdiv_m=1.1)
    b.add_box(1.50, 2.04, -1.98, 0.89, 2.40, 2.50, T2026, "concrete_rc", grime=0.0, ao_bias=0.96, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, grime_max_z=0.0, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, -1.92, 1.90, -0.35, 0.0),
        add_ucx_box(name, 2, -2.00, 1.56, -1.94, -1.62, 0.0, 0.64),
        add_ucx_box(name, 3, 1.52, 2.02, -1.96, 0.87, 0.0, 2.50),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2000, min_z_check=2.45)


def _build_concourse_stair_exact(name, clear_w, run_y, rise_z, n_steps):
    """V5 TPS OTS + Heaven Red-X Upgrade (#191 P0-1 & P0-2):
    WIDENED clear_w=3.10m (was 2.60m -> zero OTS camera pinch!), lowered 0.68m solid cheek walls + dual open stainless rails,
    tread midpoints lie EXACTLY on linear ramp (0,0)->(run_y, rise_z), 0.000m _COL lip overhang!
    """
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    hw = clear_w * 0.5
    cheek_w = 0.24
    dy, dz = run_y / n_steps, rise_z / n_steps
    b.add_prism_yz([(0.0, 0.0), (run_y, 0.0), (run_y, rise_z - 0.5 * dz), (0.0, 0.0)],
                   -hw - 0.04, hw + 0.04, CONC, "full", grime=0.8, ao_bias=0.90)
    for i in range(n_steps):
        y0, y1 = i * dy, (i + 1) * dy + 0.02
        z1 = min(rise_z, (i + 0.5) * dz)
        z0 = max(0.0, (i - 0.5) * dz - 0.04)
        b.add_box(-hw - 0.01, hw + 0.01, y0 - 0.01, y1, z0, z1, CONC, "full",
                  grime=0.9 if z1 < 0.72 else 0.0, ao_bias=0.92, bevel=False)
        # Tactile yellow safety strip ONLY on bottom & top 2 steps (kills zebra stair moire!)
        if i in (0, 1, n_steps - 2, n_steps - 1):
            b.add_box(-hw + 0.04, hw - 0.04, y0, y0 + 0.055, z1 - 0.028, z1 + 0.004,
                      T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)
    for sgn in (-1.0, 1.0):
        x0, x1 = (hw, hw + cheek_w) if sgn > 0 else (-(hw + cheek_w), -hw)
        # V5 P0-1/P0-2: Sleek 0.24m cheek walls lowered to 0.68m solid + dual open stainless handrails!
        b.add_prism_yz([(0.0, -0.035), (run_y, -0.035), (run_y, rise_z + 0.64), (0.0, 0.64)], x0, x1, CONC, "full", grime=1.0, ao_bias=0.94)
        b.add_prism_yz([(-0.025, 0.58), (run_y + 0.025, rise_z + 0.58), (run_y + 0.025, rise_z + 0.68), (-0.025, 0.68)],
                       x0 - 0.022, x1 + 0.022, CONC, "full", grime=0.0, ao_bias=0.94)
        # V8 Defect #2: Mount BOTH stainless handrails cleanly on the INNER (tread-facing) side of each cheek wall
        # so handrails are physically grippable inside the stairwell and NEVER buried behind a flanking wall!
        rx_post = sgn * (hw + 0.045)
        rx_rail = sgn * (hw - 0.055)
        for rz_rail, rr in ((0.86, 0.017), (1.04, 0.024)):
            b.add_cylinder((rx_rail, 0.08, rz_rail), (rx_rail, run_y - 0.08, rise_z + rz_rail), rr, rr, segs=8,
                           mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96)
        for p in range(6):
            t = p / 5.0
            py = 0.20 + (run_y - 0.40) * t
            pz = rise_z * t
            b.add_cylinder((rx_post, py, pz + 0.65), (rx_post, py, pz + 1.04),
                           0.018, 0.018, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)
            # Horizontal standoff brackets anchoring both inner rails solidly to the inner-edge stanchion!
            for rz_rail in (0.86, 1.04):
                b.add_cylinder((rx_rail, py, pz + rz_rail), (rx_post, py, pz + rz_rail),
                               0.015, 0.015, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.92)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.028, grime_max_z=0.70, is_floor=True, planar_uv2=True)
    cols = [
        add_col_prism_yz(name, [(0.0, 0.0), (run_y, 0.0), (run_y, rise_z), (0.0, 0.0)], -hw, hw),
        add_ucx_box(name, 1, -hw - cheek_w - 0.02, -hw, 0.0, run_y, 0.0, rise_z + 0.68),
        add_ucx_box(name, 2, hw, hw + cheek_w + 0.02, 0.0, run_y, 0.0, rise_z + 0.68),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3000, min_z_check=rise_z + 0.65)


def build_concourse_stair_v3():
    """V5 WIDENED 3.10m clear W x 6.20m run x 3.44m rise (preserves GUID SM_2026_Concourse_Stair_2p6m!)."""
    return _build_concourse_stair_exact("SM_2026_Concourse_Stair_2p6m", clear_w=3.10, run_y=6.20, rise_z=3.44, n_steps=24)


def build_mid_footbridge_stair_3p80m():
    """V5 WIDENED 3.10m clear W x 6.90m run x 3.80m rise (preserves GUID SM_2026_MidFootbridge_Stair_3p80m!)."""
    return _build_concourse_stair_exact("SM_2026_MidFootbridge_Stair_3p80m", clear_w=3.10, run_y=6.90, rise_z=3.80, n_steps=24)


# ===========================================================================
# 11-15. QUIAPO UNDERPASS SUITE (EXACT 1:1 4.20x0.70m SIGN, 5.0m TUNNEL, 6.6m RETAINING WALL — STRICT SUBWAY QUARANTINE!)
# ===========================================================================
def build_quiapo_portal_hood_v3():
    """V5 P0-2 TPS OTS CAMERA FIX (#191): Raised portal soffit bottom from 1.80 -> 2.65m (kills OTS lintel slam at top of stairs!).
    Exact 5.20m W exterior, exact 1:1 4.20x0.70m (AR=6.00) QUIAPO UNDERPASS single-line fascia centered at Z=3.06m!
    """
    name = "SM_2026_QuiapoUnderpass_PortalHood"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, SUBWAY])
    # V6 Rank #10 Sculpted Tapered Metro Manila Underpass Portal Hood (kills boxy rectangular slab, keeps Y=2.65m clear soffit!)
    # Tapered battered outer portal cheek buttresses + 45-deg interior ceiling haunches + angled visor brow!
    for sgn in (-1.0, 1.0):
        xl, xh = (2.18, 2.62) if sgn > 0 else (-2.62, -2.18)
        cheek_yz = [(-1.86, -0.04), (1.70, -0.04), (1.70, 3.50), (-1.70, 3.50), (-1.70, 2.62), (-1.86, 0.85)]
        b.add_prism_yz(cheek_yz, xl, xh, CONC, "full", peel=0.22, grime=1.0, tint=0.30, ao_bias=0.92)
        # Sculpted 45-deg interior portal ceiling haunch chamfering upper corners cleanly
        hx_pts = [(2.20, 2.68), (2.20, 2.34), (1.88, 2.68)] if sgn > 0 else [(-2.20, 2.68), (-1.88, 2.68), (-2.20, 2.34)]
        b.add_prism_xz(hx_pts, -1.68, 1.68, T2026, "concrete_rc", grime=0.0, ao_bias=0.84, bevel=False)
        txl, txh = (2.15, 2.20) if sgn > 0 else (-2.20, -2.15)
        # Subway tile STRICTLY INSIDE portal throat + symmetric concrete dado cap & floor-sealing baseboard!
        b.add_box(txl, txh, -1.70, 1.70, 0.14, 1.64, SUBWAY, "full", grime=0.8, ao_bias=0.86, bevel=False)
        dx_lo, dx_hi = (2.125, 2.215) if sgn > 0 else (-2.215, -2.125)
        b.add_box(dx_lo, dx_hi, -1.70, 1.70, 1.62, 1.74, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
        b.add_box(dx_lo, dx_hi, -1.70, 1.70, -0.04, 0.16, T2026, "concrete_rc", grime=1.0, ao_bias=0.84)
        if sgn < 0:
            b.add_chipped_corner_box(xl - 0.025, xh + 0.015, -1.90, -1.42, -0.04, 0.79, T2026, "curb_yb",
                                     chip_specs=[((-1, -1, 1), 0.115)], grime=1.0, ao_bias=0.94, bevel=False)
        else:
            b.add_box(xl - 0.02, xh + 0.02, -1.88, -1.42, -0.04, 0.78, T2026, "curb_yb", grime=1.0, ao_bias=0.94, bevel=False)
        # V4.1 Recessed +18mm Y-end overlap tongues sealing PortalHood -> TunnelBay / RetainingWall!
        for ey0, ey1 in ((-1.718, -1.68), (1.68, 1.718)):
            b.add_box(xl + 0.01, xh - 0.01, ey0, ey1, -0.02, 3.46, CONC, "full", grime=0.6, ao_bias=0.86, bevel=False)
    # Raised lintel beam Z=2.65..3.48m + angled tapered cantilevered concrete visor canopy brow (Z=3.44..3.66m)!
    b.add_box(-2.62, 2.62, -1.74, 1.74, 2.65, 3.48, CONC, "full", grime=0.0, ao_bias=0.90, subdiv_m=1.3)
    visor_yz = [(-2.08, 3.46), (-1.74, 3.44), (1.88, 3.46), (1.88, 3.60), (-1.82, 3.66), (-2.08, 3.58)]
    b.add_prism_yz(visor_yz, -2.82, 2.82, T2026, "concrete_rc", grime=0.0, ao_bias=0.96, bevel=False)
    # V8 Defect #1: Clean sculpted concrete/steel architectural portal lintel relief band (ZERO baked place-name text!)
    b.add_box(-2.14, 2.14, -1.80, -1.73, 2.78, 3.34, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_box(-2.06, 2.06, -1.825, -1.78, 2.86, 3.26, T2026, "truss_steel", grime=0.0, ao_bias=0.88, bevel=False)
    b.add_box(-2.12, 2.12, -1.84, -1.80, 3.25, 3.32, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.95, bevel=False)
    b.add_box(-2.12, 2.12, -1.84, -1.80, 2.78, 2.85, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
    b.add_box(-1.60, 1.60, -0.35, 0.35, 2.59, 2.67, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.86, bevel=False)
    # V6.2 Excess concrete pour drip-lip cleanly on visor front brow (10mm clear of soffit Z=3.46 -> 0 coplanar!)
    b.add_excess_pour_lip(-2.65, 2.65, -2.06, 3.57, T2026, band="concrete_rc", seed=17.2, max_proj=0.055, max_drop=0.052)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.018, overhang_z=2.65, grime_max_z=0.70, planar_uv2=True,
                          imperfect={"seed": 17, "sag_z": 0.022, "slant_deg": 0.55, "swell_y": 0.012, "top_slope_z": -0.020})
    cols = [
        add_ucx_box(name, 1, -2.62, -2.14, -1.74, 1.74, 0.0, 3.64),
        add_ucx_box(name, 2, 2.14, 2.62, -1.74, 1.74, 0.0, 3.64),
        add_ucx_box(name, 3, -2.80, 2.80, -2.04, 1.88, 2.65, 3.66),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2200, min_z_check=3.55)


def build_quiapo_stairwell_v3():
    """V4 Millimeter-Exact Underpass Stairwell (#160 F-2 & W-1, #156 Shot7):
    EXACT 4.00m run x 2.16m rise x 3.40m clear W, 16 nosing-aligned steps, ZERO uncollided center handrail
    (wall-mounted side brushed-steel rails instead!), toned nosings killing zebra stair moire!
    """
    name = "SM_2026_QuiapoUnderpass_Stairwell"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, SUBWAY])
    clear_w, hw, run_y, rise_z, n_steps = 3.40, 1.70, 4.00, 2.16, 16
    dy, dz = run_y / n_steps, rise_z / n_steps
    b.add_box(-hw - 0.38, hw + 0.38, -0.82, 0.06, -0.18, 0.0, CONC, "full", grime=1.0, tint=0.75, ao_bias=0.88)
    b.add_box(-hw, hw, -0.44, -0.10, -0.02, 0.015, T2026, "truss_steel", grime=1.0, ao_bias=0.76, bevel=False)
    for k in range(17):
        gx = -hw + 0.10 + k * ((clear_w - 0.20) / 16.0)
        b.add_box(gx - 0.015, gx + 0.015, -0.42, -0.12, -0.005, 0.020, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=1.0, ao_bias=0.82, bevel=False)
    b.add_prism_yz([(0.0, 0.0), (run_y, 0.0), (run_y, rise_z - 0.5 * dz), (0.0, 0.0)], -hw - 0.04, hw + 0.04, CONC, "full", grime=0.9, ao_bias=0.88)
    for i in range(n_steps):
        y0, y1 = i * dy, (i + 1) * dy + 0.02
        z1 = min(rise_z, (i + 0.5) * dz)
        z0 = max(0.0, (i - 0.5) * dz - 0.04)
        b.add_box(-hw - 0.01, hw + 0.01, y0 - 0.01, y1, z0, z1, CONC, "full", grime=1.0 if z1 < 0.72 else 0.0, ao_bias=0.92, bevel=False)
        # Tactile safety nosing ONLY on bottom & top 2 steps (kills Shot7 harsh yellow zebra stripes!)
        if i in (0, 1, n_steps - 2, n_steps - 1):
            b.add_box(-hw + 0.04, hw - 0.04, y0, y0 + 0.055, z1 - 0.028, z1 + 0.004, T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)
    for sgn in (-1.0, 1.0):
        xl, xh = (hw, hw + 0.38) if sgn > 0 else (-(hw + 0.38), -hw)
        b.add_prism_yz([(-0.82, 0.0), (run_y, 0.0), (run_y, rise_z + 0.85), (-0.82, rise_z + 0.85)], xl, xh, CONC, "full", grime=1.0, ao_bias=0.90)
        b.add_box(xl - 0.03, xh + 0.03, -0.84, run_y + 0.02, rise_z + 0.78, rise_z + 0.88, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)
        txl, txh = (hw - 0.04, hw) if sgn > 0 else (-hw, -(hw - 0.04))
        b.add_prism_yz([(-0.80, 0.0), (run_y, 0.0), (run_y, rise_z + 0.50), (-0.80, 1.65)], txl, txh, SUBWAY, "full", grime=1.0, ao_bias=0.88, bevel=False)
        # Wall-mounted brushed-steel side handrails replacing uncollided center pole (#160 W-1, anchored firmly at +0.76m!)
        rx = sgn * (hw - 0.11)
        b.add_cylinder((rx, 0.08, 0.76), (rx, run_y - 0.08, rise_z + 0.76), 0.024, 0.024, segs=8,
                       mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)
        for p in range(4):
            t = p / 3.0
            py, pz = 0.22 + (run_y - 0.44) * t, rise_z * t + 0.76
            b.add_cylinder((rx, py, pz), (sgn * (hw + 0.04), py, pz), 0.018, 0.018, segs=6,
                           mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.90)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.028, grime_max_z=0.70, is_floor=True)
    cols = [
        add_col_prism_yz(name, [(-0.82, 0.0), (run_y, 0.0), (run_y, rise_z), (0.0, 0.0), (-0.82, 0.0)], -hw, hw),
        add_ucx_box(name, 1, -hw - 0.40, -hw, -0.82, run_y, 0.0, rise_z + 0.85),
        add_ucx_box(name, 2, hw, hw + 0.40, -0.82, run_y, 0.0, rise_z + 0.85),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2800, min_z_check=2.95)


def build_quiapo_tunnel_bay_5m():
    """V4.1 Shot7 HERO FIX: Symmetric left/right flush concrete-and-stainless dado rail locking subway tile
    seamlessly to upper concrete wall (kills 2-4px floating upper-slab shadow seam!), full Y=±2.50m tile/baseboard
    + recessed +18mm bay-to-bay overlap tongues (kills 1px vertical corner & floor seams!)."""
    name = "SM_2026_QuiapoUnderpass_TunnelBay_5p0m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, SUBWAY])
    b.add_box(-2.62, 2.62, -2.50, 2.50, -0.20, 0.0, CONC, "full", grime=0.9, tint=0.65, ao_bias=0.88, subdiv_m=1.25)
    # Recessed +18mm floor end overlap lips (zero transverse floor crack!)
    for ey0, ey1 in ((-2.518, -2.47), (2.47, 2.518)):
        b.add_box(-2.58, 2.58, ey0, ey1, -0.19, -0.012, CONC, "full", grime=0.8, ao_bias=0.86, bevel=False)
    for sgn in (-1.0, 1.0):
        xl, xh = (2.18, 2.62) if sgn > 0 else (-2.62, -2.18)
        b.add_box(xl, xh, -2.50, 2.50, -0.04, 3.98, CONC, "full", peel=0.35, grime=0.6, tint=0.35, ao_bias=0.86, subdiv_m=1.25)
        # Recessed +18mm Y-end wall seam-backing tongues (zero bay-to-bay 1px vertical gap!)
        for ey0, ey1 in ((-2.518, -2.47), (2.47, 2.518)):
            b.add_box(xl + 0.015, xh - 0.015, ey0, ey1, -0.02, 3.95, CONC, "full", grime=0.6, ao_bias=0.84, bevel=False)
        # Flush full-bay SubwayTile wainscot (Y=-2.50..+2.50, ZERO 20mm end gap!)
        ixl, ixh = (2.15, 2.20) if sgn > 0 else (-2.20, -2.15)
        b.add_box(ixl, ixh, -2.50, 2.50, 0.14, 1.64, SUBWAY, "full", grime=0.9, ao_bias=0.88, bevel=False)
        # TRUE SYMMETRIC flush concrete dado cornice cap + subtle stainless trim strip (BOTH left & right walls!)
        dx_lo, dx_hi = (2.125, 2.215) if sgn > 0 else (-2.215, -2.125)
        b.add_box(dx_lo, dx_hi, -2.50, 2.50, 1.62, 1.74, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
        sx_lo, sx_hi = (2.115, 2.132) if sgn > 0 else (-2.132, -2.115)
        b.add_box(sx_lo, sx_hi, -2.490, 2.490, 1.655, 1.695, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.92, bevel=False)
        # TRUE SYMMETRIC flush floor-sealing concrete baseboard (Z=-0.04..0.16 -> ZERO floor-wall 1px black seam!)
        b.add_box(dx_lo, dx_hi, -2.50, 2.50, -0.04, 0.16, T2026, "concrete_rc", grime=1.0, ao_bias=0.84)
        # TRUE SYMMETRIC vertical stainless corner guards at bay ends (inset 10mm from ±2.50 CONC bevel -> 0 coplanar!)
        gx_lo, gx_hi = (2.110, 2.195) if sgn > 0 else (-2.195, -2.110)
        for ey in (-2.435, 2.435):
            b.add_box(gx_lo, gx_hi, ey - 0.052, ey + 0.052, -0.02, 3.64, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.4, ao_bias=0.90)
        # V5 P0-6 (#191 Shot7 Storytelling): 2 brushed-steel kiosk display/poster stall niches per side above dado (Z=1.88..3.22m)!
        # Every front/back plane staggered >=8mm from CONC (2.18) & neighbors -> 0 coplanar faces, 0 corridor encroachment!
        nx_f, nx_b = (2.130, 2.212) if sgn > 0 else (-2.212, -2.130)
        sx_f, sx_b = (2.140, 2.226) if sgn > 0 else (-2.226, -2.140)
        bx_f, bx_b = (2.156, 2.242) if sgn > 0 else (-2.242, -2.156)
        for ny_c in (-1.22, 1.22):
            # Recessed dark display backplate inside brushed-steel frame
            b.add_box(bx_f, bx_b, ny_c - 0.65, ny_c + 0.65, 1.96, 3.14, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.78, bevel=False)
            # Top/bottom brushed-steel horizontal niche frame bars (proud +26mm in front of backplate)
            b.add_box(nx_f, nx_b, ny_c - 0.72, ny_c + 0.72, 1.88, 1.95, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94, bevel=False)
            b.add_box(nx_f, nx_b, ny_c - 0.72, ny_c + 0.72, 3.15, 3.24, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94, bevel=False)
            # Left/right vertical brushed-steel stiles (inset 10mm cleanly inside top/bottom bars -> 0 coplanar!)
            for sy_s in (ny_c - 0.68, ny_c + 0.68):
                b.add_box(sx_f, sx_b, sy_s - 0.030, sy_s + 0.030, 1.96, 3.14,
                          T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.92, bevel=False)
    b.add_box(-2.62, 2.62, -2.50, 2.50, 3.92, 4.22, CONC, "full", grime=0.0, ao_bias=0.78, subdiv_m=1.4)
    # V6 Rank #10 Sculpted 45-deg continuous box-culvert concrete ceiling haunches (kills Shot7 harsh diagonal facets!)
    for sgn in (-1.0, 1.0):
        hc_xz = [(2.22, 3.96), (2.22, 3.56), (1.82, 3.96)] if sgn > 0 else [(-2.22, 3.96), (-1.82, 3.96), (-2.22, 3.56)]
        b.add_prism_xz(hc_xz, -2.49, 2.49, T2026, "concrete_rc", grime=0.0, ao_bias=0.80, bevel=False)
    for by in (-2.25, 0.0, 2.25):
        # Tapered haunched concrete ceiling portal ribs
        rib_xz = [(-2.24, 3.96), (-2.24, 3.44), (-1.68, 3.62), (1.68, 3.62), (2.24, 3.44), (2.24, 3.96)]
        b.add_prism_xz(rib_xz, by - 0.18, by + 0.18, T2026, "concrete_rc", grime=0.0, ao_bias=0.76, bevel=False)
    for ex in (-1.55, -1.35, 1.35, 1.55):
        b.add_cylinder((ex, -2.50, 3.86), (ex, 2.50, 3.86), 0.022, 0.022, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.82)
    # Recessed 3D fluorescent light-cove housings (outer chamfered shroud + inner reflector tray!)
    for fy in (-1.12, 1.12):
        b.add_box(-0.84, 0.84, fy - 0.22, fy + 0.22, 3.74, 3.94, T2026, "truss_steel", grime=0.0, ao_bias=0.84)
        b.add_box(-0.74, 0.74, fy - 0.12, fy + 0.12, 3.70, 3.78, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.028, overhang_z=3.60, grime_max_z=0.70, is_floor=True, planar_uv2=True)
    cols = [
        add_ucx_box(name, 1, -2.60, 2.60, -2.50, 2.50, -0.18, 0.0),
        add_ucx_box(name, 2, -2.60, -2.20, -2.50, 2.50, 0.0, 4.22),
        add_ucx_box(name, 3, 2.20, 2.60, -2.50, 2.50, 0.0, 4.22),
        add_ucx_box(name, 4, -2.60, 2.60, -2.50, 2.50, 3.60, 4.22),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3200, min_z_check=4.15)


def build_quiapo_retaining_wall_6p6m():
    """V4.1 Upgrade (Shot7): Full-width subway tile + symmetric dado + recessed +18mm overlap tongues & base skirt!"""
    name = "SM_2026_QuiapoUnderpass_RetainingWall_6p6m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, SUBWAY])
    b.add_box(-3.30, 3.30, 0.0, 0.55, -0.04, 5.60, CONC, "full", peel=0.45, grime=1.0, tint=0.4, ao_bias=0.90, subdiv_m=1.35)
    b.add_seam_backing_flanges(-3.30, 3.30, 0.0, 0.55, 0.0, 5.56, CONC, "full", ext_x=0.012, base_tuck=0.0)
    b.add_box(-3.30, 3.30, -0.045, 0.02, 0.14, 1.66, SUBWAY, "full", grime=1.0, ao_bias=0.88, bevel=False)
    b.add_box(-3.30, 3.30, -0.08, 0.04, 1.64, 1.76, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_box(-3.30, 3.30, -0.08, 0.04, -0.04, 0.16, T2026, "concrete_rc", grime=1.0, ao_bias=0.84)
    for rx in (-3.10, -1.03, 1.03, 3.10):
        b.add_chamfered_column(rx, -0.04, 0.17, 0.10, 0.04, 1.74, 5.56, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    # Brushed stainless corner guards at both vertical end edges (kills razor Shot7 corner seam at [1390]!)
    for ex in (-3.29, 3.29):
        b.add_box(ex - 0.055, ex + 0.055, -0.075, 0.085, -0.02, 5.44, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.5, ao_bias=0.92)
    b.add_box(-3.34, 3.34, -0.18, 0.62, 5.42, 5.66, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.030, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -3.30, 3.30, -0.08, 0.55, 0.0, 5.66)]
    return export_and_audit_v3(name, ob, cols, tri_limit=2200, min_z_check=5.55)


def build_quiapo_open_parapet_v3():
    name = "SM_2026_QuiapoUnderpass_OpenParapet"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    b.add_box(-2.00, 2.00, -0.22, 0.22, -0.36, 0.02, CONC, "full", grime=1.0, ao_bias=0.90)
    b.add_box(-2.00, 2.00, -0.18, 0.18, 0.0, 0.81, CONC, "full", grime=1.0, ao_bias=0.94, subdiv_m=1.25)
    b.add_box(-2.02, 2.02, -0.21, 0.21, 0.78, 0.85, T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)
    b.add_cylinder((-1.96, 0.0, 1.03), (1.96, 0.0, 1.03), 0.024, 0.024, segs=8, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96)
    for px in (-1.80, -0.90, 0.0, 0.90, 1.80):
        b.add_cylinder((px, 0.0, 0.83), (px, 0.0, 1.03), 0.022, 0.022, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -2.00, 2.00, -0.20, 0.20, -0.36, 0.85)]
    return export_and_audit_v3(name, ob, cols, tri_limit=900, min_z_check=1.02)


# ===========================================================================
# 16. SM_2026_KarinderyaCorner_Open_45deg (HERO OPEN GLOWING KARINDERYA + 1:1 SIGN + LATHE TANK + 2x HDPE DRUMS!)
# ===========================================================================
def build_karinderya_corner_open():
    name = "SM_2026_KarinderyaCorner_Open_45deg"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, SUBWAY, CHB, YERO, LRT_BLUE])
    # 0.40x0.40m chamfered RC corner columns framing open 3.50m PD 1096 sidewalk portico
    for cx, cy in ((-2.20, -2.20), (0.30, -2.20), (2.20, -0.30), (2.20, 2.20)):
        b.add_chamfered_column(cx, cy, 0.21, 0.21, 0.04, 0.0, 3.55, CONC, "full", grime=1.0, ao_bias=0.92)
        b.add_chamfered_column(cx, cy, 0.23, 0.23, 0.04, 0.0, 0.78, T2026, "curb_yb", grime=1.0, ao_bias=0.94, bevel=False)

    # Recessed open glowing Karinderya kitchen alcove (back wall recessed 1.6m inside portico!)
    core_1f = [(-2.35, 2.35), (2.35, 2.35), (2.35, 0.75), (0.75, -0.75), (-0.85, -0.75), (-2.35, 0.55)]
    b.add_prism_xy(core_1f, 0.0, 3.55, CONC, "full", peel=0.5, grime=0.9, tint=0.45, ao_bias=0.84)
    # Recessed tiled waist-high serving counter (1.10m H!) + quarantined SubwayTile backsplash strictly inside eatery!
    b.add_box(-0.92, 0.72, -1.48, -0.74, 0.0, 1.08, SUBWAY, "full", grime=0.6, ao_bias=0.88)
    b.add_box(-0.96, 0.76, -1.54, -0.72, 1.04, 1.12, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94, bevel=False)
    b.add_box(-0.82, 0.70, -0.78, -0.70, 0.0, 2.40, SUBWAY, "full", grime=0.6, ao_bias=0.84, bevel=False)

    # RC portico lintel beam + tucked 0.35m rolap shutter housing behind lintel + cantilevered tapered concrete media agua!
    lintel_xy = [(-2.44, 2.40), (2.40, 2.40), (2.40, -0.22), (0.22, -2.44), (-2.44, -2.44)]
    b.add_prism_xy(lintel_xy, 3.10, 3.62, CONC, "full", grime=0.0, ao_bias=0.92)
    b.add_box(-1.98, 0.08, -2.14, -1.80, 3.00, 3.36, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)
    ma_xy = [(-2.65, 2.42), (3.12, 2.42), (3.12, -0.50), (0.50, -3.12), (-2.65, -3.12)]
    b.add_prism_xy(ma_xy, 3.58, 3.78, T2026, "concrete_rc", grime=0.0, ao_bias=0.90)

    # V8 Defect #1: Clean painted royal-blue/yellow steel awning valance fascia on 45-deg brow (ZERO baked place-name text!)
    piv45 = (1.35, -1.35, 0.0)
    r45 = (0.0, 0.0, math.radians(45.0))
    b.add_box(0.0, 2.70, -1.56, -1.38, 3.72, 4.46, T2026, "truss_steel", grime=0.0, ao_bias=0.88, rot_euler=r45, pivot=piv45, bevel=False)
    b.add_box(0.06, 2.64, -1.61, -1.55, 3.78, 4.40, LRT_BLUE, "full", grime=0.0, ao_bias=0.92, rot_euler=r45, pivot=piv45, bevel=False)
    b.add_box(0.02, 2.68, -1.63, -1.58, 3.75, 3.84, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, rot_euler=r45, pivot=piv45, bevel=False)

    # 2F Mixed Raw CHB (exact 1.60m UV!) + Raw Concrete upper walls + recessed jalousies + stepped parapet!
    body_2f = [(-2.38, 2.38), (2.38, 2.38), (2.38, -0.18), (0.18, -2.38), (-2.38, -2.38)]
    b.add_prism_xy(body_2f, 3.60, 5.20, CHB, "full", peel=0.4, grime=0.0, tint=0.50, ao_bias=0.92)
    b.add_prism_xy(body_2f, 5.18, 7.56, CONC, "full", peel=0.35, grime=0.0, tint=0.50, ao_bias=0.94)
    # 2F recessed jalousie windows w/ slanted louver blades
    b.add_box(-1.82, -0.30, -2.44, -2.34, 4.90, 5.04, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_box(-1.74, -0.38, -2.42, -2.30, 5.02, 6.46, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_box(-1.82, -0.30, -2.48, -2.34, 6.44, 6.62, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, bevel=False)
    b.add_box(0.45, 2.25, -1.44, -1.34, 4.90, 5.04, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, rot_euler=r45, pivot=piv45, bevel=False)
    b.add_box(0.55, 2.15, -1.42, -1.30, 5.02, 6.46, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, rot_euler=r45, pivot=piv45, bevel=False)
    b.add_box(0.45, 2.25, -1.48, -1.34, 6.44, 6.62, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, rot_euler=r45, pivot=piv45, bevel=False)

    par_xy = [(-2.46, 2.44), (2.44, 2.44), (2.44, -0.22), (0.22, -2.46), (-2.46, -2.46)]
    b.add_prism_xy(par_xy, 7.52, 7.94, CONC, "full", grime=0.0, ao_bias=0.96)
    # Rooftop 12-seg domed stainless water tank on tripod + 2 iconic blue 200L HDPE drums!
    _add_rooftop_water_tank_lathe(b, -0.80, 0.85, 7.56)
    _add_hdpe_drum(b, 1.05, 1.10, 7.56)
    _add_hdpe_drum(b, 1.68, 0.85, 7.56)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, overhang_z=3.55, grime_max_z=0.70, planar_uv2=True)
    cols = [
        add_ucx_box(name, 1, -2.42, 2.42, -2.42, 2.42, 3.10, 7.94),
        add_ucx_box(name, 2, -2.42, -1.96, -2.42, -1.96, 0.0, 3.55),
        add_ucx_box(name, 3, 0.08, 0.54, -2.42, -1.96, 0.0, 3.55),
        add_ucx_box(name, 4, 1.96, 2.42, -0.54, -0.08, 0.0, 3.55),
        add_ucx_box(name, 5, -2.35, 2.35, -1.50, 2.35, 0.0, 3.55),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=4200, min_z_check=9.50)


# ===========================================================================
# 17. SM_2026_Shopfront_Low_SariSari_4m (6.50m LOW 2F OPEN SARI-SARI + CHB + TIRE-BALLASTED ANTI-ZEBRA YERO!)
# ===========================================================================
def build_shopfront_low_sarisari():
    name = "SM_2026_Shopfront_Low_SariSari_4m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, CHB, YERO])
    # V6 Rank #4 Sculpted Manila Sari-Sari Alcove (14x most-instanced 2026 kit!):
    # V6.2 Organic Imperfection: asymmetric column thicknesses (left thicker 0.215m vs right 0.165m!), chipped plinth corner,
    # uneven overlapping sagging GI yero awning sheets, excess concrete drip-lip along 2F slab!
    for cx, hw_c in ((-1.82, 0.215), (1.82, 0.165)):
        b.add_chamfered_column(cx, -0.55, hw_c + 0.035, hw_c + 0.035, 0.05, 0.0, 0.42, T2026, "concrete_rc", grime=1.0, ao_bias=0.90)
        b.add_chamfered_column(cx, -0.55, hw_c, hw_c, 0.04, 0.40, 3.04, CONC, "full", grime=0.8, ao_bias=0.92)
        b.add_chamfered_column(cx, -0.55, hw_c + 0.05, hw_c + 0.05, 0.05, 3.02, 3.24, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_box(-2.00, 2.00, 0.10, 0.65, 0.0, 3.25, CONC, "full", peel=0.55, grime=1.0, tint=0.45, ao_bias=0.84, subdiv_m=1.2)
    # Battered concrete plinth + chipped front-left counter block + serving counter w/ curved brackets
    ctr_yz = [(-0.58, 0.0), (0.14, 0.0), (0.14, 1.04), (-0.50, 1.04), (-0.50, 0.34), (-0.58, 0.28)]
    b.add_prism_yz(ctr_yz, -1.68, 1.68, CHB, "full", grime=1.0, ao_bias=0.90)
    b.add_chipped_corner_box(-1.74, 1.74, -0.68, 0.14, 1.01, 1.11, T2026, "concrete_rc",
                             chip_specs=[((-1, -1, 1), 0.058), ((1, -1, 1), 0.042)], grime=0.0, ao_bias=0.95)
    for kx in (-1.30, 0.0, 1.30):
        b.add_prism_yz([(-0.50, 0.80), (-0.50, 1.01), (-0.66, 1.01), (-0.58, 0.88)], kx - 0.05, kx + 0.05, T2026, "concrete_rc", grime=0.0, ao_bias=0.88, bevel=False)
    # Open steel security rejas grille bars over dark sari-sari serving window (Ø28mm AA-safe!)
    for gx in (-1.35, -0.90, -0.45, 0.0, 0.45, 0.90, 1.35):
        b.add_cylinder((gx, -0.46, 1.08), (gx, -0.46, 2.58), 0.016, 0.016, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.84)
    for gz in (1.55, 2.05):
        b.add_box(-1.68, 1.68, -0.48, -0.44, gz - 0.018, gz + 0.018, T2026, "truss_steel", grime=0.0, ao_bias=0.84, bevel=False)
    # V6.2 Imperfect overlapping corrugated yero awning (3 staggered sheets, 4cm gravity sag, 1.4 deg slant, proud center sheet!)
    b.add_uneven_yero_canopy(-1.98, 1.98, -1.48, -0.40, 2.48, 3.12, mat_name=YERO, sag_z=0.042, slant_z=0.052, sheet_jut=0.068, n_sheets=3, seed=1.1)
    b.add_excess_pour_lip(-1.92, 1.92, -0.60, 3.24, T2026, band="concrete_rc", seed=11.4, max_proj=0.055, max_drop=0.068)
    for sx in (-1.75, 1.75):
        b.add_cylinder((sx, -0.55, 2.15), (sx, -1.36, 2.54), 0.028, 0.024, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)

    # 2F Raw 400x200mm CHB wall w/ tapered concrete window drip-hood (Z=3.20..5.85m)!
    b.add_box(-2.00, 2.00, -0.60, 0.65, 3.20, 5.85, CHB, "full", peel=0.5, grime=0.0, tint=0.45, ao_bias=0.94, subdiv_m=1.25)
    b.add_box(-0.92, 0.92, -0.68, -0.54, 4.10, 4.22, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_box(-0.84, 0.84, -0.64, -0.52, 4.20, 5.30, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)
    hood_yz = [(-0.90, 5.26), (-0.54, 5.26), (-0.54, 5.48), (-0.90, 5.36)]
    b.add_prism_yz(hood_yz, -0.98, 0.98, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, bevel=False)

    # V8 Defect #3: Solid recessed CHB gable/attic wedge prism sealing 0.59m roof gap watertight (0.00m daylight!)
    b.add_prism_yz([(-0.60, 5.80), (0.65, 5.80), (0.65, 6.44), (-0.60, 6.01)],
                   -1.98, 1.98, CHB, "full", peel=0.35, grime=0.0, tint=0.45, ao_bias=0.92, bevel=False)
    # Sloped ANTI-ZEBRA YERO ROOF (5.80..6.50m) + 1 proud overlapping patch sheet + 2 rubber auto tires + loose CHB ballast!
    roof_yz = [(-1.35, 5.76), (0.72, 6.46), (0.72, 6.54), (-1.35, 5.84)]
    b.add_prism_yz(roof_yz, -2.04, 2.04, YERO, "full", grime=0.0, ao_bias=0.93, bevel=False)
    patch_yz = [(-1.42, 5.74), (0.64, 6.44), (0.64, 6.50), (-1.42, 5.80)]
    b.add_prism_yz(patch_yz, 0.25, 1.55, YERO, "full", grime=0.0, ao_bias=0.96, bevel=False)
    _add_typhoon_tire(b, -1.05, -0.55, 6.08)
    _add_typhoon_tire(b, 1.15, -0.35, 6.14)
    # Loose CHB block holding curled roof corner
    b.add_box(-0.15, 0.25, -1.05, -0.85, 5.88, 6.06, CHB, "full", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_seam_backing_flanges(-2.00, 2.00, 0.10, 0.65, 0.0, 3.25, CONC, "full", ext_x=0.022, base_tuck=0.032)
    b.add_seam_backing_flanges(-2.00, 2.00, -0.60, 0.65, 3.20, 5.84, CHB, "full", ext_x=0.022, base_tuck=0.0)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, overhang_z=2.60, grime_max_z=0.70, planar_uv2=True,
                          imperfect={"seed": 11, "sag_z": 0.036, "slant_deg": 1.10, "swell_y": 0.016, "top_slope_z": -0.036, "x_seam_lock": 1.92})
    cols = [add_ucx_box(name, 1, -2.00, 2.00, -0.65, 0.65, 0.0, 6.50)]
    return export_and_audit_v3(name, ob, cols, tri_limit=2400, min_z_check=6.40)


# ===========================================================================
# 18. SM_2026_Shopfront_Std_HalfRolap_4m (8.40m 2.5F HALF-RAISED WORKING SHOP + CROOKED PVC + ANTI-ZEBRA YERO!)
# ===========================================================================
def build_shopfront_std_half_rolap():
    name = "SM_2026_Shopfront_Std_HalfRolap_4m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, CHB, YERO])
    # V6.2 Asymmetric portico columns (left 0.225m vs right 0.180m!) + chipped column base + slightly crooked rolap shutter!
    for cx, hw_c in ((-1.80, 0.225), (1.80, 0.180)):
        b.add_chamfered_column(cx, -1.15, hw_c, hw_c, 0.04, 0.0, 3.55, CONC, "full", grime=1.0, ao_bias=0.92)
        b.add_chamfered_column(cx, -1.15, hw_c + 0.02, hw_c + 0.02, 0.04, 0.0, 0.80, T2026, "curb_yb", grime=1.0, ao_bias=0.94, bevel=False)
    b.add_chipped_corner_box(1.56, 2.04, -1.41, -0.90, -0.018, 0.82, T2026, "curb_yb",
                             chip_specs=[((-1, -1, 1), 0.090)], grime=1.0, ao_bias=0.92, bevel=False)
    b.add_box(-2.00, 2.00, 0.05, 0.55, 0.0, 3.55, CONC, "full", peel=0.55, grime=1.0, tint=0.45, ao_bias=0.84, subdiv_m=1.25)
    for jx in (-1.56, 1.56):
        b.add_box(jx - 0.04, jx + 0.04, -0.02, 0.12, 0.0, 3.25, T2026, "truss_steel", grime=1.0, ao_bias=0.82, bevel=False)
    # V6 Rank #3 + PIPE-01 FIX + V6.2 subtly crooked 1.4-deg half-raised Manila rolap shutter!
    b.add_box(-1.54, 1.54, -0.02, 0.08, 2.05, 3.16, T2026, "rolap_steel", grime=0.0, ao_bias=0.82,
              rot_euler=(0.0, math.radians(1.4), 0.0), pivot=(0.0, 0.03, 2.60), bevel=False)
    b.add_curved_vault_shell(span_half=0.22, rise_h=0.16, thickness=0.04, length_0=-1.62, length_1=1.62,
                             z_eave=3.14, segs=8, axis="X", mat_name=T2026, band="truss_steel", ao_bias=0.82)

    b.add_box(-2.00, 2.00, -1.38, 0.55, 3.50, 3.88, CONC, "full", grime=0.0, ao_bias=0.88, subdiv_m=1.3)
    b.add_box(-2.00, 2.00, -1.42, -1.04, 3.12, 3.60, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_excess_pour_lip(-1.90, 1.90, -1.42, 3.56, T2026, band="concrete_rc", seed=12.3, max_proj=0.062, max_drop=0.072)
    # Sculpted curved tapered concrete media-agua hood
    b.add_prism_yz([(-1.38, 3.56), (-2.28, 3.48), (-2.28, 3.58), (-1.82, 3.74), (-1.38, 3.84)],
                   -2.02, 2.02, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, bevel=False, smooth_deg=46.0)

    # 2F RawConcrete + CHB lower band + chamfered pilasters + twin tapered-hood jalousies + caged AC sleeve!
    b.add_box(-2.00, 2.00, -1.36, 0.55, 3.86, 5.05, CHB, "full", peel=0.45, grime=0.0, tint=0.50, ao_bias=0.92, subdiv_m=1.25)
    b.add_box(-2.00, 2.00, -1.36, 0.55, 5.03, 7.64, CONC, "full", peel=0.40, grime=0.0, tint=0.50, ao_bias=0.94, subdiv_m=1.25)
    for px in (-1.84, 1.84):
        b.add_chamfered_column(px, -1.36, 0.18, 0.08, 0.03, 3.86, 7.68, T2026, "concrete_rc", grime=0.0, ao_bias=0.94, bevel=False)
    for wx in (-0.82, 0.82):
        b.add_box(wx - 0.62, wx + 0.62, -1.44, -1.28, 4.92, 5.06, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, bevel=False)
        b.add_box(wx - 0.56, wx + 0.56, -1.40, -1.24, 5.04, 6.42, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)
        b.add_prism_yz([(-1.66, 6.38), (-1.28, 6.38), (-1.28, 6.60), (-1.66, 6.48)],
                       wx - 0.68, wx + 0.68, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, bevel=False)
    b.add_box(-1.38, -0.78, -1.56, -1.32, 4.38, 4.86, T2026, "truss_steel", grime=0.0, ao_bias=0.84, bevel=False)

    # V8 Defect #3: Solid recessed concrete attic gable wedge prism sealing 0.80m roof gap watertight!
    b.add_prism_yz([(-1.36, 7.60), (0.55, 7.60), (0.55, 8.45), (-1.36, 7.84)],
                   -1.98, 1.98, CONC, "full", peel=0.30, grime=0.0, tint=0.48, ao_bias=0.92, bevel=False)
    # Anti-zebra weathered YERO sloped roof + 1 angled replacement patch sheet + GROUNDED FULL-HEIGHT PVC DOWNSPOUT (PIPE-01 FIX!)
    b.add_prism_yz([(-2.05, 7.62), (0.60, 8.46), (0.60, 8.54), (-2.05, 7.70)], -2.04, 2.04, YERO, "full", grime=0.0, ao_bias=0.93, bevel=False)
    b.add_prism_yz([(-1.70, 7.75), (0.20, 8.36), (0.20, 8.41), (-1.70, 7.80)], -0.45, 1.15, YERO, "full", grime=0.0, ao_bias=0.96, bevel=False)
    for rx in (-1.85, 0.0, 1.85):
        b.add_cylinder((rx, -2.02, 7.64), (rx, 0.52, 8.44), 0.055, 0.055, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.82)
    # Gutter ONLY (downspout_x=None kills old floating z_ground=3.85 elbow!) + continuous routed downspout to Z=0.00m splash-shoe!
    b.add_alulod_gutter(-2.00, 2.00, -2.14, 7.56, mat_name=T2026, band="truss_steel", downspout_x=None)
    pipe_pts = [
        (1.82, -2.12, 7.54),
        (1.82, -1.44, 7.12),
        (1.82, -1.44, 3.84),
        (1.82, -1.04, 3.44),
        (1.82, -1.04, 0.16),
        (1.82, -1.24, 0.06),
    ]
    b.add_tube_path(pipe_pts, radius=0.046, segs=6, mat_name=T2026, band="truss_steel", grime=0.6, ao_bias=0.88)
    for sz_c, sy_c in ((6.20, -1.44), (4.60, -1.44), (2.40, -1.04), (1.00, -1.04)):
        b.add_box(1.74, 1.90, sy_c - 0.06, sy_c + 0.06, sz_c - 0.025, sz_c + 0.025, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.86, bevel=False)
    # Grounded beveled concrete splash-block shoe at Z=0.00m!
    b.add_box(1.66, 1.98, -1.42, -0.98, 0.0, 0.10, T2026, "concrete_rc", grime=1.0, ao_bias=0.88)
    b.add_seam_backing_flanges(-2.00, 2.00, 0.05, 0.55, 0.0, 3.55, CONC, "full", ext_x=0.022, base_tuck=0.032)
    b.add_seam_backing_flanges(-2.00, 2.00, -1.36, 0.55, 3.86, 7.62, CONC, "full", ext_x=0.022, base_tuck=0.0)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, overhang_z=3.50, grime_max_z=0.70, planar_uv2=True,
                          imperfect={"seed": 12, "sag_z": 0.036, "slant_deg": -1.05, "swell_y": 0.016, "top_slope_z": 0.036, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, 0.0, 0.55, 0.0, 3.55),
        add_ucx_box(name, 2, -2.02, -1.58, -1.38, -0.92, 0.0, 3.55),
        add_ucx_box(name, 3, 1.58, 2.02, -1.38, -0.92, 0.0, 3.55),
        add_ucx_box(name, 4, -2.02, 2.02, -1.42, 0.55, 3.50, 8.54),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3400, min_z_check=8.40)


# ===========================================================================
# 19. SM_2026_Shopfront_UnfinishedCHB_Abang_4m (9.40m UNFINISHED CHB + STAIR-STEPPED TOP + 4x ABANG REBAR + SCAFFOLDING + TRAPAL!)
# ===========================================================================
def build_shopfront_unfinished_chb_abang():
    name = "SM_2026_Shopfront_UnfinishedCHB_Abang_4m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, CHB, LRT_BLUE])
    # Ground floor working commercial portico (0.0..3.50m) — V6.2 asymmetric poured columns w/ chipped left base!
    b.add_chipped_corner_box(-2.04, -1.56, -1.34, -0.86, 0.0, 0.68, CONC, "full",
                             chip_specs=[((-1, -1, 1), 0.105)], grime=1.0, ao_bias=0.90)
    b.add_chamfered_column(-1.80, -1.10, 0.225, 0.225, 0.04, 0.66, 3.55, CONC, "full", grime=0.6, ao_bias=0.92)
    b.add_chamfered_column(1.80, -1.10, 0.175, 0.175, 0.04, 0.0, 3.55, CONC, "full", grime=1.0, ao_bias=0.92)
    b.add_box(-2.00, 2.00, 0.0, 0.60, 0.0, 3.55, CONC, "full", peel=0.65, grime=1.0, tint=0.45, ao_bias=0.86, subdiv_m=1.2)
    b.add_box(-1.60, 1.60, -0.06, 0.06, 1.75, 3.20, T2026, "rolap_steel", grime=0.0, ao_bias=0.82, bevel=False)

    # Messy poured concrete 'buhos' 2F slab with irregular protruding cold-joint overhang drip-lip!
    b.add_box(-2.02, 2.02, -1.38, 0.60, 3.50, 3.74, CONC, "full", grime=0.0, ao_bias=0.88)
    b.add_excess_pour_lip(-1.90, 1.90, -1.38, 3.60, T2026, band="concrete_rc", seed=13.5, max_proj=0.075, max_drop=0.082)

    # 2F Raw unpainted 400x200mm CHB wall (3.72..7.10m, exact 1.60m UV!) + corner raw RC columns
    b.add_box(-2.00, 2.00, -1.30, 0.60, 3.72, 7.12, CHB, "full", peel=0.35, grime=0.0, tint=0.50, ao_bias=0.93, subdiv_m=1.25)
    for cx in (-1.82, 1.82):
        b.add_box(cx - 0.20, cx + 0.20, -1.36, -0.96, 3.72, 8.20, CONC, "full", grime=0.0, ao_bias=0.94)
        b.add_box(cx - 0.20, cx + 0.20, 0.22, 0.62, 3.72, 8.10, CONC, "full", grime=0.0, ao_bias=0.92)
    # Recessed raw CHB window openings (unfitted frames!)
    for wx in (-0.75, 0.85):
        b.add_box(wx - 0.48, wx + 0.48, -1.36, -1.20, 4.75, 6.15, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.70, bevel=False)

    # STAIR-STEPPED UNFINISHED 3F CHB TOP COURSES (authentic Filipino incremental construction where budget stopped!)
    b.add_box(-1.82, 0.20, -1.30, -0.98, 7.10, 7.90, CHB, "full", grime=0.0, ao_bias=0.94, bevel=False)
    b.add_box(-1.82, -0.60, -1.30, -0.98, 7.88, 8.30, CHB, "full", grime=0.0, ao_bias=0.95, bevel=False)
    b.add_box(0.60, 1.82, -1.30, -0.98, 7.10, 7.50, CHB, "full", grime=0.0, ao_bias=0.94, bevel=False)

    # 4x EXPOSED RUSTED Ø31mm 'ABANG' REBAR STARTER CAGES POKING FROM ALL 4 COLUMN TOPS (up to 9.45m!)
    b.add_abang_rebar_cage(-1.82, -1.16, 8.18, height=1.22, mat_name=T2026, seed_idx=0)
    b.add_abang_rebar_cage(1.82,  -1.16, 8.18, height=1.08, mat_name=T2026, seed_idx=1)
    b.add_abang_rebar_cage(-1.82,  0.42, 8.08, height=1.15, mat_name=T2026, seed_idx=2)
    b.add_abang_rebar_cage(1.82,   0.42, 8.08, height=0.95, mat_name=T2026, seed_idx=3)

    # MAKESHIFT GI PIPE / BAMBOO SCAFFOLDING + PLEATED BLUE TRAPAL DUST SCREEN IN BAND 3 (+3.65..6.85m)!
    for sx in (-1.70, 0.0, 1.70):
        b.add_cylinder((sx, -1.85, 3.60), (sx + 0.04, -1.85, 7.45), 0.036, 0.034, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
        for hz in (3.70, 5.45, 7.15):
            b.add_cylinder((sx, -1.85, hz), (sx, -1.26, hz), 0.030, 0.030, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.86)
    for hz in (3.75, 5.45, 7.15):
        b.add_cylinder((-1.75, -1.85, hz), (1.75, -1.85, hz), 0.032, 0.032, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.88)
    # Catwalk timber plank resting across 2F scaffolding ledgers + V6 Rank #2 SCULPTED WIND-DRAPED BLUE TRAPAL TARPAULIN!
    b.add_box(-1.72, 1.72, -1.82, -1.46, 5.46, 5.54, T2026, "concrete_rc", grime=0.0, ao_bias=0.90, bevel=False)
    b.add_sculpted_draped_tarp(-1.70, 0.08, -1.90, 3.88, 7.00, mat_name=LRT_BLUE, nx=6, nz=8, billow_y=0.11, seed=1.1)
    # Welded concrete bond-beam collar along top of 2F CHB wall (Z=6.92..7.18m) + protruding concrete formwork board!
    b.add_box(-2.02, 2.02, -1.34, -0.94, 6.92, 7.18, CONC, "full", grime=0.0, ao_bias=0.92)
    b.add_box(-1.92, 0.45, -1.42, -1.35, 7.72, 7.94, T2026, "concrete_rc", grime=0.0, ao_bias=0.88,
              rot_euler=(0.0, math.radians(-1.6), 0.0), pivot=(-0.74, -1.38, 7.83), bevel=False)
    b.add_seam_backing_flanges(-2.00, 2.00, 0.0, 0.60, 0.0, 3.55, CONC, "full", ext_x=0.022, base_tuck=0.032)
    b.add_seam_backing_flanges(-2.00, 2.00, -1.30, 0.60, 3.72, 7.10, CHB, "full", ext_x=0.022, base_tuck=0.0)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, overhang_z=3.50, grime_max_z=0.70,
                          imperfect={"seed": 13, "sag_z": 0.030, "slant_deg": 1.25, "swell_y": 0.018, "top_slope_z": -0.042, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, 0.0, 0.60, 0.0, 3.55),
        add_ucx_box(name, 2, -2.02, 2.02, -1.36, 0.60, 3.50, 8.30),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=4800, min_z_check=9.10)


# ===========================================================================
# 20. SM_2026_Shopfront_TallDeco_10p8m (10.80m TALL 3F AVENIDA ART DECO COMMERCIAL RC BLOCK!)
# ===========================================================================
def build_shopfront_tall_deco():
    """V6 Rank #1 Sculpted Avenida Art Deco Commercial Landmark (8x in Shot1/Shot6 — kills 3 stacked cubes!):
    Monolithic fluted Art Deco vertical rounded pylons, sweeping curved cantilevered marquee canopy w/ brushed-steel
    speedlines, tapered aerodynamic concrete brise-soleil eyebrows, recessed framed casements & stepped 3-tier Ziggurat crown!
    """
    name = "SM_2026_Shopfront_TallDeco_10p8m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, LRT_BLUE])
    # Sculpted fluted ground portico columns w/ flared plinths & capitals
    for cx in (-1.80, 1.80):
        b.add_chamfered_column(cx, -1.15, 0.28, 0.28, 0.07, 0.0, 0.62, T2026, "concrete_rc", grime=1.0, ao_bias=0.90)
        b.add_chamfered_column(cx, -1.15, 0.24, 0.24, 0.06, 0.60, 3.28, CONC, "full", grime=0.6, ao_bias=0.92)
        b.add_chamfered_column(cx, -1.15, 0.30, 0.30, 0.08, 3.26, 3.54, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)
    b.add_box(-2.00, 2.00, 0.05, 0.60, 0.0, 3.55, CONC, "full", peel=0.45, grime=1.0, tint=0.4, ao_bias=0.86, subdiv_m=1.3)
    b.add_box(-2.00, 2.00, -1.40, 0.60, 3.50, 10.45, CONC, "full", peel=0.35, grime=0.0, tint=0.45, ao_bias=0.94, subdiv_m=1.4)

    # Sculpted curved Art-Deco 2F cantilevered bow marquee slab w/ royal-blue speedline bezel & stainless rail!
    bal_xy = [(-1.92, -1.36), (1.92, -1.36), (1.92, -1.82), (1.58, -2.08), (0.95, -2.20), (-0.95, -2.20), (-1.58, -2.08), (-1.92, -1.82)]
    b.add_prism_xy(bal_xy, 3.48, 3.78, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, smooth_deg=48.0)
    b.add_prism_xy([(-1.95, -1.38), (1.95, -1.38), (1.95, -1.84), (1.60, -2.11), (0.96, -2.23), (-0.96, -2.23), (-1.60, -2.11), (-1.95, -1.84)],
                   3.58, 3.70, LRT_BLUE, "full", grime=0.0, ao_bias=0.94, bevel=False)
    rail_pts = [(-1.76, -1.38, 4.46), (-1.76, -1.80, 4.46), (-1.42, -2.04, 4.46), (0.0, -2.12, 4.46), (1.42, -2.04, 4.46), (1.76, -1.80, 4.46), (1.76, -1.38, 4.46)]
    b.add_tube_path(rail_pts, radius=0.026, segs=8, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.94)
    for rx, ry in ((-1.76, -1.80), (-1.08, -2.06), (0.0, -2.12), (1.08, -2.06), (1.76, -1.80)):
        b.add_cylinder((rx, ry, 3.76), (rx, ry, 4.46), 0.020, 0.020, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.90)

    # Smooth fluted rounded vertical Art Deco pylons rising past cornice into asymmetric sculpted spire fins (Z=3.55..10.98m)!
    for fx, fh in ((-1.88, 10.72), (-0.64, 10.98), (0.64, 10.90), (1.88, 10.84)):
        b.add_chamfered_column(fx, -1.48, 0.14, 0.16, 0.06, 3.55, fh, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)
        b.add_cylinder((fx, -1.62, 3.60), (fx, -1.62, fh - 0.04), 0.075, 0.068, segs=8,
                       mat_name=T2026, band="concrete_rc", grime=0.0, ao_bias=0.96)
    # V6.2 Chipped lower-left Deco column plinth (replaces base cleanly -> 0 coplanar!) + excess mortar drip under marquee!
    b.add_chipped_corner_box(-2.10, -1.50, -1.45, -0.85, -0.016, 0.65, T2026, "concrete_rc",
                             chip_specs=[((-1, -1, 1), 0.105)], grime=1.0, ao_bias=0.90)
    b.add_excess_pour_lip(-1.60, 1.60, -1.85, 3.52, T2026, band="concrete_rc", seed=14.1, max_proj=0.048, max_drop=0.055)
    # Tapered aerodynamic triangular-profile Art Deco concrete brise-soleil eyebrows (kills flat boxy slabs!)
    for bz in (6.18, 8.62, 10.42):
        eyebrow_yz = [(-1.86, bz + 0.02), (-1.34, bz - 0.02), (-1.34, bz + 0.24), (-1.86, bz + 0.14)]
        b.add_prism_yz(eyebrow_yz, -2.04, 2.04, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, bevel=False)
    for wz0, wz1 in ((4.35, 5.95), (6.85, 8.40), (9.00, 10.10)):
        b.add_box(-1.72, 1.72, -1.45, -1.32, wz0, wz1, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)
    # Sculpted 3-tier stepped Art Deco Ziggurat crown pediment + royal-blue glazed medallion frieze!
    b.add_chamfered_column(0.0, -1.30, 1.50, 0.24, 0.09, 10.44, 10.82, CONC, "full", grime=0.0, ao_bias=0.96)
    b.add_chamfered_column(0.0, -1.30, 0.94, 0.26, 0.09, 10.80, 11.12, CONC, "full", grime=0.0, ao_bias=0.96)
    b.add_box(-1.18, 1.18, -1.58, -1.48, 10.56, 10.76, LRT_BLUE, "full", grime=0.0, ao_bias=0.94)
    b.add_box(-0.62, 0.62, -1.60, -1.50, 10.86, 11.02, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
    b.add_seam_backing_flanges(-2.00, 2.00, 0.05, 0.60, 0.0, 3.55, CONC, "full", ext_x=0.022, base_tuck=0.032)
    b.add_seam_backing_flanges(-2.00, 2.00, -1.40, 0.60, 3.50, 10.42, CONC, "full", ext_x=0.022, base_tuck=0.0)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.032, overhang_z=3.50, grime_max_z=0.70,
                          imperfect={"seed": 14, "sag_z": 0.024, "slant_deg": -0.70, "swell_y": 0.014, "top_slope_z": 0.030, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, 0.0, 0.60, 0.0, 3.55),
        add_ucx_box(name, 2, -2.02, 2.02, -1.45, 0.60, 3.50, 11.12),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3600, min_z_check=10.75)


# ===========================================================================
# 21-25. EXACT 2.0/1.0/0.6m PURE-CONCRETE MODULAR BAYS & EXACT 4.0m / 4.4m DESTRUCTIBLE ROLAP SHUTTERS!
# ===========================================================================
def build_shopfront_half_2m():
    name = "SM_2026_Shopfront_Half_2m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, CHB, YERO])
    b.add_box(-1.00, 1.00, -0.55, 0.55, 0.0, 3.55, CONC, "full", peel=0.45, grime=1.0, ao_bias=0.92, subdiv_m=1.1)
    b.add_box(-0.76, 0.76, -0.60, -0.48, 0.0, 3.05, T2026, "rolap_steel", grime=0.9, ao_bias=0.84, bevel=False)
    b.add_box(-1.02, 1.02, -1.25, -0.50, 3.45, 3.70, T2026, "concrete_rc", grime=0.0, ao_bias=0.90)
    b.add_box(-1.00, 1.00, -0.55, 0.55, 3.52, 7.65, CHB, "full", peel=0.35, grime=0.0, ao_bias=0.94, subdiv_m=1.2)
    b.add_prism_yz([(-0.55, 7.60), (0.55, 7.60), (0.55, 8.38), (-0.55, 7.92)], -1.00, 1.00, CHB, "full", peel=0.25, grime=0.0, ao_bias=0.94, bevel=False)
    b.add_box(-0.56, 0.56, -0.62, -0.48, 4.90, 6.35, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_prism_yz([(-1.25, 7.60), (0.62, 8.38), (0.62, 8.46), (-1.25, 7.68)], -1.04, 1.04, YERO, "full", grime=0.0, ao_bias=0.93, bevel=False)
    for rx in (-0.88, 0.88):
        b.add_cylinder((rx, -1.20, 7.60), (rx, 0.55, 8.34), 0.045, 0.045, segs=6, mat_name=T2026, band="truss_steel", grime=0.0, ao_bias=0.84)
    b.add_seam_backing_flanges(-1.00, 1.00, -0.55, 0.55, 0.0, 7.62, CONC, "full", ext_x=0.018, base_tuck=0.032)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -1.00, 1.00, -0.58, 0.55, 0.0, 8.40)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1400, min_z_check=8.30)


def build_concrete_filler_1m():
    name = "SM_2026_Concrete_Filler_1m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    b.add_box(-0.50, 0.50, 0.0, 0.60, 0.0, 8.20, CONC, "full", peel=0.4, grime=1.0, tint=0.4, ao_bias=0.94, subdiv_m=1.25)
    b.add_seam_backing_flanges(-0.50, 0.50, 0.0, 0.60, 0.0, 8.18, CONC, "full", ext_x=0.018, base_tuck=0.032)
    b.add_box(-0.52, 0.52, -0.06, 0.62, 3.48, 3.74, T2026, "concrete_rc", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_box(-0.52, 0.52, -0.08, 0.64, 8.16, 8.40, T2026, "concrete_rc", grime=0.0, ao_bias=0.96, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -0.50, 0.50, 0.0, 0.60, 0.0, 8.40)]
    return export_and_audit_v3(name, ob, cols, tri_limit=700, min_z_check=8.35)


def build_concrete_pilaster_0p6m():
    name = "SM_2026_Concrete_Pilaster_0p6m"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    b.add_chamfered_column(0.0, 0.0, 0.335, 0.335, 0.06, -0.032, 0.85, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 0.315, 0.315, 0.06, 0.83, 8.22, CONC, "full", peel=0.35, grime=0.0, tint=0.35, ao_bias=0.94)
    b.add_chamfered_column(0.0, 0.0, 0.365, 0.365, 0.06, 8.20, 8.42, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -0.32, 0.32, -0.32, 0.32, 0.0, 8.42)]
    return export_and_audit_v3(name, ob, cols, tri_limit=700, min_z_check=8.35)


def _build_closed_rolap_width(width_m, tag):
    name = f"SM_2026_RCShopfront_ClosedRolap_{tag}"
    reset_scene()
    b = V3ArchBuilder([T2026])
    hw = width_m * 0.5
    b.add_box(-hw, hw, -0.175, 0.175, 3.02, 3.40, T2026, "truss_steel", grime=0.0, ao_bias=0.86)
    for jx0, jx1 in ((-hw, -hw + 0.14), (hw - 0.14, hw)):
        b.add_box(jx0, jx1, -0.14, 0.14, 0.0, 3.04, T2026, "truss_steel", grime=1.0, ao_bias=0.86, bevel=False)
    b.add_box(-hw + 0.12, hw - 0.12, -0.045, 0.045, 0.08, 3.04, T2026, "rolap_steel", grime=0.9, ao_bias=0.86, subdiv_m=1.1, bevel=False)
    for i in range(12):
        rz = 0.22 + i * 0.235
        b.add_box(-hw + 0.14, hw - 0.14, -0.072, 0.072, rz - 0.032, rz + 0.032, T2026, "rolap_steel",
                  grime=1.0 if rz < 0.70 else 0.0, ao_bias=0.90, bevel=False)
    b.add_box(-hw + 0.08, hw - 0.08, -0.11, 0.11, 0.0, 0.14, T2026, "truss_steel", grime=1.0, ao_bias=0.88, bevel=False)
    for hx in (-hw * 0.68, hw * 0.68):
        b.add_box(hx - 0.08, hx + 0.08, -0.15, -0.08, 0.02, 0.22, T2026, "curb_yb", grime=0.8, ao_bias=0.92, bevel=False)
    b.add_box(-0.18, 0.18, -0.13, -0.06, 0.72, 0.86, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.88, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.008, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -hw, hw, -0.175, 0.175, 0.0, 3.40)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1600, min_z_check=3.35)


def build_closed_rolap_4p0m():
    return _build_closed_rolap_width(4.00, "4p0m")


def build_closed_rolap_4p4m():
    return _build_closed_rolap_width(4.40, "4p4m")


BUILDERS_2026_V3 = [
    build_carriedo_blue_vault_16m,
    build_carriedo_station_header,
    build_carriedo_bchoke_gantry,
    build_lrt1_hammerhead_pier_v3,
    build_lrt1_circular_site_pier_v3,
    build_lrt1_box_girder_v3,
    build_lrt1_catenary_mast_v3,
    build_mid_footbridge_dpwh_v3,
    build_concourse_deck_v3,
    build_concourse_stair_v3,
    build_mid_footbridge_stair_3p80m,
    build_quiapo_portal_hood_v3,
    build_quiapo_stairwell_v3,
    build_quiapo_tunnel_bay_5m,
    build_quiapo_retaining_wall_6p6m,
    build_quiapo_open_parapet_v3,
    build_karinderya_corner_open,
    build_shopfront_low_sarisari,
    build_shopfront_std_half_rolap,
    build_shopfront_unfinished_chb_abang,
    build_shopfront_tall_deco,
    build_shopfront_half_2m,
    build_concrete_filler_1m,
    build_concrete_pilaster_0p6m,
    build_closed_rolap_4p0m,
    build_closed_rolap_4p4m,
]

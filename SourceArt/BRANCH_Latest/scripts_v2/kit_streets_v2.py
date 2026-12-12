r"""
BRANCH V2 Gate 3A — Group 3B & 5B: 1896 Flush Cape-Gauge Tranvia Rails & 2026 DPWH Curb/Sidewalk/Kanal Kits (`kit_streets_v2.py`).

Enforces @ph-macro-arch (#64) & @ph-micro-details (#65):
  - Flush 1,067 mm (1.067 m) Cape-gauge grooved steel double Tranvia rails embedded in granite stretcher setts (ZERO trip snag!).
  - Iconic Time-Slip AsphaltSeam: organic jagged 2026 asphalt overlay spilling diagonally across 1896 piedra china & Tranvia rails!
  - 0.18 m raised beveled sidewalks & curbs: 1896 Granite4m, 2026 DPWH Yellow/Black4m, No-Loading Red/White4m,
    45-deg Ochava Corner90, smooth ADA DroppedRamp (+ *_COL), and recessed slotted iron KanalGrate (>=28mm bars!).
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

T1896 = "M_BRANCH_Trim1896_V2"
T2026 = "M_BRANCH_Trim2026_V2"
PIEDRA = "M_BRANCH_Tile_PiedraChina_V2"
ASPHALT = "M_BRANCH_Tile_Asphalt2026_V2"
CONC_SUB = "M_BRANCH_Tile_ConcreteSubway_V2"

CAPE_HALF_GAUGE = 1.067 * 0.5  # 0.5335 m EXACT Manila Tranvia Cape Gauge!


# ===========================================================================
# 1. SM_1896_TranviaTrack_Straight4m (Flush 1,067mm Cape-Gauge Grooved Steel Rails in Granite Stretchers!)
# ===========================================================================
def build_tranvia_track_straight():
    name = "SM_1896_TranviaTrack_Straight4m"
    reset_scene()
    b = V2ArchBuilder([T1896, PIEDRA, T2026])
    # Origin Z=0.0 = flush road surface! Length Y = -2.00..+2.00 (4.0m), Width X = -1.10..+1.10 (2.20m)
    # Recessed granite cobblestone street bed (Z = -0.10..-0.006m)
    b.add_box(-1.10, 1.10, -2.00, 2.00, -0.10, -0.006, PIEDRA, "full", grime=0.65, tint=0.50, ao_bias=0.92, subdiv_m=1.0)

    # Flush 1,067mm Cape-gauge twin grooved steel rail heads resting flush on bed (zero Y=±2.0 vertical overlap!)
    for sgn in (-1.0, 1.0):
        rx = sgn * CAPE_HALF_GAUGE
        b.add_box(rx + 0.006 if sgn > 0 else rx - 0.056,
                  rx + 0.056 if sgn > 0 else rx - 0.006,
                  -2.00, 2.00, -0.006, 0.012, T2026, "truss_steel", grime=0.4, ao_bias=0.94)
        b.add_box(rx - 0.068 if sgn > 0 else rx + 0.038,
                  rx - 0.038 if sgn > 0 else rx + 0.068,
                  -2.00, 2.00, -0.006, 0.008, T2026, "truss_steel", grime=0.6, ao_bias=0.86)
        b.add_box(rx - 0.036 if sgn > 0 else rx - 0.004,
                  rx + 0.004 if sgn > 0 else rx + 0.036,
                  -2.00, 2.00, -0.006, 0.000, T2026, "neoprene_dark", u_range=(0.02, 0.48), grime=0.8, ao_bias=0.72)
        b.add_box(rx + 0.058 if sgn > 0 else rx - 0.258,
                  rx + 0.258 if sgn > 0 else rx - 0.058,
                  -2.00, 2.00, -0.006, 0.006, T1896, "stone", grime=0.7, ao_bias=0.90)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.004, grime_max_z=0.30, is_floor=True)
    cols = [add_ucx_box(name, 1, -1.10, 1.10, -2.00, 2.00, -0.10, 0.0)]
    return export_and_audit_v2(name, ob, cols, tri_limit=900)


# ===========================================================================
# 2. SM_1896_TranviaTrack_Curve15 (15-deg Curved 1,067mm Cape-Gauge Rail Segment in Granite Stretchers!)
# ===========================================================================
def build_tranvia_track_curve15():
    name = "SM_1896_TranviaTrack_Curve15"
    reset_scene()
    b = V2ArchBuilder([T1896, PIEDRA, T2026])
    # 15-deg sweeping streetcar arc centered around X = +14.0m (arc length ~3.66m, 6 clean chords!)
    R = 14.0
    n_seg = 6
    ang_total = math.radians(15.0)
    a0_off = -ang_total * 0.5

    def arc_pt(r_off, ang):
        rad = R + r_off
        return (R - rad * math.cos(ang), rad * math.sin(ang))

    for i in range(n_seg):
        a0 = a0_off + ang_total * (i / n_seg)
        a1 = a0_off + ang_total * ((i + 1) / n_seg)
        z_jit = 0.004 if (i % 2 == 1) else 0.0
        # Granite street paver bed chord (zero end-cap overlap with steel rails!)
        bed_xy = [arc_pt(-1.10, a0), arc_pt(1.10, a0), arc_pt(1.10, a1), arc_pt(-1.10, a1)]
        b.add_prism_xy(bed_xy, -0.10, -0.008 + z_jit, PIEDRA, "full", grime=0.65, tint=0.50, ao_bias=0.92, bevel=False)
        # Twin curved 1,067mm Cape-gauge steel rail chords + stretcher granite borders sitting cleanly ON bed
        for sgn in (-1.0, 1.0):
            rc = sgn * CAPE_HALF_GAUGE
            rail_xy = [arc_pt(rc - 0.04, a0), arc_pt(rc + 0.04, a0), arc_pt(rc + 0.04, a1), arc_pt(rc - 0.04, a1)]
            b.add_prism_xy(rail_xy, -0.008 + z_jit, 0.012 + z_jit, T2026, "truss_steel", grime=0.4, ao_bias=0.94, bevel=False)
            st_off = rc + sgn * 0.14
            st_xy = [arc_pt(st_off - 0.085, a0), arc_pt(st_off + 0.085, a0), arc_pt(st_off + 0.085, a1), arc_pt(st_off - 0.085, a1)]
            b.add_prism_xy(st_xy, -0.008 + z_jit, 0.004 + z_jit, T1896, "stone", grime=0.7, ao_bias=0.90, bevel=False)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.30, is_floor=True)
    cols = [add_ucx_box(name, 1, -1.25, 1.25, -1.90, 1.90, -0.10, 0.0)]
    return export_and_audit_v2(name, ob, cols, tri_limit=1200)


# ===========================================================================
# 3. SM_1896_TranviaTrack_AsphaltSeam (ICONIC TIME-SLIP: Feathered 2026 Asphalt Spilling Over 1896 Piedra China & Rails!)
# ===========================================================================
def build_tranvia_asphalt_seam():
    name = "SM_1896_TranviaTrack_AsphaltSeam"
    reset_scene()
    b = V2ArchBuilder([T1896, PIEDRA, ASPHALT, T2026])
    # 4.0m L (Y=-2.0..+2.0) x 3.60m W (X=-1.80..+1.80) Sangang-Daan Time-Slip street transition!
    # Base 1896 piedra china granite cobblestone slab (Z=-0.10..-0.006)
    b.add_box(-1.80, 1.80, -2.00, 2.00, -0.10, -0.006, PIEDRA, "full", grime=0.6, tint=0.55, ao_bias=0.92, subdiv_m=1.2)

    # Flush 1,067mm Cape-gauge steel rails emerging proudly above cracked 2026 asphalt (staggered bottom Z -> zero coplanar!)
    for sgn in (-1.0, 1.0):
        rx = sgn * CAPE_HALF_GAUGE
        b.add_box(rx - 0.042, rx + 0.042, -1.992, 1.992, -0.008, 0.024, T2026, "truss_steel", grime=0.5, ao_bias=0.94)
        b.add_box(rx + 0.046 if sgn > 0 else rx - 0.220,
                  rx + 0.220 if sgn > 0 else rx - 0.046,
                  -1.992, 0.65, -0.015, 0.004, T1896, "stone", grime=0.7, ao_bias=0.90)

    # Organic jagged 2026 Manila cracked asphalt overlay spilling cleanly atop stone bed (staggered Z -> zero coplanar!)
    asph_xy = [
        (-1.792, 0.45),
        (-1.10, 0.12),
        (-0.35, 0.58),
        (0.28, -0.15),
        (1.05,  0.22),
        (1.792, -0.32),
        (1.792,  1.992),
        (-1.792, 1.992),
    ]
    b.add_prism_xy(asph_xy, -0.024, 0.017, ASPHALT, "full", grime=0.4, tint=0.80, ao_bias=0.94, bevel=False)
    # Secondary broken asphalt island patch spilling into 1896 cobblestones for authentic Manila road-patch realism!
    patch_xy = [(-1.35, -0.65), (-0.65, -0.78), (-0.42, -0.22), (-1.15, -0.12)]
    b.add_prism_xy(patch_xy, -0.032, 0.012, ASPHALT, "full", grime=0.5, tint=0.70, ao_bias=0.92, bevel=False)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.006, grime_max_z=0.30, is_floor=True)
    cols = [add_ucx_box(name, 1, -1.80, 1.80, -2.00, 2.00, -0.10, 0.02)]
    return export_and_audit_v2(name, ob, cols, tri_limit=1200)


# ===========================================================================
# 4. SM_Street_CurbSidewalk_Granite4m (1896 0.18m Raised Beveled Granite Curb & Piedra China Sidewalk!)
# ===========================================================================
def build_curb_granite_4m():
    name = "SM_Street_CurbSidewalk_Granite4m"
    reset_scene()
    b = V2ArchBuilder([T1896, PIEDRA])
    # Origin Z=0.0 = street road level; sidewalk top at Z=+0.18m! Length X=-2.0..+2.0 (4.0m), Y=0.0 (gutter) to +2.0 (building wall)
    # Beveled granite curbstone profile along street edge (Y=0.0..0.28m, Z=0.0..0.18m)
    curb_yz = [(0.0, 0.0), (0.30, 0.0), (0.30, 0.18), (0.04, 0.18), (0.0, 0.13)]
    b.add_prism_yz(curb_yz, -2.00, 2.00, T1896, "stone", grime=1.0, ao_bias=0.92)
    # Recessed street gutter stone apron along road edge (Y=-0.28..0.04, Z=-0.02..0.015)
    b.add_box(-2.00, 2.00, -0.28, 0.04, -0.04, 0.015, T1896, "stone", grime=1.0, ao_bias=0.86)
    # Raised 0.18m piedra china sidewalk deck (Y=0.26..2.00, Z=0.0..0.18m)
    b.add_box(-2.00, 2.00, 0.26, 2.00, 0.0, 0.18, PIEDRA, "full", grime=0.65, tint=0.45, ao_bias=0.95, subdiv_m=1.0)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.008, grime_max_z=0.30, is_floor=True)
    cols = [add_ucx_box(name, 1, -2.00, 2.00, 0.0, 2.00, 0.0, 0.18)]
    return export_and_audit_v2(name, ob, cols, tri_limit=600)


# ===========================================================================
# 5. SM_Street_CurbSidewalk_DPWH_YellowBlack4m (2026 DPWH Yellow/Black Painted Beveled Curb + Sidewalk!)
# ===========================================================================
def build_curb_dpwh_yb_4m():
    name = "SM_Street_CurbSidewalk_DPWH_YellowBlack4m"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    curb_yz = [(0.0, 0.0), (0.28, 0.0), (0.28, 0.18), (0.045, 0.18), (0.0, 0.12)]
    b.add_prism_yz(curb_yz, -2.00, 2.00, T2026, "curb_yb", grime=1.0, ao_bias=0.94, u_scale=0.50)
    b.add_box(-2.00, 2.00, -0.26, 0.04, -0.04, 0.014, T2026, "concrete_rc", grime=1.0, ao_bias=0.86)
    b.add_box(-2.00, 2.00, 0.24, 2.00, 0.0, 0.18, CONC_SUB, "formwork_concrete", grime=0.65, tint=0.40, ao_bias=0.95, subdiv_m=1.0)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.008, grime_max_z=0.30, is_floor=True)
    cols = [add_ucx_box(name, 1, -2.00, 2.00, 0.0, 2.00, 0.0, 0.18)]
    return export_and_audit_v2(name, ob, cols, tri_limit=600)


# ===========================================================================
# 6. SM_Street_CurbSidewalk_RedWhite4m (2026 No-Loading Red/White Painted Curb + Sidewalk!)
# ===========================================================================
def build_curb_redwhite_4m():
    name = "SM_Street_CurbSidewalk_RedWhite4m"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    curb_yz = [(0.0, 0.0), (0.28, 0.0), (0.28, 0.18), (0.045, 0.18), (0.0, 0.12)]
    b.add_prism_yz(curb_yz, -2.00, 2.00, T2026, "curb_rw", grime=1.0, ao_bias=0.94, u_scale=0.50)
    b.add_box(-2.00, 2.00, -0.26, 0.04, -0.04, 0.014, T2026, "concrete_rc", grime=1.0, ao_bias=0.86)
    b.add_box(-2.00, 2.00, 0.24, 2.00, 0.0, 0.18, CONC_SUB, "formwork_concrete", grime=0.65, tint=0.40, ao_bias=0.95, subdiv_m=1.0)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.008, grime_max_z=0.30, is_floor=True)
    cols = [add_ucx_box(name, 1, -2.00, 2.00, 0.0, 2.00, 0.0, 0.18)]
    return export_and_audit_v2(name, ob, cols, tri_limit=600)


# ===========================================================================
# 7. SM_Street_CurbSidewalk_Corner90 (2.0x2.0m 45-deg Ochava Beveled 90-deg Sidewalk Corner Block!)
# ===========================================================================
def build_curb_corner_90():
    name = "SM_Street_CurbSidewalk_Corner90"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    # 2.0 x 2.0m corner sidewalk with smooth 3-segment curved/chamfered street corner facing (-X, -Y)
    # Street edge wraps from (0.0, 2.0) -> (0.0, 0.65) -> (0.22, 0.22) -> (0.65, 0.0) -> (2.0, 0.0)
    outer_xy = [(0.0, 2.0), (0.0, 0.68), (0.20, 0.20), (0.68, 0.0), (2.0, 0.0), (2.0, 2.0)]
    inner_xy = [(0.26, 2.0), (0.26, 0.78), (0.42, 0.42), (0.78, 0.26), (2.0, 0.26), (2.0, 2.0)]
    # Outer painted DPWH curb rim (0.0..0.18m)
    b.add_prism_xy(outer_xy, 0.0, 0.175, T2026, "curb_yb", grime=1.0, ao_bias=0.92, u_scale=0.50)
    # Inner slightly raised concrete sidewalk infill (0.02..0.184m -> zero coplanar!)
    b.add_prism_xy(inner_xy, 0.02, 0.184, CONC_SUB, "formwork_concrete", grime=0.6, tint=0.35, ao_bias=0.95)
    # Gutter apron skirt wrapping corner (-0.24m out)
    gut_xy = [(-0.24, 2.0), (-0.24, 0.60), (0.04, 0.04), (0.60, -0.24), (2.0, -0.24), (2.0, 0.10), (0.10, 0.10), (0.10, 2.0)]
    b.add_prism_xy(gut_xy, -0.04, 0.014, T2026, "concrete_rc", grime=1.0, ao_bias=0.86)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.008, grime_max_z=0.30, is_floor=True)
    cols = [add_ucx_box(name, 1, 0.0, 2.0, 0.0, 2.0, 0.0, 0.18)]
    return export_and_audit_v2(name, ob, cols, tri_limit=700)


# ===========================================================================
# 8. SM_Street_CurbSidewalk_DroppedRamp (2.4m L x 2.0m W Smooth Dropped Curb Ramp + Tactile Ribs + *_COL!)
# ===========================================================================
def build_curb_dropped_ramp():
    name = "SM_Street_CurbSidewalk_DroppedRamp"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    # Smooth 0.00m -> 0.18m dropped sidewalk apron (X = -1.20..+1.20, Y = 0.0..2.00m) w/ flared curb wings!
    # Central sloped concrete ramp deck (X = -0.82..+0.82, Y = 0.0..1.10 rising 0.01..0.18m, flat 1.10..2.00 at 0.18m!)
    ramp_yz = [(0.0, 0.0), (2.00, 0.0), (2.00, 0.18), (1.10, 0.18), (0.0, 0.018)]
    b.add_prism_yz(ramp_yz, -0.84, 0.84, CONC_SUB, "formwork_concrete", grime=0.8, tint=0.35, ao_bias=0.94)
    # High-contrast yellow tactile warning strip across top of dropped ramp (Y=0.92..1.14)
    b.add_box(-0.78, 0.78, 0.90, 1.14, 0.165, 0.192, T2026, "curb_yb", grime=0.0, ao_bias=0.96)
    # Flared cheek curb wings on left (-1.20..-0.82) & right (+0.82..+1.20) tying back to 0.18m sidewalk!
    for sgn in (-1.0, 1.0):
        xl = 0.82 if sgn > 0 else -1.20
        xh = 1.20 if sgn > 0 else -0.82
        b.add_box(xl, xh, 0.24, 2.00, 0.0, 0.18, CONC_SUB, "formwork_concrete", grime=0.6, ao_bias=0.94)
        curb_yz = [(0.0, 0.0), (0.28, 0.0), (0.28, 0.18), (0.04, 0.18), (0.0, 0.12)]
        b.add_prism_yz(curb_yz, xl, xh, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
    # Street gutter apron
    b.add_box(-1.20, 1.20, -0.26, 0.04, -0.04, 0.014, T2026, "concrete_rc", grime=1.0, ao_bias=0.86)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.006, grime_max_z=0.30, is_floor=True)
    cols = [add_col_prism_yz(name, ramp_yz, -1.20, 1.20)]
    return export_and_audit_v2(name, ob, cols, tri_limit=800)


# ===========================================================================
# 9. SM_Street_CurbSidewalk_KanalGrate (1.20m L Curb w/ Recessed 0.75x0.42m Slotted Storm-Drain Kanal Grate!)
# ===========================================================================
def build_curb_kanal_grate():
    name = "SM_Street_CurbSidewalk_KanalGrate"
    reset_scene()
    b = V2ArchBuilder([T2026, CONC_SUB])
    # 1.20m L (X = -0.60..+0.60), sidewalk Y = 0.0..2.00m (+0.18m H), recessed storm-drain kanal grate at street gutter (Y = -0.44..0.0)!
    # Concrete sidewalk deck + curb framing a recessed curb-throat storm inlet!
    b.add_box(-0.60, 0.60, 0.24, 2.00, 0.0, 0.18, CONC_SUB, "formwork_concrete", grime=0.8, tint=0.45, ao_bias=0.94)
    # Left & right painted curb flanks leaving a 0.72m wide throat inlet opening at street gutter!
    for xl, xh in ((-0.60, -0.36), (0.36, 0.60)):
        curb_yz = [(0.0, 0.0), (0.28, 0.0), (0.28, 0.18), (0.04, 0.18), (0.0, 0.12)]
        b.add_prism_yz(curb_yz, xl, xh, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
    # Top concrete hood lintel spanning over the recessed curb-throat storm inlet (Z=0.11..0.18m)
    b.add_box(-0.38, 0.38, 0.02, 0.28, 0.11, 0.18, T2026, "concrete_rc", grime=0.8, ao_bias=0.90)
    # Dark recessed drainage catch-basin sump floor below the grate (Z=-0.10..-0.04m)
    b.add_box(-0.60, 0.60, -0.48, 0.28, -0.10, -0.02, T2026, "neoprene_dark", u_range=(0.02, 0.48), grime=1.0, ao_bias=0.68)
    # Outer concrete apron flanking the 0.75x0.42m cast-iron kanal grate frame
    for xl, xh in ((-0.60, -0.38), (0.38, 0.60)):
        b.add_box(xl, xh, -0.46, 0.04, -0.04, 0.012, T2026, "concrete_rc", grime=1.0, ao_bias=0.86)
    # Cast-iron perimeter grate frame (0.76m x 0.44m, proud rim Z=+0.020 -> zero coplanar overlap!) + 9 anti-shimmer bars!
    b.add_box(-0.375, 0.375, -0.45, -0.39, -0.028, 0.020, T2026, "truss_steel", grime=1.0, ao_bias=0.82)
    b.add_box(-0.375, 0.375, -0.05, 0.01, -0.028, 0.020, T2026, "truss_steel", grime=1.0, ao_bias=0.82)
    for k in range(9):
        bx = -0.34 + k * (0.68 / 8.0)
        b.add_box(bx - 0.015, bx + 0.015, -0.42, -0.02, -0.018, 0.012, T2026, "truss_steel", grime=1.0, ao_bias=0.84)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.005, grime_max_z=0.30, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -0.60, 0.60, 0.0, 2.00, 0.0, 0.18),
        add_ucx_box(name, 2, -0.60, 0.60, -0.46, 0.0, -0.06, 0.01),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=900)


BUILDERS_STREETS = [
    build_tranvia_track_straight,
    build_tranvia_track_curve15,
    build_tranvia_asphalt_seam,
    build_curb_granite_4m,
    build_curb_dpwh_yb_4m,
    build_curb_redwhite_4m,
    build_curb_corner_90,
    build_curb_dropped_ramp,
    build_curb_kanal_grate,
]

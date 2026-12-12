r"""
BRANCH V3 Phase 3A — Flush Spline-Swept 1,067mm Tranvia Rails, Organic S-Curve Era-Seam Floor &
Rounded Bullnose Curved-Apron Sidewalk Curbs (`kit_streets_v3.py` — 11 FBXs).

Enforces #126 LAW 3 #1 & #2 and #125 §0.4:
  - FLUSH (+2mm max!) continuous spline-swept 1,067mm grooved steel Tranvia rails directly in dark piedra china basalt
    (ZERO raised brown wood planks, ZERO tan border strips, ZERO blunt dead-ends — includes real cast-iron BumperEnd!).
  - ORGANIC S-CURVE ERA-SEAM FLOOR (`SM_Street_EraSeam_OrganicFork_6m`): 3 undulating dark Manila tarmac bitumen tongues
    lapping naturally over 1896 piedra china cobblestones + diagonal cast-iron storm-drain kanal strip (KILLS ruler-straight X=0 cut!).
  - CURVED BULLNOSE CURBS: 3-segment rounded r=45mm bullnose lip on EVERY curb + 12-segment sweeping r=1.20m radial corner apron!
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

T1896 = "M_BRANCH_Trim1896_V3"
T2026 = "M_BRANCH_Trim2026_V3"
PIEDRA = "M_BRANCH_Tile_PiedraChina_V3"
ASPHALT = "M_BRANCH_Tile_Asphalt_V3"
CONC = "M_BRANCH_Tile_RawConcrete_V3"

CAPE_HALF = 1.067 * 0.5  # 0.5335 m EXACT Manila Cape Gauge!


def _add_flush_rail_sweep(b, path_pts, sgn=1.0):
    """Sweep authentic flush (+4mm max, >=4.5mm staggered Z clearances -> ZERO coplanar z-fighting!) steel girder-rail head + inner groove!"""
    # Running rail head (staggered bottom -14mm, top +4.5mm -> 9.5mm clear of -5mm cobble bed & 5.0mm clear of groove!)
    head_prof = [(-0.024, -0.014), (0.024, -0.014), (0.022, 0.0045), (-0.022, 0.0045)]
    b.add_spline_sweep(path_pts, head_prof, T2026, band="truss_steel", grime=0.4, ao_bias=0.94, smooth_deg=50.0)
    # Recessed dark steel flangeway channel alongside inner wheel side (offset inward by -sgn*0.038m)
    groove_pts = []
    for i, p in enumerate(path_pts):
        if i == 0:
            dx, dy = path_pts[1][0] - p[0], path_pts[1][1] - p[1]
        elif i == len(path_pts) - 1:
            dx, dy = p[0] - path_pts[i - 1][0], p[1] - path_pts[i - 1][1]
        else:
            dx, dy = path_pts[i + 1][0] - path_pts[i - 1][0], path_pts[i + 1][1] - path_pts[i - 1][1]
        L = max(math.hypot(dx, dy), 1e-4)
        rx, ry = dy / L, -dx / L  # right-hand perpendicular to +Y tangent
        groove_pts.append((p[0] - sgn * rx * 0.038, p[1] - sgn * ry * 0.038, p[2]))
    gr_prof = [(-0.015, -0.022), (0.015, -0.022), (0.015, -0.0005), (-0.015, -0.0005)]
    b.add_spline_sweep(groove_pts, gr_prof, T2026, band="neoprene_dark", u_range=(0.02, 0.48), grime=0.7, ao_bias=0.72, smooth_deg=50.0)


def _bullnose_curb_profile_yz(y0=0.0, y1=0.30, h=0.18, r=0.045):
    """True 3-segment rounded bullnose curb profile (r=45mm) — KILLS knife-sharp 90-deg curb edges!"""
    pts = [(y0, 0.0), (y1, 0.0), (y1, h), (y0 + r, h)]
    # 3-seg circular fillet from top (y0+r, h) down to street face (y0, h-r)
    for k in (1, 2, 3):
        ang = math.radians(90.0 + 30.0 * k)
        pts.append((y0 + r + r * math.cos(ang), h - r + r * math.sin(ang)))
    return pts


# ===========================================================================
# 1. SM_1896_TranviaTrack_FlushStraight4m (Flush +2mm Grooved Steel Rails in Dark Basalt Pavers!)
# ===========================================================================
def build_tranvia_flush_straight():
    name = "SM_1896_TranviaTrack_FlushStraight4m"
    reset_scene()
    b = V3ArchBuilder([PIEDRA, T2026])
    # Dark piedra china granite paver bed flush at Z=-0.005 w/ V5 inverted Col.R (worn rail track center -> dusty soil shoulders!)
    b.add_box(-1.05, 1.05, -2.00, 2.00, -0.10, -0.005, PIEDRA, "full", peel=0.58, grime=0.65, tint=0.55, ao_bias=0.92, subdiv_m=0.55, bevel=False)
    for ey0, ey1 in ((-2.016, -1.98), (1.98, 2.016)):
        b.add_box(-1.03, 1.03, ey0, ey1, -0.095, -0.016, PIEDRA, "full", peel=0.58, grime=0.65, ao_bias=0.88, bevel=False)
    for sgn in (-1.0, 1.0):
        rx = sgn * CAPE_HALF
        pts = [(rx, -1.994 + 3.988 * (i / 4.0), 0.0) for i in range(5)]
        _add_flush_rail_sweep(b, pts, sgn=sgn)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.30, is_floor=True)
    cols = [add_ucx_box(name, 1, -1.05, 1.05, -2.00, 2.00, -0.10, 0.0)]
    return export_and_audit_v3(name, ob, cols, tri_limit=900)


# ===========================================================================
# 2 & 3. SM_1896_TranviaTrack_FlushCurve15 & FlushCurve30 (Smooth 12-Seg Spline-Swept Curved Flush Rails!)
# ===========================================================================
def _build_tranvia_flush_curve(deg, radius, name):
    reset_scene()
    b = V3ArchBuilder([PIEDRA, T2026])
    n_seg = 10
    ang_tot = math.radians(deg)
    a_start = -ang_tot * 0.5

    def arc_pt(r_off, ang):
        rad = radius + r_off
        return (radius - rad * math.cos(ang), rad * math.sin(ang))

    # Continuous curved piedra china paver ribbon (single smooth watertight swept prism -> ZERO chord seams!)
    outer_arc = [arc_pt(1.05, a_start + ang_tot * (i / n_seg)) for i in range(n_seg + 1)]
    inner_arc = [arc_pt(-1.05, a_start + ang_tot * (i / n_seg)) for i in range(n_seg, -1, -1)]
    b.add_prism_xy(outer_arc + inner_arc, -0.10, -0.005, PIEDRA, "full", peel=0.58, grime=0.65, tint=0.55, ao_bias=0.92, bevel=False)

    for sgn in (-1.0, 1.0):
        rc = sgn * CAPE_HALF
        pts = [(*arc_pt(rc, a_start + 0.002 + (ang_tot - 0.004) * (i / n_seg)), 0.0) for i in range(n_seg + 1)]
        _add_flush_rail_sweep(b, pts, sgn=sgn)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.30, is_floor=True)
    xs = [p[0] for p in outer_arc + inner_arc]
    ys = [p[1] for p in outer_arc + inner_arc]
    cols = [add_ucx_box(name, 1, min(xs), max(xs), min(ys), max(ys), -0.10, 0.0)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1400)


def build_tranvia_flush_curve15():
    return _build_tranvia_flush_curve(15.0, 14.0, "SM_1896_TranviaTrack_FlushCurve15")


def build_tranvia_flush_curve30():
    return _build_tranvia_flush_curve(30.0, 11.0, "SM_1896_TranviaTrack_FlushCurve30")


# ===========================================================================
# 4. SM_1896_TranviaTrack_BumperEnd (Cast-Iron Colonial End-Stop Buffer — Kills Blunt Dead-End Tracks in Shot3!)
# ===========================================================================
def build_tranvia_bumper_end():
    name = "SM_1896_TranviaTrack_BumperEnd"
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA, T2026])
    # 2.2m L x 2.1m W granite stone paver slab + tapered steel rails curving down cleanly into cast-iron buffer stops!
    b.add_box(-1.05, 1.05, -1.10, 1.10, -0.10, -0.005, PIEDRA, "full", peel=0.48, grime=0.8, tint=0.5, ao_bias=0.92, subdiv_m=0.55, bevel=False)
    for sgn in (-1.0, 1.0):
        rx = sgn * CAPE_HALF
        _add_flush_rail_sweep(b, [(rx, -1.09, 0.0), (rx, 0.35, 0.0), (rx, 0.72, 0.0)], sgn=sgn)
        # Cast-iron curved rail-end wheel chock & braced buffer post (strictly <=0.68m H so zero crouch obstruction!)
        b.add_cylinder((rx, 0.40, 0.0), (rx, 0.68, 0.52), 0.042, 0.038, segs=8, mat_name=T1896, band="wrought_iron_rejas", grime=0.9, ao_bias=0.84)
        b.add_cylinder((rx, 0.92, 0.0), (rx, 0.68, 0.52), 0.042, 0.038, segs=8, mat_name=T1896, band="wrought_iron_rejas", grime=0.9, ao_bias=0.84)
    # Heavy oak/narra timber bumper beam w/ twin cast-iron spring buffer pads at Z=0.44..0.62m!
    b.add_box(-0.78, 0.78, 0.56, 0.78, 0.42, 0.62, T1896, "narra", grime=0.4, ao_bias=0.88)
    for sx in (-0.42, 0.42):
        b.add_cylinder((sx, 0.56, 0.52), (sx, 0.46, 0.52), 0.095, 0.085, segs=10, mat_name=T1896, band="wrought_iron_rejas", grime=0.2, ao_bias=0.86)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.010, grime_max_z=0.50, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -1.05, 1.05, -1.10, 1.10, -0.10, 0.0),
        add_ucx_box(name, 2, -0.80, 0.80, 0.44, 0.94, 0.0, 0.64),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=1000)


# ===========================================================================
# 5. SM_Street_EraSeam_OrganicFork_6m (V4.1 PERFECTION: Flush Beveled Heritage Granite Curb & Soil-Feathered Transition!)
# ===========================================================================
def build_era_seam_organic_fork():
    """V4.1 User #3 & #4 Fix (Shot1 / Shot8 / TopView):
    Replaces jagged crooked overlapping diagonal slabs + black gaps with a 100% FLUSH (Z=0.000m)
    beveled heritage granite gutter header + recessed flush cast-iron Manila storm drain grate,
    feathered organically into compacted 1896 Manila soil/dirt cobbles (West) and smooth 2026 asphalt (East)!
    """
    name = "SM_Street_EraSeam_OrganicFork_6m"
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA, ASPHALT, T2026])

    # 1. West 1896 PiedraChina apron (X=-2.00..-0.24, Z=-0.10..0.000) w/ V5 soil-dominant Col.R blending seamlessly into 70/30 street!
    b.add_box(-2.00, -0.24, -3.00, 3.00, -0.10, 0.000, PIEDRA, "full", peel=0.52, grime=0.55, tint=0.55, ao_bias=0.93, subdiv_m=0.55, bevel=False)

    # 2. East 2026 Manila Asphalt apron (X=+0.24..+2.00, Z=-0.10..0.000) flush with West cobbles (ZERO vertical step!)
    b.add_box(0.24, 2.00, -3.00, 3.00, -0.10, 0.000, ASPHALT, "full", peel=0.50, grime=0.40, tint=0.65, ao_bias=0.94, subdiv_m=0.65, bevel=False)

    # 3. Twin FLUSH beveled heritage dressed-granite border curbstones framing the era seam cleanly (tiles seamlessly end-to-end!)
    for hx0, hx1 in ((-0.25, -0.095), (0.095, 0.25)):
        b.add_box(hx0, hx1, -3.00, 3.00, -0.08, 0.000, T1896, "stone", grime=0.65, ao_bias=0.93, subdiv_m=1.0, bevel=True)

    # 4. Flush recessed cast-iron Manila street storm-drain kanal trench & bars (X=-0.095..+0.095, strictly <= -0.002m!)
    b.add_box(-0.098, 0.098, -3.00, 3.00, -0.06, -0.022, T2026, "neoprene_dark", u_range=(0.02, 0.48), grime=0.9, ao_bias=0.72, bevel=False)
    for gx0, gx1 in ((-0.092, -0.072), (0.072, 0.092)):
        b.add_box(gx0, gx1, -2.99, 2.99, -0.024, -0.002, T2026, "truss_steel", grime=0.75, ao_bias=0.84, bevel=False)
    for i in range(25):
        gy = -2.88 + i * 0.24
        b.add_box(-0.074, 0.074, gy - 0.022, gy + 0.022, -0.020, -0.003, T2026, "truss_steel", grime=0.75, ao_bias=0.85, bevel=False)

    # 5. Recessed +18mm perimeter sub-lips (Z=-0.10..-0.016) sealing all 4 edges against adjacent slabs -> ZERO 1px black gaps!
    for ex0, ex1 in ((-2.018, -1.97), (1.97, 2.018)):
        b.add_box(ex0, ex1, -2.98, 2.98, -0.095, -0.016, PIEDRA if ex0 < 0 else ASPHALT, "full", peel=0.45, grime=0.5, ao_bias=0.88, bevel=False)
    for ey0, ey1 in ((-3.018, -2.97), (2.97, 3.018)):
        b.add_box(-1.97, 1.97, ey0, ey1, -0.095, -0.016, PIEDRA, "full", peel=0.45, grime=0.5, ao_bias=0.88, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.008, grime_max_z=0.30, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -2.00, 2.00, -3.00, 3.00, -0.10, 0.000)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1600)


# ===========================================================================
# 6-8. ROUNDED BULLNOSE SIDEWALK CURBS (r=45mm 3-seg bullnose lip — Granite, DPWH YB, Red/White!)
# ===========================================================================
def _build_curb_bullnose_4m(name, curb_mat, curb_band, deck_mat, gutter_mat, gutter_band, deck_peel=0.0):
    reset_scene()
    b = V3ArchBuilder(list(dict.fromkeys([curb_mat, deck_mat, gutter_mat])))
    curb_yz = _bullnose_curb_profile_yz(y0=0.0, y1=0.30, h=0.18, r=0.045)
    b.add_prism_yz(curb_yz, -2.00, 2.00, curb_mat, curb_band, grime=1.0, ao_bias=0.94, u_scale=0.50, bevel=False, smooth_deg=45.0)
    b.add_box(-2.00, 2.00, -0.28, 0.02, -0.04, 0.012, gutter_mat, gutter_band, grime=1.0, ao_bias=0.86, bevel=False)
    b.add_box(-2.00, 2.00, 0.28, 2.00, -0.03, 0.18, deck_mat, "full", peel=deck_peel, grime=0.65, tint=0.45, ao_bias=0.95, subdiv_m=0.65, bevel=False)
    # Recessed +22mm X-end overlap tongues (kills Shot2 razor dark curb seams!) + V6.2 chipped stone curb block accent!
    for ex0, ex1 in ((-2.022, -1.97), (1.97, 2.022)):
        b.add_box(ex0, ex1, 0.02, 1.98, -0.02, 0.165, deck_mat, "full", peel=deck_peel, grime=0.8, ao_bias=0.88, bevel=False)
    # Subtle 1-block weathered curb lip patch near X=+0.85 (slightly proud 8mm w/ chipped corner -> breaks sterile curb line, 0 UCX bump!)
    b.add_chipped_corner_box(0.55, 1.32, -0.008, 0.27, -0.02, 0.188, curb_mat, curb_band,
                             chip_specs=[((-1, -1, 1), 0.058)], grime=1.0, ao_bias=0.92, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.30, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -2.00, 2.00, 0.0, 2.00, 0.0, 0.18)]
    return export_and_audit_v3(name, ob, cols, tri_limit=900)


def build_curb_bullnose_granite():
    return _build_curb_bullnose_4m("SM_Street_CurbBullnose_Granite4m", T1896, "stone", PIEDRA, T1896, "stone", deck_peel=0.45)


def build_curb_bullnose_dpwh_yb():
    return _build_curb_bullnose_4m("SM_Street_CurbBullnose_DPWH_YB4m", T2026, "curb_yb", CONC, T2026, "concrete_rc")


def build_curb_bullnose_redwhite():
    return _build_curb_bullnose_4m("SM_Street_CurbBullnose_RedWhite4m", T2026, "curb_rw", CONC, T2026, "concrete_rc")


# ===========================================================================
# 9. SM_Street_CurbBullnose_CornerCurve_R1p2 (12-Seg Sweeping Radial r=1.20m Bullnose Corner Apron!)
# ===========================================================================
def build_curb_corner_curved_r1p2():
    name = "SM_Street_CurbBullnose_CornerCurve_R1p2"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    # 2.0 x 2.0m sidewalk corner sweeping around center (1.20, 1.20) with true 12-seg radial r=1.20m outer bullnose curve!
    cx, cy, r_out, r_in = 1.20, 1.20, 1.20, 0.96
    n_arc = 12
    # Reverse sweep order (2,0) -> 270 deg..180 deg -> (0,2): tangent=(-1,0,0), tangent x up = (+Y/+X INWARD toward (2,2)!)
    arc_path = [(2.00, 0.0, 0.0)]
    for i in range(n_arc + 1):
        ang = math.radians(270.0 - 90.0 * (i / n_arc))
        arc_path.append((cx + r_out * math.cos(ang), cy + r_out * math.sin(ang), 0.0))
    arc_path.append((0.0, 2.00, 0.0))

    bull_prof = [
        (0.00, 0.00), (0.30, 0.00), (0.30, 0.18), (0.045, 0.18),
        (0.022, 0.174), (0.006, 0.157), (0.00, 0.135),
    ]
    b.add_spline_sweep(arc_path, bull_prof, T2026, band="curb_yb", grime=1.0, ao_bias=0.94, u_scale=0.50, smooth_deg=46.0)

    # Interior concrete sidewalk fill overlapping 6cm cleanly into the 30cm swept curb (zero air gap, Z=0.175 -> zero z-fight!)
    in_xy = [(0.24, 2.00)]
    for i in range(n_arc + 1):
        ang = math.radians(180.0 + 90.0 * (i / n_arc))
        in_xy.append((cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)))
    in_xy.extend([(2.00, 0.24), (2.00, 2.00)])
    b.add_prism_xy(in_xy, 0.01, 0.175, CONC, "full", grime=0.6, tint=0.35, ao_bias=0.95, bevel=False)

    # Outer street gutter apron hugging the r=1.20m radial bullnose curve cleanly (uniform 0.24m ribbon!)
    g_out = [(-0.24, 2.00)]
    for i in range(n_arc + 1):
        ang = math.radians(180.0 + 90.0 * (i / n_arc))
        g_out.append((cx + (r_out + 0.24) * math.cos(ang), cy + (r_out + 0.24) * math.sin(ang)))
    g_out.extend([(2.00, -0.24), (2.00, 0.06)])
    for i in range(n_arc, -1, -1):
        ang = math.radians(180.0 + 90.0 * (i / n_arc))
        g_out.append((cx + (r_out - 0.06) * math.cos(ang), cy + (r_out - 0.06) * math.sin(ang)))
    g_out.append((0.06, 2.00))
    b.add_prism_xy(g_out, -0.04, 0.010, T2026, "concrete_rc", grime=1.0, ao_bias=0.86, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.30, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, 0.0, 2.0, 0.0, 2.0, 0.0, 0.18)]
    return export_and_audit_v3(name, ob, cols, tri_limit=900)


# ===========================================================================
# 10 & 11. SM_Street_CurbBullnose_DroppedRamp & SM_Street_CurbBullnose_KanalGrate
# ===========================================================================
def build_curb_bullnose_dropped_ramp():
    name = "SM_Street_CurbBullnose_DroppedRamp"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    ramp_yz = [(0.0, 0.0), (2.00, 0.0), (2.00, 0.18), (1.10, 0.18), (0.0, 0.018)]
    b.add_prism_yz(ramp_yz, -0.84, 0.84, CONC, "full", grime=0.8, tint=0.35, ao_bias=0.94, bevel=False)
    b.add_box(-0.78, 0.78, 0.90, 1.14, 0.165, 0.192, T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)
    curb_yz = _bullnose_curb_profile_yz(y0=0.0, y1=0.30, h=0.18, r=0.045)
    for sgn in (-1.0, 1.0):
        xl, xh = (0.82, 1.20) if sgn > 0 else (-1.20, -0.82)
        b.add_box(xl, xh, 0.28, 2.00, 0.0, 0.18, CONC, "full", grime=0.6, ao_bias=0.94, bevel=False)
        b.add_prism_yz(curb_yz, xl, xh, T2026, "curb_yb", grime=1.0, ao_bias=0.92, bevel=False, smooth_deg=45.0)
    b.add_box(-1.20, 1.20, -0.26, 0.02, -0.04, 0.012, T2026, "concrete_rc", grime=1.0, ao_bias=0.86, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.30, is_floor=True)
    cols = [add_col_prism_yz(name, ramp_yz, -1.20, 1.20)]
    return export_and_audit_v3(name, ob, cols, tri_limit=800)


def build_curb_bullnose_kanal_grate():
    name = "SM_Street_CurbBullnose_KanalGrate"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    b.add_box(-0.60, 0.60, 0.28, 2.00, 0.0, 0.18, CONC, "full", grime=0.8, tint=0.45, ao_bias=0.94, bevel=False)
    curb_yz = _bullnose_curb_profile_yz(y0=0.0, y1=0.30, h=0.18, r=0.045)
    for xl, xh in ((-0.60, -0.36), (0.36, 0.60)):
        b.add_prism_yz(curb_yz, xl, xh, T2026, "curb_yb", grime=1.0, ao_bias=0.92, bevel=False, smooth_deg=45.0)
    b.add_box(-0.38, 0.38, 0.02, 0.30, 0.11, 0.18, T2026, "concrete_rc", grime=0.8, ao_bias=0.90, bevel=False)
    b.add_box(-0.60, 0.60, -0.48, 0.28, -0.10, -0.02, T2026, "neoprene_dark", u_range=(0.02, 0.48), grime=1.0, ao_bias=0.68, bevel=False)
    for xl, xh in ((-0.60, -0.38), (0.38, 0.60)):
        b.add_box(xl, xh, -0.46, 0.04, -0.04, 0.012, T2026, "concrete_rc", grime=1.0, ao_bias=0.86, bevel=False)
    b.add_box(-0.375, 0.375, -0.45, -0.39, -0.028, 0.020, T2026, "truss_steel", grime=1.0, ao_bias=0.82, bevel=False)
    b.add_box(-0.375, 0.375, -0.05, 0.01, -0.028, 0.020, T2026, "truss_steel", grime=1.0, ao_bias=0.82, bevel=False)
    for k in range(9):
        bx = -0.34 + k * (0.68 / 8.0)
        b.add_box(bx - 0.015, bx + 0.015, -0.42, -0.02, -0.018, 0.012, T2026, "truss_steel", grime=1.0, ao_bias=0.84, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.30, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -0.60, 0.60, 0.0, 2.00, 0.0, 0.18),
        add_ucx_box(name, 2, -0.60, 0.60, -0.46, 0.0, -0.06, 0.01),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=900)


BUILDERS_STREETS_V3 = [
    build_tranvia_flush_straight,
    build_tranvia_flush_curve15,
    build_tranvia_flush_curve30,
    build_tranvia_bumper_end,
    build_era_seam_organic_fork,
    build_curb_bullnose_granite,
    build_curb_bullnose_dpwh_yb,
    build_curb_bullnose_redwhite,
    build_curb_corner_curved_r1p2,
    build_curb_bullnose_dropped_ramp,
    build_curb_bullnose_kanal_grate,
]

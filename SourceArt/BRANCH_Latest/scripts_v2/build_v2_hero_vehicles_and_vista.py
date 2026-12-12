r"""
BRANCH V2 Gate 3B — Flagship Sculpted Hero Vehicles & Manila Bay Skyline Vista Builder (Blender 5.3.1 CPU).

Builds and exports:
  1. Landmarks_V2/SM_Hero_Jeepney_Sarao.fbx    (3,400-4,000 tris, 6.10m L x 1.85m W x 2.40m H EXACT!)
  2. Landmarks_V2/SM_Hero_Tranvia_1896.fbx     (3,600-4,300 tris, 6.40m L x 2.15m W x 3.05m H EXACT!)
  3. FoliageVista_V2/SM_Vista_ManilaBay_Skyline_V2.fbx (< 8,000 tris, R=160-340m Manila Bay + slender skyline!)

Runs 100% on CPU (ZERO OptiX collision with @tex-sculpt-baker!).
"""

import json
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import v2_hero_common as vc  # noqa: E402


# =============================================================================
# 1. SM_Hero_Jeepney_Sarao (6.10m L x 1.85m W x 2.40m H EXACT! 3,400-4,000 tris)
# =============================================================================
def build_hero_jeepney_sarao():
    vc.reset_scene()
    mat = vc.get_pbr_material(
        "M_BRANCH_Hero_Jeepney_V2",
        bc_file="T_BRANCH_Hero_Jeepney_BC.png",
        n_file="T_BRANCH_Hero_Jeepney_N.png",
        orm_file="T_BRANCH_Hero_Jeepney_ORM.png",
    )
    b = vc.HeroMeshBuilder(tile_width=4.0)

    # UV atlas rects (padded for zero mip bleed!)
    UV_SIDE_FULL  = vc.pad_rect((0.00, 0.56, 1.00, 1.00), 0.004)
    UV_SKIRT      = vc.pad_rect((0.00, 0.56, 1.00, 0.755), 0.004)
    UV_BELT       = vc.pad_rect((0.00, 0.755, 1.00, 0.780), 0.002)
    UV_STRIPE     = vc.pad_rect((0.00, 0.780, 1.00, 0.925), 0.004)
    UV_CREAM      = vc.pad_rect((0.02, 0.895, 0.24, 0.922), 0.002)
    UV_CRIMSON    = vc.pad_rect((0.02, 0.945, 0.98, 0.995), 0.003)
    UV_HOOD_TOP   = vc.pad_rect((0.01, 0.44, 0.29, 0.555), 0.003)
    UV_HOOD_VENT  = vc.pad_rect((0.01, 0.305, 0.29, 0.435), 0.003)
    UV_GRILLE     = vc.pad_rect((0.302, 0.305, 0.498, 0.555), 0.003)
    UV_ROUTE      = vc.pad_rect((0.503, 0.445, 0.846, 0.555), 0.003)
    UV_PLATE      = vc.pad_rect((0.854, 0.445, 0.996, 0.555), 0.003)
    UV_GLASS_CURT = vc.pad_rect((0.504, 0.305, 0.756, 0.436), 0.003)
    UV_GLASS_DARK = vc.pad_rect((0.51, 0.308, 0.75, 0.375), 0.003)
    UV_CARGO      = vc.pad_rect((0.764, 0.305, 0.996, 0.436), 0.003)
    UV_CHROME     = vc.pad_rect((0.01, 0.01, 0.21, 0.29), 0.004)
    UV_DIAMOND    = vc.pad_rect((0.225, 0.01, 0.415, 0.29), 0.004)
    UV_TIRE       = vc.pad_rect((0.425, 0.01, 0.535, 0.29), 0.004)
    UV_HUB        = vc.pad_rect((0.543, 0.155, 0.617, 0.295), 0.003)
    UV_MUDFLAP    = vc.pad_rect((0.544, 0.006, 0.616, 0.145), 0.003)
    UV_HEADLIGHT  = vc.pad_rect((0.625, 0.155, 0.695, 0.295), 0.003)
    UV_AMBER      = vc.pad_rect((0.705, 0.155, 0.775, 0.295), 0.003)
    UV_TAILLIGHT  = vc.pad_rect((0.625, 0.008, 0.775, 0.145), 0.003)
    UV_BENCH      = vc.pad_rect((0.785, 0.008, 0.895, 0.292), 0.004)
    UV_UNDER      = vc.pad_rect((0.905, 0.008, 0.995, 0.292), 0.004)

    # -------------------------------------------------------------------------
    # FEATURE 1: Sculpted Narrow Elongated Crowned Hood (Bonnet, W=1.12m -> 0.94m)
    # -------------------------------------------------------------------------
    # Multi-station loft from upright nose (Y=-2.84) back to cowl (Y=-1.26)
    hood_stations = [
        (-2.84, 0.46, 0.54, 1.06, 1.12),  # front nose tip
        (-2.68, 0.48, 0.54, 1.08, 1.15),  # nose crown shoulder
        (-2.10, 0.52, 0.54, 1.13, 1.21),  # mid hood
        (-1.23, 0.56, 0.54, 1.18, 1.255),  # cowl meet (tucked 3cm into salon, zero coplanar face!)
    ]
    hood_rings = []
    for y, hw, z_bot, z_sh, z_cr in hood_stations:
        ring = [
            (-hw * 0.92, y, z_bot),
            (-hw, y, z_bot + 0.18),
            (-hw * 0.98, y, z_sh),
            (-hw * 0.58, y, z_cr - 0.015),
            (0.0, y, z_cr),
            (hw * 0.58, y, z_cr - 0.015),
            (hw * 0.98, y, z_sh),
            (hw, y, z_bot + 0.18),
            (hw * 0.92, y, z_bot),
        ]
        hood_rings.append(ring)
    hood_faces = b.add_loft(hood_rings, uv_rect=UV_HOOD_TOP, smooth=True, grime=0.3)
    # Map top crown faces cleanly along (X, Y) -> UV_HOOD_TOP (shows twin Sarao crimson/gold hood stripes!)
    # and flank faces cleanly along (Y, Z) -> UV_HOOD_VENT (shows 5 recessed cooling louver vents!)
    top_hf = [f for f in hood_faces if f.normal.z > 0.45]
    side_hf = [f for f in hood_faces if abs(f.normal.x) > 0.55]
    b._map_faces_fit_bounds(top_hf, UV_HOOD_TOP, axis_u="x", axis_v="y", flip_v=True)
    b._map_faces_fit_bounds(side_hf, UV_HOOD_VENT, axis_u="y", axis_v="z")

    # 5 physical recessed louver ridge ribs on BOTH hood flanks for crisp raking specular light!
    for sx in (-1.0, 1.0):
        for vi in range(5):
            vz = 0.72 + vi * 0.072
            x_in = sx * 0.51
            x_out = sx * 0.545
            b.add_box(min(x_in, x_out), max(x_in, x_out), -2.46, -1.52, vz, vz + 0.024,
                      UV_CHROME, grime=0.2)

    # -------------------------------------------------------------------------
    # FEATURE 2: Separate Sculpted Half-Moon Front Fenders & Running-Board Steps
    # -------------------------------------------------------------------------
    for sx in (-1.0, 1.0):
        # Curved arched front fender sweeping cleanly over front wheel (Y=-2.15, R=0.38m)
        f_rings = []
        y_center, z_center = -2.15, 0.38
        # 7 stations curving from front fender apron (Y=-2.76) up over wheel arch to running board (Y=-1.52)
        arc_pts = [
            (-2.78, 0.56),
            (-2.66, 0.76),
            (-2.44, 0.88),
            (-2.15, 0.92),
            (-1.84, 0.86),
            (-1.62, 0.68),
            (-1.48, 0.42),
        ]
        x_in = sx * 0.47
        x_mid = sx * 0.74
        x_out = sx * 0.895
        for py, pz in arc_pts:
            # 6-point cross-section (thick rolled steel fender hood!)
            pts_f = [
                (x_in, py, pz - 0.055),
                (x_in, py, pz + 0.01),
                (x_mid, py, pz + 0.045),
                (x_out, py, pz + 0.005),
                (x_out, py, pz - 0.065),
                (x_mid, py, pz - 0.025),
            ]
            if sx < 0:
                pts_f = list(reversed(pts_f))
            f_rings.append(pts_f)
        b.add_loft(f_rings, uv_rect=UV_SKIRT, smooth=True, grime=0.8)

        # Diamond-plate running board step apron beside front cab door (Y=-1.50..-0.68)
        xb0, xb1 = (0.52, 0.88) if sx > 0 else (-0.88, -0.52)
        b.add_box(xb0, xb1, -1.52, -0.66, 0.30, 0.38, UV_DIAMOND, grime=0.9)
        # Chrome skirt trim edge on running board
        xc0, xc1 = (0.86, 0.90) if sx > 0 else (-0.90, -0.86)
        b.add_box(xc0, xc1, -1.52, -0.66, 0.29, 0.39, UV_CHROME, grime=0.7)

    # -------------------------------------------------------------------------
    # FEATURE 3: Iconic Sarao Front Fascia (Tubular Chrome Bumper + 7-Slat Grille + Hooded Headlights)
    # -------------------------------------------------------------------------
    # Front upright 7-slat chrome radiator grille panel (Y=-2.87..-2.81)
    gf = b.add_box(-0.44, 0.44, -2.88, -2.81, 0.56, 1.07, UV_GRILLE, grime=0.4)
    front_gf = [f for f in gf if f.normal.y < -0.7]
    b._map_faces_fit_bounds(front_gf, UV_GRILLE, axis_u="x", axis_v="z")
    # 7 physical 3D vertical chrome grille ribs standing proud by 16mm
    for si in range(7):
        gx = -0.33 + si * 0.11
        b.add_box(gx - 0.015, gx + 0.015, -2.90, -2.86, 0.60, 0.99, UV_CHROME, grime=0.3)

    # Wrap-around twin horizontal tubular chrome front bumper bars (Y=-3.05!)
    for bz in (0.37, 0.52):
        bumper_pts = [
            (-0.892, -2.68, bz),
            (-0.865, -2.95, bz),
            (-0.68, -3.015, bz),
            (0.00, -3.018, bz),
            (0.68, -3.015, bz),
            (0.865, -2.95, bz),
            (0.892, -2.68, bz),
        ]
        b.add_tube(bumper_pts, radius=0.031, segs=8, uv_rect=UV_CHROME, grime=0.7)
    # Twin vertical chrome bumper override guards ("bullbar horns")
    for gx in (-0.36, 0.36):
        b.add_tube([(gx, -3.01, 0.31), (gx, -3.02, 0.44), (gx, -2.98, 0.64)],
                   radius=0.028, segs=8, uv_rect=UV_CHROME, grime=0.6)

    # Dual round hooded headlights + chrome eyebrow bezels + amber shoulder turn signals
    for sx in (-1.0, 1.0):
        hx = sx * 0.59
        # Cylindrical chrome headlight housing along Y
        hl_prof = [
            (0.0, -2.68), (0.095, -2.68), (0.105, -2.78), (0.105, -2.86),
            (0.088, -2.86), (0.088, -2.84), (0.0, -2.84),
        ]
        hl_fs = b.add_lathe(hl_prof, segs=12, center_xy=(hx, 0.89), uv_rect=UV_CHROME, axis="Y", grime=0.3)
        # Front glass lens faces mapped to UV_HEADLIGHT
        lens_fs = [f for f in hl_fs if f.normal.y < -0.8 and f.calc_center_median().y < -2.82]
        b._map_faces_fit_bounds(lens_fs, UV_HEADLIGHT, axis_u="x", axis_v="z")
        # Hooded chrome "eyebrow" visor lip over top half of each headlight
        b.add_box(hx - 0.10, hx + 0.10, -2.91, -2.82, 0.96, 0.995, UV_CHROME, grime=0.2)
        # Round amber turn signal atop inner fender shoulder
        ax = sx * 0.76
        ts_prof = [(0.0, -2.62), (0.048, -2.62), (0.048, -2.72), (0.0, -2.72)]
        ts_fs = b.add_lathe(ts_prof, segs=10, center_xy=(ax, 0.95), uv_rect=UV_AMBER, axis="Y", grime=0.2)

    # -------------------------------------------------------------------------
    # FEATURE 4: 3 Sculpted Chrome Galloping Hood Horses + Twin Chrome Whip Antennas!
    # -------------------------------------------------------------------------
    # Clean leaping-horse silhouette profile in YZ plane (0.18m H x 0.24m L), extruded 32mm thick!
    horse_poly_yz = [
        (-0.08, 0.00),  # plinth rear
        (0.08, 0.00),   # plinth front
        (0.06, 0.05),   # belly
        (0.11, 0.09),   # leaping forelegs extended forward (-Y is forward, so invert below!)
        (0.10, 0.12),   # chest
        (0.06, 0.175),  # arched neck & head
        (0.11, 0.16),   # muzzle
        (0.03, 0.18),   # ears/crest
        (-0.01, 0.13),  # withers
        (-0.08, 0.125), # croup
        (-0.13, 0.10),  # flowing tail
        (-0.09, 0.07),  # hindquarter
        (-0.11, 0.03),  # hind hoof
    ]
    # Note: forward is -Y, so negate Y coordinate of horse profile so horses gallop toward -Y!
    for hx, hy, hz in ((-0.22, -2.44, 1.14), (0.00, -2.54, 1.16), (0.22, -2.44, 1.14)):
        pts_h = [(hy - py, hz + pz) for py, pz in horse_poly_yz]
        b.add_extruded_poly_2d(pts_h, (hx - 0.016, hx + 0.016), plane="YZ",
                               uv_rect=UV_CHROME, smooth=False, grime=0.0)
        # Small chrome pedestal bar under horse
        b.add_box(hx - 0.022, hx + 0.022, hy - 0.09, hy + 0.09, hz - 0.02, hz + 0.01, UV_CHROME, grime=0.0)

    # Twin angled chrome whip antennas (Ø26mm mobile anti-shimmer!) from front fender tips
    for sx in (-1.0, 1.0):
        ant_pts = [
            (sx * 0.78, -2.66, 0.86),
            (sx * 0.82, -2.52, 1.24),
            (sx * 0.84, -2.30, 1.62),
            (sx * 0.85, -2.06, 1.88),
        ]
        b.add_tube(ant_pts, radius=0.014, segs=6, uv_rect=UV_CHROME, grime=0.0)
        # Decorative pennant ball finial
        b.add_lathe([(0.0, 1.85), (0.026, 1.88), (0.0, 1.91)], segs=8,
                    center_xy=(sx * 0.85, -2.06), uv_rect=UV_CRIMSON, grime=0.0)

    # -------------------------------------------------------------------------
    # FEATURE 5: 18-deg Raked Split Windshield + Bisera Sun Visor + Route Placard + Chrome Mirrors
    # -------------------------------------------------------------------------
    # Sloped windshield frame & opaque smoky glass core (Y=-1.26 at Z=1.22 -> Y=-1.01 at Z=1.99, ~18 deg!)
    ws_rings = [
        # Bottom cowl base (Y=-1.25, Z=1.245 -> 5mm clear of salon top!)
        [(-0.82, -1.25, 1.245), (0.82, -1.25, 1.245), (0.82, -0.96, 1.245), (-0.82, -0.96, 1.245)],
        # Top roof header (Y=-1.00, Z=1.975)
        [(-0.80, -1.00, 1.975), (0.80, -1.00, 1.975), (0.80, -0.94, 1.975), (-0.80, -0.94, 1.975)],
    ]
    ws_fs = b.add_loft(ws_rings, uv_rect=UV_GLASS_DARK, smooth=False, grime=0.0)
    # Front glass faces mapped to UV_GLASS_DARK
    # Left, center (split!), and right windshield A-pillars (raked 18 deg, staggered 10mm clear of glass!)
    for px in (-0.835, 0.0, 0.835):
        hw_p = 0.048 if abs(px) > 0.5 else 0.030
        p_rings = [
            [(px - hw_p, -1.29, 1.21), (px + hw_p, -1.29, 1.21), (px + hw_p, -1.16, 1.21), (px - hw_p, -1.16, 1.21)],
            [(px - hw_p, -1.04, 1.98), (px + hw_p, -1.04, 1.98), (px + hw_p, -0.92, 1.98), (px - hw_p, -0.92, 1.98)],
        ]
        b.add_loft(p_rings, uv_rect=UV_CREAM, smooth=False, grime=0.0)
    # Overhanging painted metal sun visor (bisera, 0.24m projection!)
    bis_rings = [
        [(-0.86, -1.02, 1.97), (0.86, -1.02, 1.97), (0.86, -1.02, 2.04), (-0.86, -1.02, 2.04)],
        [(-0.82, -1.29, 1.88), (0.82, -1.29, 1.88), (0.82, -1.29, 1.93), (-0.82, -1.29, 1.93)],
    ]
    b.add_loft(bis_rings, uv_rect=UV_CRIMSON, smooth=False, grime=0.0)
    # Route signboard placard (QUIAPO - CARRIEDO - ESCOLTA) cleanly visible on lower right windshield!
    rp_rings = [
        [(0.06, -1.255, 1.26), (0.74, -1.255, 1.26), (0.74, -1.21, 1.26), (0.06, -1.21, 1.26)],
        [(0.06, -1.195, 1.45), (0.74, -1.195, 1.45), (0.74, -1.15, 1.45), (0.06, -1.15, 1.45)],
    ]
    rp_fs = b.add_loft(rp_rings, uv_rect=UV_ROUTE, smooth=False, grime=0.0)
    b._map_faces_fit_bounds([f for f in rp_fs if f.normal.y < -0.5], UV_ROUTE, axis_u="x", axis_v="z")

    # Wide chrome truck side mirrors (reaching exact X = +-0.925m -> W = 1.85m EXACT!)
    for sx in (-1.0, 1.0):
        b.add_tube([(sx * 0.84, -1.14, 1.38), (sx * 0.91, -1.16, 1.42), (sx * 0.91, -1.16, 1.72), (sx * 0.83, -1.06, 1.76)],
                   radius=0.014, segs=6, uv_rect=UV_CHROME, grime=0.0)
        mx0, mx1 = (0.875, 0.925) if sx > 0 else (-0.925, -0.875)
        b.add_box(mx0, mx1, -1.21, -1.12, 1.44, 1.70, UV_CHROME, grime=0.0)

    # -------------------------------------------------------------------------
    # FEATURE 6 & 8: Sculpted Salon Lower Fluted Stainless Skirt + Racing Stripes + Opaque Cabin
    # -------------------------------------------------------------------------
    # Lower salon body loft with subtle tumblehome curve (Y=-1.26..+2.78, Z=0.34..1.24m)
    # Split left & right outer side shells so the rear U-archway (Y=+2.14..+2.78) is cleanly recessed!
    # Main front-to-mid lower solid body (Y=-1.26..+2.14)
    sal_rings = []
    for y in (-1.26, -0.30, 0.70, 1.70, 2.14):
        ring = [
            (-0.82, y, 0.34),
            (-0.88, y, 0.62),
            (-0.88, y, 1.18),
            (-0.85, y, 1.24),
            (0.85, y, 1.24),
            (0.88, y, 1.18),
            (0.88, y, 0.62),
            (0.82, y, 0.34),
        ]
        sal_rings.append(ring)
    sal_fs = b.add_loft(sal_rings, uv_rect=UV_SKIRT, smooth=False, grime=0.75)
    # Map left & right side walls smoothly along Y -> UV_SKIRT (lower) and UV_STRIPE (upper)!
    b._map_faces_fit_bounds([f for f in sal_fs if abs(f.normal.x) > 0.65],
                            vc.pad_rect((0.0, 0.56, 0.84, 0.90), 0.004), axis_u="y", axis_v="z")

    # Raised chrome waist belt molding strip along both salon flanks (Z=1.15..1.215, 12mm proud!)
    for sx in (-1.0, 1.0):
        bx0, bx1 = (0.875, 0.90) if sx > 0 else (-0.90, -0.875)
        b.add_box(bx0, bx1, -1.25, 2.77, 1.15, 1.215, UV_BELT, grime=0.2)

    # 100% Opaque Dark Anti-Pixel-Peek Upper Cabin Core (Y=-0.99..+2.12, Z=1.24..1.95m)
    # Recessed 9cm inside outer pillars so window bays have real 3D relief & ZERO coplanar z-fighting!
    cab_fs = b.add_box(-0.77, 0.77, -0.99, 2.12, 1.24, 1.95, UV_GLASS_CURT, grime=0.0)
    b._map_faces_fit_bounds([f for f in cab_fs if abs(f.normal.x) > 0.7], UV_GLASS_CURT, axis_u="y", axis_v="z")
    # Dark interior rear bulkhead facing out the rear archway (Y=+2.12)
    b._map_faces_fit_bounds([f for f in cab_fs if f.normal.y > 0.7], UV_UNDER, axis_u="x", axis_v="z")

    # Outer side window pillars (5 pillars per flank creating 4 crisp recessed passenger window bays!)
    pillar_ys = (-0.98, -0.22, 0.56, 1.34, 2.08, 2.69)
    for sx in (-1.0, 1.0):
        px0, px1 = (0.78, 0.865) if sx > 0 else (-0.865, -0.78)
        for py in pillar_ys:
            hw_y = 0.080 if py > 2.5 else 0.052
            b.add_box(px0, px1, py - hw_y, py + hw_y, 1.23, 1.96, UV_CREAM, grime=0.0)
        # Upper roof-rail painted crimson/gold header strip above windows (staggered 8mm proud -> 0 z-fight!)
        hx0, hx1 = (0.79, 0.878) if sx > 0 else (-0.878, -0.79)
        b.add_box(hx0, hx1, -1.01, 2.77, 1.88, 1.985, UV_CRIMSON, grime=0.0)
        # Twin horizontal polished stainless safety window bars (Ø28mm — mobile anti-shimmer!)
        for bar_z in (1.36, 1.50):
            b.add_tube([(sx * 0.855, -0.96, bar_z), (sx * 0.855, 2.72, bar_z)],
                       radius=0.014, segs=6, uv_rect=UV_CHROME, grime=0.0)

    # -------------------------------------------------------------------------
    # FEATURE 9: Open U-Shaped Rear Boarding Arch + Twin Grab-Poles + Facing Benches + Step-Board
    # -------------------------------------------------------------------------
    # Left & Right Rear Cheek Walls framing the 0.96m-wide recessed boarding archway (Y=+2.15..+2.78)
    for sx in (-1.0, 1.0):
        rx0, rx1 = (0.48, 0.872) if sx > 0 else (-0.872, -0.48)
        chk_fs = b.add_box(rx0, rx1, 2.15, 2.78, 0.35, 1.91, UV_CREAM, grime=0.7)
        b._map_faces_fit_bounds([f for f in chk_fs if abs(f.normal.x) > 0.7],
                                vc.pad_rect((0.84, 0.56, 1.00, 0.92), 0.004), axis_u="y", axis_v="z")
        b._map_faces_fit_bounds([f for f in chk_fs if f.normal.y > 0.7], UV_SKIRT, axis_u="x", axis_v="z")
        # Facing tufted burgundy vinyl passenger bench ends visible inside rear arch!
        bx0, bx1 = (0.34, 0.475) if sx > 0 else (-0.475, -0.34)
        b.add_box(bx0, bx1, 2.155, 2.66, 0.52, 0.65, UV_BENCH, grime=0.2)
        # Bench backrest cushion against cheek inner face (staggered clear of cheek X=0.48!)
        bbx0, bbx1 = (0.415, 0.475) if sx > 0 else (-0.475, -0.415)
        b.add_box(bbx0, bbx1, 2.165, 2.65, 0.66, 1.16, UV_BENCH, grime=0.1)
        # Twin vertical polished stainless rear boarding grab-poles (Ø36mm!)
        b.add_tube([(sx * 0.49, 2.78, 0.42), (sx * 0.49, 2.83, 0.65),
                    (sx * 0.49, 2.83, 1.72), (sx * 0.49, 2.78, 1.90)],
                   radius=0.018, segs=8, uv_rect=UV_CHROME, grime=0.3)
        # Ruby-red rear tail light cluster on rear cheeks
        tx0, tx1 = (0.58, 0.80) if sx > 0 else (-0.80, -0.58)
        b.add_box(tx0, tx1, 2.785, 2.825, 0.62, 0.78, UV_TAILLIGHT, grime=0.3)

    # Rear top lintel & floor sill closing the U-archway cleanly (staggered 5mm -> 0 z-fight!)
    b.add_box(-0.84, 0.84, 2.16, 2.76, 1.87, 1.975, UV_CRIMSON, grime=0.0)
    b.add_box(-0.47, 0.47, 2.13, 2.77, 0.35, 0.42, UV_DIAMOND, grime=0.8)
    # Checkered diamond-plate rear boarding step-board reaching exact Y=+3.05m!
    b.add_box(-0.76, 0.76, 2.775, 3.05, 0.28, 0.345, UV_DIAMOND, grime=0.9)
    # Rear tubular chrome bumper bar + MNL 896 license plate
    b.add_tube([(-0.88, 2.78, 0.38), (-0.84, 3.02, 0.38), (0.84, 3.02, 0.38), (0.88, 2.78, 0.38)],
               radius=0.026, segs=8, uv_rect=UV_CHROME, grime=0.8)
    pl_fs = b.add_box(-0.18, 0.18, 2.785, 2.82, 1.92, 2.02, UV_PLATE, grime=0.0)
    b._map_faces_fit_bounds([f for f in pl_fs if f.normal.y > 0.7], UV_PLATE, axis_u="x", axis_v="z", flip_u=True)

    # -------------------------------------------------------------------------
    # FEATURE 7: 4 Sculpted Tires + Rolled Stainless Rear Wheel Arches + Black Rubber Mudflaps
    # -------------------------------------------------------------------------
    wheel_r = 0.38
    wheel_w = 0.24
    # Front wheelbase Y=-2.15, Rear wheelbase Y=+1.30 (wheelbase = 3.45m EXACT!)
    # segs=16 (multiple of 4!) guarantees bottom tire vertex rests dead-flush on Z = 0.000m!
    for wy in (-2.15, 1.30):
        for sx in (-1.0, 1.0):
            wx = sx * 0.75
            b.add_cylinder_wheel((wx, wy, wheel_r), radius=wheel_r, width=wheel_w, segs=16, axis="X",
                                 tread_rect=UV_TIRE, hub_rect=UV_HUB, grime=1.0)
    # Embossed semi-circular rolled stainless rear wheel arch flares + black rubber mudflaps!
    for sx in (-1.0, 1.0):
        arch_pts = []
        for k in range(7):
            ang = math.pi * k / 6.0
            ay = 1.30 - 0.45 * math.cos(ang)
            az = 0.38 + 0.43 * math.sin(ang)
            arch_pts.append((sx * 0.885, ay, az))
        b.add_tube(arch_pts, radius=0.032, segs=6, uv_rect=UV_CHROME, grime=0.7)
        # Angled matte-black rubber mudflap behind each rear tire
        fx0, fx1 = (0.62, 0.87) if sx > 0 else (-0.87, -0.62)
        mf = b.add_box(fx0, fx1, 1.76, 1.80, 0.13, 0.44, UV_MUDFLAP, grime=1.0)
        b._map_faces_fit_bounds([f for f in mf if f.normal.y > 0.6], UV_MUDFLAP, axis_u="x", axis_v="z")

    # -------------------------------------------------------------------------
    # ANTI-ANKLE CHASSIS UNDER-SKIRT (100% opaque under-body blocker!)
    # -------------------------------------------------------------------------
    b.add_box(-0.62, 0.62, -2.55, 2.60, 0.02, 0.36, UV_UNDER, grime=1.0)

    # -------------------------------------------------------------------------
    # FEATURE 10: Crowned Cambered Roof + Chrome Tubular Luggage Rack & Cargo (Z = 2.400m EXACT!)
    # -------------------------------------------------------------------------
    roof_rings = []
    for y in (-1.02, -0.20, 0.85, 1.90, 2.78):
        ring = [
            (-0.86, y, 2.01),
            (-0.68, y, 2.085),
            (0.00, y, 2.12),
            (0.68, y, 2.085),
            (0.86, y, 2.01),
            (0.86, y, 1.98),
            (-0.86, y, 1.98),
        ]
        roof_rings.append(ring)
    b.add_loft(roof_rings, uv_rect=UV_CREAM, smooth=True, grime=0.0)

    # Welded chrome tubular luggage rack gallery (estribo) around roof perimeter (Z=2.30m)
    rack_loop = [
        (-0.74, -0.78, 2.30), (0.74, -0.78, 2.30),
        (0.74, 2.58, 2.30), (-0.74, 2.58, 2.30),
    ]
    b.add_tube(rack_loop, radius=0.018, segs=6, uv_rect=UV_CHROME, closed_loop=True, grime=0.0)
    # 8 rack vertical stanchions anchored into roof
    for ry in (-0.76, 0.35, 1.48, 2.56):
        for sx in (-1.0, 1.0):
            b.add_tube([(sx * 0.74, ry, 2.06), (sx * 0.74, ry, 2.31)],
                       radius=0.016, segs=6, uv_rect=UV_CHROME, grime=0.0)
    # Sculpted low canvas-strapped roof cargo bundle hitting EXACT Z = 2.400m (>= 2.35m TPS anti-peek!)
    cargo_rings = [
        [(-0.66, -0.58, 2.11), (-0.64, -0.58, 2.34), (-0.36, -0.58, 2.39),
         (0.00, -0.58, 2.400), (0.36, -0.58, 2.39), (0.64, -0.58, 2.34), (0.66, -0.58, 2.11)],
        [(-0.66, 0.85, 2.11), (-0.64, 0.85, 2.35), (-0.36, 0.85, 2.395),
         (0.00, 0.85, 2.400), (0.36, 0.85, 2.395), (0.64, 0.85, 2.35), (0.66, 0.85, 2.11)],
        [(-0.66, 2.32, 2.11), (-0.64, 2.32, 2.33), (-0.36, 2.32, 2.385),
         (0.00, 2.32, 2.395), (0.36, 2.32, 2.385), (0.64, 2.32, 2.33), (0.66, 2.32, 2.11)],
    ]
    b.add_loft(cargo_rings, uv_rect=UV_CARGO, smooth=True, grime=0.0)

    ob = b.to_object("SM_Hero_Jeepney_Sarao", [mat])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    # Convex UCX cover hull matching exact 2.40m anti-TPS-peek envelope
    ucx1 = vc.add_ucx_box("SM_Hero_Jeepney_Sarao", 1, -0.90, 0.90, -1.25, 3.05, 0.00, 2.40)
    ucx2 = vc.add_ucx_box("SM_Hero_Jeepney_Sarao", 2, -0.90, 0.90, -3.05, -1.25, 0.00, 1.32)

    audit = vc.audit_buried_ao_and_geometry(ob)
    w, l, h = audit["dims_xyz"]
    assert abs(l - 6.10) <= 0.04, f"Jeepney length mismatch: {l} (expected 6.10)"
    assert abs(w - 1.85) <= 0.04, f"Jeepney width mismatch: {w} (expected 1.85)"
    assert abs(h - 2.40) <= 0.02, f"Jeepney height mismatch: {h} (expected 2.40)"
    assert 3400 <= audit["tris"] <= 4000, f"Jeepney tris out of target range [3400,4000]: {audit['tris']}"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Hero_Jeepney_Sarao.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1, ucx2], fbx_path, save_blend_name="SM_Hero_Jeepney_Sarao.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 2. SM_Hero_Tranvia_1896 (6.40m L x 2.15m W x 3.05m H EXACT! ZERO FAKE HOOD!)
# =============================================================================
def build_hero_tranvia_1896():
    vc.reset_scene()
    mat = vc.get_pbr_material(
        "M_BRANCH_Hero_Tranvia_V2",
        bc_file="T_BRANCH_Hero_Tranvia_BC.png",
        n_file="T_BRANCH_Hero_Tranvia_N.png",
        orm_file="T_BRANCH_Hero_Tranvia_ORM.png",
    )
    b = vc.HeroMeshBuilder(tile_width=4.0)

    UV_HULL       = vc.pad_rect((0.00, 0.56, 1.00, 0.78), 0.004)
    UV_UPPER_TRIM = vc.pad_rect((0.00, 0.78, 1.00, 0.95), 0.004)
    UV_EAVE       = vc.pad_rect((0.00, 0.95, 1.00, 1.00), 0.002)
    UV_WIN_PERS   = vc.pad_rect((0.004, 0.285, 0.336, 0.555), 0.003)
    UV_CLER       = vc.pad_rect((0.344, 0.285, 0.516, 0.555), 0.003)
    UV_HEADER     = vc.pad_rect((0.525, 0.445, 0.995, 0.555), 0.003)
    UV_ROOF       = vc.pad_rect((0.525, 0.285, 0.995, 0.436), 0.004)
    UV_BRASS      = vc.pad_rect((0.005, 0.005, 0.115, 0.275), 0.003)
    UV_LENS       = vc.pad_rect((0.125, 0.145, 0.215, 0.275), 0.003)
    UV_BOGIE      = vc.pad_rect((0.225, 0.008, 0.495, 0.275), 0.004)
    UV_WHEEL      = vc.pad_rect((0.505, 0.008, 0.695, 0.275), 0.004)
    UV_IRON       = vc.pad_rect((0.705, 0.145, 0.875, 0.275), 0.004)
    UV_OAK        = vc.pad_rect((0.705, 0.006, 0.875, 0.135), 0.004)
    UV_UNDER      = vc.pad_rect((0.885, 0.008, 0.995, 0.275), 0.004)

    # -------------------------------------------------------------------------
    # FEATURE 1: Curved Tumblehome Varnished Mahogany Lower Hull (Y in [-2.35, +2.35])
    # -------------------------------------------------------------------------
    # Authentic curved inward-sweeping lower coach skirt (W = 2.15m at waist belt, 1.84m at sill!)
    hull_rings = []
    for y in (-2.35, -1.15, 1.15, 2.35):
        ring = [
            (-0.90, y, 0.56),
            (-1.01, y, 0.74),
            (-1.075, y, 1.06),
            (-1.075, y, 1.38),
            (-1.02, y, 1.44),
            (1.02, y, 1.44),
            (1.075, y, 1.38),
            (1.075, y, 1.06),
            (1.01, y, 0.74),
            (0.90, y, 0.56),
        ]
        hull_rings.append(ring)
    hull_fs = b.add_loft(hull_rings, uv_rect=UV_HULL, smooth=True, grime=0.45)
    # Fix left/right U direction so '1896' crest reads right-way-round on BOTH flanks!
    b._map_faces_fit_bounds([f for f in hull_fs if f.normal.x > 0.55], UV_HULL, axis_u="y", axis_v="z", flip_u=False)
    b._map_faces_fit_bounds([f for f in hull_fs if f.normal.x < -0.55], UV_HULL, axis_u="y", axis_v="z", flip_u=True)

    # -------------------------------------------------------------------------
    # FEATURE 3: 6 Arched Side Windows w/ Recessed Half-Drawn Persianas + Opaque Amber Glass
    # -------------------------------------------------------------------------
    # 100% Opaque recessed cabin window core (X in [-0.93, +0.93], Y in [-2.33, +2.33], Z=1.43..2.42m)
    # ZERO cross-cabin pixel-peeks & staggered cleanly clear of pillars!
    win_core = b.add_box(-0.93, 0.93, -2.33, 2.33, 1.43, 2.42, UV_WIN_PERS, grime=0.0)
    # Remap each of the 6 side window bays separately on the side wall via 6 clean inset window panels!
    bay_len = 4.56 / 6.0  # 0.76m per bay
    for sx in (-1.0, 1.0):
        # 6 sculpted arched window inserts sitting proud of core by 2cm, recessed 8cm behind outer pillars!
        for bi in range(6):
            ya = -2.28 + bi * bay_len + 0.060
            yb = -2.28 + (bi + 1) * bay_len - 0.060
            wx0, wx1 = (0.938, 0.985) if sx > 0 else (-0.985, -0.938)
            wf = b.add_box(wx0, wx1, ya, yb, 1.45, 2.36, UV_WIN_PERS, grime=0.0)
            b._map_faces_fit_bounds([f for f in wf if abs(f.normal.x) > 0.7], UV_WIN_PERS, axis_u="y", axis_v="z")
            # Curved wooden window arch header mold at top of each bay (3-seg arched spandrel!)
            ym = 0.5 * (ya + yb)
            arch_pts = [
                (sx * 1.035, ya - 0.015, 2.22),
                (sx * 1.035, ya + 0.12, 2.35),
                (sx * 1.035, ym, 2.385),
                (sx * 1.035, yb - 0.12, 2.35),
                (sx * 1.035, yb + 0.015, 2.22),
            ]
            b.add_tube(arch_pts, radius=0.024, segs=4, uv_rect=UV_EAVE, grime=0.0)

        # 7 vertical carved teak/cream window pillars dividing the 6 bays
        px0, px1 = (0.945, 1.055) if sx > 0 else (-1.055, -0.945)
        for pi in range(7):
            py = -2.28 + pi * bay_len
            hw = 0.072 if pi in (0, 6) else 0.050
            b.add_box(px0, px1, py - hw, py + hw, 1.45, 2.46, UV_UPPER_TRIM, grime=0.0)
        # Upper carved mahogany eave cornice fascia along side (staggered 8mm proud -> 0 z-fight!)
        ex0, ex1 = (0.96, 1.068) if sx > 0 else (-1.068, -0.96)
        b.add_box(ex0, ex1, -2.37, 2.37, 2.38, 2.485, UV_EAVE, grime=0.0)
        # Window sill waist rail molding (staggered 8mm proud!)
        wx_a, wx_b = (0.96, 1.074) if sx > 0 else (-1.074, -0.96)
        b.add_box(wx_a, wx_b, -2.37, 2.37, 1.385, 1.445, UV_EAVE, grime=0.1)

    # -------------------------------------------------------------------------
    # FEATURE 4 & 9: Symmetrical Curved 3-Pane Bow Vestibules + Recessed Stepwells + ESCOLTA Header
    # -------------------------------------------------------------------------
    for sy in (-1.0, 1.0):
        # Curved bow-front mahogany dash apron (Y = +-2.35 -> +-2.92, curving smoothly in X!)
        # 5-point curved arc across X: [-0.88, -0.58, 0.0, +0.58, +0.88]
        bow_x = (-0.84, -0.52, 0.00, 0.52, 0.84)
        bow_y = (2.68, 2.86, 2.93, 2.86, 2.68)
        # Lower curved bow bulkhead (Z=0.58..1.44m, tumblehome curve!)
        dash_rings = []
        for z_h, scale_r in ((0.58, 0.90), (0.85, 0.97), (1.18, 1.00), (1.44, 0.99)):
            ring = []
            # Outer arc
            for bx, by in zip(bow_x, bow_y):
                ring.append((bx * scale_r, sy * (2.35 + (by - 2.35) * scale_r), z_h))
            # Back close at main cabin end (Y=+-2.34)
            ring.append((0.84 * scale_r, sy * 2.32, z_h))
            ring.append((-0.84 * scale_r, sy * 2.32, z_h))
            if sy < 0:
                ring = list(reversed(ring))
            dash_rings.append(ring)
        df = b.add_loft(dash_rings, uv_rect=UV_HULL, smooth=True, grime=0.45)
        b._map_faces_fit_bounds([f for f in df if abs(f.normal.y) > 0.45], UV_HULL, axis_u="x", axis_v="z")

        # Curved 3-pane opaque vestibule windshield core (Z=1.44..2.38m)
        glass_rings = []
        for z_h in (1.44, 2.38):
            ring = []
            for bx, by in zip(bow_x, bow_y):
                ring.append((bx * 0.95, sy * (2.35 + (by - 2.35) * 0.94), z_h))
            ring.append((0.78, sy * 2.32, z_h))
            ring.append((-0.78, sy * 2.32, z_h))
            if sy < 0:
                ring = list(reversed(ring))
            glass_rings.append(ring)
        gf = b.add_loft(glass_rings, uv_rect=UV_WIN_PERS, smooth=False, grime=0.0)
        b._map_faces_fit_bounds([f for f in gf if abs(f.normal.y) > 0.45], UV_WIN_PERS, axis_u="x", axis_v="z")

        # 4 vertical vestibule window mullions (solid colonial ivory wood band -> 0 stripe rings!)
        UV_CREAM_POST = vc.pad_rect((0.04, 0.80, 0.11, 0.93), 0.004)
        for bx, by in ((-0.82, 2.68), (-0.42, 2.88), (0.42, 2.88), (0.82, 2.68)):
            b.add_tube([(bx, sy * by, 1.42), (bx, sy * by, 2.48)],
                       radius=0.032, segs=6, uv_rect=UV_CREAM_POST, grime=0.0)

        # Curved gilded destination header placard: "ESCOLTA - STA. CRUZ" (Z=2.36..2.56m)
        hdr_rings = []
        for z_h in (2.35, 2.55):
            ring = [
                (-0.62, sy * 2.84, z_h),
                (-0.28, sy * 2.94, z_h),
                (0.28, sy * 2.94, z_h),
                (0.62, sy * 2.84, z_h),
                (0.58, sy * 2.74, z_h),
                (-0.58, sy * 2.74, z_h),
            ]
            if sy < 0:
                ring = list(reversed(ring))
            hdr_rings.append(ring)
        hf = b.add_loft(hdr_rings, uv_rect=UV_HEADER, smooth=False, grime=0.0)
        b._map_faces_fit_bounds([f for f in hf if sy * f.normal.y > 0.5],
                                UV_HEADER, axis_u="x", axis_v="z", flip_u=(sy > 0))

        # Recessed corner oak entry stepwells + vertical brass grab-handles + wrought-iron accordion gates
        for sx in (-1.0, 1.0):
            # Twin oak boarding steps + vertical riser backing connected solidly into hull (ZERO floating!)
            sx0, sx1 = (0.76, 1.01) if sx > 0 else (-1.01, -0.76)
            sy0, sy1 = sorted((sy * 2.34, sy * 2.66))
            b.add_box(sx0, sx1, sy0, sy1, 0.34, 0.42, UV_OAK, grime=0.85)
            b.add_box(sx0, sx1, sy0, sy1, 0.50, 0.585, UV_OAK, grime=0.65)
            # Riser backing plate joining lower step cleanly to upper step & dash
            rs0, rs1 = (0.75, 0.84) if sx > 0 else (-0.84, -0.75)
            b.add_box(rs0, rs1, sy0 + 0.01, sy1 - 0.01, 0.36, 0.62, UV_IRON, grime=0.80)
            # Wrought-iron accordion entry gate bars tucked neatly in vestibule entry
            for gi in range(3):
                gy = sy * (2.40 + gi * 0.085)
                b.add_tube([(sx * 0.90, gy, 0.58), (sx * 0.90, gy, 1.38)],
                           radius=0.014, segs=4, uv_rect=UV_IRON, grime=0.4)
            # Curved vertical polished brass boarding grab-handle (Ø30mm!)
            b.add_tube([(sx * 0.96, sy * 2.36, 0.68), (sx * 1.04, sy * 2.38, 0.85),
                        (sx * 1.04, sy * 2.38, 1.58), (sx * 0.96, sy * 2.36, 1.72)],
                       radius=0.015, segs=6, uv_rect=UV_BRASS, grime=0.1)

        # ---------------------------------------------------------------------
        # FEATURE 5: Prominent Centered Spun-Brass Headlamp + Foot Gong (Campanilla)
        # ---------------------------------------------------------------------
        hl_prof = [
            (0.0, sy * 2.86), (0.125, sy * 2.86), (0.140, sy * 2.96),
            (0.140, sy * 3.04), (0.120, sy * 3.04), (0.0, sy * 3.02),
        ]
        if sy < 0:
            hl_prof = list(reversed(hl_prof))
        hl_fs = b.add_lathe(hl_prof, segs=10, center_xy=(0.0, 1.06), uv_rect=UV_BRASS, axis="Y", grime=0.1)
        lens_fs = [f for f in hl_fs if sy * f.normal.y > 0.75 and abs(f.calc_center_median().y) > 2.98]
        b._map_faces_fit_bounds(lens_fs, UV_LENS, axis_u="x", axis_v="z")
        # Brass mounting ring & mechanical foot gong under vestibule dash
        b.add_lathe([(0.0, 0.44), (0.10, 0.46), (0.11, 0.52), (0.0, 0.56)],
                    segs=10, center_xy=(0.24 * sy, sy * 2.66), uv_rect=UV_BRASS, grime=0.6)

        # ---------------------------------------------------------------------
        # FEATURE 6: Slatted Forged-Iron & Wood Cowcatcher (Lifeguard Fender -> Y = +-3.20m!)
        # ---------------------------------------------------------------------
        # Triangular prow bar frame reaching exact Y = +-3.200m
        cc_pts = [
            (-0.76, sy * 2.82, 0.14),
            (0.00, sy * 3.182, 0.14),
            (0.76, sy * 2.82, 0.14),
        ]
        b.add_tube(cc_pts, radius=0.018, segs=6, uv_rect=UV_IRON, grime=1.0)
        cc_top = [
            (-0.76, sy * 2.74, 0.42),
            (0.00, sy * 2.94, 0.42),
            (0.76, sy * 2.74, 0.42),
        ]
        b.add_tube(cc_top, radius=0.018, segs=6, uv_rect=UV_IRON, grime=0.8)
        # 5 slanted lifeguard slats joining bottom prow to top bar
        for k in range(5):
            t = -1.0 + 2.0 * k / 4.0
            sx_s = t * 0.66
            yb_s = sy * (3.17 - abs(t) * 0.34)
            yt_s = sy * (2.93 - abs(t) * 0.18)
            b.add_tube([(sx_s, yb_s, 0.14), (sx_s, yt_s, 0.42)],
                       radius=0.015, segs=6, uv_rect=UV_IRON, grime=0.9)

    # -------------------------------------------------------------------------
    # FEATURE 2 & 8: Stepped Louvered Clerestory (Monitor) Roof + Swivel Trolley Turret (3.05m EXACT!)
    # -------------------------------------------------------------------------
    # Main sweeping curved lower roof deck overhanging vestibules (Y in [-2.96, +2.96], Z=2.48..2.66m)
    mroof_stations = [
        (-2.96, 0.72, 2.49, 2.58),
        (-2.68, 0.98, 2.48, 2.63),
        (-2.25, 1.07, 2.48, 2.65),
        (0.00,  1.07, 2.48, 2.65),
        (2.25,  1.07, 2.48, 2.65),
        (2.68,  0.98, 2.48, 2.63),
        (2.96,  0.72, 2.49, 2.58),
    ]
    mr_rings = []
    for y, hw, z_eave, z_cr in mroof_stations:
        ring = [
            (-hw, y, z_eave),
            (-hw * 0.86, y, z_eave + 0.08),
            (-hw * 0.56, y, z_cr - 0.01),
            (0.0, y, z_cr),
            (hw * 0.56, y, z_cr - 0.01),
            (hw * 0.86, y, z_eave + 0.08),
            (hw, y, z_eave),
            (hw * 0.92, y, z_eave - 0.03),
            (-hw * 0.92, y, z_eave - 0.03),
        ]
        mr_rings.append(ring)
    b.add_loft(mr_rings, uv_rect=UV_ROOF, smooth=True, grime=0.0)

    # Stepped Clerestory Ventilation Monitor Box (W=1.22m, Y in [-2.18, +2.18], Z=2.62..2.92m)
    cler_fs = b.add_box(-0.61, 0.61, -2.18, 2.18, 2.62, 2.91, UV_CLER, grime=0.0)
    b._map_faces_fit_bounds([f for f in cler_fs if abs(f.normal.x) > 0.7], UV_CLER, axis_u="y", axis_v="z")
    # 9 crisp vertical wood clerestory mullions per side
    for sx in (-1.0, 1.0):
        cx0, cx1 = (0.59, 0.635) if sx > 0 else (-0.635, -0.59)
        for ci in range(9):
            cy = -2.12 + ci * (4.24 / 8.0)
            b.add_box(cx0, cx1, cy - 0.024, cy + 0.024, 2.63, 2.90, UV_EAVE, grime=0.0)

    # Domed upper clerestory monitor roof cap (Y in [-2.34, +2.34], Z=2.89..2.99m)
    croof_rings = []
    for y, hw in ((-2.34, 0.44), (-2.12, 0.68), (0.0, 0.68), (2.12, 0.68), (2.34, 0.44)):
        ring = [
            (-hw, y, 2.89),
            (-hw * 0.62, y, 2.96),
            (0.0, y, 2.985),
            (hw * 0.62, y, 2.96),
            (hw, y, 2.89),
            (hw * 0.92, y, 2.87),
            (-hw * 0.92, y, 2.87),
        ]
        croof_rings.append(ring)
    b.add_loft(croof_rings, uv_rect=UV_ROOF, smooth=True, grime=0.0)

    # Cast-iron spring-loaded roof trolley swivel turret + stowed tapered steel trolley pole hitting EXACT 3.050m!
    b.add_lathe([(0.0, 2.96), (0.24, 2.96), (0.22, 3.02), (0.14, 3.050), (0.0, 3.050)],
                segs=10, center_xy=(0.0, 0.0), uv_rect=UV_IRON, grime=0.0)
    # Tapered steel trolley pole resting cleanly along clerestory roof cradle (Ø38mm -> Ø28mm)
    b.add_tube([(0.0, 0.0, 3.025), (0.0, 0.90, 3.030), (0.0, 1.98, 3.015)],
               radius=0.019, segs=6, uv_rect=UV_IRON, grime=0.0)
    # Small brass trolley wheel harp at pole tip
    b.add_lathe([(0.0, 2.98), (0.042, 3.015), (0.0, 3.045)],
                segs=8, center_xy=(0.0, 2.02), uv_rect=UV_BRASS, grime=0.0)

    # -------------------------------------------------------------------------
    # FEATURE 7: Twin Cast-Iron Bogies + 8 Spoked Flanged Steel Wheels on 1,067mm Cape Gauge!
    # -------------------------------------------------------------------------
    # Exact Cape Gauge = 1.067m -> Wheel centers at X = +-0.5335m, resting dead-flush on Z = 0.000m!
    wheel_r = 0.31
    wheel_w = 0.11
    for bog_y in (-1.52, 1.52):
        # 4 flanged steel wheels per bogie (segs=12 -> multiple of 4 -> dead-flush on Z = 0.000m!)
        for dy in (-0.52, 0.52):
            for sx in (-1.0, 1.0):
                b.add_cylinder_wheel((sx * 0.5335, bog_y + dy, wheel_r), radius=wheel_r, width=wheel_w,
                                     segs=12, axis="X", tread_rect=UV_IRON, hub_rect=UV_WHEEL, grime=1.0)
            # Steel axle connecting left & right wheel
            b.add_tube([(-0.58, bog_y + dy, wheel_r), (0.58, bog_y + dy, wheel_r)],
                       radius=0.045, segs=6, uv_rect=UV_IRON, grime=1.0)
        # Twin cast-iron bogie sideframes outside wheels (X = +-0.68..0.77m)
        for sx in (-1.0, 1.0):
            bx0, bx1 = (0.64, 0.76) if sx > 0 else (-0.76, -0.64)
            bf = b.add_box(bx0, bx1, bog_y - 0.78, bog_y + 0.78, 0.20, 0.52, UV_BOGIE, grime=1.0)
            b._map_faces_fit_bounds([f for f in bf if abs(f.normal.x) > 0.7], UV_BOGIE, axis_u="y", axis_v="z")

    # 100% Opaque Dark Central Undercarriage Motor & Brake Blocker (zero under-tram ankle pixel-peeks!)
    b.add_box(-0.62, 0.62, -2.50, 2.50, 0.04, 0.58, UV_UNDER, grime=1.0)

    ob = b.to_object("SM_Hero_Tranvia_1896", [mat])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    # Smooth convex UCX collision hull (exact 2.15 x 6.40 x 3.05m, zero snag corners!)
    ucx1 = vc.add_ucx_box("SM_Hero_Tranvia_1896", 1, -1.075, 1.075, -3.20, 3.20, 0.00, 3.05)

    audit = vc.audit_buried_ao_and_geometry(ob)
    w, l, h = audit["dims_xyz"]
    assert abs(l - 6.40) <= 0.04, f"Tranvia length mismatch: {l} (expected 6.40)"
    assert abs(w - 2.15) <= 0.04, f"Tranvia width mismatch: {w} (expected 2.15)"
    assert abs(h - 3.05) <= 0.02, f"Tranvia height mismatch: {h} (expected 3.05)"
    assert 3600 <= audit["tris"] <= 4300, f"Tranvia tris out of target range [3600,4300]: {audit['tris']}"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Hero_Tranvia_1896.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Hero_Tranvia_1896.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 3. SM_Vista_ManilaBay_Skyline_V2 (< 8k tris, R = 160-340m, Manila Bay + Slender High-Rises!)
# =============================================================================
def build_vista_manila_bay_skyline():
    vc.reset_scene()
    mat = vc.get_pbr_material(
        "M_BRANCH_Vista_V2",
        bc_file="T_Vista_Skyline_V2_BC.png",
        roughness=0.78,
        metallic=0.05,
    )
    b = vc.HeroMeshBuilder(tile_width=40.0)
    rng = random.Random(18962026)

    UV_WATER = vc.pad_rect((0.02, 0.68, 0.98, 0.98), 0.01)
    UV_TOWER = vc.pad_rect((0.02, 0.32, 0.98, 0.64), 0.01)
    UV_LOWER = vc.pad_rect((0.02, 0.02, 0.98, 0.28), 0.01)

    # 1. Shimmering Golden Manila Bay / Pasig River Water Ring (Z = -1.8m, R = 68m -> 390m)
    segs_w = 48
    r_in, r_out = 68.0, 390.0
    z_water = -1.8
    for i in range(segs_w):
        a0 = 2.0 * math.pi * i / segs_w
        a1 = 2.0 * math.pi * (i + 1) / segs_w
        p00 = (r_in * math.cos(a0), r_in * math.sin(a0), z_water)
        p10 = (r_in * math.cos(a1), r_in * math.sin(a1), z_water)
        p11 = (r_out * math.cos(a1), r_out * math.sin(a1), z_water)
        p01 = (r_out * math.cos(a0), r_out * math.sin(a0), z_water)
        # Map radial distance (near -> far) along V of UV_WATER so far horizon glows molten sunset gold!
        u_a = 0.25 + 0.50 * ((i % 4) / 4.0)
        u_b = 0.25 + 0.50 * (((i % 4) + 1) / 4.0)
        b.add_quad_card([p00, p10, p11, p01], (u_a, 0.72, u_b, 0.99), double_sided=False, grime=0.0, smooth=True)

    def add_oriented_tower(angle_rad, dist, w_x, d_y, h_total, style="slab"):
        """Place a varied authentic Makati/Binondo high-rise facing radially inward at (dist, angle_rad)."""
        cx = dist * math.cos(angle_rad)
        cy = dist * math.sin(angle_rad)
        z0 = -2.2
        rot = Euler((0.0, 0.0, angle_rad + math.pi * 0.5), "XYZ")
        piv = (cx, cy, z0)

        if style == "spire_hero":
            # Signature Makati landmark tower (ONLY 3-4 across whole skyline — NOT a picket fence!)
            h1 = h_total * 0.62
            h2 = h_total * 0.88
            b.add_box(cx - w_x * 0.5, cx + w_x * 0.5, cy - d_y * 0.5, cy + d_y * 0.5,
                      z0, z0 + h1, UV_TOWER, grime=0.0, rot_euler=rot, pivot=piv)
            b.add_box(cx - w_x * 0.36, cx + w_x * 0.36, cy - d_y * 0.38, cy + d_y * 0.38,
                      z0 + h1 - 0.6, z0 + h2, UV_TOWER, grime=0.0, rot_euler=rot, pivot=piv)
            b.add_box(cx - w_x * 0.22, cx + w_x * 0.22, cy - d_y * 0.24, cy + d_y * 0.24,
                      z0 + h2 - 0.6, z0 + h_total, UV_TOWER, grime=0.0, rot_euler=rot, pivot=piv)
            b.add_box(cx - 0.45, cx + 0.45, cy - 0.45, cy + 0.45,
                      z0 + h_total - 0.5, z0 + h_total + h_total * 0.14, UV_LOWER, grime=0.0, rot_euler=rot, pivot=piv)
        elif style == "stepped_crown":
            # Authentic Makati/BGC flat-top stepped curtain-wall tower w/ rooftop penthouse (no spike!)
            h1 = h_total * 0.72
            b.add_box(cx - w_x * 0.5, cx + w_x * 0.5, cy - d_y * 0.5, cy + d_y * 0.5,
                      z0, z0 + h1, UV_TOWER, grime=0.0, rot_euler=rot, pivot=piv)
            b.add_box(cx - w_x * 0.38, cx + w_x * 0.38, cy - d_y * 0.38, cy + d_y * 0.38,
                      z0 + h1 - 0.6, z0 + h_total, UV_TOWER, grime=0.0, rot_euler=rot, pivot=piv)
            b.add_box(cx - w_x * 0.22, cx + w_x * 0.22, cy - d_y * 0.22, cy + d_y * 0.22,
                      z0 + h_total - 0.4, z0 + h_total + 3.8, UV_LOWER, grime=0.0, rot_euler=rot, pivot=piv)
        elif style == "slab":
            # Clean modern flat-roof Makati office slab + asymmetric rooftop mechanical box
            b.add_box(cx - w_x * 0.5, cx + w_x * 0.5, cy - d_y * 0.5, cy + d_y * 0.5,
                      z0, z0 + h_total, UV_TOWER, grime=0.0, rot_euler=rot, pivot=piv)
            b.add_box(cx - w_x * 0.35, cx + w_x * 0.15, cy - d_y * 0.28, cy + d_y * 0.28,
                      z0 + h_total - 0.4, z0 + h_total + 3.6, UV_LOWER, grime=0.0, rot_euler=rot, pivot=piv)
        else:
            b.add_box(cx - w_x * 0.5, cx + w_x * 0.5, cy - d_y * 0.5, cy + d_y * 0.5,
                      z0, z0 + h_total, UV_LOWER, grime=0.0, rot_euler=rot, pivot=piv)

    # 2. Mid-Ground Intramuros / Binondo / Sta. Cruz Shoreline Silhouettes (R = 165..205m)
    # Keep wide shimmering golden Manila Bay water corridor open across NE/N (18..85 deg)!
    for i in range(38):
        deg = i * (360.0 / 38.0) + rng.uniform(-2.0, 2.0)
        if (15.0 <= deg <= 85.0) or (108.0 <= deg <= 142.0):
            continue
        rad = math.radians(deg)
        dist = rng.uniform(168.0, 206.0)
        add_oriented_tower(rad, dist, rng.uniform(14.0, 24.0), rng.uniform(10.0, 16.0),
                           rng.uniform(13.0, 24.0), style="low")

    # 3. Distant Varied Makati / Binondo / Bayfront Skyline Clusters (R = 240..340m, branch_concept.jpg DNA!)
    clusters = [
        # (center_deg, spread_deg, count, h_min, h_max, r_min, r_max)
        (44.0,  28.0, 14, 34.0, 108.0, 260.0, 340.0),  # Hero NE Makati cluster behind golden Manila Bay!
        (98.0,  16.0,  8, 30.0,  78.0, 265.0, 332.0),  # North Binondo cluster
        (182.0, 32.0, 11, 28.0,  74.0, 250.0, 328.0),  # West Manila Bayfront
        (288.0, 48.0, 14, 32.0,  86.0, 245.0, 336.0),  # South/SE Manila skyline
    ]
    for ci, (c_deg, spread, count, hmin, hmax, rmin, rmax) in enumerate(clusters):
        for k in range(count):
            t = (k / max(1, count - 1)) - 0.5
            # Generous organic angular separation so ZERO overlapping towers & varied skyline rhythm!
            deg = c_deg + t * spread * 2.0 + rng.uniform(-1.1, 1.1)
            bell = math.exp(-((t * 1.65) ** 2))
            h_tot = hmin + (hmax - hmin) * (0.28 + 0.72 * bell) * rng.uniform(0.68, 1.16)
            w_x = rng.uniform(11.5, 22.0)
            d_y = rng.uniform(9.5, 16.0)
            # Stagger radial depth cleanly by index parity -> 0 overlapping towers!
            dist = rmin + ((k % 3) / 2.0) * (rmax - rmin) + rng.uniform(-6.0, 6.0)
            if k == count // 2 and ci in (0, 3):
                style = "spire_hero"
            elif k % 3 == 0:
                style = "stepped_crown"
            else:
                style = "slab"
            add_oriented_tower(math.radians(deg), dist, w_x, d_y, h_tot, style=style)

    ob = b.to_object("SM_Vista_ManilaBay_Skyline_V2", [mat])

    def vista_vcolors(me, verts_co, rgba, z_min, z_max):
        # Custom atmospheric horizon vertex colors:
        # R = bottom-to-top horizon fog fade (0 at water -> 1 at tower crowns)
        # G = 0.0 (no ground lumot!)
        # B = radial distance factor (0 near -> 1 far)
        # A = smooth [0.78..1.00]
        for pi, poly in enumerate(me.polygons):
            for li in poly.loop_indices:
                co = verts_co[me.loops[li].vertex_index]
                r_dist = math.hypot(float(co[0]), float(co[1]))
                z_val = float(co[2])
                rgba[li, 0] = max(0.0, min(1.0, (z_val + 4.0) / 90.0))
                rgba[li, 1] = 0.0
                rgba[li, 2] = max(0.0, min(1.0, (r_dist - 140.0) / 220.0))
                rgba[li, 3] = 0.85 + 0.15 * max(0.0, min(1.0, (z_val + 4.0) / 60.0))

    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=False,
                        generate_lightmap_uv=False, custom_vcolor_fn=vista_vcolors)
    # Still add minimal UVMap_Lightmap copy from UVMap so Unity never complains
    me = ob.data
    lm = me.uv_layers.new(name="UVMap_Lightmap")
    src_uv = me.uv_layers["UVMap"]
    buf = [0.0] * (len(me.loops) * 2)
    src_uv.data.foreach_get("uv", buf)
    lm.data.foreach_set("uv", buf)

    audit = vc.audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    assert audit["tris"] < 8000, f"Vista tris exceeded 8k cap: {audit['tris']}"

    fbx_path = os.path.join(vc.FOLIAGE_VISTA_V2_DIR, "SM_Vista_ManilaBay_Skyline_V2.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob], fbx_path, save_blend_name="SM_Vista_ManilaBay_Skyline_V2.blend")
    audit["fbx_path"] = fbx_path
    return audit


def main():
    results = [
        build_hero_jeepney_sarao(),
        build_hero_tranvia_1896(),
        build_vista_manila_bay_skyline(),
    ]
    print("@@JSON@@" + json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

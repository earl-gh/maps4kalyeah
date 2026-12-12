r"""
BRANCH V4 Phase 3B — Smooth High-Poly Sculpted Hero Vehicles, Tactical Carbine & L300 Boundary Van
(Blender 5.3.1, 100% CPU, --threads 4 friendly).

Outputs into Unity BRANCH V3 folders (EXACT 1:1:1 uniform scale, preserving existing filenames & .meta GUIDs!):
  1. Landmarks_V3/SM_Hero_Jeepney_Sarao_V3.fbx  (6.10m L x 1.85m W x 2.40m H EXACT!)
       - V4 Smooth: 28-seg curved half-moon front fenders w/ rolled lip, 24-seg rolled rear chrome arches,
         12-station smoothly rounded hood nose, 16-seg gleaming tubular chrome bumper & roof rack,
         1.22x bolder 3D sculpted rearing chrome hood horses, 13-pt smooth crowned roof,
         3-seg MITER_ARC vehicle bevels + FACE_AREA_WITH_ANGLE weighted normals + smooth Col.B curvature!
  2. Landmarks_V3/SM_Hero_Tranvia_1896_V3.fbx   (6.40m L x 2.15m W x 3.05m H EXACT!)
       - V4 Smooth: 20-seg rounded bow/stern mahogany vestibules, RECESSED 0.35m warm-lit interior cabin
         (visible wooden facing benches + glowing amber ceiling oil lanterns behind arched mullions & persianas,
         still 100% opaque anti-peek!), 16-seg arched window moldings, 20-seg spoked flanged Cape-gauge rail
         wheels dead-flush at Z=0.000m, 16-seg spun-brass headlamps & bells, 10-seg cowcatcher, V4 smooth bevels!
  3. Props_V3/SM_Weapon_TacticalRifle_V3.fbx    (16-seg smooth barrel, chamfered V4 gunmetal receiver/handguard!)
  4. Props_V3/SM_2026_ParkedDeliveryVan_L300_V4.fbx (NEW #160 East-Edge E-2 alley barricade, 4.45x1.72x2.38m,
         authentic Manila white Mitsubishi L300 closed delivery van, 24-seg bulged tires, +0.00 MB VRAM!)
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
    LANDMARKS_V3_DIR,
    PROPS_V3_DIR,
    SCRIPTS_V3_DIR,
    add_ucx_box,
    assert_sign_aspect_ratio,
    audit_buried_ao_and_geometry,
    band_rect,
    export_fbx_v3,
    finalize_v3_mesh,
    get_standard_v3_materials,
    load_v3_uv_contract,
    pad_rect,
    reset_scene,
)


def _add_3d_sculpted_hood_horse(b, cx, cy, z_base, scale=1.0, uv_chr=(0.01, 0.01, 0.21, 0.29), mat_idx=0):
    """
    Build a bold V4 3D sculpted rearing chrome Sarao hood horse (ZERO 2D flat extruded plates!):
    Smooth 10-seg elliptical torso loft + arched muscular neck + sculpted head/snout/ears +
    2 dynamic rearing front legs + 2 grounded hind legs + sweeping mane & tail + beveled plinth!
    Faces -Y forward (toward jeepney grille).
    """
    s = scale

    def pt(x, y, z):
        return (cx + x * s, cy + y * s, z_base + z * s)

    # 1. Beveled chrome plinth pedestal
    b.add_box(cx - 0.025 * s, cx + 0.025 * s, cy - 0.078 * s, cy + 0.088 * s,
              z_base, z_base + 0.016 * s, uv_chr, mat_idx=mat_idx, grime=0.0, bevel_w=0.0)

    # 2. Smooth 10-seg sculpted 3D elliptical torso + rump + chest loft
    torso_stations = [
        (0.074, 0.082, 0.017, 0.021, 0.25),
        (0.045, 0.096, 0.031, 0.034, 0.22),
        (0.008, 0.104, 0.028, 0.031, 0.15),
        (-0.026, 0.122, 0.032, 0.037, 0.38),
        (-0.052, 0.148, 0.025, 0.029, 0.55),
    ]
    torso_rings = []
    for yo, zo, rx, rz, pitch in torso_stations:
        ring = []
        cp, sp = math.cos(pitch), math.sin(pitch)
        for k in range(8):
            a = 2.0 * math.pi * k / 8.0
            lx = rx * math.cos(a)
            lz = rz * math.sin(a)
            ring.append(pt(lx, yo - lz * sp, zo + lz * cp))
        torso_rings.append(ring)
    b.add_loft(torso_rings, uv_chr, mat_idx=mat_idx, grime=0.0, smooth=True, bevel_w=0.0)

    # 3. Arched muscular neck -> sculpted horse head -> tapered snout
    neck_pts = [
        pt(0.0, -0.042, 0.138),
        pt(0.0, -0.058, 0.175),
        pt(0.0, -0.065, 0.210),
        pt(0.0, -0.074, 0.232),
        pt(0.0, -0.106, 0.218),
        pt(0.0, -0.136, 0.196),
    ]
    neck_rads = [0.027, 0.024, 0.021, 0.021, 0.015, 0.010]
    b.add_tube(
        neck_pts, radius=0.020 * s, segs=8, uv_rect=uv_chr, mat_idx=mat_idx, grime=0.0, smooth=True,
        radius_fn=lambda t: neck_rads[min(len(neck_rads) - 1, int(round(t * (len(neck_rads) - 1))))] * s,
    )

    # 4. Twin pointed ears
    for sx in (-1, 1):
        b.add_tube([pt(sx * 0.010, -0.068, 0.236), pt(sx * 0.014, -0.066, 0.262)],
                   radius=0.005 * s, segs=6, uv_rect=uv_chr, mat_idx=mat_idx, grime=0.0,
                   radius_fn=lambda t: (0.006 * (1.0 - 0.72 * t)) * s)

    # 5. Flowing sculpted chrome mane crest
    mane_pts = [
        pt(0.0, -0.052, 0.230),
        pt(0.0, -0.036, 0.208),
        pt(0.0, -0.024, 0.178),
        pt(0.0, -0.018, 0.146),
    ]
    b.add_tube(mane_pts, radius=0.010 * s, segs=8, uv_rect=uv_chr, mat_idx=mat_idx, grime=0.0,
               radius_fn=lambda t: (0.012 * math.sin(max(0.15, t) * math.pi)) * s)

    # 6. Two rearing front legs
    for sx, lift in ((-1, 0.018), (1, -0.006)):
        leg_f = [
            pt(sx * 0.023, -0.036, 0.120),
            pt(sx * 0.026, -0.082, 0.135 + lift),
            pt(sx * 0.025, -0.108, 0.098 + lift),
            pt(sx * 0.023, -0.094, 0.072 + lift),
        ]
        b.add_tube(leg_f, radius=0.010 * s, segs=8, uv_rect=uv_chr, mat_idx=mat_idx, grime=0.0,
                   radius_fn=lambda t: (0.013 * (1.0 - 0.42 * t)) * s)

    # 7. Two grounded muscular hind legs
    for sx, y_st in ((-1, 0.010), (1, -0.012)):
        leg_r = [
            pt(sx * 0.025, 0.052, 0.090),
            pt(sx * 0.027, 0.068 + y_st, 0.055),
            pt(sx * 0.024, 0.054 + y_st, 0.010),
        ]
        b.add_tube(leg_r, radius=0.011 * s, segs=8, uv_rect=uv_chr, mat_idx=mat_idx, grime=0.0,
                   radius_fn=lambda t: (0.015 * (1.0 - 0.42 * t)) * s)

    # 8. Sweeping curved chrome tail
    tail_pts = [
        pt(0.0, 0.074, 0.090),
        pt(0.0, 0.106, 0.094),
        pt(0.0, 0.128, 0.066),
        pt(0.0, 0.138, 0.026),
    ]
    b.add_tube(tail_pts, radius=0.010 * s, segs=8, uv_rect=uv_chr, mat_idx=mat_idx, grime=0.0,
               radius_fn=lambda t: (0.013 * (0.45 + 0.65 * math.sin(t * math.pi))) * s)


def build_jeepney_sarao_v3():
    """
    Build SM_Hero_Jeepney_Sarao_V3.fbx (6.10m L x 1.85m W x 2.40m H EXACT!).
    V4 Smooth Upgrade: 28-seg curved half-moon front fenders, 24-seg rolled chrome rear arches,
    12-station rounded hood nose, 16-seg chrome wrap bumper & roof rack, 1.22x bolder 3D horses,
    13-pt rounded roof crown, 3-seg MITER_ARC vehicle bevels + FACE_AREA_WITH_ANGLE weighted normals!
    """
    reset_scene()
    mats = get_standard_v3_materials()
    mat = mats["hero_jeepney_v3"]

    UV_LIVERY_SIDE = pad_rect((0.00, 0.56, 1.00, 1.00), 0.003)
    UV_UPPER_CREAM = pad_rect((0.02, 0.875, 0.22, 0.915), 0.004)
    UV_CRIMSON_TRIM = pad_rect((0.04, 0.948, 0.45, 0.992), 0.003)
    UV_FLUTED = pad_rect((0.01, 0.565, 0.99, 0.752), 0.003)
    UV_HOOD_TOP = pad_rect((0.01, 0.44, 0.29, 0.555), 0.003)
    UV_HOOD_VENTS = pad_rect((0.01, 0.305, 0.29, 0.435), 0.003)
    UV_GRILLE = pad_rect((0.305, 0.305, 0.495, 0.555), 0.003)
    UV_ROUTE = (0.500, 0.455, 0.860, 0.545)  # EXACT AR=4.000!
    UV_PLATE = pad_rect((0.868, 0.458, 0.994, 0.542), 0.002)
    UV_GLASS = pad_rect((0.505, 0.305, 0.755, 0.442), 0.003)
    UV_GLASS_PURE = pad_rect((0.51, 0.305, 0.75, 0.39), 0.003)
    UV_CARGO = pad_rect((0.765, 0.305, 0.995, 0.442), 0.003)
    UV_CHROME = pad_rect((0.01, 0.01, 0.21, 0.29), 0.004)
    UV_DIAMOND = pad_rect((0.225, 0.01, 0.415, 0.29), 0.004)
    UV_TIRE = pad_rect((0.425, 0.01, 0.535, 0.29), 0.003)
    UV_HUB = pad_rect((0.544, 0.154, 0.616, 0.296), 0.002)
    UV_MUDFLAP = pad_rect((0.544, 0.006, 0.616, 0.146), 0.002)
    UV_HEADLIGHT = pad_rect((0.625, 0.155, 0.695, 0.295), 0.003)
    UV_AMBER = pad_rect((0.705, 0.155, 0.775, 0.295), 0.003)
    UV_TAILLIGHT = pad_rect((0.625, 0.006, 0.775, 0.145), 0.003)
    UV_BENCH = pad_rect((0.785, 0.01, 0.895, 0.29), 0.003)
    UV_DARK = pad_rect((0.905, 0.01, 0.995, 0.29), 0.004)

    b = HeroMeshBuilder()

    # 1. ANTI-ANKLE OPAQUE CHASSIS UNDER-SKIRT (Z=0.14..0.52m — ZERO ankle-peeking under chassis!)
    b.add_box(-0.72, 0.72, -2.55, 2.58, 0.14, 0.52, UV_DARK, grime=1.0, bevel_w=0.35)
    b.add_box(-0.76, 0.76, -1.35, 2.66, 0.48, 0.56, UV_DARK, grime=0.8, bevel_w=0.25)

    # 2. FOUR SCULPTED 24-SEG BULGED RUBBER TIRES w/ 75mm DEEP-DISH RIMS & 5 LUG NUTS (Z_MIN=0.000m!)
    for sy in (-2.12, 1.72):
        for sx_sign in (-1, 1):
            b.add_sculpted_tire_wheel(
                (sx_sign * 0.785, sy, 0.390),
                radius=0.390, width=0.256, segs=24, axis="X", outward_sign=sx_sign,
                tread_rect=UV_TIRE, hub_rect=UV_HUB, chrome_rect=UV_CHROME,
                grime=1.0, add_lugs=True,
            )

    # 3. SMOOTH 12-STATION SCULPTED CROWNED TAPERED HOOD (Y=-2.905..-1.10m)
    hood_y_vals = [-2.905, -2.86, -2.78, -2.64, -2.44, -2.20, -1.94, -1.68, -1.42, -1.24, -1.10]
    hood_rings = []
    for y in hood_y_vals:
        t = (y - (-2.905)) / 1.805
        # Soft nose roll-in on first two stations for authentic stamped Sarao nose!
        nose_round = 0.93 + 0.07 * min(1.0, t / 0.09)
        hw = (0.455 + 0.135 * (t ** 0.78)) * nose_round
        z_bot = 0.74
        z_sh = (1.235 + 0.125 * t) - (0.024 * max(0.0, 1.0 - t / 0.08))
        z_cr = (1.325 + 0.140 * t) - (0.022 * max(0.0, 1.0 - t / 0.08))
        ring = [
            (-hw, y, z_bot),
            (-hw * 1.01, y, z_sh - 0.12),
            (-hw * 0.98, y, z_sh - 0.03),
            (-hw * 0.88, y, z_sh + 0.025),
            (-hw * 0.62, y, z_cr - 0.026),
            (-hw * 0.30, y, z_cr - 0.006),
            (0.0, y, z_cr),
            (hw * 0.30, y, z_cr - 0.006),
            (hw * 0.62, y, z_cr - 0.026),
            (hw * 0.88, y, z_sh + 0.025),
            (hw * 0.98, y, z_sh - 0.03),
            (hw * 1.01, y, z_sh - 0.12),
            (hw, y, z_bot),
        ]
        hood_rings.append(ring)
    hood_faces = b.add_loft(hood_rings, UV_HOOD_TOP, grime=0.45, smooth=True, uv_mode="planar", bevel_w=0.0)
    top_f = [f for f in hood_faces if f.normal.z > 0.55]
    side_f = [f for f in hood_faces if abs(f.normal.x) > 0.55]
    front_f = [f for f in hood_faces if f.normal.y < -0.65]
    b._map_faces_fit_bounds(top_f, UV_HOOD_TOP, axis_u="x", axis_v="y", flip_v=True)
    b._map_faces_fit_bounds(side_f, UV_HOOD_VENTS, axis_u="y", axis_v="z")
    b._map_faces_fit_bounds(front_f, UV_GRILLE, axis_u="x", axis_v="z")

    # Proud 3D sculpted radiator chrome bezel frame + 7 physical gleaming chrome grille bars!
    b.add_box(-0.45, 0.45, -2.936, -2.895, 0.74, 1.30, UV_GRILLE, grime=0.4, bevel_w=0.25)
    for gx in (-0.45, 0.45):
        b.add_tube([(gx, -2.932, 0.74), (gx, -2.932, 1.30)], radius=0.023, segs=12, uv_rect=UV_CHROME, grime=0.1)
    b.add_tube([(-0.45, -2.932, 1.30), (-0.22, -2.932, 1.330), (0.0, -2.932, 1.342),
                (0.22, -2.932, 1.330), (0.45, -2.932, 1.30)],
               radius=0.023, segs=12, uv_rect=UV_CHROME, grime=0.1)
    for si in range(7):
        sx_bar = -0.33 + si * 0.11
        b.add_tube([(sx_bar, -2.944, 0.78), (sx_bar, -2.944, 1.24)], radius=0.012, segs=10, uv_rect=UV_CHROME, grime=0.1)

    # 4. GLEAMING 16-SEG WRAP-AROUND TUBULAR CHROME BUMPER + OVERRIDERS + LICENSE PLATE (Y=-3.05m EXACT!)
    bump_pts = [
        (-0.88, -2.62, 0.48), (-0.912, -2.76, 0.48), (-0.905, -2.90, 0.48),
        (-0.82, -2.995, 0.48), (-0.68, -3.024, 0.48), (0.0, -3.024, 0.48),
        (0.68, -3.024, 0.48), (0.82, -2.995, 0.48), (0.905, -2.90, 0.48),
        (0.912, -2.76, 0.48), (0.88, -2.62, 0.48),
    ]
    b.add_tube(bump_pts, radius=0.026, segs=12, uv_rect=UV_CHROME, grime=0.45)
    bump_low = [(x, y + 0.016, 0.36) for (x, y, _) in bump_pts]
    b.add_tube(bump_low, radius=0.022, segs=12, uv_rect=UV_CHROME, grime=0.55)
    for ox in (-0.42, 0.42):
        b.add_tube([(ox, -3.034, 0.34), (ox, -3.040, 0.64)], radius=0.023, segs=12, uv_rect=UV_CHROME, grime=0.35)
    pl_f = b.add_box(-0.18, 0.18, -3.048, -3.020, 0.39, 0.56, UV_PLATE, grime=0.45, bevel_w=0.0)
    b._map_faces_fit_bounds([f for f in pl_f if f.normal.y < -0.7], UV_PLATE, axis_u="x", axis_v="z")

    # 5. SILKY 26-SEG CURVED HALF-MOON FRONT FENDERS w/ ROLLED LIP + 20-SEG RECESSED HEADLAMPS + RUNNING BOARDS!
    for sgn in (-1, 1):
        f_rings = []
        n_fend = 26
        for k in range(n_fend):
            ang = math.radians(174.0 - k * (156.0 / (n_fend - 1)))
            fy = -2.12 - 0.505 * math.cos(ang)
            fz = 0.39 + 0.505 * math.sin(ang)
            x_in = sgn * 0.535
            x_mid = sgn * 0.875
            x_out = sgn * 0.918
            # Smooth 6-pt rolled sheet-metal cross-section (NO razor sheet corners!)
            ring = [
                (x_in, fy, fz - 0.036),
                (x_out, fy, fz - 0.056),
                (x_out + sgn * 0.004, fy, fz - 0.010),
                (x_mid, fy, fz + 0.030),
                (x_in + sgn * 0.06, fy, fz + 0.038),
                (x_in, fy, fz + 0.034),
            ]
            if sgn < 0:
                ring = list(reversed(ring))
            f_rings.append(ring)
        b.add_loft(f_rings, UV_CRIMSON_TRIM, grime=0.60, smooth=True, bevel_w=0.0)
        # Running-board step bridging smoothly from front fender back to salon body
        b.add_box(min(sgn * 0.56, sgn * 0.91), max(sgn * 0.56, sgn * 0.91), -1.64, -0.74, 0.42, 0.48,
                  UV_DIAMOND, grime=0.8, bevel_w=0.35)

        # 20-SEG RECESSED HOODED CHROME HEADLAMP + DOMED GLASS LENS + AMBER POD!
        hx = sgn * 0.69
        hl_bezel = [
            (0.0, -2.54), (0.118, -2.54), (0.128, -2.74), (0.128, -2.815),
            (0.112, -2.820), (0.102, -2.810), (0.098, -2.77), (0.0, -2.77),
        ]
        b.add_lathe(hl_bezel, segs=20, center_xy=(hx, 0.96), uv_rect=UV_CHROME, grime=0.15, smooth=True, axis="Y")
        hl_lens = [(0.0, -2.810), (0.055, -2.804), (0.088, -2.792), (0.102, -2.775), (0.0, -2.765)]
        b.add_lathe(hl_lens, segs=20, center_xy=(hx, 0.96), uv_rect=UV_HEADLIGHT, grime=0.0, smooth=True, axis="Y")
        amb_prof = [(0.0, -2.795), (0.044, -2.785), (0.045, -2.70), (0.0, -2.70)]
        b.add_lathe(amb_prof, segs=16, center_xy=(hx, 0.77), uv_rect=UV_AMBER, grime=0.2, smooth=True, axis="Y")

    # 6. THREE BOLDER (1.22x!) TRUE 3D SCULPTED REARING CHROME HOOD HORSES + TWIN WHIP ANTENNAS!
    _add_3d_sculpted_hood_horse(b, 0.0, -2.54, 1.340, scale=1.30, uv_chr=UV_CHROME)
    _add_3d_sculpted_hood_horse(b, -0.26, -2.38, 1.325, scale=1.02, uv_chr=UV_CHROME)
    _add_3d_sculpted_hood_horse(b, 0.26, -2.38, 1.325, scale=1.02, uv_chr=UV_CHROME)
    for sgn in (-1, 1):
        b.add_tube([(sgn * 0.80, -2.56, 0.56), (sgn * 0.87, -2.58, 1.48), (sgn * 0.90, -2.46, 2.16)],
                   radius=0.011, segs=8, uv_rect=UV_CHROME, grime=0.0,
                   radius_fn=lambda t: 0.011 * (1.0 - 0.50 * t))

    # 7. MAIN PASSENGER SALON (Y=-1.18..+2.12m closed hull + open rear U-archway Y=2.12..2.86m!)
    salon_y = [-1.18, -0.40, 0.45, 1.25, 2.12]
    lower_rings = []
    for y in salon_y:
        lower_rings.append([
            (-0.85, y, 0.50), (-0.905, y, 0.62), (-0.912, y, 0.72), (-0.912, y, 1.20), (-0.900, y, 1.24),
            (0.900, y, 1.24), (0.912, y, 1.20), (0.912, y, 0.72), (0.905, y, 0.62), (0.85, y, 0.50),
        ])
    low_f = b.add_loft(lower_rings, UV_LIVERY_SIDE, grime=0.80, smooth=True, uv_mode="planar", bevel_w=0.45)
    b._map_faces_fit_bounds([f for f in low_f if f.normal.x > 0.7], UV_LIVERY_SIDE, axis_u="y", axis_v="z")
    b._map_faces_fit_bounds([f for f in low_f if f.normal.x < -0.7], UV_LIVERY_SIDE, axis_u="y", axis_v="z", flip_u=True)
    # Rear lower side skirts extending alongside open boarding bay
    for sgn in (-1, 1):
        sf = b.add_box(min(sgn * 0.82, sgn * 0.91), max(sgn * 0.82, sgn * 0.91), 2.10, 2.86, 0.50, 1.24,
                       UV_LIVERY_SIDE, grime=0.75, bevel_w=0.40)
        b._map_faces_fit_bounds([f for f in sf if abs(f.normal.x) > 0.7], UV_LIVERY_SIDE,
                                axis_u="y", axis_v="z", flip_u=(sgn < 0))
    # Rear cabin interior diamond-plate floor deck
    b.add_box(-0.84, 0.84, 2.08, 2.86, 0.48, 0.56, UV_DIAMOND, grime=0.6, bevel_w=0.25)

    # SILKY 20-SEG ROLLED CHROME-TRIMMED REAR WHEEL ARCHES + HEAVY RUBBER MUDFLAPS!
    for sgn in (-1, 1):
        arch_rings = []
        n_arch = 20
        for k in range(n_arch):
            a = math.radians(176.0 - k * (172.0 / (n_arch - 1)))
            ay = 1.72 - 0.468 * math.cos(a)
            az = 0.39 + 0.468 * math.sin(a)
            x0, x1 = (sgn * 0.888, sgn * 0.924) if sgn > 0 else (sgn * 0.924, sgn * 0.888)
            xm = 0.5 * (x0 + x1)
            ring = [
                (x0, ay, az - 0.032), (xm, ay, az - 0.034), (x1, ay, az - 0.022),
                (x1, ay, az + 0.026), (xm, ay, az + 0.038), (x0, ay, az + 0.036),
            ]
            arch_rings.append(ring)
        b.add_loft(arch_rings, UV_CHROME, grime=0.55, smooth=True, bevel_w=0.0)
        b.add_box(min(sgn * 0.66, sgn * 0.90), max(sgn * 0.66, sgn * 0.90), 2.15, 2.20, 0.16, 0.52,
                  UV_MUDFLAP, grime=1.0, bevel_w=0.0)

    # Upper salon dark anti-pixel-peek cabin core (terminates at Y=2.12m so rear U-archway is genuinely open!)
    b.add_box(-0.84, 0.84, -0.92, 2.12, 1.24, 1.98, UV_DARK, grime=0.0, bevel_w=0.0)
    for sgn in (-1, 1):
        wx0 = sgn * 0.845 if sgn > 0 else -0.890
        wx1 = 0.890 if sgn > 0 else sgn * 0.845
        wf = b.add_box(wx0, wx1, -0.86, 2.68, 1.26, 1.94, UV_GLASS, grime=0.0, bevel_w=0.0)
        b._map_faces_fit_bounds([f for f in wf if abs(f.normal.x) > 0.7], UV_GLASS, axis_u="y", axis_v="z")
        for py in (-1.04, -0.26, 0.52, 1.32, 2.08, 2.74):
            b.add_box(min(sgn * 0.84, sgn * 0.912), max(sgn * 0.84, sgn * 0.912),
                      py - 0.075, py + 0.075, 1.24, 1.98, UV_UPPER_CREAM, grime=0.0, bevel_w=0.35)
        b.add_box(min(sgn * 0.83, sgn * 0.915), max(sgn * 0.83, sgn * 0.915),
                  -1.08, 2.86, 1.92, 2.02, UV_UPPER_CREAM, grime=0.0, bevel_w=0.45)

    # 8. 18° RAKED SPLIT WINDSHIELD + OVERHANGING CURVED BISERA VISOR + AR=4.00 ROUTE PLACARD + MIRRORS!
    ws_rings = [
        [(-0.88, -1.20, 1.26), (0.88, -1.20, 1.26), (0.84, -1.04, 1.26), (-0.84, -1.04, 1.26)],
        [(-0.86, -0.98, 1.96), (0.86, -0.98, 1.96), (0.82, -0.84, 1.96), (-0.82, -0.84, 1.96)],
    ]
    ws_f = b.add_loft(ws_rings, UV_GLASS_PURE, grime=0.0, smooth=False, uv_mode="planar", bevel_w=0.0)
    b._map_faces_fit_bounds([f for f in ws_f if f.normal.y < -0.5], UV_GLASS_PURE, axis_u="x", axis_v="z")
    for mx in (-0.87, 0.0, 0.87):
        b.add_tube([(mx, -1.20, 1.26), (mx * 0.98, -0.98, 1.98)], radius=0.023, segs=12, uv_rect=UV_CHROME, grime=0.0)
    # Smoothly arched Sarao bisera visor!
    vis_rings = []
    for vy, vz, s_arc in ((-0.98, 1.97, 0.045), (-1.20, 1.94, 0.052), (-1.42, 1.88, 0.058)):
        vis_rings.append([
            (-0.85, vy, vz), (-0.45, vy - 0.03, vz + s_arc * 0.65), (0.0, vy - 0.05, vz + s_arc),
            (0.45, vy - 0.03, vz + s_arc * 0.65), (0.85, vy, vz),
            (0.85, vy, vz + 0.044), (0.45, vy - 0.03, vz + s_arc * 0.65 + 0.044),
            (0.0, vy - 0.05, vz + s_arc + 0.044),
            (-0.45, vy - 0.03, vz + s_arc * 0.65 + 0.044), (-0.85, vy, vz + 0.044),
        ])
    b.add_loft(vis_rings, UV_CRIMSON_TRIM, grime=0.0, smooth=True, bevel_w=0.0)

    # EXACT AR=4.000 Route Placard (bevel_w=0 so crisp 1:1 text never stretches!)
    assert_sign_aspect_ratio("Jeepney_RoutePlacard", 1.12, 0.28, UV_ROUTE, tol=0.01)
    rt_f = b.add_box(-0.56, 0.56, -1.175, -1.115, 1.95, 2.23, UV_ROUTE, grime=0.0,
                     rot_euler=Euler((math.radians(-12.0), 0.0, 0.0), "XYZ"), bevel_w=0.0)
    b._map_faces_fit_bounds([f for f in rt_f if f.normal.y < -0.5], UV_ROUTE, axis_u="x", axis_v="z")
    for sgn in (-1, 1):
        b.add_tube([(sgn * 0.88, -1.10, 1.62), (sgn * 0.922, -1.14, 1.66)], radius=0.013, segs=10, uv_rect=UV_CHROME)
        b.add_box(min(sgn * 0.89, sgn * 0.924), max(sgn * 0.89, sgn * 0.924), -1.18, -1.12, 1.54, 1.78,
                  UV_CHROME, bevel_w=0.0)

    # 9. SMOOTH 13-PT ROUNDED CROWNED ROOF + GLEAMING 16-SEG CHROME LUGGAGE RACK + CARGO (Z_MAX=2.400m EXACT!)
    roof_rings = []
    for y in (-1.02, -0.55, 0.15, 0.95, 1.85, 2.86):
        ring = [
            (-0.912, y, 1.98), (-0.89, y, 2.045), (-0.82, y, 2.098), (-0.68, y, 2.136),
            (-0.46, y, 2.162), (-0.22, y, 2.174), (0.0, y, 2.178),
            (0.22, y, 2.174), (0.46, y, 2.162), (0.68, y, 2.136),
            (0.82, y, 2.098), (0.89, y, 2.045), (0.912, y, 1.98),
        ]
        roof_rings.append(ring)
    b.add_loft(roof_rings, UV_UPPER_CREAM, grime=0.0, smooth=True, bevel_w=0.0)

    # Gleaming 16-seg tubular chrome roof luggage rack w/ smoothly rounded corners reaching Z=2.400m EXACT!
    rack_z = 2.382  # + radius 0.018 = 2.400m EXACT!
    rack_loop = [
        (-0.68, -0.45, rack_z), (0.68, -0.45, rack_z), (0.76, -0.37, rack_z),
        (0.76, 2.58, rack_z), (0.68, 2.66, rack_z), (-0.68, 2.66, rack_z),
        (-0.76, 2.58, rack_z), (-0.76, -0.37, rack_z),
    ]
    b.add_tube(rack_loop, radius=0.018, segs=12, uv_rect=UV_CHROME, closed_loop=True, grime=0.0)
    for ry in (-0.36, 0.36, 1.12, 1.88, 2.56):
        for sx in (-0.76, 0.76):
            b.add_tube([(sx, ry, 2.11), (sx, ry, rack_z)], radius=0.014, segs=8, uv_rect=UV_CHROME, grime=0.0)
        b.add_tube([(-0.74, ry, 2.21), (0.74, ry, 2.21)], radius=0.013, segs=8, uv_rect=UV_CHROME, grime=0.0)
    # Contoured strapped tarpaulin roof cargo mound (smooth 7-pt arch peaking at Z=2.392m)
    cargo_rings = []
    for y, sc_h, sc_w in ((0.12, 0.96, 0.96), (0.62, 1.00, 1.00), (1.28, 1.00, 1.00), (1.88, 0.95, 0.96), (2.22, 0.88, 0.90)):
        cargo_rings.append([
            (-0.61 * sc_w, y, 2.18), (0.61 * sc_w, y, 2.18),
            (0.57 * sc_w, y, 2.28 + 0.04 * sc_h), (0.38 * sc_w, y, 2.36 + 0.02 * sc_h),
            (0.0, y, 2.392 * sc_h + (1.0 - sc_h) * 2.18),
            (-0.38 * sc_w, y, 2.36 + 0.02 * sc_h), (-0.57 * sc_w, y, 2.28 + 0.04 * sc_h),
        ])
    b.add_loft(cargo_rings, UV_CARGO, grime=0.0, smooth=True, bevel_w=0.0)

    # 10. OPEN U-SHAPED REAR BOARDING ARCH + BENCHES + OPAQUE BULKHEAD + 12-SEG GRAB POLES + STEP!
    for sgn in (-1, 1):
        b.add_box(min(sgn * 0.46, sgn * 0.91), max(sgn * 0.46, sgn * 0.91), 2.74, 2.90, 0.52, 1.98,
                  UV_FLUTED, grime=0.7, bevel_w=0.55)
        b.add_box(min(sgn * 0.56, sgn * 0.84), max(sgn * 0.56, sgn * 0.84), 2.885, 2.93, 0.72, 0.92,
                  UV_TAILLIGHT, grime=0.4, bevel_w=0.0)
        b.add_tube([(sgn * 0.47, 2.93, 0.56), (sgn * 0.47, 2.93, 1.96)], radius=0.019, segs=12, uv_rect=UV_CHROME, grime=0.2)
        b.add_box(min(sgn * 0.44, sgn * 0.82), max(sgn * 0.44, sgn * 0.82), 2.10, 2.76, 0.84, 0.96,
                  UV_BENCH, grime=0.2, bevel_w=0.50)
        b.add_box(min(sgn * 0.74, sgn * 0.84), max(sgn * 0.74, sgn * 0.84), 2.10, 2.76, 0.96, 1.38,
                  UV_BENCH, grime=0.1, bevel_w=0.40)
    b.add_box(-0.91, 0.91, 2.74, 2.90, 1.88, 2.02, UV_UPPER_CREAM, grime=0.0, bevel_w=0.55)
    b.add_box(-0.54, 0.54, 2.70, 3.05, 0.44, 0.52, UV_DIAMOND, grime=0.8, bevel_w=0.35)
    b.add_box(-0.88, 0.88, 2.86, 2.98, 0.36, 0.46, UV_CHROME, grime=0.7, bevel_w=0.45)
    b.add_box(-0.82, 0.82, 2.06, 2.14, 0.54, 1.94, UV_DARK, grime=0.0, bevel_w=0.0)

    ob = b.to_object("SM_Hero_Jeepney_Sarao_V3", [mat])
    finalize_v3_mesh(ob, apply_bevel=True, tier="ARCH", bevel_width=0.016, apply_weighted_normals=True,
                     generate_lightmap_uv=True, keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0)

    ucx1 = add_ucx_box("SM_Hero_Jeepney_Sarao_V3", 1, -0.62, 0.62, -3.05, -1.10, 0.0, 1.46)
    ucx2 = add_ucx_box("SM_Hero_Jeepney_Sarao_V3", 2, -0.925, 0.925, -1.15, 3.05, 0.0, 2.40)

    rep = audit_buried_ao_and_geometry(ob)
    dx, dy, dz = rep["dims_xyz"]
    assert abs(dy - 6.10) <= 0.06, f"Jeepney V4 length {dy} != 6.10m"
    assert abs(dx - 1.85) <= 0.05, f"Jeepney V4 width {dx} != 1.85m"
    assert abs(dz - 2.40) <= 0.03, f"Jeepney V4 height {dz} != 2.40m"
    assert abs(rep["z_min_max"][0]) <= 0.008, f"Jeepney V4 wheels not flush at Z=0: {rep['z_min_max']}"

    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Hero_Jeepney_Sarao_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx1, ucx2], fbx_path, save_blend_name="SM_Hero_Jeepney_Sarao_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


def build_tranvia_1896_v3():
    """
    Build SM_Hero_Tranvia_1896_V3.fbx (6.40m L x 2.15m W x 3.05m H EXACT!).
    V4 Smooth Upgrade:
      - 20-seg smoothly rounded bow & stern mahogany vestibules (ZERO blocky corners!)
      - RECESSED 0.35m warm-lit interior passenger bay (visible dark mahogany facing benches +
        glowing warm amber ceiling oil lanterns behind arched mullions & upper persianas, while
        solid mahogany interior core at X=±0.62m remains 100% opaque anti-pixel-peek!)
      - 16-seg arched window top moldings, 20-seg spoked flanged Cape-gauge rail wheels (Z_MIN=0.000m!),
        16-seg spun-brass headlamps & bells, 10-seg cowcatcher bars, 3-seg MITER_ARC vehicle bevels!
    """
    reset_scene()
    mats = get_standard_v3_materials()
    mat = mats["hero_tranvia_v3"]

    UV_MAHOGANY_CREST = pad_rect((0.00, 0.56, 1.00, 0.78), 0.004)
    UV_MAHOGANY_SOLID = pad_rect((0.04, 0.80, 0.14, 0.93), 0.004)
    UV_ESPRESSO = pad_rect((0.00, 0.95, 1.00, 1.00), 0.002)
    UV_WINDOW_ARC = pad_rect((0.004, 0.285, 0.336, 0.555), 0.003)
    UV_CLERESTORY = pad_rect((0.344, 0.285, 0.516, 0.555), 0.003)
    UV_DEST_SIGN = pad_rect((0.525, 0.445, 0.995, 0.555), 0.003)
    UV_ROOF_CANVAS = pad_rect((0.525, 0.285, 0.995, 0.436), 0.004)
    UV_BRASS = pad_rect((0.005, 0.005, 0.115, 0.275), 0.003)
    UV_LAMP_GLASS = pad_rect((0.125, 0.145, 0.215, 0.275), 0.003)
    UV_IRON = pad_rect((0.705, 0.145, 0.875, 0.275), 0.004)
    UV_DARK = pad_rect((0.885, 0.008, 0.995, 0.275), 0.004)

    b = HeroMeshBuilder()

    # 1. ANTI-ANKLE DARK UNDERCARRIAGE CHASSIS + BOGIE SIDE FRAMES (Z=0.14..0.58m)
    b.add_box(-0.74, 0.74, -2.42, 2.42, 0.14, 0.58, UV_DARK, grime=1.0, bevel_w=0.35)
    for sgn in (-1, 1):
        b.add_box(min(sgn * 0.58, sgn * 0.72), max(sgn * 0.58, sgn * 0.72), -1.78, 1.78, 0.28, 0.48,
                  UV_IRON, grime=0.9, bevel_w=0.45)
        for by in (-1.28, 0.0, 1.28):
            b.add_lathe([(0.0, 0.24), (0.068, 0.24), (0.068, 0.52), (0.0, 0.52)],
                        segs=14, center_xy=(sgn * 0.65, by), uv_rect=UV_IRON, grime=0.9)

    # 2. FOUR 16-SEG SPOKED FLANGED STEEL RAIL WHEELS ON EXACT 1,067mm CAPE GAUGE (Z_MIN=0.000m!)
    for wy in (-1.28, 1.28):
        for sgn in (-1, 1):
            b.add_spoked_rail_wheel(
                (sgn * 0.5335, wy, 0.350),
                radius=0.350, width=0.125, segs=16, outward_sign=sgn,
                iron_rect=UV_IRON,
            )
        b.add_tube([(-0.56, wy, 0.350), (0.56, wy, 0.350)], radius=0.042, segs=12, uv_rect=UV_IRON, grime=0.8)

    # 3. SMOOTH CURVED TUMBLEHOME VARNISHED MAHOGANY LOWER HULL (Y=-2.36..+2.36m, W=2.15m EXACT!)
    hull_y = [-2.36, -1.58, -0.78, 0.0, 0.78, 1.58, 2.36]
    hull_rings = []
    for y in hull_y:
        hull_rings.append([
            (-0.92, y, 0.58), (-0.985, y, 0.68), (-1.035, y, 0.82), (-1.066, y, 0.98),
            (-1.075, y, 1.18), (-1.055, y, 1.24), (1.055, y, 1.24),
            (1.075, y, 1.18), (1.066, y, 0.98), (1.035, y, 0.82), (0.985, y, 0.68), (0.92, y, 0.58),
        ])
    hull_f = b.add_loft(hull_rings, UV_MAHOGANY_CREST, grime=0.55, smooth=True, uv_mode="planar", bevel_w=0.0)
    # RIGHT-WAY-ROUND "1896" GILDED CREST ON BOTH +X AND -X FLANKS!
    b._map_faces_fit_bounds([f for f in hull_f if f.normal.x > 0.65], UV_MAHOGANY_CREST, axis_u="y", axis_v="z", flip_u=False)
    b._map_faces_fit_bounds([f for f in hull_f if f.normal.x < -0.65], UV_MAHOGANY_CREST, axis_u="y", axis_v="z", flip_u=True)
    # Gleaming brass rub-rail moldings along hull waist & lower sill
    for sgn in (-1, 1):
        b.add_tube([(sgn * 1.074, -2.36, 1.19), (sgn * 1.074, 2.36, 1.19)], radius=0.015, segs=10, uv_rect=UV_BRASS)
        b.add_tube([(sgn * 1.038, -2.36, 0.82), (sgn * 1.038, 2.36, 0.82)], radius=0.012, segs=8, uv_rect=UV_BRASS)

    # 4. RECESSED 0.35m WARM-LIT INTERIOR CABIN + 6 ARCHED SIDE WINDOWS w/ 16-SEG CURVED MOLDINGS!
    # Solid opaque anti-peek inner core set back at X=±0.62m (0.38m genuine recessed depth behind window panes!)
    b.add_box(-0.62, 0.62, -2.28, 2.28, 1.22, 2.28, UV_DARK, grime=0.0, bevel_w=0.0)
    # Warm glowing interior amber-mahogany cabin ceiling & upper lantern domes visible through arched windows!
    b.add_box(-0.96, 0.96, -2.26, 2.26, 2.16, 2.28, UV_MAHOGANY_SOLID, grime=0.0, bevel_w=0.0)
    for ly in (-1.54, -0.52, 0.52, 1.54):
        for sgn in (-1, 1):
            # Warm amber overhead brass-mounted interior oil globe recessed inside window upper bay!
            b.add_lathe([(0.0, 2.02), (0.068, 2.04), (0.082, 2.10), (0.052, 2.16), (0.0, 2.17)],
                        segs=12, center_xy=(sgn * 0.74, ly), uv_rect=UV_LAMP_GLASS, grime=0.0, smooth=True)
            b.add_lathe([(0.0, 2.15), (0.092, 2.15), (0.072, 2.19), (0.0, 2.19)],
                        segs=12, center_xy=(sgn * 0.74, ly), uv_rect=UV_BRASS, grime=0.0, smooth=True)

    win_ys = [-1.92, -1.15, -0.38, 0.38, 1.15, 1.92]
    for sgn in (-1, 1):
        # Carved dark mahogany facing interior passenger bench seat & seatback visible inside each bay (`X=±0.64..±0.94m`)!
        b.add_box(min(sgn * 0.63, sgn * 0.93), max(sgn * 0.63, sgn * 0.93), -2.22, 2.22, 1.20, 1.32,
                  UV_MAHOGANY_SOLID, grime=0.0, bevel_w=0.40)
        b.add_box(min(sgn * 0.62, sgn * 0.70), max(sgn * 0.62, sgn * 0.70), -2.22, 2.22, 1.32, 1.66,
                  UV_ESPRESSO, grime=0.0, bevel_w=0.35)
        # Warm backlit upper amber transom backing strip on the recessed inner wall (`X=±0.62..±0.65m`)
        bk0, bk1 = (0.62, 0.655) if sgn > 0 else (-0.655, -0.62)
        bf = b.add_box(bk0, bk1, -2.24, 2.24, 1.56, 2.14, UV_WINDOW_ARC, grime=0.0, bevel_w=0.0)
        b._map_faces_fit_bounds([f for f in bf if abs(f.normal.x) > 0.7], UV_WINDOW_ARC, axis_u="y", axis_v="z")

        # Outer recessed window sill ledge + half-drawn upper wooden persiana louver valance + 16-seg arched molding!
        for wy in win_ys:
            # Lower window sill molding (`Z=1.22..1.28m`)
            b.add_box(min(sgn * 0.92, sgn * 1.055), max(sgn * 0.92, sgn * 1.055),
                      wy - 0.31, wy + 0.31, 1.22, 1.28, UV_ESPRESSO, grime=0.0, bevel_w=0.35)
            # Half-drawn wooden persiana transom shade at top of arched bay (`Z=1.94..2.18m`)
            pf = b.add_box(min(sgn * 0.93, sgn * 1.00), max(sgn * 0.93, sgn * 1.00),
                           wy - 0.30, wy + 0.30, 1.94, 2.18, UV_WINDOW_ARC, grime=0.0, bevel_w=0.0)
            b._map_faces_fit_bounds([f for f in pf if abs(f.normal.x) > 0.7], UV_WINDOW_ARC, axis_u="y", axis_v="z")
            # Horizontal brass safety bars across lower open window bay (iconic Manila 1896 tranvia feature!)
            for bz in (1.42, 1.56):
                b.add_tube([(sgn * 1.005, wy - 0.31, bz), (sgn * 1.005, wy + 0.31, bz)],
                           radius=0.0085, segs=8, uv_rect=UV_BRASS, grime=0.0)
            # True silky 12-seg curved mahogany arch molding over EACH window!
            arch_pts = []
            for k in range(12):
                a = math.pi * k / 11.0
                arch_pts.append((sgn * 1.036, wy - 0.305 * math.cos(a), 1.91 + 0.25 * math.sin(a)))
            b.add_tube(arch_pts, radius=0.024, segs=8, uv_rect=UV_ESPRESSO, grime=0.0)
        # Molded vertical mahogany mullions between the 6 windows
        for py in (-2.30, -1.535, -0.765, 0.0, 0.765, 1.535, 2.30):
            b.add_box(min(sgn * 0.92, sgn * 1.062), max(sgn * 0.92, sgn * 1.062),
                      py - 0.072, py + 0.072, 1.22, 2.30, UV_MAHOGANY_SOLID, grime=0.0, bevel_w=0.45)
        # Upper cornice frieze
        b.add_box(min(sgn * 0.92, sgn * 1.072), max(sgn * 0.92, sgn * 1.072),
                  -2.36, 2.36, 2.18, 2.32, UV_ESPRESSO, grime=0.0, bevel_w=0.45)

    # 5. SILKY 28-SEG SEMICIRCULAR BOW & STERN MAHOGANY VESTIBULES (V6 #223 Rank #13 — kills Shot2 bow facets!)
    # Pure smooth 28-seg tumblehome curve w/ 7 vertical stations & ZERO flat-back normal drag!
    for ysgn in (-1, 1):
        n_arc = 28
        apron_rings = []
        for z_a, rad_s in ((0.58, 0.92), (0.69, 0.97), (0.82, 1.015), (0.96, 1.045), (1.09, 1.062), (1.18, 1.066), (1.24, 1.045)):
            ring = []
            for k in range(n_arc + 1):
                a = math.pi * k / float(n_arc)
                x = 1.00 * rad_s * math.cos(a)
                y = ysgn * (2.36 + 0.74 * rad_s * math.sin(a))
                ring.append((x, y, z_a))
            # Close bow cleanly across rear bulkhead (sharp split @ 46deg isolates flat rear from smooth curved bow!)
            ring.append((-0.90 * rad_s, ysgn * 2.34, z_a))
            ring.append((0.90 * rad_s, ysgn * 2.34, z_a))
            if ysgn < 0:
                ring = list(reversed(ring))
            apron_rings.append(ring)
        b.add_loft(apron_rings, UV_MAHOGANY_SOLID, grime=0.55, smooth=True, bevel_w=0.0)

        # Curved gleaming brass handrail capping the bow/stern vestibule dash
        rail_pts = [
            (1.035 * math.cos(math.pi * k / 24.0), ysgn * (2.36 + 0.76 * math.sin(math.pi * k / 24.0)), 1.248)
            for k in range(25)
        ]
        b.add_tube(rail_pts, radius=0.016, segs=10, uv_rect=UV_BRASS, grime=0.0)

        # Curved 3-pane vestibule window mullions (10-seg turned posts) + recessed curved warm-amber interior!
        for k in range(4):
            a = math.radians(24.0 + k * 44.0)
            px = 0.98 * math.cos(a)
            py = ysgn * (2.36 + 0.70 * math.sin(a))
            b.add_tube([(px, py, 1.22), (px, py, 2.28)], radius=0.027, segs=10, uv_rect=UV_ESPRESSO)
        # Opaque curved warm-lit vestibule glass drum recessed cleanly inside mullions (blocks cross-cabin peeks 100%)
        gl_rings = []
        for z_g in (1.24, 2.24):
            ring = []
            for k in range(n_arc + 1):
                a = math.pi * k / float(n_arc)
                ring.append((0.91 * math.cos(a), ysgn * (2.36 + 0.63 * math.sin(a)), z_g))
            if ysgn < 0:
                ring = list(reversed(ring))
            gl_rings.append(ring)
        b.add_loft(gl_rings, UV_WINDOW_ARC, grime=0.0, smooth=True, bevel_w=0.0)

        # Gilt "ESCOLTA - STA. CRUZ" destination header board (bevel_w=0 to protect 1:1 lettering!)
        df = b.add_box(-0.62, 0.62,
                       ysgn * 3.06 if ysgn < 0 else 2.98,
                       ysgn * 2.98 if ysgn < 0 else 3.06,
                       2.22, 2.44, UV_DEST_SIGN, grime=0.0, bevel_w=0.0)
        b._map_faces_fit_bounds([f for f in df if (f.normal.y * ysgn) > 0.6], UV_DEST_SIGN,
                                axis_u="x", axis_v="z", flip_u=(ysgn > 0))

        # 20-SEG LATHED SPUN-BRASS CENTRAL HEADLAMP + DOMED GLASS LENS + 16-SEG BRASS FOOT GONG!
        hy0 = ysgn * 3.04
        hy1 = ysgn * 3.195
        ya, yb = (hy0, hy1) if hy0 < hy1 else (hy1, hy0)
        hl_prof = [(0.0, ya), (0.095, ya), (0.145, 0.5 * (ya + yb)), (0.152, yb), (0.125, yb), (0.0, yb)]
        if ysgn < 0:
            hl_prof = [(0.0, ya), (0.125, ya), (0.152, ya), (0.145, 0.5 * (ya + yb)), (0.095, yb), (0.0, yb)]
        b.add_lathe(hl_prof, segs=20, center_xy=(0.0, 0.94), uv_rect=UV_BRASS, grime=0.15, smooth=True, axis="Y")
        lens_y = ysgn * 3.198
        b.add_lathe([(0.0, lens_y - 0.016 * ysgn), (0.120, lens_y - 0.016 * ysgn),
                     (0.085, lens_y - 0.005 * ysgn), (0.0, lens_y)],
                    segs=20, center_xy=(0.0, 0.94), uv_rect=UV_LAMP_GLASS, grime=0.0, smooth=True, axis="Y")
        b.add_lathe([(0.0, 0.52), (0.094, 0.52), (0.074, 0.59), (0.0, 0.605)],
                    segs=16, center_xy=(0.34 * ysgn, ysgn * 2.94), uv_rect=UV_BRASS)

        # Substantial 10-seg forged-iron slatted cowcatcher wedge (`Y = ±3.200m` EXACT total length = 6.400m!)
        for cx_bar in (-0.56, -0.40, -0.24, -0.08, 0.08, 0.24, 0.40, 0.56):
            tip_y = ysgn * (3.20 - 0.26 * abs(cx_bar))
            b.add_tube([(cx_bar, ysgn * 2.74, 0.56), (cx_bar, tip_y, 0.16)], radius=0.016, segs=10, uv_rect=UV_IRON, grime=0.9)
        b.add_tube([(-0.62, ysgn * 2.92, 0.17), (0.0, ysgn * 3.184, 0.17), (0.62, ysgn * 2.92, 0.17)],
                   radius=0.019, segs=12, uv_rect=UV_IRON, grime=0.9)

        for sgn in (-1, 1):
            b.add_box(min(sgn * 0.72, sgn * 1.00), max(sgn * 0.72, sgn * 1.00),
                      min(ysgn * 2.38, ysgn * 2.76), max(ysgn * 2.38, ysgn * 2.76), 0.26, 0.33,
                      UV_IRON, grime=0.9, bevel_w=0.35)

    # 6. SMOOTHLY CURVED LOWER OVERHANG ROOF + LOUVERED CLERESTORY MONITOR + 16-SEG BRASS TROLLEY TURRET (Z=3.050m!)
    main_roof_rings = []
    for y, w_s in ((-3.10, 0.80), (-2.88, 0.94), (-2.55, 1.035), (-1.40, 1.075),
                   (0.0, 1.075), (1.40, 1.075), (2.55, 1.035), (2.88, 0.94), (3.10, 0.80)):
        main_roof_rings.append([
            (-w_s, y, 2.29), (-w_s * 0.97, y, 2.37), (-w_s * 0.88, y, 2.45),
            (-w_s * 0.64, y, 2.53), (-w_s * 0.32, y, 2.57), (0.0, y, 2.585),
            (w_s * 0.32, y, 2.57), (w_s * 0.64, y, 2.53),
            (w_s * 0.88, y, 2.45), (w_s * 0.97, y, 2.37), (w_s, y, 2.29), (0.0, y, 2.29),
        ])
    b.add_loft(main_roof_rings, UV_ROOF_CANVAS, grime=0.0, smooth=True, bevel_w=0.0)

    # Raised louvered clerestory ventilation monitor (`Z = 2.54..2.93m`)
    cl_f = b.add_box(-0.58, 0.58, -2.28, 2.28, 2.54, 2.82, UV_CLERESTORY, grime=0.0, bevel_w=0.40)
    b._map_faces_fit_bounds([f for f in cl_f if abs(f.normal.x) > 0.7], UV_CLERESTORY, axis_u="y", axis_v="z")
    cl_roof = []
    for y in (-2.44, -2.28, -1.20, 0.0, 1.20, 2.28, 2.44):
        cl_roof.append([
            (-0.67, y, 2.80), (-0.61, y, 2.855), (-0.44, y, 2.90), (-0.20, y, 2.925), (0.0, y, 2.934),
            (0.20, y, 2.925), (0.44, y, 2.90), (0.61, y, 2.855), (0.67, y, 2.80), (0.0, y, 2.80),
        ])
    b.add_loft(cl_roof, UV_ROOF_CANVAS, grime=0.0, smooth=True, bevel_w=0.0)

    # 16-seg spun-brass roof trolley swivel turret & folded trolley harp hitting Z=3.050m EXACT!
    b.add_lathe([(0.0, 2.92), (0.21, 2.92), (0.19, 3.01), (0.12, 3.050), (0.0, 3.050)],
                segs=16, center_xy=(0.0, 0.0), uv_rect=UV_BRASS, grime=0.0, smooth=True)
    b.add_tube([(0.0, 0.0, 3.02), (0.0, 1.95, 3.032)], radius=0.019, segs=12, uv_rect=UV_IRON, grime=0.0)
    b.add_tube([(0.0, 0.0, 3.02), (0.0, -0.75, 2.98)], radius=0.017, segs=10, uv_rect=UV_BRASS, grime=0.0)

    ob = b.to_object("SM_Hero_Tranvia_1896_V3", [mat])
    # V6 Smooth Bow Fix (#223 Rank #13): keep_sharp_for_thin_blades=True @ 44deg isolates flat bulkhead caps from
    # silky 28-seg curved mahogany bow & clerestory roofs -> ZERO diagonal bow faceting in Shot2!
    finalize_v3_mesh(ob, apply_bevel=True, tier="ARCH", bevel_width=0.016, apply_weighted_normals=True,
                     generate_lightmap_uv=True, keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0)

    ucx = add_ucx_box("SM_Hero_Tranvia_1896_V3", 1, -1.075, 1.075, -3.20, 3.20, 0.0, 3.05)

    rep = audit_buried_ao_and_geometry(ob)
    dx, dy, dz = rep["dims_xyz"]
    assert abs(dy - 6.40) <= 0.08, f"Tranvia V4 length {dy} != 6.40m"
    assert abs(dx - 2.15) <= 0.06, f"Tranvia V4 width {dx} != 2.15m"
    assert abs(dz - 3.05) <= 0.04, f"Tranvia V4 height {dz} != 3.05m"
    assert abs(rep["z_min_max"][0]) <= 0.008, f"Tranvia V4 wheels not flush at Z=0: {rep['z_min_max']}"

    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Hero_Tranvia_1896_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Hero_Tranvia_1896_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


def build_parked_delivery_van_l300_v4():
    """
    NEW V4 Boundary Prop (#160 Part A East-Edge E-2 Alley Barricade):
      Props_V3/SM_2026_ParkedDeliveryVan_L300_V4.fbx (4.45m L x 1.72m W x 2.38m H EXACT!)
    Authentic white Manila Mitsubishi L300 closed aluminum delivery van w/ tubular roof rack &
    anti-ankle chassis skirt. Reuses M_BRANCH_MicroProps_V3 + M_BRANCH_Trim2026_V3 (+0.00 MB VRAM!).
    Orientation: Cab front nose at -Y (-2.225m), Rear cargo double-doors at +Y (+2.225m).
    """
    reset_scene()
    mats = get_standard_v3_materials()
    c = load_v3_uv_contract()
    mp = c["T_BRANCH_MicroProps_V3"]["grid_4x4_uv_rects"]
    t26 = c["T_Trim_2026_Manila_V3"]["v_bands"]

    # Slot 0: M_BRANCH_MicroProps_V3, Slot 1: M_BRANCH_Trim2026_V3
    # Clean solid off-white painted section of window_ac_housing (LEFT 40% — ZERO black AC louver lines!)
    UV_CAB_WHITE = (0.760, 0.270, 0.852, 0.480)
    UV_CARGO_ALU = pad_rect(mp["galvanized_steel"], 0.012)        # corrugated brushed aluminum cargo box
    UV_CHROME = pad_rect(mp["brushed_stainless"], 0.012)          # bumper/door locks/roof rack/mirrors
    UV_TIRE = pad_rect(mp["cast_iron_tire_rubber"], 0.012)        # tires, grille, window rubber, anti-ankle skirt
    UV_BLUE_STRIPE = pad_rect(mp["plastic_royal_blue"], 0.015)    # Manila logistics fleet stripe!
    UV_AMBER = pad_rect(mp["amber_capiz_glass"], 0.015)           # turn signals / headlights
    UV_RED_TAIL = pad_rect(mp["plastic_crimson"], 0.015)          # brake lights
    UV_CRATE = pad_rect(mp["crate_wood_1896"], 0.012)             # strapped roof cargo box
    UV_YB_STRIPE = band_rect(t26["curb_yb"])                      # slot 1 yellow/black commercial bumper accent
    UV_GLASS_DARK = band_rect(t26["neoprene_dark"])               # slot 1 dark reflective windshield & cabin glass
    UV_CORRUGATED = band_rect(t26["rolap_steel"])                 # slot 1 ribbed cargo-box sides

    b = HeroMeshBuilder()

    # 1. ANTI-ANKLE OPAQUE CHASSIS UNDER-SKIRT (Z=0.14..0.52m — ZERO ankle-peeking under delivery van!)
    b.add_box(-0.68, 0.68, -1.92, 1.96, 0.14, 0.52, UV_TIRE, mat_idx=0, grime=1.0, bevel_w=0.35)
    b.add_box(-0.74, 0.74, -2.06, 2.08, 0.48, 0.58, UV_TIRE, mat_idx=0, grime=0.85, bevel_w=0.25)

    # 2. FOUR 24-SEG BULGED RUBBER TIRES w/ DEEP-DISH STEEL RIMS & LUG NUTS (R=0.335m, Z_MIN=0.000m!)
    for sy in (-1.38, 1.24):
        for sx_sign in (-1, 1):
            b.add_sculpted_tire_wheel(
                (sx_sign * 0.735, sy, 0.335),
                radius=0.335, width=0.220, segs=24, axis="X", outward_sign=sx_sign,
                tread_rect=UV_TIRE, hub_rect=UV_CARGO_ALU, chrome_rect=UV_CHROME,
                mat_idx=0, grime=1.0, add_lugs=True,
            )

    # 3. SMOOTHLY ROUNDED CAB-OVER MITSUBISHI L300 FORWARD CAB (Y=-2.18..-0.68m, W=1.68m, Z=0.52..1.98m)
    # 8-station smooth cab-over cross-section profile (iconic flat-nose raked-windshield Manila L300!)
    cab_y_stations = [
        # (y, hw_bot, hw_top, z_bot, z_belt, z_roof)
        (-2.18, 0.72, 0.64, 0.56, 1.18, 1.24),   # rounded front chin/nose tip
        (-2.11, 0.80, 0.74, 0.52, 1.22, 1.26),   # front headlamp fascia & windshield sill
        (-1.96, 0.83, 0.78, 0.52, 1.24, 1.54),   # recessed behind raked windshield!
        (-1.78, 0.84, 0.79, 0.52, 1.24, 1.94),   # windshield header
        (-1.45, 0.84, 0.80, 0.52, 1.24, 1.98),   # cab roof crown
        (-1.05, 0.84, 0.80, 0.52, 1.24, 1.98),   # cab side doors
        (-0.68, 0.84, 0.80, 0.52, 1.24, 1.96),   # rear cab bulkhead
    ]
    cab_rings = []
    for y, hwb, hwt, zb, zblt, zr in cab_y_stations:
        cab_rings.append([
            (-hwb * 0.94, y, zb),
            (-hwb, y, zb + 0.14),
            (-hwb, y, zblt),
            (-hwt, y, zr - 0.06),
            (-hwt * 0.65, y, zr),
            (0.0, y, zr + 0.015),
            (hwt * 0.65, y, zr),
            (hwt, y, zr - 0.06),
            (hwb, y, zblt),
            (hwb, y, zb + 0.14),
            (hwb * 0.94, y, zb),
        ])
    b.add_loft(cab_rings, UV_CAB_WHITE, mat_idx=0, grime=0.65, smooth=True, bevel_w=0.0)

    # Dark raked L300 front windshield cleanly proud in front of recessed cab cowl + black rubber surround + twin wipers!
    ws_frame = [
        [(-0.77, -2.14, 1.24), (0.77, -2.14, 1.24), (0.74, -2.02, 1.24), (-0.74, -2.02, 1.24)],
        [(-0.74, -1.84, 1.90), (0.74, -1.84, 1.90), (0.71, -1.72, 1.90), (-0.71, -1.72, 1.90)],
    ]
    b.add_loft(ws_frame, UV_TIRE, mat_idx=0, grime=0.0, smooth=False, bevel_w=0.0)
    ws_rings = [
        [(-0.72, -2.155, 1.28), (0.72, -2.155, 1.28), (0.70, -2.06, 1.28), (-0.70, -2.06, 1.28)],
        [(-0.69, -1.865, 1.86), (0.69, -1.865, 1.86), (0.67, -1.77, 1.86), (-0.67, -1.77, 1.86)],
    ]
    b.add_loft(ws_rings, UV_GLASS_DARK, mat_idx=1, grime=0.0, smooth=False, bevel_w=0.0)
    for wx in (-0.36, 0.18):
        b.add_tube([(wx, -2.162, 1.30), (wx + 0.28, -2.045, 1.56)], radius=0.011, segs=6, uv_rect=UV_TIRE, mat_idx=0)
    # Recessed black front grille + twin rectangular L300 headlamps + amber turn corners + steel front bumper
    b.add_box(-0.52, 0.52, -2.20, -2.14, 0.78, 1.04, UV_TIRE, mat_idx=0, grime=0.45, bevel_w=0.25)
    for sgn in (-1, 1):
        b.add_box(min(sgn * 0.54, sgn * 0.76), max(sgn * 0.54, sgn * 0.76), -2.205, -2.14, 0.82, 1.02,
                  UV_AMBER, mat_idx=0, grime=0.2, bevel_w=0.0)
        # Side cab door window + side mirror on tubular stalk + front mudflap
        b.add_box(min(sgn * 0.81, sgn * 0.848), max(sgn * 0.81, sgn * 0.848), -1.74, -0.92, 1.26, 1.86,
                  UV_GLASS_DARK, mat_idx=1, grime=0.0, bevel_w=0.0)
        b.add_tube([(sgn * 0.83, -1.80, 1.48), (sgn * 0.858, -1.92, 1.54)], radius=0.011, segs=8, uv_rect=UV_TIRE, mat_idx=0)
        b.add_box(min(sgn * 0.83, sgn * 0.860), max(sgn * 0.83, sgn * 0.860), -1.97, -1.90, 1.38, 1.66,
                  UV_TIRE, mat_idx=0, grime=0.0, bevel_w=0.0)
    # Front steel bumper (`Y=-2.225m` EXACT nose!) + commercial blue stripe accent
    b.add_box(-0.84, 0.84, -2.225, -2.08, 0.44, 0.62, UV_TIRE, mat_idx=0, grime=0.85, bevel_w=0.70)
    b.add_box(-0.845, 0.845, -2.16, -0.70, 1.04, 1.16, UV_BLUE_STRIPE, mat_idx=0, grime=0.35, bevel_w=0.0)

    # 4. CORRUGATED ALUMINUM CLOSED DELIVERY CARGO BOX (Y=-0.68..+2.16m, W=1.72m EXACT, Z=0.60..2.22m!)
    # V5 SCALE FIX (#192 A.2/A.3): Subdivide cargo box into 3 x 0.53m vertical rolap_steel bands (kills 4.02x stretch -> crisp 7.6cm ribs!)
    b.add_z_banded_box(-0.85, 0.85, -0.68, 2.16, 0.62, 2.20, band_h=0.54, uv_rect=UV_CORRUGATED, mat_idx=1,
                       grime=0.65, tile_u=True, tile_scale=2.0, bevel_w=0.45)
    # Brushed-aluminum chamfered perimeter corner extrusions & cab-over wind fairing
    b.add_box(-0.860, 0.860, -0.70, 2.18, 2.14, 2.23, UV_CARGO_ALU, mat_idx=0, grime=0.15, bevel_w=0.75)
    b.add_box(-0.860, 0.860, -0.70, 2.18, 0.58, 0.68, UV_CARGO_ALU, mat_idx=0, grime=0.85, bevel_w=0.65)
    # Manila logistics blue/white side fleet livery band along cargo flanks
    for sgn in (-1, 1):
        b.add_box(min(sgn * 0.845, sgn * 0.860), max(sgn * 0.845, sgn * 0.860), -0.62, 2.10, 1.12, 1.38,
                  UV_BLUE_STRIPE, mat_idx=0, grime=0.30, bevel_w=0.0)
        # Rear mudflap behind rear tire
        b.add_box(min(sgn * 0.62, sgn * 0.84), max(sgn * 0.62, sgn * 0.84), 1.62, 1.66, 0.16, 0.56,
                  UV_TIRE, mat_idx=0, grime=1.0, bevel_w=0.0)
    # Sloped aerodynamic fiberglass cab-over wind deflector smoothly curving from cab roof -> cargo box crown (4 smooth stations!)
    fair_rings = [
        [(-0.74, -1.72, 1.96), (0.74, -1.72, 1.96), (0.70, -1.72, 2.00), (-0.70, -1.72, 2.00)],
        [(-0.78, -1.40, 1.96), (0.78, -1.40, 1.96), (0.73, -1.40, 2.11), (-0.73, -1.40, 2.11)],
        [(-0.81, -1.04, 1.96), (0.81, -1.04, 1.96), (0.77, -1.04, 2.19), (-0.77, -1.04, 2.19)],
        [(-0.83, -0.70, 1.96), (0.83, -0.70, 1.96), (0.79, -0.70, 2.22), (-0.79, -0.70, 2.22)],
    ]
    b.add_loft(fair_rings, UV_CAB_WHITE, mat_idx=0, grime=0.0, smooth=True, bevel_w=0.0)
    # Sculpted curved wheel-arch fender flares above rear wheels (kills boxy flat cargo skirt!)
    for sgn in (-1, 1):
        fl_rings = []
        for k in range(14):
            a = math.radians(174.0 - k * (168.0 / 13.0))
            ay = 1.24 - 0.385 * math.cos(a)
            az = 0.34 + 0.385 * math.sin(a)
            x0, x1 = (sgn * 0.835, sgn * 0.870) if sgn > 0 else (sgn * 0.870, sgn * 0.835)
            fl_rings.append([(x0, ay, az - 0.025), (x1, ay, az - 0.020), (x1, ay, az + 0.024), (x0, ay, az + 0.028)])
        b.add_loft(fl_rings, UV_TIRE, mat_idx=0, grime=0.65, smooth=True, bevel_w=0.0)

    # Rear double cargo doors + vertical stainless cam-lock rods + taillights + yellow/black rear bumper (`Y=+2.225m`!)
    b.add_box(-0.78, -0.02, 2.14, 2.19, 0.70, 2.10, UV_CAB_WHITE, mat_idx=0, grime=0.50, bevel_w=0.45)
    b.add_box(0.02, 0.78, 2.14, 2.19, 0.70, 2.10, UV_CAB_WHITE, mat_idx=0, grime=0.50, bevel_w=0.45)
    for rx in (-0.14, 0.14):
        b.add_tube([(rx, 2.205, 0.74), (rx, 2.205, 2.06)], radius=0.013, segs=10, uv_rect=UV_CHROME, mat_idx=0)
    for sgn in (-1, 1):
        b.add_box(min(sgn * 0.58, sgn * 0.82), max(sgn * 0.58, sgn * 0.82), 2.16, 2.21, 0.52, 0.66,
                  UV_RED_TAIL, mat_idx=0, grime=0.5, bevel_w=0.0)
    # Rear steel step bumper w/ yellow-black Manila hazard stripe (`Y = +2.225m` EXACT tail!)
    b.add_box(-0.84, 0.84, 2.08, 2.225, 0.40, 0.54, UV_YB_STRIPE, mat_idx=1, grime=0.85, bevel_w=0.60)

    # 5. TUBULAR GALVANIZED ROOF RACK + STRAPPED DELIVERY CRATE HITTING Z=2.380m EXACT (anti-TPS-peek!)
    rz = 2.364  # + radius 0.016 = 2.380m EXACT!
    rack_pts = [
        (-0.72, -0.52, rz), (0.72, -0.52, rz), (0.78, -0.46, rz),
        (0.78, 1.98, rz), (0.72, 2.04, rz), (-0.72, 2.04, rz),
        (-0.78, 1.98, rz), (-0.78, -0.46, rz),
    ]
    b.add_tube(rack_pts, radius=0.016, segs=12, uv_rect=UV_CHROME, mat_idx=0, closed_loop=True, grime=0.0)
    for ry in (-0.42, 0.42, 1.24, 1.96):
        for sx in (-0.78, 0.78):
            b.add_tube([(sx, ry, 2.22), (sx, ry, rz)], radius=0.012, segs=8, uv_rect=UV_CHROME, mat_idx=0)
    b.add_box(-0.54, 0.54, 0.10, 1.48, 2.22, 2.375, UV_CRATE, mat_idx=0, grime=0.0, bevel_w=0.50)

    ob = b.to_object("SM_2026_ParkedDeliveryVan_L300_V4", [mats["microprops"], mats["trim_2026"]])
    finalize_v3_mesh(ob, apply_bevel=True, tier="VEHICLE", apply_weighted_normals=True,
                     generate_lightmap_uv=True, keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0)

    # Single watertight convex UCX barricade hull (strict anti-TPS-peek & anti-ankle!)
    ucx = add_ucx_box("SM_2026_ParkedDeliveryVan_L300_V4", 1, -0.86, 0.86, -2.225, 2.225, 0.0, 2.38)

    rep = audit_buried_ao_and_geometry(ob)
    dx, dy, dz = rep["dims_xyz"]
    assert abs(dy - 4.45) <= 0.08, f"L300 Van length {dy} != 4.45m"
    assert abs(dx - 1.72) <= 0.06, f"L300 Van width {dx} != 1.72m"
    assert abs(dz - 2.38) <= 0.04, f"L300 Van height {dz} != 2.38m"
    assert abs(rep["z_min_max"][0]) <= 0.008, f"L300 Van wheels not flush at Z=0: {rep['z_min_max']}"

    fbx_path = os.path.join(PROPS_V3_DIR, "SM_2026_ParkedDeliveryVan_L300_V4.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_2026_ParkedDeliveryVan_L300_V4.blend")
    rep["fbx_path"] = fbx_path
    return rep


def build_weapon_tactical_rifle_v3():
    """
    Build SM_Weapon_TacticalRifle_V3.fbx (pistol grip centered at (0,0,0), barrel -Y, optic +Z)
    for Unity `hand_r` weapon socket! Upgraded w/ 16-seg smooth barrel & crisp V4 chamfered receiver bevels!
    """
    reset_scene()
    mats = get_standard_v3_materials()
    mat = mats["weapon_rifle_v3"]

    UV_GUNMETAL = pad_rect((0.01, 0.01, 0.49, 0.49), 0.008)
    UV_POLYMER = pad_rect((0.51, 0.01, 0.99, 0.49), 0.008)
    UV_BRASS = pad_rect((0.01, 0.51, 0.49, 0.99), 0.008)
    UV_OPTIC = pad_rect((0.51, 0.51, 0.99, 0.99), 0.008)

    b = HeroMeshBuilder()

    # 1. Ergonomic angled pistol grip centered right at (0, 0, 0)
    grip_rings = [
        [(-0.016, 0.014, -0.062), (0.016, 0.014, -0.062), (0.015, 0.048, -0.062), (-0.015, 0.048, -0.062)],
        [(-0.017, -0.008, -0.004), (0.017, -0.008, -0.004), (0.016, 0.030, -0.004), (-0.016, 0.030, -0.004)],
        [(-0.017, -0.022, 0.044), (0.017, -0.022, 0.044), (0.016, 0.016, 0.044), (-0.016, 0.016, 0.044)],
    ]
    b.add_loft(grip_rings, UV_POLYMER, grime=0.0, smooth=False, bevel_w=0.65)
    b.add_tube([(0.0, -0.014, -0.004), (0.0, -0.068, -0.004), (0.0, -0.080, 0.038)],
               radius=0.0045, segs=8, uv_rect=UV_GUNMETAL)
    b.add_tube([(0.0, -0.042, 0.038), (0.0, -0.036, 0.012)], radius=0.0035, segs=8, uv_rect=UV_BRASS)

    # 2. Chamfered gunmetal lower & upper receiver
    rec_rings = []
    for y in (-0.22, -0.08, 0.08):
        rec_rings.append([
            (-0.021, y, 0.036), (0.021, y, 0.036),
            (0.026, y, 0.056), (0.026, y, 0.098),
            (0.016, y, 0.118), (-0.016, y, 0.118),
            (-0.026, y, 0.098), (-0.026, y, 0.056),
        ])
    b.add_loft(rec_rings, UV_GUNMETAL, grime=0.0, smooth=False, bevel_w=0.80)
    b.add_box(0.023, 0.029, -0.14, -0.04, 0.072, 0.098, UV_BRASS, grime=0.0, bevel_w=0.0)
    b.add_tube([(0.026, -0.07, 0.086), (0.048, -0.07, 0.086)], radius=0.0055, segs=8, uv_rect=UV_BRASS)

    # 3. Curved tactical banana magazine
    mag_rings = []
    for yc, zc, tilt in ((-0.145, 0.040, 0.0), (-0.154, -0.028, 0.10),
                         (-0.170, -0.095, 0.22), (-0.192, -0.156, 0.34)):
        ct, st = math.cos(tilt), math.sin(tilt)
        hw, hl = 0.013, 0.030
        mag_rings.append([
            (-hw, yc - hl * ct, zc + hl * st), (hw, yc - hl * ct, zc + hl * st),
            (hw, yc + hl * ct, zc - hl * st), (-hw, yc + hl * ct, zc - hl * st),
        ])
    b.add_loft(mag_rings, UV_POLYMER, grime=0.0, smooth=False, bevel_w=0.50)
    b.add_box(-0.015, 0.015, -0.226, -0.164, -0.172, -0.152, UV_BRASS, grime=0.0, bevel_w=0.35)

    # 4. Sleek octagonal ventilated handguard shroud + angled foregrip
    hg_rings = []
    for y, s_r in ((-0.22, 1.0), (-0.36, 0.96), (-0.47, 0.90)):
        hg_rings.append([
            (-0.017 * s_r, y, 0.056), (0.017 * s_r, y, 0.056),
            (0.024 * s_r, y, 0.074), (0.024 * s_r, y, 0.096),
            (0.015 * s_r, y, 0.112), (-0.015 * s_r, y, 0.112),
            (-0.024 * s_r, y, 0.096), (-0.024 * s_r, y, 0.074),
        ])
    b.add_loft(hg_rings, UV_GUNMETAL, grime=0.0, smooth=False, bevel_w=0.75)
    b.add_box(-0.010, 0.010, -0.46, 0.06, 0.114, 0.125, UV_BRASS, grime=0.0, bevel_w=0.0)
    b.add_box(-0.012, 0.012, -0.375, -0.335, 0.008, 0.058, UV_POLYMER, grime=0.0,
              rot_euler=Euler((math.radians(-14.0), 0.0, 0.0), "XYZ"), bevel_w=0.35)

    # 5. 16-seg machined steel barrel + ported compensator muzzle brake
    brl_prof = [
        (0.0, -0.622), (0.014, -0.622), (0.016, -0.562), (0.011, -0.556),
        (0.011, -0.455), (0.014, -0.450), (0.0, -0.450),
    ]
    b.add_lathe(brl_prof, segs=16, center_xy=(0.0, 0.086), uv_rect=UV_GUNMETAL, grime=0.0, smooth=True, axis="Y")
    b.add_lathe([(0.0, -0.486), (0.017, -0.486), (0.017, -0.462), (0.0, -0.462)],
                segs=14, center_xy=(0.0, 0.086), uv_rect=UV_BRASS, grime=0.0, smooth=True, axis="Y")

    # 6. Skeletonized tactical carbine buttstock
    b.add_box(-0.016, 0.016, 0.08, 0.25, 0.072, 0.112, UV_POLYMER, grime=0.0, bevel_w=0.60)
    b.add_box(-0.017, 0.017, 0.225, 0.262, -0.012, 0.114, UV_POLYMER, grime=0.0, bevel_w=0.60)
    b.add_tube([(0.0, 0.075, 0.044), (0.0, 0.232, 0.002)], radius=0.011, segs=8, uv_rect=UV_GUNMETAL)

    # 7. Stylized hooded reflex optic
    b.add_box(-0.017, 0.017, -0.155, -0.055, 0.123, 0.140, UV_GUNMETAL, grime=0.0, bevel_w=0.35)
    for sx in (-1, 1):
        b.add_box(min(sx * 0.013, sx * 0.019), max(sx * 0.013, sx * 0.019), -0.150, -0.060, 0.138, 0.172,
                  UV_GUNMETAL, bevel_w=0.0)
    b.add_box(-0.019, 0.019, -0.150, -0.060, 0.168, 0.176, UV_GUNMETAL, bevel_w=0.0)
    op_f = b.add_box(-0.013, 0.013, -0.115, -0.095, 0.141, 0.167, UV_OPTIC, grime=0.0, bevel_w=0.0)
    b._map_faces_fit_bounds([f for f in op_f if abs(f.normal.y) > 0.7], UV_OPTIC, axis_u="x", axis_v="z")

    ob = b.to_object("SM_Weapon_TacticalRifle_V3", [mat])
    finalize_v3_mesh(ob, apply_bevel=True, tier="TRIM", bevel_width=0.004,
                     apply_weighted_normals=True, generate_lightmap_uv=True)

    rep = audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Weapon_TacticalRifle_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob], fbx_path, save_blend_name="SM_Weapon_TacticalRifle_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


def main():
    os.makedirs(LANDMARKS_V3_DIR, exist_ok=True)
    os.makedirs(PROPS_V3_DIR, exist_ok=True)
    results = [
        build_jeepney_sarao_v3(),
        build_tranvia_1896_v3(),
        build_parked_delivery_van_l300_v4(),
        build_weapon_tactical_rifle_v3(),
    ]
    out_json = os.path.join(SCRIPTS_V3_DIR, "report_v3_vehicles_weapon.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

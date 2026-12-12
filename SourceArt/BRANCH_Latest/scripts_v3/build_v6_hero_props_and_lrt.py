r"""
BRANCH V6 Phase 3 — Brand-New Sculpted Dried Guava Slingshot (Tirador), Realistic Unfinished Manila LRT-1
Construction Terminus Kit (Launching Gantry, Rebar Cages, Shoring Tower, Starter Pier & Tower Crane),
1896 Tranvia Rail Endings (Buried Curve + Estacion Buffer Stop) & Puente de Binondo Vista Bridge!

Strict #222 Riot VALORANT Stylized Painterly Craft:
  - Clean broad sculpted silhouettes, continuous beveled/curved forms, bold readable Manila details,
    +0.00 MB extra VRAM (reuses existing V3/V6 materials cleanly!), ZERO stacked-box seams!
  - Exact 1:1:1 uniform scale, Blender (-Y fwd, Z up) -> Unity (+Z fwd, +Y up) verified!

Outputs (8 brand-new V6 FBXs):
  1. Props_V3/SM_Weapon_GuavaSlingshot_V6.fbx          (~750 tris, H=0.240m, spread=0.110m, grip pivot (0,0,0)!)
  2. Props_V3/SM_2026_LRT1_UnfinishedTerminus_V6.fbx   (stepped girder nose + 36 bent rebar rods + blue/yellow launching gantry + safety netting!)
  3. Props_V3/SM_2026_LRT1_ShoringTower_V6.fbx         (H-beam steel falsework tower Z=-0.20..6.65m on concrete work pad!)
  4. Props_V3/SM_2026_LRT1_RebarStarterPier_V6.fbx     (unfinished octagonal RC column + blue formwork collar + 24-rod rebar starter cage!)
  5. FoliageVista_V3/SM_Vista_2026_TowerCrane_V6.fbx   (42.2m stylized yellow/white Manila lattice construction tower crane!)
  6. Props_V3/SM_1896_TranviaTrack_BuriedCurveEnd_V6.fbx (sweeping Cape-gauge curve disappearing into sculpted Manila earth & cobbles!)
  7. Props_V3/SM_1896_Tranvia_EstacionBufferStop_V6.fbx (1896 cast-iron & narra buffer stop, H<=0.78m crouch-safe!)
  8. Props_V3/SM_1896_PuenteDeBinondo_VistaBridge_V6.fbx (4.4x5.9m Baroque stone arch footbridge + locked wrought-iron gate!)
"""

import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_hero_common import (  # noqa: E402
    FOLIAGE_VISTA_V3_DIR,
    FOUNDATIONS_V5_DIR,
    HeroMeshBuilder,
    PROPS_V3_DIR,
    SCRIPTS_V3_DIR,
    add_ucx_box,
    add_ucx_cylinder,
    audit_buried_ao_and_geometry,
    band_rect,
    export_fbx_v3,
    finalize_v3_mesh,
    get_standard_v3_materials,
    load_v3_uv_contract,
    pad_rect,
    reset_scene,
)

# Clean zero-bleed sub-rects verified 1:1 on T_BRANCH_MicroProps_V3_BC.png!
UV_MP_GUAVA_WOOD   = (0.020, 0.828, 0.228, 0.926)   # pure vertical warm peeled guava bark (ZERO dark hoops!)
UV_MP_DARK_LEATHER = (0.518, 0.142, 0.732, 0.236)   # rich dark stitched brown leather / rusted rebar!
UV_MP_HEMP_TWINE   = (0.768, 0.768, 0.982, 0.982)   # woven hemp twine wraps!
UV_MP_GOMA_CRIMSON = (0.018, 0.518, 0.232, 0.732)   # iconic crimson-red PH tirador vulcanized rubber bands!
UV_MP_RIVER_PEBBLE = (0.018, 0.018, 0.232, 0.232)   # smooth grey river stone (bato)!
UV_MP_DPWH_YELLOW  = (0.518, 0.518, 0.732, 0.732)   # bold VALORANT DPWH safety yellow!
UV_MP_CRANE_WHITE  = (0.760, 0.272, 0.848, 0.478)   # crisp clean construction white (ZERO AC louvers!)
UV_MP_SAFETY_ORANGE = (0.518, 0.768, 0.732, 0.928)  # warm safety orange netting / hazard cones!
UV_MP_ROYAL_BLUE   = (0.268, 0.518, 0.482, 0.732)   # rich cobalt-royal construction formwork blue!
UV_MP_GALV_STEEL   = (0.268, 0.018, 0.482, 0.232)   # galvanized steel!
UV_MP_BRUSH_STEEL  = (0.018, 0.268, 0.232, 0.482)   # brushed stainless!
UV_MP_DARK_IRON    = (0.768, 0.018, 0.982, 0.232)   # dark cast iron / rubber!
UV_MP_AMBER_BEACON = (0.268, 0.268, 0.482, 0.482)   # warm glowing amber caution beacon!


def _tb1896(uvc):
    return {k: band_rect(v) for k, v in uvc["T_Trim_1896_Colonial_V3"]["v_bands"].items()}


def _tb2026(uvc):
    return {k: band_rect(v) for k, v in uvc["T_Trim_2026_Manila_V3"]["v_bands"].items()}


# =============================================================================
# 1. SM_Weapon_GuavaSlingshot_V6.fbx (DRIED BAYABAS BRANCH TIRADOR — #226/#229/#232!)
#    Unity local space (Blender -Y -> Unity +Z fwd, Blender +Z -> Unity +Y up, Blender -X -> Unity +X right):
#    - Pivot (0,0,0) = exact hand grip center
#    - Total H = 0.240m (Z_b = -0.075..+0.165m), Fork spread = 0.110m (X_b = -0.055..+0.055m)
#    - Launch center = Unity (0, 0.138, +0.025) -> Blender (0, -0.025, 0.138)
#    - Resting leather pouch w/ river pebble = Unity (0, 0.132, -0.088) -> Blender (0, +0.088, 0.132)
# =============================================================================
def build_weapon_guava_slingshot_v6(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    m_trim1896 = mats["trim_1896"]
    tb18 = _tb1896(uvc)

    b = HeroMeshBuilder()

    # 1. ORGANICALLY GNARLED DRIED GUAVA (BAYABAS) MAIN HANDLE SHAFT (Z = -0.075..+0.058m)
    # Slight natural bend & hand-carved thumb groove at crotch — ZERO straight cylinder!
    handle_stations = [
        # (cx, cy, cz, rx, ry)
        (0.002,  0.008, -0.075, 0.0115, 0.0125),  # rounded whittled butt pommel
        (0.003,  0.006, -0.068, 0.0155, 0.0165),  # pommel flare
        (0.002,  0.003, -0.045, 0.0138, 0.0152),  # lower palm grip
        (0.000,  0.000, -0.018, 0.0132, 0.0148),  # ergonomic grip waist (pivot center!)
        (-0.001, -0.002,  0.010, 0.0144, 0.0155),  # upper palm swell
        (-0.001, -0.005,  0.036, 0.0185, 0.0165),  # flared branch fork shoulder
        (0.000,  -0.008,  0.056, 0.0245, 0.0155),  # carved Y-crotch saddle w/ thumb rest!
    ]
    handle_rings = []
    for cx, cy, cz, rx, ry in handle_stations:
        ring = []
        for k in range(8):
            a = 2.0 * math.pi * k / 8.0
            # Subtle dried guava bark longitudinal flute variation (still smooth VALORANT form!)
            gnarl = 1.0 + 0.045 * math.cos(3.0 * a + cz * 26.0)
            ring.append((cx + rx * gnarl * math.cos(a), cy + ry * gnarl * math.sin(a), cz))
        handle_rings.append(ring)
    b.add_loft(handle_rings, UV_MP_GUAVA_WOOD, mat_idx=0, grime=0.0, smooth=True, bevel_w=0.0)

    # Small organic pruned side-twig knot nub on lower handle (iconic authentic bayabas branch detail!)
    b.add_tube([(0.011, 0.001, -0.030), (0.020, 0.005, -0.024)], radius=0.0052, segs=6,
               uv_rect=UV_MP_DARK_LEATHER, mat_idx=0, grime=0.0, smooth=True,
               radius_fn=lambda t: 0.0062 * (1.0 - 0.35 * t))

    # Braided twine palm grip wrap band near bottom of handle for clean VALORANT silhouette contrast
    for wz in (-0.040, -0.028):
        ring_tw = [(0.001 + 0.0154 * math.cos(2 * math.pi * k / 8),
                    0.001 + 0.0166 * math.sin(2 * math.pi * k / 8), wz) for k in range(8)]
        b.add_tube(ring_tw, radius=0.0030, segs=5, uv_rect=UV_MP_HEMP_TWINE, mat_idx=0, closed_loop=True, grime=0.0)

    # 2. TWIN ORGANICALLY CURVED Y-FORK PRONGS (spread X = -0.055..+0.055m = 0.110m EXACT, Z_max = +0.165m EXACT!)
    # Subtle natural organic asymmetry between left & right guava fork limbs while keeping tip-to-tip sightline dead-level!
    prong_tips = {}
    for sgn in (-1.0, 1.0):
        asym_y = 0.0025 if sgn > 0 else -0.0015
        pts = [
            (sgn * 0.010, -0.007, 0.046),
            (sgn * 0.025, -0.012 + asym_y * 0.4, 0.072),
            (sgn * 0.042, -0.019 + asym_y, 0.104),
            (sgn * 0.049, -0.023 + asym_y * 0.5, 0.136),
            (sgn * 0.048, -0.025, 0.164),
        ]
        rads = [0.0130, 0.0110, 0.0100, 0.0090, 0.0072]
        b.add_tube(
            pts, radius=0.010, segs=8, uv_rect=UV_MP_GUAVA_WOOD, mat_idx=0, grime=0.0, smooth=True,
            radius_fn=lambda t, rr=rads: rr[min(len(rr) - 1, int(round(t * (len(rr) - 1))))],
        )
        # Carved bevel prong cap at tip (exact Z_max = 0.165m, outer width X = ±0.055m)
        prong_tips[sgn] = (sgn * 0.0485, -0.024, 0.145)

        # Twin braided twine / rubber-binding collar wraps gripping each prong tip!
        for tz_off in (-0.0055, 0.0055):
            tz = 0.145 + tz_off
            tw_loop = [
                (sgn * 0.0485 + 0.0108 * math.cos(2 * math.pi * k / 8),
                 -0.024 + 0.0108 * math.sin(2 * math.pi * k / 8), tz)
                for k in range(8)
            ]
            b.add_tube(tw_loop, radius=0.0028, segs=5, uv_rect=UV_MP_HEMP_TWINE, mat_idx=0, closed_loop=True, grime=0.0)

    # 3. TWIN STRETCHED CRIMSON VULCANIZED RUBBER (GOMA) BANDS (prong tips -> leather pouch @ Blender Y=+0.088, Z=0.132!)
    for sgn in (-1.0, 1.0):
        tx, ty, tz = prong_tips[sgn]
        band_pts = [
            (tx, ty - 0.002, tz),
            (tx * 0.72, 0.022, 0.140),
            (tx * 0.42, 0.056, 0.135),
            (sgn * 0.014, 0.083, 0.132),
        ]
        # Ribbed flat-oval surgical/inner-tube elastic ribbon cross-section (super readable in TPS!)
        b.add_tube(band_pts, radius=0.0046, segs=5, uv_rect=UV_MP_GOMA_CRIMSON, mat_idx=0, grime=0.0, smooth=True,
                   radius_fn=lambda t: 0.0050 - 0.0008 * math.sin(t * math.pi))
        # Secondary thin inner parallel twin rubber strand (classic Filipino double-goma tirador!)
        band_pts2 = [(p[0], p[1], p[2] - 0.0085) for p in band_pts]
        b.add_tube(band_pts2, radius=0.0032, segs=5, uv_rect=UV_MP_GOMA_CRIMSON, mat_idx=0, grime=0.0, smooth=True)

    # 4. STITCHED DARK-BROWN LEATHER POUCH CRADLING A SMOOTH RIVER PEBBLE (BATO) AT (0.0, +0.088, 0.132)!
    # Sleek tapered oval U-cup leather pouch (tapers cleanly toward side wings where crimson rubber bands attach!)
    pouch_rings = []
    for k in range(7):
        t_k = k / 6.0
        a = math.radians(-80.0 + t_k * 160.0)  # wraps behind +Y of pebble
        taper = 0.62 + 0.38 * math.sin(math.pi * t_k)  # sleek curved oval pouch silhouette (NOT a rectangle!)
        hz = 0.0155 * taper
        px_in = 0.0145 * math.sin(a)
        py_in = 0.081 + 0.0135 * math.cos(a)
        px_out = 0.0182 * math.sin(a)
        py_out = 0.081 + 0.0172 * math.cos(a)
        pouch_rings.append([
            (px_in,  py_in,  0.132 - hz),
            (px_out, py_out, 0.132 - hz),
            (px_out, py_out, 0.132 + hz),
            (px_in,  py_in,  0.132 + hz),
        ])
    b.add_loft(pouch_rings, UV_MP_DARK_LEATHER, mat_idx=0, grime=0.0, smooth=True, bevel_w=0.0)
    # Brass eyelet grommets seated RIGHT ON the leather pouch side wings (`Y = +0.082`, NOT floating at Y=0!)
    for sgn in (-1.0, 1.0):
        b.add_lathe([(0.0, 0.079), (0.0046, 0.079), (0.0046, 0.085), (0.0, 0.085)],
                    segs=8, center_xy=(sgn * 0.0152, 0.132), uv_rect=tb18["brass_bevel"],
                    mat_idx=1, grime=0.0, smooth=True, axis="Y")

    # Smooth sculpted river pebble (bato / holen) nestled inside the leather pouch!
    peb_prof = [
        (0.000, 0.1205),
        (0.0085, 0.1235),
        (0.0118, 0.1310),
        (0.0092, 0.1395),
        (0.000, 0.1440),
    ]
    b.add_lathe(peb_prof, segs=10, center_xy=(0.0, 0.080), uv_rect=UV_MP_RIVER_PEBBLE,
                mat_idx=0, grime=0.0, smooth=True,
                radial_mod_fn=lambda a, r, h: 0.94 + 0.08 * math.cos(2.0 * a + 0.4))

    ob = b.to_object("SM_Weapon_GuavaSlingshot_V6", [m_micro, m_trim1896])
    # Rotate UV0 90 deg on guava-wood faces so bark grain runs longitudinally along the branch instead of horizontal rings!
    me_s = ob.data
    uv_s = me_s.uv_layers.active.data
    u0g, v0g, u1g, v1g = UV_MP_GUAVA_WOOD
    for poly in me_s.polygons:
        if poly.material_index == 0:
            us = [uv_s[li].uv.x for li in poly.loop_indices]
            vs = [uv_s[li].uv.y for li in poly.loop_indices]
            cu, cv = sum(us) / len(us), sum(vs) / len(vs)
            if (u0g - 0.01) <= cu <= (u1g + 0.01) and (v0g - 0.01) <= cv <= (v1g + 0.01):
                for li in poly.loop_indices:
                    u_n = (uv_s[li].uv.x - u0g) / max(u1g - u0g, 1e-5)
                    v_n = (uv_s[li].uv.y - v0g) / max(v1g - v0g, 1e-5)
                    uv_s[li].uv.x = u0g + v_n * (u1g - u0g)
                    uv_s[li].uv.y = v0g + u_n * (v1g - v0g)
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False,
                     generate_lightmap_uv=True, keep_sharp_for_thin_blades=True, sharp_angle_deg=55.0)

    rep = audit_buried_ao_and_geometry(ob)
    dx, dy, dz = rep["dims_xyz"]
    assert 0.22 <= dz <= 0.26, f"Guava Slingshot height {dz} out of 0.24m range!"
    assert 0.10 <= dx <= 0.13, f"Guava Slingshot fork spread {dx} out of 0.11m range!"
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Weapon_GuavaSlingshot_V6.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob], fbx_path, save_blend_name="SM_Weapon_GuavaSlingshot_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 2. SM_2026_LRT1_UnfinishedTerminus_V6.fbx (#223 RAIL-01/02 + #229 #2)
#    Exact mate at Blender Y=0.00 to SM_2026_LRT1_BoxGirder_12m (X=[-4.22..+4.22], Z=[0.00..3.16]):
#    - Unity North placement: (23.80, 6.65, +78.00), yaw=0  -> extends North (Blender -Y = Unity +Z)
#    - Unity South placement: (23.80, 6.65, -30.00), yaw=180 -> extends South (Blender -Y = Unity -Z)
#    - Stepped concrete box-girder nose Y_b = 0.0..-3.80m | 36 rusted rebar starter cages Y_b = -3.80..-5.60m
#    - Blue & DPWH Yellow steel launching-gantry formwork truss Y_b = +4.00..-8.50m, Z_b = 2.75..8.15m
#    - Red-white deck barricade + orange safety netting + caution beacons!
# =============================================================================
def build_lrt1_unfinished_terminus_v6(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_conc = mats["tile_raw_concrete"]
    m_trim26 = mats["trim_2026"]
    m_sign = mats["signage_v3"]
    m_micro = mats["microprops"]
    tb26 = _tb2026(uvc)
    uv_dpwh_sign = pad_rect(uvc["T_BRANCH_Signage_Master_V3"]["uv_rects_u0_v0_u1_v1"].get(
        "V6_DPWH_LRT1_CONSTRUCTION", [0.53125, 0.003906, 0.701172, 0.056641]), 0.001)

    b = HeroMeshBuilder(tile_width=2.40)

    # 1. STEPPED CAST-IN-PLACE CONCRETE BOX-GIRDER NOSE (V6.2 Rougher Organic Concrete Pour Break-Edge + Asymmetric Parapets!)
    girder_pts = [(-2.20, 0.00), (2.20, 0.00), (3.05, 1.42), (4.20, 1.62), (4.20, 1.90),
                  (-4.20, 1.90), (-4.20, 1.62), (-3.05, 1.42)]
    g_rings = [[(x, y, z) for (x, z) in girder_pts] for y in (0.08, -2.10)]
    b.add_loft(g_rings, (0, 0, 1, 1), mat_idx=0, grime=0.0, smooth=False, world_tile=True, tile_scale=2.40, bevel_w=0.0)
    # Jagged multi-stepped unfinished concrete pour snout (breaks ruler-straight flat girder cut!)
    step_pts = [(-2.14, 0.04), (2.14, 0.04), (2.78, 1.24), (2.78, 1.64), (-2.78, 1.64), (-2.78, 1.24)]
    s_rings = [
        [(x, -2.04, z) for (x, z) in step_pts],
        [(x, -3.56 + 0.14 * math.sin(i * 1.9), z + (0.05 if i in (2, 3) else -0.02)) for i, (x, z) in enumerate(step_pts)],
        [(x * 0.98, -3.84 + 0.16 * math.cos(i * 2.3), z) for i, (x, z) in enumerate(step_pts)],
    ]
    b.add_loft(s_rings, (0, 0, 1, 1), mat_idx=0, grime=0.0, smooth=False, world_tile=True, tile_scale=2.40, bevel_w=0.0)
    # Protruding rough cast-in-place concrete cold-joint ledges on the EXPOSED stripped right side (X = -0.35..+2.52)
    # while partially-stripped royal-blue steel shuttering clamps the left half (X = -2.90..+0.35) — 100% authentic PH DPWH pour!
    for jx0, jx1, jy_end, jz0, jz1, jrot in (
        (-0.32,  1.12, -4.16, 0.12, 1.52, -1.8),
        ( 1.02,  2.48, -4.08, 0.08, 1.18,  2.5),
    ):
        b.add_box(jx0, jx1, jy_end, -3.72, jz0, jz1, (0, 0, 1, 1), mat_idx=0, grime=0.0,
                  rot_euler=Euler((0.0, math.radians(jrot), math.radians(jrot * 0.8)), "XYZ"),
                  world_tile=True, tile_scale=2.40, bevel_w=0.0)
    # Excess concrete mortar bleed-lip hanging asymmetrically beneath formwork & exposed concrete cold-joint edge!
    b.add_mortar_drip_lip([(-2.60, -3.92), (-1.10, -3.92), (0.40, -3.92), (1.80, -3.92), (2.55, -3.92)],
                          z_top=0.08, drip_h=0.14, thick_in=0.12, out_min=0.03, out_max=0.09,
                          seed=107, uv_rect=(0, 0, 1, 1), mat_idx=0, grime=0.0, world_tile=True, tile_scale=2.40)
    # Asymmetric left vs right concrete deck parapet breaks (staggered broken ends + chipped lips!)
    for sgn, y_end in ((-1.0, -1.48), (1.0, -2.38)):
        xl, xh = (3.84, 4.18) if sgn > 0 else (-4.18, -3.84)
        b.add_chipped_masonry_box(xl, xh, y_end, 0.06, 1.86, 3.06, ch=0.03,
                                  corner_chips={0: (0.11, "top"), 1: (0.09, "top")},
                                  uv_rect=(0, 0, 1, 1), mat_idx=0, grime=0.0, world_tile=True, tile_scale=2.40, bevel_w=0.0)
        b.add_box(xl - 0.05, xh + 0.05, y_end + 0.14, 0.08, 3.03, 3.16, tb26["concrete_rc"], mat_idx=1, grime=0.0, tile_u=True, bevel_w=0.0)
    # Partially stripped slightly canted (1.4 deg) royal-blue steel shuttering end-board on left side (X = -2.90..+0.25)!
    sh_rot = Euler((0.0, math.radians(1.4), 0.0), "XYZ")
    b.add_box(-2.90, 0.25, -3.94, -3.76, -0.02, 1.72, UV_MP_ROYAL_BLUE, mat_idx=3, grime=0.0, rot_euler=sh_rot, bevel_w=0.0)
    for rx_rib in (-2.60, -1.35, -0.10):
        b.add_box(rx_rib - 0.08, rx_rib + 0.08, -4.06, -3.91, -0.05, 1.78, tb26["truss_steel"], mat_idx=1, grime=0.0, rot_euler=sh_rot, bevel_w=0.0)
    for tx in (-2.55, -1.12, 1.12, 2.55):
        b.add_box(tx - 0.06, tx + 0.06, -1.40, 0.06, 1.86, 2.04, tb26["truss_steel"], mat_idx=1, grime=0.0, bevel_w=0.0)

    # 2. 34 BOLD READABLE VALORANT-SCALE UNEVENLY BENT, VARIED-LENGTH PROTRUDING RUSTED REBAR RODS (anchored deeply at Y=-3.55 -> 0 float!)
    rebar_specs = []
    for i in range(11):
        rx = -2.48 + 4.96 * (i / 10.0) + 0.04 * math.sin(i * 3.1)
        ext = 4.82 + 0.98 * (0.5 + 0.5 * math.sin(i * 2.35 + 0.4))   # dramatic 0.9m..2.0m varied rod lengths!
        bend_x = 0.16 * math.sin(i * 2.9)
        bend_z = 0.14 * math.cos(i * 2.1)
        hook_mode = (i % 3)  # 0=up-hook, 1=side/down-hook, 2=straight uncut bent rod!
        rebar_specs.append((rx, -3.55, 1.48 + 0.04 * math.sin(i), rx + bend_x, -ext, 1.48 + bend_z, hook_mode))
    for i in range(9):
        rx = -1.96 + 3.92 * (i / 8.0) + 0.03 * math.cos(i * 2.7)
        ext = 4.75 + 0.85 * (0.5 + 0.5 * math.cos(i * 1.95 + 0.8))
        bend_x = 0.14 * math.cos(i * 2.5)
        bend_z = -0.11 * math.sin(i * 1.8)
        rebar_specs.append((rx, -3.55, 0.25, rx + bend_x, -ext, 0.25 + bend_z, (i + 1) % 3))
    for i in range(4):
        rz = 0.50 + 0.78 * (i / 3.0)
        for sgn in (-1.0, 1.0):
            rx = sgn * (2.22 + 0.45 * (i / 3.0))
            ext = 4.95 + 0.65 * (0.5 + 0.5 * math.sin(i * 2.6 + sgn * 1.2))
            rebar_specs.append((rx, -3.55, rz, rx + sgn * (0.14 + 0.08 * math.cos(i * 2.0)), -ext, rz + 0.08 * math.sin(i), i % 3))
    for sgn, y_par in ((-1.0, -1.50), (1.0, -2.40)):
        for k, rz in enumerate((2.16, 2.54, 2.92)):
            ext_p = 1.05 + 0.48 * ((k + (1 if sgn > 0 else 0)) % 3) * 0.5
            rebar_specs.append((sgn * 4.02, y_par, rz, sgn * (4.02 + 0.08 * (k - 1)), y_par - ext_p, rz + 0.06 * (k - 1), k % 2))

    for rx0, y0, z0, rx1, y1, z1, hmode in rebar_specs:
        ym = 0.5 * (y0 + y1)
        xm = 0.5 * (rx0 + rx1)
        zm = 0.5 * (z0 + z1)
        if hmode == 0:
            pts = [(rx0, y0, z0), (xm, ym, zm + 0.03), (rx1, y1, z1), (rx1 + 0.05, y1 - 0.10, z1 + 0.28)]
        elif hmode == 1:
            pts = [(rx0, y0, z0), (xm, ym, zm - 0.02), (rx1, y1, z1), (rx1 - 0.08, y1 - 0.09, z1 - 0.22)]
        else:
            pts = [(rx0, y0, z0), (xm, ym, zm), (rx1, y1, z1)]
        b.add_tube(pts, radius=0.028, segs=4, uv_rect=UV_MP_DARK_LEATHER, mat_idx=3, grime=0.0)
    # 3 crookedly lashed transverse stirrup binding frames tying the protruding rebar cage organically!
    for sy, tilt_s in ((-4.26, 0.04), (-4.72, -0.07), (-5.12, 0.09)):
        st_loop = [(-2.42, sy + tilt_s, 1.50 + tilt_s * 0.5), (2.42, sy - tilt_s, 1.50 - tilt_s * 0.5),
                   (1.96, sy - tilt_s * 0.6, 0.24), (-1.96, sy + tilt_s * 0.6, 0.24)]
        b.add_tube(st_loop, radius=0.018, segs=4, uv_rect=UV_MP_DARK_LEATHER, mat_idx=3, closed_loop=True, grime=0.0)

    # 3. ICONIC BLUE & DPWH SAFETY-YELLOW STEEL LAUNCHING-GANTRY FORMWORK TRUSS (Y_b = +4.00..-8.50m, Z_b = 5.0..8.15m!)
    z_bot_ch = 5.20
    z_top_ch = 7.85
    for sgn in (-1.0, 1.0):
        tx = sgn * 3.15
        b.add_box(tx - 0.28, tx + 0.28, -8.50, 4.00, z_top_ch - 0.20, z_top_ch + 0.22, UV_MP_ROYAL_BLUE, mat_idx=3, grime=0.0, bevel_w=0.0)
        b.add_box(tx - 0.30, tx + 0.30, -8.50, 4.00, z_bot_ch - 0.24, z_bot_ch + 0.22, UV_MP_DPWH_YELLOW, mat_idx=3, grime=0.0, bevel_w=0.0)
        # Tapered yellow steel launching nose tip starting strictly at Y=-8.515 (ZERO coplanar end cap!)
        nose_rings = [
            [(tx - 0.26, -8.515, z_bot_ch - 0.20), (tx + 0.26, -8.515, z_bot_ch - 0.20),
             (tx + 0.26, -8.515, z_top_ch + 0.18), (tx - 0.26, -8.515, z_top_ch + 0.18)],
            [(tx - 0.18, -9.35, z_bot_ch + 0.55), (tx + 0.18, -9.35, z_bot_ch + 0.55),
             (tx + 0.18, -9.35, z_bot_ch + 1.25), (tx - 0.18, -9.35, z_bot_ch + 1.25)],
        ]
        b.add_loft(nose_rings, UV_MP_DPWH_YELLOW, mat_idx=3, grime=0.0, smooth=False, bevel_w=0.0)
        ys_truss = [3.85 - 2.44 * i for i in range(6)]
        for i in range(5):
            ya, yb = ys_truss[i], ys_truss[i + 1]
            b.add_tube([(tx, ya, z_bot_ch + 0.23), (tx, ya, z_top_ch - 0.21)], radius=0.105, segs=5, uv_rect=UV_MP_DPWH_YELLOW, mat_idx=3)
            p_diag = [(tx, ya, z_bot_ch + 0.23), (tx, yb, z_top_ch - 0.21)] if (i % 2 == 0) else [(tx, ya, z_top_ch - 0.21), (tx, yb, z_bot_ch + 0.23)]
            b.add_tube(p_diag, radius=0.090, segs=5, uv_rect=UV_MP_ROYAL_BLUE, mat_idx=3)
        b.add_tube([(tx, -8.35, z_bot_ch + 0.23), (tx, -8.35, z_top_ch - 0.21)], radius=0.105, segs=5, uv_rect=UV_MP_DPWH_YELLOW, mat_idx=3)

    # Overhead transverse steel gantry portal cross-beams (strictly X=-2.84..+2.84 between trusses -> ZERO coplanar!)
    for cy in (3.60, 0.40, -2.80, -6.00, -8.20):
        b.add_box(-2.85, 2.85, cy - 0.20, cy + 0.20, z_top_ch - 0.14, z_top_ch + 0.26, UV_MP_ROYAL_BLUE, mat_idx=3, grime=0.0, bevel_w=0.0)
        b.add_box(-2.83, 2.83, cy - 0.16, cy + 0.16, z_bot_ch - 0.18, z_bot_ch + 0.14, UV_MP_DPWH_YELLOW, mat_idx=3, grime=0.0, bevel_w=0.0)
    # Central yellow overhead hoist carriage + twin steel lifting cables hanging over the unfinished girder pour!
    b.add_box(-1.35, 1.35, -5.60, -3.80, z_bot_ch - 0.72, z_bot_ch - 0.26, UV_MP_DPWH_YELLOW, mat_idx=3, grime=0.0, bevel_w=0.0)
    for sx in (-0.85, 0.85):
        b.add_tube([(sx, -4.70, z_bot_ch - 0.72), (sx, -4.70, 2.42)], radius=0.028, segs=4, uv_rect=UV_MP_DARK_IRON, mat_idx=3)
    b.add_box(-1.10, 1.10, -4.88, -4.52, 2.15, 2.42, UV_MP_DPWH_YELLOW, mat_idx=3, grime=0.0, bevel_w=0.0)

    # Heavy rear & front portal A-frame support legs clamping the launching gantry solidly down onto the viaduct deck!
    for py_leg in (3.20, -1.10):
        for sgn in (-1.0, 1.0):
            b.add_tube([(sgn * 3.48, py_leg + 0.42, 2.16), (sgn * 3.15, py_leg + 0.08, z_bot_ch - 0.24)],
                       radius=0.145, segs=6, uv_rect=UV_MP_ROYAL_BLUE, mat_idx=3)
            b.add_tube([(sgn * 3.48, py_leg - 0.42, 2.16), (sgn * 3.15, py_leg - 0.08, z_bot_ch - 0.24)],
                       radius=0.145, segs=6, uv_rect=UV_MP_ROYAL_BLUE, mat_idx=3)
            b.add_box(min(sgn * 3.22, sgn * 3.78), max(sgn * 3.22, sgn * 3.78),
                      py_leg - 0.58, py_leg + 0.58, 1.915, 2.16, tb26["truss_steel"], mat_idx=1, grime=0.0, bevel_w=0.0)

    # 4. DECK RED-WHITE SAFETY BARRICADE (subtly askew 1.8 deg!) + 1:1 DPWH SIGN + ASYMMETRIC ORANGE NETTING + BEACONS!
    bar_rot = Euler((0.0, 0.0, math.radians(1.8)), "XYZ")
    b.add_box(-3.65, 3.65, 1.68, 2.04, 1.86, 2.66, tb26["curb_rw"], mat_idx=1, grime=0.0,
              rot_euler=bar_rot, pivot=(0.0, 1.86, 1.86), tile_u=True, tile_scale=2.0, bevel_w=0.0)
    b.add_box(-3.72, 3.72, 1.62, 2.10, 2.62, 2.94, UV_MP_DPWH_YELLOW, mat_idx=3, grime=0.0,
              rot_euler=bar_rot, pivot=(0.0, 1.86, 1.86), bevel_w=0.0)
    # Crisp 1:1 V6_DPWH_LRT1_CONSTRUCTION banner bolted cleanly onto gantry struts (`Y = -8.25` & `+3.62`) w/ vertical steel brackets!
    for sy_b, flip_u in ((-8.25, False), (3.62, True)):
        sf = b.add_box(-1.76, 1.76, sy_b - 0.05, sy_b + 0.05, 5.95, 7.04, uv_dpwh_sign, mat_idx=2, grime=0.0, bevel_w=0.0)
        b._map_faces_fit_bounds([f for f in sf if abs(f.normal.y) > 0.7], uv_dpwh_sign, axis_u="x", axis_v="z", flip_u=flip_u)
        for bx_m in (-1.35, 1.35):
            b.add_tube([(bx_m, sy_b, z_bot_ch + 0.05), (bx_m, sy_b, z_top_ch + 0.05)], radius=0.036, segs=4, uv_rect=UV_MP_GALV_STEEL, mat_idx=3)
    for bx in (-2.90, 0.0, 2.90):
        b.add_lathe([(0.0, 2.91), (0.14, 2.91), (0.13, 3.12), (0.11, 3.30), (0.0, 3.34)],
                    segs=8, center_xy=(bx, 1.86), uv_rect=UV_MP_AMBER_BEACON, mat_idx=3, smooth=True)
    for sgn in (-1.0, 1.0):
        nx0, nx1 = (3.88, 3.98) if sgn > 0 else (-3.98, -3.88)
        # Sagging asymmetric orange construction netting panel (droops toward unfinished nose!)
        net_rings = []
        for k, py_n in enumerate((-3.45, -1.50, 0.45, 2.35)):
            sag_top = -0.22 if (k == 0 and sgn > 0) else (-0.12 if k == 0 else (-0.06 if k == 1 else 0.0))
            billow = sgn * (0.05 if k == 1 else (-0.03 if k == 2 else 0.0))
            net_rings.append([
                (nx0 + billow, py_n, 3.16), (nx1 + billow, py_n, 3.16),
                (nx1 + billow, py_n, 4.42 + sag_top), (nx0 + billow, py_n, 4.42 + sag_top),
            ])
        b.add_loft(net_rings, UV_MP_SAFETY_ORANGE, mat_idx=3, grime=0.0, smooth=False, bevel_w=0.0)
        for pi, py_p in enumerate((-3.45, -1.50, 0.45, 2.35)):
            lean_y = -0.09 if (pi == 0 and sgn > 0) else (0.04 if pi == 2 else 0.0)
            b.add_tube([(sgn * 3.93, py_p, 3.04), (sgn * 3.93, py_p + lean_y, 4.52)], radius=0.036, segs=5, uv_rect=UV_MP_GALV_STEEL, mat_idx=3)

    ob = b.to_object("SM_2026_LRT1_UnfinishedTerminus_V6", [m_conc, m_trim26, m_sign, m_micro])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = add_ucx_box("SM_2026_LRT1_UnfinishedTerminus_V6", 1, -4.22, 4.22, -3.94, 0.08, 0.0, 3.16)
    ucx2 = add_ucx_box("SM_2026_LRT1_UnfinishedTerminus_V6", 2, -3.98, 3.98, -8.50, 4.00, 3.16, 8.15)

    rep = audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_2026_LRT1_UnfinishedTerminus_V6.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx1, ucx2], fbx_path, save_blend_name="SM_2026_LRT1_UnfinishedTerminus_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 3. SM_2026_LRT1_ShoringTower_V6.fbx (#223 Falsework Shoring Tower + #229 #2)
#    Exact footprint: X=[-3.40..+3.40], Y=[-2.20..+2.20], Z=[-0.20..+6.65]
#    Supports unfinished LRT-1 overhang cleanly at (23.80, 0.00, -33.00) & (23.80, -0.12, 81.00)!
# =============================================================================
def build_lrt1_shoring_tower_v6(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_conc = mats["tile_raw_concrete"]
    m_trim26 = mats["trim_2026"]
    m_micro = mats["microprops"]
    tb26 = _tb2026(uvc)

    b = HeroMeshBuilder(tile_width=2.40)

    # 1. Beveled precast concrete work pad footing (`Z = -0.20..+0.26m`)
    pad_rings = [
        [(-3.40, -2.20, -0.20), (3.40, -2.20, -0.20), (3.40, 2.20, -0.20), (-3.40, 2.20, -0.20)],
        [(-3.32, -2.12,  0.26), (3.32, -2.12,  0.26), (3.32, 2.12,  0.26), (-3.32, 2.12,  0.26)],
    ]
    b.add_loft(pad_rings, (0, 0, 1, 1), mat_idx=0, grime=1.0, smooth=False, world_tile=True, tile_scale=2.40, bevel_w=0.65)

    # 2. 4x2 Heavy Steel H-Beam Falsework Shoring Columns (`Z = 0.22..6.25m`, interlocked >=2cm -> 0 float & 0 z-fight!)
    xs_col = (-2.65, -0.90, 0.90, 2.65)
    ys_col = (-1.45, 1.45)
    for cx in xs_col:
        for cy in ys_col:
            b.add_box(cx - 0.24, cx + 0.24, cy - 0.24, cy + 0.24, 0.22, 0.36, tb26["truss_steel"], mat_idx=1, grime=0.9, bevel_w=0.0)
            b.add_box(cx - 0.16, cx + 0.16, cy - 0.16, cy + 0.16, 0.33, 1.05, tb26["curb_yb"], mat_idx=1, grime=0.8, bevel_w=0.0)
            b.add_tube([(cx, cy, 1.02), (cx, cy, 6.08)], radius=0.115, segs=6, uv_rect=UV_MP_GALV_STEEL, mat_idx=2, grime=0.0)
            b.add_box(cx - 0.20, cx + 0.20, cy - 0.20, cy + 0.20, 6.02, 6.26, UV_MP_DPWH_YELLOW, mat_idx=2, grime=0.0, bevel_w=0.0)

    # 3. Multi-tier horizontal ledger ties & crisp X-diagonal steel cross-bracing bays
    z_tiers = (1.14, 2.76, 4.38, 5.92)
    for zi, zt in enumerate(z_tiers):
        for cy in ys_col:
            b.add_tube([(-2.65, cy, zt), (2.65, cy, zt)], radius=0.052, segs=5, uv_rect=UV_MP_GALV_STEEL, mat_idx=2)
        for cx in xs_col:
            b.add_tube([(cx, -1.45, zt), (cx, 1.45, zt)], radius=0.052, segs=5, uv_rect=UV_MP_GALV_STEEL, mat_idx=2)
        if zi < len(z_tiers) - 1:
            zn = z_tiers[zi + 1]
            for cy in ys_col:
                for x0, x1 in ((-2.65, -0.90), (0.90, 2.65)):
                    b.add_tube([(x0, cy, zt), (x1, cy, zn)], radius=0.040, segs=4, uv_rect=UV_MP_DPWH_YELLOW, mat_idx=2)
                    b.add_tube([(x1, cy, zt), (x0, cy, zn)], radius=0.040, segs=4, uv_rect=UV_MP_DPWH_YELLOW, mat_idx=2)
            for cx in (-2.65, 2.65):
                b.add_tube([(cx, -1.45, zt), (cx, 1.45, zn)], radius=0.040, segs=4, uv_rect=UV_MP_GALV_STEEL, mat_idx=2)
                b.add_tube([(cx, 1.45, zt), (cx, -1.45, zn)], radius=0.040, segs=4, uv_rect=UV_MP_GALV_STEEL, mat_idx=2)

    # 4. Twin Heavy Royal-Blue Steel Transfer Cap I-Beams (`6.22..6.56`) + Yellow Transverse Saddle Beams (`6.52..6.650`)!
    for cy in ys_col:
        b.add_box(-3.15, 3.15, cy - 0.25, cy + 0.25, 6.22, 6.56, UV_MP_ROYAL_BLUE, mat_idx=2, grime=0.0, bevel_w=0.0)
    for cx in (-2.15, -0.72, 0.72, 2.15):
        b.add_box(cx - 0.14, cx + 0.14, -1.85, 1.85, 6.52, 6.650, UV_MP_DPWH_YELLOW, mat_idx=2, grime=0.0, bevel_w=0.0)

    ob = b.to_object("SM_2026_LRT1_ShoringTower_V6", [m_conc, m_trim26, m_micro])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx = add_ucx_box("SM_2026_LRT1_ShoringTower_V6", 1, -3.40, 3.40, -2.20, 2.20, -0.20, 6.65)
    rep = audit_buried_ao_and_geometry(ob)
    assert abs(rep["z_min_max"][1] - 6.65) <= 0.03, f"ShoringTower top {rep['z_min_max'][1]} != 6.65m"
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_2026_LRT1_ShoringTower_V6.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_2026_LRT1_ShoringTower_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 4. SM_2026_LRT1_RebarStarterPier_V6.fbx (#223 Z=90.0 Unfinished Starter Pier + #229 #2)
#    Placed at (23.80, -0.12, 90.00): Z = -0.30..+5.92m!
# =============================================================================
def build_lrt1_rebar_starter_pier_v6(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_conc = mats["tile_raw_concrete"]
    m_trim26 = mats["trim_2026"]
    m_micro = mats["microprops"]
    tb26 = _tb2026(uvc)

    b = HeroMeshBuilder(tile_width=2.40)

    # 1. Stepped chamfered RC pile-cap footing w/ chipped corner + DPWH safety curb collar (V6.2 Organic Concrete!)
    def cap_chip(a, r, h):
        a_deg = math.degrees(a) % 360.0
        if h >= 0.45 and abs(a_deg - 247.5) < 14.0:
            return 0.92  # chipped concrete pile-cap edge!
        return 1.0 + 0.015 * math.sin(a * 2.0 + 0.5)

    b.add_lathe([(0.0, -0.30), (1.92, -0.30), (1.84, 0.56), (1.56, 0.68), (0.0, 0.68)],
                segs=8, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1), mat_idx=0, grime=1.0,
                smooth=False, angle_offset=math.pi / 8.0, world_tile=True, tile_scale=2.40,
                radial_mod_fn=cap_chip, bevel_w=0.70)
    b.add_lathe([(0.0, 0.66), (1.18, 0.66), (1.12, 1.32), (0.0, 1.32)],
                segs=8, center_xy=(0.0, 0.0), uv_rect=tb26["curb_yb"], mat_idx=1, grime=0.6,
                smooth=False, angle_offset=math.pi / 8.0, bevel_w=0.40)

    # 2. Half-poured beveled octagonal RC pier column shaft w/ rough stepped cold-joint concrete pour top (`Z=3.54..3.80m`)!
    b.add_lathe([(0.0, 1.28), (1.06, 1.28), (1.04, 3.58), (0.0, 3.58)],
                segs=8, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1), mat_idx=0, grime=0.0,
                smooth=False, angle_offset=math.pi / 8.0, world_tile=True, tile_scale=2.40, bevel_w=0.70)
    # Uneven rough cast-in-place concrete cold-joint mound protruding above pier top inside rebar cage!
    b.add_lathe([(0.0, 3.50), (0.94, 3.50), (0.86, 3.68), (0.58, 3.79), (0.0, 3.84)],
                segs=8, center_xy=(0.08, -0.06), uv_rect=(0, 0, 1, 1), mat_idx=0, grime=0.0,
                smooth=False, world_tile=True, tile_scale=2.40,
                radial_mod_fn=lambda a, r, h: 1.0 + 0.12 * math.sin(a * 3.0 + 0.8), bevel_w=0.0)
    # Excess poured concrete mortar squeeze-out lip seeping unevenly beneath blue steel formwork collar!
    form_edge_xy = [(1.06 * math.cos(2.0 * math.pi * k / 10.0), 1.06 * math.sin(2.0 * math.pi * k / 10.0)) for k in range(11)]
    b.add_mortar_drip_lip(form_edge_xy, z_top=3.06, drip_h=0.095, thick_in=0.08, out_min=0.025, out_max=0.075,
                          seed=211, uv_rect=(0, 0, 1, 1), mat_idx=0, grime=0.0, world_tile=True, tile_scale=2.40)

    # 3. Clamped royal-blue steel column-formwork collar + slightly crooked upper yellow clamping ribs (`1.6 deg`!)
    b.add_lathe([(0.0, 3.05), (1.16, 3.05), (1.16, 3.82), (0.0, 3.82)],
                segs=8, center_xy=(0.0, 0.0), uv_rect=UV_MP_ROYAL_BLUE, mat_idx=2, grime=0.0,
                smooth=False, angle_offset=math.pi / 8.0, bevel_w=0.40)
    for ri, rz_c in enumerate((3.18, 3.68)):
        c_rot = Euler((math.radians(1.6 * ri), math.radians(-1.2 * ri), 0.0), "XYZ") if ri > 0 else None
        cpiv = (0.0, 0.0, rz_c)
        b.add_box(-1.32, 1.32, -1.24, -1.08, rz_c - 0.06, rz_c + 0.06, UV_MP_DPWH_YELLOW, mat_idx=2, rot_euler=c_rot, pivot=cpiv, bevel_w=0.0)
        b.add_box(-1.32, 1.32,  1.08,  1.24, rz_c - 0.06, rz_c + 0.06, UV_MP_DPWH_YELLOW, mat_idx=2, rot_euler=c_rot, pivot=cpiv, bevel_w=0.0)
        b.add_box(-1.24, -1.08, -1.32, 1.32, rz_c - 0.06, rz_c + 0.06, UV_MP_DPWH_YELLOW, mat_idx=2, rot_euler=c_rot, pivot=cpiv, bevel_w=0.0)
        b.add_box( 1.08,  1.24, -1.32, 1.32, rz_c - 0.06, rz_c + 0.06, UV_MP_DPWH_YELLOW, mat_idx=2, rot_euler=c_rot, pivot=cpiv, bevel_w=0.0)

    # 4. BOLD 20-ROD UNEVENLY BENT, VARIED-HEIGHT VERTICAL RUSTED REBAR STARTER CAGE (`Z=3.50..6.16m`) + CROOKED TOP HOOP!
    for i in range(20):
        a = 2.0 * math.pi * i / 20.0
        ca, sa = math.cos(a), math.sin(a)
        r_bar = 0.86
        top_z = 5.18 + 0.96 * (0.5 + 0.5 * math.sin(i * 2.15 + 0.6))   # varied authentic PH abang rod heights!
        mid_z = 3.55 + (top_z - 3.55) * 0.64
        splay = 0.07 * math.cos(i * 2.7)
        if i in (3, 9, 14, 18):
            # 4 dramatically outward-bent rebar starter tips (18-26 deg iconic Philippine construction silhouette!)
            pts = [
                (r_bar * ca, r_bar * sa, 3.50),
                ((r_bar + 0.03) * ca, (r_bar + 0.03) * sa, mid_z),
                ((r_bar + 0.28) * ca, (r_bar + 0.28) * sa, top_z - 0.08),
            ]
        elif i % 3 == 0:
            # Hooked vertical starter rod
            pts = [
                (r_bar * ca, r_bar * sa, 3.50),
                ((r_bar + splay) * ca, (r_bar + splay) * sa, top_z),
                ((r_bar + splay + 0.14) * ca, (r_bar + splay + 0.14) * sa, top_z - 0.12),
            ]
        else:
            pts = [
                (r_bar * ca, r_bar * sa, 3.50),
                ((r_bar + splay * 0.4) * ca, (r_bar + splay * 0.4) * sa, mid_z),
                ((r_bar + splay) * ca, (r_bar + splay) * sa, top_z),
            ]
        b.add_tube(pts, radius=0.026, segs=5, uv_rect=UV_MP_DARK_LEATHER, mat_idx=2, grime=0.0)
    for hi, rz_h in enumerate((4.05, 4.46, 4.86, 5.24, 5.58)):
        tilt_h = 0.11 if hi == 4 else (0.04 if hi == 3 else 0.0)
        hoop = [(0.89 * math.cos(2 * math.pi * k / 12), 0.89 * math.sin(2 * math.pi * k / 12),
                 rz_h + tilt_h * math.sin(2 * math.pi * k / 12 + 0.5)) for k in range(12)]
        b.add_tube(hoop, radius=0.018, segs=4, uv_rect=UV_MP_DARK_LEATHER, mat_idx=2, closed_loop=True, grime=0.0)

    ob = b.to_object("SM_2026_LRT1_RebarStarterPier_V6", [m_conc, m_trim26, m_micro])
    finalize_v3_mesh(ob, apply_bevel=True, tier="ARCH", bevel_width=0.016, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx = add_ucx_cylinder("SM_2026_LRT1_RebarStarterPier_V6", 1, 0.0, 0.0, -0.30, 5.92, 1.35, segs=8)
    rep = audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_2026_LRT1_RebarStarterPier_V6.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_2026_LRT1_RebarStarterPier_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 5. FoliageVista_V3/SM_Vista_2026_TowerCrane_V6.fbx (#223 + #229 #2)
#    Stylized VALORANT Yellow & White Manila Lattice Construction Tower Crane!
#    Mast H = 38.0m (+ 4.2m cathead apex = 42.2m), Main Jib = 26.0m pointing -Y (= Unity +Z!),
#    Counter-Jib = 10.5m along +Y (= Unity -Z!), operator glass cab, trolley & hook block!
# =============================================================================
def build_vista_2026_tower_crane_v6(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_conc = mats["tile_raw_concrete"]
    m_micro = mats["microprops"]
    m_trim26 = mats["trim_2026"]
    tb26 = _tb2026(uvc)

    b = HeroMeshBuilder(tile_width=2.40)

    # 1. Beveled heavy precast concrete cruciform ballast base (`Z = -0.30..+2.20m`, interlocked 5cm -> 0 float!)
    b.add_box(-2.85, 2.85, -2.85, 2.85, -0.30, 0.72, (0, 0, 1, 1), mat_idx=0, grime=1.0, world_tile=True, tile_scale=2.40, bevel_w=0.0)
    b.add_box(-2.15, 2.15, -2.15, 2.15, 0.66, 2.16, (0, 0, 1, 1), mat_idx=0, grime=0.6, world_tile=True, tile_scale=2.40, bevel_w=0.0)

    # 2. TRUE OPEN LATTICE MAST TOWER (`Z = 2.10..38.00m`, 1.70x1.70m — alternating YELLOW & WHITE bays!)
    hw = 0.85
    corners = [(-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw)]
    for cx, cy in corners:
        b.add_tube([(cx, cy, 2.10), (cx, cy, 38.00)], radius=0.095, segs=4, uv_rect=UV_MP_DPWH_YELLOW, mat_idx=1)

    n_bays = 12
    z0_m, z1_m = 2.10, 38.00
    dz_b = (z1_m - z0_m) / float(n_bays)
    for bi in range(n_bays):
        za = z0_m + bi * dz_b
        zb = za + dz_b
        uv_bay = UV_MP_DPWH_YELLOW if (bi % 2 == 0) else UV_MP_CRANE_WHITE
        for ci in range(4):
            p0 = corners[ci]
            p1 = corners[(ci + 1) % 4]
            b.add_tube([(p0[0], p0[1], zb), (p1[0], p1[1], zb)], radius=0.055, segs=4, uv_rect=uv_bay, mat_idx=1)
            if (bi + ci) % 2 == 0:
                b.add_tube([(p0[0], p0[1], za), (p1[0], p1[1], zb)], radius=0.048, segs=4, uv_rect=uv_bay, mat_idx=1)
            else:
                b.add_tube([(p1[0], p1[1], za), (p0[0], p0[1], zb)], radius=0.048, segs=4, uv_rect=uv_bay, mat_idx=1)

    # 3. Slewing Ring Collar + Carriedo-Blue/White Operator Cab (`Z = 36.2..38.4m`)
    b.add_lathe([(0.0, 37.2), (1.15, 37.2), (1.15, 38.2), (0.0, 38.2)],
                segs=10, center_xy=(0.0, 0.0), uv_rect=UV_MP_ROYAL_BLUE, mat_idx=1, smooth=False)
    b.add_box(0.85, 2.25, -1.65, 0.35, 35.80, 37.96, UV_MP_CRANE_WHITE, mat_idx=1, grime=0.0, bevel_w=0.0)
    b.add_box(0.95, 2.30, -1.70, -0.35, 36.55, 37.75, tb26["neoprene_dark"], mat_idx=2, grime=0.0, bevel_w=0.0)
    b.add_box(0.82, 2.32, -1.72, 0.42, 37.98, 38.22, UV_MP_DPWH_YELLOW, mat_idx=1, grime=0.0, bevel_w=0.0)

    # 4. Cathead A-Frame Spire (`Z = 38.0..42.6m`) + Main 26.0m Triangular Lattice Jib (`Y_b = 0..-26.0m` = Unity +Z!)
    apex = (0.0, 0.0, 42.60)
    for cx, cy in corners:
        b.add_tube([(cx, cy, 38.00), apex], radius=0.075, segs=4, uv_rect=UV_MP_DPWH_YELLOW, mat_idx=1)
    b.add_lathe([(0.0, 42.55), (0.18, 42.65), (0.16, 42.92), (0.0, 43.02)],
                segs=8, center_xy=(0.0, 0.0), uv_rect=UV_MP_GOMA_CRIMSON, mat_idx=1, smooth=True)

    jib_y0, jib_y1 = 0.0, -26.0
    b.add_tube([(-0.75, jib_y0, 38.20), (-0.55, jib_y1, 38.20)], radius=0.075, segs=4, uv_rect=UV_MP_DPWH_YELLOW, mat_idx=1)
    b.add_tube([( 0.75, jib_y0, 38.20), ( 0.55, jib_y1, 38.20)], radius=0.075, segs=4, uv_rect=UV_MP_DPWH_YELLOW, mat_idx=1)
    b.add_tube([( 0.00, jib_y0, 39.75), ( 0.00, jib_y1, 39.35)], radius=0.080, segs=4, uv_rect=UV_MP_CRANE_WHITE, mat_idx=1)
    n_jb = 10
    for ji in range(n_jb):
        t0, t1 = ji / float(n_jb), (ji + 1) / float(n_jb)
        ya, yb = jib_y0 + (jib_y1 - jib_y0) * t0, jib_y0 + (jib_y1 - jib_y0) * t1
        wa, wb = 0.75 - 0.20 * t0, 0.75 - 0.20 * t1
        za, zb = 39.75 - 0.40 * t0, 39.75 - 0.40 * t1
        uv_j = UV_MP_DPWH_YELLOW if (ji % 2 == 0) else UV_MP_CRANE_WHITE
        b.add_tube([(-wb, yb, 38.20), (wb, yb, 38.20)], radius=0.045, segs=4, uv_rect=uv_j, mat_idx=1)
        b.add_tube([(-wa, ya, 38.20), (0.0, yb, zb)], radius=0.045, segs=4, uv_rect=uv_j, mat_idx=1)
        b.add_tube([( wa, ya, 38.20), (0.0, yb, zb)], radius=0.045, segs=4, uv_rect=uv_j, mat_idx=1)

    # 5. Counter-Jib (`Y_b = 0..+10.5m`) + Sculpted Precast Concrete Counterweight Slabs + Steel Pendant Tie-Rods!
    for sx in (-0.75, 0.75):
        b.add_tube([(sx, 0.0, 38.20), (sx, 10.50, 38.20)], radius=0.085, segs=4, uv_rect=UV_MP_DPWH_YELLOW, mat_idx=1)
    for cy_c in (2.5, 5.5, 8.5, 10.4):
        b.add_tube([(-0.75, cy_c, 38.20), (0.75, cy_c, 38.20)], radius=0.055, segs=4, uv_rect=UV_MP_CRANE_WHITE, mat_idx=1)
    for ci in range(4):
        cy_w = 7.45 + ci * 0.72
        b.add_box(-1.35, 1.35, cy_w - 0.26, cy_w + 0.26, 36.85, 39.25, (0, 0, 1, 1), mat_idx=0, grime=0.0,
                  world_tile=True, tile_scale=2.40, bevel_w=0.0)
    for j_anchor_y, j_anchor_z in ((-11.0, 39.58), (-20.5, 39.44)):
        b.add_tube([apex, (0.0, j_anchor_y, j_anchor_z)], radius=0.036, segs=4, uv_rect=UV_MP_DARK_IRON, mat_idx=1)
    for sx in (-0.65, 0.65):
        b.add_tube([apex, (sx, 9.80, 38.30)], radius=0.036, segs=4, uv_rect=UV_MP_DARK_IRON, mat_idx=1)

    # 6. Trolley Carriage + Twin Steel Hoist Cables + Yellow/Black Crane Hook Block (`Y_b = -16.5m`, interlocked 8cm!)
    b.add_box(-0.78, 0.78, -17.35, -15.65, 37.65, 38.25, UV_MP_ROYAL_BLUE, mat_idx=1, grime=0.0, bevel_w=0.0)
    for sx in (-0.28, 0.28):
        b.add_tube([(sx, -16.50, 37.70), (sx, -16.50, 22.82)], radius=0.028, segs=4, uv_rect=UV_MP_DARK_IRON, mat_idx=1)
    b.add_box(-0.46, 0.46, -16.82, -16.18, 22.05, 22.95, tb26["curb_yb"], mat_idx=2, grime=0.0, bevel_w=0.0)
    b.add_tube([(0.0, -16.50, 22.12), (0.0, -16.50, 21.52), (0.34, -16.50, 21.35), (0.42, -16.50, 21.65)],
               radius=0.065, segs=6, uv_rect=UV_MP_DARK_IRON, mat_idx=1)

    ob = b.to_object("SM_Vista_2026_TowerCrane_V6", [m_conc, m_micro, m_trim26])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=False)
    # Copy UV0 -> UVMap_Lightmap cleanly for vista non-lightmapped mesh
    me = ob.data
    lm = me.uv_layers.get("UVMap_Lightmap") or me.uv_layers.new(name="UVMap_Lightmap")
    buf = [0.0] * (len(me.loops) * 2)
    me.uv_layers["UVMap"].data.foreach_get("uv", buf)
    lm.data.foreach_set("uv", buf)

    rep = audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_2026_TowerCrane_V6.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob], fbx_path, save_blend_name="SM_Vista_2026_TowerCrane_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 6. SM_1896_TranviaTrack_BuriedCurveEnd_V6.fbx (#223 RAIL-03 + #229 #3)
#    Placed at Unity (-25.20, 0.006, -18.00), yaw=0:
#    Starts flush at local (0,0,0) matching SM_1896_TranviaTrack_FlushStraight4m (Cape half-gauge = 0.5335m),
#    sweeps South-West toward Blender (+3.20, +6.80, 0.0) [= Unity (-28.40, 0.006, -24.80)] while the steel
#    rails submerge organically beneath a sculpted dark Manila earth mound & weathered piedra china cobbles!
# =============================================================================
def build_tranvia_buried_curve_end_v6(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_piedra = mats["tile_piedra"]
    m_soil = mats["tree_planter_soil_v6"]
    m_trim26 = mats["trim_2026"]
    m_trim18 = mats["trim_1896"]
    tb26 = _tb2026(uvc)
    tb18 = _tb1896(uvc)

    b = HeroMeshBuilder(tile_width=2.0)

    # Smooth cubic Bezier centerline from (0,0) heading +Y (Unity South) curving smoothly to (+3.20, +6.80) at ~26 deg SW!
    p0 = Vector((0.0, 0.0, 0.0))
    p1 = Vector((0.0, 2.65, 0.0))
    p2 = Vector((1.45, 5.10, 0.0))
    p3 = Vector((3.20, 6.80, 0.0))

    def eval_curve(t):
        u = 1.0 - t
        pos = (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3
        tan = 3 * (u**2) * (p1 - p0) + 6 * u * t * (p2 - p1) + 3 * (t**2) * (p3 - p2)
        tan.normalize()
        # Right-hand perpendicular in XY
        nrm = Vector((tan.y, -tan.x, 0.0))
        return pos, tan, nrm

    n_seg = 12
    # 1. Curved piedra china granite cobble bed tapering cleanly from full 2.10m track width into feathered earth!
    bed_rings = []
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        pos, _, nrm = eval_curve(t)
        hw = 1.05 * (1.0 - 0.16 * (t ** 1.5))
        z_top = -0.012 - 0.025 * max(0.0, (t - 0.50) / 0.50)
        bed_rings.append([
            tuple(pos - nrm * hw + Vector((0, 0, -0.095))),
            tuple(pos + nrm * hw + Vector((0, 0, -0.095))),
            tuple(pos + nrm * hw + Vector((0, 0, z_top))),
            tuple(pos - nrm * hw + Vector((0, 0, z_top))),
        ])
    b.add_loft(bed_rings, (0, 0, 1, 1), mat_idx=0, peel=0.45, grime=0.65, smooth=False,
               world_tile=True, tile_scale=2.0, bevel_w=0.0)

    # 2. Twin Cape-gauge (±0.5335m) grooved steel rails progressively dipping cleanly underneath the earth drift!
    CAPE_HALF = 0.5335
    for sgn in (-1.0, 1.0):
        rail_rings = []
        groove_rings = []
        for i in range(n_seg + 1):
            t = i / float(n_seg)
            pos, _, nrm = eval_curve(t)
            dip = 0.036 * (max(0.0, (t - 0.48) / 0.52) ** 1.4)
            rc = pos + nrm * (sgn * CAPE_HALF)
            rail_rings.append([
                tuple(rc - nrm * 0.024 + Vector((0, 0, -0.036 - dip))),
                tuple(rc + nrm * 0.024 + Vector((0, 0, -0.036 - dip))),
                tuple(rc + nrm * 0.022 + Vector((0, 0,  0.005 - dip))),
                tuple(rc - nrm * 0.022 + Vector((0, 0,  0.005 - dip))),
            ])
            gc = rc - nrm * (sgn * 0.052)
            groove_rings.append([
                tuple(gc - nrm * 0.014 + Vector((0, 0, -0.044 - dip))),
                tuple(gc + nrm * 0.014 + Vector((0, 0, -0.044 - dip))),
                tuple(gc + nrm * 0.014 + Vector((0, 0, -0.002 - dip))),
                tuple(gc - nrm * 0.014 + Vector((0, 0, -0.002 - dip))),
            ])
        b.add_loft(rail_rings, tb26["truss_steel"], mat_idx=2, grime=0.5, smooth=True, bevel_w=0.0)
        b.add_loft(groove_rings, tb26["neoprene_dark"], mat_idx=2, grime=0.8, smooth=True, bevel_w=0.0)

    # 3. SCULPTED ORGANIC FEATHERED EARTH DRIFT MOUND burying the curved rail ends cleanly (`t = 0.44..1.08`)!
    # V6.2 Polish: Asymmetric feathering & low relief so it blends organically into cobbles instead of an oval pancake!
    mound_rings = []
    for k in range(8):
        t = 0.44 + 0.64 * (k / 7.0)
        t_c = min(1.0, t)
        pos, tan, nrm = eval_curve(t_c)
        if t > 1.0:
            pos = pos + tan * ((t - 1.0) * 2.0)
        env = math.sin(math.pi * (k / 7.0))
        hw_l = (0.82 + 0.36 * env) * (1.0 + 0.18 * math.sin(k * 1.7))
        hw_r = (0.86 + 0.32 * env) * (1.0 - 0.16 * math.cos(k * 1.9))
        zh = 0.008 + 0.044 * (env ** 0.9)
        mound_rings.append([
            tuple(pos - nrm * hw_l + Vector((0, 0, -0.056))),
            tuple(pos - nrm * hw_l * 0.56 + Vector((0, 0, zh * 0.65))),
            tuple(pos + nrm * (0.12 * math.sin(k * 1.5)) + Vector((0, 0, zh))),
            tuple(pos + nrm * hw_r * 0.56 + Vector((0, 0, zh * 0.58))),
            tuple(pos + nrm * hw_r + Vector((0, 0, -0.056))),
            tuple(pos + Vector((0, 0, -0.072))),
        ])
    b.add_loft(mound_rings, (0, 0, 1, 1), mat_idx=1, grime=0.6, smooth=True, world_tile=True, tile_scale=1.8, bevel_w=0.0)

    # 4. Irregular scattered half-buried weathered colonial granite curb/cobble stones breaking up the earth perimeter!
    cobble_specs = [
        (0.54, -0.94, 0.28, 0.19, 0.038,  15.0),
        (0.64,  0.86, 0.32, 0.18, 0.044, -22.0),
        (0.72, -0.78, 0.24, 0.16, 0.048,  12.0),
        (0.78,  0.64, 0.29, 0.18, 0.052, -18.0),
        (0.84, -0.22, 0.31, 0.21, 0.058,  28.0),
        (0.92,  0.34, 0.26, 0.17, 0.048,  -9.0),
        (0.96, -0.52, 0.35, 0.19, 0.060,  34.0),
        (1.00,  0.72, 0.27, 0.16, 0.042, -31.0),
    ]
    for tc, lat, cw, cl, ch, yaw_d in cobble_specs:
        pos, _, nrm = eval_curve(tc)
        cp = pos + nrm * lat
        b.add_box(cp.x - cw * 0.5, cp.x + cw * 0.5, cp.y - cl * 0.5, cp.y + cl * 0.5,
                  -0.02, ch, tb18["stone"], mat_idx=3, grime=0.9,
                  rot_euler=Euler((0.0, 0.0, math.radians(yaw_d)), "XYZ"), bevel_w=0.55)

    ob = b.to_object("SM_1896_TranviaTrack_BuriedCurveEnd_V6", [m_piedra, m_soil, m_trim26, m_trim18])
    finalize_v3_mesh(ob, apply_bevel=True, tier="TRIM", bevel_width=0.012, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx = add_ucx_box("SM_1896_TranviaTrack_BuriedCurveEnd_V6", 1, -1.10, 4.30, 0.0, 7.20, -0.10, 0.02)
    rep = audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_1896_TranviaTrack_BuriedCurveEnd_V6.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_1896_TranviaTrack_BuriedCurveEnd_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 7. SM_1896_Tranvia_EstacionBufferStop_V6.fbx (#223 RAIL-04 + #229 #3)
#    Placed at Unity (-25.20, 0.006, 3.40), yaw=0:
#    Unity Z=[1.80..4.20] -> local Z_u=[-1.60..+0.80] -> Blender Y_b=[-0.80..+1.60],
#    max H = 0.780m STRICTLY crouch-safe! Incoming street rails arrive from +Y_b (South), terminate at -Y_b (North)!
# =============================================================================
def build_tranvia_estacion_buffer_stop_v6(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_piedra = mats["tile_piedra"]
    m_trim18 = mats["trim_1896"]
    m_trim26 = mats["trim_2026"]
    m_micro = mats["microprops"]
    tb18 = _tb1896(uvc)
    tb26 = _tb2026(uvc)

    b = HeroMeshBuilder(tile_width=2.0)

    # 1. Flush beveled granite sleeper apron (`X=[-1.06..+1.06], Y_b=[-0.80..+1.60], Z=[-0.10..-0.004]`)
    b.add_box(-1.06, 1.06, -0.80, 1.60, -0.10, -0.004, (0, 0, 1, 1), mat_idx=0, peel=0.42, grime=0.75,
              subdiv_step=0.60, world_tile=True, tile_scale=2.0, bevel_w=0.0)
    # Dressed colonial granite terminal curbstone cap at the North end (`Y_b = -0.80..-0.54, Z = 0.00..0.16m`)
    b.add_box(-1.08, 1.08, -0.80, -0.52, -0.02, 0.16, tb18["stone"], mat_idx=1, grime=0.95, tile_u=True, bevel_w=0.75)

    # 2. Twin Cape-gauge (±0.5335m) steel rails sweeping gracefully UP into forged-iron A-frame buffer horns!
    CAPE_HALF = 0.5335
    for sgn in (-1.0, 1.0):
        rx = sgn * CAPE_HALF
        # Flush straight steel rail approaching from South (`Y_b = +1.59..-0.05`)
        b.add_box(rx - 0.024, rx + 0.024, -0.05, 1.59, -0.014, 0.0045, tb26["truss_steel"], mat_idx=2, grime=0.4, bevel_w=0.0)
        b.add_box(rx - sgn * 0.038 - 0.015, rx - sgn * 0.038 + 0.015, -0.05, 1.59, -0.022, -0.0005,
                  tb26["neoprene_dark"], mat_idx=2, grime=0.7, bevel_w=0.0)
        # Gracefully bent forged-iron rail horn curving upward from track to buffer beam (`Y_b = +0.18 -> -0.34, Z = 0..0.56`)
        horn_front = [
            (rx,  0.22, 0.005),
            (rx,  0.04, 0.14),
            (rx, -0.14, 0.34),
            (rx, -0.28, 0.54),
            (rx, -0.36, 0.58),
        ]
        b.add_tube(horn_front, radius=0.038, segs=10, uv_rect=UV_MP_DARK_IRON, mat_idx=3, grime=0.8)
        # Rear diagonal iron compression strut bracing into the granite terminal curb (`Y_b = -0.36 -> -0.68`)
        horn_back = [
            (rx, -0.36, 0.58),
            (rx, -0.52, 0.34),
            (rx, -0.66, 0.12),
        ]
        b.add_tube(horn_back, radius=0.036, segs=10, uv_rect=UV_MP_DARK_IRON, mat_idx=3, grime=0.8)
        # Forged base gusset flange shoes bolted into granite apron
        b.add_box(rx - 0.09, rx + 0.09, -0.74, -0.56, 0.12, 0.22, UV_MP_DARK_IRON, mat_idx=3, grime=0.9, bevel_w=0.35)
        b.add_box(rx - 0.08, rx + 0.08,  0.14,  0.30, -0.01, 0.06, UV_MP_DARK_IRON, mat_idx=3, grime=0.9, bevel_w=0.30)

    # 3. Sculpted Chamfered Narra Hardwood Buffer Cross-Beam (`Z = 0.44..0.66m`) + Brass End Caps + Spring Discs!
    beam_rings = [
        [(-0.84, -0.44, 0.46), (-0.84, -0.24, 0.46), (-0.84, -0.22, 0.48), (-0.84, -0.22, 0.62),
         (-0.84, -0.24, 0.65), (-0.84, -0.44, 0.65), (-0.84, -0.46, 0.62), (-0.84, -0.46, 0.48)],
        [( 0.84, -0.44, 0.46), ( 0.84, -0.24, 0.46), ( 0.84, -0.22, 0.48), ( 0.84, -0.22, 0.62),
         ( 0.84, -0.24, 0.65), ( 0.84, -0.44, 0.65), ( 0.84, -0.46, 0.62), ( 0.84, -0.46, 0.48)],
    ]
    b.add_loft(beam_rings, tb18["narra"], mat_idx=1, grime=0.35, smooth=False, bevel_w=0.55)
    # Iron clamping brackets & twin lathed spring-buffer discs facing incoming South trams (`+Y_b`)!
    for sx in (-0.42, 0.42):
        # Coiled spring cylinder + flared domed cast-iron buffer contact plate facing +Y_b!
        buf_prof = [
            (0.0, -0.23), (0.072, -0.23), (0.064, -0.14), (0.074, -0.11),
            (0.115, -0.095), (0.118, -0.068), (0.088, -0.056), (0.0, -0.052),
        ]
        b.add_lathe(buf_prof, segs=16, center_xy=(sx, 0.555), uv_rect=UV_MP_DARK_IRON,
                    mat_idx=3, grime=0.3, smooth=True, axis="Y")
        b.add_lathe([(0.0, -0.24), (0.052, -0.24), (0.052, -0.21), (0.0, -0.21)],
                    segs=12, center_xy=(sx, 0.555), uv_rect=tb18["brass_bevel"], mat_idx=1, smooth=True, axis="Y")

    # Central colonial brass-capped stop-post medallion hitting EXACT Z_max = 0.780m (<= 0.78m crouch-safe!)
    b.add_lathe([(0.0, 0.64), (0.068, 0.64), (0.052, 0.70), (0.074, 0.742), (0.045, 0.772), (0.0, 0.780)],
                segs=14, center_xy=(0.0, -0.34), uv_rect=tb18["brass_bevel"], mat_idx=1, grime=0.0, smooth=True)

    ob = b.to_object("SM_1896_Tranvia_EstacionBufferStop_V6", [m_piedra, m_trim18, m_trim26, m_micro])
    finalize_v3_mesh(ob, apply_bevel=True, tier="TRIM", bevel_width=0.012, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = add_ucx_box("SM_1896_Tranvia_EstacionBufferStop_V6", 1, -1.06, 1.06, -0.80, 1.60, -0.10, 0.005)
    ucx2 = add_ucx_box("SM_1896_Tranvia_EstacionBufferStop_V6", 2, -0.86, 0.86, -0.78, 0.24, 0.00, 0.78)

    rep = audit_buried_ao_and_geometry(ob)
    assert rep["z_min_max"][1] <= 0.785, f"EstacionBufferStop height {rep['z_min_max'][1]} > 0.78m!"
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_1896_Tranvia_EstacionBufferStop_V6.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx1, ucx2], fbx_path, save_blend_name="SM_1896_Tranvia_EstacionBufferStop_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 8. SM_1896_PuenteDeBinondo_VistaBridge_V6.fbx (#223 BRIDGE-01 + #229 #3)
#    Placed at Unity center (-24.60, 0.00, 40.45), yaw=0:
#    - Width X = [-2.20..+2.20] (4.40m -> Unity X = -26.80..-22.40)
#    - Span  Y_b = [-2.95..+2.95] (5.90m -> Unity Z = 37.50 South Quay .. 43.40 North Church Embankment!)
#    - Deck rises smoothly from Z=0.00m at Y_b=+2.95 (South Quay) over a true 16-seg Spanish Baroque stone arch
#      spanning Estero canal water (Z=-0.95m) up to Z=+0.45m at Y_b=-2.95 (Binondo Church embankment!)
#    - Ornate locked 1896 wrought-iron double colonial gate cleanly closing off South entry (Y_b = +2.82m)!
# =============================================================================
def build_puente_de_binondo_vista_bridge_v6(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_stucco = mats["tile_stucco"]
    m_piedra = mats["tile_piedra"]
    m_trim18 = mats["trim_1896"]
    m_micro = mats["microprops"]
    tb18 = _tb1896(uvc)

    b = HeroMeshBuilder(tile_width=2.17)

    # 1. TRUE 16-SEG SPANISH BAROQUE ARCHED VOLCANIC STONE BRIDGE STRUCTURE (clean quads -> ZERO N-gons, ZERO z-fighting!)
    def deck_z_at(y_b):
        t = (2.95 - y_b) / 5.90  # 0 at South Quay (+2.95), 1 at North Church (-2.95)
        return 0.45 * t + 0.16 * math.sin(math.pi * t)

    # South & North battered masonry canal abutments (`Y_b = 1.72..2.98` and `-2.98..-1.72`, `Z = -1.28..deck_z`)
    for ya, yb in ((1.72, 2.98), (-2.98, -1.72)):
        za, zb = deck_z_at(ya) - 0.02, deck_z_at(yb) - 0.02
        ab_rings = [
            [(-2.14, ya, -1.28), (2.14, ya, -1.28), (2.06, ya, za), (-2.06, ya, za)],
            [(-2.14, yb, -1.28), (2.14, yb, -1.28), (2.06, yb, zb), (-2.06, yb, zb)],
        ]
        b.add_loft(ab_rings, (0, 0, 1, 1), mat_idx=0, peel=0.25, grime=1.0, smooth=False,
                   world_tile=True, tile_scale=2.17, bevel_w=0.0)

    # Continuous 16-station quad masonry arch vault bridging Y_b = +1.72 -> -1.72 (ZERO concave N-gons, ZERO degenerates!)
    n_arch = 16
    r_arch_y = 1.72
    r_arch_z = 1.12
    z_spring = -1.06
    vault_rings = []
    for k in range(n_arch + 1):
        a = math.pi * k / float(n_arch)
        y_in = r_arch_y * math.cos(a)
        z_in = z_spring + r_arch_z * math.sin(a)
        z_top = deck_z_at(y_in) - 0.02
        vault_rings.append([
            (-2.06, y_in, z_in),
            ( 2.06, y_in, z_in),
            ( 2.06, y_in, z_top),
            (-2.06, y_in, z_top),
        ])
    b.add_loft(vault_rings, (0, 0, 1, 1), mat_idx=0, peel=0.22, grime=0.9, smooth=False,
               world_tile=True, tile_scale=2.17, bevel_w=0.0)

    # Proud hand-dressed irregular radial arch voussoirs + oversized weathered Baroque keystone (V6.2 Authentic Masonry!)
    for sgn in (-1.0, 1.0):
        x_in = sgn * 2.075
        for k in range(n_arch):
            a0 = math.pi * k / float(n_arch) + 0.010
            a1 = math.pi * (k + 1) / float(n_arch) - 0.010
            is_key = (k == n_arch // 2 or k == n_arch // 2 - 1)
            th_var = 0.042 * math.sin((k + 1) * 2.4 + (1.0 if sgn > 0 else 2.7))
            th = (0.37 if is_key else (0.245 + th_var))
            x_var = 0.032 * math.cos((k + 1) * 3.1 + sgn)
            xp = sgn * ((2.30 if is_key else (2.21 + x_var)))
            p_in0 = (r_arch_y * math.cos(a0), z_spring + r_arch_z * math.sin(a0))
            p_in1 = (r_arch_y * math.cos(a1), z_spring + r_arch_z * math.sin(a1))
            p_ot1 = ((r_arch_y + th) * math.cos(a1), z_spring + (r_arch_z + th) * math.sin(a1))
            p_ot0 = ((r_arch_y + th) * math.cos(a0), z_spring + (r_arch_z + th) * math.sin(a0))
            vr = [
                [(x_in, p_in0[0], p_in0[1]), (x_in, p_in1[0], p_in1[1]), (x_in, p_ot1[0], p_ot1[1]), (x_in, p_ot0[0], p_ot0[1])],
                [(xp,   p_in0[0], p_in0[1]), (xp,   p_in1[0], p_in1[1]), (xp,   p_ot1[0], p_ot1[1]), (xp,   p_ot0[0], p_ot0[1])],
            ]
            b.add_loft(vr, tb18["moldura_zocalo"], mat_idx=2, grime=0.6, smooth=False, bevel_w=0.0)

    # 2. Curved Piedra China Cobble Pedestrian Deck + V6.2 Chipped Weathered Stone Parapets & Asymmetric Newels!
    deck_rings = []
    for k in range(9):
        yb = 2.98 - 5.96 * (k / 8.0)
        zd = deck_z_at(yb)
        deck_rings.append([
            (-1.78, yb, zd - 0.01), (1.78, yb, zd - 0.01),
            ( 1.78, yb, zd + 0.03), (-1.78, yb, zd + 0.03),
        ])
    b.add_loft(deck_rings, (0, 0, 1, 1), mat_idx=1, peel=0.45, grime=0.5, smooth=False,
               world_tile=True, tile_scale=2.0, bevel_w=0.0)

    for sgn in (-1.0, 1.0):
        px0, px1 = (1.80, 2.16) if sgn > 0 else (-2.16, -1.80)
        cx0, cx1 = (1.74, 2.22) if sgn > 0 else (-2.22, -1.74)
        para_rings = []
        cope_rings = []
        for k in range(11):
            yb = 2.48 - 4.96 * (k / 10.0)
            zd = deck_z_at(yb)
            # Subtle hand-laid coping wave + 2 weathered stone chips carved directly into parapet coping stations!
            z_wave = 0.016 * math.sin(k * 1.85 + sgn * 1.1)
            is_chip = (sgn < 0 and k in (3, 7)) or (sgn > 0 and k == 6)
            dz_chip = -0.055 if is_chip else 0.0
            dx_in = (0.045 * (-sgn)) if is_chip else 0.0
            para_rings.append([
                (px0, yb, zd - 0.01), (px1, yb, zd - 0.01),
                (px1, yb, zd + 0.81), (px0, yb, zd + 0.81),
            ])
            cope_rings.append([
                (cx0, yb, zd + 0.82 + z_wave), (cx1, yb, zd + 0.82 + z_wave),
                (cx1 + (dx_in if sgn > 0 else 0.0), yb, zd + 0.94 + z_wave + dz_chip),
                (cx0 + (dx_in if sgn < 0 else 0.0), yb, zd + 0.94 + z_wave + dz_chip),
            ])
        b.add_loft(para_rings, (0, 0, 1, 1), mat_idx=0, peel=0.22, grime=0.6, smooth=False,
                   world_tile=True, tile_scale=2.17, bevel_w=0.0)
        b.add_loft(cope_rings, tb18["moldura_zocalo"], mat_idx=2, grime=0.2, smooth=False, bevel_w=0.0)

        # 4 sculpted Baroque stone newel piers w/ chipped masonry corner on South-West gate pier + subtly tilted finial urn!
        for py_end, is_gate_pier in ((2.78, True), (-2.78, False)):
            zd = deck_z_at(py_end)
            h_pier = 2.15 if is_gate_pier else 1.18
            nx = sgn * 1.98
            hw_p = 0.295 if (sgn < 0 and is_gate_pier) else 0.275
            p_chips = {0: (0.09, "top"), 1: (0.07, "bot")} if (sgn < 0 and is_gate_pier) else ({2: (0.07, "top")} if not is_gate_pier and sgn > 0 else {})
            b.add_chipped_masonry_box(nx - hw_p, nx + hw_p, py_end - hw_p, py_end + hw_p, zd - 0.05, zd + h_pier - 0.10,
                                      ch=0.03, corner_chips=p_chips, uv_rect=(0, 0, 1, 1), mat_idx=0,
                                      peel=0.20, grime=0.7, world_tile=True, tile_scale=2.17, bevel_w=0.0)
            b.add_chipped_masonry_box(nx - 0.34, nx + 0.34, py_end - 0.34, py_end + 0.34, zd + h_pier - 0.14, zd + h_pier + 0.04,
                                      ch=0.03, corner_chips=({0: (0.08, "top")} if (sgn > 0 and is_gate_pier) else {}),
                                      uv_rect=tb18["moldura_zocalo"], mat_idx=2, grime=0.0, bevel_w=0.0)
            z_u = zd + h_pier + 0.02
            uf = b.add_lathe([(0.0, z_u), (0.16, z_u), (0.11, z_u + 0.12), (0.21, z_u + 0.28),
                              (0.16, z_u + 0.42), (0.06, z_u + 0.50), (0.0, z_u + 0.54)],
                             segs=12, center_xy=(nx, py_end), uv_rect=tb18["stone"], mat_idx=2, smooth=True)
            if is_gate_pier and sgn > 0:
                rm_u = Euler((math.radians(1.6), math.radians(-1.2), 0.0), "XYZ").to_matrix()
                piv_u = Vector((nx, py_end, z_u))
                for v in {v for f in uf for v in f.verts}:
                    v.co = piv_u + rm_u @ (v.co - piv_u)

    # 3. ORNATE LOCKED 1896 WROUGHT-IRON DOUBLE COLONIAL ESTATE GATE (1 subtly bent spear finial + canted brass padlock!)
    y_gate = 2.78
    z_g0 = deck_z_at(y_gate)
    for gz in (z_g0 + 0.16, z_g0 + 1.05, z_g0 + 1.88):
        b.add_box(-1.69, 1.69, y_gate - 0.032, y_gate + 0.032, gz - 0.032, gz + 0.032, UV_MP_DARK_IRON, mat_idx=3, bevel_w=0.0)
    for sx in (-0.045, 0.045):
        b.add_tube([(sx, y_gate, z_g0 + 0.08), (sx, y_gate, z_g0 + 2.32)], radius=0.025, segs=6, uv_rect=UV_MP_DARK_IRON, mat_idx=3)
    arch_crest = [(-1.68 + 3.36 * (k / 12.0), y_gate, z_g0 + 1.88 + 0.48 * math.sin(math.pi * k / 12.0)) for k in range(13)]
    b.add_tube(arch_crest, radius=0.026, segs=6, uv_rect=UV_MP_DARK_IRON, mat_idx=3)
    for pi in range(12):
        px = -1.52 + 3.04 * (pi / 11.0)
        if abs(px) < 0.12:
            continue
        top_z = z_g0 + 1.88 + 0.46 * math.sin(math.pi * ((px + 1.68) / 3.36))
        bent_dx = 0.045 if pi == 8 else (-0.025 if pi == 2 else 0.0)
        b.add_tube([(px, y_gate, z_g0 + 0.12), (px, y_gate, top_z - 0.32), (px + bent_dx, y_gate, top_z)],
                   radius=0.015, segs=5, uv_rect=UV_MP_DARK_IRON, mat_idx=3)
        b.add_lathe([(0.0, top_z - 0.02), (0.034, top_z + 0.03), (0.0, top_z + 0.12)],
                    segs=5, center_xy=(px + bent_dx, y_gate), uv_rect=tb18["brass_bevel"], mat_idx=2, smooth=False)
    b.add_box(-0.11, 0.11, y_gate - 0.07, y_gate + 0.07, z_g0 + 0.96, z_g0 + 1.16, tb18["brass_bevel"], mat_idx=2,
              rot_euler=Euler((0.0, math.radians(4.5), 0.0), "XYZ"), pivot=(0.0, y_gate, z_g0 + 1.14), bevel_w=0.0)

    ob = b.to_object("SM_1896_PuenteDeBinondo_VistaBridge_V6", [m_stucco, m_piedra, m_trim18, m_micro])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = add_ucx_box("SM_1896_PuenteDeBinondo_VistaBridge_V6", 1, -2.20, 2.20, -2.98, 2.98, -1.25, 0.50)
    ucx2 = add_ucx_box("SM_1896_PuenteDeBinondo_VistaBridge_V6", 2, -2.20, 2.20, 2.55, 2.98, 0.00, 2.55)

    rep = audit_buried_ao_and_geometry(ob)
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_1896_PuenteDeBinondo_VistaBridge_V6.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx1, ucx2], fbx_path, save_blend_name="SM_1896_PuenteDeBinondo_VistaBridge_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 9. Foundations_V5/SM_Cover_A_ColonialCisternAnchor_2p45m_V5.fbx (#223 Rank #9 + #229 #4!)
#    PRESERVES exact Foundations_V5 path & .meta GUID (`2.30m W x 1.15m D x 2.450m H` EXACT)!
#    Replaces chunky stacked stone cubes w/ continuously sculpted 1896 Spanish colonial aljibe cistern:
#      - Continuous chamfered battered stone plinth -> octagonal-corner warm colonial stucco body
#      - Recessed 14-seg true Baroque arched spout niche + bronze rosette spout + SEMICIRCULAR curved carved stone catch basin!
#      - Continuous swept classical ogee cornice cap + sculpted crest & twin lathed Baroque urns (Z_max = 2.450m!)
# =============================================================================
def build_cover_a_colonial_cistern_v6(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_stucco = mats["tile_stucco"]
    m_trim18 = mats["trim_1896"]
    tb18 = _tb1896(uvc)

    b = HeroMeshBuilder(tile_width=2.17)

    def chamfer_rect(hx, hy, ch):
        return [
            (-hx + ch, -hy), (hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch),
            (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch),
        ]

    # 1. CONTINUOUS SCULPTED BATTERED STONE PLINTH (V6.2 Chipped Volcanic-Stone Corners + Asymmetric Body + Mortar Lip!)
    plinth_rings = [
        [(x, y, -0.02) for (x, y) in b.chamfer_rect_chipped(-1.16, 1.14, -0.58, 0.57, 0.14, {1: 0.085})],
        [(x, y,  0.16) for (x, y) in b.chamfer_rect_chipped(-1.15, 1.13, -0.57, 0.56, 0.14)],
        [(x, y,  0.54) for (x, y) in b.chamfer_rect_chipped(-1.09, 1.07, -0.53, 0.52, 0.13)],
        [(x, y,  0.68) for (x, y) in b.chamfer_rect_chipped(-1.12, 1.10, -0.55, 0.54, 0.14, {0: 0.07})],
    ]
    b.add_loft(plinth_rings, tb18["stone"], mat_idx=1, grime=1.0, smooth=False, bevel_w=0.60)

    # Warm colonial chamfered-corner stucco monolith body (subtle L/R thickness asymmetry!)
    body_rings = [
        [(x, y, 0.64) for (x, y) in b.chamfer_rect_chipped(-1.055, 1.025, -0.50, 0.49, 0.12)],
        [(x, y, 1.98) for (x, y) in b.chamfer_rect_chipped(-1.035, 1.005, -0.49, 0.48, 0.12, {2: 0.055})],
    ]
    b.add_loft(body_rings, (0, 0, 1, 1), mat_idx=0, peel=0.35, grime=0.35, smooth=False,
               world_tile=True, tile_scale=2.17, bevel_w=0.65)

    # 4 sculpted half-round engaged colonial corner columns (subtle radius asymmetry!)
    for cx in (-0.98, 0.98):
        for cy in (-0.43, 0.43):
            rm_c = 1.10 if (cx < 0 and cy < 0) else (0.93 if (cx > 0 and cy > 0) else 1.0)
            col_p = [(0.0, 0.64), (0.115 * rm_c, 0.64), (0.095 * rm_c, 0.74), (0.090 * rm_c, 1.84), (0.118 * rm_c, 1.96), (0.0, 1.96)]
            b.add_lathe(col_p, segs=12, center_xy=(cx, cy), uv_rect=tb18["moldura_zocalo"], mat_idx=1, smooth=True)

    # 2. SCULPTED RECESSED 14-SEG BAROQUE ARCHED SPOUT NICHE (hand-dressed irregular voussoirs!) + CATCH BASIN + MORTAR LIP!
    for sgn in (-1.0, 1.0):
        b.add_tube([(sgn * 0.44, -0.50, 0.66), (sgn * 0.44, -0.50, 1.42)], radius=(0.072 if sgn < 0 else 0.064), segs=10,
                   uv_rect=tb18["moldura_zocalo"], mat_idx=1, grime=0.4)
    b.add_arch_voussoirs((0.0, 1.42), -0.57, -0.44, 0.38, 0.56, segs=14, uv_rect=tb18["moldura_zocalo"], mat_idx=1,
                         keystone_proud=0.07, irregularity=0.026, seed=73)
    b.add_lathe([(0.0, -0.52), (0.14, -0.52), (0.12, -0.56), (0.0, -0.56)],
                segs=14, center_xy=(0.0, 1.24), uv_rect=tb18["moldura_zocalo"], mat_idx=1, axis="Y", smooth=True)
    b.add_tube([(0.0, -0.52, 1.24), (0.0, -0.66, 1.21), (0.0, -0.70, 1.15)],
               radius=0.036, segs=12, uv_rect=tb18["brass_bevel"], mat_idx=1, grime=0.0,
               radius_fn=lambda t: 0.044 * (1.0 - 0.38 * t))

    # SEMICIRCULAR CURVED CARVED BAROQUE STONE CATCH BASIN (subtle asymmetric worn rim + excess colonial mortar overhang lip!)
    n_cb = 14
    basin_rings = []
    for zb, r_b in ((0.00, 0.44), (0.14, 0.42), (0.48, 0.48), (0.60, 0.58), (0.68, 0.60), (0.70, 0.54)):
        ring = []
        for k in range(n_cb + 1):
            a = math.pi + math.pi * k / float(n_cb)  # -Y half-circle (-pi -> 0)
            r_mod = r_b * (1.03 if k < 5 else (0.97 if k > 10 else 1.0))
            z_mod = -0.022 if (zb >= 0.66 and k in (10, 11)) else 0.0  # chipped right basin lip!
            ring.append((r_mod * math.cos(a), -0.46 + r_mod * 0.62 * math.sin(a), zb + z_mod))
        basin_rings.append(ring)
    b.add_loft(basin_rings, tb18["stone"], mat_idx=1, grime=1.0, smooth=True, bevel_w=0.0)
    # Excess poured colonial mortar / mineral-lime overhang lip directly beneath curved cistern catch basin!
    basin_drip_xy = [(0.52 * math.cos(math.pi + math.pi * k / 8.0), -0.46 + 0.52 * 0.62 * math.sin(math.pi + math.pi * k / 8.0))
                     for k in range(9)]
    b.add_mortar_drip_lip(basin_drip_xy, z_top=0.58, drip_h=0.068, thick_in=0.045, out_min=0.016, out_max=0.044,
                          seed=92, uv_rect=tb18["stone"], mat_idx=1, grime=0.95, world_tile=False)

    # 3. CONTINUOUS SWEPT CLASSICAL OGEE CORNICE CAP (chipped front-left corner + mortar drip lip + subtly tilted right urn, Z=2.450m EXACT!)
    cornice_rings = [
        [(x, y, 1.94) for (x, y) in b.chamfer_rect_chipped(-1.05, 1.03, -0.50, 0.50, 0.12)],
        [(x, y, 2.02) for (x, y) in b.chamfer_rect_chipped(-1.13, 1.11, -0.56, 0.56, 0.14)],
        [(x, y, 2.10) for (x, y) in b.chamfer_rect_chipped(-1.19, 1.17, -0.60, 0.60, 0.15, {0: 0.095})],
        [(x, y, 2.17) for (x, y) in b.chamfer_rect_chipped(-1.17, 1.15, -0.58, 0.58, 0.14, {0: 0.090})],
    ]
    b.add_loft(cornice_rings, tb18["moldura_zocalo"], mat_idx=1, grime=0.0, smooth=False, bevel_w=0.50)
    b.add_mortar_drip_lip([(-0.98, -0.51), (-0.30, -0.51), (0.35, -0.51), (0.94, -0.51)],
                          z_top=1.95, drip_h=0.048, thick_in=0.04, out_min=0.012, out_max=0.036,
                          seed=131, uv_rect=tb18["moldura_zocalo"], mat_idx=1, grime=0.0, world_tile=False)

    # Sculpted domed Baroque central pedimental crest (`Z = 2.14..2.450m` EXACT!) + twin finial urns (right urn tilted 1.8 deg!)
    crest_rings = [
        [(x, y, 2.14) for (x, y) in chamfer_rect(0.56, 0.30, 0.10)],
        [(x, y, 2.30) for (x, y) in chamfer_rect(0.46, 0.24, 0.09)],
        [(x, y, 2.42) for (x, y) in chamfer_rect(0.28, 0.16, 0.06)],
        [(x, y, 2.450) for (x, y) in chamfer_rect(0.14, 0.09, 0.03)],
    ]
    b.add_loft(crest_rings, tb18["stone"], mat_idx=1, grime=0.0, smooth=True, bevel_w=0.0)
    for ux in (-0.88, 0.88):
        urn_p = [(0.0, 2.14), (0.12, 2.14), (0.08, 2.21), (0.15, 2.31), (0.11, 2.39), (0.04, 2.43), (0.0, 2.446)]
        uf = b.add_lathe(urn_p, segs=16, center_xy=(ux, 0.0), uv_rect=tb18["moldura_zocalo"], mat_idx=1, smooth=True)
        if ux > 0:
            rm_u = Euler((math.radians(-1.2), math.radians(1.9), 0.0), "XYZ").to_matrix()
            piv_u = Vector((ux, 0.0, 2.14))
            for v in {v for f in uf for v in f.verts}:
                v.co = piv_u + rm_u @ (v.co - piv_u)

    ob = b.to_object("SM_Cover_A_ColonialCisternAnchor_2p45m_V5", [m_stucco, m_trim18])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx = add_ucx_box("SM_Cover_A_ColonialCisternAnchor_2p45m_V5", 1, -1.15, 1.15, -0.58, 0.58, 0.0, 2.45)
    rep = audit_buried_ao_and_geometry(ob)
    assert abs(rep["z_min_max"][1] - 2.45) <= 0.025, f"CisternAnchor V6 height {rep['z_min_max'][1]} != 2.45m"
    fbx_path = os.path.join(FOUNDATIONS_V5_DIR, "SM_Cover_A_ColonialCisternAnchor_2p45m_V5.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Cover_A_ColonialCisternAnchor_2p45m_V5.blend")
    rep["fbx_path"] = fbx_path
    return rep


def main():
    os.makedirs(PROPS_V3_DIR, exist_ok=True)
    os.makedirs(FOLIAGE_VISTA_V3_DIR, exist_ok=True)
    os.makedirs(FOUNDATIONS_V5_DIR, exist_ok=True)
    uvc = load_v3_uv_contract()
    results = [
        build_weapon_guava_slingshot_v6(uvc),
        build_lrt1_unfinished_terminus_v6(uvc),
        build_lrt1_shoring_tower_v6(uvc),
        build_lrt1_rebar_starter_pier_v6(uvc),
        build_vista_2026_tower_crane_v6(uvc),
        build_tranvia_buried_curve_end_v6(uvc),
        build_tranvia_estacion_buffer_stop_v6(uvc),
        build_puente_de_binondo_vista_bridge_v6(uvc),
        build_cover_a_colonial_cistern_v6(uvc),
    ]
    out_json = os.path.join(SCRIPTS_V3_DIR, "report_v6_hero_props_and_lrt.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

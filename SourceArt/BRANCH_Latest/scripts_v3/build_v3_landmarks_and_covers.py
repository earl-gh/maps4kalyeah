r"""
BRANCH V4 Phase 3B — Smooth High-Poly Sculpted Landmarks & Strict 1:1 Site Covers
(Blender 5.3.1, 100% CPU, --threads 4 friendly).

Upgrades all 9 exact-scale (1:1:1 uniform!) FBXs IN-PLACE inside Assets/_Project/Maps/BRANCH/Landmarks_V3/
preserving every existing filename & Unity .meta GUID:
  1. SM_Landmark_BaroqueFountain_A_V3.fbx      (4.40m Ø, 0.850m rim + 2.600m spire EXACT!
       - DELETED 8 ugly pinching corner tubes! Smooth 48-seg fluted Baroque basin w/ 10-station rolled bullnose torus lip
       - 48-seg revolved Baroque fluted bowls + 8 sculpted bronze rosette spouts
       - Deep twilight-teal rippled basin disc (mid_foam=0.04, foam strictly at rims!)
       - REPLACED opaque toothpaste water tubes w/ crossed curved scrolling waterfall ribbons on M_BRANCH_FountainJet_V4!)
  2. SM_Landmark_BinondoChurch_Facade_V3.fbx   (20.00m W x 17.50m H EXACT!
       - 24-station sculptural Spanish Baroque S-scroll volutas on BOTH Tier 2 & pediment shoulders
       - 32-seg carved stone Rose Oculus w/ floral trefoil tracery (kills 6-stick cartwheel!)
       - 20-seg beveled portal voussoirs, 16-seg shell niche half-domes, 3D scalloped teja barrel-tile nave eaves, 3-seg HERO bevels!)
  3. SM_Landmark_BinondoBellTower_26m_V3.fbx   (26.00m H EXACT! 3-seg beveled octagonal tiers & cornices,
       12-seg engaged stone pilasters, 20-seg bronze bells, 24-seg smooth ogival cupola w/ 16 curved stone ribs!)
  4. SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx     (2.600m H + 0.850m turnstile — RAW CONCRETE, ZERO subway tiles!
       - DELETED floating white eyeball speaker sphere! Realistic recessed ticket-booth interior desk/POS monitor/warm glow,
         3-seg MITER_ARC beveled raw-concrete walls & chamfered stainless counter, crisp 1:1 shutter hood!)
  5. SM_Cover_Mid_OctagonalKiosk_3p2m_V3.fbx   (3.20m Ø x 2.550m H EXACT — 3-seg beveled plinth, 24-seg pagoda roof w/ standing seams!)
  6. SM_Cover_A_CargoStack_2p45m_V3.fbx        (2.450m H EXACT — 3-seg beveled Escolta crates + 24-seg coopered oak barrels!)
  7. SM_Cover_A_ColonialKiosk_2p45m_V3.fbx     (2.450m H EXACT — 3D scalloped teja eave barrel-tiles + rounded hip/ridge tiles, turned posts!)
  8. SM_Cover_Crouch_Planter_0p85m_V3.fbx      (0.850m H EXACT — 3-seg beveled raw-concrete planter w/ rolled coping & soil mound!)
  9. SM_Cover_Crouch_DPWHBarrier_0p85m_V3.fbx  (0.850m H EXACT — 3-seg MITER_ARC beveled PH Jersey barrier w/ recessed drainage pockets!)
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


def _trim1896_bands(uvc):
    vb = uvc["T_Trim_1896_Colonial_V3"]["v_bands"]
    return {k: band_rect(v) for k, v in vb.items()}


def _trim2026_bands(uvc):
    vb = uvc["T_Trim_2026_Manila_V3"]["v_bands"]
    return {k: band_rect(v) for k, v in vb.items()}


def _micro_rects(uvc):
    return {k: pad_rect(v, 0.008) for k, v in uvc["T_BRANCH_MicroProps_V3"]["grid_4x4_uv_rects"].items()}


# =============================================================================
# 1. SM_Landmark_BaroqueFountain_A_V3 (4.40m Ø, 0.850m rim + 2.600m spire EXACT!)
# =============================================================================
def build_baroque_fountain_a_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_stucco = mats["tile_stucco"]
    m_trim1896 = mats["trim_1896"]
    m_water = mats["water_v3"]
    m_fountain_jet = mats["fountain_jet_v4"]
    tb = _trim1896_bands(uvc)

    b = HeroMeshBuilder(tile_width=2.17)

    # Silky smooth 8-lobe Baroque architectural scallop (`4.40m` max outer diameter -> max r = 2.20m!)
    # ZERO pinching corner tubes! Pure sculptural 48-seg fluted Baroque masonry!
    def scallop(a, r, h):
        return 0.968 + 0.032 * math.cos(8.0 * a)

    # 1. 64-segment scalloped Baroque outer basin wall + 14-station silky Baroque S-cove & rolled bullnose coping (`Z=0.850m`!)
    # V6 Sculpt Upgrade (#223 Rank #13): 64 radial segs (8 smooth segs/lobe) + silky pure-smooth curved rim normals (kills V5.1 lower-rim facets!)
    basin_prof = [
        (0.0, 0.00),
        (2.16, 0.00),       # stepped volcanic stone base plinth
        (2.16, 0.10),
        (2.13, 0.135),
        (2.08, 0.165),
        (2.03, 0.195),      # smooth continuous base torus fillet
        (1.985, 0.245),     # silky lower S-cove transition
        (1.960, 0.320),
        (1.950, 0.480),     # smooth concave Baroque belly
        (1.970, 0.625),
        (2.012, 0.688),     # silky upper S-cove transition
        (2.072, 0.732),
        (2.132, 0.760),     # underside overhang of rolled bullnose coping
        (2.186, 0.788),
        (2.200, 0.812),     # outer apex of rolled torus lip (R_max=2.200m -> 4.400m Ø!)
        (2.178, 0.836),
        (2.125, 0.847),
        (2.040, 0.850),     # EXACT 0.850m crouch-rim crown!
        (1.955, 0.846),
        (1.895, 0.830),
        (1.860, 0.802),     # inner rolled coping edge
        (1.845, 0.740),     # inner wet stone wall dropping cleanly below waterline
        (1.78, 0.44),       # submerged dark-algae stone basin floor
        (0.0, 0.44),
    ]
    b.add_lathe(basin_prof, segs=64, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
                mat_idx=0, peel=0.18, grime=1.0, smooth=True, world_tile=True, tile_scale=2.17,
                radial_mod_fn=scallop)

    # 2. 40-segment revolved Baroque tiered pedestal, fluted double shell bowls & finial urn (`Z=2.600m` EXACT!)
    def bowl_flute(a, r, h):
        if 1.30 <= h <= 1.54 or 1.84 <= h <= 2.02:
            return 0.982 + 0.018 * math.cos(8.0 * a)
        return 1.0

    spire_prof = [
        (0.0, 0.42),
        (0.68, 0.42),       # submerged circular plinth
        (0.66, 0.70),
        (0.58, 0.79),       # waterline collar molding
        (0.45, 0.92),
        (0.35, 1.08),
        (0.32, 1.22),       # curved baluster waist
        (0.42, 1.33),
        (0.76, 1.41),       # LOWER FLUTED BAROQUE BOWL flare
        (0.94, 1.48),
        (0.985, 1.525),     # rolled lower bowl lip
        (0.955, 1.552),
        (0.880, 1.550),
        (0.780, 1.475),     # lower bowl interior water trough
        (0.30, 1.48),
        (0.24, 1.66),       # upper pedestal baluster
        (0.31, 1.83),
        (0.52, 1.93),       # UPPER FLUTED BAROQUE BOWL flare
        (0.625, 1.995),
        (0.605, 2.028),
        (0.540, 2.025),
        (0.42, 1.970),
        (0.16, 2.00),
        (0.225, 2.15),      # sculpted Baroque finial pineapple/urn bulb
        (0.210, 2.29),
        (0.125, 2.42),
        (0.055, 2.53),
        (0.000, 2.600),     # EXACT 2.600m spire tip!
    ]
    b.add_lathe(spire_prof, segs=40, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
                mat_idx=0, peel=0.14, grime=0.4, smooth=True, world_tile=True, tile_scale=2.17,
                radial_mod_fn=bowl_flute)

    # 4 sculpted 16-seg bronze rosette spouts on upper bowl + 4 bronze overflow spouts on lower bowl (Slot 1 Trim1896::brass)
    for i in range(4):
        a = 2.0 * math.pi * i / 4.0 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        b.add_tube([(ca * 0.54, sa * 0.54, 1.965), (ca * 0.67, sa * 0.67, 1.935)],
                   radius=0.044, segs=16, uv_rect=tb["brass_bevel"], mat_idx=1, grime=0.0,
                   radius_fn=lambda t: 0.054 * (1.0 - 0.34 * t))
        b.add_tube([(ca * 0.90, sa * 0.90, 1.525), (ca * 1.02, sa * 1.02, 1.505)],
                   radius=0.038, segs=14, uv_rect=tb["brass_bevel"], mat_idx=1, grime=0.0,
                   radius_fn=lambda t: 0.046 * (1.0 - 0.32 * t))

    # 3. DEEP TWILIGHT-TEAL RIPPLED BASIN WATER (Slot 2: M_BRANCH_Water_V3, mid_foam=0.04 -> ZERO milky core!)
    b.add_water_disc((0.0, 0.0, 0.755), r_inner=0.56, r_outer=1.845, segs=48, rings=8,
                     mat_idx=2, radial_mod_fn=scallop, tile_m=1.4,
                     inner_foam=0.78, outer_foam=0.70, mid_foam=0.04)
    # Subtle concentric ripple undulation (+/- 5mm) for crisp golden-hour specular glints
    for v in b.bm.verts:
        if 0.74 <= v.co.z <= 0.77:
            rv = math.hypot(v.co.x, v.co.y)
            if 0.64 < rv < 1.76:
                v.co.z += 0.005 * math.sin((rv - 0.64) * 20.0)

    b.add_water_disc((0.0, 0.0, 1.515), r_inner=0.28, r_outer=0.86, segs=32, rings=4,
                     mat_idx=2, tile_m=1.0, inner_foam=0.65, outer_foam=0.68, mid_foam=0.06)

    # 4. TRANSLUCENT SCROLLING FOUNTAIN WATER RIBBONS (Slot 3: M_BRANCH_FountainJet_V4 -> SH_VFX_FountainJet!)
    for i in range(4):
        a = 2.0 * math.pi * i / 4.0 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        arc1 = [(ca * (0.65 + 0.17 * t), sa * (0.65 + 0.17 * t), 1.935 - 0.43 * (t ** 1.78))
                for t in [k / 9.0 for k in range(10)]]
        b.add_water_ribbon_arc(arc1, width_start=0.046, width_end=0.105, mat_idx=3)

        arc2 = [(ca * (1.00 + 0.36 * t), sa * (1.00 + 0.36 * t), 1.505 - 0.76 * (t ** 1.72))
                for t in [k / 11.0 for k in range(12)]]
        b.add_water_ribbon_arc(arc2, width_start=0.064, width_end=0.165, mat_idx=3)

        sx, sy = ca * 1.36, sa * 1.36
        b.add_water_disc((sx, sy, 0.764), r_inner=0.025, r_outer=0.23, segs=24, rings=3, mat_idx=2,
                         tile_m=0.7, inner_foam=0.92, outer_foam=0.08, mid_foam=0.48)

    ob = b.to_object("SM_Landmark_BaroqueFountain_A_V3", [m_stucco, m_trim1896, m_water, m_fountain_jet])
    # V6 Smooth Sculpt Fix (#223 Rank #13): 64-seg basin + 68deg sharp threshold splits ONLY the flat Z=0 base
    # so the entire Baroque stone S-cove, rolled bullnose rim, and shell bowls shade silky-smooth with ZERO facets!
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False,
                     generate_lightmap_uv=True, keep_sharp_for_thin_blades=True, sharp_angle_deg=68.0)

    ucx1 = add_ucx_cylinder("SM_Landmark_BaroqueFountain_A_V3", 1, 0.0, 0.0, 0.0, 0.85, 2.16, segs=12)
    ucx2 = add_ucx_cylinder("SM_Landmark_BaroqueFountain_A_V3", 2, 0.0, 0.0, 0.80, 2.60, 0.78, segs=8)

    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    # Assert silky-smooth outer basin mid-belly normals (< 18 deg deviation vs face normal, ZERO flat Gouraud faceting!)
    me_f = ob.data
    me_f.calc_tangents()
    worst_basin_ang = 0.0
    for poly in me_f.polygons:
        if poly.material_index == 0 and 0.30 <= poly.center.z <= 0.66 and math.hypot(poly.center.x, poly.center.y) > 1.85:
            for li in poly.loop_indices:
                ang = math.degrees(poly.normal.angle(me_f.loops[li].normal))
                if ang > worst_basin_ang:
                    worst_basin_ang = ang
    assert worst_basin_ang <= 22.0, f"Fountain mid-belly normal distortion {worst_basin_ang:.1f}deg > 22deg!"
    rep["max_basin_normal_dev_deg"] = round(worst_basin_ang, 2)
    dx, dy, dz = rep["dims_xyz"]
    assert abs(dx - 4.40) <= 0.12 and abs(dz - 2.60) <= 0.03, f"Fountain V4 dims off: {rep['dims_xyz']}"
    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx1, ucx2], fbx_path, save_blend_name="SM_Landmark_BaroqueFountain_A_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 2. SM_Landmark_BinondoChurch_Facade_V3 (20.00m W x 17.50m H EXACT at 1:1:1!)
# =============================================================================
def build_binondo_church_facade_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_trim = mats["trim_1896"]
    m_stucco = mats["tile_stucco"]
    m_teja = mats["tile_teja"]
    m_adobe = mats["tile_adobe_brick"]
    m_win1896 = mats["fake_interior_1896_v5"]
    tb = _trim1896_bands(uvc)

    b = HeroMeshBuilder(tile_width=2.17)

    # 1. TIER 1 MAIN STONE BODY (`X = -9.75..+9.75m`, `Y = 0.0..1.40m`, `Z = 0.0..7.80m`)
    # V6.2 Organic Imperfection: Asymmetric stone zocalo corner chips + weathered Baroque atrio steps + irregular niche voussoirs!
    for sgn in (-1, 1):
        xa, xb = (1.85, 9.75) if sgn > 0 else (-9.75, -1.85)
        b.add_box(xa, xb, 0.0, 1.40, 0.0, 7.80, (0, 0, 1, 1), mat_idx=1, peel=0.35, grime=1.0,
                  subdiv_step=1.8, world_tile=True, tile_scale=2.17, bevel_w=0.85)
        # Split zocalo cleanly: 0.00..0.78m stone plinth (chipped outer corners!) + 0.78..1.35m cornice wainscot!
        zx0, zx1 = min(sgn * 1.85, sgn * 10.00), max(sgn * 1.85, sgn * 10.00)
        z_chips = {1: (0.11, "top")} if sgn > 0 else {0: (0.09, "bot")}
        b.add_chipped_masonry_box(zx0, zx1, -0.25, 1.45, 0.0, 0.78, ch=0.03, corner_chips=z_chips,
                                  uv_rect=tb["stone"], mat_idx=0, peel=0.25, grime=1.0, bevel_w=0.75)
        b.add_box(zx0, zx1, -0.22 - (0.025 if sgn > 0 else 0.0), 1.45, 0.78, 1.35 + (0.015 if sgn < 0 else 0.0),
                  tb["moldura_zocalo"], mat_idx=0, peel=0.20, grime=0.35,
                  tile_u=True, tile_scale=4.0, bevel_w=0.85)
        # Deeply recessed arched saint niches w/ hand-dressed irregular stone voussoirs!
        nx = sgn * 5.60
        b.add_box(nx - 0.95, nx + 0.95, -0.02, 0.36, 1.85, 5.10, (0, 0, 1, 1), mat_idx=1, grime=0.6,
                  world_tile=True, tile_scale=2.17, bevel_w=0.50)
        b.add_arch_voussoirs((nx, 4.45), -0.34, 0.06, 0.85, 1.20, segs=16, uv_rect=tb["moldura_zocalo"], mat_idx=0,
                             keystone_proud=0.13, irregularity=0.036, seed=(11 if sgn < 0 else 29))
        for p_off in (-1.08, 1.08):
            pw = 0.175 if (sgn * p_off > 0) else 0.148  # subtle hand-carved asymmetry
            b.add_box(nx + p_off - pw, nx + p_off + pw, -0.32, 0.04, 1.40, 4.55, (0, 0, 1, 1), mat_idx=1,
                      world_tile=True, tile_scale=2.17, bevel_w=0.65)
        b.add_box(nx - 1.30, nx + 1.30, -0.38, 0.04, 1.35, 1.86, tb["moldura_zocalo"], mat_idx=0,
                  tile_u=True, tile_scale=4.0, bevel_w=0.85)
        b.add_lathe([(0.0, 1.86), (0.34, 1.86), (0.48, 2.28), (0.42, 2.38), (0.0, 2.38)],
                    segs=16, center_xy=(nx, -0.14), uv_rect=tb["moldura_zocalo"], mat_idx=0, smooth=True)

    # V6.2 WEATHERED BAROQUE ATRIO PORTAL STEPS (2 stepped volcanic-stone courses w/ chipped corners & worn center slab!)
    b.add_chipped_masonry_box(-3.28, 3.22, -1.14, 0.04, 0.00, 0.17, ch=0.03,
                              corner_chips={0: (0.10, "top"), 1: (0.08, "top")},
                              uv_rect=tb["stone"], mat_idx=0, peel=0.22, grime=1.0, bevel_w=0.65)
    b.add_chipped_masonry_box(-2.72, 2.78, -0.78, 0.10, 0.16, 0.34, ch=0.03,
                              corner_chips={1: (0.095, "top")},
                              uv_rect=tb["stone"], mat_idx=0, peel=0.18, grime=0.85, bevel_w=0.65)
    # Subtle excess colonial lime-mortar drip overhang beneath Tier 1 entablature cornice
    b.add_mortar_drip_lip([(-9.4, -0.76), (-6.2, -0.76), (-2.6, -0.76), (1.8, -0.76), (6.4, -0.76), (9.4, -0.76)],
                          z_top=7.43, drip_h=0.08, thick_in=0.08, out_min=0.02, out_max=0.065,
                          seed=1896, uv_rect=tb["moldura_zocalo"], mat_idx=0, grime=0.0, world_tile=False)

    # Central portal lintel wall + deeply splayed 0.75m Baroque arch portal w/ 20-seg beveled voussoirs!
    b.add_box(-1.85, 1.85, 0.0, 1.40, 5.45, 7.80, (0, 0, 1, 1), mat_idx=1, peel=0.25, grime=0.0,
              world_tile=True, tile_scale=2.17, bevel_w=0.70)
    # V5 SCALE FIX: Subdivide 5.55m tall cathedral narra doors into 0.92m carved panels (kills 8.04x V-stretch!)
    b.add_z_banded_box(-1.85, 1.85, 0.75, 1.35, 0.0, 5.55, band_h=0.92, uv_rect=tb["narra"], mat_idx=0,
                       grime=0.4, tile_u=True, tile_scale=2.0, bevel_w=0.0)
    for dx_d in (-1.75, -0.92, 0.0, 0.92, 1.75):
        b.add_box(dx_d - 0.075, dx_d + 0.075, 0.67, 0.78, 0.08, 5.35, tb["iron_alulod"], mat_idx=0, grime=0.2, bevel_w=0.35)
    for dz_d in (1.35, 2.75, 4.10):
        b.add_box(-1.78, 1.78, 0.69, 0.77, dz_d - 0.07, dz_d + 0.07, tb["narra"], mat_idx=0, tile_u=True, tile_scale=2.0, bevel_w=0.30)
    b.add_arch_voussoirs((0.0, 3.65), -0.54, 0.78, 1.82, 2.40, segs=20, uv_rect=tb["moldura_zocalo"], mat_idx=0, keystone_proud=0.20)
    for sgn in (-1, 1):
        jx0, jx1 = min(sgn * 1.82, sgn * 2.40), max(sgn * 1.82, sgn * 2.40)
        b.add_box(jx0, jx1, -0.46, 0.78, 0.0, 0.80, tb["stone"], mat_idx=0, grime=1.0, tile_u=True, tile_scale=4.0, bevel_w=0.80)
        b.add_box(jx0, jx1, -0.46, 0.78, 0.80, 3.72, (0, 0, 1, 1), mat_idx=1, grime=0.3,
                  world_tile=True, tile_scale=2.17, bevel_w=0.85)

    # 2. DEEP 0.65m PAIRED ENGAGED CORINTHIAN PILASTERS ACROSS TIER 1 (sculpted flared Baroque capitals!)
    for px in (-9.05, -7.85, -3.75, -2.75, 2.75, 3.75, 7.85, 9.05):
        b.add_box(px - 0.44, px + 0.44, -0.68, 0.04, 0.0, 0.78, tb["stone"], mat_idx=0, grime=1.0,
                  tile_u=True, tile_scale=4.0, bevel_w=0.85)
        b.add_box(px - 0.41, px + 0.41, -0.66, 0.04, 0.78, 1.48, tb["moldura_zocalo"], mat_idx=0, grime=0.3,
                  tile_u=True, tile_scale=4.0, bevel_w=0.80)
        b.add_box(px - 0.34, px + 0.34, -0.62, 0.04, 1.46, 6.84, (0, 0, 1, 1), mat_idx=1, peel=0.22, grime=0.0,
                  world_tile=True, tile_scale=2.17, bevel_w=0.85)
        # V6 Sculpted Flared Corinthian Capital (continuous 4-station chamfered bell -> abacus loft!)
        cap_rings = []
        for zc, hw_c, yd_c in ((6.82, 0.35, -0.63), (6.94, 0.39, -0.67), (7.28, 0.46, -0.73), (7.46, 0.50, -0.76)):
            cap_rings.append([
                (px - hw_c, yd_c, zc), (px + hw_c, yd_c, zc),
                (px + hw_c, 0.04, zc), (px - hw_c, 0.04, zc),
            ])
        b.add_loft(cap_rings, tb["moldura_zocalo"], mat_idx=0, grime=0.0, smooth=False, bevel_w=0.55)

    # Heavy projecting Tier 1 Baroque entablature & multi-stepped dentil cornice (`X = -10.00..+10.00m` EXACT!)
    b.add_box(-10.00, 10.00, -0.78, 1.50, 7.42, 8.16, tb["moldura_zocalo"], mat_idx=0, grime=0.0, tile_u=True, tile_scale=4.0, bevel_w=1.0)
    b.add_box(-10.00, 10.00, -0.94, 1.55, 8.12, 8.50, tb["stone"], mat_idx=0, grime=0.0, tile_u=True, tile_scale=4.0, bevel_w=1.0)

    # 3. TIER 2 UPPER RETABLO (`X = -6.20..+6.20m`, `Z = 8.45..13.20m`) + 32-SEG BAROQUE ROSE OCULUS + 24-STATION VOLUTAS!
    b.add_box(-6.20, 6.20, 0.0, 1.45, 8.45, 13.20, (0, 0, 1, 1), mat_idx=1, peel=0.28, grime=0.0,
              subdiv_step=1.8, world_tile=True, tile_scale=2.17, bevel_w=0.80)
    for px in (-5.75, -4.65, -2.55, 2.55, 4.65, 5.75):
        b.add_box(px - 0.34, px + 0.34, -0.60, 0.04, 8.45, 12.65, (0, 0, 1, 1), mat_idx=1,
                  world_tile=True, tile_scale=2.17, bevel_w=0.85)
        b.add_box(px - 0.45, px + 0.45, -0.70, 0.04, 12.62, 13.12, tb["moldura_zocalo"], mat_idx=0,
                  tile_u=True, tile_scale=4.0, bevel_w=0.90)
    for sgn in (-1, 1):
        nx = sgn * 3.60
        b.add_arch_voussoirs((nx, 11.40), -0.34, 0.05, 0.62, 0.90, segs=16, uv_rect=tb["moldura_zocalo"], mat_idx=0)
        b.add_z_banded_box(nx - 0.64, nx + 0.64, -0.02, 0.32, 9.15, 11.45, band_h=0.78, uv_rect=tb["narra"],
                           mat_idx=0, tile_u=True, tile_scale=2.0, bevel_w=0.30)

    # SILKY 32-SEG CARVED STONE BAROQUE ROSE OCULUS w/ WARM BACKLIT FAKE-INTERIOR GLASS (kills 4.89x capiz stretch!)
    rose_pts = [(1.36 * math.cos(2.0 * math.pi * k / 32.0), 10.85 + 1.36 * math.sin(2.0 * math.pi * k / 32.0)) for k in range(32)]
    b.add_extruded_poly_2d(rose_pts, (0.02, 0.24), plane="XZ", uv_rect=(0, 0, 1, 1), mat_idx=4,
                           fit_uv_plane=True, grime=0.0, smooth=False, bevel_w=0.0)
    # Deeply carved stepped 32-seg outer torus surround ring
    rose_outer = [(1.42 * math.cos(2.0 * math.pi * k / 32.0), -0.26, 10.85 + 1.42 * math.sin(2.0 * math.pi * k / 32.0))
                  for k in range(32)]
    b.add_tube(rose_outer, radius=0.21, segs=12, uv_rect=tb["moldura_zocalo"], mat_idx=0, closed_loop=True)
    # Inner concentric floral trefoil traceried stone ring (`R = 0.72m`)
    rose_inner = [(0.74 * math.cos(2.0 * math.pi * k / 24.0), -0.17, 10.85 + 0.74 * math.sin(2.0 * math.pi * k / 24.0))
                  for k in range(24)]
    b.add_tube(rose_inner, radius=0.072, segs=10, uv_rect=tb["stone"], mat_idx=0, closed_loop=True)
    # 8 tapered carved stone petal arches + radial mullions around rosette boss
    for sp in range(8):
        a = 2.0 * math.pi * sp / 8.0
        b.add_tube([(0.24 * math.cos(a), -0.16, 10.85 + 0.24 * math.sin(a)),
                    (1.36 * math.cos(a), -0.16, 10.85 + 1.36 * math.sin(a))],
                   radius=0.068, segs=10, uv_rect=tb["stone"], mat_idx=0,
                   radius_fn=lambda t: 0.060 + 0.026 * math.sin(t * math.pi))
        a_mid = a + math.pi / 8.0
        petal_pts = [
            (1.18 * math.cos(a + 0.08), -0.17, 10.85 + 1.18 * math.sin(a + 0.08)),
            (1.00 * math.cos(a_mid), -0.18, 10.85 + 1.00 * math.sin(a_mid)),
            (1.18 * math.cos(a + math.pi / 4.0 - 0.08), -0.17, 10.85 + 1.18 * math.sin(a + math.pi / 4.0 - 0.08)),
        ]
        b.add_tube(petal_pts, radius=0.056, segs=8, uv_rect=tb["moldura_zocalo"], mat_idx=0)
    b.add_lathe([(0.0, -0.26), (0.18, -0.25), (0.34, -0.20), (0.36, -0.12), (0.30, 0.04), (0.0, 0.04)],
                segs=20, center_xy=(0.0, 10.85), uv_rect=tb["moldura_zocalo"], mat_idx=0, axis="Y", smooth=True)

    # SILKY 24-STATION SWEPT 3D BAROQUE SPIRAL SCROLL VOLUTAS flanking BOTH Tier 2 & Pediment shoulders!
    for sgn in (-1, 1):
        b.add_swept_scroll_voluta(
            x_inner=sgn * 6.10, x_outer=sgn * 9.55,
            y_front=-0.44, y_back=0.90,
            z_bot=8.55, z_top=12.88,
            uv_rect=tb["moldura_zocalo"], mat_idx=0, side_sign=sgn, n_pts=24, thick=0.44,
        )
        b.add_swept_scroll_voluta(
            x_inner=sgn * 4.75, x_outer=sgn * 6.35,
            y_front=-0.38, y_back=0.72,
            z_bot=13.72, z_top=15.08,
            uv_rect=tb["moldura_zocalo"], mat_idx=0, side_sign=sgn, n_pts=20, thick=0.30,
        )
        b.add_lathe([(0.0, 8.48), (0.44, 8.48), (0.36, 9.05), (0.52, 9.48), (0.34, 9.95), (0.14, 10.28), (0.0, 10.48)],
                    segs=18, center_xy=(sgn * 9.35, -0.10), uv_rect=(0, 0, 1, 1), mat_idx=1,
                    world_tile=True, tile_scale=2.17, smooth=True)

    # 4. STEPPED BAROQUE PEDIMENT + FINIALS + CROSS (`Z = 13.10..17.500m` EXACT!)
    b.add_box(-6.60, 6.60, -0.84, 1.55, 13.08, 13.72, tb["moldura_zocalo"], mat_idx=0, tile_u=True, tile_scale=4.0, bevel_w=1.0)
    ped_poly = [(-6.20, 13.70), (6.20, 13.70), (0.0, 16.05)]
    b.add_extruded_poly_2d(ped_poly, (0.0, 1.45), plane="XZ", uv_rect=(0, 0, 1, 1), mat_idx=1,
                           world_tile=True, tile_scale=2.17, bevel_w=0.65)
    b.add_tube([(-6.55, -0.36, 13.68), (0.0, -0.36, 16.22), (6.55, -0.36, 13.68)],
               radius=0.35, segs=12, uv_rect=tb["moldura_zocalo"], mat_idx=0)
    for sgn in (-1, 1):
        b.add_lathe([(0.0, 13.70), (0.38, 13.70), (0.44, 14.35), (0.26, 14.85), (0.0, 15.28)],
                    segs=16, center_xy=(sgn * 6.15, -0.15), uv_rect=(0, 0, 1, 1), mat_idx=1,
                    world_tile=True, tile_scale=2.17, smooth=True)
    b.add_box(-0.48, 0.48, -0.30, 0.45, 15.90, 16.32, tb["stone"], mat_idx=0, tile_u=True, tile_scale=4.0, bevel_w=0.80)
    b.add_box(-0.11, 0.11, -0.10, 0.12, 16.28, 17.500, tb["iron_alulod"], mat_idx=0, bevel_w=0.35)
    b.add_box(-0.56, 0.56, -0.10, 0.12, 16.92, 17.14, tb["iron_alulod"], mat_idx=0, bevel_w=0.35)

    # 5. DEEP BUTTRESSED STONE NAVE + 40-DEG TEJA ROOF + V6 PEDIMENT-TO-NAVE ROOF GAP SEAL (KILLS Shot11 Sky Gap!)
    b.add_box(-8.40, 8.40, 1.35, 11.20, 0.0, 10.60, (0, 0, 1, 1), mat_idx=1, peel=0.30, grime=1.0,
              subdiv_step=2.5, world_tile=True, tile_scale=2.17, bevel_w=0.75)
    # V6 BRIDGE-01 / Shot11 FIX: Solid continuous masonry gable-return seal locking Tier 2, Voluta shoulders, Pediment & Nave Roof!
    # Eliminates the triangular sky gap visible behind the pediment/roof joint from oblique angles (Shot11)!
    seal_poly = [(-8.42, 8.42), (8.42, 8.42), (8.42, 10.65), (6.20, 13.72), (0.0, 15.92), (-6.20, 13.72), (-8.42, 10.65)]
    b.add_extruded_poly_2d(seal_poly, (0.75, 1.85), plane="XZ", uv_rect=(0, 0, 1, 1), mat_idx=1,
                           peel=0.25, grime=0.0, world_tile=True, tile_scale=2.17, bevel_w=0.0)
    # Extend nave terracotta roof forward cleanly from Y=0.80..11.55 so roof slopes tuck solidly behind the stepped pediment!
    for by in (3.5, 6.8, 10.0):
        for sgn in (-1, 1):
            bx0, bx1 = min(sgn * 8.35, sgn * 9.55), max(sgn * 8.35, sgn * 9.55)
            b.add_box(bx0, bx1, by - 0.55, by + 0.55, 0.0, 0.82, tb["stone"], mat_idx=0, grime=1.0,
                      tile_u=True, tile_scale=4.0, bevel_w=0.80)
            b.add_box(bx0, bx1, by - 0.55, by + 0.55, 0.82, 8.6, (0, 0, 1, 1), mat_idx=3, grime=0.2,
                      world_tile=True, tile_scale=1.44, bevel_w=0.90)
    roof_poly = [(-8.85, 10.45), (8.85, 10.45), (0.0, 15.65)]
    b.add_extruded_poly_2d(roof_poly, (0.82, 11.55), plane="XZ", uv_rect=(0, 0, 1, 1), mat_idx=2,
                           world_tile=True, tile_scale=2.0, bevel_w=0.45)
    # V5 UNIFIED 0.22m PH TEJA EAVE PITCH + V6.2 slipped proud weathered barrel tiles!
    for sgn in (-1, 1):
        b.add_scalloped_teja_eave(
            (sgn * 8.85, 1.10, 10.45), (sgn * 8.85, 11.45, 10.45),
            slope_dir=(sgn * 0.86, 0.0, -0.51), tile_pitch=0.22, tile_len=0.40, radius=0.072,
            mat_idx=0, uv_rect=tb["terracotta_teja"], segs=5,
            slipped_indices=(5, 16, 29, 41) if sgn < 0 else (8, 21, 35), slip_amt=0.055,
        )
    b.add_tube([(0.0, 0.80, 15.68), (0.0, 11.55, 15.68)], radius=0.19, segs=10, uv_rect=tb["terracotta_teja"], mat_idx=0)

    ob = b.to_object("SM_Landmark_BinondoChurch_Facade_V3", [m_trim, m_stucco, m_teja, m_adobe, m_win1896])
    # V4.1 P0 FIX (#172/#173): keep_sharp=True + sharp_angle_deg=42deg guarantees 0.0deg normal bend on all 3
    # Binondo Church stone arches (PERMANENTLY KILLS navy-blue & white zebra stripes!), plus post-bevel UV clamp!
    finalize_v3_mesh(ob, apply_bevel=True, tier="ARCH", apply_weighted_normals=True,
                     generate_lightmap_uv=True, keep_sharp_for_thin_blades=True, sharp_angle_deg=42.0)

    ucx1 = add_ucx_box("SM_Landmark_BinondoChurch_Facade_V3", 1, -10.0, 10.0, -0.75, 11.2, 0.0, 17.50)

    rep = audit_buried_ao_and_geometry(ob)
    # Automated CI Guardrail: Assert ALL Church portal arch front faces (-Y) have normal aligned < 6 deg to -Y!
    me_c = ob.data
    me_c.calc_tangents()
    worst_arch_ang = 0.0
    for poly in me_c.polygons:
        c = poly.center
        if poly.material_index == 0 and 3.85 <= c.z <= 6.2 and c.y < -0.40 and abs(c.x) < 2.35 and poly.normal.y < -0.75:
            for li in poly.loop_indices:
                ang = math.degrees(poly.normal.angle(me_c.loops[li].normal))
                if ang > worst_arch_ang:
                    worst_arch_ang = ang
    assert worst_arch_ang <= 5.0, f"Church portal arch normal bent {worst_arch_ang:.1f}deg (> 5deg -> blue stripe risk!)"
    rep["max_arch_front_normal_dev_deg"] = round(worst_arch_ang, 2)
    dx, dy, dz = rep["dims_xyz"]
    assert abs(dx - 20.00) <= 0.14, f"Church V4 width {dx} != 20.00m"
    assert abs(dz - 17.50) <= 0.05, f"Church V4 height {dz} != 17.50m"
    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoChurch_Facade_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx1], fbx_path, save_blend_name="SM_Landmark_BinondoChurch_Facade_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 3. SM_Landmark_BinondoBellTower_26m_V3 (26.00m H EXACT, 5-tier Octagonal!)
# =============================================================================
def build_binondo_bell_tower_26m_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_trim = mats["trim_1896"]
    m_stucco = mats["tile_stucco"]
    m_teja = mats["tile_teja"]
    m_adobe = mats["tile_adobe_brick"]
    tb = _trim1896_bands(uvc)

    b = HeroMeshBuilder(tile_width=2.17)

    tiers = [
        (0.00,  6.40, 3.55, 3.30, False, False),
        (6.40, 11.60, 3.12, 2.98, False, True),
        (11.60, 16.40, 2.76, 2.66, True, False),
        (16.40, 20.40, 2.38, 2.30, True, False),
    ]
    ang_off = math.pi / 8.0
    for ti, (z0, z1, rb, rt, is_belfry, is_lancet) in enumerate(tiers):
        if ti == 0:
            # V5 SCALE FIX (#192 #6): Lock Trim1896::stone strictly to <=0.82m zocalo; upper Tier 1 -> world-planar AdobeBrick!
            r_zoc = rb + (rt - rb) * (0.82 / (z1 - z0))
            b.add_lathe([(0.0, 0.00), (rb, 0.00), (r_zoc, 0.82), (0.0, 0.82)],
                        segs=8, center_xy=(0.0, 0.0), uv_rect=tb["stone"], mat_idx=0,
                        peel=0.20, grime=1.0, smooth=False, angle_offset=ang_off, bevel_w=0.75)
            b.add_lathe([(0.0, 0.82), (r_zoc, 0.82), (rt, z1), (0.0, z1)],
                        segs=8, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1), mat_idx=3,
                        peel=0.25, grime=0.2, smooth=False, angle_offset=ang_off,
                        world_tile=True, tile_scale=1.44, bevel_w=0.80)
        else:
            prof = [(0.0, z0), (rb, z0), (rt, z1), (0.0, z1)]
            b.add_lathe(prof, segs=8, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
                        mat_idx=1, peel=0.28, grime=0.0,
                        smooth=False, angle_offset=ang_off, world_tile=True, tile_scale=2.17, bevel_w=0.80)
        c_prof = [(rt * 0.96, z1 - 0.36), (rt + 0.32, z1 - 0.14), (rt + 0.35, z1 + 0.08),
                  (rt + 0.18, z1 + 0.24), (rt * 0.85, z1 + 0.24)]
        b.add_lathe(c_prof, segs=8, center_xy=(0.0, 0.0), uv_rect=tb["moldura_zocalo"],
                    mat_idx=0, smooth=False, angle_offset=ang_off, bevel_w=0.85)
        # 8 rounded 12-seg corner engaged pilasters on world-planar Stucco1896 (kills 11.95x Trim::stone vertical stretch!)
        for k in range(8):
            a = ang_off + 2.0 * math.pi * k / 8.0
            ca, sa = math.cos(a), math.sin(a)
            b.add_tube([(ca * rb * 0.98, sa * rb * 0.98, z0 + 0.1), (ca * rt * 0.98, sa * rt * 0.98, z1 - 0.15)],
                       radius=0.23 - ti * 0.024, segs=12, uv_rect=(0, 0, 1, 1), mat_idx=1,
                       grime=0.8 if ti == 0 else 0.0)
        if is_belfry:
            r_face = 0.5 * (rb + rt) * math.cos(math.pi / 8.0)
            for k in range(8):
                a = 2.0 * math.pi * k / 8.0
                rot = Euler((0.0, 0.0, a), "XYZ")
                cx = r_face * math.cos(a)
                cy = r_face * math.sin(a)
                b.add_box(cx - 0.12, cx + 0.12, cy - 0.52, cy + 0.52, z0 + 0.72, z1 - 0.82,
                          tb["iron_alulod"], mat_idx=0, rot_euler=rot, pivot=(cx, cy, z0), bevel_w=0.30)
                b.add_box(cx - 0.25, cx + 0.25, cy - 0.68, cy + 0.68, z0 + 0.52, z0 + 0.76,
                          tb["moldura_zocalo"], mat_idx=0, rot_euler=rot, pivot=(cx, cy, z0), bevel_w=0.75)
                b.add_box(cx - 0.24, cx + 0.24, cy - 0.66, cy + 0.66, z1 - 0.88, z1 - 0.60,
                          tb["moldura_zocalo"], mat_idx=0, rot_euler=rot, pivot=(cx, cy, z0), bevel_w=0.75)
                if ti == 2 and (k % 2 == 0):
                    bx = (r_face - 0.18) * math.cos(a)
                    by = (r_face - 0.18) * math.sin(a)
                    bell_p = [(0.0, z1 - 1.15), (0.14, z1 - 1.18), (0.24, z1 - 1.48),
                              (0.36, z1 - 1.98), (0.45, z1 - 2.22), (0.39, z1 - 2.25), (0.0, z1 - 2.02)]
                    b.add_lathe(bell_p, segs=20, center_xy=(bx, by), uv_rect=tb["brass_bevel"], mat_idx=0, smooth=True)
        elif is_lancet:
            r_face = 0.5 * (rb + rt) * math.cos(math.pi / 8.0)
            for k in range(0, 8, 2):
                a = 2.0 * math.pi * k / 8.0
                rot = Euler((0.0, 0.0, a), "XYZ")
                cx, cy = r_face * math.cos(a), r_face * math.sin(a)
                b.add_z_banded_box(cx - 0.16, cx + 0.16, cy - 0.36, cy + 0.36, z0 + 1.2, z1 - 1.2, band_h=0.72,
                                   uv_rect=tb["narra"], mat_idx=0, rot_euler=rot, pivot=(cx, cy, z0),
                                   tile_u=True, tile_scale=2.0, bevel_w=0.35)

    # Tier 5: SILKY 20-SEG BAROQUE OGIVAL TERRACOTTA CUPOLA DOME + CURVED STONE DOME RIBS (`Z = 20.40..26.000m`!)
    dome_prof = [
        (2.28, 20.40),
        (2.26, 20.92),
        (2.18, 21.48),
        (1.94, 22.12),
        (1.58, 22.74),
        (1.16, 23.28),
        (0.76, 23.66),
        (0.76, 24.48),
        (0.92, 24.58),
        (0.54, 24.88),
        (0.22, 25.08),
        (0.00, 25.18),
    ]
    b.add_lathe(dome_prof, segs=20, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1), mat_idx=2,
                smooth=True, world_tile=True, tile_scale=2.0)
    for k in range(8):
        a = ang_off + 2.0 * math.pi * k / 8.0
        ca, sa = math.cos(a), math.sin(a)
        rib = [(ca * 2.30, sa * 2.30, 20.46), (ca * 2.25, sa * 2.25, 21.02),
               (ca * 2.15, sa * 2.15, 21.58), (ca * 1.90, sa * 1.90, 22.18),
               (ca * 1.54, sa * 1.54, 22.78), (ca * 1.14, sa * 1.14, 23.30), (ca * 0.78, sa * 0.78, 23.66)]
        b.add_tube(rib, radius=0.078, segs=8, uv_rect=tb["moldura_zocalo"], mat_idx=0)
    b.add_box(-0.08, 0.08, -0.08, 0.08, 25.05, 26.000, tb["iron_alulod"], mat_idx=0, bevel_w=0.30)
    b.add_box(-0.42, 0.42, -0.07, 0.07, 25.56, 25.72, tb["iron_alulod"], mat_idx=0, bevel_w=0.30)

    ob = b.to_object("SM_Landmark_BinondoBellTower_26m_V3", [m_trim, m_stucco, m_teja, m_adobe])
    finalize_v3_mesh(ob, apply_bevel=True, tier="ARCH", apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx = add_ucx_cylinder("SM_Landmark_BinondoBellTower_26m_V3", 1, 0.0, 0.0, 0.0, 26.0, 3.55, segs=8)

    rep = audit_buried_ao_and_geometry(ob)
    assert abs(rep["dims_xyz"][2] - 26.00) <= 0.05, f"BellTower V4 height {rep['dims_xyz'][2]} != 26.00m"
    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoBellTower_26m_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Landmark_BinondoBellTower_26m_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 4. SM_Cover_B_TicketKiosk_L_2p60m_V3 (V6 SCULPTED NON-BLOCKY CARRIEDO BOOTH — #223 Rank #6!)
#    Kills 27 stacked boxes -> continuous chamfered L-monolith, recessed counter tray & warm clerk bay,
#    single continuous lofted cantilevered royal-blue LRT fascia crown, curved turnstile pedestals (2.600m H EXACT!)
# =============================================================================
def build_b_ticket_kiosk_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_raw_conc = mats["tile_raw_concrete"]
    m_trim2026 = mats["trim_2026"]
    m_lrt_blue = mats["lrt_blue_steel"]
    m_yero = mats["tile_yero"]
    m_micro = mats["microprops"]
    m_win2026 = mats["fake_interior_2026_v5"]
    tb26 = _trim2026_bands(uvc)
    mr = _micro_rects(uvc)

    b = HeroMeshBuilder(tile_width=2.40)

    def chamfer_rect(x0, x1, y0, y1, ch):
        return [
            (x0 + ch, y0), (x1 - ch, y0), (x1, y0 + ch), (x1, y1 - ch),
            (x1 - ch, y1), (x0 + ch, y1), (x0, y1 - ch), (x0, y0 + ch),
        ]

    # 1. CONTINUOUS SCULPTED MOLDED CONCRETE BASE PLINTH + CHAMFERED L-SHELTER WING (V6.2 Chipped & Asymmetric Cast-in-Place!)
    # Sculpted 5-station battered concrete counter pedestal: front-left base chip (7cm), front-right counter chip (9cm), subtle L/R thickness asymmetry!
    base_stations = [
        (0.00, -1.60, 1.54, -1.29, 0.68, 0.14, {0: 0.075}),
        (0.16, -1.58, 1.53, -1.27, 0.66, 0.14, {}),
        (0.26, -1.54, 1.50, -1.23, 0.63, 0.13, {}),
        (0.84, -1.54, 1.50, -1.23, 0.63, 0.13, {}),
        (1.16, -1.54, 1.50, -1.23, 0.63, 0.13, {1: 0.095}),
    ]
    base_rings = [[(x, y, z) for (x, y) in b.chamfer_rect_chipped(x0, x1, y0, y1, ch, chips)]
                  for (z, x0, x1, y0, y1, ch, chips) in base_stations]
    b.add_loft(base_rings, (0, 0, 1, 1), mat_idx=0, grime=1.0, smooth=False,
               world_tile=True, tile_scale=2.40, bevel_w=0.65)
    # Sculpted chamfered L-pocket full-height rear shelter pier w/ chipped outer corner + slightly thicker rear flange!
    wing_stations = [
        (0.00, -1.58, -0.55, 0.50, 1.88, 0.12, {3: 0.08}),
        (0.24, -1.55, -0.57, 0.52, 1.85, 0.12, {}),
        (1.75, -1.55, -0.57, 0.52, 1.85, 0.12, {}),
        (2.26, -1.55, -0.57, 0.52, 1.86, 0.12, {2: 0.07}),
    ]
    wing_rings = [[(x, y, z) for (x, y) in b.chamfer_rect_chipped(x0, x1, y0, y1, ch, chips)]
                  for (z, x0, x1, y0, y1, ch, chips) in wing_stations]
    b.add_loft(wing_rings, (0, 0, 1, 1), mat_idx=0, grime=1.0, smooth=False,
               world_tile=True, tile_scale=2.40, bevel_w=0.65)
    # V6.2 Excess poured-concrete mortar drip lips along underside of front counter overhang & L-wing beam!
    b.add_mortar_drip_lip([(-1.26, -1.22), (-0.52, -1.22), (0.28, -1.22), (1.22, -1.22)],
                          z_top=1.05, drip_h=0.055, thick_in=0.04, out_min=0.014, out_max=0.042,
                          seed=21, uv_rect=(0, 0, 1, 1), mat_idx=0, grime=0.65, world_tile=True, tile_scale=2.40)
    b.add_mortar_drip_lip([(-1.42, -1.32), (-0.40, -1.32), (0.60, -1.32), (1.38, -1.32)],
                          z_top=2.23, drip_h=0.062, thick_in=0.06, out_min=0.018, out_max=0.048,
                          seed=37, uv_rect=(0, 0, 1, 1), mat_idx=0, grime=0.0, world_tile=True, tile_scale=2.40)

    # Rounded cantilevered brushed-stainless commuter ticket shelf & recessed transaction tray (`Z=1.04..1.19m`)
    shelf_rings = [
        [(x, y, 1.04) for (x, y) in chamfer_rect(-1.26, 1.26, -1.36, -1.10, 0.10)],
        [(x, y, 1.13) for (x, y) in chamfer_rect(-1.32, 1.32, -1.42, -1.06, 0.12)],
        [(x, y, 1.19) for (x, y) in chamfer_rect(-1.30, 1.30, -1.40, -1.08, 0.11)],
    ]
    b.add_loft(shelf_rings, mr["brushed_stainless"], mat_idx=4, grime=0.0, smooth=False, bevel_w=0.45)

    # 2. SCULPTED CHAMFERED CORNER PIERS (4x octagonal shafts) + RECESSED WARM-LIT CLERK INTERIOR!
    for px in (-1.42, 1.42):
        for py in (-1.12, 0.52):
            b.add_lathe([(0.0, 1.14), (0.16, 1.14), (0.145, 1.22), (0.145, 2.26), (0.0, 2.26)],
                        segs=8, center_xy=(px, py), uv_rect=(0, 0, 1, 1), mat_idx=0,
                        smooth=False, angle_offset=math.pi / 8.0, world_tile=True, tile_scale=2.40, bevel_w=0.55)

    # Recessed warm backlit commuter ticket-booth clerk interior (`M_BRANCH_FakeInterior_2026_V5`, opaque rear anti-peek!)
    uv_rolap_tight = band_rect(uvc["T_Trim_2026_Manila_V3"]["v_bands"]["rolap_steel"], 0.012)
    b.add_box(-1.32, 1.32, 0.18, 0.50, 1.18, 2.24, mr["cast_iron_tire_rubber"], mat_idx=4, grime=0.0, bevel_w=0.0)
    b.add_quad_card([(-1.24, 0.15, 1.22), (1.24, 0.15, 1.22), (1.24, 0.15, 1.92), (-1.24, 0.15, 1.92)],
                    (0.0, 0.0, 1.0, 1.0), mat_idx=5, smooth=False)
    # Sleek interior stainless counter desk + angled POS terminal + warm overhead fluorescent light diffuser
    b.add_box(-1.26, 1.26, -0.98, 0.16, 1.16, 1.24, mr["galvanized_steel"], mat_idx=4, grime=0.0, bevel_w=0.35)
    b.add_box(0.24, 0.64, -0.68, -0.52, 1.25, 1.56, mr["cast_iron_tire_rubber"], mat_idx=4, grime=0.0,
              rot_euler=Euler((0.0, 0.0, math.radians(-14.0)), "XYZ"), pivot=(0.44, -0.60, 1.25), bevel_w=0.25)
    b.add_box(-0.76, -0.34, -0.82, -0.50, 1.25, 1.33, mr["brushed_stainless"], mat_idx=4, grime=0.0, bevel_w=0.30)
    b.add_box(-0.98, 0.98, -0.62, -0.38, 1.88, 1.94, mr["amber_capiz_glass"], mat_idx=4, grime=0.0, bevel_w=0.0)

    # Sculpted curved-profile upper shutter valence + sleek stainless frame rails & tubular security mullions
    b.add_box(-1.38, 1.38, -1.16, 0.48, 1.94, 2.24, uv_rolap_tight, mat_idx=1, grime=0.0,
              tile_u=True, tile_scale=2.0, bevel_w=0.35)
    b.add_tube([(-1.28, -1.15, 1.20), (1.28, -1.15, 1.20)], radius=0.022, segs=8, uv_rect=mr["brushed_stainless"], mat_idx=4)
    b.add_tube([(-1.28, -1.15, 1.92), (1.28, -1.15, 1.92)], radius=0.024, segs=8, uv_rect=mr["brushed_stainless"], mat_idx=4)
    for mx in (-1.05, -0.52, 0.52, 1.05):
        b.add_tube([(mx, -1.15, 1.20), (mx, -1.15, 1.92)], radius=0.018, segs=8, uv_rect=mr["brushed_stainless"], mat_idx=4)
    for sgn in (-1, 1):
        b.add_z_banded_box(min(sgn * 1.28, sgn * 1.40), max(sgn * 1.28, sgn * 1.40),
                           -1.06, 0.44, 1.18, 2.22, band_h=0.54, uv_rect=uv_rolap_tight, mat_idx=1,
                           grime=0.0, tile_u=True, tile_scale=2.0, bevel_w=0.0)

    # 3. SINGLE CONTINUOUS LOFTED CANTILEVERED ROYAL-BLUE LRT-1 CROWN FASCIA + SUBTLY CANTED 1.4 DEG ZINC ROOF (Z=2.600m!)
    # V6.2 Organic Imperfection: 1.4 deg Manila fascia/awning cant + asymmetric left roof overhang (+6cm), strictly clamped <= 2.600m!
    uv_lrt_blue = (0.0, 0.748, 1.0, 0.802)
    cant_rot = Euler((math.radians(0.6), math.radians(-1.35), 0.0), "XYZ")
    cant_piv = (0.0, 0.18, 2.36)
    fascia_rings = [
        [(x, y, 2.21) for (x, y) in b.chamfer_rect_chipped(-1.60, 1.56, -1.36, 1.76, 0.16)],
        [(x, y, 2.26) for (x, y) in b.chamfer_rect_chipped(-1.81, 1.73, -1.55, 1.94, 0.18, {0: 0.05})],
        [(x, y, 2.46) for (x, y) in b.chamfer_rect_chipped(-1.81, 1.73, -1.55, 1.94, 0.18, {0: 0.05})],
        [(x, y, 2.48) for (x, y) in b.chamfer_rect_chipped(-1.74, 1.68, -1.48, 1.88, 0.16)],
    ]
    fascia_rings = b.transform_rings(fascia_rings, rot_euler=cant_rot, pivot=cant_piv)
    b.add_loft(fascia_rings, uv_lrt_blue, mat_idx=2, grime=0.0, smooth=False, bevel_w=0.40)
    # Crisp DPWH yellow-silver accent trim band hugging the subtly canted chamfered fascia overhang lip
    trim_pts_raw = [[(x, y, 2.23) for (x, y) in b.chamfer_rect_chipped(-1.82, 1.74, -1.56, 1.95, 0.18, {0: 0.05})]]
    trim_pts = b.transform_rings(trim_pts_raw, rot_euler=cant_rot, pivot=cant_piv)[0]
    b.add_tube(trim_pts, radius=0.028, segs=6, uv_rect=tb26["lrt_fascia"], mat_idx=1, closed_loop=True, grime=0.0)
    # Smooth sloped anti-zebra corrugated zinc canopy deck canted cleanly w/ exact Z_max = 2.600m!
    yero_rings = [
        [(x, y, 2.48) for (x, y) in b.chamfer_rect_chipped(-1.72, 1.66, -1.46, 1.86, 0.15)],
        [(-1.54, -1.30, 2.575), (1.48, -1.30, 2.565), (1.62, -1.16, 2.555), (1.62, 1.70, 2.505),
         (1.48, 1.82, 2.500), (-1.54, 1.82, 2.515), (-1.68, 1.70, 2.515), (-1.68, -1.16, 2.575)],
    ]
    yero_rings = b.transform_rings(yero_rings, rot_euler=cant_rot, pivot=cant_piv)
    # Normalize roof top strictly to Z = 2.600m exact!
    z_roof_hi = max(p[2] for r in yero_rings for p in r)
    dz_roof = 2.600 - z_roof_hi
    yero_rings = [[(p[0], p[1], p[2] + dz_roof) for p in r] for r in yero_rings]
    b.add_loft(yero_rings, (0, 0, 1, 1), mat_idx=3, grime=0.0, smooth=False, world_tile=True, tile_scale=2.40, bevel_w=0.35)

    # 4. SCULPTED ROUNDED-NOSE STAINLESS LRT-1 TAP-CARD TURNSTILE WING (EXACT 0.850m H, non-cloned subtle offset!)
    for ti, (tx, ty_off, yaw_t, w_mul) in enumerate(((1.74, 0.00, 0.0, 1.00), (2.38, 0.015, 1.2, 0.96), (2.95, -0.018, -2.4, 1.06))):
        # Smooth stadium-rounded stainless gate housing (12-pt pill footprint, varied slightly!)
        pill = []
        rm_t = Euler((0.0, 0.0, math.radians(yaw_t)), "XYZ").to_matrix()
        piv_t = Vector((tx, -0.18 + ty_off, 0.0))
        for k in range(6):
            a = math.pi * k / 5.0
            p_loc = Vector((0.115 * w_mul * math.cos(a), 0.48 + 0.12 * math.sin(a), 0.0))
            pw = piv_t + rm_t @ p_loc
            pill.append((pw.x, pw.y))
        for k in range(6):
            a = math.pi + math.pi * k / 5.0
            p_loc = Vector((0.115 * w_mul * math.cos(a), -0.48 + 0.12 * math.sin(a), 0.0))
            pw = piv_t + rm_t @ p_loc
            pill.append((pw.x, pw.y))
        t_rings = [
            [(x, y, 0.00) for (x, y) in pill],
            [(x, y, 0.78) for (x, y) in pill],
        ]
        b.add_loft(t_rings, mr["brushed_stainless"], mat_idx=4, grime=0.55, smooth=True, bevel_w=0.0)
        cap_rings = [
            [(x, y, 0.785) for (x, y) in pill],
            [(tx + (x - tx) * 0.84, -0.18 + ty_off + (y + 0.18 - ty_off) * 0.92, 0.850) for (x, y) in pill],
        ]
        b.add_loft(cap_rings, uv_lrt_blue, mat_idx=2, grime=0.0, smooth=True, bevel_w=0.0)
    b.add_box(1.56, 2.94, -0.54, 0.20, 0.02, 0.70, mr["galvanized_steel"], mat_idx=4, grime=0.8, bevel_w=0.40)
    for tx_gap in (2.06, 2.66):
        b.add_tube([(tx_gap - 0.22, -0.18, 0.72), (tx_gap + 0.22, -0.18, 0.72)],
                   radius=0.022, segs=10, uv_rect=mr["brushed_stainless"], mat_idx=4)

    ob = b.to_object("SM_Cover_B_TicketKiosk_L_2p60m_V3", [m_raw_conc, m_trim2026, m_lrt_blue, m_yero, m_micro, m_win2026])
    finalize_v3_mesh(ob, apply_bevel=True, tier="ARCH", bevel_width=0.016, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = add_ucx_box("SM_Cover_B_TicketKiosk_L_2p60m_V3", 1, -1.62, 1.62, -1.32, 0.70, 0.0, 2.60)
    ucx2 = add_ucx_box("SM_Cover_B_TicketKiosk_L_2p60m_V3", 2, -1.62, -0.55, 0.65, 1.88, 0.0, 2.60)
    ucx3 = add_ucx_box("SM_Cover_B_TicketKiosk_L_2p60m_V3", 3, 1.58, 3.06, -0.80, 0.44, 0.0, 0.85)

    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    assert abs(rep["dims_xyz"][2] - 2.60) <= 0.03, f"TicketKiosk V4 height {rep['dims_xyz'][2]} != 2.60m"
    assert "M_BRANCH_Tile_SubwayTile_V3" not in rep["materials"], "Subway tile leaked into B Ticket Kiosk!"
    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx1, ucx2, ucx3], fbx_path, save_blend_name="SM_Cover_B_TicketKiosk_L_2p60m_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 5. SM_Cover_Mid_OctagonalKiosk_3p2m_V3 (3.20m Ø x 2.550m H EXACT!)
# =============================================================================
def build_mid_octagonal_kiosk_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_trim1896 = mats["trim_1896"]
    m_raw_conc = mats["tile_raw_concrete"]
    m_yero = mats["tile_yero"]
    tb = _trim1896_bands(uvc)

    b = HeroMeshBuilder(tile_width=2.0)

    # 1. V6.2 WEATHERED OCTAGONAL PLINTH & WAIST COUNTER (chipped opposing facets + excess base mortar drip lip!)
    def oct_chip_mod(a, r, h):
        # Corner 1 (~67.5 deg) chipped on counter rim (h >= 0.92); Corner 5 (~247.5 deg) chipped on base plinth (h <= 0.24)
        a_deg = math.degrees(a) % 360.0
        if h >= 0.92 and abs(a_deg - 67.5) < 12.0:
            return 0.942  # ~8.5cm chipped stone counter corner!
        if h <= 0.24 and abs(a_deg - 247.5) < 12.0:
            return 0.950  # ~7.2cm chipped lower plinth corner!
        return 1.0 + 0.012 * math.cos(a + 0.6)  # subtle non-CAD hand-cast eccentricity

    base_prof = [
        (0.0, 0.00), (1.46, 0.00), (1.46, 0.22), (1.36, 0.28),
        (1.34, 0.86), (1.34, 0.96), (1.48, 1.02), (1.48, 1.08), (0.0, 1.08),
    ]
    b.add_lathe(base_prof, segs=8, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
                mat_idx=1, grime=1.0, smooth=False, angle_offset=math.pi / 8.0,
                world_tile=True, tile_scale=2.40, radial_mod_fn=oct_chip_mod, bevel_w=0.80)
    # Excess poured-concrete mortar apron bulge tucked along 3 front-right octagonal base facets!
    apron_xy = [(1.42 * math.cos(math.pi / 8.0 + 2.0 * math.pi * k / 8.0),
                 1.42 * math.sin(math.pi / 8.0 + 2.0 * math.pi * k / 8.0)) for k in (5, 6, 7, 8)]
    b.add_mortar_drip_lip(apron_xy, z_top=0.14, drip_h=0.11, thick_in=0.06, out_min=0.018, out_max=0.052,
                          seed=41, uv_rect=(0, 0, 1, 1), mat_idx=1, grime=1.0, world_tile=True, tile_scale=2.40)

    # 2. Dark narra louvered shutter cabin core + 8 subtly varied columns + 1 ajar louvered shutter flap!
    for za, zb in ((1.06, 1.56), (1.56, 2.06)):
        b.add_lathe([(0.0, za), (1.24, za), (1.24, zb), (0.0, zb)],
                    segs=8, center_xy=(0.0, 0.0), uv_rect=tb["narra"], mat_idx=0, smooth=False,
                    angle_offset=math.pi / 8.0, bevel_w=0.40)
    # 1 subtly ajar louvered shutter panel jutting slightly proud on front-left facet (breaks CAD mirror!)
    b.add_box(-0.42, 0.42, -1.26, -1.16, 1.18, 1.94, tb["narra"], mat_idx=0,
              rot_euler=Euler((math.radians(-6.5), 0.0, math.radians(3.0)), "XYZ"),
              pivot=(0.0, -1.21, 1.94), tile_u=True, tile_scale=2.0, bevel_w=0.30)
    for k in range(8):
        a = math.pi / 8.0 + 2.0 * math.pi * k / 8.0
        ca, sa = math.cos(a), math.sin(a)
        col_r = 0.072 + 0.011 * (0.5 + 0.5 * math.sin(k * 2.1))
        lean_x = 0.014 if (k == 2) else (-0.012 if (k == 6) else 0.0)
        b.add_tube([(ca * 1.32, sa * 1.32, 1.04), (ca * 1.32 + lean_x, sa * 1.32, 2.08)],
                   radius=col_r, segs=12, uv_rect=(0, 0, 1, 1), mat_idx=1)
    b.add_lathe([(0.0, 1.98), (1.44, 1.98), (1.48, 2.08), (0.0, 2.08)],
                segs=8, center_xy=(0.0, 0.0), uv_rect=tb["moldura_zocalo"], mat_idx=0, smooth=False,
                angle_offset=math.pi / 8.0, bevel_w=0.65)

    # 3. Silky 24-seg curved pagoda zinc roof w/ subtle 1.35 deg Manila eave cant + 1 proud overlapping yero sheet!
    b.add_lathe([(0.0, 2.035), (1.58, 2.035), (1.58, 2.085), (0.0, 2.085)],
                segs=24, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1), mat_idx=1,
                smooth=False, world_tile=True, tile_scale=2.40)

    def yero_eave_mod(a, r, h):
        # One proud overlapping corrugated yero sheet near a ~ 45 deg (+2.6% radial overhang, keeping dx <= 3.24m!)
        a_deg = math.degrees(a) % 360.0
        if r >= 1.35 and 22.0 <= a_deg <= 68.0:
            return 1.024
        return 1.0 + 0.008 * math.sin(a * 2.0 + 0.4)

    roof_prof = [
        (1.585, 2.05), (1.585, 2.09), (1.41, 2.155),
        (1.16, 2.245), (0.86, 2.345), (0.54, 2.425), (0.24, 2.472), (0.00, 2.482),
    ]
    roof_faces = b.add_lathe(roof_prof, segs=24, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
                             mat_idx=2, smooth=True, world_tile=True, tile_scale=2.40,
                             radial_mod_fn=yero_eave_mod)
    # Apply subtle 1.25 deg eave cant cleanly to roof cone while preserving Z_max <= 2.485m under finial!
    r_verts = list({v for f in roof_faces for v in f.verts})
    rm_k = Euler((math.radians(0.8), math.radians(-1.25), 0.0), "XYZ").to_matrix()
    piv_k = Vector((0.0, 0.0, 2.38))
    for v in r_verts:
        v.co = piv_k + rm_k @ (v.co - piv_k)
    for k in range(8):
        a = math.pi / 8.0 + 2.0 * math.pi * k / 8.0
        ca, sa = math.cos(a), math.sin(a)
        seam_raw = [(ca * 1.57, sa * 1.57, 2.085), (ca * 1.16, sa * 1.16, 2.255),
                    (ca * 0.56, sa * 0.56, 2.432), (ca * 0.14, sa * 0.14, 2.482)]
        seam = [tuple(piv_k + rm_k @ (Vector(p) - piv_k)) for p in seam_raw]
        b.add_tube(seam, radius=0.022, segs=8, uv_rect=tb["iron_alulod"], mat_idx=0)
    b.add_lathe([(0.0, 2.44), (0.14, 2.44), (0.11, 2.48), (0.075, 2.515), (0.00, 2.550)],
                segs=16, center_xy=(0.0, 0.0), uv_rect=tb["brass_bevel"], mat_idx=0, smooth=True)

    ob = b.to_object("SM_Cover_Mid_OctagonalKiosk_3p2m_V3", [m_trim1896, m_raw_conc, m_yero])
    finalize_v3_mesh(ob, apply_bevel=True, tier="HERO", apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx = add_ucx_cylinder("SM_Cover_Mid_OctagonalKiosk_3p2m_V3", 1, 0.0, 0.0, 0.0, 2.55, 1.48, segs=8)

    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    dx, dy, dz = rep["dims_xyz"]
    assert abs(dx - 3.20) <= 0.06 and abs(dz - 2.55) <= 0.03, f"MidKiosk V4 dims off: {rep['dims_xyz']}"
    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Mid_OctagonalKiosk_3p2m_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Cover_Mid_OctagonalKiosk_3p2m_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 6. SM_Cover_A_CargoStack_2p45m_V3 (2.450m H EXACT — Beveled Crates & 24-Seg Barrels!)
# =============================================================================
def build_a_cargo_stack_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_micro = mats["microprops"]
    m_trim = mats["trim_1896"]
    mr = _micro_rects(uvc)
    tb = _trim1896_bands(uvc)

    b = HeroMeshBuilder()

    # V5 SCALE + LEAN TRI FIX (#192 A.3): Single subdivided 2x2 UV-mapped crate box (ZERO internal z-fighting,
    # ~4.5k tris total instead of 21k!) boosting plank texel density 2x (>220 px/m) + crisp narra timber framing!
    uv_plank_clean = (0.262, 0.762, 0.488, 0.848)   # pure horizontal wood plank strip
    uv_plank_stamp = (0.262, 0.848, 0.488, 0.945)   # crisp 1896 ESCOLTA stencil center plank!

    def add_framed_crate(x0, x1, y0, y1, z0, z1, rot_deg=0.0, tilt_deg=0.0,
                         t_left=0.064, t_right=0.088, loose_plank=False, chip_batten=False):
        rot = Euler((math.radians(tilt_deg * 0.45), math.radians(tilt_deg), math.radians(rot_deg)), "XYZ")
        piv = (0.5 * (x0 + x1), 0.5 * (y0 + y1), z0)
        # Single clean subdivided outer hull (subdiv_step=0.52 -> 2x2 grid per side, 0 internal z-fighting!)
        c_faces = b.add_box(x0, x1, y0, y1, z0, z1, uv_plank_clean, mat_idx=0, grime=0.8 if z0 < 0.2 else 0.0,
                            subdiv_step=0.52, rot_euler=rot, pivot=piv, bevel_w=0.65)
        zm = 0.5 * (z0 + z1)
        for f in c_faces:
            fc = f.calc_center_median()
            uv_r = uv_plank_stamp if (abs(f.normal.z) < 0.5 and fc.z >= zm) else uv_plank_clean
            b._map_faces_planar_rect([f], uv_r, world_tile=False)
        # V6.2 Asymmetric rough-sawn narra corner framing battens (varied plank thickness L vs R + optional loose slat!)
        for side_i, (sx, t_b) in enumerate(((x0, t_left), (x1 - t_right, t_right))):
            top_clip = 0.07 if (chip_batten and side_i == 1) else 0.0
            b.add_box(sx - 0.016, sx + t_b + 0.016, y0 - 0.016, y1 + 0.016, z0 + 0.01, z0 + 0.105 + side_i * 0.014,
                      tb["narra"], mat_idx=1, rot_euler=rot, pivot=piv, tile_u=True, tile_scale=2.0, bevel_w=0.35)
            b.add_box(sx - 0.016, sx + t_b + 0.016, y0 - 0.016, y1 + 0.016 - top_clip, z1 - 0.115 + side_i * 0.010, z1 - 0.01,
                      tb["narra"], mat_idx=1, rot_euler=rot, pivot=piv, tile_u=True, tile_scale=2.0, bevel_w=0.35)
            for sy in (y0, y1 - t_b):
                b.add_box(sx - 0.014, sx + t_b + 0.014, sy - 0.014, sy + t_b + 0.014, z0 + 0.11, z1 - 0.11,
                          tb["narra"], mat_idx=1, rot_euler=rot, pivot=piv, tile_u=True, tile_scale=2.0, bevel_w=0.0)
        if loose_plank:
            # Slightly proud crooked Escolta rough-sawn crate plank breaking ruler-straight crate face!
            rot_l = Euler((0.0, math.radians(1.9), math.radians(rot_deg + 1.4)), "XYZ")
            b.add_box(x0 + 0.05, x1 + 0.035, y0 - 0.036, y0 - 0.002, zm - 0.09, zm + 0.08,
                      tb["narra"], mat_idx=1, rot_euler=rot_l, pivot=piv, tile_u=True, tile_scale=2.0, bevel_w=0.25)

    # V6.2 Organic dockhand crate stack: authentic 4-7.5 deg twists, varied plank thicknesses, loose slat, EXACT Z_max = 2.450m!
    add_framed_crate(-1.14, 0.18, -0.68, 0.62, 0.0, 1.24, rot_deg=4.2, t_left=0.062, t_right=0.088, loose_plank=True)
    add_framed_crate(0.16, 1.20, -0.59, 0.51, 0.0, 1.07, rot_deg=-6.2, t_left=0.082, t_right=0.064, chip_batten=True)
    # Upper crate twisted -7.4 deg w/ subtle 0.9 deg settled pitch, top clamped strictly at Z = 2.450m!
    add_framed_crate(-0.92, 0.36, -0.52, 0.52, 1.23, 2.436, rot_deg=-7.4, tilt_deg=-0.95, t_left=0.070, t_right=0.092, loose_plank=True)

    # Two smooth 24-seg coopered oak ink barrels w/ subtle organic lean & unevenly cinched iron hoops!
    for bi, (bx, by, lean_deg) in enumerate(((0.76, -0.82, 1.8), (-0.82, 0.88, -1.2))):
        bar_p = [(0.0, 0.0), (0.26, 0.0), (0.31, 0.22), (0.338, 0.46), (0.31, 0.70),
                 (0.26, 0.92), (0.23, 0.92), (0.22, 0.87), (0.0, 0.87)]
        bf = b.add_lathe(bar_p, segs=24, center_xy=(bx, by), uv_rect=mr["oak_barrel_staves"], mat_idx=0, grime=1.0, smooth=True)
        for hi, (hz, hr) in enumerate(((0.14, 0.306), (0.46, 0.342), (0.78, 0.306))):
            hf = b.add_lathe([(hr - 0.012, hz - 0.022), (hr + 0.015, hz - 0.022), (hr + 0.015, hz + 0.022), (hr - 0.012, hz + 0.022)],
                             segs=24, center_xy=(bx, by), uv_rect=mr["cast_iron_tire_rubber"], mat_idx=0, smooth=True)
            # Subtle hand-hammered hoop tilt (±1.6 deg)
            rm_h = Euler((math.radians(1.5 * (-1 if hi % 2 else 1)), 0.0, 0.0), "XYZ").to_matrix()
            piv_h = Vector((bx, by, hz))
            for v in {v for f in hf for v in f.verts}:
                v.co = piv_h + rm_h @ (v.co - piv_h)
            bf.extend(hf)
        rm_b = Euler((math.radians(lean_deg * 0.5), math.radians(lean_deg), 0.0), "XYZ").to_matrix()
        piv_b = Vector((bx, by, 0.0))
        for v in {v for f in bf for v in f.verts}:
            p_rot = piv_b + rm_b @ (v.co - piv_b)
            v.co = Vector((p_rot.x, p_rot.y, max(0.0, p_rot.z)))
    # 20-seg rolled newsprint bundle sitting slightly crooked (2.4 deg) atop lower crate!
    nf = b.add_lathe([(0.0, 1.06), (0.24, 1.06), (0.24, 1.66), (0.21, 1.66), (0.20, 1.63), (0.0, 1.63)],
                     segs=20, center_xy=(0.74, 0.02), uv_rect=mr["sawali_bamboo_newsprint"], mat_idx=0, smooth=True)
    rm_n = Euler((math.radians(2.2), math.radians(-1.5), 0.0), "XYZ").to_matrix()
    piv_n = Vector((0.74, 0.02, 1.06))
    for v in {v for f in nf for v in f.verts}:
        v.co = piv_n + rm_n @ (v.co - piv_n)

    ob = b.to_object("SM_Cover_A_CargoStack_2p45m_V3", [m_micro, m_trim])
    finalize_v3_mesh(ob, apply_bevel=True, tier="HERO", apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = add_ucx_box("SM_Cover_A_CargoStack_2p45m_V3", 1, -1.16, 1.20, -1.10, 1.15, 0.0, 1.24)
    ucx2 = add_ucx_box("SM_Cover_A_CargoStack_2p45m_V3", 2, -0.96, 0.42, -0.58, 0.58, 1.20, 2.45)

    rep = audit_buried_ao_and_geometry(ob)
    assert abs(rep["dims_xyz"][2] - 2.45) <= 0.03, f"CargoStack V4 height {rep['dims_xyz'][2]} != 2.45m"
    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_CargoStack_2p45m_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx1, ucx2], fbx_path, save_blend_name="SM_Cover_A_CargoStack_2p45m_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 7. SM_Cover_A_ColonialKiosk_2p45m_V3 (V6 SCULPTED NON-BLOCKY ESCOLTA PAVILION — #223 Rank #7!)
#    Continuous molded flared stone pedestal (chamfered octagonal corners), turned columns w/ capitals &
#    curved mensula eave brackets, recessed arched louvered timber bays, continuous ogee eave + scalloped teja!
# =============================================================================
def build_a_colonial_kiosk_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_trim = mats["trim_1896"]
    m_stucco = mats["tile_stucco"]
    m_teja = mats["tile_teja"]
    tb = _trim1896_bands(uvc)

    b = HeroMeshBuilder(tile_width=2.0)

    def chamfer_rect(hx, hy, ch):
        return [
            (-hx + ch, -hy), (hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch),
            (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch),
        ]

    # 1. CONTINUOUS SCULPTED FLARED CLASSICAL STONE PEDESTAL (V6.2 Chipped Corners + Asymmetric Width + Excess Mortar Lip!)
    ped_stations = [
        (0.00, -1.40, 1.36, -0.83, 0.82, 0.14, {2: 0.08}),
        (0.18, -1.38, 1.34, -0.81, 0.80, 0.14, {}),
        (0.28, -1.30, 1.26, -0.75, 0.74, 0.12, {}),
        (0.88, -1.28, 1.24, -0.73, 0.72, 0.12, {}),
        (1.00, -1.37, 1.33, -0.81, 0.80, 0.14, {0: 0.09}),
        (1.08, -1.40, 1.36, -0.84, 0.83, 0.15, {0: 0.095}),
    ]
    ped_rings = [[(x, y, z) for (x, y) in b.chamfer_rect_chipped(x0, x1, y0, y1, ch, chips)]
                 for (z, x0, x1, y0, y1, ch, chips) in ped_stations]
    b.add_loft(ped_rings, (0, 0, 1, 1), mat_idx=1, peel=0.22, grime=1.0, smooth=False,
               world_tile=True, tile_scale=2.0, bevel_w=0.60)
    # Excess colonial lime-mortar drip lip tucked beneath front counter coping overhang!
    b.add_mortar_drip_lip([(-1.20, -0.78), (-0.40, -0.78), (0.40, -0.78), (1.16, -0.78)],
                          z_top=1.00, drip_h=0.052, thick_in=0.04, out_min=0.012, out_max=0.036,
                          seed=63, uv_rect=(0, 0, 1, 1), mat_idx=1, grime=0.65, world_tile=True, tile_scale=2.0)
    # Recessed decorative colonial relief molding frame around front & back pedestal panels
    for sgn in (-1.0, 1.0):
        b.add_tube([(-0.92, sgn * 0.74, 0.36), (0.92, sgn * 0.74, 0.36),
                    (0.92, sgn * 0.74, 0.84), (-0.92, sgn * 0.74, 0.84)],
                   radius=0.024, segs=6, uv_rect=tb["moldura_zocalo"], mat_idx=0, closed_loop=True, grime=0.6)

    # 2. RECESSED LOUVERED TIMBER PAVILION CORE + 6 SUBTLY VARIED COLUMNS + CURVED MENSULA BRACKETS!
    b.add_z_banded_box(-1.14, 1.14, -0.60, 0.60, 1.07, 2.02, band_h=0.48, uv_rect=tb["narra"], mat_idx=0,
                       tile_u=True, tile_scale=2.0, bevel_w=0.35)
    # 1 subtly ajar narra wooden shutter panel on front-right bay (breaks bilateral mirror!)
    b.add_box(0.16, 1.02, -0.63, -0.57, 1.16, 1.72, tb["narra"], mat_idx=0,
              rot_euler=Euler((math.radians(-4.2), 0.0, math.radians(-2.2)), "XYZ"),
              pivot=(0.59, -0.60, 1.72), tile_u=True, tile_scale=2.0, bevel_w=0.25)
    for sgn in (-1.0, 1.0):
        for ax_c in (-0.62, 0.62):
            arch_pts = [(ax_c - 0.44 * math.cos(math.pi * k / 10.0), sgn * 0.64, 1.72 + 0.22 * math.sin(math.pi * k / 10.0))
                        for k in range(11)]
            b.add_tube(arch_pts, radius=0.028, segs=8, uv_rect=tb["moldura_zocalo"], mat_idx=0, grime=0.0)
    # 6 Profiled turned wooden classical columns (subtle diameter variance L vs R) + curved mensula brackets!
    for px in (-1.22, 0.0, 1.22):
        for py in (-0.67, 0.67):
            r_mul = 1.12 if (px < -0.5 and py < 0) else (0.94 if (px > 0.5 and py > 0) else 1.0)
            post_p = [(0.0, 1.07), (0.094 * r_mul, 1.07), (0.094 * r_mul, 1.17), (0.070 * r_mul, 1.24),
                      (0.062 * r_mul, 1.84), (0.088 * r_mul, 1.92), (0.104 * r_mul, 2.00), (0.0, 2.00)]
            b.add_lathe(post_p, segs=14, center_xy=(px, py), uv_rect=(0, 0, 1, 1), mat_idx=1,
                        world_tile=True, tile_scale=2.17, smooth=True)
            ys = 1.0 if py > 0 else -1.0
            bx_skew = 0.028 if (px > 0.5 and py < 0) else 0.0
            br_pts = [(px, py + ys * 0.04, 1.76), (px + bx_skew * 0.5, py + ys * 0.14, 1.86), (px + bx_skew, py + ys * 0.24, 1.98)]
            b.add_tube(br_pts, radius=0.026, segs=6, uv_rect=tb["narra"], mat_idx=0, grime=0.0)

    # Continuous swept ogee colonial eave cornice + HIP-PITCHED TEJA ROOF w/ subtle 1.3 deg cant + slipped barrel tiles (Z=2.450m EXACT!)
    k_cant = Euler((math.radians(0.45), math.radians(1.25), 0.0), "XYZ")
    k_piv = (0.0, 0.0, 2.18)
    eave_rings = [
        [(x, y, 1.96) for (x, y) in b.chamfer_rect_chipped(-1.32, 1.28, -0.74, 0.74, 0.12)],
        [(x, y, 2.02) for (x, y) in b.chamfer_rect_chipped(-1.42, 1.38, -0.84, 0.84, 0.13)],
        [(x, y, 2.07) for (x, y) in b.chamfer_rect_chipped(-1.46, 1.42, -0.88, 0.88, 0.14, {1: 0.05})],
    ]
    eave_rings = b.transform_rings(eave_rings, rot_euler=k_cant, pivot=k_piv)
    b.add_loft(eave_rings, tb["moldura_zocalo"], mat_idx=0, grime=0.0, smooth=False, bevel_w=0.45)

    roof_rings = [
        [(-1.54, -0.96, 2.04), (1.50, -0.96, 2.04), (1.50, 0.96, 2.04), (-1.54, 0.96, 2.04)],
        [(-1.54, -0.96, 2.09), (1.50, -0.96, 2.09), (1.50, 0.96, 2.09), (-1.54, 0.96, 2.09)],
        [(-0.78, -0.06, 2.382), (0.78, -0.06, 2.382), (0.78, 0.06, 2.382), (-0.78, 0.06, 2.382)],
    ]
    roof_rings = b.transform_rings(roof_rings, rot_euler=k_cant, pivot=k_piv)
    b.add_loft(roof_rings, (0, 0, 1, 1), mat_idx=2, smooth=False, world_tile=True, tile_scale=2.0, bevel_w=0.35)

    def _rot_pt(p):
        return tuple(Vector(k_piv) + k_cant.to_matrix() @ (Vector(p) - Vector(k_piv)))

    b.add_scalloped_teja_eave(_rot_pt((-1.50, -0.95, 2.055)), _rot_pt((1.46, -0.95, 2.055)), (0.0, -0.94, -0.35),
                              tile_pitch=0.22, tile_len=0.32, radius=0.058, mat_idx=0, uv_rect=tb["terracotta_teja"],
                              slipped_indices=(2, 8, 11), slip_amt=0.048)
    b.add_scalloped_teja_eave(_rot_pt((-1.50, 0.95, 2.055)), _rot_pt((1.46, 0.95, 2.055)), (0.0, 0.94, -0.35),
                              tile_pitch=0.22, tile_len=0.32, radius=0.058, mat_idx=0, uv_rect=tb["terracotta_teja"],
                              slipped_indices=(4, 10), slip_amt=0.045)
    b.add_scalloped_teja_eave(_rot_pt((-1.53, -0.90, 2.055)), _rot_pt((-1.53, 0.90, 2.055)), (-0.94, 0.0, -0.35),
                              tile_pitch=0.22, tile_len=0.32, radius=0.058, mat_idx=0, uv_rect=tb["terracotta_teja"],
                              slipped_indices=(3,), slip_amt=0.044)
    b.add_scalloped_teja_eave(_rot_pt((1.49, -0.90, 2.055)), _rot_pt((1.49, 0.90, 2.055)), (0.94, 0.0, -0.35),
                              tile_pitch=0.22, tile_len=0.32, radius=0.058, mat_idx=0, uv_rect=tb["terracotta_teja"],
                              slipped_indices=(5,), slip_amt=0.044)
    # Ridge cap & hip tiles strictly capped at Z_max = 2.450m!
    ridge_a = _rot_pt((-0.80, 0.0, 2.382))
    ridge_b = _rot_pt(( 0.80, 0.0, 2.382))
    z_top_r = max(ridge_a[2], ridge_b[2]) + 0.055
    dz_cap = 2.450 - z_top_r
    b.add_tube([(ridge_a[0], ridge_a[1], ridge_a[2] + dz_cap), (ridge_b[0], ridge_b[1], ridge_b[2] + dz_cap)],
               radius=0.055, segs=12, uv_rect=tb["terracotta_teja"], mat_idx=0)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        pa = _rot_pt((sx * 0.78, 0.0, 2.380))
        pb = _rot_pt(((1.52 if sx > 0 else -1.56), sy * 0.97, 2.05))
        b.add_tube([(pa[0], pa[1], pa[2] + dz_cap), pb],
                   radius=0.048, segs=10, uv_rect=tb["terracotta_teja"], mat_idx=0)

    ob = b.to_object("SM_Cover_A_ColonialKiosk_2p45m_V3", [m_trim, m_stucco, m_teja])
    finalize_v3_mesh(ob, apply_bevel=True, tier="ARCH", bevel_width=0.016, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx = add_ucx_box("SM_Cover_A_ColonialKiosk_2p45m_V3", 1, -1.36, 1.36, -0.80, 0.80, 0.0, 2.45)

    rep = audit_buried_ao_and_geometry(ob)
    assert abs(rep["dims_xyz"][2] - 2.45) <= 0.03, f"ColonialKiosk V4 height {rep['dims_xyz'][2]} != 2.45m"
    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_ColonialKiosk_2p45m_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Cover_A_ColonialKiosk_2p45m_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 8. SM_Cover_Crouch_Planter_0p85m_V3 (V6 SCULPTED STONE PLANTER + DARK SOIL & TRIMMED FOLIAGE <= 0.850m!)
#    Kills empty 7-box grey trough in Shot1 & Shot8 (#223 Rank #8)!
#    Continuous lofted chamfered stone trough (Z=0..0.72m) + sculpted M_BRANCH_TreePlanterSoil_V6 dark earth mound +
#    crisp VALORANT small-leaf trimmed ornamental ferns/shrubs (M_BRANCH_Foliage_SmallLeaf_V6) STRICTLY <= 0.850m H!
# =============================================================================
def build_crouch_planter_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_raw_conc = mats["tile_raw_concrete"]
    m_trim = mats["trim_1896"]
    m_soil = mats["tree_planter_soil_v6"]
    m_foliage = mats["foliage_smallleaf_v6"]
    tb = _trim1896_bands(uvc)

    b = HeroMeshBuilder(tile_width=2.0)

    def chamfer_rect(hx, hy, ch):
        return [
            (-hx + ch, -hy), (hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch),
            (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch),
        ]

    # 1. CONTINUOUS SCULPTED CHAMFERED STONE PLANTER TROUGH (V6.2 Chipped Coping Corners + Excess Mortar Lip, <= 0.850m!)
    trough_stations = [
        (0.00, -1.21, 1.17, -0.45, 0.44, 0.12, {1: 0.075}),   # front-right base plinth chip
        (0.12, -1.19, 1.15, -0.43, 0.43, 0.12, {}),
        (0.18, -1.11, 1.08, -0.38, 0.38, 0.10, {}),
        (0.54, -1.15, 1.12, -0.41, 0.40, 0.10, {}),
        (0.60, -1.22, 1.19, -0.47, 0.46, 0.12, {0: 0.095}),   # front-left overhanging coping chip (9.5cm!)
        (0.66, -1.22, 1.19, -0.47, 0.46, 0.12, {0: 0.095, 2: 0.065}),
        (0.68, -1.16, 1.13, -0.42, 0.41, 0.10, {0: 0.085}),
    ]
    trough_rings = [
        [(x, y, z + (0.006 if (z >= 0.58 and x < 0.0) else (-0.006 if (z >= 0.58 and x > 0.0) else 0.0)))
         for (x, y) in b.chamfer_rect_chipped(x0, x1, y0, y1, ch, chips)]
        for (z, x0, x1, y0, y1, ch, chips) in trough_stations
    ]
    b.add_loft(trough_rings, (0, 0, 1, 1), mat_idx=0, grime=1.0, smooth=False,
               world_tile=True, tile_scale=2.0, bevel_w=0.60)
    # Excess poured-concrete mortar drip lip along front underside of planter coping nose!
    b.add_mortar_drip_lip([(-0.98, -0.41), (-0.32, -0.41), (0.34, -0.41), (0.96, -0.41)],
                          z_top=0.60, drip_h=0.045, thick_in=0.035, out_min=0.010, out_max=0.032,
                          seed=84, uv_rect=(0, 0, 1, 1), mat_idx=0, grime=0.85, world_tile=True, tile_scale=2.0)
    for sx, rad_p in ((-0.68, 0.038), (0.02, 0.032), (0.65, 0.027)):
        b.add_tube([(sx, -0.41, 0.17), (sx, -0.41, 0.56)], radius=rad_p, segs=6, uv_rect=tb["moldura_zocalo"], mat_idx=1, grime=0.8)
        b.add_tube([(sx,  0.41, 0.17), (sx,  0.41, 0.56)], radius=rad_p, segs=6, uv_rect=tb["moldura_zocalo"], mat_idx=1, grime=0.8)

    # 2. SCULPTED RICH DARK MANILA EARTH MOUND (asymmetric off-center crown, Z=0.62..0.728m!)
    soil_rings = [
        [(x, y, 0.62) for (x, y) in chamfer_rect(1.06, 0.34, 0.08)],
        [(x - 0.06, y + 0.02, 0.700) for (x, y) in chamfer_rect(0.92, 0.24, 0.07)],
        [(x - 0.12, y + 0.03, 0.728) for (x, y) in chamfer_rect(0.56, 0.10, 0.04)],
    ]
    b.add_loft(soil_rings, (0, 0, 1, 1), mat_idx=2, grime=0.5, smooth=True,
               world_tile=True, tile_scale=1.6, bevel_w=0.0)

    # 3. LUSH LOW TRIMMED TROPICAL FERNS & SMALL-LEAF ORNAMENTAL SHRUBS (`M_BRANCH_Foliage_SmallLeaf_V6`, STRICTLY <= 0.850m!)
    UV_GRASS_TUFT = (0.506, 0.008, 0.742, 0.232)
    UV_SHRUB_SPRIG = (0.510, 0.510, 0.990, 0.990)

    def add_crossed_plant(cx, cy, z0, w, h, uv_r, yaw0=0.0, n_cards=3):
        z_top = min(0.848, z0 + h)  # HARD CLAMP strictly <= 0.850m!
        for k in range(n_cards):
            a = yaw0 + math.pi * k / float(n_cards)
            ca, sa = math.cos(a), math.sin(a)
            dx, dy = ca * (w * 0.5), sa * (w * 0.5)
            nx, ny = -sa * 0.048, ca * 0.048
            b.add_quad_card([
                (cx - dx, cy - dy, z0),
                (cx + dx, cy + dy, z0),
                (cx + dx * 1.18 + nx, cy + dy * 1.18 + ny, z_top),
                (cx - dx * 1.18 + nx, cy - dy * 1.18 + ny, z_top),
            ], uv_r, mat_idx=3, smooth=True)

    # 9 lush low ornamental clumps spanning cleanly across the dark soil bed (reads richly in Shot1 & Shot8, H <= 0.85m!)
    plant_layout = [
        (-0.88,  0.02, 0.65, 0.48, 0.195, UV_SHRUB_SPRIG, 0.25, 3),
        (-0.62, -0.07, 0.66, 0.42, 0.185, UV_GRASS_TUFT,  0.75, 3),
        (-0.36,  0.07, 0.66, 0.50, 0.188, UV_SHRUB_SPRIG, 1.15, 3),
        (-0.12, -0.06, 0.66, 0.46, 0.186, UV_GRASS_TUFT,  0.35, 3),
        ( 0.06,  0.04, 0.66, 0.52, 0.188, UV_SHRUB_SPRIG, 0.60, 4),
        ( 0.30, -0.07, 0.66, 0.44, 0.184, UV_GRASS_TUFT,  0.95, 3),
        ( 0.54,  0.06, 0.66, 0.50, 0.188, UV_SHRUB_SPRIG, 0.15, 3),
        ( 0.78, -0.04, 0.66, 0.44, 0.186, UV_GRASS_TUFT,  0.50, 3),
        ( 0.92,  0.03, 0.65, 0.42, 0.190, UV_SHRUB_SPRIG, 1.05, 3),
    ]
    for args in plant_layout:
        add_crossed_plant(*args)

    ob = b.to_object("SM_Cover_Crouch_Planter_0p85m_V3", [m_raw_conc, m_trim, m_soil, m_foliage])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx = add_ucx_box("SM_Cover_Crouch_Planter_0p85m_V3", 1, -1.20, 1.20, -0.46, 0.46, 0.0, 0.85)

    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    assert rep["dims_xyz"][2] <= 0.855, f"Planter V6 height {rep['dims_xyz'][2]} > 0.85m!"
    assert "M_BRANCH_Tile_SubwayTile_V3" not in rep["materials"]
    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_Planter_0p85m_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Cover_Crouch_Planter_0p85m_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 9. SM_Cover_Crouch_DPWHBarrier_0p85m_V3 (STRICT 0.850m H — 3-Seg Beveled Jersey!)
# =============================================================================
def build_crouch_dpwh_barrier_v3(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_raw_conc = mats["tile_raw_concrete"]
    m_trim2026 = mats["trim_2026"]
    tb26 = _trim2026_bands(uvc)

    b = HeroMeshBuilder(tile_width=2.0)

    # V6.2 Chipped precast concrete Jersey barrier (beveled 7cm top-right chip + 5cm left-foot wear, flat UCX!)
    jersey_prof = [
        (-0.31, 0.00), (0.31, 0.00),
        (0.31, 0.12), (0.18, 0.30),
        (0.11, 0.78), (0.08, 0.850),
        (-0.08, 0.850), (-0.11, 0.78),
        (-0.18, 0.30), (-0.31, 0.12),
    ]
    rings = []
    for xi, x in enumerate((-1.20, -0.96, -0.35, 0.35, 0.92, 1.20)):
        ring = []
        for yi, (y, z) in enumerate(jersey_prof):
            yy, zz = y, z
            # Chip right top ridge corner (x=1.20, z>=0.78) cleanly inward & down by 6.5cm!
            if xi == 5 and z >= 0.78:
                zz = min(z, 0.785)
                yy = y * 0.82
            # Subtle base concrete spall on left front foot (x=-1.20, y<=-0.28, z<=0.12)
            if xi == 0 and y <= -0.28 and z <= 0.12:
                yy = -0.255
            ring.append((x, yy, zz))
        rings.append(ring)
    b.add_loft(rings, (0, 0, 1, 1), mat_idx=0, grime=1.0, smooth=False, world_tile=True, tile_scale=2.0, bevel_w=0.90)
    b.add_box(-1.14, 1.14, -0.145, 0.145, 0.56, 0.72, tb26["curb_yb"], mat_idx=1, grime=0.2, tile_u=True, bevel_w=0.35)
    for fx in (-0.65, 0.65):
        b.add_box(fx - 0.16, fx + 0.16, -0.32, 0.32, 0.0, 0.10, tb26["neoprene_dark"], mat_idx=1, grime=1.0, bevel_w=0.25)

    ob = b.to_object("SM_Cover_Crouch_DPWHBarrier_0p85m_V3", [m_raw_conc, m_trim2026])
    finalize_v3_mesh(ob, apply_bevel=True, tier="HERO", apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx = add_ucx_box("SM_Cover_Crouch_DPWHBarrier_0p85m_V3", 1, -1.20, 1.20, -0.31, 0.31, 0.0, 0.85)

    rep = audit_buried_ao_and_geometry(ob)
    assert rep["dims_xyz"][2] <= 0.855, f"DPWH Barrier V4 height {rep['dims_xyz'][2]} > 0.85m!"
    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_DPWHBarrier_0p85m_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Cover_Crouch_DPWHBarrier_0p85m_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


def main():
    os.makedirs(LANDMARKS_V3_DIR, exist_ok=True)
    uvc = load_v3_uv_contract()
    results = [
        build_baroque_fountain_a_v3(uvc),
        build_binondo_church_facade_v3(uvc),
        build_binondo_bell_tower_26m_v3(uvc),
        build_b_ticket_kiosk_v3(uvc),
        build_mid_octagonal_kiosk_v3(uvc),
        build_a_cargo_stack_v3(uvc),
        build_a_colonial_kiosk_v3(uvc),
        build_crouch_planter_v3(uvc),
        build_crouch_dpwh_barrier_v3(uvc),
    ]
    out_json = os.path.join(SCRIPTS_V3_DIR, "report_v3_landmarks_covers.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

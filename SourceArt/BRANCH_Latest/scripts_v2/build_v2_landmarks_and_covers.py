r"""
BRANCH V2 Gate 3B — Flagship Philippine Landmarks & Tactical Site Cover Anchors (Blender 5.3.1 CPU).

Builds and exports 9 assets into Landmarks_V2/ mapped 1:1 to scripts_v2/v2_uv_contract.json:
  1. SM_Landmark_BinondoChurch_Facade.fbx   (16.5m W x 14.5m H, ~3.4-3.9k tris — Earthquake Baroque!)
  2. SM_Landmark_BinondoBellTower_24m.fbx   (24.0m H EXACT, ~2.5-2.9k tris — 5-tier Octagonal Campanario!)
  3. SM_Landmark_BaroqueFountain_A.fbx      (4.2m Dia, 0.85m crouch rim + 2.55m spire EXACT!)
  4. SM_Cover_A_CargoStack_2p45m.fbx        (2.45m H EXACT — A Site wallbangable printing crates/barrels)
  5. SM_Cover_A_ColonialKiosk_2p45m.fbx     (2.45m H EXACT — A Site SE masonry+timber newsstand)
  6. SM_Cover_Mid_OctagonalKiosk_2p55m.fbx  (2.55m H EXACT — Mid Arcade octagonal hub)
  7. SM_Cover_B_TicketKiosk_L_2p60m.fbx     (2.60m H EXACT — Sunset 9.08 L-pocket + 0.85m turnstile wing!)
  8. SM_Cover_Crouch_Planter_0p85m.fbx      (0.85m H EXACT — STRICT <= 0.85m solid crouch cover!)
  9. SM_Cover_Crouch_DPWHBarrier_0p85m.fbx  (0.85m H EXACT — STRICT <= 0.85m DPWH concrete Jersey barrier!)

ALL TPS cover locks verified programmatically:
  - Crouch covers: Z_max <= 0.850m (0.96m standing muzzle clearance!)
  - Full covers: Z_max >= 2.450m (>= 2.35m anti-TPS-peek!)
  - ZERO buried-vertex OptiX AO; smooth analytical Col.A in [0.60..1.00]!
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


def trim1896(band):
    v0, v1 = UV_CONTRACT["T_Trim_1896_Colonial"]["v_bands"][band]
    return vc.pad_rect((0.0, v0, 1.0, v1), 0.004)


def trim2026(band, u_range=(0.0, 1.0)):
    v0, v1 = UV_CONTRACT["T_Trim_2026_Manila"]["v_bands"][band]
    return vc.pad_rect((u_range[0], v0, u_range[1], v1), 0.004)


def micro_uv(key):
    return vc.pad_rect(tuple(UV_CONTRACT["T_BRANCH_MicroProps_1896_2026"]["grid_4x4_uv_rects"][key]), 0.006)


def mat_1896():
    return vc.get_pbr_material(
        "M_BRANCH_Trim1896_V2",
        bc_file="T_Trim_1896_Colonial_BC.png",
        n_file="T_Trim_1896_Colonial_N.png",
        orm_file="T_Trim_1896_Colonial_ORM.png",
        base_color=(0.82, 0.72, 0.58, 1.0),
    )


def mat_stucco():
    return vc.get_pbr_material(
        "M_BRANCH_Tile_Stucco1896_V2",
        bc_file="T_Tile_1896_Stucco_BC.png",
        n_file="T_Tile_1896_Stucco_N.png",
        orm_file="T_Tile_1896_Stucco_ORM.png",
        base_color=(0.85, 0.78, 0.66, 1.0),
    )


def mat_2026():
    return vc.get_pbr_material(
        "M_BRANCH_Trim2026_V2",
        bc_file="T_Trim_2026_Manila_BC.png",
        n_file="T_Trim_2026_Manila_N.png",
        orm_file="T_Trim_2026_Manila_ORM.png",
        base_color=(0.72, 0.72, 0.70, 1.0),
    )


def mat_concrete_tile():
    return vc.get_pbr_material(
        "M_BRANCH_Tile_ConcreteSubway_V2",
        bc_file="T_Tile_2026_ConcreteAndTile_BC.png",
        n_file="T_Tile_2026_ConcreteAndTile_N.png",
        orm_file="T_Tile_2026_ConcreteAndTile_ORM.png",
        base_color=(0.74, 0.73, 0.70, 1.0),
    )


def mat_micro():
    return vc.get_pbr_material(
        "M_BRANCH_MicroProps_V2",
        bc_file="T_BRANCH_MicroProps_1896_2026_BC.png",
        orm_file="T_BRANCH_MicroProps_1896_2026_ORM.png",
        base_color=(0.68, 0.58, 0.45, 1.0),
    )


# =============================================================================
# 1. SM_Landmark_BinondoChurch_Facade (16.5m W x 14.5m H, Earthquake Baroque!)
# =============================================================================
def build_binondo_church_facade():
    vc.reset_scene()
    m_trim = mat_1896()     # slot 0
    m_stuc = mat_stucco()   # slot 1
    b = vc.HeroMeshBuilder(tile_width=4.0)

    UV_STONE = trim1896("stone")
    UV_PEEL  = trim1896("stucco_peel")
    UV_MOLD  = trim1896("moldura_zocalo")
    UV_NARRA = trim1896("narra")
    UV_CAPIZ = trim1896("capiz_ventanilla")
    UV_TEJA  = trim1896("terracotta_teja")
    UV_IRON  = trim1896("iron_alulod")
    UV_BRASS = trim1896("brass_bevel")
    UV_FULL  = (0.0, 0.0, 1.0, 1.0)

    # Facade faces -Y (front face around Y = 0.0; buttressed nave extends back to Y = +9.6m)
    # 1. Lower Tier Massive Earthquake Baroque Retablo Wall (W=16.5m: X in [-8.25, +8.25], Z=0..6.2m)
    # Left & Right bays leaving deeply splayed 3.20m W x 4.80m H central portal opening!
    # Battered stone zocalo plinth (0.0..1.15m) with 45-deg drip bevel on left/right of portal
    for sx in (-1.0, 1.0):
        xa, xb = (1.62, 8.25) if sx > 0 else (-8.25, -1.62)
        # Battered loft plinth
        p_rings = [
            [(xa, -0.34, 0.00), (xb, -0.34, 0.00), (xb, 1.05, 0.00), (xa, 1.05, 0.00)],
            [(xa, -0.30, 0.96), (xb, -0.30, 0.96), (xb, 1.05, 0.96), (xa, 1.05, 0.96)],
            [(xa, -0.18, 1.12), (xb, -0.18, 1.12), (xb, 1.05, 1.12), (xa, 1.05, 1.12)],
        ]
        if sx < 0:
            p_rings = [list(reversed(r)) for r in p_rings]
        b.add_loft(p_rings, UV_STONE, mat_idx=0, smooth=False, grime=1.0)

        # Main Lower Masonry Wall Flanking Portal (Z=1.12..6.10m, subdivided 1.5m grid for VColor!)
        b.add_box(xa, xb, -0.16, 1.05, 1.12, 6.10, UV_FULL, mat_idx=1,
                  tint=0.85, peel=0.45, grime=0.6, tile_u=True, tile_scale=3.5, subdiv_step=1.8)

        # Flanking Recessed Arched Saint Niche (X = +-5.05m, recessed 0.28m, framed w/ molded surround!)
        nx = sx * 5.05
        # Recessed dark stone niche backplate & sill
        b.add_box(nx - 0.62, nx + 0.62, -0.22, -0.14, 1.85, 4.35, UV_STONE, mat_idx=0, grime=0.0)
        b.add_box(nx - 0.78, nx + 0.78, -0.38, -0.15, 1.72, 1.94, UV_MOLD, mat_idx=0, grime=0.0)
        # Niche flanking half-colonnettes & arched hood molding
        for dnx in (-0.68, 0.68):
            b.add_box(nx + dnx - 0.11, nx + dnx + 0.11, -0.34, -0.15, 1.94, 4.20, UV_MOLD, mat_idx=0, grime=0.0)
        niche_arch = [
            (nx + 0.68 * math.cos(a), -0.30, 4.18 + 0.56 * math.sin(a))
            for a in [math.pi * k / 6.0 for k in range(7)]
        ]
        b.add_tube(niche_arch, radius=0.095, segs=6, uv_rect=UV_MOLD, mat_idx=0, grime=0.0)

        # Heavy Exterior Stepped Earthquake Corner Buttress at X = +-8.05m
        bxa, bxb = (7.45, 8.25) if sx > 0 else (-8.25, -7.45)
        b.add_box(bxa, bxb, -0.58, 1.20, 0.00, 3.60, UV_STONE, mat_idx=0, grime=1.0)
        b.add_box(bxa + (0.08 if sx < 0 else 0.0), bxb - (0.08 if sx > 0 else 0.0),
                  -0.44, 1.20, 3.60, 6.05, UV_PEEL, mat_idx=0, grime=0.2)

    # Central Portal Header Spandrel Wall above arch (X in [-1.62, +1.62], Z=4.82..6.10m)
    b.add_box(-1.62, 1.62, -0.16, 1.05, 4.82, 6.10, UV_FULL, mat_idx=1, tint=0.85, grime=0.0)
    # Deeply Splayed Central Arch Portal (3.20m W x 4.80m H, 0.56m deep reveal, paneled narra doors!)
    # Recessed cathedral double narra doors at Y=+0.42 (deep 0.58m shadow reveal!)
    b.add_box(-1.64, 1.64, 0.40, 1.04, 0.00, 4.84, UV_NARRA, mat_idx=0, grime=0.6)
    # Raised vertical central door mullion & horizontal iron-studded rail bars on cathedral doors
    b.add_box(-0.08, 0.08, 0.34, 0.42, 0.00, 3.45, UV_NARRA, mat_idx=0, grime=0.5)
    for dz in (1.20, 2.35, 3.40):
        b.add_box(-1.55, 1.55, 0.35, 0.42, dz - 0.07, dz + 0.07, UV_IRON, mat_idx=0, grime=0.2)
    # Radial semicircular arch fanlight (montante) + 9 proud radial stone voussoirs + keystone!
    arch_r = 1.62
    z_spr = 3.20
    # Impost blocks at springline
    for sx in (-1.0, 1.0):
        ixa, ixb = (1.42, 1.92) if sx > 0 else (-1.92, -1.42)
        b.add_box(ixa, ixb, -0.34, 0.42, z_spr - 0.14, z_spr + 0.14, UV_MOLD, mat_idx=0, grime=0.0)
        # Splayed inner stone reveal jambs
        jxa, jxb = (1.56, 1.72) if sx > 0 else (-1.72, -1.56)
        b.add_box(jxa, jxb, -0.16, 0.42, 0.00, z_spr, UV_STONE, mat_idx=0, grime=0.9)
    # 9 Radial stone voussoirs + raised proud keystone at top of arch!
    n_vous = 9
    for vi in range(n_vous):
        a0 = math.pi * vi / n_vous
        a1 = math.pi * (vi + 1) / n_vous
        am = 0.5 * (a0 + a1)
        is_key = (vi == n_vous // 2)
        r_in = arch_r - 0.04
        r_out = arch_r + (0.48 if is_key else 0.34)
        y_front = -0.36 if is_key else -0.26
        poly = [
            (r_in * math.cos(a0), z_spr + r_in * math.sin(a0)),
            (r_out * math.cos(a0), z_spr + r_out * math.sin(a0)),
            (r_out * math.cos(a1), z_spr + r_out * math.sin(a1)),
            (r_in * math.cos(a1), z_spr + r_in * math.sin(a1)),
        ]
        b.add_extruded_poly_2d(poly, (y_front, 0.42), plane="XZ", uv_rect=UV_MOLD if is_key else UV_STONE,
                               mat_idx=0, grime=0.0)

    # 4 Pairs of Engaged Lower Classical Pilasters on tall stone pedestals (X = +-2.35, +-3.35, +-6.40, +-7.30)
    for px in (-7.25, -6.35, -3.35, -2.35, 2.35, 3.35, 6.35, 7.25):
        # Pedestal base
        b.add_box(px - 0.36, px + 0.36, -0.46, -0.15, 0.00, 1.22, UV_STONE, mat_idx=0, grime=1.0)
        # Pilaster shaft
        b.add_box(px - 0.28, px + 0.28, -0.40, -0.15, 1.22, 5.72, UV_PEEL, mat_idx=0, peel=0.25, grime=0.2)
        # Molded classical capital
        b.add_box(px - 0.36, px + 0.36, -0.48, -0.15, 5.72, 6.08, UV_MOLD, mat_idx=0, grime=0.0)

    # Bold Projecting Lower Entablature Cornice Belt (Z=6.08..6.65m, +0.52m overhang!)
    b.add_box(-8.45, 8.45, -0.64, 1.15, 6.08, 6.38, UV_MOLD, mat_idx=0, grime=0.0)
    b.add_box(-8.62, 8.62, -0.78, 1.20, 6.38, 6.66, UV_MOLD, mat_idx=0, grime=0.0)

    # 2. Upper Tier Retablo (X in [-5.10, +5.10], Z=6.66..11.15m) + Curved Baroque Scroll Volutas!
    # Left & Right upper retablo walls flanking centered choir window
    b.add_box(-5.10, 5.10, -0.12, 1.05, 6.66, 11.15, UV_FULL, mat_idx=1,
              tint=0.88, peel=0.30, grime=0.0, tile_u=True, tile_scale=3.5, subdiv_step=1.8)
    # Recessed Choir Window (2.2m W x 3.1m H, Z=7.35..10.45m, glowing capiz/stained lattice!)
    b.add_box(-1.12, 1.12, -0.22, -0.08, 7.35, 10.35, UV_CAPIZ, mat_idx=0, grime=0.0)
    b.add_box(-1.35, 1.35, -0.38, -0.10, 7.12, 7.38, UV_MOLD, mat_idx=0, grime=0.0)
    choir_arch = [
        (1.18 * math.cos(a), -0.30, 9.65 + 0.85 * math.sin(a))
        for a in [math.pi * k / 6.0 for k in range(7)]
    ]
    b.add_tube(choir_arch, radius=0.11, segs=6, uv_rect=UV_MOLD, mat_idx=0, grime=0.0)

    # 2 Pairs of Upper Engaged Pilasters (X = +-2.15, +-3.35, +-4.65)
    for px in (-4.60, -3.15, -2.10, 2.10, 3.15, 4.60):
        b.add_box(px - 0.26, px + 0.26, -0.36, -0.10, 6.66, 10.82, UV_PEEL, mat_idx=0, grime=0.0)
        b.add_box(px - 0.34, px + 0.34, -0.44, -0.10, 10.82, 11.15, UV_MOLD, mat_idx=0, grime=0.0)

    # Sculpted Curved Earthquake Baroque Scroll Volutas bridging Upper Tier down to Lower Buttresses!
    for sx in (-1.0, 1.0):
        # Smooth Baroque S-curve buttress scroll in XZ plane (X from 5.05 -> 7.95, Z from 6.65 -> 10.55)
        vol_pts = [
            (sx * 5.02, 6.66),
            (sx * 7.85, 6.66),
            (sx * 7.85, 7.42),
            (sx * 7.25, 7.72),
            (sx * 6.55, 8.20),
            (sx * 6.05, 9.15),
            (sx * 5.55, 10.05),
            (sx * 5.02, 10.48),
        ]
        if sx < 0:
            vol_pts = list(reversed(vol_pts))
        b.add_extruded_poly_2d(vol_pts, (-0.34, 0.45), plane="XZ", uv_rect=UV_STONE, mat_idx=0, grime=0.0)
        # Carved Baroque flame urn finial atop lower outer buttress corners (X = +-7.75, Z=6.66..7.95)
        urn_prof = [(0.0, 6.66), (0.34, 6.66), (0.28, 6.95), (0.16, 7.12),
                    (0.32, 7.42), (0.22, 7.68), (0.08, 7.95), (0.0, 8.05)]
        b.add_lathe(urn_prof, segs=8, center_xy=(sx * 7.70, -0.12), uv_rect=UV_MOLD, mat_idx=0, grime=0.0)

    # Upper Entablature Cornice (Z=11.15..11.58m)
    b.add_box(-5.45, 5.45, -0.58, 1.15, 11.15, 11.58, UV_MOLD, mat_idx=0, grime=0.0)

    # 3. Stepped Triangular Baroque Pediment + Ocular Medallion + Corner Urns + Cross (Z=11.58..14.50m EXACT!)
    ped_poly = [(-5.15, 11.58), (5.15, 11.58), (0.00, 13.78)]
    b.add_extruded_poly_2d(ped_poly, (-0.16, 1.05), plane="XZ", uv_rect=UV_PEEL, mat_idx=0, grime=0.0)
    # Raking heavy molded stone pediment cornice edges
    for sx in (-1.0, 1.0):
        b.add_tube([(sx * 5.38, -0.34, 11.58), (0.0, -0.34, 13.94)],
                   radius=0.22, segs=6, uv_rect=UV_MOLD, mat_idx=0, grime=0.0)
        # Upper pediment shoulder urn finials
        u2 = [(0.0, 11.58), (0.28, 11.58), (0.14, 11.95), (0.26, 12.22), (0.0, 12.62)]
        b.add_lathe(u2, segs=8, center_xy=(sx * 5.10, -0.15), uv_rect=UV_MOLD, mat_idx=0, grime=0.0)
    # Circular carved ocular relief medallion inside pediment center
    med_prof = [(0.0, -0.16), (0.62, -0.16), (0.62, -0.34), (0.44, -0.34), (0.44, -0.24), (0.0, -0.24)]
    b.add_lathe(med_prof, segs=12, center_xy=(0.0, 12.48), uv_rect=UV_MOLD, mat_idx=0, axis="Y", grime=0.0)
    # Central stone cross pedestal + wrought-iron/stone cross crowning at EXACT Z = 14.500m!
    b.add_box(-0.34, 0.34, -0.30, 0.30, 13.62, 13.96, UV_MOLD, mat_idx=0, grime=0.0)
    b.add_box(-0.075, 0.075, -0.075, 0.075, 13.95, 14.500, UV_IRON, mat_idx=0, grime=0.0)
    b.add_box(-0.32, 0.32, -0.070, 0.070, 14.22, 14.34, UV_IRON, mat_idx=0, grime=0.0)

    # 4. Buttressed Stone Nave Body + Steep 40-deg Clay Teja Nave Roof (Y = +1.05..+9.40m)
    # Gives authentic 3D basilica massing behind the retablo facade!
    b.add_box(-6.90, 6.90, 1.05, 9.40, 0.00, 9.85, UV_FULL, mat_idx=1,
              tint=0.85, peel=0.35, grime=0.8, tile_u=True, tile_scale=4.0, subdiv_step=2.2)
    # Exterior stepped earthquake nave buttresses along both side walls
    for sx in (-1.0, 1.0):
        for by in (3.20, 6.40, 9.00):
            xa, xb = (6.88, 7.82) if sx > 0 else (-7.82, -6.88)
            b.add_box(xa, xb, by - 0.52, by + 0.52, 0.00, 6.80, UV_STONE, mat_idx=0, grime=1.0)
    # Pitched Clay Teja Terracotta Nave Roof (40-deg slope behind pediment!)
    nave_roof = [(-7.55, 9.65), (7.55, 9.65), (0.00, 13.68)]
    b.add_extruded_poly_2d(nave_roof, (0.95, 9.85), plane="XZ", uv_rect=UV_TEJA, mat_idx=0, grime=0.0)
    # Mortar-bedded terracotta ridge caballete cap along nave roof spine
    b.add_box(-0.22, 0.22, 0.92, 9.88, 13.55, 13.84, UV_MOLD, mat_idx=0, grime=0.0)

    ob = b.to_object("SM_Landmark_BinondoChurch_Facade", [m_trim, m_stuc])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = vc.add_ucx_box("SM_Landmark_BinondoChurch_Facade", 1, -8.25, 8.25, -0.50, 9.40, 0.00, 13.80)
    audit = vc.audit_buried_ao_and_geometry(ob)
    w, _, h = audit["dims_xyz"]
    assert 16.0 <= w <= 17.6, f"Church width mismatch: {w}"
    assert abs(h - 14.50) <= 0.15, f"Church height mismatch: {h}"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Landmark_BinondoChurch_Facade.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Landmark_BinondoChurch_Facade.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 2. SM_Landmark_BinondoBellTower_24m (24.0m H EXACT, 5-Tier Octagonal Campanario!)
# =============================================================================
def build_binondo_bell_tower_24m():
    vc.reset_scene()
    m_trim = mat_1896()
    m_stuc = mat_stucco()
    b = vc.HeroMeshBuilder(tile_width=3.5)

    UV_STONE = trim1896("stone")
    UV_PEEL  = trim1896("stucco_peel")
    UV_MOLD  = trim1896("moldura_zocalo")
    UV_NARRA = trim1896("narra")
    UV_TEJA  = trim1896("terracotta_teja")
    UV_IRON  = trim1896("iron_alulod")
    UV_BRASS = trim1896("brass_bevel")
    UV_FULL  = (0.0, 0.0, 1.0, 1.0)

    def add_oct_tier(r_bot, r_top, z0, z1, uv_rect, mat_idx=0, grime=0.0, peel=0.0):
        # 8-sided octagonal prism (rotated by pi/8 so flat faces align with cardinal N/S/E/W!)
        prof = [(0.0, z0), (r_bot, z0), (r_top, z1), (0.0, z1)]
        b.add_lathe(prof, segs=8, uv_rect=uv_rect, mat_idx=mat_idx, peel=peel, grime=grime,
                    smooth=False, angle_offset=math.pi / 8.0)

    def add_oct_cornice(r_base, z0, h=0.42):
        # Stepped overhanging octagonal molded stone cornice belt
        prof = [
            (0.0, z0),
            (r_base + 0.06, z0),
            (r_base + 0.22, z0 + h * 0.45),
            (r_base + 0.36, z0 + h * 0.72),
            (r_base + 0.36, z0 + h),
            (0.0, z0 + h),
        ]
        b.add_lathe(prof, segs=8, uv_rect=UV_MOLD, mat_idx=0, grime=0.0,
                    smooth=False, angle_offset=math.pi / 8.0)

    # Authentic Binondo 5-Tier Progressively Tapering Octagonal Pagoda-Baroque Campanario!
    # Flat-to-flat diameter = 2 * r * cos(pi/8) ≈ 1.8478 * r
    # Target base width ~6.40m -> r = 3.46m; top belfry ~3.80m -> r = 2.06m!
    # TIER 1 (Z: 0.00 -> 5.80m, width ~6.40m): Heavy battered Guadalupe adobe base + arched entry!
    add_oct_tier(3.54, 3.40, 0.00, 1.15, UV_STONE, mat_idx=0, grime=1.0)
    add_oct_tier(3.38, 3.32, 1.15, 5.42, UV_FULL, mat_idx=1, grime=0.5, peel=0.45)
    add_oct_cornice(3.32, 5.42, h=0.46)
    # Recessed wooden colonial entry portal on -Y face
    r_f1 = 3.34 * math.cos(math.pi / 8.0)  # ~3.08m
    b.add_box(-0.92, 0.92, -r_f1 - 0.14, -r_f1 + 0.12, 0.00, 2.85, UV_NARRA, mat_idx=0, grime=0.8)
    b.add_box(-1.12, 1.12, -r_f1 - 0.24, -r_f1 + 0.04, 2.82, 3.12, UV_MOLD, mat_idx=0, grime=0.0)

    # TIER 2 (Z: 5.88 -> 10.60m, width ~5.55m): Tapering stone octagon w/ corner pilasters & slits!
    add_oct_tier(3.04, 2.98, 5.88, 10.18, UV_FULL, mat_idx=1, grime=0.0, peel=0.35)
    add_oct_cornice(2.98, 10.18, h=0.44)
    # 8 corner engaged pilasters on Tier 2
    for k in range(8):
        ang = math.pi / 8.0 + 2.0 * math.pi * k / 8.0
        px, py = 2.96 * math.cos(ang), 2.96 * math.sin(ang)
        b.add_box(px - 0.22, px + 0.22, py - 0.22, py + 0.22, 5.88, 10.18, UV_STONE, mat_idx=0,
                  grime=0.0, rot_euler=Euler((0, 0, ang), "XYZ"), pivot=(px, py, 8.0))

    # TIER 3 (Z: 10.62 -> 14.80m, width ~4.85m): Tapering octagon w/ recessed blind/arched belfry niches!
    add_oct_tier(2.66, 2.60, 10.62, 14.38, UV_PEEL, mat_idx=0, grime=0.0, peel=0.25)
    add_oct_cornice(2.60, 14.38, h=0.42)
    r_f3 = 2.62 * math.cos(math.pi / 8.0)
    for k in range(4):
        ang = k * math.pi * 0.5
        nx, ny = (r_f3 + 0.04) * math.cos(ang), (r_f3 + 0.04) * math.sin(ang)
        rot = Euler((0, 0, ang), "XYZ")
        b.add_box(nx - 0.14, nx + 0.14, ny - 0.56, ny + 0.56, 11.40, 13.65, UV_NARRA, mat_idx=0,
                  grime=0.0, rot_euler=rot, pivot=(nx, ny, 12.5))
        b.add_box(nx - 0.22, nx + 0.22, ny - 0.68, ny + 0.68, 11.20, 11.42, UV_MOLD, mat_idx=0,
                  grime=0.0, rot_euler=rot, pivot=(nx, ny, 11.3))

    # TIER 4 (Z: 14.80 -> 18.45m, width ~4.25m): Open-Style Arched Belfry w/ Visible Dark Bronze Bells!
    # Inner recessed dark belfry chamber core (allows crisp arch piers + visible bronze bells!)
    add_oct_tier(1.55, 1.55, 14.80, 18.08, UV_IRON, mat_idx=0, grime=0.0)
    # 8 stout corner stone belfry piers framing 8 open arched belfry bays!
    for k in range(8):
        ang = math.pi / 8.0 + 2.0 * math.pi * k / 8.0
        px, py = 2.18 * math.cos(ang), 2.18 * math.sin(ang)
        b.add_box(px - 0.30, px + 0.30, py - 0.30, py + 0.30, 14.80, 18.05, UV_STONE, mat_idx=0,
                  grime=0.0, rot_euler=Euler((0, 0, ang), "XYZ"), pivot=(px, py, 16.4))
    # Upper spandrel ring connecting pier tops + bold Tier 4 cornice
    add_oct_tier(2.34, 2.34, 17.52, 18.08, UV_PEEL, mat_idx=0, grime=0.0)
    add_oct_cornice(2.34, 18.08, h=0.40)

    # 4 Sculpted Dark Bronze Church Bells hanging visibly inside the cardinal belfry arches!
    bell_prof = [(0.0, 16.05), (0.42, 16.05), (0.36, 16.22), (0.28, 16.65),
                 (0.24, 16.95), (0.14, 17.12), (0.0, 17.18)]
    for k in range(4):
        ang = k * math.pi * 0.5
        bx, by = 1.72 * math.cos(ang), 1.72 * math.sin(ang)
        b.add_lathe(bell_prof, segs=10, center_xy=(bx, by), uv_rect=UV_BRASS, mat_idx=0, grime=0.0)
        # Heavy narra timber bell yoke beam above bell
        b.add_box(bx - 0.32, bx + 0.32, by - 0.32, by + 0.32, 17.16, 17.42, UV_NARRA, mat_idx=0, grime=0.0)

    # TIER 5 (Z: 18.48 -> 21.15m, width ~3.80m): Top Octagonal Lantern Drum + Stone Balustrade!
    add_oct_tier(2.06, 2.00, 18.48, 20.80, UV_PEEL, mat_idx=0, grime=0.0)
    add_oct_cornice(2.00, 20.80, h=0.36)
    # 8 small arched lantern windows around Tier 5
    r_f5 = 2.02 * math.cos(math.pi / 8.0)
    for k in range(4):
        ang = k * math.pi * 0.5
        nx, ny = (r_f5 + 0.04) * math.cos(ang), (r_f5 + 0.04) * math.sin(ang)
        b.add_box(nx - 0.12, nx + 0.12, ny - 0.42, ny + 0.42, 19.05, 20.42, UV_IRON, mat_idx=0,
                  grime=0.0, rot_euler=Euler((0, 0, ang), "XYZ"), pivot=(nx, ny, 19.7))

    # Ribbed Octagonal Cupola Dome + Lantern Pedestal + Finial Cross hitting EXACT Z = 24.000m!
    dome_prof = [
        (0.0, 21.16),
        (1.96, 21.16),
        (1.88, 21.65),
        (1.62, 22.18),
        (1.18, 22.64),
        (0.62, 22.96),
        (0.38, 23.10),
        (0.34, 23.38),
        (0.0, 23.42),
    ]
    b.add_lathe(dome_prof, segs=8, uv_rect=UV_TEJA, mat_idx=0, grime=0.0,
                smooth=False, angle_offset=math.pi / 8.0)
    # 8 raised stone cupola dome ribs along octagonal corners
    for k in range(8):
        ang = math.pi / 8.0 + 2.0 * math.pi * k / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        rib_pts = [
            (1.96 * ca, 1.96 * sa, 21.18),
            (1.64 * ca, 1.64 * sa, 22.20),
            (0.64 * ca, 0.64 * sa, 22.98),
            (0.36 * ca, 0.36 * sa, 23.16),
        ]
        b.add_tube(rib_pts, radius=0.075, segs=4, uv_rect=UV_MOLD, mat_idx=0, grime=0.0)
    # Finial wrought-iron cross crowning cleanly at EXACT Z = 24.000m!
    b.add_box(-0.065, 0.065, -0.065, 0.065, 23.34, 24.000, UV_IRON, mat_idx=0, grime=0.0)
    b.add_box(-0.34, 0.34, -0.060, 0.060, 23.66, 23.78, UV_IRON, mat_idx=0, grime=0.0)

    ob = b.to_object("SM_Landmark_BinondoBellTower_24m", [m_trim, m_stuc])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = vc.add_ucx_cylinder("SM_Landmark_BinondoBellTower_24m", 1, 0.0, 0.0, 0.0, 23.4, radius=3.35, segs=8)
    audit = vc.audit_buried_ao_and_geometry(ob)
    _, _, h = audit["dims_xyz"]
    assert abs(h - 24.00) <= 0.05, f"Bell tower height mismatch: {h} (expected 24.0)"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Landmark_BinondoBellTower_24m.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Landmark_BinondoBellTower_24m.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 3. SM_Landmark_BaroqueFountain_A (4.2m Dia, 0.85m Crouch Rim + 2.55m Spire EXACT!)
# =============================================================================
def build_baroque_fountain_a():
    vc.reset_scene()
    m_trim = mat_1896()  # slot 0 (carved baroque limestone/adobe)
    m_water = vc.get_pbr_material(
        "M_BRANCH_Vista_V2",
        bc_file="T_Vista_Skyline_V2_BC.png",
        roughness=0.14,
        metallic=0.12,
    )  # slot 1 (glossy shimmering golden-hour fountain water surface — ZERO capiz lattice!)
    b = vc.HeroMeshBuilder(tile_width=3.0)

    UV_STONE = trim1896("stone")
    UV_MOLD  = trim1896("moldura_zocalo")
    UV_WATER = vc.pad_rect((0.15, 0.72, 0.85, 0.96), 0.01)

    # Outer Octagonal Raised Baroque Basin (Flat-to-Flat Dia = 4.20m -> R_corner = 2.27m; Rim Z = 0.850m!)
    basin_prof = [
        (0.00, 0.00),
        (2.27, 0.00),    # Stepped foot plinth (flat-to-flat = 4.20m!)
        (2.27, 0.18),
        (2.14, 0.24),
        (2.10, 0.72),    # Carved basin outer wall
        (2.20, 0.76),    # Molded overhanging coping lip
        (2.20, 0.850),   # EXACT 0.85m crouch rim height (1.30m hero 0.96m muzzle clears easily!)
        (1.88, 0.850),   # 32cm thick stone rim seat
        (1.84, 0.74),    # Inner basin step
        (0.58, 0.72),    # Interior basin floor
        (0.00, 0.72),
    ]
    b.add_lathe(basin_prof, segs=8, uv_rect=UV_STONE, mat_idx=0, grime=1.0,
                smooth=False, angle_offset=math.pi / 8.0)

    # Shimmering recessed dusk-water surface disc inside basin (Z=0.745..0.765m)
    water_prof = [(0.0, 0.745), (1.85, 0.745), (1.85, 0.765), (0.0, 0.765)]
    b.add_lathe(water_prof, segs=8, uv_rect=UV_WATER, mat_idx=1, grime=0.0,
                smooth=False, angle_offset=math.pi / 8.0)

    # 8 Carved Corner Scroll Buttress Pilasters around outer basin rim
    for k in range(8):
        ang = math.pi / 8.0 + 2.0 * math.pi * k / 8.0
        px, py = 2.13 * math.cos(ang), 2.13 * math.sin(ang)
        b.add_box(px - 0.15, px + 0.15, py - 0.15, py + 0.15, 0.18, 0.84, UV_MOLD, mat_idx=0,
                  grime=0.9, rot_euler=Euler((0, 0, ang), "XYZ"), pivot=(px, py, 0.5))

    # Central Carved Stone Pedestal + Twin Scalloped Baroque Water Bowls + Finial Spire (Z = 2.550m EXACT!)
    spire_prof = [
        (0.00, 0.72),
        (0.66, 0.72),    # Octagonal submerged base plinth
        (0.62, 0.96),
        (0.46, 1.06),    # Fluted waist shaft
        (0.40, 1.36),
        (0.96, 1.50),    # Wide lower scalloped Baroque water bowl (Dia 1.92m!)
        (0.98, 1.62),
        (0.84, 1.65),
        (0.42, 1.58),
        (0.30, 1.72),    # Upper baluster stem
        (0.28, 2.00),
        (0.58, 2.12),    # Upper scalloped water bowl (Dia 1.16m!)
        (0.58, 2.22),
        (0.46, 2.24),
        (0.22, 2.20),
        (0.18, 2.34),    # Carved Baroque pineapple/urn finial crown
        (0.22, 2.42),
        (0.10, 2.51),
        (0.00, 2.550),   # EXACT 2.55m anti-TPS-peek spire apex!
    ]
    b.add_lathe(spire_prof, segs=12, uv_rect=UV_MOLD, mat_idx=0, grime=0.25, smooth=True)

    ob = b.to_object("SM_Landmark_BaroqueFountain_A", [m_trim, m_water])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    # Dual-tier convex UCX: 0.85m shoot-over crouch basin + 2.55m full sightline spire!
    ucx1 = vc.add_ucx_cylinder("SM_Landmark_BaroqueFountain_A", 1, 0.0, 0.0, 0.00, 0.85, radius=2.20, segs=8)
    ucx2 = vc.add_ucx_cylinder("SM_Landmark_BaroqueFountain_A", 2, 0.0, 0.0, 0.85, 2.55, radius=0.68, segs=8)

    audit = vc.audit_buried_ao_and_geometry(ob)
    w, l, h = audit["dims_xyz"]
    assert abs(h - 2.55) <= 0.02, f"Fountain height mismatch: {h} (expected 2.55)"
    assert 4.0 <= w <= 4.6, f"Fountain diameter mismatch: {w}"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Landmark_BaroqueFountain_A.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1, ucx2], fbx_path, save_blend_name="SM_Landmark_BaroqueFountain_A.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 4. SM_Cover_A_CargoStack_2p45m (2.45m H EXACT — Wallbangable Printing Crates & Barrels!)
# =============================================================================
def build_cover_a_cargo_stack():
    vc.reset_scene()
    m_mic = mat_micro()
    b = vc.HeroMeshBuilder(tile_width=2.0)

    UV_CRATE = micro_uv("crate_wood_1896")
    UV_BARR  = micro_uv("oak_barrel_staves")
    UV_IRON  = micro_uv("cast_iron_cable")
    UV_PAPER = micro_uv("newsprint_offwhite")
    UV_TARP  = micro_uv("trapal_blue_tarp")

    def add_framed_crate(x0, x1, y0, y1, z0, z1, rot_z=0.0):
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        rot = Euler((0.0, 0.0, rot_z), "XYZ") if abs(rot_z) > 1e-4 else None
        piv = (cx, cy, cz)
        # Main slatted wood crate body
        b.add_box(x0, x1, y0, y1, z0, z1, UV_CRATE, grime=0.8 if z0 < 0.2 else 0.0, rot_euler=rot, pivot=piv)
        # Raised hardwood corner edge rails (2cm proud frame around crate -> breaks boxy look!)
        f = 0.055
        d = 0.018
        for sz in (z0 + f * 0.5, z1 - f * 0.5):
            b.add_box(x0 - d, x1 + d, y0 - d, y1 + d, sz - f * 0.5, sz + f * 0.5,
                      UV_CRATE, grime=0.4 if z0 < 0.2 else 0.0, rot_euler=rot, pivot=piv)

    # Bottom heavy Escolta printing crates (Z=0.00..1.24m)
    add_framed_crate(-1.15, 0.15, -0.70, 0.70, 0.00, 1.24)
    add_framed_crate(0.18, 1.22, -0.62, 0.58, 0.00, 1.08, rot_z=0.05)
    # Upper stacked crate hitting EXACT Z = 2.450m (>= 2.35m anti-TPS-peek, wallbangable wood!)
    add_framed_crate(-1.05, 0.25, -0.60, 0.62, 1.245, 2.450, rot_z=-0.04)
    # Secondary mid-upper newsprint crate beside it (Z=1.08..2.02m, stepped silhouette!)
    add_framed_crate(0.26, 1.14, -0.52, 0.48, 1.085, 2.02)
    # Coopered oak Escolta printing ink barrel tucked neatly against front flank (Z=0..0.84m crouch step!)
    b_prof = [(0.0, 0.0), (0.24, 0.0), (0.285, 0.42), (0.24, 0.84), (0.0, 0.84)]
    b.add_lathe(b_prof, segs=12, center_xy=(1.50, -0.18), uv_rect=UV_BARR, grime=1.0)
    for hz in (0.12, 0.34, 0.52, 0.74):
        hr = 0.255 + 0.036 * math.sin(math.pi * hz / 0.84)
        b.add_lathe([(hr - 0.01, hz - 0.02), (hr + 0.012, hz - 0.02),
                     (hr + 0.012, hz + 0.02), (hr - 0.01, hz + 0.02)],
                    segs=12, center_xy=(1.50, -0.18), uv_rect=UV_IRON, grime=0.6)
    # Stacked cylindrical newsprint paper rolls on top of secondary crate
    for ry in (-0.20, 0.18):
        p_prof = [(0.0, 0.32), (0.16, 0.32), (0.16, 1.08), (0.0, 1.08)]
        b.add_lathe(p_prof, segs=10, center_xy=(ry, 2.18), uv_rect=UV_PAPER, axis="X", grime=0.0)

    ob = b.to_object("SM_Cover_A_CargoStack_2p45m", [m_mic])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = vc.add_ucx_box("SM_Cover_A_CargoStack_2p45m", 1, -1.16, 1.24, -0.72, 0.72, 0.00, 2.45)
    ucx2 = vc.add_ucx_cylinder("SM_Cover_A_CargoStack_2p45m", 2, 1.50, -0.18, 0.00, 0.84, radius=0.29, segs=8)

    audit = vc.audit_buried_ao_and_geometry(ob)
    assert abs(audit["z_min_max"][1] - 2.45) <= 0.02, f"CargoStack height mismatch: {audit['z_min_max']}"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Cover_A_CargoStack_2p45m.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1, ucx2], fbx_path, save_blend_name="SM_Cover_A_CargoStack_2p45m.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 5. SM_Cover_A_ColonialKiosk_2p45m (2.45m H EXACT — A Site SE Masonry+Timber Newsstand!)
# =============================================================================
def build_cover_a_colonial_kiosk():
    vc.reset_scene()
    m_trim = mat_1896()
    b = vc.HeroMeshBuilder(tile_width=2.5)

    UV_STONE = trim1896("stone")
    UV_MOLD  = trim1896("moldura_zocalo")
    UV_NARRA = trim1896("narra")
    UV_CAPIZ = trim1896("capiz_ventanilla")
    UV_TEJA  = trim1896("terracotta_teja")

    # Battered masonry zocalo base (2.10m W x 1.50m D x 0.82m H)
    base_rings = [
        [(-1.08, -0.78, 0.00), (1.08, -0.78, 0.00), (1.08, 0.78, 0.00), (-1.08, 0.78, 0.00)],
        [(-1.02, -0.72, 0.74), (1.02, -0.72, 0.74), (1.02, 0.72, 0.74), (-1.02, 0.72, 0.74)],
        [(-1.06, -0.76, 0.84), (1.06, -0.76, 0.84), (1.06, 0.76, 0.84), (-1.06, 0.76, 0.84)],
    ]
    b.add_loft(base_rings, UV_STONE, smooth=False, grime=1.0)
    # Recessed opaque timber louvered/capiz upper cabin (Z=0.84..1.98m)
    b.add_box(-0.92, 0.92, -0.62, 0.62, 0.84, 1.98, UV_CAPIZ, grime=0.0)
    # 4 Corner hardwood narra posts + projecting counter sill shelf
    for sx in (-0.94, 0.94):
        for sy in (-0.64, 0.64):
            b.add_box(sx - 0.08, sx + 0.08, sy - 0.08, sy + 0.08, 0.84, 2.02, UV_NARRA, grime=0.0)
    b.add_box(-1.08, 1.08, -0.82, -0.60, 0.82, 0.90, UV_NARRA, grime=0.0)
    # Carved hardwood corbel brackets supporting eaves
    for cx in (-0.75, 0.0, 0.75):
        for sy in (-0.74, 0.74):
            b.add_box(cx - 0.06, cx + 0.06, sy - 0.14, sy + 0.14, 1.84, 1.98, UV_NARRA, grime=0.0)
    # Steep Hipped Terracotta Teja Pyramid Roof Cap peaking at EXACT Z = 2.450m!
    roof_rings = [
        [(-1.28, -0.98, 1.96), (1.28, -0.98, 1.96), (1.28, 0.98, 1.96), (-1.28, 0.98, 1.96)],
        [(-1.26, -0.96, 2.02), (1.26, -0.96, 2.02), (1.26, 0.96, 2.02), (-1.26, 0.96, 2.02)],
        [(-0.32, -0.06, 2.41), (0.32, -0.06, 2.41), (0.32, 0.06, 2.41), (-0.32, 0.06, 2.41)],
    ]
    b.add_loft(roof_rings, UV_TEJA, smooth=False, grime=0.0)
    # Ridge caballete clay cap hitting EXACT 2.450m
    b.add_box(-0.36, 0.36, -0.08, 0.08, 2.39, 2.450, UV_MOLD, grime=0.0)

    ob = b.to_object("SM_Cover_A_ColonialKiosk_2p45m", [m_trim])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = vc.add_ucx_box("SM_Cover_A_ColonialKiosk_2p45m", 1, -1.08, 1.08, -0.78, 0.78, 0.00, 2.45)
    audit = vc.audit_buried_ao_and_geometry(ob)
    assert abs(audit["z_min_max"][1] - 2.45) <= 0.02, f"ColonialKiosk height mismatch: {audit['z_min_max']}"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Cover_A_ColonialKiosk_2p45m.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Cover_A_ColonialKiosk_2p45m.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 6. SM_Cover_Mid_OctagonalKiosk_2p55m (2.55m H EXACT — Mid Arcade Hub!)
# =============================================================================
def build_cover_mid_octagonal_kiosk():
    vc.reset_scene()
    m_1896 = mat_1896()  # slot 0
    m_2026 = mat_2026()  # slot 1
    b = vc.HeroMeshBuilder(tile_width=2.5)

    UV_STONE = trim1896("stone")
    UV_MOLD  = trim1896("moldura_zocalo")
    UV_NARRA = trim1896("narra")
    UV_CAPIZ = trim1896("capiz_ventanilla")
    UV_YERO  = trim2026("yero_3sheet")
    UV_CURB  = trim2026("curb_yb")

    # Octagonal Era-Seam Plaza Kiosk (Dia 2.86m, H = 2.550m EXACT!)
    # 1. Stepped octagonal stone/concrete plinth base (Z=0.00..0.86m)
    pl_prof = [(0.0, 0.0), (1.46, 0.0), (1.44, 0.16), (1.36, 0.22),
               (1.34, 0.78), (1.42, 0.84), (1.42, 0.88), (0.0, 0.88)]
    b.add_lathe(pl_prof, segs=8, uv_rect=UV_STONE, mat_idx=0, grime=1.0,
                smooth=False, angle_offset=math.pi / 8.0)

    # 2. Recessed 100% opaque shuttered octagonal core (Z=0.88..2.02m)
    core_prof = [(0.0, 0.88), (1.20, 0.88), (1.20, 2.04), (0.0, 2.04)]
    b.add_lathe(core_prof, segs=8, uv_rect=UV_CAPIZ, mat_idx=0, grime=0.0,
                smooth=False, angle_offset=math.pi / 8.0)

    # 3. 8 Engaged Corner Pilasters framing the octagonal kiosk
    for k in range(8):
        ang = math.pi / 8.0 + 2.0 * math.pi * k / 8.0
        px, py = 1.27 * math.cos(ang), 1.27 * math.sin(ang)
        b.add_box(px - 0.11, px + 0.11, py - 0.11, py + 0.11, 0.86, 2.06, UV_NARRA, mat_idx=0,
                  grime=0.0, rot_euler=Euler((0, 0, ang), "XYZ"), pivot=(px, py, 1.45))

    # 4. Overhanging Octagonal Corrugated Yero Canopy Roof + Finial Cap hitting EXACT Z = 2.550m!
    can_prof = [
        (0.0, 1.98),
        (1.64, 1.98),
        (1.64, 2.06),
        (1.22, 2.26),
        (0.55, 2.46),
        (0.24, 2.51),
        (0.14, 2.550),
        (0.0, 2.550),
    ]
    b.add_lathe(can_prof, segs=8, uv_rect=UV_YERO, mat_idx=1, grime=0.0,
                smooth=False, angle_offset=math.pi / 8.0)
    # Molded frieze collar ring below eaves
    fr_prof = [(1.28, 1.90), (1.38, 1.90), (1.38, 2.00), (1.28, 2.00)]
    b.add_lathe(fr_prof, segs=8, uv_rect=UV_MOLD, mat_idx=0, grime=0.0,
                smooth=False, angle_offset=math.pi / 8.0)

    ob = b.to_object("SM_Cover_Mid_OctagonalKiosk_2p55m", [m_1896, m_2026])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = vc.add_ucx_cylinder("SM_Cover_Mid_OctagonalKiosk_2p55m", 1, 0.0, 0.0, 0.00, 2.55, radius=1.42, segs=8)
    audit = vc.audit_buried_ao_and_geometry(ob)
    assert abs(audit["z_min_max"][1] - 2.55) <= 0.02, f"OctagonalKiosk height mismatch: {audit['z_min_max']}"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Cover_Mid_OctagonalKiosk_2p55m.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Cover_Mid_OctagonalKiosk_2p55m.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 7. SM_Cover_B_TicketKiosk_L_2p60m (2.60m H + 0.85m Turnstile Wing — B Site Safe Plant!)
# =============================================================================
def build_cover_b_ticket_kiosk_l():
    vc.reset_scene()
    m_2026 = mat_2026()           # slot 0
    m_conc = mat_concrete_tile()  # slot 1
    m_mic  = mat_micro()          # slot 2
    b = vc.HeroMeshBuilder(tile_width=3.0)

    UV_RC     = trim2026("concrete_rc")
    UV_ROLAP  = trim2026("rolap_steel")
    UV_YERO   = trim2026("yero_3sheet")
    UV_LRT    = trim2026("lrt_fascia")
    UV_STEEL  = trim2026("truss_steel")
    UV_DARK   = trim2026("neoprene_dark", (0.0, 0.48))
    UV_SS     = micro_uv("brushed_stainless")
    UV_SUBWAY = vc.pad_rect((0.0, 0.0, 1.0, 0.50), 0.004)
    UV_FORM   = vc.pad_rect((0.0, 0.50, 1.0, 1.00), 0.004)

    # Sunset 9.08-Style L-Pocket Carriedo LRT-1 Ticket Kiosk:
    # Arm A (Main Ticket Booth): X in [-1.50, +0.40], Y in [-0.75, +0.75], Z in [0.00, 2.60m]
    # Base tiled/concrete plinth (0..0.95m)
    b.add_box(-1.50, 0.40, -0.75, 0.75, 0.00, 0.96, UV_SUBWAY, mat_idx=1, grime=0.9, tile_u=True, subdiv_step=1.0)
    # Recessed opaque armored ticket glass booth upper wall (Z=0.96..2.12m)
    b.add_box(-1.42, 0.32, -0.66, 0.66, 0.96, 2.12, UV_DARK, mat_idx=0, grime=0.0)
    # 4 Chamfered RC Corner Columns + stainless ticket counter ledge
    for cx in (-1.42, 0.32):
        for cy in (-0.67, 0.67):
            b.add_box(cx - 0.11, cx + 0.11, cy - 0.11, cy + 0.11, 0.94, 2.16, UV_RC, mat_idx=0, grime=0.0)
    # Brushed stainless ticket counter shelf on front (-Y)
    b.add_box(-1.26, 0.16, -0.84, -0.64, 0.92, 0.99, UV_SS, mat_idx=2, grime=0.0)
    # Bold LRT-1 Navy-Blue & Safety-Yellow Fascia Header Box (Z=2.12..2.50m)
    b.add_box(-1.58, 0.48, -0.84, 0.84, 2.12, 2.50, UV_LRT, mat_idx=0, grime=0.0)
    # Sloped corrugated yero weather cap hitting EXACT Z = 2.600m!
    cap_rings = [
        [(-1.62, -0.88, 2.48), (0.52, -0.88, 2.48), (0.52, 0.88, 2.48), (-1.62, 0.88, 2.48)],
        [(-1.58, -0.84, 2.600), (0.48, -0.84, 2.600), (0.48, 0.84, 2.54), (-1.58, 0.84, 2.54)],
    ]
    b.add_loft(cap_rings, UV_YERO, mat_idx=0, smooth=False, grime=0.0)

    # Arm B (L-Pocket Return Utility / Rolap Enclosure): X in [-1.50, -0.35], Y in [0.76, +1.85], Z in [0.00, 2.52m]
    # Creates a true protected Safe-Plant L-pocket in the SE corner!
    b.add_box(-1.50, -0.35, 0.76, 1.85, 0.00, 2.46, UV_FORM, mat_idx=1, grime=0.85, tile_u=True, subdiv_step=1.2)
    # Recessed closed corrugated steel rolap utility shutter on +X inner pocket face
    b.add_box(-0.37, -0.32, 0.92, 1.72, 0.05, 2.16, UV_ROLAP, mat_idx=0, grime=0.7)
    # Coping parapet trim on Arm B
    b.add_box(-1.54, -0.31, 0.74, 1.89, 2.44, 2.54, UV_LRT, mat_idx=0, grime=0.0)

    # Wing C (Brushed Stainless Commuter Turnstile Crouch Wing: X in [+0.42, +1.62], Z <= 0.850m EXACT!)
    # Two slim rounded-top stainless turnstile housings + tripod barrier arms (shoot-over crouch cover!)
    for tx in (0.62, 1.44):
        b.add_box(tx - 0.14, tx + 0.14, -0.48, 0.48, 0.00, 0.850, UV_SS, mat_idx=2, grime=0.6)
        # Yellow card-tap reader bezel on top
        b.add_box(tx - 0.11, tx + 0.11, -0.44, -0.22, 0.81, 0.850, UV_LRT, mat_idx=0, grime=0.0)
    # Solid lower brushed steel plinth connecting turnstiles + horizontal steel barrier tubes (<= 0.84m!)
    b.add_box(0.42, 1.56, -0.42, 0.42, 0.00, 0.14, UV_STEEL, mat_idx=0, grime=1.0)
    b.add_box(0.48, 1.32, -0.22, 0.22, 0.14, 0.82, UV_STEEL, mat_idx=0, grime=0.5)
    for tz in (0.66, 0.78):
        b.add_tube([(0.72, 0.0, tz), (1.32, 0.0, tz)], radius=0.022, segs=6, uv_rect=UV_SS, mat_idx=2, grime=0.0)

    ob = b.to_object("SM_Cover_B_TicketKiosk_L_2p60m", [m_2026, m_conc, m_mic])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    # 3-part convex UCX preserving crisp L-pocket AND 0.85m shoot-over turnstile wing!
    ucx1 = vc.add_ucx_box("SM_Cover_B_TicketKiosk_L_2p60m", 1, -1.52, 0.42, -0.78, 0.78, 0.00, 2.60)
    ucx2 = vc.add_ucx_box("SM_Cover_B_TicketKiosk_L_2p60m", 2, -1.52, -0.34, 0.76, 1.86, 0.00, 2.54)
    ucx3 = vc.add_ucx_box("SM_Cover_B_TicketKiosk_L_2p60m", 3, 0.42, 1.58, -0.48, 0.48, 0.00, 0.85)

    audit = vc.audit_buried_ao_and_geometry(ob)
    assert abs(audit["z_min_max"][1] - 2.60) <= 0.02, f"TicketKiosk height mismatch: {audit['z_min_max']}"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Cover_B_TicketKiosk_L_2p60m.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1, ucx2, ucx3], fbx_path, save_blend_name="SM_Cover_B_TicketKiosk_L_2p60m.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 8. SM_Cover_Crouch_Planter_0p85m (STRICT <= 0.850m Solid Crouch Cover!)
# =============================================================================
def build_cover_crouch_planter():
    vc.reset_scene()
    m_1896 = mat_1896()
    b = vc.HeroMeshBuilder(tile_width=2.0)

    UV_STONE = trim1896("stone")
    UV_MOLD  = trim1896("moldura_zocalo")
    UV_NARRA = trim1896("narra")

    # Stepped colonial stone planter box (1.80m L x 0.84m W x 0.850m H EXACT!)
    # Battered foot plinth + recessed wall panels + overhanging beveled stone coping lip
    p_rings = [
        [(-0.92, -0.44, 0.00), (0.92, -0.44, 0.00), (0.92, 0.44, 0.00), (-0.92, 0.44, 0.00)],
        [(-0.90, -0.42, 0.16), (0.90, -0.42, 0.16), (0.90, 0.42, 0.16), (-0.90, 0.42, 0.16)],
        [(-0.84, -0.36, 0.22), (0.84, -0.36, 0.22), (0.84, 0.36, 0.22), (-0.84, 0.36, 0.22)],
        [(-0.84, -0.36, 0.72), (0.84, -0.36, 0.72), (0.84, 0.36, 0.72), (-0.84, 0.36, 0.72)],
        [(-0.92, -0.44, 0.76), (0.92, -0.44, 0.76), (0.92, 0.44, 0.76), (-0.92, 0.44, 0.76)],
        [(-0.92, -0.44, 0.850), (0.92, -0.44, 0.850), (0.92, 0.44, 0.850), (-0.92, 0.44, 0.850)],
    ]
    b.add_loft(p_rings, UV_STONE, smooth=False, grime=1.0)
    # Raised molded corner stone pilasters on planter sides
    for sx in (-0.85, 0.85):
        for sy in (-0.37, 0.37):
            b.add_box(sx - 0.06, sx + 0.06, sy - 0.06, sy + 0.06, 0.20, 0.74, UV_MOLD, grime=0.6)
    # Recessed dark soil & sculpted low planter bed staying cleanly below 0.83m!
    b.add_box(-0.76, 0.76, -0.28, 0.28, 0.74, 0.83, UV_NARRA, grime=0.0)

    ob = b.to_object("SM_Cover_Crouch_Planter_0p85m", [m_1896])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = vc.add_ucx_box("SM_Cover_Crouch_Planter_0p85m", 1, -0.92, 0.92, -0.44, 0.44, 0.00, 0.850)
    audit = vc.audit_buried_ao_and_geometry(ob)
    assert audit["z_min_max"][1] <= 0.8501, f"Planter exceeds 0.85m crouch cap: {audit['z_min_max']}"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Cover_Crouch_Planter_0p85m.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Cover_Crouch_Planter_0p85m.blend")
    audit["fbx_path"] = fbx_path
    return audit


# =============================================================================
# 9. SM_Cover_Crouch_DPWHBarrier_0p85m (STRICT <= 0.850m DPWH Concrete Jersey Barrier!)
# =============================================================================
def build_cover_crouch_dpwh_barrier():
    vc.reset_scene()
    m_2026 = mat_2026()
    b = vc.HeroMeshBuilder(tile_width=2.2)

    UV_CURB = trim2026("curb_yb")
    UV_RC   = trim2026("concrete_rc")

    # Authentic Manila DPWH / MMDA New-Jersey Flared Precast Concrete Road Barrier!
    # Length = 2.20m (X in [-1.10, +1.10]), Width = 0.62m base -> 0.22m top crest, Height = 0.850m EXACT!
    # Built as a smooth multi-station loft along X with chamfered ends!
    jersey_profile_yz = [
        (-0.31, 0.00),   # bottom foot
        (-0.31, 0.11),   # vertical curb kick
        (-0.18, 0.30),   # lower 55-deg tire deflection slope
        (-0.11, 0.82),   # steep upper concrete cheek
        (-0.08, 0.850),  # chamfered top crest EXACT 0.850m!
        (0.08, 0.850),
        (0.11, 0.82),
        (0.18, 0.30),
        (0.31, 0.11),
        (0.31, 0.00),
    ]
    rings = []
    for x, sc in ((-1.10, 0.94), (-1.04, 1.00), (0.00, 1.00), (1.04, 1.00), (1.10, 0.94)):
        ring = [(x, py * sc, pz if pz < 0.84 else 0.850) for py, pz in jersey_profile_yz]
        rings.append(ring)
    fs = b.add_loft(rings, UV_RC, smooth=False, grime=1.0)
    # Paint the prominent middle/upper hazard band (Z in 0.28..0.82) with MMDA Yellow/Black hazard stripes!
    haz_fs = [f for f in fs if 0.26 < f.calc_center_median().z < 0.82 and abs(f.normal.y) > 0.5]
    b._map_faces_fit_bounds(haz_fs, UV_CURB, axis_u="x", axis_v="z")

    # Small recessed steel interlock pin lugs at ends (authentic Philippine precast road barriers!)
    for sx in (-1.09, 1.09):
        b.add_box(sx - 0.03, sx + 0.03, -0.07, 0.07, 0.16, 0.68, UV_RC, grime=0.6)

    ob = b.to_object("SM_Cover_Crouch_DPWHBarrier_0p85m", [m_2026])
    vc.finalize_v2_mesh(ob, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=True)

    ucx1 = vc.add_ucx_box("SM_Cover_Crouch_DPWHBarrier_0p85m", 1, -1.10, 1.10, -0.31, 0.31, 0.00, 0.850)
    audit = vc.audit_buried_ao_and_geometry(ob)
    assert audit["z_min_max"][1] <= 0.8501, f"DPWHBarrier exceeds 0.85m crouch cap: {audit['z_min_max']}"

    fbx_path = os.path.join(vc.LANDMARKS_V2_DIR, "SM_Cover_Crouch_DPWHBarrier_0p85m.fbx")
    audit["fbx_kb"] = vc.export_fbx_v2([ob, ucx1], fbx_path, save_blend_name="SM_Cover_Crouch_DPWHBarrier_0p85m.blend")
    audit["fbx_path"] = fbx_path
    return audit


def main():
    results = [
        build_binondo_church_facade(),
        build_binondo_bell_tower_24m(),
        build_baroque_fountain_a(),
        build_cover_a_cargo_stack(),
        build_cover_a_colonial_kiosk(),
        build_cover_mid_octagonal_kiosk(),
        build_cover_b_ticket_kiosk_l(),
        build_cover_crouch_planter(),
        build_cover_crouch_dpwh_barrier(),
    ]
    print("@@JSON@@" + json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

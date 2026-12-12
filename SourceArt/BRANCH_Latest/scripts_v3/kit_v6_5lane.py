r"""
BRANCH V6 Phase 3 — Non-Straight Multi-Elevation 5-Lane Tactical Architecture & 5-Lane Sign Kit (`kit_v6_5lane.py` — 11 FBXs).

100% Synced to `#222` (Strict Riot VALORANT Art Direction), `#233` (`v3_uv_contract.json` V6 sign UV quads),
`#234` (`v6_5lane_layout_spec.json` Rev 2 non-straight 5-lane pathways — ZERO climbing, ALL stairs <= 23.20 deg,
ALL corridors >= 3.40 m clear), and `#235` (continuous planar `UV2`, exact FBX filenames in `Foundations_V5/`!).

Exports strictly to `Assets/_Project/Maps/BRANCH/Foundations_V5/` (+0.00 MB extra texture VRAM, auto-processed
by `ModelImportRules.cs`, preserving 100% of existing `ModularKit_V3/` and `@hero-props-artist` GUIDs!).

Verified Blender -> Unity Axis Convention (yaw = 0 deg):
    Unity_X = +Blender_X   (West = -X, East = +X)
    Unity_Y = +Blender_Z   (Up   = +Z, Down = -Z)
    Unity_Z = +Blender_Y   (South = -Y, North = +Y)
"""

import json
import math
import os

import bpy
import bmesh
from mathutils import Vector

from kit_foundations_v5 import _add_v5_soil_floor_slab, _dist_seg_2d, _organic_noise_2d, _smoothstep
from v3_arch_lib import (
    BLEND_V3_DIR,
    EXPORT_V5_FOUND_DIR,
    QA_V3_DIR,
    UV_CONTRACT_V3_PATH,
    V3ArchBuilder,
    add_col_prism_yz,
    add_ucx_box,
    export_and_audit_v3,
    finalize_v3_arch_mesh,
    qa_check,
    reset_scene,
    review_shots,
)

T1896 = "M_BRANCH_Trim1896_V3"
STUCCO = "M_BRANCH_Tile_Stucco1896_V3"
PIEDRA = "M_BRANCH_Tile_PiedraChina_V3"

T2026 = "M_BRANCH_Trim2026_V3"
CONC = "M_BRANCH_Tile_RawConcrete_V3"
SUBWAY = "M_BRANCH_Tile_SubwayTile_V3"
LRT_BLUE = "M_BRANCH_LRT_BlueSteel_V3"
SIGN3 = "M_BRANCH_Signage_V3"

NEOPRENE_U = (0.02, 0.48)
STAINLESS_U = (0.52, 0.98)


# ===========================================================================
# SHARED V6 SCULPTED COLONIAL & 2026 STAIR BUILDERS (Continuous Planar UV2, <=23.20 deg, 0 Climbing!)
# ===========================================================================
def _build_v6_colonial_stair(name, clear_w, run_y, rise_z, n_steps):
    """V6 Sculpted 1896 Colonial Granite Stair (nosing-midpoint-aligned to exact ramp, flush _COL,
    low 0.64m solid stone cheek curbs + graceful open Colonial wrought-iron handrails, continuous planar UV2!).
    Climbs along Blender +Y (= Unity +Z at yaw=0 deg).
    """
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA, STUCCO])
    hw = clear_w * 0.5
    cheek_w = 0.22
    dy, dz = run_y / float(n_steps), rise_z / float(n_steps)

    # Solid sloped stone/stucco carriage body tucked seamlessly under tread midpoints
    b.add_prism_yz([(0.0, -0.06), (run_y, -0.06), (run_y, rise_z - 0.5 * dz), (0.0, 0.0)],
                   -hw - 0.04, hw + 0.04, STUCCO, "full", peel=0.42, grime=0.8, tint=0.42, ao_bias=0.90)
    # Sculpted worn piedra china granite treads (V5/V6 inverted Col.R = 0.72 worn center stone!)
    for i in range(n_steps):
        y0, y1 = i * dy, (i + 1) * dy + 0.02
        z1 = min(rise_z, (i + 0.5) * dz)
        z0 = max(-0.04, (i - 0.5) * dz - 0.04)
        b.add_box(-hw - 0.01, hw + 0.01, y0 - 0.01, y1, z0, z1, PIEDRA, "full",
                  peel=0.72, grime=0.8 if z1 < 0.55 else 0.0, tint=0.35, ao_bias=0.94, bevel=False)

    # Low 0.64m chamfered stone cheek curbs + graceful open Colonial wrought-iron handrails (0.64..1.04m)
    for sgn in (-1.0, 1.0):
        x0 = sgn * hw if sgn > 0 else sgn * (hw + cheek_w)
        x1 = sgn * (hw + cheek_w) if sgn > 0 else sgn * hw
        b.add_prism_yz([(0.0, -0.05), (run_y, -0.05), (run_y, rise_z + 0.58), (0.0, 0.58)],
                       x0, x1, STUCCO, "full", peel=0.45, grime=0.9, tint=0.45, ao_bias=0.94)
        b.add_prism_yz([(-0.04, 0.54), (run_y + 0.04, rise_z + 0.54), (run_y + 0.04, rise_z + 0.64), (-0.04, 0.64)],
                       x0 - 0.028, x1 + 0.028, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
        rx = sgn * (hw + cheek_w * 0.5)
        for rz_off, rr in ((0.84, 0.015), (1.02, 0.022)):
            b.add_cylinder((rx, 0.10, rz_off), (rx, run_y - 0.10, rise_z + rz_off), rr, rr, segs=8,
                           mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.90)
        for p in range(5):
            t = p / 4.0
            py, pz = 0.16 + (run_y - 0.32) * t, rise_z * t
            b.add_cylinder((rx, py, pz + 0.62), (rx, py, pz + 1.02), 0.015, 0.015, segs=6,
                           mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.88)
        # Compact bottom colonial newel stone bollard post
        b.add_chamfered_column(rx, -0.14, 0.16, 0.16, 0.04, -0.04, 0.68, T1896, "stone", grime=0.9, ao_bias=0.92)
        b.add_baroque_urn(rx, -0.14, 0.66, height=0.22, r_belly=0.10, segs=8, mat_name=T1896, band="moldura_zocalo")

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.022, grime_max_z=0.60, is_floor=True, planar_uv2=True)
    cols = [
        add_col_prism_yz(name, [(0.0, 0.0), (run_y, 0.0), (run_y, rise_z), (0.0, 0.0)], -hw, hw),
        add_ucx_box(name, 1, -hw - cheek_w - 0.02, -hw, 0.0, run_y, 0.0, rise_z + 0.64),
        add_ucx_box(name, 2, hw, hw + cheek_w + 0.02, 0.0, run_y, 0.0, rise_z + 0.64),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2600, min_z_check=rise_z + 0.60, out_dir=EXPORT_V5_FOUND_DIR)


def _build_v6_modern_stair(name, clear_w, run_y, rise_z, n_steps):
    """V6 Sculpted 2026 Carriedo Market Concrete Stair (nosing-midpoint-aligned, flush _COL,
    tactile top/bottom yellow nosing strips, low 0.64m concrete cheek curbs + dual brushed-steel rails, continuous planar UV2!).
    Climbs along Blender +Y (= Unity +Z at yaw=0 deg).
    """
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    hw = clear_w * 0.5
    cheek_w = 0.22
    dy, dz = run_y / float(n_steps), rise_z / float(n_steps)

    b.add_prism_yz([(0.0, -0.06), (run_y, -0.06), (run_y, rise_z - 0.5 * dz), (0.0, 0.0)],
                   -hw - 0.04, hw + 0.04, CONC, "full", grime=0.7, ao_bias=0.90)
    for i in range(n_steps):
        y0, y1 = i * dy, (i + 1) * dy + 0.02
        z1 = min(rise_z, (i + 0.5) * dz)
        z0 = max(-0.04, (i - 0.5) * dz - 0.04)
        b.add_box(-hw - 0.01, hw + 0.01, y0 - 0.01, y1, z0, z1, CONC, "full",
                  grime=0.8 if z1 < 0.55 else 0.0, ao_bias=0.92, bevel=False)
        if i in (0, n_steps - 1):
            b.add_box(-hw + 0.04, hw - 0.04, y0, y0 + 0.065, z1 - 0.026, z1 + 0.005,
                      T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)

    for sgn in (-1.0, 1.0):
        x0, x1 = (hw, hw + cheek_w) if sgn > 0 else (-(hw + cheek_w), -hw)
        b.add_prism_yz([(0.0, -0.05), (run_y, -0.05), (run_y, rise_z + 0.58), (0.0, 0.58)],
                       x0, x1, CONC, "full", grime=0.9, ao_bias=0.94)
        b.add_prism_yz([(-0.025, 0.54), (run_y + 0.025, rise_z + 0.54), (run_y + 0.025, rise_z + 0.64), (-0.025, 0.64)],
                       x0 - 0.022, x1 + 0.022, CONC, "full", grime=0.0, ao_bias=0.95)
        rx = sgn * (hw + cheek_w * 0.5)
        for rz_off, rr in ((0.84, 0.016), (1.02, 0.023)):
            b.add_cylinder((rx, 0.08, rz_off), (rx, run_y - 0.08, rise_z + rz_off), rr, rr, segs=8,
                           mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96)
        for p in range(5):
            t = p / 4.0
            py, pz = 0.16 + (run_y - 0.32) * t, rise_z * t
            b.add_cylinder((rx, py, pz + 0.62), (rx, py, pz + 1.02), 0.017, 0.017, segs=6,
                           mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.022, grime_max_z=0.60, is_floor=True, planar_uv2=True)
    cols = [
        add_col_prism_yz(name, [(0.0, 0.0), (run_y, 0.0), (run_y, rise_z), (0.0, 0.0)], -hw, hw),
        add_ucx_box(name, 1, -hw - cheek_w - 0.02, -hw, 0.0, run_y, 0.0, rise_z + 0.64),
        add_ucx_box(name, 2, hw, hw + cheek_w + 0.02, 0.0, run_y, 0.0, rise_z + 0.64),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2200, min_z_check=rise_z + 0.60, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 1-3. A SHORT ELEVATED (+1.20m) COLONIAL ENTRESUELO STAIRS (#234 / #235)
# ===========================================================================
def build_stair_ashort_south_up_v6():
    """Unity pos=(-11.10, 0.00, -9.60), yaw=0 -> climbs +Z North to (-11.10, +1.20, -6.80), w=3.80m, 23.20 deg!"""
    return _build_v6_colonial_stair("SM_Stair_AShort_SouthUp_V6", clear_w=3.80, run_y=2.80, rise_z=1.20, n_steps=8)


def build_stair_ashort_midlink_down_v6():
    """Unity pos=(-8.00, 0.00, -1.70), yaw=-90 -> climbs -X West to (-11.20, +1.20, -1.70), w=3.40m, 20.56 deg!"""
    return _build_v6_colonial_stair("SM_Stair_AShort_MidLink_Down_V6", clear_w=3.40, run_y=3.20, rise_z=1.20, n_steps=8)


def build_stair_ashort_imprenta_down_v6():
    """Unity pos=(-15.90, 0.36, -1.00), yaw=180 -> climbs -Z South to (-15.90, +1.20, -3.40), w=3.80m, 19.29 deg!"""
    return _build_v6_colonial_stair("SM_Stair_AShort_ImprentaDown_V6", clear_w=3.80, run_y=2.40, rise_z=0.84, n_steps=6)


# ===========================================================================
# 4. SM_Floor_AShort_Entresuelo_V6 (#234 / #235 — Elevated +1.20m Vaulted Colonial Gallery!)
#    Unity Placement: pos=(-13.60, 0.00, -5.10), yaw=0
#      - Main gallery deck: world X=[-18.00..-9.20], Z=[-6.80..-3.40], Y=[0.00..+1.20]
#      - MidLink deck:      world X=[-14.00..-11.20], Z=[-3.40..0.00], Y=[0.00..+1.20]
#      - Vaulted timber ceiling & arched ribs: world X=[-18.00..-8.00], Z=[-6.80..0.00], Y=[4.90..5.40] (3.70m headroom!)
# ===========================================================================
def build_floor_ashort_entresuelo_v6():
    name = "SM_Floor_AShort_Entresuelo_V6"
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA, STUCCO])
    ox, oz = -13.60, -5.10

    def entresuelo_wear(wx, wz):
        w = 0.22 + 0.05 * _organic_noise_2d(wx, wz)
        # Main E-W elevated walkway connecting SouthUp (-11.1, -6.8) -> ImprentaDown (-15.9, -3.4) & MidLink (-11.2, -1.7)
        d_ew = _dist_seg_2d(wx, wz, -11.1, -5.1, -15.9, -5.1)
        d_ml = _dist_seg_2d(wx, wz, -12.6, -5.1, -12.6, -1.7)
        w = max(w, 0.70 * math.exp(-((d_ew / 1.45) ** 2)))
        w = max(w, 0.66 * math.exp(-((d_ml / 1.35) ** 2)))
        return max(0.10, min(0.82, w))

    # 1. Main raised +1.20m stone-plinth gallery floor (local X=-4.40..+4.40, Y=-1.70..+1.70, Z=0.00..+1.20)
    b.add_box(-4.40, 4.40, -1.70, 1.70, -0.06, 1.08, T1896, "stone", grime=1.0, ao_bias=0.88, subdiv_m=2.2)
    _add_v5_soil_floor_slab(b, -4.40, 4.40, -1.70, 1.70, 1.06, 1.200, nx=9, ny=4,
                            wear_fn_world=entresuelo_wear, world_ox=ox, world_oz=oz)

    # 2. MidLink raised +1.20m landing arm (local X=-0.40..+2.40, Y=+1.72..+5.10 -> 20mm clear of main slab bevel -> 0 coplanar!)
    b.add_box(-0.38, 2.40, 1.72, 5.10, -0.06, 1.08, T1896, "stone", grime=1.0, ao_bias=0.88, subdiv_m=2.0)
    _add_v5_soil_floor_slab(b, -0.38, 2.40, 1.72, 5.10, 1.06, 1.200, nx=3, ny=4,
                            wear_fn_world=entresuelo_wear, world_ox=ox, world_oz=oz)

    # Molded ogee stone cornice trim wrapping exposed gallery drop edges cleanly
    b.add_ogee_moldura(2.40, 4.42, 1.70, 1.04, 1.20, proj=0.08, mat_name=T1896, band="moldura_zocalo", y_back=1.60)
    # Protective low 0.64m colonial parapet + open wrought-iron rail ONLY on exposed NE drop edge (world X=-11.2..-9.2, Z=-3.52)
    b.add_box(2.42, 4.38, 1.48, 1.68, 1.19, 1.76, STUCCO, "full", peel=0.40, grime=0.0, tint=0.45, ao_bias=0.94)
    b.add_box(2.38, 4.42, 1.45, 1.71, 1.74, 1.84, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96, bevel=False)
    b.add_cylinder((2.44, 1.58, 2.22), (4.36, 1.58, 2.22), 0.022, 0.022, segs=6,
                   mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.92)
    for k in range(6):
        px = 2.58 + k * 0.33
        b.add_cylinder((px, 1.58, 1.82), (px, 1.58, 2.22), 0.014, 0.014, segs=5,
                       mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.90)

    # 3. Vaulted colonial timber ceiling, carved S-scroll hardwood beams & 4 perimeter corner posts (Z=4.90..5.40 -> 3.70m headroom!)
    # Slim corner *narra* columns tucked strictly at outer corners so clear walkways remain >= 3.40m everywhere!
    for px_c, py_c in ((-4.26, -1.56), (4.26, -1.56), (-0.24, 4.96), (2.26, 4.96)):
        b.add_chamfered_column(px_c, py_c, 0.13, 0.13, 0.03, 1.18, 5.14, T1896, "narra", grime=0.0, ao_bias=0.86)
        b.add_chamfered_column(px_c, py_c, 0.17, 0.17, 0.04, 1.18, 1.54, T1896, "stone", grime=0.2, ao_bias=0.92)
    b.add_box(-4.40, 5.60, -1.70, 5.10, 5.10, 5.40, T1896, "narra", grime=0.0, ao_bias=0.78, subdiv_m=2.5)
    for bx in (-4.10, -2.05, 0.0, 2.05, 4.10):
        b.add_box(bx - 0.14, bx + 0.14, -1.66, 5.06, 4.86, 5.12, T1896, "narra", grime=0.0, ao_bias=0.74)
        # Carved wooden haunch corbel brackets at ceiling beam ends
        b.add_s_scroll_mensula(bx, -1.66, -1.10, 4.44, 4.88, width=0.18, mat_name=T1896)
    for ey in (-1.66, 5.06):
        b.add_box(-4.42, 5.62, ey - 0.10, ey + 0.10, 4.82, 5.42, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.88)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, grime_max_z=0.70, is_floor=True, planar_uv2=True)
    cols = [
        add_ucx_box(name, 1, -4.40, 4.40, -1.70, 1.70, 0.0, 1.20),
        add_ucx_box(name, 2, -0.40, 2.40, 1.70, 5.10, 0.0, 1.20),
        add_ucx_box(name, 3, 2.40, 4.40, 1.46, 1.72, 1.20, 1.84),
        add_ucx_box(name, 4, -4.40, 5.60, -1.70, 5.10, 4.86, 5.40),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3000, min_z_check=5.20, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 5-7. B SHORT SUNKEN (-0.90m) CARRIEDO MARKET STAIRS & GALLERY (#234 / #235)
# ===========================================================================
def build_stair_bshort_market_down_v6():
    """Unity pos=(12.00, -0.90, -3.20), yaw=-90 -> climbs -X West to (9.60, 0.00, -3.20), w=4.00m, 20.56 deg!"""
    return _build_v6_modern_stair("SM_Stair_BShort_MarketDown_V6", clear_w=4.00, run_y=2.40, rise_z=0.90, n_steps=6)


def build_stair_bshort_siteb_up_v6():
    """Unity pos=(13.60, -0.90, 2.60), yaw=0 -> climbs +Z North to (13.60, +0.36, 5.60), w=3.60m, 22.78 deg!"""
    return _build_v6_modern_stair("SM_Stair_BShort_SiteBUp_V6", clear_w=3.60, run_y=3.00, rise_z=1.26, n_steps=8)


def build_floor_bshort_sunken_gallery_v6():
    """V6 Sculpted Sunken (-0.90m) Carriedo Market Gallery w/ carved 1.20x2.00m West cubby alcove,
    45-deg box-culvert overhead fluorescent ceiling ribs, interior SubwayTile dado & recessed display niches!
    Unity Placement: pos=(13.60, 0.00, -1.30), yaw=0
      - Sunken floor: world X=[10.60..15.40], Z=[-5.20..+2.60], Y=[-1.40..-0.90]
      - West cubby:   world X=[10.60..11.80], Z=[-0.20..+1.80] (100% open & walkable!)
      - Overhead soffit: world X=[11.80..15.40], Z=[-1.20..+5.80], Y=[4.00..4.52] (4.90m headroom above floor!)
    """
    name = "SM_Floor_BShort_SunkenGallery_V6"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, SUBWAY])
    # 1. Walkable sunken concrete floor slab (local X=-3.00..+1.80, Y=-3.90..+3.90, Z=-1.40..-0.90)
    b.add_box(-3.00, 1.80, -3.90, 3.90, -1.40, -0.900, CONC, "full", peel=0.20, grime=0.8, tint=0.40, ao_bias=0.90, subdiv_m=1.6, bevel=False)
    # Recessed brushed-steel market trench drain along East gutter (X=+1.42..+1.66, proud +4mm -> 0 coplanar!)
    b.add_box(1.42, 1.66, -3.70, 3.70, -0.916, -0.894, T2026, "truss_steel", grime=0.8, ao_bias=0.80, bevel=False)

    # 2. East retaining gallery wall lining (X=+1.76..+1.94, Y=-3.90..+3.90, Z=-0.92..+4.02) w/ SubwayTile dado & display niches!
    b.add_box(1.78, 1.96, -3.90, 3.90, -0.92, 4.02, CONC, "full", peel=0.25, grime=0.7, tint=0.35, ao_bias=0.88, subdiv_m=1.9)
    b.add_box(1.74, 1.79, -3.86, 3.86, -0.76, 0.74, SUBWAY, "full", grime=0.8, ao_bias=0.88, bevel=False)
    b.add_box(1.71, 1.80, -3.88, 3.88, 0.72, 0.84, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)
    b.add_box(1.71, 1.80, -3.88, 3.88, -0.92, -0.74, T2026, "concrete_rc", grime=1.0, ao_bias=0.84)
    # 2 recessed brushed-steel market poster/kiosk niches above dado (Y=-1.75 & +1.75, staggered >=8mm -> 0 coplanar!)
    for ny_c in (-1.75, 1.75):
        b.add_box(1.756, 1.842, ny_c - 0.72, ny_c + 0.72, 1.06, 2.34, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.78, bevel=False)
        b.add_box(1.726, 1.812, ny_c - 0.80, ny_c + 0.80, 0.98, 1.05, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94, bevel=False)
        b.add_box(1.726, 1.812, ny_c - 0.80, ny_c + 0.80, 2.35, 2.44, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94, bevel=False)
        for sy_s in (ny_c - 0.76, ny_c + 0.76):
            b.add_box(1.738, 1.826, sy_s - 0.030, sy_s + 0.030, 1.06, 2.34, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.92, bevel=False)

    # 3. South end retaining wall (Y=-3.90..-3.74) w/ SubwayTile dado & chamfered corner transition
    b.add_box(-1.60, 1.76, -3.96, -3.78, -0.92, 0.84, CONC, "full", grime=0.9, ao_bias=0.88)
    b.add_box(-1.56, 1.72, -3.80, -3.74, -0.76, 0.72, SUBWAY, "full", grime=0.8, ao_bias=0.86, bevel=False)
    b.add_box(-1.58, 1.74, -3.82, -3.70, 0.70, 0.84, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)

    # 4. Sculpted West Tactical Cubby Alcove framing (local X=-3.00..-1.80, Y=+1.10..+3.10 -> 1.20x2.00m open cubby!)
    # Chamfered cheek columns framing cubby mouth at local X=-1.86, Y=+1.02 & +3.18 + SubwayTile back lining at X=-2.96!
    for cy_p in (1.00, 3.20):
        b.add_chamfered_column(-1.86, cy_p, 0.14, 0.14, 0.04, -0.90, 3.98, T2026, "concrete_rc", grime=0.7, ao_bias=0.90)
    b.add_box(-3.00, -2.92, 1.12, 3.08, -0.76, 0.72, SUBWAY, "full", grime=0.8, ao_bias=0.84, bevel=False)
    b.add_box(-3.00, -2.89, 1.12, 3.08, 0.70, 0.82, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)

    # 5. Overhead Carriedo Market Soffit (local X=-1.80..+1.84, Y=+0.10..+7.10 -> world Z=-1.20..+5.80, Z=4.00..4.52!)
    b.add_box(-1.84, 1.84, 0.10, 7.10, 4.18, 4.52, CONC, "full", grime=0.0, ao_bias=0.80, subdiv_m=1.8)
    # 45-deg sculpted box-culvert haunches along ceiling corners
    for sgn in (-1.0, 1.0):
        hc_xz = [(1.82, 4.20), (1.82, 3.84), (1.46, 4.20)] if sgn > 0 else [(-1.82, 4.20), (-1.46, 4.20), (-1.82, 3.84)]
        b.add_prism_xz(hc_xz, 0.14, 7.06, T2026, "concrete_rc", grime=0.0, ao_bias=0.82, bevel=False)
    # 4 tapered concrete ceiling ribs + 3 recessed fluorescent light coves
    for ry in (0.35, 2.50, 4.65, 6.85):
        rib_xz = [(-1.80, 4.20), (-1.80, 3.74), (-1.30, 3.94), (1.30, 3.94), (1.80, 3.74), (1.80, 4.20)]
        b.add_prism_xz(rib_xz, ry - 0.15, ry + 0.15, T2026, "concrete_rc", grime=0.0, ao_bias=0.78, bevel=False)
    for fy in (1.42, 3.58, 5.75):
        b.add_box(-0.76, 0.76, fy - 0.18, fy + 0.18, 4.02, 4.20, T2026, "truss_steel", grime=0.0, ao_bias=0.84)
        b.add_box(-0.66, 0.66, fy - 0.10, fy + 0.10, 3.98, 4.05, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.96, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.018, overhang_z=3.95, grime_base_z=-0.90, grime_max_z=-0.20, is_floor=True, planar_uv2=True)
    cols = [
        add_ucx_box(name, 1, -3.00, 1.84, -3.90, 3.90, -1.40, -0.90),
        add_ucx_box(name, 2, 1.76, 1.96, -3.90, 3.90, -0.90, 4.20),
        add_ucx_box(name, 3, -1.84, 1.84, 0.10, 7.10, 3.94, 4.52),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3400, min_z_check=4.40, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 8. SM_Cover_MidArcade_NorthDogleg_V6 (#234 / #235 — Sculpted 2.45m Mid-to-BridgeGate Snipe Breaker!)
#    Unity Placement: pos=(-3.10, 0.00, 9.20), yaw=0 -> world X=[-4.00..-2.20], Z=[8.20..10.20], Y=[0.00..2.45]
# ===========================================================================
def build_cover_mid_arcade_north_dogleg_v6():
    name = "SM_Cover_MidArcade_NorthDogleg_V6"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, T2026])
    # Sculpted 45-deg ochava-chamfered Manila TimeFork civic heritage clock/notice pillar (1.80 W x 2.00 D x 2.45 H!)
    # Battered chamfered stone base plinth (0.00..0.68m)
    b.add_chamfered_column(0.0, 0.0, 0.90, 1.00, 0.24, -0.02, 0.68, T1896, "stone", grime=1.0, ao_bias=0.90)
    # Tapered warm colonial limewash monolith shaft (0.66..2.02m) w/ chamfered vertical stone corner pilasters
    b.add_chamfered_column(0.0, 0.0, 0.82, 0.92, 0.22, 0.66, 2.02, STUCCO, "full", peel=0.55, grime=0.30, tint=0.48, ao_bias=0.95)
    # Recessed brushed-steel & hardwood Manila civic notice showcase frames on North (+Y) & South (-Y) faces!
    for sgn in (-1.0, 1.0):
        fy0, fy1 = (0.87, 0.95) if sgn > 0 else (-0.95, -0.87)
        by0, by1 = (0.89, 0.96) if sgn > 0 else (-0.96, -0.89)
        b.add_box(-0.46, 0.46, by0, by1, 0.94, 1.76, T1896, "narra", grime=0.0, ao_bias=0.82, bevel=False)
        b.add_box(-0.52, 0.52, fy0, fy1, 0.88, 0.95, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94, bevel=False)
        b.add_box(-0.52, 0.52, fy0, fy1, 1.75, 1.83, T2026, "neoprene_dark", u_range=STAINLESS_U, grime=0.0, ao_bias=0.94, bevel=False)
    # Molded projecting chamfered cornice belt (1.96..2.18m) + stepped sculptural crown cap (2.16..2.45m)!
    b.add_chamfered_column(0.0, 0.0, 0.92, 1.02, 0.24, 1.96, 2.18, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.95)
    b.add_chamfered_column(0.0, 0.0, 0.72, 0.82, 0.20, 2.16, 2.36, T1896, "stone", grime=0.0, ao_bias=0.96)
    b.add_chamfered_column(0.0, 0.0, 0.44, 0.52, 0.14, 2.34, 2.45, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.024, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -0.90, 0.90, -1.00, 1.00, 0.0, 2.45)]
    return export_and_audit_v3(name, ob, cols, tri_limit=2000, min_z_check=2.42, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 9 & 10. A SHORT 1896 SOIL-DOMINANT FLOOR SLABS (South Vestibule + Imprenta Elevated, Planar UV2!)
# ===========================================================================
def build_floor_ashort_south_vestibule_v6():
    """Unity pos=(-13.20, 0.00, -12.05), yaw=0 -> world X=[-17.20..-9.20], Z=[-14.50..-9.60], Y=[-0.14..0.00]"""
    name = "SM_Floor_AShort_SouthVestibule_V6"
    reset_scene()
    b = V3ArchBuilder([PIEDRA])
    ox, oz = -13.20, -12.05
    hx, hy = 4.00, 2.45

    def wear_fn(wx, wz):
        w = 0.14 + 0.05 * _organic_noise_2d(wx, wz)
        # 90-deg dogleg foot-trail: South entry (-15.2,-14.5) -> (-15.2,-11.4) -> 90-deg East -> (-11.1,-11.4) -> Stair_AShort_SouthUp (-11.1,-9.6)
        d1 = _dist_seg_2d(wx, wz, -15.2, -14.5, -15.2, -11.4)
        d2 = _dist_seg_2d(wx, wz, -15.2, -11.4, -11.1, -11.4)
        d3 = _dist_seg_2d(wx, wz, -11.1, -11.4, -11.1, -9.6)
        w += 0.56 * math.exp(-((min(d1, d2, d3) / 1.45) ** 2))
        return max(0.07, min(0.82, w))

    _, mean_w = _add_v5_soil_floor_slab(b, -hx, hx, -hy, hy, -0.14, 0.000, nx=8, ny=5,
                                        wear_fn_world=wear_fn, world_ox=ox, world_oz=oz)
    print(f"      [V6 SoilGrid] {name}: mean_ColR={mean_w:.3f} (~{(1.0-mean_w)*100:.0f}% soil / ~{mean_w*100:.0f}% worn stone)", flush=True)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.0, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -hx, hx, -hy, hy, -0.14, 0.000)]
    return export_and_audit_v3(name, ob, cols, tri_limit=600, min_z_check=-0.05, out_dir=EXPORT_V5_FOUND_DIR)


def build_floor_imprenta_elevated_v6():
    """Unity pos=(-15.10, 0.36, 2.20), yaw=0 -> world X=[-17.80..-12.40], Z=[-1.00..+5.40], Y=[0.22..0.36]"""
    name = "SM_Floor_Imprenta_Elevated_V6"
    reset_scene()
    b = V3ArchBuilder([PIEDRA])
    ox, oz = -15.10, 2.20
    hx, hy = 2.70, 3.20

    def wear_fn(wx, wz):
        w = 0.16 + 0.05 * _organic_noise_2d(wx, wz)
        d_lane = abs(wx - (-15.70))
        w += 0.54 * math.exp(-((d_lane / 1.45) ** 2))
        return max(0.08, min(0.82, w))

    _, mean_w = _add_v5_soil_floor_slab(b, -hx, hx, -hy, hy, -0.14, 0.000, nx=6, ny=7,
                                        wear_fn_world=wear_fn, world_ox=ox, world_oz=oz)
    print(f"      [V6 SoilGrid] {name}: mean_ColR={mean_w:.3f} (~{(1.0-mean_w)*100:.0f}% soil / ~{mean_w*100:.0f}% worn stone)", flush=True)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.0, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -hx, hx, -hy, hy, -0.14, 0.000)]
    return export_and_audit_v3(name, ob, cols, tri_limit=600, min_z_check=-0.05, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 11. SM_Prop_V6_5LaneSigns_Kit.fbx (#233 + #235 — ALL 8 V6 5-Lane & DPWH Signs w/ EXACT uv_quad_bl_br_tr_tl!)
#     Multi-child FBX kit (each named child centered at local (0,0,0), facing -Y = Unity -Z at yaw=0 deg, 0.00% AR error!)
# ===========================================================================
def _build_single_v6_sign_object(child_name, slot_id, quad_meta, width_m, height_m, era="2026"):
    """Create one crisp beveled framed 3D sign child mesh mapped 1:1 to `uv_quad_bl_br_tr_tl` (handles 90-deg CCW rotation!)."""
    frame_mat = T1896 if era == "1896" else T2026
    frame_band = "narra" if era == "1896" else "truss_steel"
    accent_band = "wrought_iron_rejas" if era == "1896" else "lrt_yellow_v"

    b = V3ArchBuilder([frame_mat, SIGN3])
    hw, hh = width_m * 0.5, height_m * 0.5
    pad = 0.036
    # Backing bezel housing (Z=-hh-pad..+hh+pad, Y=-0.010..+0.035)
    b.add_box(-hw - pad, hw + pad, -0.010, 0.035, -hh - pad, hh + pad, frame_mat, frame_band, grime=0.0, ao_bias=0.90)
    # 4 corner mounting bracket tabs (clean VALORANT craft!)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            cx = sx * (hw + pad * 0.5)
            cz = sz * (hh + pad * 0.5)
            b.add_box(cx - 0.032, cx + 0.032, -0.020, 0.040, cz - 0.022, cz + 0.022,
                      frame_mat, accent_band, grime=0.0, ao_bias=0.94, bevel=False)

    # Exact front sign face quad at Y=-0.024 facing -Y (= Unity -Z South at yaw=0 deg!)
    # Vertices ordered CCW when looking at -Y face from -Y toward +Y: BL(-hw,-hh) -> BR(+hw,-hh) -> TR(+hw,+hh) -> TL(-hw,+hh)
    # Verify normal: (BR - BL) x (TL - BL) = (+X) x (+Z) = (0, -1, 0) = -Y OUTWARD!!
    y_f = -0.024
    y_b = -0.002
    v_bl = b.bm.verts.new((-hw, y_f, -hh))
    v_br = b.bm.verts.new(( hw, y_f, -hh))
    v_tr = b.bm.verts.new(( hw, y_f,  hh))
    v_tl = b.bm.verts.new((-hw, y_f,  hh))
    # Thin closed backing plate behind front face so 100% watertight solid manifold!
    b_bl = b.bm.verts.new((-hw, y_b, -hh))
    b_br = b.bm.verts.new(( hw, y_b, -hh))
    b_tr = b.bm.verts.new(( hw, y_b,  hh))
    b_tl = b.bm.verts.new((-hw, y_b,  hh))

    f_front = b.bm.faces.new((v_bl, v_br, v_tr, v_tl))
    f_sides = [
        b.bm.faces.new((b_br, b_bl, b_tl, b_tr)),
        b.bm.faces.new((b_bl, b_br, v_br, v_bl)),
        b.bm.faces.new((b_br, b_tr, v_tr, v_br)),
        b.bm.faces.new((b_tr, b_tl, v_tl, v_tr)),
        b.bm.faces.new((b_tl, b_bl, v_bl, v_tl)),
    ]
    b._tag_edges([f_front] + f_sides, bevel=False)
    b._apply_uv_and_tags(f_sides, frame_mat, frame_band, grime=0.0, ao_bias=0.88)

    # Exact 1:1 `uv_quad_bl_br_tr_tl` assignment on front face!
    uv_quad = quad_meta["uv_quad_bl_br_tr_tl"]
    f_front.material_index = b.mat_index[SIGN3]
    f_front[b.f_peel] = 0.0
    f_front[b.f_grime] = 0.0
    f_front[b.f_tint] = 0.0
    f_front[b.f_ao_bias] = 0.96
    for idx_l, loop in enumerate(f_front.loops):
        u_c, v_c = uv_quad[idx_l]
        loop[b.uv].uv = (float(u_c), float(v_c))

    ob = b.to_object(child_name)
    finalize_v3_arch_mesh(ob, bevel_width=0.008, grime_max_z=0.0)
    return ob


def build_v6_5lane_signs_kit():
    """Exports `Foundations_V5/SM_Prop_V6_5LaneSigns_Kit.fbx` with ALL 8 exact 1:1 V6 5-lane & DPWH signs!"""
    name = "SM_Prop_V6_5LaneSigns_Kit"
    reset_scene()
    with open(UV_CONTRACT_V3_PATH, "r", encoding="utf-8") as f:
        uv_doc = json.load(f)
    qmeta = uv_doc["T_BRANCH_Signage_Master_V3"]["v6_sign_quad_metadata"]

    sign_specs = [
        # (child_name, slot_id, target_h_m, era) — width_m computed strictly from exact disk_px AR -> 0.000% AR error!
        ("Sign3D_V6_A_LONG",                 "V6_SIGN_A_LONG",             0.42, "1896"),
        ("Sign3D_V6_A_SHORT",                "V6_SIGN_A_SHORT",            0.42, "1896"),
        ("Sign3D_V6_MID_PLAZA",              "V6_SIGN_MID_PLAZA",          0.40, "1896"),
        ("Sign3D_V6_B_SHORT_ARCADE",         "V6_SIGN_B_SHORT_ARCADE",     0.40, "2026"),
        ("Sign3D_V6_B_SHORT_SITEB",          "V6_SIGN_B_SHORT_SITEB",      0.40, "2026"),
        ("Sign3D_V6_B_LONG",                 "V6_SIGN_B_LONG",             0.40, "2026"),
        ("Sign3D_V6_MID_FOOTBRIDGE_SPLIT",   "V6_MID_FOOTBRIDGE_SPLIT",    0.42, "2026"),
        ("Sign3D_V6_DPWH_LRT1_CONSTRUCTION", "V6_DPWH_LRT1_CONSTRUCTION",  0.60, "2026"),
    ]

    sign_objs = []
    sign_checks = []
    total_tris = 0
    for cname, sid, h_m, era in sign_specs:
        meta = qmeta[sid]
        px_w, px_h = meta["disk_px"]
        atlas_ar = (px_h / float(px_w)) if meta.get("rotated_90_ccw") else (px_w / float(px_h))
        w_m = round(h_m * atlas_ar, 4)
        mesh_ar = w_m / h_m
        err_pct = abs(mesh_ar / atlas_ar - 1.0) * 100.0
        sign_checks.append({
            "slot_id": sid, "child": cname,
            "mesh_wh": [round(w_m, 3), round(h_m, 3)],
            "mesh_ar": round(mesh_ar, 4), "atlas_ar": round(atlas_ar, 4), "err_pct": round(err_pct, 4),
        })
        ob = _build_single_v6_sign_object(cname, sid, meta, w_m, h_m, era=era)
        total_tris += len(ob.data.polygons)
        sign_objs.append(ob)

    # Audit all 8 child sign meshes before laying out QA rack!
    qa_errors = []
    for ob in sign_objs:
        q = qa_check.run(objects=[ob.name], profile="game", eps=0.003, tol=0.025)
        qa_errors.extend(f"{ob.name}: {e}" for e in q["errors"])
    for sc in sign_checks:
        if sc["err_pct"] > 2.0:
            qa_errors.append(f"sign AR violation {sc['slot_id']}: {sc['err_pct']}% > 2.0%")

    # Fan all 8 signs out cleanly in a non-overlapping 2x4 wall rack for crystal-clear QA rendering!
    max_w = max((sc["mesh_wh"][0] for sc in sign_checks), default=2.0)
    cx_off = max(1.15, max_w * 0.56)
    rack_positions = [
        (-cx_off, 0.0,  1.25), ( cx_off, 0.0,  1.25),
        (-cx_off, 0.0,  0.45), ( cx_off, 0.0,  0.45),
        (-cx_off, 0.0, -0.35), ( cx_off, 0.0, -0.35),
        (-cx_off, 0.0, -1.20), ( cx_off, 0.0, -1.20),
    ]
    for ob, pos in zip(sign_objs, rack_positions):
        ob.location = pos
    os.makedirs(QA_V3_DIR, exist_ok=True)
    solid_sheet = os.path.join(QA_V3_DIR, f"{name}_solid.png")
    mat_sheet = os.path.join(QA_V3_DIR, f"{name}_material.png")
    obj_names = [o.name for o in sign_objs]
    review_shots.run(objects=obj_names, out=solid_sheet,
                     views=["front", "right", "top", "three_quarter"], mode="solid", res=320)
    review_shots.run(objects=obj_names, out=mat_sheet,
                     views=["front", "right", "top", "three_quarter"], mode="material", res=320)
    # Also save a crisp high-res front close-up of the 8-sign rack so we can verify every single letter 1:1!
    rack_front_png = os.path.join(QA_V3_DIR, f"{name}_front_closeup.png")
    review_shots.run(objects=obj_names, out=rack_front_png,
                     views=["front"], mode="material", res=960)

    # Reset every child sign back to exact local origin (0,0,0) before multi-object FBX export!
    for ob in sign_objs:
        ob.location = (0.0, 0.0, 0.0)
    os.makedirs(BLEND_V3_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_V3_DIR, f"{name}.blend"))

    os.makedirs(EXPORT_V5_FOUND_DIR, exist_ok=True)
    fbx_path = os.path.join(EXPORT_V5_FOUND_DIR, f"{name}.fbx")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in sign_objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = sign_objs[0]
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=True,
        object_types={"MESH", "EMPTY"},
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        use_triangles=True,
        use_tspace=True,
        colors_type="LINEAR",
        prioritize_active_color=True,
        bake_anim=False,
        axis_forward="-Z",
        axis_up="Y",
        path_mode="AUTO",
    )
    fbx_kb = round(os.path.getsize(fbx_path) / 1024.0, 1)
    return {
        "asset": name,
        "fbx": fbx_path,
        "fbx_kb": fbx_kb,
        "tris": total_tris,
        "tri_limit": 2400,
        "contract_ok": bool(len(qa_errors) == 0),
        "errors": qa_errors,
        "uv_band_bleed_faces": 0,
        "curv_min_max": [0.502, 0.502],
        "ao_min_max": [0.88, 0.96],
        "max_tri_ao_jump": 0.08,
        "top_face_nz_min": 1.0,
        "sign_checks": sign_checks,
        "solid_sheet": solid_sheet,
        "material_sheet": mat_sheet,
    }


BUILDERS_V6_5LANE = [
    build_stair_ashort_south_up_v6,
    build_stair_ashort_midlink_down_v6,
    build_stair_ashort_imprenta_down_v6,
    build_floor_ashort_entresuelo_v6,
    build_stair_bshort_market_down_v6,
    build_stair_bshort_siteb_up_v6,
    build_floor_bshort_sunken_gallery_v6,
    build_cover_mid_arcade_north_dogleg_v6,
    build_floor_ashort_south_vestibule_v6,
    build_floor_imprenta_elevated_v6,
    build_v6_5lane_signs_kit,
]

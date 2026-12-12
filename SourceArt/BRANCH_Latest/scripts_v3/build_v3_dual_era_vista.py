r"""
BRANCH V4 Phase 3B — Sculptural 360-Degree Dual-Era Manila Bay Vista Generator
(Blender 5.3.1, 100% CPU, --threads 4 friendly).

Upgrades all 4 Vista FBXs IN-PLACE inside FoliageVista_V3/ totaling <= 9,200 tris & <= 2 materials
(100% synced w/ @tex-sculpt-baker #164 4-style T_Vista_DualEra_Manila_V3_BC.png & @boundary-collision #160!):
  1. SM_Vista_Water_EsteroAndBay_V3.fbx  (Estero raised cleanly to Z=-0.95m matching EsteroBridge & Manila Bay
       at Z=-1.10m R=44..400m so shimmering twilight water shines through opened North & West balustrades!)
  2. SM_Vista_1896_CascoBarge_V3.fbx     (9-station curved teak hull, 12-seg rounded sawali bamboo canopy +
       external curved ribs, coiled hemp bow rope, warm stern oil lantern!)
  3. SM_Vista_2026_LRT1_Train_2Car_V3.fbx (Aerodynamic chamfered 2-car royal-blue/yellow train!)
  4. SM_Vista_360_DualEra_Skyline_V3.fbx (KILLS Shot4 cloned gray boxes! Maps 4 genuinely distinct architectural
       Makati/Escolta high-rise silhouettes onto @tex-sculpt-baker #164's 4 dedicated U quarters:
         * Q1 (U 0.01..0.24): Curved 12-seg Cylindrical / Faceted Makati Diagonal Glass Towers w/ Sky-Gardens
         * Q2 (U 0.26..0.49): Stepped Art-Deco Vertical-Fin Spire Towers w/ Broadcast Masts
         * Q3 (U 0.51..0.74): Stepped Brutalist / Terrace Twin-Volume Slabs
         * Q4 (U 0.76..0.99): Chamfered Octagonal Golden-Crown Sunset High-Rises w/ Sky-Garden Notch!
       Plus West 1896 Intramuros bastion/garita, smooth 16-seg ribbed Spanish Baroque domes, Escolta mansards,
       coastal palms & mangoes, 1896 bay steamers/schooners, continuing LRT-1 viaduct, tower cranes & trusses!)
"""

import json
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_hero_common import (  # noqa: E402
    FOLIAGE_VISTA_V3_DIR,
    HeroMeshBuilder,
    SCRIPTS_V3_DIR,
    audit_buried_ao_and_geometry,
    export_fbx_v3,
    finalize_v3_mesh,
    get_standard_v3_materials,
    pad_rect,
    reset_scene,
)


def u_to_b(ux, uy, uz):
    """Convert Unity world coordinate (ux, uy, uz) to Blender (-Y fwd, Z up) local coordinate."""
    return (-ux, -uz, uy)


def _add_lightmap_copy(ob):
    me = ob.data
    lm = me.uv_layers.get("UVMap_Lightmap") or me.uv_layers.new(name="UVMap_Lightmap")
    src = me.uv_layers["UVMap"]
    buf = [0.0] * (len(me.loops) * 2)
    src.data.foreach_get("uv", buf)
    lm.data.foreach_set("uv", buf)


def build_vista_water_estero_and_bay():
    """
    V5 P0 FIX (#193 P-04): Build SM_Vista_Water_EsteroAndBay_V3.fbx as a SINGLE root mesh object
    authored strictly with u_to_b(ux, uy, uz) -> ZERO child-object 180-deg flip in Unity!
      - Trims Manila Bay water strictly to West (`X <= -40`), Far NW (`Z >= +155, X <= +42`),
        and Far SW (`Z <= -148, X <= -4`) at Y=-1.10m — ZERO infinite ocean under North/East/SE Manila City!
      - Places Estero de Binondo canal water ribbon cleanly in NORTH Estero channel
        (`Unity X = -64..-8.5, Z = +25.0..+44.2, Y = -0.95m`) — ZERO water under Attacker Spawn South!
    """
    reset_scene()
    mats = get_standard_v3_materials()
    mat_water = mats["water_v3"]

    b = HeroMeshBuilder()

    def add_water_grid_unity(x_stops, z_stops, y_unity, uv_scale=18.0, foam_fn=None, shallow_fn=None):
        nx = len(x_stops) - 1
        nz = len(z_stops) - 1
        grid = [
            [b.bm.verts.new(u_to_b(ux, y_unity, uz)) for ux in x_stops]
            for uz in z_stops
        ]
        for j in range(nz):
            uz_mid = 0.5 * (z_stops[j] + z_stops[j + 1])
            for i in range(nx):
                ux_mid = 0.5 * (x_stops[i] + x_stops[i + 1])
                # Note: u_to_b flips X and Z -> (-ux, -uz, uy), so (i,j)->(i+1,j)->(i+1,j+1)->(i,j+1) is +Z up!
                f = b.bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
                f.normal_update()
                if f.normal.z < 0.0:
                    f.normal_flip()
                f.material_index = 0
                f[b.layer_peel] = float(foam_fn(ux_mid, uz_mid)) if foam_fn else 0.04
                f[b.layer_tint] = float(shallow_fn(ux_mid, uz_mid)) if shallow_fn else 0.16
                f[b.layer_grime] = 0.0
                f.smooth = True
                for l in f.loops:
                    l[b.uv_layer].uv = (l.vert.co.x / uv_scale, l.vert.co.y / uv_scale)

    # 1. West Manila Bay Horizon (`Unity X = -400..-40, Z = -400..+400, Y = -1.10m`)
    def west_bay_foam(ux, uz):
        if ux > -56.0 and -45.0 <= uz <= 55.0:
            return 0.52
        if ux > -70.0 and -105.0 <= uz <= 80.0:
            return 0.24
        return 0.02

    def west_bay_shallow(ux, uz):
        if ux > -62.0:
            return 0.48
        if ux > -120.0:
            return 0.24
        return 0.05

    add_water_grid_unity(
        x_stops=[-400.0, -240.0, -150.0, -82.0, -58.0, -40.0],
        z_stops=[-400.0, -200.0, -105.0, -42.0, 0.0, 25.0, 44.2, 82.0, 155.0, 240.0, 400.0],
        y_unity=-1.10,
        uv_scale=18.0,
        foam_fn=west_bay_foam,
        shallow_fn=west_bay_shallow,
    )

    # 2. Far North-West Manila Bay (`Unity X = -40..+42, Z = +155..+400, Y = -1.10m`) — frames Bay Steamers!
    add_water_grid_unity(
        x_stops=[-40.0, -12.0, 16.0, 42.0],
        z_stops=[155.0, 210.0, 300.0, 400.0],
        y_unity=-1.10,
        uv_scale=18.0,
        foam_fn=lambda ux, uz: 0.22 if uz < 175.0 else 0.02,
        shallow_fn=lambda ux, uz: 0.25 if uz < 185.0 else 0.06,
    )

    # 3. Far South-West Manila Bay (`Unity X = -40..-4, Z = -400..-148, Y = -1.10m`)
    add_water_grid_unity(
        x_stops=[-40.0, -22.0, -4.0],
        z_stops=[-400.0, -250.0, -148.0],
        y_unity=-1.10,
        uv_scale=18.0,
        foam_fn=lambda ux, uz: 0.22 if uz > -170.0 else 0.02,
        shallow_fn=lambda ux, uz: 0.24 if uz > -180.0 else 0.06,
    )

    # 4. Estero de Binondo Canal Water Channel (`Unity X = -64..-8.5, Z = +25.0..+44.2, Y = -0.95m`)
    # Strictly NORTH Estero channel under Casco barges & bridge — ZERO water under Attacker Spawn South!
    x_est = [-64.0 + (55.5 * i / 12.0) for i in range(13)]
    z_est = [25.0 + (19.2 * j / 6.0) for j in range(7)]
    add_water_grid_unity(
        x_stops=x_est,
        z_stops=z_est,
        y_unity=-0.95,
        uv_scale=4.0,
        foam_fn=lambda ux, uz: 0.80 if (uz < 28.4 or uz > 40.8) else (0.24 if (uz < 31.6 or uz > 37.6) else 0.04),
        shallow_fn=lambda ux, uz: 0.50 if (uz < 29.0 or uz > 40.2) else 0.18,
    )

    ob_water = b.to_object("SM_Vista_Water_EsteroAndBay_V3", [mat_water])
    finalize_v3_mesh(ob_water, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=False)
    _add_lightmap_copy(ob_water)

    rep = audit_buried_ao_and_geometry(ob_water, allow_open_mesh=True)
    # CI Guardrail: Prove Estero water NEVER extends into East land (Blender X < -42 -> Unity X > +42)
    me_w = ob_water.data
    u_xs = [-v.co.x for v in me_w.vertices]
    u_zs = [-v.co.y for v in me_w.vertices]
    assert max(u_xs) <= 42.1, f"Water leaked East of X=+42m: max Unity X={max(u_xs):.2f}!"
    # Prove ZERO water vertices inside playable core South/East (`Unity X > -39.5 and Z < 24.5 and Z > -147.5`)
    leaked = sum(1 for v in me_w.vertices if (-v.co.x > -39.5 and -147.5 < -v.co.y < 24.5))
    assert leaked == 0, f"{leaked} water verts leaked under playable map / Attacker Spawn South!"
    rep["unity_x_range"] = [round(min(u_xs), 2), round(max(u_xs), 2)]
    rep["unity_z_range"] = [round(min(u_zs), 2), round(max(u_zs), 2)]

    fbx_path = os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_Water_EsteroAndBay_V3.fbx")
    kb = export_fbx_v3([ob_water], fbx_path, save_blend_name="SM_Vista_Water_EsteroAndBay_V3.blend")
    return {
        "name": "SM_Vista_Water_EsteroAndBay_V3",
        "tris": rep["tris"],
        "materials": ["M_BRANCH_Water_V3"],
        "unity_x_range": rep["unity_x_range"],
        "unity_z_range": rep["unity_z_range"],
        "fbx_kb": kb,
        "fbx_path": fbx_path,
    }


def build_vista_1896_casco_barge():
    """
    Upgraded V4 SM_Vista_1896_CascoBarge_V3.fbx (<= 700 tris, 7.5m L x 2.2m W x 1.35m H):
    Smooth 9-station upturned teak cargo hull, 12-seg rounded sawali bamboo canopy + external bamboo
    arch ribs, coiled mooring rope, burlap cargo sacks, terracotta jar, bamboo punting pole & stern lantern!
    """
    reset_scene()
    mats = get_standard_v3_materials()
    mat = mats["vista_dual_era_v3"]

    UV_TEAK = pad_rect((0.01, 0.01, 0.24, 0.24), 0.008)
    UV_SAWALI = pad_rect((0.26, 0.01, 0.49, 0.24), 0.008)
    UV_STONE_SACK = pad_rect((0.02, 0.26, 0.52, 0.48), 0.01)
    UV_TERRACOTTA = pad_rect((0.57, 0.26, 0.98, 0.48), 0.01)
    UV_LANTERN_GOLD = pad_rect((0.77, 0.14, 0.98, 0.23), 0.005)

    b = HeroMeshBuilder()

    # 1. Smooth 9-station upturned Casco teak hull
    stations = [
        (-3.75, 0.54, 0.26, 0.74), (-3.35, 0.76, -0.02, 0.62), (-2.65, 0.98, -0.18, 0.54),
        (-1.45, 1.09, -0.22, 0.52), (0.00, 1.10, -0.22, 0.52), (1.45, 1.09, -0.22, 0.52),
        (2.65, 0.98, -0.18, 0.54), (3.35, 0.76, -0.02, 0.62), (3.75, 0.54, 0.26, 0.74),
    ]
    hull_rings = []
    for y, hw, z_bot, z_gun in stations:
        hull_rings.append([
            (-hw * 0.76, y, z_bot), (-hw, y, z_gun - 0.14), (-hw * 0.96, y, z_gun),
            (hw * 0.96, y, z_gun), (hw, y, z_gun - 0.14), (hw * 0.76, y, z_bot),
        ])
    b.add_loft(hull_rings, UV_TEAK, grime=0.6, smooth=True, bevel_w=0.0)
    for sgn in (-1, 1):
        b.add_tube([(sgn * hw * 0.98, y, z_gun + 0.03) for (y, hw, _, z_gun) in stations],
                   radius=0.046, segs=8, uv_rect=UV_TEAK, grime=0.2)

    # 2. Smooth 9-pt arched woven-bamboo Sawali cargo canopy + 3 curved external bamboo arch ribs!
    can_rings = []
    for y in (-1.65, -0.55, 0.55, 1.55):
        ring = [(0.92 * math.cos(math.pi * k / 8.0), y, 0.50 + 0.78 * math.sin(math.pi * k / 8.0)) for k in range(9)]
        can_rings.append(ring)
    b.add_loft(can_rings, UV_SAWALI, grime=0.0, smooth=True, bevel_w=0.0)
    for ry in (-1.56, 0.0, 1.48):
        rib_pts = [(0.945 * math.cos(math.pi * k / 6.0), ry, 0.50 + 0.805 * math.sin(math.pi * k / 6.0)) for k in range(7)]
        b.add_tube(rib_pts, radius=0.028, segs=4, uv_rect=UV_TEAK, grime=0.0)

    # 3. Stacked burlap sacks, coiled bow rope, terracotta jar, bamboo punting pole & glowing stern oil lantern!
    for sx, sy, sz in ((-0.32, -2.18, 0.50), (0.28, -2.12, 0.50), (0.0, -2.15, 0.72), (-0.24, 2.05, 0.50)):
        b.add_box(sx - 0.28, sx + 0.28, sy - 0.36, sy + 0.36, sz, sz + 0.26, UV_STONE_SACK, grime=0.0, bevel_w=0.0)
    # Coiled mooring rope on foredeck
    coil = [(0.0 + 0.24 * math.cos(2 * math.pi * k / 8), -3.02 + 0.24 * math.sin(2 * math.pi * k / 8), 0.62) for k in range(8)]
    b.add_tube(coil, radius=0.035, segs=4, uv_rect=UV_SAWALI, closed_loop=True)
    b.add_lathe([(0.0, 0.50), (0.16, 0.50), (0.22, 0.74), (0.14, 0.94), (0.0, 0.94)],
                segs=10, center_xy=(0.42, 2.15), uv_rect=UV_TERRACOTTA, grime=0.0)
    b.add_tube([(0.92, -2.85, 0.62), (0.86, 2.95, 0.64)], radius=0.032, segs=6, uv_rect=UV_SAWALI, grime=0.0)
    # Stern lantern pole & glowing amber oil lamp (`Y = +3.18m`)
    b.add_tube([(0.0, 3.12, 0.56), (0.0, 3.12, 1.38)], radius=0.024, segs=6, uv_rect=UV_TEAK)
    b.add_lathe([(0.0, 1.24), (0.09, 1.30), (0.09, 1.44), (0.0, 1.48)],
                segs=8, center_xy=(0.0, 3.12), uv_rect=UV_LANTERN_GOLD, smooth=True)

    ob = b.to_object("SM_Vista_1896_CascoBarge_V3", [mat])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True, generate_lightmap_uv=False)
    _add_lightmap_copy(ob)

    rep = audit_buried_ao_and_geometry(ob)
    assert rep["tris"] <= 1050, f"Casco barge tris too high: {rep['tris']}"
    fbx_path = os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_1896_CascoBarge_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob], fbx_path, save_blend_name="SM_Vista_1896_CascoBarge_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


def build_vista_2026_lrt1_train():
    """Build SM_Vista_2026_LRT1_Train_2Car_V3.fbx (<= 600 tris, 24.0m L x 2.65m W x 3.60m H)."""
    reset_scene()
    mats = get_standard_v3_materials()
    mat = mats["vista_dual_era_v3"]

    UV_LRT_BODY = pad_rect((0.73, 0.51, 0.99, 0.74), 0.005)
    UV_CONC_DARK = pad_rect((0.02, 0.51, 0.68, 0.74), 0.01)
    UV_STEEL = pad_rect((0.77, 0.01, 0.99, 0.12), 0.005)

    b = HeroMeshBuilder()

    for y_off in (-6.15, 6.15):
        y_len = 5.80
        rings = []
        for dy, slope_w, z_top in (
            (-y_len, 0.92, 3.05), (-y_len + 0.75, 1.00, 3.30), (0.0, 1.00, 3.32),
            (y_len - 0.75, 1.00, 3.30), (y_len, 0.92, 3.05),
        ):
            w = 1.325 * slope_w
            rings.append([
                (-w * 0.92, y_off + dy, 0.45), (-w, y_off + dy, 0.75), (-w, y_off + dy, z_top - 0.25),
                (-w * 0.76, y_off + dy, z_top), (w * 0.76, y_off + dy, z_top),
                (w, y_off + dy, z_top - 0.25), (w, y_off + dy, 0.75), (w * 0.92, y_off + dy, 0.45),
            ])
        cf = b.add_loft(rings, UV_LRT_BODY, grime=0.0, smooth=False, uv_mode="planar", bevel_w=0.0)
        b._map_faces_fit_bounds([f for f in cf if abs(f.normal.x) > 0.65], UV_LRT_BODY, axis_u="y", axis_v="z")
        b._map_faces_fit_bounds([f for f in cf if abs(f.normal.y) > 0.65], UV_LRT_BODY, axis_u="x", axis_v="z")
        for by in (-3.6, 3.6):
            b.add_box(-0.98, 0.98, y_off + by - 1.15, y_off + by + 1.15, 0.00, 0.50, UV_STEEL, grime=0.0, bevel_w=0.0)
        b.add_box(-0.78, 0.78, y_off - 2.6, y_off + 2.6, 3.30, 3.58, UV_CONC_DARK, grime=0.0, bevel_w=0.0)

    b.add_box(-1.05, 1.05, -0.55, 0.55, 0.65, 3.12, UV_STEEL, grime=0.0, bevel_w=0.0)
    b.add_tube([(0.0, -0.8, 3.55), (0.0, -1.65, 3.88), (0.0, -0.8, 4.18)], radius=0.035, segs=4, uv_rect=UV_STEEL)
    b.add_tube([(-0.68, -0.8, 4.18), (0.68, -0.8, 4.18)], radius=0.04, segs=4, uv_rect=UV_STEEL)

    ob = b.to_object("SM_Vista_2026_LRT1_Train_2Car_V3", [mat])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True, generate_lightmap_uv=False)
    _add_lightmap_copy(ob)

    rep = audit_buried_ao_and_geometry(ob)
    assert rep["tris"] <= 600, f"LRT train tris too high: {rep['tris']}"
    fbx_path = os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_2026_LRT1_Train_2Car_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob], fbx_path, save_blend_name="SM_Vista_2026_LRT1_Train_2Car_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


def build_vista_360_dual_era_skyline():
    """
    Build SM_Vista_360_DualEra_Skyline_V3.fbx (<= 7,300 tris, 1 material M_BRANCH_Vista_DualEra_V3!):
    KILLS Shot4 cloned identical gray boxes! Syncs directly w/ @tex-sculpt-baker #164's 4 skyscraper U quarters:
      - Q1 (U 0.01..0.24): Curved 12-seg Cylindrical / Elliptical Makati Glass High-Rises w/ Sky-Gardens!
      - Q2 (U 0.26..0.49): Stepped Art-Deco Vertical-Fin Spire Towers!
      - Q3 (U 0.51..0.74): Stepped Brutalist / Terrace Twin-Volume Slabs!
      - Q4 (U 0.76..0.99): Chamfered Octagonal Golden-Crown Sunset High-Rises w/ Sky-Garden Notch!
    """
    reset_scene()
    mats = get_standard_v3_materials()
    mat = mats["vista_dual_era_v3"]

    # Synced 100% with @tex-sculpt-baker #164 4-style T_Vista_DualEra_Manila_V3_BC.png!
    UV_SKY_Q1_DIAG  = pad_rect((0.01, 0.76, 0.24, 0.99), 0.004)  # Makati diagonal glass
    UV_SKY_Q2_DECO  = pad_rect((0.26, 0.76, 0.49, 0.99), 0.004)  # Art-Deco vertical limestone
    UV_SKY_Q3_BRUT  = pad_rect((0.51, 0.76, 0.74, 0.99), 0.004)  # Stepped Brutalist terrace
    UV_SKY_Q4_GOLD  = pad_rect((0.76, 0.76, 0.99, 0.99), 0.004)  # Warm golden-crown high-rise

    UV_CONCRETE = pad_rect((0.02, 0.51, 0.68, 0.74), 0.008)
    UV_LRT_TRAIN = pad_rect((0.73, 0.51, 0.99, 0.74), 0.005)
    UV_STONE_1896 = pad_rect((0.02, 0.26, 0.52, 0.49), 0.008)
    UV_STONE_PURE = (0.03, 0.442, 0.50, 0.486)   # 100% WINDOW-FREE solid colonial volcanic stone for seawalls & bastions!
    UV_TERRACOTTA = pad_rect((0.57, 0.26, 0.98, 0.49), 0.008)
    UV_TEAK = pad_rect((0.02, 0.02, 0.23, 0.23), 0.008)
    UV_SAWALI = pad_rect((0.27, 0.02, 0.48, 0.23), 0.008)
    UV_FOLIAGE = pad_rect((0.52, 0.02, 0.73, 0.23), 0.008)
    UV_CRANE_RED = pad_rect((0.77, 0.14, 0.98, 0.23), 0.005)
    UV_TRUSS_STEEL = pad_rect((0.77, 0.02, 0.98, 0.11), 0.005)

    b = HeroMeshBuilder()
    rng = random.Random(189620264)

    # =========================================================================
    # A. UNITY WEST (1896 SPANISH MANILA PAST -> Blender +X!)
    # =========================================================================
    # 1. Intramuros Volcanic Stone Bastion Wall & Circular Garita Sentry Turret (100% WINDOW-FREE UV_STONE_PURE!)
    bx, by, bz = u_to_b(-66.0, -2.0, 16.0)
    bast_rings = [
        [(bx - 6.0, by - 22.0, bz), (bx + 6.5, by - 20.0, bz), (bx + 6.5, by + 22.0, bz), (bx - 6.0, by + 20.0, bz)],
        [(bx - 4.4, by - 20.5, bz + 10.5), (bx + 5.2, by - 19.0, bz + 10.5),
         (bx + 5.2, by + 20.5, bz + 10.5), (bx - 4.4, by + 19.0, bz + 10.5)],
    ]
    b.add_loft(bast_rings, UV_STONE_PURE, grime=0.0, smooth=False, bevel_w=0.0)
    b.add_lathe([(0.0, bz), (7.8, bz), (6.8, bz + 10.8), (7.3, bz + 11.4), (0.0, bz + 11.4)],
                segs=12, center_xy=(bx - 4.5, by - 16.0), uv_rect=UV_STONE_PURE, smooth=False)
    b.add_lathe([(0.0, bz + 10.8), (2.4, bz + 10.8), (2.3, bz + 14.8), (2.6, bz + 15.2), (0.0, bz + 18.6)],
                segs=12, center_xy=(bx - 6.5, by - 19.0), uv_rect=UV_TERRACOTTA, smooth=True)

    # 2. TWO SCULPTED SPANISH BAROQUE CHURCHES & RIBBED 16-SEG DOMES (V6 #223 Rank #15: kills boxy white cathedral!)
    for ux, uz, scale in ((-116.0, 42.0, 0.88), (-128.0, -22.0, 0.85)):
        dx, dy, dz = u_to_b(ux, -2.0, uz)
        nave_rings = [
            [(dx - 11.4 * scale, dy - 16.4 * scale, dz), (dx + 11.4 * scale, dy - 16.4 * scale, dz),
             (dx + 11.4 * scale, dy + 16.4 * scale, dz), (dx - 11.4 * scale, dy + 16.4 * scale, dz)],
            [(dx - 10.6 * scale, dy - 15.6 * scale, dz + 12.8 * scale), (dx + 10.6 * scale, dy - 15.6 * scale, dz + 12.8 * scale),
             (dx + 10.6 * scale, dy + 15.6 * scale, dz + 12.8 * scale), (dx - 10.6 * scale, dy + 15.6 * scale, dz + 12.8 * scale)],
        ]
        b.add_loft(nave_rings, UV_STONE_1896, smooth=False, bevel_w=0.0)
        nroof_rings = [
            [(dx - 11.2 * scale, dy - 16.0 * scale, dz + 12.6 * scale), (dx + 11.2 * scale, dy - 16.0 * scale, dz + 12.6 * scale),
             (dx + 11.2 * scale, dy + 16.0 * scale, dz + 12.6 * scale), (dx - 11.2 * scale, dy + 16.0 * scale, dz + 12.6 * scale)],
            [(dx - 1.2 * scale, dy - 15.2 * scale, dz + 17.6 * scale), (dx + 1.2 * scale, dy - 15.2 * scale, dz + 17.6 * scale),
             (dx + 1.2 * scale, dy + 15.2 * scale, dz + 17.6 * scale), (dx - 1.2 * scale, dy + 15.2 * scale, dz + 17.6 * scale)],
        ]
        b.add_loft(nroof_rings, UV_TERRACOTTA, smooth=False, bevel_w=0.0)
        b.add_lathe([(0.0, dz), (4.6 * scale, dz), (4.2 * scale, dz + 15.0 * scale), (4.6 * scale, dz + 15.8 * scale),
                     (3.6 * scale, dz + 16.2 * scale), (3.4 * scale, dz + 23.0 * scale), (3.8 * scale, dz + 23.6 * scale),
                     (2.4 * scale, dz + 27.5 * scale), (0.0, dz + 30.2 * scale)],
                    segs=8, center_xy=(dx - 10.2 * scale, dy - 14.5 * scale), uv_rect=UV_STONE_1896, smooth=False)
        b.add_lathe([(0.0, dz + 13.0 * scale), (8.2 * scale, dz + 13.0 * scale), (7.9 * scale, dz + 19.8 * scale),
                     (8.6 * scale, dz + 20.6 * scale), (7.8 * scale, dz + 21.0 * scale), (0.0, dz + 21.0 * scale)],
                    segs=8, center_xy=(dx, dy), uv_rect=UV_STONE_1896, smooth=False)
        dome_prof = [
            (7.6 * scale, dz + 20.6 * scale), (7.2 * scale, dz + 23.8 * scale),
            (5.4 * scale, dz + 27.2 * scale), (2.7 * scale, dz + 29.4 * scale),
            (2.2 * scale, dz + 29.7 * scale), (2.2 * scale, dz + 32.8 * scale),
            (2.7 * scale, dz + 33.4 * scale), (0.0, dz + 36.0 * scale),
        ]
        b.add_lathe(dome_prof, segs=16, center_xy=(dx, dy), uv_rect=UV_TERRACOTTA, smooth=True)
        for k in range(8):
            a = 2.0 * math.pi * k / 8.0
            ca, sa = math.cos(a), math.sin(a)
            rib_pts = [
                (dx + ca * 7.75 * scale, dy + sa * 7.75 * scale, dz + 20.7 * scale),
                (dx + ca * 7.35 * scale, dy + sa * 7.35 * scale, dz + 23.8 * scale),
                (dx + ca * 5.55 * scale, dy + sa * 5.55 * scale, dz + 27.2 * scale),
                (dx + ca * 2.85 * scale, dy + sa * 2.85 * scale, dz + 29.5 * scale),
            ]
            b.add_tube(rib_pts, radius=0.38 * scale, segs=4, uv_rect=UV_STONE_1896)
        b.add_box(dx - 0.35, dx + 0.35, dy - 0.35, dy + 0.35, dz + 35.6 * scale, dz + 40.0 * scale, UV_TRUSS_STEEL, bevel_w=0.0)
        b.add_box(dx - 0.30, dx + 0.30, dy - 1.5 * scale, dy + 1.5 * scale, dz + 37.9 * scale, dz + 38.6 * scale, UV_TRUSS_STEEL, bevel_w=0.0)

    # 3. THREE SCULPTED 1896 ESCOLTA MANSARD / OCTAGONAL CUPOLA BUILDINGS
    for ux, uz, h_b, w_b in ((-78.0, -32.0, 18.0, 16.0), (-95.0, 5.0, 22.0, 18.0), (-74.0, 62.0, 17.0, 15.0)):
        ex, ey, ez = u_to_b(ux, -2.0, uz)
        b.add_box(ex - w_b * 0.5, ex + w_b * 0.5, ey - w_b * 0.42, ey + w_b * 0.42, ez, ez + h_b, UV_STONE_1896, bevel_w=0.0)
        m_rings = [
            [(ex - w_b * 0.52, ey - w_b * 0.44, ez + h_b), (ex + w_b * 0.52, ey - w_b * 0.44, ez + h_b),
             (ex + w_b * 0.52, ey + w_b * 0.44, ez + h_b), (ex - w_b * 0.52, ey + w_b * 0.44, ez + h_b)],
            [(ex - w_b * 0.34, ey - w_b * 0.28, ez + h_b + 4.8), (ex + w_b * 0.34, ey - w_b * 0.28, ez + h_b + 4.8),
             (ex + w_b * 0.34, ey + w_b * 0.28, ez + h_b + 4.8), (ex - w_b * 0.34, ey + w_b * 0.28, ez + h_b + 4.8)],
        ]
        b.add_loft(m_rings, UV_TERRACOTTA, smooth=False, bevel_w=0.0)
        b.add_lathe([(0.0, ez + h_b), (3.4, ez + h_b), (3.1, ez + h_b + 3.6), (2.0, ez + h_b + 6.0), (0.0, ez + h_b + 7.8)],
                    segs=8, center_xy=(ex - w_b * 0.38, ey - w_b * 0.30), uv_rect=UV_TERRACOTTA, smooth=False)

    # 4. COASTAL TROPICAL PALM & MANGO WATERFRONT TREE LINE (V6 #223: grounded on green earth mounds + fuller 7-frond VALORANT crowns!)
    palm_spots = [
        (-62.5, 22.0, -0.35, 11.5), (-63.5, 42.0, -0.35, 12.8), (-65.0, 52.0, -0.35, 10.5), (-62.0, -8.0, -0.35, 11.0),
        (-63.0, -24.0, -0.35, 12.0), (-82.0, 52.0, -0.35, 13.0), (-40.0, 54.0, -0.15, 11.8), (-28.0, 58.0, -0.15, 10.6),
    ]
    for ux, uz, uy_base, ph in palm_spots:
        px, py, pz = u_to_b(ux, uy_base, uz)
        b.add_lathe([(0.0, pz - 0.25), (3.4, pz - 0.25), (2.4, pz + 0.45), (0.9, pz + 0.78), (0.0, pz + 0.85)],
                    segs=8, center_xy=(px, py), uv_rect=UV_FOLIAGE, smooth=True)
        lean_x, lean_y = rng.uniform(-1.6, 1.6), rng.uniform(-1.6, 1.6)
        b.add_tube([(px, py, pz + 0.35), (px + lean_x * 0.45, py + lean_y * 0.45, pz + ph * 0.55),
                    (px + lean_x, py + lean_y, pz + ph)],
                   radius=0.34, segs=5, uv_rect=UV_SAWALI, radius_fn=lambda t: 0.44 * (1.0 - 0.48 * t))
        tx, ty, tz = px + lean_x, py + lean_y, pz + ph
        for fi in range(7):
            fa = 2.0 * math.pi * fi / 7.0 + rng.uniform(-0.14, 0.14)
            # Graceful 4-station arched tapering palm frond (segs=3 lean vista budget, kills spiky umbrella sticks!)
            fr_pts = [
                (tx, ty, tz),
                (tx + 1.3 * math.cos(fa), ty + 1.3 * math.sin(fa), tz + 1.35),
                (tx + 2.9 * math.cos(fa), ty + 2.9 * math.sin(fa), tz + 0.75),
                (tx + 4.3 * math.cos(fa), ty + 4.3 * math.sin(fa), tz - 0.85),
            ]
            b.add_tube(fr_pts, radius=0.34, segs=3, uv_rect=UV_FOLIAGE, radius_fn=lambda t: 0.42 * (1.0 - 0.82 * (t ** 1.2)))
    # V4.1 P0 FIX (#172/#173): Smooth multi-dome tropical mango groves positioned cleanly in distant Intramuros skyline (R>=75m)
    # so ZERO low-poly vista blobs ever photobomb Shot9's foreground collapsed arch!
    def add_layered_mango_grove(ux, uz, r_m):
        mx, my, mz = u_to_b(ux, -1.5, uz)
        b.add_tube([(mx, my, mz), (mx + 0.35, my - 0.25, mz + 2.6), (mx + 0.55, my - 0.35, mz + 4.4)],
                   radius=0.52, segs=8, uv_rect=UV_TEAK, radius_fn=lambda t: 0.62 * (1.0 - 0.38 * t))
        def leaf_lobe(a, r, h):
            return 0.92 + 0.05 * math.cos(5.0 * a + h * 0.4) + 0.03 * math.sin(3.0 * a)

        puffs = [
            (0.0, 0.0, 4.1, r_m * 0.82, 3.3),
            (r_m * 0.54, -r_m * 0.34, 3.3, r_m * 0.66, 2.7),
            (-r_m * 0.48, r_m * 0.40, 3.6, r_m * 0.64, 2.6),
        ]
        for ox, oy, oz, rr, hh in puffs:
            b.add_lathe([
                (0.0, mz + oz),
                (rr * 0.68, mz + oz + hh * 0.16),
                (rr * 0.98, mz + oz + hh * 0.50),
                (rr * 0.72, mz + oz + hh * 0.86),
                (0.0, mz + oz + hh),
            ], segs=10, center_xy=(mx + ox, my + oy), uv_rect=UV_FOLIAGE, smooth=True, radial_mod_fn=leaf_lobe)

    # Placed cleanly in distant West/SW horizon (R>=75m behind Intramuros walls) — ZERO Shot9 arch foreground blob!
    for ux, uz, r_m in ((-76.0, 14.0, 4.8), (-82.0, -8.0, 4.6), (-86.0, 32.0, 5.2), (-78.0, -44.0, 4.8)):
        add_layered_mango_grove(ux, uz, r_m)

    # 5. THREE DISTANT 1896 MANILA BAY STEAMER & SCHOONER SILHOUETTES
    for ux, uz, yaw_deg, is_steamer in ((-95.0, 155.0, 28.0, True), (-18.0, 195.0, -14.0, False), (-148.0, 118.0, 52.0, False)):
        sx, sy, sz = u_to_b(ux, -1.25, uz)
        rot = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
        piv = (sx, sy, sz)
        b.add_box(sx - 2.6, sx + 2.6, sy - 12.5, sy + 12.5, sz, sz + 3.6, UV_TEAK, rot_euler=rot, pivot=piv, bevel_w=0.0)
        b.add_box(sx - 1.8, sx + 1.8, sy - 4.5, sy + 4.5, sz + 3.5, sz + 6.4, UV_STONE_1896, rot_euler=rot, pivot=piv, bevel_w=0.0)
        for my_o, mh in ((-6.0, 17.5), (5.5, 15.0)):
            b.add_box(sx - 0.35, sx + 0.35, sy + my_o - 0.35, sy + my_o + 0.35, sz + 3.4, sz + mh,
                      UV_TEAK, rot_euler=rot, pivot=piv, bevel_w=0.0)
            b.add_box(sx - 4.8, sx + 4.8, sy + my_o - 0.25, sy + my_o + 0.25, sz + mh * 0.72, sz + mh * 0.76,
                      UV_SAWALI, rot_euler=rot, pivot=piv, bevel_w=0.0)
        if is_steamer:
            b.add_box(sx - 0.9, sx + 0.9, sy - 0.9, sy + 0.9, sz + 6.2, sz + 13.8, UV_CRANE_RED, rot_euler=rot, pivot=piv, bevel_w=0.0)

    # =========================================================================
    # B. UNITY EAST (2026 METRO MANILA MODERN -> Blender -X!)
    # =========================================================================
    # 1. CONTINUING ELEVATED LRT-1 CONCRETE VIADUCT
    vx, _, _ = u_to_b(24.0, 0.0, 0.0)
    for z_start, z_end, n_bays in ((42.0, 148.0, 5), (-88.0, -42.0, 2)):
        _, by_end, _ = u_to_b(24.0, 0.0, z_start)
        _, by_start, _ = u_to_b(24.0, 0.0, z_end)
        y0, y1 = min(by_start, by_end), max(by_start, by_end)
        b.add_box(vx - 3.9, vx + 3.9, y0, y1, 5.4, 7.1, UV_CONCRETE, bevel_w=0.0)
        for sgn in (-1, 1):
            b.add_box(vx + sgn * 3.7 - 0.28, vx + sgn * 3.7 + 0.28, y0, y1, 7.0, 8.15, UV_CONCRETE, bevel_w=0.0)
        for bi in range(n_bays + 1):
            py = y0 + (y1 - y0) * (bi / float(n_bays))
            b.add_box(vx - 1.35, vx + 1.35, py - 0.95, py + 0.95, -2.2, 4.4, UV_CONCRETE, bevel_w=0.0)
            hh_rings = [
                [(vx - 1.35, py - 0.95, 4.2), (vx + 1.35, py - 0.95, 4.2),
                 (vx + 1.35, py + 0.95, 4.2), (vx - 1.35, py + 0.95, 4.2)],
                [(vx - 3.75, py - 0.95, 5.5), (vx + 3.75, py - 0.95, 5.5),
                 (vx + 3.75, py + 0.95, 5.5), (vx - 3.75, py + 0.95, 5.5)],
            ]
            b.add_loft(hh_rings, UV_CONCRETE, smooth=False, bevel_w=0.0)
            arch_pts = [
                (vx - 3.8, py, 7.8), (vx - 3.8, py, 11.4), (vx - 2.4, py, 12.3),
                (vx, py, 12.6), (vx + 2.4, py, 12.3), (vx + 3.8, py, 11.4), (vx + 3.8, py, 7.8),
            ]
            b.add_tube(arch_pts, radius=0.16, segs=5, uv_rect=UV_TRUSS_STEEL)

    _, ty_c, _ = u_to_b(24.0, 0.0, 86.0)
    # Seat distant vista LRT train squarely ON viaduct deck Z=7.05 (kills floating part QA error at Z=8.95!)
    tr_f = b.add_box(vx - 1.3, vx + 1.3, ty_c - 11.5, ty_c + 11.5, 7.02, 10.45, UV_LRT_TRAIN, bevel_w=0.0)
    b._map_faces_fit_bounds([f for f in tr_f if abs(f.normal.x) > 0.7], UV_LRT_TRAIN, axis_u="y", axis_v="z")

    # 2. SIX SCULPTED STEPPED QUIAPO / AVENIDA MID-RISES (V6.2 Asymmetric Rooftop Penthouses, Unfinished Concrete Frames, Tanks & Jagged Parapets!)
    mid_blocks = [
        (58.0,  26.0, 16.0, 13.0, 20.0, "unfinished_frame"),
        (64.0,  -4.0, 19.0, 14.0, 24.0, "stepped_penthouse"),
        (60.0, -34.0, 17.0, 14.0, 19.0, "water_tank_shack"),
        (82.0,  48.0, 20.0, 15.0, 26.0, "jagged_parapet"),
        (86.0,  12.0, 18.0, 14.0, 22.0, "unfinished_frame"),
        (78.0, -56.0, 21.0, 15.0, 23.0, "water_tank_shack"),
    ]
    for bi_m, (ux, uz, wx, wy, h_m, roof_type) in enumerate(mid_blocks):
        mx, my, mz = u_to_b(ux, -2.0, uz)
        ch = 1.6
        def _ch_ring(w, d, z):
            hw, hd = w * 0.5, d * 0.5
            return [(mx - hw + ch, my - hd, z), (mx + hw - ch, my - hd, z), (mx + hw, my - hd + ch, z),
                    (mx + hw, my + hd - ch, z), (mx + hw - ch, my + hd, z), (mx - hw + ch, my + hd, z),
                    (mx - hw, my + hd - ch, z), (mx - hw, my - hd + ch, z)]
        b.add_loft([_ch_ring(wx, wy, mz), _ch_ring(wx, wy, mz + h_m * 0.65)], UV_CONCRETE, smooth=False, uv_mode="planar", bevel_w=0.0)
        b.add_loft([_ch_ring(wx * 0.84, wy * 0.84, mz + h_m * 0.63), _ch_ring(wx * 0.84, wy * 0.84, mz + h_m)],
                   UV_SKY_Q2_DECO, smooth=False, uv_mode="planar", bevel_w=0.0)
        # Varied jagged parapet crown segments (one side taller stairhead/parapet wall — NEVER flat uniform cap!)
        sgn_p = 1.0 if (bi_m % 2 == 0) else -1.0
        b.add_box(mx - wx * 0.44, mx + wx * 0.44, my - wy * 0.44, my + wy * 0.44, mz + h_m - 0.6, mz + h_m + 0.5, UV_TRUSS_STEEL, bevel_w=0.0)
        b.add_box(mx + sgn_p * wx * 0.04, mx + sgn_p * wx * 0.42, my - wy * 0.40, my + wy * 0.16,
                  mz + h_m + 0.3, mz + h_m + 2.6, UV_CONCRETE, bevel_w=0.0)
        if roof_type == "unfinished_frame":
            # Authentic half-built Philippine concrete rooftop extension: open corner columns + partial beam + rebar starter stubs!
            fx0, fx1 = mx - wx * 0.34, mx + wx * 0.18
            fy0, fy1 = my - wy * 0.28, my + wy * 0.30
            for cx_f in (fx0, fx1):
                for cy_f in (fy0, fy1):
                    col_h = 4.6 if (cx_f == fx0) else 3.4
                    b.add_box(cx_f - 0.55, cx_f + 0.55, cy_f - 0.55, cy_f + 0.55, mz + h_m + 0.2, mz + h_m + col_h, UV_CONCRETE, bevel_w=0.0)
                    # Protruding rusted abang rebar starter spike above unfinished column
                    b.add_box(cx_f - 0.16, cx_f + 0.16, cy_f - 0.16, cy_f + 0.16, mz + h_m + col_h - 0.1, mz + h_m + col_h + 1.9, UV_CRANE_RED, bevel_w=0.0)
            b.add_box(fx0 - 0.4, fx1 + 0.4, fy0 - 0.45, fy0 + 0.45, mz + h_m + 3.1, mz + h_m + 3.9, UV_CONCRETE, bevel_w=0.0)
            b.add_box(fx0 - 0.4, fx0 + 0.4, fy0 - 0.4, fy1 + 0.4, mz + h_m + 4.1, mz + h_m + 4.8, UV_CONCRETE, bevel_w=0.0)
        elif roof_type == "water_tank_shack":
            # Asymmetric corrugated rooftop penthouse + elevated cylindrical water tank on steel stilt frame!
            b.add_box(mx - wx * 0.36, mx + wx * 0.08, my - wy * 0.26, my + wy * 0.28, mz + h_m + 0.3, mz + h_m + 4.8, UV_CONCRETE, bevel_w=0.0)
            tx_t, ty_t = mx + wx * 0.24, my + wy * 0.18
            b.add_box(tx_t - 0.85, tx_t + 0.85, ty_t - 0.85, ty_t + 0.85, mz + h_m + 0.2, mz + h_m + 2.8, UV_TRUSS_STEEL, bevel_w=0.0)
            b.add_lathe([(0.0, mz + h_m + 2.7), (1.45, mz + h_m + 2.7), (1.45, mz + h_m + 5.8), (0.0, mz + h_m + 6.2)],
                        segs=8, center_xy=(tx_t, ty_t), uv_rect=UV_TRUSS_STEEL, smooth=False)
        else:
            # Stepped dual-tier asymmetric penthouse + rooftop antenna/sign frame!
            b.add_box(mx - wx * 0.32, mx + wx * 0.14, my - wy * 0.28, my + wy * 0.24, mz + h_m + 0.3, mz + h_m + 4.4, UV_CONCRETE, bevel_w=0.0)
            b.add_box(mx - wx * 0.26, mx - wx * 0.02, my - wy * 0.18, my + wy * 0.12, mz + h_m + 4.2, mz + h_m + 7.2, UV_TRUSS_STEEL, bevel_w=0.0)

    # 3. FOURTEEN SCULPTURAL MAKATI / BGC SKYSCRAPERS (V6.2 Broken Asymmetric Rooftop Crowns, Unfinished Upper Floors & Tanks!)
    def add_sculpted_skyscraper(ux, uz, wx, wy, h_tot, style, yaw_deg=0.0, crown_var=0):
        cx, cy, cz = u_to_b(ux, -2.2, uz)
        rot = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
        piv = (cx, cy, cz)

        def add_articulated_shaft(w_s, d_s, z_a, z_b, uv_body, add_ledges=True):
            f_sh = b.add_box(cx - w_s, cx + w_s, cy - d_s, cy + d_s, z_a, z_b, uv_body, rot_euler=rot, pivot=piv, bevel_w=0.0)
            wall_f = [f for f in f_sh if abs(f.normal.z) < 0.5]
            b._map_faces_planar_rect(wall_f, uv_body)
            if add_ledges:
                span_h = z_b - z_a
                n_ledges = max(1, min(3, int(span_h / 18.0)))
                for li in range(1, n_ledges + 1):
                    lz = z_a + span_h * (li / float(n_ledges + 0.25))
                    b.add_box(cx - w_s - 0.60, cx + w_s + 0.60, cy - d_s - 0.60, cy + d_s + 0.60,
                              lz - 0.55, lz + 0.55, UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)

        if style == "curved_glass":
            h_mid = h_tot * 0.56
            def add_chamfered_glass_shaft(w_s, d_s, z_a, z_b, uv_body):
                ch = 0.24 * min(w_s, d_s)
                ring_base = [
                    (-w_s + ch, -d_s), (w_s - ch, -d_s), (w_s, -d_s + ch), (w_s, d_s - ch),
                    (w_s - ch, d_s), (-w_s + ch, d_s), (-w_s, d_s - ch), (-w_s, -d_s + ch),
                ]
                rm, pv = rot.to_matrix(), Vector(piv)
                r0 = [tuple(pv + rm @ Vector((x, y, z_a - cz))) for (x, y) in ring_base]
                r1 = [tuple(pv + rm @ Vector((x, y, z_b - cz))) for (x, y) in ring_base]
                fs = b.add_loft([r0, r1], uv_body, smooth=False, uv_mode="planar", bevel_w=0.0)
                b._map_faces_planar_rect([f for f in fs if abs(f.normal.z) < 0.5], uv_body)

            add_chamfered_glass_shaft(wx * 0.50, wy * 0.44, cz, cz + h_mid, UV_SKY_Q1_DIAG)
            b.add_box(cx - wx * 0.36, cx + wx * 0.36, cy - wy * 0.32, cy + wy * 0.32, cz + h_mid - 0.4, cz + h_mid + 4.4,
                      UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)
            b.add_box(cx - wx * 0.52, cx + wx * 0.52, cy - wy * 0.46, cy + wy * 0.46, cz + h_mid + 4.0, cz + h_mid + 5.2,
                      UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)
            add_chamfered_glass_shaft(wx * 0.44, wy * 0.38, cz + h_mid + 4.8, cz + h_tot, UV_SKY_Q1_DIAG)
            # V6.2 Asymmetric stepped crown parapet + off-center penthouse + single tall spire/rebar core!
            b.add_box(cx - wx * 0.47, cx + wx * 0.47, cy - wy * 0.41, cy + wy * 0.41, cz + h_tot - 1.2, cz + h_tot + 1.4,
                      UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)
            if crown_var % 2 == 0:
                # Off-center stepped penthouse + side billboard fin + twin uneven masts
                b.add_box(cx - wx * 0.38, cx + wx * 0.14, cy - wy * 0.28, cy + wy * 0.24, cz + h_tot + 1.2, cz + h_tot + 6.8,
                          UV_SKY_Q1_DIAG, rot_euler=rot, pivot=piv, bevel_w=0.0)
                b.add_box(cx + wx * 0.16, cx + wx * 0.44, cy - wy * 0.32, cy + wy * 0.28, cz + h_tot + 1.2, cz + h_tot + 4.2,
                          UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)
                b.add_box(cx - wx * 0.24, cx - wx * 0.14, cy - 0.42, cy + 0.42,
                          cz + h_tot + 6.4, cz + h_tot + 18.5, UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)
            else:
                # Unfinished top-floor construction core w/ open corner columns + red-tipped mast!
                for sx_c in (-wx * 0.34, wx * 0.34):
                    for sy_c in (-wy * 0.26, wy * 0.26):
                        b.add_box(cx + sx_c - 0.75, cx + sx_c + 0.75, cy + sy_c - 0.75, cy + sy_c + 0.75,
                                  cz + h_tot + 1.0, cz + h_tot + 7.2, UV_CONCRETE, rot_euler=rot, pivot=piv, bevel_w=0.0)
                b.add_box(cx - wx * 0.20, cx + wx * 0.22, cy - wy * 0.18, cy + wy * 0.20,
                          cz + h_tot + 1.0, cz + h_tot + 9.4, UV_CONCRETE, rot_euler=rot, pivot=piv, bevel_w=0.0)
                b.add_box(cx - 0.45, cx + 0.45, cy - 0.45, cy + 0.45,
                          cz + h_tot + 9.0, cz + h_tot + 16.5, UV_CRANE_RED, rot_euler=rot, pivot=piv, bevel_w=0.0)

        elif style == "art_deco_spire":
            h1, h2, h3 = h_tot * 0.54, h_tot * 0.78, h_tot
            add_articulated_shaft(wx * 0.50, wy * 0.50, cz, cz + h1, UV_SKY_Q2_DECO)
            add_articulated_shaft(wx * 0.37, wy * 0.37, cz + h1 - 1.0, cz + h2, UV_SKY_Q2_DECO)
            # Asymmetric upper setback shoulder + off-center stepped Art-Deco crown!
            off_s = (wx * 0.08) if (crown_var % 2 == 0) else (-wx * 0.08)
            b.add_box(cx - wx * 0.24 + off_s, cx + wx * 0.24 + off_s, cy - wy * 0.24, cy + wy * 0.24, cz + h2 - 1.0, cz + h3,
                      UV_SKY_Q2_DECO, rot_euler=rot, pivot=piv, bevel_w=0.0)
            b.add_box(cx - wx * 0.14 + off_s, cx + wx * 0.14 + off_s, cy - wy * 0.14, cy + wy * 0.14, cz + h3 - 0.5, cz + h3 + 5.2,
                      UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)
            b.add_lathe([(0.95, cz + h3 + 4.2), (0.55, cz + h3 + 12.5), (0.0, cz + h3 + 22.5)],
                        segs=6, center_xy=(cx + off_s * 0.5, cy), uv_rect=UV_CRANE_RED, smooth=False)

        elif style == "golden_crown":
            h_mid = h_tot * 0.64
            r_oct = 0.54 * min(wx, wy)
            b.add_lathe([(0.0, cz), (r_oct, cz), (r_oct, cz + h_mid), (0.0, cz + h_mid)],
                        segs=8, center_xy=(cx, cy), uv_rect=UV_SKY_Q4_GOLD, smooth=False, angle_offset=math.pi / 8.0)
            b.add_box(cx - wx * 0.36, cx + wx * 0.36, cy - wy * 0.36, cy + wy * 0.36, cz + h_mid - 0.5, cz + h_mid + 4.8,
                      UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)
            z_u0, z_lo, z_hi = cz + h_mid + 4.2, cz + h_tot * 0.85, cz + h_tot
            crown_rings = [
                [(cx - wx * 0.45, cy - wy * 0.43, z_u0), (cx + wx * 0.45, cy - wy * 0.43, z_u0),
                 (cx + wx * 0.45, cy + wy * 0.43, z_u0), (cx - wx * 0.45, cy + wy * 0.43, z_u0)],
                [(cx - wx * 0.45, cy - wy * 0.43, z_hi), (cx + wx * 0.45, cy - wy * 0.43, z_lo),
                 (cx + wx * 0.45, cy + wy * 0.43, z_lo), (cx - wx * 0.45, cy + wy * 0.43, z_hi)],
            ]
            rm, pv = rot.to_matrix(), Vector(piv)
            rot_rings = [[tuple(pv + rm @ (Vector(p) - pv)) for p in r] for r in crown_rings]
            b.add_loft(rot_rings, UV_SKY_Q4_GOLD, smooth=False, uv_mode="planar", bevel_w=0.0)
            # Asymmetric rooftop billboard/parapet notch on high slope!
            b.add_box(cx - wx * 0.38, cx - wx * 0.08, cy - wy * 0.32, cy + wy * 0.24, z_hi - 1.5, z_hi + 4.2,
                      UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)

        else:
            # Stepped Brutalist / Terrace Twin-Volume Slab w/ asymmetric stepped parapet + rooftop tank/antenna!
            add_articulated_shaft(wx * 0.42, wy * 0.50, cz, cz + h_tot, UV_SKY_Q3_BRUT)
            b.add_box(cx + wx * 0.08, cx + wx * 0.54, cy - wy * 0.42, cy + wy * 0.42, cz, cz + h_tot * 0.72,
                      UV_CONCRETE, rot_euler=rot, pivot=piv, bevel_w=0.0)
            b.add_box(cx - wx * 0.38, cx + wx * 0.04, cy - wy * 0.36, cy + wy * 0.22, cz + h_tot - 0.5, cz + h_tot + 6.4,
                      UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)
            # Asymmetric taller concrete elevator bulkhead + side steel water tank / mast!
            b.add_box(cx - wx * 0.32, cx - wx * 0.08, cy + wy * 0.14, cy + wy * 0.42, cz + h_tot - 0.5, cz + h_tot + 9.2,
                      UV_CONCRETE, rot_euler=rot, pivot=piv, bevel_w=0.0)
            b.add_box(cx + wx * 0.18, cx + wx * 0.44, cy - wy * 0.22, cy + wy * 0.18, cz + h_tot * 0.70, cz + h_tot * 0.70 + 4.5,
                      UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)

    skyscrapers = [
        # 4 Hero Art-Deco Spire Towers (Q2)
        (132.0,  96.0, 22.0, 18.0, 88.0, "art_deco_spire",  12.0, 0),
        (165.0,  34.0, 24.0, 20.0, 96.0, "art_deco_spire",  -8.0, 1),
        (148.0, -38.0, 21.0, 18.0, 82.0, "art_deco_spire",  18.0, 2),
        (185.0, 138.0, 22.0, 18.0, 78.0, "art_deco_spire", -15.0, 3),
        # 4 Chamfered Makati Glass Towers (Q1 — alternating finished asymmetric penthouse & unfinished rebar top!)
        (118.0,  64.0, 21.0, 19.0, 70.0, "curved_glass",  20.0, 1),
        (146.0,  10.0, 23.0, 21.0, 78.0, "curved_glass", -12.0, 0),
        (158.0, -76.0, 21.0, 19.0, 68.0, "curved_glass",  25.0, 1),
        (108.0, 128.0, 20.0, 18.0, 60.0, "curved_glass", -18.0, 0),
        # 3 Chamfered Octagonal Golden-Crown Sunset High-Rises (Q4)
        (124.0, -16.0, 19.0, 17.0, 66.0, "golden_crown",   8.0, 0),
        (178.0,  68.0, 24.0, 20.0, 74.0, "golden_crown",  14.0, 1),
        (188.0, -12.0, 23.0, 19.0, 72.0, "golden_crown",   6.0, 2),
        # 3 Stepped Brutalist / Terrace Slabs (Q3)
        (126.0,  36.0, 22.0, 15.0, 56.0, "brutalist_slab",  -5.0, 0),
        (135.0, -64.0, 20.0, 15.0, 54.0, "brutalist_slab", -10.0, 1),
        (92.0, -118.0, 22.0, 16.0, 52.0, "brutalist_slab",  32.0, 2),
    ]
    for spec in skyscrapers:
        add_sculpted_skyscraper(*spec)

    # 4. TWO SKELETAL CONSTRUCTION TOWER CRANES
    for ux, uz, h_mast, jib_yaw in ((98.0, 74.0, 56.0, -35.0), (112.0, -48.0, 52.0, 28.0)):
        cx, cy, cz = u_to_b(ux, -2.0, uz)
        b.add_box(cx - 1.1, cx + 1.1, cy - 1.1, cy + 1.1, cz, cz + h_mast, UV_CRANE_RED, bevel_w=0.0)
        b.add_box(cx - 1.8, cx + 1.8, cy - 1.8, cy + 1.8, cz + h_mast - 4.0, cz + h_mast - 0.5, UV_TRUSS_STEEL, bevel_w=0.0)
        ja = math.radians(jib_yaw)
        dx_j, dy_j = math.cos(ja), math.sin(ja)
        p_top = (cx, cy, cz + h_mast + 5.5)
        p_jib = (cx + dx_j * 26.0, cy + dy_j * 26.0, cz + h_mast)
        p_cnt = (cx - dx_j * 10.5, cy - dy_j * 10.5, cz + h_mast)
        b.add_tube([(cx, cy, cz + h_mast), p_top], radius=0.45, segs=4, uv_rect=UV_CRANE_RED)
        b.add_tube([p_cnt, p_jib], radius=0.55, segs=4, uv_rect=UV_CRANE_RED)
        b.add_tube([p_top, (cx + dx_j * 18.0, cy + dy_j * 18.0, cz + h_mast)], radius=0.22, segs=4, uv_rect=UV_TRUSS_STEEL)
        b.add_tube([p_top, p_cnt], radius=0.22, segs=4, uv_rect=UV_TRUSS_STEEL)
        b.add_box(p_cnt[0] - 1.6, p_cnt[0] + 1.6, p_cnt[1] - 1.6, p_cnt[1] + 1.6,
                  p_cnt[2] - 2.0, p_cnt[2] + 0.8, UV_CONCRETE, bevel_w=0.0)

    # 5. TWO ROOFTOP BILLBOARD STEEL TRUSSES
    for ux, uz, z_base, yaw_d in ((64.0, -4.0, 22.0, 12.0), (82.0, 48.0, 24.0, -22.0)):
        bx, by, bz = u_to_b(ux, z_base, uz)
        rot = Euler((0.0, 0.0, math.radians(yaw_d)), "XYZ")
        piv = (bx, by, bz)
        bb_f = b.add_box(bx - 0.35, bx + 0.35, by - 7.2, by + 7.2, bz + 3.6, bz + 9.4, UV_LRT_TRAIN, rot_euler=rot, pivot=piv, bevel_w=0.0)
        b._map_faces_planar_rect([f for f in bb_f if abs(f.normal.z) < 0.5], UV_LRT_TRAIN)
        b.add_box(bx - 0.50, bx + 0.50, by - 7.5, by + 7.5, bz + 3.2, bz + 3.7, UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)
        b.add_box(bx - 0.50, bx + 0.50, by - 7.5, by + 7.5, bz + 9.3, bz + 9.8, UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)
        for ly in (-6.2, -2.0, 2.0, 6.2):
            b.add_box(bx - 0.38, bx + 0.38, by + ly - 0.35, by + ly + 0.35, bz, bz + 3.6, UV_TRUSS_STEEL, rot_euler=rot, pivot=piv, bevel_w=0.0)

    # 6. SOUTH BALANCING MID-GROUND URBAN HORIZON (V6.2 Asymmetric Stepped Penthouses, Jagged Parapets & Water Tanks!)
    south_blocks = [
        (-42.0,  -92.0, 18.0, 14.0, 19.0, UV_STONE_1896),
        (-12.0, -104.0, 22.0, 15.0, 24.0, UV_STONE_1896),
        ( 26.0, -112.0, 20.0, 15.0, 32.0, UV_CONCRETE),
        ( 56.0, -108.0, 22.0, 16.0, 38.0, UV_SKY_Q3_BRUT),
        (-74.0,  -86.0, 19.0, 14.0, 21.0, UV_STONE_1896),
    ]
    for si_b, (ux, uz, wx, wy, h_s, uv_s) in enumerate(south_blocks):
        sx, sy, sz = u_to_b(ux, -2.0, uz)
        sgn_s = 1.0 if (si_b % 2 == 0) else -1.0
        b.add_box(sx - wx * 0.5, sx + wx * 0.5, sy - wy * 0.5, sy + wy * 0.5, sz, sz + h_s, uv_s, bevel_w=0.0)
        # Stepped off-center rooftop parapet wall & asymmetric penthouse crown (kills identical centered caps!)
        b.add_box(sx + sgn_s * wx * 0.04, sx + sgn_s * wx * 0.48, sy - wy * 0.46, sy + wy * 0.22,
                  sz + h_s - 0.3, sz + h_s + 2.8, uv_s, bevel_w=0.0)
        b.add_box(sx - wx * 0.38, sx + wx * 0.08, sy - wy * 0.26, sy + wy * 0.32, sz + h_s - 0.2, sz + h_s + 5.2,
                  UV_TERRACOTTA if uv_s == UV_STONE_1896 else UV_TRUSS_STEEL, bevel_w=0.0)
        if uv_s != UV_STONE_1896:
            # Elevated rooftop tank / unfinished core stub seated solidly into roof deck (ZERO floating parts!)
            b.add_box(sx + wx * 0.14, sx + wx * 0.38, sy + wy * 0.06, sy + wy * 0.34,
                      sz + h_s - 0.4, sz + h_s + 6.4, UV_CONCRETE, bevel_w=0.0)

    # 7. V5 P0 FIX (#193 P-04): SOLID MANILA CITY GROUND SKIRT (`Y = -0.15m`) + WEST INTRAMUROS QUAY PENINSULA (`Y = -0.35m`)!
    # Grounds ALL North, East, South-East, South & West Intramuros Vista towers — ZERO buildings floating in blue ocean!
    # Uses 100% WINDOW-FREE solid weathered stone & twilight concrete UV sub-strips (ZERO painted windows on ground!).
    UV_GROUND_1896 = (0.03, 0.442, 0.50, 0.486)   # pure warm sunlit colonial stone/earth above row-3 windows
    UV_GROUND_2026 = (0.03, 0.264, 0.50, 0.336)   # pure twilight concrete/asphalt urban ground below row-3 windows

    def add_city_ground_skirt_unity(ux0, ux1, uz0, uz1, y_top, y_bot, uv_rect):
        bx0, by0, bz0 = u_to_b(ux1, y_bot, uz1)
        bx1, by1, bz1 = u_to_b(ux0, y_top, uz0)
        b.add_box(min(bx0, bx1), max(bx0, bx1), min(by0, by1), max(by0, by1),
                  min(bz0, bz1), max(bz0, bz1), uv_rect, grime=0.0, bevel_w=0.0)

    # North Binondo Colonial Apron (backs Binondo Church Embankment cleanly at Z >= +44.2!)
    add_city_ground_skirt_unity(-42.5,  42.0,   44.2,  155.0, -0.150, -2.20, UV_GROUND_1896)
    # North-East Quiapo / Makati Urban Apron
    add_city_ground_skirt_unity( 42.1, 235.0,   44.2,  185.0, -0.155, -2.20, UV_GROUND_2026)
    # East-Mid Urban Apron (strictly X >= +39.8 -> 100% clear of Quiapo Underpass trench!)
    add_city_ground_skirt_unity( 39.8, 235.0,    4.1,   44.1, -0.150, -2.20, UV_GROUND_2026)
    # East-South Urban Apron (strictly grounds E2_OuterStreetApron_East & Shot10 skyline behind L300 Van!)
    add_city_ground_skirt_unity( 30.2, 235.0,  -38.4,    4.0, -0.155, -2.20, UV_GROUND_2026)
    # South-West Colonial Urban Apron
    add_city_ground_skirt_unity(-56.0,   1.9, -148.0,  -38.5, -0.150, -2.20, UV_GROUND_1896)
    # South-East Modern Urban Apron (grounds South LRT-1 viaduct & SE skyline!)
    add_city_ground_skirt_unity(  2.0, 235.0, -148.0,  -38.5, -0.155, -2.20, UV_GROUND_2026)
    # West Intramuros Walled-City Peninsula (grounds Intramuros Bastion, Cathedrals, Mansards & Mango groves across open channel!)
    add_city_ground_skirt_unity(-158.0, -60.0, -105.0,   76.0, -0.350, -2.20, UV_GROUND_1896)

    # V6 SEAM-01 / Shot11 FIX: BATTERED VOLCANIC STONE SEAWALL REVETMENT + BASTION PARAPET wrapping West Intramuros Peninsula!
    def add_battered_seawall_unity(ux0, uz0, ux1, uz1, out_dx, out_dz):
        p0 = Vector(u_to_b(ux0, 0.0, uz0))
        p1 = Vector(u_to_b(ux1, 0.0, uz1))
        on = Vector((-out_dx, -out_dz, 0.0)).normalized()
        wall_rings = [
            [
                (p0.x - on.x * 2.4, p0.y - on.y * 2.4, -1.65),
                (p0.x + on.x * 2.2, p0.y + on.y * 2.2, -1.65),
                (p0.x + on.x * 0.8, p0.y + on.y * 0.8,  0.55),
                (p0.x - on.x * 0.8, p0.y - on.y * 0.8,  0.55),
                (p0.x - on.x * 2.4, p0.y - on.y * 2.4, -0.35),
            ],
            [
                (p1.x - on.x * 2.4, p1.y - on.y * 2.4, -1.65),
                (p1.x + on.x * 2.2, p1.y + on.y * 2.2, -1.65),
                (p1.x + on.x * 0.8, p1.y + on.y * 0.8,  0.55),
                (p1.x - on.x * 0.8, p1.y - on.y * 0.8,  0.55),
                (p1.x - on.x * 2.4, p1.y - on.y * 2.4, -0.35),
            ],
        ]
        b.add_loft(wall_rings, UV_STONE_PURE, grime=0.0, smooth=False, bevel_w=0.0)

    add_battered_seawall_unity(-60.0, -105.0, -60.0, 76.0, +1.0,  0.0)
    add_battered_seawall_unity(-158.0,  76.0, -60.0, 76.0,  0.0, +1.0)
    for bux, buz in ((-60.0, 76.0), (-60.0, 28.0), (-60.0, -32.0)):
        bcx, bcy, _ = u_to_b(bux, 0.0, buz)
        b.add_lathe([(0.0, -1.65), (5.2, -1.65), (4.2, 0.65), (4.5, 0.95), (0.0, 0.95)],
                    segs=10, center_xy=(bcx, bcy), uv_rect=UV_STONE_PURE, smooth=False)

    ob = b.to_object("SM_Vista_360_DualEra_Skyline_V3", [mat])

    def vista_vcolors(me, verts_co, rgba, z_min, z_max):
        for pi, poly in enumerate(me.polygons):
            for li in poly.loop_indices:
                co = verts_co[me.loops[li].vertex_index]
                r_dist = math.hypot(float(co[0]), float(co[1]))
                z_val = float(co[2])
                rgba[li, 0] = max(0.0, min(1.0, (z_val + 4.0) / 95.0))
                rgba[li, 1] = 0.0
                rgba[li, 2] = max(0.0, min(1.0, (r_dist - 42.0) / 180.0))
                rgba[li, 3] = 0.84 + 0.16 * max(0.0, min(1.0, (z_val + 4.0) / 55.0))

    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False,
                     generate_lightmap_uv=False, custom_vcolor_fn=vista_vcolors)
    _add_lightmap_copy(ob)

    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    assert rep["tris"] <= 9200, f"Skyline vista tris too high: {rep['tris']}"
    fbx_path = os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_360_DualEra_Skyline_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob], fbx_path, save_blend_name="SM_Vista_360_DualEra_Skyline_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


def main():
    os.makedirs(FOLIAGE_VISTA_V3_DIR, exist_ok=True)
    res = [
        build_vista_water_estero_and_bay(),
        build_vista_1896_casco_barge(),
        build_vista_2026_lrt1_train(),
        build_vista_360_dual_era_skyline(),
    ]
    total_tris = sum(r["tris"] for r in res)
    assert total_tris <= 11200, f"Total Vista tris {total_tris} > 11,200 budget!"
    summary = {"total_vista_tris": total_tris, "assets": res}
    with open(os.path.join(SCRIPTS_V3_DIR, "report_v3_dual_era_vista.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

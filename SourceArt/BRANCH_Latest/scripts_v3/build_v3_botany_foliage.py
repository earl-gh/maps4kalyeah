r"""
BRANCH V4 Phase 3B — Smooth High-Poly Lush 8-Piece Manila Botany & Spherical-Normal Foliage Kit
(Blender 5.3.1, 100% CPU, --threads 4 friendly).

Upgrades all 8 stylized foliage FBXs IN-PLACE inside Assets/_Project/Maps/BRANCH/FoliageVista_V3/
preserving every existing filename & .meta GUID:
  - STRICT `apply_bevel=False, tier="NONE"` on all foliage meshes so leaf cards stay razor-clean!
  - SM_Foliage_ManilaMango_V3.fbx: UPGRADED from stick-and-card (Shot1) to a silky 16-seg organically curved
    tapered trunk + 4 flared root buttresses + 5 smooth 10-seg limbs + DENSE fluffy rounded painterly canopy
    clouds (8 overlapping puffed clusters x 16 broad cambered leaf cards + spherical Data Transfer normals!).
  - SM_Foliage_PalmCluster_V3.fbx: UPGRADED to 8-station smoothly curved 16-seg ringed trunks + 12-seg
    coconut clusters + 14 fuller 3-segment arching tropical palm fronds!
  - SM_Foliage_BougainvilleaPaso_V3.fbx: 24-seg smooth turned terracotta paso pot + lush overflowing crown!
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
    add_ucx_cylinder,
    apply_spherical_normals_data_transfer,
    audit_buried_ao_and_geometry,
    export_fbx_v3,
    finalize_v3_mesh,
    get_standard_v3_materials,
    load_v3_uv_contract,
    pad_rect,
    reset_scene,
)


def _add_curved_leaf_card(b, center, size_w, size_h, yaw, pitch, roll, uv_rect, mat_idx=0, bend=0.16):
    """Add a gently cambered 2-quad stylized leaf-cluster card (reads lush from EVERY camera angle!)."""
    rot = Euler((pitch, roll, yaw), "XYZ").to_matrix()
    c = Vector(center)
    hw, hh = size_w * 0.5, size_h * 0.5
    u0, v0, u1, v1 = uv_rect
    um = 0.5 * (u0 + u1)

    pts_local = [
        Vector((-hw, -bend * size_w, -hh)),
        Vector((0.0, 0.0, -hh)),
        Vector((hw, -bend * size_w, -hh)),
        Vector((hw, -bend * size_w, hh)),
        Vector((0.0, 0.0, hh)),
        Vector((-hw, -bend * size_w, hh)),
    ]
    pts = [c + rot @ p for p in pts_local]
    b.add_quad_card([pts[0], pts[1], pts[4], pts[5]], (u0, v0, um, v1), mat_idx=mat_idx, double_sided=True, smooth=True)
    b.add_quad_card([pts[1], pts[2], pts[3], pts[4]], (um, v0, u1, v1), mat_idx=mat_idx, double_sided=True, smooth=True)


def _add_foliage_cluster_puff(b, center, radius, n_cards, uv_rect, rng, mat_idx=0, size_scale=1.24, z_squash=0.76):
    """Scatter dense intersecting cambered leaf-cluster cards radially around a puff center (fluffy rounded cloud!)."""
    cx, cy, cz = center
    for i in range(n_cards):
        t = (i + 0.5) / float(n_cards)
        phi = math.acos(1.0 - 2.0 * t)
        theta = i * 2.3999632 + rng.uniform(-0.22, 0.22)
        # Distribute cards across both inner fullness core (0.28..0.60) and rounded outer canopy shell (0.60..0.98)
        r = radius * (rng.uniform(0.26, 0.62) if (i % 4 == 0) else rng.uniform(0.58, 0.98))
        px = cx + r * math.sin(phi) * math.cos(theta)
        py = cy + r * math.sin(phi) * math.sin(theta)
        pz = cz + r * math.cos(phi) * z_squash
        w = radius * size_scale * rng.uniform(0.82, 1.20)
        h = w * rng.uniform(0.88, 1.12)
        # Face cards subtly outward tangent to sphere so canopy silhouette reads lush & painterly (zero stick gaps!)
        _add_curved_leaf_card(
            b, (px, py, pz), w, h,
            yaw=theta + math.pi * 0.5 + rng.uniform(-0.55, 0.55),
            pitch=(phi - math.pi * 0.5) * 0.55 + rng.uniform(-0.45, 0.45),
            roll=rng.uniform(-0.55, 0.55),
            uv_rect=uv_rect, mat_idx=mat_idx, bend=0.20,
        )


def _make_foliage_vcolor_fn(center_xyz, radius, wind_base_z=0.0):
    cx, cy, cz = center_xyz

    def fn(me, verts_co, rgba, z_min, z_max):
        for pi, poly in enumerate(me.polygons):
            is_leaf = (poly.material_index == 0)
            for li in poly.loop_indices:
                co = verts_co[me.loops[li].vertex_index]
                x, y, z = float(co[0]), float(co[1]), float(co[2])
                d = math.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)
                d_norm = max(0.0, min(1.0, d / max(radius, 0.25)))
                if is_leaf:
                    wind = max(0.0, min(1.0, (z - wind_base_z) / max(z_max - wind_base_z, 0.5))) * (0.35 + 0.65 * d_norm)
                    phase = 0.5 + 0.5 * math.sin(x * 1.7 + y * 2.1)
                    rgba[li, 0] = wind
                    rgba[li, 1] = phase
                    rgba[li, 2] = 0.35 + 0.65 * d_norm
                    rgba[li, 3] = 0.64 + 0.36 * (0.45 * d_norm + 0.55 * max(0.0, min(1.0, (z - z_min) / max(z_max - z_min, 0.3))))
                else:
                    rgba[li, 0] = 0.0
                    rgba[li, 1] = 0.0
                    rgba[li, 2] = 0.38
                    rgba[li, 3] = 0.66 + 0.30 * max(0.0, min(1.0, (z - z_min) / max(z_max - z_min, 0.3)))

    return fn


def _finalize_and_export_foliage(ob, name, sphere_center, sphere_radius, wind_base_z=0.0, ucx_list=None, z_bias=0.35):
    finalize_v3_mesh(
        ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=True,
        custom_vcolor_fn=_make_foliage_vcolor_fn(sphere_center, sphere_radius, wind_base_z=wind_base_z),
    )
    apply_spherical_normals_data_transfer(ob, sphere_center=sphere_center, sphere_radius=sphere_radius * 1.15, z_bias=z_bias)
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    fbx_path = os.path.join(FOLIAGE_VISTA_V3_DIR, f"{name}.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob] + (ucx_list or []), fbx_path, save_blend_name=f"{name}.blend")
    rep["fbx_path"] = fbx_path
    return rep


def main():
    os.makedirs(FOLIAGE_VISTA_V3_DIR, exist_ok=True)
    uvc = load_v3_uv_contract()
    f_uv = {k: pad_rect(v, 0.008) for k, v in uvc["T_Foliage_Manila_V3"]["uv_rects_u0_v0_u1_v1"].items()}
    mr = {k: pad_rect(v, 0.008) for k, v in uvc["T_BRANCH_MicroProps_V3"]["grid_4x4_uv_rects"].items()}
    results = []

    # 1. SM_Foliage_BougainvilleaCascade_A_V3 (2.4m wide lush magenta-crimson drape)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    rng = random.Random(301)
    for vx, drop in ((-0.78, -0.82), (0.04, -1.05), (0.82, -0.74)):
        b.add_tube([(vx, 0.25, 0.14), (vx * 0.95, -0.14, 0.18), (vx * 1.05, -0.34, drop * 0.45), (vx * 1.02, -0.26, drop)],
                   radius=0.024, segs=8, uv_rect=mr["oak_barrel_staves"], mat_idx=1)
    puffs = [(-0.92, -0.18, 0.10, 0.46), (-0.42, -0.28, -0.12, 0.50), (0.08, -0.32, -0.35, 0.52),
             (0.54, -0.26, -0.05, 0.48), (0.95, -0.16, 0.08, 0.42), (-0.12, -0.24, -0.78, 0.38)]
    for px, py, pz, pr in puffs:
        _add_foliage_cluster_puff(b, (px, py, pz), pr, 9, f_uv["bougainvillea"], rng, mat_idx=0, size_scale=1.22)
    _add_foliage_cluster_puff(b, (-0.20, -0.20, 0.16), 0.44, 6, f_uv["tropical_ivy"], rng, mat_idx=0)
    ob = b.to_object("SM_Foliage_BougainvilleaCascade_A_V3", [mats["foliage_v3"], mats["microprops"]])
    results.append(_finalize_and_export_foliage(ob, "SM_Foliage_BougainvilleaCascade_A_V3", (0.0, -0.24, -0.22), 1.35, wind_base_z=0.15))

    # 2. SM_Foliage_BougainvilleaCascade_B_V3 (1.8m corner asymmetric drape)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    rng = random.Random(302)
    b.add_tube([(-0.65, 0.15, 0.12), (-0.15, -0.24, 0.08), (0.28, -0.30, -0.58), (0.42, 0.18, -0.88)],
               radius=0.024, segs=8, uv_rect=mr["oak_barrel_staves"], mat_idx=1)
    for px, py, pz, pr in ((-0.56, -0.18, 0.08, 0.44), (-0.08, -0.30, -0.14, 0.48),
                           (0.32, -0.26, -0.45, 0.46), (0.36, 0.18, -0.22, 0.44), (0.34, 0.46, -0.68, 0.36)):
        _add_foliage_cluster_puff(b, (px, py, pz), pr, 9, f_uv["bougainvillea"], rng, mat_idx=0, size_scale=1.20)
    ob = b.to_object("SM_Foliage_BougainvilleaCascade_B_V3", [mats["foliage_v3"], mats["microprops"]])
    results.append(_finalize_and_export_foliage(ob, "SM_Foliage_BougainvilleaCascade_B_V3", (0.08, -0.05, -0.25), 1.15, wind_base_z=0.15))

    # 3. SM_Foliage_CreepingFig_WallMat_V3 (2.2m wall-hugging Ficus pumila leaf mat + 4 trailing pothos cords)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    rng = random.Random(303)
    for i in range(20):
        x = rng.uniform(-1.05, 1.05)
        z = rng.uniform(-0.85, 0.95)
        y = -0.045 - 0.05 * math.cos(x * 1.4)
        _add_curved_leaf_card(b, (x, y, z), rng.uniform(0.44, 0.70), rng.uniform(0.44, 0.70),
                              yaw=rng.uniform(-0.35, 0.35), pitch=rng.uniform(-0.28, 0.28), roll=rng.uniform(-0.8, 0.8),
                              uv_rect=f_uv["tropical_ivy"], mat_idx=0, bend=0.14)
    for tx, drop in ((-0.68, -1.15), (-0.18, -1.35), (0.34, -1.08), (0.82, -1.24)):
        b.add_tube([(tx, -0.04, 0.72), (tx + 0.04, -0.10, 0.15), (tx - 0.03, -0.12, drop)],
                   radius=0.013, segs=6, uv_rect=mr["oak_barrel_staves"], mat_idx=1)
        for kz in (0.35, -0.18, -0.68, drop + 0.12):
            _add_curved_leaf_card(b, (tx, -0.11, kz), 0.34, 0.36, rng.uniform(-0.5, 0.5),
                                  rng.uniform(-0.4, 0.4), rng.uniform(-0.6, 0.6), f_uv["tropical_ivy"], mat_idx=0)
    ob = b.to_object("SM_Foliage_CreepingFig_WallMat_V3", [mats["foliage_v3"], mats["microprops"]])
    results.append(_finalize_and_export_foliage(ob, "SM_Foliage_CreepingFig_WallMat_V3", (0.0, 0.45, 0.0), 1.55, wind_base_z=0.6))

    # 4. SM_Foliage_CrackFern_Tuft_V3 (V4.1: Radiating pako sword fern + gnarled 12-seg warm-bark balete roots!)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    rng = random.Random(304)
    # Clean pure warm vertical bark sub-strip inside oak_barrel_staves (ZERO iron barrel hoops, ZERO ESCOLTA black text!)
    UV_BARK_WARM = (0.025, 0.832, 0.225, 0.928)
    UV_BARK_DEEP = (0.525, 0.148, 0.725, 0.232)

    # 3 organic twisting 12-seg tapered warm weathered-bark balete roots wedging into stone masonry (ZERO black sticks!)
    for sgn, yo, dz in ((-1, -0.04, -0.38), (1, -0.06, -0.34), (0, -0.08, -0.44)):
        r_pts = [
            (sgn * 0.02, 0.02, 0.08),
            (sgn * 0.11 + 0.03, yo - 0.04, -0.05),
            (sgn * 0.21 - 0.02, yo - 0.06, -0.18),
            (sgn * 0.29 + 0.02, yo - 0.03, dz),
        ]
        b.add_tube(r_pts, radius=0.026, segs=12, uv_rect=UV_BARK_WARM, mat_idx=1,
                   radius_fn=lambda t: 0.032 * (1.0 - 0.68 * t))
    for i in range(9):
        a = 2.0 * math.pi * i / 9.0 + rng.uniform(-0.16, 0.16)
        pitch = rng.uniform(0.32, 0.78)
        flen = rng.uniform(0.44, 0.64)
        px, py, pz = math.cos(a) * flen * 0.45, math.sin(a) * flen * 0.45, 0.12 + 0.12 * math.sin(pitch)
        _add_curved_leaf_card(b, (px, py, pz), flen * 0.60, flen, yaw=a + math.pi * 0.5,
                              pitch=pitch, roll=rng.uniform(-0.2, 0.2), uv_rect=f_uv["tropical_palm"], mat_idx=0, bend=0.22)
    ob = b.to_object("SM_Foliage_CrackFern_Tuft_V3", [mats["foliage_v3"], mats["microprops"]])
    results.append(_finalize_and_export_foliage(ob, "SM_Foliage_CrackFern_Tuft_V3", (0.0, 0.0, 0.05), 0.65, wind_base_z=0.0))

    # 5. SM_Foliage_ManilaMango_V3 (V4 SMOOTH 16-SEG CURVED TRUNK + FLARED ROOTS + LUSH FLUFFY ROUNDED CANOPY!)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    rng = random.Random(305)
    # 8-station smoothly curved 16-seg organic tropical mango trunk (`Z = 0.0..4.05m`, Band-3 clearance >= 3.1m!)
    trunk_pts = [
        (0.00, 0.00, 0.00), (0.05, 0.03, 0.55), (0.12, 0.07, 1.18), (0.14, 0.10, 1.82),
        (0.06, 0.13, 2.45), (-0.03, 0.13, 3.05), (0.01, 0.09, 3.58), (0.04, 0.05, 4.05),
    ]
    b.add_tube(trunk_pts, radius=0.34, segs=16, uv_rect=UV_BARK_WARM, mat_idx=1, grime=0.95,
               radius_fn=lambda t: (0.48 if t < 0.08 else 0.36) * (1.0 - 0.36 * t) + (0.08 * ((1.0 - t) ** 4)))
    # 4 sculpted organic root buttresses flaring cleanly into plaza pavement (`Z = 0.0..0.95m`)!
    for k in range(4):
        ra = k * math.pi * 0.5 + 0.35
        ca, sa = math.cos(ra), math.sin(ra)
        r_pts = [(ca * 0.14, sa * 0.14, 0.92), (ca * 0.30, sa * 0.30, 0.42),
                 (ca * 0.50, sa * 0.50, 0.10), (ca * 0.64, sa * 0.64, 0.00)]
        b.add_tube(r_pts, radius=0.14, segs=10, uv_rect=UV_BARK_WARM, mat_idx=1, grime=1.0,
                   radius_fn=lambda t: 0.17 * (1.0 - 0.52 * t))
    # 5 graceful curved 10-seg mango boughs radiating above Z = 3.10m
    limbs = [
        [(0.02, 0.09, 3.10), (-0.65, -0.45, 3.68), (-1.35, -0.82, 4.25), (-1.92, -1.08, 4.72)],
        [(0.04, 0.10, 3.22), (0.72, -0.35, 3.82), (1.38, -0.68, 4.40), (1.98, -0.92, 4.92)],
        [(-0.02, 0.12, 3.28), (-0.48, 0.70, 3.92), (-0.95, 1.32, 4.55), (-1.32, 1.85, 5.12)],
        [(0.05, 0.08, 3.38), (0.55, 0.62, 4.08), (1.05, 1.18, 4.76), (1.48, 1.66, 5.38)],
        [(0.02, 0.06, 3.62), (0.08, -0.62, 4.35), (0.14, -1.25, 4.98)],
    ]
    for lp in limbs:
        b.add_tube(lp, radius=0.16, segs=10, uv_rect=UV_BARK_WARM, mat_idx=1,
                   radius_fn=lambda t: 0.19 * (1.0 - 0.58 * t))
    # LUSH DENSE FLUFFY PAINTERLY ROUNDED MANGO CANOPY CLOUDS (8 overlapping clusters x 16 broad cards = 128 cards!)
    canopy_blobs = [
        (0.00,  0.00, 5.75, 1.62),   # central domed summit cloud
        (0.02,  0.04, 4.88, 1.48),   # inner lush core cloud (kills any hollow stick gap!)
        (-1.68, -0.92, 4.82, 1.36),  # SW billowing bough cloud
        (1.74,  -0.76, 5.02, 1.38),  # SE billowing bough cloud
        (-1.12,  1.62, 5.20, 1.32),  # NW billowing bough cloud
        (1.38,   1.42, 5.42, 1.32),  # NE billowing bough cloud
        (0.14,  -1.42, 4.92, 1.26),  # South mid-canopy bridge cloud
        (-0.22,  1.28, 5.55, 1.24),  # North upper-crown bridge cloud
    ]
    for cx, cy, cz, cr in canopy_blobs:
        _add_foliage_cluster_puff(b, (cx, cy, cz), cr, 16, f_uv["manila_mango"], rng,
                                  mat_idx=0, size_scale=1.30, z_squash=0.72)
    ob = b.to_object("SM_Foliage_ManilaMango_V3", [mats["foliage_v3"], mats["microprops"]])
    ucx = add_ucx_cylinder("SM_Foliage_ManilaMango_V3", 1, 0.0, 0.0, 0.0, 3.4, 0.38, segs=8)
    results.append(_finalize_and_export_foliage(ob, "SM_Foliage_ManilaMango_V3", (0.0, 0.0, 5.15), 2.95,
                                                wind_base_z=3.0, ucx_list=[ucx], z_bias=0.65))

    # 6. SM_Foliage_PalmCluster_V3 (V4 SMOOTH 16-SEG RINGED CURVED TRUNKS + 14 FULLER 3-SEG ARCHING FRONDS!)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    rng = random.Random(306)
    palms = [
        ([(0.00, 0.00, 0.0), (0.10, 0.07, 1.2), (0.28, 0.20, 2.5), (0.52, 0.37, 3.9),
          (0.78, 0.56, 5.4), (1.00, 0.72, 6.8), (1.16, 0.83, 8.2)], 2.65, 14),
        ([(-0.85, -0.45, 0.0), (-1.05, -0.60, 1.0), (-1.30, -0.80, 2.2), (-1.58, -0.98, 3.4),
          (-1.84, -1.14, 4.6), (-2.04, -1.27, 5.6), (-2.16, -1.36, 6.55)], 2.25, 13),
    ]
    for pts, frond_len, n_fronds in palms:
        # 16-seg organically curved ringed palm trunk w/ slight basal root flare!
        b.add_tube(pts, radius=0.22, segs=16, uv_rect=mr["sawali_bamboo_newsprint"], mat_idx=1, grime=0.85,
                   radius_fn=lambda t: (0.31 if t < 0.08 else 0.25) * (1.0 - 0.42 * t) + 0.010 * math.sin(t * 28.0))
        tx, ty, tz = pts[-1]
        for k in range(4):
            ca = 2 * math.pi * k / 4.0
            b.add_lathe([(0.0, tz - 0.34), (0.125, tz - 0.22), (0.115, tz - 0.10), (0.0, tz - 0.04)],
                        segs=12, center_xy=(tx + 0.16 * math.cos(ca), ty + 0.16 * math.sin(ca)),
                        uv_rect=mr["oak_barrel_staves"], mat_idx=1)
        # 3-segment gracefully arching lush coconut palm fronds!
        for fi in range(n_fronds):
            a = 2.0 * math.pi * fi / n_fronds + rng.uniform(-0.12, 0.12)
            ca, sa = math.cos(a), math.sin(a)
            lift = 1.02 if fi % 2 == 0 else 0.38
            p0 = Vector((tx, ty, tz))
            p1 = Vector((tx + ca * frond_len * 0.36, ty + sa * frond_len * 0.36, tz + lift * 0.82))
            p2 = Vector((tx + ca * frond_len * 0.72, ty + sa * frond_len * 0.72, tz + lift * 0.58 - 0.15))
            p3 = Vector((tx + ca * frond_len,        ty + sa * frond_len,        tz - 0.68 + lift * 0.28))
            side = Vector((-sa, ca, 0.0)) * 0.76
            uv = f_uv["tropical_palm"]
            b.add_quad_card([p0 - side * 0.50, p1 - side * 0.95, p1 + side * 0.95, p0 + side * 0.50], uv, mat_idx=0, double_sided=True, smooth=True)
            b.add_quad_card([p1 - side * 0.95, p2 - side * 1.00, p2 + side * 1.00, p1 + side * 0.95], uv, mat_idx=0, double_sided=True, smooth=True)
            b.add_quad_card([p2 - side * 0.95, p3 - side * 0.38, p3 + side * 0.38, p2 + side * 0.95], uv, mat_idx=0, double_sided=True, smooth=True)
    ob = b.to_object("SM_Foliage_PalmCluster_V3", [mats["foliage_v3"], mats["microprops"]])
    ucx1 = add_ucx_cylinder("SM_Foliage_PalmCluster_V3", 1, 0.2, 0.1, 0.0, 4.0, 0.28, segs=8)
    results.append(_finalize_and_export_foliage(ob, "SM_Foliage_PalmCluster_V3", (-0.4, -0.2, 7.2), 3.6,
                                                wind_base_z=4.2, ucx_list=[ucx1], z_bias=0.8))

    # 7. SM_Foliage_CaballeroBanana_Accent_V3
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    rng = random.Random(307)
    for sx, sy, sh in ((0.0, 0.0, 2.25), (-0.55, 0.35, 1.75), (0.48, -0.32, 1.95)):
        b.add_tube([(sx, sy, 0.0), (sx * 1.15, sy * 1.15, sh)], radius=0.11, segs=12,
                   uv_rect=mr["sawali_bamboo_newsprint"], mat_idx=1, grime=0.8,
                   radius_fn=lambda t: 0.135 * (1.0 - 0.35 * t))
        for fi in range(6):
            a = 2.0 * math.pi * fi / 6.0 + rng.uniform(-0.18, 0.18)
            ca, sa = math.cos(a), math.sin(a)
            p0 = Vector((sx * 1.15, sy * 1.15, sh))
            p1 = p0 + Vector((ca * 0.72, sa * 0.72, 0.56))
            p2 = p0 + Vector((ca * 1.48, sa * 1.48, 0.10))
            side = Vector((-sa, ca, 0.0)) * 0.38
            uv = f_uv["tropical_palm"] if fi % 2 == 0 else f_uv["manila_mango"]
            b.add_quad_card([p0 - side * 0.35, p1 - side, p1 + side, p0 + side * 0.35], uv, mat_idx=0, double_sided=True, smooth=True)
            b.add_quad_card([p1 - side, p2 - side * 0.45, p2 + side * 0.45, p1 + side], uv, mat_idx=0, double_sided=True, smooth=True)
    _add_foliage_cluster_puff(b, (0.0, 0.0, 2.75), 0.78, 8, f_uv["bougainvillea"], rng, mat_idx=0)
    ob = b.to_object("SM_Foliage_CaballeroBanana_Accent_V3", [mats["foliage_v3"], mats["microprops"]])
    results.append(_finalize_and_export_foliage(ob, "SM_Foliage_CaballeroBanana_Accent_V3", (0.0, 0.0, 2.2), 1.85, wind_base_z=1.4))

    # 8. SM_Foliage_BougainvilleaPaso_V3 (24-seg smooth turned terracotta paso pot + lush dome!)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    rng = random.Random(308)
    pot_p = [(0.0, 0.0), (0.22, 0.0), (0.28, 0.24), (0.315, 0.44), (0.345, 0.475),
             (0.345, 0.53), (0.28, 0.53), (0.27, 0.44), (0.0, 0.44)]
    b.add_lathe(pot_p, segs=24, center_xy=(0.0, 0.0), uv_rect=mr["terracotta_paso"], mat_idx=1, grime=0.85, smooth=True)
    for k in range(3):
        a = 2 * math.pi * k / 3.0
        b.add_tube([(0.0, 0.0, 0.44), (0.20 * math.cos(a), 0.20 * math.sin(a), 0.78),
                    (0.36 * math.cos(a), 0.36 * math.sin(a), 1.02)],
                   radius=0.019, segs=8, uv_rect=mr["oak_barrel_staves"], mat_idx=1)
    _add_foliage_cluster_puff(b, (0.0, 0.0, 0.88), 0.50, 14, f_uv["bougainvillea"], rng, mat_idx=0, size_scale=1.22)
    _add_foliage_cluster_puff(b, (0.0, 0.0, 0.62), 0.38, 7, f_uv["tropical_ivy"], rng, mat_idx=0, size_scale=1.08)
    ob = b.to_object("SM_Foliage_BougainvilleaPaso_V3", [mats["foliage_v3"], mats["microprops"]])
    ucx = add_ucx_cylinder("SM_Foliage_BougainvilleaPaso_V3", 1, 0.0, 0.0, 0.0, 0.54, 0.34, segs=8)
    results.append(_finalize_and_export_foliage(ob, "SM_Foliage_BougainvilleaPaso_V3", (0.0, 0.0, 0.85), 0.65,
                                                wind_base_z=0.52, ucx_list=[ucx]))

    # 9. SM_Foliage_BaleteRoots_Organic_V4 (V5 #191/#192 FIX: ZERO black crate text or barrel-hoop spots!
    # Organic converging banyan crown -> intertwined wall-hugging roots -> splayed masonry-anchoring buttress toes!)
    reset_scene()
    mats = get_standard_v3_materials()
    b = HeroMeshBuilder()
    rng = random.Random(309)
    # 5 organically clustered & intertwining banyan roots converging at a thick top crown (`X=-0.38..+0.42`)
    # and flaring asymmetrically down tight against the stone wall (`Y = +0.02..-0.14`) into ground buttresses!
    root_specs = [
        # (x_top, x_bot, r_top, z_top, z_bot, sway_amp, phase, uv_bark)
        (-0.36, -1.06, 0.095, 3.32, 0.00, 0.16, 0.3, UV_BARK_WARM),
        (-0.14, -0.42, 0.115, 3.44, 0.00, 0.14, 1.5, UV_BARK_DEEP),
        ( 0.04,  0.14, 0.105, 3.48, 0.00, 0.18, 2.6, UV_BARK_WARM),
        ( 0.22,  0.64, 0.088, 3.34, 0.00, 0.15, 3.5, UV_BARK_DEEP),
        ( 0.42,  1.08, 0.076, 3.16, 0.00, 0.13, 4.4, UV_BARK_WARM),
    ]
    for xt, xb, rt, zt, zb, sw, ph, uv_b in root_specs:
        pts = []
        n_s = 10
        for k in range(n_s):
            t = k / float(n_s - 1)
            z = zt + (zb - zt) * t
            # Organic S-curve twisting around sibling roots & hugging masonry tightly!
            x = xt + (xb - xt) * (t ** 1.15) + sw * math.sin(t * 2.2 * math.pi + ph) * math.sin(t * math.pi)
            y = 0.02 - 0.10 * math.sin(t * math.pi) - 0.03 * math.cos(t * 2.5 * math.pi + ph)
            pts.append((x, y, z))
        b.add_tube(pts, radius=rt, segs=12, uv_rect=uv_b, mat_idx=1, grime=0.85,
                   radius_fn=lambda t, r0=rt: r0 * (0.62 + 0.50 * abs(math.cos(t * math.pi)) + 0.08 * math.sin(t * 12.0)))
        # Cross-weaving lateral banyan tendrils anchoring deeply back into stone joints (`Y = +0.05m`)
        mid_p = pts[3]
        bot_p = pts[6]
        fork_pts = [
            mid_p,
            (mid_p[0] + (0.28 if ph < 2.8 else -0.28), -0.02, mid_p[2] - 0.44),
            (mid_p[0] + (0.52 if ph < 2.8 else -0.52),  0.04, max(0.0, mid_p[2] - 0.98)),
        ]
        b.add_tube(fork_pts, radius=rt * 0.52, segs=10, uv_rect=UV_BARK_DEEP if uv_b == UV_BARK_WARM else UV_BARK_WARM,
                   mat_idx=1, grime=0.8, radius_fn=lambda t, r0=rt * 0.56: r0 * (1.0 - 0.55 * t))
        toe_pts = [
            bot_p,
            (bot_p[0] + (-0.18 if ph < 2.8 else 0.18), -0.14, 0.34),
            (bot_p[0] + (-0.34 if ph < 2.8 else 0.34), -0.22, 0.00),
        ]
        b.add_tube(toe_pts, radius=rt * 0.48, segs=8, uv_rect=uv_b, mat_idx=1, grime=1.0,
                   radius_fn=lambda t, r0=rt * 0.52: r0 * (1.0 - 0.52 * t))
    # Lush spherical-normal epiphytic tropical ivy & fern tufts generously crowning root tops (hides tube caps cleanly!)
    for cx, cy, cz, cr in (
        (-0.42, -0.12, 3.22, 0.52),
        ( 0.04, -0.14, 3.42, 0.62),
        ( 0.48, -0.12, 3.16, 0.50),
        (-0.14, -0.06, 3.55, 0.54),
        ( 0.24, -0.06, 3.48, 0.50),
    ):
        _add_foliage_cluster_puff(b, (cx, cy, cz), cr, 7, f_uv["tropical_ivy"], rng, mat_idx=0, size_scale=1.22)
    ob = b.to_object("SM_Foliage_BaleteRoots_Organic_V4", [mats["foliage_v3"], mats["microprops"]])
    results.append(_finalize_and_export_foliage(ob, "SM_Foliage_BaleteRoots_Organic_V4", (0.0, -0.10, 2.2), 1.85, wind_base_z=2.4))

    out_json = os.path.join(SCRIPTS_V3_DIR, "report_v3_botany_foliage.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps([{"name": r["name"], "tris": r["tris"], "fbx_kb": r["fbx_kb"]} for r in results], indent=2))


if __name__ == "__main__":
    main()

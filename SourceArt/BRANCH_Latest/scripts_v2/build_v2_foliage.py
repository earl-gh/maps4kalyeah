r"""
BRANCH V2 Gate 3B — Stylized Spherical-Normal Leaf-Card Philippine Foliage (Blender 5.3.1 CPU).

Replaces V1's faceted N64 icosphere rocks & giant 2m rooftop palayok with true Riot VALORANT Ascent-grade
Core-Blob + Tightly-Cropped Domed Leaf-Cluster Cards using Blender 5.3 Data Transfer Spherical Custom Split Normals!

Builds and exports 3 assets into FoliageVista_V2/:
  1. SM_Foliage_ManilaMango_V2.fbx        (~380-520 tris, curved trunk + dark core + 22 domed leaf cards!)
  2. SM_Foliage_PalmCluster_V2.fbx        (~360-480 tris, twin arching Manila palm trunks + 14 curved frond cards!)
  3. SM_Foliage_BougainvilleaPaso_V2.fbx  (~300-440 tris, <=1.12m rolled terracotta paso + cascading bougainvillea!)

Maps 1:1 to T_Foliage_Manila_BC.png 2x2 UV quadrants locked in v2_uv_contract.json (#85/#87):
  - manila_mango:  (0.00, 0.50, 0.50, 1.00)
  - tropical_palm: (0.50, 0.50, 1.00, 1.00)
  - bougainvillea: (0.00, 0.00, 0.50, 0.50)
  - tropical_ivy:  (0.50, 0.00, 1.00, 0.50)
"""

import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import v2_hero_common as vc  # noqa: E402

UV_CONTRACT = vc.load_uv_contract()


def fol_uv(key):
    # Slight 3.5% tight inner crop to eliminate unused empty border pixels (<15% transparent waste!)
    u0, v0, u1, v1 = UV_CONTRACT["T_Foliage_Manila"]["uv_rects_u0_v0_u1_v1"][key]
    du = (u1 - u0) * 0.035
    dv = (v1 - v0) * 0.035
    return (u0 + du, v0 + dv, u1 - du, v1 - dv)


def micro_uv(key):
    return vc.pad_rect(tuple(UV_CONTRACT["T_BRANCH_MicroProps_1896_2026"]["grid_4x4_uv_rects"][key]), 0.008)


def mat_foliage():
    return vc.get_pbr_material(
        "M_BRANCH_Foliage_V2",
        bc_file="T_Foliage_Manila_BC.png",
        base_color=(0.32, 0.48, 0.28, 1.0),
        roughness=0.72,
        metallic=0.0,
        alpha_mode="CLIP",
        alpha_clip=0.45,
    )


def mat_micro():
    return vc.get_pbr_material(
        "M_BRANCH_MicroProps_V2",
        bc_file="T_BRANCH_MicroProps_1896_2026_BC.png",
        orm_file="T_BRANCH_MicroProps_1896_2026_ORM.png",
        base_color=(0.45, 0.34, 0.25, 1.0),
    )


def add_domed_oct_leaf_card(b, center_xyz, normal_dir, size_xy, uv_rect, mat_idx=0,
                            dome_depth=0.14, roll_angle=0.0, phase=0.5, double_sided=True):
    """
    Build a tightly cropped hexagonal/octagonal domed leaf-cluster card (6 tris single-sided -> 12 double)
    that hugs the painted leaf silhouette cleanly (<15% alpha border waste!) and curves softly outward.
    """
    c = Vector(center_xyz)
    n = Vector(normal_dir).normalized()
    up_ref = Vector((0, 0, 1)) if abs(n.z) < 0.92 else Vector((1, 0, 0))
    t1 = n.cross(up_ref).normalized()
    t2 = n.cross(t1).normalized()
    # Apply random in-plane roll rotation so every cluster feels hand-placed!
    cr, sr = math.cos(roll_angle), math.sin(roll_angle)
    u_vec = t1 * cr + t2 * sr
    v_vec = -t1 * sr + t2 * cr

    u0, v0, u1, v1 = uv_rect
    uc, vc_m = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ru, rv = 0.49 * (u1 - u0), 0.49 * (v1 - v0)
    rx, ry = size_xy[0] * 0.5, size_xy[1] * 0.5

    # Tightly cropped 6-gon umbrella card (center vertex pushed outward by dome_depth -> organic volume!)
    segs = 6
    def make_side(flip=False, offset=0.0):
        vc_vert = b.bm.verts.new(tuple(c + n * (dome_depth + offset)))
        rim_vs = []
        rim_uvs = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs + math.pi / 6.0
            ca, sa = math.cos(a), math.sin(a)
            p = c + u_vec * (ca * rx) + v_vec * (sa * ry) + n * offset
            rim_vs.append(b.bm.verts.new(tuple(p)))
            rim_uvs.append((uc + ca * ru, vc_m + sa * rv))
        fs = []
        for i in range(segs):
            j = (i + 1) % segs
            if not flip:
                f = b.bm.faces.new((vc_vert, rim_vs[i], rim_vs[j]))
                uvs = [(uc, vc_m), rim_uvs[i], rim_uvs[j]]
            else:
                f = b.bm.faces.new((vc_vert, rim_vs[j], rim_vs[i]))
                uvs = [(uc, vc_m), rim_uvs[j], rim_uvs[i]]
            for l, uv in zip(f.loops, uvs):
                l[b.uv_layer].uv = uv
            fs.append(f)
        b._tag_faces(fs, mat_idx=mat_idx, tint=phase, grime=0.0, smooth=True)
        return fs

    faces = make_side(flip=False, offset=0.0)
    if double_sided:
        # 2.5mm normal offset prevents any QA z-fighting while rendering cleanly from underside!
        faces += make_side(flip=True, offset=-0.0025)
    return faces


def add_curved_frond_card(b, base_xyz, yaw, pitch_start, length, width, arch_drop, uv_rect,
                          mat_idx=0, phase=0.5):
    """Build a gracefully arching 3-segment curved tropical palm frond card mapped to tropical_palm quadrant."""
    base = Vector(base_xyz)
    cy, sy = math.cos(yaw), math.sin(yaw)
    fwd = Vector((cy, sy, 0.0))
    right = Vector((-sy, cy, 0.0))
    u0, v0, u1, v1 = uv_rect

    # 4 longitudinal stations along the arching palm frond
    stations = [0.0, 0.32, 0.68, 1.0]
    w_scale = [0.30, 1.00, 0.92, 0.42]  # tapers cleanly at stem & pointed frond tip!
    rows_l, rows_r, rows_m = [], [], []
    for t, ws in zip(stations, w_scale):
        dist = t * length
        # Smooth upward launch curving gracefully down into tropical arch!
        z_off = dist * math.sin(pitch_start) - arch_drop * (t ** 2.0)
        mid = base + fwd * (dist * math.cos(pitch_start)) + Vector((0.0, 0.0, z_off))
        hw = width * 0.5 * ws
        # Subtle V-fold along frond spine so light catches left/right frond halves differently!
        v_drop = Vector((0.0, 0.0, -0.055 * ws))
        rows_l.append(mid - right * hw + v_drop)
        rows_m.append(mid)
        rows_r.append(mid + right * hw + v_drop)

    def build_strip(flip=False, z_off=0.0):
        off = Vector((0.0, 0.0, z_off))
        vl = [b.bm.verts.new(tuple(p + off)) for p in rows_l]
        vm = [b.bm.verts.new(tuple(p + off)) for p in rows_m]
        vr = [b.bm.verts.new(tuple(p + off)) for p in rows_r]
        fs = []
        um = 0.5 * (u0 + u1)
        for i in range(len(stations) - 1):
            va = v0 + stations[i] * (v1 - v0)
            vb = v0 + stations[i + 1] * (v1 - v0)
            if not flip:
                f1 = b.bm.faces.new((vl[i], vm[i], vm[i + 1], vl[i + 1]))
                f2 = b.bm.faces.new((vm[i], vr[i], vr[i + 1], vm[i + 1]))
                for l, uv in zip(f1.loops, [(u0, va), (um, va), (um, vb), (u0, vb)]):
                    l[b.uv_layer].uv = uv
                for l, uv in zip(f2.loops, [(um, va), (u1, va), (u1, vb), (um, vb)]):
                    l[b.uv_layer].uv = uv
            else:
                f1 = b.bm.faces.new((vl[i + 1], vm[i + 1], vm[i], vl[i]))
                f2 = b.bm.faces.new((vm[i + 1], vr[i + 1], vr[i], vm[i]))
                for l, uv in zip(f1.loops, [(u0, vb), (um, vb), (um, va), (u0, va)]):
                    l[b.uv_layer].uv = uv
                for l, uv in zip(f2.loops, [(um, vb), (u1, vb), (u1, va), (um, va)]):
                    l[b.uv_layer].uv = uv
            fs.extend([f1, f2])
        b._tag_faces(fs, mat_idx=mat_idx, tint=phase, grime=0.0, smooth=True)
        return fs

    fs = build_strip(flip=False, z_off=0.0)
    fs += build_strip(flip=True, z_off=-0.003)
    return fs


def write_foliage_vcolors(me, verts_co, rgba, z_min, z_max, canopy_center, canopy_radius, leaf_mat_idx=1):
    """
    R = WindWeight (0 on trunk/pot, 0.35..1.0 on outer foliage tips)
    G = ClusterPhase (deterministic organic phase)
    B = CoreToRim warmth (0 shaded core -> 1 sunlit golden canopy tips!)
    A = Smooth analytical AO clamped [0.62..1.00]
    """
    cc = Vector(canopy_center)
    for pi, poly in enumerate(me.polygons):
        is_leaf = (poly.material_index == leaf_mat_idx)
        for li in poly.loop_indices:
            co = verts_co[me.loops[li].vertex_index]
            p = Vector((float(co[0]), float(co[1]), float(co[2])))
            if not is_leaf:
                # Trunk or terracotta paso pot: zero wind sway!
                rgba[li, 0] = 0.0
                rgba[li, 1] = 0.0
                rgba[li, 2] = 0.0
                h_n = max(0.0, min(1.0, (p.z - z_min) / max(z_max - z_min, 0.5)))
                rgba[li, 3] = 0.72 + 0.24 * h_n
            else:
                d = (p - cc).length / max(canopy_radius, 0.4)
                d_clamped = max(0.0, min(1.0, d))
                top_bias = max(0.0, min(1.0, (p.z - (cc.z - canopy_radius * 0.6)) / (canopy_radius * 1.4)))
                phase = 0.5 + 0.5 * math.sin(p.x * 3.7 + p.y * 4.1 + p.z * 2.9)
                rgba[li, 0] = 0.25 + 0.75 * d_clamped
                rgba[li, 1] = phase
                rgba[li, 2] = max(0.0, min(1.0, 0.35 * d_clamped + 0.65 * top_bias))
                rgba[li, 3] = 0.64 + 0.36 * (0.45 * d_clamped + 0.55 * top_bias)


def build_and_merge_foliage_asset(name, trunk_builder, leaf_builder, materials,
                                  canopy_center, canopy_radius, ucx_fn, out_name):
    """
    Build trunk/pot mesh + foliage leaf-card mesh separately so Blender 5.3 Data Transfer Spherical
    Custom Split Normals transfer ONLY onto the foliage canopy (keeping crisp bark/pot shading!),
    then join cleanly with custom normals preserved!
    """
    ob_trunk = trunk_builder.to_object(f"{name}_Trunk", materials)
    ob_leaf = leaf_builder.to_object(f"{name}_Leaves", materials)

    # Finalize trunk with clean weighted normals (sharp bark/pot bevels!)
    vc.finalize_v2_mesh(ob_trunk, apply_bevel=False, apply_weighted_normals=True, generate_lightmap_uv=False)

    # Finalize leaf cards: triangulate first, THEN apply Blender 5.3 Data Transfer Spherical Custom Split Normals!
    vc.finalize_v2_mesh(ob_leaf, apply_bevel=False, apply_weighted_normals=False, generate_lightmap_uv=False)
    vc.apply_spherical_normals_data_transfer(ob_leaf, sphere_center=canopy_center,
                                             sphere_radius=canopy_radius * 1.35, z_bias=canopy_radius * 0.28)

    # Join trunk + spherical-normal leaf cards into single draw-call-lean mesh preserving custom split normals!
    bpy.ops.object.select_all(action="DESELECT")
    ob_trunk.select_set(True)
    ob_leaf.select_set(True)
    bpy.context.view_layer.objects.active = ob_leaf
    bpy.ops.object.join()
    ob = ob_leaf
    ob.name = name
    ob.data.name = name

    # Recompute custom foliage vertex colors across combined mesh + pack UVMap_Lightmap!
    me = ob.data
    verts_co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", verts_co)
    verts_co = verts_co.reshape(-1, 3)
    z_min, z_max = float(verts_co[:, 2].min()), float(verts_co[:, 2].max())
    rgba = np.ones((len(me.loops), 4), dtype=np.float32)
    write_foliage_vcolors(me, verts_co, rgba, z_min, z_max, canopy_center, canopy_radius, leaf_mat_idx=1)
    ca = me.color_attributes["Col"]
    ca.data.foreach_set("color", rgba.ravel())

    # Pack UVMap_Lightmap
    lm = me.uv_layers.get("UVMap_Lightmap") or me.uv_layers.new(name="UVMap_Lightmap")
    me.uv_layers.active = lm
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.lightmap_pack(PREF_CONTEXT="ALL_FACES", PREF_PACK_IN_ONE=False, PREF_MARGIN_DIV=0.25)
    bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True

    ucx_list = ucx_fn(name)
    audit = vc.audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    fbx_path = os.path.join(vc.FOLIAGE_VISTA_V2_DIR, out_name)
    audit["fbx_kb"] = vc.export_fbx_v2([ob] + ucx_list, fbx_path, save_blend_name=f"{name}.blend")
    audit["fbx_path"] = fbx_path
    audit["has_custom_normals"] = bool(ob.data.has_custom_normals)
    assert audit["has_custom_normals"], f"{name}: missing spherical custom split normals!"
    return audit


# =============================================================================
# 1. SM_Foliage_ManilaMango_V2 (Core-Blob + 22 Domed Leaf-Cluster Cards w/ Spherical Normals!)
# =============================================================================
def build_manila_mango_v2():
    vc.reset_scene()
    m_mic = mat_micro()    # slot 0 (bark)
    m_fol = mat_foliage()  # slot 1 (leaf cards + dark inner core)
    b_trunk = vc.HeroMeshBuilder(tile_width=2.0)
    b_leaf = vc.HeroMeshBuilder(tile_width=1.0)

    UV_BARK  = micro_uv("oak_barrel_staves")
    UV_MANGO = fol_uv("manila_mango")
    # Inner dark core samples inner dense foliage center of mango quadrant (100% opaque core!)
    UV_CORE  = (UV_MANGO[0] + 0.14, UV_MANGO[1] + 0.14, UV_MANGO[2] - 0.14, UV_MANGO[3] - 0.14)

    # Curved organic tapering Manila mango trunk + 3 forked main branches (Z = 0.00..3.15m)
    trunk_pts = [(0.00, 0.00, 0.00), (0.04, -0.03, 0.85), (0.08, 0.02, 1.75), (0.04, 0.05, 2.55)]
    b_trunk.add_tube(trunk_pts, radius=0.22, segs=7, uv_rect=UV_BARK, mat_idx=0, grime=0.9,
                     radius_fn=lambda t: 0.24 * (1.0 - 0.45 * t))
    # 3 ascending forked limbs disappearing smoothly into the canopy
    limbs = [
        [(0.05, 0.03, 2.15), (0.58, 0.32, 2.85), (0.95, 0.48, 3.35)],
        [(0.04, 0.02, 2.25), (-0.54, 0.35, 2.95), (-0.88, 0.56, 3.45)],
        [(0.04, 0.04, 2.35), (0.08, -0.62, 3.05), (0.12, -0.96, 3.55)],
    ]
    for lpts in limbs:
        b_trunk.add_tube(lpts, radius=0.11, segs=5, uv_rect=UV_BARK, mat_idx=0, grime=0.0,
                         radius_fn=lambda t: 0.12 * (1.0 - 0.55 * t))

    # Shaded dark organic inner canopy core (2 small rounded low-poly puffs hidden inside leaf cards!)
    canopy_c = Vector((0.02, 0.04, 3.65))
    for ox, oy, oz, rx, rz in ((0.0, 0.0, 3.65, 1.15, 0.78), (0.45, 0.28, 3.45, 0.72, 0.55), (-0.42, -0.25, 3.50, 0.74, 0.56)):
        core_prof = [(0.0, oz - rz), (rx * 0.72, oz - rz * 0.6), (rx, oz),
                     (rx * 0.72, oz + rz * 0.65), (0.0, oz + rz)]
        b_leaf.add_lathe(core_prof, segs=7, center_xy=(ox, oy), uv_rect=UV_CORE, mat_idx=1, grime=0.0, smooth=True)

    # 22 Tightly-Cropped Domed Mango Leaf-Cluster Cards distributed organically around canopy shell!
    rng = random.Random(18961)
    # Fibonacci golden-spiral sphere distribution for balanced lush 360-deg silhouette!
    n_cards = 22
    golden_ang = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n_cards):
        t = (i + 0.5) / n_cards
        y_s = 1.0 - 1.55 * t  # denser on upper/mid dome, lifted cleanly above Band 2!
        r_s = math.sqrt(max(0.05, 1.0 - y_s * y_s))
        theta = golden_ang * i
        dir_v = Vector((math.cos(theta) * r_s, math.sin(theta) * r_s, y_s * 0.82)).normalized()
        rad_shell = Vector((dir_v.x * 1.48, dir_v.y * 1.48, dir_v.z * 1.05))
        pos = canopy_c + rad_shell * rng.uniform(0.86, 1.08)
        sz = rng.uniform(1.15, 1.48)
        add_domed_oct_leaf_card(
            b_leaf, pos, dir_v, (sz, sz * rng.uniform(0.88, 1.08)),
            UV_MANGO, mat_idx=1, dome_depth=0.16, roll_angle=rng.uniform(0, math.tau),
            phase=rng.random(), double_sided=True,
        )

    return build_and_merge_foliage_asset(
        "SM_Foliage_ManilaMango_V2", b_trunk, b_leaf, [m_mic, m_fol],
        canopy_center=(0.02, 0.04, 3.65), canopy_radius=1.75,
        ucx_fn=lambda n: [vc.add_ucx_cylinder(n, 1, 0.0, 0.0, 0.0, 2.6, radius=0.28, segs=8)],
        out_name="SM_Foliage_ManilaMango_V2.fbx",
    )


# =============================================================================
# 2. SM_Foliage_PalmCluster_V2 (Twin Arching Manila Palms + 14 Curved Frond Cards!)
# =============================================================================
def build_palm_cluster_v2():
    vc.reset_scene()
    m_mic = mat_micro()    # slot 0
    m_fol = mat_foliage()  # slot 1
    b_trunk = vc.HeroMeshBuilder(tile_width=2.0)
    b_leaf = vc.HeroMeshBuilder(tile_width=1.0)

    UV_BARK = micro_uv("oak_barrel_staves")
    UV_PALM = fol_uv("tropical_palm")
    rng = random.Random(18962)

    # Twin gracefully arching tropical palm trunks (slender ringed Manila trunks + LUSH fuller frond crowns!)
    palms = [
        # (crown_pts, r_base, r_top, frond_count, frond_len, frond_w)
        ([(-0.20, -0.08, 0.00), (-0.16, -0.04, 1.35), (0.04, 0.12, 2.75), (0.30, 0.26, 4.05), (0.46, 0.34, 4.82)],
         0.135, 0.072, 11, 2.05, 1.28),
        ([(0.28, 0.16, 0.00), (0.16, 0.10, 1.05), (-0.08, -0.06, 2.15), (-0.30, -0.20, 3.12), (-0.42, -0.26, 3.60)],
         0.115, 0.065, 9, 1.72, 1.12),
    ]
    for pts, rb, rt, n_f, flen, fw in palms:
        b_trunk.add_tube(pts, radius=rb, segs=6, uv_rect=UV_BARK, mat_idx=0, grime=0.85,
                         radius_fn=lambda t, rb=rb, rt=rt: rb * (1.0 - t) + rt * t)
        crown = Vector(pts[-1])
        # Lush 2-tier palm crown rosette (outer drooping tropical umbrella + upright sunlit center plume!)
        for i in range(n_f):
            yaw = (2.0 * math.pi * i / n_f) + rng.uniform(-0.14, 0.14)
            is_upper = (i % 2 == 0)
            pitch = rng.uniform(0.55, 0.78) if is_upper else rng.uniform(0.12, 0.32)
            drop = rng.uniform(0.68, 0.92) if is_upper else rng.uniform(0.88, 1.15)
            add_curved_frond_card(
                b_leaf, crown - Vector((0, 0, 0.05)), yaw, pitch,
                flen * rng.uniform(0.92, 1.08), fw * rng.uniform(0.94, 1.08),
                drop, UV_PALM, mat_idx=1, phase=rng.random(),
            )
        # Crown heart dome card filling center top cleanly
        add_domed_oct_leaf_card(b_leaf, crown + Vector((0, 0, 0.18)), (0, 0, 1),
                                (fw * 1.05, fw * 1.05), UV_PALM, mat_idx=1, dome_depth=0.22,
                                roll_angle=rng.uniform(0, math.tau), phase=0.5, double_sided=True)

    return build_and_merge_foliage_asset(
        "SM_Foliage_PalmCluster_V2", b_trunk, b_leaf, [m_mic, m_fol],
        canopy_center=(0.05, 0.05, 4.35), canopy_radius=2.25,
        ucx_fn=lambda n: [vc.add_ucx_cylinder(n, 1, 0.05, 0.05, 0.0, 4.2, radius=0.48, segs=8)],
        out_name="SM_Foliage_PalmCluster_V2.fbx",
    )


# =============================================================================
# 3. SM_Foliage_BougainvilleaPaso_V2 (<= 1.12m Alcove Terracotta Paso — NO 2m Rooftop Palayok!)
# =============================================================================
def build_bougainvillea_paso_v2():
    vc.reset_scene()
    m_mic = mat_micro()    # slot 0 (terracotta paso)
    m_fol = mat_foliage()  # slot 1 (bougainvillea + ivy cards)
    b_pot = vc.HeroMeshBuilder(tile_width=1.0)
    b_leaf = vc.HeroMeshBuilder(tile_width=1.0)

    UV_PASO = micro_uv("terracotta_paso")
    UV_BOUG = fol_uv("bougainvillea")
    UV_IVY  = fol_uv("tropical_ivy")
    UV_CORE = (UV_BOUG[0] + 0.12, UV_BOUG[1] + 0.12, UV_BOUG[2] - 0.12, UV_BOUG[3] - 0.12)

    # Authentic handmade thick rolled-rim Philippine terracotta paso clay pot (Ø0.46m x 0.44m H!)
    paso_prof = [
        (0.00, 0.00),
        (0.15, 0.00),
        (0.21, 0.34),
        (0.24, 0.37),   # Thick handmade rolled rim collar
        (0.24, 0.44),
        (0.19, 0.44),
        (0.18, 0.38),
        (0.00, 0.38),
    ]
    b_pot.add_lathe(paso_prof, segs=12, uv_rect=UV_PASO, mat_idx=0, grime=0.95, smooth=True)

    # Compact dark inner foliage mound core inside pot mouth (Z=0.40..0.90m)
    core_prof = [(0.0, 0.39), (0.24, 0.48), (0.29, 0.68), (0.22, 0.86), (0.0, 0.92)]
    b_leaf.add_lathe(core_prof, segs=7, uv_rect=UV_CORE, mat_idx=1, grime=0.0, smooth=True)

    # 13 Tightly-Cropped Domed Magenta Bougainvillea Blossom-and-Leaf Cards (peaking cleanly ~1.08m!)
    rng = random.Random(18963)
    canopy_c = Vector((0.0, 0.0, 0.72))
    golden_ang = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(13):
        t = (i + 0.5) / 13.0
        z_s = 0.92 - 1.35 * t
        r_s = math.sqrt(max(0.05, 1.0 - z_s * z_s))
        th = golden_ang * i
        dir_v = Vector((math.cos(th) * r_s, math.sin(th) * r_s, max(-0.25, z_s))).normalized()
        pos = canopy_c + Vector((dir_v.x * 0.30, dir_v.y * 0.30, dir_v.z * 0.24))
        sz = rng.uniform(0.38, 0.48)
        add_domed_oct_leaf_card(
            b_leaf, pos, dir_v, (sz, sz), UV_BOUG, mat_idx=1,
            dome_depth=0.06, roll_angle=rng.uniform(0, math.tau), phase=rng.random(), double_sided=True,
        )

    # 3 Delicate Cascading Tropical Ivy Sprigs draping over the terracotta paso rim!
    for k in range(3):
        ang = 2.0 * math.pi * k / 3.0 + 0.4
        dir_v = Vector((math.cos(ang), math.sin(ang), -0.35)).normalized()
        pos = Vector((0.25 * math.cos(ang), 0.25 * math.sin(ang), 0.34))
        add_domed_oct_leaf_card(
            b_leaf, pos, dir_v, (0.28, 0.34), UV_IVY, mat_idx=1,
            dome_depth=0.04, roll_angle=0.0, phase=rng.random(), double_sided=True,
        )

    audit = build_and_merge_foliage_asset(
        "SM_Foliage_BougainvilleaPaso_V2", b_pot, b_leaf, [m_mic, m_fol],
        canopy_center=(0.0, 0.0, 0.72), canopy_radius=0.52,
        ucx_fn=lambda n: [vc.add_ucx_cylinder(n, 1, 0.0, 0.0, 0.0, 0.45, radius=0.25, segs=8)],
        out_name="SM_Foliage_BougainvilleaPaso_V2.fbx",
    )
    assert audit["z_min_max"][1] <= 1.25, f"BougainvilleaPaso too tall (ban 2m palayok!): {audit['z_min_max']}"
    return audit


def main():
    results = [
        build_manila_mango_v2(),
        build_palm_cluster_v2(),
        build_bougainvillea_paso_v2(),
    ]
    print("@@JSON@@" + json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

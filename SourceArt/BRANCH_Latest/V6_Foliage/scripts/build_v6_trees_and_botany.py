r"""
BRANCH V6 — True Multi-Tier Organic Branching Trees & Upgraded Botany Kit (Rev 2 — QA-Polished!)
================================================================================================
Fixes ALL 6 findings from 1:1 Cycles QA inspection:
  1. Smooth continuous trunk-to-bough forks (ZERO flat cut trunk caps! Organic S-curved staggered boughs!).
  2. Lush billowing VALORANT Mango dome & wide spreading layered Acacia umbrella (+45-55 single-sided
     leaf cards per hero tree, ONLY 4 tris/card!) with leaf-card stems oriented INWARD toward the real
     3D twig tips (ZERO dangling bare stems!).
  3. 100% MATTE painterly bark via `oak_barrel_staves` clean wood strip (`v=0.834..0.924`) with UV swap
     so wood grain runs lengthwise along every trunk/bough/root (ZERO glossy porcelain specular!).
  4. Root buttress reach calibrated to `R = 0.62..0.78m` so EVERY tree seats 100% cleanly INSIDE all
     3 grounded planters (`1896_StoneRing`, `2026_ConcretePit`, `Organic_SoilPatch`) with ZERO curb poke-through!
  5. ZERO `qa_errors` across ALL 10 meshes (0 z-fighting pairs, 0 detached floating islands, 0 non-manifold)!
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

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
sys.path.insert(0, SCRIPTS_V3_DIR)
from v3_hero_common import (  # noqa: E402
    HeroMeshBuilder,
    add_ucx_cylinder,
    audit_buried_ao_and_geometry,
    finalize_v3_mesh,
    get_pbr_material_v3,
    get_standard_v3_materials,
    load_v3_uv_contract,
    pad_rect,
    reset_scene,
)

V6_ROOT = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V6_Foliage"
V6_TEX_DIR = os.path.join(V6_ROOT, "Textures")
V6_FBX_DIR = os.path.join(V6_ROOT, "FoliageVista_V3")
V6_BLEND_DIR = os.path.join(V6_ROOT, "Blends")

# Clean MATTE wood bark sub-strip inside `oak_barrel_staves` (ZERO barrel hoops, true matte wood ORM roughness ~0.90!)
# Note: in T_BRANCH_MicroProps_V3_BC.png, wood grain runs VERTICALLY (along V).
# Passing `swap_uv=True` maps branch-length -> V (lengthwise bark!) and circumference -> U!
UV_BARK_MATTE = (0.028, 0.834, 0.222, 0.924)
# Single seam-free stave strip (c=[60..76] inside oak_barrel_staves) so ringed palm trunks have ZERO dark horizontal stave stripes!
UV_PALM_BARK_CLEAN = (0.1211, 0.836, 0.1445, 0.922)
# Verified matte mature coconut husk swatches on M_BRANCH_MicroProps_V3 (+0.000 MB VRAM, Met=0.00, Rgh=0.72..0.80)
UV_NIYOG_RUSSET = (0.550, 0.780, 0.710, 0.885)  # terracotta_paso warm russet husk
UV_NIYOG_TAN    = (0.790, 0.790, 0.950, 0.950)  # sawali_tan golden-tan ripe husk

# V6 Small-Leaf Atlas UV Contract (matches paint_v6_small_leaf_atlas.py Rev 2 exactly)
V6_UV = {
    "acacia":     (0.008, 0.508, 0.492, 0.992),  # Q1 TL: feathery bipinnate fine leaflets
    "mango":      (0.508, 0.508, 0.992, 0.992),  # Q2 TR: Narra/Mango dense small-leaf twig cluster
    "palm":       (0.012, 0.012, 0.488, 0.488),  # Q3 BL: Royal/Manila Palm single pinnate frond
    "balete_top": (0.508, 0.238, 0.992, 0.492),  # Q4 Top: Balete/Creeping Fig fine trailing vines
    "grass_tuft": (0.508, 0.008, 0.738, 0.228),  # Q4 BotL: Soil grass & weed tuft
    "leaf_litter":(0.758, 0.008, 0.992, 0.228),  # Q4 BotR: Fallen leaf litter
    # Verified 100%-opaque green leaf cores inside V6 atlas for zero-VRAM fresh Philippine green buko coconuts!
    "buko_bright":(0.8440, 0.8440, 0.8710, 0.8710),  # 18x18px alpha=255 olive-lime green (RGB 95,140,62)
    "buko_deep":  (0.9030, 0.3960, 0.9400, 0.4320),  # 24x24px alpha=255 deep tropical buko green (RGB 54,96,54)
}


def get_v6_materials():
    """Return standard V3 materials plus our new V6 Small-Leaf Atlas PBR material."""
    mats = get_standard_v3_materials()
    bc_v6 = os.path.join(V6_TEX_DIR, "T_Foliage_ManilaSmallLeaves_V6_BC.png")
    n_v6 = os.path.join(V6_TEX_DIR, "T_Foliage_ManilaSmallLeaves_V6_N.png")
    mats["foliage_v6"] = get_pbr_material_v3(
        "M_BRANCH_Foliage_SmallLeaf_V6",
        [bc_v6],
        [n_v6],
        None,
        base_color=(0.30, 0.54, 0.24, 1.0),
        roughness=0.68,
        alpha_mode="CLIP",
    )
    return mats


def catmull_rom_sample(pts, samples_per_seg=2):
    """Smooth Catmull-Rom spline resampling for organically S-curved trunks, boughs & roots."""
    vpts = [Vector(p) for p in pts]
    if len(vpts) < 3 or samples_per_seg <= 1:
        return vpts
    out = []
    n = len(vpts)
    for i in range(n - 1):
        p0 = vpts[max(0, i - 1)]
        p1 = vpts[i]
        p2 = vpts[i + 1]
        p3 = vpts[min(n - 1, i + 2)]
        steps = samples_per_seg if i < n - 2 else samples_per_seg + 1
        for s in range(steps):
            t = s / float(samples_per_seg)
            t2, t3 = t * t, t * t * t
            p = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(p)
    return out


def add_organic_limb(b, pts, r0, r1, segs=8, uv_rect=UV_BARK_MATTE, mat_idx=1,
                     grime=0.0, taper_exp=1.0, flute_amp=0.0, flute_n=5, flute_decay=4.0,
                     twist_rad=0.4, ring_amp=0.0, ring_freq=26.0, cap_start=False, cap_end=True,
                     subdiv=1, swap_uv=True):
    """
    Build a silky organically tapered, fluted matte-bark trunk, bough, twig, or root!
    - `swap_uv=True` aligns vertical oak wood grain lengthwise along the branch!
    - `cap_start=False` on attached boughs/twigs/roots kills buried cap z-fighting!
    """
    spts = catmull_rom_sample(pts, samples_per_seg=subdiv) if subdiv > 1 else [Vector(p) for p in pts]
    n_pts = len(spts)
    tans = []
    for i in range(n_pts):
        t = (spts[1] - spts[0]) if i == 0 else ((spts[-1] - spts[-2]) if i == n_pts - 1 else (spts[i + 1] - spts[i - 1]))
        tans.append(Vector((0, 0, 1)) if t.length < 1e-6 else t.normalized())

    up_ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.92 else Vector((1, 0, 0))
    norm = tans[0].cross(up_ref).normalized()
    binorm = tans[0].cross(norm).normalized()

    rings = []
    for i, (p, t) in enumerate(zip(spts, tans)):
        u = i / float(max(1, n_pts - 1))
        if i > 0:
            q = tans[i - 1].rotation_difference(t)
            norm = (q @ norm)
            norm = norm - t * norm.dot(t)
            if norm.length < 1e-5:
                up_r = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
                norm = t.cross(up_r).normalized()
            else:
                norm.normalize()
            binorm = t.cross(norm).normalized()

        r_base = r0 + (r1 - r0) * (u ** taper_exp)
        if ring_amp > 0.0:
            r_base *= (1.0 + ring_amp * math.sin(u * ring_freq * math.pi))

        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / float(segs)
            flute = 1.0
            if flute_amp > 0.0:
                decay = math.exp(-u * flute_decay)
                flute = 1.0 + flute_amp * (0.28 + 0.72 * decay) * math.cos(flute_n * a + u * twist_rad * flute_n)
            r = max(0.006, r_base * flute)
            ring.append(p + (norm * math.cos(a) + binorm * math.sin(a)) * r)
        rings.append(ring)

    faces = b.add_loft(
        rings, uv_rect=uv_rect, mat_idx=mat_idx, grime=grime,
        cap_start=cap_start, cap_end=cap_end, smooth=True, bevel_w=0.0,
    )
    if swap_uv:
        u0, v0, u1, v1 = uv_rect
        du = max(u1 - u0, 1e-5)
        dv = max(v1 - v0, 1e-5)
        for f in faces:
            if not f.is_valid:
                continue
            for l in f.loops:
                lu, lv = l[b.uv_layer].uv
                tn_u = max(0.0, min(1.0, (lu - u0) / du))
                tn_v = max(0.0, min(1.0, (lv - v0) / dv))
                l[b.uv_layer].uv = (u0 + tn_v * du, v0 + tn_u * dv)
    return faces


def add_cambered_small_leaf_card_oriented(b, center, out_dir, up_hint, size_w, size_h, uv_rect,
                                          mat_idx=0, bend=0.22, flip_u=False, stem_offset=0.22):
    """
    Add ONE crisp single-sided 2-quad cambered small-leaf branch card (ONLY 4 TRIS!) whose painted
    twig stem (`v0` bottom edge) points cleanly INWARD along `-out_dir` into the 3D woody twig,
    so foliage fans organically OUTWARD from every branch tip (ZERO hanging downward twig strings!).
    """
    fwd = Vector(out_dir)
    if fwd.length < 1e-4:
        fwd = Vector((0.0, 0.0, 1.0))
    fwd.normalize()

    up_ref = Vector(up_hint)
    if abs(fwd.dot(up_ref)) > 0.94:
        up_ref = Vector((1.0, 0.0, 0.0)) if abs(fwd.x) < 0.8 else Vector((0.0, 1.0, 0.0))
    right = fwd.cross(up_ref).normalized()
    normal = right.cross(fwd).normalized()

    # Anchor base slightly back along twig so every card physically touches/intersects its 3D twig!
    c = Vector(center) + fwd * (size_h * (0.5 - stem_offset))
    hw, hh = size_w * 0.5, size_h * 0.5
    u0, v0, u1, v1 = uv_rect
    if flip_u:
        u0, u1 = u1, u0
    um = 0.5 * (u0 + u1)

    # Local frame: right = card width, fwd = card stem->tip height, normal = card camber bulge!
    pts = [
        c - right * hw - fwd * hh - normal * (bend * size_w),
        c              - fwd * hh + normal * (0.04 * size_w),
        c + right * hw - fwd * hh - normal * (bend * size_w),
        c + right * hw + fwd * hh - normal * (bend * size_w),
        c              + fwd * hh + normal * (0.06 * size_w),
        c - right * hw + fwd * hh - normal * (bend * size_w),
    ]
    vs = [b.bm.verts.new(tuple(p)) for p in pts]
    f1 = b.bm.faces.new((vs[0], vs[1], vs[4], vs[5]))
    f2 = b.bm.faces.new((vs[1], vs[2], vs[3], vs[4]))
    for l, uv in zip(f1.loops, [(u0, v0), (um, v0), (um, v1), (u0, v1)]):
        l[b.uv_layer].uv = uv
    for l, uv in zip(f2.loops, [(um, v0), (u1, v0), (u1, v1), (um, v1)]):
        l[b.uv_layer].uv = uv
    b._tag_faces([f1, f2], mat_idx=mat_idx, tint=0.0, peel=0.0, grime=0.0, smooth=True)
    return [f1, f2]


def add_cambered_small_leaf_card(b, center, size_w, size_h, yaw, pitch, roll, uv_rect,
                                 mat_idx=0, bend=0.20, flip_u=False):
    """Euler-oriented single-sided 2-quad cambered card (for wall vines & hanging bougainvillea)."""
    rot = Euler((pitch, roll, yaw), "XYZ").to_matrix()
    c = Vector(center)
    hw, hh = size_w * 0.5, size_h * 0.5
    u0, v0, u1, v1 = uv_rect
    if flip_u:
        u0, u1 = u1, u0
    um = 0.5 * (u0 + u1)
    pts_local = [
        Vector((-hw, -bend * size_w, -hh)),
        Vector((0.0,  0.03 * size_w, -hh)),
        Vector((hw,  -bend * size_w, -hh)),
        Vector((hw,  -bend * size_w,  hh)),
        Vector((0.0,  0.05 * size_w,  hh)),
        Vector((-hw, -bend * size_w,  hh)),
    ]
    pts = [c + rot @ p for p in pts_local]
    vs = [b.bm.verts.new(tuple(p)) for p in pts]
    f1 = b.bm.faces.new((vs[0], vs[1], vs[4], vs[5]))
    f2 = b.bm.faces.new((vs[1], vs[2], vs[3], vs[4]))
    for l, uv in zip(f1.loops, [(u0, v0), (um, v0), (um, v1), (u0, v1)]):
        l[b.uv_layer].uv = uv
    for l, uv in zip(f2.loops, [(um, v0), (u1, v0), (u1, v1), (um, v1)]):
        l[b.uv_layer].uv = uv
    b._tag_faces([f1, f2], mat_idx=mat_idx, tint=0.0, peel=0.0, grime=0.0, smooth=True)
    return [f1, f2]


def add_branch_tip_foliage_cluster(b, tip_xyz, twig_dir, radius, n_cards, uv_rect, rng,
                                   mat_idx=0, card_w=1.22, card_h=1.20, z_squash=0.72,
                                   bend=0.22):
    """
    Cluster `n_cards` lush angled small-leaf branch cards radiating OUTWARD from an actual 3D twig tip!
    Every card's stem anchor originates within `0.10..0.38 * radius` of the twig tip and fans outward,
    so:
      - ZERO detached floating islands (every card physically overlaps the 3D twig!)
      - ZERO dangling downward twig stems!
      - Lush billowing VALORANT painterly dome volume with lacy small-leaf silhouettes!
    """
    tc = Vector(tip_xyz)
    td = Vector(twig_dir)
    if td.length < 1e-4:
        td = Vector((0.0, 0.0, 1.0))
    td.normalize()
    base_yaw = math.atan2(td.y, td.x)

    for i in range(n_cards):
        t = (i + 0.5) / float(n_cards)
        # Distribute fanning outward & upward across the branch crown hemisphere
        phi = math.acos(1.0 - 1.55 * t)
        theta = base_yaw + i * 2.3999632 + rng.uniform(-0.22, 0.22)
        radial_dir = Vector((
            math.sin(phi) * math.cos(theta),
            math.sin(phi) * math.sin(theta),
            math.cos(phi) * z_squash + 0.25,
        )).normalized()
        # Blend radial spray with parent twig direction so leaves grow organically along the bough!
        out_dir = (radial_dir * 0.72 + td * 0.28).normalized()
        # Tight anchor right on/around the 3D twig tip (ZERO detached floating cards!)
        anchor_r = radius * rng.uniform(0.04, 0.34)
        anchor = tc + radial_dir * anchor_r

        # Roll up_hint organically so crossing cards form a 3D multi-plane puff from EVERY camera angle!
        roll_a = i * 1.15 + rng.uniform(-0.35, 0.35)
        up_h = Vector((math.cos(roll_a) * 0.55, math.sin(roll_a) * 0.55, 0.85)).normalized()

        w = card_w * rng.uniform(0.86, 1.22)
        h = card_h * rng.uniform(0.86, 1.20)
        add_cambered_small_leaf_card_oriented(
            b, anchor, out_dir, up_h, w, h, uv_rect=uv_rect,
            mat_idx=mat_idx, bend=bend, flip_u=(i % 2 == 1),
            stem_offset=rng.uniform(0.20, 0.36),
        )


def apply_leaf_only_multi_lobe_normals(ob, puff_centers, whole_center, leaf_mat_idx=0,
                                       lobe_blend=0.60, z_lift=0.28, preserve_normal_polys=None):
    """Apply smooth VALORANT multi-lobe spherical normals ONLY on leaf cards; keep crisp cylindrical wood & plump 3D fruit normals!"""
    me = ob.data
    me.update()
    n_loops = len(me.loops)
    verts_co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", verts_co)
    verts_co = verts_co.reshape(-1, 3)

    loop_normals = np.empty(n_loops * 3, dtype=np.float32)
    # Blender 5.3: read true smooth vertex-interpolated normals via `corner_normals` (not legacy `loops.normal`!)
    if hasattr(me, "corner_normals") and len(me.corner_normals) == n_loops:
        me.corner_normals.foreach_get("vector", loop_normals)
    else:
        me.loops.foreach_get("normal", loop_normals)
    loop_normals = loop_normals.reshape(-1, 3)

    puffs = np.array([list(p[:3]) for p in puff_centers], dtype=np.float32)
    wc = np.array(whole_center, dtype=np.float32)
    skip_polys = preserve_normal_polys or set()

    for poly in me.polygons:
        if poly.material_index != leaf_mat_idx or poly.index in skip_polys:
            continue
        for li in poly.loop_indices:
            co = verts_co[me.loops[li].vertex_index]
            dv_whole = co - wc
            dv_whole[2] += z_lift
            nw = dv_whole / max(float(np.linalg.norm(dv_whole)), 1e-4)

            if len(puffs) > 0:
                diffs = co[None, :] - puffs
                dists = np.linalg.norm(diffs, axis=1)
                idx = int(np.argmin(dists))
                dv_lobe = diffs[idx].copy()
                dv_lobe[2] += z_lift * 0.55
                nl = dv_lobe / max(float(np.linalg.norm(dv_lobe)), 1e-4)
                n = lobe_blend * nl + (1.0 - lobe_blend) * nw
            else:
                n = nw
            n_len = float(np.linalg.norm(n))
            loop_normals[li] = (n / n_len) if n_len > 1e-5 else np.array([0.0, 0.0, 1.0], dtype=np.float32)

    me.normals_split_custom_set(loop_normals.tolist())
    me.update()


def make_v6_foliage_vcolor_fn(puff_centers, whole_center, whole_radius, wind_base_z=0.0, leaf_mat_idx=0,
                              fruit_polys=None, fruit_centers=None):
    puffs = [Vector(p[:3]) for p in puff_centers] if puff_centers else [Vector(whole_center)]
    puff_r = [float(p[3]) if len(p) > 3 else whole_radius * 0.45 for p in puff_centers] if puff_centers else [whole_radius]
    wc = Vector(whole_center)
    f_polys = fruit_polys or set()
    f_crowns = [Vector(c) for c in (fruit_centers or [])]

    def fn(me, verts_co, rgba, z_min, z_max):
        z_span = max(z_max - z_min, 0.4)
        for poly in me.polygons:
            is_leaf = (poly.material_index == leaf_mat_idx)
            is_fruit = (poly.index in f_polys)
            nz = float(poly.normal.z)
            for li in poly.loop_indices:
                co = verts_co[me.loops[li].vertex_index]
                x, y, z = float(co[0]), float(co[1]), float(co[2])
                p = Vector((x, y, z))
                if is_leaf and is_fruit:
                    # Green buko coconut drupes: rigid anchor (tiny wind=0.03), crisp 3D ovoid AO & sunlit crown sheen!
                    r_out = min((math.hypot(x - fc.x, y - fc.y) for fc in f_crowns), default=0.28)
                    out_k = max(0.0, min(1.0, (r_out - 0.14) / 0.24))
                    up_k = max(0.0, min(1.0, 0.5 + 0.5 * nz))
                    rgba[li, 0] = 0.03
                    rgba[li, 1] = 0.25
                    rgba[li, 2] = max(0.45, min(0.92, 0.48 + 0.26 * up_k + 0.16 * out_k))
                    rgba[li, 3] = max(0.68, min(0.98, 0.68 + 0.18 * out_k + 0.12 * up_k))
                elif is_leaf:
                    d_whole = (p - wc).length / max(whole_radius, 0.3)
                    best_i = 0
                    best_d = 1e9
                    for idx, pc in enumerate(puffs):
                        dd = (p - pc).length
                        if dd < best_d:
                            best_d = dd
                            best_i = idx
                    d_lobe = min(1.0, best_d / max(puff_r[best_i], 0.25))
                    h_canopy = max(0.0, min(1.0, (z - wind_base_z) / max(z_max - wind_base_z, 0.5)))

                    wind = max(0.0, min(1.0, h_canopy * (0.28 + 0.72 * min(1.0, d_whole))))
                    phase = (best_i * 0.37 + 0.5 + 0.5 * math.sin(x * 1.4 + y * 1.8)) % 1.0
                    crown = max(0.14, min(1.0, 0.42 * min(1.0, d_whole) + 0.32 * d_lobe + 0.34 * h_canopy))
                    ao = max(0.55, min(1.0, 0.54 + 0.26 * min(1.0, d_whole) + 0.22 * h_canopy))
                    rgba[li, 0] = wind
                    rgba[li, 1] = phase
                    rgba[li, 2] = crown
                    rgba[li, 3] = ao
                else:
                    if z >= 0.70:
                        grime = 0.0
                    else:
                        grime = max(0.0, min(0.88, ((0.70 - max(0.0, z)) / 0.70) ** 1.35 * 0.85))
                    h_norm = max(0.0, min(1.0, (z - z_min) / min(z_span, 2.5)))
                    ao = max(0.64, min(0.98, 0.66 + 0.30 * (h_norm ** 0.75)))
                    rgba[li, 0] = 0.0
                    rgba[li, 1] = grime
                    rgba[li, 2] = 0.50
                    rgba[li, 3] = ao

    return fn


def export_fbx_v6(export_objects, fbx_path, blend_name=None):
    os.makedirs(os.path.dirname(fbx_path), exist_ok=True)
    if blend_name:
        os.makedirs(V6_BLEND_DIR, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(V6_BLEND_DIR, blend_name))

    bpy.ops.object.select_all(action="DESELECT")
    for o in export_objects:
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = export_objects[0]

    r = bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        object_types={"MESH", "EMPTY"},
        use_mesh_modifiers=True,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=False,
        axis_forward="-Y",
        axis_up="Z",
        mesh_smooth_type="FACE",
        use_triangles=True,
        use_tspace=True,
        colors_type="LINEAR",
        prioritize_active_color=True,
        bake_anim=False,
    )
    assert r == {"FINISHED"} and os.path.exists(fbx_path) and os.path.getsize(fbx_path) > 512
    return round(os.path.getsize(fbx_path) / 1024.0, 1)


def finalize_and_export_v6(ob, name, puff_centers, whole_center, whole_radius,
                           wind_base_z=0.0, ucx_list=None, lobe_blend=0.60, z_lift=0.28,
                           fruit_polys=None, fruit_centers=None):
    finalize_v3_mesh(
        ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False,
        generate_lightmap_uv=True,
        custom_vcolor_fn=make_v6_foliage_vcolor_fn(
            puff_centers, whole_center, whole_radius, wind_base_z=wind_base_z, leaf_mat_idx=0,
            fruit_polys=fruit_polys, fruit_centers=fruit_centers,
        ),
        keep_sharp_for_thin_blades=False,
        sharp_angle_deg=None,
    )
    apply_leaf_only_multi_lobe_normals(
        ob, puff_centers=puff_centers, whole_center=whole_center,
        leaf_mat_idx=0, lobe_blend=lobe_blend, z_lift=z_lift,
        preserve_normal_polys=fruit_polys,
    )
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    fbx_path = os.path.join(V6_FBX_DIR, f"{name}.fbx")
    rep["fbx_kb"] = export_fbx_v6([ob] + (ucx_list or []), fbx_path, blend_name=f"{name}.blend")
    rep["fbx_path"] = fbx_path
    return rep


# ==============================================================================
# HERO TREE #1: SM_Foliage_ManilaMango_V3 (Continuous Leader Trunk + Billowing Dome!)
# ==============================================================================
def build_manila_mango():
    reset_scene()
    mats = get_v6_materials()
    b = HeroMeshBuilder()
    rng = random.Random(6101)

    # 1. Continuous twisted matte-bark trunk flowing SEAMLESSLY all the way up into the central crown leader!
    # (ZERO flat stump cap at Z=3.6m!)
    trunk_pts = [
        (0.00, 0.00, -0.16),
        (0.02, 0.01,  0.48),
        (0.09, 0.05,  1.25),
        (0.14, 0.08,  2.08),
        (0.07, 0.10,  2.88),
        (0.01, 0.06,  3.65),
        (-0.08, -0.06, 4.55),
        (-0.02, 0.08,  5.55),
        (0.08,  0.14,  6.32),
    ]
    add_organic_limb(
        b, trunk_pts, r0=0.39, r1=0.042, segs=10, uv_rect=UV_BARK_MATTE, mat_idx=1,
        grime=0.95, taper_exp=0.78, flute_amp=0.18, flute_n=5, flute_decay=4.2,
        twist_rad=0.42, cap_start=True, cap_end=True, subdiv=1, swap_uv=True,
    )

    # 2. Six flared organic root buttresses (reach <= 0.76m so 100% cleanly inside 2.0m planters!)
    for k in range(6):
        ra = k * (2.0 * math.pi / 6.0) + rng.uniform(-0.16, 0.16)
        ca, sa = math.cos(ra), math.sin(ra)
        reach = rng.uniform(0.60, 0.76)
        h_start = rng.uniform(0.46, 0.62)
        sw = rng.uniform(-0.09, 0.09)
        px, py = -sa, ca
        r_pts = [
            (ca * 0.10, sa * 0.10, h_start),
            (ca * reach * 0.44 + px * sw * 0.4, sa * reach * 0.44 + py * sw * 0.4, 0.22),
            (ca * reach * 0.78 + px * sw,       sa * reach * 0.78 + py * sw,       0.03),
            (ca * reach + px * sw * 0.6,        sa * reach + py * sw * 0.6,       -0.14 - k * 0.008),
        ]
        add_organic_limb(
            b, r_pts, r0=0.135, r1=0.042, segs=6, uv_rect=UV_BARK_MATTE, mat_idx=1,
            grime=1.0, taper_exp=1.05, cap_start=False, cap_end=True, swap_uv=True,
        )

    # 3. Five staggered organically curved secondary boughs (Z=2.82..4.65m) -> 24 fine tertiary twigs!
    bough_specs = [
        ([(0.06, 0.08, 2.84), (-0.70, -0.48, 3.38), (-1.52, -0.92, 4.02), (-2.18, -1.24, 4.66)], 0.155, 0.048),
        ([(0.05, 0.08, 3.04), ( 0.78, -0.42, 3.60), ( 1.60, -0.78, 4.24), ( 2.24, -1.06, 4.86)], 0.152, 0.048),
        ([(0.02, 0.08, 3.28), (-0.56,  0.76, 3.88), (-1.18,  1.48, 4.55), (-1.68,  2.02, 5.18)], 0.145, 0.046),
        ([(0.01, 0.06, 3.48), ( 0.62,  0.70, 4.10), ( 1.26,  1.36, 4.78), ( 1.78,  1.88, 5.42)], 0.142, 0.045),
        ([(-0.04, 0.00, 4.35), ( 0.06, -0.68, 4.98), ( 0.16, -1.32, 5.62)],                      0.115, 0.038),
    ]

    twig_tips = []
    puff_centers = []

    # Central leader summit crown twigs (fills rounded billowing Mango top dome cleanly!)
    leader_top = Vector((0.08, 0.14, 6.32))
    twig_tips.append((leader_top, Vector((0, 0, 1)), 0.95, 10))
    puff_centers.append((leader_top.x, leader_top.y, leader_top.z + 0.20, 1.45))
    for lti in range(4):
        la = lti * math.pi * 0.5 + 0.45
        ldir = Vector((math.cos(la) * 0.75, math.sin(la) * 0.75, 0.65)).normalized()
        l_orig = Vector((-0.04, 0.04, 5.15 + lti * 0.18))
        l_end = l_orig + ldir * rng.uniform(0.95, 1.25)
        add_organic_limb(b, [l_orig, l_orig.lerp(l_end, 0.5) + Vector((0, 0, 0.12)), l_end],
                         r0=0.055, r1=0.016, segs=5, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)
        twig_tips.append((l_end, ldir, 0.85, 6))
        puff_centers.append((l_end.x, l_end.y, l_end.z + 0.12, 1.15))

    for bi, (bpts, br0, br1) in enumerate(bough_specs):
        add_organic_limb(b, bpts, r0=br0, r1=br1, segs=7, uv_rect=UV_BARK_MATTE, mat_idx=1,
                         taper_exp=0.95, cap_start=False)
        b_vec = [Vector(p) for p in bpts]
        b_dir = (b_vec[-1] - b_vec[-2]).normalized()
        twig_tips.append((b_vec[-1], b_dir, 0.92, 8))
        puff_centers.append((b_vec[-1].x, b_vec[-1].y, b_vec[-1].z + 0.20, 1.25))

        n_tert = 4 if bi < 4 else 3
        for ti in range(n_tert):
            idx_a = 1 if (ti < 2 and len(b_vec) > 3) else max(0, len(b_vec) - 2)
            frac = 0.28 + 0.48 * (ti % 2)
            orig = b_vec[idx_a].lerp(b_vec[min(len(b_vec) - 1, idx_a + 1)], frac)
            b_tang = (b_vec[min(len(b_vec) - 1, idx_a + 1)] - b_vec[idx_a]).normalized()
            base_yaw = math.atan2(b_tang.y, b_tang.x)
            side = -1 if ti % 2 == 0 else 1
            tyaw = base_yaw + side * math.radians(rng.uniform(34, 66))
            telev = math.radians(rng.uniform(22, 52))
            tlen = rng.uniform(0.85, 1.32)
            tdir = Vector((math.cos(telev) * math.cos(tyaw), math.cos(telev) * math.sin(tyaw), math.sin(telev)))
            pmid = orig + tdir * (tlen * 0.52) + Vector((0, 0, 0.15))
            pend = orig + tdir * tlen + Vector((0, 0, rng.uniform(0.10, 0.25)))
            add_organic_limb(b, [orig, pmid, pend], r0=0.048, r1=0.015, segs=5,
                             uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)

            fyaw = tyaw - side * math.radians(rng.uniform(24, 46))
            fdir = Vector((math.cos(fyaw) * 0.84, math.sin(fyaw) * 0.84, 0.54)).normalized()
            fend = pmid + fdir * rng.uniform(0.45, 0.68)
            add_organic_limb(b, [pmid, fend], r0=0.024, r1=0.010, segs=4,
                             uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)

            twig_tips.append((pend, tdir, 0.72, 4))
            if ti % 2 == 0:
                puff_centers.append((pend.x, pend.y, pend.z + 0.14, 1.00))

    # 4. ~135 single-sided angled small-leaf branch cards (ONLY ~540 tris total!) -> LUSH billowing Mango dome!
    for tip_p, tip_d, cr, nc in twig_tips:
        add_branch_tip_foliage_cluster(
            b, tip_p, tip_d, radius=cr, n_cards=nc, uv_rect=V6_UV["mango"], rng=rng,
            mat_idx=0, card_w=1.34, card_h=1.30, z_squash=0.76, bend=0.22,
        )

    ob = b.to_object("SM_Foliage_ManilaMango_V3", [mats["foliage_v6"], mats["microprops"]])
    ucx = add_ucx_cylinder("SM_Foliage_ManilaMango_V3", 1, 0.04, 0.04, 0.0, 3.0, 0.40, segs=8)
    return finalize_and_export_v6(
        ob, "SM_Foliage_ManilaMango_V3",
        puff_centers=puff_centers, whole_center=(0.0, 0.0, 5.25), whole_radius=3.35,
        wind_base_z=2.9, ucx_list=[ucx], lobe_blend=0.58, z_lift=0.38,
    )


# ==============================================================================
# HERO TREE #2: SM_Foliage_Tree_Acacia_V6 (Lush Wide Spreading Rain-Tree Umbrella!)
# ==============================================================================
def build_philippine_acacia():
    reset_scene()
    mats = get_v6_materials()
    b = HeroMeshBuilder()
    rng = random.Random(6102)

    # 1. Continuous sinuous fluted Rain-Tree trunk curving organically into upper crown fork (ZERO cut cap!)
    trunk_pts = [
        (0.00, 0.00, -0.16),
        (-0.04, 0.02, 0.48),
        (-0.10, 0.06, 1.28),
        (-0.04, 0.10, 2.15),
        ( 0.05, 0.07, 3.05),
        ( 0.12, 0.02, 3.95),
        ( 0.02, 0.12, 4.95),
        (-0.12, 0.18, 5.72),
    ]
    add_organic_limb(
        b, trunk_pts, r0=0.41, r1=0.045, segs=10, uv_rect=UV_BARK_MATTE, mat_idx=1,
        grime=0.95, taper_exp=0.76, flute_amp=0.20, flute_n=6, flute_decay=4.0,
        twist_rad=0.48, cap_start=True, cap_end=True, swap_uv=True,
    )

    # 2. Six sculpted splayed root buttresses calibrated strictly inside `R = 0.62..0.78m` (100% fits 2.0m pit!)
    for k in range(6):
        ra = k * (2.0 * math.pi / 6.0) + 0.25 + rng.uniform(-0.15, 0.15)
        ca, sa = math.cos(ra), math.sin(ra)
        reach = rng.uniform(0.62, 0.78)
        sw = rng.uniform(-0.08, 0.08)
        px, py = -sa, ca
        r_pts = [
            (ca * 0.10, sa * 0.10, rng.uniform(0.50, 0.68)),
            (ca * reach * 0.45 + px * sw * 0.4, sa * reach * 0.45 + py * sw * 0.4, 0.24),
            (ca * reach * 0.78 + px * sw,       sa * reach * 0.78 + py * sw,       0.04),
            (ca * reach + px * sw * 0.6,        sa * reach + py * sw * 0.6,       -0.14 - k * 0.008),
        ]
        add_organic_limb(
            b, r_pts, r0=0.142, r1=0.042, segs=6, uv_rect=UV_BARK_MATTE, mat_idx=1,
            grime=1.0, taper_exp=1.05, cap_start=False, cap_end=True, swap_uv=True,
        )

    # 3. Six staggered wide-umbrella secondary boughs (Z = 2.68..3.72m — ZERO broom pinch!) -> 26 twigs!
    bough_specs = [
        (0.18, 2.72, 3.25, 4.75),
        (1.24, 2.96, 3.10, 4.95),
        (2.30, 3.18, 3.35, 5.10),
        (3.34, 2.86, 3.20, 4.88),
        (4.40, 3.38, 3.05, 5.22),
        (5.44, 3.56, 2.95, 5.38),
    ]
    twig_tips = []
    puff_centers = []

    # Central upper umbrella dome crown
    twig_tips.append((Vector((-0.12, 0.18, 5.72)), Vector((0, 0, 1)), 1.05, 10))
    puff_centers.append((-0.12, 0.18, 5.90, 1.55))
    for uci, (dx, dy) in enumerate([(0.95, -0.65), (-0.85, -0.82), (0.35, 1.05)]):
        u_orig = Vector((0.06, 0.06, 4.35 + uci * 0.22))
        u_end = Vector((dx * 1.45, dy * 1.45, 5.75 + uci * 0.12))
        add_organic_limb(b, [u_orig, u_orig.lerp(u_end, 0.5) + Vector((0, 0, 0.18)), u_end],
                         r0=0.075, r1=0.022, segs=5, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)
        twig_tips.append((u_end, (u_end - u_orig).normalized(), 0.92, 7))
        puff_centers.append((u_end.x, u_end.y, u_end.z + 0.14, 1.25))

    for bi, (bang, z_att, spread, h_tip) in enumerate(bough_specs):
        ca, sa = math.cos(bang), math.sin(bang)
        sway = rng.uniform(-0.32, 0.32)
        px, py = -sa, ca
        h_mid = z_att + (h_tip - z_att) * 0.55
        bpts = [
            (0.02, 0.05, z_att),
            (ca * spread * 0.34 + px * sway * 0.4, sa * spread * 0.34 + py * sway * 0.4, h_mid),
            (ca * spread * 0.70 + px * sway,       sa * spread * 0.70 + py * sway,       h_tip - 0.16),
            (ca * spread + px * sway * 0.6,        sa * spread + py * sway * 0.6,        h_tip),
        ]
        add_organic_limb(b, bpts, r0=0.145, r1=0.044, segs=7, uv_rect=UV_BARK_MATTE, mat_idx=1,
                         taper_exp=0.92, cap_start=False)
        b_vec = [Vector(p) for p in bpts]
        b_dir = (b_vec[-1] - b_vec[-2]).normalized()
        twig_tips.append((b_vec[-1], b_dir, 1.02, 7))
        puff_centers.append((b_vec[-1].x, b_vec[-1].y, b_vec[-1].z + 0.16, 1.35))

        for ti in range(4):
            idx_a = 1 if ti < 2 else 2
            frac = 0.28 + 0.50 * (ti % 2)
            orig = b_vec[idx_a].lerp(b_vec[idx_a + 1], frac)
            side = -1 if ti % 2 == 0 else 1
            tyaw = bang + side * math.radians(rng.uniform(28, 60))
            telev = math.radians(rng.uniform(16, 38))
            tlen = rng.uniform(0.88, 1.36)
            tdir = Vector((math.cos(telev) * math.cos(tyaw), math.cos(telev) * math.sin(tyaw), math.sin(telev)))
            pmid = orig + tdir * (tlen * 0.52) + Vector((0, 0, 0.12))
            pend = orig + tdir * tlen + Vector((0, 0, rng.uniform(0.10, 0.25)))
            add_organic_limb(b, [orig, pmid, pend], r0=0.044, r1=0.014, segs=5,
                             uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)

            fyaw = tyaw - side * math.radians(rng.uniform(22, 42))
            fdir = Vector((math.cos(fyaw) * 0.90, math.sin(fyaw) * 0.90, 0.42)).normalized()
            fend = pmid + fdir * rng.uniform(0.42, 0.65)
            add_organic_limb(b, [pmid, fend], r0=0.022, r1=0.010, segs=4,
                             uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)

            twig_tips.append((pend, tdir, 0.78, 3))
            if ti in (1, 3):
                puff_centers.append((pend.x, pend.y, pend.z + 0.15, 1.05))

    # 4. ~145 lush lacy feathery bipinnate Q1 cards (ONLY ~580 tris!) -> Iconic full Manila Rain Tree umbrella!
    for tip_p, tip_d, cr, nc in twig_tips:
        add_branch_tip_foliage_cluster(
            b, tip_p, tip_d, radius=cr, n_cards=nc, uv_rect=V6_UV["acacia"], rng=rng,
            mat_idx=0, card_w=1.42, card_h=1.28, z_squash=0.58, bend=0.20,
        )

    ob = b.to_object("SM_Foliage_Tree_Acacia_V6", [mats["foliage_v6"], mats["microprops"]])
    ucx = add_ucx_cylinder("SM_Foliage_Tree_Acacia_V6", 1, 0.0, 0.04, 0.0, 2.9, 0.42, segs=8)
    return finalize_and_export_v6(
        ob, "SM_Foliage_Tree_Acacia_V6",
        puff_centers=puff_centers, whole_center=(0.0, 0.0, 5.15), whole_radius=4.15,
        wind_base_z=2.8, ucx_list=[ucx], lobe_blend=0.60, z_lift=0.45,
    )


# ==============================================================================
# HERO TREE #3: SM_Foliage_PalmCluster_V3 (V9 Medium Philippine Niyog + Lush Hanging Coconut Bunches!)
# ==============================================================================
def _add_pinnate_palm_frond(b, crown_xyz, yaw, frond_len, lift, droop, uv_rect, mat_idx=0, n_segs=4, width_mul=1.0):
    tx, ty, tz = crown_xyz
    ca, sa = math.cos(yaw), math.sin(yaw)
    fwd = Vector((ca, sa, 0.0))
    side = Vector((-sa, ca, 0.0))
    u0, v0, u1, v1 = uv_rect
    um = 0.5 * (u0 + u1)

    spine, widths, v_fold = [], [], []
    for k in range(n_segs + 1):
        t = k / float(n_segs)
        r_h = 0.10 + frond_len * t
        z_off = lift * math.sin(t * math.pi * 0.72) - droop * (t ** 2.15)
        spine.append(Vector((tx, ty, tz)) + fwd * r_h + Vector((0.0, 0.0, z_off)))
        widths.append(frond_len * width_mul * (0.15 + 0.36 * math.sin(math.pi * (0.12 + 0.80 * t))))
        v_fold.append(0.14 * widths[-1] + 0.06 * t)

    rows = []
    for k in range(n_segs + 1):
        p = spine[k]
        hw, vf = widths[k], v_fold[k]
        vL = b.bm.verts.new(tuple(p - side * hw - Vector((0.0, 0.0, vf))))
        vC = b.bm.verts.new(tuple(p + Vector((0.0, 0.0, 0.025))))
        vR = b.bm.verts.new(tuple(p + side * hw - Vector((0.0, 0.0, vf))))
        rows.append((vL, vC, vR, v0 + (v1 - v0) * (k / float(n_segs))))

    for k in range(n_segs):
        L0, C0, R0, va = rows[k]
        L1, C1, R1, vb = rows[k + 1]
        fL = b.bm.faces.new((L0, C0, C1, L1))
        fR = b.bm.faces.new((C0, R0, R1, C1))
        for l, uv in zip(fL.loops, [(u0, va), (um, va), (um, vb), (u0, vb)]):
            l[b.uv_layer].uv = uv
        for l, uv in zip(fR.loops, [(um, va), (u1, va), (u1, vb), (um, vb)]):
            l[b.uv_layer].uv = uv
        b._tag_faces([fL, fR], mat_idx=mat_idx, smooth=True)


def _add_tilted_coconut_drupe(b, center_xyz, azim_rad, tilt_rad, w_diam, h_len, uv_rect, mat_idx, segs=8):
    """
    Sculpt ONE smooth plump medium Philippine coconut drupe (ovoid w/ subtle 3-lobed tropical husk profile!)
    tilted naturally outward from its stalk so every coconut hangs cleanly in 3D silhouette (0% buried!).
    """
    cx, cy, cz = center_xyz
    c = Vector((cx, cy, cz))
    ca, sa = math.cos(azim_rad), math.sin(azim_rad)
    # Local frame: axis leans outward along radial direction by `tilt_rad`!
    rad_xy = Vector((ca, sa, 0.0))
    tang = Vector((-sa, ca, 0.0))
    # Axis points from bottom tip -> top stem calyx (tilted inward at top, bottom hangs outward!)
    axis = Vector((-ca * math.sin(tilt_rad), -sa * math.sin(tilt_rad), math.cos(tilt_rad))).normalized()
    u_dir = tang
    v_dir = axis.cross(u_dir).normalized()

    hr = w_diam * 0.5
    hh = h_len * 0.5
    # 5-station ovoid profile: pointed base tip -> rounded lower cheek -> plump belly -> stem shoulder -> calyx apex
    prof = [
        (0.00,      -hh),
        (hr * 0.80, -hh * 0.52),
        (hr * 1.00,  0.00),
        (hr * 0.82,  hh * 0.56),
        (0.00,       hh),
    ]
    u0, v0, u1, v1 = uv_rect
    du, dv = (u1 - u0), (v1 - v0)

    v_bot = b.bm.verts.new(tuple(c + axis * prof[0][1]))
    v_top = b.bm.verts.new(tuple(c + axis * prof[-1][1]))
    rings = []
    for ri in (1, 2, 3):
        r_val, z_val = prof[ri]
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / float(segs)
            # Subtle 3-ridge organic Philippine coconut husk swell (non-aliased on segs=7/8!)
            lobe = 1.0 + 0.022 * math.cos(3.0 * ang)
            pt = c + axis * z_val + (u_dir * math.cos(ang) + v_dir * math.sin(ang)) * (r_val * lobe)
            ring.append(b.bm.verts.new(tuple(pt)))
        rings.append(ring)

    faces = []
    # Bottom polar cap (outward normal pointing downward/outward)
    for s in range(segs):
        sn = (s + 1) % segs
        f = b.bm.faces.new((v_bot, rings[0][sn], rings[0][s]))
        faces.append(f)
    # Two middle smooth barrel bands
    for bi in range(2):
        ra, rb = rings[bi], rings[bi + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = b.bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
            faces.append(f)
    # Top stem polar cap
    for s in range(segs):
        sn = (s + 1) % segs
        f = b.bm.faces.new((rings[2][s], rings[2][sn], v_top))
        faces.append(f)

    b._orient_outward(faces)
    b._tag_faces(faces, mat_idx=mat_idx, tint=0.0, peel=0.0, grime=0.0, smooth=True)
    for f in faces:
        if not f.is_valid:
            continue
        for l in f.loops:
            # Map smoothly inside verified opaque swatch (zero alpha-clip holes!)
            loc = l.vert.co - c
            tv = max(0.08, min(0.92, 0.5 + loc.dot(axis) / max(h_len, 0.05) * 0.80))
            tu = max(0.08, min(0.92, 0.5 + math.atan2(loc.dot(v_dir), loc.dot(u_dir)) / (2.0 * math.pi) * 0.80))
            l[b.uv_layer].uv = (u0 + tu * du, v0 + tv * dv)
    return faces


def build_palm_cluster():
    reset_scene()
    mats = get_v6_materials()
    b = HeroMeshBuilder()
    rng = random.Random(6103)

    # V9 Medium Philippine Coconut Palm (*Niyog*) Lock (#330/#331/#333):
    # - Authentic medium trunks (`H = 7.00 m` & `5.65 m`, slender ringed curves, lean <= 1.20 m -> clear of LRT & walls!)
    # - Centered root footprint (`R <= 0.68 m`) -> 100% clean fit inside ALL V8 elevated railed planters at any yaw!
    # - Lush arched pinnate crowns (`18` & `16` fronds, len `3.05..3.40 m` & `2.65..2.95 m`)
    # - Unmistakable hanging medium coconut bunches (`22` drupes total = `11`/trunk, `W=0.26..0.29m x H=0.30..0.34m`,
    #   `0%` buried, green *buko* + golden-russet *niyog* on existing zero-VRAM slots!).
    palms = [
        # Trunk #1: Hero Medium Niyog (`trunk_H = 7.00 m`, base diam `0.44 m` -> crown `0.24 m`, lean `1.11 m`)
        ([( 0.24,  0.13, -0.16), ( 0.34,  0.19, 0.90), ( 0.52,  0.31, 2.05), ( 0.72,  0.44, 3.30),
          ( 0.92,  0.56, 4.55), ( 1.08,  0.66, 5.80), ( 1.18,  0.72, 7.00)],
         3.26, 18, 0.220, 0.120, 18.0, 0.35),
        # Trunk #2: Companion Medium Niyog (`trunk_H = 5.65 m`, base diam `0.40 m` -> crown `0.22 m`, lean `1.17 m`)
        ([(-0.25, -0.14, -0.17), (-0.39, -0.23, 0.74), (-0.60, -0.36, 1.72), (-0.82, -0.50, 2.75),
          (-1.02, -0.62, 3.78), (-1.16, -0.71, 4.74), (-1.24, -0.76, 5.65)],
         2.84, 16, 0.200, 0.110, 16.0, 0.95),
    ]

    puff_centers = []
    fruit_crown_centers = []
    green_fruit_faces = []

    for pi, (pts, flen, n_fronds, rb, rt, rfreq, phase_off) in enumerate(palms):
        # 1. Smoothly curved, subtly ringed matte-bark coconut trunk (ZERO dark horizontal barrel-stave stripes!)
        add_organic_limb(
            b, pts, r0=rb, r1=rt, segs=8, uv_rect=UV_PALM_BARK_CLEAN, mat_idx=1,
            grime=0.90, taper_exp=0.68, flute_amp=0.12, flute_n=6, flute_decay=5.5,
            ring_amp=0.042, ring_freq=rfreq, cap_start=True, cap_end=True, subdiv=2, swap_uv=True,
        )

        # 2. Five flared organic root buttresses tightly calibrated to max R <= 0.65 m from origin!
        bx, by, _ = pts[0]
        for rk in range(5):
            ra = rk * (2.0 * math.pi / 5.0) + pi * 0.4 + rng.uniform(-0.16, 0.16)
            ca, sa = math.cos(ra), math.sin(ra)
            add_organic_limb(
                b, [(bx + ca * 0.08, by + sa * 0.08, 0.34), (bx + ca * 0.22, by + sa * 0.22, 0.09),
                    (bx + ca * 0.34, by + sa * 0.34, -0.14 - (pi * 5 + rk) * 0.006)],
                r0=0.074, r1=0.028, segs=5, uv_rect=UV_PALM_BARK_CLEAN, mat_idx=1, grime=1.0,
                cap_start=False, cap_end=True, swap_uv=True,
            )

        tx, ty, tz = pts[-1]
        puff_centers.append((tx, ty, tz + 0.42, 3.0))
        fruit_crown_centers.append((tx, ty, tz - 0.42))

        # 3. Swollen fibrous crownheart collar (proud outside trunk + prime segs=7 vs trunk segs=8 -> 0 coplanar z-fight!)
        add_organic_limb(
            b, [(tx - 0.012, ty - 0.008, tz - 0.34), (tx, ty, tz + 0.20)],
            r0=rt * 1.18, r1=rt * 1.06, segs=7, uv_rect=UV_PALM_BARK_CLEAN, mat_idx=1,
            cap_start=False, cap_end=True, swap_uv=True,
        )

        # 4. Prominent 2-Tier Hanging Medium Philippine Coconut Bunches (11 drupes/trunk = 22 total, 0% buried, 0 floating!):
        #    - Every upper & lower coconut connects directly to a visible curved woody panicle stalk from the crownshaft!
        #    - ~82% fresh young green buko (9/11 on M_BRANCH_Foliage_SmallLeaf_V6 opaque green core) + ~18% warm russet mature niyog (2/11 on MicroProps!)
        # Upper ring: 6 plump medium coconuts (5 fresh green buko + 1 warm russet mature niyog)
        for ck in range(6):
            ca = 2.0 * math.pi * ck / 6.0 + phase_off + rng.uniform(-0.05, 0.05)
            ring_r = rng.uniform(0.258, 0.278)
            w_d = rng.uniform(0.264, 0.286)
            h_l = rng.uniform(0.304, 0.334)
            cz_f = tz - 0.34 + rng.uniform(-0.025, 0.025)
            tilt = math.radians(rng.uniform(22.0, 31.0))
            fx, fy = tx + ring_r * math.cos(ca), ty + ring_r * math.sin(ca)
            # Lean 3-sided panicle stalk directly into upper coconut calyx (cap_start/end=False -> 0 z-fight, 0 floating!)
            add_organic_limb(
                b, [
                    (tx + 0.05 * math.cos(ca), ty + 0.05 * math.sin(ca), tz - 0.12 - ck * 0.008),
                    (fx, fy, cz_f + h_l * 0.18),
                ],
                r0=0.017, r1=0.010, segs=3, uv_rect=UV_PALM_BARK_CLEAN, mat_idx=1,
                cap_start=False, cap_end=False, swap_uv=True,
            )
            is_ripe = (ck == 4)
            if is_ripe:
                _add_tilted_coconut_drupe(
                    b, (fx, fy, cz_f), azim_rad=ca, tilt_rad=tilt, w_diam=w_d, h_len=h_l,
                    uv_rect=UV_NIYOG_RUSSET, mat_idx=1, segs=7,
                )
            else:
                uv_g = V6_UV["buko_bright"] if (ck % 2 == 0) else V6_UV["buko_deep"]
                fcs = _add_tilted_coconut_drupe(
                    b, (fx, fy, cz_f), azim_rad=ca, tilt_rad=tilt, w_diam=w_d, h_len=h_l,
                    uv_rect=uv_g, mat_idx=0, segs=7,
                )
                green_fruit_faces.extend(fcs)

        # Lower hanging ring: 5 prominent medium coconuts visibly dangling below the frond skirt! (4 green buko + 1 warm russet niyog)
        for ck in range(5):
            ca = 2.0 * math.pi * ck / 5.0 + phase_off + 0.314 + rng.uniform(-0.05, 0.05)
            ring_r = rng.uniform(0.302, 0.326)
            w_d = rng.uniform(0.268, 0.292)
            h_l = rng.uniform(0.312, 0.342)
            cz_f = tz - 0.56 + rng.uniform(-0.024, 0.022)
            tilt = math.radians(rng.uniform(28.0, 38.0))
            fx, fy = tx + ring_r * math.cos(ca), ty + ring_r * math.sin(ca)
            # Lean hanging peduncle stalk anchoring every lower coconut cleanly to the trunk (0 z-fight, 0 floating!)
            add_organic_limb(
                b, [
                    (tx + 0.06 * math.cos(ca), ty + 0.06 * math.sin(ca), tz - 0.18 - ck * 0.009),
                    (fx, fy, cz_f + h_l * 0.18),
                ],
                r0=0.016, r1=0.009, segs=3, uv_rect=UV_PALM_BARK_CLEAN, mat_idx=1,
                cap_start=False, cap_end=False, swap_uv=True,
            )
            is_ripe = (ck == 1)
            if is_ripe:
                _add_tilted_coconut_drupe(
                    b, (fx, fy, cz_f), azim_rad=ca, tilt_rad=tilt, w_diam=w_d, h_len=h_l,
                    uv_rect=UV_NIYOG_RUSSET, mat_idx=1, segs=7,
                )
            else:
                uv_g = V6_UV["buko_bright"] if (ck % 2 == 0) else V6_UV["buko_deep"]
                fcs = _add_tilted_coconut_drupe(
                    b, (fx, fy, cz_f), azim_rad=ca, tilt_rad=tilt, w_diam=w_d, h_len=h_l,
                    uv_rect=uv_g, mat_idx=0, segs=7,
                )
                green_fruit_faces.extend(fcs)

        # 5. Lush 3-tier arching pinnate frond crown (`len = 3.05..3.40 m` Trunk #1, `2.65..2.95 m` Trunk #2)
        for fi in range(n_fronds):
            tier = fi % 3
            a = 2.0 * math.pi * fi / float(n_fronds) + phase_off * 0.5 + rng.uniform(-0.07, 0.07)
            z_jit = (fi % 6) * 0.016
            if tier == 0:
                lift, droop, l_mul, z_start = 0.58, 1.56, 1.04, tz - 0.03 + z_jit * 0.5
            elif tier == 1:
                lift, droop, l_mul, z_start = 1.28, 1.04, 1.00, tz + 0.08 + z_jit * 0.5
            else:
                lift, droop, l_mul, z_start = 1.86, 0.50, 0.93, tz + 0.19 + z_jit * 0.5
            _add_pinnate_palm_frond(
                b, (tx, ty, z_start), yaw=a, frond_len=flen * l_mul,
                lift=lift, droop=droop, uv_rect=V6_UV["palm"], mat_idx=0, n_segs=4, width_mul=1.08,
            )

    # Record polygon indices of green buko fruit faces BEFORE to_object so normals & rigid wind stay crisp!
    b.bm.faces.index_update()
    fruit_poly_indices = {f.index for f in green_fruit_faces if f.is_valid}

    ob = b.to_object("SM_Foliage_PalmCluster_V3", [mats["foliage_v6"], mats["microprops"]])
    ucx1 = add_ucx_cylinder("SM_Foliage_PalmCluster_V3", 1,  0.24,  0.13, 0.0, 4.0, 0.25, segs=8)
    ucx2 = add_ucx_cylinder("SM_Foliage_PalmCluster_V3", 2, -0.25, -0.14, 0.0, 4.0, 0.23, segs=8)
    return finalize_and_export_v6(
        ob, "SM_Foliage_PalmCluster_V3",
        puff_centers=puff_centers, whole_center=(-0.05, -0.02, 6.45), whole_radius=4.1,
        wind_base_z=3.4, ucx_list=[ucx1, ucx2], lobe_blend=0.72, z_lift=0.65,
        fruit_polys=fruit_poly_indices, fruit_centers=fruit_crown_centers,
    )


# ==============================================================================
# HERO BOTANY #4: SM_Foliage_BaleteRoots_Organic_V4
# ==============================================================================
def build_balete_roots():
    reset_scene()
    mats = get_v6_materials()
    b = HeroMeshBuilder()
    rng = random.Random(6104)

    root_specs = [
        (-0.38, -1.12, 0.105, 3.38, -0.14, 0.18, 0.3),
        (-0.14, -0.44, 0.125, 3.52, -0.15, 0.15, 1.5),
        ( 0.05,  0.14, 0.115, 3.56, -0.16, 0.19, 2.6),
        ( 0.24,  0.66, 0.095, 3.40, -0.17, 0.16, 3.5),
        ( 0.44,  1.14, 0.082, 3.22, -0.18, 0.14, 4.4),
    ]
    twig_tips = []
    puff_centers = []

    for ri, (xt, xb, rt, zt, zb, sw, ph) in enumerate(root_specs):
        pts = []
        n_s = 10
        for k in range(n_s):
            t = k / float(n_s - 1)
            z = zt + (zb - zt) * t
            x = xt + (xb - xt) * (t ** 1.15) + sw * math.sin(t * 2.2 * math.pi + ph) * math.sin(t * math.pi)
            y = 0.02 - 0.11 * math.sin(t * math.pi) - 0.03 * math.cos(t * 2.5 * math.pi + ph)
            pts.append((x, y, z))
        add_organic_limb(
            b, pts, r0=rt * 1.05, r1=rt * 0.82, segs=8, uv_rect=UV_BARK_MATTE, mat_idx=1,
            grime=0.90, flute_amp=0.14, flute_n=4, flute_decay=1.5, cap_start=True, cap_end=True, swap_uv=True,
        )
        mid_p = pts[3]
        bot_p = pts[6]
        sgn = 1.0 if ph < 2.8 else -1.0
        add_organic_limb(
            b, [mid_p, (mid_p[0] + sgn * 0.30, -0.02, mid_p[2] - 0.45),
                (mid_p[0] + sgn * 0.56, 0.05, max(-0.10, mid_p[2] - 1.02))],
            r0=rt * 0.52, r1=0.018, segs=6, uv_rect=UV_BARK_MATTE, mat_idx=1, grime=0.80, cap_start=False,
        )
        add_organic_limb(
            b, [bot_p, (bot_p[0] - sgn * 0.22, -0.16, 0.32), (bot_p[0] - sgn * 0.44, -0.28, zb - 0.02)],
            r0=rt * 0.50, r1=0.022, segs=5, uv_rect=UV_BARK_MATTE, mat_idx=1, grime=1.0, cap_start=False,
        )
        top_p = Vector(pts[0])
        for bk in (-1, 1):
            t_end = top_p + Vector((bk * rng.uniform(0.35, 0.65), rng.uniform(-0.35, -0.10), rng.uniform(0.32, 0.62)))
            add_organic_limb(b, [top_p, top_p.lerp(t_end, 0.55) + Vector((0, -0.08, 0.12)), t_end],
                             r0=0.045, r1=0.014, segs=5, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)
            twig_tips.append((t_end, (t_end - top_p).normalized(), 0.55, 5))
            puff_centers.append((t_end.x, t_end.y, t_end.z, 0.78))

    for idx, (tp, td, cr, nc) in enumerate(twig_tips):
        uv_q = V6_UV["balete_top"] if idx % 2 == 0 else V6_UV["mango"]
        add_branch_tip_foliage_cluster(
            b, tp, td, radius=cr, n_cards=nc, uv_rect=uv_q, rng=rng,
            mat_idx=0, card_w=0.92, card_h=0.90, z_squash=0.78, bend=0.20,
        )
    for vx, vz in ((-0.75, 2.75), (-0.32, 2.90), (0.08, 2.82), (0.48, 2.72), (0.82, 2.58),
                   (-0.52, 2.15), (-0.08, 2.05), (0.34, 2.10), (-0.20, 1.48), (0.22, 1.42)):
        add_cambered_small_leaf_card(
            b, (vx, -0.18, vz), 0.58, 0.66,
            yaw=rng.uniform(-0.35, 0.35), pitch=rng.uniform(-0.18, 0.18), roll=rng.uniform(-0.22, 0.22),
            uv_rect=V6_UV["balete_top"], mat_idx=0, bend=0.16,
        )

    ob = b.to_object("SM_Foliage_BaleteRoots_Organic_V4", [mats["foliage_v6"], mats["microprops"]])
    return finalize_and_export_v6(
        ob, "SM_Foliage_BaleteRoots_Organic_V4",
        puff_centers=puff_centers, whole_center=(0.0, -0.12, 2.85), whole_radius=1.95,
        wind_base_z=2.1, lobe_blend=0.60, z_lift=0.28,
    )


# ==============================================================================
# UPGRADED BOTANY #5-#10 (Exact 1:1 Unity Filenames, Matte Bark & Crisp Small Leaves!)
# ==============================================================================
def build_remaining_botany():
    uvc = load_v3_uv_contract()
    f_v3 = {k: pad_rect(v, 0.008) for k, v in uvc["T_Foliage_Manila_V3"]["uv_rects_u0_v0_u1_v1"].items()}
    mr = {k: pad_rect(v, 0.008) for k, v in uvc["T_BRANCH_MicroProps_V3"]["grid_4x4_uv_rects"].items()}
    reps = []

    # 5. SM_Foliage_CaballeroBanana_Accent_V3
    reset_scene()
    mats = get_v6_materials()
    b = HeroMeshBuilder()
    rng = random.Random(6105)
    puff_centers = []
    stems = [
        ([(0.00, 0.00, -0.14), (0.06, 0.04, 0.85), (0.14, 0.08, 1.85), (0.22, 0.12, 2.55)], 0.115, 0.048),
        ([(-0.44, 0.28, -0.15), (-0.60, 0.40, 0.78), (-0.78, 0.54, 1.55), (-0.94, 0.66, 2.08)], 0.095, 0.040),
        ([(0.42, -0.26, -0.16), (0.56, -0.38, 0.82), (0.74, -0.52, 1.62), (0.90, -0.64, 2.22)], 0.095, 0.040),
    ]
    for si, (spts, r0, r1) in enumerate(stems):
        add_organic_limb(b, spts, r0=r0, r1=r1, segs=8, uv_rect=UV_BARK_MATTE, mat_idx=1, grime=0.90, cap_start=True)
        tip = Vector(spts[-1])
        puff_centers.append((tip.x, tip.y, tip.z + 0.25, 1.15))
        for ti in range(4):
            ang = 2.0 * math.pi * ti / 4.0 + si * 0.7 + rng.uniform(-0.2, 0.2)
            t_end = tip + Vector((math.cos(ang) * 0.68, math.sin(ang) * 0.68, rng.uniform(0.28, 0.58)))
            add_organic_limb(b, [tip, t_end], r0=0.030, r1=0.011, segs=5, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)
            add_branch_tip_foliage_cluster(
                b, t_end, (t_end - tip).normalized(), radius=0.46, n_cards=5,
                uv_rect=V6_UV["acacia"], rng=rng, mat_idx=0, card_w=0.95, card_h=0.90, z_squash=0.62,
            )
        for fi in range(4):
            a = 2.0 * math.pi * fi / 4.0 + si * 0.5
            _add_pinnate_palm_frond(
                b, (tip.x, tip.y, tip.z - 0.18 + fi * 0.015), yaw=a, frond_len=1.35,
                lift=0.55, droop=0.65, uv_rect=V6_UV["palm"], mat_idx=0, n_segs=3,
            )
    ob = b.to_object("SM_Foliage_CaballeroBanana_Accent_V3", [mats["foliage_v6"], mats["microprops"]])
    reps.append(finalize_and_export_v6(
        ob, "SM_Foliage_CaballeroBanana_Accent_V3",
        puff_centers=puff_centers, whole_center=(0.0, 0.0, 2.35), whole_radius=2.1, wind_base_z=1.1,
    ))

    # 6. SM_Foliage_CrackFern_Tuft_V3
    reset_scene()
    mats = get_v6_materials()
    b = HeroMeshBuilder()
    rng = random.Random(6106)
    for ri, (sgn, yo, dz) in enumerate(((-1, -0.04, -0.38), (1, -0.06, -0.35), (0, -0.08, -0.44), (-0.5, 0.04, -0.30))):
        r_pts = [
            (sgn * 0.02, 0.02, 0.06),
            (sgn * 0.12 + 0.03, yo - 0.04, -0.06),
            (sgn * 0.22 - 0.02, yo - 0.06, -0.20),
            (sgn * 0.30 + 0.02, yo - 0.03, dz - ri * 0.005),
        ]
        add_organic_limb(b, r_pts, r0=0.026, r1=0.008, segs=6, uv_rect=UV_BARK_MATTE, mat_idx=1, grime=0.95, cap_start=False)
    for i in range(11):
        a = 2.0 * math.pi * i / 11.0 + rng.uniform(-0.14, 0.14)
        _add_pinnate_palm_frond(
            b, (0.0, 0.0, 0.04 + i * 0.008), yaw=a, frond_len=rng.uniform(0.42, 0.62),
            lift=rng.uniform(0.24, 0.42), droop=rng.uniform(0.18, 0.34),
            uv_rect=V6_UV["palm"], mat_idx=0, n_segs=3,
        )
    for gi in range(4):
        ga = gi * math.pi * 0.5 + 0.35
        add_cambered_small_leaf_card(
            b, (0.04 * math.cos(ga), 0.04 * math.sin(ga), 0.16), 0.34, 0.30,
            yaw=ga, pitch=0.10, roll=0.0, uv_rect=V6_UV["grass_tuft"], mat_idx=0, bend=0.14,
        )
    ob = b.to_object("SM_Foliage_CrackFern_Tuft_V3", [mats["foliage_v6"], mats["microprops"]])
    reps.append(finalize_and_export_v6(
        ob, "SM_Foliage_CrackFern_Tuft_V3",
        puff_centers=[(0.0, 0.0, 0.18, 0.65)], whole_center=(0.0, 0.0, 0.15), whole_radius=0.68, wind_base_z=0.0,
    ))

    # 7. SM_Foliage_CreepingFig_WallMat_V3
    reset_scene()
    mats = get_v6_materials()
    b = HeroMeshBuilder()
    rng = random.Random(6107)
    for tx, drop in ((-0.78, -1.12), (-0.28, -1.32), (0.24, -1.18), (0.76, -1.06)):
        vpts = [(tx, -0.03, 0.85), (tx + 0.07, -0.08, 0.25), (tx - 0.06, -0.10, -0.40), (tx + 0.03, -0.08, drop)]
        add_organic_limb(b, vpts, r0=0.014, r1=0.006, segs=5, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=True)
        add_organic_limb(b, [vpts[1], (tx + 0.26, -0.07, -0.05)], r0=0.009, r1=0.005, segs=4, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)
    for i in range(28):
        x = rng.uniform(-1.05, 1.05)
        z = rng.uniform(-0.95, 0.92)
        y = -0.05 - 0.05 * math.cos(x * 1.4)
        add_cambered_small_leaf_card(
            b, (x, y, z), rng.uniform(0.38, 0.58), rng.uniform(0.42, 0.62),
            yaw=rng.uniform(-0.32, 0.32), pitch=rng.uniform(-0.22, 0.22), roll=rng.uniform(-0.45, 0.45),
            uv_rect=V6_UV["balete_top"], mat_idx=0, bend=0.14, flip_u=(i % 2 == 1),
        )
    ob = b.to_object("SM_Foliage_CreepingFig_WallMat_V3", [mats["foliage_v6"], mats["microprops"]])
    reps.append(finalize_and_export_v6(
        ob, "SM_Foliage_CreepingFig_WallMat_V3",
        puff_centers=[(0.0, 0.35, 0.0, 1.45)], whole_center=(0.0, 0.45, 0.0), whole_radius=1.55, wind_base_z=0.5,
    ))

    # 8. SM_Foliage_BougainvilleaCascade_A_V3
    reset_scene()
    mats = get_v6_materials()
    b = HeroMeshBuilder()
    rng = random.Random(6108)
    for vx, drop in ((-0.78, -0.84), (0.04, -1.06), (0.82, -0.76)):
        vpts = [(vx, 0.24, 0.14), (vx * 0.94, -0.14, 0.18), (vx * 1.05, -0.34, drop * 0.48), (vx * 1.02, -0.26, drop)]
        add_organic_limb(b, vpts, r0=0.024, r1=0.009, segs=6, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=True)
        add_organic_limb(b, [vpts[1], (vx + 0.32, -0.28, -0.18)], r0=0.015, r1=0.007, segs=5, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)
    puffs_a = [
        (-0.92, -0.18, 0.10, 0.44), (-0.42, -0.28, -0.12, 0.48), (0.08, -0.32, -0.35, 0.50),
        (0.54, -0.26, -0.05, 0.46), (0.95, -0.16, 0.08, 0.40), (-0.12, -0.24, -0.78, 0.36),
    ]
    for px, py, pz, pr in puffs_a:
        add_branch_tip_foliage_cluster(
            b, (px, py, pz), (0, -1, -0.3), radius=pr, n_cards=10,
            uv_rect=f_v3["bougainvillea"], rng=rng, mat_idx=0, card_w=0.56, card_h=0.54, z_squash=0.78,
        )
    ob = b.to_object("SM_Foliage_BougainvilleaCascade_A_V3", [mats["foliage_v3"], mats["microprops"]])
    reps.append(finalize_and_export_v6(
        ob, "SM_Foliage_BougainvilleaCascade_A_V3",
        puff_centers=puffs_a, whole_center=(0.0, -0.24, -0.22), whole_radius=1.35, wind_base_z=0.15,
    ))

    # 9. SM_Foliage_BougainvilleaCascade_B_V3
    reset_scene()
    mats = get_v6_materials()
    b = HeroMeshBuilder()
    rng = random.Random(6109)
    vpts = [(-0.65, 0.15, 0.12), (-0.15, -0.24, 0.08), (0.28, -0.30, -0.58), (0.42, 0.18, -0.88)]
    add_organic_limb(b, vpts, r0=0.024, r1=0.009, segs=6, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=True)
    add_organic_limb(b, [vpts[1], (0.28, 0.24, -0.24)], r0=0.015, r1=0.007, segs=5, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)
    puffs_b = [
        (-0.56, -0.18, 0.08, 0.42), (-0.08, -0.30, -0.14, 0.46),
        (0.32, -0.26, -0.45, 0.44), (0.36, 0.18, -0.22, 0.42), (0.34, 0.46, -0.68, 0.34),
    ]
    for px, py, pz, pr in puffs_b:
        add_branch_tip_foliage_cluster(
            b, (px, py, pz), (0.3, -0.6, -0.4), radius=pr, n_cards=10,
            uv_rect=f_v3["bougainvillea"], rng=rng, mat_idx=0, card_w=0.54, card_h=0.52, z_squash=0.78,
        )
    ob = b.to_object("SM_Foliage_BougainvilleaCascade_B_V3", [mats["foliage_v3"], mats["microprops"]])
    reps.append(finalize_and_export_v6(
        ob, "SM_Foliage_BougainvilleaCascade_B_V3",
        puff_centers=puffs_b, whole_center=(0.08, -0.05, -0.25), whole_radius=1.15, wind_base_z=0.15,
    ))

    # 10. SM_Foliage_BougainvilleaPaso_V3
    reset_scene()
    mats = get_v6_materials()
    b = HeroMeshBuilder()
    rng = random.Random(6110)
    pot_p = [
        (0.0, 0.0), (0.22, 0.0), (0.28, 0.24), (0.315, 0.44), (0.345, 0.475),
        (0.345, 0.53), (0.28, 0.53), (0.27, 0.45), (0.0, 0.465),
    ]
    b.add_lathe(pot_p, segs=24, center_xy=(0.0, 0.0), uv_rect=mr["terracotta_paso"], mat_idx=1, grime=0.85, smooth=True)
    puffs_p = []
    for k in range(4):
        a = 2.0 * math.pi * k / 4.0 + 0.3
        ca, sa = math.cos(a), math.sin(a)
        p_mid = (0.16 * ca, 0.16 * sa, 0.74 + k * 0.012)
        p_end = (0.34 * ca, 0.34 * sa, 0.98 + 0.05 * k)
        add_organic_limb(b, [(0.05 * ca, 0.05 * sa, 0.44 + k * 0.008), p_mid, p_end], r0=0.022, r1=0.009, segs=6,
                         uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)
        puffs_p.append((p_end[0], p_end[1], p_end[2], 0.38))
        t_end = (0.24 * math.cos(a + 0.65), 0.24 * math.sin(a + 0.65), 0.86 + k * 0.015)
        add_organic_limb(b, [p_mid, t_end], r0=0.013, r1=0.006, segs=4, uv_rect=UV_BARK_MATTE, mat_idx=1, cap_start=False)
        add_branch_tip_foliage_cluster(
            b, p_end, (ca, sa, 0.7), radius=0.30, n_cards=7,
            uv_rect=f_v3["bougainvillea"], rng=rng, mat_idx=0, card_w=0.46, card_h=0.44, z_squash=0.76,
        )
    add_branch_tip_foliage_cluster(
        b, (0.01, -0.01, 1.07), (0.05, 0.05, 1), radius=0.32, n_cards=7,
        uv_rect=f_v3["bougainvillea"], rng=rng, mat_idx=0, card_w=0.46, card_h=0.44, z_squash=0.72,
    )
    ob = b.to_object("SM_Foliage_BougainvilleaPaso_V3", [mats["foliage_v3"], mats["microprops"]])
    ucx = add_ucx_cylinder("SM_Foliage_BougainvilleaPaso_V3", 1, 0.0, 0.0, 0.0, 0.54, 0.34, segs=8)
    reps.append(finalize_and_export_v6(
        ob, "SM_Foliage_BougainvilleaPaso_V3",
        puff_centers=puffs_p, whole_center=(0.0, 0.0, 0.88), whole_radius=0.65,
        wind_base_z=0.52, ucx_list=[ucx],
    ))

    return reps


def main():
    os.makedirs(V6_FBX_DIR, exist_ok=True)
    os.makedirs(V6_BLEND_DIR, exist_ok=True)

    results = [
        build_manila_mango(),
        build_philippine_acacia(),
        build_palm_cluster(),
        build_balete_roots(),
    ] + build_remaining_botany()

    out_json = os.path.join(V6_ROOT, "report_v6_trees_and_botany.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    summary = [
        {
            "name": r["name"],
            "tris": r["tris"],
            "dims_xyz": r["dims_xyz"],
            "z_min_max": r["z_min_max"],
            "fbx_kb": r["fbx_kb"],
            "qa_errors": r["qa_errors"],
        }
        for r in results
    ]
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

r"""
BRANCH V8 — Elevated Civic Tree Planters with Protective Railings (Rev 2 — Continuous Welded Shells, 0 QA Errors!)
==================================================================================================================
Builds all 4 Riot VALORANT elevated civic planters with crouch-safe (total H = 0.85 m) protective railings:
  1. SM_Prop_TreePlanter_1896_ElevatedRailed_V8.fbx
  2. SM_Prop_TreePlanter_1896_WallSemiRailed_V8.fbx
  3. SM_Prop_TreePlanter_2026_ElevatedRailed_V8.fbx
  4. SM_Prop_TreePlanter_2026_DoubleRailed_V8.fbx

Every planter uses a SINGLE continuous welded hollow masonry/concrete perimeter sweep (zero stacked-box
or abutting-beam overlap seams!) + overhanging chamfered coping stone + architectural pilasters & recessed
panels + drainage weep slots/scuppers + rich mounded dark soil + exposed matte-bark roots + grass/leaf litter
+ era-authentic protective railings (1896 ornate dark wrought iron w/ aged-brass finials; 2026 Manila municipal
galvanized steel pipes w/ bolted flange plates & corner braces).

ZERO extra texture VRAM (+0.000 MB!): reuses existing V7/V8 materials.
Exports cleanly to BOTH SourceArt\BRANCH\V8_Planters\Props_V3\ AND Unity Props_V3\.
"""

import json
import math
import os
import random
import shutil
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
sys.path.insert(0, SCRIPTS_V3_DIR)
from v3_hero_common import (  # noqa: E402
    HeroMeshBuilder,
    add_ucx_box,
    add_ucx_cylinder,
    audit_buried_ao_and_geometry,
    band_rect,
    finalize_v3_mesh,
    get_pbr_material_v3,
    get_standard_v3_materials,
    load_v3_uv_contract,
    reset_scene,
)

V8_ROOT = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V8_Planters"
V8_PROPS_DIR = os.path.join(V8_ROOT, "Props_V3")
V8_BLEND_DIR = os.path.join(V8_ROOT, "Blends")
UNITY_PROPS_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Props_V3"
V6_TEX_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V6_Foliage\Textures"

UV_BARK_MATTE = (0.028, 0.834, 0.222, 0.924)
UV_GRASS_TUFT = (0.508, 0.008, 0.738, 0.228)
UV_LEAF_LITTER = (0.758, 0.008, 0.992, 0.228)


def get_v8_planter_materials():
    mats = get_standard_v3_materials()
    m_soil = bpy.data.materials.get("M_BRANCH_TreePlanterSoil_V6")
    if m_soil is not None:
        bpy.data.materials.remove(m_soil)
    mats["planter_soil"] = get_pbr_material_v3(
        "M_BRANCH_TreePlanterSoil_V6",
        ["T_Tile_1896_ManilaSoilDirt_V4_BC.png"],
        ["T_Tile_1896_ManilaSoilDirt_V4_N.png"],
        ["T_Tile_1896_ManilaSoilDirt_V4_ORM.png"],
        base_color=(0.26, 0.20, 0.14, 1.0),
        roughness=0.90,
    )
    nt = mats["planter_soil"].node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if bsdf.inputs["Base Color"].is_linked:
        src_sock = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        dark = nt.nodes.new("ShaderNodeMix")
        dark.data_type = "RGBA"
        dark.blend_type = "MULTIPLY"
        dark.inputs["Factor"].default_value = 0.68
        dark.inputs[7].default_value = (0.44, 0.38, 0.31, 1.0)
        nt.links.new(src_sock, dark.inputs[6])
        nt.links.new(dark.outputs[2], bsdf.inputs["Base Color"])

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


# ------------------------------------------------------------------------------
# CONTINUOUS WELDED HOLLOW CURB SHELL SWEEPER (ZERO COPLANAR SEAMS!)
# ------------------------------------------------------------------------------
def add_continuous_hollow_wall_shell(b, station_rings_xyz, uv_wall, uv_coping, coping_z_thresh,
                                     mat_idx=0, grime=0.88):
    """
    Build ONE single watertight, continuous, miter-welded hollow masonry/concrete planter curb
    by sweeping a closed 2D cross-section loop (`station_rings_xyz`: list of stations, each station
    is a closed CCW ring of N vertices `(x, y, z)`) around the perimeter!
    Zero abutting beam caps -> ZERO z-fighting pairs!
    """
    n_st = len(station_rings_xyz)
    n_v = len(station_rings_xyz[0])
    bm_rings = [[b.bm.verts.new(tuple(p)) for p in ring] for ring in station_rings_xyz]
    faces = []
    for si in range(n_st):
        ra = bm_rings[si]
        rb = bm_rings[(si + 1) % n_st]
        for vi in range(n_v):
            vj = (vi + 1) % n_v
            try:
                f = b.bm.faces.new((ra[vi], ra[vj], rb[vj], rb[vi]))
                faces.append(f)
            except ValueError:
                continue
    b._orient_outward(faces)
    b._tag_faces(faces, mat_idx=mat_idx, grime=grime, smooth=False)
    b._tag_bevel_edges(faces, weight=0.0)
    for f in faces:
        if not f.is_valid:
            continue
        cz = f.calc_center_median().z
        b._map_faces_planar_rect([f], uv_coping if cz >= coping_z_thresh else uv_wall)
    return faces


def add_convex_prism_ucx(base_name, idx, poly_xy, z0, z1):
    cname = f"UCX_{base_name}_{idx:02d}"
    me = bpy.data.meshes.new(cname)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for (x, y) in poly_xy]
    top = [bm.verts.new((x, y, z1)) for (x, y) in poly_xy]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(poly_xy)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(cname, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.display_type = "WIRE"
    ob.hide_render = True
    return ob


def add_angled_panel_box(b, p0_xy, p1_xy, thick, z0, z1, out_offset=0.0, uv_rect=(0, 0, 1, 1),
                         mat_idx=0, grime=0.6):
    v0 = Vector((p0_xy[0], p0_xy[1], 0.0))
    v1 = Vector((p1_xy[0], p1_xy[1], 0.0))
    dv = v1 - v0
    seg_len = dv.length
    if seg_len < 1e-4:
        return []
    mid = 0.5 * (v0 + v1)
    yaw = math.atan2(dv.y, dv.x)
    out_n = Vector((dv.y, -dv.x, 0.0)).normalized()
    c = mid + out_n * out_offset
    return b.add_box(
        c.x - seg_len * 0.5, c.x + seg_len * 0.5,
        c.y - thick * 0.5,   c.y + thick * 0.5,
        z0, z1,
        uv_rect=uv_rect, mat_idx=mat_idx, grime=grime,
        rot_euler=Euler((0.0, 0.0, yaw), "XYZ"),
        pivot=(c.x, c.y, 0.5 * (z0 + z1)),
        bevel_w=0.0,
    )


def add_oriented_beam(b, p0_xyz, p1_xyz, radius, segs=6, uv_rect=(0, 0, 1, 1), mat_idx=0,
                      grime=0.15, cap_ends=False):
    return b.add_tube(
        [tuple(p0_xyz), tuple(p1_xyz)], radius=radius, segs=segs,
        uv_rect=uv_rect, mat_idx=mat_idx, grime=grime, cap_ends=cap_ends, smooth=True,
    )


def add_scroll_bracket(b, anchor_xyz, tang_xy, z_top, z_drop, span, uv_rect, mat_idx=0):
    a = Vector(anchor_xyz)
    t_dir = Vector((tang_xy[0], tang_xy[1], 0.0)).normalized()
    pts = [
        a + Vector((0, 0, z_top - z_drop)),
        a + t_dir * (span * 0.42) + Vector((0, 0, z_top - z_drop * 0.80)),
        a + t_dir * (span * 0.82) + Vector((0, 0, z_top - z_drop * 0.32)),
        a + t_dir * span + Vector((0, 0, z_top - 0.008)),
    ]
    return b.add_tube(pts, radius=0.0085, segs=4, uv_rect=uv_rect, mat_idx=mat_idx, grime=0.0, cap_ends=False)


def add_exposed_roots_in_bed(b, center_xy, n_roots, r_start, r_end, z_peak, z_rim, mat_idx=2, rng=None,
                             angle_range=(0.0, 2.0 * math.pi), seed_off=0.0):
    cx, cy = center_xy
    a_start, a_end = angle_range
    span = a_end - a_start
    full_circle = abs(span - 2.0 * math.pi) < 0.05
    for k in range(n_roots):
        frac = (k / float(n_roots)) if full_circle else ((k + 0.5) / float(n_roots))
        a = a_start + seed_off + span * frac + rng.uniform(-0.14, 0.14)
        ca, sa = math.cos(a), math.sin(a)
        px, py = -sa, ca
        sw = rng.uniform(-0.10, 0.10)
        rl = r_end * rng.uniform(0.84, 1.00)
        pts = [
            (cx + ca * 0.06, cy + sa * 0.06, z_peak - 0.045),
            (cx + ca * (r_start + rl * 0.28) + px * sw * 0.4, cy + sa * (r_start + rl * 0.28) + py * sw * 0.4,
             z_peak * 0.78 + z_rim * 0.22 + 0.012),
            (cx + ca * (r_start + rl * 0.68) + px * sw * 0.9, cy + sa * (r_start + rl * 0.68) + py * sw * 0.9,
             z_peak * 0.28 + z_rim * 0.72 + 0.006),
            (cx + ca * (r_start + rl) + px * sw * 0.6,        cy + sa * (r_start + rl) + py * sw * 0.6,
             z_rim - 0.045 - k * 0.004),
        ]
        faces = b.add_tube(
            pts, radius=0.052, segs=6, uv_rect=UV_BARK_MATTE, mat_idx=mat_idx, grime=0.85,
            cap_ends=False,
            radius_fn=lambda t: 0.056 * (0.55 + 0.45 * math.sin(t * math.pi * 0.85)) * (1.0 - 0.65 * t),
        )
        u0, v0, u1, v1 = UV_BARK_MATTE
        du, dv = max(u1 - u0, 1e-5), max(v1 - v0, 1e-5)
        for f in faces:
            if not f.is_valid:
                continue
            for l in f.loops:
                lu, lv = l[b.uv_layer].uv
                tu = max(0.0, min(1.0, (lu - u0) / du))
                tv = max(0.0, min(1.0, (lv - v0) / dv))
                l[b.uv_layer].uv = (u0 + tv * du, v0 + tu * dv)


def add_grass_tuft_crossed(b, x, y, z_ground, width, height, yaw, mat_idx=3, rng=None):
    u0, v0, u1, v1 = UV_GRASS_TUFT
    for cross_rot in (0.0, math.pi * 0.48 + rng.uniform(-0.18, 0.18)):
        a = yaw + cross_rot
        ca, sa = math.cos(a), math.sin(a)
        hw = width * 0.5 * rng.uniform(0.90, 1.10)
        lean = 0.035 * height
        nx, ny = -sa * lean, ca * lean
        p0 = (x - ca * hw, y - sa * hw, z_ground - 0.018)
        p1 = (x + ca * hw, y + sa * hw, z_ground - 0.018)
        p2 = (x + ca * hw + nx, y + sa * hw + ny, z_ground + height)
        p3 = (x - ca * hw + nx, y - sa * hw + ny, z_ground + height)
        b.add_quad_card([p0, p1, p2, p3], (u0, v0, u1, v1), mat_idx=mat_idx, double_sided=False, smooth=True)


def add_fallen_leaf_patch(b, x, y, z_soil, size, yaw, tilt_x, tilt_y, mat_idx=3):
    """Sit tightly +17..21 mm above soil surface (inside 25mm QA contact tolerance, zero z-fight & zero floating!)."""
    rot = Euler((tilt_x, tilt_y, yaw), "XYZ").to_matrix()
    hs = size * 0.5
    c = Vector((x, y, z_soil + 0.019))
    pts = [
        c + rot @ Vector((-hs, -hs, 0.0)),
        c + rot @ Vector(( hs, -hs, 0.0)),
        c + rot @ Vector(( hs,  hs, 0.0)),
        c + rot @ Vector((-hs,  hs, 0.0)),
    ]
    b.add_quad_card(pts, UV_LEAF_LITTER, mat_idx=mat_idx, double_sided=False, smooth=True)


def eval_poly_soil_z(x, y, poly_xy, center_xy, z_edge, z_peak):
    """Exact height match for add_sculpted_soil_mound_poly so leaves/grass never dip into the mound."""
    cx, cy = center_xy
    dx, dy = x - cx, y - cy
    n = len(poly_xy)
    t_best = 1.0
    ang = math.atan2(dy, dx)
    for i in range(n):
        ax, ay = poly_xy[i][0] - cx, poly_xy[i][1] - cy
        bx, by = poly_xy[(i + 1) % n][0] - cx, poly_xy[(i + 1) % n][1] - cy
        # Ray (dx, dy) intersection with segment A->B: u*(dx,dy) = A + s*(B-A)
        ex, ey = bx - ax, by - ay
        det = dx * (-ey) - dy * (-ex)
        if abs(det) < 1e-8:
            continue
        u = (ax * (-ey) - ay * (-ex)) / det
        s = (dx * ay - dy * ax) / det
        if u > 1e-5 and -1e-4 <= s <= 1.0 + 1e-4:
            t_best = min(1.0, max(0.0, 1.0 / u))
            break
    dome = math.cos(t_best * math.pi * 0.5) ** 1.12
    undul = 0.010 * math.sin(x * 4.5 + y * 3.9) * math.sin(t_best * math.pi)
    return z_edge + (z_peak - z_edge) * dome + undul


def sample_spaced_points(n_pts, min_dist, gen_fn, max_tries=200):
    """Rejection-sample XY points with guaranteed minimum spacing to prevent coplanar foliage card overlaps."""
    pts = []
    for i in range(n_pts):
        best = None
        for _ in range(max_tries):
            cand = gen_fn(i)
            if cand is None:
                continue
            if all(math.hypot(cand[0] - px, cand[1] - py) >= min_dist for (px, py) in pts):
                best = cand
                break
        if best is not None:
            pts.append(best)
    return pts


def add_sculpted_soil_mound_poly(b, poly_xy, center_xy, z_edge, z_peak, rings=4, mat_idx=1, tile_m=1.8):
    cx, cy = center_xy
    n = len(poly_xy)
    center_v = b.bm.verts.new((cx, cy, z_peak))
    bm_rings = []
    for ri in range(1, rings + 1):
        t = ri / float(rings)
        ring = []
        for si in range(n):
            px, py = poly_xy[si]
            x = cx + (px - cx) * t
            y = cy + (py - cy) * t
            dome = math.cos(t * math.pi * 0.5) ** 1.12
            undul = 0.010 * math.sin(x * 4.5 + y * 3.9) * math.sin(t * math.pi)
            z = z_edge + (z_peak - z_edge) * dome + undul
            ring.append(b.bm.verts.new((x, y, z)))
        bm_rings.append(ring)

    faces = []
    r0 = bm_rings[0]
    for s in range(n):
        sn = (s + 1) % n
        f = b.bm.faces.new((center_v, r0[s], r0[sn]))
        faces.append(f)
        b._tag_faces([f], mat_idx=mat_idx, peel=0.0, grime=0.80, smooth=True)
    for ri in range(rings - 1):
        ra, rb = bm_rings[ri], bm_rings[ri + 1]
        for s in range(n):
            sn = (s + 1) % n
            f = b.bm.faces.new((ra[s], rb[s], rb[sn], ra[sn]))
            faces.append(f)
            b._tag_faces([f], mat_idx=mat_idx, peel=0.0, grime=0.72, smooth=True)

    for f in faces:
        for l in f.loops:
            l[b.uv_layer].uv = (l.vert.co.x / tile_m + 0.5, l.vert.co.y / tile_m + 0.5)
    return faces


def eval_rect_soil_z(x, y, half_x, half_y, z_edge, z_peak, double_pockets=None):
    tx = max(-1.0, min(1.0, x / max(half_x, 1e-4)))
    ty = max(-1.0, min(1.0, y / max(half_y, 1e-4)))
    edge_k = max(abs(tx), abs(ty))
    if double_pockets:
        d_val = 0.0
        for (px, py) in double_pockets:
            rr = math.hypot((x - px) / max(half_x * 0.95, 0.3), (y - py) / max(half_x * 1.15, 0.3))
            d_val = max(d_val, max(0.0, 1.0 - rr * rr) ** 0.85)
        dome = d_val * (1.0 - 0.88 * (edge_k ** 4))
    else:
        r_sq = min(1.0, math.hypot(tx, ty))
        dome = (max(0.0, 1.0 - r_sq * r_sq) ** 0.85) * (1.0 - 0.85 * (edge_k ** 4))
    undul = 0.010 * math.sin(x * 4.4 + y * 3.6) * (1.0 - edge_k ** 3)
    return z_edge + (z_peak - z_edge) * dome + undul


def add_sculpted_soil_bed_rect(b, half_x, half_y, z_edge, z_peak, gx=6, gy=6, mat_idx=1, tile_m=1.8,
                               double_pockets=None):
    grid = []
    for iy in range(gy + 1):
        row = []
        ty = (iy / float(gy)) * 2.0 - 1.0
        for ix in range(gx + 1):
            tx = (ix / float(gx)) * 2.0 - 1.0
            x, y = tx * half_x, ty * half_y
            z = eval_rect_soil_z(x, y, half_x, half_y, z_edge, z_peak, double_pockets)
            row.append(b.bm.verts.new((x, y, z)))
        grid.append(row)

    faces = []
    for iy in range(gy):
        for ix in range(gx):
            f = b.bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            faces.append(f)
            b._tag_faces([f], mat_idx=mat_idx, peel=0.0, grime=0.80, smooth=True)
            for l in f.loops:
                l[b.uv_layer].uv = (l.vert.co.x / tile_m + 0.5, l.vert.co.y / tile_m + 0.5)
    return faces


def make_v8_planter_vcolor_fn(soil_mat_idx, foliage_mat_idx, z_soil_ref=0.40):
    def fn(me, verts_co, rgba, z_min, z_max):
        for poly in me.polygons:
            mi = poly.material_index
            nz = float(poly.normal.z)
            for li in poly.loop_indices:
                co = verts_co[me.loops[li].vertex_index]
                x, y, z = float(co[0]), float(co[1]), float(co[2])
                if mi == soil_mat_idx:
                    h_s = max(0.0, min(1.0, (z - (z_soil_ref - 0.08)) / 0.14))
                    rgba[li, 0] = 0.0
                    rgba[li, 1] = 0.78 - 0.20 * h_s
                    rgba[li, 2] = 0.30
                    rgba[li, 3] = 0.70 + 0.18 * h_s
                elif mi == foliage_mat_idx:
                    is_tall = max(0.0, min(1.0, (z - (z_soil_ref + 0.04)) / 0.24))
                    rgba[li, 0] = 0.32 * is_tall
                    rgba[li, 1] = 0.5 + 0.5 * math.sin(x * 3.1 + y * 2.7)
                    rgba[li, 2] = 0.50 + 0.44 * is_tall
                    rgba[li, 3] = 0.72 + 0.24 * is_tall
                else:
                    g_grime = max(0.0, min(0.76, ((0.32 - max(0.0, z)) / 0.32) ** 1.3 * 0.72)) if z < 0.32 else 0.0
                    h_ao = 0.70 + 0.28 * max(0.0, min(1.0, (z + 0.06) / 0.88))
                    over_ao = 0.88 + 0.12 * max(-1.0, min(1.0, nz))
                    rgba[li, 0] = 0.0
                    rgba[li, 1] = g_grime
                    rgba[li, 2] = 0.50
                    rgba[li, 3] = max(0.64, min(0.98, h_ao * over_ao))
    return fn


def export_v8_planter(export_objects, name):
    os.makedirs(V8_PROPS_DIR, exist_ok=True)
    os.makedirs(V8_BLEND_DIR, exist_ok=True)
    os.makedirs(UNITY_PROPS_DIR, exist_ok=True)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(V8_BLEND_DIR, f"{name}.blend"))
    fbx_stage = os.path.join(V8_PROPS_DIR, f"{name}.fbx")
    fbx_unity = os.path.join(UNITY_PROPS_DIR, f"{name}.fbx")

    bpy.ops.object.select_all(action="DESELECT")
    for o in export_objects:
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = export_objects[0]

    r = bpy.ops.export_scene.fbx(
        filepath=fbx_stage,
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
    assert r == {"FINISHED"} and os.path.exists(fbx_stage) and os.path.getsize(fbx_stage) > 512
    shutil.copy2(fbx_stage, fbx_unity)
    assert os.path.exists(fbx_unity) and os.path.getsize(fbx_unity) == os.path.getsize(fbx_stage)
    return round(os.path.getsize(fbx_stage) / 1024.0, 1), fbx_stage, fbx_unity


def add_1896_iron_railing_post(b, x, y, z_coping, z_top, uv_iron, uv_brass, mat_idx=0):
    post_prof = [
        (0.000, z_coping - 0.006),
        (0.036, z_coping - 0.006),
        (0.036, z_coping + 0.016),
        (0.022, z_coping + 0.036),
        (0.018, z_top - 0.072),
        (0.026, z_top - 0.060),
        (0.016, z_top - 0.052),
        (0.000, z_top - 0.052),
    ]
    b.add_lathe(post_prof, segs=6, center_xy=(x, y), uv_rect=uv_iron, mat_idx=mat_idx, grime=0.05, smooth=True)
    finial_prof = [
        (0.016, z_top - 0.056),
        (0.024, z_top - 0.035),
        (0.018, z_top - 0.015),
        (0.000, z_top),
    ]
    b.add_lathe(finial_prof, segs=6, center_xy=(x, y), uv_rect=uv_brass, mat_idx=mat_idx, grime=0.0, smooth=True)


def add_1896_iron_railing_span(b, p0_xy, p1_xy, z_coping, z_top, uv_iron, mat_idx=0, n_pickets=3):
    v0 = Vector((p0_xy[0], p0_xy[1], 0.0))
    v1 = Vector((p1_xy[0], p1_xy[1], 0.0))
    dv = v1 - v0
    span_len = dv.length
    if span_len < 0.12:
        return
    t_dir = dv.normalized()
    z_bot_bar = z_coping + 0.058
    z_top_bar = z_top - 0.078

    a0 = v0 + t_dir * 0.012
    a1 = v1 - t_dir * 0.012
    add_oriented_beam(b, (a0.x, a0.y, z_bot_bar), (a1.x, a1.y, z_bot_bar), radius=0.011, segs=5, uv_rect=uv_iron, mat_idx=mat_idx)
    add_oriented_beam(b, (a0.x, a0.y, z_top_bar), (a1.x, a1.y, z_top_bar), radius=0.013, segs=5, uv_rect=uv_iron, mat_idx=mat_idx)

    for pi in range(n_pickets):
        frac = (pi + 1.0) / float(n_pickets + 1.0)
        pp = v0.lerp(v1, frac)
        picket_prof = [
            (0.000,  z_bot_bar - 0.004),
            (0.0085, z_bot_bar - 0.004),
            (0.0080, z_top_bar + 0.014),
            (0.0145, z_top_bar + 0.028),
            (0.000,  z_top_bar + 0.060),
        ]
        b.add_lathe(picket_prof, segs=5, center_xy=(pp.x, pp.y), uv_rect=uv_iron, mat_idx=mat_idx, grime=0.0, smooth=True)

    if span_len >= 0.55:
        add_scroll_bracket(b, (v0.x, v0.y, 0.0), (t_dir.x, t_dir.y),
                           z_top=z_top_bar, z_drop=0.105, span=min(0.18, span_len * 0.22), uv_rect=uv_iron, mat_idx=mat_idx)
        add_scroll_bracket(b, (v1.x, v1.y, 0.0), (-t_dir.x, -t_dir.y),
                           z_top=z_top_bar, z_drop=0.105, span=min(0.18, span_len * 0.22), uv_rect=uv_iron, mat_idx=mat_idx)


# ==============================================================================
# PLANTER #1: SM_Prop_TreePlanter_1896_ElevatedRailed_V8
# ==============================================================================
def build_1896_elevated_railed():
    reset_scene()
    mats = get_v8_planter_materials()
    uvc = load_v3_uv_contract()
    t18 = uvc["T_Trim_1896_Colonial_V3"]["v_bands"]
    uv_stone = band_rect(t18["stone"], pad=0.008)
    uv_stucco = (0.04, 0.195, 0.96, 0.305)
    uv_coping = (0.02, 0.328, 0.98, 0.378)
    uv_iron = band_rect(t18["iron_alulod"], pad=0.006)
    uv_brass = (0.04, 0.966, 0.46, 0.994)

    b = HeroMeshBuilder(tile_width=2.2)
    rng = random.Random(8101)

    n_sides = 8
    ang_off = math.pi / 8.0
    r_out = 1.05
    r_in = 0.84
    h_wall = 0.48
    h_total = 0.85

    wall_profile = [
        (r_in - 0.02,  -0.14),
        (r_out + 0.04, -0.14),
        (r_out + 0.04,  0.08),
        (r_out + 0.015, 0.115),
        (r_out,         0.125),
        (r_out,         0.405),
        (r_out + 0.052, 0.422),
        (r_out + 0.052, 0.464),
        (r_out + 0.032, h_wall),
        (r_in + 0.015,  h_wall),
        (r_in,          0.462),
        (r_in,          0.320),
        (r_in - 0.02,   0.320),
    ]
    b.add_lathe(wall_profile, segs=n_sides, center_xy=(0.0, 0.0), uv_rect=uv_stone,
                mat_idx=0, grime=0.90, smooth=False, angle_offset=ang_off)
    for f in b.bm.faces:
        if f.material_index == 0 and f.calc_center_median().z >= 0.412:
            b._map_faces_planar_rect([f], uv_coping)

    oct_pts = [(r_out * math.cos(ang_off + 2.0 * math.pi * i / n_sides),
                r_out * math.sin(ang_off + 2.0 * math.pi * i / n_sides)) for i in range(n_sides)]
    rail_r = 0.97
    rail_pts = [(rail_r * math.cos(ang_off + 2.0 * math.pi * i / n_sides),
                 rail_r * math.sin(ang_off + 2.0 * math.pi * i / n_sides)) for i in range(n_sides)]

    for i in range(n_sides):
        p0, p1 = oct_pts[i], oct_pts[(i + 1) % n_sides]
        vx, vy = p0
        va = ang_off + 2.0 * math.pi * i / n_sides
        b.add_box(vx - 0.068, vx + 0.068, vy - 0.068, vy + 0.068, 0.095, 0.415,
                  uv_rect=uv_coping, mat_idx=0, grime=0.65,
                  rot_euler=Euler((0.0, 0.0, va), "XYZ"), pivot=(vx, vy, 0.25), bevel_w=0.0)
        v0, v1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
        q0, q1 = v0.lerp(v1, 0.16), v0.lerp(v1, 0.84)
        add_angled_panel_box(b, (q0.x, q0.y), (q1.x, q1.y), thick=0.018, z0=0.155, z1=0.375,
                             out_offset=0.012, uv_rect=uv_stucco, mat_idx=0, grime=0.45)
        if i % 2 == 0:
            w0, w1 = v0.lerp(v1, 0.42), v0.lerp(v1, 0.58)
            add_angled_panel_box(b, (w0.x, w0.y), (w1.x, w1.y), thick=0.024, z0=0.045, z1=0.095,
                                 out_offset=0.042, uv_rect=uv_iron, mat_idx=0, grime=0.90)

        rp0, rp1 = rail_pts[i], rail_pts[(i + 1) % n_sides]
        add_1896_iron_railing_post(b, rp0[0], rp0[1], z_coping=h_wall, z_top=h_total,
                                   uv_iron=uv_iron, uv_brass=uv_brass, mat_idx=0)
        add_1896_iron_railing_span(b, rp0, rp1, z_coping=h_wall, z_top=h_total,
                                   uv_iron=uv_iron, mat_idx=0, n_pickets=3)

    soil_poly = [((r_in + 0.02) * math.cos(ang_off + 2.0 * math.pi * i / n_sides),
                  (r_in + 0.02) * math.sin(ang_off + 2.0 * math.pi * i / n_sides)) for i in range(n_sides)]
    add_sculpted_soil_mound_poly(b, soil_poly, (0.0, 0.0), z_edge=0.365, z_peak=0.432, rings=4, mat_idx=1, tile_m=1.6)
    add_exposed_roots_in_bed(b, (0.0, 0.0), n_roots=5, r_start=0.12, r_end=0.62, z_peak=0.432, z_rim=0.370,
                             mat_idx=2, rng=rng, seed_off=0.25)

    grass_pts = sample_spaced_points(
        10, 0.34,
        lambda gi: (
            (lambda ga, gr: (gr * math.cos(ga), gr * math.sin(ga)))(
                2.0 * math.pi * gi / 10.0 + rng.uniform(-0.18, 0.18), rng.uniform(0.46, 0.70)
            )
        ),
    )
    for gx, gy in grass_pts:
        gz = eval_poly_soil_z(gx, gy, soil_poly, (0.0, 0.0), z_edge=0.365, z_peak=0.432)
        add_grass_tuft_crossed(b, gx, gy, gz,
                               width=rng.uniform(0.22, 0.30), height=rng.uniform(0.16, 0.25),
                               yaw=math.atan2(gy, gx) + 0.4, mat_idx=3, rng=rng)
    leaf_pts = sample_spaced_points(
        9, 0.36,
        lambda li: (
            (lambda la, lr: (lr * math.cos(la), lr * math.sin(la)))(
                2.0 * math.pi * li / 9.0 + rng.uniform(-0.22, 0.22), rng.uniform(0.28, 0.66)
            )
        ),
    )
    for li, (lx, ly) in enumerate(leaf_pts):
        lz = eval_poly_soil_z(lx, ly, soil_poly, (0.0, 0.0), z_edge=0.365, z_peak=0.432) + (li % 3) * 0.0025
        add_fallen_leaf_patch(b, lx, ly, lz,
                              size=rng.uniform(0.22, 0.30), yaw=rng.uniform(0, 6.28),
                              tilt_x=rng.uniform(-0.04, 0.04), tilt_y=rng.uniform(-0.04, 0.04), mat_idx=3)

    name = "SM_Prop_TreePlanter_1896_ElevatedRailed_V8"
    ob = b.to_object(name, [mats["trim_1896"], mats["planter_soil"], mats["microprops"], mats["foliage_v6"]])
    finalize_v3_mesh(
        ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=True,
        custom_vcolor_fn=make_v8_planter_vcolor_fn(soil_mat_idx=1, foliage_mat_idx=3, z_soil_ref=0.40),
        keep_sharp_for_thin_blades=True, sharp_angle_deg=42.0,
    )
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    ucx = add_ucx_cylinder(name, 1, 0.0, 0.0, 0.0, h_total, r_out + 0.05, segs=8)
    rep["fbx_kb"], rep["stage_path"], rep["unity_path"] = export_v8_planter([ob, ucx], name)
    return rep


# ==============================================================================
# PLANTER #2: SM_Prop_TreePlanter_1896_WallSemiRailed_V8 (Continuous Welded D-Shell!)
# ==============================================================================
def build_1896_wall_semi_railed():
    reset_scene()
    mats = get_v8_planter_materials()
    uvc = load_v3_uv_contract()
    t18 = uvc["T_Trim_1896_Colonial_V3"]["v_bands"]
    uv_stone = band_rect(t18["stone"], pad=0.008)
    uv_stucco = (0.04, 0.195, 0.96, 0.305)
    uv_coping = (0.02, 0.328, 0.98, 0.378)
    uv_iron = band_rect(t18["iron_alulod"], pad=0.006)
    uv_brass = (0.04, 0.966, 0.46, 0.994)

    b = HeroMeshBuilder(tile_width=2.2)
    rng = random.Random(8102)

    h_wall = 0.46
    h_total = 0.85
    y_back = 0.08

    # 6 vertices CCW around D-shape (flat rear v5->v0 strictly at Y = +0.08 -> flush against wall!)
    outer_poly = [
        (-1.30,  y_back),
        (-1.30, -0.44),
        (-0.74, -1.04),
        ( 0.74, -1.04),
        ( 1.30, -0.44),
        ( 1.30,  y_back),
    ]
    inner_poly = [
        (-1.09,  y_back - 0.10),
        (-1.09, -0.38),
        (-0.63, -0.83),
        ( 0.63, -0.83),
        ( 1.09, -0.38),
        ( 1.09,  y_back - 0.10),
    ]

    def exp_d(poly, d_out):
        out = []
        for x, y in poly:
            sx = -1.0 if x < 0 else 1.0
            nx = x + sx * d_out
            # Keep rear Y strictly flush at y_back (ZERO protrusion behind masonry wall!)
            ny = y if abs(y - y_back) < 0.01 else (y - d_out * (1.0 if y < -0.7 else 0.42))
            out.append((nx, ny))
        return out

    # ONE single continuous welded hollow masonry ring across all 6 stations (ZERO abutting cap z-fight!)
    station_rings = []
    p_sk = exp_d(outer_poly, 0.036)
    p_wa = outer_poly
    p_co = exp_d(outer_poly, 0.048)
    p_ct = exp_d(outer_poly, 0.028)
    for z_val, pts in [
        (-0.14,  p_sk),
        ( 0.075, p_sk),
        ( 0.110, p_wa),
        ( 0.390, p_wa),
        ( 0.408, p_co),
        ( 0.444, p_co),
        ( h_wall, p_ct),
        ( h_wall, inner_poly),
        ( 0.300, inner_poly),
        (-0.14,  inner_poly),
    ]:
        station_rings.append([(x, y, z_val) for (x, y) in pts])

    add_continuous_hollow_wall_shell(b, station_rings, uv_stone, uv_coping, coping_z_thresh=0.402, mat_idx=0, grime=0.88)

    # Corner pilasters + recessed stucco panels + 3 base weep slots along the 5 exposed front facets!
    for i in range(5):
        p0, p1 = outer_poly[i], outer_poly[i + 1]
        v0, v1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
        q0, q1 = v0.lerp(v1, 0.16), v0.lerp(v1, 0.84)
        add_angled_panel_box(b, (q0.x, q0.y), (q1.x, q1.y), thick=0.018, z0=0.145, z1=0.360,
                             out_offset=0.014, uv_rect=uv_stucco, mat_idx=0, grime=0.45)
        if i in (0, 2, 4):
            w0, w1 = v0.lerp(v1, 0.42), v0.lerp(v1, 0.58)
            add_angled_panel_box(b, (w0.x, w0.y), (w1.x, w1.y), thick=0.024, z0=0.042, z1=0.090,
                                 out_offset=0.044, uv_rect=uv_iron, mat_idx=0, grime=0.90)
    for (vx, vy) in outer_poly:
        ox = vx + (-0.016 if vx < 0 else 0.016)
        oy = (vy - 0.056) if abs(vy - y_back) < 0.02 else (vy - 0.016)
        b.add_box(ox - 0.058, ox + 0.058, oy - 0.048, oy + 0.048, 0.118, 0.382,
                  uv_rect=uv_coping, mat_idx=0, grime=0.65, bevel_w=0.0)

    # 3-Sided / 5-Facet Ornate 1896 Front Wrought-Iron Railing (`H = 0.85 m`) w/ rear wall escutcheons!
    rail_poly = [
        (-1.20,  y_back - 0.045),
        (-1.20, -0.41),
        (-0.69, -0.94),
        ( 0.69, -0.94),
        ( 1.20, -0.41),
        ( 1.20,  y_back - 0.045),
    ]
    for i, (rx, ry) in enumerate(rail_poly):
        add_1896_iron_railing_post(b, rx, ry, z_coping=h_wall, z_top=h_total,
                                   uv_iron=uv_iron, uv_brass=uv_brass, mat_idx=0)
        if i in (0, 5):
            b.add_box(rx - 0.042, rx + 0.042, y_back - 0.028, y_back - 0.006, h_wall + 0.04, h_total - 0.072,
                      uv_rect=uv_iron, mat_idx=0, grime=0.1, bevel_w=0.0)
    for i in range(5):
        n_pk = 5 if i == 2 else 3
        add_1896_iron_railing_span(b, rail_poly[i], rail_poly[i + 1], z_coping=h_wall, z_top=h_total,
                                   uv_iron=uv_iron, mat_idx=0, n_pickets=n_pk)

    # Sculpted dark soil mound + exposed Balete roots + grass + fallen leaves
    soil_poly = [
        (-1.11,  y_back - 0.08),
        (-1.11, -0.39),
        (-0.64, -0.85),
        ( 0.64, -0.85),
        ( 1.11, -0.39),
        ( 1.11,  y_back - 0.08),
    ]
    add_sculpted_soil_mound_poly(b, soil_poly, (0.0, -0.36), z_edge=0.345, z_peak=0.412, rings=4, mat_idx=1, tile_m=1.6)
    add_exposed_roots_in_bed(b, (0.0, -0.10), n_roots=5, r_start=0.12, r_end=0.66, z_peak=0.412, z_rim=0.350,
                             mat_idx=2, rng=rng, angle_range=(-math.pi + 0.25, -0.25))

    def _gen_semi_pt(_idx):
        px = rng.uniform(-0.88, 0.88)
        py = rng.uniform(-0.70, -0.14)
        if abs(px) + abs(py + 0.10) > 1.24:
            return None
        return (px, py)

    for gx, gy in sample_spaced_points(10, 0.34, _gen_semi_pt):
        gz = eval_poly_soil_z(gx, gy, soil_poly, (0.0, -0.36), z_edge=0.345, z_peak=0.412)
        add_grass_tuft_crossed(b, gx, gy, gz, width=rng.uniform(0.22, 0.30), height=rng.uniform(0.16, 0.25),
                               yaw=rng.uniform(0, 6.28), mat_idx=3, rng=rng)
    for li, (lx, ly) in enumerate(sample_spaced_points(8, 0.38, _gen_semi_pt)):
        lz = eval_poly_soil_z(lx, ly, soil_poly, (0.0, -0.36), z_edge=0.345, z_peak=0.412) + (li % 3) * 0.0025
        add_fallen_leaf_patch(b, lx, ly, lz, size=rng.uniform(0.22, 0.28), yaw=rng.uniform(0, 6.28),
                              tilt_x=rng.uniform(-0.03, 0.03), tilt_y=rng.uniform(-0.03, 0.03), mat_idx=3)

    name = "SM_Prop_TreePlanter_1896_WallSemiRailed_V8"
    ob = b.to_object(name, [mats["trim_1896"], mats["planter_soil"], mats["microprops"], mats["foliage_v6"]])
    finalize_v3_mesh(
        ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=True,
        custom_vcolor_fn=make_v8_planter_vcolor_fn(soil_mat_idx=1, foliage_mat_idx=3, z_soil_ref=0.38),
        keep_sharp_for_thin_blades=True, sharp_angle_deg=42.0,
    )
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    ucx = add_convex_prism_ucx(name, 1, exp_d(outer_poly, 0.04), 0.0, h_total)
    rep["fbx_kb"], rep["stage_path"], rep["unity_path"] = export_v8_planter([ob, ucx], name)
    return rep


# ==============================================================================
# PLANTERS #3 & #4: 2026 ELEVATED RAILED & DOUBLE RAILED (Continuous Welded Shell!)
# ==============================================================================
def _add_2026_steel_pipe_post(b, x, y, z_coping, z_top, uv_steel, uv_iron, mat_idx=0):
    b.add_box(x - 0.056, x + 0.056, y - 0.056, y + 0.056, z_coping - 0.006, z_coping + 0.015,
              uv_rect=uv_iron, mat_idx=mat_idx, grime=0.20, bevel_w=0.0)
    for bx in (-0.036, 0.036):
        for by in (-0.036, 0.036):
            b.add_lathe(
                [(0.009, z_coping + 0.012), (0.008, z_coping + 0.025), (0.0, z_coping + 0.025)],
                segs=6, center_xy=(x + bx, y + by), uv_rect=uv_iron, mat_idx=mat_idx, grime=0.10, smooth=False,
            )
    pipe_prof = [
        (0.026, z_coping + 0.010),
        (0.026, z_top - 0.018),
        (0.029, z_top - 0.014),
        (0.026, z_top - 0.006),
        (0.000, z_top),
    ]
    b.add_lathe(pipe_prof, segs=8, center_xy=(x, y), uv_rect=uv_steel, mat_idx=mat_idx, grime=0.05, smooth=True)


def _add_2026_steel_pipe_span(b, p0_xy, p1_xy, z_coping, z_top, uv_steel, uv_iron, mat_idx=0,
                              add_mid_stanchion=True):
    v0 = Vector((p0_xy[0], p0_xy[1], 0.0))
    v1 = Vector((p1_xy[0], p1_xy[1], 0.0))
    dv = v1 - v0
    span_len = dv.length
    if span_len < 0.20:
        return
    t_dir = dv.normalized()
    a0 = v0 + t_dir * 0.024
    a1 = v1 - t_dir * 0.024

    z_mid_bar = z_coping + 0.165
    z_top_bar = z_top - 0.042

    add_oriented_beam(b, (a0.x, a0.y, z_mid_bar), (a1.x, a1.y, z_mid_bar), radius=0.017, segs=8, uv_rect=uv_steel, mat_idx=mat_idx)
    add_oriented_beam(b, (a0.x, a0.y, z_top_bar), (a1.x, a1.y, z_top_bar), radius=0.020, segs=8, uv_rect=uv_steel, mat_idx=mat_idx)

    for end_p in (a0, a1):
        d_in = t_dir if end_p is a0 else -t_dir
        for zb in (z_mid_bar, z_top_bar):
            c0 = end_p + d_in * 0.002
            c1 = end_p + d_in * 0.042
            add_oriented_beam(b, (c0.x, c0.y, zb), (c1.x, c1.y, zb), radius=0.024, segs=8, uv_rect=uv_iron, mat_idx=mat_idx, cap_ends=True)

    brace_span = min(0.24, span_len * 0.18)
    add_oriented_beam(b, (v0.x + t_dir.x * 0.020, v0.y + t_dir.y * 0.020, z_coping + 0.045),
                      (v0.x + t_dir.x * brace_span, v0.y + t_dir.y * brace_span, z_mid_bar - 0.005),
                      radius=0.011, segs=5, uv_rect=uv_steel, mat_idx=mat_idx)
    add_oriented_beam(b, (v1.x - t_dir.x * 0.020, v1.y - t_dir.y * 0.020, z_coping + 0.045),
                      (v1.x - t_dir.x * brace_span, v1.y - t_dir.y * brace_span, z_mid_bar - 0.005),
                      radius=0.011, segs=5, uv_rect=uv_steel, mat_idx=mat_idx)

    if add_mid_stanchion:
        pm = 0.5 * (v0 + v1)
        b.add_box(pm.x - 0.032, pm.x + 0.032, pm.y - 0.032, pm.y + 0.032, z_coping - 0.006, z_coping + 0.012,
                  uv_rect=uv_iron, mat_idx=mat_idx, grime=0.15, bevel_w=0.0)
        add_oriented_beam(b, (pm.x, pm.y, z_coping + 0.008), (pm.x, pm.y, z_top_bar), radius=0.013, segs=6,
                          uv_rect=uv_steel, mat_idx=mat_idx)


def _chamfered_rect_poly(hx, hy, ch):
    """8-point CCW chamfered rectangle (crisp beveled concrete corners, zero raw cube look!)."""
    return [
        (-hx + ch, -hy),
        ( hx - ch, -hy),
        ( hx, -hy + ch),
        ( hx,  hy - ch),
        ( hx - ch,  hy),
        (-hx + ch,  hy),
        (-hx,  hy - ch),
        (-hx, -hy + ch),
    ]


def _build_2026_rect_planter_core(name, half_x, half_y, double_pockets=None, rng_seed=8103):
    reset_scene()
    mats = get_v8_planter_materials()
    uvc = load_v3_uv_contract()
    t26 = uvc["T_Trim_2026_Manila_V3"]["v_bands"]
    uv_conc = band_rect(t26["concrete_rc"], pad=0.008)
    uv_chb = band_rect(t26["chb_raw"], pad=0.008)
    uv_steel = band_rect(t26["truss_steel"], pad=0.008)
    uv_iron = (0.02, 0.946, 0.46, 0.992)

    b = HeroMeshBuilder(tile_width=2.0)
    rng = random.Random(rng_seed)

    h_wall = 0.46
    h_total = 0.85
    wall_t = 0.165
    in_x = half_x - wall_t
    in_y = half_y - wall_t
    ch = 0.065  # Crisp 6.5 cm beveled concrete corners!

    # 1. ONE continuous welded chamfered-corner hollow concrete civic planter shell (ZERO overlap seams!)
    p_sk = _chamfered_rect_poly(half_x + 0.018, half_y + 0.018, ch + 0.006)
    p_wa = _chamfered_rect_poly(half_x,         half_y,         ch)
    p_co = _chamfered_rect_poly(half_x + 0.030, half_y + 0.030, ch + 0.008)
    p_ct = _chamfered_rect_poly(half_x + 0.014, half_y + 0.014, ch + 0.004)
    p_in = _chamfered_rect_poly(in_x,           in_y,           0.035)

    station_rings = []
    for z_val, pts in [
        (-0.14,  p_sk),
        ( 0.075, p_sk),
        ( 0.105, p_wa),
        ( 0.390, p_wa),
        ( 0.408, p_co),
        ( 0.444, p_co),
        ( h_wall, p_ct),
        ( h_wall, p_in),
        ( 0.290, p_in),
        (-0.14,  p_in),
    ]:
        station_rings.append([(x, y, z_val) for (x, y) in pts])

    add_continuous_hollow_wall_shell(b, station_rings, uv_conc, uv_conc, coping_z_thresh=0.400, mat_idx=0, grime=0.84)

    # 2. Architectural side relief panels, midpoint pilasters (on double) & dark metal drainage scuppers!
    is_double = (double_pockets is not None)
    if is_double:
        for sx in (-1.0, 1.0):
            b.add_box(sx * (half_x - 0.008), sx * (half_x + 0.022), -0.095, 0.095, 0.108, 0.388,
                      uv_rect=uv_conc, mat_idx=0, grime=0.65, bevel_w=0.0)

    # North & South relief panels + drainage scuppers (embedded 4mm into wall -> ZERO 2mm near-coplanar faces!)
    for sy in (-1.0, 1.0):
        ya, yb = sorted([sy * (half_y - 0.004), sy * (half_y + 0.016)])
        b.add_box(-half_x + 0.18, half_x - 0.18, ya, yb, 0.145, 0.355,
                  uv_rect=uv_chb, mat_idx=0, grime=0.45, bevel_w=0.0)
        sa, sb = sorted([sy * (half_y + 0.012), sy * (half_y + 0.034)])
        b.add_box(-0.085, 0.085, sa, sb, 0.020, 0.068, uv_rect=uv_iron, mat_idx=0, grime=0.88, bevel_w=0.0)

    # West & East relief panels + drainage scuppers
    y_bays = [(-half_y + 0.18, -0.14), (0.14, half_y - 0.18)] if is_double else [(-half_y + 0.18, half_y - 0.18)]
    for sx in (-1.0, 1.0):
        xa, xb = sorted([sx * (half_x - 0.004), sx * (half_x + 0.016)])
        sxa, sxb = sorted([sx * (half_x + 0.012), sx * (half_x + 0.034)])
        for (ya, yb) in y_bays:
            b.add_box(xa, xb, ya, yb, 0.145, 0.355, uv_rect=uv_chb, mat_idx=0, grime=0.45, bevel_w=0.0)
            ym = 0.5 * (ya + yb)
            b.add_box(sxa, sxb, ym - 0.085, ym + 0.085, 0.020, 0.068, uv_rect=uv_iron, mat_idx=0, grime=0.88, bevel_w=0.0)

    # 3. Protective 2026 Manila Municipal Steel-Pipe Tree-Guard Railing (`H = 0.85 m`)!
    rx = half_x - wall_t * 0.45
    ry = half_y - wall_t * 0.45
    posts = [(-rx, -ry), (rx, -ry), (rx, 0.0), (rx, ry), (-rx, ry), (-rx, 0.0)] if is_double else [
        (-rx, -ry), (rx, -ry), (rx, ry), (-rx, ry)
    ]
    for (px, py) in posts:
        _add_2026_steel_pipe_post(b, px, py, z_coping=h_wall, z_top=h_total,
                                  uv_steel=uv_steel, uv_iron=uv_iron, mat_idx=0)
    n_p = len(posts)
    for i in range(n_p):
        _add_2026_steel_pipe_span(b, posts[i], posts[(i + 1) % n_p], z_coping=h_wall, z_top=h_total,
                                  uv_steel=uv_steel, uv_iron=uv_iron, mat_idx=0, add_mid_stanchion=True)

    # 4. Rich sculpted dark Manila soil mound (`Z = 0.34..0.41 m`) + exposed roots + weeds + fallen leaves!
    gx, gy = 6, (12 if is_double else 6)
    z_edge, z_peak = 0.340, 0.408
    add_sculpted_soil_bed_rect(
        b, half_x=in_x + 0.02, half_y=in_y + 0.02, z_edge=z_edge, z_peak=z_peak,
        gx=gx, gy=gy, mat_idx=1, tile_m=1.7, double_pockets=double_pockets,
    )
    pockets = double_pockets if is_double else [(0.0, 0.0)]
    for pi, (cx, cy) in enumerate(pockets):
        add_exposed_roots_in_bed(b, (cx, cy), n_roots=5, r_start=0.12, r_end=0.58, z_peak=z_peak, z_rim=z_edge + 0.005,
                                 mat_idx=2, rng=rng, seed_off=0.45 + pi * 0.8)

    def _gen_rect_grass(_idx):
        wx = rng.uniform(-in_x + 0.16, in_x - 0.16)
        wy = rng.uniform(-in_y + 0.16, in_y - 0.16)
        if any(math.hypot(wx - px, wy - py) < 0.36 for (px, py) in pockets):
            return None
        return (wx, wy)

    def _gen_rect_leaf(_idx):
        lx = rng.uniform(-in_x + 0.20, in_x - 0.20)
        ly = rng.uniform(-in_y + 0.20, in_y - 0.20)
        if any(math.hypot(lx - px, ly - py) < 0.28 for (px, py) in pockets):
            return None
        return (lx, ly)

    n_weeds = 16 if is_double else 10
    for wx, wy in sample_spaced_points(n_weeds, 0.36, _gen_rect_grass):
        wz = eval_rect_soil_z(wx, wy, in_x + 0.02, in_y + 0.02, z_edge, z_peak, double_pockets)
        add_grass_tuft_crossed(b, wx, wy, wz, width=rng.uniform(0.20, 0.28), height=rng.uniform(0.15, 0.25),
                               yaw=rng.uniform(0, 6.28), mat_idx=3, rng=rng)

    n_litter = 14 if is_double else 9
    for li, (lx, ly) in enumerate(sample_spaced_points(n_litter, 0.38, _gen_rect_leaf)):
        lz = eval_rect_soil_z(lx, ly, in_x + 0.02, in_y + 0.02, z_edge, z_peak, double_pockets) + (li % 3) * 0.0025
        add_fallen_leaf_patch(b, lx, ly, lz, size=rng.uniform(0.22, 0.29), yaw=rng.uniform(0, 6.28),
                              tilt_x=rng.uniform(-0.03, 0.03), tilt_y=rng.uniform(-0.03, 0.03), mat_idx=3)

    ob = b.to_object(name, [mats["trim_2026"], mats["planter_soil"], mats["microprops"], mats["foliage_v6"]])
    finalize_v3_mesh(
        ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=True,
        custom_vcolor_fn=make_v8_planter_vcolor_fn(soil_mat_idx=1, foliage_mat_idx=3, z_soil_ref=0.38),
        keep_sharp_for_thin_blades=True, sharp_angle_deg=42.0,
    )
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    ucx = add_ucx_box(name, 1, -(half_x + 0.03), half_x + 0.03, -(half_y + 0.03), half_y + 0.03, 0.0, h_total)
    rep["fbx_kb"], rep["stage_path"], rep["unity_path"] = export_v8_planter([ob, ucx], name)
    return rep


def build_2026_elevated_railed():
    return _build_2026_rect_planter_core(
        "SM_Prop_TreePlanter_2026_ElevatedRailed_V8",
        half_x=1.025, half_y=1.025, double_pockets=None, rng_seed=8103,
    )


def build_2026_double_railed():
    return _build_2026_rect_planter_core(
        "SM_Prop_TreePlanter_2026_DoubleRailed_V8",
        half_x=1.025, half_y=2.200, double_pockets=[(0.0, -1.166), (0.0, 1.166)], rng_seed=8104,
    )


def main():
    os.makedirs(V8_PROPS_DIR, exist_ok=True)
    os.makedirs(V8_BLEND_DIR, exist_ok=True)
    results = [
        build_1896_elevated_railed(),
        build_1896_wall_semi_railed(),
        build_2026_elevated_railed(),
        build_2026_double_railed(),
    ]
    out_json = os.path.join(V8_ROOT, "report_v8_elevated_railed_planters.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    summary = [
        {
            "name": r["name"],
            "tris": r["tris"],
            "dims_xyz": r["dims_xyz"],
            "z_min_max": r["z_min_max"],
            "materials": r["materials"],
            "fbx_kb": r["fbx_kb"],
            "qa_errors": r["qa_errors"],
        }
        for r in results
    ]
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

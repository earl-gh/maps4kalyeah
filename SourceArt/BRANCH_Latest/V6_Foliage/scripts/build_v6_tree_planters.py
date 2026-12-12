r"""
BRANCH V6 — Grounded Manila Tree Soil-Bed Planter Kits (Blender 5.3.1, CPU lean)
================================================================================
Builds 3 crisp Riot VALORANT sculpted Grounded Tree Soil-Bed Planter Kits (ZERO trees standing
on bare cement!), staged strictly inside:
  C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V6_Foliage\Props_V3\

Assets built:
  1. SM_Prop_TreePlanter_1896_StoneRing_V6.fbx:
       Weathered, organically chamfered & slightly chipped Spanish colonial `piedra` circular/12-stone
       curb ring (outer diameter ~2.24m, height +0.18m, buried skirt -0.12m) filled with a sculpted
       mound of rich dark Manila soil (`ManilaSoilDirt_V4` via `M_BRANCH_Tile_PiedraChina_V3` w/ Col.R=0),
       exposed surface roots, mossy grime, small grass tufts & fallen leaf litter!
  2. SM_Prop_TreePlanter_2026_ConcretePit_V6.fbx:
       Realistic Metro Manila sidewalk concrete tree pit (2.00 x 2.00m beveled concrete curb frame w/
       subtle control-joint relief & weathered chips, bolted cast-iron L-bracket corner guards, recessed
       soil bed Z=+0.02..+0.12m, dark sculpted soil mound, exposed roots, sidewalk weeds & fallen leaves!).
  3. SM_Prop_TreeSoilPatch_Organic_V6.fbx:
       Irregular sculpted organic dark-soil + root-flare + embedded adobe cobbles + grass-tuft & fallen
       leaf earth mound (diameter ~2.65m, feathered rim to Z=-0.05m) for courtyard/vista trees!

Zero extra texture VRAM: reuses existing V3/V4 materials (`M_BRANCH_Trim1896_V3`, `M_BRANCH_Trim2026_V3`,
`M_BRANCH_Tile_PiedraChina_V3`, `M_BRANCH_MicroProps_V3`) + new `M_BRANCH_Foliage_SmallLeaves_V6` Q4!
"""

import json
import math
import os
import random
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

V6_ROOT = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V6_Foliage"
V6_TEX_DIR = os.path.join(V6_ROOT, "Textures")
V6_PROPS_DIR = os.path.join(V6_ROOT, "Props_V3")
V6_BLEND_DIR = os.path.join(V6_ROOT, "Blends")

# Clean MATTE wood bark strip inside `oak_barrel_staves` (true matte wood ORM roughness ~0.82!)
UV_BARK_MATTE = (0.028, 0.834, 0.222, 0.924)
UV_GRASS_TUFT = (0.508, 0.008, 0.738, 0.228)
UV_LEAF_LITTER = (0.758, 0.008, 0.992, 0.228)


def get_planter_materials():
    """Return exact Unity-named materials with real ManilaSoilDirt_V4 preview textures for Cycles QA."""
    mats = get_standard_v3_materials()
    # Replace Cycles preview texture on M_BRANCH_Tile_PiedraChina_V3 with actual ManilaSoilDirt_V4
    # (which is M_BRANCH_Tile_PiedraChina_V3's exact _BaseMap in Unity when Col.R = 0.0!)
    m_soil = bpy.data.materials.get("M_BRANCH_Tile_PiedraChina_V3")
    if m_soil is not None:
        bpy.data.materials.remove(m_soil)
    mats["soil_piedra"] = get_pbr_material_v3(
        "M_BRANCH_TreePlanterSoil_V6",
        ["T_Tile_1896_ManilaSoilDirt_V4_BC.png"],
        ["T_Tile_1896_ManilaSoilDirt_V4_N.png"],
        ["T_Tile_1896_ManilaSoilDirt_V4_ORM.png"],
        base_color=(0.30, 0.23, 0.17, 1.0),
        roughness=0.88,
    )
    # Darken Cycles preview slightly to match Unity's Col.G moist soil/moss darkening (purely visual in Cycles!)
    nt = mats["soil_piedra"].node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if bsdf.inputs["Base Color"].is_linked:
        src_sock = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        dark = nt.nodes.new("ShaderNodeMix")
        dark.data_type = "RGBA"
        dark.blend_type = "MULTIPLY"
        dark.inputs["Factor"].default_value = 0.65
        dark.inputs[7].default_value = (0.48, 0.42, 0.34, 1.0)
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


def add_sculpted_soil_mound_circular(b, r_outer, z_edge, z_peak, segs=24, rings=5,
                                     mat_idx=1, radial_fn=None, height_fn=None, tile_m=2.0,
                                     edge_peel=0.0):
    """Build a smooth, organically sculpted circular/irregular Manila dark-soil earth mound."""
    bm_rings = []
    center_v = b.bm.verts.new((0.0, 0.0, z_peak))
    for ri in range(1, rings + 1):
        t = ri / float(rings)
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / float(segs)
            rm = r_outer * t * (radial_fn(a, t) if radial_fn else 1.0)
            x, y = rm * math.cos(a), rm * math.sin(a)
            # Smooth organic mound profile (broad dome tapering gently to rim!)
            dome = math.cos(t * math.pi * 0.5) ** 1.15
            z = z_edge + (z_peak - z_edge) * dome
            if height_fn:
                z += height_fn(x, y, a, t)
            ring.append(b.bm.verts.new((x, y, z)))
        bm_rings.append(ring)

    faces = []
    # Center cap fan
    r0 = bm_rings[0]
    for s in range(segs):
        sn = (s + 1) % segs
        f = b.bm.faces.new((center_v, r0[s], r0[sn]))
        faces.append(f)
        b._tag_faces([f], mat_idx=mat_idx, peel=0.0, grime=0.80, smooth=True)
    # Concentric organic earth rings
    for ri in range(rings - 1):
        ra, rb = bm_rings[ri], bm_rings[ri + 1]
        t_out = (ri + 1.5) / float(rings)
        p_val = edge_peel * (t_out ** 2.2)
        g_val = 0.82 - 0.22 * t_out
        for s in range(segs):
            sn = (s + 1) % segs
            f = b.bm.faces.new((ra[s], rb[s], rb[sn], ra[sn]))
            faces.append(f)
            b._tag_faces([f], mat_idx=mat_idx, peel=p_val, grime=g_val, smooth=True)

    # Clean planar world-scale UVs (matches Unity _WORLD_UV_GROUND seamlessly!)
    for f in faces:
        for l in f.loops:
            l[b.uv_layer].uv = (l.vert.co.x / tile_m + 0.5, l.vert.co.y / tile_m + 0.5)
    return faces


def add_sculpted_soil_bed_square(b, half_w, z_edge, z_peak, grid_n=8, mat_idx=1, tile_m=2.0):
    """Build an organically sculpted recessed square Manila dark-soil bed inside a 2026 concrete pit."""
    grid = []
    for iy in range(grid_n + 1):
        row = []
        ty = (iy / float(grid_n)) * 2.0 - 1.0  # -1..+1
        for ix in range(grid_n + 1):
            tx = (ix / float(grid_n)) * 2.0 - 1.0
            x, y = tx * half_w, ty * half_w
            r_sq = min(1.0, math.hypot(tx, ty))
            edge_k = max(abs(tx), abs(ty))
            dome = max(0.0, 1.0 - r_sq * r_sq) ** 0.85 * (1.0 - 0.85 * (edge_k ** 4))
            undul = 0.014 * math.sin(x * 4.5 + y * 3.8) + 0.010 * math.cos(x * 7.2 - y * 6.1)
            z = z_edge + (z_peak - z_edge) * dome + undul * (1.0 - edge_k ** 3)
            row.append(b.bm.verts.new((x, y, z)))
        grid.append(row)

    faces = []
    for iy in range(grid_n):
        for ix in range(grid_n):
            f = b.bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            faces.append(f)
            b._tag_faces([f], mat_idx=mat_idx, peel=0.0, grime=0.82, smooth=True)
            for l in f.loops:
                l[b.uv_layer].uv = (l.vert.co.x / tile_m + 0.5, l.vert.co.y / tile_m + 0.5)
    return faces


def add_exposed_surface_roots(b, n_roots, r_start, r_end, z_start, z_end, mat_idx=2, rng=None, seed_off=0.0):
    """Sculpt matte-bark undulating surface tree roots emerging naturally from buried soil center into the curb rim!"""
    for k in range(n_roots):
        a = seed_off + 2.0 * math.pi * k / float(n_roots) + rng.uniform(-0.20, 0.20)
        ca, sa = math.cos(a), math.sin(a)
        px, py = -sa, ca
        sw = rng.uniform(-0.14, 0.14)
        rl = r_end * rng.uniform(0.84, 1.02)
        # Start gently submerged inside the central soil mound (z_start - 0.05) -> arch slightly above soil -> bury at rim!
        pts = [
            (ca * 0.06, sa * 0.06, z_start - 0.055),
            (ca * (r_start + rl * 0.22) + px * sw * 0.3, sa * (r_start + rl * 0.22) + py * sw * 0.3,
             z_start * 0.82 + z_end * 0.18 + 0.015),
            (ca * (r_start + rl * 0.62) + px * sw * 0.8, sa * (r_start + rl * 0.62) + py * sw * 0.8,
             z_start * 0.32 + z_end * 0.68 + 0.010),
            (ca * (r_start + rl) + px * sw * 0.7,        sa * (r_start + rl) + py * sw * 0.7,
             z_end - 0.035 - k * 0.004),
        ]
        faces = b.add_tube(
            pts, radius=0.058, segs=7, uv_rect=UV_BARK_MATTE, mat_idx=mat_idx, grime=0.95,
            cap_ends=False,
            radius_fn=lambda t: 0.062 * (0.55 + 0.45 * math.sin(t * math.pi * 0.85)) * (1.0 - 0.65 * t),
        )
        # Swap U/V so vertical matte wood bark grain runs lengthwise along every root!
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
    """Add a crisp crossed 2-card upright tropical soil-bed grass & weed tuft (ONLY 4 TRIS, single-sided!)."""
    u0, v0, u1, v1 = UV_GRASS_TUFT
    for cross_rot in (0.0, math.pi * 0.48 + rng.uniform(-0.18, 0.18)):
        a = yaw + cross_rot
        ca, sa = math.cos(a), math.sin(a)
        hw = width * 0.5 * rng.uniform(0.90, 1.12)
        # Slight outward tilt for lush natural tuft silhouette
        lean = 0.04 * height
        nx, ny = -sa * lean, ca * lean
        p0 = (x - ca * hw, y - sa * hw, z_ground - 0.015)
        p1 = (x + ca * hw, y + sa * hw, z_ground - 0.015)
        p2 = (x + ca * hw + nx, y + sa * hw + ny, z_ground + height)
        p3 = (x - ca * hw + nx, y - sa * hw + ny, z_ground + height)
        b.add_quad_card([p0, p1, p2, p3], (u0, v0, u1, v1), mat_idx=mat_idx, double_sided=False, smooth=True)


def add_fallen_leaf_patch(b, x, y, z_soil, size, yaw, tilt_x, tilt_y, mat_idx=3):
    """Add a low soil-hugging fallen leaf litter scatter quad (hovers 16-24mm above soil -> zero z-fight!)."""
    rot = Euler((tilt_x, tilt_y, yaw), "XYZ").to_matrix()
    hs = size * 0.5
    c = Vector((x, y, z_soil + 0.020))
    pts = [
        c + rot @ Vector((-hs, -hs, 0.0)),
        c + rot @ Vector(( hs, -hs, 0.0)),
        c + rot @ Vector(( hs,  hs, 0.0)),
        c + rot @ Vector((-hs,  hs, 0.0)),
    ]
    b.add_quad_card(pts, UV_LEAF_LITTER, mat_idx=mat_idx, double_sided=False, smooth=True)


def make_planter_vcolor_fn(soil_mat_idx, foliage_mat_idx, rim_r=1.0, outer_peel=0.0):
    """
    Unified linear Vertex Color writer for Tree Planters:
      - Soil (`soil_mat_idx`): Col.R = 0.0 (pure dark ManilaSoilDirt_V4! Gently ramps to outer_peel at edge),
        Col.G = 0.65..0.88 (rich damp earth/moss darkening!), Col.B = 0.35 (subtle moist earth sheen),
        Col.A = 0.68..0.86 (recessed soil contact AO!).
      - Grass/Litter (`foliage_mat_idx`): SH_Env_Foliage contract (R=gentle wind on grass tips only,
        G=phase, B=sunlit rim 0.55..0.88, A=AO 0.72..0.96).
      - Stone/Concrete/Iron/Roots: V4.1 StylizedLit contract (R=0, G=ground moss grime strictly Z<0.25m,
        B=0.50 strict neutral, A=smooth contact AO [0.68..0.98]).
    """
    def fn(me, verts_co, rgba, z_min, z_max):
        for poly in me.polygons:
            mi = poly.material_index
            nz = float(poly.normal.z)
            for li in poly.loop_indices:
                co = verts_co[me.loops[li].vertex_index]
                x, y, z = float(co[0]), float(co[1]), float(co[2])
                rad = math.hypot(x, y)
                if mi == soil_mat_idx:
                    r_norm = min(1.0, rad / max(rim_r, 0.3))
                    rgba[li, 0] = outer_peel * (r_norm ** 2.4)
                    rgba[li, 1] = max(0.42, min(0.90, 0.85 - 0.32 * r_norm))
                    rgba[li, 2] = 0.32
                    rgba[li, 3] = max(0.66, min(0.90, 0.70 + 0.18 * (1.0 - r_norm * 0.6)))
                elif mi == foliage_mat_idx:
                    # Grass tips sway gently; ground-hugging fallen leaves stay anchored (wind ~ 0)!
                    is_tall = max(0.0, min(1.0, (z - 0.14) / 0.24))
                    rgba[li, 0] = 0.35 * is_tall
                    rgba[li, 1] = 0.5 + 0.5 * math.sin(x * 3.1 + y * 2.7)
                    rgba[li, 2] = 0.52 + 0.40 * is_tall
                    rgba[li, 3] = 0.72 + 0.24 * is_tall
                else:
                    g_grime = max(0.0, min(0.75, ((0.22 - max(0.0, z)) / 0.22) * 0.72)) if z < 0.22 else 0.0
                    h_ao = 0.72 + 0.24 * max(0.0, min(1.0, (z + 0.04) / 0.26))
                    over_ao = 0.88 + 0.12 * max(-1.0, min(1.0, nz))
                    rgba[li, 0] = 0.0
                    rgba[li, 1] = g_grime
                    rgba[li, 2] = 0.50
                    rgba[li, 3] = max(0.64, min(0.98, h_ao * over_ao))

    return fn


def export_planter_fbx(export_objects, fbx_path, blend_name):
    os.makedirs(os.path.dirname(fbx_path), exist_ok=True)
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


# ==============================================================================
# PLANTER #1: SM_Prop_TreePlanter_1896_StoneRing_V6
# ==============================================================================
def build_1896_stone_ring():
    reset_scene()
    mats = get_planter_materials()
    uvc = load_v3_uv_contract()
    uv_stone = band_rect(uvc["T_Trim_1896_Colonial_V3"]["v_bands"]["stone"], pad=0.008)

    b = HeroMeshBuilder(tile_width=2.4)
    rng = random.Random(6201)

    # 1. Twelve hand-hewn beveled Spanish colonial `piedra` curbstone blocks (diameter ~2.24m, H=0.18m, skirt -0.12m!)
    # Each stone block has subtle organic height/bevel variation & weathered corner chamfer (ZERO stacked boxes!)
    n_stones = 12
    r_in, r_out = 0.88, 1.12
    for si in range(n_stones):
        a0 = 2.0 * math.pi * si / float(n_stones) + 0.012
        a1 = 2.0 * math.pi * (si + 1) / float(n_stones) - 0.012
        am = 0.5 * (a0 + a1)
        # Subtle hand-chiseled height & radial undulation per block (clean VALORANT broad form!)
        h_top = 0.178 + rng.uniform(-0.009, 0.011)
        r_o_s = r_out + rng.uniform(-0.014, 0.014)
        r_i_s = r_in + rng.uniform(-0.010, 0.010)
        chip = 0.022 if si in (2, 7, 10) else 0.012  # Subtle weathered stone corner bevel!

        # 3-station vertical chamfered block profile: buried skirt (-0.12) -> vertical wall -> crisp chamfered top cap
        z_bot = -0.12 - si * 0.002  # Stagger hidden buried base by 2mm so zero coplanar skirt caps
        z_prof = [
            (z_bot, r_i_s - 0.01, r_o_s + 0.01),
            ( 0.00, r_i_s,        r_o_s),
            (h_top - 0.032, r_i_s, r_o_s),
            (h_top, r_i_s + chip, r_o_s - chip),
        ]
        rings = []
        for zp, ri, ro in z_prof:
            ca0, sa0 = math.cos(a0), math.sin(a0)
            ca1, sa1 = math.cos(a1), math.sin(a1)
            cam, sam = math.cos(am), math.sin(am)
            # 6-point curved arc cross-section so circular ring reads silky & authentic!
            ring = [
                (ri * ca0, ri * sa0, zp),
                (ri * cam, ri * sam, zp),
                (ri * ca1, ri * sa1, zp),
                (ro * ca1, ro * sa1, zp),
                (ro * cam, ro * sam, zp),
                (ro * ca0, ro * sa0, zp),
            ]
            rings.append(ring)
        b.add_loft(rings, uv_rect=uv_stone, mat_idx=0, grime=0.90, cap_start=True, cap_end=True,
                   smooth=True, uv_mode="planar", bevel_w=0.0)

    # 2. Sculpted rich dark Manila soil mound (`Z = +0.08..+0.23m`, Col.R = 0.0 -> pure ManilaSoilDirt_V4!)
    add_sculpted_soil_mound_circular(
        b, r_outer=0.91, z_edge=0.095, z_peak=0.225, segs=24, rings=5, mat_idx=1,
        height_fn=lambda x, y, a, t: 0.016 * math.sin(a * 5.0 + t * 2.5) * t * (1.0 - t * 0.4),
        tile_m=1.8, edge_peel=0.0,
    )

    # 3. Exposed surface tree roots gripping into the dark soil inside the stone ring!
    add_exposed_surface_roots(b, n_roots=5, r_start=0.14, r_end=0.70, z_start=0.22, z_end=0.10, mat_idx=2, rng=rng, seed_off=0.2)

    # 4. Crisp grass/weed tufts around stone ring crevices + fallen leaf litter across soil mound!
    for gi in range(11):
        ga = 2.0 * math.pi * gi / 11.0 + rng.uniform(-0.18, 0.18)
        gr = rng.uniform(0.56, 0.80)
        gz = 0.10 + 0.11 * max(0.0, 1.0 - (gr / 0.90) ** 1.4)
        add_grass_tuft_crossed(b, gr * math.cos(ga), gr * math.sin(ga), gz,
                               width=rng.uniform(0.24, 0.36), height=rng.uniform(0.18, 0.29),
                               yaw=ga + 0.4, mat_idx=3, rng=rng)
    for li in range(10):
        la = 2.0 * math.pi * li / 10.0 + rng.uniform(-0.25, 0.25)
        lr = rng.uniform(0.32, 0.74)
        lz = 0.10 + 0.11 * max(0.0, 1.0 - (lr / 0.90) ** 1.4)
        add_fallen_leaf_patch(b, lr * math.cos(la), lr * math.sin(la), lz + li * 0.003,
                              size=rng.uniform(0.26, 0.36), yaw=rng.uniform(0, 6.28),
                              tilt_x=rng.uniform(-0.10, 0.10), tilt_y=rng.uniform(-0.10, 0.10), mat_idx=3)

    ob = b.to_object(
        "SM_Prop_TreePlanter_1896_StoneRing_V6",
        [mats["trim_1896"], mats["soil_piedra"], mats["microprops"], mats["foliage_v6"]],
    )
    finalize_v3_mesh(
        ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=True,
        custom_vcolor_fn=make_planter_vcolor_fn(soil_mat_idx=1, foliage_mat_idx=3, rim_r=0.92, outer_peel=0.0),
        keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0,
    )
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    ucx = add_ucx_cylinder("SM_Prop_TreePlanter_1896_StoneRing_V6", 1, 0.0, 0.0, 0.0, 0.18, 1.12, segs=12)
    fbx_path = os.path.join(V6_PROPS_DIR, "SM_Prop_TreePlanter_1896_StoneRing_V6.fbx")
    rep["fbx_kb"] = export_planter_fbx([ob, ucx], fbx_path, "SM_Prop_TreePlanter_1896_StoneRing_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


# ==============================================================================
# PLANTER #2: SM_Prop_TreePlanter_2026_ConcretePit_V6
# ==============================================================================
def build_2026_concrete_pit():
    reset_scene()
    mats = get_planter_materials()
    uvc = load_v3_uv_contract()
    uv_conc = band_rect(uvc["T_Trim_2026_Manila_V3"]["v_bands"]["concrete_rc"], pad=0.008)
    # Cast-iron dark ribbed metal strip on left half of neoprene_dark band in T_Trim_2026_Manila_V3!
    uv_iron = (0.02, 0.946, 0.46, 0.992)

    b = HeroMeshBuilder(tile_width=2.0)
    rng = random.Random(6202)

    # 1. 2.00 x 2.00m Metro Manila poured-concrete beveled curb frame (height +0.135m, buried skirt -0.12m!)
    # Built as 4 chamfered perimeter curb bars with subtle expansion control joint reveal & slight edge chips!
    hw = 1.00
    in_w = 0.85  # 15cm thick Manila sidewalk curb frame
    h_top = 0.135
    ch = 0.018

    def add_curb_beam(x0, x1, y0, y1, h_beam=h_top):
        # 3-station vertical chamfered concrete beam (skirt -0.12 -> base 0 -> chamfered top!)
        rings = [
            [(x0, y0, -0.12), (x1, y0, -0.12), (x1, y1, -0.12), (x0, y1, -0.12)],
            [(x0, y0,  0.00), (x1, y0,  0.00), (x1, y1,  0.00), (x0, y1,  0.00)],
            [(x0, y0, h_beam - ch), (x1, y0, h_beam - ch), (x1, y1, h_beam - ch), (x0, y1, h_beam - ch)],
            [(x0 + ch, y0 + ch, h_beam), (x1 - ch, y0 + ch, h_beam),
             (x1 - ch, y1 - ch, h_beam), (x0 + ch, y1 - ch, h_beam)],
        ]
        b.add_loft(rings, uv_rect=uv_conc, mat_idx=0, grime=0.85, cap_start=True, cap_end=True,
                   smooth=True, uv_mode="planar", bevel_w=0.0)

    # Split each side slightly at the midpoint with a 6mm recessed sidewalk expansion joint!
    # North & South beams (full X span -1.00..+1.00)
    add_curb_beam(-hw, -0.004,  in_w,  hw, h_top)
    add_curb_beam( 0.004,  hw,  in_w,  hw, h_top - 0.005)
    add_curb_beam(-hw, -0.004, -hw, -in_w, h_top - 0.004)
    add_curb_beam( 0.004,  hw, -hw, -in_w, h_top)
    # East & West beams (fit cleanly inside -in_w..+in_w with zero overlap!)
    add_curb_beam(-hw, -in_w, -in_w + 0.003, -0.004, h_top)
    add_curb_beam(-hw, -in_w,  0.004,  in_w - 0.003, h_top - 0.004)
    add_curb_beam( in_w,  hw, -in_w + 0.003, -0.004, h_top - 0.005)
    add_curb_beam( in_w,  hw,  0.004,  in_w - 0.003, h_top)

    # 2. Four bolted cast-iron L-bracket corner guards protecting the concrete tree-pit corners!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # Two flush L-angle plates wrapping the outer corner (+4mm proud so zero z-fighting!)
            ox = sx * (hw + 0.004)
            oy = sy * (hw + 0.004)
            arm = 0.24
            # X-wing outer guard
            xa, xb = sorted([ox, sx * (hw - arm)])
            ya, yb = sorted([oy, sy * (hw - 0.022)])
            b.add_box(xa, xb, ya, yb, 0.015, h_top + 0.005, uv_rect=uv_iron, mat_idx=0, grime=0.6, bevel_w=0.0)
            # Y-wing outer guard
            xa2, xb2 = sorted([ox, sx * (hw - 0.022)])
            ya2, yb2 = sorted([sy * (hw - 0.024), sy * (hw - arm)])
            b.add_box(xa2, xb2, ya2, yb2, 0.015, h_top + 0.005, uv_rect=uv_iron, mat_idx=0, grime=0.6, bevel_w=0.0)
            # Top corner cap plate + 2 sculpted hex anchor bolt heads!
            tx0, tx1 = sorted([sx * (hw - 0.16), sx * (hw - 0.012)])
            ty0, ty1 = sorted([sy * (hw - 0.16), sy * (hw - 0.012)])
            b.add_box(tx0, tx1, ty0, ty1, h_top - 0.002, h_top + 0.008, uv_rect=uv_iron, mat_idx=0, grime=0.4, bevel_w=0.0)
            for bx_o, by_o in ((0.06, 0.12), (0.12, 0.06)):
                b.add_lathe(
                    [(0.0, h_top + 0.007), (0.014, h_top + 0.007), (0.012, h_top + 0.017), (0.0, h_top + 0.017)],
                    segs=6, center_xy=(sx * (hw - bx_o), sy * (hw - by_o)),
                    uv_rect=uv_iron, mat_idx=0, grime=0.2, smooth=False,
                )

    # 3. Recessed dark sculpted Manila soil bed (`Z = +0.025..+0.12m`!)
    add_sculpted_soil_bed_square(b, half_w=in_w + 0.02, z_edge=0.028, z_peak=0.120, grid_n=8, mat_idx=1, tile_m=1.8)

    # 4. Exposed roots pressing out across recessed soil bed!
    add_exposed_surface_roots(b, n_roots=5, r_start=0.14, r_end=0.64, z_start=0.125, z_end=0.032, mat_idx=2, rng=rng, seed_off=0.55)

    # 5. Authentic Metro Manila sidewalk weeds/grass in the 4 pit corners & root pockets + fallen leaf litter!
    weed_spots = [
        (-0.68, -0.66), (-0.72,  0.64), ( 0.66,  0.68), ( 0.70, -0.65),
        (-0.74,  0.04), ( 0.74, -0.06), ( 0.05,  0.74), (-0.08, -0.73),
        (-0.46, -0.38), ( 0.44,  0.42), (-0.42,  0.46), ( 0.48, -0.36),
    ]
    for wx, wy in weed_spots:
        r_f = min(1.0, math.hypot(wx, wy) / 0.90)
        wz = 0.032 + 0.082 * max(0.0, 1.0 - r_f * r_f)
        add_grass_tuft_crossed(b, wx, wy, wz, width=rng.uniform(0.22, 0.34), height=rng.uniform(0.16, 0.27),
                               yaw=rng.uniform(0, 6.28), mat_idx=3, rng=rng)
    for li in range(10):
        lx = rng.uniform(-0.68, 0.68)
        ly = rng.uniform(-0.68, 0.68)
        if math.hypot(lx, ly) < 0.22:
            lx += 0.32
        r_f = min(1.0, math.hypot(lx, ly) / 0.90)
        lz = 0.032 + 0.082 * max(0.0, 1.0 - r_f * r_f)
        add_fallen_leaf_patch(b, lx, ly, lz, size=rng.uniform(0.26, 0.38), yaw=rng.uniform(0, 6.28),
                              tilt_x=rng.uniform(-0.08, 0.08), tilt_y=rng.uniform(-0.08, 0.08), mat_idx=3)

    ob = b.to_object(
        "SM_Prop_TreePlanter_2026_ConcretePit_V6",
        [mats["trim_2026"], mats["soil_piedra"], mats["microprops"], mats["foliage_v6"]],
    )
    finalize_v3_mesh(
        ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=True,
        custom_vcolor_fn=make_planter_vcolor_fn(soil_mat_idx=1, foliage_mat_idx=3, rim_r=0.95, outer_peel=0.0),
        keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0,
    )
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    ucx = add_ucx_box("SM_Prop_TreePlanter_2026_ConcretePit_V6", 1, -hw, hw, -hw, hw, 0.0, h_top)
    fbx_path = os.path.join(V6_PROPS_DIR, "SM_Prop_TreePlanter_2026_ConcretePit_V6.fbx")
    rep["fbx_kb"] = export_planter_fbx([ob, ucx], fbx_path, "SM_Prop_TreePlanter_2026_ConcretePit_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


# ==============================================================================
# PLANTER #3: SM_Prop_TreeSoilPatch_Organic_V6
# ==============================================================================
def build_organic_soil_patch():
    reset_scene()
    mats = get_planter_materials()
    uvc = load_v3_uv_contract()
    uv_stone = band_rect(uvc["T_Trim_1896_Colonial_V3"]["v_bands"]["stone"], pad=0.008)

    b = HeroMeshBuilder(tile_width=2.4)
    rng = random.Random(6203)

    # 1. Irregular sculpted organic dark-soil earth mound (`diameter ~2.65m`, feathered rim to `Z = -0.045m`!)
    def ir_rad(a, t):
        # Smooth organic kidney/lobed shoreline shape (zero artificial perfect circle!)
        return 1.0 + (0.14 * math.sin(a * 3.0 + 0.5) + 0.08 * math.cos(a * 5.0 - 0.8)) * (t ** 0.7)

    def ir_h(x, y, a, t):
        return 0.022 * math.sin(a * 4.0 + t * 3.0) * math.sin(t * math.pi)

    add_sculpted_soil_mound_circular(
        b, r_outer=1.32, z_edge=-0.045, z_peak=0.205, segs=28, rings=6, mat_idx=0,
        radial_fn=ir_rad, height_fn=ir_h, tile_m=2.0, edge_peel=0.22,
    )

    # 2. Six sweeping gnarled surface roots anchoring the tree base into the organic soil mound!
    add_exposed_surface_roots(b, n_roots=6, r_start=0.14, r_end=0.96, z_start=0.21, z_end=0.005, mat_idx=1, rng=rng, seed_off=0.35)

    # 3. Four half-buried weathered adobe/cobble edging stones tucked organically around the dirt rim!
    stone_angles = [0.42, 1.85, 3.60, 5.10]
    for sa_i, sa in enumerate(stone_angles):
        sr = 1.02 + rng.uniform(-0.08, 0.08)
        sx, sy = sr * math.cos(sa), sr * math.sin(sa)
        sw = rng.uniform(0.24, 0.34)
        sd = rng.uniform(0.16, 0.22)
        sh = rng.uniform(0.08, 0.13)
        b.add_box(
            sx - sw * 0.5, sx + sw * 0.5, sy - sd * 0.5, sy + sd * 0.5, -0.04, sh,
            uv_rect=uv_stone, mat_idx=3, grime=0.95,
            rot_euler=Euler((rng.uniform(-0.10, 0.10), rng.uniform(-0.10, 0.10), sa + 1.57), "XYZ"),
            pivot=(sx, sy, 0.02), bevel_w=0.0,
        )

    # 4. Lush grass/weed tufts & dense fallen leaf litter scattered organically around the earth mound!
    for gi in range(14):
        ga = 2.0 * math.pi * gi / 14.0 + rng.uniform(-0.16, 0.16)
        gr = rng.uniform(0.54, 1.06)
        t_r = min(1.0, gr / 1.30)
        gz = -0.02 + 0.21 * (math.cos(t_r * math.pi * 0.5) ** 1.15)
        add_grass_tuft_crossed(b, gr * math.cos(ga), gr * math.sin(ga), gz,
                               width=rng.uniform(0.26, 0.42), height=rng.uniform(0.20, 0.34),
                               yaw=ga + 0.5, mat_idx=2, rng=rng)
    for li in range(14):
        la = 2.0 * math.pi * li / 14.0 + rng.uniform(-0.22, 0.22)
        lr = rng.uniform(0.36, 1.08)
        t_r = min(1.0, lr / 1.30)
        lz = -0.015 + 0.21 * (math.cos(t_r * math.pi * 0.5) ** 1.15)
        add_fallen_leaf_patch(b, lr * math.cos(la), lr * math.sin(la), lz,
                              size=rng.uniform(0.30, 0.44), yaw=rng.uniform(0, 6.28),
                              tilt_x=rng.uniform(-0.12, 0.12), tilt_y=rng.uniform(-0.12, 0.12), mat_idx=2)

    ob = b.to_object(
        "SM_Prop_TreeSoilPatch_Organic_V6",
        [mats["soil_piedra"], mats["microprops"], mats["foliage_v6"], mats["trim_1896"]],
    )
    finalize_v3_mesh(
        ob, apply_bevel=False, tier="NONE", apply_weighted_normals=False, generate_lightmap_uv=True,
        custom_vcolor_fn=make_planter_vcolor_fn(soil_mat_idx=0, foliage_mat_idx=2, rim_r=1.32, outer_peel=0.22),
        keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0,
    )
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    fbx_path = os.path.join(V6_PROPS_DIR, "SM_Prop_TreeSoilPatch_Organic_V6.fbx")
    rep["fbx_kb"] = export_planter_fbx([ob], fbx_path, "SM_Prop_TreeSoilPatch_Organic_V6.blend")
    rep["fbx_path"] = fbx_path
    return rep


def main():
    os.makedirs(V6_PROPS_DIR, exist_ok=True)
    os.makedirs(V6_BLEND_DIR, exist_ok=True)
    results = [
        build_1896_stone_ring(),
        build_2026_concrete_pit(),
        build_organic_soil_patch(),
    ]
    out_json = os.path.join(V6_ROOT, "report_v6_tree_planters.json")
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

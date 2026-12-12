r"""
BRANCH V7 Surgical Lore & CODM Buy-Phase Update (#273) — 3 Brand-New Stylized VALORANT Lore FBXs!
  1. Props_V3/SM_Weapon_Splitter_GuavaBranch_V7.fbx     (700-1,000 tris, L=0.380m, grip pivot (0,0,0), whittled guava stake + rift vein!)
  2. Props_V3/SM_BridgeArea_AncestralSeal_V7.fbx        (1,200-1,800 tris, Ø=4.60m, max H <= 0.022m flat walkable, planar_uv2=True!)
  3. Props_V3/SM_Foliage_BridgeRiftBerryBush_V7.fbx     (500-800 tris, Ø~1.10m, H~0.62m, spherical-normal small-leaf shrub + rift berries!)

Strict Guardrails:
  - DO NOT touch ANY existing FBXs!
  - +0.00 MB extra texture VRAM (reuses existing V3/V6 textures + #273 zero-texture lore materials)!
  - Strict #222 Riot VALORANT stylized painterly craft, 1:1:1 uniform scale, Blender (-Y fwd, Z up) -> Unity (+Z fwd, +Y up)!
  - Runs in ONE lean headless Blender 5.3.1 pass (`--background --threads 2 --python-exit-code 1`) + 3-panel CPU Cycles QA!
"""

import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

SCRIPTS_V3_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_V3_DIR)

from v3_hero_common import (  # noqa: E402
    HeroMeshBuilder,
    PROPS_V3_DIR,
    apply_spherical_normals_data_transfer,
    audit_buried_ao_and_geometry,
    band_rect,
    export_fbx_v3,
    finalize_v3_mesh,
    get_standard_v3_materials,
    load_v3_uv_contract,
    reset_scene,
)

# Verified zero-bleed sub-rects on T_BRANCH_MicroProps_V3_BC.png & T_Foliage_ManilaSmallLeaves_V6_BC.png
UV_MP_GUAVA_WOOD   = (0.020, 0.828, 0.228, 0.926)   # peeled dried guava bark (rotate UV0 90deg for longitudinal grain!)
UV_MP_WHITTLED     = (0.775, 0.820, 0.960, 0.960)   # pale whittled heartwood / warm hemp fiber
UV_MP_HEMP_TWINE   = (0.768, 0.768, 0.982, 0.982)   # braided hemp / abaca grip twine
UV_MP_DARK_KNOT    = (0.518, 0.142, 0.732, 0.236)   # dark pruned bark knot / aged wood
UV_FOL_SHRUB       = (0.510, 0.510, 0.990, 0.990)   # Q2 lush dark-emerald small-leaf shrub sprig
UV_FOL_GRASS       = (0.506, 0.008, 0.742, 0.232)   # Q4 crisp tropical undergrowth tuft

OUT_PANEL_DIR = os.path.join(SCRIPTS_V3_DIR, "_v7_lore_qa_panels")
os.makedirs(OUT_PANEL_DIR, exist_ok=True)


def _tb1896(uvc):
    return {k: band_rect(v) for k, v in uvc["T_Trim_1896_Colonial_V3"]["v_bands"].items()}


def get_v7_lore_materials():
    """Return exact #273 zero-texture lore preview materials (matching @aa-shader-specialist names 1:1!)."""
    mats = get_standard_v3_materials()

    # 1. M_BRANCH_BridgeRiftSeal_V7 — pulsing icy-cyan (#4CE2FF) core -> indigo-violet (#7D6BFF) reality-rift seal glow
    m_rift = bpy.data.materials.get("M_BRANCH_BridgeRiftSeal_V7")
    if m_rift is None:
        m_rift = bpy.data.materials.new("M_BRANCH_BridgeRiftSeal_V7")
        nt = m_rift.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.22, 0.82, 1.00, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.22
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.24, 0.80, 1.00, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 1.65  # AgX-safe vibrant icy cyan (no white blowout!)
    mats["bridge_rift_seal_v7"] = m_rift

    # 2. M_BRANCH_RiftBerry_Emissive_V7 — deep stylized indigo-magenta (#70298F->#C23DD6) w/ cyan Fresnel rim (#57E6FF)
    m_berry = bpy.data.materials.get("M_BRANCH_RiftBerry_Emissive_V7")
    if m_berry is None:
        m_berry = bpy.data.materials.new("M_BRANCH_RiftBerry_Emissive_V7")
        nt = m_berry.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.34, 0.08, 0.72, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.20
        if "Emission Color" in bsdf.inputs:
            # Fresnel node in Cycles preview matching #276 SH_Env_RiftBerry_V7 (violet core -> cyan rim!)
            lw = nt.nodes.new("ShaderNodeLayerWeight")
            lw.inputs["Blend"].default_value = 0.42
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.inputs[6].default_value = (0.46, 0.12, 0.86, 1.0)
            mix.inputs[7].default_value = (0.22, 0.88, 1.00, 1.0)
            nt.links.new(lw.outputs["Facing"], mix.inputs["Factor"])
            nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 0.95  # lush AgX-safe violet-cyan berries!
    mats["rift_berry_v7"] = m_berry

    return mats


def _set_planar_lightmap_uv2(ob, half_extent=2.35):
    """Write continuous top-down planar UVMap_Lightmap (`planar_uv2=True`, zero seam lines on flat floor seals!)."""
    me = ob.data
    lm = me.uv_layers.get("UVMap_Lightmap") or me.uv_layers.new(name="UVMap_Lightmap")
    inv_span = 1.0 / max(2.0 * half_extent, 1e-4)
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u = 0.04 + 0.92 * max(0.0, min(1.0, (float(co.x) + half_extent) * inv_span))
            v = 0.04 + 0.92 * max(0.0, min(1.0, (float(co.y) + half_extent) * inv_span))
            lm.data[li].uv = (u, v)
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True


# =============================================================================
# 1. Props_V3/SM_Weapon_Splitter_GuavaBranch_V7.fbx (700-1,000 tris, L=0.380m!)
#    Synced 1:1 with @gameplay-hud-v6 (#275):
#      - Grip pivot (0,0,0), Unity +Y up (Blender +Z), Unity +Z fwd (Blender -Y), Unity +X right (Blender -X)
#      - Unity Y_u in [-0.140, +0.240] (L=0.380m), X_u in [-0.036, +0.032], Z_u in [-0.026, +0.030]
#      - Slots: [0] M_BRANCH_MicroProps_V3, [1] M_BRANCH_BridgeRiftSeal_V7
# =============================================================================
def build_weapon_splitter_guava_branch_v7(uvc):
    reset_scene()
    mats = get_v7_lore_materials()
    m_micro = mats["microprops"]
    m_rift = mats["bridge_rift_seal_v7"]

    b = HeroMeshBuilder()

    # 1. GNARLED PEELED DRIED GUAVA (BAYABAS) SHAFT (Z_b = -0.140 .. +0.148m)
    # Natural subtle branch bow (<= 6mm) + pommel swell + ergonomic grip waist @ Z=0 + upper knot collar
    shaft_stations = [
        # (cx_b, cy_b, cz_b, rx, ry)
        ( 0.002,  0.004, -0.140, 0.0085, 0.0090),  # rounded gnarled butt cap
        ( 0.003,  0.004, -0.130, 0.0175, 0.0185),  # flared natural branch pommel
        ( 0.002,  0.003, -0.095, 0.0158, 0.0165),  # lower knot swell
        ( 0.001,  0.001, -0.062, 0.0145, 0.0150),  # grip bottom taper
        ( 0.000,  0.000,  0.000, 0.0140, 0.0146),  # EXACT grip center pivot (0,0,0)!
        (-0.001, -0.001,  0.062, 0.0155, 0.0158),  # upper grip guard swell
        ( 0.002, -0.003,  0.108, 0.0182, 0.0174),  # gnarled upper branch knot shoulder
        ( 0.001, -0.002,  0.146, 0.0168, 0.0156),  # start of whittled chisel facets
    ]
    shaft_rings = []
    for cx, cy, cz, rx, ry in shaft_stations:
        ring = []
        for k in range(8):
            a = 2.0 * math.pi * k / 8.0
            gnarl = 1.0 + 0.055 * math.cos(3.0 * a + cz * 24.0)
            ring.append((cx + rx * gnarl * math.cos(a), cy + ry * gnarl * math.sin(a), cz))
        shaft_rings.append(ring)
    b.add_loft(shaft_rings, UV_MP_GUAVA_WOOD, mat_idx=0, grime=0.0, smooth=True, bevel_w=0.0)

    # 2. WHITTLED 4-FACET CHISEL-SHARP GUAVA HEARTWOOD TIP (Z_b = +0.138 .. +0.240m EXACT!)
    # Transitions cleanly from gnarled bark collar to razor-sharp hand-whittled stake point at (0, 0, +0.240)!
    tip_stations = [
        ( 0.001, -0.002, 0.138, 0.0164, 0.0152),
        ( 0.001, -0.001, 0.168, 0.0142, 0.0112),
        ( 0.000, -0.001, 0.204, 0.0092, 0.0062),
        ( 0.000,  0.000, 0.232, 0.0032, 0.0022),
        ( 0.000,  0.000, 0.240, 0.0006, 0.0005),  # crisp chisel apex @ exact Z_b = +0.240m!
    ]
    tip_rings = []
    for cx, cy, cz, rx, ry in tip_stations:
        # 8-pt beveled diamond chisel cross-section (flat crisp knife-carved facets!)
        ring = [
            (cx + rx,         cy,         cz),
            (cx + rx * 0.56,  cy + ry * 0.64, cz),
            (cx,              cy + ry,    cz),
            (cx - rx * 0.56,  cy + ry * 0.64, cz),
            (cx - rx,         cy,         cz),
            (cx - rx * 0.56,  cy - ry * 0.64, cz),
            (cx,              cy - ry,    cz),
            (cx + rx * 0.56,  cy - ry * 0.64, cz),
        ]
        tip_rings.append(ring)
    b.add_loft(tip_rings, UV_MP_WHITTLED, mat_idx=0, grime=0.0, smooth=False, bevel_w=0.0)

    # 3. TWO ICONIC PRUNED BAYABAS TWIG NUBS (unmistakable dried guava branch silhouette!)
    # Upper left-forward twig stub: Unity (-0.022, +0.115, +0.016) -> Blender (+0.022, -0.016, +0.115)
    b.add_tube([(0.008, -0.005, 0.098), (0.019, -0.012, 0.109), (0.029, -0.018, 0.122)],
               radius=0.0062, segs=6, uv_rect=UV_MP_GUAVA_WOOD, mat_idx=0, grime=0.0, smooth=True,
               radius_fn=lambda t: 0.0074 * (1.0 - 0.34 * t))
    # Dark cut-end bark cap on pruned twig tip
    b.add_tube([(0.026, -0.016, 0.119), (0.030, -0.019, 0.1235)], radius=0.0046, segs=6,
               uv_rect=UV_MP_DARK_KNOT, mat_idx=0, grime=0.0, smooth=False)
    # Lower right-rear knot nub: Unity (+0.018, -0.095, -0.008) -> Blender (-0.018, +0.008, -0.095)
    b.add_tube([(-0.008, 0.004, -0.102), (-0.019, 0.009, -0.093), (-0.024, 0.011, -0.088)],
               radius=0.0052, segs=6, uv_rect=UV_MP_DARK_KNOT, mat_idx=0, grime=0.0, smooth=True,
               radius_fn=lambda t: 0.0062 * (1.0 - 0.38 * t))

    # 4. HAND-WRAPPED BRAIDED HEMP / ABACA TWINE GRIP (Z_b = -0.060 .. +0.060m centered cleanly on (0,0,0)!)
    # 7 tight slightly slanted organic hemp coil wraps (r ~ 0.0172m -> fits hero palm cleanly!)
    for wi in range(7):
        zw = -0.056 + wi * 0.0186
        tilt_w = 0.0028 * (1.0 if wi % 2 == 0 else -0.8)
        wrap_pts = [
            (0.0156 * math.cos(2.0 * math.pi * k / 8.0),
             0.0162 * math.sin(2.0 * math.pi * k / 8.0),
             zw + tilt_w * math.cos(2.0 * math.pi * k / 8.0))
            for k in range(8)
        ]
        b.add_tube(wrap_pts, radius=0.0033, segs=4, uv_rect=UV_MP_HEMP_TWINE, mat_idx=0, closed_loop=True, grime=0.0)
    # Upper knot tie-off cord loop at top of grip wrap
    b.add_tube([(0.014, -0.006, 0.060), (0.004, -0.016, 0.072), (-0.012, -0.010, 0.066)],
               radius=0.0028, segs=4, uv_rect=UV_MP_HEMP_TWINE, mat_idx=0, grime=0.0)

    # 5. CARVED GLOWING CYAN RIFT VEIN EMBEDDED ALONG WHITTLED TIP (Slot 1: M_BRANCH_BridgeRiftSeal_V7, 0 zero-area UVs!)
    vein_profile = [
        # (z_b, x_jink, y_surf, half_w)
        (0.114,  0.0005, 0.0172, 0.0038),
        (0.140,  0.0012, 0.0150, 0.0042),
        (0.168, -0.0009, 0.0110, 0.0038),
        (0.198,  0.0008, 0.0064, 0.0028),
        (0.226,  0.0000, 0.0024, 0.0014),
    ]
    for sgn_y in (-1.0, 1.0):
        # Single-sided proud 3-column curved ribbon strip hugging chisel face (ZERO coplanar overlap, ZERO zero-area UV caps!)
        bm_rows = []
        v_vals = []
        for idx_v, (zv, xj, ys, hw) in enumerate(vein_profile):
            y_edge = sgn_y * (ys + 0.0004)
            y_core = sgn_y * (ys + 0.0018)
            pts_r = [
                (xj - hw, y_edge, zv),
                (xj,      y_core, zv),
                (xj + hw, y_edge, zv),
            ]
            bm_rows.append([b.bm.verts.new(p) for p in pts_r])
            v_vals.append(idx_v / float(len(vein_profile) - 1))
        u_cols = [0.0, 0.50, 1.0]
        vfaces = []
        for ri in range(len(bm_rows) - 1):
            ra, rb = bm_rows[ri], bm_rows[ri + 1]
            va, vb = v_vals[ri], v_vals[ri + 1]
            for j in range(2):
                quad = (ra[j], rb[j], rb[j + 1], ra[j + 1]) if sgn_y > 0 else (ra[j + 1], rb[j + 1], rb[j], ra[j])
                f = b.bm.faces.new(quad)
                vfaces.append(f)
                ua, ub = u_cols[j], u_cols[j + 1]
                uvs = [(ua, va), (ua, vb), (ub, vb), (ub, va)] if sgn_y > 0 else [(ub, va), (ub, vb), (ua, vb), (ua, va)]
                for l, uv in zip(f.loops, uvs):
                    l[b.uv_layer].uv = uv
        b._tag_faces(vfaces, mat_idx=1, grime=0.0, smooth=True)
        b._tag_bevel_edges(vfaces, weight=0.0)
    # Glowing hairline rift ring etched around the bark-to-whittle collar (`Z_b = +0.132m`)
    collar_pts = [
        (0.0178 * math.cos(2.0 * math.pi * k / 10.0),
         -0.001 + 0.0168 * math.sin(2.0 * math.pi * k / 10.0),
         0.132 + 0.003 * math.sin(4.0 * math.pi * k / 10.0))
        for k in range(10)
    ]
    b.add_tube(collar_pts, radius=0.0018, segs=4, uv_rect=(0.25, 0.0, 0.75, 1.0), mat_idx=1, closed_loop=True, grime=0.0)

    ob = b.to_object("SM_Weapon_Splitter_GuavaBranch_V7", [m_micro, m_rift])
    # Rotate UV0 90 deg on guava-wood faces so bark grain runs longitudinally along the branch (matches Slingshot 1:1!)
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
                     generate_lightmap_uv=True, keep_sharp_for_thin_blades=True, sharp_angle_deg=52.0)

    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    dx, dy, dz = rep["dims_xyz"]
    z0, z1 = rep["z_min_max"]
    assert 650 <= rep["tris"] <= 1050, f"Splitter tris {rep['tris']} outside 700-1,000 target!"
    assert abs(dz - 0.380) <= 0.008, f"Splitter length {dz} != 0.380m!"
    assert abs(z0 - (-0.140)) <= 0.006 and abs(z1 - 0.240) <= 0.006, f"Splitter Z range {rep['z_min_max']} off!"
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Weapon_Splitter_GuavaBranch_V7.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob], fbx_path, save_blend_name="SM_Weapon_Splitter_GuavaBranch_V7.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 2. Props_V3/SM_BridgeArea_AncestralSeal_V7.fbx (1,200-1,800 tris, Ø=4.60m, max H <= 0.022m!)
#    100% flat walkable inlaid floor centerpiece for Bridge A & Bridge B (ZERO UCX collider bump, planar_uv2=True!):
#      - 8 weathered asymmetric polygonal outer ancestral volcanic-stone ring plates (Z=0.000..0.014m)
#      - 4 cracked inner keystone seal plates flanking the central reality fissure (Z=0.000..0.017m)
#      - Recessed pulsing cyan-indigo hairline reality-rift fissure & forked cracks (Z=0.004..0.007m, 0 z-fighting!)
#      - 6 heavy hand-forged oxidized bronze/iron containment staples + domed rivets straddling the crack (Z <= 0.0218m!)
# =============================================================================
def build_bridge_area_ancestral_seal_v7(uvc):
    reset_scene()
    mats = get_v7_lore_materials()
    m_piedra = mats["tile_piedra"]
    m_trim18 = mats["trim_1896"]
    m_rift = mats["bridge_rift_seal_v7"]
    tb18 = _tb1896(uvc)

    b = HeroMeshBuilder(tile_width=2.0)

    def add_beveled_stone_slab(poly_xy, z_bot, z_top, bev_inset=0.032, mat_idx=0, uv_rect=(0, 0, 1, 1), world_tile=True):
        """Clean open-bottom beveled stone slab (ZERO hidden Z=0 back-face z-fighting against floor or neighbors!)."""
        cx = sum(p[0] for p in poly_xy) / len(poly_xy)
        cy = sum(p[1] for p in poly_xy) / len(poly_xy)
        r_bot = [(p[0], p[1], z_bot) for p in poly_xy]
        r_mid = [(p[0], p[1], z_top - 0.0045) for p in poly_xy]
        r_top = []
        for (px, py) in poly_xy:
            vx, vy = cx - px, cy - py
            ln = max(math.hypot(vx, vy), 1e-4)
            step = min(bev_inset, ln * 0.25)
            r_top.append((px + vx / ln * step, py + vy / ln * step, z_top))
        return b.add_loft([r_bot, r_mid, r_top], uv_rect, mat_idx=mat_idx, peel=0.28, grime=0.65,
                          cap_start=False, cap_end=True, smooth=False, world_tile=world_tile, tile_scale=1.9, bevel_w=0.0)

    # 1. EIGHT ASYMMETRIC WEATHERED OUTER ANCESTRAL STONE CONTAINMENT SLABS + NON-OVERLAPPING CARVED RIM BORDER (0 z-fighting!)
    n_outer = 8
    for i in range(n_outer):
        a0 = 2.0 * math.pi * i / n_outer + 0.024
        a1 = 2.0 * math.pi * (i + 1) / n_outer - 0.024
        am = 0.5 * (a0 + a1)
        r_in0 = 1.66 + 0.035 * math.sin(i * 2.1)
        r_in1 = 1.66 + 0.035 * math.cos(i * 1.7)
        r_ot0 = 2.28 + 0.02 * math.cos(i * 2.5)
        r_ot1 = 2.28 + 0.02 * math.sin(i * 2.3)
        r_otm = 2.300 if (i in (0, 2, 4, 6)) else 2.265
        # Main stone slab stops cleanly at r_ot - 0.145 so perimeter trim border sits adjacent with ZERO vertical overlap!
        slab_xy = [
            (r_in0 * math.cos(a0), r_in0 * math.sin(a0)),
            ((r_ot0 - 0.145) * math.cos(a0), (r_ot0 - 0.145) * math.sin(a0)),
            ((r_otm - 0.145) * math.cos(am), (r_otm - 0.145) * math.sin(am)),
            ((r_ot1 - 0.145) * math.cos(a1), (r_ot1 - 0.145) * math.sin(a1)),
            (r_in1 * math.cos(a1), r_in1 * math.sin(a1)),
            (0.5 * (r_in0 + r_in1) * math.cos(am), 0.5 * (r_in0 + r_in1) * math.sin(am)),
        ]
        z_t = 0.0135 + 0.0010 * math.sin(i * 2.7)
        add_beveled_stone_slab(slab_xy, 0.000, z_t, bev_inset=0.036, mat_idx=0)
        # Adjacent carved colonial stone coping trim strip accentuating outer perimeter (0 vertical overlap -> 0 z-fight!)
        trim_xy = [
            ((r_ot0 - 0.140) * math.cos(a0), (r_ot0 - 0.140) * math.sin(a0)),
            (r_ot0 * math.cos(a0), r_ot0 * math.sin(a0)),
            (r_otm * math.cos(am), r_otm * math.sin(am)),
            (r_ot1 * math.cos(a1), r_ot1 * math.sin(a1)),
            ((r_ot1 - 0.140) * math.cos(a1), (r_ot1 - 0.140) * math.sin(a1)),
            ((r_otm - 0.140) * math.cos(am), (r_otm - 0.140) * math.sin(am)),
        ]
        add_beveled_stone_slab(trim_xy, 0.000, z_t + 0.0032, bev_inset=0.022, mat_idx=1,
                               uv_rect=tb18["moldura_zocalo"], world_tile=False)

    # 2. FOUR CRACKED INNER ANCESTRAL SEAL KEYSTONE PLATES (R = 0.28 .. 1.54m, Z = 0.000..0.0165m!)
    crack_angles = [0.18, 1.72, 3.36, 4.84]
    for i in range(4):
        a0 = crack_angles[i] + 0.055
        a1 = (crack_angles[(i + 1) % 4] + (2.0 * math.pi if i == 3 else 0.0)) - 0.055
        am1 = a0 + (a1 - a0) * 0.33
        am2 = a0 + (a1 - a0) * 0.67
        r_in = 0.28 + 0.035 * math.sin(i * 1.9)
        r_ot = 1.54 + 0.025 * math.cos(i * 2.3)
        inner_xy = [
            (r_in * math.cos(a0),  r_in * math.sin(a0)),
            (r_ot * math.cos(a0),  r_ot * math.sin(a0)),
            ((r_ot + 0.025) * math.cos(am1), (r_ot + 0.025) * math.sin(am1)),
            ((r_ot + 0.020) * math.cos(am2), (r_ot + 0.020) * math.sin(am2)),
            (r_ot * math.cos(a1),  r_ot * math.sin(a1)),
            (r_in * math.cos(a1),  r_in * math.sin(a1)),
            ((r_in - 0.025) * math.cos(0.5 * (a0 + a1)), (r_in - 0.025) * math.sin(0.5 * (a0 + a1))),
        ]
        z_ti = 0.0158 + 0.0008 * (1.0 if i % 2 == 0 else -1.0)
        add_beveled_stone_slab(inner_xy, 0.000, z_ti, bev_inset=0.045, mat_idx=0)

    # 3. REFINED PULSING HAIRLINE REALITY-RIFT CRACK WEB (Slot 2: M_BRANCH_BridgeRiftSeal_V7, 0 z-fighting & 0 zero-area UVs!)
    def add_rift_ribbon(path_xy, widths, z_edge=0.0045, z_crown=0.0080):
        """Single-sided 3-column domed hairline rift ribbon: U=0.0 (left), U=0.5 (center cyan core), U=1.0 (right), V=0..1 along length!"""
        n = len(path_xy)
        pts = [Vector((p[0], p[1], 0.0)) for p in path_xy]
        bm_rows = []
        v_vals = []
        for k, (p, w) in enumerate(zip(pts, widths)):
            tan = (pts[1] - pts[0]) if k == 0 else ((pts[-1] - pts[-2]) if k == n - 1 else (pts[k + 1] - pts[k - 1]))
            tan = tan.normalized() if tan.length > 1e-5 else Vector((1.0, 0.0, 0.0))
            nrm = Vector((-tan.y, tan.x, 0.0))
            hw = w * 0.5
            pts_r = [
                (p.x - nrm.x * hw, p.y - nrm.y * hw, z_edge),
                (p.x, p.y, z_crown),
                (p.x + nrm.x * hw, p.y + nrm.y * hw, z_edge),
            ]
            bm_rows.append([b.bm.verts.new(pt) for pt in pts_r])
            v_vals.append(k / float(n - 1))
        u_cols = [0.0, 0.50, 1.0]
        rfaces = []
        for ri in range(len(bm_rows) - 1):
            ra, rb = bm_rows[ri], bm_rows[ri + 1]
            va, vb = v_vals[ri], v_vals[ri + 1]
            for j in range(2):
                f = b.bm.faces.new((ra[j], ra[j + 1], rb[j + 1], rb[j]))
                f.normal_update()
                if f.normal.z < 0.0:
                    f.normal_flip()
                rfaces.append(f)
                ua, ub = u_cols[j], u_cols[j + 1]
                for l, uv in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                    l[b.uv_layer].uv = uv
        b._tag_faces(rfaces, mat_idx=2, grime=0.0, smooth=True)
        b._tag_bevel_edges(rfaces, weight=0.0)
        return rfaces

    # Refined central fractured reality-rift core star (`R ~ 0.24m`, single-sided open bottom -> 0 z-fighting!)
    core_ring_out = []
    v_center = b.bm.verts.new((0.0, 0.0, 0.0092))
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        rr = 0.24 * (0.82 + 0.22 * math.cos(4.0 * a - 0.5))
        core_ring_out.append(b.bm.verts.new((rr * math.cos(a), rr * math.sin(a), 0.0052)))
    c_faces = []
    for k in range(12):
        kn = (k + 1) % 12
        f = b.bm.faces.new((v_center, core_ring_out[k], core_ring_out[kn]))
        f.normal_update()
        if f.normal.z < 0.0:
            f.normal_flip()
        c_faces.append(f)
        for l in f.loops:
            p = l.vert.co
            l[b.uv_layer].uv = (0.5 + p.x / 0.56, 0.5 + p.y / 0.56)
    b._tag_faces(c_faces, mat_idx=2, grime=0.0, smooth=True)
    b._tag_bevel_edges(c_faces, weight=0.0)

    # 4 refined jagged hairline reality cracks snaking cleanly through gaps between inner seal plates -> outer ring!
    for ci, ca in enumerate(crack_angles):
        ca_c, ca_s = math.cos(ca), math.sin(ca)
        nx, ny = -ca_s, ca_c
        r_end = 1.94 if ci in (0, 2) else 1.66
        path = []
        ws = []
        for step in range(7):
            t = step / 6.0
            r_cur = 0.22 + (r_end - 0.22) * t
            jink = 0.020 * math.sin(step * 2.4 + ci * 1.3) * math.sin(math.pi * t)
            path.append((ca_c * r_cur + nx * jink, ca_s * r_cur + ny * jink))
            ws.append(0.068 * (1.0 - 0.62 * t))
        add_rift_ribbon(path, ws, z_edge=0.0046, z_crown=0.0080)

    # Subtle hairline curved ring-cracks pulsing dimly between inner keystone plates & outer ring (`R = 1.60m`)!
    for arc_i, (a_start, a_end) in enumerate(((0.38, 1.52), (3.58, 4.62))):
        arc_path = []
        arc_w = []
        for step in range(9):
            t = step / 8.0
            a_cur = a_start + (a_end - a_start) * t
            r_cur = 1.60 + 0.015 * math.sin(step * 2.1 + arc_i)
            arc_path.append((r_cur * math.cos(a_cur), r_cur * math.sin(a_cur)))
            arc_w.append(0.036 * (0.45 + 0.55 * math.sin(math.pi * t)))
        add_rift_ribbon(arc_path, arc_w, z_edge=0.0042, z_crown=0.0072)

    # 4. HEAVY HAND-FORGED OXIDIZED IRON & BRONZE CONTAINMENT STAPLES + RIVETS (open-bottom -> 0 z-fighting, Z <= 0.0218m!)
    def add_open_bottom_cap_bar(cx, cy, hx, hy, z0, z1, rot_e, uv_r):
        rm = rot_e.to_matrix()
        pv = Vector((cx, cy, z0))
        base_xy = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
        r0 = [tuple(pv + rm @ Vector((x, y, 0.0))) for (x, y) in base_xy]
        r1 = [tuple(pv + rm @ Vector((x * 0.94, y * 0.90, z1 - z0))) for (x, y) in base_xy]
        return b.add_loft([r0, r1], uv_r, mat_idx=1, grime=0.65, cap_start=False, cap_end=True, smooth=False, bevel_w=0.0)

    staple_specs = [
        (crack_angles[0], 0.72, 0.44, 0.084,  2.5),
        (crack_angles[0], 1.32, 0.48, 0.088, -1.8),
        (crack_angles[1], 0.96, 0.46, 0.082,  1.6),
        (crack_angles[2], 0.78, 0.46, 0.086, -2.4),
        (crack_angles[2], 1.36, 0.50, 0.090,  2.0),
        (crack_angles[3], 1.02, 0.46, 0.082, -1.5),
    ]
    for ang, r_mid, blen, bw, yaw_j in staple_specs:
        sx, sy = r_mid * math.cos(ang), r_mid * math.sin(ang)
        rot_s = Euler((0.0, 0.0, ang + math.pi * 0.5 + math.radians(yaw_j)), "XYZ")
        piv_s = (sx, sy, 0.018)
        # Forged iron clamp bridge bar cleanly ABOVE stone top (`Z = 0.0155 .. 0.0210m`, open-bottom -> ZERO z-fighting!)
        add_open_bottom_cap_bar(sx, sy, blen * 0.5, bw * 0.5, 0.0150, 0.0210, rot_s, tb18["iron_alulod"])
        rm_s = rot_s.to_matrix()
        for end_sgn in (-1.0, 1.0):
            p_end = Vector(piv_s) + rm_s @ Vector((end_sgn * (blen * 0.44), 0.0, 0.0))
            add_open_bottom_cap_bar(p_end.x, p_end.y, 0.064, 0.064, 0.0148, 0.0196, rot_s, tb18["brass_bevel"])
            b.add_lathe([(0.026, 0.0196), (0.022, 0.0214), (0.0, 0.0218)],
                        segs=6, center_xy=(p_end.x, p_end.y), uv_rect=tb18["brass_bevel"], mat_idx=1, smooth=True)

    # 4 low outer perimeter oxidized-bronze cramps pinning outer ring slabs (`Z = 0.0130..0.0188m`, open-bottom -> 0 z-fight!)
    for oi in (0, 2, 4, 6):
        oa = 2.0 * math.pi * (oi + 1) / n_outer
        ox, oy = 1.94 * math.cos(oa), 1.94 * math.sin(oa)
        rot_o = Euler((0.0, 0.0, oa + math.pi * 0.5), "XYZ")
        add_open_bottom_cap_bar(ox, oy, 0.17, 0.044, 0.0128, 0.0188, rot_o, tb18["iron_alulod"])

    ob = b.to_object("SM_BridgeArea_AncestralSeal_V7", [m_piedra, m_trim18, m_rift])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True,
                     generate_lightmap_uv=False, keep_sharp_for_thin_blades=True, sharp_angle_deg=48.0)
    _set_planar_lightmap_uv2(ob, half_extent=2.36)

    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    dx, dy, dz = rep["dims_xyz"]
    z0, z1 = rep["z_min_max"]
    assert 1150 <= rep["tris"] <= 1850, f"AncestralSeal tris {rep['tris']} outside 1,200-1,800 target!"
    assert 4.42 <= dx <= 4.72 and 4.42 <= dy <= 4.72, f"AncestralSeal diameter {dx}x{dy} != ~4.60m!"
    assert z1 <= 0.02205, f"AncestralSeal max height {z1} > 0.022m flat walkable cap!"
    assert z0 >= -0.002, f"AncestralSeal z_min {z0} < 0!"
    # ZERO UCX collider exported so Unity keeps Bridge A/B floor collider 100% smooth & flat for Slide-Jump!
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_BridgeArea_AncestralSeal_V7.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob], fbx_path, save_blend_name="SM_BridgeArea_AncestralSeal_V7.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 3. Props_V3/SM_Foliage_BridgeRiftBerryBush_V7.fbx (500-800 tris, Ø~1.10m, H~0.62m!)
#    Stylized VALORANT odd rift-touched berry bush at Bridge A & B:
#      - Grounded organic dark-soil base collar (M_BRANCH_TreePlanterSoil_V6, Z=-0.02..0.11m)
#      - Dense curved small-leaf emerald shrub crown (M_BRANCH_Foliage_SmallLeaf_V6) w/ Spherical Custom Normals!
#      - Sculpted clusters of luminous cyan-indigo rift berries (M_BRANCH_RiftBerry_Emissive_V7)!
# =============================================================================
def build_foliage_bridge_rift_berry_bush_v7(uvc):
    reset_scene()
    mats = get_v7_lore_materials()
    m_soil = mats["tree_planter_soil_v6"]
    m_fol = mats["foliage_smallleaf_v6"]
    m_berry = mats["rift_berry_v7"]

    # Build solid base (soil collar + woody basal stems + sculpted rift berry clusters) separately from foliage cards
    # so we can transfer pure Blender 5.3 Data Transfer Spherical Normals strictly onto the leaf-sprig crown!
    b_solid = HeroMeshBuilder(tile_width=1.4)

    # 1. GROUNDED ORGANIC DARK-SOIL BASE COLLAR (tucked neatly R ~ 0.36m under lower leaf skirt -> organic ground contact!)
    soil_prof = [
        (0.00, -0.020),
        (0.37, -0.020),
        (0.34,  0.025),
        (0.24,  0.068),
        (0.11,  0.088),
        (0.00,  0.095),
    ]
    b_solid.add_lathe(
        soil_prof, segs=10, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
        mat_idx=0, grime=0.6, smooth=True, world_tile=True, tile_scale=1.2,
        radial_mod_fn=lambda a, r, h: 0.90 + 0.13 * math.cos(3.0 * a + 0.5) + 0.07 * math.sin(2.0 * a),
    )

    # 4 short gnarled dark woody basal stems anchoring the shrub crown solidly into the earth mound!
    stem_specs = [
        ((0.00, 0.00, 0.04), ( 0.14,  0.10, 0.24), ( 0.26,  0.18, 0.38)),
        ((0.00, 0.00, 0.04), (-0.15,  0.09, 0.23), (-0.28,  0.16, 0.36)),
        ((0.00, 0.00, 0.04), ( 0.08, -0.15, 0.22), ( 0.16, -0.28, 0.35)),
        ((0.00, 0.00, 0.04), (-0.10, -0.13, 0.25), (-0.18, -0.24, 0.42)),
    ]
    for pts in stem_specs:
        b_solid.add_tube(pts, radius=0.020, segs=4, uv_rect=(0, 0, 1, 1), mat_idx=0, grime=0.5,
                         radius_fn=lambda t: 0.024 * (1.0 - 0.55 * t))

    # 2. SCULPTED LUMINOUS CYAN-INDIGO RIFT BERRY CLUSTERS (Slot 2: M_BRANCH_RiftBerry_Emissive_V7!)
    # 7 asymmetric clusters (17 gem-like rounded low-poly berries, Ø 3.0-4.4cm — unmistakably readable from 8-12m!)
    berry_clusters = [
        # (cx, cy, cz, [(dx, dy, dz, r), ...])
        ( 0.36, -0.14, 0.34, [( 0.00,  0.00,  0.00, 0.021), ( 0.028,  0.020, -0.016, 0.017), (-0.018,  0.026,  0.018, 0.016)]),
        (-0.34, -0.18, 0.37, [( 0.00,  0.00,  0.00, 0.022), (-0.026, -0.018, -0.014, 0.017), ( 0.016, -0.024,  0.020, 0.015)]),
        ( 0.04, -0.39, 0.29, [( 0.00,  0.00,  0.00, 0.020), ( 0.026, -0.010,  0.016, 0.016)]),
        ( 0.28,  0.30, 0.36, [( 0.00,  0.00,  0.00, 0.021), ( 0.022,  0.024, -0.014, 0.016), (-0.020,  0.018,  0.022, 0.015)]),
        (-0.26,  0.32, 0.32, [( 0.00,  0.00,  0.00, 0.020), (-0.024,  0.018,  0.018, 0.016)]),
        ( 0.14,  0.06, 0.53, [( 0.00,  0.00,  0.00, 0.021), (-0.028,  0.014, -0.012, 0.016), ( 0.018, -0.022, -0.016, 0.015)]),
        (-0.16, -0.04, 0.50, [( 0.00,  0.00,  0.00, 0.020), ( 0.020,  0.022, -0.016, 0.016)]),
    ]
    for cx, cy, cz, offsets in berry_clusters:
        for dx, dy, dz, r_b in offsets:
            bx, by, bz = cx + dx, cy + dy, cz + dz
            # Stylized faceted gem-like 5-seg berry orb (clean VALORANT silhouette right inside 500-800 tri budget!)
            b_prof = [
                (0.0, bz - r_b * 0.92),
                (r_b * 0.96, bz - r_b * 0.25),
                (r_b * 0.92, bz + r_b * 0.42),
                (0.0, bz + r_b * 0.96),
            ]
            b_solid.add_lathe(b_prof, segs=5, center_xy=(bx, by), uv_rect=(0.1, 0.1, 0.9, 0.9),
                              mat_idx=2, grime=0.0, smooth=True)

    ob_solid = b_solid.to_object("__BushSolid", [m_soil, m_fol, m_berry])
    finalize_v3_mesh(ob_solid, apply_bevel=False, tier="NONE", apply_weighted_normals=False,
                     generate_lightmap_uv=False, keep_sharp_for_thin_blades=False, sharp_angle_deg=None)

    # 3. DENSE CURVED SMALL-LEAF EMERALD SHRUB CROWN (Slot 1: M_BRANCH_Foliage_SmallLeaf_V6 w/ Spherical Normals!)
    b_leaf = HeroMeshBuilder()

    def add_curved_sprig_card(base_xyz, yaw_rad, pitch_deg, width_m, height_m, arch_m, uv_r):
        """2-segment gently arched foliage sprig card (4 tris -> silky billowing silhouette, ZERO flat X-crosses!)."""
        bx, by, bz = base_xyz
        rot = Euler((math.radians(pitch_deg), 0.0, yaw_rad), "XYZ").to_matrix()
        piv = Vector((bx, by, bz))
        hw = width_m * 0.5
        # 3 rows (base, mid-arch, flared tip) x 2 cols -> 2 smooth quads (4 tris)
        r0 = [(-hw * 0.72, 0.0, 0.0), (hw * 0.72, 0.0, 0.0)]
        r1 = [(-hw * 1.06, -arch_m * 0.55, height_m * 0.52), (hw * 1.06, -arch_m * 0.55, height_m * 0.52)]
        r2 = [(-hw * 0.92, -arch_m, height_m), (hw * 0.92, -arch_m, height_m)]
        rows_w = [[piv + rot @ Vector(p) for p in r] for r in (r0, r1, r2)]
        u0, v0, u1, v1 = uv_r
        vs_row = [v0, 0.5 * (v0 + v1), v1]
        verts = [[b_leaf.bm.verts.new(tuple(p)) for p in rw] for rw in rows_w]
        for ri in range(2):
            f = b_leaf.bm.faces.new((verts[ri][0], verts[ri][1], verts[ri + 1][1], verts[ri + 1][0]))
            f.material_index = 1
            f[b_leaf.layer_tint] = 0.0
            f[b_leaf.layer_peel] = 0.0
            f[b_leaf.layer_grime] = 0.0
            f.smooth = True
            uvs = [(u0, vs_row[ri]), (u1, vs_row[ri]), (u1, vs_row[ri + 1]), (u0, vs_row[ri + 1])]
            for l, uv in zip(f.loops, uvs):
                l[b_leaf.uv_layer].uv = uv

    # Outer low skirt ring (8 overlapping arched emerald sprigs hugging soil collar -> Ø ~ 1.10m exact!)
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0 + 0.14 * math.sin(k * 2.1)
        r_b = 0.13 + 0.025 * math.cos(k * 1.7)
        add_curved_sprig_card(
            (r_b * math.cos(a), r_b * math.sin(a), 0.035),
            yaw_rad=a + math.pi * 0.5,
            pitch_deg=45.0 + 6.0 * math.sin(k * 2.3),
            width_m=0.45, height_m=0.40, arch_m=0.11,
            uv_r=(UV_FOL_SHRUB if k % 3 != 2 else UV_FOL_GRASS),
        )
    # Mid billowing crown ring (7 crossed angled small-leaf sprigs -> dense lush core!)
    for k in range(7):
        a = 2.0 * math.pi * k / 7.0 + 0.42
        r_b = 0.14 + 0.03 * math.sin(k * 2.5)
        add_curved_sprig_card(
            (r_b * math.cos(a), r_b * math.sin(a), 0.14),
            yaw_rad=a + math.pi * 0.5 + 0.35,
            pitch_deg=26.0 + 7.0 * math.cos(k * 1.9),
            width_m=0.48, height_m=0.46, arch_m=0.12,
            uv_r=UV_FOL_SHRUB,
        )
    # Asymmetric upper top tuft sprigs (4 sprigs hitting organic peak H ~ 0.62m!)
    for k, (ox, oy, oz, yaw_d, pit_d, hh) in enumerate((
        ( 0.05,  0.03, 0.22,  18.0, 14.0, 0.40),
        (-0.06, -0.02, 0.21, 112.0, 18.0, 0.39),
        ( 0.02, -0.07, 0.20, 208.0, 20.0, 0.37),
        (-0.04,  0.07, 0.21, 305.0, 16.0, 0.38),
    )):
        add_curved_sprig_card((ox, oy, oz), math.radians(yaw_d), pit_d, 0.44, hh, 0.08, UV_FOL_SHRUB)

    ob_leaf = b_leaf.to_object("__BushLeaves", [m_soil, m_fol, m_berry])
    finalize_v3_mesh(ob_leaf, apply_bevel=False, tier="NONE", apply_weighted_normals=False,
                     generate_lightmap_uv=False, keep_sharp_for_thin_blades=False, sharp_angle_deg=None)
    # Transfer silky Blender 5.3 Spherical Custom Split Normals strictly onto the foliage crown!
    apply_spherical_normals_data_transfer(ob_leaf, sphere_center=(0.0, 0.0, 0.32), sphere_radius=0.82, z_bias=0.16)

    # Join ob_leaf + ob_solid cleanly into final SM_Foliage_BridgeRiftBerryBush_V7 preserving custom spherical leaf normals!
    bpy.ops.object.select_all(action="DESELECT")
    ob_solid.select_set(True)
    ob_leaf.select_set(True)
    bpy.context.view_layer.objects.active = ob_leaf
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = "SM_Foliage_BridgeRiftBerryBush_V7"
    ob.data.name = "SM_Foliage_BridgeRiftBerryBush_V7"

    # Pack clean UVMap_Lightmap
    me = ob.data
    lm = me.uv_layers.get("UVMap_Lightmap") or me.uv_layers.new(name="UVMap_Lightmap")
    me.uv_layers.active = lm
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.lightmap_pack(PREF_CONTEXT="ALL_FACES", PREF_PACK_IN_ONE=False, PREF_MARGIN_DIV=0.25)
    bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True

    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    dx, dy, dz = rep["dims_xyz"]
    assert 480 <= rep["tris"] <= 820, f"RiftBerryBush tris {rep['tris']} outside 500-800 target!"
    assert 0.90 <= dx <= 1.28 and 0.90 <= dy <= 1.28, f"RiftBerryBush diameter {dx}x{dy} != ~1.10m!"
    assert 0.54 <= dz <= 0.70, f"RiftBerryBush height {dz} != ~0.62m!"
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Foliage_BridgeRiftBerryBush_V7.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob], fbx_path, save_blend_name="SM_Foliage_BridgeRiftBerryBush_V7.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 3-PANEL CPU CYCLES STUDIO VISUAL QA RENDERER (Re-imports exported FBXs 1:1!)
# =============================================================================
def setup_qa_scene(sky_col=(0.24, 0.28, 0.38, 1.0), sky_str=0.85, ground_z=0.0):
    reset_scene()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 18
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 10
    sc.render.resolution_x = 640
    sc.render.resolution_y = 540
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.05

    w = bpy.data.worlds.new("V7LoreQAWorld")
    sc.world = w
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = sky_col
        bg.inputs["Strength"].default_value = sky_str

    sun = bpy.data.lights.new("SunKey", type="SUN")
    sun.energy = 3.6
    sun.color = (1.0, 0.87, 0.72)
    sun.angle = math.radians(2.0)
    so = bpy.data.objects.new("SunKey", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(44), math.radians(16), math.radians(-36))

    fill = bpy.data.lights.new("SkyFill", type="SUN")
    fill.energy = 1.1
    fill.color = (0.64, 0.78, 1.0)
    fo = bpy.data.objects.new("SkyFill", fill)
    sc.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(62), 0.0, math.radians(144))

    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, ground_z - 0.003))
    gnd = bpy.context.active_object
    gm = bpy.data.materials.new("QA_MatteGround")
    bsdf = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.20, 0.19, 0.18, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    gnd.data.materials.append(gm)

    mats = get_v7_lore_materials()
    return sc, {m.name: m for m in mats.values()}


def import_fbx_placed(fbx_path, mat_by_name, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    kept = []
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type != "MESH" or o.name.startswith("UCX_"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.location = Vector(loc)
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        for idx, slot in enumerate(o.material_slots):
            if slot.material:
                base = slot.material.name.split(".")[0]
                if base in mat_by_name:
                    o.data.materials[idx] = mat_by_name[base]
        kept.append(o)
    return kept


def render_cam(sc, out_name, loc, target, lens=42.0):
    cd = bpy.data.cameras.new("QACam")
    co = bpy.data.objects.new("QACam", cd)
    sc.collection.objects.link(co)
    sc.camera = co
    co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    out_path = os.path.join(OUT_PANEL_DIR, out_name)
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


def render_v7_lore_qa():
    f_split = os.path.join(PROPS_V3_DIR, "SM_Weapon_Splitter_GuavaBranch_V7.fbx")
    f_seal  = os.path.join(PROPS_V3_DIR, "SM_BridgeArea_AncestralSeal_V7.fbx")
    f_bush  = os.path.join(PROPS_V3_DIR, "SM_Foliage_BridgeRiftBerryBush_V7.fbx")

    # PANEL 1: Dried Guava Branch Splitter (Dual-Angle Studio Close-Up: Upright Held 3/4 Front + Stabbed Tip-Down Pose!)
    sc, mm = setup_qa_scene(sky_col=(0.18, 0.22, 0.32, 1.0), sky_str=0.80, ground_z=-0.155)
    import_fbx_placed(f_split, mm, loc=(-0.115, 0.0, 0.0), rot_deg=(0, 0, -28))
    import_fbx_placed(f_split, mm, loc=( 0.115, 0.0, 0.095), rot_deg=(180, 0, 148))
    render_cam(sc, "p1_guava_splitter_v7.png", (0.0, -0.76, 0.11), (0.0, 0.0, 0.055), lens=48.0)

    # PANEL 2: Bridge Area Ancestral Covered Rift Seal (4.6m Ø, <= 0.022m Flat Walkable) w/ Stabbed Splitter in Rift Core!
    sc, mm = setup_qa_scene(sky_col=(0.30, 0.34, 0.46, 1.0), sky_str=0.82, ground_z=0.0)
    import_fbx_placed(f_seal, mm, loc=(0.0, 0.0, 0.0))
    # Preview stabbed Splitter vertically tip-down at exact #275 height (+0.175m!) right in the glowing rift core!
    import_fbx_placed(f_split, mm, loc=(0.0, 0.0, 0.175), rot_deg=(180, 0, 22))
    render_cam(sc, "p2_ancestral_seal_v7.png", (0.0, -4.65, 3.55), (0.0, 0.0, 0.05), lens=36.0)

    # PANEL 3: Rift-Touched Odd Berry Bush (Small-Leaf Emerald Crown + Luminous Indigo-Cyan Berries + Grounded Soil Collar!)
    sc, mm = setup_qa_scene(sky_col=(0.24, 0.28, 0.40, 1.0), sky_str=0.80, ground_z=0.0)
    import_fbx_placed(f_bush, mm, loc=(-0.48, 0.0, 0.0), rot_deg=(0, 0, 18))
    import_fbx_placed(f_bush, mm, loc=( 0.56, 0.22, 0.0), rot_deg=(0, 0, 148))
    render_cam(sc, "p3_rift_berry_bush_v7.png", (0.04, -2.15, 0.86), (0.04, 0.08, 0.28), lens=44.0)
    print("ALL_3_V7_LORE_QA_PANELS_RENDERED")


def main():
    os.makedirs(PROPS_V3_DIR, exist_ok=True)
    uvc = load_v3_uv_contract()
    results = [
        build_weapon_splitter_guava_branch_v7(uvc),
        build_bridge_area_ancestral_seal_v7(uvc),
        build_foliage_bridge_rift_berry_bush_v7(uvc),
    ]
    out_json = os.path.join(SCRIPTS_V3_DIR, "report_v7_bridge_lore_and_splitter.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"V7_LORE_EXPORT_COMPLETE: {len(results)} FBXs written -> {out_json}")
    render_v7_lore_qa()


if __name__ == "__main__":
    main()

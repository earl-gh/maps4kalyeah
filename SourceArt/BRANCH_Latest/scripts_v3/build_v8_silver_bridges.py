r"""
BRANCH V8.2 — Thick Brushed SILVER Random Natural Imperfect Organic-Crack Bridge Plates (Defect #12 V8.2, #314)!
Rebuilds BOTH Bridge Plates in place inside `Assets/_Project/Maps/BRANCH/Props_V3/` (preserving exact `.meta` GUIDs!):
  1. Props_V3/SM_BridgeA_MetalRiftPlate_V7.fbx (9.80 x 0.120 x 9.60m, pivot (-24.50, 0.360, 17.20), Y_top=0.480m!)
  2. Props_V3/SM_BridgeB_MetalRiftPlate_V7.fbx (10.20 x 0.120 x 10.00m, pivot (23.90, 0.360, 16.60), Y_top=0.480m!)

ALL 5 V8.2 Anti-Grid Upgrades Locked 1:1 with #314:
  - ZERO 3x3 / 2x2 grid patterns! ZERO 4-way `+` crossings! ZERO orthogonal rows or columns!
  - True organic tectonic rift network: 1 winding diagonal primary fault (SW->NE on Bridge A, NW->SE on Bridge B!)
    + 5 strictly 3-way Y-fork junctions (105-150 deg!) splitting each plate into 7 wildly varied asymmetric silver shards
    (from huge 5m unbroken armor shields down to narrow jagged 1.3m triangular splinters!).
  - 3 TRUE 3D RECESSED BLIND / DEAD-END ARRESTED HAIRLINE SPLITS per plate tapering down to razor `1.2 cm` needle tips
    that STOP DEAD inside the largest unbroken silver slabs!
  - Dramatic natural variable width (`1.2 cm` needle tips <-> `17.6 cm` gaping torn fissures) with `1.8 cm` chamfered
    silver armor bevel lips exposing the recessed pure cool-tone CYAN rift bed (`0%` purple!) + visibly thick `12 cm`
    outer stepped silver armor rim + `15.9 deg` walkable `UCX` ramp (`0.00mm` snag) + `0` interior cover collars!
  - Exact 4-Slot Material Contract preserved:
      [0] M_BRANCH_BridgeSteelPlate_V7  — bright brushed SILVER steel (T_Bridge_SilverSteel_V8)
      [1] M_BRANCH_MicroProps_V3        — sparse asymmetrically clustered steel hex anchor bolts along outer rim
      [2] M_BRANCH_BridgeRiftSeal_V7    — pure cool-tone CYAN recessed variable-width & blind cracks (0% purple!)
      [3] M_BRANCH_BridgeUnderGlow_V7   — pure cool-tone CYAN 0.42m outer perimeter under-edge glow skirt (0% purple!)
"""

import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

SCRIPTS_V3_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_V3_DIR)

from v3_hero_common import (  # noqa: E402
    HeroMeshBuilder,
    PROPS_V3_DIR,
    audit_buried_ao_and_geometry,
    export_fbx_v3,
    finalize_v3_mesh,
    get_standard_v3_materials,
    reset_scene,
)

UV_MP_BRUSH_STEEL = (0.018, 0.268, 0.232, 0.482)
UV_MP_GALV_STEEL  = (0.268, 0.018, 0.482, 0.232)

SILVER_TEX_CANDIDATES = [
    r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3\T_Bridge_SilverSteel_V8_BC.png",
    r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3\Env_V3_ASTC\T_Bridge_SilverSteel_V8_BC.png",
    r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\raw_bridge_silver_steel_val_v2_1797079376360.jpg",
]


def u_to_b(ux, uy, uz):
    """Exact Unity local (ux, uy, uz) -> Blender (-Y fwd, Z up) local coordinate."""
    return (-ux, -uz, uy)


def get_v8_bridge_materials():
    """Return exact 4-slot material set with accurate Cycles preview shaders (bright SILVER + pure COOL CYAN, 0% purple!)."""
    mats = get_standard_v3_materials()

    # [0] M_BRANCH_BridgeSteelPlate_V7 — bright satin brushed SILVER metal (1:1 w/ #300/#302!)
    m_silver = bpy.data.materials.get("M_BRANCH_BridgeSteelPlate_V7")
    if m_silver is None:
        m_silver = bpy.data.materials.new("M_BRANCH_BridgeSteelPlate_V7")
        nt = m_silver.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        tex_path = next((p for p in SILVER_TEX_CANDIDATES if os.path.exists(p)), None)
        if tex_path:
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = bpy.data.images.load(tex_path, check_existing=True)
            mul_n = nt.nodes.new("ShaderNodeMix")
            mul_n.data_type = "RGBA"
            mul_n.blend_type = "MULTIPLY"
            mul_n.inputs["Factor"].default_value = 1.0
            mul_n.inputs[7].default_value = (0.94, 0.97, 1.00, 1.0)
            nt.links.new(tex_n.outputs["Color"], mul_n.inputs[6])
            nt.links.new(mul_n.outputs[2], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (0.76, 0.80, 0.85, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.40
        bsdf.inputs["Roughness"].default_value = 0.40
    mats["bridge_steel_v7"] = m_silver

    # [2] M_BRANCH_BridgeRiftSeal_V7 — PURE COOL-TONE CYAN cracks (#CCFAFF -> #2EDEFF -> #084770, ZERO purple!)
    m_rift = bpy.data.materials.get("M_BRANCH_BridgeRiftSeal_V7")
    if m_rift is None:
        m_rift = bpy.data.materials.new("M_BRANCH_BridgeRiftSeal_V7")
        nt = m_rift.node_tree
        out_n = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        uv_n = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(uv_n.outputs["UV"], sep.inputs["Vector"])
        sub_h = nt.nodes.new("ShaderNodeMath")
        sub_h.operation = "SUBTRACT"
        sub_h.inputs[1].default_value = 0.5
        nt.links.new(sep.outputs["X"], sub_h.inputs[0])
        abs_n = nt.nodes.new("ShaderNodeMath")
        abs_n.operation = "ABSOLUTE"
        nt.links.new(sub_h.outputs["Value"], abs_n.inputs[0])
        mul2 = nt.nodes.new("ShaderNodeMath")
        mul2.operation = "MULTIPLY"
        mul2.inputs[1].default_value = 2.0
        nt.links.new(abs_n.outputs["Value"], mul2.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.00
        ramp.color_ramp.elements[0].color = (0.78, 0.98, 1.00, 1.0)
        e_mid = ramp.color_ramp.elements.new(0.42)
        e_mid.color = (0.14, 0.86, 1.00, 1.0)
        ramp.color_ramp.elements[1].position = 1.00
        ramp.color_ramp.elements[1].color = (0.03, 0.28, 0.44, 1.0)
        nt.links.new(mul2.outputs["Value"], ramp.inputs["Fac"])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 3.0
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])
    mats["bridge_rift_seal_v7"] = m_rift

    # [3] M_BRANCH_BridgeUnderGlow_V7 — PURE COOL-TONE CYAN outward floor-bleed skirt (#73F2FF -> #0A78B8 -> 0 alpha!)
    m_under = bpy.data.materials.get("M_BRANCH_BridgeUnderGlow_V7")
    if m_under is None:
        m_under = bpy.data.materials.new("M_BRANCH_BridgeUnderGlow_V7")
        nt = m_under.node_tree
        out_n = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        uv_n = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(uv_n.outputs["UV"], sep.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 0.90
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Y"], mr.inputs["Value"])
        pow_a = nt.nodes.new("ShaderNodeMath")
        pow_a.operation = "POWER"
        pow_a.inputs[1].default_value = 2.2
        nt.links.new(mr.outputs["Result"], pow_a.inputs[0])
        col_mix = nt.nodes.new("ShaderNodeMix")
        col_mix.data_type = "RGBA"
        col_mix.inputs[6].default_value = (0.42, 0.95, 1.00, 1.0)
        col_mix.inputs[7].default_value = (0.04, 0.56, 0.84, 1.0)
        nt.links.new(sep.outputs["Y"], col_mix.inputs["Factor"])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 3.2
        nt.links.new(col_mix.outputs[2], em.inputs["Color"])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(pow_a.outputs["Value"], mix_sh.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[1])
        nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out_n.inputs["Surface"])
        m_under.surface_render_method = "BLENDED"
    mats["bridge_underglow_v7"] = m_under

    return mats


def _set_planar_lightmap_uv2(ob, hx, hz):
    me = ob.data
    lm = me.uv_layers.get("UVMap_Lightmap") or me.uv_layers.new(name="UVMap_Lightmap")
    span = max(2.0 * hx, 2.0 * hz) + 1.0
    inv = 1.0 / span
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u = 0.04 + 0.92 * max(0.0, min(1.0, (float(co.x) + span * 0.5) * inv))
            v = 0.04 + 0.92 * max(0.0, min(1.0, (float(co.y) + span * 0.5) * inv))
            lm.data[li].uv = (u, v)
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True


def _add_ucx_beveled_deck(base_name, hx, hz, h_deck=0.120, bevel_w=0.42):
    """Single ultra-clean 8-vertex convex walkable UCX prism (15.9 deg smooth ramp up to 12 cm deck, 0.00mm snag!)."""
    me = bpy.data.meshes.new(f"UCX_{base_name}_01")
    bm = bmesh.new()
    bot = [
        bm.verts.new(u_to_b(-hx, 0.0, -hz)),
        bm.verts.new(u_to_b( hx, 0.0, -hz)),
        bm.verts.new(u_to_b( hx, 0.0,  hz)),
        bm.verts.new(u_to_b(-hx, 0.0,  hz)),
    ]
    top = [
        bm.verts.new(u_to_b(-hx + bevel_w, h_deck, -hz + bevel_w)),
        bm.verts.new(u_to_b( hx - bevel_w, h_deck, -hz + bevel_w)),
        bm.verts.new(u_to_b( hx - bevel_w, h_deck,  hz - bevel_w)),
        bm.verts.new(u_to_b(-hx + bevel_w, h_deck,  hz - bevel_w)),
    ]
    faces = [bm.faces.new(list(reversed(bot))), bm.faces.new(top)]
    for i in range(4):
        j = (i + 1) % 4
        faces.append(bm.faces.new((bot[i], bot[j], top[j], top[i])))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"UCX_{base_name}_01", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# =============================================================================
# V8.2 ORGANIC TECTONIC NON-GRID FRACTURE + BLIND ARRESTED CLEFT ENGINE
# =============================================================================
def make_jagged_crack(p_a, w_a, p_b, w_b, seed, n_segs=7, amp=0.38, curve_bow=0.0, pinch_min=0.010, swell_mul=1.22):
    """
    Generate an organic, non-straight, meandering tectonic fracture polyline `[(x, z, half_width), ...]`:
      - `curve_bow`: broad geological arc bow so long cracks SWEEP organically rather than oscillating about a ruler line!
      - Multi-scale jagged kinks (`15-42 deg` irregular turns) + abrupt organic pinch/swell width modulation (`1.2-18 cm`)!
    """
    rng = random.Random(seed)
    x0, z0 = p_a
    x1, z1 = p_b
    dx, dz = x1 - x0, z1 - z0
    dist = max(math.hypot(dx, dz), 1e-4)
    nx, nz = -dz / dist, dx / dist

    pts = [(x0, z0, w_a)]
    sgn = 1.0 if rng.random() > 0.5 else -1.0
    prev_kink = 0.0
    for k in range(1, n_segs):
        t_base = k / float(n_segs)
        t = max(0.08, min(0.92, t_base + rng.uniform(-0.055, 0.055)))
        env = math.sin(math.pi * t) ** 0.72
        bow = curve_bow * math.sin(math.pi * t)
        if rng.random() < 0.72:
            sgn = -sgn
        kink = sgn * amp * env * rng.uniform(0.38, 1.05)
        if abs(kink - prev_kink) < amp * 0.25:
            kink = -prev_kink * 0.90
        prev_kink = kink

        off = bow + kink
        px = x0 + dx * t + nx * off
        pz = z0 + dz * t + nz * off

        w_lin = w_a + (w_b - w_a) * t
        mod = rng.choice([0.38, 0.52, 0.74, 1.05, swell_mul])
        wk = max(pinch_min, min(0.092, w_lin * mod))
        pts.append((px, pz, wk))

    pts.append((x1, z1, w_b))
    return pts


def _signed_area_2d(poly):
    a = 0.0
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def _splice_blind_cleft_into_edges(edges_spec, cleft_pts_xzw):
    """
    Carve a TRUE 3D RECESSED BLIND / DEAD-END ARRESTED CRACK directly into a CCW slab polygon's edge loop!
    - Picks the best internal edge near `cleft_pts_xzw[0]` whose inward normal faces TOWARD `cleft_pts_xzw[1]`
      (`dot(dir_to_c1, inward_normal) > 0.30`), mathematically guaranteeing ZERO bowtie crossings over adjacent kinks!
    - Uses local per-kink perpendicular offsets + a crisp `1.8 cm` perpendicular blunt micro-cap at `Tip` so EVERY turn
      is clean (`~90-140 deg`), ZERO miter spikes, and extends the glowing cyan bed `-0.16m` back across the mouth!
    """
    mx, mz, w0 = cleft_pts_xzw[0]
    c1x, c1z = cleft_pts_xzw[1][0], cleft_pts_xzw[1][1]
    best_idx = -1
    best_score = 1e9
    best_t = 0.5
    for idx, (p0, p1, is_outer, wa, wb) in enumerate(edges_spec):
        if is_outer:
            continue
        ax, az = p0
        bx, bz = p1
        vx, vz = bx - ax, bz - az
        elen = math.hypot(vx, vz)
        if elen < 0.28:
            continue
        # Inward normal into CCW slab interior: (-vz/elen, +vx/elen)
        inx, inz = -vz / elen, vx / elen
        t = max(0.28, min(0.72, ((mx - ax) * vx + (mz - az) * vz) / (elen * elen)))
        qx, qz = ax + vx * t, az + vz * t
        d_c1x, d_c1z = c1x - qx, c1z - qz
        d_c1l = max(math.hypot(d_c1x, d_c1z), 1e-5)
        # Strictly require c1 to lie well INSIDE the slab on the inward side of this edge!
        inward_dot = (d_c1x * inx + d_c1z * inz) / d_c1l
        if inward_dot < 0.35 or d_c1l < 0.35:
            continue
        d = math.hypot(mx - qx, mz - qz)
        if d < best_score:
            best_score = d
            best_idx = idx
            best_t = t

    assert best_idx >= 0, f"Could not locate clean inward-facing host edge for blind cleft near ({mx}, {mz})!"
    p0, p1, _io, wa, wb = edges_spec[best_idx]
    ax, az = p0
    bx, bz = p1
    elen = math.hypot(bx - ax, bz - az)
    ux, uz = (bx - ax) / elen, (bz - az) / elen
    inx, inz = -uz, ux  # exact unit inward normal into CCW slab!

    qx, qz = ax + ux * (elen * best_t), az + uz * (elen * best_t)
    spread = min(0.085, elen * 0.20)
    m_in = (qx - ux * spread, qz - uz * spread)
    m_out = (qx + ux * spread, qz + uz * spread)
    w_host = wa + (wb - wa) * best_t

    # Ensure first inner station sits cleanly ahead of mouth along inward normal (prevents mouth fold!)
    raw_chain = [(qx, qz, max(w0, w_host * 0.85))] + list(cleft_pts_xzw[1:])
    # Compute local RIGHT perpendicular `(rx, rz)` at every interior kink along the blind polyline
    m_pts = len(raw_chain)
    left_pts = []
    right_pts = []
    for k in range(1, m_pts):
        px, pz, pw = raw_chain[k]
        if k < m_pts - 1:
            dx = raw_chain[k + 1][0] - raw_chain[k - 1][0]
            dz = raw_chain[k + 1][1] - raw_chain[k - 1][1]
        else:
            dx = px - raw_chain[k - 1][0]
            dz = pz - raw_chain[k - 1][1]
        dl = max(math.hypot(dx, dz), 1e-5)
        rx, rz = dz / dl, -dx / dl  # RIGHT of travel going IN (matches m_out side!)
        sep = 0.012 if k < m_pts - 1 else 0.008
        left_pts.append(((px - rx * sep, pz - rz * sep), max(0.005, pw)))
        right_pts.append(((px + rx * sep, pz + rz * sep), max(0.005, pw)))

    new_edges = []
    # 1. Host segment up to mouth entry
    new_edges.append((p0, m_in, False, wa, w_host))
    # 2. Going IN along LEFT side of blind crack (`m_in -> left_pts[0..last]`)
    cur_p, cur_w = m_in, max(w0, w_host * 0.78)
    for (pt_l, wl) in left_pts:
        new_edges.append((cur_p, pt_l, False, cur_w, wl))
        cur_p, cur_w = pt_l, wl
    # 3. Crisp blunt micro-cap across razor needle tip (`left_pts[-1] -> right_pts[-1]`)
    w_tip = left_pts[-1][1]
    new_edges.append((left_pts[-1][0], right_pts[-1][0], False, w_tip, w_tip))
    # 4. Coming BACK OUT along RIGHT side (`right_pts[-1..0] -> m_out`)
    cur_p, cur_w = right_pts[-1][0], w_tip
    for (pt_r, wr) in reversed(right_pts[:-1]):
        new_edges.append((cur_p, pt_r, False, cur_w, wr))
        cur_p, cur_w = pt_r, wr
    new_edges.append((cur_p, m_out, False, cur_w, max(w0, w_host * 0.78)))
    # 5. Host segment after mouth exit
    new_edges.append((m_out, p1, False, w_host, wb))

    spliced = edges_spec[:best_idx] + new_edges + edges_spec[best_idx + 1:]
    # Extend glowing cyan crack bed `-0.16m` behind mouth `(qx, qz)` into main crack bed for 100% luminous Y-merge!
    d0x, d0z = raw_chain[1][0] - qx, raw_chain[1][1] - qz
    d0l = max(math.hypot(d0x, d0z), 1e-5)
    back_pt = (qx - (d0x / d0l) * 0.16, qz - (d0z / d0l) * 0.16, max(w0, w_host))
    anchored_pts = [back_pt, (qx, qz, max(w0, w_host))] + list(cleft_pts_xzw[1:])
    return spliced, anchored_pts


def _offset_polygon_variable(edges_spec, mode="top", outer_bevel=0.25, crack_bevel=0.019):
    """Exact line-line miter inward offset for CCW polygon with safety clamp against acute spikes."""
    n = len(edges_spec)
    lines = []
    for (p0, p1, is_outer, w0, w1) in edges_spec:
        x0, z0 = p0
        x1, z1 = p1
        dx, dz = x1 - x0, z1 - z0
        L = max(math.hypot(dx, dz), 1e-6)
        nx, nz = -dz / L, dx / L
        if is_outer:
            d0 = d1 = (0.0 if mode == "bot" else (0.010 if mode == "mid" else outer_bevel))
        else:
            if mode == "bot":
                d0, d1 = w0, w1
            elif mode == "mid":
                d0, d1 = w0 + 0.004, w1 + 0.004
            else:
                # Scale chamfer bevel slightly narrower at hairline tips so needle tips stay super crisp!
                b0 = min(crack_bevel, max(0.008, w0 * 1.4))
                b1 = min(crack_bevel, max(0.008, w1 * 1.4))
                d0, d1 = w0 + b0, w1 + b1
        lines.append((x0 + nx * d0, z0 + nz * d0, x1 + nx * d1, z1 + nz * d1, max(d0, d1), (nx, nz), d0, d1))

    out_pts = []
    for i in range(n):
        prev = lines[(i - 1) % n]
        curr = lines[i]
        orig_x, orig_z = edges_spec[i][0]
        ax, az, bx, bz = prev[0], prev[1], prev[2], prev[3]
        cx, cz, dx_, dz_ = curr[0], curr[1], curr[2], curr[3]
        rx, rz = bx - ax, bz - az
        sx, sz = dx_ - cx, dz_ - cz
        denom = rx * sz - rz * sx
        d_ref = max(prev[7], curr[6], 0.008)
        if abs(denom) > 1e-7:
            t = ((cx - ax) * sz - (cz - az) * sx) / denom
            ix, iz = ax + t * rx, az + t * rz
            dist = math.hypot(ix - orig_x, iz - orig_z)
            max_miter = max(d_ref * 2.05, 0.025)
            if dist > max_miter and dist > 1e-6:
                sc = max_miter / dist
                ix = orig_x + (ix - orig_x) * sc
                iz = orig_z + (iz - orig_z) * sc
        else:
            ix, iz = 0.5 * (bx + cx), 0.5 * (bz + cz)
        out_pts.append((ix, iz))
    return out_pts


class SilverFracturePlateSculptor:
    """Sculpts visibly thick 12 cm brushed silver irregular fractured armor plates w/ pure cool-cyan glow."""

    def __init__(self, b: HeroMeshBuilder, deck_h=0.120, outer_bevel=0.25):
        self.b = b
        self.deck_h = deck_h
        self.outer_bevel = outer_bevel

    def _ensure_upward_normals(self, faces):
        valid = [f for f in faces if f.is_valid]
        if not valid:
            return
        max_z = max(f.calc_center_median().z for f in valid)
        top_fs = [f for f in valid if f.calc_center_median().z >= max_z - 0.012]
        if top_fs:
            avg_nz = sum(f.normal.z for f in top_fs) / float(len(top_fs))
            if avg_nz < 0.0:
                bmesh.ops.reverse_faces(self.b.bm, faces=valid)
                for f in valid:
                    f.normal_update()

    def add_fractured_silver_slab(self, edges_spec, slab_h_offset=0.0, tile_scale=2.0):
        h_top = self.deck_h + slab_h_offset
        pts_bot = _offset_polygon_variable(edges_spec, mode="bot", outer_bevel=self.outer_bevel, crack_bevel=0.019)
        pts_mid = _offset_polygon_variable(edges_spec, mode="mid", outer_bevel=self.outer_bevel, crack_bevel=0.019)
        pts_top = _offset_polygon_variable(edges_spec, mode="top", outer_bevel=self.outer_bevel, crack_bevel=0.019)

        area_top = _signed_area_2d(pts_top)
        assert area_top > 0.08, f"Collapsed fractured silver slab detected (area={area_top:.4f})!"

        n = len(edges_spec)
        v_is_outer = [edges_spec[(i - 1) % n][2] or edges_spec[i][2] for i in range(n)]

        ring_bot, ring_mid, ring_top = [], [], []
        for i in range(n):
            is_o = v_is_outer[i]
            yb = 0.020 if is_o else 0.056
            ym = 0.068 if is_o else (h_top - 0.016)
            ring_bot.append(self.b.bm.verts.new(u_to_b(pts_bot[i][0], yb,    pts_bot[i][1])))
            ring_mid.append(self.b.bm.verts.new(u_to_b(pts_mid[i][0], ym,    pts_mid[i][1])))
            ring_top.append(self.b.bm.verts.new(u_to_b(pts_top[i][0], h_top, pts_top[i][1])))

        slab_faces = []
        for i in range(n):
            j = (i + 1) % n
            slab_faces.append(self.b.bm.faces.new((ring_bot[i], ring_bot[j], ring_mid[j], ring_mid[i])))
        for i in range(n):
            j = (i + 1) % n
            slab_faces.append(self.b.bm.faces.new((ring_mid[i], ring_mid[j], ring_top[j], ring_top[i])))
        f_cap = self.b.bm.faces.new(tuple(ring_top))
        f_cap.normal_update()
        if f_cap.normal.z < 0.0:
            f_cap.normal_flip()
        slab_faces.append(f_cap)

        bmesh.ops.recalc_face_normals(self.b.bm, faces=slab_faces)
        for f in slab_faces:
            f.normal_update()
        if f_cap.normal.z < 0.0:
            bmesh.ops.reverse_faces(self.b.bm, faces=slab_faces)
            for f in slab_faces:
                f.normal_update()

        self.b._tag_faces(slab_faces, mat_idx=0, grime=0.45, smooth=False)
        self.b._tag_bevel_edges(slab_faces, weight=0.0)
        self.b._map_faces_planar_rect(slab_faces, (0, 0, 1, 1), world_tile=True, tile_scale=tile_scale)
        return slab_faces

    def add_variable_width_rift_crack(self, pts_xzw, y_edge=0.076, y_core=0.090, extra_tuck=0.030, mat_idx=2,
                                      hx_drop=None, hz_drop=None):
        """Single-sided 3-column domed variable-width glowing cool-cyan crack bed (vertex-keyed UVs -> 0 flip rotation!)."""
        n = len(pts_xzw)
        assert n >= 2
        pts = [Vector((p[0], 0.0, p[1])) for p in pts_xzw]
        hws = [p[2] + extra_tuck for p in pts_xzw]

        cum_d = [0.0]
        for i in range(1, n):
            cum_d.append(cum_d[-1] + max((pts[i] - pts[i - 1]).length, 1e-4))
        v_vals = [d / 2.0 for d in cum_d]

        bm_rows = []
        for k, p in enumerate(pts):
            tan = (pts[1] - pts[0]) if k == 0 else ((pts[-1] - pts[-2]) if k == n - 1 else (pts[k + 1] - pts[k - 1]))
            tan = tan.normalized() if tan.length > 1e-5 else Vector((1.0, 0.0, 0.0))
            nrm = Vector((-tan.z, 0.0, tan.x))
            hw = hws[k]
            ye, yc = y_edge, y_core
            if hx_drop is not None and hz_drop is not None:
                d_edge = min(hx_drop - abs(p.x), hz_drop - abs(p.z))
                if d_edge < 0.30:
                    blend = max(0.0, min(1.0, d_edge / 0.30))
                    ye = 0.030 + (y_edge - 0.030) * blend
                    yc = 0.042 + (y_core - 0.042) * blend
            row_u = [
                (p.x - nrm.x * hw, ye, p.z - nrm.z * hw),
                (p.x,              yc, p.z),
                (p.x + nrm.x * hw, ye, p.z + nrm.z * hw),
            ]
            bm_rows.append([self.b.bm.verts.new(u_to_b(*pt)) for pt in row_u])

        u_cols = [0.0, 0.50, 1.0]
        rfaces = []
        for ri in range(n - 1):
            ra, rb = bm_rows[ri], bm_rows[ri + 1]
            va, vb = v_vals[ri], v_vals[ri + 1]
            for j in range(2):
                f = self.b.bm.faces.new((ra[j], ra[j + 1], rb[j + 1], rb[j]))
                f.normal_update()
                if f.normal.z < 0.0:
                    f.normal_flip()
                rfaces.append(f)
                ua, ub = u_cols[j], u_cols[j + 1]
                uv_by_v = {ra[j]: (ua, va), ra[j + 1]: (ub, va), rb[j + 1]: (ub, vb), rb[j]: (ua, vb)}
                for l in f.loops:
                    l[self.b.uv_layer].uv = uv_by_v[l.vert]
        self.b._tag_faces(rfaces, mat_idx=mat_idx, grime=0.0, smooth=True)
        self.b._tag_bevel_edges(rfaces, weight=0.0)
        return rfaces

    def add_hub_glow_pool(self, ux, uz, radius, y_edge=0.082, y_core=0.095, segs=8):
        vc = self.b.bm.verts.new(u_to_b(ux, y_core, uz))
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / float(segs)
            ring.append(self.b.bm.verts.new(u_to_b(ux + radius * math.cos(a), y_edge, uz + radius * math.sin(a))))
        pfaces = []
        for k in range(segs):
            kn = (k + 1) % segs
            f = self.b.bm.faces.new((vc, ring[k], ring[kn]))
            f.normal_update()
            if f.normal.z < 0.0:
                f.normal_flip()
            pfaces.append(f)
            uv_by_v = {vc: (0.50, 0.50), ring[k]: (0.10, k / float(segs)), ring[kn]: (0.10, (k + 1) / float(segs))}
            for l in f.loops:
                l[self.b.uv_layer].uv = uv_by_v[l.vert]
        self.b._tag_faces(pfaces, mat_idx=2, grime=0.0, smooth=True)
        self.b._tag_bevel_edges(pfaces, weight=0.0)
        return pfaces

    def add_hex_bolt(self, ux, uz, y_base=None, radius=0.056, height=0.016, uv_rect=UV_MP_BRUSH_STEEL):
        yb = self.deck_h if y_base is None else y_base
        bx, by, _ = u_to_b(ux, yb, uz)
        prof = [
            (radius * 1.16, yb + 0.001),
            (radius * 0.96, yb + height * 0.72),
            (radius * 0.68, yb + height),
            (0.0,           yb + height),
        ]
        fs = self.b.add_lathe(prof, segs=6, center_xy=(bx, by), uv_rect=uv_rect, mat_idx=1, grime=0.15, smooth=False)
        self._ensure_upward_normals(fs)

    def add_perimeter_underglow_skirt(self, hx, hz, under_tuck=0.08, out_width=0.42, y_floor=0.007, u_tile_m=2.0):
        segments = [
            ((-hx, -hz), ( hx, -hz), ( 0.0, -1.0), (-1.0, -1.0), ( 1.0, -1.0)),
            (( hx, -hz), ( hx,  hz), ( 1.0,  0.0), ( 1.0, -1.0), ( 1.0,  1.0)),
            (( hx,  hz), (-hx,  hz), ( 0.0,  1.0), ( 1.0,  1.0), (-1.0,  1.0)),
            ((-hx,  hz), (-hx, -hz), (-1.0,  0.0), (-1.0,  1.0), (-1.0, -1.0)),
        ]
        u_acc = 0.0
        for (p0, p1, out_n, mit0, mit1) in segments:
            x0, z0 = p0
            x1, z1 = p1
            ox, oz = out_n
            m0x, m0z = mit0
            m1x, m1z = mit1
            seg_len = math.hypot(x1 - x0, z1 - z0)
            u0 = u_acc / u_tile_m
            u1 = (u_acc + seg_len) / u_tile_m
            u_acc += seg_len

            lip_pts = [(x0 + ox * 0.015, z0 + oz * 0.015, 0.022), (x1 + ox * 0.015, z1 + oz * 0.015, 0.022)]
            self.add_variable_width_rift_crack(lip_pts, y_edge=0.013, y_core=0.019, extra_tuck=0.032, mat_idx=2)

            n_sub = max(2, int(round(seg_len / 2.4)))
            v_in, v_out, us = [], [], []
            for k in range(n_sub + 1):
                t = k / float(n_sub)
                px = x0 + (x1 - x0) * t
                pz = z0 + (z1 - z0) * t
                mx = m0x if k == 0 else (m1x if k == n_sub else ox)
                mz = m0z if k == 0 else (m1z if k == n_sub else oz)
                v_in.append(self.b.bm.verts.new(u_to_b(px - mx * under_tuck, y_floor, pz - mz * under_tuck)))
                v_out.append(self.b.bm.verts.new(u_to_b(px + mx * out_width, y_floor, pz + mz * out_width)))
                us.append(u0 + (u1 - u0) * t)

            gfaces = []
            for k in range(n_sub):
                f = self.b.bm.faces.new((v_in[k], v_in[k + 1], v_out[k + 1], v_out[k]))
                f.normal_update()
                if f.normal.z < 0.0:
                    f.normal_flip()
                gfaces.append(f)
                uv_by_v = {
                    v_in[k]:      (us[k],     0.0),
                    v_in[k + 1]:  (us[k + 1], 0.0),
                    v_out[k + 1]: (us[k + 1], 1.0),
                    v_out[k]:     (us[k],     1.0),
                }
                for l in f.loops:
                    l[self.b.uv_layer].uv = uv_by_v[l.vert]
            self.b._tag_faces(gfaces, mat_idx=3, grime=0.0, smooth=True)
            self.b._tag_bevel_edges(gfaces, weight=0.0)


def _build_organic_tectonic_plate(name, hx, hz, nodes, outer_edges, crack_defs, cell_cycles,
                                  blind_clefts_by_cell, bolt_positions, bolt_uv, seed_base):
    """Build a 100% non-grid tectonic fractured thick silver plate with Y-forks & 3D blind arrested hairline splits!"""
    reset_scene()
    mats = get_v8_bridge_materials()
    m_list = [mats["bridge_steel_v7"], mats["microprops"], mats["bridge_rift_seal_v7"], mats["bridge_underglow_v7"]]

    b = HeroMeshBuilder(tile_width=2.0)
    sc = SilverFracturePlateSculptor(b, deck_h=0.120, outer_bevel=0.25)

    # 1. Precompute all jagged sweeping non-straight tectonic fracture polylines
    crack_polylines = {}
    for ci, (u, v, n_segs, amp, curve_bow, pinch_min, swell_mul) in enumerate(crack_defs):
        pu = (nodes[u][0], nodes[u][1])
        wu = nodes[u][2]
        pv = (nodes[v][0], nodes[v][1])
        wv = nodes[v][2]
        pts = make_jagged_crack(pu, wu, pv, wv, seed=seed_base + ci * 193,
                                n_segs=n_segs, amp=amp, curve_bow=curve_bow,
                                pinch_min=pinch_min, swell_mul=swell_mul)
        crack_polylines[(u, v)] = pts
        crack_polylines[(v, u)] = list(reversed(pts))

    outer_set = set(outer_edges) | {(v, u) for (u, v) in outer_edges}
    anchored_blind_cracks = []

    # 2. Extrude all 7 asymmetric broken silver shards (carving real 3D blind arrested hairline clefts into big slabs!)
    rng_h = random.Random(seed_base + 777)
    for idx_c, cyc in enumerate(cell_cycles):
        edges_spec = []
        m = len(cyc)
        for k in range(m):
            na, nb = cyc[k], cyc[(k + 1) % m]
            if (na, nb) in outer_set:
                edges_spec.append(((nodes[na][0], nodes[na][1]), (nodes[nb][0], nodes[nb][1]), True, 0.0, 0.0))
            else:
                pts = crack_polylines[(na, nb)]
                for pi in range(len(pts) - 1):
                    edges_spec.append((
                        (pts[pi][0], pts[pi][1]),
                        (pts[pi + 1][0], pts[pi + 1][1]),
                        False,
                        pts[pi][2],
                        pts[pi + 1][2],
                    ))
        # Splice any blind arrested dead-end hairline fractures assigned to this slab!
        for cleft_pts in blind_clefts_by_cell.get(idx_c, []):
            edges_spec, anc = _splice_blind_cleft_into_edges(edges_spec, cleft_pts)
            anchored_blind_cracks.append(anc)

        h_off = 0.0 if idx_c == 6 else rng_h.uniform(-0.0025, 0.0025)
        sc.add_fractured_silver_slab(edges_spec, slab_h_offset=h_off, tile_scale=2.0)

    # 3. Emit recessed variable-width pure cool-cyan glowing fracture beds (through-cracks + blind cracks + Y-hub pools!)
    for ci, (u, v, *_rest) in enumerate(crack_defs):
        pts = crack_polylines[(u, v)]
        y_off = (ci % 5) * 0.0012
        sc.add_variable_width_rift_crack(pts, y_edge=0.072 + y_off, y_core=0.087 + y_off, extra_tuck=0.032, mat_idx=2,
                                         hx_drop=hx, hz_drop=hz)

    for bi, bpts in enumerate(anchored_blind_cracks):
        y_off = bi * 0.0018
        sc.add_variable_width_rift_crack(bpts, y_edge=0.064 + y_off, y_core=0.079 + y_off, extra_tuck=0.058, mat_idx=2)

    for nid, (nx, nz, nw) in nodes.items():
        if nid.startswith("Y"):
            sc.add_hub_glow_pool(nx, nz, radius=nw + 0.052, y_edge=0.082, y_core=0.095, segs=8)

    # 4. Sparse, asymmetrically clustered heavy machined-steel perimeter hex anchor bolts (ZERO robotic even grid!)
    for (bx, bz) in bolt_positions:
        sc.add_hex_bolt(bx, bz, y_base=0.120, radius=0.056, height=0.016, uv_rect=bolt_uv)

    # 5. Clean outer rectangular perimeter 0.42m pure cool-cyan under-glow skirt (ZERO interior cover collars!)
    sc.add_perimeter_underglow_skirt(hx, hz, under_tuck=0.08, out_width=0.42, y_floor=0.007, u_tile_m=2.0)

    ob = b.to_object(name, m_list)
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True,
                     generate_lightmap_uv=False, keep_sharp_for_thin_blades=True, sharp_angle_deg=42.0)
    _set_planar_lightmap_uv2(ob, hx, hz)

    ucx = _add_ucx_beveled_deck(name, hx, hz, h_deck=0.120, bevel_w=0.42)
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    fbx_path = os.path.join(PROPS_V3_DIR, f"{name}.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name=f"{name}.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 1. Bridge A: Props_V3/SM_BridgeA_MetalRiftPlate_V7.fbx (9.80 x 0.120 x 9.60m!)
#    SW->NE Diagonal Tectonic Shatter | 5 Strict 3-Way Y-Forks | 7 Irregular Shards | 3 Blind Hairline Clefts!
# =============================================================================
def build_bridge_a_silver_plate_v8():
    hx, hz = 4.90, 4.80
    nodes = {
        "SW": (-hx,   -hz,   0.0),
        "SE": ( hx,   -hz,   0.0),
        "NE": ( hx,    hz,   0.0),
        "NW": (-hx,    hz,   0.0),
        # 7 asymmetric perimeter exits (prime count -> ZERO opposite grid pairs!)
        "W1": (-hx,   -2.55, 0.028),
        "S1": ( 1.45, -hz,   0.017),
        "E1": ( hx,   -2.35, 0.011),
        "E2": ( hx,    1.05, 0.022),
        "N1": ( 2.95,  hz,   0.028),
        "N2": (-1.15,  hz,   0.010),
        "W2": (-hx,    2.75, 0.016),
        # 5 strict 3-way Y-junction hubs (105-150 deg angles, ZERO 4-way `+` crossings!)
        "Y1": (-1.45, -1.95, 0.076),  # 15.2cm gaping SW-center chasm
        "Y2": ( 0.95, -0.75, 0.086),  # 17.2cm main central diagonal rift bend
        "Y4": ( 2.90, -1.35, 0.048),  # 9.6cm East splinter fork
        "Y3": ( 1.95,  1.65, 0.072),  # 14.4cm NE fault bend
        "Y5": (-1.50,  2.35, 0.050),  # 10.0cm NW Y-fork
    }
    outer_edges = [
        ("SW", "S1"), ("S1", "SE"),
        ("SE", "E1"), ("E1", "E2"), ("E2", "NE"),
        ("NE", "N1"), ("N1", "N2"), ("N2", "NW"),
        ("NW", "W2"), ("W2", "W1"), ("W1", "SW"),
    ]
    # 11 organic winding variable-width fractures: (u, v, n_segs, amp, curve_bow, pinch_min, swell_mul)
    crack_defs = [
        # Primary SW->NE diagonal tectonic fault spine (wide meandering glowing chasm!)
        ("W1", "Y1", 6, 0.30,  0.22, 0.016, 1.20),
        ("Y1", "Y2", 6, 0.34, -0.28, 0.026, 1.18),
        ("Y2", "Y3", 6, 0.32,  0.26, 0.024, 1.20),
        ("Y3", "N1", 6, 0.32, -0.20, 0.015, 1.22),
        # 4 wildly uneven Y-fork branches (varying from 12cm mouths down to 1.8cm hairlines!)
        ("Y1", "S1", 6, 0.34,  0.28, 0.012, 1.20),
        ("Y2", "Y4", 5, 0.24, -0.18, 0.020, 1.18),
        ("Y4", "E1", 5, 0.24,  0.16, 0.009, 1.16),
        ("Y4", "E2", 5, 0.26, -0.20, 0.013, 1.20),
        ("Y3", "Y5", 7, 0.36,  0.24, 0.016, 1.22),
        ("Y5", "N2", 5, 0.28, -0.22, 0.009, 1.18),
        ("Y5", "W2", 6, 0.30,  0.20, 0.011, 1.20),
    ]
    cell_cycles = [
        ["SW", "S1", "Y1", "W1"],                  # 0: HUGE unbroken SW silver shield!
        ["S1", "SE", "E1", "Y4", "Y2", "Y1"],      # 1: Sweeping SE diagonal trapezoid
        ["Y4", "E1", "E2"],                        # 2: Narrow jagged East triangular splinter!
        ["Y2", "Y4", "E2", "NE", "N1", "Y3"],      # 3: Irregular tall NE pentagon
        ["Y5", "Y3", "N1", "N2"],                  # 4: Skewed North-Center wedge
        ["W2", "Y5", "N2", "NW"],                  # 5: Compact jagged NW corner shard
        ["W1", "Y1", "Y2", "Y3", "Y5", "W2"],      # 6: MASSIVE West-Center shield (Baroque Fountain sits cleanly on top!)
    ]
    # 3 TRUE 3D BLIND / DEAD-END ARRESTED HAIRLINE SPLITS stopping dead inside huge unbroken slabs!
    blind_clefts_a = {
        # Blind 1 into HUGE Shard 0 (SW shield): plunges SSW from `(W1->Y1)` & stops dead at `(-3.35, -4.05)`!
        0: [[(-2.75, -2.35, 0.036), (-2.55, -3.05, 0.022), (-3.10, -3.55, 0.013), (-3.45, -4.05, 0.006)]],
        # Blind 2 into Shard 3 (NE pentagon): darts ESE from `(Y3->N1)` & stops dead at `(+4.15, +2.85)`!
        3: [[( 2.40,  2.95, 0.034), ( 3.10,  2.65, 0.020), ( 3.65,  3.05, 0.012), ( 4.18,  2.80, 0.006)]],
        # Blind 3 into MASSIVE Shard 6 (West-Center shield): snakes NW from `(Y1->Y2)` toward plaza & stops dead!
        6: [[(-0.35, -1.25, 0.040), (-0.85, -0.55, 0.025), (-1.65, -0.30, 0.014), (-2.35,  0.15, 0.006)]],
    }
    # Sparse asymmetrically clustered corner/rim hex anchor bolts (ZERO uniform bolt grid!)
    bolts_a = [
        (-4.48, -4.38), (-4.02, -4.38), (-4.48, -3.90),  # SW corner 3-bolt cluster
        (-1.85, -4.38), (-0.60, -4.38),                  # South unbroken shield pair
        ( 4.48, -4.38), ( 3.98, -4.38), ( 4.48, -3.86),  # SE corner 3-bolt cluster
        ( 4.48,  4.38), ( 4.02,  4.38), ( 4.48,  3.88),  # NE corner 3-bolt cluster
        ( 4.48,  2.45),                                  # East single anchor
        (-4.48,  4.38), (-3.96,  4.38), (-4.48,  3.88),  # NW corner 3-bolt cluster
        (-4.48,  0.85), (-4.48, -0.45),                  # West unbroken shield pair
    ]
    return _build_organic_tectonic_plate(
        "SM_BridgeA_MetalRiftPlate_V7", hx, hz, nodes, outer_edges, crack_defs, cell_cycles,
        blind_clefts_a, bolts_a, bolt_uv=UV_MP_BRUSH_STEEL, seed_base=189682
    )


# =============================================================================
# 2. Bridge B: Props_V3/SM_BridgeB_MetalRiftPlate_V7.fbx (10.20 x 0.120 x 10.00m!)
#    NW->SE Opposite Diagonal Shatter | 5 Strict 3-Way Y-Forks | 7 Irregular Shards | 3 Blind Hairline Clefts!
# =============================================================================
def build_bridge_b_silver_plate_v8():
    hx, hz = 5.10, 5.00
    nodes = {
        "SW": (-hx,   -hz,   0.0),
        "SE": ( hx,   -hz,   0.0),
        "NE": ( hx,    hz,   0.0),
        "NW": (-hx,    hz,   0.0),
        # 7 completely different asymmetric perimeter exits sweeping NW -> SE!
        "N1": (-3.15,  hz,   0.026),
        "W1": (-hx,    0.65, 0.017),
        "S1": (-1.05, -hz,   0.022),
        "S2": ( 2.65, -hz,   0.010),
        "E1": ( hx,   -3.25, 0.028),
        "E2": ( hx,    2.35, 0.019),
        "N2": ( 1.65,  hz,   0.012),
        # 5 strict 3-way Y-junction hubs (108-146 deg angles, ZERO 4-way `+` crossings!)
        "Y1": (-1.85,  1.95, 0.068),  # 13.6cm NW-mid rift fork
        "Y2": ( 0.55, -0.35, 0.088),  # 17.6cm MASSIVE center-plaza torn chasm!
        "Y4": ( 2.75,  1.25, 0.056),  # 11.2cm NE-mid Y-fork
        "Y3": ( 2.55, -2.55, 0.074),  # 14.8cm SE diagonal chasm
        "Y5": ( 0.65, -3.55, 0.044),  # 8.8cm South splinter Y-fork
    }
    outer_edges = [
        ("SW", "S1"), ("S1", "S2"), ("S2", "SE"),
        ("SE", "E1"), ("E1", "E2"), ("E2", "NE"),
        ("NE", "N2"), ("N2", "N1"), ("N1", "NW"),
        ("NW", "W1"), ("W1", "SW"),
    ]
    crack_defs = [
        # Primary NW->SE diagonal tectonic fault spine!
        ("N1", "Y1", 6, 0.32, -0.24, 0.015, 1.22),
        ("Y1", "Y2", 7, 0.36,  0.28, 0.024, 1.20),
        ("Y2", "Y3", 6, 0.34, -0.26, 0.026, 1.18),
        ("Y3", "E1", 5, 0.28,  0.20, 0.016, 1.22),
        # 4 wildly uneven Y-fork branches (varying from 12cm down to 1.6cm hairlines!)
        ("Y1", "W1", 6, 0.30, -0.22, 0.011, 1.18),
        ("Y2", "Y4", 6, 0.30,  0.22, 0.020, 1.20),
        ("Y4", "E2", 5, 0.26, -0.18, 0.013, 1.18),
        ("Y4", "N2", 6, 0.30,  0.24, 0.009, 1.18),
        ("Y3", "Y5", 5, 0.24, -0.18, 0.018, 1.20),
        ("Y5", "S1", 5, 0.28,  0.20, 0.013, 1.22),
        ("Y5", "S2", 5, 0.26, -0.18, 0.009, 1.16),
    ]
    cell_cycles = [
        ["W1", "Y1", "N1", "NW"],                        # 0: Bold NW corner trapezoid
        ["SW", "S1", "Y5", "Y3", "Y2", "Y1", "W1"],      # 1: HUGE unbroken SW armor shield!
        ["S1", "S2", "Y5"],                              # 2: Narrow jagged South triangular splinter!
        ["S2", "SE", "E1", "Y3", "Y5"],                  # 3: Compact SE corner wedge
        ["Y3", "E1", "E2", "Y4", "Y2"],                  # 4: Sweeping East-Mid pentagon (Open Plant)
        ["Y4", "E2", "NE", "N2"],                        # 5: Angled NE corner shard
        ["Y1", "Y2", "Y4", "N2", "N1"],                  # 6: MASSIVE North-Center shield (LRT Pier sits cleanly on top!)
    ]
    # 3 TRUE 3D BLIND / DEAD-END ARRESTED HAIRLINE SPLITS stopping dead inside Bridge B's biggest slabs!
    blind_clefts_b = {
        # Blind 1 into HUGE Shard 1 (SW shield): slashes WSW from `(Y1->Y2)` & dies at `(-3.30, -1.25)`!
        1: [[(-0.70,  0.85, 0.038), (-1.50,  0.15, 0.024), (-2.40, -0.60, 0.013), (-3.28, -1.20, 0.006)]],
        # Blind 2 into Shard 4 (East-Mid Open Plant): juts East from `(Y2->Y3)` & dies at `(+4.05, -1.05)`!
        4: [[( 1.60, -1.45, 0.036), ( 2.45, -1.15, 0.021), ( 3.30, -1.45, 0.012), ( 4.05, -1.05, 0.006)]],
        # Blind 3 into MASSIVE Shard 6 (North-Center shield): darts NNW from `(Y2->Y4)` & dies at `(+0.15, +2.65)`!
        6: [[( 1.60,  0.45, 0.036), ( 1.05,  1.30, 0.022), ( 0.65,  2.05, 0.012), ( 0.15,  2.65, 0.006)]],
    }
    bolts_b = [
        (-4.66, -4.56), (-4.16, -4.56), (-4.66, -4.06),  # SW corner 3-bolt cluster
        (-4.66, -1.75), (-4.66, -0.55),                  # West unbroken shield pair
        ( 4.66, -4.56), ( 4.18, -4.56),                  # SE corner pair
        ( 4.66,  4.56), ( 4.16,  4.56), ( 4.66,  4.06),  # NE corner 3-bolt cluster
        ( 4.66, -0.45), ( 4.66,  0.80),                  # East Open-Plant pair
        (-4.66,  4.56), (-4.16,  4.56), (-4.66,  4.06),  # NW corner 3-bolt cluster
        (-0.85,  4.56),                                  # North single anchor
    ]
    return _build_organic_tectonic_plate(
        "SM_BridgeB_MetalRiftPlate_V7", hx, hz, nodes, outer_edges, crack_defs, cell_cycles,
        blind_clefts_b, bolts_b, bolt_uv=UV_MP_GALV_STEEL, seed_base=202682
    )


def main():
    os.makedirs(PROPS_V3_DIR, exist_ok=True)
    results = [
        build_bridge_a_silver_plate_v8(),
        build_bridge_b_silver_plate_v8(),
    ]
    out_json = os.path.join(SCRIPTS_V3_DIR, "report_v8_silver_bridges.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"V82_ORGANIC_SILVER_BRIDGES_COMPLETE: {len(results)} FBXs -> {out_json}")
    for r in results:
        print(f"  {r['name']:34s} | {r['tris']:5d} tris | {r['fbx_kb']:6.1f} KB | dims={r['dims_xyz']} | errs={len(r['qa_errors'])} {r['qa_errors']}")


if __name__ == "__main__":
    main()

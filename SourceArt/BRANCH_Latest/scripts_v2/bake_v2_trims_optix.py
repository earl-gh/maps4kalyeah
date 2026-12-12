r"""
BRANCH V2 Gate 2 — Stage A & B: Anti-Kuwahara Blender 5.3.1 Cycles OptiX
Geometry-Nodes Sculpted High-Poly Relief Trim & Subway-Tile Baker.

ZERO Kuwahara blur anywhere!
Outputs 2048x2048 raw OptiX bake buffers (BC_raw, N_raw, AO_raw, RMC_raw) to
SourceArt\BRANCH\scripts_v2\bake_raw\ for Stage C (form-following oriented gouache
brushwork, warm/cool cavity tinting, top-edge bevel highlights, ORM packing, and
2x2 linear downsampling into Unity Assets\_Project\Maps\BRANCH\Textures_V2\).

Obeys 100% of v2_uv_contract.json (synced 1:1 with @blender-tech #86 & @hero-props-artist).
"""

import json
import math
import os
import random
import time

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(SCRIPT_DIR, "bake_raw")
os.makedirs(RAW_DIR, exist_ok=True)

BAKE_RES = 2048
SAMPLES_BC = 16
SAMPLES_N = 16
SAMPLES_AO = 48
SAMPLES_RMC = 16


# ---------------------------------------------------------------------------
# Color & Array Helpers
# ---------------------------------------------------------------------------
def hex_to_srgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def srgb_to_lin_ch(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_lin(h):
    r, g, b = hex_to_srgb(h)
    return (srgb_to_lin_ch(r), srgb_to_lin_ch(g), srgb_to_lin_ch(b), 1.0)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_cycles_optix(samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    backend = "CPU"
    for b in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = b
            prefs.refresh_devices()
            gpus = [d for d in prefs.devices if d.type == b]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == b)
                sc.cycles.device = "GPU"
                backend = b
                break
        except Exception:
            continue
    if backend == "CPU":
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 2
    sc.cycles.diffuse_bounces = 1
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    # Clean white world for AO pass
    world = bpy.data.worlds.new("BakeWorld")
    sc.world = world
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs["Strength"].default_value = 1.0
    return backend


def create_bake_plane(name, width=4.0, height=4.0):
    bm = bmesh.new()
    v0 = bm.verts.new((0.0, 0.0, 0.0))
    v1 = bm.verts.new((width, 0.0, 0.0))
    v2 = bm.verts.new((width, height, 0.0))
    v3 = bm.verts.new((0.0, height, 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv = bm.loops.layers.uv.new("UVMap")
    coords = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, c in zip(f.loops, coords):
        loop[uv].uv = c
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new(name + "_BakeMat")
    ob.data.materials.append(mat)
    return ob


# ---------------------------------------------------------------------------
# Geometry Nodes Sculpted-Block Modifier (Blender 5.3 Native)
# ---------------------------------------------------------------------------
def build_gn_sculpted_block_group(name="GN_SculptedTrimBlock", amp=0.0085,
                                  vor_scale=6.5, noise_scale=3.8, steps=4.0,
                                  period_x=4.0, wrap_y=False, period_y=4.0):
    """Creates a Blender 5.3 Geometry Nodes modifier that carves hand-planed Riot
    mallet facets & organic chipped stone/wood relief seamlessly along X (and optionally Y)."""
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")

    n_pos = ng.nodes.new("GeometryNodeInputPosition")
    n_sep = ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(n_pos.outputs["Position"], n_sep.inputs["Vector"])

    # Seamless cylindrical coordinate along X (period_x)
    m_ax = ng.nodes.new("ShaderNodeMath"); m_ax.operation = "MULTIPLY"
    m_ax.inputs[1].default_value = 2.0 * math.pi / period_x
    ng.links.new(n_sep.outputs["X"], m_ax.inputs[0])

    n_cx = ng.nodes.new("ShaderNodeMath"); n_cx.operation = "COSINE"
    n_sx = ng.nodes.new("ShaderNodeMath"); n_sx.operation = "SINE"
    ng.links.new(m_ax.outputs[0], n_cx.inputs[0])
    ng.links.new(m_ax.outputs[0], n_sx.inputs[0])

    m_rx = ng.nodes.new("ShaderNodeMath"); m_rx.operation = "MULTIPLY"; m_rx.inputs[1].default_value = period_x / (2.0 * math.pi)
    m_ry = ng.nodes.new("ShaderNodeMath"); m_ry.operation = "MULTIPLY"; m_ry.inputs[1].default_value = period_x / (2.0 * math.pi)
    ng.links.new(n_cx.outputs[0], m_rx.inputs[0])
    ng.links.new(n_sx.outputs[0], m_ry.inputs[0])

    n_comb = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(m_rx.outputs[0], n_comb.inputs["X"])
    ng.links.new(m_ry.outputs[0], n_comb.inputs["Y"])
    if wrap_y:
        m_ay = ng.nodes.new("ShaderNodeMath"); m_ay.operation = "MULTIPLY"
        m_ay.inputs[1].default_value = 2.0 * math.pi / period_y
        ng.links.new(n_sep.outputs["Y"], m_ay.inputs[0])
        n_sy = ng.nodes.new("ShaderNodeMath"); n_sy.operation = "SINE"
        ng.links.new(m_ay.outputs[0], n_sy.inputs[0])
        m_sy = ng.nodes.new("ShaderNodeMath"); m_sy.operation = "MULTIPLY"; m_sy.inputs[1].default_value = period_y / (2.0 * math.pi)
        ng.links.new(n_sy.outputs[0], m_sy.inputs[0])
        ng.links.new(m_sy.outputs[0], n_comb.inputs["Z"])
    else:
        ng.links.new(n_sep.outputs["Y"], n_comb.inputs["Z"])

    # Voronoi DISTANCE_TO_EDGE -> stepped mallet planes / chipped chamfer facets!
    n_vor = ng.nodes.new("ShaderNodeTexVoronoi")
    n_vor.feature = "DISTANCE_TO_EDGE"
    n_vor.inputs["Scale"].default_value = vor_scale
    ng.links.new(n_comb.outputs["Vector"], n_vor.inputs["Vector"])

    n_step = ng.nodes.new("ShaderNodeMapRange")
    n_step.interpolation_type = "STEPPED"
    n_step.clamp = True
    n_step.inputs["From Min"].default_value = 0.0
    n_step.inputs["From Max"].default_value = 0.45
    n_step.inputs["To Min"].default_value = -0.65
    n_step.inputs["To Max"].default_value = 0.55
    n_step.inputs["Steps"].default_value = steps
    ng.links.new(n_vor.outputs["Distance"], n_step.inputs["Value"])

    # Broad organic low-freq undulation
    n_noise = ng.nodes.new("ShaderNodeTexNoise")
    n_noise.inputs["Scale"].default_value = noise_scale
    n_noise.inputs["Detail"].default_value = 2.0
    n_noise.inputs["Roughness"].default_value = 0.45
    ng.links.new(n_comb.outputs["Vector"], n_noise.inputs["Vector"])

    n_nmap = ng.nodes.new("ShaderNodeMapRange")
    n_nmap.clamp = True
    n_nmap.inputs["From Min"].default_value = 0.25
    n_nmap.inputs["From Max"].default_value = 0.75
    n_nmap.inputs["To Min"].default_value = -0.5
    n_nmap.inputs["To Max"].default_value = 0.5
    ng.links.new(n_noise.outputs["Fac"], n_nmap.inputs["Value"])

    # Combine stepped facets (65%) + organic undulation (35%)
    n_mix = ng.nodes.new("ShaderNodeMix")
    n_mix.data_type = "FLOAT"
    n_mix.inputs["Factor"].default_value = 0.35
    ng.links.new(n_step.outputs["Result"], n_mix.inputs["A"])
    ng.links.new(n_nmap.outputs["Result"], n_mix.inputs["B"])

    # Scale displacement by amp and mask by SculptMask attribute (stored on verts, 0..1)
    n_attr = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n_attr.data_type = "FLOAT"
    n_attr.inputs["Name"].default_value = "SculptMask"

    m_amp = ng.nodes.new("ShaderNodeMath"); m_amp.operation = "MULTIPLY"
    m_amp.inputs[1].default_value = amp
    ng.links.new(n_mix.outputs["Result"], m_amp.inputs[0])

    m_masked = ng.nodes.new("ShaderNodeMath"); m_masked.operation = "MULTIPLY"
    ng.links.new(m_amp.outputs[0], m_masked.inputs[0])
    ng.links.new(n_attr.outputs["Attribute"], m_masked.inputs[1])

    # Displace along face normal
    n_norm = ng.nodes.new("GeometryNodeInputNormal")
    v_scale = ng.nodes.new("ShaderNodeVectorMath")
    v_scale.operation = "SCALE"
    ng.links.new(n_norm.outputs["Normal"], v_scale.inputs[0])
    ng.links.new(m_masked.outputs[0], v_scale.inputs["Scale"])

    n_setpos = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(n_in.outputs["Geometry"], n_setpos.inputs["Geometry"])
    ng.links.new(v_scale.outputs["Vector"], n_setpos.inputs["Offset"])

    ng.links.new(n_setpos.outputs["Geometry"], n_out.inputs["Geometry"])
    return ng


# ---------------------------------------------------------------------------
# High-Poly Sculpted Geometry Primitives (BMesh w/ Bevels, Tilt & BlockID!)
# ---------------------------------------------------------------------------
def ensure_layers(bm):
    l_bid = bm.verts.layers.float.get("BlockID") or bm.verts.layers.float.new("BlockID")
    l_smask = bm.verts.layers.float.get("SculptMask") or bm.verts.layers.float.new("SculptMask")
    return l_bid, l_smask


def add_sculpted_block(bm, x0, x1, y0, y1, z0, z1, mat_idx=0,
                       bevel_w=0.016, bevel_segs=2, subdiv=2,
                       tilt_deg=0.0, block_id=0.5, sculpt_mask=1.0,
                       rng=None, chip_corners=0.0):
    """Build a genuine beveled, subdivided, subtly tilted block with per-block ID & optional corner chips."""
    l_bid, l_smask = ensure_layers(bm)
    dx, dy, dz = max(x1 - x0, 1e-4), max(y1 - y0, 1e-4), max(z1 - z0, 1e-4)
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)

    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    edges = list({e for v in verts for e in v.link_edges})
    faces = list({f for v in verts for f in v.link_faces})

    for v in verts:
        v.co.x *= dx
        v.co.y *= dy
        v.co.z *= dz

    # Real 1.5-3cm wide stylized bevel on top & vertical edges!
    bw = min(bevel_w, dx * 0.28, dy * 0.28, dz * 0.42)
    if bw > 0.0015:
        bres = bmesh.ops.bevel(
            bm, geom=edges, offset=bw, offset_type="OFFSET",
            segments=bevel_segs, profile=0.55, affect="EDGES", clamp_overlap=True
        )
        all_f = ({f for f in faces if f.is_valid}
                 | {f for f in bres.get("faces", []) if f.is_valid}
                 | {f for v in bres.get("verts", []) if v.is_valid for f in v.link_faces if f.is_valid})
        all_v = {v for f in all_f for v in f.verts}
    else:
        all_v = {v for v in verts if v.is_valid}
        all_f = {f for f in faces if f.is_valid}

    # Subdivide for GN mallet facet sculpting
    if subdiv > 0:
        all_e = list({e for f in all_f if f.is_valid for e in f.edges if e.is_valid})
        sres = bmesh.ops.subdivide_edges(bm, edges=all_e, cuts=subdiv, use_grid_fill=True)
        all_f = ({f for f in all_f if f.is_valid}
                 | {g for g in sres.get("geom", []) if isinstance(g, bmesh.types.BMFace) and g.is_valid})
        all_v = {v for f in all_f for v in f.verts}

    # Organic chipped corner plane knock-off (like Ascent A Main stones!)
    if chip_corners > 0.0 and rng is not None:
        hx, hy = dx * 0.5, dy * 0.5
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                if rng.random() < chip_corners:
                    chip_r = rng.uniform(0.025, 0.065)
                    chip_d = rng.uniform(0.008, 0.022)
                    for v in all_v:
                        if v.co.z > 0.0:
                            dist = math.hypot(v.co.x - sx * hx, v.co.y - sy * hy)
                            if dist < chip_r:
                                t = 1.0 - dist / chip_r
                                v.co.z -= chip_d * t
                                v.co.x -= sx * chip_d * 0.55 * t
                                v.co.y -= sy * chip_d * 0.55 * t

    # Subtle per-block pitch/roll tilt so specular breaks organically across blocks
    rot_m = Matrix.Identity(4)
    if tilt_deg > 0.0 and rng is not None:
        rx = math.radians(rng.uniform(-tilt_deg, tilt_deg))
        ry = math.radians(rng.uniform(-tilt_deg, tilt_deg))
        rot_m = Euler((rx, ry, 0.0), "XYZ").to_matrix().to_4x4()

    for v in all_v:
        p = rot_m @ v.co
        v.co = Vector((p.x + cx, p.y + cy, p.z + cz))
        v[l_bid] = float(block_id)
        # Keep bottom vertices fixed; sculpt upper/visible faces
        v[l_smask] = float(sculpt_mask) if v.co.z > z0 + dz * 0.15 else 0.0

    for f in all_f:
        f.material_index = mat_idx
        f.smooth = True


def add_cylinder_y(bm, cx, y0, y1, cz, radius, segs=14, mat_idx=0,
                   block_id=0.5, sculpt_mask=0.35, tilt_x=0.0):
    l_bid, l_smask = ensure_layers(bm)
    dy = max(y1 - y0, 1e-4)
    cy = 0.5 * (y0 + y1)
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=dy
    )
    verts = res["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    rot = Euler((math.pi * 0.5 + tilt_x, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    for v in verts:
        p = rot @ v.co
        v.co = Vector((p.x + cx, p.y + cy, p.z + cz))
        v[l_bid] = float(block_id)
        v[l_smask] = float(sculpt_mask)
    for f in faces:
        f.material_index = mat_idx
        f.smooth = True


def add_cylinder_x(bm, x0, x1, cy, cz, radius, segs=12, mat_idx=0,
                   block_id=0.5, sculpt_mask=0.15):
    l_bid, l_smask = ensure_layers(bm)
    dx = max(x1 - x0, 1e-4)
    cx = 0.5 * (x0 + x1)
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=dx
    )
    verts = res["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    rot = Euler((0.0, math.pi * 0.5, 0.0), "XYZ").to_matrix().to_4x4()
    for v in verts:
        p = rot @ v.co
        v.co = Vector((p.x + cx, p.y + cy, p.z + cz))
        v[l_bid] = float(block_id)
        v[l_smask] = float(sculpt_mask)
    for f in faces:
        f.material_index = mat_idx
        f.smooth = True


def add_cylinder_z(bm, cx, cy, z0, z1, radius, segs=10, mat_idx=0,
                   block_id=0.5, sculpt_mask=0.0):
    l_bid, l_smask = ensure_layers(bm)
    dz = max(z1 - z0, 1e-4)
    cz = 0.5 * (z0 + z1)
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=dz
    )
    verts = res["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    for v in verts:
        v.co = Vector((v.co.x + cx, v.co.y + cy, v.co.z + cz))
        v[l_bid] = float(block_id)
        v[l_smask] = float(sculpt_mask)
    for f in faces:
        f.material_index = mat_idx
        f.smooth = True


def add_corrugated_sheet(bm, x0, x1, y0, y1, z_base, amp, n_waves,
                         mat_idx=0, block_id=0.5, sculpt_mask=0.12):
    """Build genuine SOLID watertight sinusoidal corrugated yero metal slab (>= 115mm pitch!)
    so recalc_face_normals ALWAYS points +Z upward cleanly!"""
    l_bid, l_smask = ensure_layers(bm)
    nx = n_waves * 8
    ny = 12
    top_grid = []
    bot_grid = []
    thick = 0.018
    for iy in range(ny + 1):
        v_t = iy / ny
        y = y0 + v_t * (y1 - y0)
        trow, brow = [], []
        for ix in range(nx + 1):
            u_t = ix / nx
            x = x0 + u_t * (x1 - x0)
            z = z_base + amp * (0.5 + 0.5 * math.sin(u_t * n_waves * 2.0 * math.pi))
            vt = bm.verts.new((x, y, z))
            vt[l_bid] = float(block_id)
            vt[l_smask] = float(sculpt_mask)
            trow.append(vt)
            vb = bm.verts.new((x, y, z - thick))
            vb[l_bid] = float(block_id)
            vb[l_smask] = 0.0
            brow.append(vb)
        top_grid.append(trow)
        bot_grid.append(brow)
    # Top faces (+Z winding) and Bottom faces (-Z winding)
    for iy in range(ny):
        for ix in range(nx):
            ft = bm.faces.new((top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix]))
            ft.material_index = mat_idx
            ft.smooth = True
            fb = bm.faces.new((bot_grid[iy][ix], bot_grid[iy + 1][ix], bot_grid[iy + 1][ix + 1], bot_grid[iy][ix + 1]))
            fb.material_index = mat_idx
            fb.smooth = False
    # Seal all 4 perimeter rims so the sheet is 100% closed manifold!
    for ix in range(nx):
        for r_y, flip in ((0, False), (ny, True)):
            a, b, c, d = bot_grid[r_y][ix], bot_grid[r_y][ix + 1], top_grid[r_y][ix + 1], top_grid[r_y][ix]
            f = bm.faces.new((a, d, c, b) if flip else (a, b, c, d))
            f.material_index = mat_idx
    for iy in range(ny):
        for r_x, flip in ((0, True), (nx, False)):
            a, b, c, d = bot_grid[iy][r_x], bot_grid[iy + 1][r_x], top_grid[iy + 1][r_x], top_grid[iy][r_x]
            f = bm.faces.new((a, d, c, b) if flip else (a, b, c, d))
            f.material_index = mat_idx


def add_torn_plaster_skin(bm, x0, x1, y0, y1, z_base, z_top, mat_idx=0,
                          nx=128, ny=28, period_x=4.0, block_id=0.5):
    """Sculpt a real 3D plaster layer with an organic jagged torn edge exposing recessed brick below!
    Has a thick beveled torn lip so Cycles bakes a genuine sunlit plaster rim + real brick drop shadow!"""
    l_bid, l_smask = ensure_layers(bm)
    def tear_y(x):
        # Seamless periodic jagged hand-chipped tear curve across X in [0, 4.0]
        a = 2.0 * math.pi * x / period_x
        w = (0.34
             + 0.14 * math.sin(a * 1.0 + 0.4)
             + 0.08 * math.cos(a * 2.0 - 0.7)
             + 0.055 * math.sin(a * 3.0 + 1.3)
             + 0.032 * math.cos(a * 5.0 + 0.2)
             + 0.018 * math.sin(a * 9.0 - 0.9))
        return y0 + np.clip(w, 0.14, 0.74) * (y1 - y0)

    top_grid = []
    bot_grid = []
    # Build plaster covering [tear_y(x) .. y1] with a clean stepped beveled lip along tear_y(x)
    for iy in range(ny + 1):
        t_y = iy / ny
        row_t = []
        row_b = []
        for ix in range(nx + 1):
            x = x0 + (ix / nx) * (x1 - x0)
            ty = tear_y(x)
            y = ty + t_y * (y1 - ty)
            # Bevel profile along the torn edge (first 2 rows slope smoothly up to z_top)
            if iy == 0:
                z = z_base
            elif iy == 1:
                z = z_base + (z_top - z_base) * 0.82
            else:
                z = z_top
            vt = bm.verts.new((x, y, z))
            vt[l_bid] = float(block_id)
            vt[l_smask] = 0.25 if iy >= 2 else 0.05
            row_t.append(vt)
            if iy == 0:
                vb = bm.verts.new((x, y, z_base - 0.015))
                vb[l_bid] = float(block_id)
                vb[l_smask] = 0.0
                row_b.append(vb)
        top_grid.append(row_t)
        if iy == 0:
            bot_grid = row_b

    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((top_grid[iy][ix], top_grid[iy][ix + 1],
                              top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix]))
            f.material_index = mat_idx
            f.smooth = True

    # Skirt down from torn edge to brick backing so zero ray leaks
    for ix in range(nx):
        f = bm.faces.new((bot_grid[ix], bot_grid[ix + 1], top_grid[0][ix + 1], top_grid[0][ix]))
        f.material_index = mat_idx
        f.smooth = False


# ---------------------------------------------------------------------------
# Multi-Pass Cycles Material Builder (BC + Normal + Roughness/Metallic/Curvature!)
# ---------------------------------------------------------------------------
def make_sculpt_mat(name, ramp_hexes, roughness=0.80, metallic=0.0,
                    bevel_radius=0.012, noise_scale=4.0, rough_var=0.06,
                    period_x=4.0):
    """
    Build a dual-mode Cycles shader for high-poly relief boards:
      - Normal pass uses ShaderNodeBevel -> Principled Normal.
      - BC pass switches Surface to Emission(multi-stop per-block ramp + broad wash).
      - RMC pass switches Surface to Emission((Roughness, Metallic, CurvatureMask)).
    """
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Seamless cylindrical coord along X
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])

    m_ang = nt.nodes.new("ShaderNodeMath"); m_ang.operation = "MULTIPLY"
    m_ang.inputs[1].default_value = 2.0 * math.pi / period_x
    nt.links.new(sep.outputs["X"], m_ang.inputs[0])
    n_c = nt.nodes.new("ShaderNodeMath"); n_c.operation = "COSINE"
    n_s = nt.nodes.new("ShaderNodeMath"); n_s.operation = "SINE"
    nt.links.new(m_ang.outputs[0], n_c.inputs[0])
    nt.links.new(m_ang.outputs[0], n_s.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(n_c.outputs[0], comb.inputs["X"])
    nt.links.new(n_s.outputs[0], comb.inputs["Y"])
    nt.links.new(sep.outputs["Y"], comb.inputs["Z"])

    # Per-block BlockID attribute + subtle noise wash
    attr_bid = nt.nodes.new("ShaderNodeAttribute")
    attr_bid.attribute_name = "BlockID"

    n_noise = nt.nodes.new("ShaderNodeTexNoise")
    n_noise.inputs["Scale"].default_value = noise_scale
    n_noise.inputs["Detail"].default_value = 2.5
    n_noise.inputs["Roughness"].default_value = 0.45
    nt.links.new(comb.outputs["Vector"], n_noise.inputs["Vector"])

    # Mix 78% per-block ID + 22% broad organic noise -> 5-stop stylized ColorRamp!
    mix_id = nt.nodes.new("ShaderNodeMix")
    mix_id.data_type = "FLOAT"
    mix_id.inputs["Factor"].default_value = 0.22
    nt.links.new(attr_bid.outputs["Fac"], mix_id.inputs["A"])
    nt.links.new(n_noise.outputs["Fac"], mix_id.inputs["B"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "LINEAR"
    n_stops = len(ramp_hexes)
    while len(cr.elements) > 2:
        cr.elements.remove(cr.elements[-1])
    for idx, hx in enumerate(ramp_hexes):
        pos = idx / max(n_stops - 1, 1)
        if idx < 2:
            el = cr.elements[idx]
            el.position = pos
        else:
            el = cr.elements.new(pos)
        el.color = hex_to_lin(hx)
    nt.links.new(mix_id.outputs["Result"], ramp.inputs["Fac"])

    # Bevel node -> tangent normal AND curvature mask!
    n_bev = nt.nodes.new("ShaderNodeBevel")
    n_bev.samples = 8
    n_bev.inputs["Radius"].default_value = bevel_radius
    nt.links.new(n_bev.outputs["Normal"], bsdf.inputs["Normal"])

    # Curvature mask = clamp((1 - dot(BevelNormal, TrueNormal)) * 6.0, 0, 1)
    v_dot = nt.nodes.new("ShaderNodeVectorMath"); v_dot.operation = "DOT_PRODUCT"
    nt.links.new(n_bev.outputs["Normal"], v_dot.inputs[0])
    nt.links.new(geo.outputs["True Normal"], v_dot.inputs[1])

    m_curv = nt.nodes.new("ShaderNodeMapRange")
    m_curv.clamp = True
    m_curv.inputs["From Min"].default_value = 0.996
    m_curv.inputs["From Max"].default_value = 0.78
    m_curv.inputs["To Min"].default_value = 0.0
    m_curv.inputs["To Max"].default_value = 1.0
    nt.links.new(v_dot.outputs["Value"], m_curv.inputs["Value"])

    # Roughness with subtle natural noise variation
    m_rvar = nt.nodes.new("ShaderNodeMapRange")
    m_rvar.clamp = True
    m_rvar.inputs["From Min"].default_value = 0.25
    m_rvar.inputs["From Max"].default_value = 0.75
    m_rvar.inputs["To Min"].default_value = max(0.05, roughness - rough_var)
    m_rvar.inputs["To Max"].default_value = min(0.98, roughness + rough_var)
    nt.links.new(n_noise.outputs["Fac"], m_rvar.inputs["Value"])

    # Pack RMC (R=Roughness, G=Metallic, B=Curvature) -> Emission node
    comb_rmc = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(m_rvar.outputs["Result"], comb_rmc.inputs["Red"])
    comb_rmc.inputs["Green"].default_value = float(metallic)
    nt.links.new(m_curv.outputs["Result"], comb_rmc.inputs["Blue"])

    em_bc = nt.nodes.new("ShaderNodeEmission")
    em_bc.name = "EM_BC"
    em_bc.inputs["Strength"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], em_bc.inputs["Color"])

    em_rmc = nt.nodes.new("ShaderNodeEmission")
    em_rmc.name = "EM_RMC"
    em_rmc.inputs["Strength"].default_value = 1.0
    nt.links.new(comb_rmc.outputs["Color"], em_rmc.inputs["Color"])

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.name = "BSDF_MAIN"
    out.name = "OUT_MAIN"
    return mat


def switch_materials_mode(mats, mode):
    """Switch all high-poly materials cleanly between 'BSDF', 'BC', and 'RMC'."""
    for mat in mats:
        nt = mat.node_tree
        out = nt.nodes.get("OUT_MAIN")
        if mode == "BSDF":
            src = nt.nodes.get("BSDF_MAIN").outputs["BSDF"]
        elif mode == "BC":
            src = nt.nodes.get("EM_BC").outputs["Emission"]
        elif mode == "RMC":
            src = nt.nodes.get("EM_RMC").outputs["Emission"]
        else:
            raise ValueError(mode)
        for lnk in list(out.inputs["Surface"].links):
            nt.links.remove(lnk)
        nt.links.new(src, out.inputs["Surface"])


def finalize_high_poly_with_gn(name, bm, mats, gn_group=None, seamless_x=True,
                               seamless_y=False, width=4.0, height=4.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)

    if gn_group is not None:
        mod = ob.modifiers.new("SculptTrim", "NODES")
        mod.node_group = gn_group

    objs = [ob]
    shifts = []
    if seamless_x:
        shifts.extend([(-width, 0.0), (width, 0.0)])
    if seamless_y:
        shifts.extend([(0.0, -height), (0.0, height)])
        if seamless_x:
            shifts.extend([(-width, -height), (width, -height), (-width, height), (width, height)])

    for idx, (sx, sy) in enumerate(shifts):
        dup = ob.copy()
        dup.name = f"{name}_wrap_{idx}"
        dup.location = (sx, sy, 0.0)
        bpy.context.scene.collection.objects.link(dup)
        objs.append(dup)
    return objs


def run_bake_pass(low, highs, bake_type, res_w, res_h, samples, colorspace="Non-Color",
                  ray_extrusion=0.28, max_ray_dist=0.55):
    sc = bpy.context.scene
    sc.cycles.samples = samples
    bake = sc.render.bake
    bake.use_selected_to_active = True
    bake.cage_extrusion = ray_extrusion
    bake.max_ray_distance = max_ray_dist
    bake.margin = 0
    bake.target = "IMAGE_TEXTURES"
    bake.use_clear = True
    if bake_type == "NORMAL":
        bake.normal_space = "TANGENT"
        bake.normal_r = "POS_X"
        bake.normal_g = "POS_Y"  # Strict OpenGL Y+
        bake.normal_b = "POS_Z"

    img = bpy.data.images.new("__BakePass", res_w, res_h, alpha=False, float_buffer=True)
    img.colorspace_settings.name = colorspace

    mat = low.data.materials[0]
    nt = mat.node_tree
    nt.nodes.clear()
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = img
    ti.select = True
    nt.nodes.active = ti

    bpy.ops.object.select_all(action="DESELECT")
    for h in highs:
        h.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low

    r = bpy.ops.object.bake(type=bake_type)
    if r != {"FINISHED"}:
        raise RuntimeError(f"Cycles bake failed for {bake_type}: {r}")

    buf = np.empty(res_w * res_h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape(res_h, res_w, 4).copy()
    bpy.data.images.remove(img)
    return arr


def bake_4pass_board(tag, low, highs, mats, res_w=BAKE_RES, res_h=BAKE_RES):
    t0 = time.time()
    # 1. BC linear emission
    switch_materials_mode(mats, "BC")
    bc_lin = run_bake_pass(low, highs, "EMIT", res_w, res_h, SAMPLES_BC, colorspace="Non-Color")
    # 2. Normal OpenGL Y+
    switch_materials_mode(mats, "BSDF")
    n_lin = run_bake_pass(low, highs, "NORMAL", res_w, res_h, SAMPLES_N, colorspace="Non-Color")
    # 3. High-Poly Micro-AO (Cycles raytraced)
    ao_lin = run_bake_pass(low, highs, "AO", res_w, res_h, SAMPLES_AO, colorspace="Non-Color")
    # 4. Roughness / Metallic / Curvature packed linear
    switch_materials_mode(mats, "RMC")
    rmc_lin = run_bake_pass(low, highs, "EMIT", res_w, res_h, SAMPLES_RMC, colorspace="Non-Color")

    out_npz = os.path.join(RAW_DIR, f"{tag}_raw.npz")
    np.savez_compressed(
        out_npz,
        bc_lin=bc_lin[..., :3].astype(np.float16),
        n_lin=n_lin[..., :3].astype(np.float16),
        ao_lin=ao_lin[..., 0].astype(np.float16),
        rmc_lin=rmc_lin[..., :3].astype(np.float16),
    )
    print(f"[OPTIX] Baked 4-pass {tag} ({res_w}x{res_h}) -> {out_npz} in {time.time() - t0:.1f}s")
    return out_npz


# ---------------------------------------------------------------------------
# BOARD 1: T_Trim_1896_Colonial (Exact @blender-tech #86 V-Bands!)
#   stone(0.00-0.16), stucco_peel(0.16-0.32), moldura_zocalo(0.32-0.44),
#   narra(0.44-0.58), capiz_ventanilla(0.58-0.74), terracotta_teja(0.74-0.88),
#   iron_alulod(0.88-0.96), brass_bevel(0.96-1.00)
# ---------------------------------------------------------------------------
def bake_trim_1896():
    clear_scene()
    backend = setup_cycles_optix(SAMPLES_BC)
    print(f"[OPTIX] T_Trim_1896_Colonial backend={backend}")
    low = create_bake_plane("BakePlane_1896", 4.0, 4.0)
    rng = random.Random(1896)

    mats = [
        # 0: Guadalupe adobe / piedra china (5-stop warm sand/rose/ochre/stone drift!)
        make_sculpt_mat("M_Adobe1896", ["#9D8E82", "#B69179", "#C5A07B", "#BA9064", "#CFBA9A"],
                        roughness=0.74, metallic=0.0, bevel_radius=0.014, noise_scale=3.2),
        # 1: Warm mortar / plaster cavity backing (warm umber-sand, NEVER black!)
        make_sculpt_mat("M_Mortar1896", ["#7D6352", "#8C705B", "#9A7E68"],
                        roughness=0.92, metallic=0.0, bevel_radius=0.006, noise_scale=5.0),
        # 2: Calm Band-2 honey-cream limewash stucco skin
        make_sculpt_mat("M_Stucco1896", ["#C7B59B", "#D1C0A5", "#D8C8AE", "#CBB99F"],
                        roughness=0.88, metallic=0.0, bevel_radius=0.010, noise_scale=2.2),
        # 3: Handmade terracotta ladrillo brick exposed under torn plaster
        make_sculpt_mat("M_Ladrillo1896", ["#834231", "#964E38", "#A65A40", "#8D4834", "#B0654A"],
                        roughness=0.84, metallic=0.0, bevel_radius=0.008, noise_scale=4.5),
        # 4: Battered zocalo & carved colonial stone moldura / cornice
        make_sculpt_mat("M_Moldura1896", ["#A89886", "#B7A692", "#C4B39E", "#B09F8C"],
                        roughness=0.78, metallic=0.0, bevel_radius=0.012, noise_scale=3.0),
        # 5: Carved dark varnished narra hardwood (R=0.55!)
        make_sculpt_mat("M_Narra1896", ["#4B2E1F", "#593826", "#66412D", "#523322", "#6E4833"],
                        roughness=0.55, metallic=0.0, bevel_radius=0.009, noise_scale=6.0),
        # 6: 9cm pearlescent capiz oyster shell pane (R=0.38!)
        make_sculpt_mat("M_Capiz1896", ["#CFC2A8", "#DBD0B8", "#E3D8C2", "#D5C9B0"],
                        roughness=0.38, metallic=0.0, bevel_radius=0.004, noise_scale=5.0),
        # 7: Clay teja Spanish terracotta barrel roof tiles
        make_sculpt_mat("M_Teja1896", ["#8D4B36", "#A2583F", "#B56749", "#98513A", "#BF7454"],
                        roughness=0.76, metallic=0.0, bevel_radius=0.010, noise_scale=3.6),
        # 8: Oxidized charcoal wrought iron (M=0.75, R=0.48!)
        make_sculpt_mat("M_WroughtIron", ["#333842", "#3C424E", "#464D5A"],
                        roughness=0.48, metallic=0.75, bevel_radius=0.007, noise_scale=4.5),
        # 9: Galvanized weathered alulod gutter zinc (M=0.60, R=0.50!)
        make_sculpt_mat("M_AlulodZinc", ["#7D858E", "#8B939C", "#959DA6"],
                        roughness=0.50, metallic=0.60, bevel_radius=0.006, noise_scale=4.0),
        # 10: Aged brushed brass farol / hardware (M=0.80, R=0.36!)
        make_sculpt_mat("M_AgedBrass", ["#A68340", "#BA954C", "#CAAB5F"],
                        roughness=0.36, metallic=0.80, bevel_radius=0.007, noise_scale=4.0),
    ]

    bm = bmesh.new()
    # Continuous mortar backing slab behind entire 4x4m board
    add_sculpted_block(bm, -0.05, 4.05, -0.05, 4.05, -0.03, 0.012, mat_idx=1,
                       bevel_w=0.0, subdiv=0, sculpt_mask=0.0)

    # ---- BAND 1: stone (V 0.00 - 0.16 -> Y 0.00 - 0.64 m) ----
    # 3 running-bond courses of sculpted Guadalupe adobe / piedra china blocks w/ corner chips & tilt!
    courses = [
        (0.012, 0.210, 7, 0.00),
        (0.224, 0.422, 6, 0.34),
        (0.436, 0.628, 7, 0.16),
    ]
    for y0, y1, count, shift in courses:
        bw = 4.0 / count
        for i in range(count):
            x0 = (i * bw + shift) % 4.0
            x1 = x0 + bw - 0.018
            zv = rng.uniform(0.058, 0.074)
            bid = rng.random()
            if x1 <= 4.0:
                add_sculpted_block(bm, x0, x1, y0, y1, 0.008, zv, mat_idx=0,
                                   bevel_w=0.018, bevel_segs=2, subdiv=2,
                                   tilt_deg=1.1, block_id=bid, sculpt_mask=1.0,
                                   rng=rng, chip_corners=0.32)
            else:
                add_sculpted_block(bm, x0, 4.0 + (x1 - 4.0), y0, y1, 0.008, zv, mat_idx=0,
                                   bevel_w=0.018, bevel_segs=2, subdiv=2,
                                   tilt_deg=1.1, block_id=bid, sculpt_mask=1.0,
                                   rng=rng, chip_corners=0.32)

    # ---- BAND 2: stucco_peel (V 0.16 - 0.32 -> Y 0.64 - 1.28 m) ----
    # Recessed terracotta ladrillo brick bed + 3D sculpted torn plaster skin overlapping from top!
    add_sculpted_block(bm, 0.0, 4.0, 0.64, 1.28, 0.005, 0.022, mat_idx=1,
                       bevel_w=0.0, subdiv=0, sculpt_mask=0.0)
    brick_h = 0.088
    n_brows = 7
    for r in range(n_brows):
        by0 = 0.646 + r * brick_h
        by1 = min(1.274, by0 + brick_h - 0.012)
        nb = 15
        bw = 4.0 / nb
        sh = (bw * 0.5) if (r % 2 == 1) else 0.0
        for i in range(nb):
            bx0 = (i * bw + sh) % 4.0
            bx1 = bx0 + bw - 0.013
            bz = rng.uniform(0.044, 0.054)
            bid = rng.random()
            add_sculpted_block(bm, bx0, bx1, by0, by1, 0.016, bz, mat_idx=3,
                               bevel_w=0.008, bevel_segs=1, subdiv=1,
                               tilt_deg=0.9, block_id=bid, sculpt_mask=0.55,
                               rng=rng, chip_corners=0.20)
    # Torn 3D limewash plaster skin hovering over top half of the bricks (real lip shadow + highlight!)
    add_torn_plaster_skin(bm, 0.0, 4.0, 0.64, 1.28, z_base=0.042, z_top=0.082, mat_idx=2,
                          nx=140, ny=24, period_x=4.0, block_id=0.45)

    # ---- BAND 3: moldura_zocalo (V 0.32 - 0.44 -> Y 1.28 - 1.76 m) ----
    # Lower half (Y 1.28-1.48): Battered 45-deg zocalo drip bevel + shadow groove
    add_sculpted_block(bm, 0.0, 4.0, 1.28, 1.76, 0.01, 0.045, mat_idx=4,
                       bevel_w=0.006, subdiv=1, sculpt_mask=0.25)
    # Sloped drip water-table (chamfered stone courses every 0.8m)
    for i in range(5):
        sx0, sx1 = i * 0.80 + 0.008, (i + 1) * 0.80 - 0.008
        add_sculpted_block(bm, sx0, sx1, 1.295, 1.445, 0.035, 0.110, mat_idx=4,
                           bevel_w=0.026, bevel_segs=2, subdiv=2,
                           tilt_deg=0.4, block_id=rng.random(), sculpt_mask=0.65, rng=rng, chip_corners=0.18)
    # Upper half (Y 1.48-1.76): Stepped colonial stone cornice & dentil teeth
    add_sculpted_block(bm, 0.0, 4.0, 1.48, 1.54, 0.04, 0.085, mat_idx=4, bevel_w=0.010, subdiv=1, sculpt_mask=0.3)
    add_sculpted_block(bm, 0.0, 4.0, 1.66, 1.75, 0.04, 0.118, mat_idx=4, bevel_w=0.014, subdiv=1, sculpt_mask=0.35)
    for i in range(20):
        dx0 = i * 0.20 + 0.035
        add_sculpted_block(bm, dx0, dx0 + 0.11, 1.55, 1.65, 0.045, 0.112, mat_idx=4,
                           bevel_w=0.010, bevel_segs=2, subdiv=1, block_id=rng.random(), sculpt_mask=0.45)

    # ---- BAND 4: narra (V 0.44 - 0.58 -> Y 1.76 - 2.32 m) ----
    # Carved dark varnished narra beams, chamfered rails & mensula scroll corbels
    add_sculpted_block(bm, 0.0, 4.0, 1.76, 2.32, 0.01, 0.046, mat_idx=5, bevel_w=0.006, subdiv=1, sculpt_mask=0.25)
    # 3 longitudinal carved hardwood planks/rails
    for py0, py1, pz in [(1.775, 1.935, 0.092), (1.955, 2.125, 0.086), (2.145, 2.305, 0.096)]:
        for seg in range(2):
            add_sculpted_block(bm, seg * 2.0 + 0.006, (seg + 1) * 2.0 - 0.006, py0, py1, 0.04, pz,
                               mat_idx=5, bevel_w=0.012, bevel_segs=2, subdiv=2,
                               tilt_deg=0.3, block_id=rng.random(), sculpt_mask=0.40, rng=rng)
    # Carved mensula corbel brackets spaced every 0.50m
    for i in range(8):
        bx = i * 0.50 + 0.18
        add_sculpted_block(bm, bx, bx + 0.13, 1.78, 2.30, 0.075, 0.138, mat_idx=5,
                           bevel_w=0.014, bevel_segs=2, subdiv=2, block_id=rng.random(), sculpt_mask=0.45)
        add_cylinder_x(bm, bx + 0.01, bx + 0.12, 1.84, 0.132, 0.024, segs=10, mat_idx=5, block_id=0.7)
        add_cylinder_x(bm, bx + 0.01, bx + 0.12, 2.24, 0.132, 0.024, segs=10, mat_idx=5, block_id=0.7)

    # ---- BAND 5: capiz_ventanilla (V 0.58 - 0.74 -> Y 2.32 - 2.96 m) ----
    # Lower sub-band (Y 2.32 - 2.60): Turned narra ventanilla balusters + slatted persianas louvers!
    add_sculpted_block(bm, 0.0, 4.0, 2.32, 2.60, 0.008, 0.026, mat_idx=5, bevel_w=0.0, subdiv=0, sculpt_mask=0.0, block_id=0.05)
    add_sculpted_block(bm, 0.0, 4.0, 2.32, 2.365, 0.024, 0.095, mat_idx=5, bevel_w=0.008, subdiv=1, sculpt_mask=0.2)
    add_sculpted_block(bm, 0.0, 4.0, 2.56, 2.605, 0.024, 0.095, mat_idx=5, bevel_w=0.008, subdiv=1, sculpt_mask=0.2)
    # Left half (X 0..2): Angled wooden persianas shutter louvers
    for k in range(7):
        ly = 2.375 + k * 0.026
        add_sculpted_block(bm, 0.02, 1.98, ly, ly + 0.019, 0.032, 0.072, mat_idx=5,
                           bevel_w=0.004, bevel_segs=1, subdiv=0, block_id=0.4 + 0.05 * k, sculpt_mask=0.1)
    # Right half (X 2..4): Turned narra ventanilla balusters + rings
    for i in range(14):
        cx = 2.07 + i * (1.86 / 13.0)
        add_cylinder_y(bm, cx, 2.36, 2.57, 0.058, 0.022, segs=12, mat_idx=5, block_id=rng.random(), sculpt_mask=0.15)
        add_cylinder_y(bm, cx, 2.44, 2.49, 0.062, 0.030, segs=12, mat_idx=5, block_id=0.75, sculpt_mask=0.15)
    # Upper sub-band (Y 2.60 - 2.96): Authentic 9cm pearlescent capiz oyster lattice!
    add_sculpted_block(bm, 0.0, 4.0, 2.60, 2.96, 0.012, 0.044, mat_idx=6, bevel_w=0.0, subdiv=0, sculpt_mask=0.05)
    # Subtle recessed capiz oyster square tiles (36 cols x 3 rows -> ~11cm world, 9cm visual pane!)
    n_cpx = 32
    cw = 4.0 / n_cpx
    for r in range(3):
        cy0 = 2.625 + r * 0.105
        cy1 = cy0 + 0.088
        for i in range(n_cpx):
            add_sculpted_block(bm, i * cw + 0.010, (i + 1) * cw - 0.010, cy0, cy1, 0.036, 0.054,
                               mat_idx=6, bevel_w=0.005, bevel_segs=1, subdiv=0,
                               block_id=rng.random(), sculpt_mask=0.10)
    # Dark narra muntin lattice grid proudly framing every capiz pane
    add_sculpted_block(bm, 0.0, 4.0, 2.925, 2.96, 0.03, 0.095, mat_idx=5, bevel_w=0.006, subdiv=0, sculpt_mask=0.15)
    for r in range(1, 3):
        ry = 2.605 + r * 0.105
        add_sculpted_block(bm, 0.0, 4.0, ry, ry + 0.020, 0.038, 0.082, mat_idx=5, bevel_w=0.004, subdiv=0, sculpt_mask=0.1)
    for i in range(n_cpx):
        mx = i * cw
        add_sculpted_block(bm, mx - 0.010, mx + 0.010, 2.60, 2.96, 0.038, 0.082, mat_idx=5, bevel_w=0.004, subdiv=0, sculpt_mask=0.1)

    # ---- BAND 6: terracotta_teja (V 0.74 - 0.88 -> Y 2.96 - 3.52 m) ----
    # 2 overlapping courses of curved Spanish clay barrel roof tiles (pan + cap!)
    add_sculpted_block(bm, 0.0, 4.0, 2.96, 3.52, 0.008, 0.028, mat_idx=7, bevel_w=0.0, subdiv=0, sculpt_mask=0.1, block_id=0.1)
    n_tiles = 16
    tw = 4.0 / n_tiles
    for i in range(n_tiles):
        cx = i * tw + tw * 0.5
        # Lower overlapping barrel tile course
        add_cylinder_y(bm, cx, 2.968, 3.245, 0.038, tw * 0.43, segs=14, mat_idx=7,
                       block_id=rng.random(), sculpt_mask=0.45, tilt_x=0.045)
        # Upper overlapping barrel tile course
        add_cylinder_y(bm, cx, 3.235, 3.512, 0.052, tw * 0.43, segs=14, mat_idx=7,
                       block_id=rng.random(), sculpt_mask=0.45, tilt_x=0.045)

    # ---- BAND 7: iron_alulod (V 0.88 - 0.96 -> Y 3.52 - 3.84 m) ----
    # Lower (Y 3.52-3.72): Oxidized wrought iron rejas grille + forged diamond collars
    add_sculpted_block(bm, 0.0, 4.0, 3.52, 3.72, 0.008, 0.026, mat_idx=8, bevel_w=0.0, subdiv=0, sculpt_mask=0.05, block_id=0.1)
    add_cylinder_x(bm, 0.0, 4.0, 3.545, 0.068, 0.020, segs=10, mat_idx=8, block_id=0.55)
    add_cylinder_x(bm, 0.0, 4.0, 3.695, 0.068, 0.020, segs=10, mat_idx=8, block_id=0.55)
    for i in range(20):
        ix = i * 0.20 + 0.10
        add_cylinder_y(bm, ix, 3.535, 3.705, 0.062, 0.016, segs=10, mat_idx=8, block_id=rng.random(), sculpt_mask=0.1)
        add_sculpted_block(bm, ix - 0.028, ix + 0.028, 3.600, 3.640, 0.055, 0.088, mat_idx=8,
                           bevel_w=0.008, subdiv=0, block_id=0.8, sculpt_mask=0.1)
    # Upper (Y 3.72-3.84): Half-round galvanized alulod rain gutter + strap hangers
    add_sculpted_block(bm, 0.0, 4.0, 3.72, 3.84, 0.008, 0.032, mat_idx=9, bevel_w=0.005, subdiv=0, sculpt_mask=0.1)
    add_cylinder_x(bm, 0.0, 4.0, 3.78, 0.042, 0.046, segs=14, mat_idx=9, block_id=0.55, sculpt_mask=0.15)
    for i in range(8):
        hx = i * 0.50 + 0.23
        add_sculpted_block(bm, hx, hx + 0.04, 3.725, 3.835, 0.045, 0.098, mat_idx=8, bevel_w=0.006, subdiv=0, sculpt_mask=0.05)

    # ---- BAND 8: brass_bevel (V 0.96 - 1.00 -> Y 3.84 - 4.00 m) ----
    # Left half: Aged brushed brass trim w/ rivets; Right half: Universal chamfered stone arch bevel
    add_sculpted_block(bm, 0.0, 2.0, 3.845, 3.995, 0.01, 0.085, mat_idx=10, bevel_w=0.018, bevel_segs=2, subdiv=1, sculpt_mask=0.15)
    for i in range(10):
        add_cylinder_z(bm, i * 0.20 + 0.10, 3.92, 0.075, 0.105, 0.018, segs=10, mat_idx=10, block_id=0.85)
    for i in range(4):
        add_sculpted_block(bm, 2.0 + i * 0.50 + 0.008, 2.0 + (i + 1) * 0.50 - 0.008, 3.845, 3.995, 0.01, 0.098,
                           mat_idx=4, bevel_w=0.024, bevel_segs=2, subdiv=2, block_id=rng.random(), sculpt_mask=0.55, rng=rng)

    gn = build_gn_sculpted_block_group("GN_Sculpt1896", amp=0.0080, vor_scale=6.2, noise_scale=3.6, steps=4.0, period_x=4.0)
    highs = finalize_high_poly_with_gn("High_Trim1896", bm, mats, gn_group=gn, seamless_x=True)
    return bake_4pass_board("T_Trim_1896_Colonial", low, highs, mats, BAKE_RES, BAKE_RES)


# ---------------------------------------------------------------------------
# BOARD 2: T_Trim_2026_Manila (Exact @blender-tech #86 V-Bands!)
#   curb_yb(0.00-0.09), curb_rw(0.09-0.16), concrete_rc(0.16-0.34),
#   chb_raw(0.34-0.46), rolap_steel(0.46-0.60), yero_3sheet(0.60-0.74),
#   lrt_fascia(0.74-0.85), truss_steel(0.85-0.94), neoprene_dark(0.94-1.00)
# ---------------------------------------------------------------------------
def bake_trim_2026():
    clear_scene()
    backend = setup_cycles_optix(SAMPLES_BC)
    print(f"[OPTIX] T_Trim_2026_Manila backend={backend}")
    low = create_bake_plane("BakePlane_2026", 4.0, 4.0)
    rng = random.Random(2026)

    mats = [
        # 0: MMDA Safety Yellow curb paint (weathered #CCA030)
        make_sculpt_mat("M_MMDA_Yellow", ["#BC902B", "#CCA032", "#D6AB3B"],
                        roughness=0.76, metallic=0.0, bevel_radius=0.014, noise_scale=3.8),
        # 1: MMDA Tarmac Black curb paint (#333740)
        make_sculpt_mat("M_MMDA_Black", ["#2D313A", "#353944", "#3E4350"],
                        roughness=0.80, metallic=0.0, bevel_radius=0.014, noise_scale=3.8),
        # 2: MMDA Faded White curb paint (#CFCBC2)
        make_sculpt_mat("M_MMDA_White", ["#C2BEB5", "#CFCBC2", "#D8D4CB"],
                        roughness=0.80, metallic=0.0, bevel_radius=0.014, noise_scale=3.8),
        # 3: MMDA Signal Red curb paint (#AE3E37)
        make_sculpt_mat("M_MMDA_Red", ["#9B3530", "#AE3E37", "#BC4840"],
                        roughness=0.78, metallic=0.0, bevel_radius=0.014, noise_scale=3.8),
        # 4: Sun-bleached Formwork RC Concrete (calm Band-2, R=0.82!)
        make_sculpt_mat("M_FormworkRC", ["#A2A09B", "#ACAAA4", "#B6B4AE", "#A8A6A0"],
                        roughness=0.82, metallic=0.0, bevel_radius=0.012, noise_scale=2.5),
        # 5: Exposed 400x200mm Raw Gray CHB (R=0.90!)
        make_sculpt_mat("M_CHB_Raw", ["#72767D", "#7D8188", "#888C93", "#787C83"],
                        roughness=0.90, metallic=0.0, bevel_radius=0.008, noise_scale=5.0),
        # 6: CHB cool slate mortar backing
        make_sculpt_mat("M_CHB_Mortar", ["#555A65", "#5F6570", "#686E7A"],
                        roughness=0.92, metallic=0.0, bevel_radius=0.005, noise_scale=5.0),
        # 7: Interlocked Rolap steel shutter slats (M=0.45, R=0.52!)
        make_sculpt_mat("M_RolapSteel", ["#5D6F78", "#6B7E88", "#788B95"],
                        roughness=0.52, metallic=0.45, bevel_radius=0.007, noise_scale=4.2),
        # 8: Clean silver-zinc corrugated yero (M=0.55, R=0.46!)
        make_sculpt_mat("M_YeroClean", ["#8E969F", "#9BA3AC", "#A7B0B9"],
                        roughness=0.46, metallic=0.55, bevel_radius=0.005, noise_scale=3.8),
        # 9: Medium streaked zinc yero (M=0.32, R=0.66!)
        make_sculpt_mat("M_YeroStreaked", ["#7E8288", "#8B8884", "#8F7668"],
                        roughness=0.66, metallic=0.32, bevel_radius=0.005, noise_scale=4.5),
        # 10: Heavy burnt-sienna rusted yero (M=0.08, R=0.88!)
        make_sculpt_mat("M_YeroRust", ["#693424", "#82412B", "#944C32", "#753B27"],
                        roughness=0.88, metallic=0.08, bevel_radius=0.005, noise_scale=4.5),
        # 11: LRT-1 Navy-Blue steel fascia (M=0.35, R=0.40!)
        make_sculpt_mat("M_LRT_Navy", ["#1C3B72", "#224682", "#295092"],
                        roughness=0.40, metallic=0.35, bevel_radius=0.009, noise_scale=3.2),
        # 12: LRT-1 Safety-Yellow steel fascia (M=0.25, R=0.40!)
        make_sculpt_mat("M_LRT_Yellow", ["#CFA226", "#E0B22E", "#EBC13A"],
                        roughness=0.40, metallic=0.25, bevel_radius=0.009, noise_scale=3.2),
        # 13: Bolted DPWH steel truss gussets (M=0.70, R=0.42!)
        make_sculpt_mat("M_DPWH_Steel", ["#4B5C6E", "#56687C", "#63768C"],
                        roughness=0.42, metallic=0.70, bevel_radius=0.009, noise_scale=3.6),
        # 14: Dark ribbed neoprene elastomeric bearing pad (M=0.0, R=0.76!)
        make_sculpt_mat("M_NeopreneDark", ["#25282F", "#2D3139", "#343942"],
                        roughness=0.76, metallic=0.0, bevel_radius=0.007, noise_scale=4.5),
        # 15: Brushed stainless handrail & galvanized bolts (M=0.80, R=0.34!)
        make_sculpt_mat("M_Stainless", ["#9EA7B0", "#AEB7C0", "#BCC5CE"],
                        roughness=0.34, metallic=0.80, bevel_radius=0.006, noise_scale=3.5),
    ]

    bm = bmesh.new()
    add_sculpted_block(bm, -0.05, 4.05, -0.05, 4.05, -0.03, 0.010, mat_idx=6, bevel_w=0.0, subdiv=0, sculpt_mask=0.0)

    # ---- BAND 1: curb_yb (V 0.00 - 0.09 -> Y 0.00 - 0.36 m) ----
    # Alternating MMDA yellow/black chamfered concrete curbs (0.667m segments = 6 across 4m)
    for i in range(6):
        x0, x1 = i * (4.0 / 6.0) + 0.010, (i + 1) * (4.0 / 6.0) - 0.010
        m_i = 0 if i % 2 == 0 else 1
        add_sculpted_block(bm, x0, x1, 0.012, 0.348, 0.01, 0.098, mat_idx=m_i,
                           bevel_w=0.024, bevel_segs=2, subdiv=2, tilt_deg=0.4,
                           block_id=rng.random(), sculpt_mask=0.60, rng=rng, chip_corners=0.35)

    # ---- BAND 2: curb_rw (V 0.09 - 0.16 -> Y 0.36 - 0.64 m) ----
    # Alternating faded white/signal red no-loading curbs
    for i in range(6):
        x0, x1 = i * (4.0 / 6.0) + 0.010, (i + 1) * (4.0 / 6.0) - 0.010
        m_i = 2 if i % 2 == 0 else 3
        add_sculpted_block(bm, x0, x1, 0.372, 0.628, 0.01, 0.092, mat_idx=m_i,
                           bevel_w=0.020, bevel_segs=2, subdiv=2, tilt_deg=0.4,
                           block_id=rng.random(), sculpt_mask=0.55, rng=rng, chip_corners=0.30)

    # ---- BAND 3: concrete_rc (V 0.16 - 0.34 -> Y 0.64 - 1.36 m) ----
    # Sun-bleached formwork RC concrete panels + crisp chamfered joints + recessed tie-rod holes!
    for r, (y0, y1) in enumerate([(0.648, 0.992), (1.008, 1.352)]):
        for c in range(2):
            x0 = c * 2.0 + 0.010
            x1 = (c + 1) * 2.0 - 0.010
            add_sculpted_block(bm, x0, x1, y0, y1, 0.01, 0.072, mat_idx=4,
                               bevel_w=0.012, bevel_segs=2, subdiv=2, tilt_deg=0.2,
                               block_id=0.3 + 0.18 * (r * 2 + c), sculpt_mask=0.30, rng=rng, chip_corners=0.15)
            # Subtle tie-rod cone collars
            for tx in (x0 + 0.45, x1 - 0.45):
                ty = 0.5 * (y0 + y1)
                add_cylinder_z(bm, tx, ty, 0.068, 0.082, 0.024, segs=12, mat_idx=6, block_id=0.2)

    # ---- BAND 4: chb_raw (V 0.34 - 0.46 -> Y 1.36 - 1.84 m) ----
    # Exposed 400x200mm running-bond Concrete Hollow Blocks (10 blocks x 3 courses!)
    chb_rows = [(1.368, 1.516, 0.0), (1.528, 1.676, 0.20), (1.688, 1.832, 0.0)]
    for y0, y1, sh in chb_rows:
        for i in range(10):
            x0 = (i * 0.40 + sh) % 4.0
            x1 = x0 + 0.386
            add_sculpted_block(bm, x0, x1, y0, y1, 0.01, rng.uniform(0.056, 0.066), mat_idx=5,
                               bevel_w=0.009, bevel_segs=1, subdiv=2, tilt_deg=0.8,
                               block_id=rng.random(), sculpt_mask=0.70, rng=rng, chip_corners=0.25)

    # ---- BAND 5: rolap_steel (V 0.46 - 0.60 -> Y 1.84 - 2.40 m) ----
    # Interlocked horizontal corrugated steel slats + reinforced bottom T-rail & padlock hasps
    n_slats = 7
    sh = (2.388 - 1.852) / n_slats
    for i in range(n_slats):
        sy0 = 1.852 + i * sh
        add_sculpted_block(bm, 0.0, 4.0, sy0 + 0.005, sy0 + sh - 0.005, 0.015, 0.068, mat_idx=7,
                           bevel_w=0.008, bevel_segs=2, subdiv=1, block_id=0.35 + 0.08 * (i % 3), sculpt_mask=0.15)
        add_cylinder_x(bm, 0.0, 4.0, sy0 + 0.008, 0.064, 0.012, segs=8, mat_idx=7, block_id=0.6)
    # Reinforced bottom T-rail lip & lock hasp plate
    add_sculpted_block(bm, 0.0, 4.0, 1.845, 1.905, 0.060, 0.095, mat_idx=13, bevel_w=0.008, subdiv=0, sculpt_mask=0.05)
    for hx in (0.90, 3.10):
        add_sculpted_block(bm, hx - 0.08, hx + 0.08, 1.852, 1.930, 0.085, 0.115, mat_idx=15, bevel_w=0.006, subdiv=0, sculpt_mask=0.0)

    # ---- BAND 6: yero_3sheet (V 0.60 - 0.74 -> Y 2.40 - 2.96 m) ----
    # 3-sheet corrugated yero GI roof: 30 waves across 4.0m = 133mm pitch (>= 115mm anti-shimmer!)
    # Col 1 (0.00-1.333): Clean silver zinc | Col 2 (1.333-2.667): Nail-streaked | Col 3 (2.667-4.00): Sienna rust!
    sheet_defs = [(0.0, 4.0 / 3.0, 8, 10), (4.0 / 3.0, 8.0 / 3.0, 9, 10), (8.0 / 3.0, 4.0, 10, 10)]
    for sx0, sx1, mi, nw in sheet_defs:
        add_corrugated_sheet(bm, sx0, sx1, 2.405, 2.955, z_base=0.024, amp=0.046, n_waves=nw,
                             mat_idx=mi, block_id=0.5, sculpt_mask=0.15)
        # Umbrella nails (pako ng yero) along two purlin rows!
        wave_w = (sx1 - sx0) / nw
        for py in (2.54, 2.82):
            for k in range(nw):
                nx_pos = sx0 + (k + 0.25) * wave_w
                add_cylinder_z(bm, nx_pos, py, 0.066, 0.088, 0.015, segs=8, mat_idx=15 if mi == 8 else 10, block_id=0.8)

    # ---- BAND 7: lrt_fascia (V 0.74 - 0.85 -> Y 2.96 - 3.40 m) ----
    # Ribbed LRT-1 navy-blue fascia (2.96-3.24) + safety-yellow top flange rail (3.24-3.40)
    add_sculpted_block(bm, 0.0, 4.0, 2.965, 3.235, 0.015, 0.072, mat_idx=11, bevel_w=0.010, subdiv=1, sculpt_mask=0.12)
    for ry in (3.01, 3.08, 3.15, 3.21):
        add_sculpted_block(bm, 0.0, 4.0, ry, ry + 0.022, 0.068, 0.092, mat_idx=11, bevel_w=0.005, subdiv=0, sculpt_mask=0.05)
    add_sculpted_block(bm, 0.0, 4.0, 3.245, 3.395, 0.015, 0.098, mat_idx=12, bevel_w=0.014, bevel_segs=2, subdiv=1, sculpt_mask=0.12)

    # ---- BAND 8: truss_steel (V 0.85 - 0.94 -> Y 3.40 - 3.76 m) ----
    # Bolted DPWH steel truss H-beams & trapezoidal gusset plates w/ hex bolts!
    add_sculpted_block(bm, 0.0, 4.0, 3.40, 3.76, 0.01, 0.042, mat_idx=13, bevel_w=0.006, subdiv=1, sculpt_mask=0.10, block_id=0.25)
    add_sculpted_block(bm, 0.0, 4.0, 3.408, 3.475, 0.040, 0.102, mat_idx=13, bevel_w=0.010, subdiv=1, sculpt_mask=0.10, block_id=0.65)
    add_sculpted_block(bm, 0.0, 4.0, 3.685, 3.752, 0.040, 0.102, mat_idx=13, bevel_w=0.010, subdiv=1, sculpt_mask=0.10, block_id=0.65)
    for i in range(6):
        gx = i * (4.0 / 6.0) + 0.18
        # Raised gusset plate + vertical stiffener
        add_sculpted_block(bm, gx, gx + 0.28, 3.468, 3.692, 0.040, 0.088, mat_idx=13, bevel_w=0.010, subdiv=0, block_id=0.55, sculpt_mask=0.10)
        # 6 structural hex bolts per gusset
        for bx in (gx + 0.055, gx + 0.140, gx + 0.225):
            for by in (3.515, 3.645):
                add_cylinder_z(bm, bx, by, 0.084, 0.112, 0.019, segs=6, mat_idx=15, block_id=0.75)

    # ---- BAND 9: neoprene_dark (V 0.94 - 1.00 -> Y 3.76 - 4.00 m) ----
    # Left half (X 0..2): Ribbed dark laminated elastomeric neoprene bearing pad!
    # Right half (X 2..4): Brushed stainless handrail / EMT conduit pipe trim!
    add_sculpted_block(bm, 0.0, 2.0, 3.765, 3.995, 0.015, 0.072, mat_idx=14, bevel_w=0.012, subdiv=1, sculpt_mask=0.15)
    for ry in (3.80, 3.855, 3.91, 3.96):
        add_sculpted_block(bm, 0.0, 2.0, ry, ry + 0.025, 0.068, 0.096, mat_idx=14, bevel_w=0.006, subdiv=0, sculpt_mask=0.1)
    add_sculpted_block(bm, 2.0, 4.0, 3.765, 3.995, 0.015, 0.048, mat_idx=15, bevel_w=0.008, subdiv=0, sculpt_mask=0.05)
    add_cylinder_x(bm, 2.0, 4.0, 3.835, 0.068, 0.036, segs=14, mat_idx=15, block_id=0.6)
    add_cylinder_x(bm, 2.0, 4.0, 3.935, 0.068, 0.036, segs=14, mat_idx=15, block_id=0.75)

    gn = build_gn_sculpted_block_group("GN_Sculpt2026", amp=0.0065, vor_scale=6.5, noise_scale=3.8, steps=4.0, period_x=4.0)
    highs = finalize_high_poly_with_gn("High_Trim2026", bm, mats, gn_group=gn, seamless_x=True)
    return bake_4pass_board("T_Trim_2026_Manila", low, highs, mats, BAKE_RES, BAKE_RES)


# ---------------------------------------------------------------------------
# BOARD 3: Quiapo Glazed Ceramic Subway Tile (200x200mm, 2048x1024)
#   Bottom half (V 0.00 - 0.50) of T_Tile_2026_ConcreteAndTile!
# ---------------------------------------------------------------------------
def bake_quiapo_subway_tile():
    clear_scene()
    backend = setup_cycles_optix(SAMPLES_BC)
    print(f"[OPTIX] Quiapo Subway Tile (2048x1024) backend={backend}")
    low = create_bake_plane("BakePlane_Subway", 4.0, 2.0)
    rng = random.Random(20260)

    mats = [
        # 0: Glazed Quiapo ceramic tile (off-white/warm cream slight per-tile tint, R=0.36!)
        make_sculpt_mat("M_SubwayTile", ["#C8C4B9", "#D1CDC2", "#D9D5CA", "#CCC8BD", "#D6D1C4"],
                        roughness=0.36, metallic=0.0, bevel_radius=0.006, noise_scale=3.5, rough_var=0.04),
        # 1: Recessed tile grout (cool warm-slate, R=0.88!)
        make_sculpt_mat("M_TileGrout", ["#7B7D82", "#86888D", "#909297"],
                        roughness=0.88, metallic=0.0, bevel_radius=0.002, noise_scale=6.0),
        # 2: Classic Manila muted teal/cream accent border band at top row of dado!
        make_sculpt_mat("M_TileAccent", ["#5F858A", "#6A9196", "#749BA0"],
                        roughness=0.34, metallic=0.0, bevel_radius=0.006, noise_scale=3.5, rough_var=0.04),
    ]

    bm = bmesh.new()
    add_sculpted_block(bm, -0.05, 4.05, -0.05, 2.05, -0.02, 0.015, mat_idx=1, bevel_w=0.0, subdiv=0, sculpt_mask=0.0)

    # 16 cols x 8 rows of crisp 250x250mm (~200x200mm stylized) Quiapo ceramic tiles
    nx, ny = 16, 8
    tw, th = 4.0 / nx, 2.0 / ny
    gap = 0.011
    for r in range(ny):
        is_accent = (r == ny - 1)  # subtle Quiapo teal-ceramic top border trim!
        for c in range(nx):
            x0, x1 = c * tw + gap * 0.5, (c + 1) * tw - gap * 0.5
            y0, y1 = r * th + gap * 0.5, (r + 1) * th - gap * 0.5
            add_sculpted_block(bm, x0, x1, y0, y1, 0.012, rng.uniform(0.036, 0.040),
                               mat_idx=2 if is_accent else 0,
                               bevel_w=0.008, bevel_segs=2, subdiv=1, tilt_deg=0.35,
                               block_id=rng.random(), sculpt_mask=0.15, rng=rng)

    gn = build_gn_sculpted_block_group("GN_Subway", amp=0.0022, vor_scale=8.0, noise_scale=4.0, steps=3.0,
                                       period_x=4.0, wrap_y=True, period_y=2.0)
    highs = finalize_high_poly_with_gn("High_Subway", bm, mats, gn_group=gn,
                                       seamless_x=True, seamless_y=True, width=4.0, height=2.0)
    return bake_4pass_board("T_SubwayTile_Half", low, highs, mats, 2048, 1024)


if __name__ == "__main__":
    import sys
    t_all = time.time()
    only_2026 = "--only-2026" in sys.argv
    if not only_2026:
        bake_trim_1896()
    bake_trim_2026()
    if not only_2026:
        bake_quiapo_subway_tile()
    print(f"[OPTIX] HIGH-POLY SCULPT BOARDS COMPLETE in {time.time() - t_all:.1f}s")

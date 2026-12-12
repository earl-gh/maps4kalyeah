r"""
BRANCH V7C — Stranger Things S5 "Giant Bolted Metal Band-Aid" Bridge Containment Plates (#283 / #284)!
Builds 2 brand-new sculptural industrial containment plate FBXs inside `Assets/_Project/Maps/BRANCH/Props_V3/`
(ZERO existing FBXs touched, +0.00 MB extra texture VRAM, strict #222 Riot VALORANT stylized painterly craft!):
  1. Props_V3/SM_BridgeA_MetalRiftPlate_V7.fbx (9.80 x 0.068 x 9.60m, pivot (-24.50, 0.360, 17.20))
  2. Props_V3/SM_BridgeB_MetalRiftPlate_V7.fbx (10.20 x 0.068 x 10.00m, pivot (23.90, 0.360, 16.60))

Exact #284 Material Slots (4 slots, +0.00 MB extra texture VRAM):
  [0] M_BRANCH_BridgeSteelPlate_V7  — heavy gunmetal industrial steel containment deck & raised collars
  [1] M_BRANCH_MicroProps_V3        — chunky hex anchor bolts, splice bars, hold-down tie clamps & DPWH accents
  [2] M_BRANCH_BridgeRiftSeal_V7    — glowing recessed under-lip rim, central expansion rift seams & collar leaks (U=0..1 w/ 0.5 core!)
  [3] M_BRANCH_BridgeUnderGlow_V7   — continuous 0.42m outward floor-bleed skirt (U=0..N perimeter run, V=0 under lip -> V=1 outer fade!)

Exact Blender (-Y fwd, Z up) -> Unity (+Z fwd, +Y up, +X right) transform:
  u_to_b(ux, uy, uz) = (-ux, -uz, uy)  [100% verified live in Unity across V5/V6/V7!]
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
    FOUNDATIONS_V5_DIR,
    HeroMeshBuilder,
    LANDMARKS_V3_DIR,
    PROPS_V3_DIR,
    SCRATCH_DIR,
    audit_buried_ao_and_geometry,
    export_fbx_v3,
    finalize_v3_mesh,
    get_standard_v3_materials,
    reset_scene,
)

# Clean verified sub-rects on T_BRANCH_MicroProps_V3_BC.png
UV_MP_DARK_IRON   = (0.768, 0.018, 0.982, 0.232)   # forged dark wrought-iron / heavy gunmetal hardware
UV_MP_GALV_STEEL  = (0.268, 0.018, 0.482, 0.232)   # heavy galvanized bolted splice steel
UV_MP_BRUSH_STEEL = (0.018, 0.268, 0.232, 0.482)   # brushed steel clamp caps
UV_MP_AGED_BRONZE = (0.518, 0.018, 0.732, 0.130)   # oxidized bronze/brass clamp accents (1896 Bridge A!)
UV_MP_DPWH_YELLOW = (0.518, 0.518, 0.732, 0.732)   # DPWH yellow safety corner tabs (2026 Bridge B!)

SPEC_JSON_PATH = os.path.join(SCRATCH_DIR, "v7_bridge_metalplate_spec.json")
OUT_PANEL_DIR = os.path.join(SCRIPTS_V3_DIR, "_v7c_plates_qa")
os.makedirs(OUT_PANEL_DIR, exist_ok=True)


def u_to_b(ux, uy, uz):
    """Convert Unity local (ux, uy, uz) to Blender (-Y fwd, Z up) local coordinate."""
    return (-ux, -uz, uy)


def get_v7c_materials():
    """Return exact #284 4-slot material set with accurate Cycles QA preview shaders."""
    mats = get_standard_v3_materials()

    # [0] M_BRANCH_BridgeSteelPlate_V7 — dark satin-matte gunmetal industrial containment steel (1:1 w/ #285 Unity mat!)
    m_steel = bpy.data.materials.get("M_BRANCH_BridgeSteelPlate_V7")
    if m_steel is None:
        m_steel = bpy.data.materials.new("M_BRANCH_BridgeSteelPlate_V7")
        nt = m_steel.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        # Wire subtle raw concrete grain tinted heavy slate-gunmetal (matching #285 `_BaseColor=(0.42,0.46,0.52)`!)
        tex_dir = os.path.join(os.path.dirname(PROPS_V3_DIR), "Textures_V3")
        raw_bc = os.path.join(tex_dir, "T_Tile_2026_RawConcrete_V3_BC.png")
        if os.path.exists(raw_bc):
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = bpy.data.images.load(raw_bc, check_existing=True)
            mul_n = nt.nodes.new("ShaderNodeMix")
            mul_n.data_type = "RGBA"
            mul_n.blend_type = "MULTIPLY"
            mul_n.inputs["Factor"].default_value = 1.0
            mul_n.inputs[7].default_value = (0.28, 0.32, 0.39, 1.0)
            nt.links.new(tex_n.outputs["Color"], mul_n.inputs[6])
            nt.links.new(mul_n.outputs[2], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (0.14, 0.17, 0.21, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.48
        bsdf.inputs["Roughness"].default_value = 0.56
    mats["bridge_steel_v7"] = m_steel

    # [2] M_BRANCH_BridgeRiftSeal_V7 — icy-cyan core (#4CE2FF @ U=0.5) -> indigo-violet (#7D6BFF @ U=0/1)
    m_rift = bpy.data.materials.get("M_BRANCH_BridgeRiftSeal_V7")
    if m_rift is None:
        m_rift = bpy.data.materials.new("M_BRANCH_BridgeRiftSeal_V7")
        nt = m_rift.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        out_n = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        uv_n = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(uv_n.outputs["UV"], sep.inputs["Vector"])
        # core = 1 - 2 * abs(U - 0.5)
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
        col_mix = nt.nodes.new("ShaderNodeMix")
        col_mix.data_type = "RGBA"
        col_mix.inputs[6].default_value = (0.30, 0.90, 1.00, 1.0)  # U=0.5 bright icy cyan core
        col_mix.inputs[7].default_value = (0.38, 0.24, 0.96, 1.0)  # U=0/1 dimensional indigo-violet rim
        nt.links.new(mul2.outputs["Value"], col_mix.inputs["Factor"])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 2.6
        nt.links.new(col_mix.outputs[2], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])
    mats["bridge_rift_seal_v7"] = m_rift

    # [3] M_BRANCH_BridgeUnderGlow_V7 — smooth V=0 (icy-cyan under lip) -> V=1 (violet -> 0.000 alpha outward fade!)
    m_under = bpy.data.materials.get("M_BRANCH_BridgeUnderGlow_V7")
    if m_under is None:
        m_under = bpy.data.materials.new("M_BRANCH_BridgeUnderGlow_V7")
        nt = m_under.node_tree
        out_n = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        uv_n = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(uv_n.outputs["UV"], sep.inputs["Vector"])
        # Smooth exponential-like fade reaching 0.000 alpha well before V=1.0 (matches #285 SH_Env_BridgeUnderGlow_V7!)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 0.90
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Y"], mr.inputs["Value"])
        pow_a = nt.nodes.new("ShaderNodeMath")
        pow_a.operation = "POWER"
        pow_a.inputs[1].default_value = 2.3
        nt.links.new(mr.outputs["Result"], pow_a.inputs[0])
        col_mix = nt.nodes.new("ShaderNodeMix")
        col_mix.data_type = "RGBA"
        col_mix.inputs[6].default_value = (0.30, 0.92, 1.00, 1.0)  # V=0 crisp #54E8FF icy cyan under steel rim
        col_mix.inputs[7].default_value = (0.44, 0.25, 0.98, 1.0)  # V->1 dimensional #7D6BFF indigo-violet halo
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
    """Write continuous top-down planar UVMap_Lightmap (`planar_uv2=True`) cleanly across the steel deck."""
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


def _add_ucx_beveled_deck(base_name, hx, hz, h_deck=0.068, bevel_w=0.24):
    """Single ultra-clean 8-vertex convex beveled walkable UCX prism (15.8 deg smooth ramp, 0.00mm snag!)."""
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
    faces = [
        bm.faces.new(list(reversed(bot))),
        bm.faces.new(top),
    ]
    for i in range(4):
        j = (i + 1) % 4
        faces.append(bm.faces.new((bot[i], bot[j], top[j], top[i])))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"UCX_{base_name}_01", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


class MetalPlateSculptor:
    """Unity-coordinate-native sculptor for V7C Stranger Things Bolted Steel Containment Plates."""

    def __init__(self, b: HeroMeshBuilder, deck_h=0.068, bevel_w=0.24):
        self.b = b
        self.deck_h = deck_h
        self.bevel_w = bevel_w

    def _ensure_upward_normals(self, faces):
        """Guarantee open-bottom loft/lathe meshes NEVER get inverted by origin-relative signed volume."""
        valid = [f for f in faces if f.is_valid]
        if not valid:
            return
        max_z = max(f.calc_center_median().z for f in valid)
        top_fs = [f for f in valid if f.calc_center_median().z >= max_z - 0.008]
        if top_fs:
            avg_nz = sum(f.normal.z for f in top_fs) / float(len(top_fs))
            if avg_nz < 0.0:
                bmesh.ops.reverse_faces(self.b.bm, faces=valid)
                for f in valid:
                    f.normal_update()

    def add_deck_panel(self, x0, x1, z0, z1, bevel_edges="", seam_edges="", mat_idx=0):
        """
        Add a clean open-bottom thick steel containment panel (`Y = 0.000 .. deck_h`).
        - Outer edges in `bevel_edges` ('W','E','S','N') get the smooth `0.24m` 15.8-deg walkable ramp bevel!
        - Seam edges in `seam_edges` get a crisp `0.018m` chamfer dropping into the glowing central rift groove!
        - Internal joined edges stay flush vertical (zero gap!).
        """
        in_w = self.bevel_w if "W" in bevel_edges else (0.018 if "W" in seam_edges else 0.0)
        in_e = self.bevel_w if "E" in bevel_edges else (0.018 if "E" in seam_edges else 0.0)
        in_s = self.bevel_w if "S" in bevel_edges else (0.018 if "S" in seam_edges else 0.0)
        in_n = self.bevel_w if "N" in bevel_edges else (0.018 if "N" in seam_edges else 0.0)

        # Slightly lift outer perimeter base lip by 1.2cm (`0.012m`) on beveled outer edges so the glowing cyan rift
        # shines unmistakably from UNDERNEATH the thick overhanging steel ramp edge!
        y_bw = 0.012 if "W" in bevel_edges else 0.000
        y_be = 0.012 if "E" in bevel_edges else 0.000
        y_bs = 0.012 if "S" in bevel_edges else 0.000
        y_bn = 0.012 if "N" in bevel_edges else 0.000

        r_bot = [
            u_to_b(x0, max(y_bw, y_bs), z0),
            u_to_b(x1, max(y_be, y_bs), z0),
            u_to_b(x1, max(y_be, y_bn), z1),
            u_to_b(x0, max(y_bw, y_bn), z1),
        ]
        # Crisp 2.2cm vertical steel edge lip before sloping smoothly up at 15.8 deg!
        y_lip = 0.022
        r_lip = [
            u_to_b(x0, max(y_lip, y_bw, y_bs), z0),
            u_to_b(x1, max(y_lip, y_be, y_bs), z0),
            u_to_b(x1, max(y_lip, y_be, y_bn), z1),
            u_to_b(x0, max(y_lip, y_bw, y_bn), z1),
        ]
        r_top = [
            u_to_b(x0 + in_w, self.deck_h, z0 + in_s),
            u_to_b(x1 - in_e, self.deck_h, z0 + in_s),
            u_to_b(x1 - in_e, self.deck_h, z1 - in_n),
            u_to_b(x0 + in_w, self.deck_h, z1 - in_n),
        ]
        fs = self.b.add_loft([r_bot, r_lip, r_top], (0, 0, 1, 1), mat_idx=mat_idx, grime=0.65,
                             cap_start=False, cap_end=True, smooth=False, world_tile=True, tile_scale=2.0, bevel_w=0.0)
        self._ensure_upward_normals(fs)

    def add_hex_bolt(self, ux, uz, y_base=None, radius=0.054, height=0.018, uv_rect=UV_MP_DARK_IRON):
        """Chunky VALORANT-scale 6-sided beveled hex anchor bolt head (lean 30 tris, open-bottom -> ZERO z-fighting!)."""
        yb = self.deck_h if y_base is None else y_base
        bx, by, _ = u_to_b(ux, yb, uz)
        # Flared washer shoulder + chunky beveled hexagonal nut head (`Ø = 0.108m`, `H = 0.018m`)
        prof = [
            (radius * 1.15, yb + 0.001),
            (radius * 0.96, yb + height * 0.72),
            (radius * 0.70, yb + height),
            (0.0,           yb + height),
        ]
        fs = self.b.add_lathe(prof, segs=6, center_xy=(bx, by), uv_rect=uv_rect, mat_idx=1, grime=0.2, smooth=False)
        self._ensure_upward_normals(fs)

    def add_bolt_row(self, p0_xz, p1_xz, spacing=1.15, uv_rect=UV_MP_DARK_IRON, y_base=None, skip_fn=None):
        x0, z0 = p0_xz
        x1, z1 = p1_xz
        dist = math.hypot(x1 - x0, z1 - z0)
        n = max(2, int(round(dist / spacing)) + 1)
        for i in range(n):
            t = i / float(n - 1)
            ux = x0 + (x1 - x0) * t
            uz = z0 + (z1 - z0) * t
            if skip_fn and skip_fn(ux, uz):
                continue
            self.add_hex_bolt(ux, uz, y_base=y_base, uv_rect=uv_rect)

    def add_splice_clamp_bar(self, ux, uz, length_u, width_u, yaw_deg=0.0, height=0.016,
                             bar_uv=UV_MP_GALV_STEEL, bolt_uv=UV_MP_DARK_IRON, y_base=None, quad_bolts=False):
        """Heavy bolted steel splice-bar bridging across a glowing expansion seam (open-bottom -> 0 z-fight!)."""
        yb = self.deck_h if y_base is None else y_base
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)

        def rot_xz(dx, dz):
            return (ux + dx * ca + dz * sa, uz - dx * sa + dz * ca)

        hl, hw = length_u * 0.5, width_u * 0.5
        base_pts = [(-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)]
        r0 = [u_to_b(rot_xz(dx, dz)[0], yb - 0.004, rot_xz(dx, dz)[1]) for dx, dz in base_pts]
        r1 = [u_to_b(rot_xz(dx * 0.94, dz * 0.90)[0], yb + height, rot_xz(dx * 0.94, dz * 0.90)[1]) for dx, dz in base_pts]
        fs = self.b.add_loft([r0, r1], bar_uv, mat_idx=1, grime=0.35, cap_start=False, cap_end=True, smooth=False, bevel_w=0.0)
        self._ensure_upward_normals(fs)
        if quad_bolts:
            for sx_b in (-1.0, 1.0):
                for sz_b in (-1.0, 1.0):
                    bx, bz = rot_xz(sx_b * (hl * 0.78), sz_b * (hw * 0.62))
                    self.add_hex_bolt(bx, bz, y_base=yb + height - 0.001, radius=0.042, height=0.013, uv_rect=bolt_uv)
        else:
            for sgn in (-1.0, 1.0):
                bx, bz = rot_xz(sgn * (hl * 0.68), 0.0)
                self.add_hex_bolt(bx, bz, y_base=yb + height - 0.001, radius=0.038, height=0.012, uv_rect=bolt_uv)

    def add_circular_collar(self, cx, cz, r_in, r_out, height=0.14, segs=16, bolt_uv=UV_MP_DARK_IRON,
                            y_bot_out=None, bolt_skip_fn=None, glow_skip_fn=None):
        """Heavy 16-seg beveled bolted steel containment collar wrapping a circular landmark + glowing cyan base crack!"""
        bx, by, _ = u_to_b(cx, 0.0, cz)
        yb_out = (self.deck_h + 0.003) if y_bot_out is None else y_bot_out
        prof_ring = [
            (r_out + 0.025, yb_out),
            (r_out,         max(yb_out + 0.015, self.deck_h + 0.018)),
            (r_out - 0.045, height),
            (r_in + 0.02,   height),
            (r_in,          yb_out),
        ]
        fs = self.b.add_lathe(prof_ring, segs=segs, center_xy=(bx, by), uv_rect=(0, 0, 1, 1),
                              mat_idx=0, grime=0.5, smooth=False, world_tile=True, tile_scale=1.8)
        self._ensure_upward_normals(fs)
        # Chunky hex bolts around collar flange crown (`R_bolt = r_in + 0.50*(r_out-r_in)`)
        r_b = r_in + 0.50 * (r_out - r_in)
        n_bolts = 12 if r_out >= 1.8 else 8
        for k in range(n_bolts):
            a = 2.0 * math.pi * k / float(n_bolts)
            bux = cx + r_b * math.cos(a)
            buz = cz + r_b * math.sin(a)
            if bolt_skip_fn and bolt_skip_fn(bux, buz):
                continue
            self.add_hex_bolt(bux, buz, y_base=height - 0.001, radius=0.040, height=0.014, uv_rect=bolt_uv)
        # Glowing cyan hairline rift arc leaking cleanly around the outer base of the bolted collar!
        self.add_rift_loop_circle(cx, cz, r_out + 0.055, width=0.075, segs=segs,
                                  y_edge=self.deck_h + 0.002, y_core=self.deck_h + 0.006, skip_fn=glow_skip_fn)

    def add_box_collar_wall(self, p0_xz, p1_xz, outward_xz, thick=0.22, height=0.14, y_bot=None,
                            bolt_uv=UV_MP_DARK_IRON, add_glow=True, glow_y=None, bolt_skip_fn=None,
                            glow_skip_fn=None, glow_trim_start=0.0, glow_trim_end=0.0):
        """
        Heavy beveled bolted steel L-flange / straight containment collar hugging an obstruction wall edge.
        `outward_xz` points INTO the walkable deck (away from the covered obstacle).
        """
        yb = self.deck_h - 0.002 if y_bot is None else y_bot
        x0, z0 = p0_xz
        x1, z1 = p1_xz
        ox, oz = outward_xz
        ol = max(math.hypot(ox, oz), 1e-5)
        ox, oz = ox / ol, oz / ol
        r0 = [
            u_to_b(x0, yb, z0),
            u_to_b(x1, yb, z1),
            u_to_b(x1 + ox * thick, yb, z1 + oz * thick),
            u_to_b(x0 + ox * thick, yb, z0 + oz * thick),
        ]
        r1 = [
            u_to_b(x0, height, z0),
            u_to_b(x1, height, z1),
            u_to_b(x1 + ox * (thick * 0.58), height, z1 + oz * (thick * 0.58)),
            u_to_b(x0 + ox * (thick * 0.58), height, z0 + oz * (thick * 0.58)),
        ]
        fs = self.b.add_loft([r0, r1], (0, 0, 1, 1), mat_idx=0, grime=0.5, cap_start=False, cap_end=True,
                             smooth=False, world_tile=True, tile_scale=1.8, bevel_w=0.0)
        self._ensure_upward_normals(fs)
        span = math.hypot(x1 - x0, z1 - z0)
        nb = max(1, int(round(span / 0.78))) if span >= 0.35 else 0
        for k in range(nb):
            t = (k + 0.5) / float(nb)
            ux = x0 + (x1 - x0) * t + ox * (thick * 0.30)
            uz = z0 + (z1 - z0) * t + oz * (thick * 0.30)
            if bolt_skip_fn and bolt_skip_fn(ux, uz):
                continue
            self.add_hex_bolt(ux, uz, y_base=height - 0.001, radius=0.044, height=0.015, uv_rect=bolt_uv)
        if add_glow and span > (glow_trim_start + glow_trim_end + 0.25):
            gy = (self.deck_h + 0.004) if glow_y is None else glow_y
            tx, tz = (x1 - x0) / max(span, 1e-5), (z1 - z0) / max(span, 1e-5)
            g0 = (x0 + tx * glow_trim_start + ox * (thick + 0.032), z0 + tz * glow_trim_start + oz * (thick + 0.032))
            g1 = (x1 - tx * glow_trim_end   + ox * (thick + 0.032), z1 - tz * glow_trim_end   + oz * (thick + 0.032))
            gm = (0.5 * (g0[0] + g1[0]), 0.5 * (g0[1] + g1[1]))
            if not (glow_skip_fn and glow_skip_fn(gm[0], gm[1])):
                self.add_rift_strip([g0, g1], width=0.068, y_edge=gy, y_core=gy + 0.004)

    def add_rotated_square_collar(self, cx, cz, size_x, size_z, yaw_deg, height=0.146, thick=0.18,
                                  bolt_uv=UV_MP_DARK_IRON, bolt_skip_fn=None, glow_skip_fn=None):
        """Beveled bolted square containment collar around a rotated obstruction (e.g. ColonialCistern yaw=18 deg!)."""
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)

        def rot_p(lx, lz):
            return (cx + lx * ca + lz * sa, cz - lx * sa + lz * ca)

        hx, hz = size_x * 0.5, size_z * 0.5
        corners = [rot_p(-hx, -hz), rot_p(hx, -hz), rot_p(hx, hz), rot_p(-hx, hz)]
        out_dirs = [
            (sa, -ca),   # South edge outward (0, -1) rotated
            (ca, -sa),   # East edge outward (+1, 0) rotated
            (-sa, ca),   # North edge outward (0, +1) rotated
            (-ca, sa),   # West edge outward (-1, 0) rotated
        ]
        for i in range(4):
            p0, p1 = corners[i], corners[(i + 1) % 4]
            mx, mz = 0.5 * (p0[0] + p1[0]) - cx, 0.5 * (p0[1] + p1[1]) - cz
            ox, oz = out_dirs[i]
            if ox * mx + oz * mz < 0.0:
                ox, oz = -ox, -oz
            self.add_box_collar_wall(p0, p1, (ox, oz), thick=thick, height=height, bolt_uv=bolt_uv,
                                     add_glow=True, bolt_skip_fn=bolt_skip_fn, glow_skip_fn=glow_skip_fn)

    def add_rift_strip(self, pts_xz, width=0.09, y_edge=0.036, y_core=0.044, mat_idx=2):
        """
        Single-sided 3-column domed glowing rift strip (`M_BRANCH_BridgeRiftSeal_V7`):
        EXACT U=0.0 (left edge), U=0.5 (bright #4CE2FF cyan core!), U=1.0 (right edge), V=0..1 along length!
        """
        n = len(pts_xz)
        assert n >= 2
        pts = [Vector((p[0], 0.0, p[1])) for p in pts_xz]
        cum_d = [0.0]
        for i in range(1, n):
            cum_d.append(cum_d[-1] + max((pts[i] - pts[i - 1]).length, 1e-4))
        tot = max(cum_d[-1], 1e-4)

        bm_rows = []
        v_vals = [d / tot for d in cum_d]
        for k, p in enumerate(pts):
            tan = (pts[1] - pts[0]) if k == 0 else ((pts[-1] - pts[-2]) if k == n - 1 else (pts[k + 1] - pts[k - 1]))
            tan = tan.normalized() if tan.length > 1e-5 else Vector((1.0, 0.0, 0.0))
            nrm = Vector((-tan.z, 0.0, tan.x))
            hw = width * 0.5
            row_u = [
                (p.x - nrm.x * hw, y_edge, p.z - nrm.z * hw),
                (p.x,              y_core, p.z),
                (p.x + nrm.x * hw, y_edge, p.z + nrm.z * hw),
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
                # Key UVs strictly by vertex identity so normal_flip() NEVER rotates U/V!
                uv_by_v = {ra[j]: (ua, va), ra[j + 1]: (ub, va), rb[j + 1]: (ub, vb), rb[j]: (ua, vb)}
                for l in f.loops:
                    l[self.b.uv_layer].uv = uv_by_v[l.vert]
        self.b._tag_faces(rfaces, mat_idx=mat_idx, grime=0.0, smooth=True)
        self.b._tag_bevel_edges(rfaces, weight=0.0)
        return rfaces

    def add_rift_loop_circle(self, cx, cz, radius, width=0.075, segs=16, y_edge=0.070, y_core=0.074, skip_fn=None):
        """Build circular glowing collar-base rift strips, cleanly splitting around any skipped arc (`skip_fn`)."""
        ring_pts = [(cx + radius * math.cos(2.0 * math.pi * k / segs),
                     cz + radius * math.sin(2.0 * math.pi * k / segs)) for k in range(segs)]
        if skip_fn is None:
            return self.add_rift_strip(ring_pts + [ring_pts[0]], width=width, y_edge=y_edge, y_core=y_core, mat_idx=2)
        keep_seg = []
        for k in range(segs):
            p0 = ring_pts[k]
            p1 = ring_pts[(k + 1) % segs]
            pm = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
            keep_seg.append(not skip_fn(pm[0], pm[1]))
        if all(keep_seg):
            return self.add_rift_strip(ring_pts + [ring_pts[0]], width=width, y_edge=y_edge, y_core=y_core, mat_idx=2)
        if not any(keep_seg):
            return []
        # Find first False->True transition so contiguous runs don't split across index 0
        start_idx = next((k for k in range(segs) if keep_seg[k] and not keep_seg[(k - 1) % segs]), 0)
        all_fs = []
        run = []
        for step in range(segs):
            k = (start_idx + step) % segs
            if keep_seg[k]:
                if not run:
                    run.append(ring_pts[k])
                run.append(ring_pts[(k + 1) % segs])
            else:
                if len(run) >= 2:
                    all_fs.extend(self.add_rift_strip(run, width=width, y_edge=y_edge, y_core=y_core, mat_idx=2))
                run = []
        if len(run) >= 2:
            all_fs.extend(self.add_rift_strip(run, width=width, y_edge=y_edge, y_core=y_core, mat_idx=2))
        return all_fs

    def add_circular_underglow_arc(self, cx, cz, radius, ang_start_deg, ang_end_deg, segs=10,
                                   under_tuck=0.06, out_width=0.42, y_floor=0.008, u_tile_m=2.0):
        """Wrap the 0.42m outward floor-bleed glow skirt seamlessly around an exposed circular collar arc!"""
        v_in, v_out, us = [], [], []
        arc_len = abs(math.radians(ang_end_deg - ang_start_deg)) * radius
        for k in range(segs + 1):
            t = k / float(segs)
            a = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * t)
            ox, oz = math.cos(a), math.sin(a)
            px, pz = cx + radius * ox, cz + radius * oz
            v_in.append(self.b.bm.verts.new(u_to_b(px - ox * under_tuck, y_floor, pz - oz * under_tuck)))
            v_out.append(self.b.bm.verts.new(u_to_b(px + ox * out_width, y_floor, pz + oz * out_width)))
            us.append((arc_len * t) / u_tile_m)
        gfaces = []
        for k in range(segs):
            f = self.b.bm.faces.new((v_in[k], v_in[k + 1], v_out[k + 1], v_out[k]))
            f.normal_update()
            if f.normal.z < 0.0:
                f.normal_flip()
            gfaces.append(f)
            # Key UVs strictly by vertex identity so normal_flip() NEVER rotates V=0..1!
            uv_by_v = {
                v_in[k]:     (us[k],     0.0),
                v_in[k + 1]: (us[k + 1], 0.0),
                v_out[k + 1]: (us[k + 1], 1.0),
                v_out[k]:     (us[k],     1.0),
            }
            for l in f.loops:
                l[self.b.uv_layer].uv = uv_by_v[l.vert]
        self.b._tag_faces(gfaces, mat_idx=3, grime=0.0, smooth=True)
        self.b._tag_bevel_edges(gfaces, weight=0.0)
        return gfaces

    def add_perimeter_underglow_skirt(self, segments, under_tuck=0.07, out_width=0.42, y_floor=0.006, u_tile_m=2.0):
        """
        THE SIGNATURE STRANGER THINGS UNDER-EDGE GLOW (`[3] M_BRANCH_BridgeUnderGlow_V7` + `[2]` recessed lip):
        For each exposed outer perimeter edge `(p0_xz, p1_xz, out_xz, mit0_xz, mit1_xz)`:
          1. Adds a crisp recessed glowing under-cut lip tucked directly under the steel bevel (`M_BRANCH_BridgeRiftSeal_V7`, `Y = 0.010..0.0155m`)
          2. Adds the continuous `0.42m`-wide flat outward floor-bleed glow skirt (`Y = +0.006m`, `M_BRANCH_BridgeUnderGlow_V7`)
             strictly mapped `U = dist / u_tile_m`, `V = 0.0` (tucked `under_tuck` beneath steel lip) -> `V = 1.0` (`out_width` outward fade)!
        """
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

            # 1. Crisp luminous under-cut cyan core strip right under the 6.8cm steel rim (`M_BRANCH_BridgeRiftSeal_V7`)
            lip_pts = [(x0 + ox * 0.02, z0 + oz * 0.02), (x1 + ox * 0.02, z1 + oz * 0.02)]
            self.add_rift_strip(lip_pts, width=0.095, y_edge=0.010, y_core=0.0155, mat_idx=2)

            # 2. Continuous 0.42m outward floor-bleed skirt (`M_BRANCH_BridgeUnderGlow_V7`, V=0 under lip -> V=1 outer fade!)
            # Subdivide long spans into ~2.5m quads so perimeter UV & lighting stay silky smooth
            n_sub = max(1, int(round(seg_len / 2.5)))
            v_in = []
            v_out = []
            us = []
            for k in range(n_sub + 1):
                t = k / float(n_sub)
                px = x0 + (x1 - x0) * t
                pz = z0 + (z1 - z0) * t
                # Smoothly interpolate miter vectors at endpoints (keeps sharp 45-deg mitered outer corners!)
                mx = m0x if k == 0 else (m1x if k == n_sub else ox)
                mz = m0z if k == 0 else (m1z if k == n_sub else oz)
                # Inner vertex tucked `under_tuck` INSIDE the steel bevel (V = 0.0 bright cyan core!)
                vi = self.b.bm.verts.new(u_to_b(px - mx * under_tuck, y_floor, pz - mz * under_tuck))
                # Outer vertex extending `out_width` (`0.42m`) OUTWARD onto the plaza floor (V = 1.0 -> 0 alpha!)
                vo = self.b.bm.verts.new(u_to_b(px + mx * out_width, y_floor, pz + mz * out_width))
                v_in.append(vi)
                v_out.append(vo)
                us.append(u0 + (u1 - u0) * t)

            gfaces = []
            for k in range(n_sub):
                f = self.b.bm.faces.new((v_in[k], v_in[k + 1], v_out[k + 1], v_out[k]))
                f.normal_update()
                if f.normal.z < 0.0:
                    f.normal_flip()
                gfaces.append(f)
                # Strict #284/#285 UV contract keyed strictly by vertex identity so normal_flip() NEVER rotates V=0..1!
                uv_by_v = {
                    v_in[k]:     (us[k],     0.0),
                    v_in[k + 1]: (us[k + 1], 0.0),
                    v_out[k + 1]: (us[k + 1], 1.0),
                    v_out[k]:     (us[k],     1.0),
                }
                for l in f.loops:
                    l[self.b.uv_layer].uv = uv_by_v[l.vert]
            self.b._tag_faces(gfaces, mat_idx=3, grime=0.0, smooth=True)
            self.b._tag_bevel_edges(gfaces, weight=0.0)


# =============================================================================
# 1. Props_V3/SM_BridgeA_MetalRiftPlate_V7.fbx (9.80 x 0.068 x 9.60m!)
#    World pivot (-24.50, 0.360, 17.20): 1896 Plaza Era Flavor (Aged Riveted Iron & Oxidized Bronze Clamps!)
# =============================================================================
def build_bridge_a_metal_rift_plate_v7(spec):
    reset_scene()
    mats = get_v7c_materials()
    m_list = [mats["bridge_steel_v7"], mats["microprops"], mats["bridge_rift_seal_v7"], mats["bridge_underglow_v7"]]

    b = HeroMeshBuilder(tile_width=2.0)
    sc = MetalPlateSculptor(b, deck_h=0.068, bevel_w=0.24)

    # Exact #283 bounds: lx in [-4.90, +4.90], lz in [-4.80, +4.80]; seams sx=+1.85, sz=-2.65
    sx, sz = 1.85, -2.65
    g = 0.035  # 7cm physical glowing expansion seam gap!

    # 1. SIX NON-OVERLAPPING BEVELED INDUSTRIAL STEEL DECK QUADRANTS (exact cutouts for NW CargoStack & SE ColonialKiosk!)
    # SW Main
    sc.add_deck_panel(-4.90, sx - g, -4.80, sz - g, bevel_edges="WS", seam_edges="EN")
    # SE-Lower (West of ColonialKiosk SE notch [3.10..4.90] x [-4.80..-3.50])
    sc.add_deck_panel(sx + g, 3.10, -4.80, -3.50, bevel_edges="S", seam_edges="W")
    # SE-Upper (North of ColonialKiosk, East of N-S seam)
    sc.add_deck_panel(sx + g, 4.90, -3.50, sz - g, bevel_edges="E", seam_edges="WN")
    # NW-Lower Main (wraps BaroqueFountain & ColonialCistern!)
    sc.add_deck_panel(-4.90, sx - g, sz + g, 2.80, bevel_edges="W", seam_edges="SE")
    # NW-Upper (East of NW CargoStack notch [-4.90..-2.80] x [+2.80..+4.80])
    sc.add_deck_panel(-2.80, sx - g, 2.80, 4.80, bevel_edges="N", seam_edges="E")
    # NE Main Plate
    sc.add_deck_panel(sx + g, 4.90, sz + g, 4.80, bevel_edges="EN", seam_edges="WS")

    # 2. RECESSED GLOWING CENTRAL EXPANSION SEAMS (`lx = +1.85`, `lz = -2.65`) + 1896 BRONZE/IRON SPLICE CLAMPS!
    # Split N-S seam cleanly around BaroqueFountain collar (`(-0.10, +0.30)`, R_out=2.42 -> crosses x=1.85 on z in [-1.13, +1.73])!
    sc.add_rift_strip([(sx, -4.74), (sx, -1.08)], width=0.090, y_edge=0.024, y_core=0.036, mat_idx=2)
    sc.add_rift_strip([(sx,  1.68), (sx,  4.74)], width=0.090, y_edge=0.024, y_core=0.036, mat_idx=2)
    sc.add_rift_strip([(-4.84, sz), (4.84, sz)], width=0.090, y_edge=0.024, y_core=0.036, mat_idx=2)
    # 4 heavy oxidized-bronze/forged-iron splice clamps straddling N-S seam (ALL strictly outside Fountain collar!)
    for z_cl, yaw_c in ((-4.05, 1.5), (-1.65, -1.8), (2.25, 2.0), (3.85, -1.4)):
        sc.add_splice_clamp_bar(sx, z_cl, length_u=0.46, width_u=0.15, yaw_deg=yaw_c,
                                bar_uv=UV_MP_DARK_IRON, bolt_uv=UV_MP_AGED_BRONZE)
    # 4 heavy splice clamps straddling E-W seam (`lz = -2.65`)
    for x_cl, yaw_c in ((-3.80, 91.8), (-1.65, 88.5), (0.45, 92.2), (3.45, 88.0)):
        sc.add_splice_clamp_bar(x_cl, sz, length_u=0.46, width_u=0.15, yaw_deg=yaw_c,
                                bar_uv=UV_MP_DARK_IRON, bolt_uv=UV_MP_AGED_BRONZE)

    # 3. FOUR EXACT #283 BOLTED OBSTRUCTION COLLARS (`H = 0.14m` w/ glowing cyan base leak, 0 mutual overlap!)
    # Helper predicates so Fountain (`(-0.10, 0.30)`) & Cistern (`(-2.30, 0.60)`, yaw=18 deg) fuse cleanly w/ ZERO z-fight!
    _c_rad = math.radians(-18.0)
    _cca, _csa = math.cos(_c_rad), math.sin(_c_rad)

    def _in_cistern(ux, uz, pad=0.16):
        dx, dz = ux - (-2.30), uz - 0.60
        lx = dx * _cca + dz * _csa
        lz = -dx * _csa + dz * _cca
        return (abs(lx) <= 0.96 + pad) and (abs(lz) <= 0.96 + pad)

    def _in_fountain(ux, uz, r_lim=2.36):
        return math.hypot(ux - (-0.10), uz - 0.30) <= r_lim

    # Collar 1: Baroque Fountain circular collar (`local (-0.10, +0.30)`, `R_in=2.16, R_out=2.42, H=0.140m`)
    sc.add_circular_collar(-0.10, 0.30, r_in=2.16, r_out=2.42, height=0.140, segs=16,
                           bolt_uv=UV_MP_AGED_BRONZE,
                           bolt_skip_fn=lambda x, z: _in_cistern(x, z, pad=0.22),
                           glow_skip_fn=lambda x, z: _in_cistern(x, z, pad=0.24))
    # Collar 2: Colonial Cistern rotated square collar (`local (-2.30, +0.60)`, `1.92x1.92, yaw=18 deg, H=0.146m` -> +6mm anti-zfight!)
    sc.add_rotated_square_collar(-2.30, 0.60, size_x=1.92, size_z=1.92, yaw_deg=18.0, height=0.146, thick=0.18,
                                 bolt_uv=UV_MP_AGED_BRONZE,
                                 bolt_skip_fn=lambda x, z: _in_fountain(x, z, r_lim=2.32),
                                 glow_skip_fn=lambda x, z: _in_fountain(x, z, r_lim=2.42))
    # Collar 3: NW CargoStack corner notch L-flange (`lx=[-4.90,-2.80], lz=[+2.80,+4.80]`)
    sc.add_box_collar_wall((-4.90, 2.80), (-2.80, 2.80), (0.0, -1.0), thick=0.22, height=0.14, bolt_uv=UV_MP_AGED_BRONZE)
    sc.add_box_collar_wall((-2.80, 2.80), (-2.80, 4.80), (1.0,  0.0), thick=0.22, height=0.14, bolt_uv=UV_MP_AGED_BRONZE)
    # Collar 4: SE ColonialKiosk corner notch L-flange (`lx=[+3.10,+4.90], lz=[-4.80,-3.50]`)
    sc.add_box_collar_wall((3.10, -4.80), (3.10, -3.50), (-1.0, 0.0), thick=0.22, height=0.14, bolt_uv=UV_MP_AGED_BRONZE)
    sc.add_box_collar_wall((3.10, -3.50), (4.90, -3.50), ( 0.0, 1.0), thick=0.22, height=0.14, bolt_uv=UV_MP_AGED_BRONZE)

    # 4. PERIMETER ROWS OF CHUNKY HEX ANCHOR BOLTS + 1896 HAMMERED-IRON/BRONZE CORNER ANCHOR STRAPS!
    def _skip_a(ux, uz):
        if (abs(ux - sx) < 0.28) or (abs(uz - sz) < 0.28):
            return True
        if (ux < -4.20 and uz < -4.10) or (ux > 4.20 and uz > 4.10):
            return True
        return False

    sc.add_bolt_row((-4.52, -4.42), (2.78, -4.42), spacing=1.18, uv_rect=UV_MP_AGED_BRONZE, skip_fn=_skip_a)
    sc.add_bolt_row((4.52, -3.12),  (4.52,  4.42), spacing=1.18, uv_rect=UV_MP_AGED_BRONZE, skip_fn=_skip_a)
    sc.add_bolt_row((-2.42,  4.42), (4.52,  4.42), spacing=1.18, uv_rect=UV_MP_AGED_BRONZE, skip_fn=_skip_a)
    sc.add_bolt_row((-4.52, -4.42), (-4.52, 2.42), spacing=1.18, uv_rect=UV_MP_AGED_BRONZE, skip_fn=_skip_a)
    # Exposed SW & NE corner wrought-iron/aged-bronze tie-down plates (1896 industrial containment accent!)
    for cx_c, cz_c, yaw_c in ((-4.45, -4.35, 45.0), (4.45, 4.35, 45.0)):
        sc.add_splice_clamp_bar(cx_c, cz_c, length_u=0.44, width_u=0.17, yaw_deg=yaw_c, height=0.013,
                                bar_uv=UV_MP_DARK_IRON, bolt_uv=UV_MP_AGED_BRONZE)

    # 5. CONTINUOUS 0.42m OUTWARD PERIMETER UNDER-GLOW SKIRT (`M_BRANCH_BridgeUnderGlow_V7`, skipping notched cover footprints!)
    # Mitered cleanly at SW (-4.90,-4.80) and NE (+4.90,+4.80) convex corners!
    outer_segs_a = [
        # (p0, p1, out_n, mit0, mit1)
        ((-4.90, -4.80), ( 3.10, -4.80), ( 0.0, -1.0), (-1.0, -1.0), ( 0.0, -1.0)),  # South exposed edge
        (( 4.90, -3.50), ( 4.90,  4.80), ( 1.0,  0.0), ( 1.0,  0.0), ( 1.0,  1.0)),  # East exposed edge
        (( 4.90,  4.80), (-2.80,  4.80), ( 0.0,  1.0), ( 1.0,  1.0), ( 0.0,  1.0)),  # North exposed edge
        ((-4.90,  2.80), (-4.90, -4.80), (-1.0,  0.0), (-1.0,  0.0), (-1.0, -1.0)),  # West exposed edge
    ]
    sc.add_perimeter_underglow_skirt(outer_segs_a, under_tuck=0.07, out_width=0.42, y_floor=0.006, u_tile_m=2.0)

    ob = b.to_object("SM_BridgeA_MetalRiftPlate_V7", m_list)
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True,
                     generate_lightmap_uv=False, keep_sharp_for_thin_blades=True, sharp_angle_deg=42.0)
    _set_planar_lightmap_uv2(ob, 4.90, 4.80)

    ucx = _add_ucx_beveled_deck("SM_BridgeA_MetalRiftPlate_V7", 4.90, 4.80, h_deck=0.068, bevel_w=0.24)
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_BridgeA_MetalRiftPlate_V7.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_BridgeA_MetalRiftPlate_V7.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 2. Props_V3/SM_BridgeB_MetalRiftPlate_V7.fbx (10.20 x 0.068 x 10.00m!)
#    World pivot (23.90, 0.360, 16.60): 2026 Carriedo Era Flavor (Heavy DPWH Gunmetal I-Beam Splice Ribs & Hazard Tabs!)
# =============================================================================
def build_bridge_b_metal_rift_plate_v7(spec):
    reset_scene()
    mats = get_v7c_materials()
    m_list = [mats["bridge_steel_v7"], mats["microprops"], mats["bridge_rift_seal_v7"], mats["bridge_underglow_v7"]]

    b = HeroMeshBuilder(tile_width=2.0)
    sc = MetalPlateSculptor(b, deck_h=0.068, bevel_w=0.24)

    # Exact #283 bounds: lx in [-5.10, +5.10], lz in [-5.00, +5.00]; seams sx=-1.85, sz=+0.40
    sx, sz = -1.85, 0.40
    g = 0.035

    # 1. EIGHT NON-OVERLAPPING BEVELED INDUSTRIAL STEEL DECK QUADRANTS (exact cutout around TicketKiosk L-Core & EastWing!)
    # SW-Outer Strip (West of TicketKiosk Core [-2.10..+1.90] x [-5.00..-3.60], holds TurnstileBank tie-down strap!)
    sc.add_deck_panel(-5.10, -2.10, -5.00, -3.60, bevel_edges="WS", seam_edges="")
    # SW-Mid Main (North of SW strip, West of N-S seam)
    sc.add_deck_panel(-5.10, sx - g, -3.60, sz - g, bevel_edges="W", seam_edges="EN")
    # SAFE-PLANT L-POCKET DECK (tucked directly North of TicketKiosk Core & West of EastWing!)
    sc.add_deck_panel(sx + g, 1.10, -3.60, -1.40, bevel_edges="", seam_edges="W")
    # Mid-South Center-East Deck (sweeping cleanly North of EastWing up to E-W seam!)
    sc.add_deck_panel(sx + g, 5.10, -1.40, sz - g, bevel_edges="E", seam_edges="WN")
    # SE-South Strip (East of TicketKiosk Core)
    sc.add_deck_panel(1.90, 5.10, -5.00, -3.60, bevel_edges="SE", seam_edges="")
    # SE-Mid Strip (East of TicketKiosk EastWing [1.10..2.30] x [-3.60..-1.40])
    sc.add_deck_panel(2.30, 5.10, -3.60, -1.40, bevel_edges="E", seam_edges="")
    # NW Main Plate
    sc.add_deck_panel(-5.10, sx - g, sz + g, 5.00, bevel_edges="WN", seam_edges="SE")
    # NE Main Plate (holds LRT_CircularSitePier at (-0.10, +4.00)!)
    sc.add_deck_panel(sx + g, 5.10, sz + g, 5.00, bevel_edges="EN", seam_edges="WS")

    # 2. RECESSED GLOWING CENTRAL EXPANSION SEAMS (`lx = -1.85` from Kiosk north edge `-3.60..+4.94`, `lz = +0.40` full width!)
    sc.add_rift_strip([(sx, -3.56), (sx, 4.94)], width=0.090, y_edge=0.024, y_core=0.036, mat_idx=2)
    sc.add_rift_strip([(-5.04, sz), (5.04, sz)], width=0.090, y_edge=0.024, y_core=0.036, mat_idx=2)
    # Heavy bolted DPWH galvanized steel splice-rib plates bridging across BOTH expansion seams!
    for z_cl, yaw_c in ((-2.45, -1.0), (-0.85, 1.2), (1.85, -1.4), (3.80, 1.0)):
        sc.add_splice_clamp_bar(sx, z_cl, length_u=0.50, width_u=0.18, yaw_deg=yaw_c,
                                bar_uv=UV_MP_GALV_STEEL, bolt_uv=UV_MP_DARK_IRON)
    for x_cl, yaw_c in ((-3.85, 90.8), (-0.35, 89.0), (1.75, 91.2), (3.75, 88.8)):
        sc.add_splice_clamp_bar(x_cl, sz, length_u=0.50, width_u=0.18, yaw_deg=yaw_c,
                                bar_uv=UV_MP_GALV_STEEL, bolt_uv=UV_MP_DARK_IRON)

    # 3. FOUR EXACT #283 BOLTED OBSTRUCTION COLLARS & TIE-DOWN STRAP (ZERO overlapping concave corners!)
    # Collar 1 & 2: Continuous heavy bolted L-collar hugging TicketKiosk Core (`[-2.10,+1.90] x [-5.00,-3.60]`) + EastWing (`[+1.10,+2.30] x [-3.60,-1.40]`)!
    # Trimmed cleanly at concave junctions `(1.10, -3.60)` and `(1.90, -3.60)` -> ZERO coplanar z-fighting!
    sc.add_box_collar_wall((-2.10, -5.00), (-2.10, -3.60), (-1.0,  0.0), thick=0.22, height=0.14, bolt_uv=UV_MP_DARK_IRON)
    sc.add_box_collar_wall((-2.10, -3.60), ( 0.88, -3.60), ( 0.0,  1.0), thick=0.22, height=0.14, bolt_uv=UV_MP_DARK_IRON,
                           glow_trim_end=0.06)
    sc.add_box_collar_wall(( 1.10, -3.60), ( 1.10, -1.40), (-1.0,  0.0), thick=0.22, height=0.14, bolt_uv=UV_MP_DARK_IRON,
                           glow_trim_start=0.26)
    sc.add_box_collar_wall(( 1.10, -1.40), ( 2.30, -1.40), ( 0.0,  1.0), thick=0.22, height=0.14, bolt_uv=UV_MP_DARK_IRON)
    sc.add_box_collar_wall(( 2.30, -1.40), ( 2.30, -3.60), ( 1.0,  0.0), thick=0.22, height=0.14, bolt_uv=UV_MP_DARK_IRON)
    sc.add_box_collar_wall(( 2.30, -3.60), ( 1.90, -3.60), ( 0.0, -1.0), thick=0.20, height=0.14, bolt_uv=UV_MP_DARK_IRON,
                           add_glow=False)
    sc.add_box_collar_wall(( 1.90, -3.80), ( 1.90, -5.00), ( 1.0,  0.0), thick=0.22, height=0.14, bolt_uv=UV_MP_DARK_IRON)
    # Collar 3: Flush bolted steel tie-down strap plate anchoring TurnstileBank (`lx=[-4.30,-2.10], lz=[-4.80,-4.00], H=0.08m`)!
    sc.add_splice_clamp_bar(-3.20, -4.40, length_u=2.12, width_u=0.72, yaw_deg=0.0, height=0.014,
                            bar_uv=UV_MP_GALV_STEEL, bolt_uv=UV_MP_DARK_IRON, quad_bolts=True)
    # Collar 4: Heavy 16-seg circular bolted steel collar around LRT_CircularSitePier (`local (-0.10, +4.00)`, `R_in=1.08, R_out=1.32, H=0.15m`)!
    # Drops cleanly to Y=0.002m so its northernmost protruding arc (`z=+5.00..+5.32m`) seats solidly on concrete!
    sc.add_circular_collar(-0.10, 4.00, r_in=1.08, r_out=1.32, height=0.15, segs=16,
                           bolt_uv=UV_MP_DARK_IRON, y_bot_out=0.002,
                           glow_skip_fn=lambda x, z: z > 4.76)

    # 4. PERIMETER HEX ANCHOR BOLT ROWS + SUBTLE DPWH YELLOW CORNER CAUTION TABS (2026 Carriedo Industrial Identity!)
    def _skip_b(ux, uz):
        if (abs(ux - sx) < 0.30) or (abs(uz - sz) < 0.30):
            return True
        # Skip inside TurnstileBank tie-down strap & LRT Circular Site Pier & corner yellow tabs!
        if (-4.38 <= ux <= -2.02) and (-4.86 <= uz <= -3.94):
            return True
        if math.hypot(ux - (-0.10), uz - 4.00) < 1.48:
            return True
        if (abs(ux) > 4.35) and (abs(uz) > 4.25):
            return True
        return False

    sc.add_bolt_row((-4.72, -4.62), (-2.42, -4.62), spacing=1.10, uv_rect=UV_MP_DARK_IRON, skip_fn=_skip_b)
    sc.add_bolt_row(( 2.28, -4.62), ( 4.72, -4.62), spacing=1.10, uv_rect=UV_MP_DARK_IRON, skip_fn=_skip_b)
    sc.add_bolt_row(( 4.72, -4.62), ( 4.72,  4.62), spacing=1.22, uv_rect=UV_MP_DARK_IRON, skip_fn=_skip_b)
    sc.add_bolt_row((-4.72,  4.62), ( 4.72,  4.62), spacing=1.22, uv_rect=UV_MP_DARK_IRON, skip_fn=_skip_b)
    sc.add_bolt_row((-4.72, -4.62), (-4.72,  4.62), spacing=1.22, uv_rect=UV_MP_DARK_IRON, skip_fn=_skip_b)
    # Subtle low-profile DPWH yellow corner steel tie-down lifting brackets on all 4 outer corners (`H = 0.012m`!)
    for cx_c, cz_c, yaw_c in ((-4.65, -4.55, 45.0), (4.65, -4.55, -45.0), (4.65, 4.55, 45.0), (-4.65, 4.55, -45.0)):
        sc.add_splice_clamp_bar(cx_c, cz_c, length_u=0.42, width_u=0.16, yaw_deg=yaw_c, height=0.012,
                                bar_uv=UV_MP_DPWH_YELLOW, bolt_uv=UV_MP_DARK_IRON)

    # 5. CONTINUOUS 0.42m OUTWARD PERIMETER UNDER-GLOW SKIRT (`M_BRANCH_BridgeUnderGlow_V7`, skipping TicketKiosk South notch & wrapping LRT Pier!)
    outer_segs_b = [
        ((-5.10, -5.00), (-2.10, -5.00), ( 0.0, -1.0), (-1.0, -1.0), ( 0.0, -1.0)),  # South-West exposed edge
        (( 1.90, -5.00), ( 5.10, -5.00), ( 0.0, -1.0), ( 0.0, -1.0), ( 1.0, -1.0)),  # South-East exposed edge
        (( 5.10, -5.00), ( 5.10,  5.00), ( 1.0,  0.0), ( 1.0, -1.0), ( 1.0,  1.0)),  # East exposed edge
        (( 5.10,  5.00), ( 0.90,  5.00), ( 0.0,  1.0), ( 1.0,  1.0), ( 0.0,  1.0)),  # North-East edge up to LRT Pier collar
        ((-1.10,  5.00), (-5.10,  5.00), ( 0.0,  1.0), ( 0.0,  1.0), (-1.0,  1.0)),  # North-West edge past LRT Pier collar
        ((-5.10,  5.00), (-5.10, -5.00), (-1.0,  0.0), (-1.0,  1.0), (-1.0, -1.0)),  # West exposed edge
    ]
    sc.add_perimeter_underglow_skirt(outer_segs_b, under_tuck=0.07, out_width=0.42, y_floor=0.006, u_tile_m=2.0)
    # Seamless floor-level outward glow arc wrapping the protruding North face of LRT Pier collar (`y_floor=0.009m` -> 0 coplanar overlap!)
    sc.add_circular_underglow_arc(-0.10, 4.00, radius=1.34, ang_start_deg=48.5, ang_end_deg=131.5, segs=12,
                                  under_tuck=0.06, out_width=0.42, y_floor=0.009, u_tile_m=2.0)

    ob = b.to_object("SM_BridgeB_MetalRiftPlate_V7", m_list)
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True,
                     generate_lightmap_uv=False, keep_sharp_for_thin_blades=True, sharp_angle_deg=42.0)
    _set_planar_lightmap_uv2(ob, 5.10, 5.00)

    ucx = _add_ucx_beveled_deck("SM_BridgeB_MetalRiftPlate_V7", 5.10, 5.00, h_deck=0.068, bevel_w=0.24)
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_BridgeB_MetalRiftPlate_V7.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_BridgeB_MetalRiftPlate_V7.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 2-PANEL CPU CYCLES STUDIO VISUAL QA (Re-imports BOTH Plates + Real Cover Obstructions to Verify Fit 1:1!)
# =============================================================================
def setup_qa_scene():
    reset_scene()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x = 960
    sc.render.resolution_y = 640
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.05

    w = bpy.data.worlds.new("V7CPlatesQAWorld")
    sc.world = w
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.30, 0.34, 0.48, 1.0)
        bg.inputs["Strength"].default_value = 0.72

    sun = bpy.data.lights.new("SunKey", type="SUN")
    sun.energy = 3.2
    sun.color = (1.0, 0.84, 0.66)
    sun.angle = math.radians(2.2)
    so = bpy.data.objects.new("SunKey", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(42), math.radians(18), math.radians(-38))

    fill = bpy.data.lights.new("SkyFill", type="SUN")
    fill.energy = 0.95
    fill.color = (0.58, 0.74, 1.0)
    fo = bpy.data.objects.new("SkyFill", fill)
    sc.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(60), 0.0, math.radians(142))

    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, -0.002))
    gnd = bpy.context.active_object
    gm = bpy.data.materials.new("QA_MattePlaza")
    bsdf = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.15, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    gnd.data.materials.append(gm)

    mats = get_v7c_materials()
    return sc, {m.name: m for m in mats.values()}


def import_fbx_placed(fbx_path, mat_by_name, u_loc=(0, 0, 0), u_yaw_deg=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    kept = []
    b_loc = u_to_b(*u_loc)
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type != "MESH" or o.name.startswith("UCX_"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.location = Vector(b_loc)
        # Unity clockwise +yaw around +Y corresponds to Blender -yaw around +Z
        o.rotation_euler = Euler((0.0, 0.0, math.radians(-u_yaw_deg)), "XYZ")
        for idx, slot in enumerate(o.material_slots):
            if slot.material:
                base = slot.material.name.split(".")[0]
                if base in mat_by_name:
                    o.data.materials[idx] = mat_by_name[base]
        kept.append(o)
    return kept


def render_cam(sc, out_name, u_loc, u_target, lens=32.0):
    cd = bpy.data.cameras.new("QACam")
    co = bpy.data.objects.new("QACam", cd)
    sc.collection.objects.link(co)
    sc.camera = co
    co.location = Vector(u_to_b(*u_loc))
    co.rotation_euler = (Vector(u_to_b(*u_target)) - Vector(u_to_b(*u_loc))).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    out_path = os.path.join(OUT_PANEL_DIR, out_name)
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


def render_v7c_qa_panels():
    # PANEL 1: Bridge A Metal Containment Plate + Real Obstructions (Fountain, Cistern, CargoStack, ColonialKiosk + Rift Berry Bushes!)
    sc, mm = setup_qa_scene()
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_BridgeA_MetalRiftPlate_V7.fbx"), mm, u_loc=(0, 0, 0))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx"), mm, u_loc=(-0.10, 0.0, 0.30))
    import_fbx_placed(os.path.join(FOUNDATIONS_V5_DIR, "SM_Cover_A_ColonialCisternAnchor_2p45m_V5.fbx"), mm, u_loc=(-2.30, 0.0, 0.60), u_yaw_deg=18.0)
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_CargoStack_2p45m_V3.fbx"), mm, u_loc=(-3.90, 0.0, 3.80))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_ColonialKiosk_2p45m_V3.fbx"), mm, u_loc=(4.30, 0.0, -4.55))
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_Foliage_BridgeRiftBerryBush_V7.fbx"), mm, u_loc=(-6.0, 0.0, -3.0), u_yaw_deg=28.0)
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_Foliage_BridgeRiftBerryBush_V7.fbx"), mm, u_loc=(5.45, 0.0, -2.85), u_yaw_deg=-64.0)
    # Camera looking from SW-South across Bridge A plate showing glowing under-edge perimeter, bolted seams & wrapped covers!
    render_cam(sc, "p1_bridge_a_metal_plate.png", (-4.8, 7.6, -10.8), (0.0, 0.35, 0.2), lens=32.0)

    # PANEL 2: Bridge B Metal Containment Plate + Real Obstructions (TicketKiosk L-Core/Wing, DPWH Turnstile, LRT Pier + Rift Bushes!)
    sc, mm = setup_qa_scene()
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_BridgeB_MetalRiftPlate_V7.fbx"), mm, u_loc=(0, 0, 0))
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx"), mm, u_loc=(-0.10, 0.0, -4.20), u_yaw_deg=180.0)
    # QA visualization stand-in for the East L-Wing concrete wall (`X=[+1.10,+2.30], Z=[-3.60,-1.40], H=2.55m`)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=u_to_b(1.70, 1.275, -2.50))
    wing = bpy.context.active_object
    wing.scale = (1.16, 2.16, 2.55)
    wm = bpy.data.materials.new("QA_TicketWingConcrete")
    wm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.46, 0.45, 0.43, 1.0)
    wing.data.materials.append(wm)
    import_fbx_placed(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_DPWHBarrier_0p85m_V3.fbx"), mm, u_loc=(-3.20, 0.0, -4.40))
    # Simple cylinder stand-in strictly for QA visualization of SM_2026_LRT1_CircularSitePier (R=1.05m @ (-0.10, +4.00))
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.05, depth=4.4, location=u_to_b(-0.10, 2.2, 4.00))
    pier = bpy.context.active_object
    pm = bpy.data.materials.new("QA_LrtPierConcrete")
    pm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.48, 0.49, 0.52, 1.0)
    pier.data.materials.append(pm)
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_Foliage_BridgeRiftBerryBush_V7.fbx"), mm, u_loc=(-6.1, 0.0, -4.4), u_yaw_deg=35.0)
    import_fbx_placed(os.path.join(PROPS_V3_DIR, "SM_Foliage_BridgeRiftBerryBush_V7.fbx"), mm, u_loc=(5.95, 0.0, -0.80), u_yaw_deg=172.0)
    # Camera looking from NW-North-East across Bridge B showing L-pocket Safe Plant, LRT Pier collar & glowing perimeter!
    render_cam(sc, "p2_bridge_b_metal_plate.png", (-6.2, 7.8, 10.6), (0.2, 0.35, -0.4), lens=32.0)
    print("ALL_2_V7C_PLATE_QA_PANELS_RENDERED")


def main():
    os.makedirs(PROPS_V3_DIR, exist_ok=True)
    with open(SPEC_JSON_PATH, "r", encoding="utf-8") as f:
        spec = json.load(f)
    results = [
        build_bridge_a_metal_rift_plate_v7(spec),
        build_bridge_b_metal_rift_plate_v7(spec),
    ]
    out_json = os.path.join(SCRIPTS_V3_DIR, "report_v7c_bridge_metal_plates.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"V7C_METAL_PLATES_COMPLETE: {len(results)} FBXs written -> {out_json}")
    render_v7c_qa_panels()


if __name__ == "__main__":
    main()

r"""
BRANCH Wave 1B — Blender 5.3.1 Procedural Vertical Slice Modular Kit & Hero Vehicles.

Pipeline per asset (100% QA-clean: 0 z-fighting, 0 flipped normals, 0 degenerate/zero-UV faces, <=3000 tris):
  1. Build clean non-overlapping hard-surface architectural / hero vehicle mesh with orthonormal
     trim-sheet UV0 ("UVMap") + per-face 'tint_zone' attribute.
  2. Clamp-safe 1-segment architectural chamfer bevel (BEVEL modifier, angle_limit=52 deg so 90/60 deg
     corners get crisp chamfers while smooth curved wheels/pipes stay lean & un-bloated,
     use_clamp_overlap=True, face_strength_mode='FSTR_AFFECTED').
  3. Blender 5.3 Geometry Nodes (NG_BRANCH_VColorAndNormals):
       - R = BottomGrime: Z in [0.0, 0.55m] +/- 0.15m 3D noise (hard-capped 0.0 at Z >= 0.70m)
       - G = EdgeHighlight: convex bevel edge angle mask blurred 1 iter
       - B = ZoneTintMask: exact face 'tint_zone' (0.0 wood/plinth/metal, 1.0 plaster/concrete/tin)
       - A = placeholder 1.0 -> replaced with Cycles OptiX ray-traced AO post-apply
       - Stores linear RGBA into BYTE_COLOR CORNER attribute "Col" + Shade Smooth.
  4. WEIGHTED_NORMAL (FACE_AREA, weight=50, keep_sharp=True, use_face_influence=True)
     -> TRIANGULATE (keep_custom_normals=True).
  5. Non-overlapping UV1 ("UVMap_Lightmap") + Cycles OptiX VERTEX_COLORS AO packed into Col.A.
  6. Exact UCX_* convex collision hulls (<=32 verts each, Twin-Silhouette Vehicle Parity 2.6x6.8x2.15m).
  7. FBX Export (colors_type='LINEAR', FBX_SCALE_ALL, bake_space_transform=True, -Z fwd, Y up)
     + full re-import Contract A verification + qa_check.py + mesh_stats.py + review_shots.py!
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

TEX_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Textures"
EXPORT_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export"
BLEND_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Blends"
QA_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\QA"
BRAIN_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\75987743-1a62-46ed-ae57-c6db09afb7bc"

SKILLS_ROOT = r"C:\Users\Jnorlynne\.agents\skills"
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-asset-qa", "scripts"))
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-game-optimization", "scripts"))
import qa_check  # noqa: E402
import review_shots  # noqa: E402
import mesh_stats  # noqa: E402

# Trim-sheet V bands with 8px @ 2048 mipmap bleed guard (pad = 0.004)
PAD = 0.004
TRIM_1896 = {
    "stone":      (0.000 + PAD, 0.160 - PAD),
    "stucco":     (0.160 + PAD, 0.380 - PAD),
    "cornice":    (0.380 + PAD, 0.460 - PAD),
    "narra":      (0.460 + PAD, 0.580 - PAD),
    "capiz":      (0.580 + PAD, 0.740 - PAD),
    "terracotta": (0.740 + PAD, 0.860 - PAD),
    "iron":       (0.860 + PAD, 0.940 - PAD),
    "bevel":      (0.940 + PAD, 1.000 - PAD),
}
TRIM_2026 = {
    "curb":     (0.000 + PAD, 0.180 - PAD),
    "concrete": (0.180 + PAD, 0.420 - PAD),
    "rolap":    (0.420 + PAD, 0.560 - PAD),
    "gitin":    (0.560 + PAD, 0.700 - PAD),
    "lrtband":  (0.700 + PAD, 0.820 - PAD),
    "steel":    (0.820 + PAD, 0.920 - PAD),
    "cap":      (0.920 + PAD, 1.000 - PAD),
}
TRIM_PROPS = {
    "barrier": (0.000 + PAD, 0.180 - PAD),
    "crate":   (0.180 + PAD, 0.360 - PAD),
    "tranvia": (0.360 + PAD, 0.540 - PAD),
    "jeepney": (0.540 + PAD, 0.720 - PAD),
    "tire":    (0.720 + PAD, 0.860 - PAD),  # U in [0.04..0.46] rubber/dark steel, [0.54..0.96] dusk glass!
    "tarp":    (0.860 + PAD, 1.000 - PAD),
}


# ---------------------------------------------------------------------------
# Scene, Material & Cycles OptiX Helpers
# ---------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    w = bpy.data.worlds.new("KitWorld")
    nt = w.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs["Strength"].default_value = 1.0
    bpy.context.scene.world = w


def get_trim_material(mat_name, bc_filename, n_filename=None):
    mat = bpy.data.materials.get(mat_name)
    if mat:
        return mat
    mat = bpy.data.materials.new(mat_name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.84
    bsdf.inputs["Metallic"].default_value = 0.0

    bc_path = os.path.join(TEX_DIR, bc_filename)
    if os.path.exists(bc_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(bc_path, check_existing=True)
        img.colorspace_settings.name = "sRGB"
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if n_filename:
        n_path = os.path.join(TEX_DIR, n_filename)
        if os.path.exists(n_path):
            ntex = nt.nodes.new("ShaderNodeTexImage")
            nimg = bpy.data.images.load(n_path, check_existing=True)
            nimg.colorspace_settings.name = "Non-Color"
            ntex.image = nimg
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = 0.75
            nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def setup_optix_gpu(samples=24, ao_dist=1.0):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                sc.cycles.device = "GPU"
                break
        except Exception:
            continue
    else:
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new("BakeWorld")
    sc.world.light_settings.distance = ao_dist


# ---------------------------------------------------------------------------
# BMesh Construction with Guaranteed Non-Zero Orthonormal Trim UVs
# ---------------------------------------------------------------------------
class KitMeshBuilder:
    """Builds clean hard-surface architectural & vehicle parts with:
       - Guaranteed non-zero UV area via per-face orthonormal (T, B) projection into trim V-bands
       - Exact per-face 'tint_zone' float attribute (0.0 wood/stone/metal, 1.0 plaster/concrete/tin)
       - Automatic outward normal winding per closed sub-part."""

    def __init__(self, trim_map, tile_width=4.0):
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")
        self.tint_layer = self.bm.faces.layers.float.new("tint_zone")
        self.trim_map = trim_map
        self.tile_width = tile_width

    def _apply_trim_uvs(self, faces, band_key, tint_zone=0.0, u_range=None, v_sub=(0.0, 1.0)):
        v_lo, v_hi = self.trim_map[band_key]
        va = v_lo + v_sub[0] * (v_hi - v_lo)
        vb = v_lo + v_sub[1] * (v_hi - v_lo)

        for f in faces:
            f[self.tint_layer] = float(tint_zone)
            n = f.normal
            if n.length < 1e-6:
                continue
            n = n.normalized()
            # Choose world-consistent orthonormal tangent basis (T, B) perpendicular to face normal
            ref_up = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.85 else Vector((0.0, 1.0, 0.0))
            t_vec = ref_up.cross(n).normalized()
            b_vec = n.cross(t_vec).normalized()
            # Ensure B points upward on walls so trim bands read right-side up!
            if abs(n.z) < 0.85 and b_vec.z < 0.0:
                b_vec = -b_vec
                t_vec = -t_vec

            us = [loop.vert.co.dot(t_vec) for loop in f.loops]
            vs = [loop.vert.co.dot(b_vec) for loop in f.loops]
            u_min, u_max = min(us), max(us)
            v_min, v_max = min(vs), max(vs)
            du = max(u_max - u_min, 1e-4)
            dv = max(v_max - v_min, 1e-4)

            for loop, u_raw, v_raw in zip(f.loops, us, vs):
                if u_range is not None:
                    u_frac = (u_raw - u_min) / du
                    u_val = u_range[0] + u_frac * (u_range[1] - u_range[0])
                else:
                    u_val = (u_raw - u_min) / self.tile_width
                v_frac = (v_raw - v_min) / dv
                v_val = va + v_frac * (vb - va)
                loop[self.uv_layer].uv = (u_val, v_val)

    def _orient_outward(self, faces):
        """Force closed sub-part to positive signed volume so normals NEVER point inward."""
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        self.bm.normal_update()
        pts = [v.co for f in faces for v in f.verts]
        if not pts:
            return
        center = sum(pts, Vector()) / len(pts)
        vol = 0.0
        for f in faces:
            v0 = f.verts[0].co - center
            for i in range(1, len(f.verts) - 1):
                v1 = f.verts[i].co - center
                v2 = f.verts[i + 1].co - center
                vol += v0.dot(v1.cross(v2)) / 6.0
        if vol < 0.0:
            bmesh.ops.reverse_faces(self.bm, faces=faces)
            self.bm.normal_update()

    def add_box(self, x0, x1, y0, y1, z0, z1, band, tint=0.0, u_range=None, v_sub=(0.0, 1.0),
                rot_euler=None, pivot=None):
        cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
        sx, sy, sz = max(x1 - x0, 1e-3), max(y1 - y0, 1e-3), max(z1 - z0, 1e-3)
        mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        if rot_euler is not None:
            piv = Vector(pivot) if pivot is not None else Vector((cx, cy, cz))
            mat = (Matrix.Translation(piv)
                   @ Euler(rot_euler).to_matrix().to_4x4()
                   @ Matrix.Translation(-piv)
                   @ mat)
        ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat)
        verts = set(ret["verts"])
        faces = [f for f in self.bm.faces if all(v in verts for v in f.verts)]
        self._orient_outward(faces)
        self._apply_trim_uvs(faces, band, tint_zone=tint, u_range=u_range, v_sub=v_sub)
        return faces

    def add_prism_xz(self, pts_xz, y0, y1, band, tint=0.0, u_range=None, v_sub=(0.0, 1.0)):
        front_v = [self.bm.verts.new((x, y0, z)) for x, z in pts_xz]
        back_v = [self.bm.verts.new((x, y1, z)) for x, z in pts_xz]
        faces = []
        n = len(pts_xz)
        faces.append(self.bm.faces.new(front_v))
        faces.append(self.bm.faces.new(list(reversed(back_v))))
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((front_v[i], back_v[i], back_v[j], front_v[j])))
        self._orient_outward(faces)
        self._apply_trim_uvs(faces, band, tint_zone=tint, u_range=u_range, v_sub=v_sub)
        return faces

    def add_prism_yz(self, pts_yz, x0, x1, band, tint=0.0, u_range=None, v_sub=(0.0, 1.0)):
        left_v = [self.bm.verts.new((x0, y, z)) for y, z in pts_yz]
        right_v = [self.bm.verts.new((x1, y, z)) for y, z in pts_yz]
        faces = []
        n = len(pts_yz)
        faces.append(self.bm.faces.new(list(reversed(left_v))))
        faces.append(self.bm.faces.new(right_v))
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((left_v[i], left_v[j], right_v[j], right_v[i])))
        self._orient_outward(faces)
        self._apply_trim_uvs(faces, band, tint_zone=tint, u_range=u_range, v_sub=v_sub)
        return faces

    def add_cylinder(self, p0, p1, radius, segs, band, tint=0.0, u_range=None, v_sub=(0.0, 1.0)):
        v0, v1 = Vector(p0), Vector(p1)
        delta = v1 - v0
        length = delta.length
        if length < 1e-4:
            return []
        mid = (v0 + v1) * 0.5
        q = Vector((0, 0, 1)).rotation_difference(delta.normalized())
        mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
        ret = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=radius, depth=length, matrix=mat
        )
        verts = set(ret["verts"])
        faces = [f for f in self.bm.faces if all(v in verts for v in f.verts)]
        self._orient_outward(faces)
        self._apply_trim_uvs(faces, band, tint_zone=tint, u_range=u_range, v_sub=v_sub)
        return faces

    def to_object(self, name, mat):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# ---------------------------------------------------------------------------
# Blender 5.3 Geometry Nodes: NG_BRANCH_VColorAndSmooth (Contract A Linear Col)
# ---------------------------------------------------------------------------
def get_or_create_gn_vcolor():
    """Live-verified Blender 5.3.1 Geometry Nodes modifier applied right after clamp-safe BEVEL:
       - R = BottomGrime: Z in [0.0, 0.55m] +/- 0.15m 3D noise (hard-capped 0.0 at Z >= 0.70m!)
       - G = EdgeHighlight: detects convex chamfer bevels (Signed Angle in (0.18, 1.10) rad) -> blur 1 iter
       - B = ZoneTintMask: exact face 'tint_zone' (0.0 wood/plinth/metal, 1.0 plaster/concrete/tin)
       - A = 1.0 placeholder (Cycles OptiX ray-traced AO packed into A post-apply)
       - Stores BYTE_COLOR CORNER attribute 'Col' + cleans temp attribute + Shade Smooth!
    """
    ng = bpy.data.node_groups.get("NG_BRANCH_VColor")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("NG_BRANCH_VColor", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_grime = ng.interface.new_socket("GrimeHeight", in_out="INPUT", socket_type="NodeSocketFloat")
    s_grime.default_value = 0.55
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    gi = ng.nodes.new("NodeGroupInput")
    go = ng.nodes.new("NodeGroupOutput")

    # 1. R = BottomGrime: Z in [0.0, 0.55m] +/- 0.15m noise, strictly 0.0 above 0.70m!
    pos = ng.nodes.new("GeometryNodeInputPosition")
    sep = ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(pos.outputs["Position"], sep.inputs["Vector"])

    ns = ng.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 1.8
    ns.inputs["Detail"].default_value = 2.0
    ns.inputs["Roughness"].default_value = 0.5
    ng.links.new(pos.outputs["Position"], ns.inputs["Vector"])

    mr_n = ng.nodes.new("ShaderNodeMapRange")
    mr_n.clamp = True
    mr_n.inputs["From Min"].default_value = 0.25
    mr_n.inputs["From Max"].default_value = 0.75
    mr_n.inputs["To Min"].default_value = -0.15
    mr_n.inputs["To Max"].default_value = 0.15
    ng.links.new(ns.outputs["Fac"], mr_n.inputs["Value"])

    z_pert = ng.nodes.new("ShaderNodeMath")
    z_pert.operation = "ADD"
    ng.links.new(sep.outputs["Z"], z_pert.inputs[0])
    ng.links.new(mr_n.outputs["Result"], z_pert.inputs[1])

    mr_r = ng.nodes.new("ShaderNodeMapRange")
    mr_r.interpolation_type = "SMOOTHSTEP"
    mr_r.clamp = True
    mr_r.inputs["From Min"].default_value = 0.0
    mr_r.inputs["To Min"].default_value = 1.0
    mr_r.inputs["To Max"].default_value = 0.0
    ng.links.new(z_pert.outputs["Value"], mr_r.inputs["Value"])
    ng.links.new(gi.outputs["GrimeHeight"], mr_r.inputs["From Max"])

    mr_cap = ng.nodes.new("ShaderNodeMapRange")
    mr_cap.clamp = True
    mr_cap.inputs["From Min"].default_value = 0.62
    mr_cap.inputs["From Max"].default_value = 0.70
    mr_cap.inputs["To Min"].default_value = 1.0
    mr_cap.inputs["To Max"].default_value = 0.0
    ng.links.new(sep.outputs["Z"], mr_cap.inputs["Value"])

    r_final = ng.nodes.new("ShaderNodeMath")
    r_final.operation = "MULTIPLY"
    ng.links.new(mr_r.outputs["Result"], r_final.inputs[0])
    ng.links.new(mr_cap.outputs["Result"], r_final.inputs[1])

    # 2. G = EdgeHighlight from convex EdgeAngle (chamfered 45-deg bevel ridges -> 0.85, flat -> 0.0)
    ea = ng.nodes.new("GeometryNodeInputMeshEdgeAngle")
    mr_g = ng.nodes.new("ShaderNodeMapRange")
    mr_g.clamp = True
    mr_g.inputs["From Min"].default_value = math.radians(18.0)
    mr_g.inputs["From Max"].default_value = math.radians(60.0)
    mr_g.inputs["To Min"].default_value = 0.0
    mr_g.inputs["To Max"].default_value = 0.90
    ng.links.new(ea.outputs["Signed Angle"], mr_g.inputs["Value"])

    blur_g = ng.nodes.new("GeometryNodeBlurAttribute")
    blur_g.data_type = "FLOAT"
    blur_g.inputs["Iterations"].default_value = 1
    blur_g.inputs["Weight"].default_value = 0.25
    ng.links.new(mr_g.outputs["Result"], blur_g.inputs["Value"])

    # 3. B = ZoneTintMask from face attribute 'tint_zone'
    in_tint = ng.nodes.new("GeometryNodeInputNamedAttribute")
    in_tint.data_type = "FLOAT"
    in_tint.inputs["Name"].default_value = "tint_zone"

    comb = ng.nodes.new("FunctionNodeCombineColor")
    comb.inputs["Alpha"].default_value = 1.0
    ng.links.new(r_final.outputs["Value"], comb.inputs["Red"])
    ng.links.new(blur_g.outputs["Value"], comb.inputs["Green"])
    ng.links.new(in_tint.outputs["Attribute"], comb.inputs["Blue"])

    st_col = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    st_col.data_type = "BYTE_COLOR"
    st_col.domain = "CORNER"
    st_col.inputs["Name"].default_value = "Col"
    ng.links.new(gi.outputs["Geometry"], st_col.inputs["Geometry"])
    ng.links.new(comb.outputs["Color"], st_col.inputs["Value"])

    rm_t = ng.nodes.new("GeometryNodeRemoveAttribute")
    rm_t.inputs["Name"].default_value = "tint_zone"
    ng.links.new(st_col.outputs["Geometry"], rm_t.inputs["Geometry"])

    sm = ng.nodes.new("GeometryNodeSetShadeSmooth")
    sm.domain = "FACE"
    sm.inputs["Shade Smooth"].default_value = True
    ng.links.new(rm_t.outputs["Geometry"], sm.inputs["Mesh"])
    ng.links.new(sm.outputs["Mesh"], go.inputs["Geometry"])
    return ng


def finalize_render_mesh(ob, bevel_width=0.024, grime_height=0.55, ao_dist=1.2, ao_samples=24):
    """Apply clamp-safe 1-seg BEVEL -> 5.3 GN VColor -> WEIGHTED_NORMAL(face_influence) ->
    TRIANGULATE(keep_custom_normals) -> UV1 Lightmap -> Cycles OptiX AO into Col.A."""
    # 1. Clamp-safe 1-segment architectural chamfer bevel (angle_limit=52 deg skips curved 8+ seg cylinders!)
    mod_bev = ob.modifiers.new("ChamferBevel", "BEVEL")
    mod_bev.offset_type = "OFFSET"
    mod_bev.width = float(bevel_width)
    mod_bev.segments = 1
    mod_bev.limit_method = "ANGLE"
    mod_bev.angle_limit = math.radians(52.0)
    mod_bev.use_clamp_overlap = True
    mod_bev.miter_outer = "MITER_SHARP"
    mod_bev.harden_normals = False
    mod_bev.face_strength_mode = "FSTR_AFFECTED"

    # 2. Blender 5.3 Geometry Nodes linear VColor ("Col") + Shade Smooth
    ng = get_or_create_gn_vcolor()
    mod_gn = ob.modifiers.new("GN_VColor", "NODES")
    mod_gn.node_group = ng
    socks = {s.name: s.identifier for s in ng.interface.items_tree if s.in_out == "INPUT"}
    getattr(mod_gn.properties.inputs, socks["GrimeHeight"]).value = float(grime_height)

    # 3. Face-Area Weighted Normals respecting bevel face-strength -> RAZOR-FLAT planes + silky bevel catch!
    mod_wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    mod_wn.mode = "FACE_AREA"
    mod_wn.weight = 50
    mod_wn.keep_sharp = True
    mod_wn.use_face_influence = True

    # 4. Triangulate preserving custom weighted normals 100%
    mod_tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    mod_tri.quad_method = "BEAUTY"
    mod_tri.ngon_method = "BEAUTY"
    mod_tri.keep_custom_normals = True

    with bpy.context.temp_override(object=ob, active_object=ob,
                                   selected_objects=[ob], selected_editable_objects=[ob]):
        for mname in [m.name for m in ob.modifiers]:
            bpy.ops.object.modifier_apply(modifier=mname)

    # 5. Clean any micro-degenerates from clamping WITHOUT breaking custom normals or UV0
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    degen = [f for f in bm.faces if f.calc_area() < 1e-8]
    if degen:
        bmesh.ops.delete(bm, geom=degen, context="FACES")
        bm.to_mesh(me)
    bm.free()

    # Re-apply a light WeightedNormal pass only if degenerates were removed so custom normals remain 100% valid
    if not me.has_custom_normals:
        wn2 = ob.modifiers.new("WN_Restore", "WEIGHTED_NORMAL")
        wn2.mode = "FACE_AREA"
        wn2.weight = 50
        with bpy.context.temp_override(object=ob, active_object=ob,
                                       selected_objects=[ob], selected_editable_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=wn2.name)

    # 6. Ensure UV0 = "UVMap" and generate non-overlapping UV1 = "UVMap_Lightmap"
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    else:
        me.uv_layers[0].name = "UVMap"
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

    # 7. Bake distance-clamped (1.2m per Contract A!) Cycles OptiX AO into __TmpAO -> pack into Col.A
    setup_optix_gpu(samples=ao_samples, ao_dist=ao_dist)
    sc = bpy.context.scene
    hidden = []
    for o in sc.objects:
        if o != ob:
            hidden.append((o, o.hide_render))
            o.hide_render = True

    ao_attr = me.color_attributes.new("__TmpAO", type="BYTE_COLOR", domain="CORNER")
    me.color_attributes.active_color = ao_attr
    me.color_attributes.render_color_index = len(me.color_attributes) - 1
    sc.render.bake.target = "VERTEX_COLORS"
    sc.render.bake.use_selected_to_active = False

    # Temporary ShaderNodeAmbientOcclusion(Distance=1.2m) -> Emission so max_dist=1.2m is strictly honored!
    orig_mats = [s.material for s in ob.material_slots]
    ao_mat = bpy.data.materials.new("__TmpAOBakeMat")
    nt_ao = ao_mat.node_tree
    nt_ao.nodes.clear()
    n_ao = nt_ao.nodes.new("ShaderNodeAmbientOcclusion")
    n_ao.samples = 16
    n_ao.only_local = True
    n_ao.inputs["Distance"].default_value = float(ao_dist)
    n_em = nt_ao.nodes.new("ShaderNodeEmission")
    n_out = nt_ao.nodes.new("ShaderNodeOutputMaterial")
    nt_ao.links.new(n_ao.outputs["AO"], n_em.inputs["Color"])
    nt_ao.links.new(n_em.outputs["Emission"], n_out.inputs["Surface"])
    for s in ob.material_slots:
        s.material = ao_mat

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    r = bpy.ops.object.bake(type="EMIT")

    for s, m in zip(ob.material_slots, orig_mats):
        s.material = m
    bpy.data.materials.remove(ao_mat)
    for o, h in hidden:
        o.hide_render = h
    if r != {"FINISHED"}:
        raise RuntimeError(f"AO vertex bake failed on {ob.name}")

    col_attr = me.color_attributes["Col"]
    n = len(col_attr.data) * 4
    col_buf = np.empty(n, dtype=np.float32)
    ao_buf = np.empty(n, dtype=np.float32)
    col_attr.data.foreach_get("color", col_buf)
    ao_attr.data.foreach_get("color", ao_buf)
    col_buf[3::4] = np.clip(ao_buf[0::4], 0.12, 1.0)
    col_attr.data.foreach_set("color", col_buf)
    me.color_attributes.remove(ao_attr)
    me.color_attributes.active_color = col_attr
    me.color_attributes.render_color_index = list(me.color_attributes).index(col_attr)


def add_ucx_box(base_name, idx, x0, x1, y0, y1, z0, z1):
    cname = f"UCX_{base_name}_{idx:02d}"
    me = bpy.data.meshes.new(cname)
    bm = bmesh.new()
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(cname, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.display_type = "WIRE"
    return ob


# ---------------------------------------------------------------------------
# 10 Vertical Slice Builders (Zero Coplanar Z-Fighting, Crisp Manila Silhouettes)
# ---------------------------------------------------------------------------
def build_1896_wall_4m():
    """1. SM_1896_Wall_4m: 4.0m W x 0.55m D x 4.0m H Spanish-Colonial bahay na bato facade."""
    mat = get_trim_material("M_BRANCH_Trim1896", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png")
    b = KitMeshBuilder(TRIM_1896)

    # Non-overlapping stacked/inset courses (6mm+ offset between every layered plane -> 0 z-fighting!)
    # Left & right full-height corner stone pilasters (X: -2.0..-1.66 and 1.66..2.0, Y: -0.30..0.27)
    b.add_box(-2.00, -1.66, -0.30, 0.27, 0.00, 3.42, "stone", tint=0.0)
    b.add_box(1.66, 2.00, -0.30, 0.27, 0.00, 3.42, "stone", tint=0.0)
    # Center stone foundation plinth (fits strictly BETWEEN pilasters X: -1.66..1.66, Z: 0.0..0.85)
    b.add_box(-1.66, 1.66, -0.28, 0.25, 0.00, 0.85, "stone", tint=0.0)
    # Center lime-stucco wall (fits strictly between pilasters, Z: 0.85..3.42, tint=1.0!)
    b.add_box(-1.66, 1.66, -0.24, 0.25, 0.85, 3.42, "stucco", tint=1.0)
    # Mid-story molded belt cornice protruding cleanly forward of pilasters (Y: -0.36..-0.24, X: -1.99..1.99)
    b.add_box(-1.99, 1.99, -0.36, -0.24, 1.92, 2.06, "cornice", tint=0.0)
    # Upper stepped stone cornice spanning full 4m width (Z: 3.42..3.64, Y: -0.38..0.26)
    b.add_box(-2.00, 2.00, -0.38, 0.26, 3.42, 3.64, "cornice", tint=0.0)
    # Recessed Capiz window frame mounted cleanly in front of stucco (Y: -0.30..-0.24)
    b.add_box(-0.76, 0.76, -0.29, -0.24, 2.24, 3.18, "capiz", tint=0.0)
    # Narra window sill, lintel & side jambs (non-overlapping boxes, wood B=0.0!)
    b.add_box(-0.88, 0.88, -0.37, -0.24, 2.14, 2.24, "narra", tint=0.0)
    b.add_box(-0.88, 0.88, -0.36, -0.24, 3.18, 3.28, "narra", tint=0.0)
    b.add_box(-0.86, -0.76, -0.34, -0.24, 2.24, 3.18, "narra", tint=0.0)
    b.add_box(0.76, 0.86, -0.34, -0.24, 2.24, 3.18, "narra", tint=0.0)
    # Narra roof eave fascia (Z: 3.64..3.82) & 4 timber rafter brackets (Y: -0.60..-0.38)
    b.add_box(-2.00, 2.00, -0.44, 0.25, 3.64, 3.82, "narra", tint=0.0)
    for rx in (-1.50, -0.50, 0.50, 1.50):
        b.add_box(rx - 0.06, rx + 0.06, -0.60, -0.38, 3.54, 3.72, "narra", tint=0.0)
    # Sloped terracotta eave roof lip (seats solidly onto Z=3.82 narra fascia!)
    b.add_prism_yz([(-0.64, 3.78), (0.24, 3.80), (0.24, 4.00), (-0.64, 3.88)], -2.00, 2.00, "terracotta", tint=0.0)

    ob = b.to_object("SM_1896_Wall_4m", mat)
    ucx = [add_ucx_box("SM_1896_Wall_4m", 1, -2.0, 2.0, -0.30, 0.25, 0.0, 4.0)]
    finalize_render_mesh(ob, bevel_width=0.022)
    return ob, ucx


def build_1896_archshop_4m():
    """2. SM_1896_ArchShop_4m: 4.0m W x 0.65m D x 4.0m H Escolta arched shopfront (2.65m x 2.85m clear arch)."""
    mat = get_trim_material("M_BRANCH_Trim1896", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png")
    b = KitMeshBuilder(TRIM_1896)

    # Left & right masonry piers (clear span X in [-1.325, +1.325] = 2.65m!)
    for x0, x1 in ((-2.00, -1.325), (1.325, 2.00)):
        b.add_box(x0, x1, -0.325, 0.325, 0.00, 0.85, "stone", tint=0.0)
        b.add_box(x0, x1, -0.295, 0.295, 0.85, 1.96, "stucco", tint=1.0)
        b.add_box(x0, x1, -0.355, 0.355, 1.96, 2.10, "cornice", tint=0.0)

    # True 8-segment colonial stone arch spandrels (Z: 2.10..3.22, arch center Z=1.68, R=1.325 -> crown 3.005m!)
    # Each wedge meets cleanly edge-to-edge with zero coplanar overlap!
    n_seg = 8
    r_in = 1.325
    r_out = 1.50
    cz = 1.68
    z_top = 3.22
    for i in range(n_seg):
        a0 = math.pi * (i / n_seg)
        a1 = math.pi * ((i + 1) / n_seg)
        ix0, iz0 = r_in * math.cos(a0), cz + r_in * math.sin(a0)
        ix1, iz1 = r_in * math.cos(a1), cz + r_in * math.sin(a1)
        vx0, vz0 = r_out * math.cos(a0), cz + r_out * math.sin(a0)
        vx1, vz1 = r_out * math.cos(a1), cz + r_out * math.sin(a1)
        # Raised stone arch voussoir ring (Y: -0.34..+0.34)
        b.add_prism_xz([(ix0, iz0), (vx0, vz0), (vx1, vz1), (ix1, iz1)], -0.34, 0.34, "stone", tint=0.0)
        # Upper stucco spandrel sits STRICTLY outside voussoir ring (Y: -0.29..+0.29, Z up to 3.22)
        if vz0 < z_top - 0.01 or vz1 < z_top - 0.01:
            ox0 = 2.00 if i == 0 else vx0
            ox1 = -2.00 if i == n_seg - 1 else vx1
            sz0 = min(vz0, z_top - 0.01)
            sz1 = min(vz1, z_top - 0.01)
            if i == 0:
                pts = [(vx0, max(sz0, 2.10)), (2.00, 2.10), (2.00, z_top), (vx1, z_top), (vx1, sz1)]
            elif i == n_seg - 1:
                pts = [(vx0, sz0), (vx0, z_top), (-2.00, z_top), (-2.00, 2.10), (vx1, max(sz1, 2.10))]
            else:
                pts = [(vx0, sz0), (ox0, z_top), (ox1, z_top), (vx1, sz1)]
            b.add_prism_xz(pts, -0.28, 0.28, "stucco", tint=1.0)

    # Keystone protruding cleanly on front & back of crown (stops 1cm below cornice Z=3.22 -> 0 z-fight!)
    b.add_box(-0.15, 0.15, -0.39, 0.39, 2.94, 3.21, "cornice", tint=0.0)

    # Upper cornice (Z 3.22..3.42), clerestory capiz strip (Z 3.42..3.78), narra fascia (3.78..3.90), terracotta (3.90..4.00)
    b.add_box(-2.00, 2.00, -0.40, 0.36, 3.22, 3.42, "cornice", tint=0.0)
    b.add_box(-2.00, -1.78, -0.33, 0.33, 3.42, 3.78, "stone", tint=0.0)
    b.add_box(1.78, 2.00, -0.33, 0.33, 3.42, 3.78, "stone", tint=0.0)
    b.add_box(-1.78, 1.78, -0.29, 0.29, 3.42, 3.78, "capiz", tint=0.0)
    b.add_box(-2.00, 2.00, -0.46, 0.33, 3.78, 3.90, "narra", tint=0.0)
    b.add_prism_yz([(-0.62, 3.88), (0.33, 3.94), (0.33, 4.00), (-0.62, 3.94)], -2.00, 2.00, "terracotta", tint=0.0)

    ob = b.to_object("SM_1896_ArchShop_4m", mat)
    ucx = [
        add_ucx_box("SM_1896_ArchShop_4m", 1, -2.0, -1.325, -0.325, 0.325, 0.0, 2.85),
        add_ucx_box("SM_1896_ArchShop_4m", 2, 1.325, 2.0, -0.325, 0.325, 0.0, 2.85),
        add_ucx_box("SM_1896_ArchShop_4m", 3, -2.0, 2.0, -0.325, 0.325, 2.85, 4.0),
    ]
    finalize_render_mesh(ob, bevel_width=0.020, ao_dist=0.55)
    return ob, ucx


def build_1896_balcony_2p5m():
    """3. SM_1896_Balcony_2p5m: 4.0m W x 2.5m D walkable Azotea balcony overhang."""
    mat = get_trim_material("M_BRANCH_Trim1896", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png")
    b = KitMeshBuilder(TRIM_1896)

    # 4 tapered narra underside corbels (Z 0.0..0.18, wood B=0.0!)
    for cx in (-1.65, -0.55, 0.55, 1.65):
        b.add_prism_yz([(-1.18, 0.10), (1.22, 0.0), (1.22, 0.18), (-1.18, 0.18)], cx - 0.10, cx + 0.10, "narra", tint=0.0)
    # Molded cornice lip (Z 0.18..0.26) & walkable stone deck slab (Z 0.26..0.40, full 4.0 x 2.5m!)
    b.add_box(-2.00, 2.00, -1.25, 1.25, 0.18, 0.26, "cornice", tint=0.0)
    b.add_box(-1.98, 1.98, -1.23, 1.23, 0.26, 0.40, "stone", tint=0.0)
    # Corner stone piers (Z 0.40..1.18) + molded pier caps (Z 1.18..1.25)
    for sx in (-1.84, 1.84):
        b.add_box(sx - 0.14, sx + 0.14, -1.23, -0.97, 0.40, 1.18, "stone", tint=0.0)
        b.add_box(sx - 0.16, sx + 0.16, -1.25, -0.95, 1.18, 1.25, "cornice", tint=0.0)
    # Front stone knee curb + wrought-iron railing + narra handrail (strictly between piers X: -1.70..1.70!)
    b.add_box(-1.70, 1.70, -1.21, -1.01, 0.40, 0.62, "stone", tint=0.0)
    b.add_box(-1.70, 1.70, -1.14, -1.08, 0.62, 1.16, "iron", tint=0.0)
    b.add_box(-1.70, 1.70, -1.19, -1.03, 1.16, 1.24, "narra", tint=0.0)

    ob = b.to_object("SM_1896_Balcony_2p5m", mat)
    ucx = [
        add_ucx_box("SM_1896_Balcony_2p5m", 1, -2.0, 2.0, -1.25, 1.25, 0.0, 0.40),
        add_ucx_box("SM_1896_Balcony_2p5m", 2, -2.0, 2.0, -1.25, -1.00, 0.40, 1.25),
    ]
    finalize_render_mesh(ob, bevel_width=0.018)
    return ob, ucx


def build_2026_shopfront_4m():
    """4. SM_2026_Shopfront_4m: 4.0m W x 0.60m D x 4.0m H Avenida / Karinderya concrete shopfront."""
    mat = get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = KitMeshBuilder(TRIM_2026)

    # Left & right pillars (non-overlapping stacked curb 0..0.38 -> concrete 0.38..2.65)
    for x0, x1 in ((-2.00, -1.45), (1.45, 2.00)):
        b.add_box(x0, x1, -0.32, 0.30, 0.00, 0.38, "curb", tint=0.0)
        b.add_box(x0, x1, -0.30, 0.30, 0.38, 2.65, "concrete", tint=1.0)
    # Upper continuous concrete lintel & fascia (Z: 2.65..3.86) + parapet cap (Z: 3.86..4.00)
    b.add_box(-2.00, 2.00, -0.30, 0.30, 2.65, 3.86, "concrete", tint=1.0)
    b.add_box(-2.00, 2.00, -0.35, 0.32, 3.86, 4.00, "cap", tint=0.0)
    # Half-rolled rolap steel shutter (strictly inside bay X: -1.45..1.45, Z: 2.48..2.65 + drum above on front -Y)
    b.add_box(-1.45, 1.45, -0.26, -0.10, 2.48, 2.65, "rolap", tint=0.0)
    b.add_box(-1.44, 1.44, -0.44, -0.30, 2.66, 2.94, "steel", tint=0.0)
    # Sloped corrugated GI tin awning cleanly forward of front wall (Y: -1.35..-0.30)
    b.add_prism_yz([(-1.35, 2.72), (-0.30, 3.04), (-0.30, 3.14), (-1.35, 2.80)], -1.94, 1.94, "gitin", tint=1.0)
    # Two diagonal steel awning struts (8-seg cylinders, untouched by 52-deg bevel!)
    for sx in (-1.70, 1.70):
        b.add_cylinder((sx, -0.30, 2.22), (sx, -1.24, 2.75), 0.036, 8, "steel", tint=0.0)
    # Band 2 Manila boxy AC condenser mounted cleanly forward of fascia (Y: -0.68..-0.30)
    b.add_box(0.84, 1.66, -0.68, -0.30, 3.20, 3.74, "cap", tint=0.0)
    # LRT transit accent stripe mounted on front face (X: -1.94..0.74 so it never touches AC unit!)
    b.add_box(-1.94, 0.74, -0.35, -0.30, 3.40, 3.68, "lrtband", tint=0.0)

    ob = b.to_object("SM_2026_Shopfront_4m", mat)
    ucx = [
        add_ucx_box("SM_2026_Shopfront_4m", 1, -2.0, -1.45, -0.30, 0.30, 0.0, 2.65),
        add_ucx_box("SM_2026_Shopfront_4m", 2, 1.45, 2.0, -0.30, 0.30, 0.0, 2.65),
        add_ucx_box("SM_2026_Shopfront_4m", 3, -2.0, 2.0, -0.30, 0.30, 2.65, 4.0),
    ]
    finalize_render_mesh(ob, bevel_width=0.022)
    return ob, ucx


def build_2026_lrt_pier():
    """5. SM_2026_LRT_Pier: EXACT 2.4m x 2.4m x 4.5m chamfered Manila LRT-1 viaduct T-pier."""
    mat = get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = KitMeshBuilder(TRIM_2026)

    # Stacked non-overlapping tiers: curb plinth -> cap collar -> fluted concrete shaft -> flared T-cap -> bearing cap
    b.add_box(-1.20, 1.20, -1.20, 1.20, 0.00, 0.56, "curb", tint=0.0)
    b.add_box(-1.10, 1.10, -1.10, 1.10, 0.56, 0.72, "cap", tint=0.0)
    # Central concrete shaft (1.80 x 1.80m, Z: 0.72..3.35)
    b.add_box(-0.90, 0.90, -0.90, 0.90, 0.72, 3.35, "concrete", tint=1.0)
    # 4 corner structural vertical buttress fins (seated 6cm into 0.90m shaft -> solid contact, 0 z-fight!)
    for sx in (-1.00, 1.00):
        for sy in (-1.00, 1.00):
            x0, x1 = (-1.04, -0.84) if sx < 0 else (0.84, 1.04)
            y0, y1 = (-1.04, -0.84) if sy < 0 else (0.84, 1.04)
            b.add_box(x0, x1, y0, y1, 0.72, 3.35, "cap", tint=0.0)
    # Flared hammerhead T-cap (Z: 3.35..3.94)
    b.add_prism_xz([(-0.90, 3.35), (0.90, 3.35), (1.18, 3.94), (-1.18, 3.94)], -1.14, 1.14, "concrete", tint=1.0)
    # LRT Royal Blue/Yellow transit band (Z: 3.94..4.34) + bearing top cap (Z: 4.34..4.50)
    b.add_box(-1.20, 1.20, -1.20, 1.20, 3.94, 4.34, "lrtband", tint=0.0)
    b.add_box(-1.18, 1.18, -1.18, 1.18, 4.34, 4.50, "cap", tint=0.0)

    ob = b.to_object("SM_2026_LRT_Pier", mat)
    ucx = [add_ucx_box("SM_2026_LRT_Pier", 1, -1.20, 1.20, -1.20, 1.20, 0.0, 4.50)]
    finalize_render_mesh(ob, bevel_width=0.036)
    return ob, ucx


def build_2026_scaffold_catwalk_2p5m():
    """6. SM_2026_ScaffoldCatwalk_2p5m: 4.0m W x 2.5m D walkable rooftop scaffold overhang."""
    mat = get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = KitMeshBuilder(TRIM_2026)

    # 4 cantilevered steel I-beam outriggers (Z: 0.0..0.24)
    for cx in (-1.75, -0.58, 0.58, 1.75):
        b.add_prism_yz([(-1.20, 0.14), (1.22, 0.0), (1.22, 0.24), (-1.20, 0.24)], cx - 0.075, cx + 0.075, "steel", tint=0.0)
    # Corrugated GI walkable deck (Z: 0.24..0.38, X: -2.0..2.0, Y: -1.18..1.18)
    b.add_box(-2.00, 2.00, -1.18, 1.18, 0.24, 0.38, "gitin", tint=1.0)
    # Front yellow/dark curb toe-kick (Y: -1.25..-1.18) & back steel edge beam (Y: 1.18..1.25)
    b.add_box(-2.00, 2.00, -1.25, -1.18, 0.20, 0.45, "curb", tint=0.0)
    b.add_box(-2.00, 2.00, 1.18, 1.25, 0.20, 0.38, "steel", tint=0.0)
    # Front tubular scaffold safety rail (8-seg smooth pipes, cleanly offset from posts!)
    for px in (-1.88, -0.64, 0.64, 1.88):
        b.add_cylinder((px, -1.12, 0.38), (px, -1.12, 1.23), 0.036, 8, "steel", tint=0.0)
    for rz in (0.80, 1.20):
        b.add_cylinder((-1.92, -1.18, rz), (1.92, -1.18, rz), 0.030, 8, "steel", tint=0.0)
    # Center X-brace bars (8-seg smooth pipes -> 45 deg < 52 deg bevel limit -> 0 degenerate clamp edges!)
    b.add_cylinder((-0.64, -1.07, 0.42), (0.64, -1.07, 1.18), 0.024, 8, "cap", tint=0.0)
    b.add_cylinder((0.64, -1.16, 0.42), (-0.64, -1.16, 1.18), 0.024, 8, "cap", tint=0.0)

    ob = b.to_object("SM_2026_ScaffoldCatwalk_2p5m", mat)
    ucx = [
        add_ucx_box("SM_2026_ScaffoldCatwalk_2p5m", 1, -2.0, 2.0, -1.25, 1.25, 0.0, 0.38),
        add_ucx_box("SM_2026_ScaffoldCatwalk_2p5m", 2, -2.0, 2.0, -1.24, -1.04, 0.38, 1.23),
    ]
    finalize_render_mesh(ob, bevel_width=0.016)
    return ob, ucx


def build_mid_footbridge_span():
    """7. SM_Mid_Footbridge_Span: 12.0m span (X) x 6.5m wide (Y) arched Manila steel truss footbridge."""
    mat = get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = KitMeshBuilder(TRIM_2026)

    # Walkable concrete bridge deck (12.0m X by 6.10m Y inside side girders, Z: 0.0..0.42m)
    b.add_box(-6.00, 6.00, -3.05, 3.05, 0.00, 0.42, "concrete", tint=1.0)
    # Left & right structural steel fascia girders + solid chest-height parapet walls (Y: +/-3.05..3.25)
    for y0, y1 in ((-3.25, -3.05), (3.05, 3.25)):
        b.add_box(-6.00, 6.00, y0, y1, 0.00, 0.46, "steel", tint=0.0)
        b.add_box(-5.98, 5.98, y0 + 0.02, y1 - 0.02, 0.46, 1.42, "steel", tint=0.0)

    # 6-bay arched Pratt steel side trusses (smooth 8-seg pipes -> sleek & ultra low-poly!)
    n_bays = 6
    xs = [-5.80 + i * (11.60 / n_bays) for i in range(n_bays + 1)]

    def arch_z(x):
        t = x / 5.80
        return 3.75 - 0.90 * (t * t)

    for sy in (-3.15, 3.15):
        for i, x in enumerate(xs):
            zt = arch_z(x)
            b.add_box(x - 0.08, x + 0.08, sy - 0.07, sy + 0.07, 1.42, zt, "steel", tint=0.0)
            if i < n_bays:
                xn = xs[i + 1]
                zn = arch_z(xn)
                b.add_cylinder((x, sy, zt - 0.04), (xn, sy, zn - 0.04), 0.085, 8, "steel", tint=0.0)
                if i < n_bays // 2:
                    b.add_cylinder((x, sy, 1.44), (xn, sy, zn - 0.08), 0.055, 8, "steel", tint=0.0)
                else:
                    b.add_cylinder((x, sy, zt - 0.08), (xn, sy, 1.44), 0.055, 8, "steel", tint=0.0)

    # Overhead transverse steel tie-beams (seated solidly into +/-3.15 arch posts!)
    for x in xs:
        zt = arch_z(x)
        b.add_box(x - 0.06, x + 0.06, -3.14, 3.14, zt - 0.14, zt + 0.03, "steel", tint=0.0)

    # Single smooth continuous extruded arched corrugated GI canopy roof seated flush on tie-beams!
    roof_pts = []
    for x in xs:
        roof_pts.append((x, arch_z(x) + 0.00))
    for x in reversed(xs):
        roof_pts.append((x, arch_z(x) + 0.13))
    b.add_prism_xz(roof_pts, -2.92, 2.92, "gitin", tint=1.0)

    ob = b.to_object("SM_Mid_Footbridge_Span", mat)
    ucx = [
        add_ucx_box("SM_Mid_Footbridge_Span", 1, -6.0, 6.0, -3.25, 3.25, 0.0, 0.42),
        add_ucx_box("SM_Mid_Footbridge_Span", 2, -6.0, 6.0, -3.25, -2.95, 0.42, 1.42),
        add_ucx_box("SM_Mid_Footbridge_Span", 3, -6.0, 6.0, 2.95, 3.25, 0.42, 1.42),
    ]
    finalize_render_mesh(ob, bevel_width=0.020, ao_dist=0.55)
    return ob, ucx


def build_cover_waist_barrier():
    """8. SM_Cover_WaistBarrier: EXACT 3.0m x 1.4m x 1.15m Twin-Silhouette Waist Cover."""
    mat = get_trim_material("M_BRANCH_TrimProps", "T_Trim_StreetProps_BC.png", None)
    b = KitMeshBuilder(TRIM_PROPS)

    # Sculpted Jersey barrier concrete body (X: -1.46..+1.46, Y: -0.70..+0.70, Z: 0.0..1.15m)
    profile_yz = [
        (-0.70, 0.00), (0.70, 0.00),
        (0.70, 0.24), (0.44, 0.48),
        (0.32, 1.15), (-0.32, 1.15),
        (-0.44, 0.48), (-0.70, 0.24),
    ]
    b.add_prism_yz(profile_yz, -1.45, 1.45, "barrier", tint=1.0, v_sub=(0.0, 0.62))

    # Raised Manila yellow/dark hazard bumper stripe collar around upper crest (protrudes cleanly 2.5cm!)
    b.add_box(-1.42, 1.42, -0.39, 0.39, 0.84, 1.06, "barrier", tint=0.0, v_sub=(0.66, 0.98))

    # Bolted steel end-bumper plates (strictly outside X=+/-1.45 -> X: -1.50..-1.45 and 1.45..1.50!)
    b.add_box(-1.50, -1.45, -0.66, 0.66, 0.04, 0.46, "tire", tint=0.0, u_range=(0.04, 0.46))
    b.add_box(1.45, 1.50, -0.66, 0.66, 0.04, 0.46, "tire", tint=0.0, u_range=(0.04, 0.46))
    # Forklift anchor foot blocks cleanly inset inside base bottom (Z: 0.00..0.14, Y protrudes 1cm)
    for lx in (-0.84, 0.84):
        b.add_box(lx - 0.20, lx + 0.20, -0.71, -0.68, 0.00, 0.14, "tire", tint=0.0, u_range=(0.04, 0.46))
        b.add_box(lx - 0.20, lx + 0.20, 0.68, 0.71, 0.00, 0.14, "tire", tint=0.0, u_range=(0.04, 0.46))

    ob = b.to_object("SM_Cover_WaistBarrier", mat)
    ucx = [add_ucx_box("SM_Cover_WaistBarrier", 1, -1.50, 1.50, -0.70, 0.70, 0.0, 1.15)]
    finalize_render_mesh(ob, bevel_width=0.022)
    return ob, ucx


def build_hero_tranvia():
    """9. SM_Hero_Tranvia: 1896 Manila Streetcar locked to EXACT 2.6 x 6.8 x 2.15m UCX parity
    with 1.15m mantleable front deck; brass trolley pole above 2.15m is visual-only!"""
    mat = get_trim_material("M_BRANCH_TrimProps", "T_Trim_StreetProps_BC.png", None)
    b = KitMeshBuilder(TRIM_PROPS)

    # Undercarriage chassis frame (Z 0.22..0.46)
    b.add_box(-0.98, 0.98, -3.14, 3.24, 0.22, 0.46, "tire", tint=0.0, u_range=(0.04, 0.46))
    # 4 flanged iron streetcar wheels resting cleanly at Z=0.0 (12-seg smooth cylinders!)
    for wy in (-2.05, -0.85, 1.25, 2.45):
        for wx in (-1.08, 1.08):
            b.add_cylinder((wx - 0.09, wy, 0.34), (wx + 0.09, wy, 0.34), 0.34, 12, "tire", tint=0.0, u_range=(0.04, 0.46))

    # --- FRONT MANTLEABLE MOTORMAN DECK (Y: -3.40..-1.65, Z: 0.0..1.15m EXACT!) ---
    b.add_prism_yz([(-3.40, 0.10), (-3.14, 0.10), (-3.14, 0.46), (-3.28, 0.38)], -1.16, 1.16, "tire", tint=0.0, u_range=(0.04, 0.46))
    b.add_box(-1.26, 1.26, -3.14, -1.65, 0.46, 1.15, "tranvia", tint=0.0, v_sub=(0.0, 0.72))
    b.add_box(-1.30, 1.30, -3.28, -3.14, 0.44, 0.56, "tire", tint=0.0, u_range=(0.04, 0.46))
    b.add_cylinder((0.0, -3.28, 0.86), (0.0, -3.14, 0.86), 0.14, 10, "barrier", tint=0.0, v_sub=(0.68, 0.96))

    # --- MAIN HERITAGE COACH CABIN (Y: -1.65..+3.40, Z: 0.0..2.15m EXACT!) ---
    # Lower maroon + teak coach hull (Z: 0.46..1.24, full width 2.56m, meets front deck cleanly at Y=-1.65!)
    b.add_box(-1.28, 1.28, -1.65, 3.36, 0.46, 1.24, "tranvia", tint=0.0, v_sub=(0.0, 0.68))
    b.add_box(-1.22, 1.22, 3.36, 3.40, 0.34, 0.52, "tire", tint=0.0, u_range=(0.04, 0.46))
    # Upper recessed dusk-tinted glass core (Z: 1.24..1.84, inset 8cm from outer hull)
    b.add_box(-1.18, 1.18, -1.58, 3.28, 1.24, 1.84, "tire", tint=0.0, u_range=(0.54, 0.96))
    # Teak & cream heritage window mullions (outside glass core X: +/-1.18..1.28, Z: 1.24..1.84)
    for wy in (-1.52, -0.58, 0.36, 1.30, 2.24, 3.22):
        b.add_box(-1.28, -1.18, wy - 0.08, wy + 0.08, 1.24, 1.84, "tranvia", tint=0.0, v_sub=(0.55, 0.98))
        b.add_box(1.18, 1.28, wy - 0.08, wy + 0.08, 1.24, 1.84, "tranvia", tint=0.0, v_sub=(0.55, 0.98))
    # Cream upper transom band (Z: 1.84..1.94)
    b.add_box(-1.28, 1.28, -1.65, 3.36, 1.84, 1.94, "tranvia", tint=0.0, v_sub=(0.68, 0.98))
    # Curved vaulted roof + clerestory monitor capped cleanly at Z = 2.15m!
    roof_pts = [(-1.30, 1.94), (1.30, 1.94), (1.14, 2.06), (0.68, 2.08), (0.58, 2.15),
                (-0.58, 2.15), (-0.68, 2.08), (-1.14, 2.06)]
    b.add_prism_xz(roof_pts, -1.67, 3.38, "crate", tint=0.0)

    # --- VISUAL-ONLY BRASS TROLLEY POLE (above 2.15m, ZERO collider!) ---
    b.add_box(-0.24, 0.24, 0.56, 1.14, 2.15, 2.26, "tire", tint=0.0, u_range=(0.04, 0.46))
    b.add_cylinder((0.0, 0.85, 2.24), (0.0, 2.85, 4.35), 0.032, 8, "barrier", tint=0.0, v_sub=(0.68, 0.96))
    b.add_cylinder((-0.24, 2.85, 4.35), (0.24, 2.85, 4.35), 0.044, 8, "barrier", tint=0.0, v_sub=(0.68, 0.96))

    ob = b.to_object("SM_Hero_Tranvia", mat)
    ucx = [
        add_ucx_box("SM_Hero_Tranvia", 1, -1.30, 1.30, -3.40, -1.65, 0.0, 1.15),
        add_ucx_box("SM_Hero_Tranvia", 2, -1.30, 1.30, -1.65, 3.40, 0.0, 2.15),
    ]
    finalize_render_mesh(ob, bevel_width=0.018)
    return ob, ucx


def build_hero_jeepney():
    """10. SM_Hero_Jeepney: 2026 Manila Jeepney locked to EXACT 2.6 x 6.8 x 2.15m UCX parity
    with 1.15m mantleable front hood!"""
    mat = get_trim_material("M_BRANCH_TrimProps", "T_Trim_StreetProps_BC.png", None)
    b = KitMeshBuilder(TRIM_PROPS)

    # Undercarriage chassis frame (Z: 0.24..0.44, narrower than wheels)
    b.add_box(-0.92, 0.92, -3.14, 3.24, 0.24, 0.44, "tire", tint=0.0, u_range=(0.04, 0.46))
    # 4 chunky rubber Jeepney wheels touching Z=0.0 (12-seg smooth cylinders, radius=0.40, strictly outside chassis!)
    for wy in (-2.42, 1.98):
        for wx in (-1.10, 1.10):
            b.add_cylinder((wx - 0.15, wy, 0.40), (wx + 0.15, wy, 0.40), 0.40, 12, "tire", tint=0.0, u_range=(0.04, 0.46))

    # --- FRONT MANTLEABLE JEEPNEY HOOD & BULLBAR (Y: -3.40..-1.65, Z: 0.0..1.15m EXACT!) ---
    # Heavy stainless front bumper + twin-bar chrome bullbar (Y: -3.40..-3.18)
    b.add_box(-1.26, 1.26, -3.40, -3.18, 0.34, 0.56, "jeepney", tint=0.0, v_sub=(0.0, 0.24))
    b.add_cylinder((-1.14, -3.32, 0.88), (1.14, -3.32, 0.88), 0.036, 8, "jeepney", tint=0.0, v_sub=(0.0, 0.22))
    for bx in (-0.82, 0.82):
        b.add_cylinder((bx, -3.32, 0.56), (bx, -3.32, 0.86), 0.036, 8, "jeepney", tint=0.0, v_sub=(0.0, 0.22))
    # Iconic long flat Jeepney hood capped cleanly at Z = 1.15m! (Y: -3.18..-1.65, X: -0.84..+0.84)
    b.add_box(-0.84, 0.84, -3.18, -1.65, 0.44, 1.15, "jeepney", tint=1.0, v_sub=(0.0, 0.95))
    # Slotted radiator grille face mounted cleanly in front of hood (Y: -3.23..-3.18) + twin headlights
    b.add_box(-0.74, 0.74, -3.23, -3.18, 0.58, 1.04, "tire", tint=0.0, u_range=(0.04, 0.46))
    for hx in (-1.02, 1.02):
        b.add_cylinder((hx, -3.24, 0.84), (hx, -3.12, 0.84), 0.105, 10, "barrier", tint=0.0, v_sub=(0.68, 0.96))
    # Flared front fenders strictly outside hood (X: -1.29..-0.84 and +0.84..+1.29, Z: 0.58..0.94 -> clears 0.40r wheels!)
    for fx0, fx1 in ((-1.29, -0.84), (0.84, 1.29)):
        b.add_prism_yz([(-3.16, 0.62), (-1.65, 0.62), (-1.65, 0.94), (-2.15, 0.96), (-3.10, 0.88)],
                       fx0, fx1, "jeepney", tint=0.0, v_sub=(0.24, 0.78))

    # --- EXTENDED JEEPNEY PASSENGER CABIN (Y: -1.65..+3.40, Z: 0.0..2.15m EXACT!) ---
    # Lower brushed stainless body + Manila racing stripes (Z: 0.44..1.26, meets hood cleanly at Y=-1.65)
    b.add_box(-1.28, 1.28, -1.65, 3.34, 0.44, 1.26, "jeepney", tint=1.0, v_sub=(0.0, 0.98))
    # Rear boarding step seated solidly into chassis/cabin (Y: 3.18..3.40) & twin vertical grab bars
    b.add_box(-0.90, 0.90, 3.18, 3.40, 0.28, 0.45, "tire", tint=0.0, u_range=(0.04, 0.46))
    for gx in (-0.84, 0.84):
        b.add_cylinder((gx, 3.35, 0.44), (gx, 3.35, 1.94), 0.028, 8, "jeepney", tint=0.0, v_sub=(0.0, 0.22))
    # Sloped Jeepney twin-pane windshield & recessed glass core (Z: 1.26..1.92, inset 10cm inside side pillars)
    b.add_prism_yz([(-1.62, 1.26), (-1.28, 1.92), (3.26, 1.92), (3.26, 1.26)], -1.18, 1.18,
                   "tire", tint=0.0, u_range=(0.54, 0.96))
    # Window pillars strictly outside glass core (X: +/-1.18..1.28, Z: 1.26..1.92)
    for py in (-1.26, -0.32, 0.62, 1.56, 2.50, 3.24):
        b.add_box(-1.28, -1.18, py - 0.08, py + 0.08, 1.26, 1.92, "jeepney", tint=0.0, v_sub=(0.0, 0.28))
        b.add_box(1.18, 1.28, py - 0.08, py + 0.08, 1.26, 1.92, "jeepney", tint=0.0, v_sub=(0.0, 0.28))
    # Stainless roofline overhang + brow visor (Z: 1.92..2.08)
    b.add_box(-1.29, 1.29, -1.54, 3.34, 1.92, 2.08, "jeepney", tint=1.0, v_sub=(0.0, 0.35))
    # Chrome roof rack rails reaching exactly Z = 2.15m (with stanchion posts touching Z=2.08!)
    for rx in (-1.04, 1.04):
        b.add_cylinder((rx, -1.08, 2.12), (rx, 3.12, 2.12), 0.028, 8, "jeepney", tint=0.0, v_sub=(0.0, 0.22))
        for sy in (-1.00, 1.02, 3.04):
            b.add_cylinder((rx, sy, 2.07), (rx, sy, 2.12), 0.022, 6, "jeepney", tint=0.0, v_sub=(0.0, 0.22))

    ob = b.to_object("SM_Hero_Jeepney", mat)
    ucx = [
        add_ucx_box("SM_Hero_Jeepney", 1, -1.30, 1.30, -3.40, -1.65, 0.0, 1.15),
        add_ucx_box("SM_Hero_Jeepney", 2, -1.30, 1.30, -1.65, 3.40, 0.0, 2.15),
    ]
    finalize_render_mesh(ob, bevel_width=0.018)
    return ob, ucx


# ---------------------------------------------------------------------------
# Export, Contract A Verification & Contact Sheet QA
# ---------------------------------------------------------------------------
def export_and_verify_asset(asset_name, ob, ucx_list):
    os.makedirs(EXPORT_DIR, exist_ok=True)
    os.makedirs(BLEND_DIR, exist_ok=True)
    os.makedirs(QA_DIR, exist_ok=True)

    # 1. Run blender-asset-qa qa_check & mesh_stats
    qa_res = qa_check.run(objects=[ob.name], profile="game", eps=0.003, tol=0.015)
    stat_res = mesh_stats.run(objects=[ob.name] + [u.name for u in ucx_list], budget="mobile")

    # 2. Save .blend source
    blend_path = os.path.join(BLEND_DIR, f"{asset_name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # 3. Render multi-angle visual QA sheets (solid + material)
    solid_sheet = os.path.join(QA_DIR, f"{asset_name}_solid.png")
    mat_sheet = os.path.join(QA_DIR, f"{asset_name}_material.png")
    review_shots.run(objects=[ob.name], out=solid_sheet,
                     views=["front", "right", "top", "three_quarter"], mode="solid", res=384)
    review_shots.run(objects=[ob.name], out=mat_sheet,
                     views=["front", "right", "top", "three_quarter"], mode="material", res=384)

    # 4. Export FBX (Contract A: FBX_SCALE_ALL, bake_space_transform=True, colors_type='LINEAR')
    fbx_path = os.path.join(EXPORT_DIR, f"{asset_name}.fbx")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for u in ucx_list:
        u.select_set(True)
    bpy.context.view_layer.objects.active = ob
    r = bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        object_types={"MESH", "EMPTY"},
        use_mesh_modifiers=True,
        apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=True,
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        use_triangles=True,
        use_tspace=True,
        colors_type="LINEAR",
        prioritize_active_color=True,
        bake_anim=False,
    )
    if r != {"FINISHED"} or not os.path.exists(fbx_path):
        raise RuntimeError(f"FBX export failed for {asset_name}")

    # 5. Re-import exported FBX into clean temp scene and assert Contract A!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    imp_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    render_imp = next((o for o in imp_meshes if not o.name.startswith("UCX_")), None)
    ucx_imp = [o for o in imp_meshes if o.name.startswith("UCX_")]

    assert render_imp is not None, f"{asset_name}: missing render mesh on FBX reimport"
    me = render_imp.data
    uv_names = [u.name for u in me.uv_layers]
    has_uv0 = "UVMap" in uv_names
    has_uv1 = "UVMap_Lightmap" in uv_names
    has_col = len(me.color_attributes) >= 1
    has_cn = me.has_custom_normals

    ca = me.color_attributes[0]
    n_c = len(ca.data)
    raw = np.empty(n_c * 4, dtype=np.float32)
    ca.data.foreach_get("color_srgb", raw)  # verbatim raw floats written by colors_type='LINEAR'
    raw = raw.reshape(n_c, 4)

    # Check Z >= 0.70m grime ceiling on actual vertex positions!
    bpy.context.view_layer.update()
    mw = render_imp.matrix_world
    loop_z = np.array([(mw @ me.vertices[l.vertex_index].co).z for l in me.loops], dtype=np.float32)
    high_mask = loop_z >= 0.72
    r_above_72 = float(raw[high_mask, 0].max()) if np.any(high_mask) else 0.0

    vc_stats = {
        "r_min_max": [round(float(raw[:, 0].min()), 3), round(float(raw[:, 0].max()), 3)],
        "r_max_above_0p72m": round(r_above_72, 3),
        "g_min_max": [round(float(raw[:, 1].min()), 3), round(float(raw[:, 1].max()), 3)],
        "b_min_max": [round(float(raw[:, 2].min()), 3), round(float(raw[:, 2].max()), 3)],
        "a_mean": round(float(raw[:, 3].mean()), 3),
        "a_min_max": [round(float(raw[:, 3].min()), 3), round(float(raw[:, 3].max()), 3)],
    }

    ucx_max_verts = max((len(u.data.vertices) for u in ucx_imp), default=0)
    pts = [mw @ Vector(c) for c in render_imp.bound_box]
    dims = [round(max(p[i] for p in pts) - min(p[i] for p in pts), 3) for i in range(3)]
    ucx_pts = [u.matrix_world @ Vector(c) for u in ucx_imp for c in u.bound_box]
    ucx_dims = [round(max(p[i] for p in ucx_pts) - min(p[i] for p in ucx_pts), 3) for i in range(3)] if ucx_pts else [0, 0, 0]

    contract_ok = (
        qa_res["pass"]
        and stat_res["budget"]["pass"]
        and has_uv0 and has_uv1 and has_col and has_cn
        and len(ucx_imp) >= 1 and ucx_max_verts <= 32
        and vc_stats["r_min_max"][1] > 0.5 and vc_stats["r_max_above_0p72m"] <= 0.02
        and vc_stats["g_min_max"][1] > 0.3
        and 0.35 <= vc_stats["a_mean"] <= 0.99
    )

    return {
        "asset": asset_name,
        "fbx_kb": round(os.path.getsize(fbx_path) / 1024.0, 1),
        "tris": stat_res["total_tris"],
        "materials": stat_res["unique_materials"],
        "qa_pass": qa_res["pass"],
        "qa_errors": qa_res["errors"],
        "qa_warnings": qa_res["warnings"],
        "budget_pass": stat_res["budget"]["pass"],
        "budget_over": stat_res["budget"]["over"],
        "uv_layers": uv_names,
        "has_custom_normals": has_cn,
        "vc_linear_stats": vc_stats,
        "ucx_count": len(ucx_imp),
        "ucx_max_verts": ucx_max_verts,
        "render_dims_xyz": dims,
        "ucx_dims_xyz": ucx_dims,
        "contract_ok": contract_ok,
        "solid_sheet": solid_sheet,
        "material_sheet": mat_sheet,
    }


def make_master_collage(asset_reports, key, out_path):
    tile = 384
    cols, rows = 5, 2
    canvas = np.full((rows * tile, cols * tile, 4), 0.16, dtype=np.float32)
    canvas[..., 3] = 1.0
    for idx, r in enumerate(asset_reports[:10]):
        base = os.path.splitext(r[key])[0]
        p = base + "_three_quarter.png"
        if not os.path.exists(p):
            p = r[key]
        im = bpy.data.images.load(p, check_existing=False)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        arr = buf.reshape(h, w, 4)
        ys = np.linspace(0, h - 1, tile).astype(int)
        xs = np.linspace(0, w - 1, tile).astype(int)
        thumb = arr[np.ix_(ys, xs)]
        rr = rows - 1 - (idx // cols)
        cc = idx % cols
        canvas[rr * tile:(rr + 1) * tile, cc * tile:(cc + 1) * tile, :] = thumb
        bpy.data.images.remove(im)

    out_im = bpy.data.images.new("__MasterSheet", cols * tile, rows * tile, alpha=False)
    out_im.colorspace_settings.name = "sRGB"
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)


def main():
    t0 = time.perf_counter()
    builders = [
        ("SM_1896_Wall_4m", build_1896_wall_4m),
        ("SM_1896_ArchShop_4m", build_1896_archshop_4m),
        ("SM_1896_Balcony_2p5m", build_1896_balcony_2p5m),
        ("SM_2026_Shopfront_4m", build_2026_shopfront_4m),
        ("SM_2026_LRT_Pier", build_2026_lrt_pier),
        ("SM_2026_ScaffoldCatwalk_2p5m", build_2026_scaffold_catwalk_2p5m),
        ("SM_Mid_Footbridge_Span", build_mid_footbridge_span),
        ("SM_Cover_WaistBarrier", build_cover_waist_barrier),
        ("SM_Hero_Tranvia", build_hero_tranvia),
        ("SM_Hero_Jeepney", build_hero_jeepney),
    ]

    reports = []
    for name, fn in builders:
        reset_scene()
        ob, ucx = fn()
        rep = export_and_verify_asset(name, ob, ucx)
        reports.append(rep)

    reset_scene()
    os.makedirs(BRAIN_DIR, exist_ok=True)
    sheet_mat_qa = os.path.join(QA_DIR, "BRANCH_VerticalSlice_10Assets_Material.png")
    sheet_solid_qa = os.path.join(QA_DIR, "BRANCH_VerticalSlice_10Assets_Solid.png")
    sheet_mat_brain = os.path.join(BRAIN_DIR, "branch_wave1b_10assets_material_qa.png")
    sheet_solid_brain = os.path.join(BRAIN_DIR, "branch_wave1b_10assets_solid_qa.png")

    make_master_collage(reports, "material_sheet", sheet_mat_qa)
    make_master_collage(reports, "solid_sheet", sheet_solid_qa)
    make_master_collage(reports, "material_sheet", sheet_mat_brain)
    make_master_collage(reports, "solid_sheet", sheet_solid_brain)

    summary = {
        "ok": all(r["contract_ok"] for r in reports),
        "all_qa_pass": all(r["qa_pass"] for r in reports),
        "all_budget_pass": all(r["budget_pass"] for r in reports),
        "count": len(reports),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "master_sheets": {
            "material_brain": sheet_mat_brain,
            "solid_brain": sheet_solid_brain,
            "material_qa": sheet_mat_qa,
            "solid_qa": sheet_solid_qa,
        },
        "assets": reports,
    }
    print("@@VERTICAL_SLICE_REPORT@@" + json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

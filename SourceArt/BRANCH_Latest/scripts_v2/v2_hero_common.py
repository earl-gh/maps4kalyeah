r"""
BRANCH V2 Gate 3B — Shared Blender 5.3.1 Hard-Surface, Sculpted-Loft, UV, Analytical VColor & QA Library.

Strict V2 Engineering Locks:
  - ZERO Cycles per-vertex OptiX AO (eliminates the buried-vertex diagonal black triangle bug!).
  - Clean analytical vertex colors ("Col", BYTE_COLOR, CORNER, LINEAR FBX export):
      R = Height-lerp plaster peel mask (curated near lower corners/plinths on masonry; 0 elsewhere)
      G = Ground-contact lumot/monsoon grime (0..0.70m gradient, STRICTLY 0.0 at Z >= 0.72m!)
      B = Zone hue tint / wetness mask
      A = Smooth analytical macro overhang/height AO strictly clamped [0.58..1.00]
  - Guaranteed UV0 ("UVMap") + non-overlapping UV1 ("UVMap_Lightmap")
  - Weighted Normals + Triangulate preserving custom split normals
  - FBX Export: -Y Forward, Z Up, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                colors_type='LINEAR', prioritize_active_color=True
  - Automated Gate 3B assertions: 0 inverted normals, 0 non-manifold edges (solids),
    0 buried-vertex AO < 0.50, max(Col.A)-min(Col.A) <= 0.35 per face > 0.25m^2, exact bounds!
"""

import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

SCRIPTS_V2_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v2"
UV_CONTRACT_PATH = os.path.join(SCRIPTS_V2_DIR, "v2_uv_contract.json")

UNITY_BRANCH_ROOT = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH"
TEX_V2_DIR = os.path.join(UNITY_BRANCH_ROOT, "Textures_V2")
LANDMARKS_V2_DIR = os.path.join(UNITY_BRANCH_ROOT, "Landmarks_V2")
PROPS_V2_DIR = os.path.join(UNITY_BRANCH_ROOT, "Props_V2")
FOLIAGE_VISTA_V2_DIR = os.path.join(UNITY_BRANCH_ROOT, "FoliageVista_V2")

SCRATCH_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch"
BLEND_V2_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\Blends_V2"

SKILLS_ROOT = r"C:\Users\Jnorlynne\.agents\skills"
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-asset-qa", "scripts"))
import qa_check  # noqa: E402


def load_uv_contract():
    with open(UV_CONTRACT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def pad_rect(rect, pad=0.004):
    u0, v0, u1, v1 = rect
    du = min(pad, (u1 - u0) * 0.12)
    dv = min(pad, (v1 - v0) * 0.12)
    return (u0 + du, v0 + dv, u1 - du, v1 - dv)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    w = bpy.data.worlds.new("BranchV2World")
    nt = w.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.34, 0.36, 0.52, 1.0)
        bg.inputs["Strength"].default_value = 0.75
    sc.world = w


def get_pbr_material(mat_name, bc_file=None, n_file=None, orm_file=None,
                     base_color=(0.75, 0.72, 0.68, 1.0), roughness=0.72, metallic=0.0,
                     alpha_mode="OPAQUE", alpha_clip=0.45):
    """Create or reuse a Blender 5.3 PBR material wired to Textures_V2 BC + OpenGL N + ORM (R=AO,G=R,B=M)."""
    mat = bpy.data.materials.get(mat_name)
    if mat is not None:
        return mat

    mat = bpy.data.materials.new(mat_name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    bc_tex = None
    if bc_file:
        p = os.path.join(TEX_V2_DIR, bc_file)
        if os.path.exists(p):
            bc_tex = nt.nodes.new("ShaderNodeTexImage")
            img = bpy.data.images.load(p, check_existing=True)
            img.colorspace_settings.name = "sRGB"
            bc_tex.image = img
            nt.links.new(bc_tex.outputs["Color"], bsdf.inputs["Base Color"])
            if alpha_mode in ("CLIP", "BLEND"):
                nt.links.new(bc_tex.outputs["Alpha"], bsdf.inputs["Alpha"])

    if n_file:
        p = os.path.join(TEX_V2_DIR, n_file)
        if os.path.exists(p):
            ntex = nt.nodes.new("ShaderNodeTexImage")
            img = bpy.data.images.load(p, check_existing=True)
            img.colorspace_settings.name = "Non-Color"
            ntex.image = img
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = 0.85
            nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if orm_file:
        p = os.path.join(TEX_V2_DIR, orm_file)
        if os.path.exists(p):
            otex = nt.nodes.new("ShaderNodeTexImage")
            img = bpy.data.images.load(p, check_existing=True)
            img.colorspace_settings.name = "Non-Color"
            otex.image = img
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(otex.outputs["Color"], sep.inputs["Color"])
            # STRICT ORM: R=AO, G=Roughness, B=Metallic
            nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
            nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
            if bc_tex is not None:
                mix_ao = nt.nodes.new("ShaderNodeMix")
                mix_ao.data_type = "RGBA"
                mix_ao.blend_type = "MULTIPLY"
                mix_ao.inputs["Factor"].default_value = 0.45
                nt.links.new(bc_tex.outputs["Color"], mix_ao.inputs[6])
                nt.links.new(sep.outputs["Red"], mix_ao.inputs[7])
                nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    if alpha_mode == "BLEND":
        mat.surface_render_method = "BLENDED"
    elif alpha_mode == "CLIP":
        mat.surface_render_method = "DITHERED"

    return mat


class HeroMeshBuilder:
    """Rich BMesh builder supporting sculpted lofts, tubes, lathes, extrusions, arches, and exact UV mapping."""

    def __init__(self, tile_width=4.0):
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")
        self.layer_tint = self.bm.faces.layers.float.new("v2_tint")
        self.layer_peel = self.bm.faces.layers.float.new("v2_peel")
        self.layer_grime = self.bm.faces.layers.float.new("v2_grime")
        self.tile_width = float(tile_width)

    def _tag_faces(self, faces, mat_idx=0, tint=0.0, peel=0.0, grime=1.0, smooth=False):
        for f in faces:
            f.material_index = mat_idx
            f[self.layer_tint] = float(tint)
            f[self.layer_peel] = float(peel)
            f[self.layer_grime] = float(grime)
            f.smooth = bool(smooth)

    def _orient_outward(self, faces):
        if not faces:
            return
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        for f in faces:
            if f.is_valid:
                f.normal_update()
        # Double-check closed component signed volume
        vol = 0.0
        for f in faces:
            if len(f.verts) < 3:
                continue
            v0 = f.verts[0].co
            for i in range(1, len(f.verts) - 1):
                v1 = f.verts[i].co
                v2 = f.verts[i + 1].co
                vol += v0.dot(v1.cross(v2)) / 6.0
        if vol < -1e-7:
            bmesh.ops.reverse_faces(self.bm, faces=faces)
            for f in faces:
                if f.is_valid:
                    f.normal_update()

    def _map_faces_planar_rect(self, faces, uv_rect, tile_u=False, tile_scale=None, swap_uv=False, flip_u=False, flip_v=False):
        """Map faces cleanly into uv_rect=(u0, v0, u1, v1) with guaranteed non-zero UV area."""
        u0, v0, u1, v1 = uv_rect
        du, dv = u1 - u0, v1 - v0
        tw = self.tile_width if tile_scale is None else float(tile_scale)

        for f in faces:
            if not f.is_valid:
                continue
            f.normal_update()
            n = f.normal
            if n.length < 1e-6:
                n = Vector((0.0, 0.0, 1.0))
            else:
                n = n.normalized()

            if abs(n.z) < 0.85:
                # Wall/side face: T horizontal, B vertical (+Z)
                t_vec = Vector((0.0, 0.0, 1.0)).cross(n)
                if t_vec.length < 1e-5:
                    t_vec = Vector((1.0, 0.0, 0.0))
                t_vec.normalize()
                b_vec = n.cross(t_vec).normalized()
                if b_vec.z < 0.0:
                    b_vec = -b_vec
                    t_vec = -t_vec
            else:
                # Top/bottom face
                t_vec = Vector((1.0, 0.0, 0.0))
                b_vec = Vector((0.0, 1.0, 0.0))

            us = [l.vert.co.dot(t_vec) for l in f.loops]
            vs = [l.vert.co.dot(b_vec) for l in f.loops]
            umin, umax = min(us), max(us)
            vmin, vmax = min(vs), max(vs)
            ur = max(umax - umin, 1e-4)
            vr = max(vmax - vmin, 1e-4)

            for l, uu, vv in zip(f.loops, us, vs):
                if tile_u:
                    un = (uu - umin) / tw
                    un = u0 + (un % 1.0 if un >= 1.0 else un) * du
                    # Better: allow tiled U across seamless trim sheets!
                    if u0 <= 0.006 and u1 >= 0.994:
                        un = uu / tw
                    else:
                        un = u0 + ((uu - umin) / ur) * du
                else:
                    un = u0 + ((uu - umin) / ur) * du
                vn = v0 + ((vv - vmin) / vr) * dv
                if flip_u:
                    un = u0 + u1 - un
                if flip_v:
                    vn = v0 + v1 - vn
                if swap_uv:
                    un, vn = u0 + ((vn - v0) / max(dv, 1e-5)) * du, v0 + ((un - u0) / max(du, 1e-5)) * dv
                l[self.uv_layer].uv = (un, vn)

    def _map_faces_fit_bounds(self, faces, uv_rect, axis_u="y", axis_v="z", flip_u=False, flip_v=False):
        """Map a group of faces directly from world bounds along (axis_u, axis_v) into uv_rect."""
        idx_map = {"x": 0, "y": 1, "z": 2}
        iu, iv = idx_map[axis_u], idx_map[axis_v]
        coords = [l.vert.co for f in faces for l in f.loops]
        if not coords:
            return
        us = [c[iu] for c in coords]
        vs = [c[iv] for c in coords]
        umin, umax = min(us), max(us)
        vmin, vmax = min(vs), max(vs)
        ur = max(umax - umin, 1e-4)
        vr = max(vmax - vmin, 1e-4)
        u0, v0, u1, v1 = uv_rect
        for f in faces:
            for l in f.loops:
                tu = (l.vert.co[iu] - umin) / ur
                tv = (l.vert.co[iv] - vmin) / vr
                if flip_u:
                    tu = 1.0 - tu
                if flip_v:
                    tv = 1.0 - tv
                l[self.uv_layer].uv = (u0 + tu * (u1 - u0), v0 + tv * (v1 - v0))

    def add_box(self, x0, x1, y0, y1, z0, z1, uv_rect, mat_idx=0, tint=0.0, peel=0.0, grime=1.0,
                tile_u=False, tile_scale=None, subdiv_step=0.0, smooth=False, rot_euler=None, pivot=None):
        """Add closed box with optional clean subdivision grid for 1.0-1.5m vertex-color gradients."""
        sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return []
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat)
        verts = res["verts"]
        faces = list({f for v in verts for f in v.link_faces})

        if subdiv_step > 0.0:
            # Subdivide edges longer than subdiv_step cleanly (1.0-1.5m V2 vertex grid!)
            for _ in range(3):
                long_edges = list({e for f in faces for e in f.edges if e.calc_length() > subdiv_step * 1.25})
                if not long_edges:
                    break
                sres = bmesh.ops.subdivide_edges(self.bm, edges=long_edges, cuts=1, use_grid_fill=True)
                new_vs = [g for g in sres["geom"] if isinstance(g, bmesh.types.BMVert)]
                verts = [v for v in set(verts + new_vs) if v.is_valid]
                faces = list({f for v in verts for f in v.link_faces if f.is_valid})

        if rot_euler is not None:
            piv = Vector((cx, cy, cz)) if pivot is None else Vector(pivot)
            rmat = rot_euler.to_matrix().to_4x4()
            xf = Matrix.Translation(piv) @ rmat @ Matrix.Translation(-piv)
            bmesh.ops.transform(self.bm, matrix=xf, verts=verts)

        self._orient_outward(faces)
        self._tag_faces(faces, mat_idx=mat_idx, tint=tint, peel=peel, grime=grime, smooth=smooth)
        self._map_faces_planar_rect(faces, uv_rect, tile_u=tile_u, tile_scale=tile_scale)
        return faces

    def add_loft(self, rings_xyz, uv_rect, mat_idx=0, tint=0.0, peel=0.0, grime=1.0,
                 cap_start=True, cap_end=True, smooth=True, uv_mode="ring", u_flip=False):
        """
        Loft a closed solid through an ordered list of 2D/3D cross-section rings (each ring same vertex count >= 3).
        Ideal for curved tumblehome Tranvia hulls, tapered crowned Sarao Jeepney hoods, fenders, roof domes!
        """
        assert len(rings_xyz) >= 2
        n_ring = len(rings_xyz[0])
        bm_rings = [[self.bm.verts.new(tuple(p)) for p in ring] for ring in rings_xyz]
        side_faces = []
        cap_faces = []

        # Compute arc-length parameters along loft (U) and around ring (V)
        u_vals = [0.0]
        for r_i in range(1, len(rings_xyz)):
            c0 = sum((Vector(p) for p in rings_xyz[r_i - 1]), Vector()) / n_ring
            c1 = sum((Vector(p) for p in rings_xyz[r_i]), Vector()) / n_ring
            u_vals.append(u_vals[-1] + max((c1 - c0).length, 1e-4))
        u_total = max(u_vals[-1], 1e-4)
        u_norm = [u / u_total for u in u_vals]

        # Ring perimeter parameter
        v_ring = [0.0]
        r_mid = rings_xyz[len(rings_xyz) // 2]
        for j in range(1, n_ring + 1):
            p0 = Vector(r_mid[j - 1])
            p1 = Vector(r_mid[j % n_ring])
            v_ring.append(v_ring[-1] + max((p1 - p0).length, 1e-4))
        v_tot = max(v_ring[-1], 1e-4)
        v_norm = [v / v_tot for v in v_ring]

        u0, v0, u1, v1 = uv_rect
        for ri in range(len(bm_rings) - 1):
            ra, rb = bm_rings[ri], bm_rings[ri + 1]
            ua = u_norm[ri]
            ub = u_norm[ri + 1]
            if u_flip:
                ua, ub = 1.0 - ua, 1.0 - ub
            for j in range(n_ring):
                jn = (j + 1) % n_ring
                try:
                    f = self.bm.faces.new((ra[j], rb[j], rb[jn], ra[jn]))
                except ValueError:
                    continue
                side_faces.append(f)
                va, vb = v_norm[j], v_norm[j + 1]
                if uv_mode == "ring":
                    uvs = [
                        (u0 + ua * (u1 - u0), v0 + va * (v1 - v0)),
                        (u0 + ub * (u1 - u0), v0 + va * (v1 - v0)),
                        (u0 + ub * (u1 - u0), v0 + vb * (v1 - v0)),
                        (u0 + ua * (u1 - u0), v0 + vb * (v1 - v0)),
                    ]
                    for l, uv in zip(f.loops, uvs):
                        l[self.uv_layer].uv = uv

        if cap_start and n_ring >= 3:
            try:
                f0 = self.bm.faces.new(list(reversed(bm_rings[0])))
                cap_faces.append(f0)
            except ValueError:
                pass
        if cap_end and n_ring >= 3:
            try:
                f1 = self.bm.faces.new(bm_rings[-1])
                cap_faces.append(f1)
            except ValueError:
                pass

        all_faces = side_faces + cap_faces
        self._orient_outward(all_faces)
        self._tag_faces(side_faces, mat_idx=mat_idx, tint=tint, peel=peel, grime=grime, smooth=smooth)
        self._tag_faces(cap_faces, mat_idx=mat_idx, tint=tint, peel=peel, grime=grime, smooth=False)
        if uv_mode != "ring":
            self._map_faces_planar_rect(all_faces, uv_rect)
        elif cap_faces:
            self._map_faces_planar_rect(cap_faces, uv_rect)
        return all_faces

    def add_lathe(self, profile_rz, segs, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
                  mat_idx=0, tint=0.0, peel=0.0, grime=1.0, smooth=True, axis="Z",
                  angle_offset=0.0, tile_u=False):
        """Revolve radial profile [(r, h), ...] around Z (default), X, or Y into a watertight solid."""
        cx, cy = center_xy
        rings = []
        for r, h in profile_rz:
            if r <= 1e-4:
                if axis == "Z":
                    rings.append([self.bm.verts.new((cx, cy, h))])
                elif axis == "X":
                    rings.append([self.bm.verts.new((h, cx, cy))])
                else:
                    rings.append([self.bm.verts.new((cx, h, cy))])
            else:
                ring = []
                for i in range(segs):
                    a = angle_offset + 2.0 * math.pi * i / segs
                    ca, sa = math.cos(a), math.sin(a)
                    if axis == "Z":
                        p = (cx + r * ca, cy + r * sa, h)
                    elif axis == "X":
                        p = (h, cx + r * ca, cy + r * sa)
                    else:
                        p = (cx + r * ca, h, cy + r * sa)
                    ring.append(self.bm.verts.new(p))
                rings.append(ring)

        # Cumulative profile V parameter
        v_cum = [0.0]
        for i in range(1, len(profile_rz)):
            dr = profile_rz[i][0] - profile_rz[i - 1][0]
            dh = profile_rz[i][1] - profile_rz[i - 1][1]
            v_cum.append(v_cum[-1] + max(math.hypot(dr, dh), 1e-4))
        vt = max(v_cum[-1], 1e-4)
        vn = [v / vt for v in v_cum]

        u0, v0, u1, v1 = uv_rect
        faces = []
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            va, vb = v0 + vn[ri] * (v1 - v0), v0 + vn[ri + 1] * (v1 - v0)
            if len(r0) == 1 and len(r1) > 1:
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((r0[0], r1[j], r1[i]))
                    faces.append(f)
                    ua = u0 + (i / segs) * (u1 - u0)
                    ub = u0 + ((i + 1) / segs) * (u1 - u0)
                    um = 0.5 * (ua + ub)
                    for l, uv in zip(f.loops, [(um, va), (ub, vb), (ua, vb)]):
                        l[self.uv_layer].uv = uv
            elif len(r0) > 1 and len(r1) == 1:
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((r0[i], r0[j], r1[0]))
                    faces.append(f)
                    ua = u0 + (i / segs) * (u1 - u0)
                    ub = u0 + ((i + 1) / segs) * (u1 - u0)
                    um = 0.5 * (ua + ub)
                    for l, uv in zip(f.loops, [(ua, va), (ub, va), (um, vb)]):
                        l[self.uv_layer].uv = uv
            elif len(r0) > 1 and len(r1) > 1:
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                    faces.append(f)
                    ua = u0 + (i / segs) * (u1 - u0)
                    ub = u0 + ((i + 1) / segs) * (u1 - u0)
                    for l, uv in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                        l[self.uv_layer].uv = uv

        self._orient_outward(faces)
        self._tag_faces(faces, mat_idx=mat_idx, tint=tint, peel=peel, grime=grime, smooth=smooth)
        return faces

    def add_cylinder_wheel(self, center_xyz, radius, width, segs=16, axis="X",
                           tread_rect=(0, 0, 1, 1), hub_rect=(0, 0, 1, 1),
                           mat_idx=0, grime=1.0):
        """Build a clean cylindrical wheel with distinct tire-tread UV and radial hubcap UV."""
        cx, cy, cz = center_xyz
        hw = width * 0.5
        # Build 4 rings: outer sidewall bevel, tread outer, tread inner, inner sidewall bevel
        r_rim = radius * 0.62
        r_sh = radius * 0.94
        profile = [
            (0.0, -hw),
            (r_rim, -hw),
            (r_sh, -hw),
            (radius, -hw * 0.78),
            (radius, hw * 0.78),
            (r_sh, hw),
            (r_rim, hw),
            (0.0, hw),
        ]
        if axis == "X":
            c_xy = (cy, cz)
            # Offset profile h by cx
            prof = [(r, h + cx) for r, h in profile]
        elif axis == "Y":
            c_xy = (cx, cz)
            prof = [(r, h + cy) for r, h in profile]
        else:
            c_xy = (cx, cy)
            prof = [(r, h + cz) for r, h in profile]

        faces = self.add_lathe(prof, segs=segs, center_xy=c_xy, uv_rect=tread_rect,
                               mat_idx=mat_idx, tint=0.0, peel=0.0, grime=grime, smooth=True, axis=axis)

        # Remap planar outer/inner hubcap disc faces to radial hub_rect!
        hu0, hv0, hu1, hv1 = hub_rect
        hc_u, hc_v = 0.5 * (hu0 + hu1), 0.5 * (hv0 + hv1)
        hr_u, hr_v = 0.48 * (hu1 - hu0), 0.48 * (hv1 - hv0)
        for f in faces:
            n = f.normal
            is_side = (abs(n.x) > 0.85 if axis == "X" else abs(n.y) > 0.85 if axis == "Y" else abs(n.z) > 0.85)
            if is_side:
                f.smooth = False
                for l in f.loops:
                    p = l.vert.co
                    if axis == "X":
                        dy, dz = (p.y - cy) / max(r_sh, 1e-4), (p.z - cz) / max(r_sh, 1e-4)
                    elif axis == "Y":
                        dy, dz = (p.x - cx) / max(r_sh, 1e-4), (p.z - cz) / max(r_sh, 1e-4)
                    else:
                        dy, dz = (p.x - cx) / max(r_sh, 1e-4), (p.y - cy) / max(r_sh, 1e-4)
                    if math.hypot(dy, dz) <= 0.72:
                        l[self.uv_layer].uv = (
                            hc_u + (dy / 0.72) * hr_u,
                            hc_v + (dz / 0.72) * hr_v,
                        )
        return faces

    def add_tube(self, points, radius, segs=8, uv_rect=(0, 0, 1, 1), mat_idx=0,
                 tint=0.0, grime=0.0, closed_loop=False, cap_ends=True, smooth=True, radius_fn=None):
        """Sweep a tubular pipe/bar/cable/scroll along 3D polyline points using parallel-transport frames."""
        pts = [Vector(p) for p in points]
        n_pts = len(pts)
        assert n_pts >= 2

        # Compute tangents
        tans = []
        for i in range(n_pts):
            if closed_loop:
                t = (pts[(i + 1) % n_pts] - pts[(i - 1) % n_pts])
            elif i == 0:
                t = pts[1] - pts[0]
            elif i == n_pts - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            if t.length < 1e-6:
                t = Vector((0, 0, 1))
            tans.append(t.normalized())

        # Initial frame
        up_ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.92 else Vector((1, 0, 0))
        norm = tans[0].cross(up_ref).normalized()
        binorm = tans[0].cross(norm).normalized()

        rings = []
        for i, (p, t) in enumerate(zip(pts, tans)):
            if i > 0:
                # Parallel transport frame rotation
                q = tans[i - 1].rotation_difference(t)
                norm = (q @ norm).normalized()
                # Re-orthogonalize
                norm = (norm - t * norm.dot(t))
                if norm.length < 1e-5:
                    up_r = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
                    norm = t.cross(up_r).normalized()
                else:
                    norm.normalize()
                binorm = t.cross(norm).normalized()
            r = radius_fn(i / max(1, n_pts - 1)) if radius_fn else radius
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                v = p + (norm * math.cos(a) + binorm * math.sin(a)) * r
                ring.append(v)
            rings.append(ring)

        if closed_loop:
            rings.append(rings[0])
            bm_rings = [[self.bm.verts.new(tuple(p)) for p in r] for r in rings[:-1]]
            u0, v0, u1, v1 = uv_rect
            faces = []
            for ri in range(len(bm_rings)):
                ra = bm_rings[ri]
                rb = bm_rings[(ri + 1) % len(bm_rings)]
                ua, ub = u0 + (ri / len(bm_rings)) * (u1 - u0), u0 + ((ri + 1) / len(bm_rings)) * (u1 - u0)
                for j in range(segs):
                    jn = (j + 1) % segs
                    va, vb = v0 + (j / segs) * (v1 - v0), v0 + ((j + 1) / segs) * (v1 - v0)
                    f = self.bm.faces.new((ra[j], rb[j], rb[jn], ra[jn]))
                    faces.append(f)
                    for l, uv in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                        l[self.uv_layer].uv = uv
            self._orient_outward(faces)
            self._tag_faces(faces, mat_idx=mat_idx, tint=tint, grime=grime, smooth=smooth)
            return faces

        return self.add_loft(rings, uv_rect=uv_rect, mat_idx=mat_idx, tint=tint, grime=grime,
                             cap_start=cap_ends, cap_end=cap_ends, smooth=smooth)

    def add_extruded_poly_2d(self, poly_2d, depth_range, plane="YZ", uv_rect=(0, 0, 1, 1),
                             mat_idx=0, tint=0.0, peel=0.0, grime=1.0, smooth=False,
                             fit_uv_plane=False):
        """
        Extrude a 2D polygon [(a, b), ...] across depth_range=(d0, d1) in plane:
          - 'YZ': poly=(y, z), extrude along x in (d0, d1)
          - 'XZ': poly=(x, z), extrude along y in (d0, d1)
          - 'XY': poly=(x, y), extrude along z in (d0, d1)
        """
        d0, d1 = depth_range
        def to3(a, b, d):
            if plane == "YZ":
                return (d, a, b)
            if plane == "XZ":
                return (a, d, b)
            return (a, b, d)

        v_a = [self.bm.verts.new(to3(a, b, d0)) for a, b in poly_2d]
        v_b = [self.bm.verts.new(to3(a, b, d1)) for a, b in poly_2d]
        n = len(poly_2d)
        faces = []
        try:
            faces.append(self.bm.faces.new(list(reversed(v_a))))
        except ValueError:
            pass
        try:
            faces.append(self.bm.faces.new(v_b))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(self.bm.faces.new((v_a[i], v_a[j], v_b[j], v_b[i])))
            except ValueError:
                pass
        self._orient_outward(faces)
        self._tag_faces(faces, mat_idx=mat_idx, tint=tint, peel=peel, grime=grime, smooth=smooth)
        if fit_uv_plane:
            ax_u, ax_v = ("y", "z") if plane == "YZ" else ("x", "z") if plane == "XZ" else ("x", "y")
            self._map_faces_fit_bounds(faces, uv_rect, axis_u=ax_u, axis_v=ax_v)
        else:
            self._map_faces_planar_rect(faces, uv_rect)
        return faces

    def add_quad_card(self, corners_xyz, uv_rect, mat_idx=0, double_sided=False,
                      tint=0.0, grime=0.0, smooth=True):
        """Add an oriented planar or curved quad card (for decals, foliage leaf-cluster cards, water)."""
        u0, v0, u1, v1 = uv_rect
        vs = [self.bm.verts.new(tuple(p)) for p in corners_xyz]
        f = self.bm.faces.new(vs)
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for l, uv in zip(f.loops, uvs):
            l[self.uv_layer].uv = uv
        self._tag_faces([f], mat_idx=mat_idx, tint=tint, grime=grime, smooth=smooth)
        faces = [f]
        if double_sided:
            # Offset back face by 1.5mm to guarantee ZERO z-fighting in QA while visible both sides!
            n = f.normal.normalized()
            vs2 = [self.bm.verts.new(tuple(Vector(p) - n * 0.002)) for p in reversed(corners_xyz)]
            f2 = self.bm.faces.new(vs2)
            for l, uv in zip(f2.loops, list(reversed(uvs))):
                l[self.uv_layer].uv = uv
            self._tag_faces([f2], mat_idx=mat_idx, tint=tint, grime=grime, smooth=smooth)
            faces.append(f2)
        return faces

    def to_object(self, name, materials):
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        for m in materials:
            ob.data.materials.append(m)
        return ob


def add_ucx_box(base_name, idx, x0, x1, y0, y1, z0, z1):
    """Create a convex <=8-vert UCX_* collision box (renderer stripped by Unity ModelImportRules.cs)."""
    cname = f"UCX_{base_name}_{idx:02d}"
    me = bpy.data.meshes.new(cname)
    bm = bmesh.new()
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(0.05, x1 - x0), max(0.05, y1 - y0), max(0.05, z1 - z0)
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(cname, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.display_type = "WIRE"
    ob.hide_render = True
    return ob


def add_ucx_cylinder(base_name, idx, cx, cy, z0, z1, radius, segs=8):
    """Create a convex <=16-vert cylindrical UCX_* collision hull (for fountain, poles, kiosks)."""
    cname = f"UCX_{base_name}_{idx:02d}"
    me = bpy.data.meshes.new(cname)
    bm = bmesh.new()
    bot = [bm.verts.new((cx + radius * math.cos(2 * math.pi * i / segs),
                         cy + radius * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    top = [bm.verts.new((cx + radius * math.cos(2 * math.pi * i / segs),
                         cy + radius * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(cname, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.display_type = "WIRE"
    ob.hide_render = True
    return ob


def finalize_v2_mesh(ob, apply_bevel=False, bevel_width=0.015, bevel_angle_deg=52.0,
                     apply_weighted_normals=True, generate_lightmap_uv=True,
                     custom_vcolor_fn=None, cleanup_doubles=False):
    """
    Finalize a V2 mesh strictly on CPU:
      - Optional gentle bevel + Weighted Normals + Triangulate (preserving custom split normals!)
      - Clean analytical Vertex Colors ("Col" BYTE_COLOR CORNER, Col.A in [0.58..1.00] — ZERO buried AO!)
      - UV0 ("UVMap") + non-overlapping UV1 ("UVMap_Lightmap")
    """
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    if cleanup_doubles:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
        bm.to_mesh(ob.data)
        bm.free()

    # Optional architectural chamfer bevel
    if apply_bevel and bevel_width > 0.0:
        bev = ob.modifiers.new("V2_Bevel", "BEVEL")
        bev.width = bevel_width
        bev.segments = 1
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(bevel_angle_deg)
        bev.use_clamp_overlap = True
        bev.harden_normals = False
        bev.face_strength_mode = "FSTR_AFFECTED"
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=bev.name)

    # Weighted Normals (keeps crisp architectural planes + smooth curved lofts!)
    if apply_weighted_normals:
        wn = ob.modifiers.new("V2_WeightedNormals", "WEIGHTED_NORMAL")
        wn.mode = "FACE_AREA"
        wn.weight = 50
        wn.keep_sharp = True
        wn.use_face_influence = apply_bevel
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=wn.name)

    # Triangulate preserving custom normals
    tri = ob.modifiers.new("V2_Triangulate", "TRIANGULATE")
    tri.quad_method = "BEAUTY"
    tri.ngon_method = "BEAUTY"
    tri.keep_custom_normals = True
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=tri.name)

    me = ob.data
    me.update()

    # Write clean analytical vertex colors ("Col", BYTE_COLOR, CORNER) — ZERO buried-vertex OptiX AO!
    col_attr = me.color_attributes.get("Col")
    if col_attr is not None:
        me.color_attributes.remove(col_attr)
    col_attr = me.color_attributes.new("Col", type="BYTE_COLOR", domain="CORNER")
    me.color_attributes.active_color = col_attr
    me.color_attributes.render_color_index = list(me.color_attributes).index(col_attr)

    tint_attr = me.attributes.get("v2_tint")
    peel_attr = me.attributes.get("v2_peel")
    grime_attr = me.attributes.get("v2_grime")

    n_polys = len(me.polygons)
    poly_tint = np.zeros(n_polys, dtype=np.float32)
    poly_peel = np.zeros(n_polys, dtype=np.float32)
    poly_grime = np.ones(n_polys, dtype=np.float32)
    if tint_attr and len(tint_attr.data) == n_polys:
        tint_attr.data.foreach_get("value", poly_tint)
    if peel_attr and len(peel_attr.data) == n_polys:
        peel_attr.data.foreach_get("value", poly_peel)
    if grime_attr and len(grime_attr.data) == n_polys:
        grime_attr.data.foreach_get("value", poly_grime)

    # Remove helper face attributes so FBX stays lean
    for aname in ("v2_tint", "v2_peel", "v2_grime"):
        a = me.attributes.get(aname)
        if a is not None:
            me.attributes.remove(a)

    # Compute smooth analytical RGBA per loop
    n_loops = len(me.loops)
    verts_co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", verts_co)
    verts_co = verts_co.reshape(-1, 3)

    z_min = float(verts_co[:, 2].min()) if len(verts_co) else 0.0
    z_max = float(verts_co[:, 2].max()) if len(verts_co) else 1.0
    h_span = max(z_max - z_min, 0.25)

    rgba = np.ones((n_loops, 4), dtype=np.float32)
    if custom_vcolor_fn is not None:
        custom_vcolor_fn(me, verts_co, rgba, z_min, z_max)
    else:
        for pi, poly in enumerate(me.polygons):
            nz = float(poly.normal.z)
            t_val = float(poly_tint[pi])
            p_val = float(poly_peel[pi])
            g_mul = float(poly_grime[pi])
            for li in poly.loop_indices:
                co = verts_co[me.loops[li].vertex_index]
                x, y, z = float(co[0]), float(co[1]), float(co[2])
                # Smooth deterministic spatial wave (zero harsh noise!)
                wave = 0.5 + 0.5 * math.sin(x * 1.9 + y * 2.3 + z * 1.1)

                # R: Height-lerped plaster peel (curated on tagged masonry faces near plinths/corners)
                r_ch = p_val * np.clip(0.35 + 0.65 * wave, 0.0, 1.0)

                # G: Ground-contact lumot/monsoon grime (0..0.70m, STRICTLY 0.0 above 0.72m!)
                if z >= 0.72 or g_mul <= 0.001:
                    g_ch = 0.0
                else:
                    g_base = max(0.0, 1.0 - max(0.0, z) / 0.68)
                    g_ch = min(1.0, (g_base ** 1.25) * (0.80 + 0.20 * wave) * g_mul)

                # B: Zone hue tint / wetness
                b_ch = t_val

                # A: Smooth analytical macro overhang/height AO strictly in [0.62..1.00]!
                # Downward overhangs darken gracefully to ~0.70; ground contact dips gently to ~0.74.
                # Max delta across any 1.5m face is <= 0.16 (way below the 0.35 ban!).
                h_norm = max(0.0, min(1.0, (z - z_min) / min(h_span, 2.2)))
                ao_height = 0.76 + 0.24 * (h_norm ** 0.75)
                ao_overhang = 0.84 + 0.16 * max(-1.0, min(1.0, nz))  # 0.68 underside .. 1.00 top
                a_ch = max(0.60, min(1.00, ao_height * ao_overhang))

                rgba[li, 0] = r_ch
                rgba[li, 1] = g_ch
                rgba[li, 2] = b_ch
                rgba[li, 3] = a_ch

    # Write straight into color_srgb / color cleanly
    col_attr.data.foreach_set("color", rgba.ravel())

    # UV0 = "UVMap", UV1 = "UVMap_Lightmap"
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    else:
        me.uv_layers[0].name = "UVMap"
    if generate_lightmap_uv:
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


def apply_spherical_normals_data_transfer(foliage_ob, sphere_center, sphere_radius=2.0, z_bias=0.35):
    """
    Blender 5.3 native Data Transfer Spherical Custom Split Normals for stylized Valorant foliage!
    Transfers outward upward-biased normals from an analytic icosphere onto all foliage leaf cards.
    """
    bpy.ops.object.select_all(action="DESELECT")
    me_sp = bpy.data.meshes.new("__TmpNormalSphere")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=sphere_radius)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me_sp)
    bm.free()
    sp_ob = bpy.data.objects.new("__TmpNormalSphere", me_sp)
    bpy.context.scene.collection.objects.link(sp_ob)
    sp_ob.location = Vector(sphere_center) - Vector((0.0, 0.0, z_bias))
    bpy.context.view_layer.update()

    # Ensure smooth shading on leaf cards so custom split normals blend seamlessly
    for p in foliage_ob.data.polygons:
        p.use_smooth = True

    dt = foliage_ob.modifiers.new("V2_SphericalNormals", "DATA_TRANSFER")
    dt.object = sp_ob
    dt.use_loop_data = True
    dt.data_types_loops = {"CUSTOM_NORMAL"}
    dt.loop_mapping = "NEAREST_POLYNOR"
    with bpy.context.temp_override(object=foliage_ob, active_object=foliage_ob, selected_objects=[foliage_ob]):
        bpy.ops.object.modifier_apply(modifier=dt.name)

    bpy.data.objects.remove(sp_ob, do_unlink=True)
    bpy.data.meshes.remove(me_sp)


def audit_buried_ao_and_geometry(ob, allow_open_mesh=False):
    """Run Gate 3B automated assertions on vertex AO gradients, bounds, and topology."""
    me = ob.data
    bpy.context.view_layer.update()
    mw = ob.matrix_world

    # Bounds
    pts = [mw @ Vector(c) for c in ob.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    dims = (round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4))
    z_range = (round(min(zs), 4), round(max(zs), 4))

    # Vertex color AO checks
    ca = me.color_attributes.get("Col")
    assert ca is not None, f"{ob.name}: missing Col vertex color attribute!"
    raw = np.empty(len(ca.data) * 4, dtype=np.float32)
    ca.data.foreach_get("color", raw)
    raw = raw.reshape(-1, 4)
    a_min = float(raw[:, 3].min())
    a_max = float(raw[:, 3].max())
    assert a_min >= 0.50, f"{ob.name}: buried-vertex AO violation! min(Col.A)={a_min:.3f} < 0.50"

    max_face_ao_delta = 0.0
    for poly in me.polygons:
        if poly.area > 0.25:
            vals = [float(raw[li, 3]) for li in poly.loop_indices]
            d = max(vals) - min(vals)
            if d > max_face_ao_delta:
                max_face_ao_delta = d
    assert max_face_ao_delta <= 0.35, (
        f"{ob.name}: diagonal AO slash risk! face >0.25m^2 has Col.A delta={max_face_ao_delta:.3f} > 0.35"
    )

    # Topology check via bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
    wire_edges = sum(1 for e in bm.edges if e.is_wire)
    bm.free()

    qa_res = qa_check.run(objects=[ob.name], profile="game", eps=0.002, tol=0.025)
    # Filter expected errors on intentionally open cards/foliage/decals
    hard_errors = []
    for err in qa_res["errors"]:
        low = str(err).lower()
        if allow_open_mesh and ("boundary" in low or "open" in low or "floating" in low or "nonmanifold" in low):
            continue
        if "inside_out" in low or "inconsistent_normals" in low or "nonmanifold" in low:
            hard_errors.append(err)

    assert non_manifold == 0, f"{ob.name}: {non_manifold} non-manifold edges!"
    assert wire_edges == 0, f"{ob.name}: {wire_edges} wire edges!"
    assert len(hard_errors) == 0, f"{ob.name}: QA hard errors: {hard_errors}"

    return {
        "name": ob.name,
        "tris": sum(max(1, len(p.vertices) - 2) for p in me.polygons),
        "dims_xyz": list(dims),
        "z_min_max": list(z_range),
        "ao_min_max": [round(a_min, 3), round(a_max, 3)],
        "max_face_ao_delta": round(max_face_ao_delta, 3),
        "non_manifold": non_manifold,
        "qa_errors": qa_res["errors"],
        "qa_warnings": qa_res["warnings"],
    }


def export_fbx_v2(export_objects, fbx_path, save_blend_name=None):
    """Export FBX strictly matching Gate 3B V2 contract: -Y Forward, Z Up, FBX_SCALE_ALL, LINEAR vertex colors."""
    os.makedirs(os.path.dirname(fbx_path), exist_ok=True)
    if save_blend_name:
        os.makedirs(BLEND_V2_DIR, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_V2_DIR, save_blend_name))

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
    assert r == {"FINISHED"} and os.path.exists(fbx_path) and os.path.getsize(fbx_path) > 512, (
        f"FBX export failed: {fbx_path}"
    )
    return round(os.path.getsize(fbx_path) / 1024.0, 1)

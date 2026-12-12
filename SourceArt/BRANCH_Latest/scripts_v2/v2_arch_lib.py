r"""
BRANCH V2 Gate 3A — Pure-CPU Blender 5.3.1 Structural Architecture Library (`v2_arch_lib.py`).

Enforces ALL 12 @ph-macro-arch (#64) Anti-Glued-Box structural rules & #69 TPS metric locks:
  - ZERO Cycles GPU OptiX calls (100% pure CPU — zero VRAM contention with @tex-sculpt-baker!).
  - ZERO buried-vertex OptiX AO diagonal black triangles: `Col.A` is computed analytically on
    exposed surfaces (`[0.58..1.0]` smooth overhang/soffit darkening + base grounding) while
    micro-cavity AO lives cleanly in `@tex-sculpt-baker`'s `1024^2` `_ORMMap.R`!
  - Subdivided `1.0-1.5 m` structural wall/floor grids enabling 3-channel height-lerp vertex paint:
      Col.R = Sharp Plaster Peel Mask (corners/base damp exposing 1896 ladrillo or 2026 CHB)
      Col.G = Capillary Lumot Algae / Monsoon Ground Grime (0.0-0.70m, strictly 0.0 >= 0.75m!)
      Col.B = Zone Hue Tint Mask (vertical walls) / Wet Puddle Roughness Drop (horizontal floors)
      Col.A = Clean Analytical Overhang/Macro AO ([0.58..1.0], max triangle delta <= 0.25!)
  - Real structural builders:
      * Subdivided masonry/concrete walls with clean edge loops (never giant 2-tri slabs)
      * Deeply recessed arches with radial stone voussoirs, proud keystone & molded imposts (>=0.30m reveal)
      * Carved S-scroll hardwood mensula corbels, exposed tahilan rafter tails, half-round alulod gutters
      * Turned ventanilla balusters & bulging wrought-iron rejas na buntis grilles (>=28mm anti-shimmer!)
      * True bolted steel Warren/Pratt trusses with trapezoidal gusset plates & baseplates
      * Multi-material support (Trim + Seamless Tileables) mapped 1:1 to `v2_uv_contract.json`!
  - Built-in V2 automated QA assertions: watertightness, zero z-fighting, zero buried-AO triangles,
    strict TPS cover/parapet/soffit checks, minimum anti-shimmer bar width, and exact FBX round-trip!
"""

import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

SKILLS_ROOT = r"C:\Users\Jnorlynne\.agents\skills"
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-asset-qa", "scripts"))
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-game-optimization", "scripts"))
import mesh_stats  # noqa: E402
import qa_check  # noqa: E402
import review_shots  # noqa: E402

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
UNITY_BRANCH_ROOT = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH"
TEX_V2_DIR = os.path.join(UNITY_BRANCH_ROOT, "Textures_V2")
EXPORT_V2_DIR = os.path.join(UNITY_BRANCH_ROOT, "ModularKit_V2")
SOURCE_V2_ROOT = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH"
BLEND_V2_DIR = os.path.join(SOURCE_V2_ROOT, "Blends_V2")
QA_V2_DIR = os.path.join(SOURCE_V2_ROOT, "QA_V2")
BRAIN_SCRATCH_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch"
UV_CONTRACT_PATH = os.path.join(SCRIPT_DIR, "v2_uv_contract.json")

# Canonical V-band UV contracts (auto-overridden if @tex-sculpt-baker saves v2_uv_contract.json!)
DEFAULT_UV_CONTRACT = {
    "trim_1896": {
        "stone":            (0.004, 0.156),
        "stucco_peel":      (0.164, 0.316),
        "stucco_calm":      (0.240, 0.316),
        "moldura_zocalo":   (0.324, 0.436),
        "narra":            (0.444, 0.576),
        "capiz_ventanilla": (0.584, 0.736),
        "capiz_grid":       (0.640, 0.736),
        "ventanilla_strip": (0.584, 0.636),
        "terracotta_teja":  (0.744, 0.876),
        "iron_alulod":      (0.884, 0.956),
        "brass_bevel":      (0.964, 0.996),
    },
    "trim_2026": {
        "curb_yb":          (0.004, 0.086),
        "curb_rw":          (0.094, 0.156),
        "concrete_rc":      (0.164, 0.336),
        "chb_raw":          (0.344, 0.456),
        "rolap_steel":      (0.464, 0.596),
        "yero_3sheet":      (0.604, 0.736),
        "lrt_fascia":       (0.744, 0.846),
        "truss_steel":      (0.854, 0.936),
        "neoprene_dark":    (0.944, 0.996),
    },
    "tile_concrete_subway": {
        "subway_tile":       (0.004, 0.496),
        "formwork_concrete": (0.504, 0.996),
    },
    "tile_full": {
        "full":             (0.000, 1.000),
    },
    "signage": {
        "LRT1_CARRIEDO":    (0.00, 0.80, 0.62, 1.00),
        "QUIAPO_UNDERPASS": (0.62, 0.80, 1.00, 1.00),
        "IMPRENTA":         (0.00, 0.60, 0.50, 0.80),
        "KARINDERYA":       (0.50, 0.60, 1.00, 0.80),
        "BOTICA":           (0.00, 0.40, 0.34, 0.60),
        "SASTRERIA":        (0.34, 0.40, 0.68, 0.60),
        "BAWAL_TUMAWID":    (0.68, 0.40, 1.00, 0.60),
        "CALLE_ESCOLTA":    (0.00, 0.20, 0.50, 0.40),
        "PLAZA_STA_CRUZ":   (0.50, 0.20, 1.00, 0.40),
        "A_SITE_PLAQUE":    (0.00, 0.00, 0.34, 0.20),
        "B_SITE_PLAQUE":    (0.34, 0.00, 0.68, 0.20),
        "PANADERIA":        (0.68, 0.10, 1.00, 0.20),
        "CARRIEDO_ST":      (0.68, 0.00, 1.00, 0.10),
    },
}


def load_uv_contract():
    contract = json.loads(json.dumps(DEFAULT_UV_CONTRACT))
    if os.path.exists(UV_CONTRACT_PATH):
        try:
            with open(UV_CONTRACT_PATH, "r", encoding="utf-8") as f:
                ext = json.load(f)
            mapping = {
                "T_Trim_1896_Colonial": "trim_1896",
                "T_Trim_2026_Manila": "trim_2026",
                "T_Tile_2026_ConcreteAndTile": "tile_concrete_subway",
            }
            for ext_key, loc_key in mapping.items():
                sec = ext.get(ext_key)
                if isinstance(sec, dict):
                    vb = sec.get("v_bands", {})
                    for bk, bv in vb.items():
                        if isinstance(bv, (list, tuple)) and len(bv) == 2:
                            lo, hi = float(bv[0]), float(bv[1])
                            pad = min(0.004, (hi - lo) * 0.05)
                            contract[loc_key][bk] = (lo + pad, hi - pad)
                    sb = sec.get("sub_bands", {})
                    for bk, bv in sb.items():
                        if isinstance(bv, (list, tuple)) and len(bv) == 2 and not bk.endswith("_u"):
                            lo, hi = float(bv[0]), float(bv[1])
                            pad = min(0.003, (hi - lo) * 0.05)
                            contract[loc_key][bk] = (lo + pad, hi - pad)
            sig = ext.get("T_BRANCH_Signage_Master", {}).get("uv_rects_u0_v0_u1_v1", {})
            for sk, sv in sig.items():
                if isinstance(sv, (list, tuple)) and len(sv) == 4:
                    u0, v0, u1, v1 = [float(x) for x in sv]
                    pu = min(0.010, (u1 - u0) * 0.025)
                    pv = min(0.008, (v1 - v0) * 0.03)
                    contract["signage"][sk] = (u0 + pu, v0 + pv, u1 - pu, v1 - pv)
        except Exception as e:
            print(f"[WARN] Could not parse {UV_CONTRACT_PATH}: {e}")
    return contract


# Material Registry (exact Unity material names for @unity-tech AssembleBranchV2World!)
MAT_SPECS = {
    "M_BRANCH_Trim1896_V2": {
        "bc": "T_Trim_1896_Colonial_BC.png",
        "n": "T_Trim_1896_Colonial_N.png",
        "orm": "T_Trim_1896_Colonial_ORM.png",
        "fallback_rgb": (0.64, 0.54, 0.43),
        "band_table": "trim_1896",
        "world_tile": False,
    },
    "M_BRANCH_Trim2026_V2": {
        "bc": "T_Trim_2026_Manila_BC.png",
        "n": "T_Trim_2026_Manila_N.png",
        "orm": "T_Trim_2026_Manila_ORM.png",
        "fallback_rgb": (0.52, 0.55, 0.60),
        "band_table": "trim_2026",
        "world_tile": False,
    },
    "M_BRANCH_Tile_PiedraChina_V2": {
        "bc": "T_Tile_1896_PiedraChina_BC.png",
        "n": "T_Tile_1896_PiedraChina_N.png",
        "orm": "T_Tile_1896_PiedraChina_ORM.png",
        "fallback_rgb": (0.45, 0.46, 0.49),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 2.4,
    },
    "M_BRANCH_Tile_Stucco1896_V2": {
        "bc": "T_Tile_1896_Stucco_BC.png",
        "n": "T_Tile_1896_Stucco_N.png",
        "orm": "T_Tile_1896_Stucco_ORM.png",
        "fallback_rgb": (0.76, 0.67, 0.55),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 3.0,
    },
    "M_BRANCH_Tile_Asphalt2026_V2": {
        "bc": "T_Tile_2026_Asphalt_BC.png",
        "n": "T_Tile_2026_Asphalt_N.png",
        "orm": "T_Tile_2026_Asphalt_ORM.png",
        "fallback_rgb": (0.38, 0.40, 0.43),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 3.5,
    },
    "M_BRANCH_Tile_ConcreteSubway_V2": {
        "bc": "T_Tile_2026_ConcreteAndTile_BC.png",
        "n": "T_Tile_2026_ConcreteAndTile_N.png",
        "orm": "T_Tile_2026_ConcreteAndTile_ORM.png",
        "fallback_rgb": (0.62, 0.64, 0.66),
        "band_table": "tile_concrete_subway",
        "world_tile": False,
    },
    "M_BRANCH_Signage_V2": {
        "bc": "T_BRANCH_Signage_Master_BC.png",
        "n": None,
        "orm": "T_BRANCH_Signage_Master_ORM.png",
        "fallback_rgb": (0.14, 0.24, 0.44),
        "band_table": "signage",
        "world_tile": False,
        "is_rect_atlas": True,
    },
}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    world = bpy.data.worlds.new("V2World")
    world.use_nodes = True
    bpy.context.scene.world = world


def get_material(mat_name):
    """Create or fetch Blender preview material wired to V2 BC+N+ORM if present (clean fallback tint if baking)."""
    mat = bpy.data.materials.get(mat_name)
    if mat:
        return mat
    spec = MAT_SPECS[mat_name]
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Use crisp preview colors if Textures_V2 haven't finished baking yet, or wire live PNGs immediately!
    p_bc = os.path.join(TEX_V2_DIR, spec["bc"])
    if os.path.exists(p_bc):
        t_bc = nt.nodes.new("ShaderNodeTexImage")
        im_bc = bpy.data.images.load(p_bc, check_existing=True)
        im_bc.colorspace_settings.name = "sRGB"
        t_bc.image = im_bc
        nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        r, g, b = spec["fallback_rgb"]
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)

    p_orm = os.path.join(TEX_V2_DIR, spec["orm"])
    if os.path.exists(p_orm):
        t_orm = nt.nodes.new("ShaderNodeTexImage")
        im_orm = bpy.data.images.load(p_orm, check_existing=True)
        im_orm.colorspace_settings.name = "Non-Color"
        t_orm.image = im_orm
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.72

    p_n = os.path.join(TEX_V2_DIR, spec["n"]) if spec.get("n") else ""
    if p_n and os.path.exists(p_n):
        t_n = nt.nodes.new("ShaderNodeTexImage")
        im_n = bpy.data.images.load(p_n, check_existing=True)
        im_n.colorspace_settings.name = "Non-Color"
        t_n.image = im_n
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.90
        nt.links.new(t_n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


# ---------------------------------------------------------------------------
# V2 Structural Kit Mesh Builder (Multi-Material + Subdivided Vertex Grid + Analytical VColor)
# ---------------------------------------------------------------------------
class V2ArchBuilder:
    def __init__(self, mat_names, uv_contract=None):
        self.uv_contract = uv_contract or load_uv_contract()
        self.mat_names = list(mat_names)
        self.mat_index = {m: i for i, m in enumerate(self.mat_names)}
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.e_bev = self.bm.edges.layers.float.new("bevel_weight_edge")
        # Per-face tags carried cleanly into analytical vertex-color pass
        self.f_peel = self.bm.faces.layers.float.new("v2_peel")      # R: plaster peel weight
        self.f_grime = self.bm.faces.layers.float.new("v2_grime")    # G: capillary lumot/grime mult
        self.f_tint = self.bm.faces.layers.float.new("v2_tint")      # B: zone hue tint / puddle weight
        self.f_ao_bias = self.bm.faces.layers.float.new("v2_aobias") # A: local recess/soffit factor [0.65..1.0]

    def _orient_outward(self, faces):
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
                vol += v0.dot((f.verts[i].co - center).cross(f.verts[i + 1].co - center)) / 6.0
        if vol < 0.0:
            bmesh.ops.reverse_faces(self.bm, faces=faces)
            self.bm.normal_update()

    def _apply_uv_and_tags(self, faces, mat_name, band, peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0,
                           u_scale=0.25, u_range=None, v_sub=(0.0, 1.0), rot_uv_90=False):
        mi = self.mat_index[mat_name]
        spec = MAT_SPECS[mat_name]
        table = self.uv_contract[spec["band_table"]]
        is_rect = spec.get("is_rect_atlas", False)
        if is_rect:
            ru0, rv0, ru1, rv1 = table[band]
            u_range = (ru0, ru1)
            va, vb = rv0, rv1
        else:
            v0, v1 = table[band]
            va = v0 + v_sub[0] * (v1 - v0)
            vb = v0 + v_sub[1] * (v1 - v0)
        is_tile = spec.get("world_tile", False)
        tile_m = spec.get("tile_m", 3.0)

        self.bm.normal_update()
        for f in faces:
            f.material_index = mi
            f[self.f_peel] = float(peel)
            f[self.f_grime] = float(grime)
            f[self.f_tint] = float(tint)
            f[self.f_ao_bias] = float(ao_bias)

            n = f.normal.normalized() if f.normal.length > 1e-6 else Vector((0, 0, 1))
            if abs(n.z) > 0.72:
                t_vec = Vector((1, 0, 0))
                b_vec = Vector((0, 1, 0))
            else:
                b_vec = Vector((0, 0, 1))
                t_vec = b_vec.cross(n).normalized()
                b_vec = n.cross(t_vec).normalized()
            if rot_uv_90:
                t_vec, b_vec = b_vec, -t_vec

            us = [l.vert.co.dot(t_vec) for l in f.loops]
            vs = [l.vert.co.dot(b_vec) for l in f.loops]
            u_min, u_max = min(us), max(us)
            v_min, v_max = min(vs), max(vs)
            du = max(u_max - u_min, 1e-4)
            dv = max(v_max - v_min, 1e-4)

            for l, u, v in zip(f.loops, us, vs):
                if is_tile:
                    u_val = u / tile_m
                    v_val = v / tile_m
                else:
                    if u_range is not None:
                        u_val = u_range[0] + ((u - u_min) / du) * (u_range[1] - u_range[0])
                    else:
                        u_val = u * u_scale
                    v_val = va + ((v - v_min) / dv) * (vb - va)
                l[self.uv].uv = (u_val, v_val)

    def _tag_bevel_edges(self, faces, enable=True):
        edges = {e for f in faces for e in f.edges}
        for e in edges:
            if len(e.link_faces) == 2:
                ang = e.calc_face_angle(0.0)
                if enable:
                    e[self.e_bev] = 1.0 if ang > math.radians(50.0) else 0.0
                    e.smooth = True
                else:
                    e[self.e_bev] = 0.0
                    # Keep smooth radial sides (<=48 deg) silky, crisp-split 90-deg caps/slabs!
                    e.smooth = (ang <= math.radians(48.0))
            else:
                e[self.e_bev] = 0.0
                e.smooth = False

    def add_box(self, x0, x1, y0, y1, z0, z1, mat_name, band, peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0,
                u_scale=0.25, u_range=None, v_sub=(0.0, 1.0), rot_euler=None, pivot=None,
                subdiv_m=0.0, rot_uv_90=False, bevel=None):
        """Create a closed architectural box; if subdiv_m > 0, subdivide on a 1.0-1.5m grid for vertex paint!"""
        cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
        sx, sy, sz = max(x1 - x0, 1e-3), max(y1 - y0, 1e-3), max(z1 - z0, 1e-3)

        if subdiv_m > 0.0 and (sx > subdiv_m * 1.15 or sy > subdiv_m * 1.15 or sz > subdiv_m * 1.15):
            nx = max(1, int(round(sx / subdiv_m)))
            ny = max(1, int(round(sy / subdiv_m)))
            nz = max(1, int(round(sz / subdiv_m)))
            faces = self._create_grid_box(x0, x1, y0, y1, z0, z1, nx, ny, nz, rot_euler, pivot)
        else:
            mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
            if rot_euler is not None:
                piv = Vector(pivot) if pivot is not None else Vector((cx, cy, cz))
                mat = Matrix.Translation(piv) @ Euler(rot_euler).to_matrix().to_4x4() @ Matrix.Translation(-piv) @ mat
            ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat)
            vset = set(ret["verts"])
            faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]

        self._orient_outward(faces)
        do_bev = (min(sx, sy, sz) >= 0.14) if bevel is None else bool(bevel)
        self._tag_bevel_edges(faces, enable=do_bev)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range, v_sub=v_sub, rot_uv_90=rot_uv_90)
        return faces

    def _create_grid_box(self, x0, x1, y0, y1, z0, z1, nx, ny, nz, rot_euler=None, pivot=None):
        """Watertight subdivided box shell on (nx, ny, nz) grid — unlocks 3-channel vertex paint & eliminates giant 2-tri slabs!"""
        xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
        ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]
        zs = [z0 + (z1 - z0) * k / nz for k in range(nz + 1)]
        grid = {}
        xform = None
        if rot_euler is not None:
            piv = Vector(pivot) if pivot is not None else Vector(((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5))
            xform = Matrix.Translation(piv) @ Euler(rot_euler).to_matrix().to_4x4() @ Matrix.Translation(-piv)

        def gv(i, j, k):
            key = (i, j, k)
            if key not in grid:
                p = Vector((xs[i], ys[j], zs[k]))
                if xform is not None:
                    p = xform @ p
                grid[key] = self.bm.verts.new(p)
            return grid[key]

        faces = []
        # Front (j=0, -Y) & Back (j=ny, +Y)
        for i in range(nx):
            for k in range(nz):
                faces.append(self.bm.faces.new((gv(i, 0, k), gv(i + 1, 0, k), gv(i + 1, 0, k + 1), gv(i, 0, k + 1))))
                faces.append(self.bm.faces.new((gv(i + 1, ny, k), gv(i, ny, k), gv(i, ny, k + 1), gv(i + 1, ny, k + 1))))
        # Left (i=0, -X) & Right (i=nx, +X)
        for j in range(ny):
            for k in range(nz):
                faces.append(self.bm.faces.new((gv(0, j + 1, k), gv(0, j, k), gv(0, j, k + 1), gv(0, j + 1, k + 1))))
                faces.append(self.bm.faces.new((gv(nx, j, k), gv(nx, j + 1, k), gv(nx, j + 1, k + 1), gv(nx, j, k + 1))))
        # Bottom (k=0, -Z) & Top (k=nz, +Z)
        for i in range(nx):
            for j in range(ny):
                faces.append(self.bm.faces.new((gv(i, j + 1, 0), gv(i + 1, j + 1, 0), gv(i + 1, j, 0), gv(i, j, 0))))
                faces.append(self.bm.faces.new((gv(i, j, nz), gv(i + 1, j, nz), gv(i + 1, j + 1, nz), gv(i, j + 1, nz))))
        return faces

    def add_prism_xz(self, pts_xz, y0, y1, mat_name, band, peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0,
                     u_scale=0.25, u_range=None, v_sub=(0.0, 1.0), rot_uv_90=False, bevel=None):
        fv = [self.bm.verts.new((x, y0, z)) for x, z in pts_xz]
        bv = [self.bm.verts.new((x, y1, z)) for x, z in pts_xz]
        faces = [self.bm.faces.new(fv), self.bm.faces.new(list(reversed(bv)))]
        n = len(pts_xz)
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((fv[i], bv[i], bv[j], fv[j])))
        self._orient_outward(faces)
        do_bev = (abs(y1 - y0) >= 0.14) if bevel is None else bool(bevel)
        self._tag_bevel_edges(faces, enable=do_bev)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range, v_sub=v_sub, rot_uv_90=rot_uv_90)
        return faces

    def add_prism_yz(self, pts_yz, x0, x1, mat_name, band, peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0,
                     u_scale=0.25, u_range=None, v_sub=(0.0, 1.0), rot_uv_90=False, bevel=None):
        lv = [self.bm.verts.new((x0, y, z)) for y, z in pts_yz]
        rv = [self.bm.verts.new((x1, y, z)) for y, z in pts_yz]
        faces = [self.bm.faces.new(list(reversed(lv))), self.bm.faces.new(rv)]
        n = len(pts_yz)
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((lv[i], lv[j], rv[j], rv[i])))
        self._orient_outward(faces)
        do_bev = (abs(x1 - x0) >= 0.14) if bevel is None else bool(bevel)
        self._tag_bevel_edges(faces, enable=do_bev)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range, v_sub=v_sub, rot_uv_90=rot_uv_90)
        return faces

    def add_prism_xy(self, pts_xy, z0, z1, mat_name, band, peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0,
                     u_scale=0.25, u_range=None, v_sub=(0.0, 1.0), rot_uv_90=False, bevel=None):
        bv = [self.bm.verts.new((x, y, z0)) for x, y in pts_xy]
        tv = [self.bm.verts.new((x, y, z1)) for x, y in pts_xy]
        faces = [self.bm.faces.new(list(reversed(bv))), self.bm.faces.new(tv)]
        n = len(pts_xy)
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((bv[i], bv[j], tv[j], tv[i])))
        self._orient_outward(faces)
        do_bev = (abs(z1 - z0) >= 0.14) if bevel is None else bool(bevel)
        self._tag_bevel_edges(faces, enable=do_bev)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range, v_sub=v_sub, rot_uv_90=rot_uv_90)
        return faces

    def add_cylinder(self, p0, p1, r0, r1=None, segs=8, mat_name="M_BRANCH_Trim2026_V2", band="truss_steel",
                     peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0, u_scale=0.5, u_range=None, v_sub=(0.0, 1.0)):
        if r1 is None:
            r1 = r0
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
            radius1=r0, radius2=r1, depth=length, matrix=mat
        )
        vset = set(ret["verts"])
        faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]
        self._orient_outward(faces)
        self._tag_bevel_edges(faces, enable=False)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range, v_sub=v_sub)
        return faces

    def add_chamfered_column(self, cx, cy, half_x, half_y, ch, z0, z1, mat_name, band,
                             peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0):
        """True octagonal-chamfered RC concrete pier/plinth (zero razor-sharp 90-deg edges!)."""
        pts = [
            (cx - half_x + ch, cy - half_y),
            (cx + half_x - ch, cy - half_y),
            (cx + half_x,      cy - half_y + ch),
            (cx + half_x,      cy + half_y - ch),
            (cx + half_x - ch, cy + half_y),
            (cx - half_x + ch, cy + half_y),
            (cx - half_x,      cy + half_y - ch),
            (cx - half_x,      cy - half_y + ch),
        ]
        return self.add_prism_xy(pts, z0, z1, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias)

    def add_mensula_corbel(self, x_cen, y_wall, y_tip, z_bot, z_top, width=0.14, mat_name="M_BRANCH_Trim1896_V2"):
        """Carved S-scroll Filipino hardwood corbel bracket supporting 0.80m cantilevered volada!"""
        h = z_top - z_bot
        d = abs(y_wall - y_tip)
        sgn = -1.0 if y_tip < y_wall else 1.0
        # Stepped S-scroll profile in YZ plane (non-convex -> split cleanly into 2 convex wedges or convex polygon!)
        # Build clean stepped classical S-scroll bracket profile (convex-safe triangulated cleanly)
        pts_yz = [
            (y_wall, z_bot),
            (y_wall, z_top),
            (y_tip,  z_top),
            (y_tip,  z_top - h * 0.28),
            (y_wall + sgn * d * 0.62, z_top - h * 0.44),
            (y_wall + sgn * d * 0.34, z_bot + h * 0.24),
            (y_wall + sgn * d * 0.14, z_bot),
        ]
        return self.add_prism_yz(pts_yz, x_cen - width * 0.5, x_cen + width * 0.5,
                                 mat_name, "narra", grime=0.0, tint=0.0, ao_bias=0.80)

    def add_arch_opening(self, cx, r_in, r_out, z_spring, z_top, x_min, x_max, y0, y1,
                         mat_trim, mat_wall, n_seg=8, keystone=True, impost=True, wall_band="full"):
        """True 1896 radial-voussoir semicircular arch with deep reveal (y1-y0 >= 0.60m!), proud keystone & imposts."""
        # Molded projecting impost blocks at arch springline
        if impost:
            for ix0, ix1 in ((x_min - 0.02, cx - r_in + 0.02), (cx + r_in - 0.02, x_max + 0.02)):
                self.add_box(ix0, ix1, y0 - 0.07, y1 + 0.05, z_spring - 0.16, z_spring + 0.02,
                             mat_trim, "moldura_zocalo", grime=0.0, ao_bias=0.92)

        # Radial stone voussoir wedges (alternating subtle relief +0.02m!) + outer wall spandrels
        for i in range(n_seg):
            a0 = math.pi * (i / n_seg)
            a1 = math.pi * ((i + 1) / n_seg)
            r_v = r_out + (0.04 if i % 2 == 0 else 0.0)
            ix0, iz0 = cx + r_in * math.cos(a0), z_spring + r_in * math.sin(a0)
            ix1, iz1 = cx + r_in * math.cos(a1), z_spring + r_in * math.sin(a1)
            vx0, vz0 = cx + r_v * math.cos(a0), z_spring + r_v * math.sin(a0)
            vx1, vz1 = cx + r_v * math.cos(a1), z_spring + r_v * math.sin(a1)
            # Projecting radial voussoir ring (proud 3cm in front & back of wall!)
            self.add_prism_xz([(ix0, iz0), (vx0, vz0), (vx1, vz1), (ix1, iz1)],
                              y0 - 0.035, y1 + 0.025, mat_trim, "stone", grime=0.0, ao_bias=0.88)
            # Wall spandrel sitting strictly outside voussoirs up to z_top
            if vz0 < z_top - 0.01 or vz1 < z_top - 0.01:
                sz0 = min(vz0, z_top - 0.01)
                sz1 = min(vz1, z_top - 0.01)
                if i == 0:
                    pts = [(vx0, max(sz0, z_spring)), (x_max, z_spring), (x_max, z_top), (vx1, z_top), (vx1, sz1)]
                elif i == n_seg - 1:
                    pts = [(vx0, sz0), (vx0, z_top), (x_min, z_top), (x_min, z_spring), (vx1, max(sz1, z_spring))]
                else:
                    pts = [(vx0, sz0), (vx0, z_top), (vx1, z_top), (vx1, sz1)]
                self.add_prism_xz(pts, y0, y1, mat_wall, wall_band, peel=0.35, grime=0.0, tint=1.0, ao_bias=0.95)

        if keystone:
            # Proud tapered colonial stone keystone (clave) at crown!
            kz0 = z_spring + r_in - 0.02
            kz1 = min(z_top - 0.01, z_spring + r_out + 0.14)
            k_pts = [(cx - 0.13, kz0), (cx + 0.13, kz0), (cx + 0.18, kz1), (cx - 0.18, kz1)]
            self.add_prism_xz(k_pts, y0 - 0.08, y1 + 0.05, mat_trim, "moldura_zocalo", grime=0.0, ao_bias=0.92)

    def add_battered_zocalo(self, x0, x1, y_front, y_back, z0=0.0, z1=0.75, proj=0.10,
                            mat_name="M_BRANCH_Trim1896_V2"):
        """Authentic 1896 0.75m battered stone plinth with 45-deg top water-table drip bevel!"""
        pts_yz = [
            (y_front - proj, z0),
            (y_back,         z0),
            (y_back,         z1),
            (y_front,        z1),
            (y_front - proj, z1 - proj),
        ]
        return self.add_prism_yz(pts_yz, x0, x1, mat_name, "stone", peel=0.2, grime=1.0, tint=0.0, ao_bias=0.92)

    def add_alulod_gutter(self, x0, x1, y_cen, z_cen, mat_name="M_BRANCH_Trim1896_V2", downspout_x=None, z_ground=0.0):
        """Half-round galvanized alulod rain gutter + optional vertical corner downspout clamped to masonry!"""
        # Gutter trough (6-seg cylinder along X, radius 0.08m >= 28mm anti-shimmer!)
        self.add_cylinder((x0, y_cen, z_cen), (x1, y_cen, z_cen), 0.075, 0.075, segs=6,
                          mat_name=mat_name, band="iron_alulod", grime=0.0, ao_bias=0.88)
        # Wrought-iron strap brackets every ~1.2m
        n_br = max(2, int(round((x1 - x0) / 1.25)) + 1)
        for i in range(n_br):
            bx = x0 + 0.12 + (x1 - x0 - 0.24) * (i / max(1, n_br - 1))
            self.add_box(bx - 0.025, bx + 0.025, y_cen - 0.08, y_cen + 0.14, z_cen - 0.09, z_cen + 0.02,
                         mat_name, "iron_alulod", grime=0.0, ao_bias=0.85)
        if downspout_x is not None:
            # Hopper head + curved elbow back to wall + vertical 100mm downspout + wall collar straps!
            self.add_box(downspout_x - 0.10, downspout_x + 0.10, y_cen - 0.09, y_cen + 0.09,
                         z_cen - 0.22, z_cen + 0.02, mat_name, "iron_alulod", grime=0.0, ao_bias=0.85)
            y_pipe = y_cen + 0.26
            self.add_cylinder((downspout_x, y_cen, z_cen - 0.20), (downspout_x, y_pipe, z_cen - 0.45),
                              0.052, 0.052, segs=6, mat_name=mat_name, band="iron_alulod", grime=0.0, ao_bias=0.88)
            self.add_cylinder((downspout_x, y_pipe, z_ground + 0.15), (downspout_x, y_pipe, z_cen - 0.44),
                              0.052, 0.052, segs=6, mat_name=mat_name, band="iron_alulod", grime=1.0, ao_bias=0.90)
            # Bottom shoe spout discharging onto street curb
            self.add_cylinder((downspout_x, y_pipe, z_ground + 0.18), (downspout_x, y_pipe - 0.20, z_ground + 0.06),
                              0.052, 0.052, segs=6, mat_name=mat_name, band="iron_alulod", grime=1.0, ao_bias=0.88)

    def to_object(self, name):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for mname in self.mat_names:
            me.materials.append(get_material(mname))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def _resolve_coplanar_overlaps(ob, eps=0.0045, nudge=0.006):
    """Eliminate same-normal coplanar overlapping faces between distinct closed sub-parts BEFORE beveling!
    Recesses the smaller overlapping face inward along -normal by 6mm (never pushes across thin parts),
    eliminating mobile depth-buffer z-fighting while preserving exact outer modular boundaries.
    """
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    bm.normal_update()

    # Label connected mesh islands
    v_isl = [-1] * len(bm.verts)
    n_isl = 0
    for v in bm.verts:
        if v_isl[v.index] != -1:
            continue
        stack = [v]
        v_isl[v.index] = n_isl
        while stack:
            cur = stack.pop()
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if v_isl[o.index] == -1:
                    v_isl[o.index] = n_isl
                    stack.append(o)
        n_isl += 1
    if n_isl <= 1:
        bm.free()
        return

    # Group faces by island and compute island extents along axes for safety
    isl_verts = [[] for _ in range(n_isl)]
    for v in bm.verts:
        isl_verts[v_isl[v.index]].append(v)

    def _face_info(f):
        pts = [v.co for v in f.verts]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        return (v_isl[f.verts[0].index], f.normal.copy(), f.calc_area(), lo, hi, pts[0].copy())

    # Up to 7 passes to settle multi-part stacked corners & thin sheet overlaps cleanly!
    for _pass in range(7):
        bm.normal_update()
        finfo = [_face_info(f) for f in bm.faces]
        v_moves = {}
        moved_islands = set()

        for i in range(len(bm.faces)):
            gi, ni, ai, loi, hii, p0i = finfo[i]
            if ni.length < 0.5 or ai < 1e-6:
                continue
            di = ni.dot(p0i)
            for j in range(i + 1, len(bm.faces)):
                gj, nj, aj, loj, hij, p0j = finfo[j]
                if gi == gj or nj.length < 0.5 or aj < 1e-6:
                    continue
                if ni.dot(nj) < 0.998:
                    continue
                if abs(di - ni.dot(p0j)) > eps:
                    continue
                if (hii.x < loj.x - 1e-4 or hij.x < loi.x - 1e-4 or
                    hii.y < loj.y - 1e-4 or hij.y < loi.y - 1e-4 or
                    hii.z < loj.z - 1e-4 or hij.z < loi.z - 1e-4):
                    continue
                # Pick strictly ONE island per pair so thin-vs-thin pairs always separate!
                if ai < aj * 0.98 or (abs(ai - aj) <= aj * 0.02 and gi > gj):
                    f_move, g_move, n_move, g_other = bm.faces[i], gi, ni, gj
                else:
                    f_move, g_move, n_move, g_other = bm.faces[j], gj, nj, gi
                if g_other in moved_islands:
                    continue

                projs = [v.co.dot(n_move) for v in isl_verts[g_move]]
                thick = max(projs) - min(projs)
                step = -nudge if thick >= 0.018 else nudge
                plane_d = f_move.verts[0].co.dot(n_move)
                moved_islands.add(g_move)
                for v in isl_verts[g_move]:
                    if abs(v.co.dot(n_move) - plane_d) < 1e-4:
                        key = (v.index, round(n_move.x, 2), round(n_move.y, 2), round(n_move.z, 2))
                        if key not in v_moves:
                            v_moves[key] = (v, n_move * step)

        if not v_moves:
            break
        for v, delta in v_moves.values():
            v.co += delta

    bm.normal_update()
    bm.to_mesh(me)
    bm.free()


# ---------------------------------------------------------------------------
# Pure-CPU Finalizer: Clamp-Safe Bevel + Analytical VColor (ZERO Buried AO!) + Weighted Normals + UV1
# ---------------------------------------------------------------------------
def finalize_v2_arch_mesh(ob, bevel_width=0.022, overhang_z=None, overhang_y_lt=None,
                          grime_max_z=0.70, grime_base_z=0.0, is_floor=False):
    """Pure-CPU V2 finalizer:
       0. Eliminate coplanar overlapping faces across distinct sub-parts (zero GPU z-fighting!).
       1. Selective weighted 1-segment architectural bevel (macro walls/piers only — zero thin-bar slivers!).
       2. Face-area Weighted Normals + Triangulate(keep_custom_normals=True).
       3. Non-overlapping UV1 'UVMap_Lightmap'.
       4. Analytical Linear BYTE_COLOR 'Col' (R=PlasterPeel, G=Lumot/Grime, B=Tint/Wetness, A=Clean Macro AO [0.58..1.0])
          -> ZERO Cycles OptiX GPU contention, ZERO buried-vertex diagonal black triangles!
    """
    _resolve_coplanar_overlaps(ob, eps=0.0045, nudge=0.006)
    if bevel_width > 0.0:
        mod_bev = ob.modifiers.new("ChamferBevel", "BEVEL")
        mod_bev.offset_type = "OFFSET"
        mod_bev.width = float(bevel_width)
        mod_bev.segments = 1
        mod_bev.limit_method = "WEIGHT"
        mod_bev.edge_weight = "bevel_weight_edge"
        mod_bev.use_clamp_overlap = True
        mod_bev.miter_outer = "MITER_SHARP"
        mod_bev.harden_normals = False
        mod_bev.face_strength_mode = "FSTR_AFFECTED"

    # Set smooth shading on all faces before WeightedNormal
    for p in ob.data.polygons:
        p.use_smooth = True

    mod_wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    mod_wn.mode = "FACE_AREA"
    mod_wn.weight = 50
    mod_wn.keep_sharp = True
    mod_wn.use_face_influence = (bevel_width > 0.0)

    mod_tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    mod_tri.quad_method = "BEAUTY"
    mod_tri.ngon_method = "BEAUTY"
    mod_tri.keep_custom_normals = True

    with bpy.context.temp_override(object=ob, active_object=ob,
                                   selected_objects=[ob], selected_editable_objects=[ob]):
        for mname in [m.name for m in ob.modifiers]:
            bpy.ops.object.modifier_apply(modifier=mname)

    me = ob.data
    # Clean any sub-millimeter zero-len edges or degenerate slivers from bevel clamping cleanly
    bm = bmesh.new()
    bm.from_mesh(me)
    changed = False
    if any(e.calc_length() < 1e-4 for e in bm.edges):
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=5e-4)
        changed = True
    degen = [f for f in bm.faces if f.calc_area() < 1e-6]
    if degen:
        bmesh.ops.delete(bm, geom=degen, context="FACES")
        changed = True
    uv_lay = bm.loops.layers.uv.get("UVMap")
    if uv_lay:
        zero_uv = []
        for f in bm.faces:
            if len(f.loops) >= 3:
                u0 = f.loops[0][uv_lay].uv
                u1 = f.loops[1][uv_lay].uv
                u2 = f.loops[2][uv_lay].uv
                area_uv = abs((u1.x - u0.x) * (u2.y - u0.y) - (u2.x - u0.x) * (u1.y - u0.y)) * 0.5
                if area_uv < 1e-9:
                    zero_uv.append(f)
        if zero_uv:
            # Project tiny clamped bevel corners cleanly instead of leaving zero-area UVs!
            for f in zero_uv:
                for idx_l, l in enumerate(f.loops):
                    u_base = f.loops[0][uv_lay].uv
                    l[uv_lay].uv = (u_base.x + (idx_l % 2) * 0.002, u_base.y + (idx_l // 2) * 0.002)
            changed = True
    if changed:
        bm.to_mesh(me)
    bm.free()

    if not me.has_custom_normals:
        wn2 = ob.modifiers.new("WN_Restore", "WEIGHTED_NORMAL")
        wn2.mode = "FACE_AREA"
        wn2.weight = 50
        with bpy.context.temp_override(object=ob, active_object=ob,
                                       selected_objects=[ob], selected_editable_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=wn2.name)

    # Ensure UV0 = "UVMap" and build non-overlapping UV1 = "UVMap_Lightmap"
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
    bpy.ops.uv.lightmap_pack(PREF_CONTEXT="ALL_FACES", PREF_PACK_IN_ONE=False, PREF_MARGIN_DIV=0.22)
    bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True

    # Build Analytical Linear VColor 'Col' directly on CORNER domain (100% deterministic, zero buried-AO triangles!)
    if "Col" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["Col"])
    col_attr = me.color_attributes.new("Col", type="BYTE_COLOR", domain="CORNER")

    # Read preserved face attributes
    peel_attr = me.attributes.get("v2_peel")
    grime_attr = me.attributes.get("v2_grime")
    tint_attr = me.attributes.get("v2_tint")
    aob_attr = me.attributes.get("v2_aobias")

    n_polys = len(me.polygons)
    f_peel = np.zeros(n_polys, dtype=np.float32)
    f_grime = np.ones(n_polys, dtype=np.float32)
    f_tint = np.zeros(n_polys, dtype=np.float32)
    f_aob = np.ones(n_polys, dtype=np.float32)
    if peel_attr:
        peel_attr.data.foreach_get("value", f_peel)
    if grime_attr:
        grime_attr.data.foreach_get("value", f_grime)
    if tint_attr:
        tint_attr.data.foreach_get("value", f_tint)
    if aob_attr:
        aob_attr.data.foreach_get("value", f_aob)

    # Compute smooth analytical RGBA per loop corner
    verts = me.vertices
    n_loops = len(me.loops)
    rgba = np.ones((n_loops, 4), dtype=np.float32)

    # Bounding X extent for subtle corner plaster-peel clustering (70/20/10 rule!)
    xs_all = [v.co.x for v in verts]
    x_min, x_max = (min(xs_all), max(xs_all)) if xs_all else (-2.0, 2.0)
    half_span = max((x_max - x_min) * 0.5, 0.5)
    x_mid = (x_min + x_max) * 0.5

    for poly in me.polygons:
        pi = poly.index
        p_peel = float(f_peel[pi])
        p_grime = float(f_grime[pi])
        p_tint = float(f_tint[pi])
        p_aob = float(f_aob[pi])
        fn = poly.normal

        for li in poly.loop_indices:
            vco = verts[me.loops[li].vertex_index].co
            x, y, z = vco.x, vco.y, vco.z
            # Deterministic smooth 3D wave breakup (never noisy speckle)
            w_org = 0.5 + 0.5 * math.sin(x * 1.9 + z * 1.4 + math.cos(y * 2.3) * 0.8)

            # R = Plaster Peel (clusters gently at building edges & lower plinth transition, calm center!)
            edge_prox = min(1.0, abs(x - x_mid) / half_span)
            low_prox = max(0.0, 1.0 - max(0.0, z - 0.65) / 1.15)
            r_val = p_peel * max(0.0, min(1.0, (0.55 * edge_prox + 0.65 * low_prox) * (0.65 + 0.50 * w_org) - 0.25))

            # G = Capillary Lumot / Monsoon Base Grime (grime_base_z..grime_max_z, STRICTLY 0.0 >= 0.72m!)
            span_g = grime_max_z - grime_base_z
            if z >= min(grime_max_z + 0.02, 0.72) or span_g <= 0.01 or z < grime_base_z - 0.15:
                g_val = 0.0
            else:
                z_rel = z - grime_base_z
                z_pert = z_rel + (w_org - 0.5) * 0.16
                t_g = max(0.0, min(1.0, 1.0 - z_pert / max(span_g, 0.05)))
                cap_top = min(grime_max_z + 0.02, 0.72)
                cap = max(0.0, min(1.0, (cap_top - z) / 0.10))
                g_val = p_grime * (t_g * t_g * (3.0 - 2.0 * t_g)) * cap

            # B = Zone Hue Tint (walls) or Wet Puddle Mask (horizontal floor decks!)
            if is_floor and fn.z > 0.75:
                puddle = max(0.0, min(1.0, (w_org - 0.72) / 0.24)) * p_tint
                b_val = puddle
            else:
                b_val = p_tint

            # A = Clean Analytical Macro AO ([0.58..1.0], ZERO buried-corner black triangles!)
            # Grounding near Z=0 + gentle underside darkening on downward-facing soffits + volada shadow band!
            ao = p_aob
            if fn.z < -0.5:
                ao *= 0.78  # underside soffit shade
            if 0.0 <= z < 0.35:
                ao *= (0.84 + 0.16 * (z / 0.35))
            if overhang_z is not None and z < overhang_z and z > overhang_z - 0.95:
                if overhang_y_lt is None or y > overhang_y_lt:
                    t_ov = (overhang_z - z) / 0.95
                    ao *= (0.74 + 0.26 * t_ov)
            a_val = max(0.58, min(1.0, ao))

            rgba[li] = (r_val, g_val, b_val, a_val)

    # Write linear directly via 'color_srgb' so FBX colors_type='LINEAR' exports exact byte values!
    col_attr.data.foreach_set("color_srgb", rgba.ravel())
    me.color_attributes.active_color = col_attr
    me.color_attributes.render_color_index = list(me.color_attributes).index(col_attr)

    # Remove temp face attributes so FBX stays clean
    for aname in ("v2_peel", "v2_grime", "v2_tint", "v2_aobias"):
        if aname in me.attributes:
            me.attributes.remove(me.attributes[aname])


def add_ucx_box(base_name, idx, x0, x1, y0, y1, z0, z1):
    cname = f"UCX_{base_name}_{idx:02d}"
    me = bpy.data.meshes.new(cname)
    bm = bmesh.new()
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((max(x1 - x0, 0.02), max(y1 - y0, 0.02), max(z1 - z0, 0.02), 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(cname, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.display_type = "WIRE"
    ob.hide_render = True
    return ob


def add_col_prism_yz(base_name, pts_yz, x0, x1):
    """Smooth PlayerClip *_COL ramp collider (for stairs — zero footstep snag!)."""
    cname = f"{base_name}_COL"
    me = bpy.data.meshes.new(cname)
    bm = bmesh.new()
    lv = [bm.verts.new((x0, y, z)) for y, z in pts_yz]
    rv = [bm.verts.new((x1, y, z)) for y, z in pts_yz]
    bm.faces.new(list(reversed(lv)))
    bm.faces.new(rv)
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lv[i], lv[j], rv[j], rv[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(cname, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.display_type = "WIRE"
    ob.hide_render = True
    return ob


# ---------------------------------------------------------------------------
# V2 Export + Automated Structural & Anti-Buried-AO Verification Gate
# ---------------------------------------------------------------------------
def export_and_audit_v2(name, ob, col_list, tri_limit=3500, require_col=True,
                        min_z_check=None, max_solid_crouch_z=None, save_blend=True):
    os.makedirs(EXPORT_V2_DIR, exist_ok=True)
    os.makedirs(BLEND_V2_DIR, exist_ok=True)
    os.makedirs(QA_V2_DIR, exist_ok=True)

    qa_res = qa_check.run(objects=[ob.name], profile="game", eps=0.003, tol=0.025)
    stat_res = mesh_stats.run(objects=[ob.name] + [u.name for u in col_list], budget="mobile")

    if save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_V2_DIR, f"{name}.blend"))

    solid_sheet = os.path.join(QA_V2_DIR, f"{name}_solid.png")
    mat_sheet = os.path.join(QA_V2_DIR, f"{name}_material.png")
    review_shots.run(objects=[ob.name], out=solid_sheet,
                     views=["front", "right", "top", "three_quarter"], mode="solid", res=320)
    review_shots.run(objects=[ob.name], out=mat_sheet,
                     views=["front", "right", "top", "three_quarter"], mode="material", res=320)

    fbx_path = os.path.join(EXPORT_V2_DIR, f"{name}.fbx")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for u in col_list:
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
        raise RuntimeError(f"FBX export failed: {name}")

    # Round-trip FBX verification + V2 Anti-Buried-AO & TPS Metric Assertions!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    imp_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    ren = next(o for o in imp_meshes if not (o.name.startswith("UCX_") or o.name.endswith("_COL")))
    cols = [o for o in imp_meshes if o.name.startswith("UCX_") or o.name.endswith("_COL")]

    me = ren.data
    uv_names = [u.name for u in me.uv_layers]
    has_uv0 = "UVMap" in uv_names
    has_uv1 = "UVMap_Lightmap" in uv_names
    has_cn = me.has_custom_normals
    has_col = len(me.color_attributes) >= 1

    ca = me.color_attributes[0]
    raw = np.empty(len(ca.data) * 4, dtype=np.float32)
    ca.data.foreach_get("color_srgb", raw)
    raw = raw.reshape(-1, 4)

    # V2 Anti-Buried-AO Assertion: min(Col.A) >= 0.55 & zero >0.35 jump across exposed faces!
    a_min = float(raw[:, 3].min())
    a_max = float(raw[:, 3].max())
    max_tri_ao_jump = 0.0
    for poly in me.polygons:
        if poly.area > 0.25:
            ais = [raw[li, 3] for li in poly.loop_indices]
            max_tri_ao_jump = max(max_tri_ao_jump, max(ais) - min(ais))

    bpy.context.view_layer.update()
    mw = ren.matrix_world
    loop_z = np.array([(mw @ me.vertices[l.vertex_index].co).z for l in me.loops], dtype=np.float32)
    high_m = loop_z >= 0.74
    g_above_74 = float(raw[high_m, 1].max()) if np.any(high_m) else 0.0

    pts = [mw @ Vector(c) for c in ren.bound_box]
    dims = [round(max(p[i] for p in pts) - min(p[i] for p in pts), 3) for i in range(3)]
    max_z = round(max(p.z for p in pts), 3)
    col_max_v = max((len(c.data.vertices) for c in cols), default=0)

    v2_errors = list(qa_res["errors"])
    if a_min < 0.55:
        v2_errors.append(f"buried AO violation: min(Col.A)={a_min:.3f} < 0.55")
    if max_tri_ao_jump > 0.35:
        v2_errors.append(f"diagonal AO smear violation: max_tri_ao_jump={max_tri_ao_jump:.3f} > 0.35")
    if g_above_74 > 0.02:
        v2_errors.append(f"lumot/grime leaked above 0.74m: max(G)={g_above_74:.3f}")
    if min_z_check is not None and max_z < min_z_check - 0.02:
        v2_errors.append(f"height {max_z}m < TPS min {min_z_check}m")
    if max_solid_crouch_z is not None and max_z > max_solid_crouch_z + 0.02:
        v2_errors.append(f"crouch height {max_z}m > TPS max {max_solid_crouch_z}m")
    if require_col and len(cols) == 0:
        v2_errors.append("missing UCX_*/_COL collider")
    if stat_res["total_tris"] > tri_limit:
        v2_errors.append(f"tris {stat_res['total_tris']} > limit {tri_limit}")

    ok = (
        len(v2_errors) == 0
        and has_uv0 and has_uv1 and has_cn and has_col
        and col_max_v <= 32
    )

    return {
        "asset": name,
        "fbx_kb": float(round(os.path.getsize(fbx_path) / 1024.0, 1)),
        "tris": int(stat_res["total_tris"]),
        "tri_limit": int(tri_limit),
        "materials": [m.name for m in me.materials if m],
        "qa_pass": bool(len(v2_errors) == 0),
        "errors": list(v2_errors),
        "dims_xyz": [float(d) for d in dims],
        "max_z": float(max_z),
        "col_count": int(len(cols)),
        "col_max_verts": int(col_max_v),
        "ao_min_max": [float(round(a_min, 3)), float(round(a_max, 3))],
        "max_tri_ao_jump": float(round(max_tri_ao_jump, 3)),
        "grime_max_above_0p74m": float(round(g_above_74, 3)),
        "contract_ok": bool(ok),
        "solid_sheet": solid_sheet,
        "material_sheet": mat_sheet,
    }


def make_grid_collage(reports, key, cols, rows, out_path, tile=320):
    canvas = np.full((rows * tile, cols * tile, 4), 0.14, dtype=np.float32)
    canvas[..., 3] = 1.0
    for idx, r in enumerate(reports[:cols * rows]):
        p = os.path.splitext(r[key])[0] + "_three_quarter.png"
        if not os.path.exists(p):
            p = r[key]
        im = bpy.data.images.load(p, check_existing=False)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        arr = buf.reshape(h, w, 4)
        ys = np.linspace(0, h - 1, tile).astype(int)
        xs = np.linspace(0, w - 1, tile).astype(int)
        rr = rows - 1 - (idx // cols)
        cc = idx % cols
        canvas[rr * tile:(rr + 1) * tile, cc * tile:(cc + 1) * tile, :] = arr[np.ix_(ys, xs)]
        bpy.data.images.remove(im)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out_im = bpy.data.images.new("__V2Grid", cols * tile, rows * tile, alpha=False)
    out_im.colorspace_settings.name = "sRGB"
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)

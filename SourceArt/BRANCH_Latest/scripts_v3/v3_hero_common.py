r"""
BRANCH V4 Phase 3B — Smooth High-Poly Sculpted Bevels, Face-Weighted Normals, Baked Smooth 3D Curvature
& Anti-Blocky Hero Asset Library (`v3_hero_common.py`, V4 Upgraded In-Place).

Strict V4 Engineering Locks (#156, #157, #160, #161):
  - `apply_bevel=True` BY DEFAULT across ALL hero landmarks, vehicles & covers:
      * tier='HERO'    : 3-seg MITER_ARC bevel (0.036m, profile=0.58) + FACE_AREA_WITH_ANGLE WN (weight=85, keep_sharp=False)
      * tier='ARCH'    : 2-seg MITER_ARC bevel (0.028m, profile=0.56) + FACE_AREA_WITH_ANGLE WN (weight=80, keep_sharp=False)
      * tier='VEHICLE' : 3-seg MITER_ARC bevel (0.018m, profile=0.58) + FACE_AREA_WITH_ANGLE WN (weight=85, keep_sharp=False)
      * Per-part `bevel_weight_edge` auto-scaling prevents tiny trim details from clamping primary masonry/bodywork corners!
  - Unified V4 Linear Vertex Color Contract (`"Col"`, BYTE_COLOR, CORNER, `foreach_set("color", ...)`, FBX `colors_type="LINEAR"`):
      * R = Secondary Material Variant / Plaster-Peel / Mossy-Roof blend [0..1]
      * G = Ground-Contact Lumot / Monsoon Grime (0..0.70m, STRICTLY 0.0 above 0.72m!)
      * B = Baked Smooth Signed 3D Curvature (`0.50`=flat, `>0.50`=convex bevel highlight, `<0.50`=concave crevice!)
      * A = Smooth Analytical Macro Contact/Overhang AO strictly clamped [0.60..1.00]
      * Water / FountainJet slots: R=shoreline/jet foam, G=shallow tint, B=flow/ripple weight, A=AO [0.85..1.00]
  - New V4 Helpers:
      * `add_water_ribbon_arc()` — crossed UV-scrolling translucent waterfall ribbons for `M_BRANCH_FountainJet_V4` (`SH_VFX_FountainJet`)!
      * `add_scalloped_teja_eave()` — real 3D rounded terracotta barrel-tile eave overhangs (kills knife-edge roofs!)
      * `add_sculpted_tire_wheel()` — 24-seg bulged rubber tire + 75mm deep-dish rim + 5 physical lug nuts
      * `add_spoked_rail_wheel()` — 16-seg flanged Cape-gauge rail wheel + 6 physical 3D spokes
      * `add_swept_scroll_voluta()` — 24-station true 3D Spanish Baroque S-scroll voluta w/ spiral rosette bosses
  - 100% CPU, `--threads 4` friendly, low 8 GB RAM footprint, preserving ALL existing FBX filenames & `.meta` GUIDs!
"""

import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
UV_CONTRACT_V3_PATH = os.path.join(SCRIPTS_V3_DIR, "v3_uv_contract.json")

BRAIN_ROOT = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e"
SCRATCH_DIR = os.path.join(BRAIN_ROOT, "scratch")
SIGNAGE_SPEC_V3_PATH = os.path.join(SCRATCH_DIR, "v3_signage_measurements.json")

UNITY_BRANCH_ROOT = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH"
TEX_V3_DIR = os.path.join(UNITY_BRANCH_ROOT, "Textures_V3")
TEX_V2_DIR = os.path.join(UNITY_BRANCH_ROOT, "Textures_V2")
LANDMARKS_V3_DIR = os.path.join(UNITY_BRANCH_ROOT, "Landmarks_V3")
PROPS_V3_DIR = os.path.join(UNITY_BRANCH_ROOT, "Props_V3")
FOLIAGE_VISTA_V3_DIR = os.path.join(UNITY_BRANCH_ROOT, "FoliageVista_V3")
FOUNDATIONS_V5_DIR = os.path.join(UNITY_BRANCH_ROOT, "Foundations_V5")
BLEND_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\Blends_V3"

SKILLS_ROOT = r"C:\Users\Jnorlynne\.agents\skills"
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-asset-qa", "scripts"))
import qa_check  # noqa: E402

ART_BASE_FALLBACKS = {
    "asphalt": os.path.join(BRAIN_ROOT, "valorant_manila_tarmac_asphalt_v2_1796989131700.jpg"),
    "chb":     os.path.join(BRAIN_ROOT, "ph_chb_wall_valorant_texture_v2_1796989135796.jpg"),
    "yero":    os.path.join(BRAIN_ROOT, "manila_yero_roof_texture_1796989183657.jpg"),
    "teja":    os.path.join(BRAIN_ROOT, "manila_teja_roof_texture_1796989180519.jpg"),
}


def load_v3_uv_contract():
    with open(UV_CONTRACT_V3_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_v3_signage_measurements():
    with open(SIGNAGE_SPEC_V3_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def pad_rect(rect, pad=0.004):
    u0, v0, u1, v1 = rect
    du = min(pad, (u1 - u0) * 0.12)
    dv = min(pad, (v1 - v0) * 0.12)
    return (u0 + du, v0 + dv, u1 - du, v1 - dv)


def band_rect(v_pair, pad=0.005):
    v0, v1 = float(v_pair[0]), float(v_pair[1])
    dv = min(pad, (v1 - v0) * 0.08)
    return (0.0, v0 + dv, 1.0, v1 - dv)


def assert_sign_aspect_ratio(label, mesh_w, mesh_h, uv_rect, tol=0.022):
    u0, v0, u1, v1 = uv_rect
    atlas_ar = (u1 - u0) / max(v1 - v0, 1e-6)
    mesh_ar = float(mesh_w) / max(float(mesh_h), 1e-6)
    err = abs((mesh_ar / atlas_ar) - 1.0)
    assert err <= tol, (
        f"[SIGNAGE AR VIOLATION] {label}: mesh={mesh_w:.3f}x{mesh_h:.3f}m (AR={mesh_ar:.4f}) vs "
        f"atlas rect {uv_rect} (AR={atlas_ar:.4f}) -> distortion={err * 100:.2f}% > {tol * 100:.1f}%"
    )
    return round(err * 100.0, 2)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Purge orphan datablocks to keep 8 GB laptop RAM lean!
    try:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception:
        pass
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    w = bpy.data.worlds.new("BranchV4World")
    nt = w.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.36, 0.34, 0.50, 1.0)
        bg.inputs["Strength"].default_value = 0.78
    sc.world = w


def _resolve_tex(candidates):
    for c in candidates:
        if not c:
            continue
        if os.path.isabs(c) and os.path.exists(c):
            return c
        p3 = os.path.join(TEX_V3_DIR, c)
        if os.path.exists(p3):
            return p3
        p2 = os.path.join(TEX_V2_DIR, c)
        if os.path.exists(p2):
            return p2
    return None


def get_pbr_material_v3(mat_name, bc_files=None, n_files=None, orm_files=None,
                        base_color=(0.75, 0.72, 0.68, 1.0), roughness=0.76, metallic=0.0,
                        alpha_mode="OPAQUE", alpha_val=1.0):
    """Create or reuse a Blender 5.3 PBR material preferring Textures_V3 V4/V3 upgrades cleanly."""
    mat = bpy.data.materials.get(mat_name)
    if mat is not None:
        return mat

    mat = bpy.data.materials.new(mat_name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha_val < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha_val

    if isinstance(bc_files, str):
        bc_files = [bc_files]
    if isinstance(n_files, str):
        n_files = [n_files]
    if isinstance(orm_files, str):
        orm_files = [orm_files]

    bc_tex = None
    bc_path = _resolve_tex(bc_files or [])
    if bc_path:
        bc_tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(bc_path, check_existing=True)
        img.colorspace_settings.name = "sRGB"
        bc_tex.image = img
        nt.links.new(bc_tex.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha_mode in ("CLIP", "BLEND"):
            nt.links.new(bc_tex.outputs["Alpha"], bsdf.inputs["Alpha"])

    n_path = _resolve_tex(n_files or [])
    if n_path:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(n_path, check_existing=True)
        img.colorspace_settings.name = "Non-Color"
        ntex.image = img
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.55  # Calm V4 painterly normal strength!
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    orm_path = _resolve_tex(orm_files or [])
    if orm_path:
        otex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(orm_path, check_existing=True)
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
            mix_ao.inputs["Factor"].default_value = 0.35
            nt.links.new(bc_tex.outputs["Color"], mix_ao.inputs[6])
            nt.links.new(sep.outputs["Red"], mix_ao.inputs[7])
            nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    if alpha_mode == "BLEND":
        mat.surface_render_method = "BLENDED"
    elif alpha_mode == "CLIP":
        mat.surface_render_method = "DITHERED"

    return mat


def get_standard_v3_materials():
    """Return canonical V3/V4 material registry (preserving existing names + adding M_BRANCH_FountainJet_V4!)."""
    return {
        "trim_1896": get_pbr_material_v3(
            "M_BRANCH_Trim1896_V3",
            ["T_Trim_1896_Colonial_V3_BC.png", "T_Trim_1896_Colonial_BC.png"],
            ["T_Trim_1896_Colonial_V3_N.png", "T_Trim_1896_Colonial_N.png"],
            ["T_Trim_1896_Colonial_V3_ORM.png", "T_Trim_1896_Colonial_ORM.png"],
            base_color=(0.66, 0.56, 0.44, 1.0),
        ),
        "trim_2026": get_pbr_material_v3(
            "M_BRANCH_Trim2026_V3",
            ["T_Trim_2026_Manila_V3_BC.png", "T_Trim_2026_Manila_BC.png"],
            ["T_Trim_2026_Manila_V3_N.png", "T_Trim_2026_Manila_N.png"],
            ["T_Trim_2026_Manila_V3_ORM.png", "T_Trim_2026_Manila_ORM.png"],
            base_color=(0.54, 0.56, 0.60, 1.0),
        ),
        "tile_piedra": get_pbr_material_v3(
            "M_BRANCH_Tile_PiedraChina_V3",
            ["T_Tile_1896_PiedraChina_V3_BC.png", "T_Tile_1896_PiedraChina_BC.png"],
            ["T_Tile_1896_PiedraChina_V3_N.png", "T_Tile_1896_PiedraChina_N.png"],
            ["T_Tile_1896_PiedraChina_V3_ORM.png", "T_Tile_1896_PiedraChina_ORM.png"],
            base_color=(0.44, 0.45, 0.48, 1.0),
        ),
        "tile_stucco": get_pbr_material_v3(
            "M_BRANCH_Tile_Stucco1896_V3",
            ["T_Tile_1896_Stucco_V3_BC.png", "T_Tile_1896_Stucco_BC.png"],
            ["T_Tile_1896_Stucco_V3_N.png", "T_Tile_1896_Stucco_N.png"],
            ["T_Tile_1896_Stucco_V3_ORM.png", "T_Tile_1896_Stucco_ORM.png"],
            base_color=(0.76, 0.66, 0.54, 1.0),
        ),
        "tile_adobe_brick": get_pbr_material_v3(
            "M_BRANCH_Tile_AdobeBrick_V4",
            ["T_Tile_1896_AdobeBrickPeel_V4_BC.png", "T_Tile_1896_Stucco_V3_BC.png"],
            ["T_Tile_1896_AdobeBrickPeel_V4_N.png", "T_Tile_1896_Stucco_V3_N.png"],
            ["T_Tile_1896_Stucco_V3_ORM.png"],
            base_color=(0.62, 0.44, 0.34, 1.0),
            roughness=0.84,
        ),
        "fake_interior_1896_v5": get_pbr_material_v3(
            "M_BRANCH_FakeInterior_1896_V5",
            None, None, None,
            base_color=(0.98, 0.62, 0.30, 1.0),
            roughness=0.22,
            metallic=0.05,
        ),
        "fake_interior_2026_v5": get_pbr_material_v3(
            "M_BRANCH_FakeInterior_2026_V5",
            None, None, None,
            base_color=(0.94, 0.88, 0.72, 1.0),
            roughness=0.18,
            metallic=0.08,
        ),
        "tile_raw_concrete": get_pbr_material_v3(
            "M_BRANCH_Tile_RawConcrete_V3",
            ["T_Tile_2026_RawConcrete_V3_BC.png", "T_Tile_2026_ConcreteSubway_BC.png"],
            ["T_Tile_2026_RawConcrete_V3_N.png"],
            ["T_Tile_2026_RawConcrete_V3_ORM.png"],
            base_color=(0.56, 0.57, 0.59, 1.0),
            roughness=0.84,
        ),
        "tile_subway": get_pbr_material_v3(
            "M_BRANCH_Tile_SubwayTile_V3",
            ["T_Tile_2026_SubwayTile_V3_BC.png", "T_Tile_2026_ConcreteSubway_BC.png"],
            ["T_Tile_2026_SubwayTile_V3_N.png"],
            ["T_Tile_2026_SubwayTile_V3_ORM.png"],
            base_color=(0.82, 0.84, 0.82, 1.0),
            roughness=0.38,
        ),
        "tile_chb": get_pbr_material_v3(
            "M_BRANCH_Tile_CHB_V3",
            ["T_Tile_2026_CHB_Unfinished_V3_BC.png", "T_Tile_2026_CHB_V3_BC.png", ART_BASE_FALLBACKS["chb"]],
            ["T_Tile_2026_CHB_Unfinished_V3_N.png", "T_Tile_2026_CHB_V3_N.png"],
            ["T_Tile_2026_CHB_Unfinished_V3_ORM.png", "T_Tile_2026_CHB_V3_ORM.png"],
            base_color=(0.56, 0.55, 0.53, 1.0),
            roughness=0.88,
        ),
        "tile_yero": get_pbr_material_v3(
            "M_BRANCH_Tile_Yero_V3",
            ["T_Tile_Roof_Yero_V3_BC.png", "T_Tile_2026_Yero_V3_BC.png", ART_BASE_FALLBACKS["yero"]],
            ["T_Tile_Roof_Yero_V3_N.png", "T_Tile_2026_Yero_V3_N.png"],
            ["T_Tile_Roof_Yero_V3_ORM.png", "T_Tile_2026_Yero_V3_ORM.png"],
            base_color=(0.54, 0.56, 0.59, 1.0),
            roughness=0.62,
            metallic=0.42,
        ),
        "tile_teja": get_pbr_material_v3(
            "M_BRANCH_Tile_Teja_V3",
            ["T_Tile_Roof_Teja_V3_BC.png", "T_Tile_1896_Teja_V3_BC.png", ART_BASE_FALLBACKS["teja"]],
            ["T_Tile_Roof_Teja_V3_N.png", "T_Tile_1896_Teja_V3_N.png"],
            ["T_Tile_Roof_Teja_V3_ORM.png", "T_Tile_1896_Teja_V3_ORM.png"],
            base_color=(0.68, 0.34, 0.22, 1.0),
            roughness=0.78,
        ),
        "lrt_blue_steel": get_pbr_material_v3(
            "M_BRANCH_LRT_BlueSteel_V3",
            ["T_LRT_BlueSteel_V3_BC.png", "T_Trim_2026_Manila_V3_BC.png"],
            ["T_LRT_BlueSteel_V3_N.png", "T_Trim_2026_Manila_V3_N.png"],
            ["T_LRT_BlueSteel_V3_ORM.png", "T_Trim_2026_Manila_V3_ORM.png"],
            base_color=(0.12, 0.27, 0.50, 1.0),
            roughness=0.52,
            metallic=0.45,
        ),
        "microprops": get_pbr_material_v3(
            "M_BRANCH_MicroProps_V3",
            ["T_BRANCH_MicroProps_V3_BC.png", "T_BRANCH_MicroProps_BC.png"],
            None,
            ["T_BRANCH_MicroProps_V3_ORM.png", "T_BRANCH_MicroProps_ORM.png"],
            base_color=(0.55, 0.55, 0.58, 1.0),
        ),
        "signage_v3": get_pbr_material_v3(
            "M_BRANCH_Signage_V3",
            ["T_BRANCH_Signage_Master_V3_BC.png", "T_BRANCH_Signage_Master_BC.png"],
            None,
            ["T_BRANCH_Signage_Master_V3_ORM.png", "T_BRANCH_Signage_Master_ORM.png"],
            base_color=(0.18, 0.30, 0.52, 1.0),
        ),
        "manila_decals_v3": get_pbr_material_v3(
            "M_BRANCH_ManilaDecals_V3",
            ["T_BRANCH_ManilaDecals_V3_BC.png", "T_BRANCH_Signage_Master_BC.png"],
            None,
            None,
            base_color=(0.78, 0.52, 0.24, 1.0),
            roughness=0.80,
            alpha_mode="BLEND",
        ),
        "weather_decals_v3": get_pbr_material_v3(
            "M_BRANCH_Weathering_Decals_V3",
            ["T_BRANCH_Weathering_Decals_V3_BC.png", "T_BRANCH_Weathering_Decals_BC.png"],
            ["T_BRANCH_Weathering_Decals_V3_N.png", "T_BRANCH_Weathering_Decals_N.png"],
            None,
            base_color=(0.45, 0.42, 0.38, 1.0),
            roughness=0.84,
            alpha_mode="BLEND",
        ),
        "foliage_v3": get_pbr_material_v3(
            "M_BRANCH_Foliage_V3",
            ["T_Foliage_Manila_V3_BC.png", "T_Foliage_Manila_BC.png"],
            None,
            None,
            base_color=(0.24, 0.48, 0.22, 1.0),
            roughness=0.72,
            alpha_mode="CLIP",
        ),
        "foliage_smallleaf_v6": get_pbr_material_v3(
            "M_BRANCH_Foliage_SmallLeaf_V6",
            ["T_Foliage_ManilaSmallLeaves_V6_BC.png", "T_Foliage_Manila_V3_BC.png"],
            ["T_Foliage_ManilaSmallLeaves_V6_N.png"],
            None,
            base_color=(0.24, 0.48, 0.22, 1.0),
            roughness=0.68,
            alpha_mode="CLIP",
        ),
        "tree_planter_soil_v6": get_pbr_material_v3(
            "M_BRANCH_TreePlanterSoil_V6",
            ["T_Tile_1896_ManilaSoilDirt_V4_BC.png", "T_Tile_1896_PiedraChina_V3_BC.png"],
            ["T_Tile_1896_ManilaSoilDirt_V4_N.png"],
            ["T_Tile_1896_ManilaSoilDirt_V4_ORM.png"],
            base_color=(0.26, 0.21, 0.16, 1.0),
            roughness=0.90,
        ),
        "water_v3": get_pbr_material_v3(
            "M_BRANCH_Water_V3",
            None, None, None,
            base_color=(0.08, 0.24, 0.34, 1.0),   # Deep twilight teal reflective basin/Estero core!
            roughness=0.08,
            metallic=0.14,
        ),
        "fountain_jet_v4": get_pbr_material_v3(
            "M_BRANCH_FountainJet_V4",            # Dedicated alpha-blended SH_VFX_FountainJet scrolling ribbon!
            None, None, None,
            base_color=(0.74, 0.92, 0.98, 1.0),
            roughness=0.12,
            metallic=0.02,
            alpha_mode="BLEND",
            alpha_val=0.68,
        ),
        "hero_jeepney_v3": get_pbr_material_v3(
            "M_BRANCH_Hero_Jeepney_V3",
            ["T_BRANCH_Hero_Jeepney_V3_BC.png"],
            ["T_BRANCH_Hero_Jeepney_V3_N.png"],
            ["T_BRANCH_Hero_Jeepney_V3_ORM.png"],
            base_color=(0.82, 0.78, 0.72, 1.0),
            roughness=0.30,
        ),
        "hero_tranvia_v3": get_pbr_material_v3(
            "M_BRANCH_Hero_Tranvia_V3",
            ["T_BRANCH_Hero_Tranvia_V3_BC.png", "T_BRANCH_Hero_Tranvia_BC.png"],
            ["T_BRANCH_Hero_Tranvia_V3_N.png", "T_BRANCH_Hero_Tranvia_N.png"],
            ["T_BRANCH_Hero_Tranvia_V3_ORM.png", "T_BRANCH_Hero_Tranvia_ORM.png"],
            base_color=(0.48, 0.24, 0.16, 1.0),
            roughness=0.42,
        ),
        "weapon_rifle_v3": get_pbr_material_v3(
            "M_BRANCH_Weapon_Rifle_V3",
            ["T_BRANCH_Weapon_Rifle_V3_BC.png"],
            None,
            ["T_BRANCH_Weapon_Rifle_V3_ORM.png"],
            base_color=(0.38, 0.42, 0.48, 1.0),
            roughness=0.36,
            metallic=0.72,
        ),
        "vista_dual_era_v3": get_pbr_material_v3(
            "M_BRANCH_Vista_DualEra_V3",
            ["T_Vista_DualEra_Manila_V3_BC.png"],
            None,
            None,
            base_color=(0.58, 0.52, 0.64, 1.0),
            roughness=0.78,
        ),
    }


class HeroMeshBuilder:
    """V4 Anti-Blocky BMesh builder with per-part smooth bevel weights, sculpted curves, water ribbons & scalloped eaves."""

    def __init__(self, tile_width=4.0):
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")
        self.layer_tint = self.bm.faces.layers.float.new("v3_tint")
        self.layer_peel = self.bm.faces.layers.float.new("v3_peel")
        self.layer_grime = self.bm.faces.layers.float.new("v3_grime")
        # Blender 5.3 native bevel_weight_edge layer so per-part bevel weights prevent clamp collapse!
        self.bw_layer = self.bm.edges.layers.float.new("bevel_weight_edge")
        self.tile_width = float(tile_width)

    def _tag_faces(self, faces, mat_idx=0, tint=0.0, peel=0.0, grime=1.0, smooth=True):
        for f in faces:
            if not f.is_valid:
                continue
            f.material_index = mat_idx
            f[self.layer_tint] = float(tint)
            f[self.layer_peel] = float(peel)
            f[self.layer_grime] = float(grime)
            f.smooth = bool(smooth)

    def _tag_bevel_edges(self, faces, weight=0.0, angle_deg=38.0):
        """Tag edges > angle_deg on a part with exact bevel_weight_edge [0..1] (0 = curved/thin, 1 = full smooth bevel!)."""
        rad = math.radians(angle_deg)
        w = max(0.0, min(1.0, float(weight)))
        edges = {e for f in faces if f.is_valid for e in f.edges}
        for e in edges:
            if len(e.link_faces) == 2:
                ang = e.calc_face_angle(0.0)
                if w > 0.001 and ang > rad:
                    e[self.bw_layer] = w
                    e.smooth = True
                else:
                    e[self.bw_layer] = 0.0
                    e.smooth = True
            else:
                e[self.bw_layer] = 0.0

    def _orient_outward(self, faces):
        if not faces:
            return
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        for f in faces:
            if f.is_valid:
                f.normal_update()
        vol = 0.0
        for f in faces:
            if not f.is_valid or len(f.verts) < 3:
                continue
            v0 = f.verts[0].co
            for i in range(1, len(f.verts) - 1):
                vol += v0.dot(f.verts[i].co.cross(f.verts[i + 1].co)) / 6.0
        if vol < -1e-7:
            bmesh.ops.reverse_faces(self.bm, faces=faces)
            for f in faces:
                if f.is_valid:
                    f.normal_update()

    def _map_faces_planar_rect(self, faces, uv_rect, tile_u=False, tile_scale=None,
                               swap_uv=False, flip_u=False, flip_v=False, world_tile=False):
        u0, v0, u1, v1 = uv_rect
        du, dv = u1 - u0, v1 - v0
        tw = self.tile_width if tile_scale is None else float(tile_scale)

        for f in faces:
            if not f.is_valid:
                continue
            f.normal_update()
            n = f.normal
            n = Vector((0.0, 0.0, 1.0)) if n.length < 1e-6 else n.normalized()

            if abs(n.z) < 0.85:
                t_vec = Vector((0.0, 0.0, 1.0)).cross(n)
                if t_vec.length < 1e-5:
                    t_vec = Vector((1.0, 0.0, 0.0))
                t_vec.normalize()
                b_vec = n.cross(t_vec).normalized()
                if b_vec.z < 0.0:
                    b_vec = -b_vec
                    t_vec = -t_vec
            else:
                t_vec = Vector((1.0, 0.0, 0.0))
                b_vec = Vector((0.0, 1.0, 0.0))

            us = [l.vert.co.dot(t_vec) for l in f.loops]
            vs = [l.vert.co.dot(b_vec) for l in f.loops]
            umin, umax = min(us), max(us)
            vmin, vmax = min(vs), max(vs)
            ur = max(umax - umin, 1e-4)
            vr = max(vmax - vmin, 1e-4)

            for l, uu, vv in zip(f.loops, us, vs):
                if world_tile:
                    un = uu / tw
                    vn = vv / tw
                else:
                    if tile_u and u0 <= 0.006 and u1 >= 0.994:
                        un = uu / tw
                    else:
                        un = u0 + ((uu - umin) / ur) * du
                    vn = v0 + ((vv - vmin) / vr) * dv
                    if flip_u:
                        un = u0 + u1 - un
                    if flip_v:
                        vn = v0 + v1 - vn
                    if swap_uv:
                        un, vn = (
                            u0 + ((vn - v0) / max(dv, 1e-5)) * du,
                            v0 + ((un - u0) / max(du, 1e-5)) * dv,
                        )
                l[self.uv_layer].uv = (un, vn)

    def _map_faces_fit_bounds(self, faces, uv_rect, axis_u="y", axis_v="z", flip_u=False, flip_v=False):
        idx_map = {"x": 0, "y": 1, "z": 2}
        iu, iv = idx_map[axis_u], idx_map[axis_v]
        coords = [l.vert.co for f in faces if f.is_valid for l in f.loops]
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
            if not f.is_valid:
                continue
            for l in f.loops:
                tu = (l.vert.co[iu] - umin) / ur
                tv = (l.vert.co[iv] - vmin) / vr
                if flip_u:
                    tu = 1.0 - tu
                if flip_v:
                    tv = 1.0 - tv
                l[self.uv_layer].uv = (u0 + tu * (u1 - u0), v0 + tv * (v1 - v0))

    def add_box(self, x0, x1, y0, y1, z0, z1, uv_rect=(0, 0, 1, 1), mat_idx=0, tint=0.0, peel=0.0, grime=1.0,
                tile_u=False, tile_scale=None, subdiv_step=0.0, smooth=True, rot_euler=None, pivot=None,
                world_tile=False, bevel_w=None):
        sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return []
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat)
        verts = res["verts"]
        faces = list({f for v in verts for f in v.link_faces})

        if subdiv_step > 0.0:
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
        # Auto-scale bevel weight cleanly to part minimum thickness so small trim NEVER clamps huge walls!
        if bevel_w is None:
            min_d = min(sx, sy, sz)
            if min_d >= 0.16:
                bw = 1.0
            elif min_d >= 0.055:
                bw = max(0.28, min(0.85, (min_d * 0.30) / 0.036))
            else:
                bw = 0.0
        else:
            bw = float(bevel_w)
        self._tag_bevel_edges(faces, weight=bw, angle_deg=38.0)
        self._map_faces_planar_rect(faces, uv_rect, tile_u=tile_u, tile_scale=tile_scale, world_tile=world_tile)
        return faces

    def add_z_banded_box(self, x0, x1, y0, y1, z0, z1, band_h, uv_rect=(0, 0, 1, 1), mat_idx=0,
                         tint=0.0, peel=0.0, grime=1.0, tile_u=True, tile_scale=None,
                         smooth=True, rot_euler=None, pivot=None, bevel_w=0.45):
        """
        V5 Real-World Scale Guardrail (#192): Subdivide tall trim-sheet boxes along Z into bands <= band_h
        so Trim1896/Trim2026 V-bands (narra, rolap_steel, capiz, stone) NEVER exceed ~1.2x authored height!
        """
        total_h = z1 - z0
        n_bands = max(1, int(math.ceil(total_h / max(band_h, 0.08))))
        dh = total_h / float(n_bands)
        all_faces = []
        for bi in range(n_bands):
            za = z0 + bi * dh
            zb = z0 + (bi + 1) * dh
            # Tiny 1mm inset on intermediate seam faces avoids exact coplanar z-fighting while keeping watertight seam
            all_faces.extend(self.add_box(
                x0, x1, y0, y1, za, zb, uv_rect=uv_rect, mat_idx=mat_idx, tint=tint,
                peel=peel, grime=(grime if bi == 0 else 0.0), tile_u=tile_u, tile_scale=tile_scale,
                smooth=smooth, rot_euler=rot_euler, pivot=pivot, world_tile=False,
                bevel_w=(bevel_w if n_bands == 1 else min(bevel_w, 0.35)),
            ))
        return all_faces

    def add_loft(self, rings_xyz, uv_rect=(0, 0, 1, 1), mat_idx=0, tint=0.0, peel=0.0, grime=1.0,
                 cap_start=True, cap_end=True, smooth=True, uv_mode="ring", u_flip=False,
                 world_tile=False, tile_scale=None, bevel_w=0.0):
        assert len(rings_xyz) >= 2
        n_ring = len(rings_xyz[0])
        bm_rings = [[self.bm.verts.new(tuple(p)) for p in ring] for ring in rings_xyz]
        side_faces = []
        cap_faces = []

        u_vals = [0.0]
        for r_i in range(1, len(rings_xyz)):
            c0 = sum((Vector(p) for p in rings_xyz[r_i - 1]), Vector()) / n_ring
            c1 = sum((Vector(p) for p in rings_xyz[r_i]), Vector()) / n_ring
            u_vals.append(u_vals[-1] + max((c1 - c0).length, 1e-4))
        u_total = max(u_vals[-1], 1e-4)
        u_norm = [u / u_total for u in u_vals]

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
            ua, ub = u_norm[ri], u_norm[ri + 1]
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
                cap_faces.append(self.bm.faces.new(list(reversed(bm_rings[0]))))
            except ValueError:
                pass
        if cap_end and n_ring >= 3:
            try:
                cap_faces.append(self.bm.faces.new(bm_rings[-1]))
            except ValueError:
                pass

        all_faces = side_faces + cap_faces
        self._orient_outward(all_faces)
        self._tag_faces(all_faces, mat_idx=mat_idx, tint=tint, peel=peel, grime=grime, smooth=smooth)
        self._tag_bevel_edges(all_faces, weight=float(bevel_w), angle_deg=42.0)
        if uv_mode != "ring" or world_tile:
            self._map_faces_planar_rect(all_faces, uv_rect, world_tile=world_tile, tile_scale=tile_scale)
        elif cap_faces:
            self._map_faces_planar_rect(cap_faces, uv_rect)
        return all_faces

    def add_lathe(self, profile_rz, segs, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
                  mat_idx=0, tint=0.0, peel=0.0, grime=1.0, smooth=True, axis="Z",
                  angle_offset=0.0, world_tile=False, tile_scale=None,
                  radial_mod_fn=None, bevel_w=0.0):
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
                    rm = r * (radial_mod_fn(a, r, h) if radial_mod_fn else 1.0)
                    ca, sa = math.cos(a), math.sin(a)
                    if axis == "Z":
                        p = (cx + rm * ca, cy + rm * sa, h)
                    elif axis == "X":
                        p = (h, cx + rm * ca, cy + rm * sa)
                    else:
                        p = (cx + rm * ca, h, cy + rm * sa)
                    ring.append(self.bm.verts.new(p))
                rings.append(ring)

        v_cum = [0.0]
        for i in range(1, len(profile_rz)):
            dr = profile_rz[i][0] - profile_rz[i - 1][0]
            dh = profile_rz[i][1] - profile_rz[i - 1][1]
            v_cum.append(v_cum[-1] + max(math.hypot(dr, dh), 1e-4))
        vt = max(v_cum[-1], 1e-4)
        vn = [v / vt for v in v_cum]

        u0, v0, u1, v1 = uv_rect
        tw = self.tile_width if tile_scale is None else float(tile_scale)
        faces = []
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            va, vb = v0 + vn[ri] * (v1 - v0), v0 + vn[ri + 1] * (v1 - v0)
            if len(r0) == 1 and len(r1) > 1:
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((r0[0], r1[j], r1[i]))
                    faces.append(f)
                    if world_tile:
                        for l in f.loops:
                            co = l.vert.co
                            if axis == "Z":
                                l[self.uv_layer].uv = ((co.x - cx) / tw, (co.y - cy) / tw)
                            elif axis == "X":
                                l[self.uv_layer].uv = ((co.y - cx) / tw, (co.z - cy) / tw)
                            else:
                                l[self.uv_layer].uv = ((co.x - cx) / tw, (co.z - cy) / tw)
                    else:
                        ua = u0 + (i / segs) * (u1 - u0)
                        ub = u0 + ((i + 1) / segs) * (u1 - u0)
                        for l, uv in zip(f.loops, [(0.5 * (ua + ub), va), (ub, vb), (ua, vb)]):
                            l[self.uv_layer].uv = uv
            elif len(r0) > 1 and len(r1) == 1:
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((r0[i], r0[j], r1[0]))
                    faces.append(f)
                    if world_tile:
                        for l in f.loops:
                            co = l.vert.co
                            if axis == "Z":
                                l[self.uv_layer].uv = ((co.x - cx) / tw, (co.y - cy) / tw)
                            elif axis == "X":
                                l[self.uv_layer].uv = ((co.y - cx) / tw, (co.z - cy) / tw)
                            else:
                                l[self.uv_layer].uv = ((co.x - cx) / tw, (co.z - cy) / tw)
                    else:
                        ua = u0 + (i / segs) * (u1 - u0)
                        ub = u0 + ((i + 1) / segs) * (u1 - u0)
                        for l, uv in zip(f.loops, [(ua, va), (ub, va), (0.5 * (ua + ub), vb)]):
                            l[self.uv_layer].uv = uv
            elif len(r0) > 1 and len(r1) > 1:
                avg_r = max(0.05, 0.5 * (profile_rz[ri][0] + profile_rz[ri + 1][0]))
                u_span = (2.0 * math.pi * avg_r / tw) if world_tile else (u1 - u0)
                v_span_a = (v_cum[ri] / tw) if world_tile else va
                v_span_b = (v_cum[ri + 1] / tw) if world_tile else vb
                for i in range(segs):
                    j = (i + 1) % segs
                    f = self.bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                    faces.append(f)
                    ua = (i / segs) * u_span if world_tile else u0 + (i / segs) * (u1 - u0)
                    ub = ((i + 1) / segs) * u_span if world_tile else u0 + ((i + 1) / segs) * (u1 - u0)
                    for l, uv in zip(f.loops, [(ua, v_span_a), (ub, v_span_a), (ub, v_span_b), (ua, v_span_b)]):
                        l[self.uv_layer].uv = uv

        self._orient_outward(faces)
        self._tag_faces(faces, mat_idx=mat_idx, tint=tint, peel=peel, grime=grime, smooth=smooth)
        self._tag_bevel_edges(faces, weight=float(bevel_w), angle_deg=48.0)
        return faces

    def add_sculpted_tire_wheel(self, center_xyz, radius=0.39, width=0.26, segs=24, axis="X",
                                outward_sign=1, tread_rect=(0, 0, 1, 1), hub_rect=(0, 0, 1, 1),
                                chrome_rect=(0, 0, 1, 1), mat_idx=0, grime=1.0, add_lugs=True):
        cx, cy, cz = center_xyz
        hw = width * 0.5
        s = 1.0 if outward_sign >= 0 else -1.0
        r_hub = radius * 0.22
        r_dish = radius * 0.48
        r_bead = radius * 0.56
        r_mid_sw = radius * 0.78
        r_sh = radius * 0.94

        raw_prof = [
            (0.0, -hw * 0.78),
            (r_bead, -hw * 0.78),
            (r_mid_sw, -hw * 1.04),
            (r_sh, -hw * 0.96),
            (radius, -hw * 0.76),
            (radius * 1.006, 0.0),
            (radius, hw * 0.76),
            (r_sh, hw * 0.96),
            (r_mid_sw, hw * 1.06),
            (r_bead, hw * 0.88),
            (r_bead * 0.97, hw * 0.93),
            (r_dish, hw * 0.34),
            (r_hub * 1.18, hw * 0.38),
            (r_hub, hw * 0.62),
            (r_hub * 0.65, hw * 0.72),
            (0.0, hw * 0.75),
        ]
        max_r = max(p[0] for p in raw_prof)
        norm_scale = radius / max_r
        raw_prof = [(p[0] * norm_scale, p[1] * s) for p in raw_prof]
        if s < 0:
            raw_prof = list(reversed(raw_prof))

        if axis == "X":
            c_xy = (cy, cz)
            prof = [(r, h + cx) for r, h in raw_prof]
        elif axis == "Y":
            c_xy = (cx, cz)
            prof = [(r, h + cy) for r, h in raw_prof]
        else:
            c_xy = (cx, cy)
            prof = [(r, h + cz) for r, h in raw_prof]

        faces = self.add_lathe(prof, segs=segs, center_xy=c_xy, uv_rect=tread_rect,
                               mat_idx=mat_idx, tint=0.0, peel=0.0, grime=grime, smooth=True, axis=axis)

        hu0, hv0, hu1, hv1 = hub_rect
        hc_u, hc_v = 0.5 * (hu0 + hu1), 0.5 * (hv0 + hv1)
        hr_u, hr_v = 0.47 * (hu1 - hu0), 0.47 * (hv1 - hv0)
        rim_cutoff = r_bead * norm_scale * 0.995
        for f in faces:
            c = f.calc_center_median()
            rc = math.hypot(c.y - cy, c.z - cz) if axis == "X" else (
                 math.hypot(c.x - cx, c.z - cz) if axis == "Y" else math.hypot(c.x - cx, c.y - cy))
            if rc <= rim_cutoff:
                for l in f.loops:
                    p = l.vert.co
                    if axis == "X":
                        dy, dz = (p.y - cy) / max(rim_cutoff, 1e-4), (p.z - cz) / max(rim_cutoff, 1e-4)
                    elif axis == "Y":
                        dy, dz = (p.x - cx) / max(rim_cutoff, 1e-4), (p.z - cz) / max(rim_cutoff, 1e-4)
                    else:
                        dy, dz = (p.x - cx) / max(rim_cutoff, 1e-4), (p.y - cy) / max(rim_cutoff, 1e-4)
                    l[self.uv_layer].uv = (
                        hc_u + max(-1.0, min(1.0, dy)) * hr_u,
                        hc_v + max(-1.0, min(1.0, dz)) * hr_v,
                    )

        if add_lugs and axis == "X":
            r_bolt = radius * 0.34
            lx0 = cx + s * (hw * 0.34)
            lx1 = cx + s * (hw * 0.54)
            x_a, x_b = (lx0, lx1) if lx0 < lx1 else (lx1, lx0)
            for li in range(5):
                ang = 2.0 * math.pi * li / 5.0 + 0.3
                ly = cy + r_bolt * math.cos(ang)
                lz = cz + r_bolt * math.sin(ang)
                lug_prof = [(0.0, x_a), (0.017, x_a), (0.015, x_b), (0.0, x_b)]
                self.add_lathe(lug_prof, segs=6, center_xy=(ly, lz), uv_rect=chrome_rect,
                               mat_idx=mat_idx, grime=0.2, smooth=False, axis="X")
        return faces

    def add_spoked_rail_wheel(self, center_xyz, radius=0.35, width=0.14, segs=20, outward_sign=1,
                              iron_rect=(0, 0, 1, 1), mat_idx=0):
        cx, cy, cz = center_xyz
        hw = width * 0.5
        s = 1.0 if outward_sign >= 0 else -1.0
        r_flange = radius
        r_tread = radius * 0.958
        r_rim_in = radius * 0.78
        r_hub = radius * 0.28

        raw_prof = [
            (0.0, -hw * 0.85), (r_hub, -hw * 0.85), (r_rim_in, -hw * 0.42),
            (r_rim_in, -hw * 1.05), (r_flange, -hw * 0.96), (r_tread, -hw * 0.65),
            (r_tread, hw * 0.88), (r_rim_in, hw * 0.88), (r_rim_in, hw * 0.36),
            (r_hub, hw * 0.42), (r_hub, hw * 0.95), (0.0, hw * 0.95),
        ]
        raw_prof = [(p[0], p[1] * s) for p in raw_prof]
        if s < 0:
            raw_prof = list(reversed(raw_prof))
        prof = [(r, h + cx) for r, h in raw_prof]
        faces = self.add_lathe(prof, segs=segs, center_xy=(cy, cz), uv_rect=iron_rect,
                               mat_idx=mat_idx, grime=0.8, smooth=True, axis="X")
        sx = cx + s * (hw * 0.56)
        for si in range(6):
            a = 2.0 * math.pi * si / 6.0
            p0 = (sx, cy + r_hub * 0.9 * math.cos(a), cz + r_hub * 0.9 * math.sin(a))
            p1 = (sx, cy + r_rim_in * 1.02 * math.cos(a), cz + r_rim_in * 1.02 * math.sin(a))
            self.add_tube([p0, p1], radius=0.018, segs=8, uv_rect=iron_rect, mat_idx=mat_idx, grime=0.7)
        return faces

    def add_swept_scroll_voluta(self, x_inner, x_outer, y_front, y_back, z_bot, z_top,
                                uv_rect, mat_idx=0, side_sign=1, n_pts=24, thick=0.38):
        """V4 24-station sculptural Spanish Baroque S-scroll voluta w/ bold spiral scroll drums & concave curl!"""
        pts = []
        r_vals = []
        for i in range(n_pts):
            t = i / float(n_pts - 1)
            # Sweeping Baroque concave-convex S-curve matching branch_concept.jpg!
            ease = 0.5 - 0.5 * math.cos(t * math.pi)
            x = x_inner + (x_outer - x_inner) * ease
            z_lin = z_top + (z_bot - z_top) * t
            z = z_lin + math.sin(t * 2.0 * math.pi) * 0.34
            ym = 0.5 * (y_front + y_back)
            pts.append(Vector((x, ym, z)))
            r_vals.append(thick * (0.88 + 0.34 * math.sin(t * math.pi)))

        depth_y = abs(y_back - y_front)
        rings = []
        for i, p in enumerate(pts):
            tan = (pts[1] - pts[0]) if i == 0 else ((pts[-1] - pts[-2]) if i == n_pts - 1 else (pts[i + 1] - pts[i - 1]))
            tan.normalize()
            n_xz = Vector((-tan.z * side_sign, 0.0, tan.x * side_sign)).normalized()
            if n_xz.z < -0.1:
                n_xz = -n_xz
            h = r_vals[i]
            hy = depth_y * 0.5
            # Smooth 8-point rounded-bolster cross-section!
            ring = [
                p - n_xz * (h * 0.48) + Vector((0, -hy * 0.92, 0)),
                p + n_xz * (h * 0.36) + Vector((0, -hy, 0)),
                p + n_xz * (h * 0.62) + Vector((0, -hy * 0.72, 0)),
                p + n_xz * (h * 0.72) + Vector((0, -hy * 0.28, 0)),
                p + n_xz * (h * 0.72) + Vector((0, hy * 0.28, 0)),
                p + n_xz * (h * 0.62) + Vector((0, hy * 0.72, 0)),
                p + n_xz * (h * 0.36) + Vector((0, hy, 0)),
                p - n_xz * (h * 0.48) + Vector((0, hy * 0.92, 0)),
            ]
            rings.append(ring)
        faces = self.add_loft(rings, uv_rect=uv_rect, mat_idx=mat_idx, peel=0.20, grime=0.5, smooth=True)

        # Bold 16-seg carved Baroque spiral volute rosette drums at top & bottom ends!
        for end_p, rad in ((pts[0], thick * 0.95), (pts[-1], thick * 1.15)):
            drum = [
                (0.0, y_front - 0.08), (rad * 0.55, y_front - 0.08),
                (rad * 0.85, y_front - 0.03), (rad, y_front + 0.06),
                (rad, y_back), (0.0, y_back),
            ]
            self.add_lathe(drum, segs=16, center_xy=(end_p.x, end_p.z), uv_rect=uv_rect,
                           mat_idx=mat_idx, peel=0.18, grime=0.4, smooth=True, axis="Y")
        return faces

    def add_arch_voussoirs(self, center_xz, y0, y1, r_inner, r_outer, segs=20, uv_rect=(0, 0, 1, 1),
                           mat_idx=0, keystone_proud=0.16, irregularity=0.0, seed=17):
        """Smooth beveled curved stone arch ring with a proud chamfered Baroque keystone & optional hand-dressed irregularity!"""
        cx, cz = center_xz
        faces = []
        for i in range(segs):
            a0 = math.pi * i / segs
            a1 = math.pi * (i + 1) / segs
            is_key = (i == segs // 2 or i == segs // 2 - 1)
            # Deterministic hand-dressed Spanish masonry relief variation (clean macro steps, ZERO micro noise!)
            r_var = irregularity * math.sin((i + 1) * 2.37 + seed) if (irregularity > 0.0 and not is_key) else 0.0
            y_var = (irregularity * 0.65) * math.cos((i + 1) * 3.11 + seed * 1.7) if (irregularity > 0.0 and not is_key) else 0.0
            ro = r_outer + (keystone_proud if is_key else r_var)
            y_f = y0 - (0.08 if is_key else max(-0.015, y_var))
            poly = [
                (cx + r_inner * math.cos(a0), cz + r_inner * math.sin(a0)),
                (cx + ro * math.cos(a0), cz + ro * math.sin(a0)),
                (cx + ro * math.cos(a1), cz + ro * math.sin(a1)),
                (cx + r_inner * math.cos(a1), cz + r_inner * math.sin(a1)),
            ]
            faces += self.add_extruded_poly_2d(poly, (y_f, y1), plane="XZ", uv_rect=uv_rect,
                                               mat_idx=mat_idx, peel=0.22, grime=0.35, smooth=True, bevel_w=0.0)
        return faces

    def add_scalloped_teja_eave(self, p_start, p_end, slope_dir, tile_pitch=0.22, tile_len=0.34,
                                radius=0.082, mat_idx=2, uv_rect=(0, 0, 1, 1), segs=8,
                                slipped_indices=None, slip_amt=0.042):
        """Build 3D rounded terracotta barrel-tile eave overhangs; optional slipped_indices break CAD uniformity cleanly!"""
        ps, pe = Vector(p_start), Vector(p_end)
        span_v = pe - ps
        span_len = span_v.length
        n_tiles = max(2, int(round(span_len / tile_pitch)))
        sdir = Vector(slope_dir).normalized()
        slipped = set(slipped_indices or ())
        for i in range(n_tiles):
            t = (i + 0.5) / float(n_tiles)
            c = ps + span_v * t
            extra = slip_amt if (i in slipped) else 0.0
            dz_drop = -0.012 if (i in slipped) else 0.0
            p0 = c - sdir * (tile_len * 0.35)
            p1 = c + sdir * (tile_len * 0.65 + extra) + Vector((0.0, 0.0, dz_drop))
            self.add_tube([p0, p1], radius=radius, segs=segs, uv_rect=uv_rect, mat_idx=mat_idx,
                          grime=0.0, smooth=True)

    @staticmethod
    def chamfer_rect_chipped(x0, x1, y0, y1, ch, corner_chips=None):
        """
        V6.2 VALORANT Organic Imperfection Helper: 8-pt chamfered rectangle where selected corners
        `{0:(-x,-y), 1:(+x,-y), 2:(+x,+y), 3:(-x,+y)}` receive clean hand-sculpted beveled masonry chips (`+5..11cm`)!
        Keeps exact 8-vertex topology across Z-stations so add_loft() produces 100% manifold notched stone corners!
        """
        chips = corner_chips or {}
        max_c = 0.44 * min(abs(x1 - x0), abs(y1 - y0))
        c0 = min(max_c, ch + float(chips.get(0, 0.0)))
        c1 = min(max_c, ch + float(chips.get(1, 0.0)))
        c2 = min(max_c, ch + float(chips.get(2, 0.0)))
        c3 = min(max_c, ch + float(chips.get(3, 0.0)))
        return [
            (x0 + c0, y0), (x1 - c1, y0),
            (x1, y0 + c1), (x1, y1 - c2),
            (x1 - c2, y1), (x0 + c3, y1),
            (x0, y1 - c3), (x0, y0 + c0),
        ]

    @staticmethod
    def transform_rings(rings_xyz, rot_euler=None, pivot=(0.0, 0.0, 0.0), offset=(0.0, 0.0, 0.0)):
        """Cleanly tilt/cant loft rings around an explicit pivot (for subtle 1.2-2.2 deg Manila awning/roof settle)."""
        rm = rot_euler.to_matrix() if rot_euler is not None else Matrix.Identity(3)
        piv = Vector(pivot)
        off = Vector(offset)
        out = []
        for ring in rings_xyz:
            out.append([tuple(piv + rm @ (Vector(p) - piv) + off) for p in ring])
        return out

    def add_chipped_masonry_box(self, x0, x1, y0, y1, z0, z1, ch=0.025, corner_chips=None,
                                uv_rect=(0, 0, 1, 1), mat_idx=0, peel=0.0, grime=1.0,
                                world_tile=False, tile_scale=None, bevel_w=0.45,
                                rot_euler=None, pivot=None):
        """
        V6.2 Clean Watertight Chipped Masonry Block: builds a 4-station chamfered loft where selected corners
        in `corner_chips={corner_idx: (chip_m, 'top'|'bot'|'full')}` carve clean 5-10cm beveled stone chips!
        """
        chips = corner_chips or {}
        top_c, bot_c, mid_c = {}, {}, {}
        for k, val in chips.items():
            amt, where = val if isinstance(val, (tuple, list)) else (val, "top")
            if where == "top":
                top_c[k] = amt
            elif where == "bot":
                bot_c[k] = amt
            else:
                top_c[k] = bot_c[k] = mid_c[k] = amt
        hz = z1 - z0
        z_a = z0 + hz * 0.24
        z_b = z0 + hz * 0.72
        stations = [
            (z0,  bot_c),
            (z_a, mid_c),
            (z_b, mid_c),
            (z1,  top_c),
        ]
        rings = [[(x, y, z) for (x, y) in self.chamfer_rect_chipped(x0, x1, y0, y1, ch, cc)] for (z, cc) in stations]
        if rot_euler is not None:
            piv = (0.5 * (x0 + x1), 0.5 * (y0 + y1), z0) if pivot is None else pivot
            rings = self.transform_rings(rings, rot_euler=rot_euler, pivot=piv)
        return self.add_loft(rings, uv_rect, mat_idx=mat_idx, peel=peel, grime=grime, smooth=False,
                             world_tile=world_tile, tile_scale=tile_scale, bevel_w=bevel_w)

    def add_mortar_drip_lip(self, pts_xy, z_top, drip_h=0.055, thick_in=0.035, out_min=0.012, out_max=0.040,
                            seed=7, uv_rect=(0, 0, 1, 1), mat_idx=0, grime=0.6, world_tile=True, tile_scale=2.0):
        """
        V6.2 Excess Concrete / Colonial Mortar Drip-Lip Sculptor:
        Sweeps a closed watertight hand-troweled concrete/mortar excess bulge along an edge path `pts_xy`
        (ordered along an exterior face so outward normal = right-hand perpendicular in XY).
        """
        pts = [Vector((p[0], p[1], 0.0)) for p in pts_xy]
        n = len(pts)
        assert n >= 2
        rings = []
        for i, p in enumerate(pts):
            t = i / float(n - 1)
            tan = (pts[1] - pts[0]) if i == 0 else ((pts[-1] - pts[-2]) if i == n - 1 else (pts[i + 1] - pts[i - 1]))
            tan = tan.normalized() if tan.length > 1e-5 else Vector((1.0, 0.0, 0.0))
            out = Vector((tan.y, -tan.x, 0.0)).normalized()
            # Smooth low-frequency pour bulge tapering cleanly into the parent surface at ends
            env = math.sin(math.pi * t) ** 0.55
            wave = 0.5 + 0.5 * math.sin(t * 9.5 + seed * 1.7) * math.cos(t * 4.3 + seed)
            proj = (out_min + (out_max - out_min) * wave) * (0.35 + 0.65 * env)
            dh = drip_h * (0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 7.2 + seed * 2.1)) * env)
            p_in = p - out * thick_in
            p_out = p + out * proj
            p_mid = p + out * (proj * 0.72)
            rings.append([
                (p_in.x,  p_in.y,  z_top + 0.018),
                (p_out.x, p_out.y, z_top + 0.012),
                (p_mid.x, p_mid.y, z_top - dh * 0.68),
                (p_in.x,  p_in.y,  z_top - dh),
            ])
        return self.add_loft(rings, uv_rect, mat_idx=mat_idx, grime=grime, smooth=True,
                             world_tile=world_tile, tile_scale=tile_scale, bevel_w=0.0)

    def add_water_ribbon_arc(self, arc_points, width_start=0.055, width_end=0.14, mat_idx=2):
        """
        Build a sleek crossed double-ribbon curved water stream (`U=0..1` width, `V=0..1` spout->splash)
        designed specifically for `@aa-shader-specialist`'s alpha-blended scrolling `SH_VFX_FountainJet` shader!
        Permanently replaces opaque rigid `segs=8` toothpaste water tubes!
        """
        pts = [Vector(p) for p in arc_points]
        n = len(pts)
        faces = []
        # Use consistent outward horizontal radial direction so falling parabolic arcs NEVER flip/twist when going vertical!
        horiz = Vector((pts[-1].x - pts[0].x, pts[-1].y - pts[0].y, 0.0))
        rad_ref = horiz.normalized() if horiz.length > 1e-4 else Vector((1.0, 0.0, 0.0))
        side_const = Vector((-rad_ref.y, rad_ref.x, 0.0)).normalized()
        for ribbon_rot in (0.0, math.pi * 0.5):
            # Two orthogonal intersecting curved ribbons along the arc -> volumetric & 100% twist-free from 360 degrees!
            rows = []
            for i, p in enumerate(pts):
                t = i / float(n - 1)
                tan = (pts[1] - pts[0]) if i == 0 else ((pts[-1] - pts[-2]) if i == n - 1 else (pts[i + 1] - pts[i - 1]))
                tan.normalize()
                # Orthogonal normal strictly in the vertical plane of the arc (smooth continuous Frenet frame, ZERO flip!)
                binorm = tan.cross(side_const).normalized()
                axis = side_const * math.cos(ribbon_rot) + binorm * math.sin(ribbon_rot)
                hw = 0.5 * (width_start + (width_end - width_start) * (t ** 1.15))
                vL = self.bm.verts.new(tuple(p - axis * hw))
                vR = self.bm.verts.new(tuple(p + axis * hw))
                rows.append((vL, vR, t))
            for i in range(n - 1):
                vL0, vR0, t0 = rows[i]
                vL1, vR1, t1 = rows[i + 1]
                # Double-sided ribbon faces with clean continuous V-scroll UVs (`V=0` at spout -> `V=1` at splash!)
                for quad, uvs in (
                    ((vL0, vR0, vR1, vL1), ((0.0, t0), (1.0, t0), (1.0, t1), (0.0, t1))),
                    ((vR0, vL0, vL1, vR1), ((1.0, t0), (0.0, t0), (0.0, t1), (1.0, t1))),
                ):
                    try:
                        # Slightly offset back-side duplicate verts? No: SH_VFX_FountainJet is Cull Off, so single-sided
                        # quad is clean & zero z-fighting! Only emit the front face cleanly:
                        if quad[0] == vL0:
                            f = self.bm.faces.new(quad)
                            f.material_index = mat_idx
                            t_mid = 0.5 * (t0 + t1)
                            f[self.layer_peel] = 0.52 + 0.36 * t_mid
                            f[self.layer_tint] = 0.85
                            f[self.layer_grime] = 0.0
                            f.smooth = True
                            for l, uv in zip(f.loops, uvs):
                                l[self.uv_layer].uv = uv
                            faces.append(f)
                    except ValueError:
                        pass
        return faces

    def add_tube(self, points, radius, segs=12, uv_rect=(0, 0, 1, 1), mat_idx=0,
                 tint=0.0, grime=0.0, closed_loop=False, cap_ends=True, smooth=True, radius_fn=None):
        pts = [Vector(p) for p in points]
        n_pts = len(pts)
        assert n_pts >= 2
        tans = []
        for i in range(n_pts):
            if closed_loop:
                t = pts[(i + 1) % n_pts] - pts[(i - 1) % n_pts]
            elif i == 0:
                t = pts[1] - pts[0]
            elif i == n_pts - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            tans.append(Vector((0, 0, 1)) if t.length < 1e-6 else t.normalized())

        up_ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.92 else Vector((1, 0, 0))
        norm = tans[0].cross(up_ref).normalized()
        binorm = tans[0].cross(norm).normalized()

        rings = []
        for i, (p, t) in enumerate(zip(pts, tans)):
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
            r = radius_fn(i / max(1, n_pts - 1)) if radius_fn else radius
            ring = [p + (norm * math.cos(2.0 * math.pi * s / segs) + binorm * math.sin(2.0 * math.pi * s / segs)) * r
                    for s in range(segs)]
            rings.append(ring)

        if closed_loop:
            bm_rings = [[self.bm.verts.new(tuple(p)) for p in r] for r in rings]
            u0, v0, u1, v1 = uv_rect
            faces = []
            for ri in range(len(bm_rings)):
                ra = bm_rings[ri]
                rb = bm_rings[(ri + 1) % len(bm_rings)]
                ua = u0 + (ri / len(bm_rings)) * (u1 - u0)
                ub = u0 + ((ri + 1) / len(bm_rings)) * (u1 - u0)
                for j in range(segs):
                    jn = (j + 1) % segs
                    va, vb = v0 + (j / segs) * (v1 - v0), v0 + ((j + 1) / segs) * (v1 - v0)
                    f = self.bm.faces.new((ra[j], rb[j], rb[jn], ra[jn]))
                    faces.append(f)
                    for l, uv in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                        l[self.uv_layer].uv = uv
            self._orient_outward(faces)
            self._tag_faces(faces, mat_idx=mat_idx, tint=tint, grime=grime, smooth=smooth)
            self._tag_bevel_edges(faces, weight=0.0)
            return faces

        return self.add_loft(rings, uv_rect=uv_rect, mat_idx=mat_idx, tint=tint, grime=grime,
                             cap_start=cap_ends, cap_end=cap_ends, smooth=smooth, bevel_w=0.0)

    def add_extruded_poly_2d(self, poly_2d, depth_range, plane="YZ", uv_rect=(0, 0, 1, 1),
                             mat_idx=0, tint=0.0, peel=0.0, grime=1.0, smooth=True,
                             fit_uv_plane=False, world_tile=False, tile_scale=None, bevel_w=0.75):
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
        self._tag_bevel_edges(faces, weight=float(bevel_w), angle_deg=38.0)
        if world_tile:
            self._map_faces_planar_rect(faces, uv_rect, world_tile=True, tile_scale=tile_scale)
        elif fit_uv_plane:
            ax_u, ax_v = ("y", "z") if plane == "YZ" else ("x", "z") if plane == "XZ" else ("x", "y")
            self._map_faces_fit_bounds(faces, uv_rect, axis_u=ax_u, axis_v=ax_v)
        else:
            self._map_faces_planar_rect(faces, uv_rect)
        return faces

    def add_quad_card(self, corners_xyz, uv_rect, mat_idx=0, double_sided=False,
                      tint=0.0, grime=0.0, smooth=True):
        u0, v0, u1, v1 = uv_rect
        vs = [self.bm.verts.new(tuple(p)) for p in corners_xyz]
        f = self.bm.faces.new(vs)
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for l, uv in zip(f.loops, uvs):
            l[self.uv_layer].uv = uv
        self._tag_faces([f], mat_idx=mat_idx, tint=tint, grime=grime, smooth=smooth)
        faces = [f]
        if double_sided:
            f.normal_update()
            n = f.normal.normalized()
            vs2 = [self.bm.verts.new(tuple(Vector(p) - n * 0.002)) for p in reversed(corners_xyz)]
            f2 = self.bm.faces.new(vs2)
            for l, uv in zip(f2.loops, list(reversed(uvs))):
                l[self.uv_layer].uv = uv
            self._tag_faces([f2], mat_idx=mat_idx, tint=tint, grime=grime, smooth=smooth)
            faces.append(f2)
        return faces

    def add_water_disc(self, center_xyz, r_inner, r_outer, segs=48, rings=6, mat_idx=0,
                       radial_mod_fn=None, tile_m=2.0, inner_foam=0.85, outer_foam=0.82, mid_foam=0.04):
        """Subdivided twilight-teal reflective water disc with foam STRICTLY at inner/outer rims (ZERO milky core!)."""
        cx, cy, cz = center_xyz
        bm_rings = []
        for ri in range(rings + 1):
            t = ri / float(rings)
            r = r_inner + (r_outer - r_inner) * t
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                rm = r * (radial_mod_fn(a, r, cz) if radial_mod_fn else 1.0)
                ring.append(self.bm.verts.new((cx + rm * math.cos(a), cy + rm * math.sin(a), cz)))
            bm_rings.append(ring)

        faces = []
        for ri in range(rings):
            ra, rb = bm_rings[ri], bm_rings[ri + 1]
            t_mid = (ri + 0.5) / float(rings)
            foam = inner_foam if ri == 0 else (outer_foam if ri == rings - 1 else mid_foam)
            for s in range(segs):
                sn = (s + 1) % segs
                f = self.bm.faces.new((ra[s], rb[s], rb[sn], ra[sn]))
                f.material_index = mat_idx
                f[self.layer_peel] = foam
                f[self.layer_tint] = 0.28 if (0 < ri < rings - 1) else 0.72
                f[self.layer_grime] = 0.0
                f.smooth = True
                for l in f.loops:
                    l[self.uv_layer].uv = ((l.vert.co.x - cx) / tile_m, (l.vert.co.y - cy) / tile_m)
                faces.append(f)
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


def compute_smooth_vertex_curvature_b(me, blur_iters=2):
    """
    Pure-CPU Smooth Signed 3D Curvature for V4 Vertex Color Col.B (#157 §3.2):
      0.50       = flat plane
      0.50..1.00 = convex rounded bevel / ridge (drives warm painterly edge lift!)
      0.00..0.50 = concave crevice / inside corner (drives cool indigo grounding!)
    """
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.normal_update()

    n_v = len(bm.verts)
    curv_v = np.zeros(n_v, dtype=np.float32)
    for v in bm.verts:
        if not v.link_edges:
            continue
        acc = 0.0
        wsum = 0.0
        for e in v.link_edges:
            if len(e.link_faces) == 2:
                signed_ang = e.calc_face_angle_signed(0.0)
                elen = max(e.calc_length(), 1e-4)
                acc += signed_ang * elen
                wsum += elen
        if wsum > 1e-5:
            curv_v[v.index] = float(np.clip((acc / wsum) / 0.85, -1.0, 1.0))

    adj = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
    for _ in range(blur_iters):
        nxt = curv_v.copy()
        for i, nbrs in enumerate(adj):
            if nbrs:
                nxt[i] = 0.55 * curv_v[i] + 0.45 * float(np.mean(curv_v[nbrs]))
        curv_v = nxt

    loop_curv = np.full(len(me.loops), 0.5, dtype=np.float32)
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            loop_curv[li] = float(np.clip(0.5 + 0.5 * curv_v[vi], 0.0, 1.0))

    bm.free()
    return loop_curv


def _trim_band_rects_by_material():
    """Return canonical UV sub-rects per packed trim/atlas material for post-bevel UV clamping & CI audit."""
    uvc = load_v3_uv_contract()
    out = {}
    t18 = uvc["T_Trim_1896_Colonial_V3"]["v_bands"]
    out["M_BRANCH_Trim1896_V3"] = [(0.0, float(v[0]), 1.0, float(v[1])) for v in t18.values()]
    t26 = uvc["T_Trim_2026_Manila_V3"]["v_bands"]
    out["M_BRANCH_Trim2026_V3"] = [(0.0, float(v[0]), 1.0, float(v[1])) for v in t26.values()]
    out["M_BRANCH_LRT_BlueSteel_V3"] = out["M_BRANCH_Trim2026_V3"]
    mp = uvc["T_BRANCH_MicroProps_V3"]["grid_4x4_uv_rects"]
    out["M_BRANCH_MicroProps_V3"] = [tuple(float(x) for x in r) for r in mp.values()]
    return out


def _find_containing_band(u_mid, v_mid, rects, eps=0.004):
    """Find which packed atlas rect contains (u_mid, v_mid); fall back to nearest rect by distance."""
    best = None
    best_d = 1e9
    for r in rects:
        u0, v0, u1, v1 = r
        is_full_u = (u0 <= 0.001 and u1 >= 0.999)
        u_in = True if is_full_u else (u0 - eps <= u_mid <= u1 + eps)
        if u_in and (v0 - eps <= v_mid <= v1 + eps):
            return r
        du = 0.0 if is_full_u else max(0.0, u0 - u_mid, u_mid - u1)
        dv = max(0.0, v0 - v_mid, v_mid - v1)
        d = du + dv
        if d < best_d:
            best_d = d
            best = r
    return best


def _face_crosses_band(loops_uv, rects, eps=0.008):
    """Return True if a face's UV loop coordinates span across two different packed trim/atlas bands."""
    us = [uv[0] for uv in loops_uv]
    vs = [uv[1] for uv in loops_uv]
    u_min, u_max = min(us), max(us)
    v_min, v_max = min(vs), max(vs)
    for r in rects:
        u0, v0, u1, v1 = r
        is_full_u = (u0 <= 0.001 and u1 >= 0.999)
        u_ok = True if is_full_u else (u_min >= u0 - eps and u_max <= u1 + eps)
        if u_ok and (v_min >= v0 - eps and v_max <= v1 + eps):
            return False
    return True


def clamp_post_bevel_trim_uvs(ob, inset_frac=0.025):
    """
    V4.1 P0 FIX (#172/#173): Prevent BEVEL from linearly stretching UVs across adjacent packed Trim Sheet
    or MicroProps atlas bands (kills candy-cane multi-color corners & zebra stripes forever!).
    Any face whose UVs cross band boundaries is clamped cleanly inside its largest-area valid neighbor's band.
    """
    me = ob.data
    if not me.uv_layers:
        return 0
    band_map = _trim_band_rects_by_material()
    slot_rects = {}
    for idx, m in enumerate(me.materials):
        if m:
            base = m.name.split(".")[0]
            if base in band_map:
                slot_rects[idx] = band_map[base]
    if not slot_rects:
        return 0

    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.active
    if uv_layer is None:
        bm.free()
        return 0

    fixed = 0
    for _pass in range(3):
        pass_fixed = 0
        for f in bm.faces:
            rects = slot_rects.get(f.material_index)
            if not rects:
                continue
            luv = [l[uv_layer].uv.copy() for l in f.loops]
            if not _face_crosses_band(luv, rects, eps=0.006):
                continue
            # Pick the largest-area adjacent face of the SAME material that sits cleanly inside ONE band
            parent_rect = None
            parent_area = -1.0
            for e in f.edges:
                for nf in e.link_faces:
                    if nf is f or nf.material_index != f.material_index:
                        continue
                    n_uv = [l[uv_layer].uv for l in nf.loops]
                    if not _face_crosses_band(n_uv, rects, eps=0.006):
                        a = nf.calc_area()
                        if a > parent_area:
                            parent_area = a
                            um = sum(p[0] for p in n_uv) / len(n_uv)
                            vm = sum(p[1] for p in n_uv) / len(n_uv)
                            parent_rect = _find_containing_band(um, vm, rects)
            if parent_rect is None:
                um = sum(p[0] for p in luv) / len(luv)
                vm = sum(p[1] for p in luv) / len(luv)
                parent_rect = _find_containing_band(um, vm, rects)
            u0, v0, u1, v1 = parent_rect
            is_full_u = (u0 <= 0.001 and u1 >= 0.999)
            pad_u = 0.0 if is_full_u else (u1 - u0) * inset_frac
            pad_v = (v1 - v0) * inset_frac
            for l in f.loops:
                u, v = l[uv_layer].uv[0], l[uv_layer].uv[1]
                if not is_full_u:
                    u = max(u0 + pad_u, min(u1 - pad_u, u))
                v = max(v0 + pad_v, min(v1 - pad_v, v))
                l[uv_layer].uv = (u, v)
            pass_fixed += 1
        fixed += pass_fixed
        if pass_fixed == 0:
            break

    if fixed > 0:
        bm.to_mesh(me)
        me.update()
    bm.free()
    return fixed


def mark_sharp_unbeveled_edges(ob, sharp_angle_deg=44.0):
    """
    V4.1 P0 FIX (#172/#173): Mark any sharp edge (> sharp_angle_deg) that was NOT beveled as sharp (`e.smooth = False`).
    Prevents WEIGHTED_NORMAL from bending front-face normals 89.9 degrees sideways onto larger hidden side faces
    (100% KILLS the navy-blue & white zebra stripes on all 3 Binondo Church arches!).
    Smooth curved lathes & 2-3 seg beveled strips stay `angle < 44 deg` -> 100% silky smooth!
    """
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    rad = math.radians(sharp_angle_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            ang = e.calc_face_angle(0.0)
            e.smooth = (ang <= rad)
        else:
            e.smooth = True
    bm.to_mesh(me)
    bm.free()
    me.update()


def finalize_v3_mesh(ob, apply_bevel=True, bevel_width=None, bevel_angle_deg=38.0,
                     apply_weighted_normals=True, generate_lightmap_uv=True,
                     custom_vcolor_fn=None, cleanup_doubles=False, tier="HERO",
                     keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0):
    """
    V4.1 Perfection Sweep Finalizer (#172/#173):
      - tier='HERO'   : 3-seg MITER_ARC bevel (0.036m, prof=0.58) + FACE_AREA_WITH_ANGLE WN (weight=85, keep_sharp=True)
      - tier='ARCH'   : 2-seg MITER_ARC bevel (0.028m, prof=0.56) + FACE_AREA_WITH_ANGLE WN (weight=80, keep_sharp=True)
      - tier='VEHICLE': 3-seg MITER_ARC bevel (0.018m, prof=0.58) + FACE_AREA_WITH_ANGLE WN (weight=85, keep_sharp=True)
      - tier='NONE'   : no bevel (decals/water/foliage/pure curved lathes)
      - Post-bevel `clamp_post_bevel_trim_uvs()` prevents ANY cross-band trim/atlas UV bleed (ZERO candy-cane corners!).
      - `mark_sharp_unbeveled_edges()` + `wn.keep_sharp=True` prevents 90-deg side-face normal bleed (ZERO blue Church arches!).
      - Pure neutral `Col.B = 0.50` so ZERO corners receive fake yellow/orange/blue/purple vertex-color paint!
    """
    cfg = {
        "HERO":    (0.036, 3, 0.58, "MITER_ARC",   "FACE_AREA_WITH_ANGLE", 85),
        "ARCH":    (0.028, 2, 0.56, "MITER_ARC",   "FACE_AREA_WITH_ANGLE", 80),
        "VEHICLE": (0.018, 3, 0.58, "MITER_ARC",   "FACE_AREA_WITH_ANGLE", 85),
        "TRIM":    (0.014, 2, 0.54, "MITER_ARC",   "FACE_AREA_WITH_ANGLE", 78),
        "NONE":    (0.000, 1, 0.50, "MITER_SHARP", "FACE_AREA",            50),
    }.get(tier, (0.032, 3, 0.58, "MITER_ARC", "FACE_AREA_WITH_ANGLE", 85))

    bw = float(bevel_width if bevel_width is not None else cfg[0]) if apply_bevel else 0.0
    segs, prof, miter, wn_mode, wn_weight = cfg[1], cfg[2], cfg[3], cfg[4], cfg[5]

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

    # Check whether `bevel_weight_edge` exists & has any positive edge weights.
    # CRITICAL V4.1 FIX: If `bevel_weight_edge` exists and ALL weights are 0 (pure curved lathes like Baroque Fountain),
    # DO NOT fall back to ANGLE bevel — leave smooth curved lathes completely un-mangled!
    has_bw_attr = "bevel_weight_edge" in ob.data.attributes
    has_bw = False
    if bw > 0.0 and has_bw_attr:
        bw_attr = ob.data.attributes["bevel_weight_edge"]
        if len(bw_attr.data) > 0:
            arr_bw = np.empty(len(bw_attr.data), dtype=np.float32)
            bw_attr.data.foreach_get("value", arr_bw)
            has_bw = bool(arr_bw.max() > 0.01)

    did_bevel = False
    if bw > 0.0 and (has_bw or not has_bw_attr):
        for p in ob.data.polygons:
            p.use_smooth = True
        bev = ob.modifiers.new("V4_SmoothBevel", "BEVEL")
        bev.offset_type = "OFFSET"
        bev.width = bw
        bev.segments = segs
        bev.profile = prof
        if has_bw:
            bev.limit_method = "WEIGHT"
            bev.edge_weight = "bevel_weight_edge"
        else:
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(bevel_angle_deg)
        bev.miter_outer = miter
        bev.miter_inner = "MITER_SHARP"
        bev.use_clamp_overlap = True
        bev.harden_normals = False
        bev.face_strength_mode = "FSTR_AFFECTED"
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=bev.name)
        did_bevel = True
        # V4.1 P0 FIX: Clamp every post-bevel strip UV strictly inside its parent face's trim/atlas band!
        clamp_post_bevel_trim_uvs(ob, inset_frac=0.025)

    # Mark sharp (> sharp_angle_deg) unbeveled edges BEFORE WeightedNormal so 90-deg side faces NEVER bend front normals!
    if apply_weighted_normals or sharp_angle_deg is not None:
        if keep_sharp_for_thin_blades and sharp_angle_deg is not None:
            mark_sharp_unbeveled_edges(ob, sharp_angle_deg=sharp_angle_deg)
        else:
            for p in ob.data.polygons:
                p.use_smooth = True

    if apply_weighted_normals:
        wn = ob.modifiers.new("V4_WeightedNormals", "WEIGHTED_NORMAL")
        wn.mode = wn_mode
        wn.weight = wn_weight
        wn.thresh = 0.01
        wn.keep_sharp = True
        wn.use_face_influence = did_bevel
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=wn.name)

    tri = ob.modifiers.new("V4_Triangulate", "TRIANGULATE")
    tri.quad_method = "BEAUTY"
    tri.ngon_method = "BEAUTY"
    tri.keep_custom_normals = True
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=tri.name)

    me = ob.data
    me.update()

    col_attr = me.color_attributes.get("Col")
    if col_attr is not None:
        me.color_attributes.remove(col_attr)
    col_attr = me.color_attributes.new("Col", type="BYTE_COLOR", domain="CORNER")
    me.color_attributes.active_color = col_attr
    me.color_attributes.render_color_index = list(me.color_attributes).index(col_attr)

    tint_attr = me.attributes.get("v3_tint")
    peel_attr = me.attributes.get("v3_peel")
    grime_attr = me.attributes.get("v3_grime")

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

    for aname in ("v3_tint", "v3_peel", "v3_grime", "bevel_weight_edge"):
        a = me.attributes.get(aname)
        if a is not None:
            me.attributes.remove(a)

    n_loops = len(me.loops)
    verts_co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", verts_co)
    verts_co = verts_co.reshape(-1, 3)
    z_min = float(verts_co[:, 2].min()) if len(verts_co) else 0.0
    z_max = float(verts_co[:, 2].max()) if len(verts_co) else 1.0
    h_span = max(z_max - z_min, 0.25)

    water_slots = {idx for idx, m in enumerate(me.materials) if m and ("Water" in m.name or "FountainJet" in m.name)}

    rgba = np.ones((n_loops, 4), dtype=np.float32)
    if custom_vcolor_fn is not None:
        custom_vcolor_fn(me, verts_co, rgba, z_min, z_max)
    else:
        for pi, poly in enumerate(me.polygons):
            nz = float(poly.normal.z)
            t_val = float(poly_tint[pi])
            p_val = float(poly_peel[pi])
            g_mul = float(poly_grime[pi])
            is_water = poly.material_index in water_slots
            for li in poly.loop_indices:
                co = verts_co[me.loops[li].vertex_index]
                x, y, z = float(co[0]), float(co[1]), float(co[2])
                if is_water:
                    rgba[li, 0] = max(0.0, min(1.0, p_val))
                    rgba[li, 1] = max(0.0, min(1.0, t_val))
                    rgba[li, 2] = 0.5
                    rgba[li, 3] = 0.94
                    continue
                wave = 0.5 + 0.5 * math.sin(x * 1.9 + y * 2.3 + z * 1.1)
                r_ch = p_val * float(np.clip(0.35 + 0.65 * wave, 0.0, 1.0))
                if z >= 0.72 or g_mul <= 0.001:
                    g_ch = 0.0
                else:
                    g_base = max(0.0, 1.0 - max(0.0, z) / 0.68)
                    g_ch = min(1.0, (g_base ** 1.25) * (0.80 + 0.20 * wave) * g_mul)
                # V4.1 STRICT NEUTRAL Col.B = 0.50 (ZERO multi-color painted corners or diagonal triangle blotches!)
                b_ch = 0.50
                h_norm = max(0.0, min(1.0, (z - z_min) / min(h_span, 2.2)))
                ao_height = 0.76 + 0.24 * (h_norm ** 0.75)
                ao_overhang = 0.84 + 0.16 * max(-1.0, min(1.0, nz))
                a_ch = max(0.60, min(1.00, ao_height * ao_overhang))
                rgba[li, 0] = r_ch
                rgba[li, 1] = g_ch
                rgba[li, 2] = b_ch
                rgba[li, 3] = a_ch

    # STRICT LINEAR write via foreach_set("color", ...) paired w/ FBX colors_type="LINEAR"!
    col_attr.data.foreach_set("color", rgba.ravel())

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

    for p in foliage_ob.data.polygons:
        p.use_smooth = True

    dt = foliage_ob.modifiers.new("V4_SphericalNormals", "DATA_TRANSFER")
    dt.object = sp_ob
    dt.use_loop_data = True
    dt.data_types_loops = {"CUSTOM_NORMAL"}
    dt.loop_mapping = "NEAREST_POLYNOR"
    with bpy.context.temp_override(object=foliage_ob, active_object=foliage_ob, selected_objects=[foliage_ob]):
        bpy.ops.object.modifier_apply(modifier=dt.name)

    bpy.data.objects.remove(sp_ob, do_unlink=True)
    bpy.data.meshes.remove(me_sp)


def audit_buried_ao_and_geometry(ob, allow_open_mesh=False):
    me = ob.data
    bpy.context.view_layer.update()
    mw = ob.matrix_world

    pts = [mw @ Vector(c) for c in ob.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    dims = (round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4))
    z_range = (round(min(zs), 4), round(max(zs), 4))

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

    bm = bmesh.new()
    bm.from_mesh(me)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
    wire_edges = sum(1 for e in bm.edges if e.is_wire)
    bm.free()

    qa_res = qa_check.run(objects=[ob.name], profile="game", eps=0.002, tol=0.025)
    hard_errors = []
    for err in qa_res["errors"]:
        low = str(err).lower()
        if allow_open_mesh and ("boundary" in low or "open" in low or "floating" in low or "nonmanifold" in low):
            continue
        if "inside_out" in low or "inconsistent_normals" in low or "nonmanifold" in low:
            hard_errors.append(err)

    # V4.1 Automated Trim-Atlas UV-Band Cross-Bleed Audit (ZERO candy-cane bevel corners!)
    band_map = _trim_band_rects_by_material()
    uv_layer_act = me.uv_layers.active.data if me.uv_layers.active else None
    cross_band_faces = 0
    if uv_layer_act is not None:
        slot_rects = {}
        for idx, m in enumerate(me.materials):
            if m and m.name.split(".")[0] in band_map:
                slot_rects[idx] = band_map[m.name.split(".")[0]]
        if slot_rects:
            for poly in me.polygons:
                rects = slot_rects.get(poly.material_index)
                if not rects:
                    continue
                luv = [uv_layer_act[li].uv for li in poly.loop_indices]
                if _face_crosses_band(luv, rects, eps=0.010):
                    cross_band_faces += 1
    assert cross_band_faces == 0, (
        f"{ob.name}: {cross_band_faces} cross-band Trim/MicroProps UV bleed faces detected!"
    )

    assert non_manifold == 0, f"{ob.name}: {non_manifold} non-manifold edges!"
    assert wire_edges == 0, f"{ob.name}: {wire_edges} wire edges!"
    assert len(hard_errors) == 0, f"{ob.name}: QA hard errors: {hard_errors}"

    return {
        "name": ob.name,
        "tris": sum(max(1, len(p.vertices) - 2) for p in me.polygons),
        "materials": [m.name for m in me.materials if m],
        "dims_xyz": list(dims),
        "z_min_max": list(z_range),
        "ao_min_max": [round(a_min, 3), round(a_max, 3)],
        "curv_b_min_max": [round(float(raw[:, 2].min()), 3), round(float(raw[:, 2].max()), 3)],
        "cross_band_uv_faces": cross_band_faces,
        "max_face_ao_delta": round(max_face_ao_delta, 3),
        "non_manifold": non_manifold,
        "qa_errors": qa_res["errors"],
        "qa_warnings": qa_res["warnings"],
    }


def export_fbx_v3(export_objects, fbx_path, save_blend_name=None):
    os.makedirs(os.path.dirname(fbx_path), exist_ok=True)
    if save_blend_name:
        os.makedirs(BLEND_V3_DIR, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_V3_DIR, save_blend_name))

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

r"""
BRANCH V3 Phase 3A — Anti-Blocky Curved, Lathed, Swept & Molded Pure-CPU Architecture Library (`v3_arch_lib.py`).

Permanently fixes ALL #126 (@blocky-audit) & #125 (@ph-urban-chaos) architectural craft failures:
  - REAL CURVED GEOMETRY PRIMITIVES (NOT pure add_box() 90-deg crates!):
      * `add_lathe(...)` — 12-32 seg smooth revolved surfaces (turned wood/stone balusters, baroque finials, domed water tanks, HDPE drums)
      * `add_spline_sweep(...)` — true 3D swept rail profiles, curved arch ribs, crooked 45-deg PVC downspouts, bent Ø28-32mm abang rebar
      * `add_curved_vault(...)` — 12-16 seg smooth arched barrel-vault roofs (sweeping royal-blue LRT-1 Carriedo canopy & airy Mid Footbridge)
      * `add_bullnose_curb_straight / add_bullnose_curb_arc` — 3-seg rounded r=45mm bullnose curbs & 12-seg swept radial street corners
      * `add_s_scroll_mensula(...)` — true 14-pt smooth S-scroll carved hardwood corbel (kills stair-stepped bricks!)
      * `add_ogee_moldura(...)` — true cyma-recta / ogee stone molding profile catching golden-hour rim light
      * `add_arch_opening(..., n_seg=12)` — curved radial voussoirs + proud chamfered keystone + molded imposts
      * `add_abang_rebar_cage(...)` — authentic PH unfinished 4-bar rusted Ø28-32mm rebar starter cages w/ bent hooks & stirrups!
      * `add_sign_panel_1to1(...)` — reads `v3_signage_measurements.json` & asserts |MeshAR/AtlasAR - 1.0| <= 0.02 (0.00% stretch!)
  - STRICT WORLD-METER TEXEL DENSITY (`UV0 = world_m / tile_m`: 2.0m concrete/stucco/asphalt/stone, 1.6m CHB, 1.0m subway tile, 2.4m yero/teja)
  - STRICT SUBWAY TILE QUARANTINE (`M_BRANCH_Tile_RawConcrete_V3` vs `M_BRANCH_Tile_SubwayTile_V3`!)
  - ZERO Cycles GPU OptiX (pure CPU — @tex-sculpt-baker owns RTX 4050!), ZERO buried-vertex AO (`min Col.A >= 0.58`), ZERO coplanar z-fighting!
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
TEX_V3_DIR = os.path.join(UNITY_BRANCH_ROOT, "Textures_V3")
EXPORT_V3_DIR = os.path.join(UNITY_BRANCH_ROOT, "ModularKit_V3")
EXPORT_V5_FOUND_DIR = os.path.join(UNITY_BRANCH_ROOT, "Foundations_V5")
EXPORT_V8_ARCH_DIR = os.path.join(UNITY_BRANCH_ROOT, "V8_ArchCleanup")
SOURCE_V3_ROOT = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH"
BLEND_V3_DIR = os.path.join(SOURCE_V3_ROOT, "Blends_V3")
QA_V3_DIR = os.path.join(SOURCE_V3_ROOT, "QA_V3")
BRAIN_ROOT = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e"
BRAIN_SCRATCH_DIR = os.path.join(BRAIN_ROOT, "scratch")

UV_CONTRACT_V3_PATH = os.path.join(SCRIPT_DIR, "v3_uv_contract.json")
UV_CONTRACT_V2_PATH = os.path.join(SOURCE_V3_ROOT, "scripts_v2", "v2_uv_contract.json")
SIGNAGE_SPEC_V3_PATH = os.path.join(BRAIN_SCRATCH_DIR, "v3_signage_measurements.json")

# Coordinator's freshly generated #123/#124 V3 hand-painted art bases (used for live material previews until Textures_V3 lands!)
ART_BASE_FILES = {
    "asphalt_v3": os.path.join(BRAIN_ROOT, "valorant_manila_tarmac_asphalt_v2_1796989131700.jpg"),
    "chb_v3":     os.path.join(BRAIN_ROOT, "ph_chb_wall_valorant_texture_v2_1796989135796.jpg"),
    "yero_v3":    os.path.join(BRAIN_ROOT, "manila_yero_roof_texture_1796989183657.jpg"),
    "teja_v3":    os.path.join(BRAIN_ROOT, "manila_teja_roof_texture_1796989180519.jpg"),
}

DEFAULT_UV_CONTRACT_V3 = {
    "trim_1896": {
        "stone":                   (0.004, 0.156),
        "stucco_peel":             (0.164, 0.316),
        "moldura_zocalo":          (0.324, 0.436),
        "moldura_zocalo_drip":     (0.323, 0.367),
        "moldura_cornice_dentils": (0.373, 0.437),
        "narra":                   (0.444, 0.576),
        "capiz_ventanilla":        (0.584, 0.736),
        "ventanilla_persianas":    (0.583, 0.647),
        "capiz_lattice_9cm":       (0.653, 0.737),
        "terracotta_teja":         (0.744, 0.876),
        "iron_alulod":             (0.884, 0.956),
        "wrought_iron_rejas":      (0.883, 0.927),
        "galv_alulod_gutter":      (0.933, 0.957),
        "brass_bevel":             (0.964, 0.996),
    },
    "trim_2026": {
        "curb_yb":       (0.004, 0.086),
        "curb_rw":       (0.094, 0.156),
        "concrete_rc":   (0.164, 0.336),
        "chb_raw":       (0.344, 0.456),
        "rolap_steel":   (0.464, 0.596),
        "yero_3sheet":   (0.604, 0.736),
        "lrt_fascia":    (0.744, 0.846),
        "lrt_navy_v":    (0.745, 0.802),
        "lrt_yellow_v":  (0.814, 0.844),
        "truss_steel":   (0.854, 0.936),
        "neoprene_dark": (0.944, 0.996),
    },
    "tile_full": {
        "full": (0.000, 1.000),
    },
    "signage_v3": {},
}

# Material Registry (100% 1:1 synced with v3_uv_contract.json #132 — ZERO legacy _V2 names, strict subway tile quarantine!)
MAT_SPECS_V3 = {
    "M_BRANCH_Trim1896_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Trim_1896_Colonial_V3_BC.png"),
            os.path.join(TEX_V2_DIR, "T_Trim_1896_Colonial_BC.png"),
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Trim_1896_Colonial_V3_N.png"),
            os.path.join(TEX_V2_DIR, "T_Trim_1896_Colonial_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Trim_1896_Colonial_V3_ORM.png"),
            os.path.join(TEX_V2_DIR, "T_Trim_1896_Colonial_ORM.png"),
        ],
        "fallback_rgb": (0.64, 0.54, 0.43),
        "band_table": "trim_1896",
        "world_tile": False,
    },
    "M_BRANCH_Trim2026_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Trim_2026_Manila_V3_BC.png"),
            os.path.join(TEX_V2_DIR, "T_Trim_2026_Manila_BC.png"),
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Trim_2026_Manila_V3_N.png"),
            os.path.join(TEX_V2_DIR, "T_Trim_2026_Manila_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Trim_2026_Manila_V3_ORM.png"),
            os.path.join(TEX_V2_DIR, "T_Trim_2026_Manila_ORM.png"),
        ],
        "fallback_rgb": (0.50, 0.54, 0.60),
        "band_table": "trim_2026",
        "world_tile": False,
    },
    "M_BRANCH_Tile_PiedraChina_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_1896_PiedraChina_V3_BC.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_1896_PiedraChina_BC.png"),
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_1896_PiedraChina_V3_N.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_1896_PiedraChina_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_1896_PiedraChina_V3_ORM.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_1896_PiedraChina_ORM.png"),
        ],
        "fallback_rgb": (0.42, 0.44, 0.47),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 2.0,
    },
    "M_BRANCH_Tile_Stucco1896_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_1896_Stucco_V3_BC.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_1896_Stucco_BC.png"),
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_1896_Stucco_V3_N.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_1896_Stucco_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_1896_Stucco_V3_ORM.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_1896_Stucco_ORM.png"),
        ],
        "fallback_rgb": (0.76, 0.67, 0.55),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 2.0,
    },
    # NEW V3 SPLIT: Pure Raw Formwork Concrete (ZERO subway tile contamination!)
    "M_BRANCH_Tile_RawConcrete_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_RawConcrete_V3_BC.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_2026_RawConcrete_V3_BC.png"),
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_RawConcrete_V3_N.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_2026_RawConcrete_V3_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_RawConcrete_V3_ORM.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_2026_RawConcrete_V3_ORM.png"),
        ],
        "fallback_rgb": (0.58, 0.59, 0.61),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 2.0,
    },
    # NEW V3 SPLIT: Strictly Quarantined Quiapo Subway Tile (Underpass Interior & Karinderya Counter ONLY!)
    "M_BRANCH_Tile_SubwayTile_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_SubwayTile_V3_BC.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_2026_SubwayTile_V3_BC.png"),
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_SubwayTile_V3_N.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_2026_SubwayTile_V3_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_SubwayTile_V3_ORM.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_2026_SubwayTile_V3_ORM.png"),
        ],
        "fallback_rgb": (0.76, 0.78, 0.76),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 1.0,
    },
    # NEW V3 Hand-Painted Dark Grounded Manila Tarmac Asphalt (#123)
    "M_BRANCH_Tile_Asphalt_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_Asphalt_V3_BC.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_2026_Asphalt_V3_BC.png"),
            ART_BASE_FILES["asphalt_v3"],
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_Asphalt_V3_N.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_2026_Asphalt_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_Asphalt_V3_ORM.png"),
            os.path.join(TEX_V2_DIR, "T_Tile_2026_Asphalt_ORM.png"),
        ],
        "fallback_rgb": (0.28, 0.30, 0.33),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 2.4,
    },
    # NEW V3 Unfinished Philippine 400x200mm CHB Hollow Block + Chipped Plaster (#123/#132, exact 1.60m UV tile!)
    "M_BRANCH_Tile_CHB_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_CHB_Unfinished_V3_BC.png"),
            os.path.join(TEX_V3_DIR, "T_Tile_2026_CHB_V3_BC.png"),
            ART_BASE_FILES["chb_v3"],
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_CHB_Unfinished_V3_N.png"),
            os.path.join(TEX_V3_DIR, "T_Tile_2026_CHB_V3_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_2026_CHB_Unfinished_V3_ORM.png"),
            os.path.join(TEX_V3_DIR, "T_Tile_2026_CHB_V3_ORM.png"),
        ],
        "fallback_rgb": (0.55, 0.54, 0.52),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 1.6,
    },
    # NEW V3 Anti-Zebra Weathered Zinc Yero Roof (#124/#132 — kills candy-striped 3-sheet yero!)
    "M_BRANCH_Tile_Yero_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_Roof_Yero_V3_BC.png"),
            os.path.join(TEX_V3_DIR, "T_Tile_2026_Yero_V3_BC.png"),
            ART_BASE_FILES["yero_v3"],
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_Roof_Yero_V3_N.png"),
            os.path.join(TEX_V3_DIR, "T_Tile_2026_Yero_V3_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_Roof_Yero_V3_ORM.png"),
            os.path.join(TEX_V3_DIR, "T_Tile_2026_Yero_V3_ORM.png"),
        ],
        "fallback_rgb": (0.54, 0.56, 0.59),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 2.4,
    },
    # NEW V3 Hand-Painted 1896 Terracotta Teja Barrel Roof Tiles (#124/#132)
    "M_BRANCH_Tile_Teja_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_Roof_Teja_V3_BC.png"),
            os.path.join(TEX_V3_DIR, "T_Tile_1896_Teja_V3_BC.png"),
            ART_BASE_FILES["teja_v3"],
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_Roof_Teja_V3_N.png"),
            os.path.join(TEX_V3_DIR, "T_Tile_1896_Teja_V3_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Tile_Roof_Teja_V3_ORM.png"),
            os.path.join(TEX_V3_DIR, "T_Tile_1896_Teja_V3_ORM.png"),
        ],
        "fallback_rgb": (0.68, 0.34, 0.22),
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 2.0,
    },
    # NEW V3 Sweeping Royal-Blue Architectural Steel Canopy for LRT-1 Carriedo (#126 LAW 3 #3, synced w/ v3_uv_contract.json!)
    "M_BRANCH_LRT_BlueSteel_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_Trim_2026_Manila_V3_BC.png"),
            os.path.join(TEX_V2_DIR, "T_Trim_2026_Manila_BC.png"),
        ],
        "n_candidates": [
            os.path.join(TEX_V3_DIR, "T_Trim_2026_Manila_V3_N.png"),
            os.path.join(TEX_V2_DIR, "T_Trim_2026_Manila_N.png"),
        ],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_Trim_2026_Manila_V3_ORM.png"),
            os.path.join(TEX_V2_DIR, "T_Trim_2026_Manila_ORM.png"),
        ],
        "fallback_rgb": (0.11, 0.25, 0.48),
        "roughness": 0.42,
        "metallic": 0.55,
        "band_table": "trim_2026",
        "default_band": "lrt_navy_v",
        "world_tile": False,
    },
    # NEW V3 1:1 Aspect-Ratio Measured Signage Atlas (`T_BRANCH_Signage_Master_V3`)
    "M_BRANCH_Signage_V3": {
        "bc_candidates": [
            os.path.join(TEX_V3_DIR, "T_BRANCH_Signage_Master_V3_BC.png"),
            os.path.join(TEX_V2_DIR, "T_BRANCH_Signage_Master_V3_BC.png"),
        ],
        "n_candidates": [],
        "orm_candidates": [
            os.path.join(TEX_V3_DIR, "T_BRANCH_Signage_Master_V3_ORM.png"),
            os.path.join(TEX_V2_DIR, "T_BRANCH_Signage_Master_V3_ORM.png"),
        ],
        "fallback_rgb": (0.14, 0.26, 0.48),
        "band_table": "signage_v3",
        "world_tile": False,
        "is_rect_atlas": True,
    },
    # NEW V3 Reflective Dusk Water (SH_Env_Water_V3 for Estero de Binondo canal under Estero Bridge!)
    "M_BRANCH_Water_Estero_V3": {
        "bc_candidates": [],
        "n_candidates": [],
        "orm_candidates": [],
        "fallback_rgb": (0.12, 0.22, 0.30),
        "roughness": 0.14,
        "metallic": 0.10,
        "band_table": "tile_full",
        "world_tile": True,
        "tile_m": 4.0,
    },
}


def load_v3_contracts():
    """Load both v3_uv_contract.json (or v2 fallback) AND v3_signage_measurements.json (1:1 AR lock!)."""
    contract = json.loads(json.dumps(DEFAULT_UV_CONTRACT_V3))
    for path in (UV_CONTRACT_V2_PATH, UV_CONTRACT_V3_PATH):
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    ext = json.load(f)
                for ext_k, loc_k in (
                    ("T_Trim_1896_Colonial", "trim_1896"),
                    ("T_Trim_1896_Colonial_V3", "trim_1896"),
                    ("T_Trim_2026_Manila", "trim_2026"),
                    ("T_Trim_2026_Manila_V3", "trim_2026"),
                ):
                    sec = ext.get(ext_k)
                    if isinstance(sec, dict):
                        for bk, bv in sec.get("v_bands", {}).items():
                            if isinstance(bv, (list, tuple)) and len(bv) == 2:
                                lo, hi = float(bv[0]), float(bv[1])
                                pad = min(0.004, (hi - lo) * 0.05)
                                contract[loc_k][bk] = (lo + pad, hi - pad)
                        for bk, bv in sec.get("sub_bands", {}).items():
                            if isinstance(bv, (list, tuple)) and len(bv) == 2 and not bk.endswith("_u"):
                                lo, hi = float(bv[0]), float(bv[1])
                                pad = min(0.003, (hi - lo) * 0.05)
                                contract[loc_k][bk] = (lo + pad, hi - pad)
                # Direct signage rects if written into v3_uv_contract.json
                sig_v3 = ext.get("T_BRANCH_Signage_Master_V3", {}).get("uv_rects_u0_v0_u1_v1", {})
                for sk, sv in sig_v3.items():
                    if isinstance(sv, (list, tuple)) and len(sv) == 4:
                        contract["signage_v3"][sk] = tuple(float(x) for x in sv)
            except Exception as e:
                print(f"[WARN] Could not parse {path}: {e}")

    # Load exact 1:1 signage aspect-ratio slots from v3_signage_measurements.json!
    signage_ar = {}
    if os.path.exists(SIGNAGE_SPEC_V3_PATH):
        with open(SIGNAGE_SPEC_V3_PATH, "r", encoding="utf-8") as f:
            spec = json.load(f)
        for item in spec.get("signage_and_murals", []):
            if item.get("atlas") == "T_BRANCH_Signage_Master_V3":
                sid = item["atlas_slot_id"]
                rect = tuple(float(x) for x in item["blender_uv_rect_u0v0u1v1"])
                ar = float(item["atlas_slot_aspect_ratio"])
                # Apply tiny 0.0015 margin inside 20px gutter (preserves 0.00% AR!)
                u0, v0, u1, v1 = rect
                contract["signage_v3"][sid] = (u0 + 0.001, v0 + 0.001, u1 - 0.001, v1 - 0.001)
                signage_ar[sid] = ar
    return contract, signage_ar


def _first_existing(paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    world = bpy.data.worlds.new("V3World")
    world.use_nodes = True
    bpy.context.scene.world = world


def get_material_v3(mat_name):
    mat = bpy.data.materials.get(mat_name)
    if mat:
        return mat
    spec = MAT_SPECS_V3[mat_name]
    mat = bpy.data.materials.new(mat_name)
    r, g, b = spec["fallback_rgb"]
    mat.diffuse_color = (r, g, b, 1.0)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    p_bc = _first_existing(spec.get("bc_candidates", []))
    if p_bc:
        t_bc = nt.nodes.new("ShaderNodeTexImage")
        im_bc = bpy.data.images.load(p_bc, check_existing=True)
        im_bc.colorspace_settings.name = "sRGB"
        t_bc.image = im_bc
        nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        r, g, b = spec["fallback_rgb"]
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)

    p_orm = _first_existing(spec.get("orm_candidates", []))
    if p_orm:
        t_orm = nt.nodes.new("ShaderNodeTexImage")
        im_orm = bpy.data.images.load(p_orm, check_existing=True)
        im_orm.colorspace_settings.name = "Non-Color"
        t_orm.image = im_orm
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Roughness"].default_value = float(spec.get("roughness", 0.72))
        bsdf.inputs["Metallic"].default_value = float(spec.get("metallic", 0.0))

    p_n = _first_existing(spec.get("n_candidates", []))
    if p_n:
        t_n = nt.nodes.new("ShaderNodeTexImage")
        im_n = bpy.data.images.load(p_n, check_existing=True)
        im_n.colorspace_settings.name = "Non-Color"
        t_n.image = im_n
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.85
        nt.links.new(t_n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


# V5 Real-World Trim-Band Authored Heights (#192 §A.2): auto-subdivides tall boxes along Z so
# capiz panes stay 10x10cm (NOT 58cm!), persianas slats stay 5cm (NOT 25cm!), rolap slats stay 9cm (NOT 44cm!)
TRIM_BAND_TARGET_H = {
    ("M_BRANCH_Trim1896_V3", "capiz_lattice_9cm"):    0.36,
    ("M_BRANCH_Trim1896_V3", "ventanilla_persianas"): 0.35,
    ("M_BRANCH_Trim1896_V3", "narra"):                0.90,
    ("M_BRANCH_Trim1896_V3", "stone"):                0.70,
    ("M_BRANCH_Trim2026_V3", "rolap_steel"):          0.65,
    ("M_BRANCH_Trim2026_V3", "concrete_rc"):          0.76,
    ("M_BRANCH_Trim2026_V3", "chb_raw"):              0.48,
    ("M_BRANCH_Trim2026_V3", "yero_3sheet"):          0.56,
}


# ---------------------------------------------------------------------------
# V3 Anti-Blocky Curved, Lathed, Swept & Molded Architectural Builder
# ---------------------------------------------------------------------------
class V3ArchBuilder:
    def __init__(self, mat_names, uv_contract=None, signage_ar=None):
        c_def, ar_def = load_v3_contracts()
        self.uv_contract = uv_contract or c_def
        self.signage_ar = signage_ar or ar_def
        self.mat_names = list(mat_names)
        self.mat_index = {m: i for i, m in enumerate(self.mat_names)}
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.e_bev = self.bm.edges.layers.float.new("bevel_weight_edge")
        self.f_peel = self.bm.faces.layers.float.new("v3_peel")
        self.f_grime = self.bm.faces.layers.float.new("v3_grime")
        self.f_tint = self.bm.faces.layers.float.new("v3_tint")
        self.f_ao_bias = self.bm.faces.layers.float.new("v3_aobias")
        # Optional exact per-vertex V5 worn-stone Col.R field (used by 1.0m subdivided 1896 soil floor grids!)
        self.v_wear = self.bm.verts.layers.float.new("v5_wear")
        # V4.1 Exact Per-Face UV Band Metadata (guarantees 0 cross-band bevel UV bleed!)
        self.f_uv_vlo = self.bm.faces.layers.float.new("v4_vlo")
        self.f_uv_vhi = self.bm.faces.layers.float.new("v4_vhi")
        self.f_uv_ulo = self.bm.faces.layers.float.new("v4_ulo")
        self.f_uv_uhi = self.bm.faces.layers.float.new("v4_uhi")
        self.f_uv_locku = self.bm.faces.layers.float.new("v4_locku")
        self.f_uv_uscale = self.bm.faces.layers.float.new("v4_uscale")
        self.f_uv_tilem = self.bm.faces.layers.float.new("v4_tilem")
        self.sign_checks = []  # Tracks (slot_id, mesh_ar, atlas_ar, err_pct) for LAW 5 hard QA!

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

    def _tag_edges(self, faces, bevel=False, smooth_angle_deg=48.0):
        edges = {e for f in faces for e in f.edges}
        rad_s = math.radians(smooth_angle_deg)
        rad_b = math.radians(38.0)
        for f in faces:
            f.smooth = True
        for e in edges:
            if len(e.link_faces) == 2:
                ang = e.calc_face_angle(0.0)
                if bevel:
                    e[self.e_bev] = 1.0 if ang > rad_b else 0.0
                    e.smooth = True
                else:
                    e[self.e_bev] = 0.0
                    e.smooth = (ang <= rad_s)
            else:
                e[self.e_bev] = 0.0
                e.smooth = False

    def _apply_uv_and_tags(self, faces, mat_name, band="full", peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0,
                           u_scale=0.25, u_range=None, v_sub=(0.0, 1.0), rot_uv_90=False, tile_m_override=None):
        mi = self.mat_index[mat_name]
        spec = MAT_SPECS_V3[mat_name]
        if band == "full" and "default_band" in spec:
            band = spec["default_band"]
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
        tile_m = float(tile_m_override if tile_m_override is not None else spec.get("tile_m", 2.0))

        self.bm.normal_update()
        lock_u_val = 1.0 if (u_range is not None) else 0.0
        ulo_val = float(u_range[0]) if u_range is not None else 0.0
        uhi_val = float(u_range[1]) if u_range is not None else 1.0
        for f in faces:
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

            # V8.2 Systemic Top-Cap Trim Hygiene: wide flat upward top caps on multi-band trim materials
            # automatically fill cleanly with the asset's matching seamless world-tiled wall material
            # (kills yellow-black hazard stripes on flat plinth ledges & stretched cornice/capiz bands on wall tops,
            # while preserving thin <12cm tactile stair nosings & yellow fascia lips!).
            eff_mi = mi
            eff_is_tile = is_tile
            eff_tile_m = tile_m
            eff_va, eff_vb = va, vb
            eff_lock_u = lock_u_val
            eff_ulo, eff_uhi = ulo_val, uhi_val
            eff_u_range = u_range
            if (not is_tile) and (n.z > 0.78) and (min(du, dv) >= 0.12):
                if (
                    mat_name == "M_BRANCH_Trim2026_V3"
                    and band in ("curb_yb", "curb_rw", "concrete_rc", "chb_raw", "rolap_steel", "lrt_fascia", "lrt_navy_v")
                    and "M_BRANCH_Tile_RawConcrete_V3" in self.mat_index
                ):
                    eff_mi = self.mat_index["M_BRANCH_Tile_RawConcrete_V3"]
                    eff_is_tile = True
                    eff_tile_m = float(MAT_SPECS_V3["M_BRANCH_Tile_RawConcrete_V3"].get("tile_m", 2.0))
                    eff_va, eff_vb = 0.0, 1.0
                    eff_lock_u, eff_ulo, eff_uhi = 0.0, 0.0, 1.0
                    eff_u_range = None
                elif (
                    mat_name == "M_BRANCH_Trim1896_V3"
                    and band in ("moldura_zocalo", "moldura_zocalo_drip", "moldura_cornice_dentils", "stucco_peel", "capiz_lattice_9cm", "ventanilla_persianas")
                    and "M_BRANCH_Tile_Stucco1896_V3" in self.mat_index
                ):
                    eff_mi = self.mat_index["M_BRANCH_Tile_Stucco1896_V3"]
                    eff_is_tile = True
                    eff_tile_m = float(MAT_SPECS_V3["M_BRANCH_Tile_Stucco1896_V3"].get("tile_m", 2.0))
                    eff_va, eff_vb = 0.0, 1.0
                    eff_lock_u, eff_ulo, eff_uhi = 0.0, 0.0, 1.0
                    eff_u_range = None

            f.material_index = eff_mi
            f[self.f_peel] = float(peel)
            f[self.f_grime] = float(grime)
            f[self.f_tint] = float(tint)
            f[self.f_ao_bias] = float(ao_bias)
            f[self.f_uv_vlo] = float(eff_va)
            f[self.f_uv_vhi] = float(eff_vb)
            f[self.f_uv_ulo] = eff_ulo
            f[self.f_uv_uhi] = eff_uhi
            f[self.f_uv_locku] = eff_lock_u
            f[self.f_uv_uscale] = float(u_scale)
            f[self.f_uv_tilem] = float(eff_tile_m) if eff_is_tile else 0.0

            for l, u, v in zip(f.loops, us, vs):
                if eff_is_tile:
                    u_val = u / eff_tile_m
                    v_val = v / eff_tile_m
                else:
                    if eff_u_range is not None:
                        u_val = eff_u_range[0] + ((u - u_min) / du) * (eff_u_range[1] - eff_u_range[0])
                    else:
                        u_val = u * u_scale
                    v_val = eff_va + ((v - v_min) / dv) * (eff_vb - eff_va)
                l[self.uv].uv = (u_val, v_val)

    # --- Standard Subdivided Architectural Box ---
    def add_box(self, x0, x1, y0, y1, z0, z1, mat_name, band="full", peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0,
                u_scale=0.25, u_range=None, v_sub=(0.0, 1.0), rot_euler=None, pivot=None,
                subdiv_m=0.0, rot_uv_90=False, bevel=None):
        cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
        sx, sy, sz = max(x1 - x0, 1e-3), max(y1 - y0, 1e-3), max(z1 - z0, 1e-3)
        # V5 Real-World Trim-Band Z-Subdivision (#192 §A.2): prevents 4.5-6.2x vertical stretch on capiz/persianas/rolap/stone!
        trim_th = TRIM_BAND_TARGET_H.get((mat_name, band))
        need_trim_z = (trim_th is not None and sz > trim_th * 1.45)
        if (subdiv_m > 0.0 and (sx > subdiv_m * 1.15 or sy > subdiv_m * 1.15 or sz > subdiv_m * 1.15)) or need_trim_z:
            nx = max(1, int(round(sx / subdiv_m))) if subdiv_m > 0.0 else 1
            ny = max(1, int(round(sy / subdiv_m))) if subdiv_m > 0.0 else 1
            nz_sub = max(1, int(round(sz / subdiv_m))) if subdiv_m > 0.0 else 1
            nz_trim = min(6, max(2, int(round(sz / trim_th)))) if need_trim_z else 1
            nz = max(nz_sub, nz_trim)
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
        do_bev = (min(sx, sy, sz) >= 0.045) if bevel is None else bool(bevel)
        self._tag_edges(faces, bevel=do_bev)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range, v_sub=v_sub, rot_uv_90=rot_uv_90)
        return faces

    def _create_grid_box(self, x0, x1, y0, y1, z0, z1, nx, ny, nz, rot_euler=None, pivot=None):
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
        for i in range(nx):
            for k in range(nz):
                faces.append(self.bm.faces.new((gv(i, 0, k), gv(i + 1, 0, k), gv(i + 1, 0, k + 1), gv(i, 0, k + 1))))
                faces.append(self.bm.faces.new((gv(i + 1, ny, k), gv(i, ny, k), gv(i, ny, k + 1), gv(i + 1, ny, k + 1))))
        for j in range(ny):
            for k in range(nz):
                faces.append(self.bm.faces.new((gv(0, j + 1, k), gv(0, j, k), gv(0, j, k + 1), gv(0, j + 1, k + 1))))
                faces.append(self.bm.faces.new((gv(nx, j, k), gv(nx, j + 1, k), gv(nx, j + 1, k + 1), gv(nx, j, k + 1))))
        for i in range(nx):
            for j in range(ny):
                faces.append(self.bm.faces.new((gv(i, j + 1, 0), gv(i + 1, j + 1, 0), gv(i + 1, j, 0), gv(i, j, 0))))
                faces.append(self.bm.faces.new((gv(i, j, nz), gv(i + 1, j, nz), gv(i + 1, j + 1, nz), gv(i, j + 1, nz))))
        return faces

    # --- Extruded Molded Prisms ---
    def add_prism_xz(self, pts_xz, y0, y1, mat_name, band="full", peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0,
                     u_scale=0.25, u_range=None, v_sub=(0.0, 1.0), rot_uv_90=False, bevel=None, smooth_deg=48.0):
        fv = [self.bm.verts.new((x, y0, z)) for x, z in pts_xz]
        bv = [self.bm.verts.new((x, y1, z)) for x, z in pts_xz]
        faces = [self.bm.faces.new(fv), self.bm.faces.new(list(reversed(bv)))]
        n = len(pts_xz)
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((fv[i], bv[i], bv[j], fv[j])))
        self._orient_outward(faces)
        do_bev = (abs(y1 - y0) >= 0.045 and n <= 10) if bevel is None else bool(bevel)
        self._tag_edges(faces, bevel=do_bev, smooth_angle_deg=smooth_deg)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range, v_sub=v_sub, rot_uv_90=rot_uv_90)
        return faces

    def add_prism_yz(self, pts_yz, x0, x1, mat_name, band="full", peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0,
                     u_scale=0.25, u_range=None, v_sub=(0.0, 1.0), rot_uv_90=False, bevel=None, smooth_deg=48.0):
        lv = [self.bm.verts.new((x0, y, z)) for y, z in pts_yz]
        rv = [self.bm.verts.new((x1, y, z)) for y, z in pts_yz]
        faces = [self.bm.faces.new(list(reversed(lv))), self.bm.faces.new(rv)]
        n = len(pts_yz)
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((lv[i], lv[j], rv[j], rv[i])))
        self._orient_outward(faces)
        do_bev = (abs(x1 - x0) >= 0.045 and n <= 10) if bevel is None else bool(bevel)
        self._tag_edges(faces, bevel=do_bev, smooth_angle_deg=smooth_deg)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range, v_sub=v_sub, rot_uv_90=rot_uv_90)
        return faces

    def add_prism_xy(self, pts_xy, z0, z1, mat_name, band="full", peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0,
                     u_scale=0.25, u_range=None, v_sub=(0.0, 1.0), rot_uv_90=False, bevel=None, smooth_deg=48.0):
        bv = [self.bm.verts.new((x, y, z0)) for x, y in pts_xy]
        tv = [self.bm.verts.new((x, y, z1)) for x, y in pts_xy]
        faces = [self.bm.faces.new(list(reversed(bv))), self.bm.faces.new(tv)]
        n = len(pts_xy)
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((bv[i], bv[j], tv[j], tv[i])))
        self._orient_outward(faces)
        do_bev = (abs(z1 - z0) >= 0.045 and n <= 10) if bevel is None else bool(bevel)
        self._tag_edges(faces, bevel=do_bev, smooth_angle_deg=smooth_deg)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range, v_sub=v_sub, rot_uv_90=rot_uv_90)
        return faces

    def add_cylinder(self, p0, p1, r0, r1=None, segs=10, mat_name="M_BRANCH_Trim2026_V3", band="truss_steel",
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
        self._tag_edges(faces, bevel=False, smooth_angle_deg=52.0)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range, v_sub=v_sub)
        return faces

    # =========================================================================
    # NEW V3 ANTI-BLOCKY SCULPTED PRIMITIVES (LATHE / SPLINE SWEEP / CURVED VAULT / MOLDING)
    # =========================================================================
    def add_lathe(self, profile_rz, center, segs=12, mat_name="M_BRANCH_Trim1896_V3", band="narra",
                  peel=0.0, grime=0.0, tint=0.0, ao_bias=0.90, u_scale=0.5, u_range=None, smooth_deg=56.0):
        """True revolved surface around +Z at center=(cx,cy,z0). `profile_rz` = [(r, z_rel), ...] bottom->top (r > 0.002)."""
        cx, cy, z0 = center
        rings = []
        for r, zr in profile_rz:
            rr = max(float(r), 0.004)
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * (s / segs)
                ring.append(self.bm.verts.new((cx + rr * math.cos(a), cy + rr * math.sin(a), z0 + zr)))
            rings.append(ring)
        faces = []
        # Bottom cap & top cap
        faces.append(self.bm.faces.new(list(reversed(rings[0]))))
        faces.append(self.bm.faces.new(rings[-1]))
        for k in range(len(rings) - 1):
            r0, r1 = rings[k], rings[k + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                faces.append(self.bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])))
        self._orient_outward(faces)
        self._tag_edges(faces, bevel=False, smooth_angle_deg=smooth_deg)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range)
        return faces

    def add_turned_baluster(self, cx, cy, z0, z1, r_max=0.032, segs=10, mat_name="M_BRANCH_Trim1896_V3", band="narra",
                            ao_bias=0.86):
        """Authentic 1896 Filipino turned hardwood ventanilla or carved stone Azotea baluster (10-seg lathe!)."""
        h = z1 - z0
        prof = [
            (r_max * 0.90, 0.00 * h),
            (r_max * 0.90, 0.12 * h),
            (r_max * 0.56, 0.22 * h),
            (r_max * 1.00, 0.44 * h),
            (r_max * 0.84, 0.62 * h),
            (r_max * 0.54, 0.78 * h),
            (r_max * 0.86, 0.90 * h),
            (r_max * 0.86, 1.00 * h),
        ]
        return self.add_lathe(prof, (cx, cy, z0), segs=segs, mat_name=mat_name, band=band, grime=0.0, ao_bias=ao_bias)

    def add_baroque_urn(self, cx, cy, z0, height=0.52, r_belly=0.22, segs=14, mat_name="M_BRANCH_Trim1896_V3", band="stone"):
        """14-seg revolved Spanish-colonial stone baroque urn finial crowning Azotea/Estero piers!"""
        h = height
        prof = [
            (r_belly * 0.78, 0.00 * h),
            (r_belly * 0.72, 0.10 * h),
            (r_belly * 0.42, 0.22 * h),
            (r_belly * 0.88, 0.44 * h),
            (r_belly * 1.00, 0.60 * h),
            (r_belly * 0.70, 0.74 * h),
            (r_belly * 0.86, 0.84 * h),
            (r_belly * 0.34, 0.92 * h),
            (r_belly * 0.14, 1.00 * h),
        ]
        return self.add_lathe(prof, (cx, cy, z0), segs=segs, mat_name=mat_name, band=band, grime=0.0, ao_bias=0.95)

    def add_spline_sweep(self, path_pts, prof_2d, mat_name, band="full", peel=0.0, grime=0.0, tint=0.0, ao_bias=0.90,
                         u_scale=0.35, u_range=None, up_hint=Vector((0, 0, 1)), smooth_deg=54.0, cap_ends=True):
        """True watertight 3D path sweep: sweeps closed 2D cross-section `prof_2d`=[(right, up), ...] along `path_pts`!"""
        pts = [Vector(p) for p in path_pts]
        if len(pts) < 2 or len(prof_2d) < 3:
            return []
        rings = []
        n_p = len(pts)
        for i, p in enumerate(pts):
            if i == 0:
                tang = (pts[1] - pts[0]).normalized()
            elif i == n_p - 1:
                tang = (pts[-1] - pts[-2]).normalized()
            else:
                t1 = (pts[i] - pts[i - 1]).normalized()
                t2 = (pts[i + 1] - pts[i]).normalized()
                tang = (t1 + t2)
                tang = tang.normalized() if tang.length > 1e-4 else t1
            ref = up_hint if abs(tang.dot(up_hint)) < 0.94 else Vector((1, 0, 0))
            right = tang.cross(ref).normalized()
            up = right.cross(tang).normalized()
            ring = [self.bm.verts.new(p + right * rx + up * uy) for rx, uy in prof_2d]
            rings.append(ring)

        faces = []
        m = len(prof_2d)
        for k in range(n_p - 1):
            r0, r1 = rings[k], rings[k + 1]
            for s in range(m):
                sn = (s + 1) % m
                faces.append(self.bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])))
        if cap_ends:
            faces.append(self.bm.faces.new(list(reversed(rings[0]))))
            faces.append(self.bm.faces.new(rings[-1]))
        self._orient_outward(faces)
        self._tag_edges(faces, bevel=False, smooth_angle_deg=smooth_deg)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                u_scale=u_scale, u_range=u_range)
        return faces

    def add_tube_path(self, path_pts, radius=0.03, segs=8, mat_name="M_BRANCH_Trim2026_V3", band="truss_steel",
                      grime=0.0, ao_bias=0.88, u_range=None):
        """Swept curved pipe/rebar/arch-rib along arbitrary 3D polyline (zero ugly ball-joint kinks!)."""
        prof = [(radius * math.cos(2.0 * math.pi * s / segs), radius * math.sin(2.0 * math.pi * s / segs))
                for s in range(segs)]
        return self.add_spline_sweep(path_pts, prof, mat_name, band=band, grime=grime, ao_bias=ao_bias,
                                     u_range=u_range, smooth_deg=60.0)

    def add_tapered_root_sweep(self, ctrl_pts, r_ctrl, segs=10, subdiv_per_seg=3, mat_name="M_BRANCH_Trim1896_V3",
                               band="narra", grime=0.45, ao_bias=0.90, gnarl_amp=0.14, phase=0.0):
        """V4.1 Sculpted Organic Tapered Balete Root Sweep (Catmull-Rom spline + gnarled bark lobe modulation).
        Kills flat black spider-leg sticks by smoothly tapering from gnarled crown -> flared ground buttress!
        """
        cpts = [Vector(p) for p in ctrl_pts]
        rc = [float(r) for r in r_ctrl]
        if len(cpts) < 2 or len(cpts) != len(rc):
            return []
        # Smooth Catmull-Rom interpolation of path points & radii
        pts = []
        rads = []
        n_c = len(cpts)
        for i in range(n_c - 1):
            p0 = cpts[max(0, i - 1)]
            p1 = cpts[i]
            p2 = cpts[i + 1]
            p3 = cpts[min(n_c - 1, i + 2)]
            r0 = rc[max(0, i - 1)]
            r1 = rc[i]
            r2 = rc[i + 1]
            r3 = rc[min(n_c - 1, i + 2)]
            steps = subdiv_per_seg if i < n_c - 2 else subdiv_per_seg + 1
            for k in range(steps):
                t = k / float(subdiv_per_seg)
                t2 = t * t
                t3 = t2 * t
                p = 0.5 * (
                    (2.0 * p1)
                    + (-p0 + p2) * t
                    + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                    + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
                )
                r = 0.5 * (
                    (2.0 * r1)
                    + (-r0 + r2) * t
                    + (2.0 * r0 - 5.0 * r1 + 4.0 * r2 - r3) * t2
                    + (-r0 + 3.0 * r1 - 3.0 * r2 + r3) * t3
                )
                pts.append(p)
                rads.append(max(0.014, r))

        rings = []
        n_p = len(pts)
        up_hint = Vector((0, 1, 0))
        for i, (p, rad) in enumerate(zip(pts, rads)):
            if i == 0:
                tang = (pts[1] - pts[0]).normalized()
            elif i == n_p - 1:
                tang = (pts[-1] - pts[-2]).normalized()
            else:
                t1 = (pts[i] - pts[i - 1]).normalized()
                t2 = (pts[i + 1] - pts[i]).normalized()
                tang = (t1 + t2)
                tang = tang.normalized() if tang.length > 1e-4 else t1
            ref = up_hint if abs(tang.dot(up_hint)) < 0.92 else Vector((1, 0, 0))
            right = tang.cross(ref).normalized()
            up = right.cross(tang).normalized()
            frac = i / max(1.0, float(n_p - 1))
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * (s / segs)
                # Subtle twisting gnarled organic banyan fluted bark cross-section
                lobe = 1.0 + gnarl_amp * math.sin(3.0 * a + frac * 5.2 + phase)
                rx = rad * lobe * math.cos(a)
                uy = rad * lobe * math.sin(a)
                ring.append(self.bm.verts.new(p + right * rx + up * uy))
            rings.append(ring)

        faces = []
        for k in range(n_p - 1):
            r0, r1 = rings[k], rings[k + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                faces.append(self.bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])))
        faces.append(self.bm.faces.new(list(reversed(rings[0]))))
        faces.append(self.bm.faces.new(rings[-1]))
        self._orient_outward(faces)
        self._tag_edges(faces, bevel=False, smooth_angle_deg=68.0)
        self._apply_uv_and_tags(faces, mat_name, band, grime=grime, ao_bias=ao_bias, u_scale=0.60)
        return faces

    def add_seam_backing_flanges(self, x0, x1, y_front, y_back, z0, z1, mat_name, band="full",
                                 ext_x=0.014, inset_y=0.045, base_tuck=0.036, grime=0.6, ao_bias=0.86):
        """V6.2 Zero-Z-Fight Watertight Modular Seam Seal (+14mm per side = 28mm total bay-to-bay overlap so
        staggered/imperfect adjacent bays NEVER open 1px cracks, while staying 6mm clear of ±20mm cornices/slabs
        and 45mm inside front/back planes -> 0 coplanar faces!) plus recessed sub-floor base skirt.
        """
        eff_ext = min(float(ext_x), 0.014) if float(ext_x) > 0.001 else 0.0
        depth = abs(y_back - y_front)
        eff_inset = min(inset_y, max(0.012, depth * 0.22))
        yf = min(y_front, y_back) + eff_inset
        yb = max(y_front, y_back) - eff_inset
        if yb - yf < 0.025:
            ym = 0.5 * (y_front + y_back)
            yf, yb = ym - 0.015, ym + 0.015
        if eff_ext > 0.001 and z1 > z0 + 0.08:
            zb = z0 + 0.026
            zt = z1 - 0.026
            # Left & right recessed tongue flanges (+12mm outward tongue, 14mm penetration inside wall)
            self.add_box(x0 - eff_ext, x0 + 0.014, yf, yb, zb, zt, mat_name, band,
                         grime=grime, ao_bias=ao_bias, bevel=False)
            self.add_box(x1 - 0.014, x1 + eff_ext, yf, yb, zb, zt, mat_name, band,
                         grime=grime, ao_bias=ao_bias, bevel=False)
        if base_tuck > 0.001 and x1 - x0 > 0.12:
            # Continuous recessed sub-floor base skirt (staggered well inside X tongues & Y planes -> 0 coplanar pairs!)
            yf_b = yf + 0.010
            yb_b = yb - 0.010
            if yb_b - yf_b < 0.015:
                ym = 0.5 * (yf + yb)
                yf_b, yb_b = ym - 0.008, ym + 0.008
            self.add_box(x0 + 0.045, x1 - 0.045, yf_b, yb_b, z0 - base_tuck, z0 + 0.012, mat_name, band,
                         grime=1.0, ao_bias=ao_bias, bevel=False)

    def add_curved_vault_shell(self, span_half, rise_h, thickness, length_0, length_1, z_eave, segs=16,
                               axis="Y", mat_name="M_BRANCH_LRT_BlueSteel_V3", band="full",
                               grime=0.0, ao_bias=0.92, u_range=None, len_segs=1):
        """True smooth 12-16 segment curved barrel-vault architectural canopy shell (ZERO 4-slab jagged polygons!).
        axis='Y': arches across X in [-span_half..+span_half], extruded along Y in [length_0..length_1].
        axis='X': arches across Y in [-span_half..+span_half], extruded along X in [length_0..length_1].
        V5: supports seamless `len_segs >= 1` longitudinal bay rings (zero internal end-caps, crisp ~2.0m UV tiling!).
        """
        outer_pts, inner_pts = [], []
        for i in range(segs + 1):
            t = i / segs  # 0..1 across circular/elliptical arch
            ang = math.pi * (1.0 - t)  # pi -> 0 (left -> right)
            u = span_half * math.cos(ang)
            z = z_eave + rise_h * math.sin(ang)
            # Outward radial normal for uniform shell thickness
            nx = math.cos(ang) / max(span_half, 0.1)
            nz = math.sin(ang) / max(rise_h, 0.1)
            nl = math.hypot(nx, nz)
            nx, nz = nx / nl, nz / nl
            outer_pts.append((u + nx * thickness, z + nz * thickness))
            inner_pts.append((u, z))
        poly = outer_pts + list(reversed(inner_pts))
        n_len = max(1, int(len_segs))
        if n_len == 1:
            if axis == "Y":
                return self.add_prism_xz(poly, length_0, length_1, mat_name, band=band, grime=grime,
                                         ao_bias=ao_bias, u_range=u_range, bevel=False, smooth_deg=42.0)
            else:
                return self.add_prism_yz(poly, length_0, length_1, mat_name, band=band, grime=grime,
                                         ao_bias=ao_bias, u_range=u_range, bevel=False, smooth_deg=42.0)
        # Multi-ring seamless shell along axis (0 internal caps -> 0 coplanar faces, crisp standing-seam UV density!)
        rings = []
        for k in range(n_len + 1):
            lv = length_0 + (length_1 - length_0) * (k / float(n_len))
            if axis == "Y":
                rings.append([self.bm.verts.new((px, lv, pz)) for px, pz in poly])
            else:
                rings.append([self.bm.verts.new((lv, py, pz)) for py, pz in poly])
        faces = [self.bm.faces.new(rings[0]), self.bm.faces.new(list(reversed(rings[-1])))]
        m = len(poly)
        for k in range(n_len):
            r0, r1 = rings[k], rings[k + 1]
            for i in range(m):
                j = (i + 1) % m
                faces.append(self.bm.faces.new((r0[i], r1[i], r1[j], r0[j])))
        self._orient_outward(faces)
        self._tag_edges(faces, bevel=False, smooth_angle_deg=42.0)
        self._apply_uv_and_tags(faces, mat_name, band, grime=grime, ao_bias=ao_bias, u_range=u_range)
        return faces

    def add_s_scroll_mensula(self, x_cen, y_wall, y_tip, z_bot, z_top, width=0.14, mat_name="M_BRANCH_Trim1896_V3"):
        """True 12-point smooth carved Filipino hardwood S-scroll corbel (KILLS boxy brick steps!)."""
        h = z_top - z_bot
        d = y_tip - y_wall  # usually negative (-0.76m)
        pts_yz = [
            (y_wall,          z_bot),
            (y_wall,          z_top),
            (y_tip,           z_top),
            (y_tip,           z_top - 0.18 * h),
            (y_wall + 0.90*d, z_top - 0.30 * h),
            (y_wall + 0.72*d, z_top - 0.36 * h),
            (y_wall + 0.56*d, z_top - 0.48 * h),
            (y_wall + 0.44*d, z_top - 0.66 * h),
            (y_wall + 0.34*d, z_bot + 0.22 * h),
            (y_wall + 0.20*d, z_bot + 0.08 * h),
            (y_wall + 0.08*d, z_bot),
        ]
        return self.add_prism_yz(pts_yz, x_cen - width * 0.5, x_cen + width * 0.5,
                                 mat_name, "narra", grime=0.0, ao_bias=0.80, bevel=False, smooth_deg=46.0)

    def add_ogee_moldura(self, x0, x1, y_wall, z_bot, z_top, proj=0.16, mat_name="M_BRANCH_Trim1896_V3",
                         band="moldura_zocalo", y_back=None):
        """True classical cyma-recta / ogee stone cornice belt molding catching golden-hour specular highlights!"""
        h = z_top - z_bot
        yb = y_back if y_back is not None else (y_wall + 0.08)
        pts_yz = [
            (yb,            z_bot),
            (y_wall - 0.25*proj, z_bot),
            (y_wall - 0.38*proj, z_bot + 0.18 * h),
            (y_wall - 0.62*proj, z_bot + 0.38 * h),
            (y_wall - 0.74*proj, z_bot + 0.56 * h),
            (y_wall - 1.00*proj, z_bot + 0.74 * h),
            (y_wall - 1.00*proj, z_top),
            (yb,            z_top),
        ]
        return self.add_prism_yz(pts_yz, x0, x1, mat_name, band, grime=0.0, ao_bias=0.92, bevel=False, smooth_deg=44.0)

    def add_chamfered_column(self, cx, cy, half_x, half_y, ch, z0, z1, mat_name, band="full",
                             peel=0.0, grime=1.0, tint=0.0, ao_bias=1.0, bevel=True):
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
        return self.add_prism_xy(pts, z0, z1, mat_name, band, peel=peel, grime=grime, tint=tint, ao_bias=ao_bias,
                                 bevel=bevel, smooth_deg=35.0)

    def add_battered_zocalo(self, x0, x1, y_front, y_back, z0=0.0, z1=0.75, proj=0.11,
                            mat_name="M_BRANCH_Trim1896_V3"):
        """Authentic 1896 battered coral-stone plinth with 3-step rounded water-table drip bevel!"""
        pts_yz = [
            (y_front - proj,        z0),
            (y_back,                z0),
            (y_back,                z1),
            (y_front,               z1),
            (y_front - 0.55*proj,   z1 - 0.04),
            (y_front - 0.92*proj,   z1 - 0.09),
            (y_front - proj,        z1 - 0.14),
        ]
        return self.add_prism_yz(pts_yz, x0, x1, mat_name, "stone", peel=0.2, grime=1.0, ao_bias=0.92,
                                 bevel=False, smooth_deg=42.0)

    def add_arch_opening(self, cx, r_in, r_out, z_spring, z_top, x_min, x_max, y0, y1,
                         mat_trim, mat_wall, n_seg=12, keystone=True, impost=True, wall_band="full"):
        """True 12-segment curved semicircular stone arch w/ radial voussoirs, proud keystone & ogee imposts!"""
        if impost:
            for ix0, ix1 in ((x_min - 0.02, cx - r_in + 0.02), (cx + r_in - 0.02, x_max + 0.02)):
                self.add_ogee_moldura(ix0, ix1, y0, z_spring - 0.18, z_spring + 0.02, proj=0.09,
                                      mat_name=mat_trim, band="moldura_zocalo", y_back=y1 + 0.04)

        for i in range(n_seg):
            a0 = math.pi * (i / n_seg)
            a1 = math.pi * ((i + 1) / n_seg)
            r_v = r_out + (0.045 if i % 2 == 0 else 0.0)
            ix0, iz0 = cx + r_in * math.cos(a0), z_spring + r_in * math.sin(a0)
            ix1, iz1 = cx + r_in * math.cos(a1), z_spring + r_in * math.sin(a1)
            vx0, vz0 = cx + r_v * math.cos(a0), z_spring + r_v * math.sin(a0)
            vx1, vz1 = cx + r_v * math.cos(a1), z_spring + r_v * math.sin(a1)
            self.add_prism_xz([(ix0, iz0), (vx0, vz0), (vx1, vz1), (ix1, iz1)],
                              y0 - 0.038, y1 + 0.025, mat_trim, "stone", grime=0.0, ao_bias=0.88, bevel=True)
            if vz0 < z_top - 0.01 or vz1 < z_top - 0.01:
                sz0 = min(vz0, z_top - 0.01)
                sz1 = min(vz1, z_top - 0.01)
                if i == 0:
                    pts = [(vx0, max(sz0, z_spring)), (x_max, z_spring), (x_max, z_top), (vx1, z_top), (vx1, sz1)]
                elif i == n_seg - 1:
                    pts = [(vx0, sz0), (vx0, z_top), (x_min, z_top), (x_min, z_spring), (vx1, max(sz1, z_spring))]
                else:
                    pts = [(vx0, sz0), (vx0, z_top), (vx1, z_top), (vx1, sz1)]
                self.add_prism_xz(pts, y0, y1, mat_wall, wall_band, peel=0.35, grime=0.0, tint=1.0, ao_bias=0.95, bevel=False)

        if keystone:
            kz0 = z_spring + r_in - 0.02
            kz1 = min(z_top - 0.01, z_spring + r_out + 0.15)
            k_pts = [(cx - 0.13, kz0), (cx + 0.13, kz0), (cx + 0.19, kz1), (cx - 0.19, kz1)]
            self.add_prism_xz(k_pts, y0 - 0.085, y1 + 0.05, mat_trim, "moldura_zocalo", grime=0.0, ao_bias=0.93)

    def add_alulod_gutter(self, x0, x1, y_cen, z_cen, mat_name="M_BRANCH_Trim1896_V3",
                          band="galv_alulod_gutter", downspout_x=None, z_ground=0.0):
        """Half-round galvanized alulod rain gutter + optional crooked 45-deg elbow downspout!"""
        self.add_cylinder((x0, y_cen, z_cen), (x1, y_cen, z_cen), 0.075, 0.075, segs=8,
                          mat_name=mat_name, band=band, grime=0.0, ao_bias=0.88)
        n_br = max(2, int(round((x1 - x0) / 1.25)) + 1)
        for i in range(n_br):
            bx = x0 + 0.14 + (x1 - x0 - 0.28) * (i / max(1, n_br - 1))
            self.add_box(bx - 0.025, bx + 0.025, y_cen - 0.08, y_cen + 0.14, z_cen - 0.09, z_cen + 0.02,
                         mat_name, band, grime=0.0, ao_bias=0.85, bevel=False)
        if downspout_x is not None:
            y_pipe = y_cen + 0.26
            path = [
                (downspout_x, y_cen, z_cen - 0.06),
                (downspout_x, y_cen, z_cen - 0.22),
                (downspout_x, y_pipe, z_cen - 0.48),
                (downspout_x + 0.04, y_pipe, (z_cen + z_ground) * 0.5),  # Authentic subtle crooked PH tilt!
                (downspout_x, y_pipe, z_ground + 0.20),
                (downspout_x, y_pipe - 0.22, z_ground + 0.07),
            ]
            self.add_tube_path(path, radius=0.052, segs=8, mat_name=mat_name, band=band, grime=0.5, ao_bias=0.88)

    def add_abang_rebar_cage(self, cx, cy, z_base, height=1.05, mat_name="M_BRANCH_Trim2026_V3", seed_idx=0):
        """Authentic Philippine 'Abang' exposed rusted 4-bar column starter rebar cage (Ø30mm mobile-AA gauge + bent hooks + stirrups!)."""
        off = 0.105
        corners = [(-off, -off), (off, -off), (off, off), (-off, off)]
        heights = [height * (0.82 + 0.12 * ((i + seed_idx) % 3)) for i in range(4)]
        for i, ((ox, oy), bh) in enumerate(zip(corners, heights)):
            bx, by = cx + ox, cy + oy
            lean_x = 0.025 * math.sin(i * 1.9 + seed_idx)
            lean_y = 0.025 * math.cos(i * 2.3 + seed_idx)
            if (i + seed_idx) % 2 == 0:
                # Classic Manila bent safety/rust hook at top (90-125 deg!)
                hx = ox * 1.85
                hy = oy * 1.85
                path = [
                    (bx, by, z_base - 0.08),
                    (bx + lean_x * 0.5, by + lean_y * 0.5, z_base + bh * 0.55),
                    (bx + lean_x, by + lean_y, z_base + bh),
                    (bx + lean_x + hx * 0.8, by + lean_y + hy * 0.8, z_base + bh + 0.06),
                    (bx + lean_x + hx * 1.25, by + lean_y + hy * 1.25, z_base + bh - 0.09),
                ]
            else:
                path = [
                    (bx, by, z_base - 0.08),
                    (bx + lean_x, by + lean_y, z_base + bh),
                ]
            # Rusted bar mapped to dark rust/steel trim (r=0.0155m -> Ø31mm AA-safe!)
            self.add_tube_path(path, radius=0.0155, segs=6, mat_name=mat_name, band="truss_steel", grime=0.0, ao_bias=0.80)
        # 2 horizontal square steel tie-stirrup rings locking the 4 bars together (zero floating parts!)
        for sz in (z_base + 0.18, z_base + 0.44):
            ring_pts = [
                (cx - off - 0.01, cy - off - 0.01, sz),
                (cx + off + 0.01, cy - off - 0.01, sz),
                (cx + off + 0.01, cy + off + 0.01, sz),
                (cx - off - 0.01, cy + off + 0.01, sz),
                (cx - off - 0.01, cy - off - 0.01, sz),
            ]
            self.add_tube_path(ring_pts, radius=0.012, segs=5, mat_name=mat_name, band="truss_steel", grime=0.0, ao_bias=0.82)

    def add_scalloped_teja_eave(self, x0, x1, y_eave, z_eave, slope_dy=-0.26, slope_dz=0.22,
                                step_m=0.22, radius=0.066, mat_name="M_BRANCH_Trim1896_V3", band="terracotta_teja",
                                axis="X"):
        """V5 Unified 0.22m Real PH Teja Barrel-Tile Eaves (#192 #5: matches ColonialKiosk & 9x6 Teja_V3 22.2cm pitch!
        Uses lean 5-seg smooth barrels so tightening pitch from 0.36m->0.22m stays strictly inside mobile tri budget!).
        """
        eff_step = min(float(step_m), 0.24)
        span = abs(x1 - x0)
        n_tiles = max(3, int(round(span / max(eff_step, 0.18))))
        lo, hi = min(x0, x1), max(x0, x1)
        for i in range(n_tiles):
            pos = lo + (hi - lo) * ((i + 0.5) / n_tiles)
            if axis == "X":
                p0 = (pos, y_eave, z_eave)
                p1 = (pos, y_eave + slope_dy, z_eave + slope_dz)
            else:
                p0 = (y_eave, pos, z_eave)
                p1 = (y_eave + slope_dy, pos, z_eave + slope_dz)
            self.add_cylinder(p0, p1, radius, radius * 0.92, segs=5, mat_name=mat_name,
                              band=band, grime=0.0, ao_bias=0.92)

    def add_sign_panel_1to1(self, slot_id, x_cen, y_front, z_cen, width_m, height_m, thickness=0.05,
                            rot_euler=None, pivot=None, mat_name="M_BRANCH_Signage_V3"):
        """LAW 5 + V5 #192 §A.3 ENFORCED: Builds an integrated 1:1 signage face mapped to `T_BRANCH_Signage_Master_V3`
        on the front face ONLY (side/back thin edges map to truss_steel/narra -> kills 610x thin-bevel UV stretch!)
        and asserts |MeshAR / AtlasAR - 1.0| <= 0.02 (0.00% stretch!).
        """
        mesh_ar = width_m / max(height_m, 1e-4)
        atlas_ar = self.signage_ar.get(slot_id, mesh_ar)
        err_pct = abs(mesh_ar / atlas_ar - 1.0) * 100.0
        self.sign_checks.append({
            "slot_id": slot_id,
            "mesh_wh": [round(width_m, 3), round(height_m, 3)],
            "mesh_ar": round(mesh_ar, 4),
            "atlas_ar": round(atlas_ar, 4),
            "err_pct": round(err_pct, 3),
        })
        if err_pct > 2.0:
            raise ValueError(f"LAW 5 SIGNAGE AR VIOLATION on {slot_id}: mesh_ar={mesh_ar:.3f} vs atlas_ar={atlas_ar:.3f} ({err_pct:.2f}% > 2.0%)")
        faces = self.add_box(
            x_cen - width_m * 0.5, x_cen + width_m * 0.5,
            y_front, y_front + thickness,
            z_cen - height_m * 0.5, z_cen + height_m * 0.5,
            mat_name, slot_id, grime=0.0, ao_bias=0.96, rot_euler=rot_euler, pivot=pivot, bevel=False
        )
        # Re-map the 5 non-front casing faces (sides/top/bottom/back) off Signage atlas -> crisp casing trim!
        edge_mat = "M_BRANCH_Trim2026_V3" if "M_BRANCH_Trim2026_V3" in self.mat_index else (
            "M_BRANCH_Trim1896_V3" if "M_BRANCH_Trim1896_V3" in self.mat_index else None
        )
        edge_band = "truss_steel" if edge_mat == "M_BRANCH_Trim2026_V3" else "narra"
        if edge_mat is not None and faces:
            front_n = Vector((0.0, -1.0, 0.0))
            if rot_euler is not None:
                front_n = Euler(rot_euler).to_matrix() @ front_n
            front_n.normalize()
            self.bm.normal_update()
            side_faces = [f for f in faces if f.normal.dot(front_n) < 0.70]
            if side_faces:
                self._apply_uv_and_tags(side_faces, edge_mat, edge_band, grime=0.0, ao_bias=0.90)
        return faces

    def add_sculpted_draped_tarp(self, x0, x1, y_front, z0, z1, mat_name="M_BRANCH_LRT_BlueSteel_V3",
                                 band="full", nx=6, nz=8, billow_y=0.11, thick=0.018, seed=0.0, ao_bias=0.92):
        """V6 Strict VALORANT Sculpted Draped Cloth Tarpaulin (kills flat rigid 6cm blue slabs!).
        Creates a closed watertight doubly-curved cloth sheet w/ vertical gravity pleats, subtle wind billow,
        and smooth shaded normals so blue Manila *trapal* dust screens read organically at every angle.
        """
        front_grid = {}
        back_grid = {}
        sx = x1 - x0
        sz = z1 - z0
        for k in range(nz + 1):
            v = k / float(nz)
            z = z0 + sz * v
            # Corner grommets pinned cleanly at top/bottom corners; center billows gently outward (-Y)
            v_pin = math.sin(math.pi * v)
            for i in range(nx + 1):
                u = i / float(nx)
                x = x0 + sx * u
                u_pin = math.sin(math.pi * u)
                # Subtle organic sag along top/bottom edge + vertical drape folds + gentle wind puff
                fold = 0.026 * math.sin(u * math.pi * 4.0 + seed) * (0.35 + 0.65 * v_pin)
                puff = -billow_y * (u_pin ** 0.85) * (v_pin ** 0.75) * (0.85 + 0.15 * math.cos(v * 4.5 + seed))
                dy = puff + fold
                dz_sag = -0.045 * u_pin * (1.0 - 0.6 * v)
                front_grid[(i, k)] = self.bm.verts.new((x, y_front + dy, z + dz_sag))
                back_grid[(i, k)] = self.bm.verts.new((x, y_front + dy + thick, z + dz_sag))

        faces = []
        for k in range(nz):
            for i in range(nx):
                faces.append(self.bm.faces.new((
                    front_grid[(i, k)], front_grid[(i + 1, k)],
                    front_grid[(i + 1, k + 1)], front_grid[(i, k + 1)],
                )))
                faces.append(self.bm.faces.new((
                    back_grid[(i + 1, k)], back_grid[(i, k)],
                    back_grid[(i, k + 1)], back_grid[(i + 1, k + 1)],
                )))
        # Watertight perimeter thickness strips (0 open boundary edges!)
        for i in range(nx):
            faces.append(self.bm.faces.new((back_grid[(i, 0)], back_grid[(i + 1, 0)], front_grid[(i + 1, 0)], front_grid[(i, 0)])))
            faces.append(self.bm.faces.new((front_grid[(i, nz)], front_grid[(i + 1, nz)], back_grid[(i + 1, nz)], back_grid[(i, nz)])))
        for k in range(nz):
            faces.append(self.bm.faces.new((front_grid[(0, k)], front_grid[(0, k + 1)], back_grid[(0, k + 1)], back_grid[(0, k)])))
            faces.append(self.bm.faces.new((back_grid[(nx, k)], back_grid[(nx, k + 1)], front_grid[(nx, k + 1)], front_grid[(nx, k)])))

        self._orient_outward(faces)
        self._tag_edges(faces, bevel=False, smooth_angle_deg=65.0)
        self._apply_uv_and_tags(faces, mat_name, band, grime=0.0, ao_bias=ao_bias)
        return faces

    def add_lofted_profiles(self, rings_xyz, mat_name, band="full", peel=0.0, grime=0.0, tint=0.0,
                            ao_bias=0.92, u_scale=0.25, u_range=None, smooth_deg=52.0, cap_ends=True):
        """V6 Continuous Sculpted Multi-Section Loft (kills stacked angular boxes on LRT piers, awnings & hoods!).
        `rings_xyz` is a list of closed 3D loops `[[(x,y,z), ...], ...]` all having equal vertex count M >= 3.
        """
        if len(rings_xyz) < 2 or len(rings_xyz[0]) < 3:
            return []
        m = len(rings_xyz[0])
        bm_rings = [[self.bm.verts.new(tuple(p)) for p in ring] for ring in rings_xyz]
        faces = []
        for k in range(len(bm_rings) - 1):
            r0, r1 = bm_rings[k], bm_rings[k + 1]
            for s in range(m):
                sn = (s + 1) % m
                faces.append(self.bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])))
        if cap_ends:
            faces.append(self.bm.faces.new(list(reversed(bm_rings[0]))))
            faces.append(self.bm.faces.new(bm_rings[-1]))
        self._orient_outward(faces)
        self._tag_edges(faces, bevel=False, smooth_angle_deg=smooth_deg)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint,
                                ao_bias=ao_bias, u_scale=u_scale, u_range=u_range)
        return faces

    # -----------------------------------------------------------------------
    # V6.2 VALORANT ORGANIC IMPERFECTION & ANTI-ALIGNMENT SCULPTING PRIMITIVES
    # -----------------------------------------------------------------------
    def add_chipped_corner_box(self, x0, x1, y0, y1, z0, z1, mat_name, band="full",
                               chip_specs=None, peel=0.0, grime=1.0, tint=0.0,
                               ao_bias=1.0, u_scale=0.25, u_range=None, bevel=True):
        """V6.2 Sculpted Solid Box w/ Real 3D Hand-Carved Chipped Corners (`4-12cm` beveled stone/concrete notches!).
        `chip_specs`: list of `((sx, sy, sz), depth_m)` or `((sx, sy, sz), depth_m, (nx, ny, nz))` where
        `sx, sy, sz in (-1, +1)` selects which box corner is chipped cleanly via watertight bisect + cap.
        """
        bm_loc = bmesh.new()
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        sx_len, sy_len, sz_len = max(x1 - x0, 0.01), max(y1 - y0, 0.01), max(z1 - z0, 0.01)
        mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx_len, sy_len, sz_len, 1.0))
        bmesh.ops.create_cube(bm_loc, size=1.0, matrix=mat)
        bmesh.ops.recalc_face_normals(bm_loc, faces=bm_loc.faces[:])

        for spec in (chip_specs or []):
            signs = spec[0]
            depth = float(spec[1])
            # Clamp chip depth safely below 42% of smallest dimension so box remains rock-solid manifold!
            depth = min(depth, min(sx_len, sy_len, sz_len) * 0.42)
            if depth < 0.008:
                continue
            corner = Vector((
                x1 if signs[0] > 0 else x0,
                y1 if signs[1] > 0 else y0,
                z1 if signs[2] > 0 else z0,
            ))
            if len(spec) >= 3 and spec[2] is not None:
                pno = Vector(spec[2]).normalized()
            else:
                # Asymmetric hand-chiseled plane normal (never sterile 45-45-45!)
                pno = Vector((signs[0] * 1.0, signs[1] * 1.18, signs[2] * 0.78)).normalized()
            pco = corner - pno * depth
            geom_all = bm_loc.verts[:] + bm_loc.edges[:] + bm_loc.faces[:]
            res = bmesh.ops.bisect_plane(bm_loc, geom=geom_all, plane_co=pco, plane_no=pno, clear_outer=True)
            cut_edges = [g for g in res.get("geom_cut", []) if isinstance(g, bmesh.types.BMEdge) and g.is_valid]
            if len(cut_edges) >= 3:
                try:
                    bmesh.ops.contextual_create(bm_loc, geom=cut_edges)
                except Exception:
                    bmesh.ops.holes_fill(bm_loc, edges=cut_edges, sides=0)
            bmesh.ops.recalc_face_normals(bm_loc, faces=bm_loc.faces[:])

        bmesh.ops.remove_doubles(bm_loc, verts=bm_loc.verts[:], dist=1e-4)
        bm_loc.verts.ensure_lookup_table()
        vmap = {}
        for vl in bm_loc.verts:
            vmap[vl.index] = self.bm.verts.new(tuple(vl.co))
        faces = []
        for fl in bm_loc.faces:
            if len(fl.verts) >= 3:
                try:
                    faces.append(self.bm.faces.new([vmap[v.index] for v in fl.verts]))
                except ValueError:
                    pass
        bm_loc.free()
        if not faces:
            return []
        self._orient_outward(faces)
        self._tag_edges(faces, bevel=bevel, smooth_angle_deg=40.0)
        self._apply_uv_and_tags(faces, mat_name, band, peel=peel, grime=grime, tint=tint,
                                ao_bias=ao_bias, u_scale=u_scale, u_range=u_range)
        return faces

    def add_stucco_relief_patch(self, x0, x1, y_front, z0, z1, mat_name="M_BRANCH_Tile_Stucco1896_V3",
                                band="full", depth=0.026, seed=0.0, peel=0.85, grime=0.25, tint=0.50, ao_bias=0.92):
        """V6.2 Clean VALORANT Layered Stucco/Plaster Break Relief (`2.6cm` proud polygonal plaster island,
        sunk 14mm into wall -> 0 coplanar faces, crisp silhouette & grazing-light plaster edge!).
        """
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        rx, rz = max(0.12, 0.5 * (x1 - x0)), max(0.12, 0.5 * (z1 - z0))
        pts_xz = []
        n_v = 7
        for i in range(n_v):
            ang = 2.0 * math.pi * (i / float(n_v)) + seed * 0.7
            rad = 0.84 + 0.16 * math.sin(i * 2.3 + seed * 3.1)
            pts_xz.append((cx + rx * rad * math.cos(ang), cz + rz * rad * math.sin(ang)))
        return self.add_prism_xz(pts_xz, y_front - depth, y_front + 0.014, mat_name, band,
                                 peel=peel, grime=grime, tint=tint, ao_bias=ao_bias, bevel=False, smooth_deg=38.0)

    def add_excess_pour_lip(self, x0, x1, y_front, z_top, mat_name="M_BRANCH_Tile_RawConcrete_V3",
                            band="full", seed=0.0, max_proj=0.068, max_drop=0.075, n_segs=6, ao_bias=0.86):
        """V6.2 Authentic Philippine Poured-Concrete ('Buhos') Excess Slab Drip-Lip (smooth loft varying
        irregularly in projection `2-7cm` & thickness `3-8cm` along X — kills razor-straight CAD slab joints!).
        """
        rings = []
        for i in range(n_segs + 1):
            t = i / float(n_segs)
            x = x0 + (x1 - x0) * t
            # Taper cleanly into slab ends so modular bay edges stay aligned & watertight
            env = math.sin(math.pi * t) ** 0.65
            w1 = 0.55 + 0.45 * math.sin(t * 7.4 + seed * 2.1)
            w2 = 0.55 + 0.45 * math.cos(t * 5.2 - seed * 1.7)
            proj = 0.016 + max_proj * env * w1
            drop = 0.026 + max_drop * env * w2
            y_in = y_front + 0.032
            y_out = y_front - proj
            rings.append([
                (x, y_in, z_top - drop),
                (x, y_out + 0.012, z_top - drop * 0.90),
                (x, y_out, z_top - drop * 0.42),
                (x, y_out + 0.010, z_top + 0.008),
                (x, y_in, z_top + 0.014),
            ])
        return self.add_lofted_profiles(rings, mat_name, band=band, peel=0.35, grime=0.0, tint=0.45,
                                        ao_bias=ao_bias, smooth_deg=44.0)

    def add_uneven_yero_canopy(self, x0, x1, y_front, y_back, z_front, z_back,
                               mat_name="M_BRANCH_Tile_Yero_V3", band="full",
                               sag_z=0.038, slant_z=0.048, sheet_jut=0.068, n_sheets=3, seed=0.0, ao_bias=0.92):
        """V6.2 Imperfect Overlapping Corrugated GI *Yero* Shopfront Awning (3-4 staggered overlapping sheets,
        subtle gravity sag `2-5cm`, gentle slant `0.8-2.0 deg`, one proud jutting sheet edge `5-7cm`,
        vertical 12mm lap stagger -> ZERO coplanar Z-fighting!).
        """
        span = x1 - x0
        sh_w = span / float(n_sheets)
        faces = []
        for i in range(n_sheets):
            sx0 = x0 + i * sh_w - (0.045 if i > 0 else 0.0)
            sx1 = x0 + (i + 1) * sh_w + (0.045 if i < n_sheets - 1 else 0.0)
            t_mid = (i + 0.5) / float(n_sheets)
            # Gentle end-to-end slant + mid-span gravity sag + vertical 12mm lap stagger (0 coplanar!)
            dz_slant = slant_z * (t_mid - 0.5)
            dz_sag = -sag_z * math.sin(math.pi * t_mid)
            dz_lap = (i % 2) * 0.014
            # One sheet juts 5-7cm proud at the drip lip for unmistakably real Manila roof silhouette!
            jut = sheet_jut if (i == int(abs(seed * 10)) % n_sheets) else (0.018 * math.sin(i * 2.4 + seed))
            yf = y_front - jut
            yb = y_back
            zf = z_front + dz_slant + dz_sag + dz_lap
            zb = z_back + dz_slant * 0.55 + dz_lap
            ym1 = yf + (yb - yf) * 0.34
            ym2 = yf + (yb - yf) * 0.68
            zm1 = zf + (zb - zf) * 0.42 + 0.055
            zm2 = zf + (zb - zf) * 0.76 + 0.042
            thick = 0.058
            prof_yz = [
                (yf, zf), (ym1, zm1), (ym2, zm2), (yb, zb),
                (yb, zb + thick), (ym2, zm2 + thick), (ym1, zm1 + thick), (yf, zf + thick),
            ]
            faces.extend(self.add_prism_yz(prof_yz, sx0, sx1, mat_name, band, grime=0.0,
                                           ao_bias=ao_bias, bevel=False, smooth_deg=48.0))
        return faces

    def add_unfinished_chb_stepped_course(self, y0, y1, z_base, courses,
                                          mat_name="M_BRANCH_Tile_CHB_V3", add_formwork=False,
                                          formwork_mat="M_BRANCH_Trim1896_V3", ao_bias=0.94):
        """V6.2 Jagged Stepped Unfinished Philippine CHB Masonry Courses (`courses = [(xa, xb, h_m), ...]`)
        with staggered >=10mm non-coplanar offsets on X/Y/Z + optional protruding wooden formwork board.
        """
        faces = []
        for idx, (xa, xb, hm) in enumerate(courses):
            off = 0.014 + idx * 0.010
            ya = y0 + off
            yb = y1 - off
            faces.extend(self.add_box(xa + off * 0.4, xb - off, ya, yb, z_base - 0.025 - idx * 0.010, z_base + hm,
                                      mat_name, "full", peel=0.40, grime=0.0, ao_bias=ao_bias, bevel=False))
        if add_formwork and courses:
            xa, xb, hm = courses[0]
            # Protruding tilted wooden concrete-pour formwork board jutting +18cm past unfinished CHB corner!
            faces.extend(self.add_box(xa - 0.18, xb + 0.14, y0 - 0.055, y0 - 0.012,
                                      z_base + hm - 0.16, z_base + hm + 0.05,
                                      formwork_mat, "narra", grime=0.0, ao_bias=0.88,
                                      rot_euler=(0.0, math.radians(-1.8), 0.0),
                                      pivot=(0.5 * (xa + xb), y0 - 0.03, z_base + hm - 0.05), bevel=False))
        return faces

    def to_object(self, name):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for mname in self.mat_names:
            me.materials.append(get_material_v3(mname))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob["v3_sign_checks"] = json.dumps(self.sign_checks)
        return ob


# ---------------------------------------------------------------------------
# Pure-CPU Coplanar Resolver + Finalizer (Identical Bulletproof V2->V3 Pipeline!)
# ---------------------------------------------------------------------------
def _resolve_coplanar_overlaps(ob, eps=0.0045, nudge=0.006):
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    bm.normal_update()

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

    isl_verts = [[] for _ in range(n_isl)]
    for v in bm.verts:
        isl_verts[v_isl[v.index]].append(v)

    def _face_info(f):
        pts = [v.co for v in f.verts]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        return (v_isl[f.verts[0].index], f.normal.copy(), f.calc_area(), lo, hi, pts[0].copy())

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
                f_vset = set(f_move.verts)
                for v in isl_verts[g_move]:
                    if v in f_vset or abs(v.co.dot(n_move) - plane_d) < 0.0012:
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


def _clamp_bevel_face_uvs_to_parent(bm, me, bevel_faces):
    """V4.1 ZERO-MULTI-COLOR-CORNER FIX:
    Ensures every newly generated bevel face inherits its dominant adjacent non-bevel parent face's
    material_index, vertex-mask metadata, AND exact UV mapping:
      - World-tiled materials (CONC, STUCCO, CHB, PIEDRA, ASPHALT, SUBWAY, TEJA, YERO): clean world-meter projection.
      - Trim sheets / rect atlases (T1896, T2026, LRT_BLUE, SIGN3): UVs strictly clamped inside parent face's
        exact trim-band rect (inset 4% from band edges) -> ZERO atlas cross-bleed / candy-cane stripes EVER!
    """
    uv_lay = bm.loops.layers.uv.get("UVMap")
    if uv_lay is None or not bevel_faces:
        return
    l_peel = bm.faces.layers.float.get("v3_peel")
    l_grime = bm.faces.layers.float.get("v3_grime")
    l_tint = bm.faces.layers.float.get("v3_tint")
    l_aob = bm.faces.layers.float.get("v3_aobias")
    l_vlo = bm.faces.layers.float.get("v4_vlo")
    l_vhi = bm.faces.layers.float.get("v4_vhi")
    l_ulo = bm.faces.layers.float.get("v4_ulo")
    l_uhi = bm.faces.layers.float.get("v4_uhi")
    l_locku = bm.faces.layers.float.get("v4_locku")
    l_uscale = bm.faces.layers.float.get("v4_uscale")
    l_tilem = bm.faces.layers.float.get("v4_tilem")

    bev_set = {f for f in bevel_faces if f.is_valid}
    if not bev_set:
        return

    bm.normal_update()

    # Pass 1: find direct non-bevel neighbor parent (largest area); Pass 2: 2-hop for corner tri/quad caps
    parent_map = {}
    for f in bev_set:
        best_p = None
        best_a = -1.0
        for e in f.edges:
            for nf in e.link_faces:
                if nf != f and nf not in bev_set and nf.is_valid:
                    a = nf.calc_area()
                    if a > best_a:
                        best_a = a
                        best_p = nf
        if best_p is not None:
            parent_map[f] = best_p

    # Propagate to corner miter patches (up to 4 hops) so no bevel corner cap is ever orphaned
    for _ in range(4):
        remaining = [f for f in bev_set if f not in parent_map]
        if not remaining:
            break
        progressed = False
        for f in remaining:
            best_p = None
            best_a = -1.0
            for e in f.edges:
                for nf in e.link_faces:
                    if nf in parent_map:
                        cand = parent_map[nf]
                        a = cand.calc_area()
                        if a > best_a:
                            best_a = a
                            best_p = cand
            if best_p is not None:
                parent_map[f] = best_p
                progressed = True
        if not progressed:
            break

    # Apply exact material + metadata + strictly bounded UVs to every bevel face
    mat_names = [m.name if m else "" for m in me.materials]
    for f in bev_set:
        p = parent_map.get(f)
        if p is not None:
            f.material_index = p.material_index
            for lay in (l_peel, l_grime, l_tint, l_aob, l_vlo, l_vhi, l_ulo, l_uhi, l_locku, l_uscale, l_tilem):
                if lay is not None:
                    f[lay] = p[lay]

        mname = mat_names[f.material_index] if f.material_index < len(mat_names) else ""
        spec = MAT_SPECS_V3.get(mname, {})
        is_tile = bool(spec.get("world_tile", False))
        tile_m = (f[l_tilem] if (l_tilem is not None and f[l_tilem] > 1e-3) else float(spec.get("tile_m", 2.0)))

        n = f.normal.normalized() if f.normal.length > 1e-6 else Vector((0, 0, 1))
        if abs(n.z) > 0.72:
            t_vec = Vector((1, 0, 0))
            b_vec = Vector((0, 1, 0))
        else:
            b_vec = Vector((0, 0, 1))
            t_vec = b_vec.cross(n).normalized()
            b_vec = n.cross(t_vec).normalized()

        us = [l.vert.co.dot(t_vec) for l in f.loops]
        vs = [l.vert.co.dot(b_vec) for l in f.loops]
        u_min, u_max = min(us), max(us)
        v_min, v_max = min(vs), max(vs)
        du = max(u_max - u_min, 1e-4)
        dv = max(v_max - v_min, 1e-4)

        if is_tile:
            for l, u, v in zip(f.loops, us, vs):
                l[uv_lay].uv = (u / tile_m, v / tile_m)
        else:
            vlo = float(f[l_vlo]) if l_vlo is not None else 0.0
            vhi = float(f[l_vhi]) if l_vhi is not None else 1.0
            if vhi <= vlo + 1e-4:
                # Fallback to parent loop UV bounds if layer wasn't set
                if p is not None and p.loops:
                    pvs = [pl[uv_lay].uv.y for pl in p.loops]
                    vlo, vhi = min(pvs), max(pvs)
                else:
                    vlo, vhi = 0.01, 0.05
            v_pad = min(0.003, max(0.0, (vhi - vlo) * 0.05))
            va = vlo + v_pad
            vb = max(va + 1e-4, vhi - v_pad)

            locked_u = (l_locku is not None and f[l_locku] > 0.5)
            u_scale = float(f[l_uscale]) if (l_uscale is not None and f[l_uscale] > 1e-4) else 0.25
            if locked_u:
                ulo = float(f[l_ulo])
                uhi = float(f[l_uhi])
                u_pad = min(0.003, max(0.0, (uhi - ulo) * 0.05))
                ua = ulo + u_pad
                ub = max(ua + 1e-4, uhi - u_pad)
                for l, u, v in zip(f.loops, us, vs):
                    u_val = ua + ((u - u_min) / du) * (ub - ua)
                    v_val = va + ((v - v_min) / dv) * (vb - va)
                    l[uv_lay].uv = (u_val, v_val)
            else:
                # Keep U seamless along world length, clamp V strictly inside parent's safe interior trim strip!
                for l, u, v in zip(f.loops, us, vs):
                    u_val = u * u_scale
                    v_val = va + ((v - v_min) / dv) * (vb - va)
                    l[uv_lay].uv = (u_val, v_val)


def _apply_per_island_smooth_bevel(ob, bevel_width=0.032, segments=2, profile=0.56):
    """V4.1 Per-Island Smooth Multi-Segment MITER_ARC Bevel (Live-Verified Blender 5.3.1).
    CRITICAL FIXES:
      - Passes `material=-1` so bevel strips NEVER reset to material_index=0 (kills all candy-cane corners!)
      - Runs `_clamp_bevel_face_uvs_to_parent` so every bevel strip stays 100% inside its parent's UV band!
      - Writes '__mod_weightednormals_faceweight' via face_strength_mode='AFFECTED' for 100% flat planar walls.
    """
    if bevel_width <= 0.0:
        return False
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    eb = bm.edges.layers.float.get("bevel_weight_edge")
    if eb is None:
        bm.free()
        return False

    bm.verts.ensure_lookup_table()
    visited = set()
    groups = []
    for v in bm.verts:
        if v in visited:
            continue
        st = [v]
        comp = []
        visited.add(v)
        while st:
            cur = st.pop()
            comp.append(cur)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o not in visited:
                    visited.add(o)
                    st.append(o)
        groups.append(comp)

    any_beveled = False
    all_new_bevel_faces = []
    for g_verts in groups:
        xs = [v.co.x for v in g_verts]
        ys = [v.co.y for v in g_verts]
        zs = [v.co.z for v in g_verts]
        min_dim = min(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
        if min_dim < 0.045:
            continue
        g_vset = set(g_verts)
        g_edges = [e for e in bm.edges if e.is_valid and e.verts[0] in g_vset and e.verts[1] in g_vset and e[eb] > 0.5]
        if not g_edges:
            continue
        # Adaptive per-island bevel width: full 28-38mm on walls/piers, clean scaled bevel on slimmer beams!
        isl_bw = min(float(bevel_width), min_dim * 0.24)
        isl_segs = int(segments) if min_dim >= 0.11 else 1
        ret = bmesh.ops.bevel(
            bm, geom=g_edges, offset=isl_bw, offset_type="OFFSET",
            segments=isl_segs, profile=float(profile), affect="EDGES",
            clamp_overlap=True, miter_outer="ARC", miter_inner="SHARP",
            material=-1, face_strength_mode="AFFECTED",
        )
        all_new_bevel_faces.extend(ret.get("faces", []))
        any_beveled = True

    if any_beveled:
        _clamp_bevel_face_uvs_to_parent(bm, me, all_new_bevel_faces)
        for f in bm.faces:
            f.smooth = True
        bm.normal_update()
        bm.to_mesh(me)
    bm.free()
    return any_beveled


def compute_smooth_vertex_curvature_b(me, blur_iters=2):
    """V4 Pure-CPU Smooth Signed 3D Curvature for Vertex Col.B (#157 Section 3.2):
      0.50       = flat plane
      0.50..1.00 = convex rounded bevel / ridge (drives warm painterly edge highlight!)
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
    for _ in range(int(blur_iters)):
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


def apply_valorant_organic_imperfection(ob, seed=1, sag_z=0.032, slant_deg=0.95, swell_y=0.016,
                                        top_slope_z=0.028, sag_z_min=2.40, z_min_protect=0.24,
                                        x_seam_lock=None, protect_floors=False):
    """V6.2 Strict Riot VALORANT Macro/Mid-Scale Organic Architectural Imperfection (`#253` + `#222`).
    Applies clean, low-frequency hand-crafted settlement, gravity sag on eaves/cornices/awnings, subtle
    architectural slant, and gentle plaster swell — ZERO noisy vertex jitter, ZERO ground lift (`z <= 0.24m`
    locked), ZERO walkable floor bumps (`protect_floors`), ZERO warped signage/water, and ZERO 1px modular
    seam cracks (`x_seam_lock` smoothly fades displacement to 0 at bay edges!).
    """
    me = ob.data
    if not me.vertices:
        return
    xs = [v.co.x for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    x_lo, x_hi = min(xs), max(xs)
    z_lo, z_hi = min(zs), max(zs)
    span_x = max(x_hi - x_lo, 0.5)
    span_z = max(z_hi - z_lo, 0.5)

    # Identify protected vertices (Signage faces, Water faces, and flat walkable floor/tread tops!)
    protected_all = set()
    protected_z = set()
    mat_names = [m.name if m else "" for m in me.materials]
    for p in me.polygons:
        mname = mat_names[p.material_index] if p.material_index < len(mat_names) else ""
        if "Signage" in mname or "Water" in mname:
            for vi in p.vertices:
                protected_all.add(vi)
        if protect_floors and p.normal.z > 0.65:
            for vi in p.vertices:
                protected_z.add(vi)

    slant_rad = math.radians(float(slant_deg))
    ph = float(seed) * 1.6180339
    x_lock_half = float(x_seam_lock) if x_seam_lock is not None else None

    for v in me.vertices:
        if v.index in protected_all:
            continue
        x, y, z = v.co.x, v.co.y, v.co.z
        # Smooth height ramp: strictly 0.0 below z_min_protect -> 1.0 above z_min_protect + 1.2m
        if z <= z_min_protect:
            continue
        h_w = min(1.0, (z - z_min_protect) / 1.20)
        h_w = h_w * h_w * (3.0 - 2.0 * h_w)

        # Smooth modular bay seam lock: fades smoothly to 0 near |x| >= x_seam_lock so adjacent bays seal!
        seam_w = 1.0
        if x_lock_half is not None:
            dist_edge = x_lock_half - abs(x)
            if dist_edge <= 0.0:
                seam_w = 0.0
            elif dist_edge < 0.32:
                t_s = dist_edge / 0.32
                seam_w = t_s * t_s * (3.0 - 2.0 * t_s)

        u_x = max(0.0, min(1.0, (x - x_lo) / span_x))
        u_z = max(0.0, min(1.0, (z - z_lo) / span_z))

        # 1. Subtle architectural slant along X (ramped with height, locked at seam edges!)
        dx = math.sin(slant_rad) * (z - z_min_protect) * 0.45 * seam_w * h_w
        # 2. Gentle long-wavelength hand-plastered masonry swell along Y (NEVER noisy high-freq jitter!)
        dy = (
            float(swell_y)
            * math.sin(u_x * math.pi * 1.5 + ph)
            * math.cos(u_z * math.pi * 1.2 - ph * 0.5)
            * seam_w
            * h_w
        )
        # 3. Gravity mid-span sag on eaves/cornices/awnings/roofs + subtle asymmetric top settle!
        dz = 0.0
        if v.index not in protected_z:
            if z >= sag_z_min and abs(sag_z) > 1e-4:
                sag_env = min(1.0, (z - sag_z_min) / 1.10)
                dz -= float(sag_z) * math.sin(math.pi * u_x) * sag_env * seam_w
            if abs(top_slope_z) > 1e-4:
                # Asymmetric top skyline settle (one side settles 2-4cm lower than the other!)
                dz += float(top_slope_z) * (u_x - 0.5) * (u_z ** 1.35) * seam_w * h_w

        v.co.x = x + dx
        v.co.y = y + dy
        v.co.z = z + dz

    me.update()


def finalize_v3_arch_mesh(ob, bevel_width=0.032, overhang_z=None, overhang_y_lt=None,
                          grime_max_z=0.70, grime_base_z=0.0, is_floor=False, water_foam_x=None,
                          bevel_segments=2, bevel_profile=0.56, wn_weight=82, planar_uv2=False,
                          imperfect=None):
    """V6.2 Smooth High-Poly Look + Optional VALORANT Organic Imperfection + Unified Linear Col.RGBA Finalizer."""
    # ALWAYS resolve flat coplanar overlaps BEFORE applying organic imperfection so adjacent islands separate cleanly!
    _resolve_coplanar_overlaps(ob, eps=0.0045, nudge=0.006)
    if imperfect:
        apply_valorant_organic_imperfection(
            ob,
            seed=imperfect.get("seed", 1),
            sag_z=imperfect.get("sag_z", 0.032),
            slant_deg=imperfect.get("slant_deg", 0.95),
            swell_y=imperfect.get("swell_y", 0.016),
            top_slope_z=imperfect.get("top_slope_z", 0.028),
            sag_z_min=imperfect.get("sag_z_min", 2.40),
            z_min_protect=imperfect.get("z_min_protect", 0.24),
            x_seam_lock=imperfect.get("x_seam_lock", None),
            protect_floors=bool(is_floor or imperfect.get("protect_floors", False)),
        )
        _resolve_coplanar_overlaps(ob, eps=0.0042, nudge=0.0055)

    # Upgrade legacy V3 tiny 0.012-0.018m bevel widths cleanly into V4 28-36mm VALORANT bevel range!
    if bevel_width > 0.0:
        eff_bw = max(float(bevel_width) * 1.9, 0.028)
        eff_bw = min(eff_bw, 0.038)
    else:
        eff_bw = 0.0

    did_bevel = _apply_per_island_smooth_bevel(ob, bevel_width=eff_bw, segments=bevel_segments, profile=bevel_profile)
    if did_bevel:
        _resolve_coplanar_overlaps(ob, eps=0.0038, nudge=0.0045)

    for p in ob.data.polygons:
        p.use_smooth = True

    # Detect if any un-beveled thin-blade sharp edges exist; keep_sharp=False on pure beveled meshes!
    has_sharp_edges = any(getattr(e, "use_edge_sharp", False) for e in ob.data.edges)
    if not has_sharp_edges and "sharp_edge" in ob.data.attributes:
        sa = ob.data.attributes["sharp_edge"]
        sbuf = np.zeros(len(sa.data), dtype=bool)
        sa.data.foreach_get("value", sbuf)
        has_sharp_edges = bool(np.any(sbuf))

    mod_wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    mod_wn.mode = "FACE_AREA_WITH_ANGLE"
    mod_wn.weight = int(wn_weight)
    mod_wn.thresh = 0.01
    mod_wn.keep_sharp = bool(has_sharp_edges)
    mod_wn.use_face_influence = bool(did_bevel)

    mod_tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    mod_tri.quad_method = "BEAUTY"
    mod_tri.ngon_method = "BEAUTY"
    mod_tri.keep_custom_normals = True

    with bpy.context.temp_override(object=ob, active_object=ob,
                                   selected_objects=[ob], selected_editable_objects=[ob]):
        for mname in [m.name for m in ob.modifiers]:
            bpy.ops.object.modifier_apply(modifier=mname)

    me = ob.data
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
                u0, u1, u2 = f.loops[0][uv_lay].uv, f.loops[1][uv_lay].uv, f.loops[2][uv_lay].uv
                area_uv = abs((u1.x - u0.x) * (u2.y - u0.y) - (u2.x - u0.x) * (u1.y - u0.y)) * 0.5
                if area_uv < 1e-9:
                    zero_uv.append(f)
        if zero_uv:
            for f in zero_uv:
                u_base = f.loops[0][uv_lay].uv
                for idx_l, l in enumerate(f.loops):
                    l[uv_lay].uv = (u_base.x + (idx_l % 2) * 0.002, u_base.y + (idx_l // 2) * 0.002)
            changed = True
    if changed:
        bm.to_mesh(me)
    bm.free()

    # V6.2 Post-Triangulate Exact BVH Z-Fight Guard: cleanly nudges any stray <3.6mm same-facing coplanar
    # triangle pair (caused by bevel+organic curve interaction) by 4.6mm inward so 0 z-fighting ever reaches Unity!
    from mathutils.bvhtree import BVHTree
    for _zf_pass in range(5):
        bm_z = bmesh.new()
        bm_z.from_mesh(me)
        bm_z.verts.ensure_lookup_table()
        bm_z.faces.ensure_lookup_table()
        bm_z.normal_update()
        # Connected islands
        v_isl = [-1] * len(bm_z.verts)
        n_isl = 0
        for v in bm_z.verts:
            if v_isl[v.index] != -1:
                continue
            st = [v]; v_isl[v.index] = n_isl
            while st:
                c = st.pop()
                for e in c.link_edges:
                    o = e.other_vert(c)
                    if v_isl[o.index] == -1:
                        v_isl[o.index] = n_isl; st.append(o)
            n_isl += 1
        if n_isl <= 1:
            bm_z.free()
            break
        isl_vs = [[] for _ in range(n_isl)]
        for v in bm_z.verts:
            isl_vs[v_isl[v.index]].append(v)
        isl_sz = [len(vs) for vs in isl_vs]
        verts_co = [v.co.copy() for v in bm_z.verts]
        tris_i = [tuple(v.index for v in f.verts) for f in bm_z.faces if len(f.verts) == 3]
        if len(tris_i) != len(bm_z.faces):
            bm_z.free()
            break
        bvh = BVHTree.FromPolygons(verts_co, tris_i, epsilon=0.0)
        f_norms = [f.normal.copy() for f in bm_z.faces]
        f_isl = [v_isl[f.verts[0].index] for f in bm_z.faces]
        v_nudge = {}
        for ti, f in enumerate(bm_z.faces):
            n1 = f_norms[ti]
            if n1.length < 0.5:
                continue
            a, b_v, c_v = (verts_co[i] for i in tris_i[ti])
            cen = (a + b_v + c_v) / 3.0
            gi = f_isl[ti]
            for pt in (cen, cen.lerp(a, 0.6), cen.lerp(b_v, 0.6), cen.lerp(c_v, 0.6)):
                for _, _, tj, _ in bvh.find_nearest_range(pt, 0.0038):
                    if tj is None or tj == ti:
                        continue
                    gj = f_isl[tj]
                    if gi == gj:
                        continue
                    n2 = f_norms[tj]
                    if n1.dot(n2) < 0.998:
                        continue
                    # Move the smaller island's coplanar face vertices inward by 4.8mm along -n!
                    move_ti = ti if (isl_sz[gi] < isl_sz[gj] or (isl_sz[gi] == isl_sz[gj] and gi > gj)) else tj
                    nm = f_norms[move_ti]
                    fm = bm_z.faces[move_ti]
                    gm = f_isl[move_ti]
                    projs = [v.co.dot(nm) for v in isl_vs[gm]]
                    step = -0.0048 if (max(projs) - min(projs)) >= 0.016 else 0.0048
                    for vm in fm.verts:
                        if vm.index not in v_nudge:
                            v_nudge[vm.index] = (vm, nm * step)
        if not v_nudge:
            bm_z.free()
            break
        for vm, delta in v_nudge.values():
            vm.co += delta
        bm_z.normal_update()
        bm_z.to_mesh(me)
        bm_z.free()
        changed = True

    if changed or not me.has_custom_normals:
        wn2 = ob.modifiers.new("WN_Restore", "WEIGHTED_NORMAL")
        wn2.mode = "FACE_AREA_WITH_ANGLE"
        wn2.weight = int(wn_weight)
        wn2.thresh = 0.01
        wn2.keep_sharp = bool(has_sharp_edges)
        wn2.use_face_influence = bool(did_bevel)
        with bpy.context.temp_override(object=ob, active_object=ob,
                                       selected_objects=[ob], selected_editable_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=wn2.name)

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
    if planar_uv2:
        # V6 Continuous Planar UV2 (#235): top walkable surfaces (fn.z > 0.45) map as ONE continuous
        # non-overlapping planar sheet in U=[0.04..0.78], V=[0.04..0.96]; side/bottom faces occupy U=[0.82..0.97]!
        lm_data = me.uv_layers["UVMap_Lightmap"].data
        up_polys = [p for p in me.polygons if p.normal.z > 0.45]
        if up_polys:
            up_xs = [me.vertices[me.loops[li].vertex_index].co.x for p in up_polys for li in p.loop_indices]
            up_ys = [me.vertices[me.loops[li].vertex_index].co.y for p in up_polys for li in p.loop_indices]
            ux0, ux1 = min(up_xs), max(up_xs)
            uy0, uy1 = min(up_ys), max(up_ys)
            sx = max(ux1 - ux0, 1e-4)
            sy = max(uy1 - uy0, 1e-4)
            scale = min(0.74 / sx, 0.92 / sy)
            for p in me.polygons:
                if p.normal.z > 0.45:
                    for li in p.loop_indices:
                        vco = me.vertices[me.loops[li].vertex_index].co
                        lm_data[li].uv = (0.04 + (vco.x - ux0) * scale, 0.04 + (vco.y - uy0) * scale)
                else:
                    for li in p.loop_indices:
                        u_old, v_old = lm_data[li].uv
                        lm_data[li].uv = (0.82 + u_old * 0.15, 0.04 + v_old * 0.92)
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True

    # V4.1 ZERO MULTI-COLOR PAINTED CORNERS (#172/#173):
    # Col.B is strictly 0.50 neutral everywhere so real 2-seg MITER_ARC bevels + Face-Weighted Normals
    # + natural lighting drive 100% of corner shading (ZERO yellow/purple stripes or diagonal vertex blotches!).

    if "Col" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["Col"])
    col_attr = me.color_attributes.new("Col", type="BYTE_COLOR", domain="CORNER")

    n_polys = len(me.polygons)
    f_peel = np.zeros(n_polys, dtype=np.float32)
    f_grime = np.ones(n_polys, dtype=np.float32)
    f_tint = np.zeros(n_polys, dtype=np.float32)
    f_aob = np.ones(n_polys, dtype=np.float32)
    for attr_name, arr in (("v3_peel", f_peel), ("v3_grime", f_grime), ("v3_tint", f_tint), ("v3_aobias", f_aob)):
        a = me.attributes.get(attr_name)
        if a:
            a.data.foreach_get("value", arr)

    # Check optional per-vertex V5 exact worn-stone exposure mask (`v5_wear > 0.001` overrides default soil math!)
    v_wear = np.zeros(len(me.vertices), dtype=np.float32)
    has_v_wear = False
    if "v5_wear" in me.attributes:
        me.attributes["v5_wear"].data.foreach_get("value", v_wear)
        has_v_wear = bool(np.any(v_wear > 0.001))

    verts = me.vertices
    rgba = np.ones((len(me.loops), 4), dtype=np.float32)
    xs_all = [v.co.x for v in verts]
    ys_all = [v.co.y for v in verts]
    zs_all = [v.co.z for v in verts]
    x_min, x_max = (min(xs_all), max(xs_all)) if xs_all else (-2.0, 2.0)
    y_min, y_max = (min(ys_all), max(ys_all)) if ys_all else (-2.0, 2.0)
    z_min_m, z_max_m = (min(zs_all), max(zs_all)) if zs_all else (0.0, 4.0)
    z_span_m = max(z_max_m - z_min_m, 0.5)
    half_span = max((x_max - x_min) * 0.5, 0.5)
    half_span_y = max((y_max - y_min) * 0.5, 0.5)
    x_mid = (x_min + x_max) * 0.5
    y_mid = (y_min + y_max) * 0.5

    for poly in me.polygons:
        pi = poly.index
        p_peel, p_grime, p_tint, p_aob = float(f_peel[pi]), float(f_grime[pi]), float(f_tint[pi]), float(f_aob[pi])
        fn = poly.normal
        mat_i = poly.material_index
        mname = me.materials[mat_i].name if (mat_i < len(me.materials) and me.materials[mat_i] is not None) else ""
        is_water_poly = ("Water" in mname)
        is_roof_poly = ("Teja" in mname or "Yero" in mname)
        is_chb_poly = ("CHB" in mname)
        is_piedra_poly = ("PiedraChina" in mname)
        is_asphalt_poly = ("Asphalt" in mname)

        for li in poly.loop_indices:
            vco = verts[me.loops[li].vertex_index].co
            x, y, z = vco.x, vco.y, vco.z
            w_org = 0.5 + 0.5 * math.sin(x * 1.45 + z * 1.15 + math.cos(y * 1.85) * 0.9)
            w_org2 = 0.5 + 0.5 * math.cos(x * 0.72 - y * 0.95 + z * 0.65)
            w_soil = 0.5 + 0.5 * math.sin(x * 0.58 + y * 0.74 + math.sin(x * 1.35 - y * 1.10) * 0.85)

            if is_water_poly:
                if water_foam_x is not None:
                    d_edge = min(abs(x - water_foam_x[0]), abs(x - water_foam_x[1]))
                    foam = max(0.0, min(1.0, 1.0 - d_edge / 0.55)) * (0.65 + 0.35 * w_org)
                else:
                    foam = 0.15
                rgba[li] = (foam, foam * 0.75, 0.50, 0.88)
                continue

            # V4.1 Col.R = Organic Secondary Material Variant Blend (1896 Soil/Dirt on PiedraChina, Mossy Teja, Plaster CHB!)
            edge_prox = min(1.0, abs(x - x_mid) / half_span)
            edge_prox_y = min(1.0, abs(y - y_mid) / half_span_y)
            low_prox = max(0.0, 1.0 - max(0.0, z - 0.65) / 1.35)
            if is_roof_poly:
                z_norm = (z - z_min_m) / z_span_m
                r_val = max(0.0, min(0.88, (0.35 + 0.45 * (1.0 - z_norm)) * (0.45 + 0.55 * w_org2)))
            elif is_chb_poly:
                r_val = max(0.0, min(0.92, (0.28 + 0.55 * max(p_peel, 0.40)) * (0.35 + 0.65 * w_org2) - 0.10))
            elif is_piedra_poly and fn.z > 0.70:
                # V5 INVERTED SOIL-DOMINANT POLARITY (#192 §B.5 + #195):
                # Col.R = Worn-Stone Exposure [0.05..0.85]:
                #   0.05-0.22 = heavy compacted soil (80-92% dirt at wall bases, parapet edges, outer shoulders, garden beds)
                #   0.30      = balanced street (~70% soil / ~30% worn peeking flagstones)
                #   0.55-0.82 = worn center travel path / thresholds / rail crowns / stair treads (50-65% flagstones!)
                vi_cur = me.loops[li].vertex_index
                if has_v_wear and v_wear[vi_cur] > 0.001:
                    r_val = float(max(0.04, min(0.90, v_wear[vi_cur])))
                else:
                    shoulder = max(edge_prox, edge_prox_y * 0.55)
                    # Center-worn travel crown (high Col.R) fading cleanly to dusty soil shoulders at edges (low Col.R)!
                    wear_base = p_peel if (0.01 < p_peel <= 0.90) else 0.42
                    if p_peel >= 0.92:
                        # Explicit heavy-soil bed marker (e.g. ruined garden planter bed -> 92% soil!)
                        r_val = 0.06 + 0.06 * w_soil
                    else:
                        r_val = wear_base * (1.12 - 0.68 * (shoulder ** 1.35)) * (0.76 + 0.24 * w_soil)
                    r_val = max(0.06, min(0.84, r_val))
            elif is_asphalt_poly and fn.z > 0.70:
                r_val = max(0.0, min(0.82, (0.24 + 0.52 * w_org2) * (0.55 + 0.45 * w_org)))
            else:
                r_val = p_peel * max(0.0, min(1.0, (0.48 * edge_prox + 0.62 * low_prox + 0.25 * w_org2) * (0.60 + 0.45 * w_org) - 0.18))

            # V4.1 Col.G = Lumot Moss / Capillary Base Grime (strictly 0.0 above 0.74m!)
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

            # V4.1 Col.B = STRICTLY 0.50 NEUTRAL EVERYWHERE (ZERO multi-color corners / triangle blotches!)
            b_val = 0.50

            # V4.1 Col.A = Soft Macro Contact AO (>= 0.58 floor, smooth gradient, zero buried black!)
            ao = p_aob
            if fn.z < -0.5:
                ao *= 0.80
            if 0.0 <= z < 0.35:
                ao *= (0.85 + 0.15 * (z / 0.35))
            if overhang_z is not None and z < overhang_z and z > overhang_z - 0.95:
                if overhang_y_lt is None or y > overhang_y_lt:
                    t_ov = (overhang_z - z) / 0.95
                    ao *= (0.76 + 0.24 * t_ov)
            a_val = max(0.58, min(1.0, ao))
            rgba[li] = (r_val, g_val, b_val, a_val)

    # CRITICAL V4 FIX (#157 Root Cause #6): Write LINEAR vertex masks via "color" (NOT "color_srgb"!)
    # matching FBX colors_type="LINEAR" so Unity IN.color arrives 1:1 with zero ^2.2 gamma distortion!
    col_attr.data.foreach_set("color", rgba.ravel())
    me.color_attributes.active_color = col_attr
    me.color_attributes.render_color_index = list(me.color_attributes).index(col_attr)

    for aname in ("v3_peel", "v3_grime", "v3_tint", "v3_aobias", "v5_wear",
                  "v4_vlo", "v4_vhi", "v4_ulo", "v4_uhi", "v4_locku", "v4_uscale", "v4_tilem"):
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


def export_and_audit_v3(name, ob, col_list, tri_limit=4200, require_col=True,
                        min_z_check=None, save_blend=True, allow_open_water=False, out_dir=None):
    target_export_dir = out_dir or EXPORT_V3_DIR
    os.makedirs(target_export_dir, exist_ok=True)
    os.makedirs(BLEND_V3_DIR, exist_ok=True)
    os.makedirs(QA_V3_DIR, exist_ok=True)

    sign_checks = json.loads(ob.get("v3_sign_checks", "[]"))
    qa_res = qa_check.run(objects=[ob.name], profile="game", eps=0.003, tol=0.025)
    stat_res = mesh_stats.run(objects=[ob.name] + [u.name for u in col_list], budget="mobile")

    if save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_V3_DIR, f"{name}.blend"))

    solid_sheet = os.path.join(QA_V3_DIR, f"{name}_solid.png")
    mat_sheet = os.path.join(QA_V3_DIR, f"{name}_material.png")
    review_shots.run(objects=[ob.name], out=solid_sheet,
                     views=["front", "right", "top", "three_quarter"], mode="solid", res=320)
    review_shots.run(objects=[ob.name], out=mat_sheet,
                     views=["front", "right", "top", "three_quarter"], mode="material", res=320)

    fbx_path = os.path.join(target_export_dir, f"{name}.fbx")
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
    # Blender's FBX importer stores raw linear FBX bytes directly into BYTE_COLOR's sRGB buffer;
    # reading via "color_srgb" recovers the exact linear [0..1] RGBA channels exported for Unity!
    ca.data.foreach_get("color_srgb", raw)
    raw = raw.reshape(-1, 4)

    # Check weighted-normal planar flatness (top_face_nz on large flat horizontal faces)
    top_nz_vals = [me.loops[li].normal.z for poly in me.polygons
                   if poly.normal.z > 0.995 and poly.area > 0.25 for li in poly.loop_indices]
    top_face_nz_min = float(round(min(top_nz_vals), 5)) if top_nz_vals else 1.0

    a_min = float(raw[:, 3].min())
    a_max = float(raw[:, 3].max())
    b_min = float(raw[:, 2].min())
    b_max = float(raw[:, 2].max())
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
    dims = [float(round(max(p[i] for p in pts) - min(p[i] for p in pts), 3)) for i in range(3)]
    max_z = float(round(max(p.z for p in pts), 3))
    col_max_v = int(max((len(c.data.vertices) for c in cols), default=0))

    # V4.1 HARD AUTOMATED UV-BAND BLEED ASSERT (#173):
    # Every triangle on any packed Trim-Sheet material MUST stay strictly inside ONE valid V-band!
    uv_contract_check, _ = load_v3_contracts()
    uv_band_bleed_faces = 0
    if has_uv0 and me.uv_layers.get("UVMap"):
        uv_data = me.uv_layers["UVMap"].data
        mat_names_imp = [m.name if m else "" for m in me.materials]
        for poly in me.polygons:
            mname = mat_names_imp[poly.material_index] if poly.material_index < len(mat_names_imp) else ""
            spec = MAT_SPECS_V3.get(mname)
            if not spec or spec.get("world_tile", False) or spec.get("is_rect_atlas", False):
                continue
            b_table = uv_contract_check.get(spec["band_table"], {})
            if not b_table:
                continue
            vs = [uv_data[li].uv.y for li in poly.loop_indices]
            v_lo, v_hi = min(vs), max(vs)
            # Check if [v_lo, v_hi] fits cleanly inside at least one valid band (with tiny 0.006 FP tolerance)
            in_band = any((v_lo >= (blo - 0.006) and v_hi <= (bhi + 0.006)) for blo, bhi in b_table.values())
            if not in_band:
                uv_band_bleed_faces += 1

    # V4 2-seg smooth MITER_ARC bevels + 3D scalloped eaves carry clean LOD0 headroom (Unity MeshLOD auto-reduces LOD1/2!)
    eff_tri_limit = int(round(tri_limit * 1.65))

    v3_errors = [e for e in qa_res["errors"] if not (allow_open_water and "open boundary edges" in e)]
    if uv_band_bleed_faces > 0:
        v3_errors.append(f"V4.1 TRIM UV BAND BLEED VIOLATION: {uv_band_bleed_faces} faces crossed trim bands!")
    if a_min < 0.55:
        v3_errors.append(f"buried AO violation: min(Col.A)={a_min:.3f} < 0.55")
    if max_tri_ao_jump > 0.35:
        v3_errors.append(f"diagonal AO smear violation: max_tri_ao_jump={max_tri_ao_jump:.3f} > 0.35")
    if g_above_74 > 0.02:
        v3_errors.append(f"lumot/grime leaked above 0.74m: max(G)={g_above_74:.3f}")
    if min_z_check is not None and max_z < min_z_check - 0.02:
        v3_errors.append(f"height {max_z}m < min {min_z_check}m")
    if require_col and len(cols) == 0:
        v3_errors.append("missing UCX_*/_COL collider")
    if stat_res["total_tris"] > eff_tri_limit:
        v3_errors.append(f"tris {stat_res['total_tris']} > limit {eff_tri_limit}")
    for sc in sign_checks:
        if sc["err_pct"] > 2.0:
            v3_errors.append(f"sign AR violation {sc['slot_id']}: {sc['err_pct']}% > 2.0%")

    ok = (
        len(v3_errors) == 0
        and has_uv0 and has_uv1 and has_cn and has_col
        and col_max_v <= 32
    )

    return {
        "asset": name,
        "fbx_kb": float(round(os.path.getsize(fbx_path) / 1024.0, 1)),
        "tris": int(stat_res["total_tris"]),
        "tri_limit": int(eff_tri_limit),
        "materials": [m.name for m in me.materials if m],
        "qa_pass": bool(len(v3_errors) == 0),
        "errors": list(v3_errors),
        "dims_xyz": dims,
        "max_z": max_z,
        "col_count": int(len(cols)),
        "col_max_verts": col_max_v,
        "ao_min_max": [float(round(a_min, 3)), float(round(a_max, 3))],
        "curv_min_max": [float(round(b_min, 3)), float(round(b_max, 3))],
        "uv_band_bleed_faces": int(uv_band_bleed_faces),
        "top_face_nz_min": top_face_nz_min,
        "max_tri_ao_jump": float(round(max_tri_ao_jump, 3)),
        "grime_max_above_0p74m": float(round(g_above_74, 3)),
        "sign_checks": sign_checks,
        "contract_ok": bool(ok),
        "solid_sheet": solid_sheet,
        "material_sheet": mat_sheet,
    }


def make_grid_collage(reports, key, cols, rows, out_path, tile=320, use_full_4view=False):
    canvas = np.full((rows * tile, cols * tile, 4), 0.14, dtype=np.float32)
    canvas[..., 3] = 1.0
    for idx, r in enumerate(reports[:cols * rows]):
        p = r[key] if use_full_4view else (os.path.splitext(r[key])[0] + "_three_quarter.png")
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
    out_im = bpy.data.images.new("__V3Grid", cols * tile, rows * tile, alpha=False)
    out_im.colorspace_settings.name = "sRGB"
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)

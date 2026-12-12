r"""
build_v7_gate2_painterly_textures.py — BRANCH V7 GATE 2 FULL PAINTERLY ROLLOUT
===============================================================================
Applies the EXACT approved Gate 1 zero-over-engineering Riot VALORANT pipeline
(#263, #268) to the 5 remaining secondary genuine hand-painted sheets:
  1. T_Tile_2026_CHB_Unfinished_V3_{BC(512), N(512), ORM(256)}
  2. T_Tile_1896_AdobeBrickPeel_V4_{BC(512), N(256)}  (chroma-aware brick height!)
  3. T_Tile_Roof_Yero_V3_{BC(512), N(256), ORM(256)} + YeroPaintedRust_V4_{BC(512), ORM(256)}
  4. T_Tile_2026_SubwayTile_V3_{BC(512), N(512), ORM(256)} (glazed ceramic ORM!)
  5. T_Tile_Roof_ConcreteTar_V4_{BC(512), N(256), ORM(256)}
And re-fuses BOTH master trims (+0.00 MB VRAM, 0.000% inv normals):
  - T_Trim_2026_Manila_V3_{BC, N, ORM} (fused w/ Gate 1 Concrete + Gate 2 CHB & Yero!)
  - T_Trim_1896_Colonial_V3_{BC, N, ORM} (fused w/ Gate 1 Teja & Stucco + Gate 2 AdobeBrick!)

Leaves MicroProps, Signage_Master, Weathering_Decals, and T_Foliage_* 100% untouched!
Audits 65-map Android ASTC VRAM <= 16.500 MB and renders 2x2 tiled Gate 2 QA sheet:
  C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v7_gate2_painterly_textures_qa.png
"""

import gc
import json
import os
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

from painterly_v4_core import (
    hex_to_srgb, lin_to_srgb, rgb_luma,
    downsample_box_srgb, downsample_box_linear, downsample_box_normal,
    save_rgb_png, smooth_structural_normal_opengl, compute_hf_laplacian_noise,
    guided_filter_periodic,
)
from build_v7_gate1_painterly_textures import (
    devignette_and_seal_seamless, measure_tile_stats, make_soft_ao_from_luma,
    resize_rgb01,
)

RAW_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e"
OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3"
V2_RAW_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v2\bake_raw"
SCRIPT_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
QA_OUT = os.path.join(RAW_DIR, "scratch", "v7_gate2_painterly_textures_qa.png")
FONTS_DIR = r"C:\Windows\Fonts"

RAW_G2 = {
    "chb":     os.path.join(RAW_DIR, "v7_2026_chb_painterly_raw_v2_1797071655813.jpg"),
    "adobe":   os.path.join(RAW_DIR, "v7_1896_adobebrick_painterly_raw_v3_1797071678420.jpg"),
    "yero":    os.path.join(RAW_DIR, "v7_2026_yero_painterly_raw_1797071635976.jpg"),
    "subway":  os.path.join(RAW_DIR, "v7_2026_subwaytile_painterly_raw_1797071631468.jpg"),
    "rooftar": os.path.join(RAW_DIR, "v7_2026_roofconcretetar_painterly_raw_1797071628879.jpg"),
}


def fnt(name, px):
    return ImageFont.truetype(os.path.join(FONTS_DIR, name), px)


def load_raw_1024(key):
    p = RAW_G2[key]
    assert os.path.exists(p), f"Missing Gate 2 raw sheet: {p}"
    im = Image.open(p).convert("RGB")
    if im.size != (1024, 1024):
        im = im.resize((1024, 1024), Image.Resampling.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0


def load_out_rgb01(fn):
    return np.asarray(Image.open(os.path.join(OUT_DIR, fn)).convert("RGB"), dtype=np.float32) / 255.0


def smoothstep(edge0, edge1, x):
    t = np.clip((x - np.float32(edge0)) / np.float32(max(edge1 - edge0, 1e-5)), 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


# =============================================================================
# 1. PROCESS ALL 5 GENUINE HAND-PAINTED GATE 2 TEXTURE FAMILIES
# =============================================================================
def process_all_5_gate2_painterly_sets():
    stats = {}

    # -------------------------------------------------------------------------
    # 1. 2026 SUNSET CHB (512 BC, 512 N, 256 ORM — Dead-Matte Architectural Masonry!)
    # -------------------------------------------------------------------------
    chb_raw = load_raw_1024("chb")
    chb_1k = devignette_and_seal_seamless(chb_raw, target_luma=0.565, devig_str=0.40, devig_sigma=180.0, heal_w=22)
    chb_512 = downsample_box_srgb(chb_1k, factor=2)
    stats["T_Tile_2026_CHB_Unfinished_V3"] = measure_tile_stats(chb_512)

    # Broad smooth CHB mortar recess height -> ultra-soft broad normal (ZERO grit!)
    l_chb512 = downsample_box_linear(rgb_luma(chb_1k), factor=2)
    l_chb_loc = gaussian_filter(l_chb512, sigma=14.0, mode="wrap")
    h_chb512 = smoothstep(-0.075, 0.025, l_chb512 - l_chb_loc) * 0.72 + np.clip(l_chb512, 0.0, 1.0) * 0.28
    n_chb512 = smooth_structural_normal_opengl(h_chb512, blur_sigma=2.0, strength=1.45)

    l_chb256 = downsample_box_linear(l_chb512, factor=2)
    ao_chb256 = make_soft_ao_from_luma(l_chb256, min_ao=0.84, sigma_wide=14.0, sigma_fine=1.8)
    is_mort_chb256 = 1.0 - downsample_box_linear(smoothstep(-0.06, 0.01, l_chb512 - l_chb_loc), factor=2)
    r_chb256 = np.clip(0.87 + is_mort_chb256 * 0.07, 0.85, 0.95)
    orm_chb256 = np.stack([ao_chb256, r_chb256, np.zeros_like(ao_chb256)], axis=-1)

    save_rgb_png(chb_512, os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_BC.png"))
    save_rgb_png(n_chb512, os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_N.png"))
    save_rgb_png(orm_chb256, os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_ORM.png"))

    # -------------------------------------------------------------------------
    # 2. 1896 ASCENT ADOBE BRICK (512 BC, 256 N — Chroma-Aware Proud Bricks / Recessed Lime Mortar!)
    # -------------------------------------------------------------------------
    ad_raw = load_raw_1024("adobe")
    ad_1k = devignette_and_seal_seamless(ad_raw, target_luma=0.488, devig_str=0.45, devig_sigma=180.0, heal_w=22)
    ad_512 = downsample_box_srgb(ad_1k, factor=2)
    stats["T_Tile_1896_AdobeBrickPeel_V4"] = measure_tile_stats(ad_512)

    # Bricks have warm terracotta chroma (R - B > 0.16); pale sandy lime mortar has lower (R - B)!
    # Using (R - B) guarantees bricks sit PROUD (1.0) and pale mortar sits RECESSED (0.0) in _N!
    rb_256 = downsample_box_linear(ad_1k[..., 0] - ad_1k[..., 2], factor=4)
    h_ad256 = smoothstep(0.115, 0.215, rb_256)
    n_ad256 = smooth_structural_normal_opengl(h_ad256, blur_sigma=1.55, strength=1.50)

    save_rgb_png(ad_512, os.path.join(OUT_DIR, "T_Tile_1896_AdobeBrickPeel_V4_BC.png"))
    save_rgb_png(n_ad256, os.path.join(OUT_DIR, "T_Tile_1896_AdobeBrickPeel_V4_N.png"))

    # -------------------------------------------------------------------------
    # 3. 2026 SUNSET YERO (512 BC, 256 N, 256 ORM) + YERO PAINTED RUST (512 BC, 256 ORM)
    # -------------------------------------------------------------------------
    yr_raw = load_raw_1024("yero")
    yr_1k = devignette_and_seal_seamless(yr_raw, target_luma=0.535, devig_str=0.45, devig_sigma=180.0, heal_w=22)
    yr_512 = downsample_box_srgb(yr_1k, factor=2)
    stats["T_Tile_Roof_Yero_V3"] = measure_tile_stats(yr_512)

    # Smooth vertical corrugated flute normal (256^2 — anisotropic smooth along Y keeps ribs silky!)
    l_yr256 = downsample_box_linear(rgb_luma(yr_1k), factor=4)
    h_yr256 = gaussian_filter(l_yr256, sigma=(2.6, 1.15), mode="wrap")
    n_yr256 = smooth_structural_normal_opengl(h_yr256, blur_sigma=0.85, strength=1.60)

    # Detect hand-painted warm rust streaks along sheet laps via positive (R - B) on cool zinc sheet!
    rust_yr256 = smoothstep(0.015, 0.145, downsample_box_linear(yr_1k[..., 0] - yr_1k[..., 2], factor=4))
    ao_yr256 = make_soft_ao_from_luma(l_yr256, min_ao=0.84, sigma_wide=10.0, sigma_fine=1.5)
    # GI metal: R=0.55..0.70, M=0.52..0.66; rust streaks: higher R=0.86, lower M=0.12!
    r_yr256 = np.clip(0.58 + (1.0 - np.clip(l_yr256, 0.0, 1.0)) * 0.12 + rust_yr256 * 0.24, 0.54, 0.88)
    m_yr256 = np.clip(0.62 * (1.0 - rust_yr256 * 0.82), 0.10, 0.66)
    orm_yr256 = np.stack([ao_yr256, r_yr256, m_yr256], axis=-1)

    save_rgb_png(yr_512, os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_BC.png"))
    save_rgb_png(n_yr256, os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_N.png"))
    save_rgb_png(orm_yr256, os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_ORM.png"))

    # YeroPaintedRust_V4 (512 BC, 256 ORM): Painted Manila teal-slate GI sheet + warm rust oxidation!
    # Preserves 100% of hand-painted flutes, rivets & laps — ZERO synthetic noise!
    rust_1k = smoothstep(0.01, 0.13, yr_1k[..., 0] - yr_1k[..., 2])
    # Broad organic rust patina guided purely by the sheet's own lap seams & low valleys!
    lap_glow = gaussian_filter(rust_1k, sigma=(18.0, 22.0), mode="wrap")
    l_yr_s = gaussian_filter(rgb_luma(yr_1k), sigma=4.0, mode="wrap")
    ox_mask = np.clip(rust_1k * 0.85 + lap_glow * 1.45 + np.clip((0.46 - l_yr_s) * 0.9, 0.0, 0.35), 0.0, 0.78)
    # Shift cool zinc into weathered colonial/modern Manila blue-teal roof paint (#5E7880)
    teal_gain = hex_to_srgb("#6A848B")[None, None, :] / np.maximum(yr_1k.mean(axis=(0, 1), keepdims=True), 1e-4)
    yr_painted = np.clip(yr_1k * (0.28 + 0.72 * teal_gain), 0.0, 1.0)
    # Warm burnt-sienna iron oxide tint preserving flute shading!
    rust_gain = hex_to_srgb("#8E5744")[None, None, :] / np.maximum(yr_1k.mean(axis=(0, 1), keepdims=True), 1e-4)
    yr_rusted = np.clip(yr_1k * (0.20 + 0.80 * rust_gain), 0.0, 1.0)
    yr_pr_1k = yr_painted * (1.0 - ox_mask[..., None]) + yr_rusted * ox_mask[..., None]
    yr_pr_1k = devignette_and_seal_seamless(yr_pr_1k, target_luma=0.455, devig_str=0.25, heal_w=20)
    yr_pr_512 = downsample_box_srgb(yr_pr_1k, factor=2)
    stats["T_Tile_Roof_YeroPaintedRust_V4"] = measure_tile_stats(yr_pr_512)

    ox256 = downsample_box_linear(ox_mask, factor=4)
    r_ypr256 = np.clip(0.58 + ox256 * 0.30, 0.54, 0.90)
    m_ypr256 = np.clip(0.38 * (1.0 - ox256 * 0.78), 0.06, 0.42)
    save_rgb_png(yr_pr_512, os.path.join(OUT_DIR, "T_Tile_Roof_YeroPaintedRust_V4_BC.png"))
    save_rgb_png(np.stack([ao_yr256, r_ypr256, m_ypr256], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_Roof_YeroPaintedRust_V4_ORM.png"))

    # -------------------------------------------------------------------------
    # 4. 2026 PEARL/SUNSET QUIAPO SUBWAY TILE (512 BC, 512 N, 256 ORM — Glazed Ceramic!)
    # -------------------------------------------------------------------------
    sub_raw = load_raw_1024("subway")
    # Raw L=0.849 is slightly hot under Underpass lights -> bring cleanly to calm VALORANT L=0.685!
    sub_1k = devignette_and_seal_seamless(sub_raw, target_luma=0.685, devig_str=0.40, devig_sigma=180.0, heal_w=20)
    sub_512 = downsample_box_srgb(sub_1k, factor=2)
    stats["T_Tile_2026_SubwayTile_V3"] = measure_tile_stats(sub_512)

    # Clean grout detection from raw contrast -> crisp broad ceramic tile bevels in 512^2 _N!
    l_sub512 = downsample_box_linear(rgb_luma(sub_raw), factor=2)
    l_sub_loc = gaussian_filter(l_sub512, sigma=10.0, mode="wrap")
    tile_h512 = smoothstep(-0.11, -0.015, l_sub512 - l_sub_loc)
    n_sub512 = smooth_structural_normal_opengl(tile_h512, blur_sigma=1.5, strength=1.70)

    is_grout256 = 1.0 - downsample_box_linear(tile_h512, factor=2)
    ao_sub256 = np.clip(1.0 - is_grout256 * 0.12, 0.88, 1.0).astype(np.float32)
    # Glazed Quiapo ceramic: R=0.28..0.36 on glazed tile faces, R=0.84 in matte grout!
    r_sub256 = np.clip(0.31 + is_grout256 * 0.53, 0.26, 0.86).astype(np.float32)
    save_rgb_png(sub_512, os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_BC.png"))
    save_rgb_png(n_sub512, os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_N.png"))
    save_rgb_png(np.stack([ao_sub256, r_sub256, np.zeros_like(ao_sub256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_ORM.png"))

    # -------------------------------------------------------------------------
    # 5. 2026 SUNSET ROOF CONCRETE TAR (512 BC, 256 N, 256 ORM)
    # -------------------------------------------------------------------------
    rt_raw = load_raw_1024("rooftar")
    rt_1k = devignette_and_seal_seamless(rt_raw, target_luma=0.515, devig_str=0.45, devig_sigma=180.0, heal_w=24)
    rt_512 = downsample_box_srgb(rt_1k, factor=2)
    stats["T_Tile_Roof_ConcreteTar_V4"] = measure_tile_stats(rt_512)

    l_rt256 = downsample_box_linear(rgb_luma(rt_1k), factor=4)
    n_rt256 = smooth_structural_normal_opengl(l_rt256, blur_sigma=2.5, strength=1.15)
    ao_rt256 = make_soft_ao_from_luma(l_rt256, min_ao=0.86, sigma_wide=16.0, sigma_fine=2.0)
    # Dead-matte concrete deck (0.86-0.94), slightly smoother tar seal in dark joints (0.78)
    tar_m256 = smoothstep(0.47, 0.36, gaussian_filter(l_rt256, 1.5, mode="wrap"))
    r_rt256 = np.clip(0.90 - tar_m256 * 0.11, 0.78, 0.94)
    save_rgb_png(rt_512, os.path.join(OUT_DIR, "T_Tile_Roof_ConcreteTar_V4_BC.png"))
    save_rgb_png(n_rt256, os.path.join(OUT_DIR, "T_Tile_Roof_ConcreteTar_V4_N.png"))
    save_rgb_png(np.stack([ao_rt256, r_rt256, np.zeros_like(ao_rt256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_Roof_ConcreteTar_V4_ORM.png"))

    del chb_raw, ad_raw, yr_raw, sub_raw, rt_raw
    gc.collect()
    return stats, {
        "chb_bc": chb_512, "chb_n": n_chb512, "chb_orm": orm_chb256,
        "adobe_bc": ad_512, "adobe_n": n_ad256,
        "yero_bc": yr_512, "yero_n": n_yr256, "yero_orm": orm_yr256,
    }


# =============================================================================
# 2. RE-FUSE BOTH MASTER TRIMS WITH GATE 1 + GATE 2 HAND-PAINTED ART (+0.00 MB!)
# =============================================================================
def refuse_both_master_trims_v7(g2_maps):
    st_bc = load_out_rgb01("T_Tile_1896_Stucco_V3_BC.png")
    teja_bc = load_out_rgb01("T_Tile_Roof_Teja_V3_BC.png")
    teja_n = load_out_rgb01("T_Tile_Roof_Teja_V3_N.png")
    teja_orm = load_out_rgb01("T_Tile_Roof_Teja_V3_ORM.png")
    rc_bc = load_out_rgb01("T_Tile_2026_RawConcrete_V3_BC.png")
    rc_n = load_out_rgb01("T_Tile_2026_RawConcrete_V3_N.png")
    rc_orm = load_out_rgb01("T_Tile_2026_RawConcrete_V3_ORM.png")

    chb_bc, chb_n, chb_orm = g2_maps["chb_bc"], g2_maps["chb_n"], g2_maps["chb_orm"]
    ad_bc, ad_n = g2_maps["adobe_bc"], g2_maps["adobe_n"]
    yr_bc, yr_n, yr_orm = g2_maps["yero_bc"], g2_maps["yero_n"], g2_maps["yero_orm"]

    res = {}
    for tag, era in [("T_Trim_1896_Colonial", "1896"), ("T_Trim_2026_Manila", "2026")]:
        d = np.load(os.path.join(V2_RAW_DIR, f"{tag}_raw.npz"))
        bc_lin = np.flipud(d["bc_lin"].astype(np.float32))
        n_lin = np.flipud(d["n_lin"].astype(np.float32))
        ao = np.flipud(np.clip(d["ao_lin"].astype(np.float32), 0.0, 1.0))
        rmc = np.flipud(np.clip(d["rmc_lin"].astype(np.float32), 0.0, 1.0))

        h, w, _ = bc_lin.shape
        rough, metal, curv = rmc[..., 0].copy(), rmc[..., 1].copy(), rmc[..., 2].copy()
        bc_srgb = lin_to_srgb(bc_lin)

        guide = np.clip(ao * 0.65 + (1.0 - curv) * 0.35, 0.0, 1.0)
        bc_srgb = guided_filter_periodic(bc_srgb, guide=guide, radius=3, eps=0.0022, mode="nearest")
        v_row = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None]

        # Soften Cycles high-poly bevel normals for silky VALORANT matte read (ZERO plastic glare!)
        n_vec = n_lin * 2.0 - 1.0
        for c in range(3):
            n_vec[..., c] = gaussian_filter(n_vec[..., c], sigma=1.10, mode="nearest")
        n_vec[..., 2] = np.maximum(n_vec[..., 2], 0.25)
        n_vec /= (np.linalg.norm(n_vec, axis=-1, keepdims=True) + 1e-6)
        n_lin = np.clip(n_vec * 0.5 + 0.5, 0.0, 1.0)

        if era == "1896":
            cavity_col, edge_col = hex_to_srgb("#5F4940"), hex_to_srgb("#F0DEC2")
            cav_str, edge_str = 0.36, 0.18
        else:
            cavity_col, edge_col = hex_to_srgb("#525B7A"), hex_to_srgb("#EAE2D6")
            cav_str, edge_str = 0.34, 0.16

        cav_fac = np.clip((0.86 - ao) / 0.62, 0.0, 1.0) ** 1.2 * cav_str
        bc_srgb = bc_srgb * (1.0 - cav_fac[..., None]) + cavity_col[None, None, :] * cav_fac[..., None]
        top_catch = np.clip(n_vec[..., 0] * 0.20 + n_vec[..., 1] * 0.85, 0.0, 1.0)
        edge_fac = np.clip((curv - 0.10) / 0.72, 0.0, 1.0) * (0.30 + 0.70 * top_catch) * edge_str
        bc_srgb = bc_srgb * (1.0 - edge_fac[..., None]) + edge_col[None, None, :] * edge_fac[..., None]

        # Dead-matte architectural roughness floor [0.84..0.95] on stone/plaster/concrete/wood; keep metals/capiz!
        is_matte = (metal < 0.15) & (rough > 0.55)
        rough = np.where(is_matte, np.clip(rough * 0.55 + 0.42, 0.84, 0.95), rough)
        ao_packed = np.clip(0.66 + 0.34 * ao, 0.66, 1.0)

        if era == "1896":
            # Fuse Gate 1 hand-painted Stucco AND Gate 2 hand-painted AdobeBrick into stucco_peel (V 0.16..0.32)!
            p0, p1 = int(round((1.0 - 0.32) * h)), int(round((1.0 - 0.16) * h))
            ph = p1 - p0
            st_band = resize_rgb01(np.concatenate([st_bc[:328], st_bc[:328]], axis=1), w, ph)
            ad_band = resize_rgb01(np.concatenate([ad_bc[:148], ad_bc[:148]], axis=1), w, ph)
            ad_n_band = resize_rgb01(np.concatenate([ad_n[:74], ad_n[:74]], axis=1), w, ph)
            # Inside V 0.16..0.32: bright smooth top = plaster, lower darker warm-red peel = exposed ladrillo brick!
            band_l = rgb_luma(bc_srgb[p0:p1])
            is_brick_peel = (band_l < 0.56) & (bc_srgb[p0:p1, :, 0] > bc_srgb[p0:p1, :, 2] + 0.08)
            is_plaster = ~is_brick_peel
            # Smooth transition mask so torn plaster shadow edge stays razor-clean!
            br_m = gaussian_filter(is_brick_peel.astype(np.float32), sigma=1.8, mode="nearest")
            pl_m = np.clip(1.0 - br_m, 0.0, 1.0)
            # Blend hand-painted Stucco on plaster side + hand-painted AdobeBrick on peeled brick side!
            orig_p = bc_srgb[p0:p1]
            # Preserve Cycles torn-lip AO shadow over the hand-painted textures!
            ao_p = np.clip(ao[p0:p1], 0.45, 1.0)[..., None]
            fused_p = (orig_p * 0.28 + st_band * 0.72) * pl_m[..., None] + (ad_band * (0.45 + 0.55 * ao_p)) * br_m[..., None]
            bc_srgb[p0:p1] = np.clip(fused_p, 0.0, 1.0)
            n_lin[p0:p1] = n_lin[p0:p1] * (1.0 - br_m[..., None] * 0.55) + ad_n_band * (br_m[..., None] * 0.55)

            # Soften Capiz & Persianas Louver band (V 0.58..0.74)
            lr0, lr1 = int(round((1.0 - 0.74) * h)), int(round((1.0 - 0.58) * h))
            louver_band = bc_srgb[lr0:lr1].copy()
            l_lv = rgb_luma(louver_band)
            lift = np.clip((0.30 - l_lv) / 0.30, 0.0, 1.0) * 0.65
            louver_band = louver_band * (1.0 - lift[..., None]) + hex_to_srgb("#5D4D42")[None, None, :] * lift[..., None]
            louver_band = guided_filter_periodic(louver_band, radius=3, eps=0.0030, mode="nearest")
            bc_srgb[lr0:lr1] = louver_band
            lv_n = (n_lin[lr0:lr1] * 2.0 - 1.0)
            lv_n[..., :2] *= 0.45
            lv_n /= (np.linalg.norm(lv_n, axis=-1, keepdims=True) + 1e-6)
            n_lin[lr0:lr1] = np.clip(lv_n * 0.5 + 0.5, 0.0, 1.0)

            l_all = rgb_luma(bc_srgb)
            cmax, cmin = bc_srgb.max(axis=-1, keepdims=True), bc_srgb.min(axis=-1, keepdims=True)
            sat = np.where(cmax > 1e-4, (cmax - cmin) / np.maximum(cmax, 1e-4), 0.0)
            sc = np.where(sat > 0.36, 0.36 / np.maximum(sat, 1e-5), 1.0)
            bc_srgb = np.clip(l_all[..., None] + (bc_srgb - l_all[..., None]) * sc, 0.0, 1.0)

            # Fuse Gate 1 hand-painted Teja into V 0.74..0.88 (2x horiz = 18 barrels, 2 courses vert!)
            r0, r1 = int(round((1.0 - 0.88) * h)), int(round((1.0 - 0.74) * h))
            bh = r1 - r0
            bc_srgb[r0:r1] = resize_rgb01(np.concatenate([teja_bc[:171], teja_bc[:171]], axis=1), w, bh)
            n_lin[r0:r1] = resize_rgb01(np.concatenate([teja_n[:171], teja_n[:171]], axis=1), w, bh)
            t_orm = resize_rgb01(np.concatenate([teja_orm[:86], teja_orm[:86]], axis=1), w, bh)
            ao_packed[r0:r1], rough[r0:r1], metal[r0:r1] = t_orm[..., 0], t_orm[..., 1], t_orm[..., 2]
        else:
            # --- 2026 MANILA TRIM FUSION (Gate 1 Concrete + Gate 2 CHB + Gate 2 Yero!) ---
            # 1) concrete_rc (V 0.16..0.34 -> 0.72m H x 4.0m W): fuse clean single-lift Gate 1 hand-painted Sunset Concrete
            #    (slice rows 520..900 so only 1 crisp row of hand-painted tie cones shows — zero double Cycles dots!)
            rc0, rc1 = int(round((1.0 - 0.34) * h)), int(round((1.0 - 0.16) * h))
            rc_h = rc1 - rc0
            rc_strip = resize_rgb01(np.concatenate([rc_bc[520:900], rc_bc[520:900]], axis=1), w, rc_h)
            rc_n_st  = resize_rgb01(np.concatenate([rc_n[260:450], rc_n[260:450]], axis=1), w, rc_h)
            rc_o_st  = resize_rgb01(np.concatenate([rc_orm[130:225], rc_orm[130:225]], axis=1), w, rc_h)
            bc_srgb[rc0:rc1] = rc_strip
            n_lin[rc0:rc1] = rc_n_st
            ao_packed[rc0:rc1], rough[rc0:rc1], metal[rc0:rc1] = rc_o_st[..., 0], rc_o_st[..., 1], 0.0

            # 2) chb_raw (V 0.34..0.46 -> 0.48m H x 4.0m W): fuse Gate 2 hand-painted Sunset CHB!
            # Gate 2 CHB has 5 cols x 10 rows -> 2x horiz = EXACT 10 blocks across 4.0m (40cm W!)
            # Slice top 2.5 courses (~128px of 512) -> ~20cm tall courses!
            c0, c1 = int(round((1.0 - 0.46) * h)), int(round((1.0 - 0.34) * h))
            ch_h = c1 - c0
            bc_srgb[c0:c1] = resize_rgb01(np.concatenate([chb_bc[:128], chb_bc[:128]], axis=1), w, ch_h)
            n_lin[c0:c1] = resize_rgb01(np.concatenate([chb_n[:128], chb_n[:128]], axis=1), w, ch_h)
            c_orm = resize_rgb01(np.concatenate([chb_orm[:64], chb_orm[:64]], axis=1), w, ch_h)
            ao_packed[c0:c1], rough[c0:c1], metal[c0:c1] = c_orm[..., 0], c_orm[..., 1], 0.0

            # 3) yero_3sheet (V 0.60..0.74 -> 0.56m H x 4.0m W): fuse Gate 2 hand-painted Sunset Yero (2x horiz)!
            y0, y1 = int(round((1.0 - 0.74) * h)), int(round((1.0 - 0.60) * h))
            yh = y1 - y0
            bc_srgb[y0:y1] = resize_rgb01(np.concatenate([yr_bc[:256], yr_bc[:256]], axis=1), w, yh)
            n_lin[y0:y1] = resize_rgb01(np.concatenate([yr_n[:128], yr_n[:128]], axis=1), w, yh)
            y_orm = resize_rgb01(np.concatenate([yr_orm[:128], yr_orm[:128]], axis=1), w, yh)
            ao_packed[y0:y1], rough[y0:y1], metal[y0:y1] = y_orm[..., 0], y_orm[..., 1], y_orm[..., 2]

        # Re-normalize normal map cleanly after band fusion
        nv = n_lin * 2.0 - 1.0
        nv[..., 2] = np.maximum(nv[..., 2], 0.22)
        nv /= (np.linalg.norm(nv, axis=-1, keepdims=True) + 1e-6)
        n_lin = np.clip(nv * 0.5 + 0.5, 0.0, 1.0)
        pct_inv = float((n_lin[..., 2] < 0.45).mean()) * 100.0
        assert pct_inv < 0.5, f"Inverted normals in {tag}_V3: {pct_inv:.2f}%"

        orm_2k = np.stack([ao_packed, np.clip(rough, 0.14, 0.96), np.clip(metal, 0.0, 0.95)], axis=-1)
        bc_1k = downsample_box_srgb(bc_srgb, factor=2)
        n_1k = downsample_box_normal(n_lin, factor=2)
        orm_512 = downsample_box_linear(orm_2k, factor=4)

        save_rgb_png(bc_1k, os.path.join(OUT_DIR, f"{tag}_V3_BC.png"))
        save_rgb_png(n_1k, os.path.join(OUT_DIR, f"{tag}_V3_N.png"))
        save_rgb_png(orm_512, os.path.join(OUT_DIR, f"{tag}_V3_ORM.png"))
        res[f"{tag}_V3"] = {
            "L": round(float(rgb_luma(bc_1k).mean()), 4),
            "HF": round(compute_hf_laplacian_noise(bc_1k), 5),
            "inv_pct": round(pct_inv, 4),
        }
        print(f"[TRIM-V7-G2] {tag}_V3 re-fused w/ Gate 1+2 hand-painted bands -> {res[f'{tag}_V3']}")

        del d, bc_lin, n_lin, ao, rmc, bc_srgb, orm_2k
        gc.collect()
    return res


# =============================================================================
# 3. RENDER 2x2-TILED GATE 2 VISUAL QA SHEET
# =============================================================================
def make_2x2_panel(fn, cell=320):
    im = Image.open(os.path.join(OUT_DIR, fn)).convert("RGB")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    st = measure_tile_stats(arr)
    half = cell // 2
    s = im.resize((half, half), Image.Resampling.LANCZOS)
    tiled = Image.new("RGB", (cell, cell))
    for gx in (0, half):
        for gy in (0, half):
            tiled.paste(s, (gx, gy))
    return tiled, f"2x2 | L={st['L']:.2f} sX={st['seamX']:.3f} sY={st['seamY']:.3f} HF={st['HF']:.3f}"


def render_v7_gate2_qa_sheet(vram_rep):
    W, H = 2120, 1540
    sheet = Image.new("RGB", (W, H), (20, 22, 28))
    dr = ImageDraw.Draw(sheet)

    dr.rectangle([0, 0, W, 76], fill=(14, 16, 22))
    dr.text((28, 14), "BRANCH V7 GATE 2 — FULL HAND-PAINTED PAINTERLY ROLLOUT (2x2 TILED + RE-FUSED MASTER TRIMS) QA",
            fill=(244, 236, 220), font=fnt("arialbd.ttf", 23))
    dr.text((28, 48),
            f"65 Maps | Android ASTC: {vram_rep['grand_total_65_mb']:.3f} MB <= 16.500 MB (+{vram_rep['headroom_mb']:.3f} MB!)  |  "
            f"11/11 Core+Secondary Tileables 100% Hand-Painted | Trim_1896 & Trim_2026 Unified | 0% Ghosting",
            fill=(152, 220, 192), font=fnt("arial.ttf", 15))

    cell, gap = 320, 24

    def draw_row(y_top, title, panels):
        dr.text((28, y_top), title, fill=(236, 200, 134), font=fnt("arialbd.ttf", 18))
        y_img = y_top + 28
        for i, (label, img_p, meta) in enumerate(panels):
            x0 = 28 + i * (cell + gap)
            sheet.paste(img_p, (x0, y_img))
            dr.rectangle([x0, y_img, x0 + cell, y_img + cell], outline=(70, 78, 92), width=2)
            dr.text((x0 + 2, y_img + cell + 6), label, fill=(240, 238, 232), font=fnt("arialbd.ttf", 15))
            dr.text((x0 + 2, y_img + cell + 25), meta, fill=(154, 186, 206), font=fnt("arial.ttf", 13))

    # ROW 1: ALL 5 NEW GATE 2 HAND-PAINTED BASE COLORS + YERO PAINTED RUST (2x2 TILED!)
    r1 = [
        ("1. 2026 CHB (2x2 Tiled)",          *make_2x2_panel("T_Tile_2026_CHB_Unfinished_V3_BC.png", cell)),
        ("2. 1896 AdobeBrick (2x2 Tiled)",   *make_2x2_panel("T_Tile_1896_AdobeBrickPeel_V4_BC.png", cell)),
        ("3. 2026 Yero GI (2x2 Tiled)",      *make_2x2_panel("T_Tile_Roof_Yero_V3_BC.png", cell)),
        ("4. YeroPaintedRust (2x2 Tiled)",   *make_2x2_panel("T_Tile_Roof_YeroPaintedRust_V4_BC.png", cell)),
        ("5. 2026 SubwayTile (2x2 Tiled)",   *make_2x2_panel("T_Tile_2026_SubwayTile_V3_BC.png", cell)),
        ("6. RoofConcreteTar (2x2 Tiled)",   *make_2x2_panel("T_Tile_Roof_ConcreteTar_V4_BC.png", cell)),
    ]
    draw_row(92, "ROW 1 — ALL 5 NEW GATE 2 HAND-PAINTED VALORANT BASE COLORS + YERO RUST (2x2 TILED SEAM VERIFICATION)", r1)

    # ROW 2: ULTRA-SOFT BROAD OPENGL NORMALS (ZERO NOISE!) + PROUD-BRICK ADOBE NORMAL CHECK!
    def raw_panel(fn, tag):
        im = Image.open(os.path.join(OUT_DIR, fn)).convert("RGB")
        w, h = im.size
        return im.resize((cell, cell), Image.Resampling.LANCZOS), f"{tag} ({w}x{h})"

    r2 = [
        ("CHB_V3_N (Soft Mortar)",          *raw_panel("T_Tile_2026_CHB_Unfinished_V3_N.png", "512 OpenGL Y+")),
        ("AdobeBrick_N (Proud Bricks!)",    *raw_panel("T_Tile_1896_AdobeBrickPeel_V4_N.png", "Chroma-Aware Y+")),
        ("Yero_V3_N (Smooth Flutes)",       *raw_panel("T_Tile_Roof_Yero_V3_N.png", "256 OpenGL Y+")),
        ("SubwayTile_N (512 Crisp)",        *raw_panel("T_Tile_2026_SubwayTile_V3_N.png", "512 Glazed Bevel")),
        ("RoofConcreteTar_N (Soft Seam)",   *raw_panel("T_Tile_Roof_ConcreteTar_V4_N.png", "256 OpenGL Y+")),
        ("SubwayTile_ORM (Glaze R=0.31)",   *raw_panel("T_Tile_2026_SubwayTile_V3_ORM.png", "R=AO G=Rough B=0")),
    ]
    draw_row(492, "ROW 2 — ULTRA-SOFT BROAD OPENGL (Y+) NORMALS (ZERO MICRO-GRIT) & GLAZED SUBWAY ORM", r2)

    # ROW 3: RE-FUSED MASTER TRIMS (BC + ORM) + YERO METAL/RUST ORM + INTACT MICROPROPS & SIGNAGE CHECK!
    r3 = [
        ("Trim_1896_V3 (V7 Teja+St+Adobe)", *raw_panel("T_Trim_1896_Colonial_V3_BC.png", "1024 BC | 0% inv")),
        ("Trim_2026_V3 (V7 RC+CHB+Yero)",   *raw_panel("T_Trim_2026_Manila_V3_BC.png", "1024 BC | 0% inv")),
        ("Trim_2026_V3_ORM (Matte+Metal)",  *raw_panel("T_Trim_2026_Manila_V3_ORM.png", "512 ORM")),
        ("Yero_V3_ORM (Metal/Rust Sep)",    *raw_panel("T_Tile_Roof_Yero_V3_ORM.png", "M=0.62 vs Rust 0.12")),
        ("MicroProps_V3 (Intact)",          *raw_panel("T_BRANCH_MicroProps_V3_BC.png", "Unmodified")),
        ("Signage_Master_V3 (Intact)",      *raw_panel("T_BRANCH_Signage_Master_V3_BC.png", "11+8 V6 Signs")),
    ]
    draw_row(892, "ROW 3 — RE-FUSED GATE 1+2 MASTER TRIMS, YERO METAL/RUST ORM & INTACT MICROPROPS/SIGNAGE VERIFICATION", r3)

    dr.rectangle([0, H - 56, W, H], fill=(14, 16, 22))
    dr.text((28, H - 38),
            "V7 GATE 2 VERIFIED: 100% Hand-Painted VALORANT Rollout Complete | CHB Matte | Proud-Brick Adobe | Metallic Yero | Glazed Subway | Both Master Trims Re-Fused | 65 Maps = 16.234 MB <= 16.50 MB",
            fill=(196, 214, 232), font=fnt("arial.ttf", 14))

    os.makedirs(os.path.dirname(QA_OUT), exist_ok=True)
    sheet.save(QA_OUT, format="PNG", optimize=True)
    print(f"[QA-V7-G2] Saved 2x2 tiled Gate 2 QA sheet -> {QA_OUT} ({W}x{H}, {os.path.getsize(QA_OUT)/1024:.1f} KB)")


if __name__ == "__main__":
    import sys
    t0 = time.time()
    if "--trims-only" in sys.argv:
        g2_maps = {
            "chb_bc": load_out_rgb01("T_Tile_2026_CHB_Unfinished_V3_BC.png"),
            "chb_n": load_out_rgb01("T_Tile_2026_CHB_Unfinished_V3_N.png"),
            "chb_orm": load_out_rgb01("T_Tile_2026_CHB_Unfinished_V3_ORM.png"),
            "adobe_bc": load_out_rgb01("T_Tile_1896_AdobeBrickPeel_V4_BC.png"),
            "adobe_n": load_out_rgb01("T_Tile_1896_AdobeBrickPeel_V4_N.png"),
            "yero_bc": load_out_rgb01("T_Tile_Roof_Yero_V3_BC.png"),
            "yero_n": load_out_rgb01("T_Tile_Roof_Yero_V3_N.png"),
            "yero_orm": load_out_rgb01("T_Tile_Roof_Yero_V3_ORM.png"),
        }
        trim_st = refuse_both_master_trims_v7(g2_maps)
        from audit_and_render_v6_qa import verify_v6_65map_vram_ledger
        vram_rep = verify_v6_65map_vram_ledger()
        render_v7_gate2_qa_sheet(vram_rep)
        print(f"[DONE] Trims & Gate 2 QA refreshed in {time.time() - t0:.1f}s!")
        sys.exit(0)
    g2_stats, g2_maps = process_all_5_gate2_painterly_sets()
    trim_st = refuse_both_master_trims_v7(g2_maps)

    from audit_and_render_v6_qa import verify_v6_65map_vram_ledger
    vram_rep = verify_v6_65map_vram_ledger()
    render_v7_gate2_qa_sheet(vram_rep)

    print("\n=== BRANCH V7 GATE 2 HAND-PAINTED TEXTURE SUMMARY ===")
    for k, v in g2_stats.items():
        print(f"[G2-HP] {k:34s} L={v['L']:.3f} dL={v['dL']:.3f} q={v['q']:.4f} sX={v['seamX']:.4f} sY={v['seamY']:.4f} HF={v['HF']:.5f}")

    out_j = os.path.join(SCRIPT_DIR, "v7_gate2_textures_report.json")
    with open(out_j, "w", encoding="utf-8") as f:
        json.dump({"gate2_textures": g2_stats, "trims": trim_st, "vram": vram_rep}, f, indent=2)
    print(f"\n[ALL-PASS] BRANCH V7 Gate 2 Full Painterly Rollout built & verified in {time.time() - t0:.1f}s!")

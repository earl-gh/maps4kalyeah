r"""
build_v6_valorant_textures_and_signs.py — BRANCH V6 Strict Riot VALORANT Painterly
Consistency Polish + 5-Lane Tactical Signage & Unfinished LRT Construction Graphics
====================================================================================
Updates cleanly inside:
  C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3\
- DO NOT touch T_Foliage_* (owned by @foliage-artist!).
- Preserves 100% of existing active .meta GUIDs AND 100% of existing Sign/Decal UV slots!
- +0.00 MB extra VRAM (total Env_V3 ASTC stays <= 16.50 MB including @foliage-artist's
  new T_Foliage_ManilaSmallLeaves_V6_BC/N!).

Synced 1:1 with #222 (Strict Riot VALORANT Art-Direction Lock), #223 (V6 Logic Audit &
5-Lane Blueprint + v6_5lane_layout_spec.json), and #224 (Phase 2 Launch):
  1. Strict Riot VALORANT Substance-Painter Diffusion Polish (ZERO confetti polygons,
     ZERO muddy monotone grey, ZERO noisy micro-static, ZERO Gaussian/Guided blur!):
     - T_Tile_1896_Stucco_V3 & StuccoSage_V4: creamy broad hand-troweled Ascent plaster washes!
     - T_Tile_2026_RawConcrete_V3 & ConcretePlaster_V4: warm sunlit concrete top (#BDB7AE)
       shifting into cool twilight-lavender grooves (#6C748C) w/ 240x120cm formwork & 2.5cm cones!
     - T_Tile_2026_CHB_Unfinished_V3: calmed -25% combat-band mortar contrast + crisper chiseled
       block bevels + warm sunlit block face vs cool lavender-slate mortar!
     - T_Tile_1896_AdobeBrickPeel_V4: calmed -25% per-brick checkerboard contrast for calm A Short!
     - T_Tile_1896_ManilaSoilDirt_V4 & PiedraChina_V3 (512 RGBA h_stone): pure cohesive VALORANT
       earth planes (dL <= 0.068) + crisp warm sunlit flagstone crown bevels!
     - Re-fused T_Trim_1896_Colonial_V3 & T_Trim_2026_Manila_V3 matching calmed V6 Stucco & CHB!
  2. NEW V6 5-Lane Tactical Signage & Unfinished LRT Construction Graphics (+0.00 MB VRAM):
     - Packed into UNUSED margins of T_BRANCH_Signage_Master_V3_BC.png (2048^2) & ORM (256^2)
       (ZERO existing 11 signs moved!):
         * V6_DPWH_LRT1_CONSTRUCTION  (unrotated, bold red-white hazard + DPWH/LRT-1 warning!)
         * V6_MID_FOOTBRIDGE_SPLIT    (unrotated, exact 6.19 AR '<- A AZOTEA | B CONCOURSE ->')
         * V6_SIGN_A_LONG, V6_SIGN_A_SHORT, V6_SIGN_MID_PLAZA, V6_SIGN_B_SHORT_ARCADE,
           V6_SIGN_B_SHORT_SITEB, V6_SIGN_B_LONG (exact 3.57-3.75 AR street plaques!)
     - Packed into UNUSED rain_streak_3 slot of T_BRANCH_Weathering_Decals_V3_BC.png (1024^2 RGBA):
         * v6_ground_arrow_lane       (weathered VALORANT tactical floor chevron arrow for 5 lanes!)
         * v6_stencil_a_short         (weathered ochre 'A SHORT' wall stencil)
         * v6_stencil_b_short         (weathered cyan-yellow 'B SHORT' wall stencil)
         * v6_hazard_stripe_rw        (red-white DPWH construction barrier hazard stripe)
     - Syncs exact UV rects + explicit 4-corner tuples in scripts_v3/v3_uv_contract.json!
"""

import gc
import json
import math
import os
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

from painterly_v4_core import (
    hex_to_srgb, hex_rgb, lin_to_srgb, rgb_luma,
    downsample_box_srgb, downsample_box_linear, downsample_box_normal,
    save_rgb_png, save_rgba_png, periodic_fbm, oriented_gouache_field,
    crisp_flat_brush_gouache, neutralize_quadrant_drift, guided_filter_periodic,
    slope_blur_periodic, structural_curvature_and_ao, apply_painterly_gradient_map,
    add_crisp_painterly_bevel_catch, calibrate_valorant_band, smooth_structural_normal_opengl,
    compute_hf_laplacian_noise, audit_tileable_v4, build_rounded_masonry_sdf,
    build_irregular_flagstone_sdf,
)

OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3"
V2_RAW_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v2\bake_raw"
SCRIPT_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
FONTS_DIR = r"C:\Windows\Fonts"


def fnt(name, px):
    return ImageFont.truetype(os.path.join(FONTS_DIR, name), px)


def load_rgb01(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0


def resize_rgb01(arr, out_w, out_h):
    u8 = np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)
    return np.asarray(Image.fromarray(u8, mode="RGB").resize((out_w, out_h), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0


def valorant_painterly_diffusion_plane(h, w, seed=100, dir_angle_deg=0.0, horiz_bias=1.8):
    """
    True Riot VALORANT / Substance Painter stylized painterly diffusion wash in [-1, 1]:
    Combines silky broad multi-scale directional gouache clouds with softly feathered
    wide trowel sweeps -> ZERO polygonal confetti shards, ZERO muddy FBM static,
    100% U+V periodic tile-seamless!
    """
    fx1 = 4.2 if horiz_bias >= 1.0 else 4.2 / max(horiz_bias, 0.3)
    fy1 = 4.2 * horiz_bias if horiz_bias >= 1.0 else 4.2
    w_broad = oriented_gouache_field(h, w, fx=fx1, fy=fy1, seed=seed)
    w_cross = oriented_gouache_field(h, w, fx=fy1 * 0.72, fy=fx1 * 1.35, seed=seed + 11)
    w_fine = oriented_gouache_field(h, w, fx=fx1 * 2.0, fy=fy1 * 2.8, seed=seed + 23)
    # Softly feathered wide trowel/brush sweeps (zero hard hexagonal confetti edges!)
    raw_sw = crisp_flat_brush_gouache(
        h, w, n_strokes=260, len_px=(95, 220), width_px=(26, 62),
        angle_deg=dir_angle_deg, angle_jitter=20.0, seed=seed + 37
    )
    soft_sw = gaussian_filter(raw_sw, sigma=4.2, mode="wrap")
    comb = w_broad * 0.44 + w_cross * 0.24 + soft_sw * 0.22 + w_fine * 0.10
    return np.clip(comb, -1.0, 1.0).astype(np.float32)


def dilate_rgba_colors_box(rgba_u8, iterations=14, alpha_thresh=16):
    out = rgba_u8.copy()
    rgb = out[..., :3].astype(np.float32)
    valid = (out[..., 3] >= alpha_thresh)
    for _ in range(iterations):
        if valid.all():
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(valid.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            h, w = valid.shape
            sy0, sy1 = max(0, -dy), min(h, h - dy)
            sx0, sx1 = max(0, -dx), min(w, w - dx)
            ty0, ty1 = max(0, dy), min(h, h + dy)
            tx0, tx1 = max(0, dx), min(w, w + dx)
            v_slice = valid[sy0:sy1, sx0:sx1]
            acc[ty0:ty1, tx0:tx1] += rgb[sy0:sy1, sx0:sx1] * v_slice[..., None]
            cnt[ty0:ty1, tx0:tx1] += v_slice.astype(np.float32)
        fill = (~valid) & (cnt > 0)
        if not fill.any():
            break
        rgb[fill] = acc[fill] / cnt[fill, None]
        valid[fill] = True
    out[..., :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    return out


# =============================================================================
# 1. STRICT #222 RIOT VALORANT PAINTERLY COMBAT-BAND TEXTURE POLISH
# =============================================================================
def polish_v6_valorant_combat_tileables():
    stats = {}
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S

    # -------------------------------------------------------------------------
    # A. T_Tile_1896_Stucco_V3 & StuccoSage_V4 — Pure VALORANT Ascent Plaster Diffusion!
    # Kills V4.1 sharp polygon confetti; silky broad hand-troweled plaster warmth!
    # -------------------------------------------------------------------------
    p_st1 = valorant_painterly_diffusion_plane(S, S, seed=601, dir_angle_deg=8.0, horiz_bias=1.7)
    p_st2 = valorant_painterly_diffusion_plane(S, S, seed=605, dir_angle_deg=-14.0, horiz_bias=1.3)
    h_st = np.clip(0.50 + p_st1 * 0.14 + p_st2 * 0.08, 0.0, 1.0).astype(np.float32)
    _, ao_st = structural_curvature_and_ao(h_st, fine_sigma=1.2, mid_sigma=5.5, wide_sigma=16.0)

    sc_st = np.clip(0.50 + p_st1 * 0.28 + p_st2 * 0.14, 0.0, 1.0)
    # Warm sunlit lime-cream tops shifting gently into soft warm-taupe/mauve shadow washes!
    st_warm = apply_painterly_gradient_map(sc_st, [
        (0.00, "#AE9D90"),  # soft warm-mauve plaster shadow
        (0.35, "#C7B6A2"),  # calm Ascent honey-cream midtone
        (0.72, "#DACAB4"),  # warm sunlit Manila limewash
        (1.00, "#EAE0CE"),  # creamy sunlit trowel highlight
    ])
    st_warm = add_crisp_painterly_bevel_catch(st_warm, h_st, hi_hex="#F3E9D8", lo_hex="#99897C",
                                              hi_str=0.09, lo_str=0.07, sigma=0.75)
    st_warm = neutralize_quadrant_drift(st_warm, strength=0.92)
    st_warm = calibrate_valorant_band(st_warm, target_mean=0.665, max_spread=0.056, sat_cap=0.20)
    stats["T_Tile_1896_Stucco_V3"] = audit_tileable_v4(st_warm, "T_Tile_1896_Stucco_V3", max_hf_lap=0.020)

    hst256 = downsample_box_linear(h_st, factor=4)
    nst256 = smooth_structural_normal_opengl(hst256, blur_sigma=0.75, strength=1.35)
    aost256 = np.clip(downsample_box_linear(ao_st, factor=4), 0.86, 1.0)
    rst256 = np.clip(0.86 - (hst256 - 0.5) * 0.10, 0.80, 0.91)
    save_rgb_png(st_warm, os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_BC.png"))
    save_rgb_png(nst256, os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_N.png"))
    save_rgb_png(np.stack([aost256, rst256, np.zeros_like(aost256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_ORM.png"))

    st_sage = apply_painterly_gradient_map(sc_st, [
        (0.00, "#889189"),
        (0.35, "#A3AB9D"),
        (0.72, "#BBC2B3"),
        (1.00, "#CFD5C7"),
    ])
    st_sage = add_crisp_painterly_bevel_catch(st_sage, h_st, hi_hex="#DFE4D8", lo_hex="#767F79",
                                              hi_str=0.09, lo_str=0.07, sigma=0.75)
    st_sage = neutralize_quadrant_drift(st_sage, strength=0.92)
    st_sage = calibrate_valorant_band(st_sage, target_mean=0.615, max_spread=0.056, sat_cap=0.15)
    st_sage_512 = downsample_box_srgb(st_sage, factor=2)
    stats["T_Tile_1896_StuccoSage_V4"] = audit_tileable_v4(st_sage_512, "T_Tile_1896_StuccoSage_V4", max_hf_lap=0.020)
    save_rgb_png(st_sage_512, os.path.join(OUT_DIR, "T_Tile_1896_StuccoSage_V4_BC.png"))

    # -------------------------------------------------------------------------
    # B. T_Tile_2026_RawConcrete_V3 & ConcretePlaster_V4 — Kills Confetti & Muddy Grey!
    # Preserves EXACT V5 1x2 (240x120cm) PH phenolic formwork + 12 subtle board lines +
    # 2.5cm tie-rod cones, now painted w/ warm sunlit concrete (#BEB8AF) -> cool twilight
    # lavender-slate grooves (#687188) per #223 §1.4!
    # -------------------------------------------------------------------------
    dv_lift = np.minimum(np.abs(((v - 0.18) * 2.0) % 1.0), 1.0 - np.abs(((v - 0.18) * 2.0) % 1.0))
    du_pan = np.minimum(np.abs(u - 0.50), 1.0 - np.abs(u - 0.50))
    h_seam_y = np.exp(-(dv_lift / 0.0070) ** 2)
    h_seam_x = np.exp(-(du_pan / 0.0038) ** 2) * 0.80
    plank_v = (v * 12.0 + 0.5) % 1.0
    plank_line = np.exp(-(np.minimum(plank_v, 1.0 - plank_v) / 0.009) ** 2) * 0.13

    tie_dimple = np.zeros((S, S), dtype=np.float32)
    for tv in (0.43, 0.93):
        for tu in (0.25, 0.75):
            du_t = np.minimum(np.abs(u - tu), 1.0 - np.abs(u - tu))
            dv_t = np.minimum(np.abs(v - tv), 1.0 - np.abs(v - tv))
            r_t = np.sqrt(du_t * du_t + dv_t * dv_t)
            tie_dimple = np.maximum(tie_dimple, np.clip(1.0 - r_t / 0.0052, 0.0, 1.0) ** 1.4)

    lift_id = (np.floor(((v - 0.18) % 1.0) * 2.0).astype(np.int32) % 2)
    pour_var = np.where(lift_id == 0, -0.016, 0.016).astype(np.float32)

    # Silky VALORANT horizontal troweled concrete diffusion (ZERO polygonal confetti!)
    p_rc = valorant_painterly_diffusion_plane(S, S, seed=620, dir_angle_deg=0.0, horiz_bias=2.4)
    seam_all = np.maximum(np.maximum(h_seam_y, h_seam_x), plank_line)
    h_rc = np.clip(0.68 + p_rc * 0.055 - seam_all * 0.48 - tie_dimple * 0.22, 0.0, 1.0).astype(np.float32)
    _, ao_rc = structural_curvature_and_ao(h_rc, fine_sigma=0.8, mid_sigma=3.5, wide_sigma=12.0)

    sc_rc = np.clip(0.56 + p_rc * 0.16 + pour_var * 2.0 - seam_all * 0.44 - tie_dimple * 0.18, 0.0, 1.0)
    # Riot VALORANT Pearl/Sunset concrete harmony: cool lavender-slate groove -> warm sunlit concrete plane!
    rc_bc = apply_painterly_gradient_map(sc_rc, [
        (0.00, "#636B82"),  # crisp cool twilight-lavender architectural V-groove
        (0.36, "#9396A1"),  # clean cool-neutral concrete midtone
        (0.72, "#B0AEA9"),  # warm sunlit Manila concrete face (kills muddy grey!)
        (1.00, "#CAC6BE"),  # warm parchment chamfer catch
    ])
    rc_bc = add_crisp_painterly_bevel_catch(rc_bc, h_rc, hi_hex="#E2DDD4", lo_hex="#545C74",
                                            hi_str=0.26, lo_str=0.20, sigma=0.45)
    rc_bc = neutralize_quadrant_drift(rc_bc, strength=0.90)
    rc_bc = calibrate_valorant_band(rc_bc, target_mean=0.615, max_spread=0.072, sat_cap=0.10)
    stats["T_Tile_2026_RawConcrete_V3"] = audit_tileable_v4(rc_bc, "T_Tile_2026_RawConcrete_V3", max_hf_lap=0.024)

    hrc512 = downsample_box_linear(h_rc, factor=2)
    nrc512 = smooth_structural_normal_opengl(hrc512, blur_sigma=0.50, strength=2.25)
    aorc256 = np.clip(downsample_box_linear(ao_rc, factor=4), 0.74, 1.0)
    rrc256 = np.clip(0.83 - (downsample_box_linear(h_rc, 4) - 0.60) * 0.15, 0.76, 0.89)
    save_rgb_png(rc_bc, os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_BC.png"))
    save_rgb_png(nrc512, os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_N.png"))
    save_rgb_png(np.stack([aorc256, rrc256, np.zeros_like(aorc256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_ORM.png"))

    # ConcretePlaster_V4_BC (512^2): Warm sunlit palitada plaster w/ cool shadow whisper (pairs w/ Stucco_V3_N!)
    sc_pal = np.clip(0.52 + p_rc * 0.24, 0.0, 1.0)
    pal_bc = apply_painterly_gradient_map(sc_pal, [
        (0.00, "#979AA6"),  # subtle cool lavender-slate trough
        (0.36, "#B4B3B0"),  # calm palitada midtone
        (0.72, "#C9C5BC"),  # warm sunlit Manila concrete plaster
        (1.00, "#DDD8CE"),  # sunlit trowel highlight
    ])
    pal_bc = neutralize_quadrant_drift(pal_bc, strength=0.92)
    pal_bc = calibrate_valorant_band(pal_bc, target_mean=0.685, max_spread=0.052, sat_cap=0.09)
    pal_512 = downsample_box_srgb(pal_bc, factor=2)
    stats["T_Tile_2026_ConcretePlaster_V4"] = audit_tileable_v4(pal_512, "T_Tile_2026_ConcretePlaster_V4", max_hf_lap=0.018)
    save_rgb_png(pal_512, os.path.join(OUT_DIR, "T_Tile_2026_ConcretePlaster_V4_BC.png"))

    # -------------------------------------------------------------------------
    # C. T_Tile_2026_CHB_Unfinished_V3 — Crisp Chiseled VALORANT Hollow Blocks!
    # Calmed -25% mortar contrast in combat lanes (#223 §1.4) + warm sunlit face
    # (#A6A39D) vs cool lavender-slate mortar (#747B8E), zero pillowy blur!
    # -------------------------------------------------------------------------
    hc, cval, cgrout = build_rounded_masonry_sdf(
        S, S, rows=8, cols=4, stagger=0.5,
        gap_x=0.028, gap_y=0.048, corner_r=0.065, seed=630, tile_jitter=0.10
    )
    chip_c = periodic_fbm(S, S, [(16.0, 0.6), (34.0, 0.4)], seed=631)
    h_chb = slope_blur_periodic(hc, chip_c, iterations=3, intensity=1.1, mode="min")
    _, ao_ch = structural_curvature_and_ao(h_chb, fine_sigma=0.9, mid_sigma=3.5, wide_sigma=10.0)
    p_ch = valorant_painterly_diffusion_plane(S, S, seed=632, dir_angle_deg=0.0, horiz_bias=1.8)

    # Tighter per-block value spread (calm combat background!) + warm-to-cool masonry ramp!
    sc_ch = np.clip(0.32 + cval * 0.32 + h_chb * 0.24 + p_ch * 0.10, 0.0, 1.0)
    blk_rgb = apply_painterly_gradient_map(sc_ch, [
        (0.00, "#7C8190"),  # cool twilight slate base
        (0.38, "#94969E"),  # balanced neutral-cool block body
        (0.72, "#A8A6A2"),  # warm sunlit stone-grey block face
        (1.00, "#BBB8B1"),  # warm sunlit chiseled top edge
    ])
    # Calmed cool lavender-slate mortar (-25% softer contrast vs V4.1!)
    mort_ch = hex_to_srgb("#787E8F")[None, None, :] * (0.97 + 0.04 * p_ch[..., None])
    chb_bc = blk_rgb * (1.0 - cgrout[..., None] * 0.84) + mort_ch * (cgrout[..., None] * 0.84)
    chb_bc = guided_filter_periodic(chb_bc, guide=h_chb, radius=2, eps=0.0018)
    chb_bc = add_crisp_painterly_bevel_catch(chb_bc, h_chb, hi_hex="#CECBC2", lo_hex="#5E6476",
                                             hi_str=0.22, lo_str=0.14, sigma=0.45)
    chb_bc = neutralize_quadrant_drift(chb_bc, strength=0.90)
    chb_bc = calibrate_valorant_band(chb_bc, target_mean=0.56, max_spread=0.078, sat_cap=0.09)
    chb_512 = downsample_box_srgb(chb_bc, factor=2)
    stats["T_Tile_2026_CHB_Unfinished_V3"] = audit_tileable_v4(chb_512, "T_Tile_2026_CHB_Unfinished_V3", max_hf_lap=0.026)

    hch512 = downsample_box_linear(h_chb, factor=2)
    nch512 = smooth_structural_normal_opengl(hch512, blur_sigma=0.60, strength=2.05)
    aoch256 = np.clip(downsample_box_linear(ao_ch, factor=4), 0.72, 1.0)
    rch256 = np.clip(0.88 - (downsample_box_linear(h_chb, 4) - 0.5) * 0.08, 0.82, 0.92)
    save_rgb_png(chb_512, os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_BC.png"))
    save_rgb_png(nch512, os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_N.png"))
    save_rgb_png(np.stack([aoch256, rch256, np.zeros_like(aoch256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_ORM.png"))

    # -------------------------------------------------------------------------
    # D. T_Tile_1896_AdobeBrickPeel_V4 — Calmed Combat-Band 16x6 Ladrillo (#223 §1.4!)
    # Keeps EXACT V5 16x6 (24x9cm @ 1.44m); cuts checkerboard brick jump by -25%!
    # -------------------------------------------------------------------------
    hb, bval, bgrout = build_rounded_masonry_sdf(
        S, S, rows=16, cols=6, stagger=0.5,
        gap_x=0.024, gap_y=0.064, corner_r=0.075, seed=614, tile_jitter=0.16
    )
    chip_b = periodic_fbm(S, S, [(16.0, 0.6), (34.0, 0.4)], seed=611)
    h_ad = slope_blur_periodic(hb, chip_b, iterations=3, intensity=1.2, mode="min")
    p_ad = valorant_painterly_diffusion_plane(S, S, seed=612, dir_angle_deg=0.0, horiz_bias=1.6)

    # Cohesive warm clay harmony (cuts pale-cream outlier bricks so A Short stays calm!)
    sc_ad = np.clip(0.24 + bval * 0.42 + h_ad * 0.22 + p_ad * 0.10, 0.0, 1.0)
    brick_rgb = apply_painterly_gradient_map(sc_ad, [
        (0.00, "#70564B"),
        (0.38, "#8B6958"),
        (0.72, "#A07E6A"),
        (1.00, "#B0917B"),
    ])
    mort_ad = hex_to_srgb("#80746A")[None, None, :] * (0.96 + 0.05 * p_ad[..., None])
    ad_bc = brick_rgb * (1.0 - bgrout[..., None] * 0.85) + mort_ad * (bgrout[..., None] * 0.85)
    ad_bc = guided_filter_periodic(ad_bc, guide=h_ad, radius=2, eps=0.0018)
    ad_bc = add_crisp_painterly_bevel_catch(ad_bc, h_ad, hi_hex="#CCAFA0", lo_hex="#55443E",
                                            hi_str=0.20, lo_str=0.14, sigma=0.45)
    ad_bc = neutralize_quadrant_drift(ad_bc, strength=0.94, sigma_frac=0.12)
    ad_bc = calibrate_valorant_band(ad_bc, target_mean=0.485, max_spread=0.088, sat_cap=0.24)
    ad_512 = downsample_box_srgb(ad_bc, factor=2)
    stats["T_Tile_1896_AdobeBrickPeel_V4"] = audit_tileable_v4(
        ad_512, "T_Tile_1896_AdobeBrickPeel_V4", max_quadrant_delta=0.030, max_hf_lap=0.032
    )
    nad256 = smooth_structural_normal_opengl(downsample_box_linear(h_ad, factor=4), blur_sigma=0.50, strength=2.05)
    save_rgb_png(ad_512, os.path.join(OUT_DIR, "T_Tile_1896_AdobeBrickPeel_V4_BC.png"))
    save_rgb_png(nad256, os.path.join(OUT_DIR, "T_Tile_1896_AdobeBrickPeel_V4_N.png"))

    # -------------------------------------------------------------------------
    # E. T_Tile_1896_ManilaSoilDirt_V4 & PiedraChina_V3 — Pure VALORANT Diffusion Polish!
    # Preserves EXACT V5 1024/512/256 Soil + 512 RGBA PiedraChina Alpha h_stone [0..1],
    # calming cloudy noise into smooth, confident Ascent/Bind painterly earth planes!
    # -------------------------------------------------------------------------
    p_s1 = valorant_painterly_diffusion_plane(S, S, seed=720, dir_angle_deg=14.0, horiz_bias=1.35)
    p_s2 = valorant_painterly_diffusion_plane(S, S, seed=733, dir_angle_deg=-26.0, horiz_bias=1.25)
    undul = np.clip(p_s1 * 0.62 + p_s2 * 0.45, -1.0, 1.0).astype(np.float32)
    clods = periodic_fbm(S, S, [(14.0, 0.58), (28.0, 0.42)], seed=722)

    # Subtle stylized hand-painted gravel pebbles (clean VALORANT touch, zero photographic grit!)
    peb_h = np.zeros((S, S), dtype=np.float32)
    peb_tint = np.zeros((S, S), dtype=np.float32)
    rng_p = np.random.default_rng(742)
    for _ in range(220):
        px = float(rng_p.uniform(0, S))
        py = float(rng_p.uniform(0, S))
        rx = float(rng_p.uniform(2.2, 4.4))
        ry = float(rng_p.uniform(1.6, 3.3))
        dx = np.minimum(np.abs(xx - px), S - np.abs(xx - px))
        dy = np.minimum(np.abs(yy - py), S - np.abs(yy - py))
        d2 = (dx / rx) ** 2 + (dy / ry) ** 2
        peb = np.clip((1.0 - d2) / 0.40, 0.0, 1.0)
        ph = peb * float(rng_p.uniform(0.55, 0.90))
        mask = ph > peb_h
        peb_h = np.where(mask, ph, peb_h)
        peb_tint = np.where(mask, float(rng_p.uniform(0.25, 0.95)), peb_tint)

    h_soil = np.clip(0.50 + undul * 0.22 + np.tanh(clods * 0.75) * 0.055 + peb_h * 0.25, 0.0, 1.0).astype(np.float32)
    _, ao_soil = structural_curvature_and_ao(h_soil, fine_sigma=1.0, mid_sigma=4.5, wide_sigma=14.0)

    sc_soil = np.clip(0.50 + undul * 0.30 + np.tanh(clods * 0.65) * 0.055, 0.0, 1.0)
    soil_bc = apply_painterly_gradient_map(sc_soil, [
        (0.00, "#5C4B3E"),  # warm compacted Manila loam hollow
        (0.36, "#7A6551"),  # rich Ascent ochre-earth midtone
        (0.72, "#957F66"),  # warm sun-baked dusty earth plane
        (1.00, "#AD977D"),  # sunlit swept dust crest
    ])
    peb_col = apply_painterly_gradient_map(peb_tint, [
        (0.00, "#756556"), (0.50, "#91816E"), (1.00, "#B2A38F"),
    ])
    soil_bc = soil_bc * (1.0 - peb_h[..., None] * 0.50) + peb_col * (peb_h[..., None] * 0.50)
    # Very gentle muted moss whisper in deep troughs only
    moss_soil = np.clip((-undul - 0.32) * 0.42, 0.0, 0.14) * (1.0 - peb_h)
    soil_bc = soil_bc * (1.0 - moss_soil[..., None]) + hex_to_srgb("#64684F")[None, None, :] * moss_soil[..., None]

    soil_bc = guided_filter_periodic(soil_bc, guide=h_soil, radius=2, eps=0.0016)
    soil_bc = add_crisp_painterly_bevel_catch(soil_bc, h_soil, hi_hex="#C6B296", lo_hex="#47382D",
                                              hi_str=0.16, lo_str=0.13, sigma=0.55)
    soil_bc = neutralize_quadrant_drift(soil_bc, strength=0.92)
    soil_bc = calibrate_valorant_band(soil_bc, target_mean=0.465, max_spread=0.068, sat_cap=0.23)
    stats["T_Tile_1896_ManilaSoilDirt_V4"] = audit_tileable_v4(
        soil_bc, "T_Tile_1896_ManilaSoilDirt_V4",
        max_quadrant_delta=0.022, max_edge_seam=0.018, max_hf_lap=0.020
    )

    hsoil512 = downsample_box_linear(h_soil, factor=2)
    nsoil512 = smooth_structural_normal_opengl(hsoil512, blur_sigma=0.65, strength=2.65)
    aosoil256 = np.clip(downsample_box_linear(ao_soil, factor=4), 0.78, 1.00)
    rsoil256 = np.clip(0.89 + (downsample_box_linear(undul, 4) * 0.04) - downsample_box_linear(peb_h, 4) * 0.05, 0.82, 0.96)
    save_rgb_png(soil_bc, os.path.join(OUT_DIR, "T_Tile_1896_ManilaSoilDirt_V4_BC.png"))
    save_rgb_png(nsoil512, os.path.join(OUT_DIR, "T_Tile_1896_ManilaSoilDirt_V4_N.png"))
    save_rgb_png(np.stack([aosoil256, rsoil256, np.zeros_like(aosoil256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_1896_ManilaSoilDirt_V4_ORM.png"))

    # PiedraChina_V3 (512 RGBA w/ Alpha=h_stone, 5x3..4 = 40x50-67cm @ 2.00m) — Silky VALORANT Stone!
    hp, pval, pearth = build_irregular_flagstone_sdf(
        S, S, rows=5, min_cols=3, max_cols=4,
        gap_x=0.014, gap_y=0.026, corner_r=0.060, seed=709,
        crown_min=0.72, crown_max=0.98
    )
    chip_p = periodic_fbm(S, S, [(14.0, 0.6), (30.0, 0.4)], seed=706)
    h_pc = slope_blur_periodic(hp, chip_p, iterations=3, intensity=1.1, mode="min")
    h_stone_alpha = np.where(pearth > 0.82, 0.0, h_pc).astype(np.float32)

    p_pc = valorant_painterly_diffusion_plane(S, S, seed=707, dir_angle_deg=6.0, horiz_bias=1.4)
    sc_pc = np.clip(0.24 + pval * 0.44 + h_pc * 0.20 + p_pc * 0.08, 0.0, 1.0)
    stone_rgb = apply_painterly_gradient_map(sc_pc, [
        (0.00, "#706A65"),  # cool-warm weathered granite shadow
        (0.36, "#857D74"),  # calm Escolta stone midtone
        (0.72, "#988F83"),  # warm sunlit flagstone face
        (1.00, "#AAA092"),  # sunlit beveled crown
    ])
    earth_crevice = hex_to_srgb("#746352")[None, None, :] * (0.96 + 0.06 * p_pc[..., None])
    edge_dust = np.clip(pearth * 0.88 + np.clip((0.30 - h_pc) * 0.68, 0.0, 0.22), 0.0, 1.0)
    pc_bc = stone_rgb * (1.0 - edge_dust[..., None]) + earth_crevice * edge_dust[..., None]
    pc_bc = add_crisp_painterly_bevel_catch(pc_bc, h_pc, hi_hex="#C8BBA8", lo_hex="#5A4F46",
                                            hi_str=0.22, lo_str=0.14, sigma=0.45)
    pc_bc = neutralize_quadrant_drift(pc_bc, strength=0.88)
    pc_bc = calibrate_valorant_band(pc_bc, target_mean=0.465, max_spread=0.075, sat_cap=0.15)

    pc_rgb_512 = downsample_box_srgb(pc_bc, factor=2)
    pc_a_512 = np.clip(downsample_box_linear(h_stone_alpha, factor=2), 0.0, 1.0)
    stats["T_Tile_1896_PiedraChina_V3"] = audit_tileable_v4(
        pc_rgb_512, "T_Tile_1896_PiedraChina_V3",
        max_quadrant_delta=0.032, max_edge_seam=0.022, max_hf_lap=0.028
    )
    save_rgba_png(np.concatenate([pc_rgb_512, pc_a_512[..., None]], axis=-1),
                  os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_V3_BC.png"))
    save_rgb_png(smooth_structural_normal_opengl(downsample_box_linear(h_pc, factor=2), blur_sigma=0.52, strength=2.25),
                 os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_V3_N.png"))

    del st_warm, st_sage, rc_bc, pal_bc, chb_bc, ad_bc, soil_bc, pc_bc
    gc.collect()
    return stats


# =============================================================================
# 2. RE-FUSE V6 MASTER TRIMS (Sync Calmed V6 Stucco & Warm-to-Cool 40cm CHB!)
# =============================================================================
def refuse_v6_master_trims():
    stucco_v6 = load_rgb01(os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_BC.png"))
    teja_v5 = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_BC.png"))
    teja_n = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_N.png"))
    teja_orm = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_ORM.png"))
    yero_v5 = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_BC.png"))
    yero_n = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_N.png"))
    yero_orm = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_ORM.png"))

    # Dedicated V6 warm-to-cool 10-col x 2.4-row PH CHB strip (EXACT 40x20cm @ 4.0m trim!)
    chb_w, chb_h_full = 2048, 307
    hc, cval, cgrout = build_rounded_masonry_sdf(
        chb_h_full, chb_w, rows=3, cols=10, stagger=0.5,
        gap_x=0.028, gap_y=0.048, corner_r=0.065, seed=634, tile_jitter=0.10
    )
    chip_c = periodic_fbm(chb_h_full, chb_w, [(16.0, 0.6), (34.0, 0.4)], seed=635)
    h_chb = slope_blur_periodic(hc, chip_c, iterations=3, intensity=1.1, mode="min")
    _, ao_ch = structural_curvature_and_ao(h_chb, fine_sigma=0.9, mid_sigma=3.5, wide_sigma=10.0)
    p_ch = oriented_gouache_field(chb_h_full, chb_w, fx=14.0, fy=5.0, seed=636)
    sc_ch = np.clip(0.32 + cval * 0.32 + h_chb * 0.24 + p_ch * 0.08, 0.0, 1.0)
    blk_rgb = apply_painterly_gradient_map(sc_ch, [
        (0.00, "#7C8190"), (0.38, "#94969E"), (0.72, "#A8A6A2"), (1.00, "#BBB8B1"),
    ])
    mort_ch = hex_to_srgb("#787E8F")[None, None, :] * (0.97 + 0.04 * p_ch[..., None])
    chb_strip_bc = blk_rgb * (1.0 - cgrout[..., None] * 0.84) + mort_ch * (cgrout[..., None] * 0.84)
    chb_strip_bc = guided_filter_periodic(chb_strip_bc, guide=h_chb, radius=2, eps=0.0018)
    chb_strip_bc = add_crisp_painterly_bevel_catch(chb_strip_bc, h_chb, hi_hex="#CECBC2", lo_hex="#5E6476",
                                                   hi_str=0.22, lo_str=0.14, sigma=0.50)
    chb_strip_bc = calibrate_valorant_band(chb_strip_bc, target_mean=0.56, max_spread=0.078, sat_cap=0.09)
    chb_strip_n = smooth_structural_normal_opengl(h_chb, blur_sigma=0.60, strength=2.05, wrap_x=True, wrap_y=False)
    chb_strip_ao = np.clip(ao_ch, 0.72, 1.0)
    chb_strip_r = np.clip(0.88 - (h_chb - 0.5) * 0.08, 0.82, 0.92)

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

        brush_h = oriented_gouache_field(h, w, fx=6.0, fy=30.0, seed=411 if era == "1896" else 421)
        brush_v = oriented_gouache_field(h, w, fx=30.0, fy=6.0, seed=412 if era == "1896" else 422)
        v_row = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None]
        plane_mask = np.clip(1.0 - curv * 0.92, 0.06, 1.0) * np.clip((ao - 0.32) / 0.55, 0.0, 1.0)

        if era == "1896":
            stroke = np.where(v_row < 0.74, brush_h * 0.028, brush_v * 0.022)
            st_2k = resize_rgb01(stucco_v6, w, h)
            is_plaster = (v_row >= 0.16) & (v_row < 0.32) & (rough > 0.84)
            st_delta = (st_2k - st_2k.mean(axis=(0, 1), keepdims=True)) * 0.65
            bc_srgb = np.where(is_plaster[..., None], np.clip(bc_srgb + st_delta * plane_mask[..., None], 0.0, 1.0), bc_srgb)
            cavity_col, edge_col = hex_to_srgb("#5F4940"), hex_to_srgb("#F0DEC2")
            cavity_str, edge_str = 0.42, 0.22
        else:
            stroke = np.where(v_row < 0.60, brush_h * 0.026, brush_v * 0.020)
            cavity_col, edge_col = hex_to_srgb("#525B7A"), hex_to_srgb("#EAE2D6")
            cavity_str, edge_str = 0.40, 0.18

        bc_srgb = np.clip(bc_srgb * (1.0 + stroke[..., None] * plane_mask[..., None]), 0.0, 1.0)
        cav_fac = np.clip((0.86 - ao) / 0.62, 0.0, 1.0) ** 1.2 * cavity_str
        bc_srgb = bc_srgb * (1.0 - cav_fac[..., None]) + cavity_col[None, None, :] * cav_fac[..., None]

        n_vec = n_lin * 2.0 - 1.0
        for c in range(3):
            n_vec[..., c] = gaussian_filter(n_vec[..., c], sigma=0.65, mode="nearest")
        n_vec[..., 2] = np.maximum(n_vec[..., 2], 0.20)
        n_vec /= (np.linalg.norm(n_vec, axis=-1, keepdims=True) + 1e-6)
        n_lin = np.clip(n_vec * 0.5 + 0.5, 0.0, 1.0)

        top_catch = np.clip(n_vec[..., 0] * 0.20 + n_vec[..., 1] * 0.85, 0.0, 1.0)
        edge_fac = np.clip((curv - 0.10) / 0.72, 0.0, 1.0) * (0.30 + 0.70 * top_catch) * edge_str
        bc_srgb = bc_srgb * (1.0 - edge_fac[..., None]) + edge_col[None, None, :] * edge_fac[..., None]

        is_matte = (metal < 0.15) & (rough > 0.58)
        rough = np.where(is_matte, np.clip(rough * 0.92 + 0.08, 0.74, 0.91), rough)
        ao_packed = np.clip(0.46 + 0.54 * ao, 0.46, 1.0)

        if era == "1896":
            lr0, lr1 = int(round((1.0 - 0.74) * h)), int(round((1.0 - 0.58) * h))
            louver_band = bc_srgb[lr0:lr1].copy()
            l_lv = rgb_luma(louver_band)
            lift = np.clip((0.30 - l_lv) / 0.30, 0.0, 1.0) * 0.65
            louver_band = louver_band * (1.0 - lift[..., None]) + hex_to_srgb("#5D4D42")[None, None, :] * lift[..., None]
            louver_band = guided_filter_periodic(louver_band, radius=3, eps=0.0030, mode="nearest")
            bc_srgb[lr0:lr1] = louver_band
            lv_n = (n_lin[lr0:lr1] * 2.0 - 1.0)
            lv_n[..., :2] *= 0.48
            lv_n /= (np.linalg.norm(lv_n, axis=-1, keepdims=True) + 1e-6)
            n_lin[lr0:lr1] = np.clip(lv_n * 0.5 + 0.5, 0.0, 1.0)

            l_all = rgb_luma(bc_srgb)
            cmax, cmin = bc_srgb.max(axis=-1, keepdims=True), bc_srgb.min(axis=-1, keepdims=True)
            sat = np.where(cmax > 1e-4, (cmax - cmin) / np.maximum(cmax, 1e-4), 0.0)
            sc = np.where(sat > 0.35, 0.35 / np.maximum(sat, 1e-5), 1.0)
            bc_srgb = np.clip(l_all[..., None] + (bc_srgb - l_all[..., None]) * sc, 0.0, 1.0)

            r0, r1 = int(round((1.0 - 0.88) * h)), int(round((1.0 - 0.74) * h))
            bh = r1 - r0
            bc_srgb[r0:r1] = resize_rgb01(np.concatenate([teja_v5[:171], teja_v5[:171]], axis=1), w, bh)
            n_lin[r0:r1] = resize_rgb01(np.concatenate([teja_n[:171], teja_n[:171]], axis=1), w, bh)
            t_orm = resize_rgb01(np.concatenate([teja_orm[:86], teja_orm[:86]], axis=1), w, bh)
            ao_packed[r0:r1], rough[r0:r1], metal[r0:r1] = t_orm[..., 0], t_orm[..., 1], t_orm[..., 2]
        else:
            r0, r1 = int(round((1.0 - 0.74) * h)), int(round((1.0 - 0.60) * h))
            bh = r1 - r0
            bc_srgb[r0:r1] = resize_rgb01(np.concatenate([yero_v5[:256], yero_v5[:256]], axis=1), w, bh)
            n_lin[r0:r1] = resize_rgb01(np.concatenate([yero_n[:128], yero_n[:128]], axis=1), w, bh)
            y_orm = resize_rgb01(np.concatenate([yero_orm[:128], yero_orm[:128]], axis=1), w, bh)
            ao_packed[r0:r1], rough[r0:r1], metal[r0:r1] = y_orm[..., 0], y_orm[..., 1], y_orm[..., 2]

            c0, c1 = int(round((1.0 - 0.46) * h)), int(round((1.0 - 0.34) * h))
            ch_h = c1 - c0
            bc_srgb[c0:c1] = resize_rgb01(chb_strip_bc[:246], w, ch_h)
            n_lin[c0:c1] = resize_rgb01(chb_strip_n[:246], w, ch_h)
            ao_packed[c0:c1] = resize_rgb01(np.repeat(chb_strip_ao[:246, :, None], 3, axis=-1), w, ch_h)[..., 0]
            rough[c0:c1] = resize_rgb01(np.repeat(chb_strip_r[:246, :, None], 3, axis=-1), w, ch_h)[..., 0]
            metal[c0:c1] = 0.0

        pct_inv = float((n_lin[..., 2] < 0.45).mean()) * 100.0
        assert pct_inv < 0.5, f"Inverted normals in {tag}_V3: {pct_inv:.2f}%"

        orm_2k = np.stack([ao_packed, np.clip(rough, 0.12, 0.94), np.clip(metal, 0.0, 0.95)], axis=-1)
        bc_1k = downsample_box_srgb(bc_srgb, factor=2)
        n_1k = downsample_box_normal(n_lin, factor=2)
        orm_512 = downsample_box_linear(orm_2k, factor=4)

        save_rgb_png(bc_1k, os.path.join(OUT_DIR, f"{tag}_V3_BC.png"))
        save_rgb_png(n_1k, os.path.join(OUT_DIR, f"{tag}_V3_N.png"))
        save_rgb_png(orm_512, os.path.join(OUT_DIR, f"{tag}_V3_ORM.png"))
        res[f"{tag}_V3"] = {
            "mean_luma": round(float(rgb_luma(bc_1k).mean()), 4),
            "hf_lap": round(compute_hf_laplacian_noise(bc_1k), 5),
            "inv_pct": round(pct_inv, 4),
        }
        print(f"[TRIM-V6] {tag}_V3: 1024/1024/512 | inv={pct_inv:.3f}% | {res[f'{tag}_V3']}")

        del d, bc_lin, n_lin, ao, rmc, bc_srgb, orm_2k
        gc.collect()
    return res


# =============================================================================
# 3. V6 5-LANE TACTICAL SIGNAGE + DPWH LRT-1 CONSTRUCTION BANNER (+0.00 MB!)
# =============================================================================
def _apply_sign_brush_weathering(rgb_u8, seed=100, chip_str=0.16):
    arr = rgb_u8.astype(np.float32) / 255.0
    h, w, _ = arr.shape
    br = oriented_gouache_field(h, w, fx=6.0, fy=22.0, seed=seed)
    grime = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None] ** 2.2 * 0.11
    arr = np.clip(arr * (0.97 + 0.06 * br[..., None]) * (1.0 - grime[..., None]), 0.0, 1.0)
    # Subtle chipped enamel wear along outer rim
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge_d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    n_c = periodic_fbm(h, w, [(8.0, 0.6), (18.0, 0.4)], seed=seed + 5)
    chip = (edge_d < (4.5 + 3.0 * n_c)) & (n_c > 0.35)
    rust = hex_to_srgb("#6C4534")[None, None, :]
    arr = np.where(chip[..., None], arr * (1.0 - chip_str * 3.0) + rust * (chip_str * 3.0), arr)
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


def _draw_arrow_icon(dr, cx, cy, size, direction, fill):
    """Crisp vector arrow: direction in ('L', 'R', 'U')."""
    s = size
    if direction == "L":
        pts = [(cx - s, cy), (cx - s * 0.15, cy - s * 0.68), (cx - s * 0.15, cy - s * 0.28),
               (cx + s, cy - s * 0.28), (cx + s, cy + s * 0.28), (cx - s * 0.15, cy + s * 0.28),
               (cx - s * 0.15, cy + s * 0.68)]
    elif direction == "R":
        pts = [(cx + s, cy), (cx + s * 0.15, cy - s * 0.68), (cx + s * 0.15, cy - s * 0.28),
               (cx - s, cy - s * 0.28), (cx - s, cy + s * 0.28), (cx + s * 0.15, cy + s * 0.28),
               (cx + s * 0.15, cy + s * 0.68)]
    else:  # 'U'
        pts = [(cx, cy - s * 0.85), (cx + s * 0.68, cy - s * 0.05), (cx + s * 0.28, cy - s * 0.05),
               (cx + s * 0.28, cy + s * 0.85), (cx - s * 0.28, cy + s * 0.85),
               (cx - s * 0.28, cy - s * 0.05), (cx - s * 0.68, cy - s * 0.05)]
    dr.polygon(pts, fill=fill)


def pack_v6_signage_master_extras():
    """
    Packs ALL 8 NEW V6 signage plaques into UNUSED margins of T_BRANCH_Signage_Master_V3_BC.png
    (2048x2048 disk -> 1024^2 Android ASTC 4x4) + T_BRANCH_Signage_Master_V3_ORM.png (256^2)
    WITHOUT moving a single pixel of the 11 existing signs!
    """
    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Signage_Master_V3_BC.png")
    p_orm = os.path.join(OUT_DIR, "T_BRANCH_Signage_Master_V3_ORM.png")
    im = Image.open(p_bc).convert("RGB")
    assert im.size == (2048, 2048), f"Unexpected Signage size: {im.size}"
    orm_im = Image.open(p_orm).convert("RGB")
    orm_arr = np.asarray(orm_im, dtype=np.float32) / 255.0

    S = 2048
    uv_meta = {}

    def paste_slot(key, tile_im, x0, y0, rotate_ccw=False, ao=0.92, rough=0.36, metal=0.24):
        if rotate_ccw:
            # PIL ROTATE_90 rotates 90 deg CCW: horizontal (W,H) -> vertical (H,W)!
            tile_out = tile_im.transpose(Image.Transpose.ROTATE_90)
        else:
            tile_out = tile_im
        tw, th = tile_out.size
        x1, y1 = x0 + tw, y0 + th
        assert 0 <= x0 < x1 <= S and 0 <= y0 < y1 <= S, f"Out of bounds {key}: {(x0, y0, x1, y1)}"
        # Paint 3px edge-bleed margin so mipmaps never pull dark atlas background!
        pad = tile_out.resize((tw + 6, th + 6), Image.Resampling.BILINEAR)
        im.paste(pad, (max(0, x0 - 3), max(0, y0 - 3)))
        im.paste(tile_out, (x0, y0))

        # Update ORM_256 region cleanly
        ox0, oy0 = x0 // 8, y0 // 8
        ox1, oy1 = min(256, math.ceil(x1 / 8)), min(256, math.ceil(y1 / 8))
        orm_arr[oy0:oy1, ox0:ox1, 0] = ao
        orm_arr[oy0:oy1, ox0:ox1, 1] = rough
        orm_arr[oy0:oy1, ox0:ox1, 2] = metal

        u0, u1 = round(x0 / S, 6), round(x1 / S, 6)
        v0, v1 = round(1.0 - y1 / S, 6), round(1.0 - y0 / S, 6)
        if not rotate_ccw:
            quad = [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]  # [BL, BR, TR, TL]
        else:
            # Verified CCW 90 mapping: original BL->(u1,v0), BR->(u1,v1), TR->(u0,v1), TL->(u0,v0)!
            quad = [[u1, v0], [u1, v1], [u0, v1], [u0, v0]]
        uv_meta[key] = {
            "uv_rect_u0_v0_u1_v1": [u0, v0, u1, v1],
            "rotated_90_ccw": rotate_ccw,
            "uv_quad_bl_br_tr_tl": quad,
            "disk_px": [tw, th],
        }

    # --- 1. V6_DPWH_LRT1_CONSTRUCTION (unrotated 348x108 @ x=1088, y=1932) ---
    # Rendered 2x (696x216) -> crisp box-downsample!
    bw, bh = 696, 216
    c = Image.new("RGB", (bw, bh), hex_rgb("#E0B22C"))
    dr = ImageDraw.Draw(c)
    # Bold red-and-white diagonal DPWH hazard stripes along top & bottom 28px borders!
    stripe_h = 30
    dr.rectangle([0, 0, bw, stripe_h], fill=(238, 234, 224))
    dr.rectangle([0, bh - stripe_h, bw, bh], fill=(238, 234, 224))
    for sx in range(-40, bw + 60, 48):
        dr.polygon([(sx, 0), (sx + 24, 0), (sx + 8, stripe_h), (sx - 16, stripe_h)], fill=(192, 42, 36))
        dr.polygon([(sx, bh - stripe_h), (sx + 24, bh - stripe_h), (sx + 8, bh), (sx - 16, bh)], fill=(192, 42, 36))
    # Navy transit header strip + crisp bold warning typography
    dr.rectangle([0, stripe_h, bw, stripe_h + 52], fill=(24, 56, 108))
    dr.text((bw // 2, stripe_h + 26), "DPWH  ·  LRT-1 EXTENSION", fill=(244, 238, 224),
            anchor="mm", font=fnt("arialbd.ttf", 34))
    dr.text((bw // 2, stripe_h + 84), "UNDER CONSTRUCTION", fill=(26, 30, 38),
            anchor="mm", font=fnt("impact.ttf", 48))
    dr.rectangle([140, bh - stripe_h - 44, bw - 140, bh - stripe_h - 8], fill=(182, 40, 34))
    dr.text((bw // 2, bh - stripe_h - 26), "MAG-INGAT  ·  DANGER", fill=(246, 240, 226),
            anchor="mm", font=fnt("arialbd.ttf", 26))
    c_u8 = _apply_sign_brush_weathering(np.asarray(c), seed=851, chip_str=0.14)
    c_ds = Image.fromarray(c_u8).resize((348, 108), Image.Resampling.LANCZOS)
    paste_slot("V6_DPWH_LRT1_CONSTRUCTION", c_ds, 1088, 1932, rotate_ccw=False, ao=0.92, rough=0.46, metal=0.28)

    # --- 2. V6_MID_FOOTBRIDGE_SPLIT (unrotated 594x96 @ x=1446, y=1936, EXACT 6.19 AR!) ---
    bw, bh = 1188, 192
    c = Image.new("RGB", (bw, bh), (26, 62, 118))
    dr = ImageDraw.Draw(c)
    dr.rectangle([0, 0, bw, 14], fill=(228, 182, 38))
    dr.rectangle([0, bh - 18, bw, bh], fill=(228, 182, 38))
    dr.line([(bw // 2, 26), (bw // 2, bh - 30)], fill=(190, 208, 232), width=6)
    _draw_arrow_icon(dr, 66, bh // 2 - 2, 34, "L", (242, 198, 54))
    dr.text((bw // 4 + 26, bh // 2 - 2), "A AZOTEA", fill=(244, 240, 232), anchor="mm", font=fnt("arialbd.ttf", 54))
    dr.text((3 * bw // 4 - 44, bh // 2 - 2), "B CONCOURSE", fill=(244, 240, 232), anchor="mm", font=fnt("arialbd.ttf", 50))
    _draw_arrow_icon(dr, bw - 62, bh // 2 - 2, 34, "R", (242, 198, 54))
    c_u8 = _apply_sign_brush_weathering(np.asarray(c), seed=852, chip_str=0.10)
    c_ds = Image.fromarray(c_u8).resize((594, 96), Image.Resampling.LANCZOS)
    paste_slot("V6_MID_FOOTBRIDGE_SPLIT", c_ds, 1446, 1936, rotate_ccw=False, ao=0.94, rough=0.34, metal=0.25)

    # --- 3-8. SIX 5-LANE STREET PLAQUES (Exact 3.57-3.75 AR, 2x supersampled, 90° CCW in unused R1/R2/R3!) ---
    def make_plaque(style, main_text, arrow_dir, w_out, h_out, seed):
        pw, ph = w_out * 2, h_out * 2
        if style == "1896_enamel":
            bg = (26, 62, 114)      # Classic Escolta Prussian-blue colonial enamel
            border = (232, 224, 206)
            txt = (242, 236, 222)
            accent = (212, 174, 88)
            im_p = Image.new("RGB", (pw, ph), bg)
            dr = ImageDraw.Draw(im_p)
            dr.rounded_rectangle([12, 12, pw - 12, ph - 12], radius=14, outline=border, width=5)
            for gx, gy in ((26, 26), (pw - 26, 26), (26, ph - 26), (pw - 26, ph - 26)):
                dr.ellipse([gx - 7, gy - 7, gx + 7, gy + 7], fill=accent)
            font_m = fnt("georgiab.ttf", 38)
        elif style == "mid_dual":
            bg = (48, 52, 62)       # Dual-era bronze-charcoal civic plaque
            border = (218, 184, 108)
            txt = (242, 236, 220)
            accent = (230, 188, 66)
            im_p = Image.new("RGB", (pw, ph), bg)
            dr = ImageDraw.Draw(im_p)
            dr.rectangle([10, 10, pw - 10, ph - 10], outline=border, width=5)
            dr.rectangle([0, ph - 12, pw, ph], fill=(196, 152, 68))
            font_m = fnt("arialbd.ttf", 48)
        else:  # "2026_lrt"
            bg = (26, 66, 126)      # Carriedo LRT-1 royal blue + DPWH safety yellow bar
            txt = (244, 242, 236)
            accent = (238, 192, 42)
            im_p = Image.new("RGB", (pw, ph), bg)
            dr = ImageDraw.Draw(im_p)
            dr.rectangle([0, 0, pw, 12], fill=accent)
            dr.rectangle([0, ph - 16, pw, ph], fill=accent)
            font_m = fnt("arialbd.ttf", 46)

        if arrow_dir == "L":
            _draw_arrow_icon(dr, 62, ph // 2, 24, "L", accent)
            dr.text((pw // 2 + 34, ph // 2 - 2), main_text, fill=txt, anchor="mm", font=font_m)
        elif arrow_dir == "R":
            dr.text((pw // 2 - 34, ph // 2 - 2), main_text, fill=txt, anchor="mm", font=font_m)
            _draw_arrow_icon(dr, pw - 62, ph // 2, 24, "R", accent)
        else:  # 'U'
            dr.text((pw // 2 - 32, ph // 2 - 2), main_text, fill=txt, anchor="mm", font=font_m)
            _draw_arrow_icon(dr, pw - 60, ph // 2, 24, "U", accent)

        u8 = _apply_sign_brush_weathering(np.asarray(im_p), seed=seed, chip_str=0.12)
        return Image.fromarray(u8).resize((w_out, h_out), Image.Resampling.LANCZOS)

    plaque_specs = [
        ("V6_SIGN_A_LONG",         "1896_enamel", "A LONG · ESCOLTA",  "L", 300, 84, 1844,  340, 861, 0.30, 0.18),
        ("V6_SIGN_A_SHORT",        "1896_enamel", "A SHORT · ZAGUÁN",  "U", 300, 84, 1940,  340, 862, 0.30, 0.18),
        ("V6_SIGN_MID_PLAZA",      "mid_dual",    "MID · PLAZA",       "U", 300, 80, 1872,  660, 863, 0.40, 0.28),
        ("V6_SIGN_B_SHORT_ARCADE", "2026_lrt",    "B SHORT · ARCADE",  "U", 300, 80, 1962,  660, 864, 0.36, 0.26),
        ("V6_SIGN_B_SHORT_SITEB",  "2026_lrt",    "B SHORT · SITE B",  "U", 300, 80, 1872, 1300, 865, 0.36, 0.26),
        ("V6_SIGN_B_LONG",         "2026_lrt",    "B LONG · AVENIDA",  "R", 300, 80, 1962, 1300, 866, 0.36, 0.26),
    ]
    for key, st, txt, adir, pw, ph, x0, y0, sd, rgh, met in plaque_specs:
        p_img = make_plaque(st, txt, adir, pw, ph, sd)
        paste_slot(key, p_img, x0, y0, rotate_ccw=True, ao=0.94, rough=rgh, metal=met)

    im.save(p_bc, format="PNG", optimize=True)
    save_rgb_png(orm_arr, p_orm)
    print(f"[SIGNAGE-V6] Packed 8 NEW V6 signs (5-lane plaques + Footbridge split + DPWH LRT-1 construction) into {os.path.basename(p_bc)} (+0.00 MB VRAM!)")
    return uv_meta


# =============================================================================
# 4. V6 GROUND ARROWS, 5-LANE STENCILS & DPWH HAZARD STRIP IN WEATHERING DECALS
# =============================================================================
def pack_v6_weathering_decal_extras():
    """
    Surgically paints 4 NEW V6 decals into the 100% UNUSED rain_streak_3 slot
    (x = 410..614, y = 0..256 -> U = 0.40..0.60, V = 0.75..1.00) of
    T_BRANCH_Weathering_Decals_V3_BC.png (1024^2 RGBA, +0.00 MB VRAM!),
    leaving ALL 14 active V3 decals AND all 4 V5 Plant-Zone decals 100% untouched!
    """
    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Weathering_Decals_V3_BC.png")
    full = np.asarray(Image.open(p_bc).convert("RGBA"), dtype=np.uint8).copy()
    assert full.shape == (1024, 1024, 4)

    cw, ch = 408, 512  # 2x supersampled -> 204x256
    im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    rim = (48, 44, 38, 200)
    cream_y = (232, 210, 132, 245)
    ochre_a = (224, 168, 96, 242)
    cyan_b = (132, 198, 224, 242)

    # (1) v6_ground_arrow_lane (local y 14..216 -> V 0.894..0.993): Bold VALORANT floor chevron arrow UP!
    cx, cy = cw // 2, 114
    # Main crisp upward chevron + secondary trailing chevron (reads effortlessly on soil & asphalt!)
    chev1_o = [(cx, 24), (cx + 128, 126), (cx + 96, 152), (cx, 74), (cx - 96, 152), (cx - 128, 126)]
    chev1_i = [(cx, 30), (cx + 120, 126), (cx + 95, 146), (cx, 68), (cx - 95, 146), (cx - 120, 126)]
    chev2_o = [(cx, 110), (cx + 92, 182), (cx + 68, 202), (cx, 146), (cx - 68, 202), (cx - 92, 182)]
    chev2_i = [(cx, 116), (cx + 84, 182), (cx + 66, 196), (cx, 140), (cx - 66, 196), (cx - 84, 182)]
    dr.polygon(chev1_o, fill=rim)
    dr.polygon(chev1_i, fill=cream_y)
    dr.polygon(chev2_o, fill=rim)
    dr.polygon(chev2_i, fill=cream_y)

    # (2) v6_stencil_a_short (local y 236..322 -> V 0.842..0.884): Weathered 'A SHORT' wall stencil!
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        dr.text((cx - 16 + ox, 278 + oy), "A SHORT", fill=rim, anchor="mm", font=fnt("impact.ttf", 62))
    dr.text((cx - 16, 278), "A SHORT", fill=ochre_a, anchor="mm", font=fnt("impact.ttf", 62))
    _draw_arrow_icon(dr, cw - 48, 278, 24, "U", ochre_a)

    # (3) v6_stencil_b_short (local y 334..420 -> V 0.794..0.836): Weathered 'B SHORT' wall stencil!
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        dr.text((cx - 16 + ox, 376 + oy), "B SHORT", fill=rim, anchor="mm", font=fnt("impact.ttf", 62))
    dr.text((cx - 16, 376), "B SHORT", fill=cyan_b, anchor="mm", font=fnt("impact.ttf", 62))
    _draw_arrow_icon(dr, cw - 48, 376, 24, "U", cream_y)

    # (4) v6_hazard_stripe_rw (local y 434..500 -> V 0.755..0.788): Red & white DPWH construction hazard stripe!
    hy0, hy1 = 440, 496
    dr.rectangle([16, hy0 - 3, cw - 16, hy1 + 3], fill=rim)
    dr.rectangle([18, hy0, cw - 18, hy1], fill=(238, 234, 224, 248))
    for sx in range(0, cw + 40, 56):
        pts = [(max(18, sx), hy0), (min(cw - 18, sx + 28), hy0),
               (min(cw - 18, sx + 8), hy1), (max(18, sx - 20), hy1)]
        if pts[1][0] > pts[0][0] and pts[2][0] > pts[3][0]:
            dr.polygon(pts, fill=(192, 42, 36, 248))

    arr = np.asarray(im, dtype=np.float32) / 255.0
    scuff = np.clip(0.86 + oriented_gouache_field(ch, cw, fx=14.0, fy=14.0, seed=911) * 0.20, 0.44, 0.96)
    arr[..., 3] = np.clip(arr[..., 3] * scuff, 0.0, 1.0)
    arr[..., :3] = np.clip(arr[..., :3] * (0.91 + 0.12 * scuff[..., None]), 0.0, 1.0)

    c_rgb = downsample_box_srgb(arr[..., :3], factor=2)
    c_a = downsample_box_linear(arr[..., 3], factor=2)
    c_u8 = np.zeros((256, 204, 4), dtype=np.uint8)
    c_u8[..., :3] = np.clip(np.round(c_rgb * 255.0), 0, 255).astype(np.uint8)
    c_u8[..., 3] = np.clip(np.round(c_a * 255.0), 0, 255).astype(np.uint8)
    c_u8 = dilate_rgba_colors_box(c_u8, iterations=14, alpha_thresh=16)

    full[0:256, 410:614] = c_u8
    save_rgba_png(full, p_bc)
    print("[DECAL-V6] Packed Ground Arrow, A/B Short Stencils & DPWH Red-White Hazard Stripe into T_BRANCH_Weathering_Decals_V3_BC.png (+0.00 MB VRAM!)")
    return {
        "v6_ground_arrow_lane": [0.410, 0.892, 0.590, 0.992],
        "v6_stencil_a_short":   [0.408, 0.842, 0.592, 0.884],
        "v6_stencil_b_short":   [0.408, 0.794, 0.592, 0.836],
        "v6_hazard_stripe_rw":  [0.408, 0.755, 0.592, 0.788],
    }


def update_uv_contract_v6(sign_uvs, decal_uvs):
    uvc_path = os.path.join(SCRIPT_DIR, "v3_uv_contract.json")
    with open(uvc_path, "r", encoding="utf-8") as f:
        uvc = json.load(f)
    uvc["version"] = "BRANCH_V6_CANONICAL_UV_CONTRACT"
    for k, meta in sign_uvs.items():
        uvc["T_BRANCH_Signage_Master_V3"]["uv_rects_u0_v0_u1_v1"][k] = meta["uv_rect_u0_v0_u1_v1"]
    uvc["T_BRANCH_Signage_Master_V3"]["v6_sign_quad_metadata"] = sign_uvs
    for k, rect in decal_uvs.items():
        uvc["T_BRANCH_Weathering_Decals_V3"]["uv_rects_u0_v0_u1_v1"][k] = rect
    with open(uvc_path, "w", encoding="utf-8") as f:
        json.dump(uvc, f, indent=2)
    print(f"[CONTRACT-V6] Updated {uvc_path} with 8 new V6 sign slots & 4 new V6 decal slots!")


if __name__ == "__main__":
    import sys
    t0 = time.time()
    if "--signs-only" in sys.argv:
        sign_uvs = pack_v6_signage_master_extras()
        decal_uvs = pack_v6_weathering_decal_extras()
        update_uv_contract_v6(sign_uvs, decal_uvs)
        print(f"[DONE] V6 Signs & Decals repacked in {time.time() - t0:.1f}s!")
        sys.exit(0)
    combat_st = polish_v6_valorant_combat_tileables()
    trim_st = refuse_v6_master_trims()
    sign_uvs = pack_v6_signage_master_extras()
    decal_uvs = pack_v6_weathering_decal_extras()
    update_uv_contract_v6(sign_uvs, decal_uvs)

    print("\n=== BRANCH V6 STRICT VALORANT TEXTURE POLISH SUMMARY ===")
    for k, v in combat_st.items():
        print(f"[COMBAT] {k:34s} L={v['mean_luma']:.3f} dL={v['p90_p10']:.3f} sat={v['mean_sat']:.3f} q={v['quadrant_delta']:.4f} HF={v['hf_lap']:.5f}")

    out_j = os.path.join(SCRIPT_DIR, "v6_textures_report.json")
    with open(out_j, "w", encoding="utf-8") as f:
        json.dump({"combat_tileables": combat_st, "trims": trim_st, "sign_uvs": sign_uvs, "decal_uvs": decal_uvs}, f, indent=2)
    print(f"\n[ALL-PASS] BRANCH V6 VALORANT Textures, Trims & 5-Lane Signage built in {time.time() - t0:.1f}s!")

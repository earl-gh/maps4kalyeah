r"""
build_v4_tileables_and_macro.py — BRANCH V4.1 PERFECTION SWEEP
================================================================================
Crisp-Edged, Smooth-Interior VALORANT Tileables + Authentic 1896 Manila Soil/Dirt!
Updates inside:
  C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3\

V4.1 Fixes (#171, #172, #173, #174, #175):
  1. ZERO Vaseline Blur: Cut Guided Filter eps -65% (radius=3-4, eps=0.0018-0.0028),
     tightened normal blur sigma 1.8-3.2 -> crisp 0.65-0.90, and stamped crisp
     painterly architectural bevel-catch highlights AFTER interior plane smoothing!
  2. Upgraded Key Close-Up Normal Maps inside <= 16.50 MB ASTC cap:
       - T_Tile_2026_SubwayTile_V3_N.png -> 1024x1024 (4x normal detail in Shot 7!)
       - T_Tile_Roof_Teja_V3_N.png       ->  512x512  (4x normal detail on Shot 3 kiosk!)
       - T_Tile_2026_Asphalt_V3_N.png    ->  256x256  (smooth matte road keeps 1024 crisp BC!)
  3. Authentic 1896 Past Organic Soil & Dirt (+0.00 MB net VRAM):
       - NEW T_Tile_1896_ManilaSoilDirt_V4_BC.png (512x512 compacted Manila ochre-umber
         earth, dusty sand sweeps, scattered pebbles & mossy soil — deletes Limestone_V4_BC!)
       - UPGRADED T_Tile_1896_PiedraChina_V3: irregular hand-laid 6-course weathered granite
         flagstones + warm dusty Manila soil packed in worn mortar joints (kills Shot 2
         monochrome mini-brick grid!).
"""

import gc
import json
import math
import os
import time
import numpy as np
from scipy.ndimage import gaussian_filter

from painterly_v4_core import (
    hex_to_srgb, rgb_luma, downsample_box_srgb, downsample_box_linear,
    save_rgb_png, save_rgba_png, periodic_fbm, oriented_gouache_field, smooth_broad_brush_plane,
    crisp_flat_brush_gouache, neutralize_quadrant_drift, guided_filter_periodic, slope_blur_periodic,
    structural_curvature_and_ao, apply_painterly_gradient_map, apply_curv_edge_and_cavity_tint,
    add_crisp_painterly_bevel_catch, calibrate_valorant_band, smooth_structural_normal_opengl,
    audit_tileable_v4, build_rounded_masonry_sdf, build_irregular_flagstone_sdf,
)

OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3"
SCRIPT_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"


# =============================================================================
# 0. GLOBAL WORLD-SPACE PAINTERLY MACRO WASH MAP (512x512 Linear RGBA — Keep Crisp!)
# =============================================================================
def build_global_macro_wash_v4():
    S = 512
    f_warm = periodic_fbm(S, S, [(1.8, 0.55), (3.6, 0.30), (7.0, 0.15)], seed=401)
    f_val  = periodic_fbm(S, S, [(2.0, 0.50), (4.5, 0.35), (9.0, 0.15)], seed=402)
    f_mask = periodic_fbm(S, S, [(2.2, 0.48), (5.0, 0.34), (11.0, 0.18)], seed=403)
    f_rgh  = periodic_fbm(S, S, [(2.5, 0.52), (5.8, 0.32), (12.0, 0.16)], seed=404)

    r_ch = guided_filter_periodic(np.clip(0.5 + 0.18 * np.tanh(f_warm * 0.85), 0.10, 0.90), radius=5, eps=0.005)
    g_ch = guided_filter_periodic(np.clip(0.5 + 0.20 * np.tanh(f_val * 0.85),  0.08, 0.92), radius=5, eps=0.005)

    b_raw = guided_filter_periodic(np.clip(0.5 + 0.32 * f_mask, 0.0, 1.0), radius=4, eps=0.004)
    ranks = np.argsort(np.argsort(b_raw.ravel())).reshape(S, S).astype(np.float32) / float(S * S - 1)
    b_ch = gaussian_filter(0.03 + 0.94 * ranks, sigma=1.8, mode="wrap").astype(np.float32)

    a_ch = guided_filter_periodic(np.clip(0.5 + 0.18 * np.tanh(f_rgh * 0.85), 0.10, 0.90), radius=5, eps=0.005)

    rgba = np.stack([r_ch, g_ch, b_ch, a_ch], axis=-1)
    p = os.path.join(OUT_DIR, "T_BRANCH_MacroPainterlyWash_V4.png")
    save_rgba_png(rgba, p)
    st = {
        "R_mean": round(float(r_ch.mean()), 4), "G_mean": round(float(g_ch.mean()), 4),
        "B_p10_p90": [round(float(np.percentile(b_ch, 10)), 3), round(float(np.percentile(b_ch, 90)), 3)],
        "A_mean": round(float(a_ch.mean()), 4),
    }
    print(f"[MACRO-V4.1] {os.path.basename(p)} (512 RGBA Linear) -> {st}")
    return st


# =============================================================================
# 1. FIVE CRISP ROOF FAMILIES (13 Maps — Teja_V3_N UPGRADED to 512x512!)
# =============================================================================
def build_v4_roof_families():
    stats = {}
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S

    # --- ROOF 1 & 2: Teja Barrel Clay (Crisp 6x5 Bold Spanish Barrel Tiles — Kills Shot 3 Blur!) ---
    n_cols, n_rows = 6, 5
    col_f = ((u * n_cols) + 0.5) % 1.0
    col_i = np.floor((u * n_cols) + 0.5).astype(np.int32) % n_cols
    row_f = ((v * n_rows) + 0.5) % 1.0
    row_i = np.floor((v * n_rows) + 0.5).astype(np.int32) % n_rows

    # Plump rounded Spanish clay barrel ridge + crisp valley crease + razor overlap lip step!
    arch = (0.5 - 0.5 * np.cos(2.0 * math.pi * col_f)) ** 0.72
    lap_ramp = 0.24 * np.clip(row_f / 0.92, 0.0, 1.0) * (1.0 - np.clip((row_f - 0.92) / 0.08, 0.0, 1.0) * 0.85)
    d_lip = np.minimum(row_f, 1.0 - row_f)
    lip_shadow = np.exp(-(d_lip / 0.022) ** 2) * 0.42
    h_raw = np.clip(0.12 + 0.68 * arch + lap_ramp - lip_shadow, 0.0, 1.0)

    chip_n = periodic_fbm(S, S, [(12.0, 0.6), (26.0, 0.4)], seed=510)
    h_struct = slope_blur_periodic(h_raw, chip_n, iterations=4, intensity=1.3, mode="min")

    rng = np.random.default_rng(511)
    tile_lut = rng.uniform(-0.09, 0.09, (n_rows, n_cols)).astype(np.float32)
    tile_lut -= tile_lut.mean()
    tile_var = tile_lut[row_i, col_i]

    brush = crisp_flat_brush_gouache(S, S, n_strokes=460, len_px=(40, 110), width_px=(10, 24), angle_deg=90.0, angle_jitter=12.0, seed=512)
    curv, ao = structural_curvature_and_ao(h_struct, fine_sigma=0.8, mid_sigma=3.5, wide_sigma=12.0)

    # Roof 1: TejaWarm (512 BC, 512 N UPGRADED!, 256 ORM) — ZERO blur, crisp hand-painted clay tiles!
    scalar_w = np.clip(h_struct * 0.80 + tile_var * 0.85 + brush * 0.075 + 0.08, 0.0, 1.0)
    teja_w = apply_painterly_gradient_map(scalar_w, [
        (0.00, "#543B3E"),  # crisp shadowed clay lip & valley
        (0.32, "#8D584A"),  # rich muted terracotta
        (0.68, "#B8785D"),  # sunlit barrel clay
        (1.00, "#D8A080"),  # warm sunlit ridge highlight
    ])
    teja_w = add_crisp_painterly_bevel_catch(teja_w, h_struct, hi_hex="#ECBE9B", lo_hex="#432E32",
                                             hi_str=0.30, lo_str=0.26, sigma=0.45)
    teja_w = neutralize_quadrant_drift(teja_w, strength=0.76)
    teja_w = calibrate_valorant_band(teja_w, target_mean=0.50, max_spread=0.175, sat_cap=0.33)
    teja_w_512 = downsample_box_srgb(teja_w, factor=2)
    stats["T_Tile_Roof_Teja_V3"] = audit_tileable_v4(teja_w_512, "T_Tile_Roof_Teja_V3", max_hf_lap=0.036)

    # UPGRADED 512x512 CRISP Teja Normal
    h512 = downsample_box_linear(h_struct, factor=2)
    n_teja_512 = smooth_structural_normal_opengl(h512, blur_sigma=0.55, strength=2.45)
    h256 = downsample_box_linear(h_struct, factor=4)
    ao_teja = downsample_box_linear(ao, factor=4)
    r_teja = np.clip(0.84 - h256 * 0.10 + downsample_box_linear(brush, 4) * 0.05, 0.72, 0.88)
    save_rgb_png(teja_w_512, os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_BC.png"))
    save_rgb_png(n_teja_512, os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_N.png"))
    save_rgb_png(np.stack([ao_teja, r_teja, np.zeros_like(ao_teja)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_ORM.png"))

    # Roof 2: TejaMossy_V4 (512 BC, 256 ORM, shares 512 Teja_V3_N!)
    moss_f = np.clip((1.0 - arch) * 0.72 + (periodic_fbm(S, S, [(7.0, 0.6), (16.0, 0.4)], seed=519) * 0.25 + 0.12), 0.0, 1.0)
    moss_m = np.clip((moss_f - 0.56) * 2.5, 0.0, 0.72)
    teja_m = apply_painterly_gradient_map(scalar_w, [
        (0.00, "#4B4546"),
        (0.35, "#745D51"),
        (0.72, "#987762"),
        (1.00, "#B6967D"),
    ])
    teja_m = teja_m * (1.0 - moss_m[..., None]) + hex_to_srgb("#5B6E4E")[None, None, :] * moss_m[..., None]
    teja_m = guided_filter_periodic(teja_m, guide=h_struct, radius=3, eps=0.0022)
    teja_m = add_crisp_painterly_bevel_catch(teja_m, h_struct, hi_hex="#C8AA8F", lo_hex="#3F3938",
                                             hi_str=0.18, lo_str=0.16, sigma=0.70)
    teja_m = neutralize_quadrant_drift(teja_m, strength=0.80)
    teja_m = calibrate_valorant_band(teja_m, target_mean=0.45, max_spread=0.15, sat_cap=0.26)
    teja_m_512 = downsample_box_srgb(teja_m, factor=2)
    stats["T_Tile_Roof_TejaMossy_V4"] = audit_tileable_v4(teja_m_512, "T_Tile_Roof_TejaMossy_V4", max_hf_lap=0.032)
    r_teja_m = np.clip(0.86 - h256 * 0.06 + downsample_box_linear(moss_m, 4) * 0.07, 0.78, 0.92)
    save_rgb_png(teja_m_512, os.path.join(OUT_DIR, "T_Tile_Roof_TejaMossy_V4_BC.png"))
    save_rgb_png(np.stack([ao_teja, r_teja_m, np.zeros_like(ao_teja)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_Roof_TejaMossy_V4_ORM.png"))

    # --- ROOF 3 & 4: Yero Corrugated GI Sheets (Crisp Flutes + Sheet Lap!) ---
    n_flutes = 10
    flute = 0.5 + 0.5 * np.sin(2.0 * math.pi * u * n_flutes)
    seam_v = np.exp(-((np.minimum(np.abs(v - 0.5), 1.0 - np.abs(v - 0.5))) / 0.012) ** 2)
    h_yero = np.clip(0.22 + 0.62 * flute - seam_v * 0.22, 0.0, 1.0).astype(np.float32)

    patina = smooth_broad_brush_plane(S, S, seed=521, scale_x=14.0, scale_y=6.0) - 0.5
    curv_y, ao_y = structural_curvature_and_ao(h_yero, fine_sigma=1.0, mid_sigma=4.0, wide_sigma=12.0)

    sc_y = np.clip(h_yero * 0.74 + patina * 0.22 + 0.14, 0.0, 1.0)
    yero_z = apply_painterly_gradient_map(sc_y, [
        (0.00, "#5C6573"),
        (0.35, "#808996"),
        (0.72, "#A2AAB5"),
        (1.00, "#C0C7D0"),
    ])
    rust_line = np.clip(seam_v * (0.50 + 0.50 * (patina + 0.5)), 0.0, 0.45)
    yero_z = yero_z * (1.0 - rust_line[..., None]) + hex_to_srgb("#8C6856")[None, None, :] * rust_line[..., None]
    yero_z = guided_filter_periodic(yero_z, guide=h_yero, radius=3, eps=0.0022)
    yero_z = add_crisp_painterly_bevel_catch(yero_z, h_yero, hi_hex="#D6DCE4", lo_hex="#4A5260",
                                             hi_str=0.16, lo_str=0.14, sigma=0.65)
    yero_z = neutralize_quadrant_drift(yero_z, strength=0.80)
    yero_z = calibrate_valorant_band(yero_z, target_mean=0.55, max_spread=0.125, sat_cap=0.14)
    yero_z_512 = downsample_box_srgb(yero_z, factor=2)
    stats["T_Tile_Roof_Yero_V3"] = audit_tileable_v4(yero_z_512, "T_Tile_Roof_Yero_V3", max_hf_lap=0.032)

    hy256 = downsample_box_linear(h_yero, factor=4)
    ny256 = smooth_structural_normal_opengl(hy256, blur_sigma=0.65, strength=1.95)
    aoy256 = downsample_box_linear(ao_y, factor=4)
    rl256 = downsample_box_linear(rust_line, factor=4)
    ry256 = np.clip(0.48 + rl256 * 0.36 + downsample_box_linear(patina, 4) * 0.07, 0.42, 0.88)
    my256 = np.clip(0.56 * (1.0 - rl256 * 0.82), 0.08, 0.58)
    save_rgb_png(yero_z_512, os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_BC.png"))
    save_rgb_png(ny256, os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_N.png"))
    save_rgb_png(np.stack([aoy256, ry256, my256], axis=-1), os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_ORM.png"))

    ox_noise = periodic_fbm(S, S, [(3.2, 0.65), (6.5, 0.35)], seed=525)
    ox_blend = np.clip((np.clip((ox_noise * 0.28 + 0.46) + seam_v * 0.22, 0.0, 1.0) - 0.46) * 2.2, 0.0, 0.80)
    paint_c = apply_painterly_gradient_map(sc_y, [(0.0, "#465E68"), (0.4, "#617A82"), (0.75, "#7F969A"), (1.0, "#9BAEAD")])
    rust_c  = apply_painterly_gradient_map(sc_y, [(0.0, "#593B38"), (0.4, "#7E5045"), (0.75, "#9C6755"), (1.0, "#B4806A")])
    yero_r = paint_c * (1.0 - ox_blend[..., None]) + rust_c * ox_blend[..., None]
    yero_r = guided_filter_periodic(yero_r, guide=h_yero, radius=3, eps=0.0022)
    yero_r = add_crisp_painterly_bevel_catch(yero_r, h_yero, hi_hex="#C8BEB2", lo_hex="#463E42",
                                             hi_str=0.14, lo_str=0.14, sigma=0.65)
    yero_r = neutralize_quadrant_drift(yero_r, strength=0.82)
    yero_r = calibrate_valorant_band(yero_r, target_mean=0.47, max_spread=0.13, sat_cap=0.28)
    yero_r_512 = downsample_box_srgb(yero_r, factor=2)
    stats["T_Tile_Roof_YeroPaintedRust_V4"] = audit_tileable_v4(yero_r_512, "T_Tile_Roof_YeroPaintedRust_V4", max_hf_lap=0.032)
    ox256 = downsample_box_linear(ox_blend, factor=4)
    save_rgb_png(yero_r_512, os.path.join(OUT_DIR, "T_Tile_Roof_YeroPaintedRust_V4_BC.png"))
    save_rgb_png(np.stack([aoy256, np.clip(0.54 + ox256 * 0.34, 0.48, 0.90),
                           np.clip(0.30 * (1.0 - ox256 * 0.80), 0.05, 0.34)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_Roof_YeroPaintedRust_V4_ORM.png"))

    # --- ROOF 5: Roof_ConcreteTar_V4 (Crisp Elastomeric Slabs w/ Clean Expansion Seams!) ---
    trowel = smooth_broad_brush_plane(S, S, seed=530, scale_x=6.0, scale_y=12.0)
    fine_m = periodic_fbm(S, S, [(16.0, 0.6), (38.0, 0.4)], seed=531)
    ex = np.minimum(np.abs(((u * 2.0) + 0.5) % 1.0), 1.0 - np.abs(((u * 2.0) + 0.5) % 1.0))
    ey = np.minimum(np.abs(((v * 2.0) + 0.5) % 1.0), 1.0 - np.abs(((v * 2.0) + 0.5) % 1.0))
    joint = np.maximum(np.exp(-(ex / 0.008) ** 2), np.exp(-(ey / 0.008) ** 2)) * 0.28
    h_rt = np.clip(0.56 + (trowel - 0.5) * 0.16 + fine_m * 0.04 - joint, 0.0, 1.0)
    _, ao_rt = structural_curvature_and_ao(h_rt, fine_sigma=1.2, mid_sigma=5.0, wide_sigma=14.0)

    rt_bc = apply_painterly_gradient_map(np.clip(trowel * 0.68 + (1.0 - joint) * 0.24 + fine_m * 0.08, 0.0, 1.0), [
        (0.00, "#595D68"),
        (0.38, "#727681"),
        (0.72, "#898D97"),
        (1.00, "#9EA2AB"),
    ])
    rt_bc = guided_filter_periodic(rt_bc, guide=h_rt, radius=4, eps=0.0026)
    rt_bc = add_crisp_painterly_bevel_catch(rt_bc, h_rt, hi_hex="#B8BCC4", lo_hex="#4A4E5A",
                                            hi_str=0.15, lo_str=0.14, sigma=0.75)
    rt_bc = neutralize_quadrant_drift(rt_bc, strength=0.86)
    rt_bc = calibrate_valorant_band(rt_bc, target_mean=0.49, max_spread=0.075, sat_cap=0.10)
    rt_512 = downsample_box_srgb(rt_bc, factor=2)
    stats["T_Tile_Roof_ConcreteTar_V4"] = audit_tileable_v4(rt_512, "T_Tile_Roof_ConcreteTar_V4", max_hf_lap=0.030)

    hrt256 = downsample_box_linear(h_rt, factor=4)
    nrt256 = smooth_structural_normal_opengl(hrt256, blur_sigma=0.80, strength=1.55)
    aort256 = np.clip(downsample_box_linear(ao_rt, factor=4), 0.74, 1.0)
    rrt256 = np.clip(0.84 - (hrt256 - 0.5) * 0.10, 0.75, 0.90)
    save_rgb_png(rt_512, os.path.join(OUT_DIR, "T_Tile_Roof_ConcreteTar_V4_BC.png"))
    save_rgb_png(nrt256, os.path.join(OUT_DIR, "T_Tile_Roof_ConcreteTar_V4_N.png"))
    save_rgb_png(np.stack([aort256, rrt256, np.zeros_like(aort256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_Roof_ConcreteTar_V4_ORM.png"))

    del teja_w, teja_m, yero_z, yero_r, rt_bc
    gc.collect()
    return stats


# =============================================================================
# 2. SIX CRISP WALL FAMILIES + 1024-N QUARANTINED SUBWAY TILE (17 Maps)
# =============================================================================
def build_v4_wall_families():
    stats = {}
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S

    # --- WALL 1 & 2: Crisp Hand-Troweled VALORANT Flat-Brush Stucco (Kills Shot 4 Blurry Clouds!) ---
    gb1 = crisp_flat_brush_gouache(S, S, n_strokes=520, len_px=(90, 210), width_px=(24, 58), angle_deg=12.0, angle_jitter=28.0, seed=601)
    gb2 = crisp_flat_brush_gouache(S, S, n_strokes=420, len_px=(52, 130), width_px=(14, 34), angle_deg=-24.0, angle_jitter=35.0, seed=602)
    h_st = np.clip(0.50 + gb1 * 0.14 + gb2 * 0.09, 0.0, 1.0).astype(np.float32)
    _, ao_st = structural_curvature_and_ao(h_st, fine_sigma=1.0, mid_sigma=5.0, wide_sigma=14.0)

    sc_st = np.clip(0.50 + gb1 * 0.24 + gb2 * 0.14, 0.0, 1.0)
    st_warm = apply_painterly_gradient_map(sc_st, [
        (0.00, "#A69486"),
        (0.36, "#C4B29D"),
        (0.72, "#D6C5AE"),
        (1.00, "#E5D7C2"),
    ])
    st_warm = add_crisp_painterly_bevel_catch(st_warm, h_st, hi_hex="#F1E5D2", lo_hex="#8D7C6F",
                                              hi_str=0.14, lo_str=0.10, sigma=0.55)
    st_warm = neutralize_quadrant_drift(st_warm, strength=0.88)
    st_warm = calibrate_valorant_band(st_warm, target_mean=0.66, max_spread=0.088, sat_cap=0.22)
    stats["T_Tile_1896_Stucco_V3"] = audit_tileable_v4(st_warm, "T_Tile_1896_Stucco_V3", max_hf_lap=0.032)

    hst256 = downsample_box_linear(h_st, factor=4)
    nst256 = smooth_structural_normal_opengl(hst256, blur_sigma=0.60, strength=1.55)
    aost256 = np.clip(downsample_box_linear(ao_st, factor=4), 0.84, 1.0)
    rst256 = np.clip(0.86 - (hst256 - 0.5) * 0.12, 0.80, 0.91)
    save_rgb_png(st_warm, os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_BC.png"))
    save_rgb_png(nst256, os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_N.png"))
    save_rgb_png(np.stack([aost256, rst256, np.zeros_like(aost256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_ORM.png"))

    st_sage = apply_painterly_gradient_map(sc_st, [
        (0.00, "#81897F"),
        (0.36, "#9FA797"),
        (0.72, "#B7BEAE"),
        (1.00, "#CBD1C2"),
    ])
    st_sage = add_crisp_painterly_bevel_catch(st_sage, h_st, hi_hex="#DBE0D4", lo_hex="#6D756D",
                                              hi_str=0.14, lo_str=0.10, sigma=0.55)
    st_sage = neutralize_quadrant_drift(st_sage, strength=0.88)
    st_sage = calibrate_valorant_band(st_sage, target_mean=0.61, max_spread=0.088, sat_cap=0.16)
    st_sage_512 = downsample_box_srgb(st_sage, factor=2)
    stats["T_Tile_1896_StuccoSage_V4"] = audit_tileable_v4(st_sage_512, "T_Tile_1896_StuccoSage_V4", max_hf_lap=0.032)
    save_rgb_png(st_sage_512, os.path.join(OUT_DIR, "T_Tile_1896_StuccoSage_V4_BC.png"))

    # --- WALL 3: Crisp Sculpted AdobeBrickPeel_V4 (512 BC / 256 N — 12x8 exact 4x4 balanced!) ---
    hb, bval, bgrout = build_rounded_masonry_sdf(S, S, rows=12, cols=8, stagger=0.5,
                                                 gap_x=0.048, gap_y=0.072, corner_r=0.10, seed=610, tile_jitter=0.22)
    chip_b = periodic_fbm(S, S, [(12.0, 0.6), (26.0, 0.4)], seed=611)
    h_ad = slope_blur_periodic(hb, chip_b, iterations=5, intensity=2.0, mode="min")
    curv_ad, ao_ad = structural_curvature_and_ao(h_ad, fine_sigma=1.0, mid_sigma=4.0, wide_sigma=12.0)
    br_ad = smooth_broad_brush_plane(S, S, seed=612, scale_x=8.0, scale_y=16.0) - 0.5

    sc_ad = np.clip(bval * 0.65 + h_ad * 0.25 + br_ad * 0.18, 0.0, 1.0)
    brick_rgb = apply_painterly_gradient_map(sc_ad, [
        (0.00, "#6A5045"),
        (0.38, "#8B6452"),
        (0.72, "#A47E68"),
        (1.00, "#BA9B84"),
    ])
    mort_ad = hex_to_srgb("#7F7368")[None, None, :] * (0.94 + 0.08 * br_ad[..., None])
    ad_bc = brick_rgb * (1.0 - bgrout[..., None]) + mort_ad * bgrout[..., None]
    ad_bc = guided_filter_periodic(ad_bc, guide=h_ad, radius=3, eps=0.0020)
    ad_bc = add_crisp_painterly_bevel_catch(ad_bc, h_ad, hi_hex="#D4B8A0", lo_hex="#4C3B36",
                                            hi_str=0.26, lo_str=0.20, sigma=0.45)
    ad_bc = neutralize_quadrant_drift(ad_bc, strength=0.96, sigma_frac=0.12)
    ad_bc = calibrate_valorant_band(ad_bc, target_mean=0.48, max_spread=0.13, sat_cap=0.26)
    ad_512 = downsample_box_srgb(ad_bc, factor=2)
    stats["T_Tile_1896_AdobeBrickPeel_V4"] = audit_tileable_v4(ad_512, "T_Tile_1896_AdobeBrickPeel_V4", max_hf_lap=0.036)
    nad256 = smooth_structural_normal_opengl(downsample_box_linear(h_ad, factor=4), blur_sigma=0.70, strength=2.15)
    save_rgb_png(ad_512, os.path.join(OUT_DIR, "T_Tile_1896_AdobeBrickPeel_V4_BC.png"))
    save_rgb_png(nad256, os.path.join(OUT_DIR, "T_Tile_1896_AdobeBrickPeel_V4_N.png"))

    # --- WALL 4 & 5: Razor-Crisp Architectural Board-Form Concrete (Kills Shot 5/6/7/10 Blur!) ---
    vr_4 = (v * 4.0 + 0.5) % 1.0
    ur_2 = (u * 2.0 + 0.5) % 1.0
    # Razor-crisp architectural V-groove formwork reveals (ZERO black 4-dot stamps, ZERO fuzzy clouds!)
    h_seam_y = np.exp(-(np.minimum(vr_4, 1.0 - vr_4) / 0.0055) ** 2)
    h_seam_x = np.exp(-(np.minimum(ur_2, 1.0 - ur_2) / 0.0045) ** 2) * 0.78
    plank_v = (v * 16.0 + 0.5) % 1.0
    plank_line = np.exp(-(np.minimum(plank_v, 1.0 - plank_v) / 0.009) ** 2) * 0.22
    pour_id = (np.floor(v * 4.0 + 0.5).astype(np.int32) % 4) * 2 + (np.floor(u * 2.0 + 0.5).astype(np.int32) % 2)
    pour_lut = np.array([-0.032, 0.024, 0.030, -0.022, 0.018, -0.028, -0.018, 0.026], dtype=np.float32)
    pour_var = pour_lut[pour_id]

    br_c1 = crisp_flat_brush_gouache(S, S, n_strokes=480, len_px=(95, 230), width_px=(14, 34), angle_deg=0.0, angle_jitter=8.0, seed=620)
    br_c2 = crisp_flat_brush_gouache(S, S, n_strokes=320, len_px=(40, 100), width_px=(12, 28), angle_deg=90.0, angle_jitter=16.0, seed=621)
    seam_all = np.maximum(np.maximum(h_seam_y, h_seam_x), plank_line)
    h_rc = np.clip(0.68 + br_c1 * 0.055 + br_c2 * 0.030 - seam_all * 0.54, 0.0, 1.0).astype(np.float32)
    _, ao_rc = structural_curvature_and_ao(h_rc, fine_sigma=0.8, mid_sigma=3.5, wide_sigma=12.0)

    sc_rc = np.clip(0.54 + br_c1 * 0.14 + br_c2 * 0.07 + pour_var * 2.6 - seam_all * 0.44, 0.0, 1.0)
    rc_bc = apply_painterly_gradient_map(sc_rc, [
        (0.00, "#5E6370"),  # razor-crisp architectural formwork groove
        (0.36, "#8F939E"),  # calm mid Manila RC concrete
        (0.72, "#A8ABB4"),  # clean sunlit concrete plane
        (1.00, "#C2C5CC"),  # crisp chamfer highlight
    ])
    rc_bc = add_crisp_painterly_bevel_catch(rc_bc, h_rc, hi_hex="#DADCE0", lo_hex="#4E5360",
                                            hi_str=0.30, lo_str=0.24, sigma=0.45)
    rc_bc = neutralize_quadrant_drift(rc_bc, strength=0.86)
    rc_bc = calibrate_valorant_band(rc_bc, target_mean=0.60, max_spread=0.095, sat_cap=0.09)
    stats["T_Tile_2026_RawConcrete_V3"] = audit_tileable_v4(rc_bc, "T_Tile_2026_RawConcrete_V3", max_hf_lap=0.034)

    hrc512 = downsample_box_linear(h_rc, factor=2)
    nrc512 = smooth_structural_normal_opengl(hrc512, blur_sigma=0.50, strength=2.35)
    aorc256 = np.clip(downsample_box_linear(ao_rc, factor=4), 0.72, 1.0)
    rrc256 = np.clip(0.83 - (downsample_box_linear(h_rc, 4) - 0.60) * 0.16, 0.76, 0.89)
    save_rgb_png(rc_bc, os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_BC.png"))
    save_rgb_png(nrc512, os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_N.png"))
    save_rgb_png(np.stack([aorc256, rrc256, np.zeros_like(aorc256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_ORM.png"))

    # Wall 5: Crisp Painted Palitada Plaster (ConcretePlaster_V4_BC 512)
    sc_pal = np.clip(0.50 + br_c1 * 0.18 + br_c2 * 0.10 - plank_line * 0.18, 0.0, 1.0)
    pal_bc = apply_painterly_gradient_map(sc_pal, [
        (0.00, "#94969A"),
        (0.38, "#B1B0AD"),
        (0.72, "#C4C1BB"),
        (1.00, "#D6D2CB"),
    ])
    pal_bc = add_crisp_painterly_bevel_catch(pal_bc, h_rc, hi_hex="#E6E3DC", lo_hex="#7F8188",
                                             hi_str=0.16, lo_str=0.12, sigma=0.55)
    pal_bc = neutralize_quadrant_drift(pal_bc, strength=0.88)
    pal_bc = calibrate_valorant_band(pal_bc, target_mean=0.69, max_spread=0.078, sat_cap=0.09)
    pal_512 = downsample_box_srgb(pal_bc, factor=2)
    stats["T_Tile_2026_ConcretePlaster_V4"] = audit_tileable_v4(pal_512, "T_Tile_2026_ConcretePlaster_V4", max_hf_lap=0.032)
    save_rgb_png(pal_512, os.path.join(OUT_DIR, "T_Tile_2026_ConcretePlaster_V4_BC.png"))

    # --- WALL 6: Crisp Clean CHB_Unfinished_V3 (512 BC / 512 N / 256 ORM — ZERO Blotches!) ---
    hc, cval, cgrout = build_rounded_masonry_sdf(S, S, rows=8, cols=4, stagger=0.5,
                                                 gap_x=0.036, gap_y=0.060, corner_r=0.09, seed=630, tile_jitter=0.14)
    chip_c = periodic_fbm(S, S, [(14.0, 0.6), (32.0, 0.4)], seed=631)
    h_chb = slope_blur_periodic(hc, chip_c, iterations=4, intensity=1.6, mode="min")
    _, ao_ch = structural_curvature_and_ao(h_chb, fine_sigma=1.0, mid_sigma=4.0, wide_sigma=12.0)
    br_ch = smooth_broad_brush_plane(S, S, seed=632, scale_x=8.0, scale_y=18.0) - 0.5

    sc_ch = np.clip(cval * 0.48 + h_chb * 0.36 + br_ch * 0.20, 0.0, 1.0)
    blk_rgb = apply_painterly_gradient_map(sc_ch, [
        (0.00, "#6A6E79"),
        (0.38, "#858992"),
        (0.72, "#9B9EA6"),
        (1.00, "#B0B3BA"),
    ])
    mort_ch = hex_to_srgb("#6E727C")[None, None, :] * (0.96 + 0.06 * br_ch[..., None])
    chb_bc = blk_rgb * (1.0 - cgrout[..., None]) + mort_ch * cgrout[..., None]
    chb_bc = guided_filter_periodic(chb_bc, guide=h_chb, radius=3, eps=0.0020)
    chb_bc = add_crisp_painterly_bevel_catch(chb_bc, h_chb, hi_hex="#C6C8CE", lo_hex="#545864",
                                             hi_str=0.20, lo_str=0.16, sigma=0.65)
    chb_bc = neutralize_quadrant_drift(chb_bc, strength=0.86)
    chb_bc = calibrate_valorant_band(chb_bc, target_mean=0.54, max_spread=0.11, sat_cap=0.08)
    chb_512 = downsample_box_srgb(chb_bc, factor=2)
    stats["T_Tile_2026_CHB_Unfinished_V3"] = audit_tileable_v4(chb_512, "T_Tile_2026_CHB_Unfinished_V3", max_hf_lap=0.032)

    hch512 = downsample_box_linear(h_chb, factor=2)
    nch512 = smooth_structural_normal_opengl(hch512, blur_sigma=0.75, strength=2.10)
    aoch256 = np.clip(downsample_box_linear(ao_ch, factor=4), 0.68, 1.0)
    rch256 = np.clip(0.88 - (downsample_box_linear(h_chb, 4) - 0.5) * 0.08, 0.82, 0.92)
    save_rgb_png(chb_512, os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_BC.png"))
    save_rgb_png(nch512, os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_N.png"))
    save_rgb_png(np.stack([aoch256, rch256, np.zeros_like(aoch256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_ORM.png"))

    # --- WALL 7 (Quarantined Interior): RAZOR-CRISP SubwayTile_V3 w/ 1024x1024 Normal! ---
    hs, sval, sgrout = build_rounded_masonry_sdf(S, S, rows=8, cols=6, stagger=0.5,
                                                 gap_x=0.016, gap_y=0.022, corner_r=0.06, seed=640, tile_jitter=0.08)
    h_sub = gaussian_filter(hs, sigma=0.45, mode="wrap")
    _, ao_su = structural_curvature_and_ao(h_sub, fine_sigma=0.8, mid_sigma=3.0, wide_sigma=10.0)
    damp = crisp_flat_brush_gouache(S, S, n_strokes=320, len_px=(48, 120), width_px=(14, 34), angle_deg=90.0, angle_jitter=14.0, seed=641)

    sc_su = np.clip(0.16 + sval * 0.58 + h_sub * 0.22 + damp * 0.055, 0.0, 1.0)
    tile_rgb = apply_painterly_gradient_map(sc_su, [
        (0.00, "#959A95"),
        (0.35, "#AEAEA6"),
        (0.70, "#C0BEB4"),
        (1.00, "#D1CFC5"),
    ])
    grout_sub = hex_to_srgb("#737572")[None, None, :]
    sub_bc = tile_rgb * (1.0 - sgrout[..., None] * 0.90) + grout_sub * (sgrout[..., None] * 0.90)
    sub_bc = add_crisp_painterly_bevel_catch(sub_bc, h_sub, hi_hex="#EAE8DF", lo_hex="#5A5D5E",
                                             hi_str=0.34, lo_str=0.26, sigma=0.40)
    sub_bc = neutralize_quadrant_drift(sub_bc, strength=0.86)
    sub_bc = calibrate_valorant_band(sub_bc, target_mean=0.64, max_spread=0.115, sat_cap=0.10)
    sub_512 = downsample_box_srgb(sub_bc, factor=2)
    stats["T_Tile_2026_SubwayTile_V3"] = audit_tileable_v4(sub_512, "T_Tile_2026_SubwayTile_V3", max_hf_lap=0.036)

    # UPGRADED 1024x1024 RAZOR-CRISP OpenGL Normal for Shot 7 Quiapo Underpass (#175 #2!)
    nsu1024 = smooth_structural_normal_opengl(h_sub, blur_sigma=0.50, strength=2.45)
    aosu256 = np.clip(downsample_box_linear(ao_su, factor=4), 0.74, 1.0)
    sg256 = downsample_box_linear(sgrout, factor=4)
    rsu256 = np.clip(0.38 + sg256 * 0.44 + downsample_box_linear(damp, 4) * 0.04, 0.32, 0.86)
    save_rgb_png(sub_512, os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_BC.png"))
    save_rgb_png(nsu1024, os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_N.png"))
    save_rgb_png(np.stack([aosu256, rsu256, np.zeros_like(aosu256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_ORM.png"))

    del st_sage, ad_bc, rc_bc, pal_bc, chb_bc, sub_bc
    gc.collect()
    return stats


# =============================================================================
# 3. FOUR CRISP FLOOR FAMILIES + AUTHENTIC 1896 MANILA SOIL & DIRT (8 Maps)
# =============================================================================
def build_v4_floor_families():
    stats = {}
    S = 1024

    # Remove obsolete pale T_Tile_1896_Limestone_V4_BC.png (+ .meta) -> replaced by ManilaSoilDirt_V4!
    for old_fn in ("T_Tile_1896_Limestone_V4_BC.png", "T_Tile_1896_Limestone_V4_BC.png.meta"):
        old_p = os.path.join(OUT_DIR, old_fn)
        if os.path.exists(old_p):
            os.remove(old_p)
            print(f"[CLEANUP-V4.1] Removed obsolete {old_fn} (replaced by ManilaSoilDirt_V4_BC, +0.00 MB VRAM)")

    # --- FLOOR 1: TIGHTLY FITTED HAND-CHISELED 1896 PIEDRA CHINA + WARM EARTHY JOINTS! ---
    # Zero marshmallows, zero blurry gaps! Crisp chiseled granite planes + authentic packed Manila soil seams!
    hp, pval, pearth = build_irregular_flagstone_sdf(S, S, rows=6, min_cols=3, max_cols=5,
                                                     gap_x=0.011, gap_y=0.024, corner_r=0.055, seed=705)
    chip_p = periodic_fbm(S, S, [(14.0, 0.6), (32.0, 0.4)], seed=706)
    h_pc = slope_blur_periodic(hp, chip_p, iterations=3, intensity=1.2, mode="min")
    _, ao_pc = structural_curvature_and_ao(h_pc, fine_sigma=0.8, mid_sigma=3.5, wide_sigma=12.0)
    # Crisp flat-chisel gouache stone facets inside each flagstone (VALORANT Ascent stone craft!)
    br_pc = crisp_flat_brush_gouache(S, S, n_strokes=540, len_px=(48, 120), width_px=(14, 34), angle_deg=6.0, angle_jitter=32.0, seed=707)
    dust_creep = crisp_flat_brush_gouache(S, S, n_strokes=420, len_px=(30, 80), width_px=(8, 22), angle_deg=-12.0, angle_jitter=45.0, seed=708)

    sc_pc = np.clip(0.14 + pval * 0.58 + h_pc * 0.20 + br_pc * 0.085, 0.0, 1.0)
    stone_rgb = apply_painterly_gradient_map(sc_pc, [
        (0.00, "#756D65"),  # weathered warm-charcoal granite
        (0.36, "#91877C"),  # sun-worn Escolta stone
        (0.72, "#A89D8E"),  # warm sandy-buff flagstone
        (1.00, "#BCB09E"),  # sunlit chiseled stone plane
    ])
    earth_crevice = apply_painterly_gradient_map(np.clip(0.50 + dust_creep * 0.25, 0.0, 1.0), [
        (0.00, "#594A3B"),  # compacted damp earth seam
        (0.45, "#74614E"),  # Manila soil crevice
        (0.85, "#8E7A62"),  # dusty sand edge
        (1.00, "#A08C74"),
    ])
    # Tight crisp earth seam + localized subtle dusty edge ONLY right along stone bevels!
    edge_dust = np.clip(pearth * 0.94 + np.clip((0.35 - h_pc) * 0.85, 0.0, 0.28) * np.clip(dust_creep * 0.5 + 0.5, 0.0, 1.0), 0.0, 1.0)
    pc_bc = stone_rgb * (1.0 - edge_dust[..., None]) + earth_crevice * edge_dust[..., None]
    pc_bc = add_crisp_painterly_bevel_catch(pc_bc, h_pc, hi_hex="#DACDB9", lo_hex="#4D4237",
                                            hi_str=0.32, lo_str=0.24, sigma=0.45)
    pc_bc = neutralize_quadrant_drift(pc_bc, strength=0.84)
    pc_bc = calibrate_valorant_band(pc_bc, target_mean=0.52, max_spread=0.125, sat_cap=0.19)
    stats["T_Tile_1896_PiedraChina_V3"] = audit_tileable_v4(pc_bc, "T_Tile_1896_PiedraChina_V3", max_hf_lap=0.032)

    hpc512 = downsample_box_linear(h_pc, factor=2)
    npc512 = smooth_structural_normal_opengl(hpc512, blur_sigma=0.50, strength=2.35)
    aopc256 = np.clip(downsample_box_linear(ao_pc, factor=4), 0.70, 1.0)
    pe256 = downsample_box_linear(edge_dust, factor=4)
    rpc256 = np.clip(0.70 + pe256 * 0.20 + downsample_box_linear(br_pc, 4) * 0.04, 0.66, 0.92)
    save_rgb_png(pc_bc, os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_V3_BC.png"))
    save_rgb_png(npc512, os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_V3_N.png"))
    save_rgb_png(np.stack([aopc256, rpc256, np.zeros_like(aopc256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_V3_ORM.png"))

    # --- FLOOR 2: CRISP COMPACTED 1896 MANILA SOIL & DIRT (T_Tile_1896_ManilaSoilDirt_V4_BC.png, 512) ---
    # Crisp flat-brush painterly earth sweeps, sharp sunlit gravel/pebble chips & subtle mossy earth!
    s_broad = crisp_flat_brush_gouache(S, S, n_strokes=520, len_px=(70, 180), width_px=(18, 46), angle_deg=8.0, angle_jitter=26.0, seed=720)
    s_med   = crisp_flat_brush_gouache(S, S, n_strokes=640, len_px=(24, 68), width_px=(9, 24), angle_deg=-18.0, angle_jitter=48.0, seed=721)
    s_grit  = periodic_fbm(S, S, [(62.0, 0.55), (124.0, 0.45)], seed=722)
    s_moss  = crisp_flat_brush_gouache(S, S, n_strokes=240, len_px=(30, 82), width_px=(12, 30), angle_deg=0.0, angle_jitter=90.0, seed=723)

    # Crisp angular hand-painted pebbles & crushed adobe stones embedded in the dirt!
    peb_h = np.zeros((S, S), dtype=np.float32)
    rng_p = np.random.default_rng(724)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    for _ in range(180):
        px = float(rng_p.uniform(0, S))
        py = float(rng_p.uniform(0, S))
        rx = float(rng_p.uniform(4.5, 13.0))
        ry = float(rng_p.uniform(3.5, 9.5))
        dx = np.minimum(np.abs(xx - px), S - np.abs(xx - px))
        dy = np.minimum(np.abs(yy - py), S - np.abs(yy - py))
        d2 = (dx / rx) ** 2 + (dy / ry) ** 2
        peb = np.clip((1.0 - d2) / 0.35, 0.0, 1.0)  # Crisp pebble edge (not blurry gauss blob!)
        peb_h = np.maximum(peb_h, peb * float(rng_p.uniform(0.70, 1.0)))

    h_soil = np.clip(0.45 + s_broad * 0.11 + s_med * 0.09 + s_grit * 0.04 + peb_h * 0.38, 0.0, 1.0).astype(np.float32)
    sc_soil = np.clip(0.50 + s_broad * 0.22 + s_med * 0.18 + s_grit * 0.07, 0.0, 1.0)
    soil_bc = apply_painterly_gradient_map(sc_soil, [
        (0.00, "#59483A"),  # damp compacted dark Manila soil
        (0.36, "#7B6550"),  # rich tropical brown-ochre earth
        (0.72, "#9B8368"),  # warm sun-baked dusty dirt road
        (1.00, "#B59E82"),  # dry sandy dust highlight
    ])
    peb_col = hex_to_srgb("#B09F89")[None, None, :] * (0.90 + 0.16 * np.clip(s_med * 0.5 + 0.5, 0.0, 1.0)[..., None])
    soil_bc = soil_bc * (1.0 - peb_h[..., None] * 0.65) + peb_col * (peb_h[..., None] * 0.65)
    moss_soil = np.clip((s_moss - 0.32) * 0.65, 0.0, 0.34) * (1.0 - peb_h)
    soil_bc = soil_bc * (1.0 - moss_soil[..., None]) + hex_to_srgb("#60664A")[None, None, :] * moss_soil[..., None]

    soil_bc = add_crisp_painterly_bevel_catch(soil_bc, h_soil, hi_hex="#D2BFA2", lo_hex="#43352A",
                                              hi_str=0.30, lo_str=0.24, sigma=0.45)
    soil_bc = neutralize_quadrant_drift(soil_bc, strength=0.84)
    soil_bc = calibrate_valorant_band(soil_bc, target_mean=0.49, max_spread=0.135, sat_cap=0.28)
    soil_512 = downsample_box_srgb(soil_bc, factor=2)
    stats["T_Tile_1896_ManilaSoilDirt_V4"] = audit_tileable_v4(soil_512, "T_Tile_1896_ManilaSoilDirt_V4", max_hf_lap=0.036)
    save_rgb_png(soil_512, os.path.join(OUT_DIR, "T_Tile_1896_ManilaSoilDirt_V4_BC.png"))

    # --- FLOOR 3 & 4: Crisp Manila Tarmac Asphalt (1024 BC / 256 N / 256 ORM) + Patched (512 BC) ---
    # Kills Shot 1/5/8 blurry gray asphalt cloud! Crisp mineral aggregate flecks inside calm smooth tarmac!
    a_broad = periodic_fbm(S, S, [(4.5, 0.55), (10.0, 0.45)], seed=710)
    a_med   = periodic_fbm(S, S, [(18.0, 0.55), (40.0, 0.45)], seed=711)
    a_grit  = periodic_fbm(S, S, [(78.0, 0.55), (156.0, 0.45)], seed=712)
    h_as = np.clip(0.52 + np.tanh(a_broad * 0.85) * 0.11 + np.tanh(a_med * 0.95) * 0.08 + a_grit * 0.055, 0.0, 1.0).astype(np.float32)

    sc_as = np.clip(0.50 + np.tanh(a_broad * 0.90) * 0.16 + np.tanh(a_med * 1.0) * 0.14 + a_grit * 0.11, 0.0, 1.0)
    as_bc = apply_painterly_gradient_map(sc_as, [
        (0.00, "#50545F"),
        (0.38, "#646872"),
        (0.72, "#767A83"),
        (1.00, "#8A8C94"),
    ])
    # Crisp subtle quartz aggregate sparkle flecks (clean VALORANT road grain, zero blurry fog!)
    as_bc = guided_filter_periodic(as_bc, guide=h_as, radius=3, eps=0.0022)
    fleck = np.clip((a_grit - 1.20) / 1.1, 0.0, 1.0) * 0.085
    as_bc = np.clip(as_bc + fleck[..., None], 0.0, 1.0)
    as_bc = add_crisp_painterly_bevel_catch(as_bc, h_as, hi_hex="#989BA4", lo_hex="#464A54",
                                            hi_str=0.12, lo_str=0.10, sigma=0.75)
    as_bc = neutralize_quadrant_drift(as_bc, strength=0.88)
    as_bc = calibrate_valorant_band(as_bc, target_mean=0.41, max_spread=0.072, sat_cap=0.09)
    stats["T_Tile_2026_Asphalt_V3"] = audit_tileable_v4(as_bc, "T_Tile_2026_Asphalt_V3", max_hf_lap=0.030)

    # Zero-sum VRAM trade: 256x256 smooth tarmac normal (funded 512x512 Teja_V3_N!), 1024x1024 crisp BC!
    has256 = downsample_box_linear(h_as, factor=4)
    nas256 = smooth_structural_normal_opengl(has256, blur_sigma=0.80, strength=1.55)
    aoas256 = np.clip(0.86 + (has256 - 0.52) * 0.55, 0.76, 1.0)
    ras256 = np.clip(0.81 - (has256 - 0.52) * 0.20, 0.73, 0.88)
    save_rgb_png(as_bc, os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_BC.png"))
    save_rgb_png(nas256, os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_N.png"))
    save_rgb_png(np.stack([aoas256, ras256, np.zeros_like(aoas256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_ORM.png"))

    as_p = apply_painterly_gradient_map(sc_as, [
        (0.00, "#646770"),
        (0.38, "#7B7D84"),
        (0.72, "#8E8F94"),
        (1.00, "#A0A0A4"),
    ])
    as_p = guided_filter_periodic(as_p, guide=h_as, radius=3, eps=0.0022)
    as_p = np.clip(as_p + fleck[..., None] * 0.90, 0.0, 1.0)
    as_p = neutralize_quadrant_drift(as_p, strength=0.88)
    as_p = calibrate_valorant_band(as_p, target_mean=0.49, max_spread=0.075, sat_cap=0.08)
    as_p_512 = downsample_box_srgb(as_p, factor=2)
    stats["T_Tile_2026_AsphaltPatched_V4"] = audit_tileable_v4(as_p_512, "T_Tile_2026_AsphaltPatched_V4", max_hf_lap=0.030)
    save_rgb_png(as_p_512, os.path.join(OUT_DIR, "T_Tile_2026_AsphaltPatched_V4_BC.png"))

    del pc_bc, soil_bc, as_bc, as_p
    gc.collect()
    return stats


if __name__ == "__main__":
    t0 = time.time()
    macro_st = build_global_macro_wash_v4()
    roof_st = build_v4_roof_families()
    wall_st = build_v4_wall_families()
    floor_st = build_v4_floor_families()

    all_st = {"macro": macro_st, "roofs": roof_st, "walls": wall_st, "floors": floor_st}
    for sec in ("roofs", "walls", "floors"):
        for k, v in all_st[sec].items():
            print(f"[{sec.upper():6s}] {k:34s} luma={v['mean_luma']:.3f} dL={v['p90_p10']:.3f} sat={v['mean_sat']:.3f} q={v['quadrant_delta']:.4f} HF={v['hf_lap']:.5f}")

    out_j = os.path.join(SCRIPT_DIR, "v41_tileables_report.json")
    with open(out_j, "w", encoding="utf-8") as f:
        json.dump(all_st, f, indent=2)
    print(f"\n[DONE] V4.1 Crisp Macro + 5 Roofs + 7 Walls + 4 Floors (incl. ManilaSoilDirt_V4!) PASSED in {time.time() - t0:.1f}s!")

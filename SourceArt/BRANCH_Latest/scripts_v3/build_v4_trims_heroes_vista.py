r"""
build_v4_trims_heroes_vista.py — BRANCH V4 Smooth Painterly Trims, Gleaming Hero Vehicles & Varied Vista
========================================================================================================
Upgrades in-place inside:
  C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3\
Preserves 100% of existing .meta GUIDs and UV layouts!

Targets:
  1. T_Trim_1896_Colonial_V3_{BC (1024), N (1024), ORM (512)}:
     Cycles OptiX 2K high-poly sculpted relief -> Substance-style Guided-Filter gouache planes,
     calmed A-side saturation (<= 0.34), softened eye-level capiz/louver contrast (kills Shot 1/8
     moire!), fused V4 smooth Teja & Stucco bands, and smooth low-pass OpenGL Y+ normals.
  2. T_Trim_2026_Manila_V3_{BC (1024), N (1024), ORM (512)}:
     Cycles OptiX 2K high-poly sculpted relief -> Guided-Filter smooth formwork RC, curbs & rolap,
     fused V4 smooth Yero & Clean CHB strips, smooth low-pass OpenGL Y+ normals.
  3. T_BRANCH_Hero_Jeepney_V3_{BC (1024), N (512), ORM (512)}:
     True gleaming stainless-steel & mirror-chrome ORM (M=0.92-0.94, R=0.16-0.18) + painted
     Manila sunset horizon reflections on chrome flutes, grille & bumper + glossy automotive lacquer!
  4. T_BRANCH_Hero_Tranvia_V3_{BC (1024), N (512), ORM (512)}:
     Hand-rubbed varnished narra wood (R=0.36), gleaming metallic brass/gilded medallions (M=0.88, R=0.22),
     and warm amber lantern-lit 1896 interior window depth w/ glossy twilight sky reflection!
  5. T_Vista_DualEra_Manila_V3_BC.png (512x512 RGB):
     4 distinct Makati / Art-Deco Escolta / Brutalist / Golden-Crown skyscraper styles across
     UV_SKYSCRAPER bathed in soft golden dusk haze (kills Shot 4 cloned gray window-grid boxes!)
     + Guided-Filter painterly polish across all other Vista UV slots (100% UV-synced w/ @hero-props-artist!).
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
    save_rgb_png, oriented_gouache_field, guided_filter_periodic,
    smooth_structural_normal_opengl, compute_hf_laplacian_noise,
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


def stats_rgb(arr):
    l = rgb_luma(arr)
    cmax = arr.max(axis=-1)
    cmin = arr.min(axis=-1)
    sat = np.where(cmax > 1e-4, (cmax - cmin) / np.maximum(cmax, 1e-4), 0.0)
    return {
        "mean_luma": round(float(l.mean()), 4),
        "mean_sat": round(float(sat.mean()), 4),
        "hf_lap": round(compute_hf_laplacian_noise(arr), 5),
    }


# =============================================================================
# 1. V4 SMOOTH PAINTERLY MASTER TRIM SHEETS (From Cycles OptiX 2K High-Poly Bakes!)
# =============================================================================
def build_v4_master_trims():
    stucco_v4 = load_rgb01(os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_BC.png"))
    teja_v4 = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_BC.png"))
    teja_n = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_N.png"))
    teja_orm = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_ORM.png"))
    yero_v4 = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_BC.png"))
    yero_n = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_N.png"))
    yero_orm = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_ORM.png"))
    chb_v4 = load_rgb01(os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_BC.png"))
    chb_n = load_rgb01(os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_N.png"))
    chb_orm = load_rgb01(os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_ORM.png"))

    res = {}
    for tag, era in [("T_Trim_1896_Colonial", "1896"), ("T_Trim_2026_Manila", "2026")]:
        d = np.load(os.path.join(V2_RAW_DIR, f"{tag}_raw.npz"))
        bc_lin = np.flipud(d["bc_lin"].astype(np.float32))
        n_lin = np.flipud(d["n_lin"].astype(np.float32))
        ao = np.flipud(np.clip(d["ao_lin"].astype(np.float32), 0.0, 1.0))
        rmc = np.flipud(np.clip(d["rmc_lin"].astype(np.float32), 0.0, 1.0))

        h, w, _ = bc_lin.shape
        rough = rmc[..., 0].copy()
        metal = rmc[..., 1].copy()
        curv = rmc[..., 2].copy()
        bc_srgb = lin_to_srgb(bc_lin)

        # V4.1 Crisp Substance-style Guided Filter on Cycles 2K high-poly bake (ZERO Vaseline blur!)
        guide = np.clip(ao * 0.65 + (1.0 - curv) * 0.35, 0.0, 1.0)
        bc_srgb = guided_filter_periodic(bc_srgb, guide=guide, radius=3, eps=0.0022, mode="nearest")

        # Gentle broad gouache brushwork masked away from crisp bevels
        brush_h = oriented_gouache_field(h, w, fx=6.0, fy=30.0, seed=411 if era == "1896" else 421)
        brush_v = oriented_gouache_field(h, w, fx=30.0, fy=6.0, seed=412 if era == "1896" else 422)
        v_row = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None]
        plane_mask = np.clip(1.0 - curv * 0.92, 0.06, 1.0) * np.clip((ao - 0.32) / 0.55, 0.0, 1.0)

        if era == "1896":
            stroke = np.where(v_row < 0.74, brush_h * 0.032, brush_v * 0.025)
            # Fuse smooth V4 stucco delta on plaster strip (V 0.16..0.32)
            st_2k = resize_rgb01(stucco_v4, w, h)
            is_plaster = (v_row >= 0.16) & (v_row < 0.32) & (rough > 0.84)
            st_delta = (st_2k - st_2k.mean(axis=(0, 1), keepdims=True)) * 0.70
            bc_srgb = np.where(is_plaster[..., None], np.clip(bc_srgb + st_delta * plane_mask[..., None], 0.0, 1.0), bc_srgb)

            cavity_col = hex_to_srgb("#5F4940")  # softer warm umber cavity (never crushed black!)
            edge_col = hex_to_srgb("#F0DEC2")
            cavity_str, edge_str = 0.44, 0.22
        else:
            stroke = np.where(v_row < 0.60, brush_h * 0.030, brush_v * 0.022)
            cavity_col = hex_to_srgb("#4E5674")
            edge_col = hex_to_srgb("#E8E1D6")
            cavity_str, edge_str = 0.42, 0.18

        bc_srgb = np.clip(bc_srgb * (1.0 + stroke[..., None] * plane_mask[..., None]), 0.0, 1.0)
        cav_fac = np.clip((0.86 - ao) / 0.62, 0.0, 1.0) ** 1.2 * cavity_str
        bc_srgb = bc_srgb * (1.0 - cav_fac[..., None]) + cavity_col[None, None, :] * cav_fac[..., None]

        # V4.1 Crisp Cycles 2K high-poly bevel normals (sigma=0.65 -> razor-clean sculpted bevels, ZERO smear!)
        n_vec = n_lin * 2.0 - 1.0
        for c in range(3):
            n_vec[..., c] = gaussian_filter(n_vec[..., c], sigma=0.65, mode="nearest")
        n_vec[..., 2] = np.maximum(n_vec[..., 2], 0.20)
        n_vec /= (np.linalg.norm(n_vec, axis=-1, keepdims=True) + 1e-6)
        n_lin = np.clip(n_vec * 0.5 + 0.5, 0.0, 1.0)

        top_catch = np.clip(n_vec[..., 0] * 0.20 + n_vec[..., 1] * 0.85, 0.0, 1.0)
        edge_fac = np.clip((curv - 0.10) / 0.72, 0.0, 1.0) * (0.30 + 0.70 * top_catch) * edge_str
        bc_srgb = bc_srgb * (1.0 - edge_fac[..., None]) + edge_col[None, None, :] * edge_fac[..., None]

        # Calm matte dielectric roughness floor (0.74-0.90 on stone/wood/concrete; crisp metals/capiz preserved!)
        is_matte = (metal < 0.15) & (rough > 0.58)
        rough = np.where(is_matte, np.clip(rough * 0.92 + 0.08, 0.74, 0.91), rough)
        ao_packed = np.clip(0.46 + 0.54 * ao, 0.46, 1.0)

        if era == "1896":
            # CRITICAL #156 FIX: Soften Capiz & Persianas Louver band (V 0.58..0.74 -> rows 0.26*h..0.42*h)
            # Kills Shot 1 & Shot 8 eye-level high-frequency window grid moire!
            lr0, lr1 = int(round((1.0 - 0.74) * h)), int(round((1.0 - 0.58) * h))
            louver_band = bc_srgb[lr0:lr1].copy()
            # Lift harsh near-black slat shadows to soft warm mahogany-umber (#54463E) & smooth slightly
            l_lv = rgb_luma(louver_band)
            lift = np.clip((0.30 - l_lv) / 0.30, 0.0, 1.0) * 0.65
            louver_band = louver_band * (1.0 - lift[..., None]) + hex_to_srgb("#5D4D42")[None, None, :] * lift[..., None]
            louver_band = guided_filter_periodic(louver_band, radius=3, eps=0.0030, mode="nearest")
            bc_srgb[lr0:lr1] = louver_band
            # Soften normal strength on louvers so oblique MSAA never sparkles!
            lv_n = (n_lin[lr0:lr1] * 2.0 - 1.0)
            lv_n[..., :2] *= 0.48
            lv_n /= (np.linalg.norm(lv_n, axis=-1, keepdims=True) + 1e-6)
            n_lin[lr0:lr1] = np.clip(lv_n * 0.5 + 0.5, 0.0, 1.0)

            # Calm overcooked A-side saturation (cap sat <= 0.35 across 1896 trim!)
            l_all = rgb_luma(bc_srgb)
            cmax = bc_srgb.max(axis=-1, keepdims=True)
            cmin = bc_srgb.min(axis=-1, keepdims=True)
            sat = np.where(cmax > 1e-4, (cmax - cmin) / np.maximum(cmax, 1e-4), 0.0)
            sc = np.where(sat > 0.35, 0.35 / np.maximum(sat, 1e-5), 1.0)
            bc_srgb = np.clip(l_all[..., None] + (bc_srgb - l_all[..., None]) * sc, 0.0, 1.0)

            # Fuse crisp V4.1 Teja band (V 0.74..0.88 -> rows 0.12*h..0.26*h; teja_n is now 512x512!)
            r0, r1 = int(round((1.0 - 0.88) * h)), int(round((1.0 - 0.74) * h))
            bh = r1 - r0
            bc_srgb[r0:r1] = resize_rgb01(np.concatenate([teja_v4[:256], teja_v4[:256]], axis=1), w, bh)
            n_lin[r0:r1] = resize_rgb01(np.concatenate([teja_n[:teja_n.shape[0] // 2], teja_n[:teja_n.shape[0] // 2]], axis=1), w, bh)
            t_orm = resize_rgb01(np.concatenate([teja_orm[:128], teja_orm[:128]], axis=1), w, bh)
            ao_packed[r0:r1], rough[r0:r1], metal[r0:r1] = t_orm[..., 0], t_orm[..., 1], t_orm[..., 2]
        else:
            # Fuse smooth V4 Yero band (V 0.60..0.74 -> rows 0.26*h..0.40*h)
            r0, r1 = int(round((1.0 - 0.74) * h)), int(round((1.0 - 0.60) * h))
            bh = r1 - r0
            bc_srgb[r0:r1] = resize_rgb01(np.concatenate([yero_v4[:256], yero_v4[:256]], axis=1), w, bh)
            n_lin[r0:r1] = resize_rgb01(np.concatenate([yero_n[:128], yero_n[:128]], axis=1), w, bh)
            y_orm = resize_rgb01(np.concatenate([yero_orm[:128], yero_orm[:128]], axis=1), w, bh)
            ao_packed[r0:r1], rough[r0:r1], metal[r0:r1] = y_orm[..., 0], y_orm[..., 1], y_orm[..., 2]

            # Fuse clean smooth V4 CHB band (V 0.34..0.46 -> rows 0.54*h..0.66*h)
            c0, c1 = int(round((1.0 - 0.46) * h)), int(round((1.0 - 0.34) * h))
            ch_h = c1 - c0
            bc_srgb[c0:c1] = resize_rgb01(np.concatenate([chb_v4[:256], chb_v4[:256]], axis=1), w, ch_h)
            n_lin[c0:c1] = resize_rgb01(np.concatenate([chb_n[:256], chb_n[:256]], axis=1), w, ch_h)
            c_orm = resize_rgb01(np.concatenate([chb_orm[:128], chb_orm[:128]], axis=1), w, ch_h)
            ao_packed[c0:c1], rough[c0:c1], metal[c0:c1] = c_orm[..., 0], c_orm[..., 1], c_orm[..., 2]

        pct_inv = float((n_lin[..., 2] < 0.45).mean()) * 100.0
        assert pct_inv < 0.5, f"Inverted normals in {tag}_V3: {pct_inv:.2f}%"

        orm_2k = np.stack([ao_packed, np.clip(rough, 0.12, 0.94), np.clip(metal, 0.0, 0.95)], axis=-1)
        bc_1k = downsample_box_srgb(bc_srgb, factor=2)
        n_1k = downsample_box_normal(n_lin, factor=2)
        orm_512 = downsample_box_linear(orm_2k, factor=4)

        save_rgb_png(bc_1k, os.path.join(OUT_DIR, f"{tag}_V3_BC.png"))
        save_rgb_png(n_1k, os.path.join(OUT_DIR, f"{tag}_V3_N.png"))
        save_rgb_png(orm_512, os.path.join(OUT_DIR, f"{tag}_V3_ORM.png"))
        res[f"{tag}_V3"] = stats_rgb(bc_1k)
        print(f"[TRIM-V4] {tag}_V3: 1024/1024/512 | inv={pct_inv:.3f}% | {res[f'{tag}_V3']}")

        del d, bc_lin, n_lin, ao, rmc, bc_srgb, orm_2k
        gc.collect()
    return res


# =============================================================================
# 2. HERO VEHICLE PBR OVERHAUL — GLEAMING CHROME JEEPNEY & WARM-LIT TRANVIA!
# =============================================================================
def upgrade_jeepney_pbr_v4():
    """
    Preserves 100% of T_BRANCH_Hero_Jeepney_V3 UV layout while upgrading:
      - Mirror Chrome (U 0..0.22, V 0..0.30): Manila sunset sky-to-horizon chrome gradient + M=0.94, R=0.16!
      - Fluted Stainless Side Body (V 0.56..0.76): Specular horizon chrome ribs + rivets + M=0.92, R=0.18!
      - Front Chrome Grille Bars (U 0.30..0.50, V 0.30..0.54): Gleaming chrome bars (M=0.93, R=0.17) over deep cavity!
      - Diamond Plate (U 0.22..0.42, V 0..0.30) & Hubcap (U 0.54..0.62, V 0.15..0.30): M=0.88-0.92, R=0.18-0.24!
      - Sarao Folk Livery: Guided-Filter smooth automotive clearcoat lacquer (R=0.26, M=0.16)!
    """
    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Hero_Jeepney_V3_BC.png")
    p_n = os.path.join(OUT_DIR, "T_BRANCH_Hero_Jeepney_V3_N.png")
    p_orm = os.path.join(OUT_DIR, "T_BRANCH_Hero_Jeepney_V3_ORM.png")

    bc = load_rgb01(p_bc)
    orm512 = load_rgb01(p_orm)
    orm = resize_rgb01(orm512, 1024, 1024)
    n512 = load_rgb01(p_n)

    H, W, _ = bc.shape  # 1024x1024

    def paint_chrome_gradient(y0, y1, x0, x1, horizon_frac=0.58):
        """Hand-painted VALORANT Manila dusk mirror-chrome horizon sheen (never flat gray!)."""
        bh = y1 - y0
        ty = np.linspace(0.0, 1.0, bh, dtype=np.float32)[:, None]
        # Sunset peach-gold sky crown -> luminous specular silver -> twilight horizon band -> warm ground bounce
        c_sky = hex_to_srgb("#F5E2CB")
        c_hi  = hex_to_srgb("#F4F7FC")
        c_hor = hex_to_srgb("#788AA4")
        c_gnd = hex_to_srgb("#D6C9B8")
        out = np.zeros((bh, x1 - x0, 3), dtype=np.float32)
        for ri in range(bh):
            t = float(ty[ri, 0])
            if t < 0.28:
                k = t / 0.28
                col = c_sky * (1 - k) + c_hi * k
            elif t < horizon_frac:
                k = (t - 0.28) / max(horizon_frac - 0.28, 1e-4)
                col = c_hi * (1 - k * k) + c_hor * (k * k)
            elif t < horizon_frac + 0.14:
                k = (t - horizon_frac) / 0.14
                col = c_hor * (1 - k) + c_gnd * k
            else:
                k = (t - horizon_frac - 0.14) / max(0.86 - horizon_frac, 1e-4)
                col = c_gnd * (1 - k) + c_hi * (0.65 * k) + c_sky * (0.35 * k)
            out[ri, :] = col
        return np.clip(out, 0.0, 1.0)

    # 1. Smooth Guided-Filter polish on upper Sarao painted folk livery (y 0..246) + glossy lacquer ORM!
    bc[0:246] = guided_filter_periodic(bc[0:246], radius=4, eps=0.005, mode="nearest")
    orm[0:246, :, 0] = 0.96
    orm[0:246, :, 1] = 0.28  # Glossy automotive clearcoat lacquer (not chalky 0.42!)
    orm[0:246, :, 2] = 0.16

    # 2. Fluted Gleaming Stainless Steel Side Sheet (y 246..450, x 0..1024) — M=0.92, R=0.18!
    y0, y1 = 246, 450
    chrome_bg = paint_chrome_gradient(y0, y1, 0, 1024, horizon_frac=0.52)
    yy = np.linspace(0.0, 1.0, y1 - y0, dtype=np.float32)[:, None]
    flute_wave = 0.5 + 0.5 * np.cos(yy * 14.0 * 2.0 * math.pi)
    # Crisp specular highlight along flute crests + dark twilight steel groove in valleys!
    flute_col = chrome_bg * (0.68 + 0.38 * flute_wave[..., None])
    flute_col = np.clip(flute_col, 0.0, 1.0)
    # Keep top chrome belt molding + crisp dark vertical panel seams + sparkling rivets
    flute_col[0:18] = np.clip(paint_chrome_gradient(0, 18, 0, 1024, 0.55) * 1.05, 0.0, 1.0)
    for sx in (256, 512, 768):
        flute_col[:, sx - 2:sx + 2] = hex_to_srgb("#3F4856")
        flute_col[:, sx + 2:sx + 4] = hex_to_srgb("#F5F8FC")
    bc[y0:y1] = flute_col
    orm[y0:y1, :, 0] = np.clip(0.76 + 0.24 * flute_wave, 0.70, 1.0)
    orm[y0:y1, :, 1] = np.clip(0.16 + (1.0 - flute_wave) * 0.08, 0.15, 0.26)  # Gleaming R=0.18!
    orm[y0:y1, :, 2] = 0.92  # True Metallic Stainless Steel!

    # 3. Mirror Chrome Swatch (U 0..0.22, V 0..0.30 -> y 717..1024, x 0..225) — Bumper, Mirrors, Horses!
    bc[717:1024, 0:225] = paint_chrome_gradient(717, 1024, 0, 225, horizon_frac=0.54)
    orm[717:1024, 0:225, 0] = 0.98
    orm[717:1024, 0:225, 1] = 0.16  # Mirror chrome!
    orm[717:1024, 0:225, 2] = 0.94

    # 4. Diamond Plate Running Boards (x 225..430, y 717..1024) — Bright brushed aluminum M=0.88, R=0.24!
    bc[717:1024, 225:430] = np.clip(bc[717:1024, 225:430] * 1.12, 0.0, 1.0)
    orm[717:1024, 225:430, 0] = 0.92
    orm[717:1024, 225:430, 1] = 0.24
    orm[717:1024, 225:430, 2] = 0.88

    # 5. Front Chrome Grille Bars (x 307..512, y 451..717) — Bright specular vertical chrome bars!
    gr = bc[451:717, 307:512].copy()
    is_bar = (rgb_luma(gr) > 0.55) & (np.abs(gr[..., 0] - gr[..., 2]) < 0.15)
    bar_grad = paint_chrome_gradient(451, 717, 307, 512, horizon_frac=0.52)
    bc[451:717, 307:512] = np.where(is_bar[..., None], bar_grad, gr)
    orm[451:717, 307:512, 1] = np.where(is_bar, 0.17, orm[451:717, 307:512, 1])
    orm[451:717, 307:512, 2] = np.where(is_bar, 0.93, orm[451:717, 307:512, 2])

    # 6. Chrome Wheel Hubcap (x 553..635, y 717..870) — M=0.92, R=0.18!
    bc[717:870, 553:635] = np.clip(bc[717:870, 553:635] * 1.15, 0.0, 1.0)
    orm[717:870, 553:635, 1] = 0.18
    orm[717:870, 553:635, 2] = 0.92

    # 7. Glossy Windshield Glass w/ Warm Sunset Sky Reflection (x 512..778, y 614..717)
    orm[614:717, 512:778, 1] = 0.14
    orm[614:717, 512:778, 2] = 0.22

    # Soften & re-normalize Jeepney normal map for silky curved chrome reflections
    nv = n512 * 2.0 - 1.0
    for c in range(3):
        nv[..., c] = gaussian_filter(nv[..., c], sigma=0.75, mode="nearest")
    nv[..., 2] = np.maximum(nv[..., 2], 0.25)
    nv /= (np.linalg.norm(nv, axis=-1, keepdims=True) + 1e-6)
    n512_smooth = np.clip(nv * 0.5 + 0.5, 0.0, 1.0)

    save_rgb_png(bc, p_bc)
    save_rgb_png(n512_smooth, p_n)
    save_rgb_png(downsample_box_linear(orm, factor=2), p_orm)
    st = stats_rgb(bc)
    print(f"[JEEPNEY-V4] Gleaming chrome ORM (M=0.92-0.94, R=0.16-0.18) + horizon reflections -> {st}")
    return st


def upgrade_tranvia_pbr_v4():
    """
    Preserves 100% of T_BRANCH_Hero_Tranvia_V3 UV layout while upgrading:
      - Warm Amber Lantern-Lit 1896 Interior Windows (x 0..340, y 572..718) w/ glossy glass reflection!
      - Hand-Rubbed Varnished Narra Wood (R=0.36) + Gleaming Metallic Gold Trim & 1896 Medallions (M=0.86, R=0.22)!
      - Polished Brass Hardware (x 0..124, y 718..1024 -> M=0.90, R=0.20) & Luminous Headlight Reflector!
      - Gleaming Steel Spoked Wheels (M=0.86, R=0.26)!
    """
    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Hero_Tranvia_V3_BC.png")
    p_n = os.path.join(OUT_DIR, "T_BRANCH_Hero_Tranvia_V3_N.png")
    p_orm = os.path.join(OUT_DIR, "T_BRANCH_Hero_Tranvia_V3_ORM.png")

    bc = load_rgb01(p_bc)
    orm = resize_rgb01(load_rgb01(p_orm), 1024, 1024)
    n512 = load_rgb01(p_n)

    # 1. Guided-Filter hand-rubbed satin varnish polish on Narra wood panels (y 0..440)
    bc[0:440] = guided_filter_periodic(bc[0:440], radius=4, eps=0.005, mode="nearest")
    orm[226:440, :, 1] = 0.36  # Satin hand-rubbed varnished narra wood!
    orm[226:440, :, 2] = 0.04

    # Detect gilded gold frames & '1896' oval trims -> assign true metallic gold ORM (M=0.86, R=0.22)!
    gold_mask = (bc[..., 0] > 0.72) & (bc[..., 1] > 0.52) & (bc[..., 2] < 0.36)
    gold_mask[570:1024, 0:340] = False  # exclude window & headlight
    orm[..., 1] = np.where(gold_mask, 0.22, orm[..., 1])
    orm[..., 2] = np.where(gold_mask, 0.86, orm[..., 2])

    # 2. WARM AMBER LANTERN-LIT 1896 INTERIOR WINDOW DEPTH (full rect x 0..340, y 570..718 — zero stray border!)
    # Kills Shot 2's flat dead brown toy windows!
    win_w, win_h = 340, 148
    w_im = Image.new("RGB", (win_w, win_h), hex_rgb("#4A301F"))
    w_dr = ImageDraw.Draw(w_im)
    # Warm golden gas-lantern interior depth gradient (bright glowing warm ceiling -> deep cozy oak seats)
    for gy in range(win_h):
        t = gy / float(win_h - 1)
        if t < 0.45:
            k = t / 0.45
            col = tuple(int(round((1 - k) * a + k * b)) for a, b in zip((236, 186, 102), (186, 126, 62)))
        else:
            k = (t - 0.45) / 0.55
            col = tuple(int(round((1 - k) * a + k * b)) for a, b in zip((186, 126, 62), (76, 48, 30)))
        w_dr.line([(0, gy), (win_w, gy)], fill=col)
    # Soft warm hanging brass cabin lantern glow orbs inside the tram!
    for lcx in (90, 250):
        for r, c_orb in ((50, (242, 198, 118)), (28, (255, 224, 152)), (12, (255, 244, 206))):
            w_dr.ellipse([lcx - r, 26 - int(r * 0.65), lcx + r, 26 + int(r * 0.65)], fill=c_orb)
    # Subtle distant far-side arched tram window frames & wooden seat backs in warm silhouette
    for px in (48, 168, 288):
        w_dr.rectangle([px - 6, 0, px + 6, win_h], fill=hex_rgb("#5A3A24"))
    w_dr.rectangle([0, 104, win_w, win_h], fill=hex_rgb("#4C3120"))
    # Softly blur interior depth slightly so it reads behind the glass!
    w_arr = gaussian_filter(np.asarray(w_im, dtype=np.float32) / 255.0, sigma=(2.2, 2.2, 0.0))

    # Crisp diagonal Manila twilight-sky specular glass reflection streaks OVER the warm interior!
    yy, xx = np.mgrid[0:win_h, 0:win_w].astype(np.float32)
    diag = (xx / win_w) * 1.1 + (yy / win_h) * 0.55
    refl = np.clip(np.exp(-((diag - 0.48) / 0.075) ** 2) * 0.42 + np.exp(-((diag - 0.64) / 0.032) ** 2) * 0.28, 0.0, 0.52)
    sky_glint = hex_to_srgb("#C9D6E6")[None, None, :]
    w_arr = np.clip(w_arr * (1.0 - refl[..., None]) + sky_glint * refl[..., None], 0.0, 1.0)
    # Subtle mahogany sash border
    w_arr[:5, :] = hex_to_srgb("#3C2316")
    w_arr[-5:, :] = hex_to_srgb("#3C2316")
    w_arr[:, :5] = hex_to_srgb("#3C2316")
    w_arr[:, -5:] = hex_to_srgb("#3C2316")

    bc[570:718, 0:340] = w_arr
    orm[570:718, 0:340, 0] = 0.96
    orm[570:718, 0:340, 1] = 0.14  # Glossy colonial tram glass!
    orm[570:718, 0:340, 2] = 0.20

    # 3. Gleaming Polished Brass Fittings (full L-shape x 0..124 y 718..1024 + x 124..224 y 870..1024!)
    def paint_brass(bh, bw):
        ty = np.linspace(0.0, 1.0, bh, dtype=np.float32)[:, None]
        c_hi = hex_to_srgb("#EBC86E")
        c_md = hex_to_srgb("#C5943D")
        c_lo = hex_to_srgb("#8C6324")
        c_rf = hex_to_srgb("#D6AA4E")
        out = np.zeros((bh, bw, 3), dtype=np.float32)
        for ri in range(bh):
            t = float(ty[ri, 0])
            if t < 0.38:
                k = t / 0.38
                col = c_hi * (1 - k) + c_md * k
            elif t < 0.72:
                k = (t - 0.38) / 0.34
                col = c_md * (1 - k) + c_lo * k
            else:
                k = (t - 0.72) / 0.28
                col = c_lo * (1 - k) + c_rf * k
            out[ri, :] = col
        return np.clip(out, 0.0, 1.0)

    bc[718:1024, 0:124] = paint_brass(1024 - 718, 124)
    bc[870:1024, 124:224] = paint_brass(1024 - 870, 100)
    for (ya, yb, xa, xb) in ((718, 1024, 0, 124), (870, 1024, 124, 224)):
        orm[ya:yb, xa:xb, 0] = 0.96
        orm[ya:yb, xa:xb, 1] = 0.20  # Gleaming brass!
        orm[ya:yb, xa:xb, 2] = 0.90
    orm[718:870, 124:224, 1] = 0.10  # Glossy headlight glass!
    orm[718:870, 124:224, 2] = 0.18

    # 4. Gleaming Steel Spoked Wheels (x 512..710, y 718..1024)
    w_sub = bc[718:1024, 512:710]
    is_rim = rgb_luma(w_sub) > 0.45
    orm[718:1024, 512:710, 1] = np.where(is_rim, 0.22, 0.44)
    orm[718:1024, 512:710, 2] = np.where(is_rim, 0.88, 0.72)

    nv = n512 * 2.0 - 1.0
    for c in range(3):
        nv[..., c] = gaussian_filter(nv[..., c], sigma=0.75, mode="nearest")
    nv[..., 2] = np.maximum(nv[..., 2], 0.25)
    nv /= (np.linalg.norm(nv, axis=-1, keepdims=True) + 1e-6)

    save_rgb_png(bc, p_bc)
    save_rgb_png(np.clip(nv * 0.5 + 0.5, 0.0, 1.0), p_n)
    save_rgb_png(downsample_box_linear(orm, factor=2), p_orm)
    st = stats_rgb(bc)
    print(f"[TRANVIA-V4] Varnished narra + gleaming brass + warm amber interior windows -> {st}")
    return st


# =============================================================================
# 3. VARIED DUSK MANILA VISTA SKYLINE ATLAS (Kills Cloned Shot 4 Window Boxes!)
# =============================================================================
def upgrade_vista_skyline_v4():
    """
    Upgrades T_Vista_DualEra_Manila_V3_BC.png (512x512 RGB) keeping 100% UV sync
    with @hero-props-artist's SM_Vista_360_DualEra_Skyline_V3.fbx while replacing
    the cloned identical skyscraper grid in Band 3 (UV_SKYSCRAPER) with 4 DISTINCT
    architectural Manila skyline styles bathed in soft golden-violet dusk haze:
      - Q1 (U 0.00..0.25): Sleek Diagonal-Glint Makati Glass Curtain-Wall Tower
      - Q2 (U 0.25..0.50): Vertical-Fluted Art-Deco Escolta / Ayala Limestone Tower
      - Q3 (U 0.50..0.75): Stepped Brutalist Concrete-Terrace Skyscraper
      - Q4 (U 0.75..1.00): Warm Golden-Crown Corporate High-Rise w/ Sky-Garden Notch
    """
    S = 1024  # 2x supersampled -> crisp 512x512
    rng = np.random.default_rng(420261896)
    p_v = os.path.join(OUT_DIR, "T_Vista_DualEra_Manila_V3_BC.png")

    # Start from our already UV-verified V3.1 vista base upscaled cleanly for Bands 0..2,
    # then paint Band 3 (y 0..256) fresh w/ 4 varied skyscraper styles & soften atmospheric haze!
    prev = Image.open(p_v).convert("RGB").resize((S, S), Image.Resampling.LANCZOS)
    dr = ImageDraw.Draw(prev)

    # Clear Band 3 (y 0..256) with soft golden-peach -> twilight-indigo Manila dusk atmospheric gradient
    for gy in range(256):
        t = gy / 255.0
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((206, 178, 162), (102, 102, 130)))
        dr.line([(0, gy), (S, gy)], fill=col)

    # --- STYLE 1 (x 0..256): Sleek Modern Makati Diagonal-Reflection Glass Tower ---
    for gy in range(256):
        t = gy / 255.0
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((166, 162, 176), (82, 88, 118)))
        dr.line([(0, gy), (255, gy)], fill=col)
    # Soft diagonal sunset glass reflection sheen
    dr.polygon([(0, 20), (140, 0), (256, 0), (88, 255), (0, 255)], fill=hex_rgb("#B4A5AA"))
    dr.polygon([(110, 255), (256, 36), (256, 118), (168, 255)], fill=hex_rgb("#8D8FA8"))
    # Clean horizontal glass mullions & subtle glowing golden office strips
    for y in range(16, 250, 24):
        dr.rectangle([0, y, 255, y + 4], fill=hex_rgb("#5D6482"))
        for x in range(12, 244, 46):
            if rng.random() > 0.68:
                dr.rectangle([x, y + 6, x + 30, y + 18], fill=hex_rgb("#EBC084") if rng.random() > 0.4 else hex_rgb("#D2A476"))
    dr.rectangle([0, 0, 255, 14], fill=hex_rgb("#DEC4AE"))  # sunlit crown cap

    # --- STYLE 2 (x 256..512): Vertical-Fluted Art-Deco Escolta / Ayala Limestone Tower ---
    for gy in range(256):
        t = gy / 255.0
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((204, 180, 162), (112, 106, 128)))
        dr.line([(256, gy), (511, gy)], fill=col)
    # Bold vertical limestone pilasters + recessed twilight window channels!
    for px in range(260, 508, 32):
        dr.rectangle([px, 16, px + 14, 255], fill=hex_rgb("#C9B2A2"))
        dr.rectangle([px, 16, px + 4, 255], fill=hex_rgb("#E2CCB8"))
        dr.rectangle([px + 14, 18, px + 28, 255], fill=hex_rgb("#5A607E"))
        for wy in range(28, 244, 28):
            if rng.random() > 0.62:
                dr.rectangle([px + 16, wy, px + 26, wy + 14], fill=hex_rgb("#E6B87A"))
    # Stepped Art-Deco crown molding & mid cornice
    dr.rectangle([256, 0, 511, 20], fill=hex_rgb("#E4CBB4"))
    dr.rectangle([256, 122, 511, 132], fill=hex_rgb("#D4BCA8"))

    # --- STYLE 3 (x 512..768): Stepped Brutalist Concrete-Terrace Skyscraper ---
    for gy in range(256):
        t = gy / 255.0
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((182, 168, 164), (98, 98, 120)))
        dr.line([(512, gy), (767, gy)], fill=col)
    # Deep horizontal cantilevered brutalist shadow ribbons (broad calm proportions!)
    for y in range(22, 250, 32):
        dr.rectangle([512, y, 767, y + 12], fill=hex_rgb("#525874"))
        dr.rectangle([512, y + 12, 767, y + 18], fill=hex_rgb("#C8B7AE"))
        for bx in range(524, 756, 58):
            if rng.random() > 0.70:
                dr.rectangle([bx, y + 3, bx + 26, y + 10], fill=hex_rgb("#E2B67C"))
            dr.rectangle([bx - 6, y, bx, y + 30], fill=hex_rgb("#A69EA8"))
    dr.rectangle([512, 0, 767, 16], fill=hex_rgb("#D4C0B2"))

    # --- STYLE 4 (x 768..1024): Warm Golden-Crown Corporate High-Rise w/ Sky-Garden Notch ---
    for gy in range(256):
        t = gy / 255.0
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((188, 162, 152), (88, 92, 122)))
        dr.line([(768, gy), (1023, gy)], fill=col)
    for y in range(24, 250, 22):
        if 106 <= y <= 134:
            # Deep dark recessed sky-garden terrace notch!
            dr.rectangle([768, y, 1023, y + 22], fill=hex_rgb("#464D6B"))
            dr.rectangle([768, y + 16, 1023, y + 22], fill=hex_rgb("#687C68"))  # subtle distant terrace foliage!
            continue
        dr.rectangle([768, y, 1023, y + 10], fill=hex_rgb("#566282"))
        for wx in range(778, 1012, 36):
            if rng.random() > 0.65:
                dr.rectangle([wx, y + 2, wx + 22, y + 9], fill=hex_rgb("#F2C98A"))
    dr.rectangle([768, 0, 1023, 20], fill=hex_rgb("#ECCBA8"))  # warm sunset crown glow!
    dr.rectangle([768, 20, 1023, 26], fill=hex_rgb("#7A6876"))

    # Apply soft atmospheric dusk compression + Guided-Filter smoothing across Band 3 & Band 2L
    # so distant skyline silhouettes stay silky painterly (ZERO crunchy pixel grids in Shot 4!)
    dr.rectangle([0, 250, S, 256], fill=hex_rgb("#686A84"))  # clean 6px Band-3 bottom guard
    arr = np.asarray(prev, dtype=np.float32) / 255.0
    dusk_haze = hex_to_srgb("#B8A4AE")[None, None, :]
    arr[0:256] = guided_filter_periodic(arr[0:256], radius=4, eps=0.006, mode="nearest")
    arr[0:256] = arr[0:256] * 0.84 + dusk_haze * 0.16  # soft golden-violet Manila aerial perspective!
    # Also gently smooth Band 2L (Quiapo mid-rises) & Band 1 (1896 stone/domes) to match V4 silky bar!
    arr[256:512, 0:736] = guided_filter_periodic(arr[256:512, 0:736], radius=5, eps=0.008, mode="nearest")
    arr[512:768] = guided_filter_periodic(arr[512:768], radius=5, eps=0.008, mode="nearest")

    out_512 = downsample_box_srgb(arr, factor=2)
    save_rgb_png(out_512, p_v)
    st = stats_rgb(out_512)
    print(f"[VISTA-V4] 4-style varied Makati/Art-Deco/Brutalist skyline + dusk compression -> {st}")
    return st


if __name__ == "__main__":
    t0 = time.time()
    rep = {
        "trims": build_v4_master_trims(),
        "jeepney": upgrade_jeepney_pbr_v4(),
        "tranvia": upgrade_tranvia_pbr_v4(),
        "vista": upgrade_vista_skyline_v4(),
    }
    out_j = os.path.join(SCRIPT_DIR, "v4_trims_heroes_vista_report.json")
    with open(out_j, "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=2)
    print(f"\n[DONE] V4 Trims + Hero Vehicles + Vista upgraded in {time.time() - t0:.1f}s!")

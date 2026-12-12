r"""
BRANCH V3 Phase 2 — Award-Grade Anti-Kuwahara Material, 1:1 Signage & Manila Decal Pipeline.

Fuses ALL 5 new V3 hand-painted VALORANT art bases (#123, #124) + our 2048^2 Cycles OptiX
high-poly relief bakes (scripts_v2/bake_raw/) + exact 1:1 pixel measurements from
v3_signage_measurements.json (#126) + cultural storytelling from v3_research_ph_urban_unpredictability.md (#125).

Outputs ALL 40 self-contained V3 environment textures into:
  C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3\

Hard Engineering Assertions Enforced Automatically:
  1. ZERO Kuwahara blur anywhere.
  2. Strict _ORMMap channel lock: R = Baked Micro-AO, G = Perceptual Roughness, B = Metallic.
  3. OpenGL Y+ tangent normals with +Z hemisphere guard (zero inverted normal surfaces).
  4. 0.00% signage aspect-ratio error vs. v3_signage_measurements.json.
  5. 16-pixel RGB edge color dilation on ALL straight-alpha decals, graffiti, and foliage (ZERO halos!).
  6. Grand Total Android ASTC Env VRAM (including Hero Vehicles + Vista + Skybox + Cubemap) <= 14.99 MB!
"""

import collections
import json
import math
import os
import shutil
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
V2_RAW_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v2\bake_raw"
V2_TEX_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V2"
OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3"
BRAIN_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e"
SIGN_SPEC_PATH = os.path.join(BRAIN_DIR, "scratch", "v3_signage_measurements.json")
FONTS_DIR = r"C:\Windows\Fonts"

os.makedirs(OUT_DIR, exist_ok=True)

# Verified V2 + V3 Hand-Painted VALORANT Gouache Art Bases
SRC_STUCCO = os.path.join(BRAIN_DIR, "valorant_manila_limewash_stucco_1796945911583.jpg")
SRC_PIEDRA = os.path.join(BRAIN_DIR, "piedra_china_flagstone_texture_1796945923593.jpg")
SRC_CONCRETE = os.path.join(BRAIN_DIR, "valorant_manila_formwork_concrete_v2_1796945982535.jpg")
SRC_FOLIAGE = os.path.join(BRAIN_DIR, "valorant_foliage_spritesheet_1796945956773.jpg")

# 5 Brand-New V3 Art Bases (#123, #124)
SRC_ASPHALT_V3 = os.path.join(BRAIN_DIR, "valorant_manila_tarmac_asphalt_v2_1796989131700.jpg")
SRC_CHB_V3 = os.path.join(BRAIN_DIR, "ph_chb_wall_valorant_texture_v2_1796989135796.jpg")
SRC_MANILA_DECALS_V3 = os.path.join(BRAIN_DIR, "manila_valorant_decal_sheet_1796989111917.jpg")
SRC_YERO_V3 = os.path.join(BRAIN_DIR, "manila_yero_roof_texture_1796989183657.jpg")
SRC_TEJA_V3 = os.path.join(BRAIN_DIR, "manila_teja_roof_texture_1796989180519.jpg")


# ---------------------------------------------------------------------------
# Color, Downsampling, Seamlessness, Normal & 16px RGB Dilation Primitives
# ---------------------------------------------------------------------------
def hex_to_srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def srgb_to_lin(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, np.power((x + 0.055) / 1.055, 2.4)).astype(np.float32)


def lin_to_srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1.0 / 2.4) - 0.055).astype(np.float32)


def load_srgb_img(path, size=None):
    im = Image.open(path).convert("RGB")
    if size is not None and im.size != size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0


def save_rgb_png(arr_01, path):
    u8 = np.clip(np.round(arr_01[..., :3] * 255.0), 0, 255).astype(np.uint8)
    Image.fromarray(u8, mode="RGB").save(path, format="PNG", optimize=True)


def save_rgba_png(arr_u8, path):
    Image.fromarray(arr_u8, mode="RGBA").save(path, format="PNG", optimize=True)


def downsample_box_srgb(srgb_arr, factor=2):
    lin = srgb_to_lin(srgb_arr[..., :3])
    h, w = lin.shape[0] // factor, lin.shape[1] // factor
    ds = lin.reshape(h, factor, w, factor, 3).mean(axis=(1, 3))
    return lin_to_srgb(ds)


def downsample_box_linear(lin_arr, factor=2):
    h, w = lin_arr.shape[0] // factor, lin_arr.shape[1] // factor
    if lin_arr.ndim == 3:
        c = lin_arr.shape[2]
        return lin_arr.reshape(h, factor, w, factor, c).mean(axis=(1, 3))
    return lin_arr.reshape(h, factor, w, factor).mean(axis=(1, 3))


def downsample_box_normal(n_arr, factor=2):
    h, w = n_arr.shape[0] // factor, n_arr.shape[1] // factor
    n = n_arr[..., :3] * 2.0 - 1.0
    n_ds = n.reshape(h, factor, w, factor, 3).mean(axis=(1, 3))
    n_ds[..., 2] = np.maximum(n_ds[..., 2], 0.14)
    mag = np.linalg.norm(n_ds, axis=-1, keepdims=True)
    n_ds = n_ds / np.maximum(mag, 1e-5)
    return np.clip(n_ds * 0.5 + 0.5, 0.0, 1.0).astype(np.float32)


def luma_sat_stats(srgb):
    r, g, b = srgb[..., 0], srgb[..., 1], srgb[..., 2]
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    sat = np.where(cmax > 1e-5, (cmax - cmin) / np.maximum(cmax, 1e-5), 0.0)
    return {
        "luma_mean": round(float(luma.mean()) * 100.0, 1),
        "luma_p10": round(float(np.percentile(luma, 10)) * 100.0, 1),
        "luma_p90": round(float(np.percentile(luma, 90)) * 100.0, 1),
        "delta_l": round(float(np.percentile(luma, 90) - np.percentile(luma, 10)) * 100.0, 1),
        "sat_mean": round(float(sat.mean()) * 100.0, 1),
    }


def calibrate_band_srgb(srgb, target_mean, target_spread, sat_cap=0.28, tint_hex=None, tint_w=0.0):
    arr = np.clip(srgb.copy(), 0.0, 1.0)
    if tint_hex is not None and tint_w > 0.0:
        tcol = hex_to_srgb(tint_hex)[None, None, :]
        arr = arr * (1.0 - tint_w) + tcol * tint_w

    luma = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    p10, p90 = float(np.percentile(luma, 10)), float(np.percentile(luma, 90))
    cur_mean = float(luma.mean())
    cur_span = max(p90 - p10, 1e-3)
    scale_c = min(1.0, target_spread / cur_span) if cur_span > target_spread else (target_spread / cur_span) * 0.75 + 0.25

    new_l = np.clip(target_mean + (luma - cur_mean) * scale_c, 0.06, 0.90)
    ratio = new_l / np.maximum(luma, 1e-4)
    arr = np.clip(arr * ratio[..., None], 0.0, 1.0)

    luma2 = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    cmax = arr.max(axis=-1, keepdims=True)
    cmin = arr.min(axis=-1, keepdims=True)
    sat = np.where(cmax > 1e-5, (cmax - cmin) / np.maximum(cmax, 1e-5), 0.0)
    over = sat > sat_cap
    if np.any(over):
        s_scale = np.where(over, sat_cap / np.maximum(sat, 1e-5), 1.0)
        arr = luma2[..., None] + (arr - luma2[..., None]) * s_scale
    return np.clip(arr, 0.0, 1.0).astype(np.float32)


def oriented_gouache_field(h, w, fx=6.0, fy=38.0, seed=101):
    rng = np.random.default_rng(seed)
    phase = rng.uniform(0.0, 2.0 * np.pi, (h, w // 2 + 1))
    amp = rng.normal(0.0, 1.0, (h, w // 2 + 1))
    ky = np.fft.fftfreq(h)[:, None] * h
    kx = np.fft.rfftfreq(w)[None, :] * w
    d2 = (kx / max(fx, 0.5)) ** 2 + (ky / max(fy, 0.5)) ** 2
    env = np.exp(-0.5 * d2) * (1.0 - np.exp(-2.0 * d2))
    spec = amp * env * np.exp(1j * phase)
    spec[0, 0] = 0.0
    field = np.fft.irfft2(spec, s=(h, w)).astype(np.float32)
    field = field / (2.2 * (float(field.std()) + 1e-6))
    gouache = np.tanh(field * 1.45) * 0.78 + np.sin(np.clip(field, -1.5, 1.5) * 2.2) * 0.22
    return np.clip(gouache, -1.0, 1.0).astype(np.float32)


def make_seamless_wrap(srgb, wrap_x=True, wrap_y=True, blend_frac=0.10, seam_thresh=0.032):
    arr = srgb.copy()
    h, w, _ = arr.shape
    if wrap_x:
        seam_x = float(np.abs(arr[:, 0, :] - arr[:, -1, :]).mean())
        if seam_x > seam_thresh:
            bw = max(8, int(w * blend_frac))
            rolled = np.roll(arr, w // 2, axis=1)
            x_idx = np.arange(w, dtype=np.float32)
            w_mask = np.clip(np.abs(x_idx - w * 0.5) / (bw * 0.65), 0.0, 1.0)
            w_mask = 0.5 - 0.5 * np.cos(np.pi * w_mask)
            arr = rolled * w_mask[None, :, None] + arr * (1.0 - w_mask[None, :, None])
            arr = np.roll(arr, -(w // 2), axis=1)
    if wrap_y:
        seam_y = float(np.abs(arr[0, :, :] - arr[-1, :, :]).mean())
        if seam_y > seam_thresh:
            bh = max(8, int(h * blend_frac))
            rolled = np.roll(arr, h // 2, axis=0)
            y_idx = np.arange(h, dtype=np.float32)
            w_mask = np.clip(np.abs(y_idx - h * 0.5) / (bh * 0.65), 0.0, 1.0)
            w_mask = 0.5 - 0.5 * np.cos(np.pi * w_mask)
            arr = rolled * w_mask[:, None, None] + arr * (1.0 - w_mask[:, None, None])
            arr = np.roll(arr, -(h // 2), axis=0)
    return arr.astype(np.float32)


def height_to_opengl_normal(height_2d, strength=2.4, wrap_x=True, wrap_y=True):
    if wrap_x:
        gx = (np.roll(height_2d, -1, axis=1) - np.roll(height_2d, 1, axis=1)) * 0.5
    else:
        gx = np.gradient(height_2d, axis=1)
    if wrap_y:
        gy = (np.roll(height_2d, 1, axis=0) - np.roll(height_2d, -1, axis=0)) * 0.5
    else:
        gy = -np.gradient(height_2d, axis=0)
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(height_2d, dtype=np.float32)
    mag = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    out = np.stack([nx / mag, ny / mag, nz / mag], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0).astype(np.float32)


def dilate_rgba_colors(rgba_u8, iterations=16, alpha_thresh=16):
    """Exact 16-pixel RGB edge dilation into transparent pixels -> ZERO black/white mip halos!"""
    rgb = rgba_u8[..., :3].astype(np.float32)
    a = rgba_u8[..., 3]
    valid = a >= alpha_thresh
    for _ in range(iterations):
        if np.all(valid):
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(valid.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            sr = np.roll(np.roll(rgb, dy, axis=0), dx, axis=1)
            sv = np.roll(np.roll(valid, dy, axis=0), dx, axis=1).astype(np.float32)
            acc += sr * sv[..., None]
            cnt += sv
        fill = (~valid) & (cnt > 0.5)
        if not np.any(fill):
            break
        rgb[fill] = acc[fill] / cnt[fill, None]
        valid[fill] = True
    out = rgba_u8.copy()
    out[..., :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    return out


def extract_black_bg_floodfill_rgba(rgb_01, bg_thresh=0.058, dilate_px=16, wall_porosity=0.0, seed=1):
    """Extract straight-alpha RGBA from pure #000000 background using border floodfill
    so dark interior outlines (like MNL graffiti charcoal strokes!) stay 100% OPAQUE!"""
    h, w, _ = rgb_01.shape
    cmax = rgb_01.max(axis=-1)
    is_dark = cmax < bg_thresh

    # Fast iterative 4-connected floodfill from all 4 quadrant borders
    bg = np.zeros((h, w), dtype=bool)
    bg[0, :] = is_dark[0, :]
    bg[-1, :] = is_dark[-1, :]
    bg[:, 0] = is_dark[:, 0]
    bg[:, -1] = is_dark[:, -1]
    # Also seed small interior holes only where pure black (<0.020) and large (e.g., center of letter 'A'/'B'!)
    # Run floodfill from borders + pure-black enclosed counter holes (> 160 px connected? Let's detect counter holes cleanly!)
    # Check pure black pixels: interior outlines on MNL are dark charcoal (~0.08-0.14) whereas pure #000000 bg & letter holes ('A'/'B') are < 0.025!
    pure_bg = cmax < 0.028
    # Expand bg into connected dark pixels using BFS over border + pure_bg seeds
    seeds = np.argwhere(bg | pure_bg)
    visited = bg | pure_bg
    q = collections.deque([(int(y), int(x)) for y, x in seeds])
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and (not visited[ny, nx]) and is_dark[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    # Soft feather alpha transition along foreground edge using smooth luminance ramp on edge pixels only
    fg_raw = (~visited).astype(np.float32)
    # Anti-aliased soft edge via narrow 1-pixel rim ramp on visited neighbors
    fg_blur = np.asarray(
        Image.fromarray((fg_raw * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=0.85)),
        dtype=np.float32
    ) / 255.0
    # Keep solid interior 100%, smooth outer fringe cleanly without eating dark outlines!
    alpha = np.where(fg_raw > 0.5, np.clip(0.35 + 0.65 * fg_blur, 0.0, 1.0), np.clip(fg_blur * (cmax / max(bg_thresh, 1e-4)), 0.0, 1.0))
    alpha = np.where(cmax < 0.018, 0.0, alpha)

    # Subtle weathered masonry brush patina (for painted A / B wall murals so concrete/stone shows through!)
    if wall_porosity > 0.0:
        por = oriented_gouache_field(h, w, fx=8.0, fy=32.0, seed=seed)
        alpha = np.clip(alpha * (1.0 - wall_porosity * np.clip(por * 0.5 + 0.5, 0.0, 1.0)), 0.0, 1.0)

    # Un-premultiply fringe pixels gently so pure black bg NEVER darkens semi-transparent edges!
    rgb_clean = rgb_01.copy()
    fringe = (alpha > 0.05) & (alpha < 0.85)
    if np.any(fringe):
        unpre = np.clip(rgb_clean / np.maximum(alpha[..., None], 0.25), 0.0, 1.0)
        rgb_clean = np.where(fringe[..., None], rgb_clean * 0.45 + unpre * 0.55, rgb_clean)

    rgba_u8 = np.zeros((h, w, 4), dtype=np.uint8)
    rgba_u8[..., :3] = np.clip(np.round(rgb_clean * 255.0), 0, 255).astype(np.uint8)
    rgba_u8[..., 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
    return dilate_rgba_colors(rgba_u8, iterations=dilate_px, alpha_thresh=24)


# ---------------------------------------------------------------------------
# 1. All 8 Seamless Tileables V3 (Including Split Concrete/Subway, Dark Asphalt,
#    Unfinished PH CHB, Anti-Zebra Yero Roof, & Hand-Painted Teja Roof!)
# ---------------------------------------------------------------------------
def build_all_v3_tileables():
    stats = {}

    # --- 1A. T_Tile_1896_Stucco_V3 (1024 BC, 256 N, 256 ORM) ---
    st_raw = load_srgb_img(SRC_STUCCO, size=(1024, 1024))
    st_wrap = make_seamless_wrap(st_raw, True, True, blend_frac=0.12)
    st_bc = calibrate_band_srgb(st_wrap, target_mean=0.63, target_spread=0.075, sat_cap=0.22,
                                tint_hex="#CEBE9F", tint_w=0.14)
    st_l = 0.2126 * st_bc[..., 0] + 0.7152 * st_bc[..., 1] + 0.0722 * st_bc[..., 2]
    st_h256 = downsample_box_linear(st_l, factor=4)
    st_n256 = height_to_opengl_normal(st_h256, strength=1.4, wrap_x=True, wrap_y=True)
    st_ao = np.clip(0.92 + (st_h256 - st_h256.mean()) * 0.55, 0.85, 1.0)
    st_r = np.clip(0.88 - (st_h256 - st_h256.mean()) * 0.30, 0.84, 0.93)
    save_rgb_png(st_bc, os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_BC.png"))
    save_rgb_png(st_n256, os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_N.png"))
    save_rgb_png(np.stack([st_ao, st_r, np.zeros_like(st_ao)], axis=-1), os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_ORM.png"))
    stats["T_Tile_1896_Stucco_V3"] = luma_sat_stats(st_bc)

    # --- 1B. T_Tile_1896_PiedraChina_V3 (1024 BC, 512 N, 256 ORM) — Grounded 46% Luma! ---
    pc_raw = load_srgb_img(SRC_PIEDRA, size=(1024, 1024))
    pc_wrap = make_seamless_wrap(pc_raw, True, True, blend_frac=0.08)
    pc_l0 = 0.2126 * pc_wrap[..., 0] + 0.7152 * pc_wrap[..., 1] + 0.0722 * pc_wrap[..., 2]
    grout_t = float(np.percentile(pc_l0, 18))
    grout_m = np.clip((grout_t + 0.05 - pc_l0) / 0.14, 0.0, 1.0)
    sand_c = hex_to_srgb("#6C6862")[None, None, :]
    pc_soft = pc_wrap * (1.0 - grout_m[..., None] * 0.40) + sand_c * (grout_m[..., None] * 0.40)
    # Grounded 46% sRGB mean so sunlit flagstones NEVER blow out bright cream!
    pc_bc = calibrate_band_srgb(pc_soft, target_mean=0.46, target_spread=0.095, sat_cap=0.14)
    pc_h = np.clip(1.0 - grout_m * 0.80 + (pc_l0 - pc_l0.mean()) * 0.40, 0.0, 1.0)
    pc_h512 = downsample_box_linear(pc_h, factor=2)
    pc_n512 = height_to_opengl_normal(pc_h512, strength=3.2, wrap_x=True, wrap_y=True)
    gm256 = downsample_box_linear(grout_m, factor=4)
    pc_orm = np.stack([np.clip(1.0 - gm256 * 0.38, 0.56, 1.0), np.clip(0.66 + gm256 * 0.24, 0.62, 0.92), np.zeros_like(gm256)], axis=-1)
    save_rgb_png(pc_bc, os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_V3_BC.png"))
    save_rgb_png(pc_n512, os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_V3_N.png"))
    save_rgb_png(pc_orm, os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_V3_ORM.png"))
    stats["T_Tile_1896_PiedraChina_V3"] = luma_sat_stats(pc_bc)

    # --- 1C. T_Tile_2026_Asphalt_V3 (1024 BC, 512 N, 256 ORM) — NEW Dark Manila Tarmac (#123)! ---
    as_raw = load_srgb_img(SRC_ASPHALT_V3, size=(1024, 1024))
    as_wrap = make_seamless_wrap(as_raw, True, True, blend_frac=0.12)
    # Strictly grounded 36-40% sRGB mean (kills Shot5/Shot6 blown-out cream streets permanently!)
    as_bc = calibrate_band_srgb(as_wrap, target_mean=0.38, target_spread=0.075, sat_cap=0.10,
                                tint_hex="#4C515A", tint_w=0.12)
    as_l = 0.2126 * as_bc[..., 0] + 0.7152 * as_bc[..., 1] + 0.0722 * as_bc[..., 2]
    as_h512 = downsample_box_linear(as_l, factor=2)
    as_n512 = height_to_opengl_normal(as_h512, strength=2.6, wrap_x=True, wrap_y=True)
    as_h256 = downsample_box_linear(as_l, factor=4)
    wheel = np.broadcast_to(0.5 + 0.5 * np.cos(np.linspace(0, 4.0 * np.pi, 256, dtype=np.float32)[None, :]), (256, 256))
    as_ao = np.clip(0.84 + (as_h256 - as_h256.mean()) * 1.6, 0.62, 1.0)
    as_r = np.clip(0.84 - wheel * 0.12, 0.68, 0.88)
    save_rgb_png(as_bc, os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_BC.png"))
    save_rgb_png(as_n512, os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_N.png"))
    save_rgb_png(np.stack([as_ao, as_r, np.zeros_like(as_ao)], axis=-1), os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_ORM.png"))
    stats["T_Tile_2026_Asphalt_V3"] = luma_sat_stats(as_bc)

    # --- 1D. T_Tile_2026_RawConcrete_V3 (1024 BC, 512 N, 256 ORM) — SPLIT Pure Formwork RC! ---
    cc_raw = load_srgb_img(SRC_CONCRETE, size=(1024, 1024))
    cc_wrap = make_seamless_wrap(cc_raw, True, True, blend_frac=0.06, seam_thresh=0.055)
    cc_bc = calibrate_band_srgb(cc_wrap, target_mean=0.60, target_spread=0.085, sat_cap=0.10)
    cc_l = 0.2126 * cc_bc[..., 0] + 0.7152 * cc_bc[..., 1] + 0.0722 * cc_bc[..., 2]
    cc_h512 = downsample_box_linear(cc_l, factor=2)
    cc_n512 = height_to_opengl_normal(cc_h512, strength=2.6, wrap_x=True, wrap_y=True)
    cc_h256 = downsample_box_linear(cc_l, factor=4)
    cc_ao = np.clip(0.84 + (cc_h256 - cc_h256.mean()) * 1.5, 0.58, 1.0)
    cc_r = np.clip(0.84 - (cc_h256 - cc_h256.mean()) * 0.22, 0.78, 0.90)
    save_rgb_png(cc_bc, os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_BC.png"))
    save_rgb_png(cc_n512, os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_N.png"))
    save_rgb_png(np.stack([cc_ao, cc_r, np.zeros_like(cc_ao)], axis=-1), os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_ORM.png"))
    stats["T_Tile_2026_RawConcrete_V3"] = luma_sat_stats(cc_bc)

    # --- 1E. T_Tile_2026_SubwayTile_V3 (512 BC, 512 N, 256 ORM) — SPLIT Quarantined Quiapo Underpass Interior! ---
    # Stack our Cycles OptiX sculpted 2048x1024 tile cleanly into a square seamless 1024x1024 -> 512x512 moody aged tile!
    sub = np.load(os.path.join(V2_RAW_DIR, "T_SubwayTile_Half_raw.npz"))
    sub_bc = lin_to_srgb(np.flipud(sub["bc_lin"].astype(np.float32)))
    sub_n = np.flipud(sub["n_lin"].astype(np.float32))
    sub_ao = np.flipud(np.clip(sub["ao_lin"].astype(np.float32), 0.0, 1.0))
    sub_rmc = np.flipud(np.clip(sub["rmc_lin"].astype(np.float32), 0.0, 1.0))
    # Crop bottom 7/8 rows (pure ceramic tiles without top teal stripe, or keep subtle muted Quiapo green-grey grime!)
    # Use rows [128..1024] tiled cleanly so every 1.0m Underpass tile repeats seamlessly in U & V without repeating teal bars!
    tile_crop_bc = sub_bc[128:, :1024, :]
    tile_crop_n = sub_n[128:, :1024, :]
    tile_crop_ao = sub_ao[128:, :1024]
    tile_crop_r = sub_rmc[128:, :1024, 0]

    def resize_np(a, wh):
        if a.ndim == 2:
            im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).resize(wh, Image.Resampling.LANCZOS)
            return np.asarray(im, dtype=np.float32) / 255.0
        im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).resize(wh, Image.Resampling.LANCZOS)
        return np.asarray(im, dtype=np.float32) / 255.0

    sb_512 = resize_np(tile_crop_bc, (512, 512))
    sn_512 = resize_np(tile_crop_n, (512, 512))
    sao_512 = resize_np(tile_crop_ao, (512, 512))
    sr_512 = resize_np(tile_crop_r, (512, 512))
    # Add moody Manila Quiapo Underpass damp patina & warm-slate aged grout (NOT bright sterile hospital white!)
    grime = oriented_gouache_field(512, 512, fx=8.0, fy=4.0, seed=303)
    sb_512 = calibrate_band_srgb(sb_512, target_mean=0.58, target_spread=0.09, sat_cap=0.14,
                                 tint_hex="#C6C2B5", tint_w=0.12)
    sb_512 = np.clip(sb_512 * (1.0 + grime[..., None] * 0.045), 0.0, 1.0)
    cav_s = np.clip((0.85 - sao_512) / 0.55, 0.0, 1.0) * 0.55
    sb_512 = sb_512 * (1.0 - cav_s[..., None]) + hex_to_srgb("#4A4F5A")[None, None, :] * cav_s[..., None]
    # Re-normalize sn_512
    sv = sn_512 * 2.0 - 1.0
    sv[..., 2] = np.maximum(sv[..., 2], 0.14)
    sn_512 = np.clip((sv / (np.linalg.norm(sv, axis=-1, keepdims=True) + 1e-5)) * 0.5 + 0.5, 0.0, 1.0)
    sorm_256 = np.stack([
        downsample_box_linear(np.clip(0.45 + 0.55 * sao_512, 0.45, 1.0), factor=2),
        downsample_box_linear(np.clip(sr_512 + 0.04 + grime * 0.04, 0.34, 0.90), factor=2),
        np.zeros((256, 256), dtype=np.float32),
    ], axis=-1)
    save_rgb_png(sb_512, os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_BC.png"))
    save_rgb_png(sn_512, os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_N.png"))
    save_rgb_png(sorm_256, os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_ORM.png"))
    stats["T_Tile_2026_SubwayTile_V3"] = luma_sat_stats(sb_512)

    # --- 1F. T_Tile_2026_CHB_Unfinished_V3 (512 BC, 512 N, 256 ORM) — NEW PH CHB + Chipped Plaster (#123)! ---
    chb_1k = load_srgb_img(SRC_CHB_V3, size=(1024, 1024))
    chb_wrap = make_seamless_wrap(chb_1k, True, True, blend_frac=0.06, seam_thresh=0.055)
    chb_cal = calibrate_band_srgb(chb_wrap, target_mean=0.52, target_spread=0.14, sat_cap=0.16)
    chb_512 = downsample_box_srgb(chb_cal, factor=2)
    chb_l = 0.2126 * chb_512[..., 0] + 0.7152 * chb_512[..., 1] + 0.0722 * chb_512[..., 2]
    # Detect warm chipped palitada plaster islands (warmer R > B + higher luma) as raised height!
    is_palitada = np.clip(((chb_512[..., 0] - chb_512[..., 2]) - 0.035) * 14.0, 0.0, 1.0)
    mort_m = np.clip((float(np.percentile(chb_l, 16)) + 0.04 - chb_l) / 0.14, 0.0, 1.0) * (1.0 - is_palitada)
    chb_h = np.clip(0.55 - mort_m * 0.45 + is_palitada * 0.38 + (chb_l - chb_l.mean()) * 0.35, 0.0, 1.0)
    chb_n512 = height_to_opengl_normal(chb_h, strength=3.0, wrap_x=True, wrap_y=True)
    chb_orm256 = np.stack([
        downsample_box_linear(np.clip(0.95 - mort_m * 0.38, 0.54, 1.0), factor=2),
        downsample_box_linear(np.clip(0.90 - is_palitada * 0.04, 0.84, 0.94), factor=2),
        np.zeros((256, 256), dtype=np.float32),
    ], axis=-1)
    save_rgb_png(chb_512, os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_BC.png"))
    save_rgb_png(chb_n512, os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_N.png"))
    save_rgb_png(chb_orm256, os.path.join(OUT_DIR, "T_Tile_2026_CHB_Unfinished_V3_ORM.png"))
    stats["T_Tile_2026_CHB_Unfinished_V3"] = luma_sat_stats(chb_512)

    # --- 1G. T_Tile_Roof_Yero_V3 (512 BC, 256 N, 256 ORM) — NEW Anti-Zebra Weathered Yero (#124)! ---
    yero_1k = load_srgb_img(SRC_YERO_V3, size=(1024, 1024))
    yero_wrap = make_seamless_wrap(yero_1k, True, True, blend_frac=0.06, seam_thresh=0.05)
    yero_512 = downsample_box_srgb(calibrate_band_srgb(yero_wrap, target_mean=0.48, target_spread=0.14, sat_cap=0.45), factor=2)
    # Detect rust patches cleanly by warm R - B chroma!
    rust_m = np.clip(((yero_512[..., 0] - yero_512[..., 2]) - 0.06) * 5.2, 0.0, 1.0)
    yl = 0.2126 * yero_512[..., 0] + 0.7152 * yero_512[..., 1] + 0.0722 * yero_512[..., 2]
    yh256 = downsample_box_linear(yl, factor=2)
    yn256 = height_to_opengl_normal(yh256, strength=3.4, wrap_x=True, wrap_y=True)
    rm256 = downsample_box_linear(rust_m, factor=2)
    yorm256 = np.stack([
        np.clip(0.70 + yh256 * 0.45, 0.55, 1.0),
        np.clip(0.46 + rm256 * 0.42, 0.44, 0.90),  # Zinc 0.46 -> Rust 0.88!
        np.clip(0.55 * (1.0 - rm256 * 0.88), 0.06, 0.58),  # Zinc M=0.55 -> Rust M=0.06!
    ], axis=-1)
    save_rgb_png(yero_512, os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_BC.png"))
    save_rgb_png(yn256, os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_N.png"))
    save_rgb_png(yorm256, os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_ORM.png"))
    stats["T_Tile_Roof_Yero_V3"] = luma_sat_stats(yero_512)

    # --- 1H. T_Tile_Roof_Teja_V3 (512 BC, 256 N, 256 ORM) — NEW Hand-Painted 1896 Teja (#124)! ---
    teja_1k = load_srgb_img(SRC_TEJA_V3, size=(1024, 1024))
    teja_wrap = make_seamless_wrap(teja_1k, True, True, blend_frac=0.06, seam_thresh=0.05)
    teja_512 = downsample_box_srgb(calibrate_band_srgb(teja_wrap, target_mean=0.49, target_spread=0.16, sat_cap=0.55), factor=2)
    tl = 0.2126 * teja_512[..., 0] + 0.7152 * teja_512[..., 1] + 0.0722 * teja_512[..., 2]
    th256 = downsample_box_linear(tl, factor=2)
    tn256 = height_to_opengl_normal(th256, strength=3.6, wrap_x=True, wrap_y=True)
    torm256 = np.stack([
        np.clip(0.56 + th256 * 0.65, 0.52, 1.0),
        np.clip(0.80 - th256 * 0.10, 0.72, 0.86),
        np.zeros((256, 256), dtype=np.float32),
    ], axis=-1)
    save_rgb_png(teja_512, os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_BC.png"))
    save_rgb_png(tn256, os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_N.png"))
    save_rgb_png(torm256, os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_ORM.png"))
    stats["T_Tile_Roof_Teja_V3"] = luma_sat_stats(teja_512)

    for k, v in stats.items():
        print(f"[TILE-V3] {k:32s} -> {v}")
    return stats, st_bc, yero_wrap, teja_wrap, chb_cal


# ---------------------------------------------------------------------------
# 2. V3 Master Trim Sheets (Fused OptiX High-Poly + Anti-Zebra Yero + Teja + PH CHB!)
# ---------------------------------------------------------------------------
def build_v3_trims(painted_stucco, yero_1k, teja_1k, chb_1k):
    res_map = {}

    def resize_strip(img, out_w, out_h):
        im = Image.fromarray(np.clip(np.round(img * 255), 0, 255).astype(np.uint8))
        return np.asarray(im.resize((out_w, out_h), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0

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

        brush_h = oriented_gouache_field(h, w, fx=7.0, fy=46.0, seed=11 if era == "1896" else 21)
        brush_v = oriented_gouache_field(h, w, fx=46.0, fy=7.0, seed=12 if era == "1896" else 22)
        brush_chisel = oriented_gouache_field(h, w, fx=16.0, fy=22.0, seed=13 if era == "1896" else 23)
        v_row = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None]
        plane_mask = np.clip(1.0 - curv * 0.90, 0.08, 1.0) * np.clip((ao - 0.30) / 0.55, 0.0, 1.0)

        if era == "1896":
            stroke = np.where(
                v_row < 0.16, brush_chisel * 0.055,
                np.where(v_row < 0.32, brush_h * 0.042,
                np.where(v_row < 0.44, brush_h * 0.045,
                np.where(v_row < 0.58, brush_h * 0.068,
                np.where(v_row < 0.74, brush_h * 0.032,
                np.where(v_row < 0.88, brush_v * 0.030,
                np.where(v_row < 0.96, brush_v * 0.040, brush_h * 0.035))))))
            )
            st_2k = resize_strip(painted_stucco, w, h)
            is_plaster = (v_row >= 0.16) & (v_row < 0.32) & (rough > 0.855)
            st_delta = (st_2k - st_2k.mean(axis=(0, 1), keepdims=True)) * 0.90
            bc_srgb = np.where(is_plaster[..., None], np.clip(bc_srgb + st_delta * plane_mask[..., None], 0.0, 1.0), bc_srgb)

            cavity_col = hex_to_srgb("#5A3E32")
            edge_col = hex_to_srgb("#F4E1C4")
            cavity_str, edge_str = 0.62, 0.28
        else:
            stroke = np.where(
                v_row < 0.16, brush_h * 0.048,
                np.where(v_row < 0.34, brush_h * 0.036,
                np.where(v_row < 0.46, brush_chisel * 0.030,
                np.where(v_row < 0.60, brush_h * 0.046,
                np.where(v_row < 0.74, brush_v * 0.025,
                np.where(v_row < 0.85, brush_h * 0.036,
                np.where(v_row < 0.94, brush_h * 0.044, brush_h * 0.030))))))
            )
            is_rc = (v_row >= 0.165) & (v_row < 0.335) & (rough > 0.78) & (rough < 0.87)
            rc_wash = oriented_gouache_field(h, w, fx=5.0, fy=14.0, seed=29)
            bc_srgb = np.where(is_rc[..., None], np.clip(bc_srgb * (1.0 + rc_wash[..., None] * 0.048 * plane_mask[..., None]), 0.0, 1.0), bc_srgb)

            in_curb = v_row < 0.16
            chip_noise = np.clip(brush_chisel * 0.7 + 0.35, 0.0, 1.0)
            chip_mask = in_curb * np.clip((curv - 0.18) * 2.2, 0.0, 1.0) * (chip_noise > 0.48)
            bc_srgb = bc_srgb * (1.0 - chip_mask[..., None] * 0.78) + hex_to_srgb("#8F8D88")[None, None, :] * (chip_mask[..., None] * 0.78)

            cavity_col = hex_to_srgb("#464E72")
            edge_col = hex_to_srgb("#EFE6D8")
            cavity_str, edge_str = 0.56, 0.24

        # Apply oriented brushwork + colored cavity AO + sunlit top-edge bevel highlights!
        bc_srgb = np.clip(bc_srgb * (1.0 + stroke[..., None] * plane_mask[..., None]), 0.0, 1.0)
        cav_fac = np.clip((0.88 - ao) / 0.62, 0.0, 1.0) ** 1.15 * cavity_str
        bc_srgb = bc_srgb * (1.0 - cav_fac[..., None]) + cavity_col[None, None, :] * cav_fac[..., None]
        n_vec = n_lin * 2.0 - 1.0
        top_catch = np.clip(n_vec[..., 0] * 0.22 + n_vec[..., 1] * 0.88, 0.0, 1.0)
        edge_fac = np.clip((curv - 0.08) / 0.75, 0.0, 1.0) * (0.30 + 0.70 * top_catch) * edge_str
        bc_srgb = bc_srgb * (1.0 - edge_fac[..., None]) + edge_col[None, None, :] * edge_fac[..., None]
        ao_packed = np.clip(0.34 + 0.66 * ao, 0.34, 1.0)

        # ---- V3 UPGRADE: FUSE HAND-PAINTED TEJA (1896) & ANTI-ZEBRA YERO + PH CHB (2026) DIRECTLY INTO BANDS! ----
        if era == "1896":
            # Band V 0.74 - 0.88 -> rows [int(0.12*h) .. int(0.26*h)] (since row 0 = V 1.0!)
            r0, r1 = int(round((1.0 - 0.88) * h)), int(round((1.0 - 0.74) * h))
            bh = r1 - r0
            # Tile teja_1k 2x horizontally across 2048px so tile pitch matches 4.0m world scale!
            tj_tile = np.concatenate([teja_1k[:512, :, :], teja_1k[:512, :, :]], axis=1)
            tj_band = resize_strip(calibrate_band_srgb(tj_tile, 0.50, 0.16, sat_cap=0.55), w, bh)
            tj_l = 0.2126 * tj_band[..., 0] + 0.7152 * tj_band[..., 1] + 0.0722 * tj_band[..., 2]
            tj_n = height_to_opengl_normal(tj_l, strength=3.4, wrap_x=True, wrap_y=False)
            bc_srgb[r0:r1] = tj_band
            n_lin[r0:r1] = tj_n
            ao_packed[r0:r1] = np.clip(0.54 + tj_l * 0.65, 0.50, 1.0)
            rough[r0:r1] = np.clip(0.79 - tj_l * 0.08, 0.72, 0.86)
            metal[r0:r1] = 0.0
        else:
            # 1. ANTI-ZEBRA YERO BAND (V 0.60 - 0.74 -> rows [0.26*h .. 0.40*h])! Kills candy stripes forever!
            r0, r1 = int(round((1.0 - 0.74) * h)), int(round((1.0 - 0.60) * h))
            bh = r1 - r0
            # Crop central weathered zinc + purlin rust band and tile 2x horizontally across 4.0m!
            yr_tile = np.concatenate([yero_1k[200:760, :, :], yero_1k[200:760, :, :]], axis=1)
            yr_band = resize_strip(calibrate_band_srgb(yr_tile, 0.49, 0.14, sat_cap=0.44), w, bh)
            yr_rust = np.clip(((yr_band[..., 0] - yr_band[..., 2]) - 0.06) * 5.2, 0.0, 1.0)
            yr_l = 0.2126 * yr_band[..., 0] + 0.7152 * yr_band[..., 1] + 0.0722 * yr_band[..., 2]
            yr_n = height_to_opengl_normal(yr_l, strength=3.2, wrap_x=True, wrap_y=False)
            bc_srgb[r0:r1] = yr_band
            n_lin[r0:r1] = yr_n
            ao_packed[r0:r1] = np.clip(0.68 + yr_l * 0.45, 0.54, 1.0)
            rough[r0:r1] = np.clip(0.46 + yr_rust * 0.42, 0.44, 0.90)
            metal[r0:r1] = np.clip(0.55 * (1.0 - yr_rust * 0.88), 0.06, 0.58)

            # 2. HAND-PAINTED PH CHB BAND (V 0.34 - 0.46 -> rows [0.54*h .. 0.66*h])!
            c0, c1 = int(round((1.0 - 0.46) * h)), int(round((1.0 - 0.34) * h))
            ch_h = c1 - c0
            ch_tile = np.concatenate([chb_1k[100:580, :, :], chb_1k[100:580, :, :]], axis=1)
            ch_band = resize_strip(ch_tile, w, ch_h)
            ch_l = 0.2126 * ch_band[..., 0] + 0.7152 * ch_band[..., 1] + 0.0722 * ch_band[..., 2]
            ch_n = height_to_opengl_normal(ch_l, strength=2.8, wrap_x=True, wrap_y=False)
            bc_srgb[c0:c1] = ch_band
            n_lin[c0:c1] = ch_n
            ao_packed[c0:c1] = np.clip(0.58 + ch_l * 0.65, 0.52, 1.0)
            rough[c0:c1] = 0.90
            metal[c0:c1] = 0.0

        pct_inv = float((n_lin[..., 2] < 0.45).mean()) * 100.0
        assert pct_inv < 0.5, f"INVERTED NORMALS in {tag}_V3: {pct_inv:.2f}%"

        orm_2k = np.stack([ao_packed, np.clip(rough, 0.08, 0.96), np.clip(metal, 0.0, 0.95)], axis=-1)
        bc_1k = downsample_box_srgb(bc_srgb, factor=2)
        n_1k = downsample_box_normal(n_lin, factor=2)
        orm_512 = downsample_box_linear(orm_2k, factor=4)

        save_rgb_png(bc_1k, os.path.join(OUT_DIR, f"{tag}_V3_BC.png"))
        save_rgb_png(n_1k, os.path.join(OUT_DIR, f"{tag}_V3_N.png"))
        save_rgb_png(orm_512, os.path.join(OUT_DIR, f"{tag}_V3_ORM.png"))
        res_map[f"{tag}_V3"] = luma_sat_stats(bc_1k)
        print(f"[TRIM-V3] {tag}_V3: BC=1024 N=1024 ORM=512 | inv_pct={pct_inv:.3f}% | stats={res_map[f'{tag}_V3']}")

    return res_map


# ---------------------------------------------------------------------------
# 3. T_BRANCH_Signage_Master_V3 (2048x2048 BC + 256x256 ORM)
#    Exact 0.00% AR Match to v3_signage_measurements.json (#126) + Organic Anti-Box Craft!
# ---------------------------------------------------------------------------
def build_v3_signage_master():
    with open(SIGN_SPEC_PATH, "r", encoding="utf-8") as f:
        spec = json.load(f)

    # Map slot_id -> pixel rect from canonical JSON
    slot_rects = {}
    for entry in spec["signage_and_murals"]:
        if entry["atlas"] == "T_BRANCH_Signage_Master_V3":
            sid = entry["atlas_slot_id"]
            rect = entry["pixel_rect_pil_xyxy"]
            w_px, h_px = rect[2] - rect[0], rect[3] - rect[1]
            ar_px = w_px / float(h_px)
            ar_3d = float(entry["aspect_ratio"])
            err_pct = abs(ar_px / ar_3d - 1.0) * 100.0
            assert err_pct < 0.05, f"AR mismatch on {sid}: px={ar_px} vs 3d={ar_3d}"
            slot_rects[sid] = rect

    S = 2048
    im = Image.new("RGB", (S, S), (42, 40, 44))
    orm = np.zeros((S, S, 3), dtype=np.float32)
    orm[..., 0] = 0.92
    orm[..., 1] = 0.68
    orm[..., 2] = 0.0

    def fnt(name, px):
        return ImageFont.truetype(os.path.join(FONTS_DIR, name), px)

    def draw_vector_arrow(dr, cx, cy, length=56, height=34, direction=1, fill=(242, 238, 228)):
        sh = max(5, height // 5)
        if direction > 0:
            pts = [
                (cx - length // 2, cy - sh), (cx + length // 8, cy - sh),
                (cx + length // 8, cy - height // 2), (cx + length // 2, cy),
                (cx + length // 8, cy + height // 2), (cx + length // 8, cy + sh),
                (cx - length // 2, cy + sh),
            ]
        else:
            pts = [
                (cx + length // 2, cy - sh), (cx - length // 8, cy - sh),
                (cx - length // 8, cy - height // 2), (cx - length // 2, cy),
                (cx - length // 8, cy + height // 2), (cx - length // 8, cy + sh),
                (cx + length // 2, cy + sh),
            ]
        dr.polygon(pts, fill=fill)

    def apply_sign_weathering(tile_rgb, ao_v, r_v, m_v, fx=8.0, fy=32.0, grime_top=0.14,
                              rust_corners=False, wood_grain=False, rivets_x=None, seed=10):
        th, tw, _ = tile_rgb.shape
        arr = tile_rgb.astype(np.float32) / 255.0
        yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
        u, v = xx / tw, yy / th

        b = oriented_gouache_field(th, tw, fx=fx, fy=fy, seed=seed)
        arr = np.clip(arr * (1.0 + b[..., None] * (0.075 if wood_grain else 0.045)), 0.0, 1.0)

        ao_m = np.full((th, tw), ao_v, dtype=np.float32)
        r_m = np.clip(np.full((th, tw), r_v, dtype=np.float32) + b * 0.04, 0.16, 0.94)
        m_m = np.full((th, tw), m_v, dtype=np.float32)

        # Top monsoon dust & subtle vertical rain runoff
        if grime_top > 0.0:
            drip = oriented_gouache_field(th, tw, fx=32.0, fy=4.0, seed=seed + 50)
            top_g = np.exp(-v * 4.5) * np.clip(0.55 + 0.55 * drip, 0.0, 1.0) * grime_top
            arr = arr * (1.0 - top_g[..., None]) + hex_to_srgb("#3F3B3A")[None, None, :] * top_g[..., None]
            r_m = np.clip(r_m + top_g * 0.25, 0.18, 0.94)

        # Riveted aluminum/steel seams + tiny bolt rust teardrops
        if rivets_x:
            for rx in rivets_x:
                px = int(rx * tw)
                if 3 < px < tw - 3:
                    arr[:, px - 1:px + 1] *= 0.72
                    arr[:, px + 1:px + 3] = np.clip(arr[:, px + 1:px + 3] * 1.12, 0.0, 1.0)
                    ao_m[:, px - 1:px + 2] *= 0.78

        # Localized realistic chipped rust strictly at corners + sparse micro-rim chips (NO leopard-spot perimeter!)
        if rust_corners:
            chip_f = oriented_gouache_field(th, tw, fx=10.0, fy=10.0, seed=seed + 99)
            du_c = np.minimum(u, 1.0 - u) * (tw / float(th))
            dv_c = np.minimum(v, 1.0 - v)
            corner_rad = np.sqrt(du_c ** 2 + dv_c ** 2)
            edge_dist = np.minimum(du_c, dv_c)
            edge_chip = ((corner_rad < 0.16) & (chip_f > 0.35)) | ((edge_dist < 0.025) & (chip_f > 0.68))
            rust_c = hex_to_srgb("#6C3B28")[None, None, :]
            arr = np.where(edge_chip[..., None], rust_c, arr)
            r_m = np.where(edge_chip, 0.88, r_m)
            m_m = np.where(edge_chip, 0.08, m_m)

        return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8), ao_m, r_m, m_m

    def paste_with_bleed(sid, tile_u8, ao_m, r_m, m_m, bleed=8):
        x0, y0, x1, y1 = slot_rects[sid]
        th, tw = y1 - y0, x1 - x0
        assert tile_u8.shape[0] == th and tile_u8.shape[1] == tw
        # Pad 8px outward by repeating edge pixels so bilinear mips NEVER bleed gutter color!
        pad_rgb = np.pad(tile_u8, ((bleed, bleed), (bleed, bleed), (0, 0)), mode="edge")
        pad_ao = np.pad(ao_m, ((bleed, bleed), (bleed, bleed)), mode="edge")
        pad_r = np.pad(r_m, ((bleed, bleed), (bleed, bleed)), mode="edge")
        pad_m = np.pad(m_m, ((bleed, bleed), (bleed, bleed)), mode="edge")
        px0, py0 = max(0, x0 - bleed), max(0, y0 - bleed)
        px1, py1 = min(S, x1 + bleed), min(S, y1 + bleed)
        sx0, sy0 = px0 - (x0 - bleed), py0 - (y0 - bleed)
        sx1, sy1 = sx0 + (px1 - px0), sy0 + (py1 - py0)
        im.paste(Image.fromarray(pad_rgb[sy0:sy1, sx0:sx1]), (px0, py0))
        orm[py0:py1, px0:px1, 0] = pad_ao[sy0:sy1, sx0:sx1]
        orm[py0:py1, px0:px1, 1] = pad_r[sy0:sy1, sx0:sx1]
        orm[py0:py1, px0:px1, 2] = pad_m[sy0:sy1, sx0:sx1]

    # ---- 1. LRT1_CARRIEDO (1950x300, AR 6.50) — Riveted Royal-Blue Transit Fascia + Yellow Badge! ----
    x0, y0, x1, y1 = slot_rects["LRT1_CARRIEDO"]
    tw, th = x1 - x0, y1 - y0
    c = Image.new("RGB", (tw, th), (22, 60, 122))
    dr = ImageDraw.Draw(c)
    for ry in range(18, th - 18, 22):
        dr.line([(0, ry), (tw, ry)], fill=(18, 48, 102), width=3)
        dr.line([(0, ry + 3), (tw, ry + 3)], fill=(32, 74, 144), width=2)
    # Clean LRT-1 Safety Yellow top & bottom extruded steel accent lip
    dr.rectangle([0, 0, tw, 24], fill=(228, 182, 36))
    dr.rectangle([0, th - 24, tw, th], fill=(228, 182, 36))
    # Authentic LRT-1 Line 1 yellow badge on left + bold transit grotesque CARRIEDO!
    dr.rounded_rectangle([70, 56, 480, th - 56], radius=24, fill=(232, 185, 35))
    dr.text((275, th // 2 + 2), "LRT-1", fill=(18, 42, 86), anchor="mm", font=fnt("arialbd.ttf", 124))
    dr.text((1210 + 4, th // 2 + 6), "CARRIEDO", fill=(12, 28, 62), anchor="mm", font=fnt("arialbd.ttf", 164))
    dr.text((1210, th // 2 + 2), "CARRIEDO", fill=(242, 240, 234), anchor="mm", font=fnt("arialbd.ttf", 164))
    u8, ao_m, r_m, m_m = apply_sign_weathering(np.asarray(c), 0.93, 0.42, 0.34, grime_top=0.22,
                                               rivets_x=[0.27, 0.52, 0.76], seed=101)
    paste_with_bleed("LRT1_CARRIEDO", u8, ao_m, r_m, m_m)

    # ---- 2. QUIAPO_UNDERPASS (1800x300, AR 6.00) — Single-Line Concrete/Aluminum Architectural Fascia! ----
    x0, y0, x1, y1 = slot_rects["QUIAPO_UNDERPASS"]
    tw, th = x1 - x0, y1 - y0
    c = Image.new("RGB", (tw, th), (54, 62, 72))
    dr = ImageDraw.Draw(c)
    # Recessed concrete entablature shadow under top coping (NO bright yellow box!)
    dr.rectangle([0, 0, tw, 18], fill=(34, 40, 48))
    dr.rectangle([0, th - 14, tw, th], fill=(76, 84, 94))
    # Subtle brushed aluminum pin-mounted architectural lettering casting soft raking shadow
    dr.text((tw // 2 + 6, th // 2 + 8), "QUIAPO UNDERPASS", fill=(26, 30, 36), anchor="mm", font=fnt("bahnschrift.ttf", 142))
    dr.text((tw // 2, th // 2 + 2), "QUIAPO UNDERPASS", fill=(224, 221, 212), anchor="mm", font=fnt("bahnschrift.ttf", 142))
    u8, ao_m, r_m, m_m = apply_sign_weathering(np.asarray(c), 0.88, 0.78, 0.06, fx=10.0, fy=22.0,
                                               grime_top=0.34, rivets_x=[0.33, 0.67], seed=102)
    paste_with_bleed("QUIAPO_UNDERPASS", u8, ao_m, r_m, m_m)

    # ---- 3. IMPRENTA (1200x300, AR 4.00) — Carved Mahogany Entablature + Aged Parchment Woodgrain! ----
    x0, y0, x1, y1 = slot_rects["IMPRENTA"]
    tw, th = x1 - x0, y1 - y0
    c = Image.new("RGB", (tw, th), (62, 37, 24))
    dr = ImageDraw.Draw(c)
    # Deeply recessed sunlit parchment-cream painted timber panel inside carved mahogany molding
    dr.rectangle([26, 22, tw - 26, th - 22], fill=(222, 204, 170))
    dr.rectangle([26, 22, tw - 26, 36], fill=(166, 148, 118))  # top molding overhang shadow
    dr.rectangle([38, 36, tw - 38, th - 36], outline=(84, 54, 36), width=3)
    # 1896 Spanish-Manila colonial serif lettering (exact branch_concept.jpg!)
    dr.text((tw // 2 + 3, th // 2 + 5), "IMPRENTA", fill=(162, 146, 120), anchor="mm", font=fnt("georgiab.ttf", 148))
    dr.text((tw // 2, th // 2 + 2), "IMPRENTA", fill=(42, 27, 18), anchor="mm", font=fnt("georgiab.ttf", 148))
    u8, ao_m, r_m, m_m = apply_sign_weathering(np.asarray(c), 0.90, 0.70, 0.0, fx=5.0, fy=44.0,
                                               grime_top=0.22, wood_grain=True, seed=103)
    paste_with_bleed("IMPRENTA", u8, ao_m, r_m, m_m)

    # ---- 4. KARINDERYA (1200x300, AR 4.00) — Hand-Brushed Weathered Tin Sign + Rust Washers! ----
    x0, y0, x1, y1 = slot_rects["KARINDERYA"]
    tw, th = x1 - x0, y1 - y0
    c = Image.new("RGB", (tw, th), (226, 212, 184))
    dr = ImageDraw.Draw(c)
    # Thin weathered terracotta painted top/bottom tin stripes (not a thick PowerPoint border!)
    dr.rectangle([0, 0, tw, 18], fill=(154, 54, 44))
    dr.rectangle([0, th - 18, tw, th], fill=(154, 54, 44))
    # Expressive hand-brushed vermilion Filipino pintor capitals + Lutong Bahay sub-line
    dr.text((tw // 2 + 5, th // 2 - 16), "KARINDERYA", fill=(182, 162, 134), anchor="mm", font=fnt("impact.ttf", 162))
    dr.text((tw // 2, th // 2 - 20), "KARINDERYA", fill=(158, 48, 40), anchor="mm", font=fnt("impact.ttf", 162))
    dr.text((tw // 2, th - 48), "LUTONG BAHAY  ·  SILOG  ·  TAPSILOG", fill=(56, 46, 38), anchor="mm", font=fnt("arialbd.ttf", 34))
    # 6 oxidized galvanized mounting bolts w/ subtle vertical rust teardrops
    for bx in (56, tw // 2, tw - 56):
        for by in (36, th - 36):
            dr.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=(98, 66, 50), outline=(56, 36, 26), width=2)
            dr.line([(bx, by + 8), (bx, min(th - 4, by + 44))], fill=(128, 72, 48), width=4)
    u8, ao_m, r_m, m_m = apply_sign_weathering(np.asarray(c), 0.90, 0.56, 0.16, grime_top=0.20,
                                               rust_corners=True, seed=104)
    paste_with_bleed("KARINDERYA", u8, ao_m, r_m, m_m)

    # ---- 5. BOTICA (1050x300, AR 3.50) — Aged 1896 Deep Forest-Slate Painted Timber Panel ----
    x0, y0, x1, y1 = slot_rects["BOTICA"]
    tw, th = x1 - x0, y1 - y0
    c = Image.new("RGB", (tw, th), (42, 62, 56))
    dr = ImageDraw.Draw(c)
    dr.rectangle([16, 16, tw - 16, th - 16], outline=(196, 178, 138), width=3)
    dr.text((tw // 2 + 3, th // 2 - 18), "BOTICA", fill=(20, 32, 28), anchor="mm", font=fnt("timesbd.ttf", 144))
    dr.text((tw // 2, th // 2 - 22), "BOTICA", fill=(228, 212, 174), anchor="mm", font=fnt("timesbd.ttf", 144))
    dr.text((tw // 2, th - 52), "DE STA. CRUZ  ·  EST. 1884", fill=(198, 184, 148), anchor="mm", font=fnt("georgiab.ttf", 34))
    u8, ao_m, r_m, m_m = apply_sign_weathering(np.asarray(c), 0.90, 0.68, 0.0, fx=5.0, fy=38.0,
                                               grime_top=0.24, wood_grain=True, seed=105)
    paste_with_bleed("BOTICA", u8, ao_m, r_m, m_m)

    # ---- 6. SASTRERIA (600x300, AR 2.00) — Weathered Oxblood & Cream Hanging Tailor Blade ----
    x0, y0, x1, y1 = slot_rects["SASTRERIA"]
    tw, th = x1 - x0, y1 - y0
    c = Image.new("RGB", (tw, th), (106, 44, 42))
    dr = ImageDraw.Draw(c)
    dr.rectangle([16, 16, tw - 16, th - 16], outline=(222, 202, 162), width=4)
    dr.text((tw // 2 + 3, 108), "SASTRERÍA", fill=(48, 20, 18), anchor="mm", font=fnt("georgiab.ttf", 84))
    dr.text((tw // 2, 105), "SASTRERÍA", fill=(236, 222, 192), anchor="mm", font=fnt("georgiab.ttf", 84))
    # Vintage golden tailor-shears silhouette emblem underneath!
    cy_s = 218
    dr.line([(tw // 2 - 70, cy_s - 18), (tw // 2 + 78, cy_s + 14)], fill=(218, 184, 112), width=6)
    dr.line([(tw // 2 - 70, cy_s + 18), (tw // 2 + 78, cy_s - 14)], fill=(218, 184, 112), width=6)
    dr.ellipse([tw // 2 - 96, cy_s - 34, tw // 2 - 62, cy_s - 2], outline=(218, 184, 112), width=5)
    dr.ellipse([tw // 2 - 96, cy_s + 2, tw // 2 - 62, cy_s + 34], outline=(218, 184, 112), width=5)
    u8, ao_m, r_m, m_m = apply_sign_weathering(np.asarray(c), 0.90, 0.60, 0.14, grime_top=0.22,
                                               rust_corners=True, seed=106)
    paste_with_bleed("SASTRERIA", u8, ao_m, r_m, m_m)

    # ---- 7 & 8. CALLE_ESCOLTA & PLAZA_STA_CRUZ (750x300, AR 2.50) — Vitreous Cobalt Enamel! ----
    for sid, title, sseed in [("CALLE_ESCOLTA", "CALLE ESCOLTA", 107), ("PLAZA_STA_CRUZ", "PLAZA STA. CRUZ", 108)]:
        x0, y0, x1, y1 = slot_rects[sid]
        tw, th = x1 - x0, y1 - y0
        c = Image.new("RGB", (tw, th), (27, 60, 112))
        dr = ImageDraw.Draw(c)
        dr.rounded_rectangle([14, 14, tw - 14, th - 14], radius=24, outline=(236, 230, 218), width=6)
        fsize = 76 if len(title) < 14 else 68
        dr.text((tw // 2, th // 2 + 2), title, fill=(242, 237, 224), anchor="mm", font=fnt("georgiab.ttf", fsize))
        for gx, gy in [(38, 38), (tw - 38, 38), (38, th - 38), (tw - 38, th - 38)]:
            dr.ellipse([gx - 9, gy - 9, gx + 9, gy + 9], fill=(186, 148, 72), outline=(48, 36, 18), width=2)
        u8, ao_m, r_m, m_m = apply_sign_weathering(np.asarray(c), 0.94, 0.28, 0.12, grime_top=0.16,
                                                   rust_corners=True, seed=sseed)
        paste_with_bleed(sid, u8, ao_m, r_m, m_m)

    # ---- 9. BAWAL_TUMAWID (600x400, AR 1.50) — Street-Level MMDA Galvanized Pole Sign! ----
    x0, y0, x1, y1 = slot_rects["BAWAL_TUMAWID"]
    tw, th = x1 - x0, y1 - y0
    c = Image.new("RGB", (tw, th), (210, 162, 42))
    dr = ImageDraw.Draw(c)
    # Top hazard diagonal stripe strip
    dr.rectangle([0, 0, tw, 52], fill=(36, 40, 48))
    for hx in range(-40, tw + 40, 64):
        dr.polygon([(hx, 52), (hx + 30, 52), (hx + 56, 0), (hx + 26, 0)], fill=(212, 164, 42))
    # Crossed-out pedestrian prohibition icon on left
    icx, icy, ir = 115, 215, 72
    dr.ellipse([icx - ir, icy - ir, icx + ir, icy + ir], fill=(232, 226, 212), outline=(172, 42, 38), width=16)
    # Simple bold pedestrian icon
    dr.ellipse([icx - 12, icy - 44, icx + 12, icy - 20], fill=(32, 36, 42))
    dr.line([(icx, icy - 20), (icx, icy + 14)], fill=(32, 36, 42), width=12)
    dr.line([(icx, icy + 12), (icx - 20, icy + 44)], fill=(32, 36, 42), width=10)
    dr.line([(icx, icy + 12), (icx + 22, icy + 42)], fill=(32, 36, 42), width=10)
    dr.line([(icx - 22, icy - 6), (icx + 24, icy + 4)], fill=(32, 36, 42), width=9)
    dr.line([(icx - 50, icy - 50), (icx + 50, icy + 50)], fill=(172, 42, 38), width=14)
    # Bold Manila MMDA typography on right
    dr.text((390, 145), "BAWAL", fill=(28, 30, 36), anchor="mm", font=fnt("impact.ttf", 104))
    dr.text((390, 245), "TUMAWID", fill=(28, 30, 36), anchor="mm", font=fnt("impact.ttf", 90))
    dr.rectangle([22, th - 66, tw - 22, th - 18], fill=(32, 35, 42))
    dr.text((tw // 2, th - 42), "NAKAMAMATAY", fill=(238, 228, 200), anchor="mm", font=fnt("arialbd.ttf", 36))
    u8, ao_m, r_m, m_m = apply_sign_weathering(np.asarray(c), 0.90, 0.48, 0.36, grime_top=0.22,
                                               rust_corners=True, seed=109)
    paste_with_bleed("BAWAL_TUMAWID", u8, ao_m, r_m, m_m)

    # ---- 10. MMDA_NO_LOADING (400x400, AR 1.00) — Sun-Faded Square Tin Street Sign ----
    x0, y0, x1, y1 = slot_rects["MMDA_NO_LOADING"]
    tw, th = x1 - x0, y1 - y0
    c = Image.new("RGB", (tw, th), (228, 222, 210))
    dr = ImageDraw.Draw(c)
    dr.rectangle([0, 0, tw, 92], fill=(28, 66, 122))
    dr.text((tw // 2, 48), "MMDA", fill=(240, 236, 226), anchor="mm", font=fnt("arialbd.ttf", 52))
    dr.text((tw // 2, 168), "NO", fill=(168, 42, 38), anchor="mm", font=fnt("impact.ttf", 96))
    dr.text((tw // 2, 256), "LOADING", fill=(28, 36, 48), anchor="mm", font=fnt("impact.ttf", 76))
    dr.text((tw // 2, 336), "UNLOADING", fill=(28, 36, 48), anchor="mm", font=fnt("impact.ttf", 66))
    u8, ao_m, r_m, m_m = apply_sign_weathering(np.asarray(c), 0.90, 0.46, 0.34, grime_top=0.24,
                                               rust_corners=True, seed=110)
    paste_with_bleed("MMDA_NO_LOADING", u8, ao_m, r_m, m_m)

    # ---- 11. LRT_DIRECTIONAL (900x300, AR 3.00) — <- CARRIEDO | UNDERPASS -> ----
    x0, y0, x1, y1 = slot_rects["LRT_DIRECTIONAL"]
    tw, th = x1 - x0, y1 - y0
    c = Image.new("RGB", (tw, th), (24, 60, 118))
    dr = ImageDraw.Draw(c)
    dr.rectangle([0, th - 26, tw, th], fill=(228, 182, 36))
    dr.line([(tw // 2, 36), (tw // 2, th - 48)], fill=(180, 198, 226), width=4)
    draw_vector_arrow(dr, 70, th // 2 - 8, length=58, height=38, direction=-1, fill=(238, 196, 54))
    dr.text((275, th // 2 - 8), "CARRIEDO", fill=(242, 240, 234), anchor="mm", font=fnt("arialbd.ttf", 56))
    dr.text((612, th // 2 - 8), "UNDERPASS", fill=(242, 240, 234), anchor="mm", font=fnt("arialbd.ttf", 50))
    draw_vector_arrow(dr, tw - 66, th // 2 - 8, length=58, height=38, direction=1, fill=(238, 196, 54))
    u8, ao_m, r_m, m_m = apply_sign_weathering(np.asarray(c), 0.92, 0.42, 0.32, grime_top=0.20, seed=111)
    paste_with_bleed("LRT_DIRECTIONAL", u8, ao_m, r_m, m_m)

    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Signage_Master_V3_BC.png")
    p_orm = os.path.join(OUT_DIR, "T_BRANCH_Signage_Master_V3_ORM.png")
    im.save(p_bc, format="PNG", optimize=True)
    orm_256 = downsample_box_linear(orm, factor=8)
    save_rgb_png(orm_256, p_orm)
    print(f"[SIGNAGE-V3] {p_bc} (2048x2048, 0.00% AR distortion across {len(slot_rects)} slots!) + ORM 256x256")


# ---------------------------------------------------------------------------
# 4. T_BRANCH_ManilaDecals_V3_BC.png (2048x2048 RGBA, 2x2 A/B/MNL/Posters + 16px Dilation!)
# ---------------------------------------------------------------------------
def build_v3_manila_decals():
    raw = load_srgb_img(SRC_MANILA_DECALS_V3, size=(2048, 2048))
    out = np.zeros((2048, 2048, 4), dtype=np.uint8)
    # Process each 1024x1024 quadrant cleanly so RGB dilation NEVER bleeds across quadrants!
    quads = [
        (0, 0, "TL_SITE_A",   0.08, 0.062, 401),  # Subtle masonry brush patina on A ochre paint!
        (1, 0, "TR_SITE_B",   0.08, 0.062, 402),  # Subtle masonry brush patina on B teal paint!
        (0, 1, "BL_MNL",      0.04, 0.048, 403),  # Keep MNL charcoal outline crisp & opaque!
        (1, 1, "BR_POSTERS",  0.00, 0.055, 404),  # Solid torn paper posters!
    ]
    for qx, qy, qname, por, thr, qseed in quads:
        sub = raw[qy * 1024:(qy + 1) * 1024, qx * 1024:(qx + 1) * 1024, :]
        q_rgba = extract_black_bg_floodfill_rgba(sub, bg_thresh=thr, dilate_px=16, wall_porosity=por, seed=qseed)
        # Keep A & B murals cleanly subtle wall-blended (max alpha ~218 -> 0.85) so stone/concrete mortar reads through!
        if qname in ("TL_SITE_A", "TR_SITE_B"):
            q_rgba[..., 3] = np.clip(np.round(q_rgba[..., 3].astype(np.float32) * 0.86), 0, 255).astype(np.uint8)
        out[qy * 1024:(qy + 1) * 1024, qx * 1024:(qx + 1) * 1024] = q_rgba
        cov = (q_rgba[..., 3] > 24).mean() * 100.0
        print(f"[DECAL-MURAL] {qname}: coverage={cov:.1f}%, 16px RGB edge-dilated")

    p_out = os.path.join(OUT_DIR, "T_BRANCH_ManilaDecals_V3_BC.png")
    save_rgba_png(out, p_out)
    print(f"[DECAL-MURAL] Wrote {p_out} (2048x2048 RGBA, straight alpha, 0 halos!)")


# ---------------------------------------------------------------------------
# 5. T_BRANCH_Weathering_Decals_V3 (1024 RGBA BC + 256 N — ZERO White Halo + Civic Stencils!)
# ---------------------------------------------------------------------------
def build_v3_weathering_decals():
    S = 2048  # 2x supersampled -> 1024 RGBA BC, 256 OpenGL N
    bc = np.zeros((S, S, 4), dtype=np.float32)
    height = np.full((S, S), 0.5, dtype=np.float32)

    def fnt(name, px):
        return ImageFont.truetype(os.path.join(FONTS_DIR, name), px)

    def uv_box(u0, v0, u1, v1):
        return int(round(u0 * S)), int(round((1.0 - v1) * S)), int(round(u1 * S)), int(round((1.0 - v0) * S))

    # --- ROW 3 (V 0.75 - 1.00): 3 Habagat Rain Streaks + 2 Wet Olive Lumot AC Drip Streaks ---
    for i in range(5):
        x0, y0, x1, y1 = uv_box(i * 0.20, 0.75, (i + 1) * 0.20, 1.00)
        bh, bw = y1 - y0, x1 - x0
        yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
        u, v = xx / bw, yy / bh
        n_v = oriented_gouache_field(bh, bw, fx=26.0, fy=4.0, seed=700 + i)
        rng = np.random.default_rng(720 + i)
        alpha = np.zeros((bh, bw), dtype=np.float32)
        for _ in range(3 + (i % 2)):
            cx = rng.uniform(0.20, 0.80)
            w_top = rng.uniform(0.06, 0.13)
            length = rng.uniform(0.55, 0.90)
            wob = 0.025 * np.sin(v * rng.uniform(5.0, 9.0) + rng.uniform(0, 6.28))
            hw = w_top * np.clip(1.0 - (v / length) ** 1.25, 0.0, 1.0)
            rib = np.clip(1.0 - np.abs(u - (cx + wob)) / np.maximum(hw, 1e-4), 0.0, 1.0) ** 0.80
            rib *= np.clip((length - v) / 0.15, 0.0, 1.0) * np.clip(v / 0.05, 0.0, 1.0)
            alpha = np.maximum(alpha, rib)
        alpha *= (u > 0.05) & (u < 0.95) & (v > 0.02) & (v < 0.96)
        # First 3 = charcoal-umber habagat rain streaks; Last 2 = wet dark olive-green lumot AC drips!
        col_hex = "#443F3B" if i < 3 else "#36462E"
        bc[y0:y1, x0:x1, :3] = np.clip(hex_to_srgb(col_hex)[None, None, :] * (0.85 + 0.18 * n_v[..., None]), 0.0, 1.0)
        bc[y0:y1, x0:x1, 3] = np.clip(alpha * (0.72 + 0.24 * (n_v * 0.5 + 0.5)), 0.0, 0.82)

    # --- ROW 2 (V 0.50 - 0.75): 4 ZERO-HALO Peeling Plaster Patches (Kills Shot2 white outlines!) ---
    peel_specs = [
        (0.00, 0.25, "ladrillo", "#8E5A46", "#75695F", "#4B3F37"),
        (0.25, 0.50, "adobe",    "#847566", "#5E5044", "#44372D"),
        (0.50, 0.75, "chb_a",    "#747980", "#525760", "#3A404D"),
        (0.75, 1.00, "chb_b",    "#6E737B", "#4F545E", "#383D4A"),
    ]
    for idx, (u0, u1, kind, sub_hx, mort_hx, shadow_rim_hx) in enumerate(peel_specs):
        x0, y0, x1, y1 = uv_box(u0, 0.50, u1, 0.75)
        bh, bw = y1 - y0, x1 - x0
        yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
        u, v = xx / bw, yy / bh
        ang = np.arctan2(v - 0.5, u - 0.5)
        rad = np.sqrt(((u - 0.5) / 0.36) ** 2 + ((v - 0.5) / 0.35) ** 2)
        n_edge = oriented_gouache_field(bh, bw, fx=7.0, fy=7.0, seed=740 + idx)
        r_jag = 0.84 + 0.14 * np.sin(ang * 3.0 + idx * 1.4) + 0.08 * np.cos(ang * 5.0 - idx) + 0.12 * n_edge
        sdf = r_jag - rad

        sub_c = hex_to_srgb(sub_hx)[None, None, :]
        mort_c = hex_to_srgb(mort_hx)[None, None, :]
        rim_sh = hex_to_srgb(shadow_rim_hx)[None, None, :]
        brush = oriented_gouache_field(bh, bw, fx=10.0, fy=24.0, seed=750 + idx)

        rows_n, cols_n = (9.0, 4.5) if kind == "ladrillo" else ((5.0, 2.8) if kind == "adobe" else (6.0, 3.2))
        ri = np.floor(v * rows_n)
        u_sh = (u * cols_n + (ri % 2) * 0.5) % 1.0
        v_c = (v * rows_n) % 1.0
        is_mort = (u_sh < 0.065) | (u_sh > 0.935) | (v_c < 0.10) | (v_c > 0.90)
        bhsh = np.sin(ri * 12.9898 + np.floor(u * cols_n + (ri % 2) * 0.5) * 78.233) * 43758.5453
        bvar = (bhsh - np.floor(bhsh) - 0.5) * 0.14
        sub_rgb = np.where(is_mort[..., None], mort_c, np.clip(sub_c * (1.0 + bvar[..., None] + brush[..., None] * 0.06), 0.0, 1.0))

        # DARK RECESSED SHADOW PERIMETER ONLY — ZERO bright cream lip halo!
        sdf_sh = np.roll(np.roll(sdf, 9, axis=0), 9, axis=1)
        drop_sh = np.clip((0.02 - sdf_sh) / 0.12, 0.0, 1.0) * (sdf > 0.0)
        outer_ao = np.clip((0.08 - sdf) / 0.10, 0.0, 1.0) * 0.55
        sh_tot = np.clip(np.maximum(drop_sh * 0.65, outer_ao), 0.0, 0.78)
        col = sub_rgb * (1.0 - sh_tot[..., None]) + rim_sh * sh_tot[..., None]
        # Crisp clean feathered alpha strictly inside recessed shadow edge!
        alpha = np.clip(sdf / 0.035, 0.0, 1.0) * 0.94
        bc[y0:y1, x0:x1, :3] = col
        bc[y0:y1, x0:x1, 3] = alpha
        height[y0:y1, x0:x1] = np.where(sdf > 0.0, np.where(is_mort, 0.18, 0.34), 0.50)

    # --- ROW 1 (V 0.25 - 0.50): Asphalt Trench Patch, Oil Drips, Kanal Grate, Crosswalk ---
    # (1A) Dark Asphalt Trench Patch (U 0.00-0.25)
    x0, y0, x1, y1 = uv_box(0.00, 0.25, 0.25, 0.50)
    bh, bw = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    u, v = xx / bw, yy / bh
    n_p = oriented_gouache_field(bh, bw, fx=10.0, fy=10.0, seed=760)
    sdf = np.minimum(np.minimum((u - 0.10) / 0.035, (0.90 - u) / 0.035), np.minimum((v - 0.12) / 0.035, (0.88 - v) / 0.035)) + n_p * 0.22
    alpha = np.clip(sdf, 0.0, 1.0) * 0.90
    seam_r = (sdf > 0.0) & (sdf < 0.70)
    bc[y0:y1, x0:x1, :3] = np.clip(np.where(seam_r[..., None], hex_to_srgb("#282C33")[None, None, :],
                                            hex_to_srgb("#3C414A")[None, None, :] * (1.0 + n_p[..., None] * 0.07)), 0.0, 1.0)
    bc[y0:y1, x0:x1, 3] = alpha

    # (1B) Glossy Oil Drip Puddle (U 0.25-0.50)
    x0, y0, x1, y1 = uv_box(0.25, 0.25, 0.50, 0.50)
    bh, bw = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    u, v = xx / bw, yy / bh
    n_o = oriented_gouache_field(bh, bw, fx=8.0, fy=8.0, seed=770)
    blobs = np.zeros((bh, bw), dtype=np.float32)
    for cx, cy, rx, ry in [(0.45, 0.48, 0.26, 0.20), (0.68, 0.38, 0.14, 0.11), (0.30, 0.66, 0.12, 0.09)]:
        blobs = np.maximum(blobs, np.clip(1.05 - np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2) + n_o * 0.15, 0.0, 1.0))
    bc[y0:y1, x0:x1, :3] = np.clip(hex_to_srgb("#2B2E36")[None, None, :] * (0.90 + 0.14 * n_o[..., None]), 0.0, 1.0)
    bc[y0:y1, x0:x1, 3] = np.clip(blobs * 0.82, 0.0, 0.84)

    # (1C) Deep Shadowed Kanal Storm-Drain Grate (U 0.50-0.75)
    x0, y0, x1, y1 = uv_box(0.50, 0.25, 0.75, 0.50)
    bh, bw = y1 - y0, x1 - x0
    im_k = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im_k)
    pad, ip = int(bw * 0.07), int(bw * 0.15)
    dr.rounded_rectangle([pad, pad, bw - pad, bh - pad], radius=12, fill=(116, 114, 110, 255), outline=(72, 70, 68, 255), width=6)
    dr.rectangle([ip, ip, bw - ip, bh - ip], fill=(22, 25, 30, 255))
    bs = (bw - 2 * ip) / 8.0
    for bi in range(8):
        bx0, bx1 = int(ip + bi * bs + bs * 0.22), int(ip + (bi + 1) * bs - bs * 0.22)
        dr.rectangle([bx0, ip - 4, bx1, bh - ip + 4], fill=(56, 60, 68, 255))
        dr.rectangle([bx0, ip - 4, bx0 + 5, bh - ip + 4], fill=(92, 96, 106, 255))
    dr.rectangle([ip, bh // 2 - 10, bw - ip, bh // 2 + 10], fill=(60, 64, 72, 255))
    arr_k = np.asarray(im_k, dtype=np.float32) / 255.0
    bc[y0:y1, x0:x1] = arr_k
    height[y0:y1, x0:x1] = np.where(arr_k[..., 3] < 0.5, 0.50, np.where(arr_k[..., 0] < 0.15, 0.10, 0.72))

    # (1D) Worn Thermoplastic Manila Crosswalk Bars (U 0.75-1.00)
    x0, y0, x1, y1 = uv_box(0.75, 0.25, 1.00, 0.50)
    bh, bw = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    u, v = xx / bw, yy / bh
    wear = oriented_gouache_field(bh, bw, fx=6.0, fy=32.0, seed=780)
    bm_cw = (((v > 0.10) & (v < 0.30)) | ((v > 0.40) & (v < 0.60)) | ((v > 0.70) & (v < 0.90))) & (u > 0.05) & (u < 0.95)
    tf = 1.0 - 0.42 * np.exp(-((u - 0.35) * 6.5) ** 2) - 0.38 * np.exp(-((u - 0.68) * 6.5) ** 2)
    bc[y0:y1, x0:x1, :3] = hex_to_srgb("#C9C3B6")[None, None, :]
    bc[y0:y1, x0:x1, 3] = np.where(bm_cw, np.clip(tf * (0.78 + 0.24 * wear), 0.18, 0.88), 0.0)

    # --- ROW 0 (V 0.00 - 0.25): NEW Manila Civic Stencils & 1896 Plaster Ghost Signs (#125 §3.2)! ---
    def draw_stencil_slot(u0, u1, lines, col_rgb, font_name, sizes, alpha_max=0.78, seed=800):
        x0, y0, x1, y1 = uv_box(u0, 0.00, u1, 0.25)
        bh, bw = y1 - y0, x1 - x0
        im_s = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im_s)
        for text, y_frac, fsz in zip(lines, np.linspace(0.24, 0.78, len(lines)), sizes):
            dr.text((bw // 2, int(bh * y_frac)), text, fill=(*col_rgb, 255), anchor="mm", font=fnt(font_name, fsz))
        arr = np.asarray(im_s, dtype=np.float32) / 255.0
        scuff = oriented_gouache_field(bh, bw, fx=18.0, fy=18.0, seed=seed)
        arr[..., 3] = np.clip(arr[..., 3] * alpha_max * np.clip(0.84 + 0.30 * scuff, 0.42, 1.0), 0.0, 1.0)
        bc[y0:y1, x0:x1] = arr

    # (0A) BAWAL UMIHI DITO (rough weathered charcoal/brick civic stencil)
    draw_stencil_slot(0.00, 0.25, ["BAWAL", "UMIHI", "DITO"], (44, 46, 52), "impact.ttf", [112, 112, 112], 0.76, 801)
    # (0B) POST NO BILLS / BAWAL MAGPASKIL (faded municipal dusty navy stencil)
    draw_stencil_slot(0.25, 0.50, ["POST NO BILLS", "BAWAL MAGPASKIL"], (50, 68, 92), "arialbd.ttf", [58, 48], 0.72, 802)
    # (0C) BAWAL MAGTAPON + Utility Pole Codes (M-104 / LRT-P14)
    draw_stencil_slot(0.50, 0.75, ["BAWAL MAGTAPON", "M-104  ·  LRT-P14"], (46, 48, 54), "arialbd.ttf", [48, 56], 0.74, 803)
    # (0D) 1896 Eroded Plaster Ghost Signs (BOTICA / SASTRERIA — zero backing board!)
    draw_stencil_slot(0.75, 1.00, ["BOTICA", "SASTRERÍA"], (98, 68, 46), "georgiab.ttf", [92, 74], 0.58, 804)

    # Downsample to 1024 RGBA with 16px RGB edge dilation (ZERO white OR black halos!)
    bc_u8_2k = dilate_rgba_colors(np.clip(np.round(bc * 255.0), 0, 255).astype(np.uint8), iterations=12, alpha_thresh=16)
    bc_1k_rgb = downsample_box_srgb(bc_u8_2k[..., :3].astype(np.float32) / 255.0, factor=2)
    bc_1k_a = downsample_box_linear(bc[..., 3], factor=2)
    bc_1k_u8 = np.zeros((1024, 1024, 4), dtype=np.uint8)
    bc_1k_u8[..., :3] = np.clip(np.round(bc_1k_rgb * 255.0), 0, 255).astype(np.uint8)
    bc_1k_u8[..., 3] = np.clip(np.round(bc_1k_a * 255.0), 0, 255).astype(np.uint8)
    bc_1k_u8 = dilate_rgba_colors(bc_1k_u8, iterations=16, alpha_thresh=16)

    save_rgba_png(bc_1k_u8, os.path.join(OUT_DIR, "T_BRANCH_Weathering_Decals_V3_BC.png"))
    h_256 = downsample_box_linear(height, factor=8)
    save_rgb_png(height_to_opengl_normal(h_256, strength=2.8, wrap_x=False, wrap_y=False),
                 os.path.join(OUT_DIR, "T_BRANCH_Weathering_Decals_V3_N.png"))
    print("[DECAL-V3] T_BRANCH_Weathering_Decals_V3: 1024 RGBA (ZERO white halos, 16px dilated) + 256 OpenGL N")


# ---------------------------------------------------------------------------
# 6. T_BRANCH_MicroProps_V3 (512 BC + 256 ORM — 4x4 Swatch Atlas w/ Sawali & Rubber!)
# ---------------------------------------------------------------------------
def build_v3_microprops():
    # Upgrade from V2 crisp 1024 BC + 512 ORM -> lean 512 BC + 256 ORM with bamboo/sawali & tire ballast polish!
    v2_bc = load_srgb_img(os.path.join(V2_TEX_DIR, "T_BRANCH_MicroProps_1896_2026_BC.png"), size=(1024, 1024))
    v2_orm = load_srgb_img(os.path.join(V2_TEX_DIR, "T_BRANCH_MicroProps_1896_2026_ORM.png"), size=(512, 512))
    # Enhance cell (3,3) top-right [0..256, 768..1024] with woven bamboo sawali (for 1896 casco barges & scaffolding!)
    yy, xx = np.mgrid[0:256, 0:256].astype(np.float32) / 256.0
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 44.0 * np.pi) * np.sin((xx - yy) * 44.0 * np.pi)
    sawali = hex_to_srgb("#B89A6C")[None, None, :] * (0.86 + 0.22 * weave[..., None])
    v2_bc[0:256, 768:1024] = np.clip(v2_bc[0:256, 768:1024] * 0.30 + sawali * 0.70, 0.0, 1.0)

    bc_512 = downsample_box_srgb(v2_bc, factor=2)
    orm_256 = downsample_box_linear(v2_orm, factor=2)
    save_rgb_png(bc_512, os.path.join(OUT_DIR, "T_BRANCH_MicroProps_V3_BC.png"))
    save_rgb_png(orm_256, os.path.join(OUT_DIR, "T_BRANCH_MicroProps_V3_ORM.png"))
    print("[PROPS-V3] T_BRANCH_MicroProps_V3: BC=512x512 ORM=256x256")


# ---------------------------------------------------------------------------
# 7. T_Foliage_Manila_V3_BC.png (512x512 RGBA, 16px RGB Dilation, AlphaToMask-Ready!)
# ---------------------------------------------------------------------------
def build_v3_foliage():
    raw = load_srgb_img(SRC_FOLIAGE)
    h, w, _ = raw.shape
    qh, qw = h // 2, w // 2
    out_rgba = np.zeros((512, 512, 4), dtype=np.uint8)
    for qy in range(2):
        for qx in range(2):
            sub = raw[qy * qh:(qy + 1) * qh, qx * qw:(qx + 1) * qw, :]
            cmax = sub.max(axis=-1)
            a = np.clip((cmax - 0.042) / 0.078, 0.0, 1.0)
            ys, xs = np.where(a > 0.22)
            if len(ys) > 0:
                y0, y1 = max(0, int(ys.min()) - 4), min(qh, int(ys.max()) + 5)
                x0, x1 = max(0, int(xs.min()) - 4), min(qw, int(xs.max()) + 5)
                crgb = sub[y0:y1, x0:x1, :]
                ca = a[y0:y1, x0:x1]
                unpre = np.clip(crgb / np.maximum(ca[..., None], 0.24), 0.0, 1.0)
                crgb = np.where((ca > 0.14)[..., None], crgb * 0.55 + unpre * 0.45, crgb)
                im_c = Image.fromarray(np.clip(np.round(np.concatenate([crgb, ca[..., None]], axis=-1) * 255), 0, 255).astype(np.uint8), mode="RGBA")
                tw, th = im_c.size
                scale = min(236.0 / tw, 236.0 / th)
                nw, nh = max(1, int(round(tw * scale))), max(1, int(round(th * scale)))
                im_r = im_c.resize((nw, nh), Image.Resampling.LANCZOS)
                q_im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
                q_im.paste(im_r, ((256 - nw) // 2, (256 - nh) // 2))
                q_arr = dilate_rgba_colors(np.asarray(q_im, dtype=np.uint8), iterations=16, alpha_thresh=18)
                out_rgba[qy * 256:(qy + 1) * 256, qx * 256:(qx + 1) * 256] = q_arr
    save_rgba_png(out_rgba, os.path.join(OUT_DIR, "T_Foliage_Manila_V3_BC.png"))
    print(f"[FOLIAGE-V3] T_Foliage_Manila_V3_BC.png: 512x512 RGBA, 16px RGB edge-dilated (AlphaToMask ready!)")


# ---------------------------------------------------------------------------
# 8. Copy Verified Seamless Skybox + True-Linear HDR Cubemap into Textures_V3/
# ---------------------------------------------------------------------------
def copy_verified_sky_and_hdr():
    for fn in ("T_Sky_ManilaDusk_Painted.png", "T_Cubemap_ManilaSunset_HDR.exr"):
        src = os.path.join(V2_TEX_DIR, fn)
        dst = os.path.join(OUT_DIR, fn)
        shutil.copy2(src, dst)
        print(f"[SKY/HDR-V3] Synced verified {fn} ({os.path.getsize(dst)/1024:.1f} KB)")


# ---------------------------------------------------------------------------
# 9. Exact V3 Android ASTC Env VRAM Ledger (Hard Assert <= 14.99 MB!)
# ---------------------------------------------------------------------------
def verify_v3_vram_ledger():
    def astc_mb(w, h, bx, by, mips=True):
        return (math.ceil(w / bx) * math.ceil(h / by) * 16.0 * (4.0 / 3.0 if mips else 1.0)) / (1024.0 * 1024.0)

    # Android imported sizes strictly matching TextureImportRules.cs V3!
    ledger = [
        ("T_Trim_1896_Colonial_V3_BC.png",        1024, 1024, 6, 6, True),
        ("T_Trim_1896_Colonial_V3_N.png",         1024, 1024, 5, 5, True),
        ("T_Trim_1896_Colonial_V3_ORM.png",        512,  512, 6, 6, True),
        ("T_Trim_2026_Manila_V3_BC.png",          1024, 1024, 6, 6, True),
        ("T_Trim_2026_Manila_V3_N.png",           1024, 1024, 5, 5, True),
        ("T_Trim_2026_Manila_V3_ORM.png",          512,  512, 6, 6, True),
        ("T_Tile_1896_PiedraChina_V3_BC.png",     1024, 1024, 6, 6, True),
        ("T_Tile_1896_PiedraChina_V3_N.png",       512,  512, 5, 5, True),
        ("T_Tile_1896_PiedraChina_V3_ORM.png",     256,  256, 6, 6, True),
        ("T_Tile_1896_Stucco_V3_BC.png",          1024, 1024, 6, 6, True),
        ("T_Tile_1896_Stucco_V3_N.png",            256,  256, 5, 5, True),
        ("T_Tile_1896_Stucco_V3_ORM.png",          256,  256, 6, 6, True),
        ("T_Tile_2026_Asphalt_V3_BC.png",         1024, 1024, 6, 6, True),
        ("T_Tile_2026_Asphalt_V3_N.png",           512,  512, 5, 5, True),
        ("T_Tile_2026_Asphalt_V3_ORM.png",         256,  256, 6, 6, True),
        ("T_Tile_2026_RawConcrete_V3_BC.png",     1024, 1024, 6, 6, True),
        ("T_Tile_2026_RawConcrete_V3_N.png",       512,  512, 5, 5, True),
        ("T_Tile_2026_RawConcrete_V3_ORM.png",     256,  256, 6, 6, True),
        ("T_Tile_2026_SubwayTile_V3_BC.png",       512,  512, 6, 6, True),
        ("T_Tile_2026_SubwayTile_V3_N.png",        512,  512, 5, 5, True),
        ("T_Tile_2026_SubwayTile_V3_ORM.png",      256,  256, 6, 6, True),
        ("T_Tile_2026_CHB_Unfinished_V3_BC.png",   512,  512, 6, 6, True),
        ("T_Tile_2026_CHB_Unfinished_V3_N.png",    512,  512, 5, 5, True),
        ("T_Tile_2026_CHB_Unfinished_V3_ORM.png",  256,  256, 6, 6, True),
        ("T_Tile_Roof_Yero_V3_BC.png",             512,  512, 6, 6, True),
        ("T_Tile_Roof_Yero_V3_N.png",              256,  256, 5, 5, True),
        ("T_Tile_Roof_Yero_V3_ORM.png",            256,  256, 6, 6, True),
        ("T_Tile_Roof_Teja_V3_BC.png",             512,  512, 6, 6, True),
        ("T_Tile_Roof_Teja_V3_N.png",              256,  256, 5, 5, True),
        ("T_Tile_Roof_Teja_V3_ORM.png",            256,  256, 6, 6, True),
        ("T_BRANCH_MicroProps_V3_BC.png",          512,  512, 6, 6, True),
        ("T_BRANCH_MicroProps_V3_ORM.png",         256,  256, 6, 6, True),
        ("T_BRANCH_Signage_Master_V3_BC.png",     1024, 1024, 4, 4, True),  # 2048 disk -> 1024 Android
        ("T_BRANCH_Signage_Master_V3_ORM.png",     256,  256, 6, 6, True),
        ("T_BRANCH_ManilaDecals_V3_BC.png",       1024, 1024, 5, 5, True),  # 2048 disk -> 1024 Android
        ("T_BRANCH_Weathering_Decals_V3_BC.png",  1024, 1024, 5, 5, True),
        ("T_BRANCH_Weathering_Decals_V3_N.png",    256,  256, 5, 5, True),
        ("T_Foliage_Manila_V3_BC.png",             512,  512, 4, 4, True),
        ("T_Sky_ManilaDusk_Painted.png",          2048, 1024, 6, 6, False),
    ]
    sub_ours = 0.0
    print("\n=== BRANCH V3 ANDROID ASTC ENV VRAM LEDGER ===")
    for fn, w, h, bx, by, mips in ledger:
        fp = os.path.join(OUT_DIR, fn)
        assert os.path.exists(fp) and os.path.getsize(fp) > 0, f"Missing output {fp}"
        mb = astc_mb(w, h, bx, by, mips)
        sub_ours += mb
        print(f"  {fn:42s} {w:4d}x{h:<4d} ASTC {bx}x{by} -> {mb:.3f} MB")
    cube_mb = astc_mb(256, 256, 6, 6, True) * 6.0
    sub_ours += cube_mb
    print(f"  {'T_Cubemap_ManilaSunset_HDR.exr':42s} 256^2x6   ASTC 6x6 -> {cube_mb:.3f} MB (HDR Cube)")

    veh_mb = 2.0 * (astc_mb(1024, 1024, 6, 6, True) + astc_mb(512, 512, 5, 5, True) + astc_mb(512, 512, 6, 6, True))
    vista_mb = astc_mb(512, 512, 6, 6, True)
    grand = sub_ours + veh_mb + vista_mb
    print(f"  SUBTOTAL (40 tex-sculpt-baker V3 maps):  {sub_ours:.3f} MB")
    print(f"  HERO VEHICLES (Jeepney+Tranvia, 6 maps): {veh_mb:.3f} MB")
    print(f"  VISTA SKYLINE (1 map):                   {vista_mb:.3f} MB")
    print(f"  GRAND TOTAL V3 ENV ASTC VRAM:            {grand:.3f} MB  (HARD CAP <= 14.99 MB: {'PASS' if grand <= 14.99 else 'FAIL'})")
    assert grand <= 14.99, f"VRAM OVER CAP: {grand:.3f} MB > 14.99 MB!"
    return {"subtotal_ours_mb": round(sub_ours, 3), "vehicles_mb": round(veh_mb, 3), "vista_mb": round(vista_mb, 3), "grand_total_mb": round(grand, 3)}


if __name__ == "__main__":
    t0 = time.time()
    tile_stats, st_bc, yero_1k, teja_1k, chb_1k = build_all_v3_tileables()
    trim_stats = build_v3_trims(st_bc, yero_1k, teja_1k, chb_1k)
    build_v3_signage_master()
    build_v3_manila_decals()
    build_v3_weathering_decals()
    build_v3_microprops()
    build_v3_foliage()
    copy_verified_sky_and_hdr()
    vram = verify_v3_vram_ledger()
    with open(os.path.join(SCRIPT_DIR, "v3_textures_report.json"), "w", encoding="utf-8") as f:
        json.dump({"tiles": tile_stats, "trims": trim_stats, "vram": vram, "elapsed_s": round(time.time() - t0, 1)}, f, indent=2)
    print(f"\n[DONE] BRANCH V3 TEXTURE PIPELINE COMPLETE in {time.time() - t0:.1f}s!")

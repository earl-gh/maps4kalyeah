r"""
BRANCH V2 Gate 2 — Stage C & D: Anti-Kuwahara Form-Following Gouache Brushwork,
Hybrid Hand-Painted Seamless Tiles, 4x4 MicroProps, Offset Weathering Decals,
Authentic Windows-TTF Filipino Signage Atlas, Edge-Dilated Foliage Sheet, and
Seamless 2:1 Manila Dusk Skybox + HDR Specular Radiance Map Generator.

Run via System Python 3.13 (has NumPy + Pillow 12.1.0).
Outputs ALL final PNGs cleanly into:
  C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V2\
And saves float32 .npy for T_Cubemap_ManilaSunset_HDR.exr (written to OpenEXR by Blender 5.3.1).
"""

import json
import math
import os
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(SCRIPT_DIR, "bake_raw")
OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V2"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RAW_DIR, exist_ok=True)

# Coordinator's real hand-painted VALORANT gouache bases (#83, #84, #85)
BRAIN_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e"
SRC_SKY = os.path.join(BRAIN_DIR, "t_sky_maniladusk_painted_1796945852088.jpg")
SRC_STUCCO = os.path.join(BRAIN_DIR, "valorant_manila_limewash_stucco_1796945911583.jpg")
SRC_PIEDRA = os.path.join(BRAIN_DIR, "piedra_china_flagstone_texture_1796945923593.jpg")
SRC_ASPHALT = os.path.join(BRAIN_DIR, "valorant_asphalt_texture_1796945911407.jpg")
SRC_CONCRETE = os.path.join(BRAIN_DIR, "valorant_manila_formwork_concrete_v2_1796945982535.jpg")
SRC_FOLIAGE = os.path.join(BRAIN_DIR, "valorant_foliage_spritesheet_1796945956773.jpg")

FONTS_DIR = r"C:\Windows\Fonts"


# ---------------------------------------------------------------------------
# Color, sRGB/Linear, Stats & Downsample Math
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


def save_rgba_png(arr_01, path):
    u8 = np.clip(np.round(arr_01[..., :4] * 255.0), 0, 255).astype(np.uint8)
    Image.fromarray(u8, mode="RGBA").save(path, format="PNG", optimize=True)


def downsample_box_srgb(srgb_arr, factor=2):
    """Exact linear-space box average downsample (factor=2 or 4)."""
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
    """Downsample OpenGL tangent-space normal [0..1], enforce valid +Z hemisphere, and re-normalize."""
    h, w = n_arr.shape[0] // factor, n_arr.shape[1] // factor
    n = n_arr[..., :3] * 2.0 - 1.0
    n_ds = n.reshape(h, factor, w, factor, 3).mean(axis=(1, 3))
    n_ds[..., 2] = np.maximum(n_ds[..., 2], 0.12)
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
        "delta_l_p90_p10": round(float(np.percentile(luma, 90) - np.percentile(luma, 10)) * 100.0, 1),
        "sat_mean": round(float(sat.mean()) * 100.0, 1),
        "sat_p90": round(float(np.percentile(sat, 90)) * 100.0, 1),
    }


def calibrate_band_srgb(srgb, target_mean, target_spread, sat_cap=0.28, tint_hex=None, tint_w=0.0):
    """Calibrate an sRGB image cleanly to Riot luminance mean/spread & saturation cap."""
    arr = np.clip(srgb.copy(), 0.0, 1.0)
    if tint_hex is not None and tint_w > 0.0:
        tcol = hex_to_srgb(tint_hex)[None, None, :]
        arr = arr * (1.0 - tint_w) + tcol * tint_w

    luma = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    p10, p90 = float(np.percentile(luma, 10)), float(np.percentile(luma, 90))
    cur_mean = float(luma.mean())
    cur_span = max(p90 - p10, 1e-3)
    scale_c = min(1.0, target_spread / cur_span) if cur_span > target_spread else (target_spread / cur_span) * 0.75 + 0.25

    new_l = np.clip(target_mean + (luma - cur_mean) * scale_c, 0.08, 0.92)
    ratio = new_l / np.maximum(luma, 1e-4)
    arr = np.clip(arr * ratio[..., None], 0.0, 1.0)

    # Cap saturation smoothly
    luma2 = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    cmax = arr.max(axis=-1, keepdims=True)
    cmin = arr.min(axis=-1, keepdims=True)
    sat = np.where(cmax > 1e-5, (cmax - cmin) / np.maximum(cmax, 1e-5), 0.0)
    over = sat > sat_cap
    if np.any(over):
        s_scale = np.where(over, sat_cap / np.maximum(sat, 1e-5), 1.0)
        arr = luma2[..., None] + (arr - luma2[..., None]) * s_scale
    return np.clip(arr, 0.0, 1.0).astype(np.float32)


# ---------------------------------------------------------------------------
# Form-Following Oriented Gouache Brushwork Synthesizer (ANTI-KUWAHARA!)
# ---------------------------------------------------------------------------
def oriented_gouache_field(h, w, fx=6.0, fy=38.0, seed=101):
    """
    Generate a 100% U+V periodic anisotropic flat-bristle gouache brushstroke field
    via spectral band-limited synthesis (elongated along X when fx < fy, along Y when fy < fx).
    Returns array in [-1, +1] with crisp flat-bristle brush ridges (zero blurry mush!).
    """
    rng = np.random.default_rng(seed)
    phase = rng.uniform(0.0, 2.0 * np.pi, (h, w // 2 + 1))
    amp = rng.normal(0.0, 1.0, (h, w // 2 + 1))

    ky = np.fft.fftfreq(h)[:, None] * h
    kx = np.fft.rfftfreq(w)[None, :] * w

    # Anisotropic Gaussian band-pass oriented along brush stroke tangent
    d2 = (kx / max(fx, 0.5)) ** 2 + (ky / max(fy, 0.5)) ** 2
    env = np.exp(-0.5 * d2) * (1.0 - np.exp(-2.0 * d2))
    spec = amp * env * np.exp(1j * phase)
    spec[0, 0] = 0.0
    field = np.fft.irfft2(spec, s=(h, w)).astype(np.float32)
    std = float(field.std()) + 1e-6
    field = field / (2.2 * std)

    # Quantize gently into soft flat-bristle gouache planes (tanh + subtle 2nd harmonic)
    gouache = np.tanh(field * 1.45) * 0.78 + np.sin(np.clip(field, -1.5, 1.5) * 2.2) * 0.22
    return np.clip(gouache, -1.0, 1.0).astype(np.float32)


def make_seamless_wrap(srgb, wrap_x=True, wrap_y=True, blend_frac=0.14):
    """Ensure mathematical U and/or V seamlessness with smooth cosine border crossfade."""
    arr = srgb.copy()
    h, w, c = arr.shape
    if wrap_x:
        # Check existing seam delta; only crossfade if needed
        seam_x = float(np.abs(arr[:, 0, :] - arr[:, -1, :]).mean())
        if seam_x > 0.015:
            bw = max(8, int(w * blend_frac))
            rolled = np.roll(arr, w // 2, axis=1)
            t = np.linspace(0.0, 1.0, bw, dtype=np.float32)
            alpha = 0.5 - 0.5 * np.cos(np.pi * t)  # 0 at edge -> 1 inside
            # Blend seam at center (w//2)
            c0 = w // 2 - bw // 2
            c1 = c0 + bw
            # Smoothly blend rolled image across its original boundary (now at center)
            # Standard half-shift feather mask: 1 near edges of rolled, 0 at center seam
            x_idx = np.arange(w, dtype=np.float32)
            dist = np.abs(x_idx - w * 0.5) / (bw * 0.65)
            w_mask = np.clip(dist, 0.0, 1.0)
            w_mask = 0.5 - 0.5 * np.cos(np.pi * w_mask)
            # Use original unrolled pixels where rolled has seam, rolled elsewhere!
            arr = rolled * w_mask[None, :, None] + arr * (1.0 - w_mask[None, :, None])
            # Roll back so original framing stays mostly centered
            arr = np.roll(arr, -(w // 2), axis=1)
    if wrap_y:
        seam_y = float(np.abs(arr[0, :, :] - arr[-1, :, :]).mean())
        if seam_y > 0.015:
            bh = max(8, int(h * blend_frac))
            rolled = np.roll(arr, h // 2, axis=0)
            y_idx = np.arange(h, dtype=np.float32)
            dist = np.abs(y_idx - h * 0.5) / (bh * 0.65)
            w_mask = np.clip(dist, 0.0, 1.0)
            w_mask = 0.5 - 0.5 * np.cos(np.pi * w_mask)
            arr = rolled * w_mask[:, None, None] + arr * (1.0 - w_mask[:, None, None])
            arr = np.roll(arr, -(h // 2), axis=0)
    return arr.astype(np.float32)


def height_to_opengl_normal(height_2d, strength=2.2, wrap_x=True, wrap_y=True):
    """Derive crisp tangent-space OpenGL Y+ normal map from a 2D height field [0..1].
    Note: image row 0 is TOP (V=1.0), so +Y (up in UV) corresponds to -row!"""
    h, w = height_2d.shape
    if wrap_x:
        gx = (np.roll(height_2d, -1, axis=1) - np.roll(height_2d, 1, axis=1)) * 0.5
    else:
        gx = np.gradient(height_2d, axis=1)
    if wrap_y:
        # dH/dV = (H(row-1) - H(row+1)) * 0.5 since row decreases as V increases!
        gy = (np.roll(height_2d, 1, axis=0) - np.roll(height_2d, -1, axis=0)) * 0.5
    else:
        gy = -np.gradient(height_2d, axis=0)

    nx = -gx * strength
    ny = -gy * strength  # OpenGL Y+ (pointing up when slope descends upward)
    nz = np.ones_like(height_2d, dtype=np.float32)
    mag = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    out = np.stack([nx / mag, ny / mag, nz / mag], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0).astype(np.float32)


def dilate_rgba_colors(rgba_u8, iterations=10):
    """Dilate RGB colors into alpha==0 transparent borders so Android mipmaps have ZERO black halos."""
    rgb = rgba_u8[..., :3].astype(np.float32)
    a = rgba_u8[..., 3]
    valid = a > 12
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


# ---------------------------------------------------------------------------
# 1. Process OptiX Trim Sheets (Stage C: Oriented Brushwork + Cavity + Bevels + ORM)
# ---------------------------------------------------------------------------
def process_optix_trim(tag, era="1896", painted_stucco=None, painted_concrete=None):
    npz_path = os.path.join(RAW_DIR, f"{tag}_raw.npz")
    d = np.load(npz_path)
    # Blender pixels are bottom-to-top (row 0 = V 0.0); flip vertically so row 0 = V 1.0 (Pillow/PNG!)
    bc_lin = np.flipud(d["bc_lin"].astype(np.float32))
    n_lin = np.flipud(d["n_lin"].astype(np.float32))
    ao = np.flipud(np.clip(d["ao_lin"].astype(np.float32), 0.0, 1.0))
    rmc = np.flipud(np.clip(d["rmc_lin"].astype(np.float32), 0.0, 1.0))

    h, w, _ = bc_lin.shape
    rough = rmc[..., 0].copy()
    metal = rmc[..., 1].copy()
    curv = rmc[..., 2].copy()

    # Convert base albedo to sRGB for artist-calibrated gouache brushwork & tinting
    bc_srgb = lin_to_srgb(bc_lin)

    # Generate form-following oriented gouache stroke fields (zero Kuwahara!)
    brush_h = oriented_gouache_field(h, w, fx=7.0, fy=46.0, seed=11 if era == "1896" else 21)
    brush_v = oriented_gouache_field(h, w, fx=46.0, fy=7.0, seed=12 if era == "1896" else 22)
    brush_chisel = oriented_gouache_field(h, w, fx=16.0, fy=22.0, seed=13 if era == "1896" else 23)

    # Row coordinate in UV V [0..1] (row 0 = V 1.0, row h-1 = V 0.0)
    v_row = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None]
    u_col = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    # Keep brushwork strictly AWAY from crisp bevels and mortar cavities!
    plane_mask = np.clip(1.0 - curv * 0.90, 0.08, 1.0) * np.clip((ao - 0.30) / 0.55, 0.0, 1.0)

    if era == "1896":
        # Per-band stroke direction aligned to form:
        # stone(0.00-0.16): chisel | stucco_peel(0.16-0.32): horizontal trowel | moldura(0.32-0.44): horizontal
        # narra(0.44-0.58): crisp wood grain H | capiz(0.58-0.74): subtle H | teja(0.74-0.88): vertical V
        # iron_alulod(0.88-0.96): vertical/H | brass_bevel(0.96-1.00): horizontal brushed
        stroke = np.where(
            v_row < 0.16, brush_chisel * 0.055,
            np.where(v_row < 0.32, brush_h * 0.042,
            np.where(v_row < 0.44, brush_h * 0.045,
            np.where(v_row < 0.58, brush_h * 0.068,
            np.where(v_row < 0.74, brush_h * 0.032,
            np.where(v_row < 0.88, brush_v * 0.058,
            np.where(v_row < 0.96, brush_v * 0.040, brush_h * 0.035))))))
        )
        # Layer real hand-painted Manila limewash stucco brushwork onto torn plaster skin in stucco_peel!
        if painted_stucco is not None:
            st_2k = np.asarray(
                Image.fromarray(np.clip(painted_stucco * 255, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.LANCZOS),
                dtype=np.float32
            ) / 255.0
            # Identify plaster skin pixels in V 0.16-0.32 (higher luminance + high roughness > 0.855)
            is_plaster = (v_row >= 0.16) & (v_row < 0.32) & (rough > 0.855)
            # Inject brushstroke detail delta (preserving Band-2 value!)
            st_delta = (st_2k - st_2k.mean(axis=(0, 1), keepdims=True)) * 0.90
            bc_srgb = np.where(is_plaster[..., None], np.clip(bc_srgb + st_delta * plane_mask[..., None], 0.0, 1.0), bc_srgb)

        cavity_col = hex_to_srgb("#5A3E32")  # Warm burnt-umber cavity AO (ZERO black mortar!)
        edge_col = hex_to_srgb("#F4E1C4")    # Sunlit cream gouache bevel catchlight!
        cavity_str = 0.62
        edge_str = 0.28
    else:
        # 2026 Manila:
        # curb_yb(0-0.09) H | curb_rw(0.09-0.16) H | concrete_rc(0.16-0.34) H
        # chb_raw(0.34-0.46) chisel | rolap(0.46-0.60) H | yero(0.60-0.74) V
        # lrt_fascia(0.74-0.85) H | truss_steel(0.85-0.94) H | neoprene(0.94-1.00) H
        stroke = np.where(
            v_row < 0.16, brush_h * 0.048,
            np.where(v_row < 0.34, brush_h * 0.036,
            np.where(v_row < 0.46, brush_chisel * 0.052,
            np.where(v_row < 0.60, brush_h * 0.046,
            np.where(v_row < 0.74, brush_v * 0.068,
            np.where(v_row < 0.85, brush_h * 0.036,
            np.where(v_row < 0.94, brush_h * 0.044, brush_h * 0.030))))))
        )
        # Keep concrete_rc razor-clean: pure Cycles tie-rod holes + broad horizontal trowel brushwork
        # (do NOT overlay raw SRC_CONCRETE's separate tie-rod pattern so zero ghost circles appear!)
        is_rc = (v_row >= 0.165) & (v_row < 0.335) & (rough > 0.78) & (rough < 0.87)
        rc_wash = oriented_gouache_field(h, w, fx=5.0, fy=14.0, seed=29)
        bc_srgb = np.where(is_rc[..., None], np.clip(bc_srgb * (1.0 + rc_wash[..., None] * 0.048 * plane_mask[..., None]), 0.0, 1.0), bc_srgb)

        # Authentic Manila yero umbrella-nail downward valley rust streaks (V 0.60-0.74)!
        in_yero = (v_row >= 0.60) & (v_row < 0.74)
        # Valleys correspond to low AO / negative sin phase along U (30 waves across U 0..1)
        valley = np.clip(0.5 - 0.5 * np.sin(u_col * 30.0 * 2.0 * np.pi), 0.0, 1.0)
        crest = 1.0 - valley
        v_yero = np.clip((v_row - 0.60) / 0.14, 0.0, 1.0)  # 0=bottom, 1=top of yero band
        # Subtle painted flute contrast so 3-sheet corrugations read boldly even in flat lighting!
        flute_shade = (0.90 + 0.16 * crest)
        bc_srgb = np.where(in_yero[..., None], np.clip(bc_srgb * flute_shade[..., None], 0.0, 1.0), bc_srgb)
        # Purlin nail lines at ~0.25 and ~0.75 vertical inside yero band; rust bleeds DOWNWARD!
        drip1 = np.exp(-np.maximum(0.75 - v_yero, 0.0) * 4.2) * (v_yero <= 0.77)
        drip2 = np.exp(-np.maximum(0.25 - v_yero, 0.0) * 5.2) * (v_yero <= 0.27)
        rust_streak = np.clip((drip1 + drip2) * (0.45 + 0.55 * valley) * (0.65 + 0.35 * brush_v), 0.0, 1.0)
        col2 = (u_col >= 0.333) & (u_col < 0.667)
        col3 = (u_col >= 0.667)
        rust_col = hex_to_srgb("#9A492C")[None, None, :]
        deep_rust = hex_to_srgb("#6C3120")[None, None, :]
        m_c2 = (in_yero & col2) * np.clip(rust_streak * 0.88, 0.0, 0.90)
        m_c3 = (in_yero & col3) * np.clip(0.32 + 0.68 * valley * (0.6 + 0.4 * brush_v), 0.0, 0.92)
        bc_srgb = bc_srgb * (1.0 - m_c2[..., None]) + rust_col * m_c2[..., None]
        bc_srgb = bc_srgb * (1.0 - m_c3[..., None] * 0.45) + deep_rust * (m_c3[..., None] * 0.45)
        # Update ORM roughness & metallic strictly along rust streaks!
        rough = np.clip(rough + m_c2 * 0.26 + m_c3 * 0.08, 0.15, 0.96)
        metal = np.clip(metal * (1.0 - m_c2 * 0.85) * (1.0 - m_c3 * 0.78), 0.0, 0.95)

        # Tire-scrubbed chipped raw grey concrete on MMDA curb bullnose bevels (V 0.00-0.16)!
        in_curb = v_row < 0.16
        chip_noise = np.clip(brush_chisel * 0.7 + 0.35, 0.0, 1.0)
        chip_mask = in_curb * np.clip((curv - 0.18) * 2.2, 0.0, 1.0) * (chip_noise > 0.48)
        raw_conc = hex_to_srgb("#8F8D88")[None, None, :]
        bc_srgb = bc_srgb * (1.0 - chip_mask[..., None] * 0.78) + raw_conc * (chip_mask[..., None] * 0.78)

        cavity_col = hex_to_srgb("#464E72")  # Cool twilight indigo-slate cavity AO (ZERO black!)
        edge_col = hex_to_srgb("#EFE6D8")    # Warm sunlit concrete/metal bevel catchlight!
        cavity_str = 0.56
        edge_str = 0.24

    # Apply form-following brushwork strictly on flat planes (masked away from bevels!)
    bc_srgb = np.clip(bc_srgb * (1.0 + stroke[..., None] * plane_mask[..., None]), 0.0, 1.0)

    # Apply colored Cavity AO (NEVER black mortar!)
    cav_fac = np.clip((0.88 - ao) / 0.62, 0.0, 1.0) ** 1.15 * cavity_str
    bc_srgb = bc_srgb * (1.0 - cav_fac[..., None]) + cavity_col[None, None, :] * cav_fac[..., None]

    # Apply top-facing sunlit gouache bevel edge highlights!
    n_vec = n_lin * 2.0 - 1.0
    top_catch = np.clip(n_vec[..., 0] * 0.22 + n_vec[..., 1] * 0.88, 0.0, 1.0)
    edge_fac = np.clip((curv - 0.08) / 0.75, 0.0, 1.0) * (0.30 + 0.70 * top_catch) * edge_str
    bc_srgb = bc_srgb * (1.0 - edge_fac[..., None]) + edge_col[None, None, :] * edge_fac[..., None]

    # Pack ORM strictly: R = Baked High-Poly Micro-AO, G = Perceptual Roughness, B = Metallic!
    # Clamp AO floor cleanly to [0.32..1.0] so Unity contact shading never clips to black!
    ao_packed = np.clip(0.32 + 0.68 * ao, 0.32, 1.0)
    orm_2k = np.stack([ao_packed, np.clip(rough, 0.08, 0.96), np.clip(metal, 0.0, 0.95)], axis=-1)

    # Automated inverted-normal surface gate BEFORE hemisphere clamp: catches flipped meshes!
    pct_inv = float((n_lin[..., 2] < 0.45).mean()) * 100.0
    assert pct_inv < 0.5, f"INVERTED NORMAL SURFACE DETECTED in {tag}: {pct_inv:.2f}% pixels have nz<0.45!"
    # Clean 2x2 area-averaged linear downsample 2048 -> 1024 (BC, N) and 4x4 -> 512 (ORM)
    bc_1k = downsample_box_srgb(bc_srgb, factor=2)
    n_1k = downsample_box_normal(n_lin, factor=2)
    orm_512 = downsample_box_linear(orm_2k, factor=4)

    p_bc = os.path.join(OUT_DIR, f"{tag}_BC.png")
    p_n = os.path.join(OUT_DIR, f"{tag}_N.png")
    p_orm = os.path.join(OUT_DIR, f"{tag}_ORM.png")
    save_rgb_png(bc_1k, p_bc)
    save_rgb_png(n_1k, p_n)
    save_rgb_png(orm_512, p_orm)

    print(f"[TRIM] {tag}: BC={bc_1k.shape[:2]} N={n_1k.shape[:2]} ORM={orm_512.shape[:2]} | "
          f"R_mean={orm_512[...,1].mean():.2f} M_max={orm_512[...,2].max():.2f} AO_min={orm_512[...,0].min():.2f}")
    return {"bc": p_bc, "n": p_n, "orm": p_orm, "stats": luma_sat_stats(bc_1k)}


# ---------------------------------------------------------------------------
# 2. All 4 Seamless Tileables (Hybrid Painted Gouache + Crisp Normals + ORM!)
# ---------------------------------------------------------------------------
def build_seamless_tileables():
    results = {}

    # --- 2A. T_Tile_1896_Stucco (1024 BC, 512 N, 512 ORM) ---
    # Calm Band-2 honey-cream lime plaster: sRGB 58-68%, ΔL <= 10%, R=0.88
    st_raw = load_srgb_img(SRC_STUCCO, size=(1024, 1024))
    st_wrap = make_seamless_wrap(st_raw, wrap_x=True, wrap_y=True, blend_frac=0.14)
    st_bc = calibrate_band_srgb(st_wrap, target_mean=0.64, target_spread=0.075, sat_cap=0.22,
                                tint_hex="#CEBE9F", tint_w=0.14)
    st_luma = 0.2126 * st_bc[..., 0] + 0.7152 * st_bc[..., 1] + 0.0722 * st_bc[..., 2]
    # Gentle smooth trowel micro-normal (512)
    st_h512 = downsample_box_linear(st_luma, factor=2)
    st_n512 = height_to_opengl_normal(st_h512, strength=1.45, wrap_x=True, wrap_y=True)
    # ORM (R=AO 0.90..1.0, G=Roughness 0.85..0.91, B=0.0)
    st_ao = np.clip(0.92 + (st_h512 - st_h512.mean()) * 0.55, 0.84, 1.0)
    st_r = np.clip(0.88 - (st_h512 - st_h512.mean()) * 0.35, 0.84, 0.93)
    st_orm = np.stack([st_ao, st_r, np.zeros_like(st_ao)], axis=-1)

    save_rgb_png(st_bc, os.path.join(OUT_DIR, "T_Tile_1896_Stucco_BC.png"))
    save_rgb_png(st_n512, os.path.join(OUT_DIR, "T_Tile_1896_Stucco_N.png"))
    save_rgb_png(st_orm, os.path.join(OUT_DIR, "T_Tile_1896_Stucco_ORM.png"))
    results["T_Tile_1896_Stucco"] = luma_sat_stats(st_bc)
    print(f"[TILE] T_Tile_1896_Stucco stats={results['T_Tile_1896_Stucco']}")

    # --- 2B. T_Tile_1896_PiedraChina (1024 BC, 1024 N, 512 ORM) ---
    # Dressed Chinese granite flagstones, <= 12% grout contrast, R=0.65 worn centers vs R=0.90 sandy joints!
    pc_raw = load_srgb_img(SRC_PIEDRA, size=(1024, 1024))
    pc_wrap = make_seamless_wrap(pc_raw, wrap_x=True, wrap_y=True, blend_frac=0.10)
    pc_l0 = 0.2126 * pc_wrap[..., 0] + 0.7152 * pc_wrap[..., 1] + 0.0722 * pc_wrap[..., 2]
    # Identify mortar joint grooves cleanly (lowest ~16% luminance in flagstone image!)
    grout_thresh = float(np.percentile(pc_l0, 18))
    grout_mask = np.clip((grout_thresh + 0.05 - pc_l0) / 0.14, 0.0, 1.0)
    # Soften dark grout toward warm sandy Manila dust (#7A766F) so grout contrast stays <= 12%!
    sand_col = hex_to_srgb("#7D7870")[None, None, :]
    pc_soft = pc_wrap * (1.0 - grout_mask[..., None] * 0.45) + sand_col * (grout_mask[..., None] * 0.45)
    pc_bc = calibrate_band_srgb(pc_soft, target_mean=0.53, target_spread=0.105, sat_cap=0.16)
    # Sculpted crisp 1024 OpenGL normal from stone height (grout recessed + beveled edges)
    pc_height = np.clip(1.0 - grout_mask * 0.82 + (pc_l0 - pc_l0.mean()) * 0.45, 0.0, 1.0)
    # Light smooth on height to create wide 1.5-2cm readable bevel slopes instead of 1px spikes
    pc_h_img = Image.fromarray(np.clip(pc_height * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.1))
    pc_h_s = np.asarray(pc_h_img, dtype=np.float32) / 255.0
    pc_n1k = height_to_opengl_normal(pc_h_s, strength=3.6, wrap_x=True, wrap_y=True)
    # ORM 512: R=joint AO (0.58..1.0), G=Roughness (0.65 worn center vs 0.90 sandy mortar!), B=0.0
    gm_512 = downsample_box_linear(grout_mask, factor=2)
    pc_ao = np.clip(1.0 - gm_512 * 0.40, 0.56, 1.0)
    pc_r = np.clip(0.65 + gm_512 * 0.25, 0.62, 0.92)
    pc_orm = np.stack([pc_ao, pc_r, np.zeros_like(pc_ao)], axis=-1)

    save_rgb_png(pc_bc, os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_BC.png"))
    save_rgb_png(pc_n1k, os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_N.png"))
    save_rgb_png(pc_orm, os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_ORM.png"))
    results["T_Tile_1896_PiedraChina"] = luma_sat_stats(pc_bc)
    print(f"[TILE] T_Tile_1896_PiedraChina stats={results['T_Tile_1896_PiedraChina']}")

    # --- 2C. T_Tile_2026_Asphalt (1024 BC, 512 N, 512 ORM) ---
    # Sun-baked Manila asphalt #686C74, subtle wheel-track smoothness R=0.68-0.84!
    as_raw = load_srgb_img(SRC_ASPHALT, size=(1024, 1024))
    as_wrap = make_seamless_wrap(as_raw, wrap_x=True, wrap_y=True, blend_frac=0.15)
    as_bc = calibrate_band_srgb(as_wrap, target_mean=0.45, target_spread=0.075, sat_cap=0.10,
                                tint_hex="#686C74", tint_w=0.18)
    as_luma = 0.2126 * as_bc[..., 0] + 0.7152 * as_bc[..., 1] + 0.0722 * as_bc[..., 2]
    as_h512 = downsample_box_linear(as_luma, factor=2)
    as_n512 = height_to_opengl_normal(as_h512, strength=2.4, wrap_x=True, wrap_y=True)
    # Broad smooth wheel-track sheen bands along V + crack AO
    wheel_track = 0.5 + 0.5 * np.cos(np.linspace(0, 4.0 * np.pi, 512, dtype=np.float32)[None, :])
    as_macro = oriented_gouache_field(512, 512, fx=6.0, fy=3.0, seed=77)
    as_ao = np.clip(0.86 + (as_h512 - as_h512.mean()) * 1.4, 0.65, 1.0)
    as_r = np.clip(0.82 - wheel_track * 0.11 + as_macro * 0.04, 0.67, 0.86)
    as_orm = np.stack([as_ao, as_r, np.zeros_like(as_ao)], axis=-1)

    save_rgb_png(as_bc, os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_BC.png"))
    save_rgb_png(as_n512, os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_N.png"))
    save_rgb_png(as_orm, os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_ORM.png"))
    results["T_Tile_2026_Asphalt"] = luma_sat_stats(as_bc)
    print(f"[TILE] T_Tile_2026_Asphalt stats={results['T_Tile_2026_Asphalt']}")

    # --- 2D. T_Tile_2026_ConcreteAndTile (1024 BC, 512 N, 512 ORM) ---
    # Top Half (V 0.50-1.00 = Pillow rows 0..511): Clean architectural formwork concrete (R=0.82)
    # Bottom Half (V 0.00-0.50 = Pillow rows 512..1023): Cycles OptiX sculpted Quiapo glazed subway tile (R=0.36)
    cc_raw = load_srgb_img(SRC_CONCRETE, size=(1024, 1024))
    # Preserve crisp hand-painted formwork panel seams (only gentle horizontal wrap if seam > 0.05!)
    cc_seam_x = float(np.abs(cc_raw[:, 0, :] - cc_raw[:, -1, :]).mean())
    cc_wrap = make_seamless_wrap(cc_raw, wrap_x=(cc_seam_x > 0.05), wrap_y=False, blend_frac=0.05)
    # Crop crisp 2-row concrete section (rows 0..512) so top & bottom concrete rows sit cleanly!
    cc_top_bc = calibrate_band_srgb(cc_wrap[:512, :, :], target_mean=0.61, target_spread=0.085, sat_cap=0.12)
    cc_top_l = 0.2126 * cc_top_bc[..., 0] + 0.7152 * cc_top_bc[..., 1] + 0.0722 * cc_top_bc[..., 2]
    cc_top_h = downsample_box_linear(cc_top_l, factor=2)  # 256x512
    cc_top_n = height_to_opengl_normal(cc_top_h, strength=2.6, wrap_x=True, wrap_y=False)
    cc_top_ao = np.clip(0.84 + (cc_top_h - cc_top_h.mean()) * 1.4, 0.62, 1.0)
    cc_top_r = np.clip(0.82 - (cc_top_h - cc_top_h.mean()) * 0.25, 0.76, 0.88)
    cc_top_orm = np.stack([cc_top_ao, cc_top_r, np.zeros_like(cc_top_ao)], axis=-1)

    # Bottom half directly from OptiX sculpted T_SubwayTile_Half_raw.npz (2048x1024)!
    sub = np.load(os.path.join(RAW_DIR, "T_SubwayTile_Half_raw.npz"))
    sub_bc_lin = np.flipud(sub["bc_lin"].astype(np.float32))
    sub_n_lin = np.flipud(sub["n_lin"].astype(np.float32))
    sub_ao = np.flipud(np.clip(sub["ao_lin"].astype(np.float32), 0.0, 1.0))
    sub_rmc = np.flipud(np.clip(sub["rmc_lin"].astype(np.float32), 0.0, 1.0))

    sub_srgb = lin_to_srgb(sub_bc_lin)
    # Subtle ceramic glaze brushwork + cool slate grout AO + crisp tile bevel catchlights
    s_brush = oriented_gouache_field(sub_srgb.shape[0], sub_srgb.shape[1], fx=14.0, fy=14.0, seed=55)
    s_curv = sub_rmc[..., 2]
    sub_srgb = np.clip(sub_srgb * (1.0 + s_brush[..., None] * 0.025 * (1.0 - s_curv[..., None])), 0.0, 1.0)
    cav_s = np.clip((0.86 - sub_ao) / 0.55, 0.0, 1.0) * 0.45
    sub_srgb = sub_srgb * (1.0 - cav_s[..., None]) + hex_to_srgb("#4B536A")[None, None, :] * cav_s[..., None]
    s_nvec = sub_n_lin * 2.0 - 1.0
    s_top = np.clip(s_nvec[..., 0] * 0.25 + s_nvec[..., 1] * 0.85, 0.0, 1.0)
    s_edge = np.clip((s_curv - 0.12) / 0.70, 0.0, 1.0) * (0.35 + 0.65 * s_top) * 0.22
    sub_srgb = sub_srgb * (1.0 - s_edge[..., None]) + hex_to_srgb("#F5F2EA")[None, None, :] * s_edge[..., None]

    sub_bc_512 = downsample_box_srgb(sub_srgb, factor=2)     # 512x1024
    sub_n_256 = downsample_box_normal(sub_n_lin, factor=4)   # 256x512
    sub_orm_256 = np.stack([
        downsample_box_linear(np.clip(0.45 + 0.55 * sub_ao, 0.45, 1.0), factor=4),
        downsample_box_linear(sub_rmc[..., 0], factor=4),
        downsample_box_linear(sub_rmc[..., 1], factor=4),
    ], axis=-1)

    ct_bc = np.concatenate([cc_top_bc, sub_bc_512], axis=0)      # 1024x1024
    ct_n = np.concatenate([cc_top_n, sub_n_256], axis=0)         # 512x512
    ct_orm = np.concatenate([cc_top_orm, sub_orm_256], axis=0)   # 512x512
    save_rgb_png(ct_bc, os.path.join(OUT_DIR, "T_Tile_2026_ConcreteAndTile_BC.png"))
    save_rgb_png(ct_n, os.path.join(OUT_DIR, "T_Tile_2026_ConcreteAndTile_N.png"))
    save_rgb_png(ct_orm, os.path.join(OUT_DIR, "T_Tile_2026_ConcreteAndTile_ORM.png"))
    results["T_Tile_2026_ConcreteAndTile_TopConcrete"] = luma_sat_stats(cc_top_bc)
    results["T_Tile_2026_ConcreteAndTile_BotSubway"] = luma_sat_stats(sub_bc_512)
    print(f"[TILE] T_Tile_2026_ConcreteAndTile concrete={results['T_Tile_2026_ConcreteAndTile_TopConcrete']} "
          f"subway_R={sub_orm_256[...,1].mean():.2f}")

    return results, st_bc, cc_wrap


# ---------------------------------------------------------------------------
# 3. T_BRANCH_MicroProps_1896_2026 (1024 BC, 512 ORM — 4x4 Swatch Atlas)
# ---------------------------------------------------------------------------
def build_microprops_atlas():
    S = 2048  # 2x supersampled -> 1024 BC, 512 ORM
    cell = S // 4  # 512x512 per cell
    bc = np.zeros((S, S, 3), dtype=np.float32)
    orm = np.zeros((S, S, 3), dtype=np.float32)

    def put_cell(col, row_v, rgb_tile, ao_tile, r_tile, m_tile):
        # row_v = 0 is bottom (V 0..0.25), row_v = 3 is top (V 0.75..1.0)
        py0 = (3 - row_v) * cell
        px0 = col * cell
        bc[py0:py0 + cell, px0:px0 + cell] = np.clip(rgb_tile, 0.0, 1.0)
        orm[py0:py0 + cell, px0:px0 + cell, 0] = np.clip(ao_tile, 0.35, 1.0)
        orm[py0:py0 + cell, px0:px0 + cell, 1] = np.clip(r_tile, 0.08, 0.96)
        orm[py0:py0 + cell, px0:px0 + cell, 2] = np.clip(m_tile, 0.0, 0.95)

    def solid_painted(hex_c, rough, metal, fx=8.0, fy=30.0, amp=0.055, seed=1):
        b = oriented_gouache_field(cell, cell, fx=fx, fy=fy, seed=seed)
        base = hex_to_srgb(hex_c)[None, None, :]
        rgb = np.clip(base * (1.0 + b[..., None] * amp), 0.0, 1.0)
        ao = np.clip(0.95 + b * 0.04, 0.85, 1.0)
        r = np.clip(np.full((cell, cell), rough, dtype=np.float32) - b * 0.03, 0.08, 0.96)
        m = np.full((cell, cell), metal, dtype=np.float32)
        return rgb, ao, r, m

    yy, xx = np.mgrid[0:cell, 0:cell].astype(np.float32) / cell

    # Row 0 (V 0.00-0.25): Infrastructure & Metals
    # (0,0) Meralco octagonal weathered concrete pole w/ subtle vertical formwork & MMDA band near bottom
    rgb, ao, r, m = solid_painted("#96948E", 0.84, 0.0, fx=28.0, fy=7.0, amp=0.06, seed=101)
    # Subtle concrete seam + horizontal hazard wrap hint along lower 18%
    seam = np.exp(-((xx * 4.0 % 1.0 - 0.5) * 24.0) ** 2) * 0.08
    rgb *= (1.0 - seam[..., None]); ao *= (1.0 - seam * 1.4)
    put_cell(0, 0, rgb, ao, r, m)

    # (1,0) Hot-dip galvanized steel cross-arm / pole hardware / AC cage
    rgb, ao, r, m = solid_painted("#828B94", 0.44, 0.72, fx=10.0, fy=22.0, amp=0.08, seed=102)
    put_cell(1, 0, rgb, ao, r, m)

    # (2,0) Top half: Glazed brown porcelain insulator; Bottom half: Transformer battleship-grey steel w/ fins
    rgb_p, ao_p, r_p, m_p = solid_painted("#5D382B", 0.24, 0.0, fx=6.0, fy=26.0, amp=0.09, seed=103)
    rgb_t, ao_t, r_t, m_t = solid_painted("#6D747C", 0.54, 0.45, fx=24.0, fy=8.0, amp=0.06, seed=104)
    # Insulator ribs on top half
    ribs = 0.5 + 0.5 * np.sin(yy * 28.0 * np.pi)
    rgb_p = np.clip(rgb_p * (0.88 + 0.20 * ribs[..., None]), 0.0, 1.0)
    ao_p = np.clip(0.75 + 0.25 * ribs, 0.60, 1.0)
    top_m = yy < 0.5
    put_cell(2, 0, np.where(top_m[..., None], rgb_p, rgb_t),
             np.where(top_m, ao_p, ao_t), np.where(top_m, r_p, r_t), np.where(top_m, m_p, m_t))

    # (3,0) Charcoal fluted cast-iron 1896 lamp & black telecom cable
    rgb, ao, r, m = solid_painted("#323740", 0.48, 0.68, fx=32.0, fy=6.0, amp=0.08, seed=105)
    flute = 0.5 + 0.5 * np.sin(xx * 24.0 * np.pi)
    rgb = np.clip(rgb * (0.85 + 0.25 * flute[..., None]), 0.0, 1.0)
    ao = np.clip(0.76 + 0.24 * flute, 0.65, 1.0)
    put_cell(3, 0, rgb, ao, r, m)

    # Row 1 (V 0.25-0.50): Stainless, Glass, Brass, AC
    # (0,1) Brushed stainless steel escaparate & bandehado trays
    rgb, ao, r, m = solid_painted("#BDC6CF", 0.30, 0.84, fx=5.0, fy=52.0, amp=0.07, seed=106)
    put_cell(0, 1, rgb, ao, r, m)

    # (1,1) Warm amber frosted glass / glowing capiz farol lantern core
    rgb, ao, r, m = solid_painted("#F2D799", 0.28, 0.0, fx=12.0, fy=12.0, amp=0.07, seed=107)
    # Subtle warm radial center glow
    rad = np.sqrt((xx - 0.5) ** 2 + (yy - 0.5) ** 2)
    glow = np.clip(1.0 - rad * 1.1, 0.0, 1.0)
    rgb = np.clip(rgb * (0.86 + 0.22 * glow[..., None]), 0.0, 1.0)
    put_cell(1, 1, rgb, ao, r, m)

    # (2,1) Aged brushed brass (farol ribs, padlocks, finials)
    rgb, ao, r, m = solid_painted("#BC964B", 0.36, 0.80, fx=7.0, fy=36.0, amp=0.08, seed=108)
    put_cell(2, 1, rgb, ao, r, m)

    # (3,1) Sun-yellowed Window AC housing + dark louver vents on right half
    rgb, ao, r, m = solid_painted("#CFC7B4", 0.58, 0.20, fx=10.0, fy=18.0, amp=0.06, seed=109)
    in_louv = (xx > 0.45) & (xx < 0.92) & (yy > 0.12) & (yy < 0.88)
    slats = (np.sin(yy * 46.0 * np.pi) > 0.15)
    vent_dark = hex_to_srgb("#353A42")[None, None, :]
    rgb = np.where((in_louv & slats)[..., None], vent_dark, rgb)
    ao = np.where(in_louv & slats, 0.45, ao)
    r = np.where(in_louv & slats, 0.72, r)
    put_cell(3, 1, rgb, ao, r, m)

    # Row 2 (V 0.50-0.75): Manila Street Plastics & Trapal
    # (0,2) Crimson monobloc / soda crate plastic
    rgb, ao, r, m = solid_painted("#B63B35", 0.46, 0.0, fx=10.0, fy=22.0, amp=0.065, seed=110)
    put_cell(0, 2, rgb, ao, r, m)

    # (1,2) Manila royal-blue monobloc / soda crate plastic
    rgb, ao, r, m = solid_painted("#3162A2", 0.46, 0.0, fx=10.0, fy=22.0, amp=0.065, seed=111)
    put_cell(1, 2, rgb, ao, r, m)

    # (2,2) Golden-yellow soda crate / municipal bin
    rgb, ao, r, m = solid_painted("#D09C32", 0.48, 0.0, fx=10.0, fy=22.0, amp=0.065, seed=112)
    put_cell(2, 2, rgb, ao, r, m)

    # (3,2) Woven royal-blue trapal tarpaulin + subtle blue/white canopy folds
    rgb, ao, r, m = solid_painted("#2A60A2", 0.55, 0.0, fx=8.0, fy=18.0, amp=0.08, seed=113)
    weave = 0.5 + 0.5 * np.sin(xx * 90.0 * np.pi) * np.sin(yy * 90.0 * np.pi)
    fold = 0.5 + 0.5 * np.sin((xx * 2.2 + yy * 0.6) * 2.0 * np.pi)
    rgb = np.clip(rgb * (0.90 + 0.12 * fold[..., None] + 0.04 * weave[..., None]), 0.0, 1.0)
    # Optional clean off-white stripe along bottom quarter for striped awnings
    stripe = (yy > 0.75)
    w_col = hex_to_srgb("#DFD9CC")[None, None, :] * (0.92 + 0.10 * fold[..., None])
    rgb = np.where(stripe[..., None], w_col, rgb)
    put_cell(3, 2, rgb, ao, r, m)

    # Row 3 (V 0.75-1.00): 1896 Wood, Barrels, Terracotta & Paper
    # (0,3) Coopered oak barrel staves + 2 dark iron hoop bands
    rgb, ao, r, m = solid_painted("#845E3E", 0.74, 0.0, fx=38.0, fy=6.0, amp=0.09, seed=114)
    stave_gap = np.exp(-(((xx * 8.0) % 1.0 - 0.5) * 26.0) ** 2)
    rgb = rgb * (1.0 - stave_gap[..., None] * 0.35) + hex_to_srgb("#4A3224")[None, None, :] * (stave_gap[..., None] * 0.35)
    ao = np.clip(ao - stave_gap * 0.35, 0.45, 1.0)
    hoop = ((yy > 0.16) & (yy < 0.25)) | ((yy > 0.75) & (yy < 0.84))
    rgb = np.where(hoop[..., None], hex_to_srgb("#373B42")[None, None, :], rgb)
    r = np.where(hoop, 0.50, r)
    m = np.where(hoop, 0.68, m)
    put_cell(0, 3, rgb, ao, r, m)

    # (1,3) Stenciled ESCOLTA 1896 wooden printing crate planks
    rgb, ao, r, m = solid_painted("#987552", 0.78, 0.0, fx=6.0, fy=36.0, amp=0.08, seed=115)
    plank_gap = np.exp(-(((yy * 5.0) % 1.0 - 0.5) * 28.0) ** 2)
    rgb = rgb * (1.0 - plank_gap[..., None] * 0.38) + hex_to_srgb("#553B2B")[None, None, :] * (plank_gap[..., None] * 0.38)
    ao = np.clip(ao - plank_gap * 0.35, 0.48, 1.0)
    # Crisp dark ink stencil on wooden crate planks
    im_crate = Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im_crate)
    f_st = ImageFont.truetype(os.path.join(FONTS_DIR, "impact.ttf"), 56)
    dr.text((cell // 2, cell // 2 - 36), "ESCOLTA", fill=(54, 40, 30), anchor="mm", font=f_st)
    dr.text((cell // 2, cell // 2 + 36), "1896 · MLA", fill=(54, 40, 30), anchor="mm", font=f_st)
    rgb = np.asarray(im_crate, dtype=np.float32) / 255.0
    put_cell(1, 3, rgb, ao, r, m)

    # (2,3) Terracotta paso clay pot w/ chalky mineral rim salt crust near top
    rgb, ao, r, m = solid_painted("#B36143", 0.80, 0.0, fx=8.0, fy=22.0, amp=0.075, seed=116)
    salt = np.exp(-((yy - 0.14) * 14.0) ** 2) * np.clip(0.55 + oriented_gouache_field(cell, cell, 12, 12, 117) * 0.55, 0.0, 1.0)
    rgb = rgb * (1.0 - salt[..., None] * 0.55) + hex_to_srgb("#D6CFC2")[None, None, :] * (salt[..., None] * 0.55)
    r = np.clip(r + salt * 0.12, 0.72, 0.94)
    put_cell(2, 3, rgb, ao, r, m)

    # (3,3) Newsprint paper bundles / off-white plastic monobloc / woven bayong
    rgb, ao, r, m = solid_painted("#D5CEBC", 0.72, 0.0, fx=8.0, fy=24.0, amp=0.05, seed=118)
    put_cell(3, 3, rgb, ao, r, m)

    bc_1k = downsample_box_srgb(bc, factor=2)
    orm_512 = downsample_box_linear(orm, factor=4)
    save_rgb_png(bc_1k, os.path.join(OUT_DIR, "T_BRANCH_MicroProps_1896_2026_BC.png"))
    save_rgb_png(orm_512, os.path.join(OUT_DIR, "T_BRANCH_MicroProps_1896_2026_ORM.png"))
    print(f"[ATLAS] T_BRANCH_MicroProps_1896_2026: BC={bc_1k.shape[:2]} ORM={orm_512.shape[:2]}")


# ---------------------------------------------------------------------------
# 4. T_BRANCH_Weathering_Decals (1024 RGBA BC+A, 512 OpenGL N)
# ---------------------------------------------------------------------------
def build_weathering_decals_atlas():
    S = 2048  # 2x supersampled -> 1024 RGBA BC+A, 512 OpenGL N
    bc = np.zeros((S, S, 4), dtype=np.float32)  # RGBA
    height = np.full((S, S), 0.5, dtype=np.float32)

    def uv_box(u0, v0, u1, v1):
        # Convert UV (V=0 bottom..1 top) to Pillow pixel slice (row 0 = top)
        x0, x1 = int(round(u0 * S)), int(round(u1 * S))
        y0, y1 = int(round((1.0 - v1) * S)), int(round((1.0 - v0) * S))
        return x0, y0, x1, y1

    # --- ROW 3 (V 0.72 - 1.00): 5 Tapered Habagat Monsoon Rain-Streak Ribbons ---
    for i in range(5):
        x0, y0, x1, y1 = uv_box(i * 0.20, 0.72, (i + 1) * 0.20, 1.00)
        bh, bw = y1 - y0, x1 - x0
        yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
        u = xx / bw
        v = yy / bh  # 0 at top ledge -> 1 at bottom tapered tip
        n_v = oriented_gouache_field(bh, bw, fx=26.0, fy=4.0, seed=200 + i)
        # 3-4 tapered painterly runoff ribbons widest at top
        rng = np.random.default_rng(300 + i)
        alpha = np.zeros((bh, bw), dtype=np.float32)
        for s_idx in range(3 + (i % 2)):
            cx = rng.uniform(0.18, 0.82)
            w_top = rng.uniform(0.06, 0.13)
            length = rng.uniform(0.55, 0.90)
            wobble = 0.025 * np.sin(v * rng.uniform(5.0, 9.0) + rng.uniform(0, 6.28))
            half_w = w_top * np.clip(1.0 - (v / length) ** 1.25, 0.0, 1.0)
            d = np.abs(u - (cx + wobble))
            rib = np.clip(1.0 - d / np.maximum(half_w, 1e-4), 0.0, 1.0) ** 0.75
            rib *= np.clip((length - v) / 0.15, 0.0, 1.0) * np.clip(v / 0.05, 0.0, 1.0)
            alpha = np.maximum(alpha, rib)
        alpha = np.clip(alpha * (0.76 + 0.24 * (n_v * 0.5 + 0.5)), 0.0, 0.88)
        # Keep clean transparent border
        border = (u > 0.04) & (u < 0.96) & (v > 0.02) & (v < 0.96)
        alpha *= border
        core_col = hex_to_srgb("#4A4540" if i < 3 else "#464B54")[None, None, :]
        edge_bleach = hex_to_srgb("#C7BFA8")[None, None, :]
        # Slightly warm-dark center, subtle bleached edge
        col = core_col * (0.85 + 0.15 * n_v[..., None])
        bc[y0:y1, x0:x1, :3] = np.clip(col, 0.0, 1.0)
        bc[y0:y1, x0:x1, 3] = alpha

    # --- ROW 2 (V 0.44 - 0.72): 4 Sharp 3px-Sunlit-Lipped Peeling Plaster Patches ---
    peel_specs = [
        (0.00, 0.25, "ladrillo", "#964C35", "#C7BBA6", "#DFD0B7"),
        (0.25, 0.50, "adobe",    "#8E7E6E", "#6C5B4D", "#DBCBB0"),
        (0.50, 0.75, "chb_a",    "#7A7E85", "#585D66", "#D2C9B8"),
        (0.75, 1.00, "chb_b",    "#757980", "#555A63", "#CEC6B6"),
    ]
    for idx, (u0, u1, kind, sub_hx, mort_hx, lip_hx) in enumerate(peel_specs):
        x0, y0, x1, y1 = uv_box(u0, 0.44, u1, 0.72)
        bh, bw = y1 - y0, x1 - x0
        yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
        u, v = xx / bw, yy / bh
        # Organic map-like jagged plaster tear silhouette!
        ang = np.arctan2(v - 0.5, u - 0.5)
        rad = np.sqrt(((u - 0.5) / 0.38) ** 2 + ((v - 0.5) / 0.36) ** 2)
        n_edge = oriented_gouache_field(bh, bw, fx=7.0, fy=7.0, seed=410 + idx)
        r_jagged = 0.86 + 0.14 * np.sin(ang * 3.0 + idx * 1.4) + 0.09 * np.cos(ang * 5.0 - idx) + 0.12 * n_edge
        sdf = r_jagged - rad  # >0 inside peeled masonry cavity, ~0 at torn plaster lip!

        # Crisp substrate pattern (brick / adobe / CHB)
        sub_c = hex_to_srgb(sub_hx)[None, None, :]
        mort_c = hex_to_srgb(mort_hx)[None, None, :]
        lip_c = hex_to_srgb(lip_hx)[None, None, :]
        brush = oriented_gouache_field(bh, bw, fx=10.0, fy=24.0, seed=420 + idx)

        if kind == "ladrillo":
            rows_n, cols_n = 9.0, 4.5
        elif kind == "adobe":
            rows_n, cols_n = 5.0, 2.8
        else:
            rows_n, cols_n = 6.0, 3.2
        ri = np.floor(v * rows_n)
        u_shift = (u * cols_n + (ri % 2) * 0.5) % 1.0
        v_cell = (v * rows_n) % 1.0
        is_mort = (u_shift < 0.065) | (u_shift > 0.935) | (v_cell < 0.10) | (v_cell > 0.90)
        # Per-brick color variation
        b_hash = np.sin(ri * 12.9898 + np.floor(u * cols_n + (ri % 2) * 0.5) * 78.233) * 43758.5453
        b_var = (b_hash - np.floor(b_hash) - 0.5) * 0.14
        sub_rgb = np.where(is_mort[..., None], mort_c, np.clip(sub_c * (1.0 + b_var[..., None] + brush[..., None] * 0.06), 0.0, 1.0))

        # Cast crisp 4px warm/cool drop-shadow from top-left torn plaster rim onto recessed brick!
        sdf_shift = np.roll(np.roll(sdf, 8, axis=0), 8, axis=1)
        drop_sh = np.clip((0.0 - sdf_shift) / 0.10, 0.0, 1.0) * (sdf > 0.0)
        sh_col = hex_to_srgb("#4A352A" if idx < 2 else "#3F4558")[None, None, :]
        sub_rgb = sub_rgb * (1.0 - drop_sh[..., None] * 0.55) + sh_col * (drop_sh[..., None] * 0.55)

        # Crisp 3px sunlit torn plaster lip along bottom/right rim (sdf in [-0.045..0.025])!
        lip_mask = (sdf > -0.055) & (sdf <= 0.015)
        sun_boost = np.clip(0.55 + 0.45 * ((u - 0.5) * 0.7 + (v - 0.5) * 0.9), 0.25, 1.0)
        lip_rgb = np.clip(lip_c * (0.95 + 0.18 * sun_boost[..., None]), 0.0, 1.0)

        col = np.where(lip_mask[..., None], lip_rgb, sub_rgb)
        # Sharp crisp alpha cutoff (ZERO blurry fade!)
        alpha = np.clip((sdf + 0.055) / 0.018, 0.0, 1.0)
        # Height for decal Normal map: plaster lip raised (0.85), recessed bricks (0.28), mortar (0.14)
        h_patch = np.where(lip_mask, 0.85, np.where(sdf > 0.0, np.where(is_mort, 0.14, 0.30), 0.50))

        bc[y0:y1, x0:x1, :3] = col
        bc[y0:y1, x0:x1, 3] = alpha
        height[y0:y1, x0:x1] = h_patch

    # --- ROW 1 (V 0.20 - 0.44): Asphalt Trench Patches A/B, Oil Drips, Kanal Grate ---
    # (1A, 1B) Asphalt Utility Trench Patches
    for idx, (u0, u1) in enumerate([(0.00, 0.25), (0.25, 0.50)]):
        x0, y0, x1, y1 = uv_box(u0, 0.20, u1, 0.44)
        bh, bw = y1 - y0, x1 - x0
        yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
        u, v = xx / bw, yy / bh
        n_p = oriented_gouache_field(bh, bw, fx=10.0, fy=10.0, seed=500 + idx)
        # Trapezoidal/rectangular utility cut with dark bitumen tar border
        skew = (v - 0.5) * (0.08 if idx == 1 else 0.02)
        in_x = np.minimum((u - (0.10 + skew)) / 0.03, (0.90 + skew - u) / 0.03)
        in_y = np.minimum((v - 0.12) / 0.03, (0.88 - v) / 0.03)
        sdf = np.minimum(in_x, in_y) + n_p * 0.22
        alpha = np.clip(sdf, 0.0, 1.0)
        seam_ring = (sdf > 0.0) & (sdf < 0.75)
        tarmac = hex_to_srgb("#4A4F57")[None, None, :] * (1.0 + n_p[..., None] * 0.07)
        tar = hex_to_srgb("#2F333B")[None, None, :]
        bc[y0:y1, x0:x1, :3] = np.clip(np.where(seam_ring[..., None], tar, tarmac), 0.0, 1.0)
        bc[y0:y1, x0:x1, 3] = alpha * 0.92
        height[y0:y1, x0:x1] = np.where(seam_ring, 0.35, np.where(alpha > 0.5, 0.56, 0.50))

    # (1C) Glossy Jeepney Diesel/Oil Drip Puddle Cluster (U 0.50-0.75)
    x0, y0, x1, y1 = uv_box(0.50, 0.20, 0.75, 0.44)
    bh, bw = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    u, v = xx / bw, yy / bh
    n_o = oriented_gouache_field(bh, bw, fx=8.0, fy=8.0, seed=520)
    blobs = np.zeros((bh, bw), dtype=np.float32)
    for cx, cy, rx, ry in [(0.45, 0.48, 0.26, 0.20), (0.68, 0.38, 0.14, 0.11), (0.30, 0.66, 0.12, 0.09), (0.62, 0.70, 0.09, 0.08)]:
        d = np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)
        blobs = np.maximum(blobs, np.clip(1.05 - d + n_o * 0.15, 0.0, 1.0))
    oil_col = hex_to_srgb("#333640")[None, None, :] * (0.90 + 0.16 * n_o[..., None])
    # Subtle iridescent diesel sheen rim
    sheen = np.clip((blobs - 0.45) * 1.5, 0.0, 1.0) * 0.12
    oil_col[..., 2] = np.clip(oil_col[..., 2] + sheen, 0.0, 1.0)
    bc[y0:y1, x0:x1, :3] = np.clip(oil_col, 0.0, 1.0)
    bc[y0:y1, x0:x1, 3] = np.clip(blobs * 0.85, 0.0, 0.86)

    # (1D) Deep Shadowed Kanal Storm-Drain Grate (U 0.75-1.00)
    x0, y0, x1, y1 = uv_box(0.75, 0.20, 1.00, 0.44)
    bh, bw = y1 - y0, x1 - x0
    im_k = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im_k)
    pad = int(bw * 0.06)
    # Precast concrete collar frame
    dr.rounded_rectangle([pad, pad, bw - pad, bh - pad], radius=14, fill=(142, 140, 134, 255), outline=(92, 90, 88, 255), width=6)
    # Deep shadowed culvert opening
    ip = int(bw * 0.14)
    dr.rectangle([ip, ip, bw - ip, bh - ip], fill=(28, 31, 38, 255))
    # Heavy 45mm transverse cast-iron bars (8 bold bars -> zero moire!)
    n_bars = 8
    inner_w = bw - 2 * ip
    bar_step = inner_w / n_bars
    for bi in range(n_bars):
        bx0 = int(ip + bi * bar_step + bar_step * 0.22)
        bx1 = int(ip + (bi + 1) * bar_step - bar_step * 0.22)
        dr.rectangle([bx0, ip - 4, bx1, bh - ip + 4], fill=(64, 68, 76, 255))
        dr.rectangle([bx0, ip - 4, bx0 + 5, bh - ip + 4], fill=(104, 108, 118, 255))  # bevel highlight
    # Center cross spine bar
    dr.rectangle([ip, bh // 2 - 10, bw - ip, bh // 2 + 10], fill=(68, 72, 80, 255))
    arr_k = np.asarray(im_k, dtype=np.float32) / 255.0
    bc[y0:y1, x0:x1] = arr_k
    # Height for kanal normal
    k_h = np.where(arr_k[..., 3] < 0.5, 0.50, np.where(arr_k[..., 0] < 0.18, 0.10, 0.72))
    height[y0:y1, x0:x1] = k_h

    # --- ROW 0 (V 0.00 - 0.20): Worn Crosswalk Bars + Site A & Site B Tactical Ground Stencils ---
    # (0A) Worn Thermoplastic Manila Crosswalk Bars (U 0.00-0.40)
    x0, y0, x1, y1 = uv_box(0.00, 0.00, 0.40, 0.20)
    bh, bw = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    u, v = xx / bw, yy / bh
    wear = oriented_gouache_field(bh, bw, fx=6.0, fy=32.0, seed=550)
    # 3 crisp parallel horizontal thermoplastic bars with tire-track wear across middle
    bar_m = ((v > 0.08) & (v < 0.30)) | ((v > 0.39) & (v < 0.61)) | ((v > 0.70) & (v < 0.92))
    bar_m = bar_m & (u > 0.04) & (u < 0.96)
    tire_fade = 1.0 - 0.42 * np.exp(-((u - 0.35) * 6.5) ** 2) - 0.38 * np.exp(-((u - 0.68) * 6.5) ** 2)
    a_cw = np.where(bar_m, np.clip(tire_fade * (0.82 + 0.28 * wear), 0.18, 0.95), 0.0)
    bc[y0:y1, x0:x1, :3] = hex_to_srgb("#D1CCC0")[None, None, :]
    bc[y0:y1, x0:x1, 3] = a_cw

    # (0B & 0C) Crisp Site A & Site B Tactical Ground Paint Stencils!
    for label, u0, u1, hex_col, seed in [
        ("A", 0.40, 0.70, "#E2C37B", 560),
        ("B", 0.70, 1.00, "#E5BD3A", 570),
    ]:
        x0, y0, x1, y1 = uv_box(u0, 0.00, u1, 0.20)
        bh, bw = y1 - y0, x1 - x0
        im_s = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im_s)
        c255 = tuple(int(c * 255) for c in hex_to_srgb(hex_col)) + (255,)
        # Crisp VALORANT tactical corner brackets around bold Site letter!
        m = 36
        L = 88
        tk = 18
        for (px, py, dx, dy) in [(m, m, 1, 1), (bw - m, m, -1, 1), (m, bh - m, 1, -1), (bw - m, bh - m, -1, -1)]:
            dr.rectangle([min(px, px + dx * L), min(py, py + dy * tk), max(px, px + dx * L), max(py, py + dy * tk)], fill=c255)
            dr.rectangle([min(px, px + dx * tk), min(py, py + dy * L), max(px, px + dx * tk), max(py, py + dy * L)], fill=c255)
        f_big = ImageFont.truetype(os.path.join(FONTS_DIR, "impact.ttf"), int(bh * 0.64))
        f_sub = ImageFont.truetype(os.path.join(FONTS_DIR, "arialbd.ttf"), int(bh * 0.11))
        dr.text((bw // 2, int(bh * 0.44)), label, fill=c255, anchor="mm", font=f_big)
        dr.text((bw // 2, int(bh * 0.84)), f"SITE {label}", fill=(238, 234, 224, 255), anchor="mm", font=f_sub)
        arr_s = np.asarray(im_s, dtype=np.float32) / 255.0
        # Subtle asphalt road-scuff alpha wear so stencil looks genuinely painted on street!
        scuff = oriented_gouache_field(bh, bw, fx=14.0, fy=14.0, seed=seed)
        arr_s[..., 3] *= np.clip(0.84 + 0.28 * scuff, 0.45, 0.96)
        bc[y0:y1, x0:x1] = arr_s

    # Downsample BC (1024 RGBA) with RGB dilation so zero dark mipmap fringes!
    bc_u8_2k = np.clip(np.round(bc * 255.0), 0, 255).astype(np.uint8)
    bc_dil_2k = dilate_rgba_colors(bc_u8_2k, iterations=8).astype(np.float32) / 255.0
    bc_1k_rgb = downsample_box_srgb(bc_dil_2k[..., :3], factor=2)
    bc_1k_a = downsample_box_linear(bc[..., 3], factor=2)
    bc_1k = np.concatenate([bc_1k_rgb, bc_1k_a[..., None]], axis=-1)
    # Re-dilate at 1024 for clean ASTC 5x5 blocks!
    bc_1k_u8 = dilate_rgba_colors(np.clip(np.round(bc_1k * 255.0), 0, 255).astype(np.uint8), iterations=6)
    Image.fromarray(bc_1k_u8, mode="RGBA").save(os.path.join(OUT_DIR, "T_BRANCH_Weathering_Decals_BC.png"), format="PNG", optimize=True)

    # Normal map (512 OpenGL Y+) from decal height field
    h_512 = downsample_box_linear(height, factor=4)
    n_512 = height_to_opengl_normal(h_512, strength=3.2, wrap_x=False, wrap_y=False)
    save_rgb_png(n_512, os.path.join(OUT_DIR, "T_BRANCH_Weathering_Decals_N.png"))
    print(f"[ATLAS] T_BRANCH_Weathering_Decals: BC=1024x1024 RGBA, N=512x512 OpenGL")


# ---------------------------------------------------------------------------
# 5. T_BRANCH_Signage_Master (1024 BC, 512 ORM — Real Windows TTF Fonts, ZERO Bfont!)
# ---------------------------------------------------------------------------
def build_signage_master_atlas():
    S = 2048  # 2x supersampled -> 1024 BC, 512 ORM
    im = Image.new("RGB", (S, S), (45, 42, 40))
    dr = ImageDraw.Draw(im)
    orm = np.zeros((S, S, 3), dtype=np.float32)
    orm[..., 0] = 0.92  # AO
    orm[..., 1] = 0.65  # Roughness
    orm[..., 2] = 0.0   # Metallic

    def fnt(name, px):
        return ImageFont.truetype(os.path.join(FONTS_DIR, name), px)

    def uv_px(u0, v0, u1, v1):
        return int(round(u0 * S)), int(round((1.0 - v1) * S)), int(round(u1 * S)), int(round((1.0 - v0) * S))

    def set_orm(x0, y0, x1, y1, ao_v, r_v, m_v):
        orm[y0:y1, x0:x1, 0] = ao_v
        orm[y0:y1, x0:x1, 1] = r_v
        orm[y0:y1, x0:x1, 2] = m_v

    def add_bevel_frame(x0, y0, x1, y1, frame_col, hi_col, sh_col, border=16):
        dr.rectangle([x0, y0, x1, y1], fill=frame_col)
        dr.line([(x0 + 2, y0 + 2), (x1 - 2, y0 + 2)], fill=hi_col, width=5)
        dr.line([(x0 + 2, y0 + 2), (x0 + 2, y1 - 2)], fill=hi_col, width=5)
        dr.line([(x0 + 2, y1 - 2), (x1 - 2, y1 - 2)], fill=sh_col, width=6)
        dr.line([(x1 - 2, y0 + 2), (x1 - 2, y1 - 2)], fill=sh_col, width=6)
        # Inner AO groove inside frame
        orm[y0:y0 + border, x0:x1, 0] = 0.72
        orm[y1 - border:y1, x0:x1, 0] = 0.68
        orm[y0:y1, x0:x0 + border, 0] = 0.72
        orm[y0:y1, x1 - border:x1, 0] = 0.68

    def draw_grommets(x0, y0, x1, y1, inset=30, r=11, col=(198, 158, 76)):
        for gx, gy in [(x0 + inset, y0 + inset), (x1 - inset, y0 + inset), (x0 + inset, y1 - inset), (x1 - inset, y1 - inset)]:
            dr.ellipse([gx - r, gy - r, gx + r, gy + r], fill=col, outline=(62, 46, 22), width=3)
            dr.ellipse([gx - r // 3, gy - r // 3, gx + r // 3, gy + r // 3], fill=(42, 34, 24))
            orm[max(0, gy - r):min(S, gy + r), max(0, gx - r):min(S, gx + r), 1] = 0.30
            orm[max(0, gy - r):min(S, gy + r), max(0, gx - r):min(S, gx + r), 2] = 0.85

    # --- 1. LRT-1 CARRIEDO (U 0.00-0.62, V 0.80-1.00) ---
    x0, y0, x1, y1 = uv_px(0.00, 0.80, 0.62, 1.00)
    bh, bw = y1 - y0, x1 - x0
    set_orm(x0, y0, x1, y1, 0.94, 0.40, 0.32)
    dr.rectangle([x0, y0, x1, y1], fill=(28, 60, 120))
    # Subtle painted steel corrugation ribs
    for ry in range(y0 + 36, y1 - 36, 28):
        dr.line([(x0, ry), (x1, ry)], fill=(22, 49, 102), width=3)
        dr.line([(x0, ry + 3), (x1, ry + 3)], fill=(38, 74, 140), width=2)
    # Iconic LRT-1 Safety Yellow top & bottom flange rails!
    dr.rectangle([x0, y0, x1, y0 + 34], fill=(232, 185, 35))
    dr.rectangle([x0, y1 - 34, x1, y1], fill=(232, 185, 35))
    dr.line([(x0, y0 + 34), (x1, y0 + 34)], fill=(18, 38, 78), width=5)
    dr.line([(x0, y1 - 35), (x1, y1 - 35)], fill=(18, 38, 78), width=5)
    dr.text(((x0 + x1) // 2 + 4, (y0 + y1) // 2 + 4), "LRT-1 CARRIEDO", fill=(16, 32, 68), anchor="mm", font=fnt("arialbd.ttf", 128))
    dr.text(((x0 + x1) // 2, (y0 + y1) // 2), "LRT-1 CARRIEDO", fill=(244, 242, 236), anchor="mm", font=fnt("arialbd.ttf", 128))

    # --- 2. QUIAPO UNDERPASS (U 0.62-1.00, V 0.80-1.00) ---
    x0, y0, x1, y1 = uv_px(0.62, 0.80, 1.00, 1.00)
    set_orm(x0, y0, x1, y1, 0.90, 0.78, 0.0)
    add_bevel_frame(x0, y0, x1, y1, (52, 58, 68), (84, 92, 104), (32, 36, 44), border=14)
    dr.rectangle([x0 + 16, y0 + 16, x1 - 16, y1 - 16], fill=(54, 60, 70))
    dr.text(((x0 + x1) // 2, y0 + 135), "QUIAPO", fill=(236, 238, 236), anchor="mm", font=fnt("bahnschrift.ttf", 110))
    dr.text(((x0 + x1) // 2, y0 + 255), "UNDERPASS", fill=(236, 238, 236), anchor="mm", font=fnt("bahnschrift.ttf", 102))
    # Subtle yellow safety line + down-stair chevron
    dr.rectangle([x0 + 50, y1 - 56, x1 - 50, y1 - 44], fill=(220, 178, 42))

    # --- 3. IMPRENTA (U 0.00-0.50, V 0.60-0.80) ---
    x0, y0, x1, y1 = uv_px(0.00, 0.60, 0.50, 0.80)
    set_orm(x0, y0, x1, y1, 0.92, 0.72, 0.0)
    add_bevel_frame(x0, y0, x1, y1, (68, 42, 27), (108, 70, 46), (36, 22, 14), border=26)
    dr.rectangle([x0 + 28, y0 + 28, x1 - 28, y1 - 28], fill=(228, 213, 184))
    dr.rectangle([x0 + 44, y0 + 44, x1 - 44, y1 - 44], outline=(78, 50, 32), width=5)
    # Carved colonial serif typography (Georgia Bold — zero Bfont!)
    dr.text(((x0 + x1) // 2 + 4, (y0 + y1) // 2 + 4), "IMPRENTA", fill=(168, 152, 126), anchor="mm", font=fnt("georgiab.ttf", 142))
    dr.text(((x0 + x1) // 2, (y0 + y1) // 2), "IMPRENTA", fill=(42, 28, 19), anchor="mm", font=fnt("georgiab.ttf", 142))
    draw_grommets(x0, y0, x1, y1, inset=62, r=9)

    # --- 4. KARINDERYA (U 0.50-1.00, V 0.60-0.80) ---
    x0, y0, x1, y1 = uv_px(0.50, 0.60, 1.00, 0.80)
    set_orm(x0, y0, x1, y1, 0.92, 0.56, 0.14)
    add_bevel_frame(x0, y0, x1, y1, (140, 47, 43), (186, 82, 74), (82, 26, 24), border=20)
    dr.rectangle([x0 + 22, y0 + 22, x1 - 22, y1 - 22], fill=(234, 223, 201))
    dr.rectangle([x0 + 34, y0 + 34, x1 - 34, y0 + 62], fill=(140, 47, 43))
    dr.rectangle([x0 + 34, y1 - 62, x1 - 34, y1 - 34], fill=(140, 47, 43))
    dr.text(((x0 + x1) // 2 + 5, (y0 + y1) // 2 + 5), "KARINDERYA", fill=(195, 178, 150), anchor="mm", font=fnt("impact.ttf", 156))
    dr.text(((x0 + x1) // 2, (y0 + y1) // 2), "KARINDERYA", fill=(140, 47, 43), anchor="mm", font=fnt("impact.ttf", 156))

    # --- 5. BOTICA (U 0.00-0.34, V 0.40-0.60) ---
    x0, y0, x1, y1 = uv_px(0.00, 0.40, 0.34, 0.60)
    set_orm(x0, y0, x1, y1, 0.90, 0.62, 0.18)
    add_bevel_frame(x0, y0, x1, y1, (54, 34, 24), (96, 62, 42), (30, 18, 12), border=22)
    dr.rectangle([x0 + 28, y0 + 28, x1 - 28, y1 - 28], outline=(224, 190, 114), width=5)
    dr.text(((x0 + x1) // 2 + 3, (y0 + y1) // 2 + 3), "BOTICA", fill=(28, 16, 10), anchor="mm", font=fnt("timesbd.ttf", 142))
    dr.text(((x0 + x1) // 2, (y0 + y1) // 2), "BOTICA", fill=(232, 201, 126), anchor="mm", font=fnt("timesbd.ttf", 142))

    def draw_right_arrow(cx, cy, length=54, height=34, fill=(242, 238, 228)):
        """Crisp geometric vector arrow polygon (ZERO missing-glyph tofu squares!)."""
        sh_h = max(4, height // 5)
        x_l = cx - length // 2
        x_r = cx + length // 2
        x_head = x_r - int(length * 0.42)
        pts = [
            (x_l, cy - sh_h), (x_head, cy - sh_h), (x_head, cy - height // 2),
            (x_r, cy),
            (x_head, cy + height // 2), (x_head, cy + sh_h), (x_l, cy + sh_h),
        ]
        dr.polygon(pts, fill=fill)

    # --- 6. SASTRERIA (U 0.34-0.68, V 0.40-0.60) ---
    x0, y0, x1, y1 = uv_px(0.34, 0.40, 0.68, 0.60)
    set_orm(x0, y0, x1, y1, 0.92, 0.72, 0.0)
    add_bevel_frame(x0, y0, x1, y1, (70, 46, 30), (112, 76, 52), (38, 24, 16), border=20)
    dr.rectangle([x0 + 24, y0 + 24, x1 - 24, y1 - 24], fill=(223, 206, 174))
    dr.rectangle([x0 + 38, y0 + 38, x1 - 38, y1 - 38], outline=(78, 52, 34), width=4)
    dr.text(((x0 + x1) // 2 + 3, (y0 + y1) // 2 + 3), "SASTRERIA", fill=(172, 156, 128), anchor="mm", font=fnt("georgiab.ttf", 82))
    dr.text(((x0 + x1) // 2, (y0 + y1) // 2), "SASTRERIA", fill=(46, 32, 22), anchor="mm", font=fnt("georgiab.ttf", 82))

    # --- 7. BAWAL TUMAWID (U 0.68-1.00, V 0.40-0.60) ---
    x0, y0, x1, y1 = uv_px(0.68, 0.40, 1.00, 0.60)
    set_orm(x0, y0, x1, y1, 0.94, 0.42, 0.44)
    dr.rectangle([x0, y0, x1, y1], fill=(223, 172, 38))
    dr.rectangle([x0 + 18, y0 + 18, x1 - 18, y1 - 18], outline=(31, 33, 38), width=12)
    dr.text(((x0 + x1) // 2, y0 + 140), "BAWAL", fill=(31, 33, 38), anchor="mm", font=fnt("impact.ttf", 136))
    dr.text(((x0 + x1) // 2, y0 + 275), "TUMAWID", fill=(31, 33, 38), anchor="mm", font=fnt("impact.ttf", 122))
    draw_grommets(x0, y0, x1, y1, inset=44, r=9, col=(90, 94, 102))

    # --- 8 & 9. CALLE ESCOLTA & PLAZA STA. CRUZ (Glossy Vitreous Prussian-Blue Enamel R=0.28!) ---
    for title, u0, u1 in [("CALLE ESCOLTA", 0.00, 0.50), ("PLAZA STA. CRUZ", 0.50, 1.00)]:
        x0, y0, x1, y1 = uv_px(u0, 0.20, u1, 0.40)
        set_orm(x0, y0, x1, y1, 0.94, 0.28, 0.12)  # Glossy vitreous porcelain enamel!
        dr.rectangle([x0, y0, x1, y1], fill=(28, 61, 115))
        dr.rounded_rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], radius=34, fill=(28, 61, 115), outline=(240, 235, 224), width=10)
        dr.rounded_rectangle([x0 + 32, y0 + 32, x1 - 32, y1 - 32], radius=24, outline=(240, 235, 224), width=3)
        fsize = 98 if len(title) < 14 else 88
        dr.text(((x0 + x1) // 2, (y0 + y1) // 2), title, fill=(242, 237, 226), anchor="mm", font=fnt("georgiab.ttf", fsize))
        draw_grommets(x0, y0, x1, y1, inset=54, r=12)
        # Authentic tiny chipped enamel rust corner speck!
        dr.ellipse([x1 - 58, y1 - 44, x1 - 24, y1 - 18], fill=(92, 50, 34))
        orm[y1 - 46:y1 - 16, x1 - 60:x1 - 22, 1] = 0.85

    # --- 10. A SITE PLAQUE (U 0.00-0.34, V 0.00-0.20) ---
    x0, y0, x1, y1 = uv_px(0.00, 0.00, 0.34, 0.20)
    set_orm(x0, y0, x1, y1, 0.93, 0.34, 0.12)
    dr.rectangle([x0, y0, x1, y1], fill=(28, 61, 115))
    dr.rounded_rectangle([x0 + 16, y0 + 16, x1 - 16, y1 - 16], radius=24, outline=(238, 224, 192), width=8)
    dr.text(((x0 + x1) // 2, y0 + 145), "A SITE", fill=(242, 214, 134), anchor="mm", font=fnt("georgiab.ttf", 136))
    dr.text(((x0 + x1) // 2 - 42, y0 + 285), "PLAZA 1896", fill=(242, 238, 228), anchor="mm", font=fnt("georgiab.ttf", 62))
    draw_right_arrow((x0 + x1) // 2 + 215, y0 + 286, length=60, height=36, fill=(242, 214, 134))
    draw_grommets(x0, y0, x1, y1, inset=44, r=9)

    # --- 11. B SITE PLAQUE (U 0.34-0.68, V 0.00-0.20) ---
    x0, y0, x1, y1 = uv_px(0.34, 0.00, 0.68, 0.20)
    set_orm(x0, y0, x1, y1, 0.93, 0.40, 0.30)
    dr.rectangle([x0, y0, x1, y1], fill=(28, 60, 120))
    dr.rectangle([x0, y0, x1, y0 + 26], fill=(232, 185, 35))
    dr.rectangle([x0, y1 - 26, x1, y1], fill=(232, 185, 35))
    dr.text(((x0 + x1) // 2, y0 + 145), "B SITE", fill=(242, 200, 48), anchor="mm", font=fnt("arialbd.ttf", 136))
    dr.text(((x0 + x1) // 2 - 44, y0 + 285), "LRT CARRIEDO", fill=(244, 242, 236), anchor="mm", font=fnt("bahnschrift.ttf", 64))
    draw_right_arrow((x0 + x1) // 2 + 225, y0 + 286, length=60, height=36, fill=(242, 200, 48))

    # --- 12 & 13. PANADERIA (top) & CARRIEDO ST. (bottom) (U 0.68-1.00, V 0.00-0.20) ---
    x0, y0, x1, y1 = uv_px(0.68, 0.10, 1.00, 0.20)
    set_orm(x0, y0, x1, y1, 0.91, 0.68, 0.0)
    add_bevel_frame(x0, y0, x1, y1, (140, 47, 43), (186, 86, 76), (82, 28, 24), border=12)
    dr.rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], fill=(224, 198, 146))
    dr.text(((x0 + x1) // 2, (y0 + y1) // 2), "PANADERIA", fill=(134, 42, 38), anchor="mm", font=fnt("impact.ttf", 98))

    x0, y0, x1, y1 = uv_px(0.68, 0.00, 1.00, 0.10)
    set_orm(x0, y0, x1, y1, 0.93, 0.36, 0.35)
    dr.rectangle([x0, y0, x1, y1], fill=(35, 83, 143))
    dr.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], outline=(242, 240, 234), width=6)
    dr.text(((x0 + x1) // 2 - 40, (y0 + y1) // 2), "CARRIEDO ST.", fill=(244, 242, 236), anchor="mm", font=fnt("arialbd.ttf", 64))
    draw_right_arrow((x0 + x1) // 2 + 230, (y0 + y1) // 2, length=52, height=30, fill=(244, 242, 236))

    # Add subtle hand-painted weathering brushwork across signage so it integrates with Manila world!
    arr = np.asarray(im, dtype=np.float32) / 255.0
    brush = oriented_gouache_field(S, S, fx=10.0, fy=30.0, seed=601)
    arr = np.clip(arr * (1.0 + brush[..., None] * 0.038), 0.0, 1.0)
    # Subtle sun-fade & edge dust
    dust = oriented_gouache_field(S, S, fx=18.0, fy=18.0, seed=602)
    orm[..., 1] = np.clip(orm[..., 1] + dust * 0.04, 0.22, 0.92)

    bc_1k = downsample_box_srgb(arr, factor=2)
    orm_512 = downsample_box_linear(orm, factor=4)
    save_rgb_png(bc_1k, os.path.join(OUT_DIR, "T_BRANCH_Signage_Master_BC.png"))
    save_rgb_png(orm_512, os.path.join(OUT_DIR, "T_BRANCH_Signage_Master_ORM.png"))
    print(f"[ATLAS] T_BRANCH_Signage_Master: BC=1024x1024 ORM=512x512 (real Windows TTF fonts!)")


# ---------------------------------------------------------------------------
# 6. T_Foliage_Manila_BC.png (512x512 RGBA, Clean Matte + 10px RGB Edge Dilation!)
# ---------------------------------------------------------------------------
def build_foliage_atlas():
    raw = load_srgb_img(SRC_FOLIAGE)  # 1024x1024 on pure #000000 bg
    h, w, _ = raw.shape
    qh, qw = h // 2, w // 2
    out_rgba = np.zeros((512, 512, 4), dtype=np.uint8)

    # Process each 2x2 quadrant independently: tight-fit inside 256x256 with safe 10px margin!
    for qy in range(2):
        for qx in range(2):
            sub = raw[qy * qh:(qy + 1) * qh, qx * qw:(qx + 1) * qw, :]
            # Clean alpha from pure #000000 background using max(RGB) + luminance
            cmax = sub.max(axis=-1)
            # Threshold cleanly: pure black bg is < 0.045; foliage shadows start >= 0.09
            a = np.clip((cmax - 0.045) / 0.075, 0.0, 1.0)
            # Find tight bounding box of leaf cluster
            ys, xs = np.where(a > 0.25)
            if len(ys) > 0:
                y0, y1 = max(0, int(ys.min()) - 4), min(qh, int(ys.max()) + 5)
                x0, x1 = max(0, int(xs.min()) - 4), min(qw, int(xs.max()) + 5)
                crop_rgb = sub[y0:y1, x0:x1, :]
                crop_a = a[y0:y1, x0:x1]
                # Un-premultiply dark edge pixels slightly so black bg never darkens fringes
                unpre = np.clip(crop_rgb / np.maximum(crop_a[..., None], 0.22), 0.0, 1.0)
                crop_rgb = np.where((crop_a > 0.15)[..., None], crop_rgb * 0.65 + unpre * 0.35, crop_rgb)
                crop_rgba = np.concatenate([crop_rgb, crop_a[..., None]], axis=-1)
                im_c = Image.fromarray(np.clip(np.round(crop_rgba * 255), 0, 255).astype(np.uint8), mode="RGBA")
                # Scale cleanly into 238x238 centered inside 256x256 (9px anti-bleed padding per side!)
                tw, th = im_c.size
                scale = min(238.0 / tw, 238.0 / th)
                nw, nh = max(1, int(round(tw * scale))), max(1, int(round(th * scale)))
                im_r = im_c.resize((nw, nh), Image.Resampling.LANCZOS)
                quad_im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
                quad_im.paste(im_r, ((256 - nw) // 2, (256 - nh) // 2))
                q_arr = np.asarray(quad_im, dtype=np.uint8)
                # Dilate RGB colors 10px into transparent border INSIDE this quadrant (zero black halos!)
                q_arr = dilate_rgba_colors(q_arr, iterations=10)
                out_rgba[qy * 256:(qy + 1) * 256, qx * 256:(qx + 1) * 256] = q_arr

    fill_pct = float((out_rgba[..., 3] > 128).mean()) * 100.0
    Image.fromarray(out_rgba, mode="RGBA").save(os.path.join(OUT_DIR, "T_Foliage_Manila_BC.png"), format="PNG", optimize=True)
    print(f"[FOLIAGE] T_Foliage_Manila_BC.png: 512x512 RGBA, opaque_fill={fill_pct:.1f}% (10px RGB edge-dilated!)")


# ---------------------------------------------------------------------------
# 7. Seamless 2:1 Painted Skybox (2048x1024) + HDR Specular Radiance Buffer (512x256)
# ---------------------------------------------------------------------------
def build_skybox_and_hdr_radiance():
    raw = load_srgb_img(SRC_SKY)  # 16:9 pure-sky painted Manila Bay golden-hour dusk
    rh, rw, _ = raw.shape

    # Locate sun bloom peak in source image
    luma_r = 0.2126 * raw[..., 0] + 0.7152 * raw[..., 1] + 0.0722 * raw[..., 2]
    # Search in middle band (avoiding top border)
    pk_idx = np.argmax(luma_r[:int(rh * 0.65), :])
    pk_y, pk_x = divmod(int(pk_idx), rw)
    print(f"[SKY] Source painted sky {rw}x{rh}, sun bloom peak at px=({pk_x},{pk_y}), frac=({pk_x/rw:.3f}, {pk_y/rh:.3f})")

    # Build exact 2:1 (2048x1024) Equirectangular Panorama:
    # Horizon equator = row 512 (v = 0.50).
    # Place source sun bloom nicely at elevation ~15-20 deg above horizon (row ~410-430)!
    # Map source rows [0 .. int(rh*0.58)] -> skybox upper hemisphere [0 .. 540] (zenith -> horizon glow)
    # and smoothly extend lower hemisphere [540 .. 1024] with warm horizon haze -> dusty sandstone/asphalt bounce!
    im_src = Image.fromarray(np.clip(np.round(raw * 255), 0, 255).astype(np.uint8))
    # Exact seamless horizontal overlap-crossfade ring: resize to (2048 + O), roll sun to center,
    # then blend right overlap into left overlap across the opposite seam (100% C1 continuous!)
    O = 200
    w_ov = 2048 + O
    im_w = im_src.resize((w_ov, int(round(rh * (w_ov / rw)))), Image.Resampling.LANCZOS)
    arr_w = np.asarray(im_w, dtype=np.float32) / 255.0
    sh = arr_w.shape[0]

    # Roll so sun bloom sits cleanly in the middle (away from the crossfade zone at edges!)
    sun_x_ov = int(round((pk_x / rw) * w_ov))
    centered = np.roll(arr_w, (w_ov // 2) - sun_x_ov, axis=1)

    left_o = centered[:, :O, :]        # cols [0 .. O-1]
    mid = centered[:, O:2048, :]       # cols [O .. 2047] (width 2048 - O)
    right_o = centered[:, 2048:, :]    # cols [2048 .. 2048+O-1] (width O)
    t_o = (0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, O, dtype=np.float32)))[None, :, None]
    blend_o = right_o * (1.0 - t_o) + left_o * t_o
    # mid ends at col 2047 -> seamlessly enters blend_o(right_o[0]=2048) -> exits blend_o(left_o[O-1]=O-1) -> wraps to mid[0]=O!
    seamless_ring = np.concatenate([mid, blend_o], axis=1)
    sky_h_arr = np.zeros((1024, 2048, 3), dtype=np.float32)

    # Upper sky + horizon (rows 0..544) mapped from source rows [0 .. int(sh*0.60)]
    src_cut = int(round(sh * 0.60))
    im_up = Image.fromarray(np.clip(np.round(seamless_ring[:src_cut] * 255), 0, 255).astype(np.uint8))
    up_544 = np.asarray(im_up.resize((2048, 544), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    sky_h_arr[:544] = up_544

    # Lower hemisphere (rows 544..1024): smooth atmospheric haze transition from horizon -> warm twilight bounce!
    hor_line = up_544[540:544].mean(axis=0, keepdims=True)  # 1x2048x3
    # Gently soften horizontal variation toward nadir so polar pinch is 100% invisible!
    hor_mean = hor_line.mean(axis=1, keepdims=True)
    nadir_col = hex_to_srgb("#594F5E")[None, None, :]  # warm dusty twilight sandstone/asphalt bounce
    mid_haze = hex_to_srgb("#A58478")[None, None, :]   # warm Manila Bay peach-taupe lower haze
    for r_i in range(544, 1024):
        t_dn = (r_i - 544) / float(1024 - 544)
        # Smooth horizontal homogenization as we approach nadir
        h_row = hor_line[0] * (1.0 - min(1.0, t_dn * 1.8)) + hor_mean[0] * min(1.0, t_dn * 1.8)
        c1 = h_row * (1.0 - min(1.0, t_dn * 2.2)) + mid_haze[0] * min(1.0, t_dn * 2.2)
        t2 = np.clip((t_dn - 0.25) / 0.75, 0.0, 1.0)
        t2s = t2 * t2 * (3.0 - 2.0 * t2)
        sky_h_arr[r_i] = c1 * (1.0 - t2s) + nadir_col[0] * t2s

    # Smooth the top zenith cap (rows 0..36) toward zenith mean so equirectangular pole never pinches!
    zen_mean = sky_h_arr[0:12].mean(axis=(0, 1), keepdims=True)
    for r_i in range(44):
        t_z = r_i / 44.0
        wz = t_z * t_z * (3.0 - 2.0 * t_z)
        sky_h_arr[r_i] = zen_mean[0] * (1.0 - wz) + sky_h_arr[r_i] * wz

    seam_err = float(np.abs(sky_h_arr[:, 0, :] - sky_h_arr[:, -1, :]).max())
    p_sky = os.path.join(OUT_DIR, "T_Sky_ManilaDusk_Painted.png")
    save_rgb_png(sky_h_arr, p_sky)

    # Measure exact sun bloom peak in final 2048x1024 equirectangular skybox!
    sky_l = 0.2126 * sky_h_arr[..., 0] + 0.7152 * sky_h_arr[..., 1] + 0.0722 * sky_h_arr[..., 2]
    s_idx = np.argmax(sky_l[:512, :])
    sy_pk, sx_pk = divmod(int(s_idx), 2048)
    u_sun = sx_pk / 2048.0
    elev_deg = (0.5 - sy_pk / 1024.0) * 180.0
    print(f"[SKY] T_Sky_ManilaDusk_Painted.png (2048x1024) seam_max_err={seam_err:.4f} | "
          f"sun_peak u={u_sun:.3f} (px {sx_pk},{sy_pk}), elev={elev_deg:.1f} deg")

    # Derive 512x256 Linear HDR Specular Environment Map (Riot Brandon Wang method!)
    sky_512 = np.asarray(
        Image.fromarray(np.clip(np.round(sky_h_arr * 255), 0, 255).astype(np.uint8)).resize((512, 256), Image.Resampling.LANCZOS),
        dtype=np.float32
    ) / 255.0
    hdr = srgb_to_lin(sky_512) * 1.15  # Clean linear base radiance

    # Compute 3D unit direction for every equirectangular pixel (512x256)
    yy, xx = np.mgrid[0:256, 0:512].astype(np.float32)
    lon = (xx / 512.0) * 2.0 * np.pi
    lat = (0.5 - yy / 256.0) * np.pi  # +pi/2 zenith .. -pi/2 nadir
    dx = np.cos(lat) * np.cos(lon)
    dy = np.sin(lat)
    dz = np.cos(lat) * np.sin(lon)

    # Align HDR specular hotspot to exact skybox sun azimuth + elev ~22-25 deg!
    sun_lon = u_sun * 2.0 * np.pi
    sun_lat = math.radians(max(18.0, min(26.0, elev_deg + 4.0)))
    sx = math.cos(sun_lat) * math.cos(sun_lon)
    sy = math.sin(sun_lat)
    sz = math.cos(sun_lat) * math.sin(sun_lon)

    sun_dot = np.clip(dx * sx + dy * sy + dz * sz, 0.0, 1.0)
    # Artist-crafted luminous Manila Bay amber hotspot (intensity ~4.6!) + broad warm golden horizon glow
    sun_core = (sun_dot ** 48.0) * 3.8 + (sun_dot ** 10.0) * 1.15
    sun_col = np.array([1.0, 0.72, 0.40], dtype=np.float32)[None, None, :]
    hor_glow = np.exp(-((dy - 0.04) * 5.2) ** 2) * 0.35
    hor_col = np.array([1.0, 0.68, 0.42], dtype=np.float32)[None, None, :]
    # Subtle cool periwinkle zenith lift so metallic top faces pick up indigo sky contrast!
    zen_lift = np.clip((dy - 0.25) / 0.75, 0.0, 1.0) * 0.22
    zen_col = srgb_to_lin(hex_to_srgb("#565D86"))[None, None, :]

    hdr = hdr + sun_core[..., None] * sun_col + hor_glow[..., None] * hor_col + zen_lift[..., None] * zen_col
    hdr = np.clip(hdr, 0.01, 6.5).astype(np.float32)

    hdr_npy = os.path.join(RAW_DIR, "T_Cubemap_ManilaSunset_HDR_512x256.npy")
    np.save(hdr_npy, hdr)
    print(f"[HDR] Saved linear radiance buffer {hdr.shape} min={hdr.min():.3f} mean={hdr.mean():.3f} peak={hdr.max():.2f}")
    return {"u_sun": round(u_sun, 4), "elev_deg": round(elev_deg, 1), "seam_max_err": round(seam_err, 5), "hdr_peak": round(float(hdr.max()), 2)}


def print_vram_ledger():
    # Exact Android ASTC 16-byte block VRAM calculation (w/ 1.3333x mip chain unless no_mips)
    def astc_mb(w, h, bx, by, mips=True):
        blocks = math.ceil(w / bx) * math.ceil(h / by)
        b = blocks * 16.0 * (4.0 / 3.0 if mips else 1.0)
        return b / (1024.0 * 1024.0)

    ledger = [
        ("T_Trim_1896_Colonial_BC.png", 1024, 1024, 6, 6, True),
        ("T_Trim_1896_Colonial_N.png", 1024, 1024, 5, 5, True),
        ("T_Trim_1896_Colonial_ORM.png", 512, 512, 6, 6, True),
        ("T_Trim_2026_Manila_BC.png", 1024, 1024, 6, 6, True),
        ("T_Trim_2026_Manila_N.png", 1024, 1024, 5, 5, True),
        ("T_Trim_2026_Manila_ORM.png", 512, 512, 6, 6, True),
        ("T_Tile_1896_PiedraChina_BC.png", 1024, 1024, 6, 6, True),
        ("T_Tile_1896_PiedraChina_N.png", 1024, 1024, 5, 5, True),
        ("T_Tile_1896_PiedraChina_ORM.png", 512, 512, 6, 6, True),
        ("T_Tile_1896_Stucco_BC.png", 1024, 1024, 6, 6, True),
        ("T_Tile_1896_Stucco_N.png", 512, 512, 5, 5, True),
        ("T_Tile_1896_Stucco_ORM.png", 512, 512, 6, 6, True),
        ("T_Tile_2026_Asphalt_BC.png", 1024, 1024, 6, 6, True),
        ("T_Tile_2026_Asphalt_N.png", 512, 512, 5, 5, True),
        ("T_Tile_2026_Asphalt_ORM.png", 512, 512, 6, 6, True),
        ("T_Tile_2026_ConcreteAndTile_BC.png", 1024, 1024, 6, 6, True),
        ("T_Tile_2026_ConcreteAndTile_N.png", 512, 512, 5, 5, True),
        ("T_Tile_2026_ConcreteAndTile_ORM.png", 512, 512, 6, 6, True),
        ("T_BRANCH_MicroProps_1896_2026_BC.png", 1024, 1024, 6, 6, True),
        ("T_BRANCH_MicroProps_1896_2026_ORM.png", 512, 512, 6, 6, True),
        ("T_BRANCH_Weathering_Decals_BC.png", 1024, 1024, 5, 5, True),
        ("T_BRANCH_Weathering_Decals_N.png", 512, 512, 5, 5, True),
        ("T_BRANCH_Signage_Master_BC.png", 1024, 1024, 4, 4, True),
        ("T_BRANCH_Signage_Master_ORM.png", 512, 512, 6, 6, True),
        ("T_Foliage_Manila_BC.png", 512, 512, 4, 4, True),
        ("T_Sky_ManilaDusk_Painted.png", 2048, 1024, 6, 6, False),
    ]
    total_ours = 0.0
    print("\n=== BRANCH V2 ASTC ENV VRAM LEDGER ===")
    for name, w, h, bx, by, mips in ledger:
        fp = os.path.join(OUT_DIR, name)
        exists = os.path.exists(fp)
        disk_kb = os.path.getsize(fp) / 1024.0 if exists else 0.0
        mb = astc_mb(w, h, bx, by, mips)
        total_ours += mb
        print(f"  {name:40s} {w:4d}x{h:<4d} ASTC {bx}x{by} -> {mb:.3f} MB (disk {disk_kb:6.1f} KB)")
    cube_mb = astc_mb(256, 256, 6, 6, True) * 6.0  # 256x256x6 ASTC HDR 6x6 cubemap
    total_ours += cube_mb
    print(f"  {'T_Cubemap_ManilaSunset_HDR.exr':40s} 256^2x6   ASTC 6x6 -> {cube_mb:.3f} MB (HDR Cube)")
    # Hero vehicles owned by @hero-props-artist (1024 BC 6x6 + 512 N 5x5 + 512 ORM 6x6 each)
    veh_each = astc_mb(1024, 1024, 6, 6, True) + astc_mb(512, 512, 5, 5, True) + astc_mb(512, 512, 6, 6, True)
    veh_total = veh_each * 2.0
    grand = total_ours + veh_total
    print(f"  SUBTOTAL (27 tex-sculpt-baker maps):     {total_ours:.3f} MB")
    print(f"  HERO VEHICLES (Jeepney + Tranvia, 6 maps): {veh_total:.3f} MB")
    print(f"  GRAND TOTAL ENV ASTC VRAM:               {grand:.3f} MB  (CAP <= 14.99 MB: {'PASS' if grand <= 14.99 else 'FAIL'})")
    return {"subtotal_ours_mb": round(total_ours, 3), "vehicles_mb": round(veh_total, 3), "grand_total_mb": round(grand, 3)}


if __name__ == "__main__":
    t0 = time.time()
    tile_stats, st_bc, cc_wrap = build_seamless_tileables()
    r1896 = process_optix_trim("T_Trim_1896_Colonial", era="1896", painted_stucco=st_bc)
    r2026 = process_optix_trim("T_Trim_2026_Manila", era="2026", painted_concrete=cc_wrap)
    build_microprops_atlas()
    build_weathering_decals_atlas()
    build_signage_master_atlas()
    build_foliage_atlas()
    sky_info = build_skybox_and_hdr_radiance()
    vram_info = print_vram_ledger()

    report = {
        "trim_1896": r1896["stats"],
        "trim_2026": r2026["stats"],
        "tiles": tile_stats,
        "sky": sky_info,
        "vram": vram_info,
        "elapsed_s": round(time.time() - t0, 1),
    }
    with open(os.path.join(RAW_DIR, "v2_textures_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\n[DONE] Stage C & D complete in {time.time() - t0:.1f}s!")

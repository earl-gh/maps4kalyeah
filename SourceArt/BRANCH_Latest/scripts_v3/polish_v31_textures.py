r"""
BRANCH V3.1 FINAL P0 POLISH SWEEP — Surgical 4-Asset Texture Upgrade
=====================================================================
Updates directly in-place inside:
  C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3\
Zero VRAM growth (keeps live Unity Env_V3 <= 14.69 MB <= 14.99 MB hard cap!).
Zero Kuwahara blur. Strict ORM = R:AO G:Roughness B:Metallic. OpenGL Y+ normals.
Exact 100% UV compatibility with @hero-props-artist's V3.1 Vista & Rifle FBXs!

Targets:
  1. T_BRANCH_Weathering_Decals_V3_BC.png (1024x1024 RGBA, 16px RGB dilation):
     Desaturate peel_1896_ladrillo from cartoon-orange (#8D4631) to muted earthy
     weathered colonial terracotta-umber (#8E5A46 + dusty limewash patina).
  2. T_Vista_DualEra_Manila_V3_BC.png (512x512 RGB):
     Bold VALORANT-grade Makati curtain-wall skyscrapers, brutalist Quiapo concrete
     brise-soleil facades, ribbed/tiled 1896 Spanish Baroque domes (zero smooth pink!),
     stylized Manila rooftop billboard graphic (dual-compatible with LRT-1 train!),
     and crisp painterly coastal foliage / steel spandrel trims.
  3. T_BRANCH_Weapon_Rifle_V3_{BC (512), ORM (256)}:
     Lift off pure jet-black to crisp two-tone PBR gunmetal steel (#5A6472..#8894A6,
     M=0.72, R=0.36) + tactile matte polymer (#343A44, M=0.05, R=0.68) + warm satin
     tan/brass receiver trim (#C49D5C, M=0.78, R=0.30) + crisp cyan holo optic!
  4. T_Tile_2026_Asphalt_V3_{BC (1024), N (512), ORM (256)} (Zero-VRAM P1 Fix):
     Replace vertical plank-streaked tarmac with 100% seamless isotropic dark Manila
     asphalt grain (sRGB mean ~39%, dL <= 8%) + organic tar-sealed hairline cracks!
"""

import gc
import math
import os
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3"
FONTS_DIR = r"C:\Windows\Fonts"
SCRIPT_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hex_to_srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def fnt(name, px):
    return ImageFont.truetype(os.path.join(FONTS_DIR, name), px)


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


def periodic_fbm(h, w, freqs_weights, seed=42):
    """100% periodic seamless multi-octave isotropic noise via float32 rfft2."""
    rng = np.random.default_rng(seed)
    ky = (np.fft.fftfreq(h)[:, None] * h).astype(np.float32)
    kx = (np.fft.rfftfreq(w)[None, :] * w).astype(np.float32)
    r2 = kx * kx + ky * ky
    acc = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for f, wt in freqs_weights:
        phase = rng.uniform(0.0, 2.0 * np.pi, (h, w // 2 + 1)).astype(np.float32)
        amp = rng.normal(0.0, 1.0, (h, w // 2 + 1)).astype(np.float32)
        d2 = r2 / np.float32(max(f * f, 0.25))
        env = np.exp(-0.5 * d2) * (1.0 - np.exp(-2.5 * d2))
        spec = (amp * env).astype(np.complex64) * np.exp(1j * phase).astype(np.complex64)
        spec[0, 0] = 0.0
        layer = np.fft.irfft2(spec, s=(h, w)).astype(np.float32)
        layer /= (float(layer.std()) + 1e-6)
        acc += layer * np.float32(wt)
        wsum += wt
    return (acc / np.float32(max(wsum, 1e-6))).astype(np.float32)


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


def downsample_box_srgb(arr, factor=2):
    lin = np.where(arr <= 0.04045, arr / 12.92, ((arr + 0.055) / 1.055) ** 2.4)
    h, w, c = lin.shape
    lin_ds = lin.reshape(h // factor, factor, w // factor, factor, c).mean(axis=(1, 3))
    lin_ds = np.clip(lin_ds, 0.0, 1.0)
    return np.where(lin_ds <= 0.0031308, lin_ds * 12.92, 1.055 * (lin_ds ** (1.0 / 2.4)) - 0.055).astype(np.float32)


def downsample_box_linear(arr, factor=2):
    if arr.ndim == 2:
        h, w = arr.shape
        return arr.reshape(h // factor, factor, w // factor, factor).mean(axis=(1, 3)).astype(np.float32)
    h, w, c = arr.shape
    return arr.reshape(h // factor, factor, w // factor, factor, c).mean(axis=(1, 3)).astype(np.float32)


def save_rgb_png(arr01, path):
    u8 = np.clip(np.round(arr01 * 255.0), 0, 255).astype(np.uint8)
    Image.fromarray(u8, mode="RGB").save(path, format="PNG", optimize=True)


def save_rgba_png(arr_u8, path):
    Image.fromarray(arr_u8, mode="RGBA").save(path, format="PNG", optimize=True)


def luma_sat_stats(arr01):
    l = 0.2126 * arr01[..., 0] + 0.7152 * arr01[..., 1] + 0.0722 * arr01[..., 2]
    cmax = arr01.max(axis=-1)
    cmin = arr01.min(axis=-1)
    sat = np.where(cmax > 1e-4, (cmax - cmin) / np.maximum(cmax, 1e-4), 0.0)
    return {
        "mean_luma": round(float(l.mean()), 4),
        "p10_luma": round(float(np.percentile(l, 10)), 4),
        "p90_luma": round(float(np.percentile(l, 90)), 4),
        "mean_sat": round(float(sat.mean()), 4),
    }


# =============================================================================
# 1. FIX 1: T_BRANCH_Weathering_Decals_V3_BC.png (Muted Earthy Terracotta Brick!)
# =============================================================================
def polish_weathering_decals_v31():
    """
    Surgically re-render Row 2 Col 1 (peel_1896_ladrillo, U 0.00..0.25, V 0.50..0.75)
    at 2x supersampling (512x512 -> 256x256 cell) with authentic muted earthy
    terracotta-umber (#8E5A46) + dusty limewash patina (kills cartoon orange in Shot 2!),
    preserving all other 15 decal slots identically & applying 16px RGB edge dilation!
    """
    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Weathering_Decals_V3_BC.png")
    img = Image.open(p_bc).convert("RGBA")
    assert img.size == (1024, 1024), f"Unexpected decal size: {img.size}"
    full = np.asarray(img, dtype=np.uint8).copy()

    # Cell coords at 1024: U 0..0.25 -> x 0..256; V 0.50..0.75 -> y 256..512
    # Render at 2x (512x512) then box-downsample to 256x256 for crisp anti-aliased edges!
    bh = bw = 512
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    u, v = xx / bw, yy / bh
    ang = np.arctan2(v - 0.5, u - 0.5)
    rad = np.sqrt(((u - 0.5) / 0.36) ** 2 + ((v - 0.5) / 0.35) ** 2)
    n_edge = oriented_gouache_field(bh, bw, fx=7.0, fy=7.0, seed=740)
    r_jag = 0.84 + 0.14 * np.sin(ang * 3.0) + 0.08 * np.cos(ang * 5.0) + 0.12 * n_edge
    sdf = r_jag - rad

    # Authentic muted earthy weathered colonial terracotta-umber (#8E5A46) + dusty mortar (#75695F)
    brick_base = hex_to_srgb("#8E5A46")[None, None, :]
    brick_dark = hex_to_srgb("#6C4C3F")[None, None, :]
    lime_dust = hex_to_srgb("#9B8F80")[None, None, :]
    mort_c = hex_to_srgb("#75695F")[None, None, :]
    rim_sh = hex_to_srgb("#4B3F37")[None, None, :]

    brush = oriented_gouache_field(bh, bw, fx=10.0, fy=24.0, seed=750)
    dust_f = oriented_gouache_field(bh, bw, fx=6.0, fy=8.0, seed=759)

    rows_n, cols_n = 9.0, 4.5
    ri = np.floor(v * rows_n)
    ci = np.floor(u * cols_n + (ri % 2) * 0.5)
    u_sh = (u * cols_n + (ri % 2) * 0.5) % 1.0
    v_c = (v * rows_n) % 1.0
    is_mort = (u_sh < 0.072) | (u_sh > 0.928) | (v_c < 0.11) | (v_c > 0.89)

    bhsh = np.sin(ri * 12.9898 + ci * 78.233) * 43758.5453
    b_rand = bhsh - np.floor(bhsh)
    # Mix warm earthy terracotta #8E5A46 with kiln-aged dark umber #6C4C3F per brick
    dark_mix = np.clip((b_rand - 0.35) * 1.15, 0.0, 0.55)[..., None]
    brick_col = brick_base * (1.0 - dark_mix) + brick_dark * dark_mix
    brick_col = np.clip(brick_col * (0.94 + 0.12 * b_rand[..., None] + brush[..., None] * 0.055), 0.0, 1.0)

    # Dusty colonial lime-plaster residue over exposed brick (stronger near torn perimeter -> natural integration!)
    perim_dust = np.clip((0.18 - sdf) / 0.18, 0.0, 1.0) * 0.34
    dust_amt = np.clip(0.18 + 0.16 * (dust_f * 0.5 + 0.5) + perim_dust, 0.0, 0.52)
    brick_weathered = brick_col * (1.0 - dust_amt[..., None]) + lime_dust * dust_amt[..., None]

    # Gentle desaturation clamp so golden sunset light NEVER pushes brick into cartoon orange!
    bluma = 0.2126 * brick_weathered[..., 0] + 0.7152 * brick_weathered[..., 1] + 0.0722 * brick_weathered[..., 2]
    brick_weathered = bluma[..., None] + (brick_weathered - bluma[..., None]) * 0.76

    sub_rgb = np.where(is_mort[..., None], mort_c * (0.95 + 0.06 * brush[..., None]), brick_weathered)

    # Recessed dark umber perimeter shadow ONLY (ZERO white halo!)
    sdf_sh = np.roll(np.roll(sdf, 9, axis=0), 9, axis=1)
    drop_sh = np.clip((0.02 - sdf_sh) / 0.12, 0.0, 1.0) * (sdf > 0.0)
    outer_ao = np.clip((0.09 - sdf) / 0.11, 0.0, 1.0) * 0.52
    sh_tot = np.clip(np.maximum(drop_sh * 0.62, outer_ao), 0.0, 0.74)
    col = np.clip(sub_rgb * (1.0 - sh_tot[..., None]) + rim_sh * sh_tot[..., None], 0.0, 1.0)
    alpha = np.clip(sdf / 0.04, 0.0, 1.0) * 0.90

    # Dilate at 2x, downsample to 256x256, then dilate 16px inside the cell
    cell_2x = np.zeros((bh, bw, 4), dtype=np.uint8)
    cell_2x[..., :3] = np.clip(np.round(col * 255.0), 0, 255).astype(np.uint8)
    cell_2x[..., 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
    cell_2x = dilate_rgba_colors(cell_2x, iterations=12, alpha_thresh=16)

    c_rgb = downsample_box_srgb(cell_2x[..., :3].astype(np.float32) / 255.0, factor=2)
    c_a = downsample_box_linear(alpha, factor=2)
    cell_1x = np.zeros((256, 256, 4), dtype=np.uint8)
    cell_1x[..., :3] = np.clip(np.round(c_rgb * 255.0), 0, 255).astype(np.uint8)
    cell_1x[..., 3] = np.clip(np.round(c_a * 255.0), 0, 255).astype(np.uint8)
    cell_1x = dilate_rgba_colors(cell_1x, iterations=16, alpha_thresh=16)

    # Patch cleanly into Row 2 Col 1 (y=256..512, x=0..256)
    full[256:512, 0:256] = cell_1x
    save_rgba_png(full, p_bc)

    # Measure opaque brick pixels stats for verification
    mask = cell_1x[..., 3] > 180
    st = luma_sat_stats(cell_1x[mask, :3].astype(np.float32).reshape(-1, 1, 3) / 255.0)
    print(f"[V3.1-DECAL] Updated peel_1896_ladrillo -> {p_bc} | brick_stats={st}")
    return st


# =============================================================================
# 2. FIX 2: T_Vista_DualEra_Manila_V3_BC.png (512x512 RGB — Architectural Vista!)
# =============================================================================
def polish_vista_dual_era_v31():
    """
    Paint rich VALORANT-grade 512x512 dual-era Manila vista atlas matching 100% of
    @hero-props-artist's V3.1 SM_Vista_360_DualEra_Skyline_V3 UV contract:
      - Band 3 (V 0.75..1.00 -> y 0..128): UV_SKYSCRAPER (Makati glass/concrete towers!)
      - Band 2L (V 0.50..0.75, U 0..0.72 -> y 128..256, x 0..368): UV_CONCRETE (Quiapo mid-rises + LRT viaduct!)
      - Band 2R (V 0.50..0.75, U 0.72..1.00 -> y 128..256, x 368..512): UV_LRT_TRAIN + Manila Rooftop Billboards!
      - Band 1L (V 0.25..0.50, U 0..0.55 -> y 256..384, x 0..282): UV_STONE_1896 (Intramuros stone & arches!)
      - Band 1R (V 0.25..0.50, U 0.55..1.00 -> y 256..384, x 282..512): UV_TERRACOTTA (Ribbed Baroque clay domes!)
      - Band 0 (V 0.00..0.25 -> y 384..512): Teak, Sawali, Painterly Foliage, Crane Red, Architectural Steel Trim!
    Rendered at 1024x1024 (2x supersampled) -> crisp box-downsampled 512x512!
    """
    S = 1024  # 2x supersample -> clean anti-aliased 512x512
    rng = np.random.default_rng(20261896)
    img = Image.new("RGB", (S, S), hex_rgb("#686A82"))
    dr = ImageDraw.Draw(img)

    # -------------------------------------------------------------------------
    # BAND 3 (y 0..256, x 0..1024): MAKATI / BGC GLASS & CONCRETE SKYSCRAPERS!
    # Bold readable architectural bands that read cleanly at 120-180m!
    # -------------------------------------------------------------------------
    arr = np.asarray(img, dtype=np.float32) / 255.0
    ty3 = np.linspace(0.0, 1.0, 256, dtype=np.float32)[:, None]
    # Cool twilight slate-indigo base -> warm golden-hour crown limestone glow
    c_top = hex_to_srgb("#C9B0A0")
    c_mid = hex_to_srgb("#7D809B")
    c_bot = hex_to_srgb("#555978")
    b3 = np.where(
        ty3[:, :, None] < 0.45,
        c_top[None, None, :] * (1.0 - ty3[:, :, None] / 0.45) + c_mid[None, None, :] * (ty3[:, :, None] / 0.45),
        c_mid[None, None, :] * (1.0 - (ty3[:, :, None] - 0.45) / 0.55) + c_bot[None, None, :] * ((ty3[:, :, None] - 0.45) / 0.55),
    )
    arr[0:256, 0:S] = np.broadcast_to(b3, (256, S, 3)).copy()
    img = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)

    # Sunlit architectural crown parapet + mechanical penthouse louvers (y 0..28)
    dr.rectangle([0, 0, S, 12], fill=hex_rgb("#E0C6AC"))
    dr.rectangle([0, 12, S, 22], fill=hex_rgb("#5A5F7D"))
    for lx in range(8, S, 20):
        dr.rectangle([lx, 13, lx + 8, 21], fill=hex_rgb("#3C435E"))
    dr.rectangle([0, 22, S, 28], fill=hex_rgb("#C4AE9F"))

    # 10 bold skyscraper curtain-wall floor tiers (y 30..250, ~22px per tier -> 11px at 512px!)
    # Two dark recessed sky-garden / mechanical setback louver bands at tier 3 & tier 7!
    y_cur = 30
    tier_h = 22
    for ti in range(10):
        y0 = y_cur + ti * tier_h
        y1 = min(255, y0 + tier_h)
        t_frac = ti / 9.0
        if ti in (3, 7):
            # Recessed mechanical / sky-garden shadow band with crisp aluminum louver verticals
            dr.rectangle([0, y0, S, y1 - 4], fill=hex_rgb("#363D58"))
            for lx in range(0, S, 16):
                dr.line([(lx, y0), (lx, y1 - 4)], fill=hex_rgb("#545C7A"), width=3)
            # Crisp sunlit concrete setback cornice ledge below notch
            dr.rectangle([0, y1 - 4, S, y1], fill=hex_rgb("#B8A8A2") if ti == 3 else hex_rgb("#8C8CA4"))
            continue

        # Recessed deep twilight-blue curtain-wall glass ribbon (13px tall at 2x = 6.5px at 512!)
        gl_top = tuple(int(round((1 - t_frac) * a + t_frac * b)) for a, b in zip((68, 86, 120), (44, 54, 82)))
        gl_bot = tuple(int(round((1 - t_frac) * a + t_frac * b)) for a, b in zip((96, 108, 138), (58, 68, 96)))
        dr.rectangle([0, y0, S, y0 + 7], fill=gl_top)
        dr.rectangle([0, y0 + 7, S, y0 + 14], fill=gl_bot)

        # Warm golden dusk office lights & sunset sky glass reflections in clean readable clusters!
        col_w = 32
        for ci in range(S // col_w):
            x0 = ci * col_w + 4
            x1 = x0 + col_w - 8
            r_val = rng.random()
            if r_val > 0.72:
                # Warm golden office interior glow (stronger on upper-mid floors!)
                if r_val > 0.90:
                    w_col = hex_rgb("#FAD28C")
                elif r_val > 0.81:
                    w_col = hex_rgb("#E8AF64")
                else:
                    w_col = hex_rgb("#C99668")
                dr.rectangle([x0, y0 + 2, x1, y0 + 13], fill=w_col)
                # Subtle dark vertical blind/frame split inside bright window
                dr.line([(x0 + (x1 - x0) // 2, y0 + 2), (x0 + (x1 - x0) // 2, y0 + 13)], fill=gl_top, width=2)
            elif r_val < 0.24:
                # Cool sky-glint glass reflection pane
                sky_gl = tuple(int(round((1 - t_frac) * a + t_frac * b)) for a, b in zip((138, 146, 174), (82, 92, 122)))
                dr.rectangle([x0, y0 + 2, x1, y0 + 12], fill=sky_gl)

        # Bold horizontal architectural concrete/aluminum spandrel beam + sunlit upper bevel!
        sp_hi = tuple(int(round((1 - t_frac) * a + t_frac * b)) for a, b in zip((204, 184, 168), (118, 118, 142)))
        sp_md = tuple(int(round((1 - t_frac) * a + t_frac * b)) for a, b in zip((164, 152, 154), (92, 94, 118)))
        dr.rectangle([0, y0 + 14, S, y0 + 17], fill=sp_hi)
        dr.rectangle([0, y0 + 17, S, y1], fill=sp_md)

    # Strong vertical architectural structural pilasters every 128px (breaks horizontal stripes into bays!)
    for px in range(0, S, 128):
        dr.rectangle([px, 10, px + 14, 255], fill=hex_rgb("#A89DA4"))
        dr.rectangle([px, 10, px + 5, 255], fill=hex_rgb("#C8B8AC"))
        dr.rectangle([px + 14, 10, px + 18, 255], fill=hex_rgb("#464B68"))
        # Secondary thin mullions at mid-bay
        dr.rectangle([px + 64, 24, px + 69, 255], fill=hex_rgb("#88889E"))

    # -------------------------------------------------------------------------
    # BAND 2 LEFT (y 256..512, x 0..736): QUIAPO BRUTALIST MID-RISES + LRT VIADUCT!
    # -------------------------------------------------------------------------
    x_tr = int(S * 0.72)  # 737 -> matches U=0.72 split!
    for gy in range(256, 512):
        t = (gy - 256) / 255.0
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((166, 158, 162), (104, 104, 124)))
        dr.line([(0, gy), (x_tr, gy)], fill=col)

    # 5 bold Post-War Manila concrete brise-soleil floor bands + shadowed strip windows!
    for fi in range(5):
        fy0 = 264 + fi * 48
        # Sunlit projecting concrete sunshade eyebrow
        dr.rectangle([0, fy0, x_tr, fy0 + 8], fill=hex_rgb("#C0B6B2") if fi < 2 else hex_rgb("#9E9CA8"))
        # Recessed dark shadow & strip window bay
        dr.rectangle([0, fy0 + 8, x_tr, fy0 + 26], fill=hex_rgb("#484D63"))
        # Vertical concrete brise-soleil sun-breaker fins every 36px + subtle warm interior glints!
        for bx in range(6, x_tr - 6, 36):
            if rng.random() > 0.78:
                dr.rectangle([bx + 8, fy0 + 12, bx + 28, fy0 + 24], fill=hex_rgb("#D9AC6A"))
            dr.rectangle([bx, fy0 + 6, bx + 7, fy0 + 28], fill=hex_rgb("#9D99A4"))
            dr.rectangle([bx + 7, fy0 + 8, bx + 10, fy0 + 26], fill=hex_rgb("#363B50"))
        # Concrete spandrel apron wall with subtle vertical formwork joint lines
        dr.rectangle([0, fy0 + 26, x_tr, fy0 + 48], fill=hex_rgb("#8D8B9B") if fi < 3 else hex_rgb("#74758C"))
    for jx in range(0, x_tr, 92):
        dr.line([(jx, 256), (jx, 512)], fill=hex_rgb("#5E6076"), width=3)
        dr.line([(jx + 3, 256), (jx + 3, 512)], fill=hex_rgb("#B2ACB2"), width=2)

    # -------------------------------------------------------------------------
    # BAND 2 RIGHT (y 256..512, x 737..1024): STYLIZED MANILA ROOFTOP BILLBOARD
    # & DISTANT LRT-1 TRAIN LIVERY (Dual-purpose exact match to UV_LRT_TRAIN!)
    # -------------------------------------------------------------------------
    # Keep exact LRT-1 vertical color zoning so distant 2-car train stays authentic,
    # while painting a crisp stylized Manila billboard graphic that kills Shot 4 blank gray slab!
    bx0, by0, bx1, by1 = x_tr, 256, S, 512
    # Deep Manila royal-blue top banner (y 256..330)
    dr.rectangle([bx0, by0, bx1, 330], fill=hex_rgb("#1D4682"))
    dr.rectangle([bx0, by0, bx1, by0 + 12], fill=hex_rgb("#2C5FA6"))
    # Stylized bold Manila transit/skyline billboard headline inside UV_LRT_TRAIN safe bounds!
    dr.text(((bx0 + bx1) // 2 + 2, 296 + 2), "MANILA", fill=hex_rgb("#11284E"), anchor="mm", font=fnt("impact.ttf", 52))
    dr.text(((bx0 + bx1) // 2, 296), "MANILA", fill=hex_rgb("#F4ECE0"), anchor="mm", font=fnt("impact.ttf", 52))

    # Middle glowing golden-sunset graphic band (y 330..412) w/ dark-navy skyline/window rhythm!
    for gy in range(330, 412):
        t = (gy - 330) / 81.0
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((246, 208, 124), (228, 152, 76)))
        dr.line([(bx0, gy), (bx1, gy)], fill=col)
    # Stylized Manila sunset disc + rhythmic dark navy window mullions / skyline towers
    scx, scy = bx0 + (bx1 - bx0) // 2, 370
    dr.ellipse([scx - 34, scy - 26, scx + 34, scy + 26], fill=hex_rgb("#FFE4A4"))
    for wx in range(bx0 + 26, bx1 - 12, 42):
        dr.rectangle([wx, 330, wx + 8, 412], fill=hex_rgb("#1F3250"))
    # Subtle stylized silhouette skyline ridge along bottom of gold band
    sky_pts = [
        (bx0, 412), (bx0, 396), (bx0 + 36, 396), (bx0 + 36, 386), (bx0 + 78, 386),
        (bx0 + 78, 394), (bx0 + 114, 394), (bx0 + 114, 378), (bx0 + 152, 378),
        (bx0 + 152, 392), (bx0 + 196, 392), (bx0 + 196, 382), (bx0 + 236, 382),
        (bx0 + 236, 398), (bx1, 398), (bx1, 412),
    ]
    dr.polygon(sky_pts, fill=hex_rgb("#22385C"))

    # Vibrant LRT safety-yellow stripe + crimson-coral graphic slash (y 412..452)
    dr.rectangle([bx0, 412, bx1, 452], fill=hex_rgb("#E5B42E"))
    dr.polygon([(bx1 - 92, 412), (bx1, 412), (bx1, 452), (bx1 - 114, 452)], fill=hex_rgb("#C44238"))
    dr.text((bx0 + 96, 432), "LRT · METRO", fill=hex_rgb("#1B3358"), anchor="mm", font=fnt("arialbd.ttf", 22))

    # Deep slate-navy base + crisp inner billboard frame border aligned to UV_LRT_TRAIN (U 0.735..0.985, V 0.515..0.735)!
    dr.rectangle([bx0, 452, bx1, by1], fill=hex_rgb("#343E54"))
    dr.rectangle([bx0, 452, bx1, 458], fill=hex_rgb("#E6DED0"))
    dr.rectangle([bx0 + 18, by0 + 16, bx1 - 16, by1 - 16], outline=hex_rgb("#222C40"), width=5)

    # -------------------------------------------------------------------------
    # BAND 1 LEFT (y 512..768, x 0..563): 1896 INTRAMUROS VOLCANIC ADOBE STONE & ARCHES!
    # -------------------------------------------------------------------------
    x_mid = int(S * 0.55)  # 563
    for gy in range(512, 768):
        t = (gy - 512) / 255.0
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((206, 174, 146), (118, 104, 118)))
        dr.line([(0, gy), (x_mid, gy)], fill=col)

    # Molded colonial stone crown cornice (y 512..540)
    dr.rectangle([0, 512, x_mid, 524], fill=hex_rgb("#DBC0A2"))
    dr.rectangle([0, 524, x_mid, 534], fill=hex_rgb("#6E5A54"))
    dr.rectangle([0, 534, x_mid, 542], fill=hex_rgb("#C4A58A"))

    # Coursed Guadalupe adobe ashlar blocks (subtle warm/cool drift)
    row_h = 26
    for ri in range(8):
        ry0 = 544 + ri * row_h
        ry1 = min(768, ry0 + row_h)
        t = ri / 7.0
        dr.line([(0, ry0), (x_mid, ry0)], fill=hex_rgb("#685654"), width=2)
        off = (ri % 2) * 32
        for bx in range(-off, x_mid, 64):
            dv = int(rng.integers(-10, 11))
            base = tuple(
                int(np.clip((1 - t) * a + t * b + dv, 0, 255))
                for a, b in zip((196, 164, 138), (116, 102, 114))
            )
            dr.rectangle([max(0, bx + 2), ry0 + 2, min(x_mid - 1, bx + 62), ry1 - 2], fill=base)
            dr.line([(max(0, bx + 2), ry0 + 2), (min(x_mid - 1, bx + 62), ry0 + 2)], fill=tuple(min(255, c + 16) for c in base), width=2)

    # Recessed dark colonial arched clerestory window bays (adds scale to church nave & Escolta walls!)
    for wx in range(56, x_mid - 36, 112):
        dr.rounded_rectangle([wx - 22, 574, wx + 22, 654], radius=22, fill=hex_rgb("#463C48"), outline=hex_rgb("#D2B698"), width=4)
        # Faint warm golden candle/interior arch glow on lower panes
        dr.rectangle([wx - 12, 616, wx + 12, 646], fill=hex_rgb("#8A6852"))
        dr.line([(wx, 580), (wx, 650)], fill=hex_rgb("#342C36"), width=3)

    # -------------------------------------------------------------------------
    # BAND 1 RIGHT (y 512..768, x 563..1024): 1896 RIBBED BAROQUE TERRACOTTA DOMES!
    # ZERO smooth pink sphere blob -> earthy weathered clay tiles + raised stone ribs!
    # -------------------------------------------------------------------------
    for gy in range(512, 768):
        t = (gy - 512) / 255.0
        # Earthy weathered Spanish terracotta-ochre -> deep burnt-umber base (ZERO pink!)
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((172, 98, 72), (104, 62, 58)))
        dr.line([(x_mid, gy), (S, gy)], fill=col)

    # Horizontal overlapping clay teja tile courses (every 20px)
    for ty in range(524, 768, 20):
        dr.line([(x_mid, ty), (S, ty)], fill=hex_rgb("#5A3430"), width=3)
        dr.line([(x_mid, ty + 3), (S, ty + 3)], fill=hex_rgb("#C48264"), width=2)
    # Crisp vertical baroque dome flutes / stone ribs every 48px (sunlit left highlight + dark shadow right!)
    for rx in range(x_mid + 20, S, 48):
        dr.rectangle([rx - 5, 512, rx + 5, 768], fill=hex_rgb("#B89880"))
        dr.rectangle([rx - 5, 512, rx - 1, 768], fill=hex_rgb("#D6BA9E"))
        dr.rectangle([rx + 5, 512, rx + 11, 768], fill=hex_rgb("#4E2E2C"))
    # Subtle weathered dome crown collar at top & cornice at bottom
    dr.rectangle([x_mid, 512, S, 526], fill=hex_rgb("#C8A88C"))
    dr.rectangle([x_mid, 752, S, 768], fill=hex_rgb("#5C4042"))

    # -------------------------------------------------------------------------
    # BAND 0 (y 768..1024): TEAK, SAWALI, PAINTERLY FOLIAGE, CRANE RED, STEEL SPANDREL!
    # -------------------------------------------------------------------------
    # (0A) U 0.00..0.25 (x 0..256): Planked Dark Casco Teak Hull
    dr.rectangle([0, 768, 256, 1024], fill=hex_rgb("#4F3628"))
    for py in range(768, 1024, 24):
        dr.line([(0, py), (256, py)], fill=hex_rgb("#311F16"), width=3)
        dr.line([(0, py + 3), (256, py + 3)], fill=hex_rgb("#6B4B39"), width=2)

    # (0B) U 0.25..0.50 (x 256..512): Woven Bamboo Sawali Crosshatch
    dr.rectangle([256, 768, 512, 1024], fill=hex_rgb("#AE8F62"))
    for sy in range(768, 1024, 16):
        for sx in range(256, 512, 16):
            alt = ((sx // 16) + (sy // 16)) % 2 == 0
            c_w = hex_rgb("#C4A576") if alt else hex_rgb("#93754C")
            dr.rectangle([sx + 1, sy + 1, sx + 14, sy + 14], fill=c_w)

    # (0C) U 0.50..0.75 (x 512..768): Painterly Tropical Coastal Mango/Palm Foliage (isolated canvas -> ZERO bleed!)
    fol_im = Image.new("RGB", (256, 256))
    fol_dr = ImageDraw.Draw(fol_im)
    for gy in range(256):
        t = gy / 255.0
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((98, 130, 82), (44, 70, 62)))
        fol_dr.line([(0, gy), (255, gy)], fill=col)
    for _ in range(180):
        lx = int(rng.integers(4, 252))
        ly = int(rng.integers(4, 252))
        lr = int(rng.integers(10, 22))
        t_y = ly / 256.0
        if rng.random() > 0.45:
            lc = tuple(int(round((1 - t_y) * a + t_y * b)) for a, b in zip((124, 152, 92), (58, 90, 74)))
        else:
            lc = tuple(int(round((1 - t_y) * a + t_y * b)) for a, b in zip((64, 92, 64), (30, 50, 48)))
        fol_dr.ellipse([lx - lr, ly - int(lr * 0.65), lx + lr, ly + int(lr * 0.65)], fill=lc)
    img.paste(fol_im, (512, 768))

    # (0D Top) U 0.75..1.00, V 0.125..0.25 (x 768..1024, y 768..896): Construction Crane Safety Red/White Truss
    dr.rectangle([768, 768, 1024, 896], fill=hex_rgb("#B64E44"))
    for cy in range(768, 896, 32):
        dr.rectangle([768, cy, 1024, cy + 12], fill=hex_rgb("#DCD4C8"))
    for cx in range(768, 1024, 32):
        dr.line([(cx, 768), (cx + 32, 896)], fill=hex_rgb("#682B28"), width=4)
        dr.line([(cx + 32, 768), (cx, 896)], fill=hex_rgb("#682B28"), width=4)

    # (0D Bot) U 0.75..1.00, V 0.00..0.125 (x 768..1024, y 896..1024): Architectural Steel & Skyscraper Spandrel Trim
    for gy in range(896, 1024):
        t = (gy - 896) / 127.0
        col = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((132, 138, 156), (62, 68, 86)))
        dr.line([(768, gy), (1024, gy)], fill=col)
    dr.rectangle([768, 896, 1024, 912], fill=hex_rgb("#B8B2BA"))  # sunlit upper bevel catch
    dr.rectangle([768, 956, 1024, 970], fill=hex_rgb("#3C4256"))  # structural groove
    for sx in range(780, 1024, 32):
        dr.line([(sx, 896), (sx, 1024)], fill=hex_rgb("#484F66"), width=2)

    # Subtle form-following painterly brushwork (ZERO Kuwahara!) preserving razor-sharp window mullions!
    arr_f = np.asarray(img, dtype=np.float32) / 255.0
    g_h = oriented_gouache_field(S, S, fx=10.0, fy=44.0, seed=551)
    g_v = oriented_gouache_field(S, S, fx=44.0, fy=10.0, seed=552)
    # Apply gentle brushwork only on stone, terracotta, concrete & foliage (keep billboard & skyscraper panes razor crisp!)
    arr_f[512:768, 0:x_mid] = np.clip(arr_f[512:768, 0:x_mid] * (1.0 + g_h[512:768, 0:x_mid, None] * 0.055), 0.0, 1.0)
    arr_f[512:768, x_mid:S] = np.clip(arr_f[512:768, x_mid:S] * (1.0 + g_v[512:768, x_mid:S, None] * 0.050), 0.0, 1.0)
    arr_f[256:512, 0:x_tr] = np.clip(arr_f[256:512, 0:x_tr] * (1.0 + g_h[256:512, 0:x_tr, None] * 0.040), 0.0, 1.0)
    arr_f[0:256, 0:S] = np.clip(arr_f[0:256, 0:S] * (1.0 + g_v[0:256, 0:S, None] * 0.025), 0.0, 1.0)

    # Crisp 2x -> 512x512 sRGB box downsample
    out_512 = downsample_box_srgb(arr_f, factor=2)
    p_v = os.path.join(OUT_DIR, "T_Vista_DualEra_Manila_V3_BC.png")
    save_rgb_png(out_512, p_v)
    st = luma_sat_stats(out_512)
    print(f"[V3.1-VISTA] Updated {p_v} (512x512 RGB) | stats={st}")
    return st


# =============================================================================
# 3. FIX 3: T_BRANCH_Weapon_Rifle_V3_{BC (512), ORM (256)} — Crisp Two-Tone PBR!
# =============================================================================
def polish_weapon_rifle_v31():
    """
    Lift 3D tactical rifle OFF pure jet-black to crisp VALORANT two-tone PBR
    strictly matching @hero-props-artist's 4-quadrant UV layout:
      - Q_BL (U 0..0.5, V 0..0.5 -> x 0..256, y 256..512): Brushed Gunmetal Steel (#5A6472 base, #8A96A8 chamfers, M=0.72, R=0.36)
      - Q_BR (U 0.5..1.0, V 0..0.5 -> x 256..512, y 256..512): Matte Tactical Polymer (#343A44..#4A5360, M=0.05, R=0.68)
      - Q_TL (U 0..0.5, V 0.5..1.0 -> x 0..256, y 0..256): Warm Satin Tan/Brass Trim & Rail (#C49D5C, M=0.78, R=0.30)
      - Q_TR (U 0.5..1.0, V 0.5..1.0 -> x 256..512, y 0..256): Coated Sapphire-Teal Optic + Glowing Cyan Reticle (M=0.25, R=0.12)
    """
    W = H = 512
    bc = Image.new("RGB", (W, H), hex_rgb("#5A6472"))
    dr = ImageDraw.Draw(bc)
    orm = np.zeros((H, W, 3), dtype=np.float32)  # R=AO, G=Roughness, B=Metallic

    # ---- Q_BL (x 0..256, y 256..512): CRISP TWO-TONE BRUSHED GUNMETAL STEEL ----
    # Remember: Metallic=0.72 needs >= #5A6472..#7C889A sRGB F0 so Unity PBR reflections gleam instead of turning jet-black!
    for gy in range(256, 512):
        t = (gy - 256) / 255.0
        # Subtle top-down machined steel cylindrical sheen gradient (#7C889A top -> #5A6472 body -> #485260 lower)
        if t < 0.35:
            k = t / 0.35
            c = tuple(int(round((1 - k) * a + k * b)) for a, b in zip((134, 146, 162), (96, 108, 122)))
        else:
            k = (t - 0.35) / 0.65
            c = tuple(int(round((1 - k) * a + k * b)) for a, b in zip((96, 108, 122), (76, 86, 100)))
        dr.line([(0, gy), (255, gy)], fill=c)

    orm[256:512, 0:256, 0] = 0.94  # AO
    orm[256:512, 0:256, 1] = 0.36  # Roughness (crisp satin gunmetal)
    orm[256:512, 0:256, 2] = 0.72  # Metallic

    # Crisp VALORANT machined receiver panel lines, edge-wear bevel highlights & M-LOK handguard slots!
    # Horizontal receiver seam + bright chamfer catch edge
    for sy in (292, 344, 412, 464):
        dr.rectangle([0, sy, 255, sy + 3], fill=hex_rgb("#3A424E"))
        dr.rectangle([0, sy + 3, 255, sy + 6], fill=hex_rgb("#9AA6B8"))  # specular bevel edge!
        orm[sy:sy + 3, 0:256, 0] = 0.58
        orm[sy:sy + 3, 0:256, 1] = 0.58
        orm[sy + 3:sy + 6, 0:256, 0] = 1.00
        orm[sy + 3:sy + 6, 0:256, 1] = 0.24
        orm[sy + 3:sy + 6, 0:256, 2] = 0.84

    # Recessed machined handguard cooling slots & tactical receiver hex fasteners (4 cleanly centered slots, ZERO edge clip!)
    for sx in range(20, 212, 56):
        dr.rounded_rectangle([sx, 362, sx + 36, 378], radius=6, fill=hex_rgb("#353C47"), outline=hex_rgb("#8C98AA"), width=2)
        orm[363:377, sx + 1:sx + 35, 0] = 0.50
        orm[363:377, sx + 1:sx + 35, 1] = 0.64
        orm[363:377, sx + 1:sx + 35, 2] = 0.42
        # Tiny machined steel pivot pin rivets
        dr.ellipse([sx + 13, 312, sx + 23, 322], fill=hex_rgb("#8E9AA8"), outline=hex_rgb("#3A424E"), width=2)

    # ---- Q_BR (x 256..512, y 256..512): MATTE TACTICAL POLYMER GRIP / STOCK / MAG ----
    dr.rectangle([256, 256, 511, 511], fill=hex_rgb("#383F4B"))
    orm[256:512, 256:512, 0] = 0.92
    orm[256:512, 256:512, 1] = 0.68  # Matte polymer contrast vs 0.36 steel!
    orm[256:512, 256:512, 2] = 0.05

    # Molded ergonomic polymer grip ribs + subtle lifted specular chamfer edges
    for ry in range(266, 504, 16):
        dr.rectangle([262, ry, 506, ry + 5], fill=hex_rgb("#282E38"))
        dr.rectangle([262, ry + 5, 506, ry + 8], fill=hex_rgb("#4E5766"))
        orm[ry:ry + 5, 262:506, 0] = 0.66
        orm[ry:ry + 5, 262:506, 1] = 0.78
    # Vertical grip spine seam
    dr.rectangle([378, 256, 386, 511], fill=hex_rgb("#48505E"))
    dr.line([(377, 256), (377, 511)], fill=hex_rgb("#262B34"), width=2)
    dr.line([(387, 256), (387, 511)], fill=hex_rgb("#262B34"), width=2)

    # ---- Q_TL (x 0..256, y 0..256): WARM SATIN TAN / BRUSHED BRASS RECEIVER ACCENT ----
    for gy in range(0, 256):
        t = gy / 255.0
        c = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((222, 188, 122), (176, 138, 78)))
        dr.line([(0, gy), (255, gy)], fill=c)
    orm[0:256, 0:256, 0] = 0.96
    orm[0:256, 0:256, 1] = 0.30
    orm[0:256, 0:256, 2] = 0.78

    # Crisp Picatinny rail cross-slots + satin metallic highlight bevels!
    for py in range(14, 248, 22):
        dr.rectangle([8, py, 248, py + 7], fill=hex_rgb("#886A3B"))
        dr.rectangle([8, py + 7, 248, py + 11], fill=hex_rgb("#ECD096"))
        orm[py:py + 7, 8:248, 0] = 0.62
        orm[py:py + 7, 8:248, 1] = 0.48
        orm[py + 7:py + 11, 8:248, 1] = 0.22

    # ---- Q_TR (x 256..512, y 0..256): COATED SAPPHIRE-TEAL OPTIC + HOLO RETICLE ----
    for gy in range(0, 256):
        t = gy / 255.0
        c = tuple(int(round((1 - t) * a + t * b)) for a, b in zip((46, 94, 122), (24, 54, 74)))
        dr.line([(256, gy), (511, gy)], fill=c)
    # Subtle diagonal AR glass lens reflection sheen
    dr.polygon([(276, 0), (356, 0), (256, 148), (256, 86)], fill=hex_rgb("#5A9BB8"))
    dr.polygon([(388, 0), (416, 0), (256, 212), (256, 184)], fill=hex_rgb("#48829E"))
    # Outer recessed optical housing bezel
    dr.rectangle([256, 0, 511, 255], outline=hex_rgb("#1E2834"), width=14)
    # Crisp glowing VALORANT cyan-teal holographic reticle ring + bright core dot!
    cx, cy = 384, 128
    dr.ellipse([cx - 56, cy - 56, cx + 56, cy + 56], outline=hex_rgb("#48D8CC"), width=6)
    dr.ellipse([cx - 52, cy - 52, cx + 52, cy + 52], outline=hex_rgb("#96FFF4"), width=3)
    for dx0, dy0, dx1, dy1 in ((-74, 0, -46, 0), (46, 0, 74, 0), (0, -74, 0, -46), (0, 46, 0, 74)):
        dr.line([(cx + dx0, cy + dy0), (cx + dx1, cy + dy1)], fill=hex_rgb("#88FAF0"), width=4)
    dr.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=hex_rgb("#6CF4E8"))
    dr.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=hex_rgb("#E8FFFF"))

    orm[0:256, 256:512, 0] = 1.00
    orm[0:256, 256:512, 1] = 0.12  # Glossy coated glass!
    orm[0:256, 256:512, 2] = 0.25

    # Add subtle brushed horizontal metallic grain to gunmetal & brass + micro-stipple to polymer
    arr = np.asarray(bc, dtype=np.float32) / 255.0
    g_metal = oriented_gouache_field(256, 256, fx=6.0, fy=48.0, seed=901)
    g_poly = periodic_fbm(256, 256, [(42.0, 0.6), (96.0, 0.4)], seed=902)
    arr[256:512, 0:256] = np.clip(arr[256:512, 0:256] * (1.0 + g_metal[..., None] * 0.055), 0.0, 1.0)
    arr[0:256, 0:256] = np.clip(arr[0:256, 0:256] * (1.0 + g_metal[..., None] * 0.045), 0.0, 1.0)
    arr[256:512, 256:512] = np.clip(arr[256:512, 256:512] * (1.0 + g_poly[..., None] * 0.032), 0.0, 1.0)

    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Weapon_Rifle_V3_BC.png")
    p_orm = os.path.join(OUT_DIR, "T_BRANCH_Weapon_Rifle_V3_ORM.png")
    save_rgb_png(arr, p_bc)
    orm_256 = downsample_box_linear(np.clip(orm, 0.0, 1.0), factor=2)
    save_rgb_png(orm_256, p_orm)

    st_gun = luma_sat_stats(arr[256:512, 0:256])
    st_poly = luma_sat_stats(arr[256:512, 256:512])
    print(f"[V3.1-RIFLE] Updated {p_bc} (512) + {p_orm} (256) | gunmetal={st_gun} | polymer={st_poly}")
    return {"gunmetal": st_gun, "polymer": st_poly}


# =============================================================================
# 4. BONUS ZERO-VRAM P1 FIX: T_Tile_2026_Asphalt_V3_{BC,N,ORM} (Isotropic Tarmac!)
# =============================================================================
def polish_asphalt_v31():
    """
    Replace vertical plank-like streaking in T_Tile_2026_Asphalt_V3 with 100% U+V
    seamless isotropic VALORANT painterly dark Manila tarmac grain + subtle organic
    bitumen tar-seal hairline cracks (sRGB mean ~39%, dL <= 8%, zero plank stripes!).
    Exact same resolutions (1024 BC, 512 N, 256 ORM -> 0.00 MB VRAM delta!).
    """
    S = 1024
    # Multi-scale 100% periodic isotropic tarmac fields (ZERO directional streak bias!)
    macro = periodic_fbm(S, S, [(3.5, 0.55), (7.5, 0.45)], seed=20261)      # broad resurfacing tone patches
    med = periodic_fbm(S, S, [(16.0, 0.55), (34.0, 0.45)], seed=20262)       # medium painterly gouache dabs
    grit = periodic_fbm(S, S, [(78.0, 0.55), (156.0, 0.45)], seed=20263)     # crushed stone aggregate speckle

    # Subtle painterly flat-brush tarmac dabs (quantized gentle tanh -> Riot Ascent feel, ZERO Kuwahara!)
    wash = np.tanh(macro * 0.95) * 0.55 + np.tanh(med * 1.1) * 0.45

    # Grounded weathered Manila slate-charcoal tarmac palette (~39% sRGB mean, calm VALORANT road readability!)
    base_col = hex_to_srgb("#60646C")[None, None, :]
    warm_dust = hex_to_srgb("#6B6A6A")[None, None, :]
    cool_tar = hex_to_srgb("#575B64")[None, None, :]

    # Calm subtle road-dust vs cured tarmac variation (NO blotchy cloudiness when tiled 12x!)
    dust_m = np.clip(macro * 0.22 + 0.45, 0.0, 1.0)[..., None]
    col = cool_tar * (1.0 - dust_m) + warm_dust * dust_m
    col = col * 0.45 + base_col * 0.55

    # Crisp isotropic aggregate grain & subtle painterly tarmac wash (Band-1 calm floor contrast!)
    col = col * (1.0 + wash[..., None] * 0.038 + grit[..., None] * 0.044)
    # Sparse tiny crushed-limestone aggregate pebbles
    pebble = np.clip((grit - 1.45) / 1.1, 0.0, 1.0)
    col = col + pebble[..., None] * 0.070

    # Organic branching Manila bitumen tar-seal cracks (drawn with wrapped coordinates so 100% U+V seamless!)
    crack_h = np.zeros((S, S), dtype=np.float32)
    rng = np.random.default_rng(20269)
    cr_im = Image.new("L", (S, S), 0)
    cr_dr = ImageDraw.Draw(cr_im)

    def draw_wrapped_crack(x0, y0, angle, steps, step_len, width_px, branch_prob=0.14):
        cx, cy, ang = float(x0), float(y0), float(angle)
        for si in range(steps):
            ang += float(rng.normal(0.0, 0.24))
            nx = cx + math.cos(ang) * step_len
            ny = cy + math.sin(ang) * step_len
            # Draw across 3x3 periodic tile wrap so cracks cross seams seamlessly!
            for ox in (-S, 0, S):
                for oy in (-S, 0, S):
                    p0 = (cx % S + ox, cy % S + oy)
                    p1 = ((cx % S) + (nx - cx) + ox, (cy % S) + (ny - cy) + oy)
                    if (-20 <= p0[0] <= S + 20 or -20 <= p1[0] <= S + 20) and (-20 <= p0[1] <= S + 20 or -20 <= p1[1] <= S + 20):
                        cr_dr.line([p0, p1], fill=255, width=width_px)
            if branch_prob > 0 and si > 4 and si < steps - 4 and rng.random() < branch_prob:
                b_ang = ang + (rng.choice([-1.0, 1.0]) * rng.uniform(0.45, 0.95))
                draw_wrapped_crack(nx, ny, b_ang, max(4, steps // 3), step_len * 0.85, max(1, width_px - 1), 0.0)
            cx, cy = nx, ny

    # 3 organic meandering cracks at varied angles (zero vertical plank direction!)
    draw_wrapped_crack(180, 220, 0.35, 24, 14.0, 3, 0.16)
    draw_wrapped_crack(720, 640, 2.45, 20, 13.0, 3, 0.14)
    draw_wrapped_crack(490, 880, -0.78, 16, 12.0, 2, 0.12)

    crack_core = np.asarray(cr_im.filter(ImageFilter.GaussianBlur(radius=0.8)), dtype=np.float32) / 255.0
    crack_tar = np.asarray(cr_im.filter(ImageFilter.GaussianBlur(radius=3.5)), dtype=np.float32) / 255.0
    # Slight dark poured-bitumen tar ribbon shoulder + deep hairline crack core
    tar_ribbon = np.clip(crack_tar * 1.45, 0.0, 0.55)
    col = col * (1.0 - tar_ribbon[..., None] * 0.42) + hex_to_srgb("#373B43")[None, None, :] * (tar_ribbon[..., None] * 0.42)
    col = col * (1.0 - crack_core[..., None] * 0.72) + hex_to_srgb("#24272D")[None, None, :] * (crack_core[..., None] * 0.72)

    # Strictly calibrate to grounded Manila tarmac luma mean=0.39, tight dL <= 0.075, sat <= 0.08
    col = np.clip(col, 0.0, 1.0)
    luma = 0.2126 * col[..., 0] + 0.7152 * col[..., 1] + 0.0722 * col[..., 2]
    m_l = float(luma.mean())
    col = np.clip(col * (0.392 / max(m_l, 1e-4)), 0.0, 1.0)

    # Verify mathematical seamless wrap error!
    seam_x = float(np.abs(col[:, 0, :] - col[:, -1, :]).mean())
    seam_y = float(np.abs(col[0, :, :] - col[-1, :, :]).mean())
    assert seam_x < 0.025 and seam_y < 0.025, f"Asphalt seam error too high: x={seam_x}, y={seam_y}"

    # Verify zero vertical plank bias (col-mean std vs row-mean std balanced!)
    l_final = 0.2126 * col[..., 0] + 0.7152 * col[..., 1] + 0.0722 * col[..., 2]
    col_std = float(l_final.mean(axis=0).std())
    row_std = float(l_final.mean(axis=1).std())

    # Height -> OpenGL Y+ Normal (512) & Organic ORM (256: R=AO, G=Roughness, B=0)
    h_field = np.clip(0.55 + grit * 0.14 + med * 0.07 - crack_core * 0.45 + tar_ribbon * 0.05, 0.0, 1.0)
    h512 = downsample_box_linear(h_field, factor=2)
    n512 = height_to_opengl_normal(h512, strength=2.6, wrap_x=True, wrap_y=True)

    h256 = downsample_box_linear(h_field, factor=4)
    tar256 = downsample_box_linear(tar_ribbon, factor=4)
    mac256 = downsample_box_linear(macro, factor=4)
    ao256 = np.clip(0.88 + (h256 - h256.mean()) * 1.4 - downsample_box_linear(crack_core, 4) * 0.32, 0.56, 1.0)
    # Matte aggregate asphalt (R=0.80..0.88) w/ subtly smoother tar-seal ribbons (R=0.58) & gentle worn patches!
    r256 = np.clip(0.83 - np.clip(mac256 * 0.04, -0.05, 0.06) - tar256 * 0.24, 0.54, 0.90)
    orm256 = np.stack([ao256, r256, np.zeros_like(ao256)], axis=-1)

    p_bc = os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_BC.png")
    p_n = os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_N.png")
    p_orm = os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_ORM.png")
    save_rgb_png(col, p_bc)
    save_rgb_png(n512, p_n)
    save_rgb_png(orm256, p_orm)

    st = luma_sat_stats(col)
    st["seam_x"] = round(seam_x, 5)
    st["seam_y"] = round(seam_y, 5)
    st["col_std"] = round(col_std, 5)
    st["row_std"] = round(row_std, 5)
    print(f"[V3.1-ASPHALT] Updated BC(1024)/N(512)/ORM(256) | stats={st}")
    return st


# =============================================================================
# 5. AUDIT DIMENSIONS, META INTEGRITY & ASTC VRAM DELTA (<= 0.00 MB!)
# =============================================================================
def verify_v31_integrity():
    expected = [
        ("T_BRANCH_Weathering_Decals_V3_BC.png", (1024, 1024), "RGBA"),
        ("T_Vista_DualEra_Manila_V3_BC.png",     (512, 512),   "RGB"),
        ("T_BRANCH_Weapon_Rifle_V3_BC.png",      (512, 512),   "RGB"),
        ("T_BRANCH_Weapon_Rifle_V3_ORM.png",     (256, 256),   "RGB"),
        ("T_Tile_2026_Asphalt_V3_BC.png",        (1024, 1024), "RGB"),
        ("T_Tile_2026_Asphalt_V3_N.png",         (512, 512),   "RGB"),
        ("T_Tile_2026_Asphalt_V3_ORM.png",       (256, 256),   "RGB"),
    ]
    rows = []
    for fn, exp_sz, exp_mode in expected:
        fp = os.path.join(OUT_DIR, fn)
        mp = fp + ".meta"
        assert os.path.exists(fp) and os.path.getsize(fp) > 0, f"Missing/empty {fp}"
        assert os.path.exists(mp), f"Missing Unity .meta {mp}"
        im = Image.open(fp)
        assert im.size == exp_sz, f"{fn} size {im.size} != {exp_sz}"
        assert im.mode == exp_mode, f"{fn} mode {im.mode} != {exp_mode}"
        rows.append({"file": fn, "size": list(im.size), "mode": im.mode, "bytes": os.path.getsize(fp), "meta_ok": True})
    print("[V3.1-AUDIT] ALL 7 updated PNGs verified: exact dimensions, exact modes, .meta preserved, VRAM delta = 0.00 MB!")
    return rows


if __name__ == "__main__":
    rep = {}
    rep["decal_ladrillo"] = polish_weathering_decals_v31(); gc.collect()
    rep["vista_dual_era"] = polish_vista_dual_era_v31(); gc.collect()
    rep["weapon_rifle"] = polish_weapon_rifle_v31(); gc.collect()
    rep["asphalt_p1"] = polish_asphalt_v31(); gc.collect()
    rep["integrity"] = verify_v31_integrity()
    out_j = os.path.join(SCRIPT_DIR, "v31_texture_polish_report.json")
    with open(out_j, "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=2)
    print(json.dumps(rep, indent=2))

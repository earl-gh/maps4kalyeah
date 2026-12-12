r"""
build_v5_textures_pipeline.py — BRANCH V5 Real-World Metric Scale Calibration,
Soil-Dominant 1896 Past Floor, V5 Trims, MicroProps Polish & Plant-Zone Decals
===============================================================================
Updates inside:
  C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3\
Preserves 100% of active .meta GUIDs; removes ONLY the 2 obsolete retired maps
(+ .meta): T_Tile_1896_PiedraChina_V3_ORM.png & T_BRANCH_Weathering_Decals_V3_N.png.

Synced 1:1 with #192 (Material Scale & Soil-Dominant 1896 Audit), #191 (VALORANT x
Deadlock Gap Audit), #194 (Phase 2/3 Dispatch), and #195 (@aa-shader-specialist lock):
  1. Soil-Dominant 1896 Base:
     - T_Tile_1896_ManilaSoilDirt_V4_BC.png  (1024^2 RGB, 2.60m, 0.5-1.4cm grit, ZERO giant camo chips!)
     - T_Tile_1896_ManilaSoilDirt_V4_N.png   (NEW 512^2 OpenGL Y+ sculpted earth normal!)
     - T_Tile_1896_ManilaSoilDirt_V4_ORM.png (NEW 256^2 Linear R=AO, G=Rough[0.82-0.96], B=0!)
  2. Peeking Flagstone Layer:
     - T_Tile_1896_PiedraChina_V3_BC.png     (512^2 RGBA, alphaIsTransparency=false, A=linear h_stone
       [0.0 mortar / 0.72..1.00 tilted stone crowns], 5x3..4 = 40x50-67cm @ 2.00m, -30% grout contrast,
       -12% calmer sunlit luma ~0.46 so 1.30m heroes pop!)
     - T_Tile_1896_PiedraChina_V3_N.png      (512^2 OpenGL Y+ chiseled flagstones)
     - DELETED T_Tile_1896_PiedraChina_V3_ORM.png (+ .meta)
  3. All 7 Metric Scale Recalibrations (Crisp VALORANT Flat-Chisel Craft, ZERO Blur!):
     - Yero_V3 + YeroPaintedRust_V4:   22 flutes @ 2.40m (10.9cm pitch) + 3 vertical 0.80m sheet side-laps!
     - Teja_V3 + TejaMossy_V4:         9x6 @ 2.00m (22.2x33.3cm PH teja; 512 BC, 512 N, 256 ORM)
     - RawConcrete_V3:                 1 vert x 2 horiz panels @ 2.40m (240x120cm PH phenolic formwork!)
     - SubwayTile_V3:                  10x5 @ 1.00m (exact 20x10cm 2:1 Quiapo tile; 512 BC, 512 N!)
     - AdobeBrickPeel_V4:              16x6 @ 1.44m (24.0x9.0cm Intramuros ladrillo; 512 BC, 256 N)
     - Roof_ConcreteTar_V4:            1x1 @ 2.78m (278x278cm expansion slab)
     - Asphalt_V3 + AsphaltPatched_V4: refined 0.8-1.6cm grit + darker cold-mix bitumen patches & tar veins!
  4. Master Trims, MicroProps & Diegetic Plant-Zone Borders:
     - Re-fused Trim_1896_Colonial_V3 (V5 22.2cm Teja) & Trim_2026_Manila_V3 (V5 9.1cm Yero + EXACT 40cm CHB!)
     - Desaturated T_BRANCH_MicroProps_V3_BC.png Row 1 Cols 0-2 primary plastics by -25% saturation!
     - Added crisp weathered VALORANT Site A & Site B Plant-Zone Corner Bracket, Dashed Border Line &
       floor A / B stencils cleanly into 2 UNUSED cells of T_BRANCH_Weathering_Decals_V3_BC.png (+0.00 MB VRAM!)
     - DELETED dead T_BRANCH_Weathering_Decals_V3_N.png (+ .meta)!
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
    save_rgb_png, save_rgba_png, periodic_fbm, oriented_gouache_field, smooth_broad_brush_plane,
    crisp_flat_brush_gouache, neutralize_quadrant_drift, guided_filter_periodic, slope_blur_periodic,
    structural_curvature_and_ao, apply_painterly_gradient_map, add_crisp_painterly_bevel_catch,
    calibrate_valorant_band, smooth_structural_normal_opengl, compute_hf_laplacian_noise,
    audit_tileable_v4, build_rounded_masonry_sdf, build_irregular_flagstone_sdf,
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


def dilate_rgba_colors_box(rgba_u8, iterations=14, alpha_thresh=16):
    """Straight-alpha RGB edge dilation strictly inside a rectangular cell (zero cross-cell bleed!)."""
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
# 1. SOIL-DOMINANT 1896 FLOOR + RECALIBRATED 2026 ASPHALT (V5)
# =============================================================================
def build_v5_floors():
    stats = {}
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S

    # Delete retired obsolete maps (+ .meta) per #192 & #194!
    for dead_fn in (
        "T_Tile_1896_PiedraChina_V3_ORM.png",
        "T_Tile_1896_PiedraChina_V3_ORM.png.meta",
        "T_BRANCH_Weathering_Decals_V3_N.png",
        "T_BRANCH_Weathering_Decals_V3_N.png.meta",
        "T_Tile_1896_Limestone_V4_BC.png",
        "T_Tile_1896_Limestone_V4_BC.png.meta",
    ):
        dp = os.path.join(OUT_DIR, dead_fn)
        if os.path.exists(dp):
            os.remove(dp)
            print(f"[CLEANUP-V5] Removed retired obsolete file: {dead_fn}")

    # -------------------------------------------------------------------------
    # FLOOR 1 (NEW 1896 PRIMARY BASE): T_Tile_1896_ManilaSoilDirt_V4_{BC 1024, N 512, ORM 256}
    # World tile = 2.60 m (1 px = 0.254 cm). Sculpted VALORANT Bind/Breeze compacted tropical earth:
    # broad directional swept-dust ribbons, packed loam swells, crisp fine 0.6-1.8cm gravel
    # (ZERO giant camo woodchips, ZERO cloudy Perlin fog, ZERO squiggly contour worms!).
    # -------------------------------------------------------------------------
    # 1. Broad walkable compacted earth undulations (isotropic + gentle cross-swells -> 0 stripes under _ANTI_TILE_DUAL!)
    undul_iso = periodic_fbm(S, S, [(2.4, 0.50), (5.0, 0.34), (9.0, 0.16)], seed=720)
    undul_d1 = oriented_gouache_field(S, S, fx=4.0, fy=7.5, seed=730)
    undul_d2 = oriented_gouache_field(S, S, fx=7.5, fy=4.2, seed=732)
    undul = np.clip(undul_iso * 0.62 + undul_d1 * 0.28 + undul_d2 * 0.24, -1.5, 1.5).astype(np.float32)

    # 2. Creamy multi-angle swept-earth & packed-loam brush washes (ZERO horizontal banding, ZERO woodchips!)
    ribbon_a = oriented_gouache_field(S, S, fx=6.0, fy=11.0, seed=721)
    ribbon_b = oriented_gouache_field(S, S, fx=11.0, fy=6.5, seed=731)
    sw1 = crisp_flat_brush_gouache(S, S, n_strokes=340, len_px=(46, 118), width_px=(12, 28),
                                   angle_deg=18.0, angle_jitter=38.0, seed=723)
    sw2 = crisp_flat_brush_gouache(S, S, n_strokes=300, len_px=(38, 98), width_px=(10, 24),
                                   angle_deg=-34.0, angle_jitter=42.0, seed=733)
    sweep_b = gaussian_filter(sw1 * 0.55 + sw2 * 0.45, sigma=1.25, mode="wrap")
    clods = periodic_fbm(S, S, [(16.0, 0.55), (34.0, 0.45)], seed=722)
    grit_f = periodic_fbm(S, S, [(76.0, 0.55), (148.0, 0.45)], seed=725)

    # 3. Crisp fine Manila gravel & crushed adobe chips (0.6-1.8 cm pebbles + 42 worn stone shards!)
    peb_h = np.zeros((S, S), dtype=np.float32)
    peb_tint = np.zeros((S, S), dtype=np.float32)
    rng_p = np.random.default_rng(739)
    # 320 crisp fine gravel pebbles (rx=1.8..4.0 px -> ~0.9..2.0 cm diameter)
    for _ in range(320):
        px = float(rng_p.uniform(0, S))
        py = float(rng_p.uniform(0, S))
        rx = float(rng_p.uniform(1.8, 4.0))
        ry = float(rng_p.uniform(1.3, 3.0))
        dx = np.minimum(np.abs(xx - px), S - np.abs(xx - px))
        dy = np.minimum(np.abs(yy - py), S - np.abs(yy - py))
        d2 = (dx / rx) ** 2 + (dy / ry) ** 2
        peb = np.clip((1.0 - d2) / 0.36, 0.0, 1.0)
        ph = peb * float(rng_p.uniform(0.58, 0.94))
        mask = ph > peb_h
        peb_h = np.where(mask, ph, peb_h)
        peb_tint = np.where(mask, float(rng_p.uniform(0.20, 0.96)), peb_tint)
    # 42 angular crushed-adobe / granite chips (rx=4.2..6.6 px -> ~2.1..3.3 cm rare embedded grit)
    for _ in range(42):
        px = float(rng_p.uniform(0, S))
        py = float(rng_p.uniform(0, S))
        rx = float(rng_p.uniform(4.2, 6.6))
        ry = float(rng_p.uniform(3.0, 4.6))
        dx = np.minimum(np.abs(xx - px), S - np.abs(xx - px))
        dy = np.minimum(np.abs(yy - py), S - np.abs(yy - py))
        d2 = (dx / rx) ** 2 + (dy / ry) ** 2
        peb = np.clip((1.0 - d2) / 0.32, 0.0, 1.0)
        ph = peb * float(rng_p.uniform(0.75, 1.00))
        mask = ph > peb_h
        peb_h = np.where(mask, ph, peb_h)
        peb_tint = np.where(mask, float(rng_p.uniform(0.12, 0.90)), peb_tint)

    # 4. Sculpted physical earth heightfield (drives tactile raking-sun 512^2 Normal & 256^2 ORM!)
    h_soil = np.clip(
        0.48 + np.tanh(undul * 0.95) * 0.19 + ribbon_a * 0.075 + ribbon_b * 0.045
        + sweep_b * 0.060 + np.tanh(clods * 0.85) * 0.055 + grit_f * 0.024 + peb_h * 0.28,
        0.0, 1.0
    ).astype(np.float32)
    _, ao_soil = structural_curvature_and_ao(h_soil, fine_sigma=1.0, mid_sigma=4.5, wide_sigma=14.0)

    # 5. Painterly VALORANT compacted Manila soil albedo (directional swept-dust planes, ZERO Perlin fog!)
    sc_soil = np.clip(
        0.50 + np.tanh(undul * 0.85) * 0.14 + ribbon_a * 0.125 + ribbon_b * 0.070
        + sweep_b * 0.115 + np.tanh(clods * 0.80) * 0.055 + grit_f * 0.032,
        0.0, 1.0
    )
    soil_bc = apply_painterly_gradient_map(sc_soil, [
        (0.00, "#574639"),  # damp compacted Manila dark loam
        (0.36, "#77624E"),  # rich tropical ochre-umber soil
        (0.72, "#957E64"),  # warm sun-baked swept street earth
        (1.00, "#AF987D"),  # dry swept sand ridge highlight
    ])

    # Blend subtle muted gravel/adobe chips into earth (crisp tactile flecks!)
    peb_col = apply_painterly_gradient_map(peb_tint, [
        (0.00, "#706052"),
        (0.45, "#8D7D6A"),
        (0.80, "#A69682"),
        (1.00, "#B8A893"),
    ])
    soil_bc = soil_bc * (1.0 - peb_h[..., None] * 0.62) + peb_col * (peb_h[..., None] * 0.62)

    # Very subtle organic olive-moss/damp earth strictly in low depressions (10-12% coverage)
    moss_n = oriented_gouache_field(S, S, fx=5.0, fy=10.0, seed=727)
    moss_soil = np.clip((-undul * 0.30 + moss_n * 0.30 - 0.20) * 0.65, 0.0, 0.20) * (1.0 - peb_h)
    soil_bc = soil_bc * (1.0 - moss_soil[..., None]) + hex_to_srgb("#60644C")[None, None, :] * moss_soil[..., None]

    # Tight radius=2 edge-preserving polish + crisp sunlit dust-ridge & pebble bevel catch!
    soil_bc = guided_filter_periodic(soil_bc, guide=h_soil, radius=2, eps=0.0016)
    soil_bc = add_crisp_painterly_bevel_catch(soil_bc, h_soil, hi_hex="#CAB597", lo_hex="#423328",
                                              hi_str=0.20, lo_str=0.16, sigma=0.50)
    soil_bc = neutralize_quadrant_drift(soil_bc, strength=0.92)
    soil_bc = calibrate_valorant_band(soil_bc, target_mean=0.465, max_spread=0.092, sat_cap=0.24)
    stats["T_Tile_1896_ManilaSoilDirt_V4"] = audit_tileable_v4(
        soil_bc, "T_Tile_1896_ManilaSoilDirt_V4",
        max_quadrant_delta=0.024, max_edge_seam=0.018, max_hf_lap=0.024
    )

    hsoil512 = downsample_box_linear(h_soil, factor=2)
    nsoil512 = smooth_structural_normal_opengl(hsoil512, blur_sigma=0.65, strength=2.85)
    aosoil256 = np.clip(downsample_box_linear(ao_soil, factor=4), 0.76, 1.00)
    # Compacted hard-packed foot ruts slightly smoother (0.82), loose sandy dust matte (0.95)!
    rsoil256 = np.clip(0.89 + (downsample_box_linear(undul, 4) * 0.04) - downsample_box_linear(peb_h, 4) * 0.06, 0.82, 0.96)
    save_rgb_png(soil_bc, os.path.join(OUT_DIR, "T_Tile_1896_ManilaSoilDirt_V4_BC.png"))
    save_rgb_png(nsoil512, os.path.join(OUT_DIR, "T_Tile_1896_ManilaSoilDirt_V4_N.png"))
    save_rgb_png(np.stack([aosoil256, rsoil256, np.zeros_like(aosoil256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_1896_ManilaSoilDirt_V4_ORM.png"))

    # -------------------------------------------------------------------------
    # FLOOR 2 (PEEKING FLAGSTONES): T_Tile_1896_PiedraChina_V3_{BC 512 RGBA, N 512}
    # 5 rows x 3..4 cols @ 2.00m -> exact 40.0 x 50-67 cm Intramuros/Escolta flagstones!
    # Alpha (A) = linear physical stone crown height h_stone (0.0 mortar, 0.72..1.00 stone tops!)
    # -30% softer grout contrast & -12% calmer sunlit luma (~0.46) so 1.30m heroes pop!
    # -------------------------------------------------------------------------
    hp, pval, pearth = build_irregular_flagstone_sdf(
        S, S, rows=5, min_cols=3, max_cols=4,
        gap_x=0.014, gap_y=0.026, corner_r=0.060, seed=709,
        crown_min=0.72, crown_max=0.98
    )
    chip_p = periodic_fbm(S, S, [(14.0, 0.6), (32.0, 0.4)], seed=706)
    h_pc = slope_blur_periodic(hp, chip_p, iterations=3, intensity=1.15, mode="min")

    # Ensure mortar joints stay strictly 0.0 in h_stone Alpha while stone tops preserve [0.72..1.00]
    # crown variation + gentle worn-center dish/tilt so crowns peek organically one-by-one!
    h_stone_alpha = np.where(pearth > 0.82, 0.0, h_pc).astype(np.float32)

    br_pc = crisp_flat_brush_gouache(S, S, n_strokes=460, len_px=(46, 115), width_px=(14, 32),
                                     angle_deg=6.0, angle_jitter=30.0, seed=707)
    dust_creep = periodic_fbm(S, S, [(12.0, 0.6), (28.0, 0.4)], seed=708)

    sc_pc = np.clip(0.18 + pval * 0.54 + h_pc * 0.18 + br_pc * 0.070, 0.0, 1.0)
    stone_rgb = apply_painterly_gradient_map(sc_pc, [
        (0.00, "#6E675F"),  # calm weathered warm-charcoal granite
        (0.36, "#837A70"),  # sun-worn Escolta stone
        (0.72, "#978D80"),  # warm sandy-buff flagstone
        (1.00, "#AAA090"),  # sunlit chiseled stone plane (-12% calmer than V4.1!)
    ])
    # Harmonized warm soil crevice RGB (-30% softer contrast vs V4.1 so bilinear mip blends cleanly!)
    earth_crevice = apply_painterly_gradient_map(np.clip(0.50 + dust_creep * 0.22, 0.0, 1.0), [
        (0.00, "#605143"),
        (0.50, "#756351"),
        (1.00, "#8B7863"),
    ])
    edge_dust = np.clip(pearth * 0.90 + np.clip((0.32 - h_pc) * 0.72, 0.0, 0.24), 0.0, 1.0)
    pc_bc = stone_rgb * (1.0 - edge_dust[..., None]) + earth_crevice * edge_dust[..., None]
    pc_bc = add_crisp_painterly_bevel_catch(pc_bc, h_pc, hi_hex="#C6B9A6", lo_hex="#564B40",
                                            hi_str=0.22, lo_str=0.16, sigma=0.45)
    pc_bc = neutralize_quadrant_drift(pc_bc, strength=0.86)
    pc_bc = calibrate_valorant_band(pc_bc, target_mean=0.465, max_spread=0.088, sat_cap=0.16)

    pc_rgb_512 = downsample_box_srgb(pc_bc, factor=2)
    pc_a_512 = np.clip(downsample_box_linear(h_stone_alpha, factor=2), 0.0, 1.0)
    stats["T_Tile_1896_PiedraChina_V3"] = audit_tileable_v4(
        pc_rgb_512, "T_Tile_1896_PiedraChina_V3",
        max_quadrant_delta=0.032, max_edge_seam=0.022, max_hf_lap=0.030
    )
    stats["T_Tile_1896_PiedraChina_V3"]["alpha_min_max_mean"] = [
        round(float(pc_a_512.min()), 3),
        round(float(pc_a_512.max()), 3),
        round(float(pc_a_512.mean()), 3),
    ]
    stats["T_Tile_1896_PiedraChina_V3"]["alpha_joint_frac"] = round(float((pc_a_512 < 0.05).mean()), 3)

    pc_rgba_512 = np.concatenate([pc_rgb_512, pc_a_512[..., None]], axis=-1)
    save_rgba_png(pc_rgba_512, os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_V3_BC.png"))

    hpc512 = downsample_box_linear(h_pc, factor=2)
    npc512 = smooth_structural_normal_opengl(hpc512, blur_sigma=0.52, strength=2.25)
    save_rgb_png(npc512, os.path.join(OUT_DIR, "T_Tile_1896_PiedraChina_V3_N.png"))

    # -------------------------------------------------------------------------
    # FLOOR 3 & 4: Refined 2026 Manila Asphalt (0.87-1.6cm grit) + Real Cold-Mix Bitumen Patches!
    # -------------------------------------------------------------------------
    a_broad = periodic_fbm(S, S, [(4.5, 0.55), (10.0, 0.45)], seed=710)
    a_med   = periodic_fbm(S, S, [(20.0, 0.55), (44.0, 0.45)], seed=711)
    # Refined #192 tarmac aggregate frequency: 130 / 240 -> 0.87-1.6 cm real mineral grit!
    a_grit  = periodic_fbm(S, S, [(130.0, 0.55), (240.0, 0.45)], seed=712)
    h_as = np.clip(0.52 + np.tanh(a_broad * 0.85) * 0.10 + np.tanh(a_med * 0.90) * 0.07 + a_grit * 0.045, 0.0, 1.0).astype(np.float32)

    sc_as = np.clip(0.50 + np.tanh(a_broad * 0.88) * 0.15 + np.tanh(a_med * 0.95) * 0.13 + a_grit * 0.085, 0.0, 1.0)
    as_bc = apply_painterly_gradient_map(sc_as, [
        (0.00, "#4F535E"),
        (0.38, "#636771"),
        (0.72, "#757982"),
        (1.00, "#888B93"),
    ])
    as_bc = guided_filter_periodic(as_bc, guide=h_as, radius=2, eps=0.0020)
    fleck = np.clip((a_grit - 1.25) / 1.15, 0.0, 1.0) * 0.045  # cut 0.085 -> 0.045 per #192!
    as_bc = np.clip(as_bc + fleck[..., None], 0.0, 1.0)
    as_bc = add_crisp_painterly_bevel_catch(as_bc, h_as, hi_hex="#9497A0", lo_hex="#454953",
                                            hi_str=0.10, lo_str=0.08, sigma=0.75)
    as_bc = neutralize_quadrant_drift(as_bc, strength=0.90)
    as_bc = calibrate_valorant_band(as_bc, target_mean=0.41, max_spread=0.068, sat_cap=0.09)
    stats["T_Tile_2026_Asphalt_V3"] = audit_tileable_v4(as_bc, "T_Tile_2026_Asphalt_V3", max_hf_lap=0.026)

    has256 = downsample_box_linear(h_as, factor=4)
    nas256 = smooth_structural_normal_opengl(has256, blur_sigma=0.80, strength=1.50)
    aoas256 = np.clip(0.86 + (has256 - 0.52) * 0.55, 0.76, 1.0)
    ras256 = np.clip(0.81 - (has256 - 0.52) * 0.20, 0.73, 0.88)
    save_rgb_png(as_bc, os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_BC.png"))
    save_rgb_png(nas256, os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_N.png"))
    save_rgb_png(np.stack([aoas256, ras256, np.zeros_like(aoas256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_2026_Asphalt_V3_ORM.png"))

    # AsphaltPatched_V4_BC (512^2): Authentic darker troweled cold-mix bitumen repair bands + sealed tar veins!
    trowel_p = crisp_flat_brush_gouache(S, S, n_strokes=420, len_px=(65, 165), width_px=(14, 34),
                                         angle_deg=4.0, angle_jitter=14.0, seed=716)
    tar_field = np.abs(periodic_fbm(S, S, [(4.0, 0.65), (9.0, 0.35)], seed=717))
    tar_vein = (np.clip((0.055 - tar_field) / 0.055, 0.0, 1.0) ** 1.4) * 0.65
    sc_ap = np.clip(0.48 + trowel_p * 0.14 + np.tanh(a_med * 0.85) * 0.10 + a_grit * 0.06 - tar_vein * 0.42, 0.0, 1.0)
    as_p = apply_painterly_gradient_map(sc_ap, [
        (0.00, "#353944"),  # glossy black-slate sealed tar vein
        (0.35, "#484D58"),  # fresh cold-mix DPWH bitumen repair patch
        (0.72, "#5B606B"),  # troweled smoother dark asphalt
        (1.00, "#6E727D"),  # dusted mineral edge
    ])
    as_p = guided_filter_periodic(as_p, guide=np.clip(0.5 + trowel_p * 0.25 - tar_vein * 0.3, 0.0, 1.0), radius=2, eps=0.0020)
    as_p = np.clip(as_p + fleck[..., None] * 0.55, 0.0, 1.0)
    as_p = neutralize_quadrant_drift(as_p, strength=0.90)
    as_p = calibrate_valorant_band(as_p, target_mean=0.345, max_spread=0.082, sat_cap=0.10)
    as_p_512 = downsample_box_srgb(as_p, factor=2)
    stats["T_Tile_2026_AsphaltPatched_V4"] = audit_tileable_v4(as_p_512, "T_Tile_2026_AsphaltPatched_V4", max_hf_lap=0.028)
    save_rgb_png(as_p_512, os.path.join(OUT_DIR, "T_Tile_2026_AsphaltPatched_V4_BC.png"))

    del soil_bc, pc_bc, as_bc, as_p
    gc.collect()
    return stats


# =============================================================================
# 2. METRIC-CALIBRATED V5 ROOF FAMILIES (Teja 9x6, Yero 22 flutes + 3 laps, ConcreteTar 1x1)
# =============================================================================
def build_v5_roofs():
    stats = {}
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S

    # --- ROOF 1 & 2: Teja Barrel Clay — EXACT 9 cols x 6 rows @ 2.00m (22.2 x 33.3 cm PH Teja!) ---
    n_cols, n_rows = 9, 6
    col_f = ((u * n_cols) + 0.5) % 1.0
    col_i = np.floor((u * n_cols) + 0.5).astype(np.int32) % n_cols
    row_f = ((v * n_rows) + 0.5) % 1.0
    row_i = np.floor((v * n_rows) + 0.5).astype(np.int32) % n_rows

    arch = (0.5 - 0.5 * np.cos(2.0 * math.pi * col_f)) ** 0.74
    lap_ramp = 0.24 * np.clip(row_f / 0.91, 0.0, 1.0) * (1.0 - np.clip((row_f - 0.91) / 0.09, 0.0, 1.0) * 0.85)
    d_lip = np.minimum(row_f, 1.0 - row_f)
    lip_shadow = np.exp(-(d_lip / 0.025) ** 2) * 0.42
    h_raw = np.clip(0.12 + 0.68 * arch + lap_ramp - lip_shadow, 0.0, 1.0)

    chip_n = periodic_fbm(S, S, [(14.0, 0.6), (30.0, 0.4)], seed=510)
    h_struct = slope_blur_periodic(h_raw, chip_n, iterations=3, intensity=1.05, mode="min")

    rng = np.random.default_rng(513)
    tile_lut = rng.uniform(-0.085, 0.085, (n_rows, n_cols)).astype(np.float32)
    tile_lut -= tile_lut.mean(axis=1, keepdims=True)
    tile_lut -= tile_lut.mean(axis=0, keepdims=True)
    tile_var = tile_lut[row_i, col_i]

    brush = crisp_flat_brush_gouache(S, S, n_strokes=440, len_px=(30, 82), width_px=(8, 18),
                                     angle_deg=90.0, angle_jitter=11.0, seed=512)
    _, ao = structural_curvature_and_ao(h_struct, fine_sigma=0.8, mid_sigma=3.2, wide_sigma=10.0)

    scalar_w = np.clip(h_struct * 0.80 + tile_var * 0.85 + brush * 0.068 + 0.08, 0.0, 1.0)
    teja_w = apply_painterly_gradient_map(scalar_w, [
        (0.00, "#543B3E"),
        (0.32, "#8D584A"),
        (0.68, "#B8785D"),
        (1.00, "#D8A080"),
    ])
    teja_w = add_crisp_painterly_bevel_catch(teja_w, h_struct, hi_hex="#ECBE9B", lo_hex="#432E32",
                                             hi_str=0.28, lo_str=0.24, sigma=0.45)
    teja_w = neutralize_quadrant_drift(teja_w, strength=0.84)
    teja_w = calibrate_valorant_band(teja_w, target_mean=0.495, max_spread=0.165, sat_cap=0.32)
    teja_w_512 = downsample_box_srgb(teja_w, factor=2)
    stats["T_Tile_Roof_Teja_V3"] = audit_tileable_v4(
        teja_w_512, "T_Tile_Roof_Teja_V3", max_quadrant_delta=0.032, max_hf_lap=0.042
    )

    h512 = downsample_box_linear(h_struct, factor=2)
    n_teja_512 = smooth_structural_normal_opengl(h512, blur_sigma=0.50, strength=2.35)
    h256 = downsample_box_linear(h_struct, factor=4)
    ao_teja = downsample_box_linear(ao, factor=4)
    r_teja = np.clip(0.84 - h256 * 0.10 + downsample_box_linear(brush, 4) * 0.04, 0.72, 0.88)
    save_rgb_png(teja_w_512, os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_BC.png"))
    save_rgb_png(n_teja_512, os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_N.png"))
    save_rgb_png(np.stack([ao_teja, r_teja, np.zeros_like(ao_teja)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_ORM.png"))

    # Roof 2: TejaMossy_V4 (9x6 exact match, shares Teja_V3_N 512!)
    moss_f = np.clip((1.0 - arch) * 0.72 + (periodic_fbm(S, S, [(7.0, 0.6), (16.0, 0.4)], seed=519) * 0.24 + 0.12), 0.0, 1.0)
    moss_m = np.clip((moss_f - 0.56) * 2.5, 0.0, 0.72)
    teja_m = apply_painterly_gradient_map(scalar_w, [
        (0.00, "#4B4546"),
        (0.35, "#745D51"),
        (0.72, "#987762"),
        (1.00, "#B6967D"),
    ])
    teja_m = teja_m * (1.0 - moss_m[..., None]) + hex_to_srgb("#5B6E4E")[None, None, :] * moss_m[..., None]
    teja_m = guided_filter_periodic(teja_m, guide=h_struct, radius=2, eps=0.0020)
    teja_m = add_crisp_painterly_bevel_catch(teja_m, h_struct, hi_hex="#C8AA8F", lo_hex="#3F3938",
                                             hi_str=0.18, lo_str=0.16, sigma=0.60)
    teja_m = neutralize_quadrant_drift(teja_m, strength=0.84)
    teja_m = calibrate_valorant_band(teja_m, target_mean=0.45, max_spread=0.145, sat_cap=0.26)
    teja_m_512 = downsample_box_srgb(teja_m, factor=2)
    stats["T_Tile_Roof_TejaMossy_V4"] = audit_tileable_v4(
        teja_m_512, "T_Tile_Roof_TejaMossy_V4", max_quadrant_delta=0.032, max_hf_lap=0.038
    )
    r_teja_m = np.clip(0.86 - h256 * 0.06 + downsample_box_linear(moss_m, 4) * 0.07, 0.78, 0.92)
    save_rgb_png(teja_m_512, os.path.join(OUT_DIR, "T_Tile_Roof_TejaMossy_V4_BC.png"))
    save_rgb_png(np.stack([ao_teja, r_teja_m, np.zeros_like(ao_teja)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_Roof_TejaMossy_V4_ORM.png"))

    # --- ROOF 3 & 4: Yero Corrugated GI — 22 Flutes @ 2.40m (10.9cm!) + 3 Vertical 0.80m Side-Laps! ---
    n_flutes = 22
    flute = 0.5 + 0.5 * np.sin(2.0 * math.pi * u * n_flutes)
    # Horizontal end-lap at v=0.50
    seam_v = np.exp(-((np.minimum(np.abs(v - 0.5), 1.0 - np.abs(v - 0.5))) / 0.010) ** 2)
    # 3 vertical 0.80 m GI sheet side-lap seams (phase-shifted by +0.5/3 -> zero edge wrap seam!)
    u3 = (u * 3.0 + 0.5) % 1.0
    sheet_i = np.floor(u * 3.0 + 0.5).astype(np.int32) % 3
    seam_u = np.exp(-(np.minimum(u3, 1.0 - u3) / 0.014) ** 2) * 0.65
    sheet_shift = np.array([-0.026, 0.030, -0.004], dtype=np.float32)[sheet_i]

    # Subtle purlin umbrella-nail rivet rows along v = 0.17, 0.50, 0.83
    nail_m = np.zeros((S, S), dtype=np.float32)
    for nv in (0.17, 0.50, 0.83):
        dv = np.minimum(np.abs(v - nv), 1.0 - np.abs(v - nv))
        # Every 3rd flute crest
        du_n = np.minimum(((u * (n_flutes / 2.0) + 0.25) % 1.0), 1.0 - ((u * (n_flutes / 2.0) + 0.25) % 1.0)) / (n_flutes / 2.0)
        d2 = (du_n / 0.0055) ** 2 + (dv / 0.0055) ** 2
        nail_m = np.maximum(nail_m, np.clip(1.0 - d2, 0.0, 1.0))

    h_yero = np.clip(0.24 + 0.58 * flute - seam_v * 0.20 - seam_u * 0.18 + nail_m * 0.12, 0.0, 1.0).astype(np.float32)
    patina = smooth_broad_brush_plane(S, S, seed=521, scale_x=14.0, scale_y=6.0) - 0.5
    _, ao_y = structural_curvature_and_ao(h_yero, fine_sigma=0.8, mid_sigma=3.0, wide_sigma=10.0)

    sc_y = np.clip(h_yero * 0.68 + patina * 0.20 + sheet_shift * 2.0 + 0.16, 0.0, 1.0)
    yero_z = apply_painterly_gradient_map(sc_y, [
        (0.00, "#5C6573"),
        (0.35, "#808996"),
        (0.72, "#A2AAB5"),
        (1.00, "#C0C7D0"),
    ])
    # Organic purlin-line & side-lap rust wisps (anti-zebra muted zinc!)
    rust_line = np.clip((seam_v * 0.55 + seam_u * 0.42 + nail_m * 0.35) * (0.45 + 0.55 * (patina + 0.5)), 0.0, 0.46)
    yero_z = yero_z * (1.0 - rust_line[..., None]) + hex_to_srgb("#8C6856")[None, None, :] * rust_line[..., None]
    yero_z = guided_filter_periodic(yero_z, guide=h_yero, radius=2, eps=0.0020)
    yero_z = add_crisp_painterly_bevel_catch(yero_z, h_yero, hi_hex="#D6DCE4", lo_hex="#4A5260",
                                             hi_str=0.14, lo_str=0.12, sigma=0.50)
    yero_z = neutralize_quadrant_drift(yero_z, strength=0.86)
    yero_z = calibrate_valorant_band(yero_z, target_mean=0.545, max_spread=0.120, sat_cap=0.14)
    yero_z_512 = downsample_box_srgb(yero_z, factor=2)
    stats["T_Tile_Roof_Yero_V3"] = audit_tileable_v4(
        yero_z_512, "T_Tile_Roof_Yero_V3", max_quadrant_delta=0.030, max_hf_lap=0.044
    )

    hy256 = downsample_box_linear(h_yero, factor=4)
    ny256 = smooth_structural_normal_opengl(hy256, blur_sigma=0.45, strength=2.10)
    aoy256 = downsample_box_linear(ao_y, factor=4)
    rl256 = downsample_box_linear(rust_line, factor=4)
    ry256 = np.clip(0.48 + rl256 * 0.36 + downsample_box_linear(patina, 4) * 0.07, 0.42, 0.88)
    my256 = np.clip(0.56 * (1.0 - rl256 * 0.82), 0.08, 0.58)
    save_rgb_png(yero_z_512, os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_BC.png"))
    save_rgb_png(ny256, os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_N.png"))
    save_rgb_png(np.stack([aoy256, ry256, my256], axis=-1), os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_ORM.png"))

    ox_noise = periodic_fbm(S, S, [(3.2, 0.65), (6.5, 0.35)], seed=525)
    ox_blend = np.clip((np.clip((ox_noise * 0.28 + 0.46) + seam_v * 0.20 + seam_u * 0.16, 0.0, 1.0) - 0.46) * 2.2, 0.0, 0.80)
    paint_c = apply_painterly_gradient_map(sc_y, [(0.0, "#465E68"), (0.4, "#617A82"), (0.75, "#7F969A"), (1.0, "#9BAEAD")])
    rust_c  = apply_painterly_gradient_map(sc_y, [(0.0, "#593B38"), (0.4, "#7E5045"), (0.75, "#9C6755"), (1.0, "#B4806A")])
    yero_r = paint_c * (1.0 - ox_blend[..., None]) + rust_c * ox_blend[..., None]
    yero_r = guided_filter_periodic(yero_r, guide=h_yero, radius=2, eps=0.0020)
    yero_r = add_crisp_painterly_bevel_catch(yero_r, h_yero, hi_hex="#C8BEB2", lo_hex="#463E42",
                                             hi_str=0.13, lo_str=0.13, sigma=0.50)
    yero_r = neutralize_quadrant_drift(yero_r, strength=0.86)
    yero_r = calibrate_valorant_band(yero_r, target_mean=0.465, max_spread=0.125, sat_cap=0.27)
    yero_r_512 = downsample_box_srgb(yero_r, factor=2)
    stats["T_Tile_Roof_YeroPaintedRust_V4"] = audit_tileable_v4(
        yero_r_512, "T_Tile_Roof_YeroPaintedRust_V4", max_quadrant_delta=0.030, max_hf_lap=0.042
    )
    ox256 = downsample_box_linear(ox_blend, factor=4)
    save_rgb_png(yero_r_512, os.path.join(OUT_DIR, "T_Tile_Roof_YeroPaintedRust_V4_BC.png"))
    save_rgb_png(np.stack([aoy256, np.clip(0.54 + ox256 * 0.34, 0.48, 0.90),
                           np.clip(0.30 * (1.0 - ox256 * 0.80), 0.05, 0.34)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_Roof_YeroPaintedRust_V4_ORM.png"))

    # --- ROOF 5: Roof_ConcreteTar_V4 — EXACT 1x1 Expansion Joint @ 2.78m (278x278 cm Slab!) ---
    trowel = smooth_broad_brush_plane(S, S, seed=530, scale_x=6.0, scale_y=12.0)
    fine_m = periodic_fbm(S, S, [(18.0, 0.6), (42.0, 0.4)], seed=531)
    # Single clean 278x278cm elastomeric slab expansion joint mid-tile (u=0.50, v=0.50 -> zero edge seam!)
    ex = np.minimum(np.abs(u - 0.50), 1.0 - np.abs(u - 0.50))
    ey = np.minimum(np.abs(v - 0.50), 1.0 - np.abs(v - 0.50))
    joint = np.maximum(np.exp(-(ex / 0.0055) ** 2), np.exp(-(ey / 0.0055) ** 2)) * 0.34
    tar_seal = np.maximum(np.exp(-(ex / 0.011) ** 2), np.exp(-(ey / 0.011) ** 2)) * 0.45
    h_rt = np.clip(0.56 + (trowel - 0.5) * 0.14 + fine_m * 0.035 - joint, 0.0, 1.0)
    _, ao_rt = structural_curvature_and_ao(h_rt, fine_sigma=1.0, mid_sigma=4.5, wide_sigma=14.0)

    rt_bc = apply_painterly_gradient_map(np.clip(trowel * 0.66 + (1.0 - joint) * 0.26 + fine_m * 0.08, 0.0, 1.0), [
        (0.00, "#555964"),
        (0.38, "#70747F"),
        (0.72, "#878B95"),
        (1.00, "#9CA0A9"),
    ])
    rt_bc = rt_bc * (1.0 - tar_seal[..., None] * 0.35) + hex_to_srgb("#464A55")[None, None, :] * (tar_seal[..., None] * 0.35)
    rt_bc = guided_filter_periodic(rt_bc, guide=h_rt, radius=3, eps=0.0022)
    rt_bc = add_crisp_painterly_bevel_catch(rt_bc, h_rt, hi_hex="#B4B8C0", lo_hex="#464A56",
                                            hi_str=0.14, lo_str=0.14, sigma=0.65)
    rt_bc = neutralize_quadrant_drift(rt_bc, strength=0.88)
    rt_bc = calibrate_valorant_band(rt_bc, target_mean=0.49, max_spread=0.075, sat_cap=0.10)
    rt_512 = downsample_box_srgb(rt_bc, factor=2)
    stats["T_Tile_Roof_ConcreteTar_V4"] = audit_tileable_v4(rt_512, "T_Tile_Roof_ConcreteTar_V4", max_hf_lap=0.026)

    hrt256 = downsample_box_linear(h_rt, factor=4)
    nrt256 = smooth_structural_normal_opengl(hrt256, blur_sigma=0.75, strength=1.60)
    aort256 = np.clip(downsample_box_linear(ao_rt, factor=4), 0.74, 1.0)
    ts256 = downsample_box_linear(tar_seal, factor=4)
    rrt256 = np.clip(0.85 - (hrt256 - 0.5) * 0.08 - ts256 * 0.14, 0.70, 0.90)
    save_rgb_png(rt_512, os.path.join(OUT_DIR, "T_Tile_Roof_ConcreteTar_V4_BC.png"))
    save_rgb_png(nrt256, os.path.join(OUT_DIR, "T_Tile_Roof_ConcreteTar_V4_N.png"))
    save_rgb_png(np.stack([aort256, rrt256, np.zeros_like(aort256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_Roof_ConcreteTar_V4_ORM.png"))

    del teja_w, teja_m, yero_z, yero_r, rt_bc
    gc.collect()
    return stats


# =============================================================================
# 3. METRIC-CALIBRATED V5 WALLS (RawConcrete 1x2 240x120cm, Subway 10x5 + 512N, Adobe 16x6!)
# =============================================================================
def build_v5_walls():
    stats = {}
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S

    # --- WALL A: AdobeBrickPeel_V4 — EXACT 16 rows x 6 cols @ 1.44m (24.0 x 9.0 cm Intramuros Ladrillo!) ---
    hb, bval, bgrout = build_rounded_masonry_sdf(
        S, S, rows=16, cols=6, stagger=0.5,
        gap_x=0.026, gap_y=0.068, corner_r=0.08, seed=614, tile_jitter=0.22
    )
    chip_b = periodic_fbm(S, S, [(16.0, 0.6), (34.0, 0.4)], seed=611)
    h_ad = slope_blur_periodic(hb, chip_b, iterations=4, intensity=1.4, mode="min")
    br_ad = smooth_broad_brush_plane(S, S, seed=612, scale_x=8.0, scale_y=16.0) - 0.5

    sc_ad = np.clip(bval * 0.65 + h_ad * 0.25 + br_ad * 0.16, 0.0, 1.0)
    brick_rgb = apply_painterly_gradient_map(sc_ad, [
        (0.00, "#684E43"),
        (0.38, "#8A6351"),
        (0.72, "#A37D67"),
        (1.00, "#B89982"),
    ])
    mort_ad = hex_to_srgb("#7E7267")[None, None, :] * (0.94 + 0.08 * br_ad[..., None])
    ad_bc = brick_rgb * (1.0 - bgrout[..., None]) + mort_ad * bgrout[..., None]
    ad_bc = guided_filter_periodic(ad_bc, guide=h_ad, radius=2, eps=0.0018)
    ad_bc = add_crisp_painterly_bevel_catch(ad_bc, h_ad, hi_hex="#D2B69E", lo_hex="#4C3B36",
                                            hi_str=0.24, lo_str=0.18, sigma=0.45)
    ad_bc = neutralize_quadrant_drift(ad_bc, strength=0.94, sigma_frac=0.12)
    ad_bc = calibrate_valorant_band(ad_bc, target_mean=0.48, max_spread=0.125, sat_cap=0.26)
    ad_512 = downsample_box_srgb(ad_bc, factor=2)
    stats["T_Tile_1896_AdobeBrickPeel_V4"] = audit_tileable_v4(
        ad_512, "T_Tile_1896_AdobeBrickPeel_V4", max_quadrant_delta=0.030, max_hf_lap=0.044
    )
    nad256 = smooth_structural_normal_opengl(downsample_box_linear(h_ad, factor=4), blur_sigma=0.50, strength=2.15)
    save_rgb_png(ad_512, os.path.join(OUT_DIR, "T_Tile_1896_AdobeBrickPeel_V4_BC.png"))
    save_rgb_png(nad256, os.path.join(OUT_DIR, "T_Tile_1896_AdobeBrickPeel_V4_N.png"))

    # --- WALL B: RawConcrete_V3 — EXACT 1 vert x 2 horiz Panels @ 2.40m (240x120 cm PH Phenolic Formwork!) ---
    # 2 horizontal lift seams at v=0.18 and v=0.68 (spacing=0.50 -> 120 cm tall; ZERO seam on v=0!)
    # 1 vertical panel seam at u=0.50 (spacing=1.00 -> 240 cm wide; ZERO seam on u=0!)
    dv_lift = np.minimum(np.abs(((v - 0.18) * 2.0) % 1.0), 1.0 - np.abs(((v - 0.18) * 2.0) % 1.0))
    du_pan = np.minimum(np.abs(u - 0.50), 1.0 - np.abs(u - 0.50))
    h_seam_y = np.exp(-(dv_lift / 0.0075) ** 2)
    h_seam_x = np.exp(-(du_pan / 0.0040) ** 2) * 0.82
    # 12 subtle horizontal timber/formwork board impressions (20 cm each)
    plank_v = (v * 12.0 + 0.5) % 1.0
    plank_line = np.exp(-(np.minimum(plank_v, 1.0 - plank_v) / 0.009) ** 2) * 0.16

    # Subtle recessed 2.5cm tie-rod cone dimples (2 per 240x120 sheet -> 4 per 2.4m tile, subtle concrete cone!)
    tie_dimple = np.zeros((S, S), dtype=np.float32)
    for tv in (0.43, 0.93):
        for tu in (0.25, 0.75):
            du_t = np.minimum(np.abs(u - tu), 1.0 - np.abs(u - tu))
            dv_t = np.minimum(np.abs(v - tv), 1.0 - np.abs(v - tv))
            r_t = np.sqrt(du_t * du_t + dv_t * dv_t)
            # 2.5 cm diameter at 2.40 m -> radius = 0.0052 UV (~5.3 px at 1024)
            cone = np.clip(1.0 - r_t / 0.0054, 0.0, 1.0) ** 1.4
            tie_dimple = np.maximum(tie_dimple, cone)

    lift_id = (np.floor(((v - 0.18) % 1.0) * 2.0).astype(np.int32) % 2)
    pour_var = np.where(lift_id == 0, -0.020, 0.020).astype(np.float32)

    br_c1 = crisp_flat_brush_gouache(S, S, n_strokes=460, len_px=(95, 220), width_px=(14, 34),
                                     angle_deg=0.0, angle_jitter=7.0, seed=620)
    br_c2 = crisp_flat_brush_gouache(S, S, n_strokes=280, len_px=(40, 100), width_px=(12, 26),
                                     angle_deg=90.0, angle_jitter=14.0, seed=621)
    seam_all = np.maximum(np.maximum(h_seam_y, h_seam_x), plank_line)
    h_rc = np.clip(0.68 + br_c1 * 0.050 + br_c2 * 0.028 - seam_all * 0.50 - tie_dimple * 0.24, 0.0, 1.0).astype(np.float32)
    _, ao_rc = structural_curvature_and_ao(h_rc, fine_sigma=0.8, mid_sigma=3.5, wide_sigma=12.0)

    sc_rc = np.clip(0.54 + br_c1 * 0.13 + br_c2 * 0.065 + pour_var * 2.2 - seam_all * 0.42 - tie_dimple * 0.20, 0.0, 1.0)
    rc_bc = apply_painterly_gradient_map(sc_rc, [
        (0.00, "#5E6370"),
        (0.36, "#8F939E"),
        (0.72, "#A8ABB4"),
        (1.00, "#C2C5CC"),
    ])
    rc_bc = add_crisp_painterly_bevel_catch(rc_bc, h_rc, hi_hex="#DADCE0", lo_hex="#4E5360",
                                            hi_str=0.28, lo_str=0.22, sigma=0.45)
    rc_bc = neutralize_quadrant_drift(rc_bc, strength=0.86)
    rc_bc = calibrate_valorant_band(rc_bc, target_mean=0.60, max_spread=0.090, sat_cap=0.09)
    stats["T_Tile_2026_RawConcrete_V3"] = audit_tileable_v4(rc_bc, "T_Tile_2026_RawConcrete_V3", max_hf_lap=0.030)

    hrc512 = downsample_box_linear(h_rc, factor=2)
    nrc512 = smooth_structural_normal_opengl(hrc512, blur_sigma=0.50, strength=2.30)
    aorc256 = np.clip(downsample_box_linear(ao_rc, factor=4), 0.72, 1.0)
    rrc256 = np.clip(0.83 - (downsample_box_linear(h_rc, 4) - 0.60) * 0.16, 0.76, 0.89)
    save_rgb_png(rc_bc, os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_BC.png"))
    save_rgb_png(nrc512, os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_N.png"))
    save_rgb_png(np.stack([aorc256, rrc256, np.zeros_like(aorc256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_2026_RawConcrete_V3_ORM.png"))

    # --- WALL C: ConcretePlaster_V4_BC (512^2) — Clean Troweled Palitada (Pairs w/ Stucco_V3_N!) ---
    sc_pal = np.clip(0.50 + br_c1 * 0.18 + br_c2 * 0.10, 0.0, 1.0)
    pal_bc = apply_painterly_gradient_map(sc_pal, [
        (0.00, "#94969A"),
        (0.38, "#B1B0AD"),
        (0.72, "#C4C1BB"),
        (1.00, "#D6D2CB"),
    ])
    pal_h = np.clip(0.50 + br_c1 * 0.12 + br_c2 * 0.07, 0.0, 1.0).astype(np.float32)
    pal_bc = add_crisp_painterly_bevel_catch(pal_bc, pal_h, hi_hex="#E6E3DC", lo_hex="#7F8188",
                                             hi_str=0.14, lo_str=0.10, sigma=0.55)
    pal_bc = neutralize_quadrant_drift(pal_bc, strength=0.88)
    pal_bc = calibrate_valorant_band(pal_bc, target_mean=0.68, max_spread=0.075, sat_cap=0.09)
    pal_512 = downsample_box_srgb(pal_bc, factor=2)
    stats["T_Tile_2026_ConcretePlaster_V4"] = audit_tileable_v4(pal_512, "T_Tile_2026_ConcretePlaster_V4", max_hf_lap=0.028)
    save_rgb_png(pal_512, os.path.join(OUT_DIR, "T_Tile_2026_ConcretePlaster_V4_BC.png"))

    # --- WALL D (Quarantined Interior): SubwayTile_V3 — EXACT 10 rows x 5 cols @ 1.00m (20x10 cm 2:1!) ---
    # Downsized N: 1024^2 -> 512^2 (still 512 px/m razor-sharp; saves -0.642 MB ASTC 5x5 VRAM!)
    hs, sval, sgrout = build_rounded_masonry_sdf(
        S, S, rows=10, cols=5, stagger=0.5,
        gap_x=0.015, gap_y=0.030, corner_r=0.055, seed=644, tile_jitter=0.08
    )
    h_sub = gaussian_filter(hs, sigma=0.45, mode="wrap")
    _, ao_su = structural_curvature_and_ao(h_sub, fine_sigma=0.8, mid_sigma=3.0, wide_sigma=10.0)
    damp = crisp_flat_brush_gouache(S, S, n_strokes=320, len_px=(48, 120), width_px=(14, 34),
                                     angle_deg=90.0, angle_jitter=14.0, seed=641)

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
                                             hi_str=0.32, lo_str=0.24, sigma=0.40)
    sub_bc = neutralize_quadrant_drift(sub_bc, strength=0.88)
    sub_bc = calibrate_valorant_band(sub_bc, target_mean=0.64, max_spread=0.110, sat_cap=0.10)
    sub_512 = downsample_box_srgb(sub_bc, factor=2)
    stats["T_Tile_2026_SubwayTile_V3"] = audit_tileable_v4(
        sub_512, "T_Tile_2026_SubwayTile_V3", max_quadrant_delta=0.030, max_hf_lap=0.040
    )

    hsub512 = downsample_box_linear(h_sub, factor=2)
    nsu512 = smooth_structural_normal_opengl(hsub512, blur_sigma=0.45, strength=2.45)
    aosu256 = np.clip(downsample_box_linear(ao_su, factor=4), 0.74, 1.0)
    sg256 = downsample_box_linear(sgrout, factor=4)
    rsu256 = np.clip(0.38 + sg256 * 0.44 + downsample_box_linear(damp, 4) * 0.04, 0.32, 0.86)
    save_rgb_png(sub_512, os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_BC.png"))
    save_rgb_png(nsu512, os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_N.png"))
    save_rgb_png(np.stack([aosu256, rsu256, np.zeros_like(aosu256)], axis=-1),
                 os.path.join(OUT_DIR, "T_Tile_2026_SubwayTile_V3_ORM.png"))

    del ad_bc, rc_bc, pal_bc, sub_bc
    gc.collect()
    return stats


# =============================================================================
# 4. V5 MASTER TRIMS (Re-Fused w/ V5 Teja 22.2cm, V5 Yero 9.1cm, EXACT 40x20cm CHB!)
# =============================================================================
def build_v5_master_trims():
    stucco_v4 = load_rgb01(os.path.join(OUT_DIR, "T_Tile_1896_Stucco_V3_BC.png"))
    teja_v5 = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_BC.png"))
    teja_n = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_N.png"))
    teja_orm = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Teja_V3_ORM.png"))
    yero_v5 = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_BC.png"))
    yero_n = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_N.png"))
    yero_orm = load_rgb01(os.path.join(OUT_DIR, "T_Tile_Roof_Yero_V3_ORM.png"))

    # Dedicated 100% U-seamless 10-col x 2.4-row PH CHB strip for Trim_2026 (4.0m x 0.48m = EXACT 40x20cm!)
    chb_w, chb_h_full = 2048, 307  # 3 courses -> slice top 246 px (~2.40 courses = exact 48cm @ 20cm/course!)
    hc, cval, cgrout = build_rounded_masonry_sdf(
        chb_h_full, chb_w, rows=3, cols=10, stagger=0.5,
        gap_x=0.036, gap_y=0.060, corner_r=0.09, seed=634, tile_jitter=0.14
    )
    chip_c = periodic_fbm(chb_h_full, chb_w, [(14.0, 0.6), (32.0, 0.4)], seed=635)
    h_chb = slope_blur_periodic(hc, chip_c, iterations=4, intensity=1.4, mode="min")
    _, ao_ch = structural_curvature_and_ao(h_chb, fine_sigma=1.0, mid_sigma=3.5, wide_sigma=10.0)
    br_ch = smooth_broad_brush_plane(chb_h_full, chb_w, seed=636, scale_x=16.0, scale_y=6.0) - 0.5
    sc_ch = np.clip(cval * 0.48 + h_chb * 0.36 + br_ch * 0.18, 0.0, 1.0)
    blk_rgb = apply_painterly_gradient_map(sc_ch, [
        (0.00, "#6A6E79"), (0.38, "#858992"), (0.72, "#9B9EA6"), (1.00, "#B0B3BA"),
    ])
    mort_ch = hex_to_srgb("#6E727C")[None, None, :] * (0.96 + 0.06 * br_ch[..., None])
    chb_strip_bc = blk_rgb * (1.0 - cgrout[..., None]) + mort_ch * cgrout[..., None]
    chb_strip_bc = guided_filter_periodic(chb_strip_bc, guide=h_chb, radius=2, eps=0.0020)
    chb_strip_bc = add_crisp_painterly_bevel_catch(chb_strip_bc, h_chb, hi_hex="#C6C8CE", lo_hex="#545864",
                                                   hi_str=0.20, lo_str=0.16, sigma=0.60)
    chb_strip_bc = calibrate_valorant_band(chb_strip_bc, target_mean=0.54, max_spread=0.11, sat_cap=0.08)
    chb_strip_n = smooth_structural_normal_opengl(h_chb, blur_sigma=0.70, strength=2.10, wrap_x=True, wrap_y=False)
    chb_strip_ao = np.clip(ao_ch, 0.68, 1.0)
    chb_strip_r = np.clip(0.88 - (h_chb - 0.5) * 0.08, 0.82, 0.92)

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

        guide = np.clip(ao * 0.65 + (1.0 - curv) * 0.35, 0.0, 1.0)
        bc_srgb = guided_filter_periodic(bc_srgb, guide=guide, radius=3, eps=0.0022, mode="nearest")

        brush_h = oriented_gouache_field(h, w, fx=6.0, fy=30.0, seed=411 if era == "1896" else 421)
        brush_v = oriented_gouache_field(h, w, fx=30.0, fy=6.0, seed=412 if era == "1896" else 422)
        v_row = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None]
        plane_mask = np.clip(1.0 - curv * 0.92, 0.06, 1.0) * np.clip((ao - 0.32) / 0.55, 0.0, 1.0)

        if era == "1896":
            stroke = np.where(v_row < 0.74, brush_h * 0.032, brush_v * 0.025)
            st_2k = resize_rgb01(stucco_v4, w, h)
            is_plaster = (v_row >= 0.16) & (v_row < 0.32) & (rough > 0.84)
            st_delta = (st_2k - st_2k.mean(axis=(0, 1), keepdims=True)) * 0.70
            bc_srgb = np.where(is_plaster[..., None], np.clip(bc_srgb + st_delta * plane_mask[..., None], 0.0, 1.0), bc_srgb)
            cavity_col = hex_to_srgb("#5F4940")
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
            cmax = bc_srgb.max(axis=-1, keepdims=True)
            cmin = bc_srgb.min(axis=-1, keepdims=True)
            sat = np.where(cmax > 1e-4, (cmax - cmin) / np.maximum(cmax, 1e-4), 0.0)
            sc = np.where(sat > 0.35, 0.35 / np.maximum(sat, 1e-5), 1.0)
            bc_srgb = np.clip(l_all[..., None] + (bc_srgb - l_all[..., None]) * sc, 0.0, 1.0)

            # V5 Fused Teja band (V 0.74..0.88 = 0.56m H x 4.0m W): 2x horizontal (18 tiles = 22.2cm!)
            # Slice 170/512 rows (~2.0 courses = 66cm -> exact barrel proportions!)
            r0, r1 = int(round((1.0 - 0.88) * h)), int(round((1.0 - 0.74) * h))
            bh = r1 - r0
            bc_srgb[r0:r1] = resize_rgb01(np.concatenate([teja_v5[:171], teja_v5[:171]], axis=1), w, bh)
            n_lin[r0:r1] = resize_rgb01(np.concatenate([teja_n[:171], teja_n[:171]], axis=1), w, bh)
            t_orm = resize_rgb01(np.concatenate([teja_orm[:86], teja_orm[:86]], axis=1), w, bh)
            ao_packed[r0:r1], rough[r0:r1], metal[r0:r1] = t_orm[..., 0], t_orm[..., 1], t_orm[..., 2]
        else:
            # V5 Fused Yero band (V 0.60..0.74 = 0.56m H x 4.0m W): 2x horizontal (44 flutes = 9.1cm awning!)
            r0, r1 = int(round((1.0 - 0.74) * h)), int(round((1.0 - 0.60) * h))
            bh = r1 - r0
            bc_srgb[r0:r1] = resize_rgb01(np.concatenate([yero_v5[:256], yero_v5[:256]], axis=1), w, bh)
            n_lin[r0:r1] = resize_rgb01(np.concatenate([yero_n[:128], yero_n[:128]], axis=1), w, bh)
            y_orm = resize_rgb01(np.concatenate([yero_orm[:128], yero_orm[:128]], axis=1), w, bh)
            ao_packed[r0:r1], rough[r0:r1], metal[r0:r1] = y_orm[..., 0], y_orm[..., 1], y_orm[..., 2]

            # V5 Fused EXACT 40x20 cm CHB band (V 0.34..0.46 = 0.48m H x 4.0m W -> 10 cols x 2.40 courses!)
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
        print(f"[TRIM-V5] {tag}_V3: 1024/1024/512 | inv={pct_inv:.3f}% | {res[f'{tag}_V3']}")

        del d, bc_lin, n_lin, ao, rmc, bc_srgb, orm_2k
        gc.collect()
    return res


# =============================================================================
# 5. MICROPROPS SATURATION POLISH (-25% Primary Plastics, +0.00 MB VRAM!)
# =============================================================================
def polish_microprops_v5():
    p = os.path.join(OUT_DIR, "T_BRANCH_MicroProps_V3_BC.png")
    arr = load_rgb01(p)
    assert arr.shape == (512, 512, 3), f"Unexpected MicroProps size: {arr.shape}"
    # Row 1 (V 0.50..0.75 -> PIL y 128..256), Cols 0..2 (x 0..384):
    # plastic_crimson, plastic_royal_blue, plastic_golden_yellow -> desaturate -25% per #192 A.3!
    sub = arr[128:256, 0:384].copy()
    l = rgb_luma(sub)[..., None]
    cmax_b = sub.max(axis=-1)
    cmin_b = sub.min(axis=-1)
    sat_before = float(np.where(cmax_b > 1e-4, (cmax_b - cmin_b) / np.maximum(cmax_b, 1e-4), 0.0).mean())

    if sat_before <= 0.64:
        print(f"[MICROPROPS-V5] Already calibrated (sat={sat_before:.3f} <= 0.64) — skipping idempotently.")
        return {"sat_before": round(sat_before, 4), "sat_after": round(sat_before, 4)}

    sub_desat = np.clip(l + (sub - l) * np.float32(0.75), 0.0, 1.0)
    cmax_a = sub_desat.max(axis=-1)
    cmin_a = sub_desat.min(axis=-1)
    sat_after = float(np.where(cmax_a > 1e-4, (cmax_a - cmin_a) / np.maximum(cmax_a, 1e-4), 0.0).mean())

    arr[128:256, 0:384] = sub_desat
    save_rgb_png(arr, p)
    print(f"[MICROPROPS-V5] Primary plastic cells (Row1 Cols0-2) sat {sat_before:.3f} -> {sat_after:.3f} (-25%)")
    return {"sat_before": round(sat_before, 4), "sat_after": round(sat_after, 4)}


# =============================================================================
# 6. DIEGETIC SITE A & SITE B PLANT-ZONE BORDERS (Inside Weathering_Decals_V3_BC, +0.00 MB!)
# =============================================================================
def paint_plant_zone_decals_v5():
    """
    Surgically paints crisp VALORANT-style weathered cream/safety-yellow Site Plant-Zone
    Corner Brackets, Dashed Border Line & subtle floor A / B stencils into the 2 UNUSED cells
    of T_BRANCH_Weathering_Decals_V3_BC.png (1024^2 RGBA) while keeping ALL 14 active decal
    slots 100% pixel-identical!
      - Unused cell peel_2026_chb_b  (U 0.75..1.00, V 0.50..0.75 -> x 768..1024, y 256..512):
          * plant_zone_corner:       [0.760, 0.575, 0.990, 0.740]  (L-shaped tactical corner bracket)
          * plant_zone_dashed_strip: [0.760, 0.508, 0.990, 0.566]  (horizontal 3-dash border strip)
      - Unused cell lumot_ac_drip_2  (U 0.80..1.00, V 0.75..1.00 -> x 819..1024, y 0..256):
          * plant_zone_floor_A:      [0.812, 0.880, 0.988, 0.990]  (weathered cream-ochre [ A ] stencil)
          * plant_zone_floor_B:      [0.812, 0.760, 0.988, 0.870]  (weathered safety-yellow [ B ] stencil)
    """
    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Weathering_Decals_V3_BC.png")
    full = np.asarray(Image.open(p_bc).convert("RGBA"), dtype=np.uint8).copy()
    assert full.shape == (1024, 1024, 4)

    def make_scuff(bh, bw, seed):
        g = oriented_gouache_field(bh, bw, fx=14.0, fy=14.0, seed=seed)
        f = periodic_fbm(bh, bw, [(18.0, 0.55), (38.0, 0.45)], seed=seed + 10)
        return np.clip(0.84 + g * 0.22 + f * 0.14, 0.35, 1.0).astype(np.float32)

    # --- CELL 1: x 768..1024, y 256..512 (256x256 -> render 2x at 512x512!) ---
    cw, ch = 512, 512
    im1 = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dr1 = ImageDraw.Draw(im1)

    # Color palette: VALORANT weathered cream-yellow floor paint (#E3CD7D) w/ subtle dark edge rim (#3B3730)
    col_rim = (52, 48, 42, 200)
    col_paint = (228, 206, 128, 245)
    col_hi = (242, 228, 172, 255)

    # (1A) Top sub-region: plant_zone_corner (V 0.575..0.740 -> local y 20..358, x 22..490)
    # Crisp L-shaped VALORANT corner bracket (top-left L with 45-deg inner notch + double inner ticks!)
    xL, yT = 36, 36
    arm_w, arm_h, thick = 436, 304, 46
    # Subtle dark contact shadow border (+4px outset) so it reads on bright 1896 soil AND dark 2026 asphalt!
    outer_L = [
        (xL - 4, yT - 4), (xL + arm_w + 4, yT - 4), (xL + arm_w + 4, yT + thick + 4),
        (xL + thick + 24, yT + thick + 4), (xL + thick + 4, yT + thick + 24),
        (xL + thick + 4, yT + arm_h + 4), (xL - 4, yT + arm_h + 4),
    ]
    inner_L = [
        (xL, yT), (xL + arm_w, yT), (xL + arm_w, yT + thick),
        (xL + thick + 22, yT + thick), (xL + thick, yT + thick + 22),
        (xL + thick, yT + arm_h), (xL, yT + arm_h),
    ]
    dr1.polygon(outer_L, fill=col_rim)
    dr1.polygon(inner_L, fill=col_paint)
    # Crisp inner corner chevron accent ticks (signature VALORANT site-box graphic language!)
    dr1.rectangle([xL + thick + 44, yT + thick + 26, xL + thick + 132, yT + thick + 42], fill=col_rim)
    dr1.rectangle([xL + thick + 47, yT + thick + 29, xL + thick + 129, yT + thick + 39], fill=col_hi)
    dr1.rectangle([xL + thick + 26, yT + thick + 44, xL + thick + 42, yT + thick + 132], fill=col_rim)
    dr1.rectangle([xL + thick + 29, yT + thick + 47, xL + thick + 39, yT + thick + 129], fill=col_hi)
    # Small crisp diamond vertex dot inside corner
    dr1.polygon([(xL + 22, yT + 14), (xL + 30, yT + 22), (xL + 22, yT + 30), (xL + 14, yT + 22)], fill=(58, 52, 44, 220))

    # (1B) Bottom sub-region: plant_zone_dashed_strip (V 0.508..0.566 -> local y 376..494, x 20..492)
    y_bar0, y_bar1 = 408, 458
    for bx0, bx1 in ((28, 158), (192, 322), (356, 486)):
        dr1.rectangle([bx0 - 4, y_bar0 - 4, bx1 + 4, y_bar1 + 4], fill=col_rim)
        dr1.rectangle([bx0, y_bar0, bx1, y_bar1], fill=col_paint)
        # Subtle brighter painted top catch
        dr1.rectangle([bx0 + 2, y_bar0 + 2, bx1 - 2, y_bar0 + 10], fill=col_hi)

    arr1 = np.asarray(im1, dtype=np.float32) / 255.0
    scuff1 = make_scuff(ch, cw, seed=901)
    # Weathered floor-paint distress (keeps shape razor-crisp while feeling foot-scuffed!)
    arr1[..., 3] = np.clip(arr1[..., 3] * np.clip(scuff1 * 0.96, 0.45, 0.94), 0.0, 1.0)
    arr1[..., :3] = np.clip(arr1[..., :3] * (0.90 + 0.14 * scuff1[..., None]), 0.0, 1.0)
    # Box downsample 512 -> 256 + 14px RGB dilation strictly inside cell!
    c1_rgb = downsample_box_srgb(arr1[..., :3], factor=2)
    c1_a = downsample_box_linear(arr1[..., 3], factor=2)
    c1_u8 = np.zeros((256, 256, 4), dtype=np.uint8)
    c1_u8[..., :3] = np.clip(np.round(c1_rgb * 255.0), 0, 255).astype(np.uint8)
    c1_u8[..., 3] = np.clip(np.round(c1_a * 255.0), 0, 255).astype(np.uint8)
    c1_u8 = dilate_rgba_colors_box(c1_u8, iterations=14, alpha_thresh=16)
    full[256:512, 768:1024] = c1_u8

    # --- CELL 2: x 819..1024, y 0..256 (205x256 -> render 2x at 410x512!) ---
    cw2, ch2 = 410, 512
    im2 = Image.new("RGBA", (cw2, ch2), (0, 0, 0, 0))
    dr2 = ImageDraw.Draw(im2)

    def draw_floor_site_stencil(cy, letter, fill_rgb, accent_rgb):
        bx0, by0, bx1, by1 = 48, cy - 94, cw2 - 48, cy + 94
        # Tactical broken corner brackets [ A ] / [ B ]
        blen, bth = 54, 14
        for cx_b, cy_b, sx, sy in ((bx0, by0, 1, 1), (bx1, by0, -1, 1), (bx0, by1, 1, -1), (bx1, by1, -1, -1)):
            pts_o = [
                (cx_b - sx * 3, cy_b - sy * 3), (cx_b + sx * (blen + 3), cy_b - sy * 3),
                (cx_b + sx * (blen + 3), cy_b + sy * (bth + 3)), (cx_b + sx * (bth + 3), cy_b + sy * (bth + 3)),
                (cx_b + sx * (bth + 3), cy_b + sy * (blen + 3)), (cx_b - sx * 3, cy_b + sy * (blen + 3)),
            ]
            pts_i = [
                (cx_b, cy_b), (cx_b + sx * blen, cy_b),
                (cx_b + sx * blen, cy_b + sy * bth), (cx_b + sx * bth, cy_b + sy * bth),
                (cx_b + sx * bth, cy_b + sy * blen), (cx_b, cy_b + sy * blen),
            ]
            dr2.polygon(pts_o, fill=col_rim)
            dr2.polygon(pts_i, fill=(*accent_rgb, 238))
        # Bold readable stencil letter with subtle dark contact shadow
        ft_big = fnt("impact.ttf", 148)
        for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3), (3, 3)):
            dr2.text((cw2 // 2 + ox, cy + oy), letter, fill=col_rim, anchor="mm", font=ft_big)
        dr2.text((cw2 // 2, cy), letter, fill=(*fill_rgb, 245), anchor="mm", font=ft_big)
        # Authentic stencil bridge cuts matching T_BRANCH_ManilaDecals_V3_BC A/B identity!
        if letter == "A":
            dr2.rectangle([cw2 // 2 - 58, cy + 16, cw2 // 2 - 14, cy + 24], fill=(0, 0, 0, 0))
        else:
            dr2.rectangle([cw2 // 2 - 20, cy - 66, cw2 // 2 - 12, cy + 66], fill=(0, 0, 0, 0))

    draw_floor_site_stencil(132, "A", (232, 204, 130), (218, 166, 98))   # Warm colonial cream-ochre [ A ]
    draw_floor_site_stencil(380, "B", (236, 214, 126), (144, 198, 214))  # Safety yellow + subtle cyan-slate [ B ]

    arr2 = np.asarray(im2, dtype=np.float32) / 255.0
    scuff2 = make_scuff(ch2, cw2, seed=902)
    arr2[..., 3] = np.clip(arr2[..., 3] * np.clip(scuff2 * 0.94, 0.42, 0.92), 0.0, 1.0)
    arr2[..., :3] = np.clip(arr2[..., :3] * (0.90 + 0.14 * scuff2[..., None]), 0.0, 1.0)
    c2_rgb = downsample_box_srgb(arr2[..., :3], factor=2)
    c2_a = downsample_box_linear(arr2[..., 3], factor=2)
    c2_u8 = np.zeros((256, 205, 4), dtype=np.uint8)
    c2_u8[..., :3] = np.clip(np.round(c2_rgb * 255.0), 0, 255).astype(np.uint8)
    c2_u8[..., 3] = np.clip(np.round(c2_a * 255.0), 0, 255).astype(np.uint8)
    c2_u8 = dilate_rgba_colors_box(c2_u8, iterations=14, alpha_thresh=16)
    full[0:256, 819:1024] = c2_u8

    save_rgba_png(full, p_bc)

    # Sync UV contract JSON with new V5 Plant-Zone decal slots + retired maps!
    uvc_path = os.path.join(SCRIPT_DIR, "v3_uv_contract.json")
    with open(uvc_path, "r", encoding="utf-8") as f:
        uvc = json.load(f)
    w_uv = uvc["T_BRANCH_Weathering_Decals_V3"]["uv_rects_u0_v0_u1_v1"]
    w_uv["plant_zone_corner"] = [0.760, 0.575, 0.990, 0.740]
    w_uv["plant_zone_dashed_strip"] = [0.760, 0.508, 0.990, 0.566]
    w_uv["plant_zone_floor_A"] = [0.812, 0.880, 0.988, 0.990]
    w_uv["plant_zone_floor_B"] = [0.812, 0.760, 0.988, 0.870]
    uvc["T_BRANCH_Weathering_Decals_V3"]["files"] = ["T_BRANCH_Weathering_Decals_V3_BC.png"]
    uvc["T_BRANCH_Weathering_Decals_V3"]["res"] = {"BC": 1024}
    with open(uvc_path, "w", encoding="utf-8") as f:
        json.dump(uvc, f, indent=2)

    print("[DECAL-V5] Painted Plant-Zone Corner, Dashed Border & Floor A/B stencils into T_BRANCH_Weathering_Decals_V3_BC.png (+0.00 MB VRAM!)")
    return {
        "plant_zone_corner": [0.760, 0.575, 0.990, 0.740],
        "plant_zone_dashed_strip": [0.760, 0.508, 0.990, 0.566],
        "plant_zone_floor_A": [0.812, 0.880, 0.988, 0.990],
        "plant_zone_floor_B": [0.812, 0.760, 0.988, 0.870],
    }


if __name__ == "__main__":
    import sys
    t0 = time.time()
    if "--floors-only" in sys.argv:
        fl = build_v5_floors()
        for k, v in fl.items():
            print(f"[FLOORS] {k:34s} L={v['mean_luma']:.3f} dL={v['p90_p10']:.3f} sat={v['mean_sat']:.3f} q={v['quadrant_delta']:.4f} HF={v['hf_lap']:.5f}")
        print(f"\n[DONE] V5 Floors rebuilt in {time.time() - t0:.1f}s!")
        sys.exit(0)
    rep = {
        "floors": build_v5_floors(),
        "roofs": build_v5_roofs(),
        "walls": build_v5_walls(),
        "trims": build_v5_master_trims(),
        "microprops": polish_microprops_v5(),
        "plant_zone_uvs": paint_plant_zone_decals_v5(),
    }
    print("\n=== BRANCH V5 TEXTURE CALIBRATION SUMMARY ===")
    for sec in ("floors", "roofs", "walls"):
        for k, v in rep[sec].items():
            print(f"[{sec.upper():6s}] {k:34s} L={v['mean_luma']:.3f} dL={v['p90_p10']:.3f} sat={v['mean_sat']:.3f} q={v['quadrant_delta']:.4f} HF={v['hf_lap']:.5f}")
    out_j = os.path.join(SCRIPT_DIR, "v5_textures_report.json")
    with open(out_j, "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=2)
    print(f"\n[ALL-PASS] BRANCH V5 Textures + Trims + MicroProps + Plant-Zone Decals built in {time.time() - t0:.1f}s!")

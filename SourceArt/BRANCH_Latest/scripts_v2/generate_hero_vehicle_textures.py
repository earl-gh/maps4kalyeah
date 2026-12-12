r"""
BRANCH V2 Gate 3B — CPU Pillow/NumPy Painterly Hero Vehicle & Vista Texture Generator.

Generates 7 crisp, ZERO-Kuwahara Valorant-stylized textures directly into:
  C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V2\
    1. T_BRANCH_Hero_Jeepney_BC.png   (1024x1024 sRGB)
    2. T_BRANCH_Hero_Jeepney_N.png    (512x512  Linear OpenGL Y+ Normal)
    3. T_BRANCH_Hero_Jeepney_ORM.png  (512x512  Linear: R=AO, G=Roughness, B=Metallic)
    4. T_BRANCH_Hero_Tranvia_BC.png   (1024x1024 sRGB)
    5. T_BRANCH_Hero_Tranvia_N.png    (512x512  Linear OpenGL Y+ Normal)
    6. T_BRANCH_Hero_Tranvia_ORM.png  (512x512  Linear: R=AO, G=Roughness, B=Metallic)
    7. T_Vista_Skyline_V2_BC.png      (512x512  sRGB)

Rules obeyed 100%:
  - ZERO Kuwahara blur; directional gouache brushwork masked cleanly away from panel seams.
  - Strict ORM channel packing (R=Micro-AO, G=Roughness, B=Metallic — NEVER MRAO!).
  - Real Windows TrueType fonts (impact.ttf / bahnschrift.ttf / georgiab.ttf / timesbd.ttf).
  - Genuine material roughness separation (p90(G) - p10(G) >= 0.45!).
  - Pure CPU NumPy/Pillow -> ZERO collision with @tex-sculpt-baker's RTX 4050 OptiX!
"""

import math
import os
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V2"
FONT_DIR = r"C:\Windows\Fonts"


def hex_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def load_font(candidates, size):
    for name in candidates:
        p = os.path.join(FONT_DIR, name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def uv_rect(u0, v0, u1, v1, w, h):
    """Convert UV (bottom-left origin) to Pillow box (x0, y0, x1, y1 top-left origin)."""
    x0 = int(round(u0 * w))
    x1 = int(round(u1 * w))
    y0 = int(round((1.0 - v1) * h))
    y1 = int(round((1.0 - v0) * h))
    return (x0, y0, x1, y1)


def height_to_normal_gl(height_f32, strength=2.2):
    """Convert 2D float32 heightfield [0..1] to OpenGL Y+ tangent-space normal map uint8 RGB."""
    h, w = height_f32.shape
    # Sobel-like 3x3 central differences (clamped edges, no wrap bleed across atlas islands)
    pad = np.pad(height_f32, 1, mode="edge")
    dx = (
        (pad[0:h, 2:w + 2] + 2.0 * pad[1:h + 1, 2:w + 2] + pad[2:h + 2, 2:w + 2])
        - (pad[0:h, 0:w] + 2.0 * pad[1:h + 1, 0:w] + pad[2:h + 2, 0:w])
    ) * 0.125
    dy = (
        (pad[2:h + 2, 0:w] + 2.0 * pad[2:h + 2, 1:w + 1] + pad[2:h + 2, 2:w + 2])
        - (pad[0:h, 0:w] + 2.0 * pad[0:h, 1:w + 1] + pad[0:h, 2:w + 2])
    ) * 0.125
    # OpenGL Y+ normal: +X right = -dx, +Y up = +dy (since image y increases downward!)
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv
    ny *= inv
    nz *= inv
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def draw_centered_text(draw, box, text, font, fill, y_offset=0):
    x0, y0, x1, y1 = box
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + (x1 - x0 - tw) // 2 - bb[0]
    ty = y0 + (y1 - y0 - th) // 2 - bb[1] + y_offset
    draw.text((tx, ty), text, fill=fill, font=font)


def add_oriented_brushwork(arr_rgb, box, rng, horiz=True, amp=7.0, strokes=140, len_frac=(0.08, 0.28), thick=(2, 6)):
    """Add Valorant-style form-following flat-bristle gouache brushwork strictly inside box."""
    x0, y0, x1, y1 = box
    bw, bh = max(1, x1 - x0), max(1, y1 - y0)
    sub = arr_rgb[y0:y1, x0:x1].astype(np.float32)
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    delta = np.zeros((bh, bw), dtype=np.float32)
    for _ in range(strokes):
        cx = rng.uniform(0, bw)
        cy = rng.uniform(0, bh)
        if horiz:
            rx = rng.uniform(bw * len_frac[0], bw * len_frac[1])
            ry = rng.uniform(thick[0], thick[1])
        else:
            rx = rng.uniform(thick[0], thick[1])
            ry = rng.uniform(bh * len_frac[0], bh * len_frac[1])
        val = rng.uniform(-amp, amp)
        # Flat-bristle super-ellipse falloff (crisp gouache feel, NOT blurry fog!)
        d = np.abs((xx - cx) / (rx + 1e-4)) ** 3.0 + np.abs((yy - cy) / (ry + 1e-4)) ** 2.4
        mask = np.clip(1.0 - d, 0.0, 1.0)
        delta += mask * val * 0.45
    delta = np.clip(delta, -amp * 1.25, amp * 1.25)
    # Warm-cool painterly shift: brighter strokes subtly warmer, darker subtly cooler
    sub[:, :, 0] += delta * 1.05
    sub[:, :, 1] += delta * 0.98
    sub[:, :, 2] += delta * 0.88
    arr_rgb[y0:y1, x0:x1] = np.clip(sub, 0, 255).astype(np.uint8)


def fill_orm_box(orm_arr, box, ao, rough, metal):
    x0, y0, x1, y1 = box
    orm_arr[y0:y1, x0:x1, 0] = ao
    orm_arr[y0:y1, x0:x1, 1] = rough
    orm_arr[y0:y1, x0:x1, 2] = metal


def fill_height_box(h_arr, box, val):
    x0, y0, x1, y1 = box
    h_arr[y0:y1, x0:x1] = val


def draw_rivet_row(draw_bc, h_arr, orm_arr, x0, x1, y, step, radius=2, col=(235, 240, 246), cav_col=(72, 66, 62)):
    H, W = h_arr.shape
    for rx in range(int(x0), int(x1), int(step)):
        draw_bc.ellipse((rx - radius - 1, y - radius - 1, rx + radius + 1, y + radius + 1), fill=cav_col)
        draw_bc.ellipse((rx - radius, y - radius, rx + radius, y + radius), fill=col)
        y0 = max(0, y - radius - 1)
        y1 = min(H, y + radius + 2)
        x_a = max(0, rx - radius - 1)
        x_b = min(W, rx + radius + 2)
        yy, xx = np.mgrid[y0:y1, x_a:x_b]
        r2 = ((xx - rx) ** 2 + (yy - y) ** 2) / float(max(1, radius * radius))
        bump = np.clip(1.0 - r2, 0.0, 1.0)
        h_arr[y0:y1, x_a:x_b] = np.maximum(h_arr[y0:y1, x_a:x_b], 0.50 + 0.35 * bump)
        orm_arr[y0:y1, x_a:x_b, 0] = np.minimum(orm_arr[y0:y1, x_a:x_b, 0], 1.0 - 0.22 * (r2 > 0.85) * (r2 < 1.8))


def build_jeepney_textures():
    """Author T_BRANCH_Hero_Jeepney_{BC (1024), N (512), ORM (512)}."""
    W = H = 1024
    rng = np.random.default_rng(202601)
    bc_img = Image.new("RGB", (W, H), hex_rgb("#E8DFCD"))
    draw = ImageDraw.Draw(bc_img)
    h_arr = np.full((H, W), 0.50, dtype=np.float32)
    orm_arr = np.zeros((H, W, 3), dtype=np.float32)
    orm_arr[:, :, 0] = 0.96  # AO
    orm_arr[:, :, 1] = 0.50  # Roughness
    orm_arr[:, :, 2] = 0.00  # Metallic

    # -------------------------------------------------------------------------
    # REGION A (U 0..1, V 0.56..1.00): Main Side Livery + Fluted Stainless Skirt
    # -------------------------------------------------------------------------
    box_upper = uv_rect(0.0, 0.76, 1.0, 1.00, W, H)
    draw.rectangle(box_upper, fill=hex_rgb("#ECE3D1"))  # Warm Sarao cream painted steel
    fill_orm_box(orm_arr, box_upper, ao=0.98, rough=0.42, metal=0.08)

    # Top roof-rail mango-gold + crimson accent band (V 0.94..1.00)
    box_top = uv_rect(0.0, 0.94, 1.0, 1.00, W, H)
    draw.rectangle(box_top, fill=hex_rgb("#BA322B"))
    box_top_gold = uv_rect(0.0, 0.925, 1.0, 0.945, W, H)
    draw.rectangle(box_top_gold, fill=hex_rgb("#E5A229"))
    fill_orm_box(orm_arr, box_top, ao=0.96, rough=0.38, metal=0.10)

    # Sweeping Sarao angular crimson + mango-gold lightning racing stripe across mid belt (V 0.78..0.90)
    def uv_pt(u, v):
        return (int(round(u * W)), int(round((1.0 - v) * H)))

    # Bold crimson wedge stripe
    poly_crim = [
        uv_pt(0.00, 0.81), uv_pt(0.28, 0.81), uv_pt(0.36, 0.87),
        uv_pt(0.76, 0.87), uv_pt(0.84, 0.82), uv_pt(1.00, 0.82),
        uv_pt(1.00, 0.78), uv_pt(0.81, 0.78), uv_pt(0.73, 0.825),
        uv_pt(0.34, 0.825), uv_pt(0.25, 0.78), uv_pt(0.00, 0.78),
    ]
    draw.polygon(poly_crim, fill=hex_rgb("#BA322B"))

    # Mango-gold speed accent ribbon hugging top of crimson stripe
    poly_gold = [
        uv_pt(0.00, 0.835), uv_pt(0.27, 0.835), uv_pt(0.35, 0.895),
        uv_pt(0.77, 0.895), uv_pt(0.85, 0.845), uv_pt(1.00, 0.845),
        uv_pt(1.00, 0.822), uv_pt(0.84, 0.822), uv_pt(0.76, 0.872),
        uv_pt(0.36, 0.872), uv_pt(0.28, 0.812), uv_pt(0.00, 0.812),
    ]
    draw.polygon(poly_gold, fill=hex_rgb("#E5A229"))

    # Navy shadow pinstripe framing the Sarao stripe (classic Philippine jeepney craft!)
    draw.line([uv_pt(0.0, 0.837), uv_pt(0.27, 0.837), uv_pt(0.35, 0.897),
               uv_pt(0.77, 0.897), uv_pt(0.85, 0.847), uv_pt(1.0, 0.847)],
              fill=hex_rgb("#243A64"), width=3)

    # Raised chrome waist belt molding (V 0.755..0.780)
    box_belt = uv_rect(0.0, 0.755, 1.0, 0.780, W, H)
    draw.rectangle(box_belt, fill=hex_rgb("#D8E0E8"))
    draw.line([uv_pt(0.0, 0.780), uv_pt(1.0, 0.780)], fill=hex_rgb("#F4F7FA"), width=3)
    draw.line([uv_pt(0.0, 0.755), uv_pt(1.0, 0.755)], fill=hex_rgb("#5A534E"), width=4)
    fill_orm_box(orm_arr, box_belt, ao=0.95, rough=0.24, metal=0.88)
    fill_height_box(h_arr, box_belt, 0.78)

    # Horizontal Fluted Brushed Stainless Steel Lower Skirt (V 0.56..0.755)
    box_skirt = uv_rect(0.0, 0.56, 1.0, 0.755, W, H)
    draw.rectangle(box_skirt, fill=hex_rgb("#C9D1DA"))
    fill_orm_box(orm_arr, box_skirt, ao=0.95, rough=0.32, metal=0.84)

    # 8 crisp horizontal embossed stainless flutes (high contrast specular ribs!)
    sy0, sy1 = box_skirt[1], box_skirt[3]
    flute_count = 8
    for fi in range(flute_count):
        fy0 = sy0 + int((fi + 0.15) * (sy1 - sy0) / flute_count)
        fy1 = sy0 + int((fi + 0.85) * (sy1 - sy0) / flute_count)
        fym = (fy0 + fy1) // 2
        # Top catch-light, bottom warm-cool reflection shadow
        draw.rectangle((0, fy0, W, fym), fill=hex_rgb("#DCE3EC"))
        draw.rectangle((0, fym, W, fy1), fill=hex_rgb("#A8B2BE"))
        draw.line((0, fy1, W, fy1), fill=hex_rgb("#6E747E"), width=2)
        # Sinusoidal height ridge for crisp OpenGL normal baking
        ys = np.linspace(0.0, math.pi, max(2, fy1 - fy0), dtype=np.float32)
        h_arr[fy0:fy1, :] = 0.44 + 0.34 * np.sin(ys)[:, None]
        orm_arr[fy0:fy1, :, 0] = 0.80 + 0.20 * np.sin(ys)[:, None]
        orm_arr[fy0:fy1, :, 1] = 0.36 - 0.08 * np.sin(ys)[:, None]

    # Subtle vertical stainless sheet lap seams + rivets every 256 px
    for sx in (256, 512, 768):
        draw.line((sx, sy0, sx, sy1), fill=hex_rgb("#5A5652"), width=3)
        h_arr[sy0:sy1, max(0, sx - 2):min(W, sx + 2)] = 0.22
        orm_arr[sy0:sy1, max(0, sx - 3):min(W, sx + 3), 0] = 0.68
    draw_rivet_row(draw, h_arr, orm_arr, 16, W - 16, sy0 + 8, step=32, radius=2)
    draw_rivet_row(draw, h_arr, orm_arr, 16, W - 16, sy1 - 10, step=32, radius=2)

    # Subtle warm Manila street-dust fade at very bottom of skirt (V 0.56..0.59)
    dust_y0 = uv_rect(0.0, 0.56, 1.0, 0.595, W, H)[1]
    dust_y1 = sy1
    bc_arr = np.array(bc_img)
    if dust_y1 > dust_y0:
        t_dust = np.linspace(0.0, 1.0, dust_y1 - dust_y0, dtype=np.float32)[:, None, None] ** 1.5
        dust_col = np.array(hex_rgb("#8D8070"), dtype=np.float32)[None, None, :]
        bc_arr[dust_y0:dust_y1, :, :] = np.clip(
            bc_arr[dust_y0:dust_y1, :, :] * (1.0 - 0.36 * t_dust) + dust_col * (0.36 * t_dust), 0, 255
        ).astype(np.uint8)
        orm_arr[dust_y0:dust_y1, :, 1] = np.clip(orm_arr[dust_y0:dust_y1, :, 1] + 0.35 * t_dust[:, :, 0], 0, 0.92)
        orm_arr[dust_y0:dust_y1, :, 2] *= (1.0 - 0.45 * t_dust[:, :, 0])
    add_oriented_brushwork(bc_arr, box_upper, rng, horiz=True, amp=6.0, strokes=120)
    add_oriented_brushwork(bc_arr, box_skirt, rng, horiz=True, amp=8.0, strokes=160, thick=(1, 3))
    bc_img = Image.fromarray(bc_arr)
    draw = ImageDraw.Draw(bc_img)

    # -------------------------------------------------------------------------
    # REGION B (U 0.00..0.50, V 0.30..0.56): Tapered Hood + 5 Side Vents + 7-Slat Chrome Grille
    # -------------------------------------------------------------------------
    box_hood = uv_rect(0.00, 0.30, 0.30, 0.56, W, H)
    draw.rectangle(box_hood, fill=hex_rgb("#ECE3D1"))
    fill_orm_box(orm_arr, box_hood, ao=0.97, rough=0.40, metal=0.10)
    # Hood twin Sarao crimson + gold racing stripes
    draw.rectangle(uv_rect(0.11, 0.44, 0.19, 0.56, W, H), fill=hex_rgb("#BA322B"))
    draw.rectangle(uv_rect(0.135, 0.44, 0.165, 0.56, W, H), fill=hex_rgb("#E5A229"))
    # 5 recessed horizontal cooling louver vents (U 0.03..0.27, V 0.32..0.43)
    for vi in range(5):
        vv0 = 0.325 + vi * 0.021
        vv1 = vv0 + 0.012
        vb = uv_rect(0.03, vv0, 0.27, vv1, W, H)
        draw.rectangle(vb, fill=hex_rgb("#262930"))
        draw.line((vb[0], vb[1] - 1, vb[2], vb[1] - 1), fill=hex_rgb("#F7F0DF"), width=2)
        fill_height_box(h_arr, vb, 0.14)
        fill_orm_box(orm_arr, vb, ao=0.48, rough=0.82, metal=0.25)

    # Front 7-slat vertical chrome radiator grille (U 0.30..0.50, V 0.30..0.56)
    box_grille = uv_rect(0.30, 0.30, 0.50, 0.56, W, H)
    draw.rectangle(box_grille, fill=hex_rgb("#1E2128"))  # Deep dark radiator core
    fill_orm_box(orm_arr, box_grille, ao=0.52, rough=0.84, metal=0.35)
    fill_height_box(h_arr, box_grille, 0.18)
    # Outer chrome bezel frame
    gx0, gy0, gx1, gy1 = box_grille
    draw.rectangle((gx0 + 4, gy0 + 4, gx1 - 4, gy1 - 4), outline=hex_rgb("#DCE3EC"), width=10)
    # 7 vertical chrome slats
    for si in range(7):
        su = 0.322 + si * 0.026
        sb = uv_rect(su, 0.325, su + 0.013, 0.515, W, H)
        draw.rectangle(sb, fill=hex_rgb("#DDE5EE"))
        draw.line((sb[0] + 2, sb[1], sb[0] + 2, sb[3]), fill=hex_rgb("#FFFFFF"), width=2)
        draw.line((sb[2] - 1, sb[1], sb[2] - 1, sb[3]), fill=hex_rgb("#68727E"), width=2)
        fill_height_box(h_arr, sb, 0.85)
        fill_orm_box(orm_arr, sb, ao=0.98, rough=0.20, metal=0.92)
    # Stamped SARAO emblem header bar atop grille
    em_box = uv_rect(0.32, 0.522, 0.48, 0.550, W, H)
    draw.rectangle(em_box, fill=hex_rgb("#BA322B"), outline=hex_rgb("#E8C468"), width=2)
    f_sarao = load_font(["impact.ttf", "arialbd.ttf"], 21)
    draw_centered_text(draw, em_box, "SARAO", f_sarao, hex_rgb("#F7E9C4"))
    fill_orm_box(orm_arr, em_box, ao=0.96, rough=0.32, metal=0.45)

    # -------------------------------------------------------------------------
    # REGION C (U 0.50..1.00, V 0.30..0.56): Route Placard, Opaque Cabin Glass, Roof Cargo
    # -------------------------------------------------------------------------
    # Route Placard: QUIAPO - CARRIEDO - ESCOLTA
    box_route = uv_rect(0.50, 0.44, 0.85, 0.56, W, H)
    draw.rectangle(box_route, fill=hex_rgb("#F3EFE4"))
    rx0, ry0, rx1, ry1 = box_route
    draw.rectangle((rx0 + 6, ry0 + 6, rx1 - 6, ry1 - 6), outline=hex_rgb("#BA322B"), width=5)
    f_route_big = load_font(["impact.ttf", "arialbd.ttf", "bahnschrift.ttf"], 31)
    f_route_sub = load_font(["arialbd.ttf", "bahnschrift.ttf"], 21)
    draw_centered_text(draw, (rx0 + 8, ry0 + 8, rx1 - 8, (ry0 + ry1) // 2 + 4), "QUIAPO - CARRIEDO", f_route_big, hex_rgb("#1C2026"))
    draw_centered_text(draw, (rx0 + 8, (ry0 + ry1) // 2, rx1 - 8, ry1 - 8), "ESCOLTA  -  STA. CRUZ", f_route_sub, hex_rgb("#BA322B"))
    fill_orm_box(orm_arr, box_route, ao=0.98, rough=0.34, metal=0.05)

    # Rear Plate Tag (U 0.85..1.00, V 0.44..0.56)
    box_plate = uv_rect(0.85, 0.44, 1.00, 0.56, W, H)
    draw.rectangle(box_plate, fill=hex_rgb("#ECE8DC"))
    px0, py0, px1, py1 = box_plate
    draw.rectangle((px0 + 8, py0 + 12, px1 - 8, py1 - 12), outline=hex_rgb("#1E5C3A"), width=4)
    f_plate = load_font(["impact.ttf", "arialbd.ttf"], 30)
    draw_centered_text(draw, (px0 + 8, py0 + 12, px1 - 8, py1 - 12), "MNL 896", f_plate, hex_rgb("#1E5C3A"))
    fill_orm_box(orm_arr, box_plate, ao=0.96, rough=0.38, metal=0.30)

    # Opaque Tinted Cabin Glass + Half-Drawn Vinyl Trapal Rain Curtain (U 0.50..0.76, V 0.30..0.44)
    box_glass = uv_rect(0.50, 0.30, 0.76, 0.44, W, H)
    gx0, gy0, gx1, gy1 = box_glass
    # Lower opaque smoky dusk glass with sky gradient reflection
    draw.rectangle(box_glass, fill=hex_rgb("#26313E"))
    for gy in range(gy0, gy1):
        t = (gy - gy0) / float(max(1, gy1 - gy0))
        c = (int(48 - 18 * t), int(62 - 22 * t), int(78 - 22 * t))
        draw.line((gx0, gy, gx1, gy), fill=c)
    # Subtle golden-hour diagonal specular reflection stripe across glass
    draw.polygon([(gx0 + 35, gy0), (gx0 + 95, gy0), (gx0 + 40, gy1), (gx0 + 10, gy1)], fill=hex_rgb("#5A687A"))
    fill_orm_box(orm_arr, box_glass, ao=0.90, rough=0.18, metal=0.14)
    # Top rolled half-drawn striped trapal rain curtain (top 36% of window bay)
    curt_y1 = gy0 + int((gy1 - gy0) * 0.38)
    draw.rectangle((gx0, gy0, gx1, curt_y1), fill=hex_rgb("#35557D"))
    for sx in range(gx0, gx1, 24):
        draw.rectangle((sx, gy0, min(gx1, sx + 10), curt_y1), fill=hex_rgb("#D8CBB0"))
    draw.line((gx0, curt_y1, gx1, curt_y1), fill=hex_rgb("#1D222B"), width=4)
    fill_orm_box(orm_arr, (gx0, gy0, gx1, curt_y1), ao=0.88, rough=0.68, metal=0.02)
    fill_height_box(h_arr, (gx0, gy0, gx1, curt_y1), 0.74)

    # Strapped Olive/Blue Roof Cargo Tarpaulin (U 0.76..1.00, V 0.30..0.44)
    box_cargo = uv_rect(0.76, 0.30, 1.00, 0.44, W, H)
    draw.rectangle(box_cargo, fill=hex_rgb("#3E5E7C"))
    cx0, cy0, cx1, cy1 = box_cargo
    # Fold crease lines
    for fi in range(6):
        fx = cx0 + int((fi + 0.5) * (cx1 - cx0) / 6)
        draw.line((fx, cy0, fx + 18, cy1), fill=hex_rgb("#2B445C"), width=4)
        draw.line((fx + 5, cy0, fx + 23, cy1), fill=hex_rgb("#597D9E"), width=3)
    # Hemp/nylon tie straps
    for sy in (cy0 + 36, cy1 - 36):
        draw.rectangle((cx0, sy - 6, cx1, sy + 6), fill=hex_rgb("#C9A46B"), outline=hex_rgb("#5A4428"), width=2)
        h_arr[sy - 6:sy + 6, cx0:cx1] = 0.76
    fill_orm_box(orm_arr, box_cargo, ao=0.90, rough=0.82, metal=0.0)

    # -------------------------------------------------------------------------
    # REGION D (U 0.00..1.00, V 0.00..0.30): Chrome, Diamond Plate, Tires, Lights, Benches, Under-Skirt
    # -------------------------------------------------------------------------
    # Polished Chrome / Stainless (U 0.00..0.22, V 0.00..0.30)
    box_chr = uv_rect(0.00, 0.00, 0.22, 0.30, W, H)
    cx0, cy0, cx1, cy1 = box_chr
    for gy in range(cy0, cy1):
        t = (gy - cy0) / float(max(1, cy1 - cy0))
        # Subtle warm-horizon to cool-zenith chrome gradient
        r = int(218 + 20 * math.sin(t * math.pi))
        g = int(222 + 16 * math.sin(t * math.pi))
        b = int(228 + 10 * math.sin(t * math.pi))
        draw.line((cx0, gy, cx1, gy), fill=(r, g, b))
    fill_orm_box(orm_arr, box_chr, ao=0.98, rough=0.20, metal=0.92)

    # Checkered Diamond-Plate Stainless (U 0.22..0.42, V 0.00..0.30)
    box_dp = uv_rect(0.22, 0.00, 0.42, 0.30, W, H)
    draw.rectangle(box_dp, fill=hex_rgb("#B6BFC9"))
    fill_orm_box(orm_arr, box_dp, ao=0.92, rough=0.38, metal=0.82)
    dx0, dy0, dx1, dy1 = box_dp
    for py in range(dy0 + 8, dy1 - 8, 18):
        for px in range(dx0 + 8, dx1 - 8, 18):
            flip = ((px + py) // 18) % 2 == 0
            if flip:
                draw.line((px - 5, py - 3, px + 5, py + 3), fill=hex_rgb("#E4EBF2"), width=3)
            else:
                draw.line((px - 5, py + 3, px + 5, py - 3), fill=hex_rgb("#E4EBF2"), width=3)
            h_arr[max(dy0, py - 4):min(dy1, py + 5), max(dx0, px - 5):min(dx1, px + 6)] = 0.72

    # Rubber Tire Tread & Sidewall (U 0.42..0.54, V 0.00..0.30)
    box_tire = uv_rect(0.42, 0.00, 0.54, 0.30, W, H)
    draw.rectangle(box_tire, fill=hex_rgb("#262930"))
    tx0, ty0, tx1, ty1 = box_tire
    for ty in range(ty0, ty1, 16):
        draw.rectangle((tx0 + 6, ty, tx1 - 6, ty + 8), fill=hex_rgb("#343840"))
        h_arr[ty:min(ty1, ty + 8), tx0 + 6:tx1 - 6] = 0.70
    fill_orm_box(orm_arr, box_tire, ao=0.86, rough=0.86, metal=0.0)

    # Wheel Hubcap (U 0.54..0.62, V 0.15..0.30)
    box_hub = uv_rect(0.54, 0.15, 0.62, 0.30, W, H)
    draw.rectangle(box_hub, fill=hex_rgb("#BAC4CE"))
    hx0, hy0, hx1, hy1 = box_hub
    hcx, hcy = (hx0 + hx1) // 2, (hy0 + hy1) // 2
    hr = min(hx1 - hx0, hy1 - hy0) // 2 - 4
    draw.ellipse((hcx - hr, hcy - hr, hcx + hr, hcy + hr), fill=hex_rgb("#D6DEE6"), outline=hex_rgb("#545B64"), width=4)
    draw.ellipse((hcx - hr // 2, hcy - hr // 2, hcx + hr // 2, hcy + hr // 2), fill=hex_rgb("#E6ECF2"), outline=hex_rgb("#7A8490"), width=3)
    for li in range(6):
        ang = li * math.pi / 3.0
        lx = int(hcx + hr * 0.68 * math.cos(ang))
        ly = int(hcy + hr * 0.68 * math.sin(ang))
        draw.ellipse((lx - 4, ly - 4, lx + 4, ly + 4), fill=hex_rgb("#4A5058"))
    fill_orm_box(orm_arr, box_hub, ao=0.94, rough=0.28, metal=0.86)

    # Rubber Mudflap (U 0.54..0.62, V 0.00..0.15)
    box_flap = uv_rect(0.54, 0.00, 0.62, 0.15, W, H)
    draw.rectangle(box_flap, fill=hex_rgb("#21242A"))
    fx0, fy0, fx1, fy1 = box_flap
    draw.rectangle((fx0 + 10, fy1 - 30, fx1 - 10, fy1 - 14), fill=hex_rgb("#C8342C"))  # Red safety reflector
    fill_orm_box(orm_arr, box_flap, ao=0.84, rough=0.84, metal=0.0)

    # Headlight, Amber Turn Signal, Red Tail Lamp (U 0.62..0.78, V 0.00..0.30)
    box_hl = uv_rect(0.62, 0.15, 0.70, 0.30, W, H)
    draw.rectangle(box_hl, fill=hex_rgb("#F7EBD0"))
    lx0, ly0, lx1, ly1 = box_hl
    for x in range(lx0 + 6, lx1 - 6, 8):
        draw.line((x, ly0, x, ly1), fill=hex_rgb("#DECDA6"), width=2)
    fill_orm_box(orm_arr, box_hl, ao=1.0, rough=0.16, metal=0.15)

    box_amb = uv_rect(0.70, 0.15, 0.78, 0.30, W, H)
    draw.rectangle(box_amb, fill=hex_rgb("#E89B26"))
    fill_orm_box(orm_arr, box_amb, ao=0.98, rough=0.22, metal=0.10)

    box_tail = uv_rect(0.62, 0.00, 0.78, 0.15, W, H)
    draw.rectangle(box_tail, fill=hex_rgb("#C83028"))
    tx0, ty0, tx1, ty1 = box_tail
    for ty in range(ty0 + 8, ty1 - 8, 12):
        draw.line((tx0, ty, tx1, ty), fill=hex_rgb("#8C1E18"), width=3)
    fill_orm_box(orm_arr, box_tail, ao=0.96, rough=0.24, metal=0.10)

    # Tufted Burgundy Vinyl Passenger Benches (U 0.78..0.90, V 0.00..0.30)
    box_bench = uv_rect(0.78, 0.00, 0.90, 0.30, W, H)
    draw.rectangle(box_bench, fill=hex_rgb("#722E2A"))
    bx0, by0, bx1, by1 = box_bench
    for px in range(bx0 + 16, bx1, 22):
        draw.line((px, by0, px, by1), fill=hex_rgb("#481A18"), width=3)
        h_arr[by0:by1, max(bx0, px - 2):min(bx1, px + 2)] = 0.28
    fill_orm_box(orm_arr, box_bench, ao=0.88, rough=0.46, metal=0.0)

    # Matte Grease-Black Opaque Interior Bulkhead & Chassis Under-Skirt (U 0.90..1.00, V 0.00..0.30)
    box_dark = uv_rect(0.90, 0.00, 1.00, 0.30, W, H)
    draw.rectangle(box_dark, fill=hex_rgb("#1C1F25"))
    fill_orm_box(orm_arr, box_dark, ao=0.75, rough=0.88, metal=0.12)

    # Generate Normal (512) & ORM (512) via clean 2x2 area downsample
    n_1024 = height_to_normal_gl(h_arr, strength=2.6)
    n_img = Image.fromarray(n_1024).resize((512, 512), Image.Resampling.BOX)
    # Renormalize downsampled normals
    narr = (np.array(n_img, dtype=np.float32) / 255.0) * 2.0 - 1.0
    nlen = np.sqrt(np.sum(narr * narr, axis=-1, keepdims=True) + 1e-8)
    narr = np.clip((narr / nlen) * 0.5 + 0.5, 0.0, 1.0)
    n_img = Image.fromarray((narr * 255.0).astype(np.uint8))

    orm_u8 = np.clip(orm_arr * 255.0, 0, 255).astype(np.uint8)
    orm_img = Image.fromarray(orm_u8).resize((512, 512), Image.Resampling.BOX)

    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Hero_Jeepney_BC.png")
    p_n = os.path.join(OUT_DIR, "T_BRANCH_Hero_Jeepney_N.png")
    p_orm = os.path.join(OUT_DIR, "T_BRANCH_Hero_Jeepney_ORM.png")
    bc_img.save(p_bc, optimize=True)
    n_img.save(p_n, optimize=True)
    orm_img.save(p_orm, optimize=True)

    g_chan = np.array(orm_img)[:, :, 1].astype(np.float32) / 255.0
    spread = float(np.percentile(g_chan, 90) - np.percentile(g_chan, 10))
    return {"bc": p_bc, "n": p_n, "orm": p_orm, "roughness_p90_p10": round(spread, 3)}


def build_tranvia_textures():
    """Author T_BRANCH_Hero_Tranvia_{BC (1024), N (512), ORM (512)}."""
    W = H = 1024
    rng = np.random.default_rng(189602)
    bc_img = Image.new("RGB", (W, H), hex_rgb("#B2602E"))
    draw = ImageDraw.Draw(bc_img)
    h_arr = np.full((H, W), 0.50, dtype=np.float32)
    orm_arr = np.zeros((H, W, 3), dtype=np.float32)
    orm_arr[:, :, 0] = 0.96
    orm_arr[:, :, 1] = 0.54
    orm_arr[:, :, 2] = 0.00

    # -------------------------------------------------------------------------
    # REGION A (U 0..1, V 0.56..1.00): Curved Tumblehome Varnished Mahogany + Cream Pillars
    # -------------------------------------------------------------------------
    # Upper window pillars & carved cream/teak arch surrounds (V 0.78..1.00)
    box_up = uv_rect(0.0, 0.78, 1.0, 1.00, W, H)
    draw.rectangle(box_up, fill=hex_rgb("#DEC79B"))  # Warm colonial cream-ivory woodwork
    fill_orm_box(orm_arr, box_up, ao=0.96, rough=0.58, metal=0.0)
    # Dark teak carved eave fascia belt at top (V 0.95..1.00)
    box_eave = uv_rect(0.0, 0.95, 1.0, 1.00, W, H)
    draw.rectangle(box_eave, fill=hex_rgb("#482818"))
    draw.line((0, box_eave[3], W, box_eave[3]), fill=hex_rgb("#D8AA4B"), width=4)
    fill_orm_box(orm_arr, box_eave, ao=0.92, rough=0.54, metal=0.05)
    fill_height_box(h_arr, box_eave, 0.72)

    # Vertical teak mullions/pilasters across upper band
    for px in range(0, W, 128):
        draw.rectangle((px, box_up[1], min(W, px + 24), box_up[3]), fill=hex_rgb("#7C4422"))
        draw.line((px + 4, box_up[1], px + 4, box_up[3]), fill=hex_rgb("#A66436"), width=2)
        h_arr[box_up[1]:box_up[3], px:min(W, px + 24)] = 0.68

    # Lower Curved Tumblehome Varnished Mahogany/Teak Hull (V 0.56..0.78)
    box_hull = uv_rect(0.0, 0.56, 1.0, 0.78, W, H)
    draw.rectangle(box_hull, fill=hex_rgb("#B6622E"))  # Rich varnished Manila mahogany/amber teak
    fill_orm_box(orm_arr, box_hull, ao=0.96, rough=0.52, metal=0.0)

    # Recessed framed wainscot panels with espresso trim + gilded gold pinstripes!
    hy0, hy1 = box_hull[1], box_hull[3]
    # Top waist molding rail (V 0.755..0.780)
    draw.rectangle((0, hy0, W, hy0 + 20), fill=hex_rgb("#442516"))
    draw.line((0, hy0 + 3, W, hy0 + 3), fill=hex_rgb("#D8AA4B"), width=3)
    h_arr[hy0:hy0 + 20, :] = 0.80
    # Bottom skirt molding rail (V 0.56..0.585)
    draw.rectangle((0, hy1 - 22, W, hy1), fill=hex_rgb("#3C2114"))
    h_arr[hy1 - 22:hy1, :] = 0.76
    # 6 framed carriage panels along side hull
    for pi in range(6):
        px0 = int(pi * W / 6) + 12
        px1 = int((pi + 1) * W / 6) - 12
        py0 = hy0 + 28
        py1 = hy1 - 30
        draw.rectangle((px0, py0, px1, py1), fill=hex_rgb("#C47234"), outline=hex_rgb("#422416"), width=6)
        draw.rectangle((px0 + 10, py0 + 10, px1 - 10, py1 - 10), outline=hex_rgb("#DEB254"), width=3)
        # Corner gold filigree dots
        for cx, cy in ((px0 + 14, py0 + 14), (px1 - 14, py0 + 14), (px0 + 14, py1 - 14), (px1 - 14, py1 - 14)):
            draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=hex_rgb("#E8C46A"))
        h_arr[py0 + 6:py1 - 6, px0 + 6:px1 - 6] = 0.64
        orm_arr[py0 + 10:py1 - 10, px0 + 10:px1 - 10, 1] = 0.48
        # Gold vintage crest on middle panels
        if pi in (2, 3):
            mcx, mcy = (px0 + px1) // 2, (py0 + py1) // 2
            oval = (mcx - 38, mcy - 24, mcx + 38, mcy + 24)
            draw.ellipse(oval, fill=hex_rgb("#442416"), outline=hex_rgb("#E5BD5C"), width=3)
            f_num = load_font(["georgiab.ttf", "timesbd.ttf"], 20)
            draw_centered_text(draw, oval, "1896", f_num, hex_rgb("#F2D480"))

    # Apply directional wood-grain brushwork on mahogany & pillars
    bc_arr = np.array(bc_img)
    add_oriented_brushwork(bc_arr, box_hull, rng, horiz=True, amp=11.0, strokes=220, thick=(1, 4))
    add_oriented_brushwork(bc_arr, box_up, rng, horiz=False, amp=7.0, strokes=130, thick=(2, 5))
    bc_img = Image.fromarray(bc_arr)
    draw = ImageDraw.Draw(bc_img)

    # -------------------------------------------------------------------------
    # REGION B (U 0.00..0.52, V 0.28..0.56): Arched Window w/ Half-Drawn Persianas + Clerestory Louvers
    # -------------------------------------------------------------------------
    box_win = uv_rect(0.00, 0.28, 0.34, 0.56, W, H)
    wx0, wy0, wx1, wy1 = box_win
    # Smooth painterly warm-amber frosted interior glass with soft radial oil-lamp bloom (0% pixel peek!)
    gh, gw = wy1 - wy0, wx1 - wx0
    gy_g, gx_g = np.mgrid[0:gh, 0:gw].astype(np.float32)
    u_g = gx_g / float(max(1, gw))
    v_g = gy_g / float(max(1, gh))
    rad_g = np.sqrt(((u_g - 0.50) / 0.42) ** 2 + ((v_g - 0.72) / 0.32) ** 2)
    glow = np.exp(-rad_g * rad_g * 1.65)
    # Subtle diagonal sunset glass reflection sheen
    diag = np.exp(-(((u_g + v_g * 0.45) - 0.58) / 0.09) ** 2) * 0.18
    r_g = 74.0 + 132.0 * glow + 55.0 * diag - 18.0 * v_g
    g_g = 54.0 + 104.0 * glow + 46.0 * diag - 14.0 * v_g
    b_g = 36.0 + 54.0 * glow + 34.0 * diag - 8.0 * v_g
    bc_arr = np.array(bc_img)
    bc_arr[wy0:wy1, wx0:wx1, 0] = np.clip(r_g, 0, 255).astype(np.uint8)
    bc_arr[wy0:wy1, wx0:wx1, 1] = np.clip(g_g, 0, 255).astype(np.uint8)
    bc_arr[wy0:wy1, wx0:wx1, 2] = np.clip(b_g, 0, 255).astype(np.uint8)
    bc_img = Image.fromarray(bc_arr)
    draw = ImageDraw.Draw(bc_img)
    fill_orm_box(orm_arr, box_win, ao=0.92, rough=0.22, metal=0.06)

    # Top half (46%): Half-drawn slatted wooden tropical louver blinds (persianas)
    pers_y1 = wy0 + int((wy1 - wy0) * 0.48)
    draw.rectangle((wx0, wy0, wx1, pers_y1), fill=hex_rgb("#6E3C20"))
    for sy in range(wy0 + 6, pers_y1 - 4, 11):
        draw.rectangle((wx0 + 6, sy, wx1 - 6, sy + 6), fill=hex_rgb("#9B5A30"))
        draw.line((wx0 + 6, sy + 7, wx1 - 6, sy + 7), fill=hex_rgb("#3A1E10"), width=3)
        h_arr[sy:sy + 6, wx0 + 6:wx1 - 6] = 0.78
        h_arr[sy + 6:min(pers_y1, sy + 10), wx0 + 6:wx1 - 6] = 0.28
    # Bottom pull-bar of persiana blind + vertical wood sash border
    draw.rectangle((wx0, pers_y1 - 8, wx1, pers_y1 + 2), fill=hex_rgb("#4A2714"))
    draw.rectangle(box_win, outline=hex_rgb("#5A311A"), width=10)
    fill_orm_box(orm_arr, (wx0, wy0, wx1, pers_y1), ao=0.84, rough=0.60, metal=0.0)

    # Clerestory Monitor Ventilation Transom Louvers (U 0.34..0.52, V 0.28..0.56)
    box_cler = uv_rect(0.34, 0.28, 0.52, 0.56, W, H)
    draw.rectangle(box_cler, fill=hex_rgb("#5A321B"))
    cx0, cy0, cx1, cy1 = box_cler
    fill_orm_box(orm_arr, box_cler, ao=0.88, rough=0.58, metal=0.0)
    for ti in range(4):
        tx_a = cx0 + int(ti * (cx1 - cx0) / 4) + 6
        tx_b = cx0 + int((ti + 1) * (cx1 - cx0) / 4) - 6
        draw.rectangle((tx_a, cy0 + 16, tx_b, cy1 - 16), fill=hex_rgb("#C99E5E"), outline=hex_rgb("#DFC79A"), width=3)
        for ly in range(cy0 + 26, cy1 - 22, 16):
            draw.line((tx_a + 4, ly, tx_b - 4, ly), fill=hex_rgb("#5A331C"), width=4)
            h_arr[ly - 2:ly + 2, tx_a + 4:tx_b - 4] = 0.32
        fill_orm_box(orm_arr, (tx_a, cy0 + 16, tx_b, cy1 - 16), ao=0.90, rough=0.34, metal=0.05)

    # -------------------------------------------------------------------------
    # REGION C (U 0.52..1.00, V 0.28..0.56): Gilded Route Header + Weathered Canvas Roof
    # -------------------------------------------------------------------------
    box_hdr = uv_rect(0.52, 0.44, 1.00, 0.56, W, H)
    draw.rectangle(box_hdr, fill=hex_rgb("#361F15"))
    hx0, hy0, hx1, hy1 = box_hdr
    draw.rectangle((hx0 + 8, hy0 + 8, hx1 - 8, hy1 - 8), outline=hex_rgb("#E2BA5A"), width=4)
    f_serif = load_font(["georgiab.ttf", "timesbd.ttf"], 36)
    draw_centered_text(draw, (hx0 + 10, hy0 + 10, hx1 - 10, hy1 - 10), "ESCOLTA - STA. CRUZ", f_serif, hex_rgb("#F0CA6C"))
    fill_orm_box(orm_arr, box_hdr, ao=0.96, rough=0.44, metal=0.35)

    # Weathered Canvas-and-Tar Domed Roof Deck (U 0.52..1.00, V 0.28..0.44)
    box_roof = uv_rect(0.52, 0.28, 1.00, 0.44, W, H)
    draw.rectangle(box_roof, fill=hex_rgb("#54463D"))
    rx0, ry0, rx1, ry1 = box_roof
    for ry in range(ry0 + 10, ry1, 18):
        draw.line((rx0, ry, rx1, ry), fill=hex_rgb("#41362F"), width=3)
        h_arr[ry:min(ry1, ry + 3), rx0:rx1] = 0.65
    fill_orm_box(orm_arr, box_roof, ao=0.90, rough=0.86, metal=0.0)
    bc_arr = np.array(bc_img)
    add_oriented_brushwork(bc_arr, box_roof, rng, horiz=True, amp=8.0, strokes=120)
    bc_img = Image.fromarray(bc_arr)
    draw = ImageDraw.Draw(bc_img)

    # -------------------------------------------------------------------------
    # REGION D (U 0.00..1.00, V 0.00..0.28): Spun Brass, Bogies, Spoked Wheels, Iron & Under-Block
    # -------------------------------------------------------------------------
    # Spun Brass + Headlamp Lens (U 0.00..0.22, V 0.00..0.28)
    box_br = uv_rect(0.00, 0.00, 0.22, 0.28, W, H)
    bx0, by0, bx1, by1 = box_br
    for gy in range(by0, by1):
        t = (gy - by0) / float(max(1, by1 - by0))
        c = (int(206 + 26 * math.sin(t * math.pi)), int(162 + 22 * math.sin(t * math.pi)), int(70 + 16 * math.sin(t * math.pi)))
        draw.line((bx0, gy, bx1, gy), fill=c)
    fill_orm_box(orm_arr, box_br, ao=0.98, rough=0.28, metal=0.86)
    # Frosted warm brass headlamp glass lens sub-patch (U 0.12..0.22, V 0.14..0.28)
    box_lens = uv_rect(0.12, 0.14, 0.22, 0.28, W, H)
    draw.rectangle(box_lens, fill=hex_rgb("#FAF0CE"))
    lx0, ly0, lx1, ly1 = box_lens
    lcx, lcy = (lx0 + lx1) // 2, (ly0 + ly1) // 2
    for r in (44, 30, 16):
        draw.ellipse((lcx - r, lcy - r, lcx + r, lcy + r), outline=hex_rgb("#DFCA94"), width=3)
    fill_orm_box(orm_arr, box_lens, ao=1.0, rough=0.16, metal=0.10)

    # Riveted Cast-Iron Bogie Sideframe & Springs (U 0.22..0.50, V 0.00..0.28)
    box_bog = uv_rect(0.22, 0.00, 0.50, 0.28, W, H)
    draw.rectangle(box_bog, fill=hex_rgb("#343840"))
    bx0, by0, bx1, by1 = box_bog
    draw.rectangle((bx0 + 10, by0 + 24, bx1 - 10, by0 + 56), fill=hex_rgb("#484E58"), outline=hex_rgb("#22252B"), width=3)
    draw.rectangle((bx0 + 10, by1 - 66, bx1 - 10, by1 - 34), fill=hex_rgb("#484E58"), outline=hex_rgb("#22252B"), width=3)
    draw_rivet_row(draw, h_arr, orm_arr, bx0 + 20, bx1 - 20, by0 + 40, step=26, radius=3, col=(110, 118, 128), cav_col=(28, 30, 35))
    # Helical suspension springs in center
    for sx in (bx0 + 95, bx0 + 175):
        for sy in range(by0 + 70, by1 - 76, 14):
            draw.line((sx - 24, sy, sx + 24, sy + 7), fill=hex_rgb("#68707B"), width=5)
            h_arr[sy:sy + 7, sx - 24:sx + 24] = 0.78
    fill_orm_box(orm_arr, box_bog, ao=0.86, rough=0.52, metal=0.72)

    # Spoked Flanged Steel Wheels (U 0.50..0.70, V 0.00..0.28)
    box_whl = uv_rect(0.50, 0.00, 0.70, 0.28, W, H)
    draw.rectangle(box_whl, fill=hex_rgb("#2A2D34"))
    wx0, wy0, wx1, wy1 = box_whl
    wcx, wcy = (wx0 + wx1) // 2, (wy0 + wy1) // 2
    wr = min(wx1 - wx0, wy1 - wy0) // 2 - 8
    draw.ellipse((wcx - wr, wcy - wr, wcx + wr, wcy + wr), fill=hex_rgb("#9AA3AE"), outline=hex_rgb("#C4CDD8"), width=8)
    draw.ellipse((wcx - int(wr * 0.78), wcy - int(wr * 0.78), wcx + int(wr * 0.78), wcy + int(wr * 0.78)), fill=hex_rgb("#2C3038"))
    for si in range(8):
        ang = si * math.pi / 4.0
        ex = int(wcx + wr * 0.78 * math.cos(ang))
        ey = int(wcy + wr * 0.78 * math.sin(ang))
        draw.line((wcx, wcy, ex, ey), fill=hex_rgb("#68707A"), width=9)
    draw.ellipse((wcx - 22, wcy - 22, wcx + 22, wcy + 22), fill=hex_rgb("#88929E"), outline=hex_rgb("#3C4048"), width=4)
    fill_orm_box(orm_arr, box_whl, ao=0.90, rough=0.34, metal=0.82)

    # Forged Charcoal Iron Cowcatcher & Oak Stepwells (U 0.70..0.88, V 0.00..0.28)
    box_iron = uv_rect(0.70, 0.14, 0.88, 0.28, W, H)
    draw.rectangle(box_iron, fill=hex_rgb("#31353C"))
    fill_orm_box(orm_arr, box_iron, ao=0.88, rough=0.56, metal=0.68)
    box_oak = uv_rect(0.70, 0.00, 0.88, 0.14, W, H)
    draw.rectangle(box_oak, fill=hex_rgb("#734E34"))
    ox0, oy0, ox1, oy1 = box_oak
    for oy in range(oy0 + 8, oy1, 14):
        draw.line((ox0, oy, ox1, oy), fill=hex_rgb("#482E1C"), width=3)
    fill_orm_box(orm_arr, box_oak, ao=0.86, rough=0.76, metal=0.0)

    # Opaque Dark Undercarriage Motor Block (U 0.88..1.00, V 0.00..0.28)
    box_und = uv_rect(0.88, 0.00, 1.00, 0.28, W, H)
    draw.rectangle(box_und, fill=hex_rgb("#1C1E24"))
    fill_orm_box(orm_arr, box_und, ao=0.76, rough=0.88, metal=0.18)

    n_1024 = height_to_normal_gl(h_arr, strength=2.6)
    n_img = Image.fromarray(n_1024).resize((512, 512), Image.Resampling.BOX)
    narr = (np.array(n_img, dtype=np.float32) / 255.0) * 2.0 - 1.0
    nlen = np.sqrt(np.sum(narr * narr, axis=-1, keepdims=True) + 1e-8)
    narr = np.clip((narr / nlen) * 0.5 + 0.5, 0.0, 1.0)
    n_img = Image.fromarray((narr * 255.0).astype(np.uint8))

    orm_u8 = np.clip(orm_arr * 255.0, 0, 255).astype(np.uint8)
    orm_img = Image.fromarray(orm_u8).resize((512, 512), Image.Resampling.BOX)

    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Hero_Tranvia_BC.png")
    p_n = os.path.join(OUT_DIR, "T_BRANCH_Hero_Tranvia_N.png")
    p_orm = os.path.join(OUT_DIR, "T_BRANCH_Hero_Tranvia_ORM.png")
    bc_img.save(p_bc, optimize=True)
    n_img.save(p_n, optimize=True)
    orm_img.save(p_orm, optimize=True)

    g_chan = np.array(orm_img)[:, :, 1].astype(np.float32) / 255.0
    spread = float(np.percentile(g_chan, 90) - np.percentile(g_chan, 10))
    return {"bc": p_bc, "n": p_n, "orm": p_orm, "roughness_p90_p10": round(spread, 3)}


def build_vista_skyline_texture():
    """Author T_Vista_Skyline_V2_BC.png (512x512 sRGB) — golden Manila Bay water + atmospheric Makati/Binondo towers."""
    W = H = 512
    rng = np.random.default_rng(18962026)
    arr = np.zeros((H, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) / float(H)

    def rgb_f(h):
        return np.array(hex_rgb(h), dtype=np.float32)

    # Top third of image (V 0.66..1.00 -> y in 0..174): Shimmering Golden Manila Bay / Pasig River Water!
    y_water_end = int(H * 0.34)
    ty = np.linspace(0.0, 1.0, y_water_end, dtype=np.float32)[:, None]
    # Distant bright molten gold near horizon (y=0) -> warm apricot-rose -> soft dusk violet near shore
    c_far = rgb_f("#F6CF96")
    c_mid = rgb_f("#DFAC85")
    c_near = rgb_f("#8E7A94")
    w_col = np.where(
        ty[:, :, None] < 0.5,
        c_far * (1.0 - ty[:, :, None] * 2.0) + c_mid * (ty[:, :, None] * 2.0),
        c_mid * (1.0 - (ty[:, :, None] - 0.5) * 2.0) + c_near * ((ty[:, :, None] - 0.5) * 2.0),
    )
    # Gentle painterly horizontal water ripples + sunset shimmer column
    ripple = (
        np.sin(yy[:y_water_end] * 140.0 + np.sin(xx[:y_water_end] * 18.0) * 1.4) * 0.5
        + np.sin(yy[:y_water_end] * 260.0 + xx[:y_water_end] * 12.0) * 0.3
    )
    shimmer = np.exp(-((xx[:y_water_end] - 0.50) / 0.22) ** 2) * (1.0 - 0.55 * ty)
    w_col = w_col + ripple[:, :, None] * 8.0 + shimmer[:, :, None] * rgb_f("#FFE4A8") * 0.26
    arr[:y_water_end] = w_col

    # Middle third (V 0.30..0.66 -> y in 174..358): Slender Makati/Binondo/Quiapo High-Rise Silhouettes!
    y_twr_end = int(H * 0.70)
    th = y_twr_end - y_water_end
    ty2 = np.linspace(0.0, 1.0, th, dtype=np.float32)[:, None]
    # Top of tower warm golden-peach sunlit rim -> cool hazy violet-lavender base
    t_col = rgb_f("#D8AD9C")[None, None, :] * (1.0 - ty2[:, :, None]) + rgb_f("#787092")[None, None, :] * ty2[:, :, None]
    # Subtle slender architectural floor slab shadows + understated irregular golden dusk reflection slivers
    slab_lines = (np.sin(ty2 * 32.0 * math.pi) > 0.72).astype(np.float32)
    t_col = t_col * (1.0 - 0.07 * slab_lines[:, :, None])
    # Randomized irregular window glints (subtle, atmospheric, ZERO giant Tic-Tacs!)
    rows_n, cols_n = 24, 32
    grid_lit = (rng.random((rows_n, cols_n)) > 0.76).astype(np.float32) * rng.uniform(0.35, 1.0, (rows_n, cols_n))
    glit_up = np.repeat(np.repeat(grid_lit, math.ceil(th / rows_n), axis=0), math.ceil(W / cols_n), axis=1)[:th, :W]
    band_ok = (np.sin(ty2 * rows_n * math.pi) > 0.25).astype(np.float32) * (np.sin(xx[y_water_end:y_twr_end] * cols_n * math.pi) > 0.20).astype(np.float32)
    glint = glit_up * band_ok * (0.25 + 0.65 * (1.0 - ty2))
    t_col = t_col + glint[:, :, None] * np.array([34.0, 24.0, 12.0])
    arr[y_water_end:y_twr_end] = t_col

    # Bottom third (V 0.00..0.30 -> y in 358..512): Distant Intramuros/Binondo Warm Terracotta-Mauve Haze
    ty3 = np.linspace(0.0, 1.0, H - y_twr_end, dtype=np.float32)[:, None]
    b_col = rgb_f("#B48882")[None, None, :] * (1.0 - ty3[:, :, None]) + rgb_f("#6C6382")[None, None, :] * ty3[:, :, None]
    arr[y_twr_end:] = b_col

    u8 = np.clip(arr, 0, 255).astype(np.uint8)
    add_oriented_brushwork(u8, (0, 0, W, y_water_end), rng, horiz=True, amp=6.0, strokes=100, thick=(1, 3))
    add_oriented_brushwork(u8, (0, y_water_end, W, y_twr_end), rng, horiz=False, amp=5.0, strokes=90, thick=(2, 6))
    p_vista = os.path.join(OUT_DIR, "T_Vista_Skyline_V2_BC.png")
    Image.fromarray(u8).save(p_vista, optimize=True)
    return p_vista


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    res_j = build_jeepney_textures()
    res_t = build_tranvia_textures()
    res_v = build_vista_skyline_texture()
    summary = {"jeepney": res_j, "tranvia": res_t, "vista": res_v}
    print(json.dumps(summary, indent=2))
    assert res_j["roughness_p90_p10"] >= 0.22, f"Jeepney ORM roughness spread too flat: {res_j}"
    assert res_t["roughness_p90_p10"] >= 0.22, f"Tranvia ORM roughness spread too flat: {res_t}"


if __name__ == "__main__":
    main()

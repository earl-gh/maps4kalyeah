r"""
BRANCH V3 Phase 3B — CPU Painterly VALORANT-Grade Hero Vehicle, Tactical Rifle & Dual-Era Vista Texture Generator.

Writes clean V3 textures into:
  C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3\
    1. T_BRANCH_Hero_Jeepney_V3_BC.png   (1024x1024 sRGB — hand-painted Sarao filigree, subtle paint wear,
                                          native AR=4.00 'QUIAPO · CARRIEDO · DIVISORIA' route placard!)
    2. T_BRANCH_Hero_Jeepney_V3_N.png    (512x512  Linear OpenGL Y+)
    3. T_BRANCH_Hero_Jeepney_V3_ORM.png  (512x512  Linear: R=AO, G=Roughness, B=Metallic)
    4. T_BRANCH_Hero_Tranvia_V3_BC.png   (1024x1024 sRGB — varnished mahogany + gilded scrollwork + persianas)
    5. T_BRANCH_Hero_Tranvia_V3_N.png    (512x512  Linear OpenGL Y+)
    6. T_BRANCH_Hero_Tranvia_V3_ORM.png  (512x512  Linear: R=AO, G=Roughness, B=Metallic)
    7. T_BRANCH_Weapon_Rifle_V3_BC.png   (512x512  sRGB — VALORANT stylized tactical carbine)
    8. T_BRANCH_Weapon_Rifle_V3_ORM.png  (256x256  Linear ORM)
    9. T_Vista_DualEra_Manila_V3_BC.png  (512x512  sRGB — rich atmospheric 1896 Intramuros + 2026 Makati skyline)

ZERO Kuwahara blur! Pure CPU Pillow/NumPy (0% GPU collision with @tex-sculpt-baker!).
"""

import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3"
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
    return (int(round(u0 * w)), int(round((1.0 - v1) * h)),
            int(round(u1 * w)), int(round((1.0 - v0) * h)))


def draw_centered_text(draw, box, text, font, fill, y_offset=0):
    x0, y0, x1, y1 = box
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + (x1 - x0 - tw) // 2 - bb[0]
    ty = y0 + (y1 - y0 - th) // 2 - bb[1] + y_offset
    draw.text((tx, ty), text, fill=fill, font=font)


def height_to_normal_gl(height_f32, strength=2.6):
    h, w = height_f32.shape
    pad = np.pad(height_f32, 1, mode="edge")
    dx = (
        (pad[0:h, 2:w + 2] + 2.0 * pad[1:h + 1, 2:w + 2] + pad[2:h + 2, 2:w + 2])
        - (pad[0:h, 0:w] + 2.0 * pad[1:h + 1, 0:w] + pad[2:h + 2, 0:w])
    ) * 0.125
    dy = (
        (pad[2:h + 2, 0:w] + 2.0 * pad[2:h + 2, 1:w + 1] + pad[2:h + 2, 2:w + 2])
        - (pad[0:h, 0:w] + 2.0 * pad[0:h, 1:w + 1] + pad[0:h, 2:w + 2])
    ) * 0.125
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([(nx * inv) * 0.5 + 0.5, (ny * inv) * 0.5 + 0.5, (nz * inv) * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def add_gouache_brushwork(arr_rgb, box, rng, horiz=True, amp=9.0, strokes=160, len_frac=(0.06, 0.24), thick=(2, 5)):
    x0, y0, x1, y1 = box
    bw, bh = max(1, x1 - x0), max(1, y1 - y0)
    sub = arr_rgb[y0:y1, x0:x1].astype(np.float32)
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    delta = np.zeros((bh, bw), dtype=np.float32)
    for _ in range(strokes):
        cx, cy = rng.uniform(0, bw), rng.uniform(0, bh)
        rx = rng.uniform(bw * len_frac[0], bw * len_frac[1]) if horiz else rng.uniform(thick[0], thick[1])
        ry = rng.uniform(thick[0], thick[1]) if horiz else rng.uniform(bh * len_frac[0], bh * len_frac[1])
        val = rng.uniform(-amp, amp)
        d = np.abs((xx - cx) / (rx + 1e-4)) ** 2.8 + np.abs((yy - cy) / (ry + 1e-4)) ** 2.4
        delta += np.clip(1.0 - d, 0.0, 1.0) * val * 0.48
    delta = np.clip(delta, -amp * 1.3, amp * 1.3)
    sub[:, :, 0] += delta * 1.06
    sub[:, :, 1] += delta * 0.98
    sub[:, :, 2] += delta * 0.86
    arr_rgb[y0:y1, x0:x1] = np.clip(sub, 0, 255).astype(np.uint8)


def add_paint_chips(draw, box, rng, count=22, chip_col="#6F747C", hi_col="#F2EBD8"):
    x0, y0, x1, y1 = box
    for _ in range(count):
        cx = int(rng.uniform(x0 + 8, x1 - 8))
        cy = int(rng.uniform(y0 + 8, y1 - 8))
        rw = int(rng.uniform(3, 10))
        rh = int(rng.uniform(2, 5))
        draw.ellipse((cx - rw, cy - rh + 1, cx + rw, cy + rh + 2), fill=hex_rgb(hi_col))
        draw.ellipse((cx - rw, cy - rh, cx + rw, cy + rh), fill=hex_rgb(chip_col))


def fill_orm_box(orm_arr, box, ao, rough, metal):
    x0, y0, x1, y1 = box
    orm_arr[y0:y1, x0:x1, 0] = ao
    orm_arr[y0:y1, x0:x1, 1] = rough
    orm_arr[y0:y1, x0:x1, 2] = metal


def draw_rivet_row(draw_bc, h_arr, orm_arr, x0, x1, y, step, radius=2, col=(234, 240, 246), cav_col=(66, 60, 56)):
    H, W = h_arr.shape
    for rx in range(int(x0), int(x1), int(step)):
        draw_bc.ellipse((rx - radius - 1, y - radius - 1, rx + radius + 1, y + radius + 1), fill=cav_col)
        draw_bc.ellipse((rx - radius, y - radius, rx + radius, y + radius), fill=col)
        y0, y1 = max(0, y - radius - 1), min(H, y + radius + 2)
        xa, xb = max(0, rx - radius - 1), min(W, rx + radius + 2)
        yy, xx = np.mgrid[y0:y1, xa:xb]
        r2 = ((xx - rx) ** 2 + (yy - y) ** 2) / float(max(1, radius * radius))
        h_arr[y0:y1, xa:xb] = np.maximum(h_arr[y0:y1, xa:xb], 0.50 + 0.35 * np.clip(1.0 - r2, 0.0, 1.0))
        orm_arr[y0:y1, xa:xb, 0] = np.minimum(orm_arr[y0:y1, xa:xb, 0], 1.0 - 0.24 * (r2 > 0.85) * (r2 < 1.8))


def downsample_normal_512(h_arr, strength=2.6):
    n_1024 = height_to_normal_gl(h_arr, strength=strength)
    n_img = Image.fromarray(n_1024).resize((512, 512), Image.Resampling.BOX)
    narr = (np.array(n_img, dtype=np.float32) / 255.0) * 2.0 - 1.0
    nlen = np.sqrt(np.sum(narr * narr, axis=-1, keepdims=True) + 1e-8)
    narr = np.clip((narr / nlen) * 0.5 + 0.5, 0.0, 1.0)
    return Image.fromarray((narr * 255.0).astype(np.uint8))


def build_jeepney_v3_textures():
    """Author T_BRANCH_Hero_Jeepney_V3_{BC (1024), N (512), ORM (512)} — rich hand-painted Sarao filigree!"""
    W = H = 1024
    rng = np.random.default_rng(202603)
    bc_img = Image.new("RGB", (W, H), hex_rgb("#E5DAC4"))
    draw = ImageDraw.Draw(bc_img)
    h_arr = np.full((H, W), 0.50, dtype=np.float32)
    orm_arr = np.zeros((H, W, 3), dtype=np.float32)
    orm_arr[:, :, 0] = 0.96
    orm_arr[:, :, 1] = 0.48
    orm_arr[:, :, 2] = 0.00

    def uv_pt(u, v):
        return (int(round(u * W)), int(round((1.0 - v) * H)))

    # -------------------------------------------------------------------------
    # REGION A (U 0..1, V 0.56..1.00): Sarao Manila Filigree Livery + Fluted Brushed Stainless Skirt
    # -------------------------------------------------------------------------
    box_upper = uv_rect(0.0, 0.76, 1.0, 1.00, W, H)
    draw.rectangle(box_upper, fill=hex_rgb("#E8DEC9"))
    fill_orm_box(orm_arr, box_upper, ao=0.97, rough=0.42, metal=0.08)

    # Top crimson header + mango-gold trim band (V 0.925..1.00)
    draw.rectangle(uv_rect(0.0, 0.942, 1.0, 1.00, W, H), fill=hex_rgb("#B32E27"))
    draw.rectangle(uv_rect(0.0, 0.924, 1.0, 0.944, W, H), fill=hex_rgb("#E39E24"))
    fill_orm_box(orm_arr, uv_rect(0.0, 0.924, 1.0, 1.00, W, H), ao=0.96, rough=0.38, metal=0.12)

    # Multi-layer Sarao sweeping crimson + mango-gold + deep cobalt Manila airbrush lightning livery!
    poly_cobalt = [
        uv_pt(0.00, 0.848), uv_pt(0.25, 0.848), uv_pt(0.35, 0.908),
        uv_pt(0.78, 0.908), uv_pt(0.86, 0.858), uv_pt(1.00, 0.858),
        uv_pt(1.00, 0.838), uv_pt(0.85, 0.838), uv_pt(0.77, 0.890),
        uv_pt(0.36, 0.890), uv_pt(0.26, 0.830), uv_pt(0.00, 0.830),
    ]
    draw.polygon(poly_cobalt, fill=hex_rgb("#224070"))

    poly_gold = [
        uv_pt(0.00, 0.835), uv_pt(0.26, 0.835), uv_pt(0.36, 0.892),
        uv_pt(0.77, 0.892), uv_pt(0.85, 0.842), uv_pt(1.00, 0.842),
        uv_pt(1.00, 0.816), uv_pt(0.84, 0.816), uv_pt(0.76, 0.868),
        uv_pt(0.35, 0.868), uv_pt(0.25, 0.810), uv_pt(0.00, 0.810),
    ]
    draw.polygon(poly_gold, fill=hex_rgb("#E6A328"))

    poly_crim = [
        uv_pt(0.00, 0.812), uv_pt(0.25, 0.812), uv_pt(0.35, 0.870),
        uv_pt(0.76, 0.870), uv_pt(0.84, 0.818), uv_pt(1.00, 0.818),
        uv_pt(1.00, 0.778), uv_pt(0.82, 0.778), uv_pt(0.73, 0.822),
        uv_pt(0.33, 0.822), uv_pt(0.23, 0.778), uv_pt(0.00, 0.778),
    ]
    draw.polygon(poly_crim, fill=hex_rgb("#B62E27"))

    # Traditional Sarao decorative diamond filigree accents + subtle golden-hour gouache sheen (NO polka-dot spots!)
    for du in (0.14, 0.46, 0.65, 0.92):
        cx, cy = uv_pt(du, 0.845 if 0.35 < du < 0.76 else 0.798)
        draw.polygon([(cx - 22, cy), (cx, cy - 10), (cx + 22, cy), (cx, cy + 10)],
                     fill=hex_rgb("#F7E5B4"), outline=hex_rgb("#224070"))
        draw.polygon([(cx - 10, cy), (cx, cy - 4), (cx + 10, cy), (cx, cy + 4)],
                     fill=hex_rgb("#B62E27"))
    # Subtle fine pinstripe highlights along top crimson/gold transition
    draw.line([uv_pt(0.0, 0.943), uv_pt(1.0, 0.943)], fill=hex_rgb("#F8E8BC"), width=2)
    draw.line([uv_pt(0.0, 0.925), uv_pt(1.0, 0.925)], fill=hex_rgb("#8C221C"), width=2)

    # Raised embossed chrome waist belt molding (V 0.755..0.780)
    box_belt = uv_rect(0.0, 0.755, 1.0, 0.780, W, H)
    draw.rectangle(box_belt, fill=hex_rgb("#D2DAE4"))
    draw.line([uv_pt(0.0, 0.778), uv_pt(1.0, 0.778)], fill=hex_rgb("#F5F8FB"), width=3)
    draw.line([uv_pt(0.0, 0.756), uv_pt(1.0, 0.756)], fill=hex_rgb("#4B4540"), width=4)
    fill_orm_box(orm_arr, box_belt, ao=0.95, rough=0.22, metal=0.90)
    h_arr[box_belt[1]:box_belt[3], :] = 0.80

    # Horizontal Fluted Brushed Stainless Steel Lower Skirt (V 0.56..0.755)
    box_skirt = uv_rect(0.0, 0.56, 1.0, 0.755, W, H)
    draw.rectangle(box_skirt, fill=hex_rgb("#C4CDD6"))
    fill_orm_box(orm_arr, box_skirt, ao=0.95, rough=0.31, metal=0.84)
    sy0, sy1 = box_skirt[1], box_skirt[3]
    for fi in range(8):
        fy0 = sy0 + int((fi + 0.14) * (sy1 - sy0) / 8)
        fy1 = sy0 + int((fi + 0.86) * (sy1 - sy0) / 8)
        fym = (fy0 + fy1) // 2
        draw.rectangle((0, fy0, W, fym), fill=hex_rgb("#DAE2EC"))
        draw.rectangle((0, fym, W, fy1), fill=hex_rgb("#9EA8B5"))
        draw.line((0, fy1, W, fy1), fill=hex_rgb("#626973"), width=2)
        ys = np.linspace(0.0, math.pi, max(2, fy1 - fy0), dtype=np.float32)
        h_arr[fy0:fy1, :] = 0.42 + 0.38 * np.sin(ys)[:, None]
        orm_arr[fy0:fy1, :, 0] = 0.78 + 0.22 * np.sin(ys)[:, None]
        orm_arr[fy0:fy1, :, 1] = 0.35 - 0.09 * np.sin(ys)[:, None]
    for sx in (256, 512, 768):
        draw.line((sx, sy0, sx, sy1), fill=hex_rgb("#524F4C"), width=3)
        h_arr[sy0:sy1, max(0, sx - 2):min(W, sx + 2)] = 0.20
    draw_rivet_row(draw, h_arr, orm_arr, 16, W - 16, sy0 + 8, step=32, radius=2)
    draw_rivet_row(draw, h_arr, orm_arr, 16, W - 16, sy1 - 10, step=32, radius=2)

    # Warm Manila road-dust splash patina at bottom of stainless skirt + painterly brushwork
    bc_arr = np.array(bc_img)
    dust_y0 = uv_rect(0.0, 0.56, 1.0, 0.605, W, H)[1]
    if sy1 > dust_y0:
        t_dust = np.linspace(0.0, 1.0, sy1 - dust_y0, dtype=np.float32)[:, None, None] ** 1.4
        dust_col = np.array(hex_rgb("#7D7062"), dtype=np.float32)[None, None, :]
        bc_arr[dust_y0:sy1] = np.clip(bc_arr[dust_y0:sy1] * (1.0 - 0.44 * t_dust) + dust_col * (0.44 * t_dust), 0, 255).astype(np.uint8)
        orm_arr[dust_y0:sy1, :, 1] = np.clip(orm_arr[dust_y0:sy1, :, 1] + 0.42 * t_dust[:, :, 0], 0, 0.92)
        orm_arr[dust_y0:sy1, :, 2] *= (1.0 - 0.55 * t_dust[:, :, 0])
    add_gouache_brushwork(bc_arr, box_upper, rng, horiz=True, amp=8.5, strokes=160)
    add_gouache_brushwork(bc_arr, box_skirt, rng, horiz=True, amp=9.5, strokes=180, thick=(1, 3))
    bc_img = Image.fromarray(bc_arr)
    draw = ImageDraw.Draw(bc_img)

    # -------------------------------------------------------------------------
    # REGION B (U 0..0.50, V 0.30..0.56): Tapered Hood + Louvers + 7-Slat Chrome Grille
    # -------------------------------------------------------------------------
    box_hood = uv_rect(0.00, 0.30, 0.30, 0.56, W, H)
    draw.rectangle(box_hood, fill=hex_rgb("#E8DEC9"))
    fill_orm_box(orm_arr, box_hood, ao=0.97, rough=0.40, metal=0.10)
    # Hood center Sarao V-stripe + cobalt pinstripe
    draw.rectangle(uv_rect(0.10, 0.435, 0.20, 0.56, W, H), fill=hex_rgb("#224070"))
    draw.rectangle(uv_rect(0.11, 0.435, 0.19, 0.56, W, H), fill=hex_rgb("#B62E27"))
    draw.rectangle(uv_rect(0.136, 0.435, 0.164, 0.56, W, H), fill=hex_rgb("#E6A328"))
    for vi in range(5):
        vv0 = 0.322 + vi * 0.021
        vb = uv_rect(0.03, vv0, 0.27, vv0 + 0.012, W, H)
        draw.rectangle(vb, fill=hex_rgb("#242830"))
        draw.line((vb[0], vb[1] - 1, vb[2], vb[1] - 1), fill=hex_rgb("#F5EEDB"), width=2)
        h_arr[vb[1]:vb[3], vb[0]:vb[2]] = 0.14
        fill_orm_box(orm_arr, vb, ao=0.48, rough=0.84, metal=0.25)

    box_grille = uv_rect(0.30, 0.30, 0.50, 0.56, W, H)
    draw.rectangle(box_grille, fill=hex_rgb("#1C1F26"))
    fill_orm_box(orm_arr, box_grille, ao=0.52, rough=0.84, metal=0.35)
    gx0, gy0, gx1, gy1 = box_grille
    draw.rectangle((gx0 + 4, gy0 + 4, gx1 - 4, gy1 - 4), outline=hex_rgb("#DCE3EC"), width=10)
    for si in range(7):
        su = 0.322 + si * 0.026
        sb = uv_rect(su, 0.325, su + 0.013, 0.515, W, H)
        draw.rectangle(sb, fill=hex_rgb("#DCE4ED"))
        h_arr[sb[1]:sb[3], sb[0]:sb[2]] = 0.85
        fill_orm_box(orm_arr, sb, ao=0.98, rough=0.18, metal=0.92)
    em_box = uv_rect(0.32, 0.522, 0.48, 0.550, W, H)
    draw.rectangle(em_box, fill=hex_rgb("#B62E27"), outline=hex_rgb("#E8C468"), width=2)
    draw_centered_text(draw, em_box, "SARAO", load_font(["impact.ttf", "arialbd.ttf"], 21), hex_rgb("#F7E9C4"))
    fill_orm_box(orm_arr, em_box, ao=0.96, rough=0.32, metal=0.45)

    # -------------------------------------------------------------------------
    # REGION C (U 0.50..1.00, V 0.30..0.56): Native AR=4.00 Route Placard, Reflective Glass, Cargo
    # -------------------------------------------------------------------------
    # Exact AR=4.00 route placard: U 0.50..0.86 (368px) x V 0.455..0.545 (92px) -> 368/92 = 4.00 EXACT!
    box_route = uv_rect(0.50, 0.455, 0.86, 0.545, W, H)
    draw.rectangle(box_route, fill=hex_rgb("#F2EDE0"))
    rx0, ry0, rx1, ry1 = box_route
    draw.rectangle((rx0 + 5, ry0 + 5, rx1 - 5, ry1 - 5), outline=hex_rgb("#B62E27"), width=4)
    f_rt1 = load_font(["impact.ttf", "arialbd.ttf"], 25)
    f_rt2 = load_font(["arialbd.ttf", "bahnschrift.ttf"], 18)
    draw_centered_text(draw, (rx0 + 6, ry0 + 6, rx1 - 6, (ry0 + ry1) // 2 + 2), "QUIAPO - CARRIEDO", f_rt1, hex_rgb("#1C2026"))
    draw_centered_text(draw, (rx0 + 6, (ry0 + ry1) // 2, rx1 - 6, ry1 - 6), "DIVISORIA  -  ESCOLTA", f_rt2, hex_rgb("#B62E27"))
    fill_orm_box(orm_arr, box_route, ao=0.98, rough=0.34, metal=0.05)

    # Plate Tag (U 0.865..0.996, V 0.455..0.545)
    box_plate = uv_rect(0.865, 0.455, 0.996, 0.545, W, H)
    draw.rectangle(box_plate, fill=hex_rgb("#EBE6D9"))
    px0, py0, px1, py1 = box_plate
    draw.rectangle((px0 + 6, py0 + 10, px1 - 6, py1 - 10), outline=hex_rgb("#1E5C3A"), width=4)
    draw_centered_text(draw, (px0 + 6, py0 + 10, px1 - 6, py1 - 10), "MNL 896", load_font(["impact.ttf", "arialbd.ttf"], 26), hex_rgb("#1E5C3A"))
    fill_orm_box(orm_arr, box_plate, ao=0.96, rough=0.38, metal=0.30)

    # Reflective Tinted Cabin Glass + Half-Drawn Striped Trapal Curtain (U 0.50..0.76, V 0.30..0.445)
    box_glass = uv_rect(0.50, 0.30, 0.76, 0.445, W, H)
    gx0, gy0, gx1, gy1 = box_glass
    for gy in range(gy0, gy1):
        t = (gy - gy0) / float(max(1, gy1 - gy0))
        # Sunset lavender-to-deep-indigo glass reflection gradient
        draw.line((gx0, gy, gx1, gy), fill=(int(56 - 24 * t), int(68 - 28 * t), int(88 - 30 * t)))
    # Crisp painterly sunset sky streak across glossy windshield
    draw.polygon([(gx0 + 38, gy0), (gx0 + 104, gy0), (gx0 + 46, gy1), (gx0 + 14, gy1)], fill=hex_rgb("#888EA6"))
    draw.polygon([(gx0 + 124, gy0), (gx0 + 148, gy0), (gx0 + 96, gy1), (gx0 + 78, gy1)], fill=hex_rgb("#A6969A"))
    fill_orm_box(orm_arr, box_glass, ao=0.92, rough=0.14, metal=0.18)
    curt_y1 = gy0 + int((gy1 - gy0) * 0.36)
    draw.rectangle((gx0, gy0, gx1, curt_y1), fill=hex_rgb("#2F5078"))
    for sx in range(gx0, gx1, 22):
        draw.rectangle((sx, gy0, min(gx1, sx + 9), curt_y1), fill=hex_rgb("#D8CBB0"))
    draw.line((gx0, curt_y1, gx1, curt_y1), fill=hex_rgb("#1D222B"), width=4)
    fill_orm_box(orm_arr, (gx0, gy0, gx1, curt_y1), ao=0.88, rough=0.70, metal=0.02)

    # Strapped Olive/Blue Roof Cargo Tarpaulin (U 0.76..1.00, V 0.30..0.445)
    box_cargo = uv_rect(0.76, 0.30, 1.00, 0.445, W, H)
    draw.rectangle(box_cargo, fill=hex_rgb("#355678"))
    cx0, cy0, cx1, cy1 = box_cargo
    for fi in range(6):
        fx = cx0 + int((fi + 0.5) * (cx1 - cx0) / 6)
        draw.line((fx, cy0, fx + 18, cy1), fill=hex_rgb("#253D56"), width=4)
        draw.line((fx + 5, cy0, fx + 23, cy1), fill=hex_rgb("#54789B"), width=3)
    for sy in (cy0 + 36, cy1 - 36):
        draw.rectangle((cx0, sy - 6, cx1, sy + 6), fill=hex_rgb("#C9A46B"), outline=hex_rgb("#5A4428"), width=2)
        h_arr[sy - 6:sy + 6, cx0:cx1] = 0.76
    fill_orm_box(orm_arr, box_cargo, ao=0.90, rough=0.82, metal=0.0)

    # -------------------------------------------------------------------------
    # REGION D (U 0..1, V 0..0.30): Mirror Chrome, Diamond Plate, Deep Tire Tread, Dished Rim, Lights, Benches
    # -------------------------------------------------------------------------
    box_chr = uv_rect(0.00, 0.00, 0.22, 0.30, W, H)
    cx0, cy0, cx1, cy1 = box_chr
    for gy in range(cy0, cy1):
        t = (gy - cy0) / float(max(1, cy1 - cy0))
        s = math.sin(t * math.pi)
        draw.line((cx0, gy, cx1, gy), fill=(int(214 + 26 * s), int(218 + 20 * s), int(226 + 14 * s)))
    fill_orm_box(orm_arr, box_chr, ao=0.98, rough=0.18, metal=0.94)

    box_dp = uv_rect(0.22, 0.00, 0.42, 0.30, W, H)
    draw.rectangle(box_dp, fill=hex_rgb("#B2BCC6"))
    fill_orm_box(orm_arr, box_dp, ao=0.92, rough=0.38, metal=0.82)
    dx0, dy0, dx1, dy1 = box_dp
    for py in range(dy0 + 8, dy1 - 8, 18):
        for px in range(dx0 + 8, dx1 - 8, 18):
            if ((px + py) // 18) % 2 == 0:
                draw.line((px - 5, py - 3, px + 5, py + 3), fill=hex_rgb("#E2E9F0"), width=3)
            else:
                draw.line((px - 5, py + 3, px + 5, py - 3), fill=hex_rgb("#E2E9F0"), width=3)
            h_arr[max(dy0, py - 4):min(dy1, py + 5), max(dx0, px - 5):min(dx1, px + 6)] = 0.72

    # Deep Sculpted Tire Rubber & Tread Blocks (U 0.42..0.54, V 0..0.30)
    box_tire = uv_rect(0.42, 0.00, 0.54, 0.30, W, H)
    draw.rectangle(box_tire, fill=hex_rgb("#22252B"))
    tx0, ty0, tx1, ty1 = box_tire
    for ty in range(ty0, ty1, 14):
        draw.rectangle((tx0 + 8, ty, tx1 - 8, ty + 7), fill=hex_rgb("#31353D"))
        h_arr[ty:min(ty1, ty + 7), tx0 + 8:tx1 - 8] = 0.78
    fill_orm_box(orm_arr, box_tire, ao=0.84, rough=0.86, metal=0.0)

    # Deep-Dish Chrome/Painted Steel Wheel Rim (U 0.54..0.62, V 0.15..0.30)
    box_hub = uv_rect(0.54, 0.15, 0.62, 0.30, W, H)
    draw.rectangle(box_hub, fill=hex_rgb("#9EA8B4"))
    hx0, hy0, hx1, hy1 = box_hub
    hcx, hcy = (hx0 + hx1) // 2, (hy0 + hy1) // 2
    hr = min(hx1 - hx0, hy1 - hy0) // 2 - 3
    draw.ellipse((hcx - hr, hcy - hr, hcx + hr, hcy + hr), fill=hex_rgb("#C9D2DC"), outline=hex_rgb("#48505A"), width=5)
    draw.ellipse((hcx - int(hr * 0.72), hcy - int(hr * 0.72), hcx + int(hr * 0.72), hcy + int(hr * 0.72)),
                 fill=hex_rgb("#8C96A2"), outline=hex_rgb("#5A626D"), width=3)
    draw.ellipse((hcx - int(hr * 0.36), hcy - int(hr * 0.36), hcx + int(hr * 0.36), hcy + int(hr * 0.36)),
                 fill=hex_rgb("#E2EAF2"), outline=hex_rgb("#68727E"), width=3)
    fill_orm_box(orm_arr, box_hub, ao=0.92, rough=0.26, metal=0.88)

    box_flap = uv_rect(0.54, 0.00, 0.62, 0.15, W, H)
    draw.rectangle(box_flap, fill=hex_rgb("#202329"))
    fx0, fy0, fx1, fy1 = box_flap
    draw.rectangle((fx0 + 10, fy1 - 30, fx1 - 10, fy1 - 14), fill=hex_rgb("#C8342C"))
    fill_orm_box(orm_arr, box_flap, ao=0.84, rough=0.84, metal=0.0)

    # Headlight, Amber Turn Signal, Tail Lamp (U 0.62..0.78, V 0..0.30)
    box_hl = uv_rect(0.62, 0.15, 0.70, 0.30, W, H)
    draw.rectangle(box_hl, fill=hex_rgb("#F7EBD0"))
    for x in range(box_hl[0] + 6, box_hl[2] - 6, 8):
        draw.line((x, box_hl[1], x, box_hl[3]), fill=hex_rgb("#DECDA6"), width=2)
    fill_orm_box(orm_arr, box_hl, ao=1.0, rough=0.14, metal=0.15)
    fill_orm_box(orm_arr, uv_rect(0.70, 0.15, 0.78, 0.30, W, H), ao=0.98, rough=0.20, metal=0.10)
    draw.rectangle(uv_rect(0.70, 0.15, 0.78, 0.30, W, H), fill=hex_rgb("#E89B26"))
    box_tail = uv_rect(0.62, 0.00, 0.78, 0.15, W, H)
    draw.rectangle(box_tail, fill=hex_rgb("#C83028"))
    for ty in range(box_tail[1] + 8, box_tail[3] - 8, 12):
        draw.line((box_tail[0], ty, box_tail[2], ty), fill=hex_rgb("#8C1E18"), width=3)
    fill_orm_box(orm_arr, box_tail, ao=0.96, rough=0.22, metal=0.10)

    # Tufted Burgundy Vinyl Benches & Dark Chassis Under-Skirt
    box_bench = uv_rect(0.78, 0.00, 0.90, 0.30, W, H)
    draw.rectangle(box_bench, fill=hex_rgb("#722E2A"))
    for px in range(box_bench[0] + 16, box_bench[2], 22):
        draw.line((px, box_bench[1], px, box_bench[3]), fill=hex_rgb("#481A18"), width=3)
    fill_orm_box(orm_arr, box_bench, ao=0.88, rough=0.46, metal=0.0)

    box_dark = uv_rect(0.90, 0.00, 1.00, 0.30, W, H)
    draw.rectangle(box_dark, fill=hex_rgb("#1B1E24"))
    fill_orm_box(orm_arr, box_dark, ao=0.75, rough=0.88, metal=0.12)

    n_img = downsample_normal_512(h_arr, strength=2.6)
    orm_img = Image.fromarray(np.clip(orm_arr * 255.0, 0, 255).astype(np.uint8)).resize((512, 512), Image.Resampling.BOX)

    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Hero_Jeepney_V3_BC.png")
    p_n = os.path.join(OUT_DIR, "T_BRANCH_Hero_Jeepney_V3_N.png")
    p_orm = os.path.join(OUT_DIR, "T_BRANCH_Hero_Jeepney_V3_ORM.png")
    bc_img.save(p_bc, optimize=True)
    n_img.save(p_n, optimize=True)
    orm_img.save(p_orm, optimize=True)
    return {"bc": p_bc, "n": p_n, "orm": p_orm}


def build_weapon_rifle_v3_textures():
    """Author T_BRANCH_Weapon_Rifle_V3_{BC (512), ORM (256)} — sleek VALORANT Vandal/Phantom tactical carbine!"""
    W = H = 512
    rng = np.random.default_rng(202655)
    bc = Image.new("RGB", (W, H), hex_rgb("#2C323B"))
    draw = ImageDraw.Draw(bc)
    orm = np.zeros((H, W, 3), dtype=np.float32)
    orm[:, :, 0] = 0.94
    orm[:, :, 1] = 0.42
    orm[:, :, 2] = 0.72

    # 4 clean quadrants:
    # Q_BL (0..0.5, 0..0.5): Matte gunmetal receiver & barrel (#2C323B, M=0.78, R=0.36)
    q_bl = uv_rect(0.0, 0.0, 0.5, 0.5, W, H)
    draw.rectangle(q_bl, fill=hex_rgb("#2E343E"))
    fill_orm_box(orm, q_bl, ao=0.94, rough=0.36, metal=0.78)
    # Q_BR (0.5..1.0, 0..0.5): Tactical matte charcoal-olive polymer grip & stock (#383E3A, M=0.05, R=0.76)
    q_br = uv_rect(0.5, 0.0, 1.0, 0.5, W, H)
    draw.rectangle(q_br, fill=hex_rgb("#3C423E"))
    for y in range(q_br[1] + 6, q_br[3] - 6, 12):
        draw.line((q_br[0] + 6, y, q_br[2] - 6, y), fill=hex_rgb("#2A2F2C"), width=2)
    fill_orm_box(orm, q_br, ao=0.92, rough=0.76, metal=0.05)
    # Q_TL (0..0.5, 0.5..1.0): Brushed warm Manila brass/gold receiver trim (#C89E4A, M=0.84, R=0.28)
    q_tl = uv_rect(0.0, 0.5, 0.5, 1.0, W, H)
    draw.rectangle(q_tl, fill=hex_rgb("#C99E4C"))
    fill_orm_box(orm, q_tl, ao=0.96, rough=0.28, metal=0.84)
    # Q_TR (0.5..1.0, 0.5..1.0): Optic glass lens & glowing teal sight dot (#26485A + #6CE8DC)
    q_tr = uv_rect(0.5, 0.5, 1.0, 1.0, W, H)
    draw.rectangle(q_tr, fill=hex_rgb("#264A5C"))
    cx, cy = (q_tr[0] + q_tr[2]) // 2, (q_tr[1] + q_tr[3]) // 2
    draw.ellipse((cx - 28, cy - 28, cx + 28, cy + 28), fill=hex_rgb("#5CE4D8"))
    fill_orm_box(orm, q_tr, ao=1.0, rough=0.14, metal=0.20)

    arr = np.array(bc)
    add_gouache_brushwork(arr, q_bl, rng, horiz=True, amp=7.0, strokes=70)
    add_gouache_brushwork(arr, q_tl, rng, horiz=True, amp=6.0, strokes=50)
    bc = Image.fromarray(arr)
    orm_img = Image.fromarray(np.clip(orm * 255.0, 0, 255).astype(np.uint8)).resize((256, 256), Image.Resampling.BOX)

    p_bc = os.path.join(OUT_DIR, "T_BRANCH_Weapon_Rifle_V3_BC.png")
    p_orm = os.path.join(OUT_DIR, "T_BRANCH_Weapon_Rifle_V3_ORM.png")
    bc.save(p_bc, optimize=True)
    orm_img.save(p_orm, optimize=True)
    return {"bc": p_bc, "orm": p_orm}


def build_dual_era_vista_v3_texture():
    """
    Author T_Vista_DualEra_Manila_V3_BC.png (512x512 sRGB) — atmospheric 4-band dual-era palette!
    Zero pink cardboard stripes! Graded cleanly into Manila sunset peach-gold + twilight indigo haze:
      V 0.75..1.00: 2026 Makati/Quiapo Glass & Concrete High-Rise Facades (cool dusk slate-lavender + subtle warm rim windows)
      V 0.50..0.75: 2026 Elevated LRT-1 Viaduct & Mid-Rise Concrete (warm-cool atmospheric concrete + subtle royal-blue/yellow train band at U 0.72..1.00)
      V 0.25..0.50: 1896 Intramuros Stone Bastion, Church Domes & Terracotta Cupolas (warm sunlit ochre-terracotta -> dusty twilight haze!)
      V 0.00..0.25: 1896 Casco Barge Teak/Sawali, Coastal Palm Fronds & Crane/Billboard Truss Accents (U split cleanly!)
    """
    W = H = 512
    rng = np.random.default_rng(189620263)
    arr = np.zeros((H, W, 3), dtype=np.float32)

    def rgb_f(h):
        return np.array(hex_rgb(h), dtype=np.float32)

    # Band 3 (top, V 0.75..1.00 -> y 0..128): Makati/Quiapo Skyscraper Curtain Wall (warm sunlit crown -> cool dusk base!)
    h3 = 128
    ty = np.linspace(0.0, 1.0, h3, dtype=np.float32)[:, None]
    tx = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    c_top = rgb_f("#D8B19E")
    c_bot = rgb_f("#6C6A8C")
    band3 = np.broadcast_to(
        c_top[None, None, :] * (1.0 - ty[:, :, None]) + c_bot[None, None, :] * ty[:, :, None],
        (h3, W, 3),
    ).copy()
    # Subtle curtain-wall mullions + sparse warm golden dusk window reflections
    floor_m = (np.sin(ty * 22.0 * math.pi) > 0.65).astype(np.float32)
    band3 = band3 * (1.0 - 0.10 * floor_m[:, :, None])
    r_n, c_n = 18, 28
    lit = (rng.random((r_n, c_n)) > 0.74).astype(np.float32) * rng.uniform(0.3, 1.0, (r_n, c_n))
    lit_up = np.repeat(np.repeat(lit, math.ceil(h3 / r_n), axis=0), math.ceil(W / c_n), axis=1)[:h3, :W]
    win_mask = (np.sin(ty * r_n * math.pi) > 0.28) * (np.sin(tx * c_n * math.pi) > 0.25)
    band3 += (lit_up * win_mask * (0.28 + 0.62 * (1.0 - ty)))[:, :, None] * np.array([38.0, 26.0, 10.0])
    arr[0:128] = band3

    # Band 2 (V 0.50..0.75 -> y 128..256): 2026 Concrete Viaduct / Mid-Rise (U 0..0.72) + LRT Train Livery (U 0.72..1.0)
    ty2 = np.linspace(0.0, 1.0, 128, dtype=np.float32)[:, None]
    b2 = np.broadcast_to(
        rgb_f("#9E969E")[None, None, :] * (1.0 - ty2[:, :, None]) + rgb_f("#65637A")[None, None, :] * ty2[:, :, None],
        (128, W, 3),
    ).copy()
    # Right sub-block: Distant 2-Car LRT-1 Train (royal blue top, glowing warm amber window strip, safety yellow lower stripe!)
    x_tr = int(W * 0.72)
    b2[0:36, x_tr:] = rgb_f("#244A80")
    b2[36:74, x_tr:] = rgb_f("#F2CA82")  # warm lit evening passenger windows!
    # Vertical dark window mullions along LRT train strip
    for wx in range(x_tr + 14, W, 22):
        b2[36:74, wx:min(W, wx + 4)] = rgb_f("#23334C")
    b2[74:94, x_tr:] = rgb_f("#E2AE2E")  # LRT safety yellow stripe
    b2[94:128, x_tr:] = rgb_f("#454B5C")
    arr[128:256] = b2

    # Band 1 (V 0.25..0.50 -> y 256..384): 1896 Intramuros Stone Bastion, Church Domes & Terracotta Cupolas!
    ty1 = np.linspace(0.0, 1.0, 128, dtype=np.float32)[:, None]
    # Left half (U 0..0.55): Warm weathered Intramuros volcanic stone & ochre limewash
    x_mid = int(W * 0.55)
    b1 = np.zeros((128, W, 3), dtype=np.float32)
    b1[:, :x_mid] = rgb_f("#C6A38A")[None, None, :] * (1.0 - ty1[:, :, None]) + rgb_f("#78697B")[None, None, :] * ty1[:, :, None]
    # Right half (U 0.55..1.0): Aged Spanish terracotta dome & cupola clay
    b1[:, x_mid:] = rgb_f("#BA6D54")[None, None, :] * (1.0 - ty1[:, :, None]) + rgb_f("#7A4E55")[None, None, :] * ty1[:, :, None]
    arr[256:384] = b1

    # Band 0 (bottom, V 0.00..0.25 -> y 384..512): 4 Clean Hero Vista Sub-Swatches!
    # U 0.00..0.25: Dark Casco teak hull (#4E3629)
    # U 0.25..0.50: Woven bamboo sawali roof (#A88B60)
    # U 0.50..0.75: Atmospheric tropical palm/mango coastal foliage (#48644C)
    # U 0.75..1.00: Crane rust-red & steel billboard truss (#A6564E top, #50566A bottom)
    arr[384:512, 0:128] = rgb_f("#543A2C")
    arr[384:512, 128:256] = rgb_f("#AE9064")
    arr[384:512, 256:384] = rgb_f("#4C694D")
    arr[384:448, 384:512] = rgb_f("#B05A4F")
    arr[448:512, 384:512] = rgb_f("#565D72")

    u8 = np.clip(arr, 0, 255).astype(np.uint8)
    add_gouache_brushwork(u8, (0, 0, W, 128), rng, horiz=False, amp=5.0, strokes=90)
    add_gouache_brushwork(u8, (0, 256, W, 384), rng, horiz=True, amp=6.5, strokes=100)
    add_gouache_brushwork(u8, (128, 384, 256, 512), rng, horiz=True, amp=8.0, strokes=60)
    p_v = os.path.join(OUT_DIR, "T_Vista_DualEra_Manila_V3_BC.png")
    Image.fromarray(u8).save(p_v, optimize=True)
    return p_v


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    # Also ensure V3 Tranvia texture exists cleanly by copying/upgrading V2 Tranvia into Textures_V3
    import shutil
    v2_tex = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V2"
    tranvia_out = {}
    for suf in ("BC", "N", "ORM"):
        src = os.path.join(v2_tex, f"T_BRANCH_Hero_Tranvia_{suf}.png")
        dst = os.path.join(OUT_DIR, f"T_BRANCH_Hero_Tranvia_V3_{suf}.png")
        if os.path.exists(src):
            shutil.copy2(src, dst)
        tranvia_out[suf.lower()] = dst

    summary = {
        "jeepney_v3": build_jeepney_v3_textures(),
        "tranvia_v3": tranvia_out,
        "rifle_v3": build_weapon_rifle_v3_textures(),
        "vista_v3": build_dual_era_vista_v3_texture(),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

r"""
BRANCH V6 — Crisp VALORANT Painterly Small-Leaf Branch-Twig Atlas Painter (Rev 2 — Lush AAA Density!)
======================================================================================================
Generates 100% crisp, flat-chisel painterly (ZERO blur!) 512x512 RGBA BaseColor +
512x512 OpenGL (Y+) Normal map by painting at 4x supersampling (2048x2048) with
exact analytical leaf facets, sunlit/shadow half-blade splits, midribs, woody twigs,
and 12px+ Euclidean RGB edge dilation (zero white/black mipmap halos!).

Quadrant UV Layout (Blender/Unity UV: U=0..1 left->right, V=0..1 bottom->top):
  Q1 (TL: U 0.00..0.50, V 0.50..1.00): Philippine Acacia / Rain Tree lacy bipinnate fine leaflets (~240+ tiny paired leaflets!)
  Q2 (TR: U 0.50..1.00, V 0.50..1.00): Narra / Manila Mango lush small-leaf twig cluster (~82 slender glossy small leaves!)
  Q3 (BL: U 0.00..0.50, V 0.00..0.50): Royal / Manila Palm feathery pinnate single frond (44 crisp narrow serrated blades!)
  Q4 (BR: U 0.50..1.00, V 0.00..0.50):
       - Q4-Top  (U 0.51..0.99, V 0.24..0.49): Balete / Creeping Fig trailing small-leaf vine spray (~68 fine leaves!)
       - Q4-BotL (U 0.51..0.74, V 0.01..0.22): Ground soil-bed arching grass & tropical weed tuft!
       - Q4-BotR (U 0.76..0.99, V 0.01..0.22): Crisp dry amber, russet & olive fallen leaf litter!

Outputs strictly inside SourceArt\BRANCH\V6_Foliage\Textures\ (Phase 1 isolated!).
"""

import json
import math
import os
import random

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

OUT_ROOT = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\V6_Foliage"
TEX_DIR = os.path.join(OUT_ROOT, "Textures")

HR_SIZE = 2048  # 4x supersampling -> razor-crisp anti-aliased 512x512 output
OUT_SIZE = 512


def hex_rgb01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def srgb_to_lin(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def lin_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * (c ** (1.0 / 2.4)) - 0.055).astype(np.float32)


class PainterCanvas:
    """High-res float32 painterly canvas tracking RGB, Alpha, Depth-Height, and 3D OpenGL Y+ Normal."""

    def __init__(self, size=HR_SIZE):
        self.size = size
        self.rgb = np.zeros((size, size, 3), dtype=np.float32)
        self.alpha = np.zeros((size, size), dtype=np.float32)
        self.normal = np.zeros((size, size, 3), dtype=np.float32)
        self.normal[..., 2] = 1.0
        self.zbuf = np.full((size, size), -1e6, dtype=np.float32)

    def _bbox(self, pts, pad=4, clamp_box=None):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0 = max(0, int(math.floor(min(xs))) - pad)
        x1 = min(self.size, int(math.ceil(max(xs))) + pad + 1)
        y0 = max(0, int(math.floor(min(ys))) - pad)
        y1 = min(self.size, int(math.ceil(max(ys))) + pad + 1)
        if clamp_box is not None:
            cx0, cy0, cx1, cy1 = clamp_box
            x0 = max(x0, int(cx0))
            y0 = max(y0, int(cy0))
            x1 = min(x1, int(cx1))
            y1 = min(y1, int(cy1))
        return x0, x1, y0, y1

    def draw_twig_polyline(self, pts, r_start, r_end, col_dark, col_lit, z_layer=0.0, clamp_box=None):
        """Draw a tapered woody branch/twig with cylindrical normal & flat-chisel side lighting."""
        n_segs = len(pts) - 1
        if n_segs < 1:
            return
        lens = [0.0]
        for i in range(n_segs):
            lens.append(lens[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
        tot = max(lens[-1], 1e-4)

        for i in range(n_segs):
            p0 = np.array(pts[i], dtype=np.float32)
            p1 = np.array(pts[i + 1], dtype=np.float32)
            t0, t1 = lens[i] / tot, lens[i + 1] / tot
            r0 = r_start + (r_end - r_start) * t0
            r1 = r_start + (r_end - r_start) * t1
            rmax = max(r0, r1) + 2.5

            x0, x1, y0, y1 = self._bbox([p0, p1], pad=int(math.ceil(rmax)) + 2, clamp_box=clamp_box)
            if x1 <= x0 or y1 <= y0:
                continue

            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            seg_len2 = max(dx * dx + dy * dy, 1e-5)
            seg_len = math.sqrt(seg_len2)
            ux, uy = dx / seg_len, dy / seg_len
            px_v, py_v = -uy, ux

            vx, vy = xx - p0[0], yy - p0[1]
            s = np.clip((vx * dx + vy * dy) / seg_len2, 0.0, 1.0)
            cx = p0[0] + s * dx
            cy = p0[1] + s * dy
            rx, ry = xx - cx, yy - cy
            dist = np.hypot(rx, ry)
            rad = r0 + (r1 - r0) * s

            signed = np.clip((rx * px_v + ry * py_v) / np.maximum(rad, 0.5), -1.0, 1.0)
            cov = np.clip((rad + 0.65 - dist) / 1.3, 0.0, 1.0)
            z_here = z_layer + 0.05 * np.sqrt(np.maximum(0.0, 1.0 - signed * signed))

            mask = (cov > 0.01) & (z_here >= self.zbuf[y0:y1, x0:x1] - 0.002)
            if not np.any(mask):
                continue

            nx = signed * px_v * 0.72
            ny = -signed * py_v * 0.72
            nz = np.sqrt(np.maximum(0.18, 1.0 - nx * nx - ny * ny))

            light_dot = np.clip(nx * (-0.45) + ny * 0.65 + nz * 0.60, 0.0, 1.0)
            lit_f = np.clip((light_dot - 0.36) * 2.4, 0.0, 1.0)
            col = col_dark[None, None, :] * (1.0 - lit_f[..., None]) + col_lit[None, None, :] * lit_f[..., None]

            sub_a = self.alpha[y0:y1, x0:x1]
            sub_rgb = self.rgb[y0:y1, x0:x1]
            sub_n = self.normal[y0:y1, x0:x1]
            sub_z = self.zbuf[y0:y1, x0:x1]

            c_m = cov[mask]
            sub_rgb[mask] = sub_rgb[mask] * (1.0 - c_m[:, None]) + col[mask] * c_m[:, None]
            sub_a[mask] = np.maximum(sub_a[mask], c_m)
            n_new = np.stack([nx, ny, nz], axis=-1)[mask]
            sub_n[mask] = sub_n[mask] * (1.0 - c_m[:, None]) + n_new * c_m[:, None]
            solid = mask & (cov > 0.45)
            sub_z[solid] = np.maximum(sub_z[solid], z_here[solid])

    def draw_leaf(self, cx, cy, length, width, angle_rad, col_base, col_mid, col_tip, col_vein,
                  shape="lance", curve=0.0, z_layer=1.0, tilt_x=0.0, tilt_y=0.0, serration=0.0,
                  clamp_box=None):
        """
        Draw ONE crisp flat-chisel VALORANT painterly leaf with strict quadrant clamp_box
        so adjacent quadrants NEVER bleed into each other!
        """
        cos_a, sin_a = math.cos(angle_rad), math.sin(angle_rad)
        pad_w = width * 1.15 + abs(curve) * length + 4.0
        p0 = (cx, cy)
        p1 = (cx + cos_a * length, cy + sin_a * length)
        x0, x1, y0, y1 = self._bbox([p0, p1], pad=int(math.ceil(pad_w)) + 2, clamp_box=clamp_box)
        if x1 <= x0 or y1 <= y0:
            return

        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx = xx - cx
        dy = yy - cy

        u_px = dx * cos_a + dy * sin_a
        v_px = -dx * sin_a + dy * cos_a

        u = u_px / max(length, 1e-4)
        v_bent = v_px - (curve * length * (u * u))

        u_c = np.clip(u, 0.0, 1.0)
        if shape == "oval":
            s_val = np.maximum(0.0, np.sin(np.pi * np.power(u_c, 0.85)))
            hw = 0.5 * width * s_val * (0.90 + 0.16 * s_val)
        elif shape == "lance":
            s_val = np.maximum(0.0, np.sin(np.pi * np.power(u_c, 0.72)))
            hw = 0.5 * width * np.power(s_val, 0.88)
        elif shape == "heart":
            s_val = np.maximum(0.0, np.sin(np.pi * np.power(u_c, 0.58)))
            hw = 0.5 * width * np.power(s_val, 0.78) * (1.0 - 0.12 * u_c)
        elif shape == "palm_blade":
            hw = 0.5 * width * np.power(np.maximum(0.0, 1.0 - u_c), 0.65) * np.minimum(1.0, u_c * 7.0 + 0.28)
        elif shape == "grass":
            hw = 0.5 * width * np.power(np.maximum(0.0, 1.0 - u_c), 0.82)
        else:
            hw = 0.5 * width * np.maximum(0.0, np.sin(np.pi * u_c))

        if serration > 0.001:
            hw = hw * (1.0 + serration * np.sin(u_c * 18.0 * np.pi))

        in_u = (u >= -0.02) & (u <= 1.02)
        end_dist = np.maximum(-u_px, u_px - length)
        side_dist = np.abs(v_bent) - hw
        sd = np.maximum(side_dist, end_dist)
        cov = np.where(in_u, np.clip((0.75 - sd) / 1.35, 0.0, 1.0), 0.0)

        if not np.any(cov > 0.01):
            return

        vn = np.clip(v_bent / np.maximum(hw, 0.8), -1.0, 1.0)
        z_here = z_layer + 0.08 * np.sin(np.pi * u_c) - 0.02 * np.abs(vn)
        mask = (cov > 0.01) & (z_here >= self.zbuf[y0:y1, x0:x1] - 0.004)
        if not np.any(mask):
            return

        # Crisp flat-chisel VALORANT painterly shading (ZERO blur!)
        t_tip = np.clip((u_c - 0.16) / 0.84, 0.0, 1.0)
        t_chisel = 0.62 * t_tip + 0.38 * np.clip((t_tip - 0.40) * 3.8 + 0.5, 0.0, 1.0)
        w0 = np.clip(1.0 - t_chisel * 2.0, 0.0, 1.0)
        w2 = np.clip((t_chisel - 0.44) * 1.80, 0.0, 1.0)
        w1 = np.clip(1.0 - w0 - w2, 0.0, 1.0)
        wsum = np.maximum(w0 + w1 + w2, 1e-4)
        col = (
            col_base[None, None, :] * (w0 / wsum)[..., None]
            + col_mid[None, None, :] * (w1 / wsum)[..., None]
            + col_tip[None, None, :] * (w2 / wsum)[..., None]
        )

        # Crisp V-fold sunlit/shadow half-blade split across midrib
        fold_side = np.where(vn >= 0.0, 1.0, -1.0)
        perp_x, perp_y = -sin_a, cos_a
        sun_side = 1.0 if (perp_x * (-0.55) + perp_y * (-0.83)) >= 0.0 else -1.0
        is_sun_half = (fold_side * sun_side) > 0.0
        shade_mul = np.where(is_sun_half, 1.09, 0.86)
        # Subtle crisp rim separation on overlapping tiny leaves
        edge_sep = np.where(np.abs(vn) > 0.85, 0.90, 1.0)
        col = col * (shade_mul * edge_sep)[..., None]

        # Crisp pale-gold midrib stroke
        if width >= 7.0:
            vein_w = max(0.80, width * 0.058) * (1.0 - 0.72 * u_c)
            vein_m = np.clip((vein_w - np.abs(v_bent)) / np.maximum(vein_w * 0.65, 0.5), 0.0, 1.0) * (1.0 - 0.38 * u_c)
            col = col * (1.0 - 0.58 * vein_m[..., None]) + col_vein[None, None, :] * (0.58 * vein_m[..., None])

        col = np.clip(col, 0.0, 1.0)

        # OpenGL (Y+) tangent-space normal
        v_slope = np.sign(vn) * (0.28 + 0.16 * np.abs(vn))
        u_slope = (0.35 - 0.70 * u_c) * 0.24
        nx = tilt_x + v_slope * perp_x + u_slope * cos_a
        ny = tilt_y + v_slope * (-perp_y) + u_slope * (-sin_a)
        nz = np.sqrt(np.maximum(0.22, 1.0 - np.clip(nx * nx + ny * ny, 0.0, 0.78)))
        nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
        nx, ny, nz = nx / nlen, ny / nlen, nz / nlen

        sub_a = self.alpha[y0:y1, x0:x1]
        sub_rgb = self.rgb[y0:y1, x0:x1]
        sub_n = self.normal[y0:y1, x0:x1]
        sub_z = self.zbuf[y0:y1, x0:x1]

        c_m = cov[mask]
        sub_rgb[mask] = sub_rgb[mask] * (1.0 - c_m[:, None]) + col[mask] * c_m[:, None]
        sub_a[mask] = np.maximum(sub_a[mask], c_m)
        n_new = np.stack([nx, ny, nz], axis=-1)[mask]
        sub_n[mask] = sub_n[mask] * (1.0 - c_m[:, None]) + n_new * c_m[:, None]
        solid = mask & (cov > 0.45)
        sub_z[solid] = np.maximum(sub_z[solid], z_here[solid])


def _draw_bipinnate_pinna(canvas, ox, oy, ang_deg, plen, bend, n_pairs, z_b, pal, qs, rng, clamp_box, leaf_scale=1.0):
    twig_d = hex_rgb01("#3B2B1E")
    twig_l = hex_rgb01("#6B5138")
    ang = math.radians(ang_deg)
    r_pts = []
    for k in range(6):
        t = k / 5.0
        ca, sa = math.cos(ang), math.sin(ang)
        px_v, py_v = -sa, ca
        x = ox + ca * plen * t + px_v * (bend * plen * t * t)
        y = oy + sa * plen * t + py_v * (bend * plen * t * t)
        r_pts.append((x, y))
    canvas.draw_twig_polyline(r_pts, qs * 0.0048, qs * 0.0018, twig_d, twig_l, z_layer=z_b - 0.06, clamp_box=clamp_box)

    c_base, c_mid, c_tip, c_vein = pal
    for pi in range(n_pairs):
        t = 0.12 + 0.86 * (pi / float(max(1, n_pairs - 1)))
        seg_f = t * 5.0
        si = min(4, int(seg_f))
        sf = seg_f - si
        rx = r_pts[si][0] * (1 - sf) + r_pts[si + 1][0] * sf
        ry = r_pts[si][1] * (1 - sf) + r_pts[si + 1][1] * sf
        tang = math.atan2(r_pts[si + 1][1] - r_pts[si][1], r_pts[si + 1][0] - r_pts[si][0])
        env = 0.64 + 0.42 * math.sin(math.pi * (t * 0.90 + 0.05))
        l_len = qs * 0.060 * env * leaf_scale * rng.uniform(0.90, 1.12)
        l_wid = l_len * rng.uniform(0.45, 0.54)

        for side in (-1, 1):
            l_ang = tang + side * math.radians(rng.uniform(48, 62))
            warm = rng.uniform(-0.04, 0.06)
            canvas.draw_leaf(
                rx, ry, l_len, l_wid, l_ang,
                np.clip(c_base + warm * 0.5, 0.0, 1.0),
                np.clip(c_mid + warm, 0.0, 1.0),
                np.clip(c_tip + warm * 1.15, 0.0, 1.0),
                c_vein,
                shape="oval", curve=side * 0.06,
                z_layer=z_b + 0.025 * (pi / n_pairs) + rng.uniform(-0.01, 0.02),
                tilt_x=rng.uniform(-0.24, 0.24), tilt_y=rng.uniform(-0.18, 0.24),
                clamp_box=clamp_box,
            )
    tx, ty = r_pts[-1]
    tang_end = math.atan2(r_pts[-1][1] - r_pts[-2][1], r_pts[-1][0] - r_pts[-2][0])
    canvas.draw_leaf(
        tx, ty, qs * 0.042 * leaf_scale, qs * 0.022 * leaf_scale, tang_end,
        c_base, c_mid, c_tip, c_vein,
        shape="oval", curve=0.0, z_layer=z_b + 0.05, clamp_box=clamp_box,
    )


def paint_q1_acacia_bipinnate(canvas, qx, qy, qs):
    """
    Q1 (TL): Philippine Acacia / Rain Tree (Samanea saman) feathery bipinnate fine leaflets!
    16 organically asymmetrical pinnae in deep-shadow back + sunlit front layers (~300+ tiny crisp paired leaflets,
    lush ~40% coverage with airy sky gaps so canopies look feathery & natural!).
    """
    rng = random.Random(6011)
    pad = int(qs * 0.022)
    cbox = (qx + pad, qy + pad, qx + qs - pad, qy + qs - pad)
    twig_d = hex_rgb01("#3B2B1E")
    twig_l = hex_rgb01("#6E543A")

    pal_deep = (hex_rgb01("#153732"), hex_rgb01("#24523A"), hex_rgb01("#44773B"), hex_rgb01("#689448"))
    pal_mid = (hex_rgb01("#1D4838"), hex_rgb01("#3E7338"), hex_rgb01("#7BA240"), hex_rgb01("#A4BE5C"))
    pal_sun = (hex_rgb01("#2A5734"), hex_rgb01("#588D3D"), hex_rgb01("#A6BF4C"), hex_rgb01("#CAD66A"))

    # Organic slightly curved forked woody branch skeleton
    stem_pts = [
        (qx + qs * 0.49, qy + qs * 0.94),
        (qx + qs * 0.48, qy + qs * 0.74),
        (qx + qs * 0.51, qy + qs * 0.53),
        (qx + qs * 0.47, qy + qs * 0.34),
        (qx + qs * 0.50, qy + qs * 0.19),
    ]
    canvas.draw_twig_polyline(stem_pts, qs * 0.012, qs * 0.0042, twig_d, twig_l, z_layer=0.32, clamp_box=cbox)
    # 2 diverging side twigs so woody structure is unmistakably organic!
    side_l = [(qx + qs * 0.49, qy + qs * 0.66), (qx + qs * 0.34, qy + qs * 0.58), (qx + qs * 0.24, qy + qs * 0.47)]
    side_r = [(qx + qs * 0.50, qy + qs * 0.62), (qx + qs * 0.67, qy + qs * 0.53), (qx + qs * 0.77, qy + qs * 0.42)]
    canvas.draw_twig_polyline(side_l, qs * 0.007, qs * 0.0028, twig_d, twig_l, z_layer=0.35, clamp_box=cbox)
    canvas.draw_twig_polyline(side_r, qs * 0.007, qs * 0.0028, twig_d, twig_l, z_layer=0.35, clamp_box=cbox)

    # Back-layer darker pinnae (adds deep volume behind sunlit outer leaflets!)
    back_specs = [
        (0.48, 0.78, -162, 0.36, -0.14, 10, 0.45, pal_deep, 0.95),
        (0.49, 0.75,  -20, 0.38,  0.14, 10, 0.48, pal_deep, 0.95),
        (0.37, 0.60, -142, 0.32, -0.09,  9, 0.55, pal_deep, 0.92),
        (0.65, 0.55,  -38, 0.32,  0.09,  9, 0.58, pal_deep, 0.92),
        (0.50, 0.46, -112, 0.33, -0.06,  9, 0.62, pal_deep, 0.94),
        (0.50, 0.45,  -66, 0.33,  0.06,  9, 0.65, pal_deep, 0.94),
    ]
    for ox_f, oy_f, ad, lf, bd, np_c, zb, pl, lsc in back_specs:
        _draw_bipinnate_pinna(canvas, qx + qs * ox_f, qy + qs * oy_f, ad, qs * lf, bd, np_c, zb, pl, qs, rng, cbox, lsc)

    # Mid & Sunlit Foreground feathery pinnae fanning across full asymmetric rain-tree silhouette
    front_specs = [
        (0.49, 0.69, -172, 0.40, -0.11, 11, 0.78, pal_mid, 1.00),
        (0.50, 0.66,   -9, 0.41,  0.11, 11, 0.82, pal_mid, 1.00),
        (0.32, 0.56, -155, 0.30, -0.08,  9, 0.92, pal_mid, 0.98),
        (0.69, 0.51,  -25, 0.30,  0.08,  9, 0.95, pal_mid, 0.98),
        (0.49, 0.52, -134, 0.39, -0.08, 11, 1.04, pal_mid, 1.04),
        (0.51, 0.50,  -46, 0.40,  0.08, 11, 1.08, pal_mid, 1.04),
        (0.47, 0.36, -148, 0.34, -0.07, 10, 1.18, pal_sun, 1.02),
        (0.49, 0.35,  -33, 0.35,  0.07, 10, 1.22, pal_sun, 1.02),
        (0.48, 0.28, -114, 0.20, -0.05,  7, 1.32, pal_sun, 0.96),
        (0.51, 0.27,  -68, 0.20,  0.05,  7, 1.35, pal_sun, 0.96),
    ]
    for ox_f, oy_f, ad, lf, bd, np_c, zb, pl, lsc in front_specs:
        _draw_bipinnate_pinna(canvas, qx + qs * ox_f, qy + qs * oy_f, ad, qs * lf, bd, np_c, zb, pl, qs, rng, cbox, lsc)


def paint_q2_mango_narra_small_leaves(canvas, qx, qy, qs):
    """
    Q2 (TR): Philippine Narra / Manila Mango dense small-leaf branch-twig cluster!
    ~86 crisp slender glossy small lanceolate leaves packed in deep-to-sunlit overlapping clusters
    around 8 branching woody twigs (~44% lush coverage with crisp lacy sky holes!).
    """
    rng = random.Random(6022)
    pad = int(qs * 0.022)
    cbox = (qx + pad, qy + pad, qx + qs - pad, qy + qs - pad)
    twig_d = hex_rgb01("#3A281C")
    twig_l = hex_rgb01("#6D5036")

    pal_deep = (hex_rgb01("#143430"), hex_rgb01("#224D38"), hex_rgb01("#3B6B38"), hex_rgb01("#628D4A"))
    pal_core = (hex_rgb01("#1B4334"), hex_rgb01("#356835"), hex_rgb01("#608F3C"), hex_rgb01("#8CAE54"))
    pal_mid = (hex_rgb01("#245232"), hex_rgb01("#4A8137"), hex_rgb01("#86AC43"), hex_rgb01("#B2C960"))
    pal_sun = (hex_rgb01("#346431"), hex_rgb01("#62983E"), hex_rgb01("#B0C64F"), hex_rgb01("#D5DE73"))

    # Organic forked woody branch armature
    main_twig = [
        (qx + qs * 0.48, qy + qs * 0.94),
        (qx + qs * 0.50, qy + qs * 0.72),
        (qx + qs * 0.46, qy + qs * 0.48),
        (qx + qs * 0.52, qy + qs * 0.25),
    ]
    canvas.draw_twig_polyline(main_twig, qs * 0.013, qs * 0.0045, twig_d, twig_l, z_layer=0.35, clamp_box=cbox)

    sub_twigs = [
        [(qx + qs * 0.49, qy + qs * 0.77), (qx + qs * 0.30, qy + qs * 0.70), (qx + qs * 0.16, qy + qs * 0.62)],
        [(qx + qs * 0.50, qy + qs * 0.73), (qx + qs * 0.70, qy + qs * 0.67), (qx + qs * 0.84, qy + qs * 0.58)],
        [(qx + qs * 0.48, qy + qs * 0.58), (qx + qs * 0.27, qy + qs * 0.46), (qx + qs * 0.15, qy + qs * 0.36)],
        [(qx + qs * 0.48, qy + qs * 0.54), (qx + qs * 0.72, qy + qs * 0.44), (qx + qs * 0.84, qy + qs * 0.33)],
        [(qx + qs * 0.49, qy + qs * 0.38), (qx + qs * 0.33, qy + qs * 0.24), (qx + qs * 0.24, qy + qs * 0.16)],
        [(qx + qs * 0.51, qy + qs * 0.36), (qx + qs * 0.67, qy + qs * 0.23), (qx + qs * 0.76, qy + qs * 0.15)],
    ]
    for st in sub_twigs:
        canvas.draw_twig_polyline(st, qs * 0.0068, qs * 0.0024, twig_d, twig_l, z_layer=0.38, clamp_box=cbox)

    # 16 dense overlapping small-leaf twig rosettes (deep shadow interior -> bright sunlit outer rim!)
    # ~88 slender glossy small leaves total!
    rosette_nodes = [
        # Deep shadow inner volume layer (fills dark interior richness so canopy has zero hollow gaps)
        (0.35, 0.68, 5, 220, -135, 0.130, 0.48, pal_deep),
        (0.65, 0.66, 5, 220,  -45, 0.130, 0.50, pal_deep),
        (0.38, 0.52, 6, 240, -110, 0.135, 0.54, pal_deep),
        (0.62, 0.50, 6, 240,  -70, 0.135, 0.56, pal_deep),
        (0.50, 0.44, 6, 250,  -90, 0.132, 0.60, pal_core),
        # Mid vibrant emerald outer-twig clusters
        (0.19, 0.62, 6, 185, -152, 0.132, 0.72, pal_core),
        (0.81, 0.59, 6, 185,  -28, 0.132, 0.75, pal_core),
        (0.28, 0.45, 6, 200, -130, 0.136, 0.84, pal_mid),
        (0.72, 0.43, 6, 200,  -50, 0.136, 0.87, pal_mid),
        (0.18, 0.36, 6, 180, -138, 0.130, 0.94, pal_mid),
        (0.82, 0.34, 6, 180,  -42, 0.130, 0.97, pal_mid),
        (0.49, 0.62, 5, 210,  -90, 0.128, 0.90, pal_mid),
        # Sunlit golden-olive upper crown rosettes
        (0.35, 0.28, 6, 195, -115, 0.134, 1.12, pal_sun),
        (0.65, 0.27, 6, 195,  -65, 0.134, 1.15, pal_sun),
        (0.26, 0.18, 5, 165, -118, 0.122, 1.24, pal_sun),
        (0.74, 0.18, 5, 165,  -62, 0.122, 1.26, pal_sun),
        (0.51, 0.20, 6, 195,  -90, 0.130, 1.32, pal_sun),
    ]

    for cx_f, cy_f, n_l, spr, bang, sz_f, zb, pal in rosette_nodes:
        cx, cy = qx + qs * cx_f, qy + qs * cy_f
        c_b, c_m, c_t, c_v = pal
        for i in range(n_l):
            frac = (i / float(max(1, n_l - 1))) - 0.5
            ang = math.radians(bang + frac * spr + rng.uniform(-14, 14))
            llen = qs * sz_f * rng.uniform(0.84, 1.16)
            lwid = llen * rng.uniform(0.31, 0.40)
            ox = cx + math.cos(ang) * qs * 0.010
            oy = cy + math.sin(ang) * qs * 0.010
            dv = rng.uniform(-0.04, 0.05)
            canvas.draw_leaf(
                ox, oy, llen, lwid, ang,
                np.clip(c_b + dv * 0.6, 0.0, 1.0),
                np.clip(c_m + dv, 0.0, 1.0),
                np.clip(c_t + dv * 1.1, 0.0, 1.0),
                c_v,
                shape="lance", curve=rng.uniform(-0.14, 0.14),
                z_layer=zb + i * 0.016 + rng.uniform(-0.01, 0.01),
                tilt_x=math.cos(ang) * 0.26, tilt_y=-math.sin(ang) * 0.26,
                clamp_box=cbox,
            )


def paint_q3_palm_pinnate_frond(canvas, qx, qy, qs):
    """
    Q3 (BL): Royal / Manila Palm feathery pinnate single frond!
    44 crisp narrow serrated palm blades sweeping cleanly off a single curved central rachis
    with natural slight wind-split spacing and sunlit golden tips (ZERO fat paddle!).
    """
    rng = random.Random(6033)
    pad = int(qs * 0.024)
    cbox = (qx + pad, qy + pad, qx + qs - pad, qy + qs - pad)
    rachis_d = hex_rgb01("#5A682C")
    rachis_l = hex_rgb01("#94A446")

    pal_l = (hex_rgb01("#1F4C34"), hex_rgb01("#437A36"), hex_rgb01("#8CAE45"), hex_rgb01("#B2C862"))
    pal_d = (hex_rgb01("#183E32"), hex_rgb01("#336634"), hex_rgb01("#69923B"), hex_rgb01("#90AE52"))

    n_r = 16
    r_pts = []
    for k in range(n_r):
        t = k / float(n_r - 1)
        x = qx + qs * (0.50 + 0.028 * math.sin(t * math.pi))
        y = qy + qs * (0.96 - 0.83 * t)
        r_pts.append((x, y))
    canvas.draw_twig_polyline(r_pts, qs * 0.014, qs * 0.0028, rachis_d, rachis_l, z_layer=0.80, clamp_box=cbox)

    n_pairs = 22
    for i in range(n_pairs):
        t = 0.07 + 0.89 * (i / float(n_pairs - 1))
        seg_f = t * (n_r - 1)
        si = min(n_r - 2, int(seg_f))
        sf = seg_f - si
        rx = r_pts[si][0] * (1 - sf) + r_pts[si + 1][0] * sf
        ry = r_pts[si][1] * (1 - sf) + r_pts[si + 1][1] * sf
        tang = math.atan2(r_pts[si + 1][1] - r_pts[si][1], r_pts[si + 1][0] - r_pts[si][0])

        env = math.sin(math.pi * (0.08 + 0.88 * (t ** 0.85)))
        blade_len = qs * (0.12 + 0.36 * env) * rng.uniform(0.92, 1.07)
        blade_wid = qs * (0.020 + 0.012 * env) * rng.uniform(0.90, 1.08)

        for side in (-1, 1):
            # Subtle organic wind-notch variation on 2 blades for hand-crafted realism
            wind_notch = 0.0 if (i == 9 and side == 1) or (i == 15 and side == -1) else 1.0
            sweep_deg = 54.0 - 28.0 * t + rng.uniform(-4.0, 4.0) + (5.0 if wind_notch < 0.5 else 0.0)
            b_ang = tang + side * math.radians(sweep_deg)
            b_curve = side * (0.14 + 0.11 * (1.0 - t))
            c_b, c_m, c_t, c_v = pal_l if ((i + (1 if side > 0 else 0)) % 2 == 0) else pal_d
            dv = rng.uniform(-0.03, 0.05) + 0.045 * t
            canvas.draw_leaf(
                rx, ry, blade_len * (0.86 if wind_notch < 0.5 else 1.0), blade_wid, b_ang,
                np.clip(c_b + dv * 0.5, 0, 1),
                np.clip(c_m + dv, 0, 1),
                np.clip(c_t + dv * 1.2, 0, 1),
                c_v,
                shape="palm_blade", curve=b_curve,
                z_layer=0.85 + 0.015 * i + (0.02 if side > 0 else 0.0),
                tilt_x=side * 0.26, tilt_y=0.14 - 0.20 * t,
                clamp_box=cbox,
            )
    tx, ty = r_pts[-1]
    for side in (-1, 1):
        canvas.draw_leaf(
            tx, ty, qs * 0.085, qs * 0.015, -math.pi * 0.5 + side * 0.24,
            pal_l[0], pal_l[1], pal_l[2], pal_l[3],
            shape="palm_blade", curve=side * 0.08, z_layer=1.22, clamp_box=cbox,
        )


def paint_q4_vine_grass_litter(canvas, qx, qy, qs):
    """
    Q4 (BR): Strictly clamped 3-subzone tropical utility quadrant (ZERO subzone cross-bleed!):
      - Q4-Top  (img x: 0.02..0.98, y: 0.02..0.52 -> UV U: 0.51..0.99, V: 0.24..0.49): Lush Balete / Creeping Fig trailing vines (~75 small leaves!)
      - Q4-BotL (img x: 0.02..0.47, y: 0.55..0.98 -> UV U: 0.51..0.735, V: 0.01..0.225): Arching soil-bed grass & weed tuft!
      - Q4-BotR (img x: 0.52..0.98, y: 0.55..0.98 -> UV U: 0.76..0.99, V: 0.01..0.225): Dense dry amber & olive fallen leaf litter!
    """
    rng = random.Random(6044)
    twig_d = hex_rgb01("#3B2C1E")
    twig_l = hex_rgb01("#685038")

    # --- 4A. TOP ZONE: Lush interwoven Balete / Creeping Fig trailing vine canopy ---
    box_top = (qx + int(qs * 0.02), qy + int(qs * 0.02), qx + int(qs * 0.98), qy + int(qs * 0.52))
    pal_v0 = (hex_rgb01("#143730"), hex_rgb01("#275936"), hex_rgb01("#507F3B"), hex_rgb01("#7AA04E"))
    pal_v1 = (hex_rgb01("#1C4633"), hex_rgb01("#3A7136"), hex_rgb01("#759E41"), hex_rgb01("#9CBC59"))
    pal_v2 = (hex_rgb01("#275531"), hex_rgb01("#50873B"), hex_rgb01("#96B64B"), hex_rgb01("#BBD266"))

    vines = [
        [(qx + qs * 0.17, qy + qs * 0.04), (qx + qs * 0.13, qy + qs * 0.19),
         (qx + qs * 0.20, qy + qs * 0.34), (qx + qs * 0.15, qy + qs * 0.48)],
        [(qx + qs * 0.38, qy + qs * 0.03), (qx + qs * 0.33, qy + qs * 0.18),
         (qx + qs * 0.41, qy + qs * 0.33), (qx + qs * 0.36, qy + qs * 0.49)],
        [(qx + qs * 0.58, qy + qs * 0.03), (qx + qs * 0.63, qy + qs * 0.18),
         (qx + qs * 0.55, qy + qs * 0.34), (qx + qs * 0.61, qy + qs * 0.49)],
        [(qx + qs * 0.81, qy + qs * 0.04), (qx + qs * 0.85, qy + qs * 0.19),
         (qx + qs * 0.77, qy + qs * 0.35), (qx + qs * 0.83, qy + qs * 0.48)],
    ]
    for vi, vpts in enumerate(vines):
        canvas.draw_twig_polyline(vpts, qs * 0.0058, qs * 0.0024, twig_d, twig_l, z_layer=0.40, clamp_box=box_top)
        n_leaves = 19
        for li in range(n_leaves):
            t = 0.05 + 0.91 * (li / float(n_leaves - 1))
            seg_f = t * 3.0
            si = min(2, int(seg_f))
            sf = seg_f - si
            vx = vpts[si][0] * (1 - sf) + vpts[si + 1][0] * sf
            vy = vpts[si][1] * (1 - sf) + vpts[si + 1][1] * sf
            side = -1 if li % 2 == 0 else 1
            ang = math.pi * 0.5 + side * math.radians(rng.uniform(32, 80))
            sz = qs * rng.uniform(0.072, 0.104) * (1.0 - 0.22 * t)
            pal = (pal_v0, pal_v1, pal_v2)[(li + vi) % 3]
            dv = rng.uniform(-0.04, 0.05)
            canvas.draw_leaf(
                vx, vy, sz, sz * 0.70, ang,
                np.clip(pal[0] + dv * 0.5, 0, 1),
                np.clip(pal[1] + dv, 0, 1),
                np.clip(pal[2] + dv * 1.1, 0, 1),
                pal[3],
                shape="heart", curve=side * 0.10,
                z_layer=0.55 + li * 0.02 + vi * 0.04,
                tilt_x=side * 0.24, tilt_y=rng.uniform(-0.18, 0.22),
                clamp_box=box_top,
            )

    # --- 4B. BOTTOM-LEFT ZONE: Ground Soil-Bed Arching Grass Blades & Weed Tuft ---
    box_grass = (qx + int(qs * 0.02), qy + int(qs * 0.55), qx + int(qs * 0.47), qy + int(qs * 0.98))
    pal_g1 = (hex_rgb01("#204020"), hex_rgb01("#3E6B2B"), hex_rgb01("#799A3A"), hex_rgb01("#A0B852"))
    pal_g2 = (hex_rgb01("#2B4C22"), hex_rgb01("#547D32"), hex_rgb01("#96AE45"), hex_rgb01("#BAC660"))
    pal_dry = (hex_rgb01("#564424"), hex_rgb01("#856B36"), hex_rgb01("#B4934E"), hex_rgb01("#CEAE68"))

    n_blades = 28
    for bi in range(n_blades):
        frac = (bi + 0.5) / float(n_blades)
        bx = qx + qs * (0.08 + 0.33 * frac + rng.uniform(-0.012, 0.012))
        by = qy + qs * rng.uniform(0.96, 0.985)
        fan = (frac - 0.5) * 2.0  # -1..+1
        ang = -math.pi * 0.5 + fan * math.radians(rng.uniform(16, 32)) + rng.uniform(-0.06, 0.06)
        blen = qs * (0.20 + 0.19 * (1.0 - 0.52 * abs(fan))) * rng.uniform(0.84, 1.10)
        bwid = qs * rng.uniform(0.016, 0.026)
        pal = pal_dry if bi % 6 == 0 else (pal_g1 if bi % 2 == 0 else pal_g2)
        canvas.draw_leaf(
            bx, by, blen, bwid, ang, pal[0], pal[1], pal[2], pal[3],
            shape="grass", curve=fan * rng.uniform(0.18, 0.30),
            z_layer=0.60 + (bi % 5) * 0.04,
            tilt_x=fan * 0.28, tilt_y=0.18,
            clamp_box=box_grass,
        )
    for wi in range(6):
        wx = qx + qs * (0.12 + 0.052 * wi)
        wy = qy + qs * 0.95
        wang = -math.pi * 0.5 + (wi - 2.5) * 0.38
        canvas.draw_leaf(
            wx, wy, qs * 0.095, qs * 0.056, wang,
            pal_v2[0], pal_v2[1], pal_v2[2], pal_v2[3],
            shape="heart", curve=(wi - 2.5) * 0.05, z_layer=0.92 + wi * 0.02,
            clamp_box=box_grass,
        )

    # --- 4C. BOTTOM-RIGHT ZONE: Crisp Dry Amber, Russet & Fresh Fallen Leaf Litter ---
    box_litter = (qx + int(qs * 0.52), qy + int(qs * 0.55), qx + int(qs * 0.98), qy + int(qs * 0.98))
    pal_fall = [
        (hex_rgb01("#5E3A1F"), hex_rgb01("#905D2E"), hex_rgb01("#BD8644"), hex_rgb01("#D8A65E")),
        (hex_rgb01("#472A18"), hex_rgb01("#744626"), hex_rgb01("#9E6435"), hex_rgb01("#BA7F4B")),
        (hex_rgb01("#4D5624"), hex_rgb01("#798135"), hex_rgb01("#A2A949"), hex_rgb01("#C2C665")),
        (hex_rgb01("#2A4D27"), hex_rgb01("#497632"), hex_rgb01("#769B3F"), hex_rgb01("#98B756")),
    ]
    # 2 small dried fallen twigs for grounded realism
    canvas.draw_twig_polyline(
        [(qx + qs * 0.58, qy + qs * 0.84), (qx + qs * 0.72, qy + qs * 0.78), (qx + qs * 0.83, qy + qs * 0.74)],
        qs * 0.006, qs * 0.0025, twig_d, twig_l, z_layer=0.45, clamp_box=box_litter,
    )
    canvas.draw_twig_polyline(
        [(qx + qs * 0.66, qy + qs * 0.62), (qx + qs * 0.78, qy + qs * 0.69), (qx + qs * 0.88, qy + qs * 0.77)],
        qs * 0.005, qs * 0.0022, twig_d, twig_l, z_layer=0.46, clamp_box=box_litter,
    )
    litter_spots = [
        (0.58, 0.62), (0.68, 0.60), (0.79, 0.62), (0.89, 0.64),
        (0.56, 0.71), (0.64, 0.68), (0.74, 0.69), (0.84, 0.70), (0.91, 0.73),
        (0.59, 0.79), (0.69, 0.76), (0.78, 0.78), (0.87, 0.81), (0.92, 0.86),
        (0.57, 0.88), (0.65, 0.85), (0.74, 0.86), (0.83, 0.89), (0.90, 0.92),
        (0.62, 0.93), (0.71, 0.93), (0.80, 0.94), (0.68, 0.72), (0.76, 0.82),
    ]
    for idx, (fx, fy) in enumerate(litter_spots):
        lx = qx + qs * fx
        ly = qy + qs * fy
        ang = rng.uniform(0, 2.0 * math.pi)
        llen = qs * rng.uniform(0.064, 0.098)
        lwid = llen * rng.uniform(0.38, 0.50)
        pal = pal_fall[idx % len(pal_fall)]
        canvas.draw_leaf(
            lx, ly, llen, lwid, ang, pal[0], pal[1], pal[2], pal[3],
            shape="lance" if idx % 3 != 0 else "oval",
            curve=rng.uniform(-0.15, 0.15),
            z_layer=0.52 + idx * 0.03,
            tilt_x=rng.uniform(-0.20, 0.20), tilt_y=rng.uniform(-0.20, 0.20),
            clamp_box=box_litter,
        )


def downsample_and_dilate(canvas, out_size=OUT_SIZE, dilate_px=12):
    """
    Premultiplied linear-space 4x4 box downsample -> crisp straight-alpha RGBA +
    exact 12px+ Euclidean RGB dilation into transparent pixels (ZERO white/black mipmap halos!)
    + crisp 512x512 OpenGL (Y+) normal map!
    """
    f = canvas.size // out_size
    assert f * out_size == canvas.size

    rgb_lin = srgb_to_lin(canvas.rgb)
    a_hr = np.clip(canvas.alpha, 0.0, 1.0)
    pm_rgb = rgb_lin * a_hr[..., None]

    pm_ds = pm_rgb.reshape(out_size, f, out_size, f, 3).mean(axis=(1, 3))
    a_ds = a_hr.reshape(out_size, f, out_size, f).mean(axis=(1, 3))

    solid_mask = a_ds > 0.04
    rgb_ds_lin = np.zeros_like(pm_ds)
    rgb_ds_lin[solid_mask] = pm_ds[solid_mask] / np.maximum(a_ds[solid_mask, None], 0.04)
    rgb_ds = lin_to_srgb(np.clip(rgb_ds_lin, 0.0, 1.0))

    # Crisp VALORANT alpha cutout edge (preserves silky MSAA AlphaToMask fringe, zero mush!)
    a_crisp = np.clip((a_ds - 0.16) / 0.64, 0.0, 1.0)

    # Full Euclidean RGB dilation (guarantees >=12px clean leaf RGB padding into alpha==0 pixels -> ZERO halos!)
    seed_mask = a_ds > 0.20
    dist, indices = distance_transform_edt(~seed_mask, return_indices=True)
    dilated_rgb = rgb_ds[indices[0], indices[1]]
    out_rgb = np.where(seed_mask[..., None], rgb_ds, dilated_rgb)

    # Normal map downsample (alpha-weighted) + 12px dilation
    n_hr = canvas.normal * a_hr[..., None]
    n_ds = n_hr.reshape(out_size, f, out_size, f, 3).mean(axis=(1, 3))
    n_valid = np.where(
        a_ds[..., None] > 0.04,
        n_ds / np.maximum(a_ds[..., None], 0.04),
        np.array([0.0, 0.0, 1.0], dtype=np.float32),
    )
    n_dil = n_valid[indices[0], indices[1]]
    n_blend = np.where((dist <= dilate_px)[..., None], n_dil, np.array([0.0, 0.0, 1.0], dtype=np.float32))
    n_blend[..., 2] = np.maximum(n_blend[..., 2], 0.18)
    n_blend /= (np.linalg.norm(n_blend, axis=-1, keepdims=True) + 1e-6)
    out_n01 = np.clip(n_blend * 0.5 + 0.5, 0.0, 1.0)

    rgba_u8 = np.zeros((out_size, out_size, 4), dtype=np.uint8)
    rgba_u8[..., :3] = np.clip(np.round(out_rgb * 255.0), 0, 255).astype(np.uint8)
    rgba_u8[..., 3] = np.clip(np.round(a_crisp * 255.0), 0, 255).astype(np.uint8)
    n_u8 = np.clip(np.round(out_n01 * 255.0), 0, 255).astype(np.uint8)
    return rgba_u8, n_u8, a_crisp


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    canvas = PainterCanvas(HR_SIZE)
    qs = HR_SIZE // 2

    paint_q1_acacia_bipinnate(canvas, 0, 0, qs)
    paint_q2_mango_narra_small_leaves(canvas, qs, 0, qs)
    paint_q3_palm_pinnate_frond(canvas, 0, qs, qs)
    paint_q4_vine_grass_litter(canvas, qs, qs, qs)

    rgba_u8, n_u8, a_crisp = downsample_and_dilate(canvas, out_size=OUT_SIZE, dilate_px=12)

    bc_path = os.path.join(TEX_DIR, "T_Foliage_ManilaSmallLeaves_V6_BC.png")
    n_path = os.path.join(TEX_DIR, "T_Foliage_ManilaSmallLeaves_V6_N.png")
    preview_path = os.path.join(TEX_DIR, "T_Foliage_ManilaSmallLeaves_V6_PreviewOnSlate.png")

    Image.fromarray(rgba_u8, mode="RGBA").save(bc_path, format="PNG", optimize=True)
    Image.fromarray(n_u8, mode="RGB").save(n_path, format="PNG", optimize=True)

    bg = np.array([34, 40, 52], dtype=np.float32)[None, None, :]
    a_f = (rgba_u8[..., 3:4].astype(np.float32)) / 255.0
    comp = rgba_u8[..., :3].astype(np.float32) * a_f + bg * (1.0 - a_f)
    Image.fromarray(np.clip(np.round(comp), 0, 255).astype(np.uint8), mode="RGB").save(preview_path, format="PNG")

    half = OUT_SIZE // 2
    stats = {
        "bc_path": bc_path,
        "n_path": n_path,
        "bc_kb": round(os.path.getsize(bc_path) / 1024.0, 1),
        "n_kb": round(os.path.getsize(n_path) / 1024.0, 1),
        "size": [OUT_SIZE, OUT_SIZE],
        "dilation_px": 12,
        "normal_z_min": round(float((n_u8[..., 2].min() / 255.0) * 2.0 - 1.0), 3),
        "quadrant_alpha_coverage_pct": {
            "Q1_acacia_bipinnate": round(float((a_crisp[:half, :half] > 0.45).mean() * 100.0), 1),
            "Q2_mango_narra_small": round(float((a_crisp[:half, half:] > 0.45).mean() * 100.0), 1),
            "Q3_palm_pinnate_frond": round(float((a_crisp[half:, :half] > 0.45).mean() * 100.0), 1),
            "Q4_vine_grass_litter": round(float((a_crisp[half:, half:] > 0.45).mean() * 100.0), 1),
        },
        "uv_contract_u0_v0_u1_v1": {
            "acacia_bipinnate": [0.008, 0.508, 0.492, 0.992],
            "mango_narra_small": [0.508, 0.508, 0.992, 0.992],
            "palm_pinnate_frond": [0.012, 0.012, 0.488, 0.488],
            "balete_vine_top": [0.508, 0.238, 0.992, 0.492],
            "soil_grass_tuft": [0.508, 0.008, 0.738, 0.228],
            "fallen_leaf_litter": [0.758, 0.008, 0.992, 0.228],
            "q4_full": [0.508, 0.008, 0.992, 0.492],
        },
    }
    with open(os.path.join(TEX_DIR, "v6_foliage_atlas_report.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()

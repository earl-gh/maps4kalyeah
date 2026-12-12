r"""
BRANCH Wave 1B — Procedural Cycles OptiX 2K -> 5.3 Anisotropic Kuwahara -> 1024x1024
Master Trim Sheets, Seamless Tileables & Signage Atlas Generator.

Verified for Blender 5.3.1 (Python 3.13.13) + NVIDIA RTX 4050 OptiX.
Outputs 10 textures to C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Textures\:
  1. T_Trim_1896_Colonial_BC.png   +  2. T_Trim_1896_Colonial_N.png  (OpenGL Y+)
  3. T_Trim_2026_Manila_BC.png     +  4. T_Trim_2026_Manila_N.png    (OpenGL Y+)
  5. T_Trim_StreetProps_BC.png
  6. T_Tile_CobbleAsphalt_BC.png   (38-48% luma, <=18% sat, 4D-torus seamless)
  7. T_Tile_Stucco_BC.png          (42-62% luma, <=30% sat, 4D-torus seamless)
  8. T_Tile_Concrete_BC.png        (42-62% luma, <=30% sat, 4D-torus seamless)
  9. T_Tile_RoofGI_BC.png          (40-52% luma, <=20% sat, 4D-torus seamless)
 10. T_Atlas_Signage_BC.png        (IMPRENTA, KARINDERYA, LRT-1 CARRIEDO, QUIAPO UNDERPASS, ESCOLTA 1896, arrows)
"""

import json
import math
import os
import tempfile
import time

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Textures"
QA_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\QA"
BAKE_RES = 2048
FINAL_RES = 1024
SAMPLES_BC = 48
SAMPLES_N = 16
KUWAHARA_PAD = 16


# ---------------------------------------------------------------------------
# Color & Image Math Helpers
# ---------------------------------------------------------------------------
def hex_to_srgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def srgb_to_lin_ch(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_lin(h):
    r, g, b = hex_to_srgb(h)
    return (srgb_to_lin_ch(r), srgb_to_lin_ch(g), srgb_to_lin_ch(b), 1.0)


def lin_to_srgb_np(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1.0 / 2.4) - 0.055)


def srgb_to_lin_np(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, np.power((x + 0.055) / 1.055, 2.4))


def srgb_luma_sat_stats(srgb_arr):
    """Return mean/p10/p90 Rec.709 sRGB luminance (%) and mean/p90 HSV saturation (%)."""
    r, g, b = srgb_arr[..., 0], srgb_arr[..., 1], srgb_arr[..., 2]
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    sat = np.where(cmax > 1e-5, (cmax - cmin) / np.maximum(cmax, 1e-5), 0.0)
    return {
        "luma_mean_pct": round(float(luma.mean()) * 100.0, 1),
        "luma_p10_pct": round(float(np.percentile(luma, 10)) * 100.0, 1),
        "luma_p90_pct": round(float(np.percentile(luma, 90)) * 100.0, 1),
        "sat_mean_pct": round(float(sat.mean()) * 100.0, 1),
        "sat_p90_pct": round(float(np.percentile(sat, 90)) * 100.0, 1),
    }


def enforce_srgb_cage(srgb_arr, luma_min, luma_max, sat_max):
    """Softly compress sRGB image luminance & saturation into locked Band 1 cage."""
    arr = np.clip(srgb_arr.copy(), 0.0, 1.0)
    rgb = arr[..., :3]
    luma = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]

    # Clamp saturation gently toward per-pixel luma
    cmax = rgb.max(axis=-1, keepdims=True)
    cmin = rgb.min(axis=-1, keepdims=True)
    sat = np.where(cmax > 1e-5, (cmax - cmin) / np.maximum(cmax, 1e-5), 0.0)
    over_sat = sat > sat_max
    if np.any(over_sat):
        scale = np.where(over_sat, sat_max / np.maximum(sat, 1e-5), 1.0)
        l3 = luma[..., None]
        rgb = l3 + (rgb - l3) * scale

    # Remap luminance range smoothly if outside [luma_min, luma_max]
    luma2 = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    p05, p95 = float(np.percentile(luma2, 3)), float(np.percentile(luma2, 97))
    if p05 < luma_min or p95 > luma_max:
        t = (luma2 - p05) / max(p95 - p05, 1e-4)
        lo_t = max(luma_min, min(p05, luma_min + 0.015))
        hi_t = min(luma_max, max(p95, luma_max - 0.015))
        if hi_t <= lo_t + 0.02:
            lo_t, hi_t = luma_min + 0.01, luma_max - 0.01
        target_l = np.clip(lo_t + np.clip(t, 0.0, 1.0) * (hi_t - lo_t), luma_min, luma_max)
        ratio = target_l / np.maximum(luma2, 1e-4)
        rgb = np.clip(rgb * ratio[..., None], 0.0, 1.0)

    arr[..., :3] = rgb
    arr[..., 3] = 1.0
    return arr


def save_srgb_png(srgb_arr, path):
    """Save HxWx4 sRGB float32 [0..1] array as 8-bit sRGB PNG via Blender Image API.
    Verified in Blender 5.3.1: 8-bit float_buffer=False sRGB Image.pixels stores direct sRGB [0..1]."""
    h, w, _ = srgb_arr.shape
    im = bpy.data.images.new("__SaveTmp", w, h, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "sRGB"
    im.pixels.foreach_set(np.clip(srgb_arr, 0.0, 1.0).astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def save_linear_png(lin_arr, path):
    """Save HxWx4 Non-Color float32 [0..1] array (e.g. OpenGL Normal map) as PNG."""
    h, w, _ = lin_arr.shape
    im = bpy.data.images.new("__SaveLinTmp", w, h, alpha=False, float_buffer=False, is_data=True)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.clip(lin_arr, 0.0, 1.0).astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def downsample_2x_srgb(srgb_2k):
    """Clean linear-space 2x2 area box downsample from 2048 -> 1024."""
    lin = srgb_to_lin_np(srgb_2k[..., :3])
    h, w = lin.shape[0] // 2, lin.shape[1] // 2
    lin_ds = lin.reshape(h, 2, w, 2, 3).mean(axis=(1, 3))
    out = np.ones((h, w, 4), dtype=np.float32)
    out[..., :3] = lin_to_srgb_np(lin_ds)
    return out


def downsample_2x_normal(norm_2k):
    """Downsample OpenGL tangent-space normal 2048 -> 1024 and re-normalize unit vectors."""
    h, w = norm_2k.shape[0] // 2, norm_2k.shape[1] // 2
    n = norm_2k[..., :3] * 2.0 - 1.0
    n_ds = n.reshape(h, 2, w, 2, 3).mean(axis=(1, 3))
    mag = np.linalg.norm(n_ds, axis=-1, keepdims=True)
    n_ds = n_ds / np.maximum(mag, 1e-5)
    out = np.ones((h, w, 4), dtype=np.float32)
    out[..., :3] = np.clip(n_ds * 0.5 + 0.5, 0.0, 1.0)
    return out


# ---------------------------------------------------------------------------
# Blender 5.3.1 Engine Setup & Headless Anisotropic Kuwahara Pass
# ---------------------------------------------------------------------------
def setup_cycles_optix(samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    backend = "CPU"
    for b in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = b
            prefs.refresh_devices()
            gpus = [d for d in prefs.devices if d.type == b]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == b)
                sc.cycles.device = "GPU"
                backend = b
                break
        except Exception:
            continue
    if backend == "CPU":
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    return backend


def apply_kuwahara_53(srgb_2k, wrap_u=True, wrap_v=False, size=5.5, sharpness=0.65,
                      eccentricity=1.2, blend=0.68):
    """Run Blender 5.3.1 native scene.compositor_effects + CompositorNodeKuwahara (Anisotropic)."""
    h, w, _ = srgb_2k.shape
    p = KUWAHARA_PAD
    if wrap_u and wrap_v:
        padded = np.pad(srgb_2k, ((p, p), (p, p), (0, 0)), mode="wrap")
    elif wrap_u:
        padded = np.pad(srgb_2k, ((0, 0), (p, p), (0, 0)), mode="wrap")
        padded = np.pad(padded, ((p, p), (0, 0), (0, 0)), mode="edge")
    else:
        padded = np.pad(srgb_2k, ((p, p), (p, p), (0, 0)), mode="edge")

    ph, pw, _ = padded.shape
    with tempfile.TemporaryDirectory() as td:
        in_fp = os.path.join(td, "kuw_in.png")
        out_fp = os.path.join(td, "kuw_out.png")
        save_srgb_png(padded, in_fp)

        sc = bpy.context.scene
        prev_engine = sc.render.engine
        sc.compositor_effects.clear()
        eff = sc.compositor_effects.new("PainterlyKuwahara")
        cg = bpy.data.node_groups.new("PainterlyKuwaharaTree", "CompositorNodeTree")
        eff.node_group = cg
        cg.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

        n_img = cg.nodes.new("CompositorNodeImage")
        img_in = bpy.data.images.load(in_fp, check_existing=False)
        img_in.colorspace_settings.name = "sRGB"
        n_img.image = img_in

        n_kuw = cg.nodes.new("CompositorNodeKuwahara")
        n_kuw.inputs["Size"].default_value = float(size)
        n_kuw.inputs["Type"].default_value = "Anisotropic"
        n_kuw.inputs["Uniformity"].default_value = 4
        n_kuw.inputs["Sharpness"].default_value = float(sharpness)
        n_kuw.inputs["Eccentricity"].default_value = float(eccentricity)
        n_kuw.inputs["High Precision"].default_value = True

        n_out = cg.nodes.new("NodeGroupOutput")
        cg.links.new(n_img.outputs["Image"], n_kuw.inputs["Image"])
        cg.links.new(n_kuw.outputs["Image"], n_out.inputs["Image"])

        sc.render.engine = "BLENDER_WORKBENCH"
        sc.render.resolution_x = pw
        sc.render.resolution_y = ph
        sc.render.resolution_percentage = 100
        sc.render.use_compositing = True
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.render.image_settings.media_type = "IMAGE"
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = out_fp
        bpy.ops.render.render(write_still=True)

        img_out = bpy.data.images.load(out_fp, check_existing=False)
        img_out.colorspace_settings.name = "sRGB"
        buf = np.empty(pw * ph * 4, dtype=np.float32)
        img_out.pixels.foreach_get(buf)
        kuw_srgb = np.clip(buf.reshape(ph, pw, 4), 0.0, 1.0)
        kuw_srgb[..., 3] = 1.0

        bpy.data.images.remove(img_in)
        bpy.data.images.remove(img_out)
        sc.compositor_effects.clear()
        bpy.data.node_groups.remove(cg)
        sc.render.engine = prev_engine

    cropped = kuw_srgb[p:p + h, p:p + w, :]
    # Blend painterly Kuwahara with crisp raw bevel highlights so edges stay Riot-sharp
    out = np.clip(cropped * blend + srgb_2k * (1.0 - blend), 0.0, 1.0)
    out[..., 3] = 1.0
    return out


# ---------------------------------------------------------------------------
# Procedural Stylized Valorant Cycles Shader Builder (for High-Poly Trim Parts)
# ---------------------------------------------------------------------------
def make_stylized_mat(name, base_hex, alt_hex=None, crevice_hex="#4E567B", edge_hex="#FFE2BE",
                      noise_scale=3.2, vor_scale=2.5, gabor_aniso=0.0, gabor_scale=6.0,
                      bevel_radius=0.022, ao_dist=0.28, edge_strength=0.18,
                      crevice_strength=0.35, seam_dir="H"):
    """Build a Cycles stylized painterly material outputting directly to Emission (for crisp EMIT BC bake)
    while also plugging ShaderNodeBevel into Principled Normal (for clean NORMAL bake)."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Seamless horizontal cylindrical coordinate (period = 4.0m along X!)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])

    # ang = X * (2*pi / 4.0) -> (cos(ang)*0.6366, sin(ang)*0.6366, Y)
    mul_ang = nt.nodes.new("ShaderNodeMath")
    mul_ang.operation = "MULTIPLY"
    mul_ang.inputs[1].default_value = 2.0 * math.pi / 4.0
    nt.links.new(sep.outputs["X"], mul_ang.inputs[0])

    n_cos = nt.nodes.new("ShaderNodeMath"); n_cos.operation = "COSINE"
    n_sin = nt.nodes.new("ShaderNodeMath"); n_sin.operation = "SINE"
    nt.links.new(mul_ang.outputs[0], n_cos.inputs[0])
    nt.links.new(mul_ang.outputs[0], n_sin.inputs[0])

    comb_cyl = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(n_cos.outputs[0], comb_cyl.inputs["X"])
    nt.links.new(n_sin.outputs[0], comb_cyl.inputs["Y"])
    nt.links.new(sep.outputs["Y"], comb_cyl.inputs["Z"])

    # Broad painterly Noise + Smooth F1 Voronoi patches
    n_noise = nt.nodes.new("ShaderNodeTexNoise")
    n_noise.inputs["Scale"].default_value = noise_scale
    n_noise.inputs["Detail"].default_value = 2.5
    n_noise.inputs["Roughness"].default_value = 0.45
    nt.links.new(comb_cyl.outputs["Vector"], n_noise.inputs["Vector"])

    n_vor = nt.nodes.new("ShaderNodeTexVoronoi")
    n_vor.feature = "SMOOTH_F1"
    n_vor.inputs["Scale"].default_value = vor_scale
    n_vor.inputs["Smoothness"].default_value = 0.65
    nt.links.new(comb_cyl.outputs["Vector"], n_vor.inputs["Vector"])

    mix_pat = nt.nodes.new("ShaderNodeMix")
    mix_pat.data_type = "FLOAT"
    mix_pat.inputs["Factor"].default_value = 0.45
    nt.links.new(n_noise.outputs["Fac"], mix_pat.inputs["A"])
    nt.links.new(n_vor.outputs["Distance"], mix_pat.inputs["B"])

    pat_sock = mix_pat.outputs["Result"]

    # Optional Blender 5.x Gabor directional brushwork / trowel / grain streaks
    if gabor_aniso > 0.01:
        n_gab = nt.nodes.new("ShaderNodeTexGabor")
        n_gab.inputs["Scale"].default_value = gabor_scale
        n_gab.inputs["Frequency"].default_value = 2.0
        n_gab.inputs["Anisotropy"].default_value = gabor_aniso
        nt.links.new(comb_cyl.outputs["Vector"], n_gab.inputs["Vector"])
        mix_g = nt.nodes.new("ShaderNodeMix")
        mix_g.data_type = "FLOAT"
        mix_g.inputs["Factor"].default_value = 0.30
        nt.links.new(pat_sock, mix_g.inputs["A"])
        nt.links.new(n_gab.outputs["Value"], mix_g.inputs["B"])
        pat_sock = mix_g.outputs["Result"]

    # Base color tonal wash
    c_base = hex_to_lin(base_hex)
    c_alt = hex_to_lin(alt_hex) if alt_hex else tuple(min(1.0, c * 1.12) for c in c_base[:3]) + (1.0,)
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = c_base
    mix_col.inputs["B"].default_value = c_alt
    nt.links.new(pat_sock, mix_col.inputs["Factor"])

    # Cycles Bevel node -> both tangent normal bake AND edge wear highlight!
    n_bev = nt.nodes.new("ShaderNodeBevel")
    n_bev.samples = 8
    n_bev.inputs["Radius"].default_value = bevel_radius
    nt.links.new(n_bev.outputs["Normal"], bsdf.inputs["Normal"])

    # Edge wear mask = 1 - dot(BevelNormal, TrueNormal)
    v_dot = nt.nodes.new("ShaderNodeVectorMath")
    v_dot.operation = "DOT_PRODUCT"
    nt.links.new(n_bev.outputs["Normal"], v_dot.inputs[0])
    nt.links.new(geo.outputs["True Normal"], v_dot.inputs[1])

    m_edge = nt.nodes.new("ShaderNodeMapRange")
    m_edge.clamp = True
    m_edge.inputs["From Min"].default_value = 0.995
    m_edge.inputs["From Max"].default_value = 0.72
    m_edge.inputs["To Min"].default_value = 0.0
    m_edge.inputs["To Max"].default_value = edge_strength
    nt.links.new(v_dot.outputs["Value"], m_edge.inputs["Value"])

    # Stylized AO crevice darkening tinted cool violet-slate (never black!)
    n_ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    n_ao.samples = 16
    n_ao.only_local = False
    n_ao.inputs["Distance"].default_value = ao_dist

    m_ao = nt.nodes.new("ShaderNodeMapRange")
    m_ao.clamp = True
    m_ao.inputs["From Min"].default_value = 0.30
    m_ao.inputs["From Max"].default_value = 0.92
    m_ao.inputs["To Min"].default_value = crevice_strength
    m_ao.inputs["To Max"].default_value = 0.0
    nt.links.new(n_ao.outputs["AO"], m_ao.inputs["Value"])

    # Apply cool crevice tint
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.inputs["B"].default_value = hex_to_lin(crevice_hex)
    nt.links.new(m_ao.outputs["Result"], mix_ao.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], mix_ao.inputs["A"])

    # Apply warm stylized bevel edge highlight
    mix_edge = nt.nodes.new("ShaderNodeMix")
    mix_edge.data_type = "RGBA"
    mix_edge.inputs["B"].default_value = hex_to_lin(edge_hex)
    nt.links.new(m_edge.outputs["Result"], mix_edge.inputs["Factor"])
    nt.links.new(mix_ao.outputs["Result"], mix_edge.inputs["A"])

    nt.links.new(mix_edge.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Metallic"].default_value = 0.0
    return mat


def make_4d_seamless_tile_mat(name, base_hex, alt_hex, accent_hex, noise_scale=2.2,
                              vor_scale=4.0, gabor_scale=0.0, tile_mode="stucco"):
    """Mathematically 100% U+V seamless 4D-torus procedural stylized tileable shader."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    tau = 2.0 * math.pi
    def trig_pair(sock):
        m = nt.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = tau
        nt.links.new(sock, m.inputs[0])
        c = nt.nodes.new("ShaderNodeMath"); c.operation = "COSINE"; nt.links.new(m.outputs[0], c.inputs[0])
        s = nt.nodes.new("ShaderNodeMath"); s.operation = "SINE"; nt.links.new(m.outputs[0], s.inputs[0])
        return c.outputs[0], s.outputs[0]

    cu, su = trig_pair(sep.outputs["X"])
    cv, sv = trig_pair(sep.outputs["Y"])

    vec3 = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(cu, vec3.inputs["X"])
    nt.links.new(su, vec3.inputs["Y"])
    nt.links.new(cv, vec3.inputs["Z"])

    # Broad painterly 4D Noise
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.noise_dimensions = "4D"
    n1.inputs["Scale"].default_value = noise_scale
    n1.inputs["Detail"].default_value = 2.5
    n1.inputs["Roughness"].default_value = 0.45
    nt.links.new(vec3.outputs["Vector"], n1.inputs["Vector"])
    nt.links.new(sv, n1.inputs["W"])

    # Secondary broad Voronoi 4D
    v1 = nt.nodes.new("ShaderNodeTexVoronoi")
    v1.voronoi_dimensions = "4D"
    v1.feature = "SMOOTH_F1"
    v1.inputs["Scale"].default_value = vor_scale
    v1.inputs["Smoothness"].default_value = 0.55
    nt.links.new(vec3.outputs["Vector"], v1.inputs["Vector"])
    nt.links.new(sv, v1.inputs["W"])

    c_base = hex_to_lin(base_hex)
    c_alt = hex_to_lin(alt_hex)
    c_acc = hex_to_lin(accent_hex)

    mix1 = nt.nodes.new("ShaderNodeMix"); mix1.data_type = "RGBA"
    mix1.inputs["A"].default_value = c_base
    mix1.inputs["B"].default_value = c_alt
    nt.links.new(n1.outputs["Fac"], mix1.inputs["Factor"])

    if tile_mode == "cobble_asphalt":
        # Stylized oversized running-bond cobble / cracked Manila paver grid + soft painterly wash
        # Seamless grid via modulo 8x12 blocks with brick offset
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.offset = 0.5
        brick.offset_frequency = 2
        brick.inputs["Scale"].default_value = 4.0
        brick.inputs["Mortar Size"].default_value = 0.025
        brick.inputs["Mortar Smooth"].default_value = 0.35
        brick.inputs["Brick Width"].default_value = 0.5
        brick.inputs["Row Height"].default_value = 0.25
        brick.inputs["Color1"].default_value = c_base
        brick.inputs["Color2"].default_value = c_alt
        brick.inputs["Mortar"].default_value = c_acc
        # Subtle 4D warp so mortar lines feel hand-painted, not ruler-straight
        warp = nt.nodes.new("ShaderNodeMix"); warp.data_type = "VECTOR"
        warp.inputs["Factor"].default_value = 0.015
        nt.links.new(tc.outputs["UV"], warp.inputs["A"])
        nt.links.new(n1.outputs["Color"], warp.inputs["B"])
        nt.links.new(warp.outputs["Result"], brick.inputs["Vector"])

        mix_final = nt.nodes.new("ShaderNodeMix"); mix_final.data_type = "RGBA"
        mix_final.inputs["Factor"].default_value = 0.35
        nt.links.new(brick.outputs["Color"], mix_final.inputs["A"])
        nt.links.new(mix1.outputs["Result"], mix_final.inputs["B"])
        nt.links.new(mix_final.outputs["Result"], em.inputs["Color"])

    elif tile_mode == "concrete":
        # Broad poured formwork concrete panels (2x2 panels per tile) + subtle seam + tie-rod dots
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.offset = 0.0
        brick.inputs["Scale"].default_value = 2.0
        brick.inputs["Mortar Size"].default_value = 0.012
        brick.inputs["Mortar Smooth"].default_value = 0.25
        brick.inputs["Brick Width"].default_value = 1.0
        brick.inputs["Row Height"].default_value = 0.5
        brick.inputs["Color1"].default_value = c_base
        brick.inputs["Color2"].default_value = c_alt
        brick.inputs["Mortar"].default_value = c_acc
        nt.links.new(tc.outputs["UV"], brick.inputs["Vector"])

        mix_final = nt.nodes.new("ShaderNodeMix"); mix_final.data_type = "RGBA"
        mix_final.inputs["Factor"].default_value = 0.45
        nt.links.new(brick.outputs["Color"], mix_final.inputs["A"])
        nt.links.new(mix1.outputs["Result"], mix_final.inputs["B"])
        nt.links.new(mix_final.outputs["Result"], em.inputs["Color"])

    elif tile_mode == "roof_gi":
        # Corrugated GI tin roof ribs (16 crisp vertical ribs per tile + horizontal sheet lap + soft rust)
        m_rib = nt.nodes.new("ShaderNodeMath"); m_rib.operation = "MULTIPLY"
        m_rib.inputs[1].default_value = 16.0 * tau
        nt.links.new(sep.outputs["X"], m_rib.inputs[0])
        s_rib = nt.nodes.new("ShaderNodeMath"); s_rib.operation = "SINE"
        nt.links.new(m_rib.outputs[0], s_rib.inputs[0])
        mr_rib = nt.nodes.new("ShaderNodeMapRange")
        mr_rib.inputs["From Min"].default_value = -1.0
        mr_rib.inputs["From Max"].default_value = 1.0
        mr_rib.inputs["To Min"].default_value = 0.0
        mr_rib.inputs["To Max"].default_value = 1.0
        nt.links.new(s_rib.outputs[0], mr_rib.inputs["Value"])

        mix_rib = nt.nodes.new("ShaderNodeMix"); mix_rib.data_type = "RGBA"
        mix_rib.inputs["A"].default_value = c_acc
        mix_rib.inputs["B"].default_value = c_alt
        nt.links.new(mr_rib.outputs["Result"], mix_rib.inputs["Factor"])

        # Subtle warm Manila oxidation patches driven by 4D Voronoi
        mr_rust = nt.nodes.new("ShaderNodeMapRange"); mr_rust.clamp = True
        mr_rust.inputs["From Min"].default_value = 0.52
        mr_rust.inputs["From Max"].default_value = 0.80
        mr_rust.inputs["To Min"].default_value = 0.0
        mr_rust.inputs["To Max"].default_value = 0.25
        nt.links.new(v1.outputs["Distance"], mr_rust.inputs["Value"])

        mix_rust = nt.nodes.new("ShaderNodeMix"); mix_rust.data_type = "RGBA"
        mix_rust.inputs["B"].default_value = hex_to_lin("#86685C")
        nt.links.new(mr_rust.outputs["Result"], mix_rust.inputs["Factor"])
        nt.links.new(mix_rib.outputs["Result"], mix_rust.inputs["A"])
        nt.links.new(mix_rust.outputs["Result"], em.inputs["Color"])

    else:  # stucco — broad soft Valorant Ascent hand-painted lime plaster (no polka dots!)
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.noise_dimensions = "4D"
        n2.inputs["Scale"].default_value = 5.2
        n2.inputs["Detail"].default_value = 2.0
        n2.inputs["Roughness"].default_value = 0.55
        nt.links.new(vec3.outputs["Vector"], n2.inputs["Vector"])
        nt.links.new(sv, n2.inputs["W"])

        mix_v = nt.nodes.new("ShaderNodeMix"); mix_v.data_type = "RGBA"
        mix_v.inputs["B"].default_value = c_acc
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
        mr.inputs["From Min"].default_value = 0.35
        mr.inputs["From Max"].default_value = 0.72
        mr.inputs["To Min"].default_value = 0.0
        mr.inputs["To Max"].default_value = 0.28
        nt.links.new(n2.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], mix_v.inputs["Factor"])
        nt.links.new(mix1.outputs["Result"], mix_v.inputs["A"])
        nt.links.new(mix_v.outputs["Result"], em.inputs["Color"])

    return mat


# ---------------------------------------------------------------------------
# 3D High-Poly Geometry Builders for Master Trim Sheets (4.0m x 4.0m space)
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    world = bpy.data.worlds.new("BakeWorld")
    bpy.context.scene.world = world


def add_box(bm, x0, x1, y0, y1, z0, z1, mat_idx=0):
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    sx, sy, sz = max(x1 - x0, 1e-4), max(y1 - y0, 1e-4), max(z1 - z0, 1e-4)
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = set(ret["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx


def add_cylinder_x(bm, x0, x1, cy, cz, radius, segs=12, mat_idx=0):
    """Horizontal cylinder along X axis (e.g. conduits, railings)."""
    length = max(x1 - x0, 1e-4)
    mat = (Matrix.Translation(((x0 + x1) * 0.5, cy, cz))
           @ Euler((0.0, math.pi * 0.5, 0.0)).to_matrix().to_4x4())
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                                radius1=radius, radius2=radius, depth=length, matrix=mat)
    verts = set(ret["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
            f.smooth = True


def add_cylinder_y(bm, cx, y0, y1, cz, radius, segs=12, mat_idx=0):
    """Cylinder along Y axis (e.g. terracotta barrel roof tiles, balusters)."""
    length = max(y1 - y0, 1e-4)
    mat = (Matrix.Translation((cx, (y0 + y1) * 0.5, cz))
           @ Euler((math.pi * 0.5, 0.0, 0.0)).to_matrix().to_4x4())
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                                radius1=radius, radius2=radius, depth=length, matrix=mat)
    verts = set(ret["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx
            f.smooth = True


def create_bake_plane(name="BakePlane", size=4.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    v0 = bm.verts.new((0.0, 0.0, 0.0))
    v1 = bm.verts.new((size, 0.0, 0.0))
    v2 = bm.verts.new((size, size, 0.0))
    v3 = bm.verts.new((0.0, size, 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new(f"M_{name}")
    ob.data.materials.append(mat)
    return ob


def finalize_high_poly(name, bm, mats, seamless_x=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if seamless_x:
        # Clone at X=-4m and X=+4m so AO and Bevel rays tile 100% seamlessly at U=0 / U=1!
        for dx, tag in ((-4.0, "L"), (4.0, "R")):
            c = bpy.data.objects.new(f"{name}_{tag}", me)
            c.location = (dx, 0.0, 0.0)
            bpy.context.scene.collection.objects.link(c)
            yield c
    yield ob


def bake_high_to_low(low_ob, high_obs, bake_normal=True, samples_bc=SAMPLES_BC, samples_n=SAMPLES_N):
    """Bake BaseColor (via Emission override) and optionally OpenGL Y+ Normal on Cycles OptiX."""
    sc = bpy.context.scene
    bake = sc.render.bake
    bake.use_selected_to_active = True
    bake.cage_extrusion = 0.28
    bake.max_ray_distance = 0.60
    bake.use_cage = False
    bake.margin = 16
    bake.margin_type = "EXTEND"
    bake.normal_space = "TANGENT"
    bake.normal_r, bake.normal_g, bake.normal_b = "POS_X", "POS_Y", "POS_Z"
    bake.target = "IMAGE_TEXTURES"
    bake.use_clear = True

    def _run_pass(img, btype, samples):
        sc.cycles.samples = samples
        nt = low_ob.data.materials[0].node_tree
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = img
        for n in nt.nodes:
            n.select = False
        ti.select = True
        nt.nodes.active = ti
        bpy.ops.object.select_all(action="DESELECT")
        for h in high_obs:
            h.select_set(True)
        low_ob.select_set(True)
        bpy.context.view_layer.objects.active = low_ob
        r = bpy.ops.object.bake(type=btype)
        nt.nodes.remove(ti)
        if r != {"FINISHED"}:
            raise RuntimeError(f"Bake failed: {btype}")

    # 1. Override high-poly materials BSDF BaseColor -> Emission for pure unlit albedo bake
    src_mats = list({s.material for h in high_obs for s in h.material_slots if s.material})
    undo = []
    for m in src_mats:
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        prev = out.inputs["Surface"].links[0].from_socket
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        bc_in = bsdf.inputs["Base Color"]
        if bc_in.is_linked:
            nt.links.new(bc_in.links[0].from_socket, em.inputs["Color"])
        else:
            em.inputs["Color"].default_value = bc_in.default_value
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        undo.append((nt, em, out, prev))

    img_bc = bpy.data.images.new("__BakeBC", BAKE_RES, BAKE_RES, alpha=False)
    img_bc.colorspace_settings.name = "sRGB"
    _run_pass(img_bc, "EMIT", samples_bc)

    buf = np.empty(BAKE_RES * BAKE_RES * 4, dtype=np.float32)
    img_bc.pixels.foreach_get(buf)
    bc_srgb = np.clip(buf.reshape(BAKE_RES, BAKE_RES, 4), 0.0, 1.0)
    bc_srgb[..., 3] = 1.0
    bpy.data.images.remove(img_bc)

    # Restore Principled surface for Normal bake
    for nt, em, out, prev in undo:
        nt.nodes.remove(em)
        nt.links.new(prev, out.inputs["Surface"])

    norm_lin = None
    if bake_normal:
        img_n = bpy.data.images.new("__BakeN", BAKE_RES, BAKE_RES, alpha=False, is_data=True)
        img_n.colorspace_settings.name = "Non-Color"
        img_n.generated_color = (0.5, 0.5, 1.0, 1.0)
        _run_pass(img_n, "NORMAL", samples_n)
        nbuf = np.empty(BAKE_RES * BAKE_RES * 4, dtype=np.float32)
        img_n.pixels.foreach_get(nbuf)
        norm_lin = nbuf.reshape(BAKE_RES, BAKE_RES, 4)
        bpy.data.images.remove(img_n)

    return bc_srgb, norm_lin


# ---------------------------------------------------------------------------
# Sheet 1 & 2: T_Trim_1896_Colonial (BC + N)
# ---------------------------------------------------------------------------
def build_and_bake_trim_1896():
    clear_scene()
    backend = setup_cycles_optix(SAMPLES_BC)
    low = create_bake_plane("BakePlane_1896")

    mats = [
        make_stylized_mat("M_Stone1896", "#837873", "#948880", "#4F5476", "#C8B8A4", noise_scale=3.0, vor_scale=3.5, gabor_aniso=0.35, bevel_radius=0.020),
        make_stylized_mat("M_Stucco1896", "#9E9082", "#AA9C8C", "#5B6080", "#C5B49E", noise_scale=2.2, vor_scale=2.0, gabor_aniso=0.75, gabor_scale=5.0, bevel_radius=0.015, edge_strength=0.10, crevice_strength=0.22),
        make_stylized_mat("M_Cornice1896", "#968779", "#A69686", "#525878", "#D0C0AC", noise_scale=2.8, bevel_radius=0.018),
        make_stylized_mat("M_Narra1896", "#5E4232", "#6E4F3D", "#3B364C", "#8A6850", noise_scale=4.5, gabor_aniso=0.88, gabor_scale=10.0, bevel_radius=0.012, edge_strength=0.22),
        make_stylized_mat("M_CapizPane", "#B3A48D", "#C4B193", "#6B677E", "#D4C5AA", noise_scale=5.0, vor_scale=6.0, bevel_radius=0.008, edge_strength=0.08, crevice_strength=0.18),
        make_stylized_mat("M_Terracotta1896", "#8E5E4D", "#9E6A54", "#4D4A68", "#BC856B", noise_scale=3.4, bevel_radius=0.016, edge_strength=0.16),
        make_stylized_mat("M_IronBrass", "#4E5362", "#5D6373", "#363A50", "#868CA0", noise_scale=4.0, bevel_radius=0.010, edge_strength=0.20),
        make_stylized_mat("M_BrassAccent", "#A4844C", "#B89658", "#584E4E", "#D6B77A", noise_scale=4.0, bevel_radius=0.010, edge_strength=0.22),
    ]

    bm = bmesh.new()
    # Backing slab
    add_box(bm, 0.0, 4.0, 0.0, 4.0, -0.02, 0.01, mat_idx=1)

    # Band 1 (V 0.00-0.16 -> Y 0.00-0.64): Piedra china running-bond foundation blocks
    rows = [(0.01, 0.21, 5, 0.0), (0.22, 0.42, 4, 0.5), (0.43, 0.62, 5, 0.2)]
    for y0, y1, count, shift in rows:
        w = 4.0 / count
        for i in range(count):
            x0 = (i * w + shift) % 4.0
            x1 = x0 + w - 0.025
            z_var = 0.055 + 0.014 * math.sin(i * 2.1 + y0 * 7.0)
            if x1 <= 4.0:
                add_box(bm, x0, x1, y0, y1, 0.0, z_var, mat_idx=0)
            else:
                add_box(bm, x0, 4.0, y0, y1, 0.0, z_var, mat_idx=0)
                add_box(bm, 0.0, x1 - 4.0, y0, y1, 0.0, z_var, mat_idx=0)

    # Band 2 (V 0.16-0.38 -> Y 0.64-1.52): Broad painterly lime-stucco plaster (quiet Band 1!)
    add_box(bm, 0.0, 4.0, 0.64, 1.52, 0.0, 0.04, mat_idx=1)
    # Very gentle subtle broad plaster joint lines
    for x in (0.02, 2.02):
        add_box(bm, x, x + 0.012, 0.65, 1.51, 0.0, 0.032, mat_idx=0)

    # Band 3 (V 0.38-0.46 -> Y 1.52-1.84): Stepped colonial stone cornice & frieze molding
    add_box(bm, 0.0, 4.0, 1.52, 1.84, 0.0, 0.045, mat_idx=2)
    add_box(bm, 0.0, 4.0, 1.55, 1.62, 0.04, 0.085, mat_idx=2)
    add_box(bm, 0.0, 4.0, 1.65, 1.75, 0.04, 0.115, mat_idx=2)
    add_box(bm, 0.0, 4.0, 1.77, 1.83, 0.04, 0.075, mat_idx=2)
    for i in range(16):  # dentil blocks
        add_box(bm, i * 0.25 + 0.04, i * 0.25 + 0.17, 1.63, 1.74, 0.08, 0.135, mat_idx=2)

    # Band 4 (V 0.46-0.58 -> Y 1.84-2.32): Aged narra hardwood beam + carved brackets
    add_box(bm, 0.0, 4.0, 1.84, 2.32, 0.0, 0.05, mat_idx=3)
    add_box(bm, 0.0, 4.0, 1.87, 2.04, 0.045, 0.10, mat_idx=3)
    add_box(bm, 0.0, 4.0, 2.12, 2.29, 0.045, 0.10, mat_idx=3)
    for i in range(8):
        bx = i * 0.5 + 0.18
        add_box(bm, bx, bx + 0.14, 1.85, 2.31, 0.07, 0.14, mat_idx=3)

    # Band 5 (V 0.58-0.74 -> Y 2.32-2.96): Capiz shell lattice window panel + ventanilla balusters
    add_box(bm, 0.0, 4.0, 2.32, 2.96, 0.0, 0.035, mat_idx=4)
    # Outer horizontal rails
    add_box(bm, 0.0, 4.0, 2.32, 2.39, 0.03, 0.095, mat_idx=3)
    add_box(bm, 0.0, 4.0, 2.89, 2.96, 0.03, 0.095, mat_idx=3)
    add_box(bm, 0.0, 4.0, 2.52, 2.57, 0.03, 0.085, mat_idx=3)  # transom bar
    # Capiz square lattice grid (upper section Y 2.57-2.89)
    for i in range(20):
        add_box(bm, i * 0.20, i * 0.20 + 0.022, 2.56, 2.90, 0.03, 0.072, mat_idx=3)
    for y in (2.66, 2.77):
        add_box(bm, 0.0, 4.0, y, y + 0.022, 0.03, 0.072, mat_idx=3)
    # Ventanilla turned balusters (lower section Y 2.39-2.52)
    for i in range(24):
        add_cylinder_y(bm, i * (4.0 / 24.0) + 0.08, 2.38, 2.53, 0.055, 0.022, segs=8, mat_idx=3)

    # Band 6 (V 0.74-0.86 -> Y 2.96-3.44): Stylized Teja terracotta barrel roof tiles
    add_box(bm, 0.0, 4.0, 2.96, 3.44, 0.0, 0.03, mat_idx=5)
    n_tiles = 16
    tw = 4.0 / n_tiles
    for i in range(n_tiles):
        cx = i * tw + tw * 0.5
        add_cylinder_y(bm, cx, 2.97, 3.21, 0.04, tw * 0.40, segs=10, mat_idx=5)
        add_cylinder_y(bm, cx, 3.20, 3.43, 0.055, tw * 0.40, segs=10, mat_idx=5)

    # Band 7 (V 0.86-0.94 -> Y 3.44-3.76): Wrought-iron balcony grille & brass Tranvia trim
    add_box(bm, 0.0, 4.0, 3.44, 3.76, 0.0, 0.025, mat_idx=6)
    add_cylinder_x(bm, 0.0, 4.0, 3.47, 0.06, 0.022, segs=8, mat_idx=6)
    add_cylinder_x(bm, 0.0, 4.0, 3.73, 0.06, 0.022, segs=8, mat_idx=7)
    for i in range(20):
        add_cylinder_y(bm, i * 0.20 + 0.10, 3.46, 3.74, 0.055, 0.015, segs=8, mat_idx=6)
        add_box(bm, i * 0.20 + 0.06, i * 0.20 + 0.14, 3.57, 3.63, 0.05, 0.085, mat_idx=7)

    # Band 8 (V 0.94-1.00 -> Y 3.76-4.00): Universal 45-deg bevel highlight strip
    add_box(bm, 0.0, 4.0, 3.76, 4.00, 0.0, 0.04, mat_idx=2)
    add_box(bm, 0.0, 4.0, 3.81, 3.95, 0.04, 0.11, mat_idx=2)

    highs = list(finalize_high_poly("High_Trim1896", bm, mats, seamless_x=True))
    bc_2k, n_2k = bake_high_to_low(low, highs, bake_normal=True)
    bc_kuw = apply_kuwahara_53(bc_2k, wrap_u=True, wrap_v=False, size=5.5, blend=0.65)
    bc_1k = downsample_2x_srgb(bc_kuw)
    n_1k = downsample_2x_normal(n_2k)

    # Check Band 2 stucco eye-level luma (rows 16%-38%)
    b2 = bc_1k[int(0.17 * FINAL_RES):int(0.37 * FINAL_RES), :, :]
    stats_b2 = srgb_luma_sat_stats(b2)

    p_bc = os.path.join(OUT_DIR, "T_Trim_1896_Colonial_BC.png")
    p_n = os.path.join(OUT_DIR, "T_Trim_1896_Colonial_N.png")
    save_srgb_png(bc_1k, p_bc)
    save_linear_png(n_1k, p_n)
    return {"backend": backend, "bc": p_bc, "n": p_n, "band2_stucco_stats": stats_b2}


# ---------------------------------------------------------------------------
# Sheet 3 & 4: T_Trim_2026_Manila (BC + N)
# ---------------------------------------------------------------------------
def build_and_bake_trim_2026():
    clear_scene()
    backend = setup_cycles_optix(SAMPLES_BC)
    low = create_bake_plane("BakePlane_2026")

    mats = [
        make_stylized_mat("M_CurbConc", "#888A94", "#9597A1", "#4C5272", "#C4C6D0", noise_scale=3.2, bevel_radius=0.018),
        make_stylized_mat("M_CurbYellow", "#BF9B3E", "#CEAA48", "#5A555C", "#E2C672", noise_scale=3.8, bevel_radius=0.015),
        make_stylized_mat("M_CurbDark", "#474A58", "#545868", "#35394E", "#757A8C", noise_scale=3.8, bevel_radius=0.015),
        make_stylized_mat("M_LRTConcrete", "#8C8E98", "#989AA4", "#505678", "#C4C7D2", noise_scale=2.2, vor_scale=2.0, gabor_aniso=0.55, gabor_scale=4.5, bevel_radius=0.016, edge_strength=0.14),
        make_stylized_mat("M_RolapSteel", "#7D8490", "#8C93A0", "#4A516E", "#BCC4D2", noise_scale=4.0, gabor_aniso=0.82, gabor_scale=12.0, bevel_radius=0.010),
        make_stylized_mat("M_GITin", "#78828E", "#88919D", "#4D5570", "#B4BECA", noise_scale=3.5, vor_scale=3.5, bevel_radius=0.012),
        make_stylized_mat("M_LRTBlue", "#34508A", "#3F5E9C", "#29355A", "#6886C0", noise_scale=3.0, bevel_radius=0.014),
        make_stylized_mat("M_LRTYellow", "#D4B03C", "#E2BE48", "#685E4E", "#F0D676", noise_scale=3.0, bevel_radius=0.014),
        make_stylized_mat("M_BridgeSteel", "#5E6F82", "#6D7F94", "#3E4864", "#98ACC2", noise_scale=3.5, bevel_radius=0.014, edge_strength=0.20),
    ]

    bm = bmesh.new()
    add_box(bm, 0.0, 4.0, 0.0, 4.0, -0.02, 0.01, mat_idx=3)

    # Band 1 (V 0.00-0.18 -> Y 0.00-0.72): Concrete curb + Manila yellow/dark safety curb ticks
    for i in range(8):
        x0, x1 = i * 0.50, (i + 1) * 0.50 - 0.018
        add_box(bm, x0, x1, 0.01, 0.42, 0.0, 0.075, mat_idx=0)
        add_box(bm, x0, x1, 0.44, 0.70, 0.0, 0.095, mat_idx=1 if i % 2 == 0 else 2)

    # Band 2 (V 0.18-0.42 -> Y 0.72-1.68): Broad poured LRT-1 formwork concrete + tie-rod dimples
    for i in range(2):
        add_box(bm, i * 2.0 + 0.01, (i + 1) * 2.0 - 0.01, 0.73, 1.19, 0.0, 0.055, mat_idx=3)
        add_box(bm, i * 2.0 + 0.01, (i + 1) * 2.0 - 0.01, 1.21, 1.67, 0.0, 0.055, mat_idx=3)
    # Recessed dark tie-rod accents
    for ix in (0.5, 1.5, 2.5, 3.5):
        for iy in (0.96, 1.44):
            add_box(bm, ix - 0.03, ix + 0.03, iy - 0.03, iy + 0.03, 0.04, 0.075, mat_idx=2)

    # Band 3 (V 0.42-0.56 -> Y 1.68-2.24): Roll-up rolap galvanized steel shutter slats
    n_slats = 7
    sh = (2.22 - 1.70) / n_slats
    for i in range(n_slats):
        y0 = 1.70 + i * sh
        add_box(bm, 0.0, 4.0, y0 + 0.006, y0 + sh - 0.006, 0.0, 0.068, mat_idx=4)
    # Lock bar & handle plate
    add_box(bm, 1.70, 2.30, 1.72, 1.82, 0.06, 0.10, mat_idx=8)

    # Band 4 (V 0.56-0.70 -> Y 2.24-2.80): Corrugated GI tin roof sheets
    add_box(bm, 0.0, 4.0, 2.24, 2.80, 0.0, 0.025, mat_idx=5)
    for i in range(24):
        cx = i * (4.0 / 24.0) + (2.0 / 24.0)
        add_cylinder_y(bm, cx, 2.25, 2.79, 0.035, 0.045, segs=8, mat_idx=5)

    # Band 5 (V 0.70-0.82 -> Y 2.80-3.28): LRT-1 Royal Blue + Safety Yellow fascia & underpass tiles
    add_box(bm, 0.0, 4.0, 2.80, 2.98, 0.0, 0.06, mat_idx=6)
    add_box(bm, 0.0, 4.0, 2.99, 3.11, 0.0, 0.085, mat_idx=7)
    for i in range(16):
        add_box(bm, i * 0.25 + 0.008, (i + 1) * 0.25 - 0.008, 3.12, 3.27, 0.0, 0.055, mat_idx=3)

    # Band 6 (V 0.82-0.92 -> Y 3.28-3.68): Steel footbridge I-beam truss + rivets
    add_box(bm, 0.0, 4.0, 3.28, 3.68, 0.0, 0.04, mat_idx=8)
    add_box(bm, 0.0, 4.0, 3.29, 3.37, 0.04, 0.105, mat_idx=8)
    add_box(bm, 0.0, 4.0, 3.59, 3.67, 0.04, 0.105, mat_idx=8)
    for i in range(8):
        gx = i * 0.50 + 0.22
        add_box(bm, gx, gx + 0.06, 3.36, 3.60, 0.04, 0.095, mat_idx=8)
        for ry in (3.33, 3.63):
            add_box(bm, gx - 0.05, gx - 0.01, ry - 0.015, ry + 0.015, 0.095, 0.125, mat_idx=4)
            add_box(bm, gx + 0.07, gx + 0.11, ry - 0.015, ry + 0.015, 0.095, 0.125, mat_idx=4)

    # Band 7 (V 0.92-1.00 -> Y 3.68-4.00): Concrete chamfer cap & conduit trim
    add_box(bm, 0.0, 4.0, 3.68, 3.84, 0.0, 0.09, mat_idx=3)
    add_cylinder_x(bm, 0.0, 4.0, 3.92, 0.055, 0.032, segs=10, mat_idx=4)

    highs = list(finalize_high_poly("High_Trim2026", bm, mats, seamless_x=True))
    bc_2k, n_2k = bake_high_to_low(low, highs, bake_normal=True)
    bc_kuw = apply_kuwahara_53(bc_2k, wrap_u=True, wrap_v=False, size=5.5, blend=0.65)
    bc_1k = downsample_2x_srgb(bc_kuw)
    n_1k = downsample_2x_normal(n_2k)

    b2 = bc_1k[int(0.19 * FINAL_RES):int(0.41 * FINAL_RES), :, :]
    stats_b2 = srgb_luma_sat_stats(b2)

    p_bc = os.path.join(OUT_DIR, "T_Trim_2026_Manila_BC.png")
    p_n = os.path.join(OUT_DIR, "T_Trim_2026_Manila_N.png")
    save_srgb_png(bc_1k, p_bc)
    save_linear_png(n_1k, p_n)
    return {"backend": backend, "bc": p_bc, "n": p_n, "band2_concrete_stats": stats_b2}


# ---------------------------------------------------------------------------
# Sheet 5: T_Trim_StreetProps_BC (Barriers, Crates, Tranvia, Jeepney, Tires, Glass, Tarps)
# ---------------------------------------------------------------------------
def build_and_bake_trim_props():
    clear_scene()
    backend = setup_cycles_optix(SAMPLES_BC)
    low = create_bake_plane("BakePlane_Props")

    mats = [
        make_stylized_mat("M_Barrier", "#8A8C96", "#9698A2", "#4E5474", "#C2C4D0", noise_scale=3.0, bevel_radius=0.018),
        make_stylized_mat("M_HazardYel", "#C29C3D", "#D1AB4A", "#5B545A", "#E6CA74", noise_scale=3.5, bevel_radius=0.012),
        make_stylized_mat("M_HazardBlk", "#464957", "#535666", "#35384C", "#74788A", noise_scale=3.5, bevel_radius=0.012),
        make_stylized_mat("M_CrateWood", "#8C735B", "#9B8066", "#544C5C", "#BC9F82", noise_scale=4.0, gabor_aniso=0.85, gabor_scale=10.0, bevel_radius=0.014),
        make_stylized_mat("M_TranviaTeak", "#8B6649", "#9B7454", "#4D4254", "#BA916E", noise_scale=3.8, gabor_aniso=0.80, gabor_scale=9.0, bevel_radius=0.012),
        make_stylized_mat("M_TranviaCream", "#A5947E", "#B2A18B", "#5E5D76", "#CEBEA7", noise_scale=2.6, bevel_radius=0.012),
        make_stylized_mat("M_TranviaMaroon", "#7A4842", "#8A534C", "#463952", "#A86E66", noise_scale=3.2, bevel_radius=0.012),
        make_stylized_mat("M_JeepSteel", "#8D95A2", "#9DA5B2", "#505978", "#C8D0DE", noise_scale=3.0, gabor_aniso=0.70, gabor_scale=8.0, bevel_radius=0.012, edge_strength=0.22),
        make_stylized_mat("M_JeepBlue", "#426196", "#4F70A8", "#323F66", "#7494CC", noise_scale=3.0, bevel_radius=0.010),
        make_stylized_mat("M_JeepGold", "#C9983E", "#D8A84C", "#5E5456", "#EBCA78", noise_scale=3.0, bevel_radius=0.010),
        make_stylized_mat("M_TireRubber", "#424654", "#4F5363", "#32364A", "#6F7486", noise_scale=4.0, bevel_radius=0.012),
        make_stylized_mat("M_DuskGlass", "#5C6F8C", "#7888A4", "#3E4A6B", "#B5C2D8", noise_scale=2.0, bevel_radius=0.010, edge_strength=0.24),
        make_stylized_mat("M_TarpCanvas", "#8C7768", "#9B8575", "#54526A", "#BDA898", noise_scale=3.0, vor_scale=3.0, bevel_radius=0.014),
    ]

    bm = bmesh.new()
    add_box(bm, 0.0, 4.0, 0.0, 4.0, -0.02, 0.01, mat_idx=0)

    # Band 1 (V 0.00-0.18 -> Y 0.00-0.72): Concrete waist barrier + hazard stripes
    add_box(bm, 0.0, 4.0, 0.01, 0.46, 0.0, 0.075, mat_idx=0)
    for i in range(8):
        add_box(bm, i * 0.50 + 0.01, (i + 1) * 0.50 - 0.01, 0.48, 0.70, 0.0, 0.085, mat_idx=1 if i % 2 == 0 else 2)

    # Band 2 (V 0.18-0.36 -> Y 0.72-1.44): Printing-press wooden crate slats + corner straps
    for i in range(5):
        y0 = 0.74 + i * 0.136
        add_box(bm, 0.0, 4.0, y0, y0 + 0.122, 0.0, 0.068, mat_idx=3)
    for bx in (0.04, 1.96, 3.88):
        add_box(bm, bx, bx + 0.08, 0.73, 1.43, 0.055, 0.092, mat_idx=2)

    # Band 3 (V 0.36-0.54 -> Y 1.44-2.16): 1896 Tranvia Coach Paneling (maroon skirt + teak + cream upper)
    add_box(bm, 0.0, 4.0, 1.44, 1.66, 0.0, 0.065, mat_idx=6)  # lower maroon skirt
    add_box(bm, 0.0, 4.0, 1.66, 1.92, 0.0, 0.075, mat_idx=4)  # teak wood ribs
    for i in range(16):
        add_box(bm, i * 0.25 + 0.02, (i + 1) * 0.25 - 0.02, 1.68, 1.90, 0.07, 0.095, mat_idx=4)
    add_box(bm, 0.0, 4.0, 1.92, 2.15, 0.0, 0.068, mat_idx=5)  # cream upper trim
    add_cylinder_x(bm, 0.0, 4.0, 1.92, 0.085, 0.018, segs=8, mat_idx=9)  # brass belt rail

    # Band 4 (V 0.54-0.72 -> Y 2.16-2.88): 2026 Jeepney Brushed Stainless + Royal Blue / Gold Manila Stripes
    add_box(bm, 0.0, 4.0, 2.16, 2.88, 0.0, 0.065, mat_idx=7)
    add_box(bm, 0.0, 4.0, 2.34, 2.52, 0.06, 0.082, mat_idx=8)  # royal blue stripe
    add_box(bm, 0.0, 4.0, 2.53, 2.63, 0.06, 0.088, mat_idx=9)  # gold accent stripe
    add_box(bm, 0.0, 4.0, 2.64, 2.72, 0.06, 0.082, mat_idx=6)  # terracotta-red pin stripe
    for i in range(8):  # side panel ribs
        add_box(bm, i * 0.50 + 0.03, i * 0.50 + 0.07, 2.18, 2.86, 0.065, 0.095, mat_idx=7)

    # Band 5 (V 0.72-0.86 -> Y 2.88-3.44): Tire rubber + dark mechanical chassis + dusk-tinted vehicle glass
    add_box(bm, 0.0, 2.0, 2.89, 3.43, 0.0, 0.075, mat_idx=10)
    for i in range(10):
        add_box(bm, i * 0.20 + 0.03, i * 0.20 + 0.14, 2.91, 3.41, 0.065, 0.095, mat_idx=10)
    add_box(bm, 2.0, 4.0, 2.89, 3.43, 0.0, 0.065, mat_idx=11)  # dusk windshield/window glass

    # Band 6 (V 0.86-1.00 -> Y 3.44-4.00): Market tarpaulin / canvas & scaffold metal trim
    add_box(bm, 0.0, 4.0, 3.45, 3.78, 0.0, 0.055, mat_idx=12)
    add_cylinder_x(bm, 0.0, 4.0, 3.88, 0.065, 0.04, segs=10, mat_idx=7)

    highs = list(finalize_high_poly("High_TrimProps", bm, mats, seamless_x=True))
    bc_2k, _ = bake_high_to_low(low, highs, bake_normal=False)
    bc_kuw = apply_kuwahara_53(bc_2k, wrap_u=True, wrap_v=False, size=5.0, blend=0.65)
    bc_1k = downsample_2x_srgb(bc_kuw)
    p_bc = os.path.join(OUT_DIR, "T_Trim_StreetProps_BC.png")
    save_srgb_png(bc_1k, p_bc)
    return {"backend": backend, "bc": p_bc, "overall_stats": srgb_luma_sat_stats(bc_1k)}


# ---------------------------------------------------------------------------
# Sheets 6-9: 4 Seamless Tileables (4D-Torus Baked -> Wrap Kuwahara -> Band 1 Cage Locked!)
# ---------------------------------------------------------------------------
def bake_single_tileable(filename, base_hex, alt_hex, acc_hex, tile_mode,
                         luma_min, luma_max, sat_max, noise_scale=2.4, vor_scale=3.8, kuw_size=5.0):
    clear_scene()
    setup_cycles_optix(24)
    plane = create_bake_plane(f"Tile_{tile_mode}", size=1.0)
    mat = make_4d_seamless_tile_mat(f"M_Tile_{tile_mode}", base_hex, alt_hex, acc_hex,
                                    noise_scale=noise_scale, vor_scale=vor_scale, tile_mode=tile_mode)
    plane.data.materials[0] = mat

    sc = bpy.context.scene
    bake = sc.render.bake
    bake.use_selected_to_active = False
    bake.margin = 0
    bake.target = "IMAGE_TEXTURES"
    bake.use_clear = True

    img = bpy.data.images.new("__TileTmp", BAKE_RES, BAKE_RES, alpha=False)
    img.colorspace_settings.name = "sRGB"
    nt = mat.node_tree
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = img
    for n in nt.nodes:
        n.select = False
    ti.select = True
    nt.nodes.active = ti

    bpy.ops.object.select_all(action="DESELECT")
    plane.select_set(True)
    bpy.context.view_layer.objects.active = plane
    r = bpy.ops.object.bake(type="EMIT")
    if r != {"FINISHED"}:
        raise RuntimeError(f"Tile bake failed: {filename}")

    buf = np.empty(BAKE_RES * BAKE_RES * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    srgb_2k = np.clip(buf.reshape(BAKE_RES, BAKE_RES, 4), 0.0, 1.0)
    srgb_2k[..., 3] = 1.0
    bpy.data.images.remove(img)

    # Full U+V wrap-padded Kuwahara -> mathematically seamless in both X and Y!
    kuw_2k = apply_kuwahara_53(srgb_2k, wrap_u=True, wrap_v=True, size=kuw_size, blend=0.68)
    srgb_1k = downsample_2x_srgb(kuw_2k)
    srgb_1k = enforce_srgb_cage(srgb_1k, luma_min=luma_min, luma_max=luma_max, sat_max=sat_max)

    out_path = os.path.join(OUT_DIR, filename)
    save_srgb_png(srgb_1k, out_path)
    return {"file": out_path, "stats": srgb_luma_sat_stats(srgb_1k)}


# ---------------------------------------------------------------------------
# Sheet 10: T_Atlas_Signage_BC (Procedural 3D Font Manila Signboards + Arrows)
# ---------------------------------------------------------------------------
def build_and_bake_signage_atlas():
    clear_scene()
    setup_cycles_optix(32)

    sc = bpy.context.scene
    # Orthographic top-down camera framing [0, 4] x [0, 4] cleanly
    cam_d = bpy.data.cameras.new("SignCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 4.0
    cam = bpy.data.objects.new("SignCam", cam_d)
    cam.location = (2.0, 2.0, 5.0)
    cam.rotation_euler = (0.0, 0.0, 0.0)
    sc.collection.objects.link(cam)
    sc.camera = cam

    def flat_mat(name, hex_c, noise_amt=0.06):
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 5.5
        ns.inputs["Detail"].default_value = 2.0
        nt.links.new(geo.outputs["Position"], ns.inputs["Vector"])
        c0 = hex_to_lin(hex_c)
        c1 = tuple(max(0.0, min(1.0, c * (1.0 - noise_amt))) for c in c0[:3]) + (1.0,)
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs["A"].default_value = c0
        mx.inputs["B"].default_value = c1
        nt.links.new(ns.outputs["Fac"], mx.inputs["Factor"])
        nt.links.new(mx.outputs["Result"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return m

    def add_panel(name, x0, x1, y0, y1, z, mat):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        add_box(bm, x0, x1, y0, y1, z - 0.02, z, 0)
        bm.to_mesh(me); bm.free()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        return o

    def add_text(name, body, cx, cy, z, size, mat):
        cu = bpy.data.curves.new(name, "FONT")
        cu.body = body
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.size = size
        cu.space_character = 1.06
        cu.materials.append(mat)
        o = bpy.data.objects.new(name, cu)
        o.location = (cx, cy, z)
        sc.collection.objects.link(o)
        return o

    # Background atlas matte slate
    add_panel("Bg", 0.0, 4.0, 0.0, 4.0, 0.0, flat_mat("M_Bg", "#3E4250", 0.02))

    # 1. Top-Left (X 0.08..1.94, Y 2.96..3.92): IMPRENTA (1896 Colonial Heritage Sign)
    add_panel("P_Imp_Frame", 0.08, 1.94, 2.96, 3.92, 0.04, flat_mat("M_ImpF", "#4E3426", 0.12))
    add_panel("P_Imp_In", 0.16, 1.86, 3.04, 3.84, 0.06, flat_mat("M_ImpI", "#D8C29E", 0.10))
    add_text("T_Imp", "IMPRENTA", 1.01, 3.52, 0.09, 0.30, flat_mat("M_ImpT", "#462A1E", 0.05))
    add_text("T_ImpSub", "CALLE ESCOLTA 1896", 1.01, 3.20, 0.09, 0.11, flat_mat("M_ImpS", "#7A4532", 0.05))

    # 2. Top-Right (X 2.06..3.92, Y 2.96..3.92): KARINDERYA (2026 Manila Street Eatery Sign)
    add_panel("P_Kar_Frame", 2.06, 3.92, 2.96, 3.92, 0.04, flat_mat("M_KarF", "#A64638", 0.10))
    add_panel("P_Kar_In", 2.14, 3.84, 3.04, 3.84, 0.06, flat_mat("M_KarI", "#E2B64C", 0.10))
    add_text("T_Kar", "KARINDERYA", 2.99, 3.52, 0.09, 0.26, flat_mat("M_KarT", "#8E2E26", 0.05))
    add_text("T_KarSub", "TAPSILOG  •  PARES  •  KAPE", 2.99, 3.20, 0.09, 0.095, flat_mat("M_KarS", "#3E3236", 0.05))

    # 3. Upper-Mid Left (X 0.08..3.92, Y 1.98..2.84): LRT-1 CARRIEDO Iconic Transit Canopy Sign
    add_panel("P_LRT_Bg", 0.08, 3.92, 1.98, 2.84, 0.04, flat_mat("M_LRTB", "#2E4A84", 0.08))
    add_panel("P_LRT_Bar", 0.08, 3.92, 2.00, 2.16, 0.06, flat_mat("M_LRTY", "#DEB938", 0.06))
    add_panel("P_LRT_Badge", 0.20, 1.05, 2.24, 2.74, 0.06, flat_mat("M_LRTY2", "#DEB938", 0.06))
    add_text("T_LRT1", "LRT-1", 0.625, 2.49, 0.09, 0.25, flat_mat("M_LRT1T", "#243B6E", 0.03))
    add_text("T_Carr", "CARRIEDO STATION", 2.46, 2.49, 0.09, 0.26, flat_mat("M_CarrT", "#F2F0E6", 0.03))

    # 4. Lower-Mid Left (X 0.08..2.40, Y 1.04..1.86): QUIAPO UNDERPASS
    add_panel("P_Qui_Bg", 0.08, 2.40, 1.04, 1.86, 0.04, flat_mat("M_QuiB", "#3B4A68", 0.10))
    add_panel("P_Qui_Line", 0.14, 2.34, 1.10, 1.18, 0.06, flat_mat("M_QuiL", "#E59D3C", 0.05))
    add_text("T_Qui", "QUIAPO UNDERPASS", 1.24, 1.54, 0.09, 0.21, flat_mat("M_QuiT", "#EFE8D6", 0.04))
    add_text("T_Qui2", "LAGUSNILAD  •  AVENIDA", 1.24, 1.28, 0.09, 0.10, flat_mat("M_QuiS", "#E5B464", 0.04))

    # 5. Lower-Mid Right (X 2.50..3.92, Y 1.04..1.86): ESCOLTA 1896 Street Plaque
    add_panel("P_Esc_Bg", 2.50, 3.92, 1.04, 1.86, 0.04, flat_mat("M_EscB", "#384E64", 0.10))
    add_panel("P_Esc_In", 2.58, 3.84, 1.12, 1.78, 0.06, flat_mat("M_EscI", "#D4C6AE", 0.10))
    add_text("T_Esc", "ESCOLTA", 3.21, 1.54, 0.09, 0.24, flat_mat("M_EscT", "#2D3B4C", 0.04))
    add_text("T_Esc2", "1896", 3.21, 1.26, 0.09, 0.20, flat_mat("M_EscS", "#8A4638", 0.04))

    # 6. Bottom-Left (X 0.08..2.00, Y 0.10..0.92): Jeepney Route Board (QUIAPO - CARRIEDO - DIVISORIA)
    add_panel("P_Jeep_Bg", 0.08, 2.00, 0.10, 0.92, 0.04, flat_mat("M_JB", "#E5D5B2", 0.08))
    add_panel("P_Jeep_Top", 0.08, 2.00, 0.66, 0.92, 0.06, flat_mat("M_JT", "#B84238", 0.08))
    add_text("T_J1", "QUIAPO - CARRIEDO", 1.04, 0.79, 0.09, 0.15, flat_mat("M_J1T", "#F6EFE0", 0.03))
    add_text("T_J2", "ESCOLTA  •  AVENIDA", 1.04, 0.40, 0.09, 0.16, flat_mat("M_J2T", "#2B3E70", 0.04))

    # 7. Bottom-Right (X 2.10..3.92, Y 0.10..0.92): Directional Lane Arrows (MID / WEST / EAST / ARROWS)
    add_panel("P_Arr_Bg", 2.10, 3.92, 0.10, 0.92, 0.04, flat_mat("M_AB", "#3E4352", 0.06))
    # Amber Arrow Right
    add_panel("P_A1", 2.24, 2.86, 0.56, 0.72, 0.07, flat_mat("M_AY", "#E2A238", 0.05))
    add_text("T_A1", ">>  EAST", 3.35, 0.64, 0.09, 0.18, flat_mat("M_AYT", "#F0C858", 0.04))
    # Cyan Arrow Left
    add_panel("P_A2", 2.24, 2.86, 0.22, 0.38, 0.07, flat_mat("M_AC", "#4898D8", 0.05))
    add_text("T_A2", "<<  WEST", 3.35, 0.30, 0.09, 0.18, flat_mat("M_ACT", "#7EC2F2", 0.04))

    with tempfile.TemporaryDirectory() as td:
        raw_fp = os.path.join(td, "sign_2k.png")
        sc.render.resolution_x = BAKE_RES
        sc.render.resolution_y = BAKE_RES
        sc.render.resolution_percentage = 100
        sc.render.use_compositing = False
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.render.image_settings.media_type = "IMAGE"
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = raw_fp
        bpy.ops.render.render(write_still=True)

        im = bpy.data.images.load(raw_fp, check_existing=False)
        im.colorspace_settings.name = "sRGB"
        buf = np.empty(BAKE_RES * BAKE_RES * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        srgb_2k = np.clip(buf.reshape(BAKE_RES, BAKE_RES, 4), 0.0, 1.0)
        srgb_2k[..., 3] = 1.0
        bpy.data.images.remove(im)

    # Gentle Kuwahara (size=3.0, blend=0.35) so text stays razor-crisp yet painterly!
    kuw_2k = apply_kuwahara_53(srgb_2k, wrap_u=False, wrap_v=False, size=3.0, sharpness=0.80, blend=0.35)
    srgb_1k = downsample_2x_srgb(kuw_2k)
    out_path = os.path.join(OUT_DIR, "T_Atlas_Signage_BC.png")
    save_srgb_png(srgb_1k, out_path)
    return {"file": out_path, "stats": srgb_luma_sat_stats(srgb_1k)}


# ---------------------------------------------------------------------------
# Main Runner + Contact Sheet Preview Generator
# ---------------------------------------------------------------------------
def build_texture_contact_sheet(paths, out_sheet):
    """Tile key baked textures into one quick 2x5 QA preview sheet."""
    tile = 384
    cols, rows = 5, 2
    sheet = np.full((rows * tile, cols * tile, 4), 0.15, dtype=np.float32)
    sheet[..., 3] = 1.0
    for idx, p in enumerate(paths[:10]):
        im = bpy.data.images.load(p, check_existing=False)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        arr = buf.reshape(h, w, 4)
        vis = np.clip(arr, 0.0, 1.0)
        vis[..., 3] = 1.0
        # Nearest/stride downsample to 384x384 cleanly
        ys = np.linspace(0, h - 1, tile).astype(int)
        xs = np.linspace(0, w - 1, tile).astype(int)
        thumb = vis[np.ix_(ys, xs)]
        r_idx = rows - 1 - (idx // cols)
        c_idx = idx % cols
        sheet[r_idx * tile:(r_idx + 1) * tile, c_idx * tile:(c_idx + 1) * tile, :] = thumb
        bpy.data.images.remove(im)
    save_srgb_png(sheet, out_sheet)


def main():
    import sys
    only_tiles = "--only-tiles" in sys.argv
    t0 = time.perf_counter()
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(QA_DIR, exist_ok=True)

    rep = {}
    if not only_tiles:
        rep["T_Trim_1896_Colonial"] = build_and_bake_trim_1896()
        rep["T_Trim_2026_Manila"] = build_and_bake_trim_2026()
        rep["T_Trim_StreetProps"] = build_and_bake_trim_props()

    # Band 1 Ground: 38-48% luma, <=18% sat
    rep["T_Tile_CobbleAsphalt"] = bake_single_tileable(
        "T_Tile_CobbleAsphalt_BC.png", "#757078", "#7E7880", "#5F5D6B",
        "cobble_asphalt", luma_min=0.385, luma_max=0.475, sat_max=0.175, noise_scale=2.2, vor_scale=4.0, kuw_size=5.0
    )
    # Band 1 Wall Stucco: 42-62% luma, <=30% sat
    rep["T_Tile_Stucco"] = bake_single_tileable(
        "T_Tile_Stucco_BC.png", "#9E9082", "#A99B8C", "#8F8275",
        "stucco", luma_min=0.43, luma_max=0.61, sat_max=0.28, noise_scale=1.8, vor_scale=2.4, kuw_size=6.0
    )
    # Band 1 Wall Concrete: 42-62% luma, <=30% sat
    rep["T_Tile_Concrete"] = bake_single_tileable(
        "T_Tile_Concrete_BC.png", "#8E909A", "#999BA5", "#727688",
        "concrete", luma_min=0.43, luma_max=0.61, sat_max=0.20, noise_scale=2.4, vor_scale=3.0, kuw_size=5.0
    )
    # Walkable Rooftop GI Tin: 40-52% luma, <=20% sat
    rep["T_Tile_RoofGI"] = bake_single_tileable(
        "T_Tile_RoofGI_BC.png", "#78828E", "#86909C", "#687280",
        "roof_gi", luma_min=0.405, luma_max=0.515, sat_max=0.195, noise_scale=2.8, vor_scale=3.2, kuw_size=4.0
    )

    if not only_tiles:
        rep["T_Atlas_Signage"] = build_and_bake_signage_atlas()

    all_files = [
        os.path.join(OUT_DIR, f) for f in [
            "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png",
            "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png",
            "T_Trim_StreetProps_BC.png", "T_Tile_CobbleAsphalt_BC.png",
            "T_Tile_Stucco_BC.png", "T_Tile_Concrete_BC.png",
            "T_Tile_RoofGI_BC.png", "T_Atlas_Signage_BC.png",
        ]
    ]
    # Audit true on-disk sRGB luminance/saturation of every BC texture
    on_disk_audit = {}
    for p in all_files:
        if p.endswith("_N.png"):
            continue
        im = bpy.data.images.load(p, check_existing=False)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        arr = np.clip(buf.reshape(h, w, 4), 0.0, 1.0)
        on_disk_audit[os.path.basename(p)] = srgb_luma_sat_stats(arr)
        if os.path.basename(p) == "T_Trim_1896_Colonial_BC.png":
            on_disk_audit["T_Trim_1896_Band2_Stucco"] = srgb_luma_sat_stats(arr[int(0.17 * h):int(0.37 * h)])
        elif os.path.basename(p) == "T_Trim_2026_Manila_BC.png":
            on_disk_audit["T_Trim_2026_Band2_Concrete"] = srgb_luma_sat_stats(arr[int(0.19 * h):int(0.41 * h)])
        bpy.data.images.remove(im)

    sheet_path = os.path.join(QA_DIR, "BRANCH_Textures_ContactSheet.png")
    brain_sheet = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\75987743-1a62-46ed-ae57-c6db09afb7bc\branch_wave1b_textures_qa.png"
    build_texture_contact_sheet(all_files, sheet_path)
    build_texture_contact_sheet(all_files, brain_sheet)

    rep["on_disk_srgb_audit"] = on_disk_audit
    rep["contact_sheet"] = sheet_path
    rep["brain_contact_sheet"] = brain_sheet
    rep["elapsed_sec"] = round(time.perf_counter() - t0, 2)
    rep["file_sizes_kb"] = {os.path.basename(p): round(os.path.getsize(p) / 1024.0, 1) for p in all_files}
    print("@@BAKE_TRIMS_REPORT@@" + json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()

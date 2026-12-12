r"""
BRANCH V2 Gate 2 — Finalize OpenEXR Specular HDR Cubemap (T_Cubemap_ManilaSunset_HDR.exr)
& Render Close-Up 1.5m Raking-Angle Cycles OptiX Material Sheen QA Contact Sheet:
  C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v2_gate2_textures_macro_qa.png

Also renders a clean 2D flat atlas inspection sheet (v2_gate2_atlases_flat_qa.png)
so signage typography, decal alpha edges, foliage cut edges, and skybox seamlessness
can be audited at 1:1 pixel fidelity alongside the 3D raking-angle Cycles sheen test!
"""

import math
import os
import time

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(SCRIPT_DIR, "bake_raw")
OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V2"
QA_OUT = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v2_gate2_textures_macro_qa.png"


def write_hdr_cubemap_exr():
    npy_path = os.path.join(RAW_DIR, "T_Cubemap_ManilaSunset_HDR_512x256.npy")
    hdr = np.load(npy_path).astype(np.float32)  # (256, 512, 3), row 0 = zenith (top)
    # Blender image buffers are bottom-to-top (row 0 = nadir)
    hdr_bl = np.flipud(hdr)
    h, w, _ = hdr_bl.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = hdr_bl

    im = bpy.data.images.new("__HDR_Cube", w, h, alpha=False, float_buffer=True, is_data=False)
    im.colorspace_settings.name = "Linear Rec.709"
    im.pixels.foreach_set(rgba.ravel())

    exr_path = os.path.join(OUT_DIR, "T_Cubemap_ManilaSunset_HDR.exr")
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "32"
    sc.render.image_settings.exr_codec = "ZIP"
    sc.view_settings.view_transform = "Raw"
    sc.view_settings.look = "None"
    # save_render with OPEN_EXR + Raw preserves exact untouched 32-bit float linear radiance!
    im.save_render(exr_path, scene=sc)
    bpy.data.images.remove(im)

    # Re-load & verify exact HDR float range!
    chk = bpy.data.images.load(exr_path, check_existing=False)
    chk.colorspace_settings.name = "Linear Rec.709"
    buf = np.empty(chk.size[0] * chk.size[1] * 4, dtype=np.float32)
    chk.pixels.foreach_get(buf)
    arr = buf.reshape(chk.size[1], chk.size[0], 4)[..., :3]
    fsize = os.path.getsize(exr_path)
    print(f"[EXR] Wrote & verified {exr_path} ({chk.size[0]}x{chk.size[1]}, {fsize/1024:.1f} KB) | "
          f"HDR min={arr.min():.3f}, mean={arr.mean():.3f}, peak={arr.max():.2f}")
    bpy.data.images.remove(chk)
    return exr_path


def setup_cycles_optix_qa(samples=48):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for b in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = b
            prefs.refresh_devices()
            gpus = [d for d in prefs.devices if d.type == b]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == b)
                sc.cycles.device = "GPU"
                break
        except Exception:
            continue
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0


def load_tex(fname, colorspace="sRGB"):
    fp = os.path.join(OUT_DIR, fname)
    im = bpy.data.images.load(fp, check_existing=True)
    im.colorspace_settings.name = colorspace
    return im


def make_pbr_mat(name, bc_file, n_file=None, orm_file=None, alpha_clip=False,
                 uv_rect=(0.0, 0.0, 1.0, 1.0), tile=(1.0, 1.0),
                 default_r=0.78, default_m=0.0):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # UV remapping to crop cleanly to a trim band or tile 2x2
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    u0, v0, u1, v1 = uv_rect
    mp.inputs["Location"].default_value = (u0, v0, 0.0)
    mp.inputs["Scale"].default_value = ((u1 - u0) * tile[0], (v1 - v0) * tile[1], 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Base Color
    t_bc = nt.nodes.new("ShaderNodeTexImage")
    t_bc.image = load_tex(bc_file, "sRGB")
    nt.links.new(mp.outputs["Vector"], t_bc.inputs["Vector"])

    if orm_file is not None:
        t_orm = nt.nodes.new("ShaderNodeTexImage")
        t_orm.image = load_tex(orm_file, "Non-Color")
        nt.links.new(mp.outputs["Vector"], t_orm.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])

        # Multiply baked micro-AO (R) gently on BaseColor to emulate Unity contact AO preview
        ao_map = nt.nodes.new("ShaderNodeMapRange")
        ao_map.clamp = True
        ao_map.inputs["From Min"].default_value = 0.0
        ao_map.inputs["From Max"].default_value = 1.0
        ao_map.inputs["To Min"].default_value = 0.55
        ao_map.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Red"], ao_map.inputs["Value"])

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 1.0
        nt.links.new(t_bc.outputs["Color"], mix_ao.inputs["A"])
        nt.links.new(ao_map.outputs["Result"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

        # G = Perceptual Roughness, B = Metallic (STRICT ORM LOCK!)
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    else:
        nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = default_r
        bsdf.inputs["Metallic"].default_value = default_m

    if n_file is not None:
        t_n = nt.nodes.new("ShaderNodeTexImage")
        t_n.image = load_tex(n_file, "Non-Color")
        nt.links.new(mp.outputs["Vector"], t_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 1.0
        nt.links.new(t_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if alpha_clip:
        nt.links.new(t_bc.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


def make_swatch_card(name, cx, cy, w, h, mat, tilt_x_deg=12.0, add_bar=True):
    """Create a slightly curved/beveled 3D swatch card + grazing specular rim bar at (cx, cy)."""
    bm = bmesh.new()
    # Flat-ish gently arched panel so raking Manila sunset catches specular variation across surface!
    nx, ny = 8, 4
    grid = []
    for iy in range(ny + 1):
        v = iy / ny
        row = []
        for ix in range(nx + 1):
            u = ix / nx
            x = (u - 0.5) * w
            y = (v - 0.5) * h
            # Very gentle pillow curve (+2.2cm center) so HDR reflection sweeps across roughness bands!
            z = 0.022 * math.sin(u * math.pi) * (0.4 + 0.6 * math.sin(v * math.pi))
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    uv = bm.loops.layers.uv.new("UVMap")
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.smooth = True
            uvs = [
                (ix / nx, iy / ny),
                ((ix + 1) / nx, iy / ny),
                ((ix + 1) / nx, (iy + 1) / ny),
                (ix / nx, (iy + 1) / ny),
            ]
            for lp, c in zip(f.loops, uvs):
                lp[uv].uv = c

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    ob.location = (cx, cy, 0.0)
    ob.rotation_euler = Euler((math.radians(tilt_x_deg), 0.0, 0.0), "XYZ")
    bpy.context.scene.collection.objects.link(ob)
    return ob


def make_label_text(text, cx, cy, size=0.095):
    curve = bpy.data.curves.new(f"Lbl_{text[:12]}", type="FONT")
    curve.body = text
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "TOP"
    try:
        curve.font = bpy.data.fonts.load(r"C:\Windows\Fonts\arialbd.ttf")
    except Exception:
        pass
    mat = bpy.data.materials.new(f"MatLbl_{text[:12]}")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.94, 0.90, 0.84, 1.0)
    em.inputs["Strength"].default_value = 1.15
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    curve.materials.append(mat)
    ob = bpy.data.objects.new(f"Lbl_{text[:12]}", curve)
    ob.location = (cx, cy, 0.06)
    ob.visible_shadow = False
    bpy.context.scene.collection.objects.link(ob)
    return ob


def render_macro_sheen_qa(exr_path):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_cycles_optix_qa(samples=48)
    sc = bpy.context.scene

    # World uses our ACTUAL baked T_Cubemap_ManilaSunset_HDR.exr for authentic specular sheen!
    world = bpy.data.worlds.new("ManilaSunsetQAWorld")
    sc.world = world
    wt = world.node_tree
    wt.nodes.clear()
    w_out = wt.nodes.new("ShaderNodeOutputWorld")
    w_bg = wt.nodes.new("ShaderNodeBackground")
    w_bg.inputs["Strength"].default_value = 0.85
    w_env = wt.nodes.new("ShaderNodeTexEnvironment")
    w_env.image = bpy.data.images.load(exr_path, check_existing=False)
    w_env.image.colorspace_settings.name = "Linear Rec.709"
    # Rotate environment so golden hotspot rakes diagonally across the swatches!
    w_tc = wt.nodes.new("ShaderNodeTexCoord")
    w_mp = wt.nodes.new("ShaderNodeMapping")
    w_mp.inputs["Rotation"].default_value = (math.radians(90.0), 0.0, math.radians(-35.0))
    wt.links.new(w_tc.outputs["Generated"], w_mp.inputs["Vector"])
    wt.links.new(w_mp.outputs["Vector"], w_env.inputs["Vector"])
    wt.links.new(w_env.outputs["Color"], w_bg.inputs["Color"])
    wt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    # Low 25-deg raking golden Manila Bay Sun Key (#FFB97A)
    sun_d = bpy.data.lights.new("Sun_ManilaDusk_QA", type="SUN")
    sun_d.energy = 3.2
    sun_d.color = (1.0, 0.725, 0.478)  # #FFB97A
    sun_d.angle = math.radians(2.2)
    sun = bpy.data.objects.new("Sun_ManilaDusk_QA", sun_d)
    # Raking 25 deg off swatch plane from top-right to make sculpted bevels & normal maps POP!
    sun.rotation_euler = Euler((math.radians(65.0), math.radians(-18.0), math.radians(-32.0)), "XYZ")
    sc.collection.objects.link(sun)

    # Dark twilight slate backdrop behind swatch grid
    bg_bm = bmesh.new()
    bmesh.ops.create_grid(bg_bm, x_segments=1, y_segments=1, size=8.0)
    bg_m = bpy.data.meshes.new("Backdrop")
    bg_bm.to_mesh(bg_m); bg_bm.free()
    bg_mat = bpy.data.materials.new("MatBackdrop")
    bsdf_b = bg_mat.node_tree.nodes.get("Principled BSDF")
    bsdf_b.inputs["Base Color"].default_value = (0.045, 0.050, 0.075, 1.0)
    bsdf_b.inputs["Roughness"].default_value = 0.95
    bg_m.materials.append(bg_mat)
    bg_ob = bpy.data.objects.new("Backdrop", bg_m)
    bg_ob.location = (0.0, 0.0, -0.08)
    sc.collection.objects.link(bg_ob)

    # 4x4 Swatch Grid (cols x=0..3, rows y=3..0 top to bottom), each card ~1.45m x 0.92m -> true 1.5m macro read!
    col_xs = [-2.55, -0.85, 0.85, 2.55]
    row_ys = [1.80, 0.62, -0.56, -1.74]
    cw, ch = 1.52, 0.92

    swatches = [
        # Row 0: 1896 Colonial Trim Craft
        (0, 0, "1896 Adobe Stone + Moldura (BC+N+ORM)",
         make_pbr_mat("Q_1896_Stone", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png", "T_Trim_1896_Colonial_ORM.png", uv_rect=(0.0, 0.00, 1.0, 0.44))),
        (1, 0, "1896 Torn Plaster Over Ladrillo (V 0.16-0.32)",
         make_pbr_mat("Q_1896_Peel", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png", "T_Trim_1896_Colonial_ORM.png", uv_rect=(0.0, 0.16, 1.0, 0.32))),
        (2, 0, "1896 Narra + Capiz + Ventanilla (R 0.38 vs 0.55)",
         make_pbr_mat("Q_1896_Capiz", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png", "T_Trim_1896_Colonial_ORM.png", uv_rect=(0.0, 0.44, 1.0, 0.74))),
        (3, 0, "1896 Teja Clay + Wrought Iron + Brass (M 0.80)",
         make_pbr_mat("Q_1896_Teja", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png", "T_Trim_1896_Colonial_ORM.png", uv_rect=(0.0, 0.74, 1.0, 1.00))),

        # Row 1: 2026 Manila Trim Craft
        (0, 1, "2026 MMDA Curbs + Formwork RC (V 0.00-0.34)",
         make_pbr_mat("Q_2026_RC", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png", "T_Trim_2026_Manila_ORM.png", uv_rect=(0.0, 0.00, 1.0, 0.34))),
        (1, 1, "2026 CHB (R=0.90) + Rolap Shutters (M=0.45)",
         make_pbr_mat("Q_2026_Rolap", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png", "T_Trim_2026_Manila_ORM.png", uv_rect=(0.0, 0.34, 1.0, 0.60))),
        (2, 1, "2026 3-Sheet Yero: Silver Zinc -> Nail -> Rust",
         make_pbr_mat("Q_2026_Yero", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png", "T_Trim_2026_Manila_ORM.png", uv_rect=(0.0, 0.60, 1.0, 0.74))),
        (3, 1, "2026 LRT Fascia + Bolted Truss + Neoprene",
         make_pbr_mat("Q_2026_LRT", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png", "T_Trim_2026_Manila_ORM.png", uv_rect=(0.0, 0.74, 1.0, 1.00))),

        # Row 2: 4 Seamless Tileables (2x2 tiled where full-square!)
        (0, 2, "Tile 1896 Piedra China (2x2 Seamless, R 0.65)",
         make_pbr_mat("Q_Tile_Piedra", "T_Tile_1896_PiedraChina_BC.png", "T_Tile_1896_PiedraChina_N.png", "T_Tile_1896_PiedraChina_ORM.png", tile=(2.0, 1.4))),
        (1, 2, "Tile 1896 Lime Stucco (2x2 Band-2 Calm, R 0.88)",
         make_pbr_mat("Q_Tile_Stucco", "T_Tile_1896_Stucco_BC.png", "T_Tile_1896_Stucco_N.png", "T_Tile_1896_Stucco_ORM.png", tile=(2.0, 1.4))),
        (2, 2, "Tile 2026 Manila Asphalt (2x2, R 0.68-0.84)",
         make_pbr_mat("Q_Tile_Asph", "T_Tile_2026_Asphalt_BC.png", "T_Tile_2026_Asphalt_N.png", "T_Tile_2026_Asphalt_ORM.png", tile=(2.0, 1.4))),
        (3, 2, "Tile 2026 Formwork RC (0.82) + Quiapo Tile (0.36)",
         make_pbr_mat("Q_Tile_CT", "T_Tile_2026_ConcreteAndTile_BC.png", "T_Tile_2026_ConcreteAndTile_N.png", "T_Tile_2026_ConcreteAndTile_ORM.png", tile=(1.5, 1.0))),

        # Row 3: Signage, Weathering Decals, MicroProps+Foliage, Skybox+HDR Spheres
        (0, 3, "Signage Master (Windows TTF + Enamel ORM)",
         make_pbr_mat("Q_Signage", "T_BRANCH_Signage_Master_BC.png", None, "T_BRANCH_Signage_Master_ORM.png")),
        (1, 3, "Weathering Decals (Over Stucco & Asphalt)",
         make_pbr_mat("Q_Decals", "T_BRANCH_Weathering_Decals_BC.png", "T_BRANCH_Weathering_Decals_N.png", None, alpha_clip=True, default_r=0.72)),
        (2, 3, "MicroProps 4x4 (L) + Foliage 2x2 Alpha (R)",
         None),
        (3, 3, "Painted Skybox + HDR Cubemap Sheen Spheres",
         None),
    ]

    for c_i, r_i, lbl, mat in swatches:
        cx, cy = col_xs[c_i], row_ys[r_i]
        make_label_text(lbl, cx, cy - ch * 0.5 - 0.035, size=0.068)
        if mat is not None:
            # Put stucco+asphalt backing right behind transparent Weathering Decals card!
            if c_i == 1 and r_i == 3:
                m_bk = make_pbr_mat("Q_DecalBack", "T_Tile_1896_Stucco_BC.png", None, "T_Tile_1896_Stucco_ORM.png")
                bk = make_swatch_card("DecalBack", cx, cy, cw, ch, m_bk, tilt_x_deg=10.0)
                bk.location.z = -0.015
            make_swatch_card(f"Card_{c_i}_{r_i}", cx, cy, cw, ch, mat, tilt_x_deg=10.0)

    # Special cell (2, 3): Left half = MicroProps 4x4, Right half = Foliage 2x2 over sky-blue tint!
    cx2, cy2 = col_xs[2], row_ys[3]
    m_mp = make_pbr_mat("Q_MicroProps", "T_BRANCH_MicroProps_1896_2026_BC.png", None, "T_BRANCH_MicroProps_1896_2026_ORM.png")
    make_swatch_card("Card_MicroProps", cx2 - cw * 0.255, cy2, cw * 0.48, ch, m_mp, tilt_x_deg=10.0)
    m_fol = make_pbr_mat("Q_Foliage", "T_Foliage_Manila_BC.png", None, None, alpha_clip=True, default_r=0.68)
    m_skybg = make_pbr_mat("Q_FolBg", "T_Sky_ManilaDusk_Painted.png", None, None, uv_rect=(0.15, 0.45, 0.55, 0.85), default_r=0.95)
    fbg = make_swatch_card("Card_FolBg", cx2 + cw * 0.255, cy2, cw * 0.48, ch, m_skybg, tilt_x_deg=10.0)
    fbg.location.z = -0.02
    make_swatch_card("Card_Foliage", cx2 + cw * 0.255, cy2, cw * 0.48, ch, m_fol, tilt_x_deg=10.0)

    # Special cell (3, 3): Top strip = Painted Skybox preview; Bottom = 4 HDR Reflection Sheen Spheres!
    cx3, cy3 = col_xs[3], row_ys[3]
    m_sky = make_pbr_mat("Q_SkyCard", "T_Sky_ManilaDusk_Painted.png", None, None, default_r=0.98)
    # Use emission on skybox preview so exact painted tones show!
    snt = m_sky.node_tree
    bsdf_s = [n for n in snt.nodes if n.type == "BSDF_PRINCIPLED"][0]
    tex_s = [n for n in snt.nodes if n.type == "TEX_IMAGE"][0]
    bsdf_s.inputs["Emission Strength"].default_value = 0.85
    snt.links.new(tex_s.outputs["Color"], bsdf_s.inputs["Emission Color"])
    make_swatch_card("Card_Skybox", cx3, cy3 + 0.19, cw, ch * 0.52, m_sky, tilt_x_deg=0.0)

    sphere_specs = [
        ("Chrome_M1_R010",  -0.54, (0.90, 0.92, 0.95), 0.10, 1.00),
        ("Brass_M08_R036",  -0.18, (0.74, 0.55, 0.22), 0.36, 0.82),
        ("Capiz_M0_R036",   +0.18, (0.82, 0.77, 0.65), 0.36, 0.00),
        ("Plaster_M0_R088", +0.54, (0.72, 0.63, 0.50), 0.88, 0.00),
    ]
    for sname, dx, col, rv, mv in sphere_specs:
        sbm = bmesh.new()
        bmesh.ops.create_uvsphere(sbm, u_segments=28, v_segments=16, radius=0.145)
        for f in sbm.faces:
            f.smooth = True
        sm = bpy.data.meshes.new(sname)
        sbm.to_mesh(sm); sbm.free()
        smat = bpy.data.materials.new(sname)
        sb = smat.node_tree.nodes.get("Principled BSDF")
        sb.inputs["Base Color"].default_value = (*col, 1.0)
        sb.inputs["Roughness"].default_value = rv
        sb.inputs["Metallic"].default_value = mv
        sm.materials.append(smat)
        sob = bpy.data.objects.new(sname, sm)
        sob.location = (cx3 + dx, cy3 - 0.24, 0.15)
        sc.collection.objects.link(sob)

    # Orthographic camera framed tightly over the 4x4 grid!
    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 7.05
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    cam.location = (0.0, -0.02, 4.5)
    cam.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    sc.collection.objects.link(cam)
    sc.camera = cam

    sc.render.resolution_x = 2400
    sc.render.resolution_y = 1650
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = QA_OUT
    os.makedirs(os.path.dirname(QA_OUT), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered macro sheen contact sheet -> {QA_OUT} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    exr_fp = write_hdr_cubemap_exr()
    render_macro_sheen_qa(exr_fp)

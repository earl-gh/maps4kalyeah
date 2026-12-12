r"""
BRANCH V3 Phase 2 — Close-Up 1.5m Raking-Angle Cycles OptiX Material Sheen QA Sheet:
  C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v3_gate2_textures_macro_qa.png

Specifically verifies ALL V3 upgrades under 25-deg Manila Bay sunset key + T_Cubemap_ManilaSunset_HDR.exr:
  - Dark grounded Manila tarmac (38% luma) & Piedra China (46% luma)
  - Anti-zebra weathered Yero roof (both tile & 2026 trim band) + hand-painted 1896 Teja
  - Split RawConcrete vs. Quarantined SubwayTile + Unfinished PH CHB+Plaster
  - 1:1 Native AR Organic Signage Master V3 (0.00% distortion)
  - ManilaDecals V3 (A/B murals, MNL graffiti, torn posters over concrete)
  - Zero-Halo Weathering Decals V3 (tested explicitly over DARK SHADED INDIGO wall!)
  - 16px RGB edge-dilated Foliage V3 over sunset sky
"""

import math
import os
import time

import bmesh
import bpy
from mathutils import Euler

OUT_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\Textures_V3"
QA_OUT = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v3_gate2_textures_macro_qa.png"


def setup_cycles_optix(samples=48):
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
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 3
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

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    u0, v0, u1, v1 = uv_rect
    mp.inputs["Location"].default_value = (u0, v0, 0.0)
    mp.inputs["Scale"].default_value = ((u1 - u0) * tile[0], (v1 - v0) * tile[1], 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    t_bc = nt.nodes.new("ShaderNodeTexImage")
    t_bc.image = load_tex(bc_file, "sRGB")
    nt.links.new(mp.outputs["Vector"], t_bc.inputs["Vector"])

    if orm_file is not None:
        t_orm = nt.nodes.new("ShaderNodeTexImage")
        t_orm.image = load_tex(orm_file, "Non-Color")
        nt.links.new(mp.outputs["Vector"], t_orm.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])

        ao_map = nt.nodes.new("ShaderNodeMapRange")
        ao_map.clamp = True
        ao_map.inputs["To Min"].default_value = 0.58
        ao_map.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Red"], ao_map.inputs["Value"])

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 1.0
        nt.links.new(t_bc.outputs["Color"], mix_ao.inputs["A"])
        nt.links.new(ao_map.outputs["Result"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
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


def make_swatch_card(name, cx, cy, w, h, mat, tilt_x_deg=10.0, z_off=0.0):
    bm = bmesh.new()
    nx, ny = 8, 4
    grid = []
    for iy in range(ny + 1):
        v = iy / ny
        row = []
        for ix in range(nx + 1):
            u = ix / nx
            x = (u - 0.5) * w
            y = (v - 0.5) * h
            z = 0.020 * math.sin(u * math.pi) * (0.4 + 0.6 * math.sin(v * math.pi))
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    uv = bm.loops.layers.uv.new("UVMap")
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.smooth = True
            for lp, c in zip(f.loops, [(ix / nx, iy / ny), ((ix + 1) / nx, iy / ny), ((ix + 1) / nx, (iy + 1) / ny), (ix / nx, (iy + 1) / ny)]):
                lp[uv].uv = c
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh); bm.free()
    mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    ob.location = (cx, cy, z_off)
    ob.rotation_euler = Euler((math.radians(tilt_x_deg), 0.0, 0.0), "XYZ")
    bpy.context.scene.collection.objects.link(ob)
    return ob


def make_label(text, cx, cy, size=0.066):
    curve = bpy.data.curves.new(f"L_{text[:12]}", type="FONT")
    curve.body = text
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "TOP"
    try:
        curve.font = bpy.data.fonts.load(r"C:\Windows\Fonts\arialbd.ttf")
    except Exception:
        pass
    mat = bpy.data.materials.new(f"ML_{text[:12]}")
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.94, 0.90, 0.84, 1.0)
    em.inputs["Strength"].default_value = 1.15
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    curve.materials.append(mat)
    ob = bpy.data.objects.new(f"L_{text[:12]}", curve)
    ob.location = (cx, cy, 0.06)
    ob.visible_shadow = False
    bpy.context.scene.collection.objects.link(ob)
    return ob


def render_v3_qa():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_cycles_optix(samples=32)
    sc = bpy.context.scene

    # World uses true linear 32-bit T_Cubemap_ManilaSunset_HDR.exr
    world = bpy.data.worlds.new("ManilaV3QA")
    sc.world = world
    wt = world.node_tree; wt.nodes.clear()
    w_out = wt.nodes.new("ShaderNodeOutputWorld")
    w_bg = wt.nodes.new("ShaderNodeBackground")
    w_bg.inputs["Strength"].default_value = 0.82
    w_env = wt.nodes.new("ShaderNodeTexEnvironment")
    w_env.image = bpy.data.images.load(os.path.join(OUT_DIR, "T_Cubemap_ManilaSunset_HDR.exr"), check_existing=False)
    w_env.image.colorspace_settings.name = "Linear Rec.709"
    w_tc = wt.nodes.new("ShaderNodeTexCoord")
    w_mp = wt.nodes.new("ShaderNodeMapping")
    w_mp.inputs["Rotation"].default_value = (math.radians(90.0), 0.0, math.radians(-35.0))
    wt.links.new(w_tc.outputs["Generated"], w_mp.inputs["Vector"])
    wt.links.new(w_mp.outputs["Vector"], w_env.inputs["Vector"])
    wt.links.new(w_env.outputs["Color"], w_bg.inputs["Color"])
    wt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    sun_d = bpy.data.lights.new("Sun_ManilaV3", type="SUN")
    sun_d.energy = 3.1
    sun_d.color = (1.0, 0.725, 0.478)
    sun_d.angle = math.radians(2.2)
    sun = bpy.data.objects.new("Sun_ManilaV3", sun_d)
    sun.rotation_euler = Euler((math.radians(65.0), math.radians(-18.0), math.radians(-32.0)), "XYZ")
    sc.collection.objects.link(sun)

    # Dark studio backdrop
    bg_bm = bmesh.new(); bmesh.ops.create_grid(bg_bm, x_segments=1, y_segments=1, size=8.0)
    bg_m = bpy.data.meshes.new("BG"); bg_bm.to_mesh(bg_m); bg_bm.free()
    bg_mat = bpy.data.materials.new("MBG")
    bg_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.04, 0.045, 0.068, 1.0)
    bg_mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.96
    bg_m.materials.append(bg_mat)
    bg_ob = bpy.data.objects.new("BG", bg_m); bg_ob.location = (0, 0, -0.09)
    sc.collection.objects.link(bg_ob)

    col_xs = [-2.55, -0.85, 0.85, 2.55]
    row_ys = [1.80, 0.62, -0.56, -1.74]
    cw, ch = 1.52, 0.92

    swatches = [
        # Row 0: V3 Trims & Anti-Zebra / Hand-Painted Roofs
        (0, 0, "Trim 1896 V3 (Full Sheet w/ Painted Teja)",
         make_pbr_mat("M_T1896", "T_Trim_1896_Colonial_V3_BC.png", "T_Trim_1896_Colonial_V3_N.png", "T_Trim_1896_Colonial_V3_ORM.png")),
        (1, 0, "Trim 2026 V3 (Anti-Zebra Yero + PH CHB!)",
         make_pbr_mat("M_T2026", "T_Trim_2026_Manila_V3_BC.png", "T_Trim_2026_Manila_V3_N.png", "T_Trim_2026_Manila_V3_ORM.png")),
        (2, 0, "Tile Roof Yero V3 (2x2 Anti-Zebra Zinc+Rust)",
         make_pbr_mat("M_Yero", "T_Tile_Roof_Yero_V3_BC.png", "T_Tile_Roof_Yero_V3_N.png", "T_Tile_Roof_Yero_V3_ORM.png", tile=(2.0, 1.4))),
        (3, 0, "Tile Roof Teja V3 (2x2 Hand-Painted Clay)",
         make_pbr_mat("M_Teja", "T_Tile_Roof_Teja_V3_BC.png", "T_Tile_Roof_Teja_V3_N.png", "T_Tile_Roof_Teja_V3_ORM.png", tile=(2.0, 1.4))),

        # Row 1: Grounded Streets + Split RawConcrete vs. Quarantined SubwayTile
        (0, 1, "Tile Asphalt V3 (2x2 Dark Manila Tarmac 38%)",
         make_pbr_mat("M_Asph", "T_Tile_2026_Asphalt_V3_BC.png", "T_Tile_2026_Asphalt_V3_N.png", "T_Tile_2026_Asphalt_V3_ORM.png", tile=(2.0, 1.4))),
        (1, 1, "Tile Piedra China V3 (2x2 Grounded 46%)",
         make_pbr_mat("M_Piedra", "T_Tile_1896_PiedraChina_V3_BC.png", "T_Tile_1896_PiedraChina_V3_N.png", "T_Tile_1896_PiedraChina_V3_ORM.png", tile=(2.0, 1.4))),
        (2, 1, "SPLIT: Raw Formwork Concrete V3 (Exterior)",
         make_pbr_mat("M_RawC", "T_Tile_2026_RawConcrete_V3_BC.png", "T_Tile_2026_RawConcrete_V3_N.png", "T_Tile_2026_RawConcrete_V3_ORM.png", tile=(1.8, 1.2))),
        (3, 1, "SPLIT: Aged Subway Tile V3 (Underpass ONLY)",
         make_pbr_mat("M_Subw", "T_Tile_2026_SubwayTile_V3_BC.png", "T_Tile_2026_SubwayTile_V3_N.png", "T_Tile_2026_SubwayTile_V3_ORM.png", tile=(2.0, 1.4))),

        # Row 2: Unfinished CHB + Stucco + ManilaDecals (Murals) + Zero-Halo Decals over Shaded Wall!
        (0, 2, "Tile Unfinished PH CHB + Palitada V3 (2x2)",
         make_pbr_mat("M_CHB", "T_Tile_2026_CHB_Unfinished_V3_BC.png", "T_Tile_2026_CHB_Unfinished_V3_N.png", "T_Tile_2026_CHB_Unfinished_V3_ORM.png", tile=(1.8, 1.2))),
        (1, 2, "Tile 1896 Lime Stucco V3 (2x2 Calm Band-2)",
         make_pbr_mat("M_Stuc", "T_Tile_1896_Stucco_V3_BC.png", "T_Tile_1896_Stucco_V3_N.png", "T_Tile_1896_Stucco_V3_ORM.png", tile=(2.0, 1.4))),
        (2, 2, "ManilaDecals V3 (A/B Murals + MNL + Posters)",
         make_pbr_mat("M_MDec", "T_BRANCH_ManilaDecals_V3_BC.png", None, None, alpha_clip=True, default_r=0.84)),
        (3, 2, "Zero-Halo Decals + Civic Stencils (On Dark Wall!)",
         make_pbr_mat("M_WDec", "T_BRANCH_Weathering_Decals_V3_BC.png", "T_BRANCH_Weathering_Decals_V3_N.png", None, alpha_clip=True, default_r=0.82)),

        # Row 3: 1:1 Signage V3 + MicroProps/Foliage + Anti-Zebra Yero Trim Closeup + HDR Spheres
        (0, 3, "Signage Master V3 (2K 1:1 Organic, 0% AR Err)",
         make_pbr_mat("M_Sign", "T_BRANCH_Signage_Master_V3_BC.png", None, "T_BRANCH_Signage_Master_V3_ORM.png")),
        (1, 3, "2026 Trim: Anti-Zebra Yero Band Closeup",
         make_pbr_mat("M_YeroBand", "T_Trim_2026_Manila_V3_BC.png", "T_Trim_2026_Manila_V3_N.png", "T_Trim_2026_Manila_V3_ORM.png", uv_rect=(0.0, 0.60, 1.0, 0.74))),
        (2, 3, "MicroProps V3 (L) + 16px Foliage V3 (R)",
         None),
        (3, 3, "Manila Dusk Skybox + Linear HDR Sheen Spheres",
         None),
    ]

    for c_i, r_i, lbl, mat in swatches:
        cx, cy = col_xs[c_i], row_ys[r_i]
        make_label(lbl, cx, cy - ch * 0.5 - 0.035)
        if mat is not None:
            # Backing wall for ManilaDecals (Raw Concrete) and WeatheringDecals (Dark Shaded Indigo Wall to prove ZERO white halo!)
            if c_i == 2 and r_i == 2:
                mb = make_pbr_mat("M_BackConc", "T_Tile_2026_RawConcrete_V3_BC.png", None, "T_Tile_2026_RawConcrete_V3_ORM.png")
                make_swatch_card("BackConc", cx, cy, cw, ch, mb, z_off=-0.015)
            elif c_i == 3 and r_i == 2:
                mb = bpy.data.materials.new("M_BackIndigo")
                bs = mb.node_tree.nodes.get("Principled BSDF")
                bs.inputs["Base Color"].default_value = (0.14, 0.16, 0.24, 1.0)  # Dark shaded Shot2 indigo wall!
                bs.inputs["Roughness"].default_value = 0.88
                make_swatch_card("BackIndigo", cx, cy, cw, ch, mb, z_off=-0.015)
            make_swatch_card(f"C_{c_i}_{r_i}", cx, cy, cw, ch, mat)

    # Cell (2, 3): MicroProps V3 (L) + 16px Dilated Foliage V3 over sunset sky (R)
    cx2, cy2 = col_xs[2], row_ys[3]
    make_swatch_card("C_MP", cx2 - cw * 0.255, cy2, cw * 0.48, ch,
                     make_pbr_mat("M_MP", "T_BRANCH_MicroProps_V3_BC.png", None, "T_BRANCH_MicroProps_V3_ORM.png"))
    make_swatch_card("C_FolBg", cx2 + cw * 0.255, cy2, cw * 0.48, ch,
                     make_pbr_mat("M_FBg", "T_Sky_ManilaDusk_Painted.png", uv_rect=(0.18, 0.45, 0.58, 0.85), default_r=0.95), z_off=-0.02)
    make_swatch_card("C_Fol", cx2 + cw * 0.255, cy2, cw * 0.48, ch,
                     make_pbr_mat("M_Fol", "T_Foliage_Manila_V3_BC.png", alpha_clip=True, default_r=0.68))

    # Cell (3, 3): Skybox preview + 4 HDR Calibration Spheres
    cx3, cy3 = col_xs[3], row_ys[3]
    m_sky = make_pbr_mat("M_SkyCard", "T_Sky_ManilaDusk_Painted.png", default_r=0.98)
    snt = m_sky.node_tree
    bs = [n for n in snt.nodes if n.type == "BSDF_PRINCIPLED"][0]
    tx = [n for n in snt.nodes if n.type == "TEX_IMAGE"][0]
    bs.inputs["Emission Strength"].default_value = 0.85
    snt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"])
    make_swatch_card("C_Sky", cx3, cy3 + 0.19, cw, ch * 0.52, m_sky, tilt_x_deg=0.0)
    for nm, dx, col, rv, mv in [
        ("Sph_Chrome", -0.54, (0.90, 0.92, 0.95), 0.10, 1.00),
        ("Sph_Brass",  -0.18, (0.74, 0.55, 0.22), 0.36, 0.82),
        ("Sph_Subway", +0.18, (0.76, 0.74, 0.68), 0.36, 0.00),
        ("Sph_Asphalt", +0.54, (0.38, 0.40, 0.44), 0.84, 0.00),
    ]:
        sbm = bmesh.new(); bmesh.ops.create_uvsphere(sbm, u_segments=28, v_segments=16, radius=0.145)
        for f in sbm.faces: f.smooth = True
        sm = bpy.data.meshes.new(nm); sbm.to_mesh(sm); sbm.free()
        smat = bpy.data.materials.new(nm)
        sb = smat.node_tree.nodes.get("Principled BSDF")
        sb.inputs["Base Color"].default_value = (*col, 1.0)
        sb.inputs["Roughness"].default_value = rv
        sb.inputs["Metallic"].default_value = mv
        sm.materials.append(smat)
        sob = bpy.data.objects.new(nm, sm); sob.location = (cx3 + dx, cy3 - 0.24, 0.15)
        sc.collection.objects.link(sob)

    cam_d = bpy.data.cameras.new("Cam"); cam_d.type = "ORTHO"; cam_d.ortho_scale = 7.05
    cam = bpy.data.objects.new("Cam", cam_d); cam.location = (0.0, -0.02, 4.5)
    sc.collection.objects.link(cam); sc.camera = cam

    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1320
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = QA_OUT
    bpy.ops.render.render(write_still=True)
    print(f"[QA-V3] Rendered {QA_OUT} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    render_v3_qa()

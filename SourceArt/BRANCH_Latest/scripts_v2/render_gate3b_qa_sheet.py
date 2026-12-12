r"""
BRANCH V2 Gate 3B — 12-Panel Multi-Angle Manila Golden-Hour Visual QA Contact Sheet Renderer.

Imports our actual saved V2 .blend / FBX hero assets with real Textures_V2 PBR (BC + OpenGL N + ORM!)
under low 25-deg Manila golden-hour key light (#FFB97A) + twilight lavender-indigo fill (#565D86),
renders 12 crisp panels via Blender 5.3 EEVEE (zero OptiX collision!), and stitches them with labels into:
  C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v2_gate3b_hero_props_qa.png
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import v2_hero_common as vc  # noqa: E402

TMP_PANELS_DIR = os.path.join(vc.SCRATCH_DIR, "gate3b_panels")
OUT_SHEET = os.path.join(vc.SCRATCH_DIR, "v2_gate3b_hero_props_qa.png")


def setup_manila_sunset_stage(tile_w=512, tile_h=384, add_floor=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = tile_w
    sc.render.resolution_y = tile_h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    sc.view_settings.exposure = 0.25

    # Manila Golden-Hour Dusk World (uses painted HDR cubemap if present!)
    w = bpy.data.worlds.new("ManilaSunsetQA")
    nt = w.node_tree
    nt.nodes.clear()
    out_w = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    hdr_path = os.path.join(vc.TEX_V2_DIR, "T_Cubemap_ManilaSunset_HDR.exr")
    if os.path.exists(hdr_path):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        img = bpy.data.images.load(hdr_path, check_existing=True)
        env.image = img
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.90
    else:
        bg.inputs["Color"].default_value = (0.36, 0.38, 0.56, 1.0)
        bg.inputs["Strength"].default_value = 0.85
    nt.links.new(bg.outputs["Background"], out_w.inputs["Surface"])
    sc.world = w

    # Low 25-deg Warm Manila Golden-Hour Key Sun (#FFB97A)
    sun_d = bpy.data.lights.new("Sun_ManilaDusk", "SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.74, 0.48)
    sun_d.angle = math.radians(2.5)
    sun_o = bpy.data.objects.new("Sun_ManilaDusk", sun_d)
    sc.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(64.0), 0.0, math.radians(-38.0)), "XYZ")

    # Subtle Cool Twilight Rim Fill
    fill_d = bpy.data.lights.new("Fill_Twilight", "SUN")
    fill_d.energy = 0.9
    fill_d.color = (0.48, 0.54, 0.86)
    fill_o = bpy.data.objects.new("Fill_Twilight", fill_d)
    sc.collection.objects.link(fill_o)
    fill_o.rotation_euler = Euler((math.radians(52.0), 0.0, math.radians(142.0)), "XYZ")

    # Neutral warm-grey Manila studio ground disc
    if add_floor:
        bpy.ops.mesh.primitive_plane_add(size=120.0, location=(0.0, 0.0, -0.004))
        fl = bpy.context.active_object
        fl.name = "__QAFloor"
        fm = bpy.data.materials.new("__QAFloorMat")
        bsdf = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.30, 0.29, 0.31, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.82
        fl.data.materials.append(fm)

    cam_d = bpy.data.cameras.new("QACam")
    cam_d.lens = 42.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 1000.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o
    return sc, cam_o


def append_blend_meshes(blend_filename, offset=(0.0, 0.0, 0.0), rot_z_deg=0.0):
    """Append all non-UCX render meshes from Blends_V2/<blend_filename> cleanly with textures reloaded."""
    bpath = os.path.join(vc.BLEND_V2_DIR, blend_filename)
    assert os.path.exists(bpath), f"Missing blend: {bpath}"
    with bpy.data.libraries.load(bpath, link=False) as (data_from, data_to):
        data_to.objects = [n for n in data_from.objects if not n.startswith("UCX_")]

    loaded = []
    for o in data_to.objects:
        if o is None or o.type != "MESH":
            continue
        bpy.context.scene.collection.objects.link(o)
        o.location = Vector(o.location) + Vector(offset)
        if abs(rot_z_deg) > 1e-4:
            o.rotation_euler.z += math.radians(rot_z_deg)
        # Ensure all textures in material node trees are linked to live Textures_V2 files on disk!
        for slot in o.material_slots:
            if slot.material and slot.material.node_tree:
                for node in slot.material.node_tree.nodes:
                    if node.type == "TEX_IMAGE" and node.image is not None:
                        fname = os.path.basename(node.image.filepath or node.image.name)
                        disk_p = os.path.join(vc.TEX_V2_DIR, fname)
                        if os.path.exists(disk_p):
                            node.image.filepath = disk_p
                            node.image.reload()
        loaded.append(o)
    return loaded


def aim_camera(cam_o, target_objs, azim_deg, elev_deg, dist_mult=1.55, override_cam=None, override_target=None):
    bpy.context.view_layer.update()
    if override_cam is not None and override_target is not None:
        cam_o.location = Vector(override_cam)
        direction = Vector(override_target) - cam_o.location
        cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return

    pts = []
    for o in target_objs:
        mw = o.matrix_world
        pts.extend([mw @ Vector(c) for c in o.bound_box])
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = 0.5 * (mn + mx)
    radius = max(0.35, 0.5 * (mx - mn).length)

    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    dist = radius * dist_mult * 1.35
    cam_pos = center + Vector((
        dist * math.cos(el) * math.sin(az),
        -dist * math.cos(el) * math.cos(az),
        dist * math.sin(el),
    ))
    cam_o.location = cam_pos
    direction = center - cam_pos
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render_panel(panel_idx, title, setup_fn):
    os.makedirs(TMP_PANELS_DIR, exist_ok=True)
    add_floor = (panel_idx != 12)
    sc, cam_o = setup_manila_sunset_stage(tile_w=512, tile_h=384, add_floor=add_floor)
    setup_fn(sc, cam_o)
    out_p = os.path.join(TMP_PANELS_DIR, f"panel_{panel_idx:02d}.png")
    sc.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    return (panel_idx, title, out_p)


def main():
    panels = []

    # Panel 1: Sarao Jeepney — 3/4 Front (full nose, 3 chrome horses, 7-slat grille, bumper, placard!)
    def p01(sc, cam):
        obs = append_blend_meshes("SM_Hero_Jeepney_Sarao.blend")
        aim_camera(cam, obs, azim_deg=-38, elev_deg=17, dist_mult=1.52)
    panels.append(render_panel(1, "1. SARAO JEEPNEY (3/4 FRONT | 6.1x1.85x2.40m)", p01))

    # Panel 2: Sarao Jeepney — 3/4 Rear (open U-archway, twin grab-poles, facing benches, step!)
    def p02(sc, cam):
        obs = append_blend_meshes("SM_Hero_Jeepney_Sarao.blend")
        aim_camera(cam, obs, azim_deg=142, elev_deg=16, dist_mult=1.52)
    panels.append(render_panel(2, "2. SARAO JEEPNEY (3/4 REAR ARCH & BENCHES)", p02))

    # Panel 3: 1896 Tranvia — 3/4 Bow Front (ZERO PICKUP HOOD! brass lamp, ESCOLTA header, cowcatcher!)
    def p03(sc, cam):
        obs = append_blend_meshes("SM_Hero_Tranvia_1896.blend")
        aim_camera(cam, obs, azim_deg=-34, elev_deg=17, dist_mult=1.55)
    panels.append(render_panel(3, "3. 1896 TRANVIA (3/4 BOW | 6.4x2.15x3.05m)", p03))

    # Panel 4: 1896 Tranvia — Side Profile (right-way-round 1896 crest, 6 arched windows, twin bogies!)
    def p04(sc, cam):
        obs = append_blend_meshes("SM_Hero_Tranvia_1896.blend")
        aim_camera(cam, obs, azim_deg=-82, elev_deg=10, dist_mult=1.55)
    panels.append(render_panel(4, "4. 1896 TRANVIA (SIDE PROFILE & BOGIES)", p04))

    # Panel 5: Binondo Earthquake Baroque Church + 24m 5-Tier Octagonal Bell Tower
    def p05(sc, cam):
        o1 = append_blend_meshes("SM_Landmark_BinondoChurch_Facade.blend", offset=(-4.5, 0.0, 0.0))
        o2 = append_blend_meshes("SM_Landmark_BinondoBellTower_24m.blend", offset=(7.5, 1.5, 0.0))
        aim_camera(cam, o1 + o2, azim_deg=-24, elev_deg=15, dist_mult=1.65)
    panels.append(render_panel(5, "5. BINONDO CHURCH + 24m 5-TIER BELL TOWER", p05))

    # Panel 6: A Site Baroque Tiered Stone Fountain (0.85m Rim + 2.55m Spire)
    def p06(sc, cam):
        obs = append_blend_meshes("SM_Landmark_BaroqueFountain_A.blend")
        aim_camera(cam, obs, azim_deg=-32, elev_deg=22, dist_mult=1.25)
    panels.append(render_panel(6, "6. A SITE BAROQUE FOUNTAIN (0.85m / 2.55m)", p06))

    # Panel 7: B Site L-Pocket Ticket Kiosk (2.60m + 0.85m Turnstile) & Mid Octagonal Kiosk (2.55m)
    def p07(sc, cam):
        o1 = append_blend_meshes("SM_Cover_B_TicketKiosk_L_2p60m.blend", offset=(-2.4, 0.0, 0.0))
        o2 = append_blend_meshes("SM_Cover_Mid_OctagonalKiosk_2p55m.blend", offset=(2.5, 0.0, 0.0))
        aim_camera(cam, o1 + o2, azim_deg=-25, elev_deg=22, dist_mult=1.20)
    panels.append(render_panel(7, "7. B TICKET KIOSK (2.60m) + MID KIOSK (2.55m)", p07))

    # Panel 8: A Site Cargo Stack (2.45m), Colonial Kiosk (2.45m) & Crouch Covers (0.85m!)
    def p08(sc, cam):
        o1 = append_blend_meshes("SM_Cover_A_CargoStack_2p45m.blend", offset=(-2.8, 0.6, 0.0))
        o2 = append_blend_meshes("SM_Cover_A_ColonialKiosk_2p45m.blend", offset=(1.6, 0.8, 0.0))
        o3 = append_blend_meshes("SM_Cover_Crouch_Planter_0p85m.blend", offset=(-1.2, -1.8, 0.0))
        o4 = append_blend_meshes("SM_Cover_Crouch_DPWHBarrier_0p85m.blend", offset=(1.8, -1.8, 0.0))
        aim_camera(cam, o1 + o2 + o3 + o4, azim_deg=-22, elev_deg=22, dist_mult=1.18)
    panels.append(render_panel(8, "8. A CARGO/KIOSK (2.45m) & CROUCH COVERS (0.85m)", p08))

    # Panel 9: Authentic Manila Micro-Vignette Props Diorama
    def p09(sc, cam):
        obs = []
        obs += append_blend_meshes("SM_Prop_MeralcoPole_10m.blend", offset=(-3.5, 1.5, 0.0))
        obs += append_blend_meshes("SM_Prop_HeritageLamp_1896.blend", offset=(-1.4, 1.2, 0.0))
        obs += append_blend_meshes("SM_Prop_CapizFarol_Hanging.blend", offset=(-0.2, 0.2, 2.2))
        obs += append_blend_meshes("SM_Prop_KarinderyaEscaparate.blend", offset=(0.6, 0.0, 0.0))
        obs += append_blend_meshes("SM_Prop_MonoblocStack.blend", offset=(1.9, -0.3, 0.0))
        obs += append_blend_meshes("SM_Prop_SodaCrateStack.blend", offset=(2.8, -0.2, 0.0))
        obs += append_blend_meshes("SM_Prop_ImprentaBarrels.blend", offset=(-2.1, -0.4, 0.0))
        obs += append_blend_meshes("SM_Prop_WindowAC_Caged.blend", offset=(0.8, 1.4, 2.4))
        obs += append_blend_meshes("SM_Prop_TrapalCanopy_Blue.blend", offset=(3.2, 1.6, 2.5))
        aim_camera(cam, obs, azim_deg=-18, elev_deg=18, dist_mult=1.08,
                   override_cam=(0.2, -8.8, 3.2), override_target=(0.2, 0.6, 2.1))
    panels.append(render_panel(9, "9. MANILA MICRO-VIGNETTES (POLE/LAMP/AC/ESCAPARATE)", p09))

    # Panel 10: 3D Framed Signage Kit + Weathering Decal Cards
    def p10(sc, cam):
        o1 = append_blend_meshes("SM_Prop_SignBoard_3D_Kit.blend", offset=(-12.5, 2.0, 1.5))
        o2 = append_blend_meshes("SM_Decal_Cards_V2.blend", offset=(-13.0, -2.0, 0.05))
        aim_camera(cam, o1 + o2, azim_deg=0, elev_deg=24, dist_mult=1.1,
                   override_cam=(0.5, -16.5, 5.2), override_target=(0.5, 0.2, 1.2))
    panels.append(render_panel(10, "10. 3D FRAMED SIGNAGE KIT & OFFSET DECAL CARDS", p10))

    # Panel 11: Spherical-Normal Leaf-Card Manila Foliage Trio (ZERO N64 Crystals!)
    def p11(sc, cam):
        o1 = append_blend_meshes("SM_Foliage_ManilaMango_V2.blend", offset=(-2.8, 0.0, 0.0))
        o2 = append_blend_meshes("SM_Foliage_PalmCluster_V2.blend", offset=(2.7, 0.2, 0.0))
        o3 = append_blend_meshes("SM_Foliage_BougainvilleaPaso_V2.blend", offset=(0.0, -1.6, 0.0))
        aim_camera(cam, o1 + o2 + o3, azim_deg=-16, elev_deg=14, dist_mult=1.48)
    panels.append(render_panel(11, "11. SPHERICAL-NORMAL LEAF FOLIAGE (MANGO/PALM/PASO)", p11))

    # Panel 12: Golden Manila Bay & Slender Makati/Binondo Skyline Vista
    def p12(sc, cam):
        obs = append_blend_meshes("SM_Vista_ManilaBay_Skyline_V2.blend")
        cam.data.lens = 28.0
        # Elevated golden-hour overlook looking NE across gleaming Manila Bay toward Makati skyline!
        aim_camera(cam, obs, azim_deg=0, elev_deg=0,
                   override_cam=(-12.0, -18.0, 34.0), override_target=(210.0, 200.0, 14.0))
    panels.append(render_panel(12, "12. MANILA BAY WATER & SLENDER SKYLINE VISTA", p12))

    # Write manifest for Pillow stitching with crisp text headers
    manifest_path = os.path.join(TMP_PANELS_DIR, "panels_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(panels, f, indent=2)
    print("@@PANELS@@" + manifest_path)


if __name__ == "__main__":
    main()

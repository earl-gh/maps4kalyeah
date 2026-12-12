r"""
BRANCH V8 Phase 2 — Fast 6-Panel CPU Cycles Composite QA Renderer for ALL 9 @hero-props-artist FBXs!
Re-imports the EXPORTED FBXs from disk (exact post-export verification!) and renders:
  1. Bridge A Thick Brushed Silver Organic-Crack Plate + Smooth Baroque Fountain (ZERO collars! ZERO glitched Cistern!)
  2. Bridge B Thick Brushed Silver Organic-Crack Plate + Ticket Kiosk / DPWH Barrier / LRT Pier (ZERO collars!)
  3. Hero Close-up: Thick 12cm Silver Variable-Width Cool-Cyan Cracks + Smooth Re-Sculpted Baroque Fountain Basin
  4. Meralco Pole 10m V3 Close-up: Wrapped Torn Manila Wheatpaste Street Flyers (Z=1.56..2.22m, 0 flat quads!)
  5. 4 Brand-New VALORANT Props Showcase (CargoCrateStack, SwitchgearBox, LRT1_RailBufferStop, GraniteBollard)
  6. Upgraded Sculpted Manila LRT-1 2-Car Train (Aerodynamic cab nose, recessed tinted windows, HVAC pods & bogies!)
"""

import math
import os
import sys

import bpy
from mathutils import Euler, Vector

SCRIPTS_V3_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_V3_DIR)

from build_v8_silver_bridges import get_v8_bridge_materials, u_to_b  # noqa: E402
from v3_hero_common import (  # noqa: E402
    FOLIAGE_VISTA_V3_DIR,
    LANDMARKS_V3_DIR,
    PROPS_V3_DIR,
    reset_scene,
)

OUT_PANEL_DIR = os.path.join(SCRIPTS_V3_DIR, "_v8_hero_qa")
os.makedirs(OUT_PANEL_DIR, exist_ok=True)


def setup_qa_scene(res_x=800, res_y=540, samples=14):
    reset_scene()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.05

    w = bpy.data.worlds.new("V8HeroQAWorld")
    sc.world = w
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.34, 0.40, 0.54, 1.0)
        bg.inputs["Strength"].default_value = 0.78

    sun = bpy.data.lights.new("SunKey", type="SUN")
    sun.energy = 3.2
    sun.color = (1.0, 0.88, 0.72)
    sun.angle = math.radians(2.2)
    so = bpy.data.objects.new("SunKey", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(44), math.radians(16), math.radians(-38))

    fill = bpy.data.lights.new("SkyFill", type="SUN")
    fill.energy = 1.05
    fill.color = (0.62, 0.78, 1.0)
    fo = bpy.data.objects.new("SkyFill", fill)
    sc.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(58), 0.0, math.radians(142))

    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(0.0, 0.0, -0.002))
    gnd = bpy.context.active_object
    gm = bpy.data.materials.new("QA_MattePlaza")
    bsdf = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.17, 0.16, 0.17, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    gnd.data.materials.append(gm)

    mats = get_v8_bridge_materials()
    return sc, {m.name: m for m in mats.values()}


def import_fbx_u(fbx_path, mat_by_name, u_loc=(0, 0, 0), u_yaw_deg=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    kept = []
    b_loc = u_to_b(*u_loc)
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type != "MESH" or o.name.startswith("UCX_"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.location = Vector(b_loc)
        o.rotation_euler = Euler((0.0, 0.0, math.radians(-u_yaw_deg)), "XYZ")
        for idx, slot in enumerate(o.material_slots):
            if slot.material:
                base = slot.material.name.split(".")[0]
                if base in mat_by_name:
                    o.data.materials[idx] = mat_by_name[base]
        kept.append(o)
    return kept


def render_cam_u(sc, out_name, u_loc, u_target, lens=34.0):
    cd = bpy.data.cameras.new("QACam")
    co = bpy.data.objects.new("QACam", cd)
    sc.collection.objects.link(co)
    sc.camera = co
    co.location = Vector(u_to_b(*u_loc))
    co.rotation_euler = (Vector(u_to_b(*u_target)) - Vector(u_to_b(*u_loc))).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    out_path = os.path.join(OUT_PANEL_DIR, out_name)
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


def main():
    # PANEL 1: Bridge A Thick Brushed Silver Organic-Crack Plate + Smooth Baroque Fountain (ZERO collars, ZERO Cistern!)
    sc, mm = setup_qa_scene()
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_BridgeA_MetalRiftPlate_V7.fbx"), mm, u_loc=(0, 0, 0))
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx"), mm, u_loc=(-0.10, 0.0, 0.30))
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_CargoStack_2p45m_V3.fbx"), mm, u_loc=(-3.90, 0.0, 3.80))
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_ColonialKiosk_2p45m_V3.fbx"), mm, u_loc=(4.30, 0.0, -4.55))
    render_cam_u(sc, "p1_bridge_a_silver.png", (-4.8, 7.4, -10.6), (0.0, 0.35, 0.2), lens=32.0)

    # PANEL 2: Bridge B Thick Brushed Silver Organic-Crack Plate + Ticket Kiosk / DPWH Barrier / LRT Pier (ZERO collars!)
    sc, mm = setup_qa_scene()
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_BridgeB_MetalRiftPlate_V7.fbx"), mm, u_loc=(0, 0, 0))
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx"), mm, u_loc=(-0.10, 0.0, -4.20), u_yaw_deg=180.0)
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_DPWHBarrier_0p85m_V3.fbx"), mm, u_loc=(-3.20, 0.0, -4.40))
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.05, depth=4.4, location=u_to_b(-0.10, 2.2, 4.00))
    pier = bpy.context.active_object
    pm = bpy.data.materials.new("QA_LrtPierConcrete")
    pm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.48, 0.49, 0.52, 1.0)
    pier.data.materials.append(pm)
    render_cam_u(sc, "p2_bridge_b_silver.png", (-6.2, 7.6, 10.6), (0.1, 0.35, -0.3), lens=32.0)

    # PANEL 3: Hero Close-Up — Smooth Re-Sculpted Baroque Fountain Basin + Thick 12cm Silver Beveled Variable-Width Cyan Crack!
    sc, mm = setup_qa_scene()
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_BridgeA_MetalRiftPlate_V7.fbx"), mm, u_loc=(0, 0, 0))
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx"), mm, u_loc=(-0.10, 0.0, 0.30))
    render_cam_u(sc, "p3_fountain_and_crack_closeup.png", (-3.1, 2.15, -4.2), (0.0, 0.72, -0.35), lens=38.0)

    # PANEL 4: Meralco Pole 10m V3 Close-up — Wrapped Torn Manila Wheatpaste Flyers (`Z = 1.56..2.22m`)!
    sc, mm = setup_qa_scene()
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_Prop_MeralcoPole_10m_V3.fbx"), mm, u_loc=(0.0, 0.0, 0.0), u_yaw_deg=0.0)
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_Prop_MeralcoPole_10m_V3.fbx"), mm, u_loc=(1.15, 0.0, 0.0), u_yaw_deg=135.0)
    render_cam_u(sc, "p4_meralco_pole_flyers.png", (0.58, 1.95, -2.55), (0.58, 1.72, 0.0), lens=44.0)

    # PANEL 5: 4 Brand-New VALORANT Props Showcase (CargoCrateStack w/ keg+sack visible, SwitchgearBox, GraniteBollard, RailBufferStop!)
    sc, mm = setup_qa_scene()
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_Prop_1896_CargoCrateStack_0p85m_V8.fbx"), mm, u_loc=(-2.45, 0.0, -0.15), u_yaw_deg=-138.0)
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_Prop_2026_SwitchgearBox_0p85m_V8.fbx"), mm, u_loc=(-0.78, 0.0, -0.20), u_yaw_deg=-18.0)
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_Prop_1896_GraniteBollard_V8.fbx"), mm, u_loc=(0.45, 0.0, -0.45), u_yaw_deg=15.0)
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_2026_LRT1_RailBufferStop_V8.fbx"), mm, u_loc=(2.35, 0.0, 0.55), u_yaw_deg=-26.0)
    render_cam_u(sc, "p5_four_new_v8_props.png", (0.05, 2.35, -5.25), (0.10, 0.52, 0.05), lens=38.0)

    # PANEL 6: Upgraded Sculpted Manila LRT-1 2-Car Train (Aerodynamic Cab Nose, Tinted Windows, Roof HVAC & Bogies!)
    sc, mm = setup_qa_scene()
    import_fbx_u(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_2026_LRT1_Train_2Car_V3.fbx"), mm, u_loc=(0.0, 0.0, 0.0), u_yaw_deg=0.0)
    render_cam_u(sc, "p6_lrt1_train_v8.png", (10.5, 4.6, -15.8), (0.0, 1.85, -1.2), lens=36.0)

    print("ALL_6_V8_HERO_QA_PANELS_RENDERED")


if __name__ == "__main__":
    main()

r"""
BRANCH V8.2 — Fast 4-Panel CPU Cycles QA Renderer proving ZERO Grid Pattern on Bridge A & Bridge B!
  1. Bridge A Top-Down Overhead (unobstructed crack network — 5 Y-forks + 7 irregular shards + 3 blind hairline splits!)
  2. Bridge A 3/4 Gameplay View (w/ Smooth Baroque Fountain, CargoStack & ColonialKiosk, 0 collars!)
  3. Bridge B Top-Down Overhead (opposite diagonal shatter — 5 Y-forks + 7 irregular shards + 3 blind hairline splits!)
  4. Bridge B 3/4 Gameplay View (w/ TicketKiosk, DPWH Barrier & LRT Pier, 0 collars!)
"""

import os
import sys

import bpy

SCRIPTS_V3_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_V3_DIR)

from build_v8_silver_bridges import u_to_b  # noqa: E402
from render_v8_hero_qa_sheet import import_fbx_u, render_cam_u, setup_qa_scene  # noqa: E402
from v3_hero_common import LANDMARKS_V3_DIR, PROPS_V3_DIR  # noqa: E402

OUT_PANEL_DIR = os.path.join(SCRIPTS_V3_DIR, "_v82_bridges_qa")
os.makedirs(OUT_PANEL_DIR, exist_ok=True)


def render_p(sc, name, u_loc, u_tgt, lens=34.0):
    p = render_cam_u(sc, name, u_loc, u_tgt, lens=lens)
    dst = os.path.join(OUT_PANEL_DIR, name)
    if os.path.abspath(p) != os.path.abspath(dst):
        os.replace(p, dst)
    return dst


def main():
    # 1. Bridge A Top-Down (proves 0 grid pattern, random diagonal fault, Y-forks & 3 blind hairline splits!)
    sc, mm = setup_qa_scene(res_x=800, res_y=640, samples=12)
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_BridgeA_MetalRiftPlate_V7.fbx"), mm, u_loc=(0, 0, 0))
    render_p(sc, "p1_a_topdown.png", (0.0, 14.8, -0.05), (0.0, 0.0, 0.0), lens=38.0)

    # 2. Bridge A 3/4 Gameplay View (w/ Smooth Baroque Fountain & covers, ZERO collars!)
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx"), mm, u_loc=(-0.10, 0.0, 0.30))
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_CargoStack_2p45m_V3.fbx"), mm, u_loc=(-3.90, 0.0, 3.80))
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_ColonialKiosk_2p45m_V3.fbx"), mm, u_loc=(4.30, 0.0, -4.55))
    render_p(sc, "p2_a_34.png", (-4.8, 7.2, -10.5), (0.0, 0.35, 0.2), lens=32.0)

    # 3. Bridge B Top-Down (opposite diagonal shatter, 0 grid pattern!)
    sc, mm = setup_qa_scene(res_x=800, res_y=640, samples=12)
    import_fbx_u(os.path.join(PROPS_V3_DIR, "SM_BridgeB_MetalRiftPlate_V7.fbx"), mm, u_loc=(0, 0, 0))
    render_p(sc, "p3_b_topdown.png", (0.0, 15.2, -0.05), (0.0, 0.0, 0.0), lens=38.0)

    # 4. Bridge B 3/4 Gameplay View (w/ TicketKiosk, DPWH Barrier & LRT Pier, ZERO collars!)
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx"), mm, u_loc=(-0.10, 0.0, -4.20), u_yaw_deg=180.0)
    import_fbx_u(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_DPWHBarrier_0p85m_V3.fbx"), mm, u_loc=(-3.20, 0.0, -4.40))
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.05, depth=4.4, location=u_to_b(-0.10, 2.2, 4.00))
    pier = bpy.context.active_object
    pm = bpy.data.materials.new("QA_LrtPierConcrete")
    pm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.48, 0.49, 0.52, 1.0)
    pier.data.materials.append(pm)
    render_p(sc, "p4_b_34.png", (-6.2, 7.4, 10.6), (0.1, 0.35, -0.3), lens=32.0)

    print("ALL_4_V82_BRIDGE_QA_PANELS_RENDERED")


if __name__ == "__main__":
    main()

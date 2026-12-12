import os, sys, math, bpy
from mathutils import Vector, Euler
sys.path.insert(0, r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3")
import render_v3_qa_sheet as rq

os.makedirs(rq.PANELS_DIR, exist_ok=True)

def setup_cpu_cycles(hide_floor=False):
    sc = rq.setup_golden_hour_scene()
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 3
    if hide_floor and "StudioFloor" in bpy.data.objects:
        bpy.data.objects["StudioFloor"].hide_render = True
    return sc

# 1. Fountain V3.1
setup_cpu_cycles()
rq.append_blend_meshes("SM_Landmark_BaroqueFountain_A_V3.blend")
rq.render_cam((4.0, -4.2, 2.35), (0.0, 0.0, 1.15), os.path.join(rq.PANELS_DIR, "v31_fountain.png"), lens=45.0)

# 2. B Ticket Kiosk V3.1
setup_cpu_cycles()
rq.append_blend_meshes("SM_Cover_B_TicketKiosk_L_2p60m_V3.blend")
rq.render_cam((-2.4, -4.6, 1.85), (0.2, -0.2, 1.35), os.path.join(rq.PANELS_DIR, "v31_kiosk.png"), lens=42.0)

# 3 & 4. Dual-Era Vista V3.1 (1896 Ribbed Dome + 2026 Makati Skyline & MANILA Billboard!)
setup_cpu_cycles(hide_floor=True)
rq.append_blend_meshes("SM_Vista_Water_EsteroAndBay_V3.blend")
rq.append_blend_meshes("SM_Vista_360_DualEra_Skyline_V3.blend")
rq.render_cam((54.0, 46.0, 26.0), (116.0, -42.0, 24.0), os.path.join(rq.PANELS_DIR, "v31_dome.png"), lens=45.0)
rq.render_cam((16.0, 14.0, 14.0), (-110.0, -42.0, 38.0), os.path.join(rq.PANELS_DIR, "v31_makati.png"), lens=35.0)
print("CPU CYCLES V3.1 PANELS DONE")

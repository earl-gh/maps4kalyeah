r"""
BRANCH V5 Perfection — 6-Panel CPU Cycles Visual Proof Sheet (Blender 5.3.1, --threads 4).

Renders 6 targeted QA panels directly from the exported Unity V5 FBXs with live Textures_V3/ PBR materials:
  1. Calibrated Landmarks V5 (Binondo Church + Bell Tower + Fountain: world-planar masonry, banded doors, Rose Oculus!)
  2. Vista Water & Manila City Ground Skirt Aerial Proof (West Bay + North Estero ONLY, solid ground under North/East/SE!)
  3. Grounded V5 Street Props (Flush Meralco coil, Z=0 Downspout splash block, Trapal posts, Bottle crates, Banner!)
  4. Calibrated Covers & L300 Van (3-band L300 rolap, 2.40m Yero OctagonalKiosk, 2x2 CargoStack, lit TicketKiosk!)
  5. NEW V5 1896 Blind-Arch Dressing (ShopfrontArchInsert_Lit, ColonialAwning_Canvas, clean-bark BaleteRoots!)
  6. NEW V5 2026 Rooftop & Underpass Dressing (ACRack_Laundry, TankCradle, Underpass_DisplayNiche_Light!)
"""

import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_v4_hero_qa import _import_fbx_clean, _render_cam, _setup_cycles_scene  # noqa: E402
from v3_hero_common import (  # noqa: E402
    FOLIAGE_VISTA_V3_DIR,
    LANDMARKS_V3_DIR,
    PROPS_V3_DIR,
    SCRIPTS_V3_DIR,
)

TMP_V5_DIR = os.path.join(SCRIPTS_V3_DIR, "_v5_qa_panels")


def render_v5_panels():
    os.makedirs(TMP_V5_DIR, exist_ok=True)
    panels = []

    # 1. Calibrated Landmarks V5 (Binondo Church + Bell Tower + Baroque Fountain — ZERO trim stretch!)
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 18
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoChurch_Facade_V3.fbx"), mats, loc=(0.0, 4.0, 0.0))
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoBellTower_26m_V3.fbx"), mats, loc=(-13.2, 5.0, 0.0))
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx"), mats, loc=(1.5, -6.5, 0.0))
    p1 = os.path.join(TMP_V5_DIR, "v5_p1_landmarks_calibrated.png")
    _render_cam(sc, (-7.5, -18.5, 5.2), (-2.2, 1.5, 6.2), 34.0, p1)
    panels.append(("1. Landmarks V5 (World-Planar Masonry, Rose Glow, Smooth Fountain)", p1))

    # 2. Vista Water & Manila City Ground Skirt Aerial Proof (North=+Z_U=-Y_B, West=-X_U=+X_B!)
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 14
    fl = bpy.data.objects.get("QA_StageFloor")
    if fl:
        fl.hide_render = True
    _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_360_DualEra_Skyline_V3.fbx"), mats)
    _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_Water_EsteroAndBay_V3.fbx"), mats)
    p2 = os.path.join(TMP_V5_DIR, "v5_p2_vista_ground_skirt.png")
    # High aerial oblique view from Unity SE looking NW across East Makati ground skirt, Playable gap, North Estero & West Bay!
    _render_cam(sc, (-105.0, 145.0, 155.0), (15.0, -25.0, 0.0), 28.0, p2)
    panels.append(("2. Vista V5 Aerial (West Bay + North Estero ONLY, Solid City Skirt!)", p2))

    # 3. Grounded V5 Street Props (Meralco coil flush, Z=0 Downspout, Trapal posts, Soda bottles, Banner, Sastreria!)
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 18
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_Prop_TrapalCanopy_Blue_V3.fbx"), mats, loc=(-2.2, 0.4, 0.0))
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_Prop_MeralcoPole_10m_V3.fbx"), mats, loc=(0.5, 0.0, 0.0))
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_Prop_CrookedPVC_Downspout_V3.fbx"), mats, loc=(1.8, 0.2, 0.0))
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_Prop_SodaCrateStack_V3.fbx"), mats, loc=(1.3, -1.2, 0.0))
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_Prop_DrapedBanner_V4.fbx"), mats, loc=(3.8, 0.2, 2.3))
    p3 = os.path.join(TMP_V5_DIR, "v5_p3_grounded_props.png")
    _render_cam(sc, (0.6, -9.2, 2.75), (0.8, 0.0, 2.05), 35.0, p3)
    panels.append(("3. Grounded Props V5 (Trapal Posts, Flush Coil, Z=0 Spout, Bottles)", p3))

    # 4. Calibrated Covers & L300 Van (3-band rolap L300, 2.40m Yero OctagonalKiosk, 2x2 CargoStack, lit TicketKiosk!)
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 18
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_2026_ParkedDeliveryVan_L300_V4.fbx"), mats, loc=(-3.4, -0.5, 0.0), rot_z_deg=24.0)
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Mid_OctagonalKiosk_3p2m_V3.fbx"), mats, loc=(0.2, 1.4, 0.0))
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_CargoStack_2p45m_V3.fbx"), mats, loc=(3.6, -0.8, 0.0), rot_z_deg=-15.0)
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx"), mats, loc=(4.4, 3.6, 0.0), rot_z_deg=-18.0)
    p4 = os.path.join(TMP_V5_DIR, "v5_p4_covers_l300_scale.png")
    _render_cam(sc, (-1.2, -9.8, 2.95), (0.8, 0.6, 1.35), 36.0, p4)
    panels.append(("4. Scale-Calibrated V5 (L300 3-Band, 2.4m Yero, 2x2 Crates, Lit Kiosk)", p4))

    # 5. NEW V5 1896 Blind-Arch Dressing + Clean Warm-Bark Balete Roots!
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 18
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_1896_ShopfrontArchInsert_Lit_V5.fbx"), mats, loc=(-1.4, 0.0, 0.0))
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_1896_ColonialAwning_Canvas_V5.fbx"), mats, loc=(-1.4, -0.18, 2.75))
    _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Foliage_BaleteRoots_Organic_V4.fbx"), mats, loc=(1.7, 0.0, 0.0))
    p5 = os.path.join(TMP_V5_DIR, "v5_p5_new_1896_dressing.png")
    _render_cam(sc, (-0.2, -6.4, 2.15), (0.1, 0.0, 1.80), 36.0, p5)
    panels.append(("5. NEW 1896 Dressing V5 (Lit Arch Insert, Striped Awning, Clean Bark)", p5))

    # 6. NEW V5 2026 Rooftop & Quiapo Underpass Dressing!
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 18
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_2026_Rooftop_ACRack_Laundry_V5.fbx"), mats, loc=(-2.8, 0.0, 0.0))
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_2026_Rooftop_TankCradle_V5.fbx"), mats, loc=(0.5, 0.8, 0.0))
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_2026_Underpass_DisplayNiche_Light_V5.fbx"), mats, loc=(3.8, 0.4, 0.85))
    p6 = os.path.join(TMP_V5_DIR, "v5_p6_new_2026_dressing.png")
    _render_cam(sc, (0.4, -8.8, 2.65), (0.6, 0.4, 1.55), 35.0, p6)
    panels.append(("6. NEW 2026 Dressing V5 (AC+Laundry, Tank Cradle, Underpass Niche)", p6))

    print("V5_PANELS:" + "|".join(p for _, p in panels))


if __name__ == "__main__":
    render_v5_panels()

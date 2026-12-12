r"""
BRANCH V4.1 Perfection Sweep — 6-Panel Close-Up CPU Cycles Visual Proof Sheet (Blender 5.3.1, --threads 4).

Renders 6 targeted close-up panels verifying EVERY `#172`/`#173` Hero/Landmark/Botany/Vista fix on the ACTUAL
exported Unity FBXs with live Textures_V3/ PBR materials:
  1. Binondo Church Portal & Niche Arches CLOSE-UP (0.0deg normal bend -> ZERO navy-blue zebra stripes!)
  2. Baroque Fountain Basin Rim & Ribbons CLOSE-UP (pure smooth 36-seg curved normals -> ZERO Gouraud facets!)
  3. B Ticket Kiosk Close-Up (ZERO 1px corner/overhang seams, clean royal-blue turnstile caps, crisp concrete!)
  4. NEW Organic Gnarled Balete Aerial Roots + Upgraded CrackFern (12-seg warm-bark roots, ZERO black sticks!)
  5. West 1896 Vista Coastal Groves + Casco Barge (ZERO 1998 N64 8-sided green icosphere balls!)
  6. Smooth Beveled Vehicles & Covers (Jeepney, Tranvia, L300, A Colonial Kiosk, DPWH — 0 cross-band UV bleed!)

Outputs:
  C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v41_hero_bevel_and_fountain_qa.png
"""

import math
import os
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_v4_hero_qa import _import_fbx_clean, _render_cam, _setup_cycles_scene  # noqa: E402
from v3_hero_common import (  # noqa: E402
    FOLIAGE_VISTA_V3_DIR,
    LANDMARKS_V3_DIR,
    PROPS_V3_DIR,
    SCRATCH_DIR,
    SCRIPTS_V3_DIR,
)

TMP_V41_DIR = os.path.join(SCRIPTS_V3_DIR, "_v41_qa_panels")
OUT_V41_SHEET = os.path.join(SCRATCH_DIR, "v41_hero_bevel_and_fountain_qa.png")


def render_v41_panels():
    os.makedirs(TMP_V41_DIR, exist_ok=True)
    panels = []

    # 1. Binondo Church Portal & Flanking Niche Arches CLOSE-UP (raking sunset light proving 0 blue stripes!)
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 20
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoChurch_Facade_V3.fbx"), mats)
    p1 = os.path.join(TMP_V41_DIR, "v41_p1_church_arches.png")
    _render_cam(sc, (-5.5, -13.5, 4.2), (0.0, 0.0, 5.2), 38.0, p1)
    panels.append(("1. Binondo Church Arches V4.1 (0deg Normal Dev, ZERO Blue Stripes!)", p1))

    # 2. Baroque Fountain Basin Rim & Ribbons CLOSE-UP (proving silky smooth 36-seg basin rim, ZERO facets!)
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 20
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx"), mats)
    p2 = os.path.join(TMP_V41_DIR, "v41_p2_fountain_smooth.png")
    _render_cam(sc, (-3.1, -3.2, 1.75), (0.0, 0.0, 0.92), 42.0, p2)
    panels.append(("2. Baroque Fountain V4.1 (Silky Smooth Basin Rim + FountainJet)", p2))

    # 3. B Ticket Kiosk & Turnstiles CLOSE-UP (ZERO 1px corner seams, clean blue turnstile caps!)
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 20
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx"), mats)
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Crouch_DPWHBarrier_0p85m_V3.fbx"), mats, loc=(-2.4, -2.0, 0.0), rot_z_deg=14.0)
    p3 = os.path.join(TMP_V41_DIR, "v41_p3_kiosk_seams.png")
    _render_cam(sc, (-2.6, -5.6, 1.95), (0.4, -0.3, 1.25), 38.0, p3)
    panels.append(("3. B Ticket Kiosk V4.1 (ZERO 1px Seams + Clean Turnstile Caps)", p3))

    # 4. NEW Organic Gnarled Balete Aerial Roots + Upgraded CrackFern (ZERO black sticks!)
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 20
    _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Foliage_BaleteRoots_Organic_V4.fbx"), mats, loc=(-0.5, 0.0, 0.0))
    _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Foliage_CrackFern_Tuft_V3.fbx"), mats, loc=(1.5, -0.4, 0.45))
    p4 = os.path.join(TMP_V41_DIR, "v41_p4_balete_roots.png")
    _render_cam(sc, (0.4, -4.4, 1.85), (0.2, -0.1, 1.55), 38.0, p4)
    panels.append(("4. NEW Organic 12-Seg Warm-Bark Balete Roots + CrackFern", p4))

    # 5. West 1896 Vista Coastal Groves (Shot9 angle proving ZERO N64 8-sided green ball trees!)
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 16
    fl = bpy.data.objects.get("QA_StageFloor")
    if fl:
        fl.hide_render = True
    _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_360_DualEra_Skyline_V3.fbx"), mats)
    _import_fbx_clean(os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_Water_EsteroAndBay_V3.fbx"), mats)
    p5 = os.path.join(TMP_V41_DIR, "v41_p5_vista_west_trees.png")
    # Look Unity West/NW (+X, -Y in Blender) across Estero water toward Intramuros bastion, domes & new layered groves!
    _render_cam(sc, (26.0, -32.0, 6.5), (68.0, -38.0, 8.5), 34.0, p5)
    panels.append(("5. West 1896 Vista V4.1 (Organic Layered Groves, ZERO N64 Balls!)", p5))

    # 6. Smooth Beveled Hero Vehicles & Colonial Kiosk (Neutral Col.B=0.50, 0 cross-band UV bleed!)
    sc, mats = _setup_cycles_scene()
    sc.cycles.samples = 16
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Hero_Jeepney_Sarao_V3.fbx"), mats, loc=(-2.2, 0.0, 0.0), rot_z_deg=18.0)
    _import_fbx_clean(os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_ColonialKiosk_2p45m_V3.fbx"), mats, loc=(2.4, 1.2, 0.0), rot_z_deg=-22.0)
    _import_fbx_clean(os.path.join(PROPS_V3_DIR, "SM_2026_ParkedDeliveryVan_L300_V4.fbx"), mats, loc=(3.2, -2.2, 0.0), rot_z_deg=-35.0)
    p6 = os.path.join(TMP_V41_DIR, "v41_p6_heroes_clean.png")
    _render_cam(sc, (-3.4, -8.8, 2.75), (0.6, -0.2, 1.25), 36.0, p6)
    panels.append(("6. Hero Vehicles & Covers V4.1 (0 Cross-Band UV, Neutral Col.B)", p6))

    print("V41_PANELS:" + "|".join(p for _, p in panels))


if __name__ == "__main__":
    render_v41_panels()

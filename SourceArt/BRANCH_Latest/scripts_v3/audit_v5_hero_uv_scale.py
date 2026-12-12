r"""
BRANCH V5 Quantitative UV-Scale & Grounding CI Audit for ALL modified Hero/Landmark/Cover/Prop/Vista FBXs.
Imports the ACTUAL exported Unity FBXs back into Blender 5.3.1 and measures area-weighted world m/U, m/V,
texel density (px/m), and exact Z_MIN grounding!
"""

import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_hero_common import (  # noqa: E402
    FOLIAGE_VISTA_V3_DIR,
    LANDMARKS_V3_DIR,
    PROPS_V3_DIR,
    SCRIPTS_V3_DIR,
    reset_scene,
)

TARGETS = [
    os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx"),
    os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoChurch_Facade_V3.fbx"),
    os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BinondoBellTower_26m_V3.fbx"),
    os.path.join(LANDMARKS_V3_DIR, "SM_Cover_B_TicketKiosk_L_2p60m_V3.fbx"),
    os.path.join(LANDMARKS_V3_DIR, "SM_Cover_Mid_OctagonalKiosk_3p2m_V3.fbx"),
    os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_CargoStack_2p45m_V3.fbx"),
    os.path.join(LANDMARKS_V3_DIR, "SM_Cover_A_ColonialKiosk_2p45m_V3.fbx"),
    os.path.join(PROPS_V3_DIR, "SM_2026_ParkedDeliveryVan_L300_V4.fbx"),
    os.path.join(PROPS_V3_DIR, "SM_Prop_MeralcoPole_10m_V3.fbx"),
    os.path.join(PROPS_V3_DIR, "SM_Prop_CrookedPVC_Downspout_V3.fbx"),
    os.path.join(PROPS_V3_DIR, "SM_Prop_TrapalCanopy_Blue_V3.fbx"),
    os.path.join(PROPS_V3_DIR, "SM_1896_ShopfrontArchInsert_Lit_V5.fbx"),
    os.path.join(PROPS_V3_DIR, "SM_1896_ColonialAwning_Canvas_V5.fbx"),
    os.path.join(PROPS_V3_DIR, "SM_2026_Rooftop_ACRack_Laundry_V5.fbx"),
    os.path.join(PROPS_V3_DIR, "SM_2026_Rooftop_TankCradle_V5.fbx"),
    os.path.join(PROPS_V3_DIR, "SM_2026_Underpass_DisplayNiche_Light_V5.fbx"),
    os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Foliage_BaleteRoots_Organic_V4.fbx"),
    os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_Water_EsteroAndBay_V3.fbx"),
]

# Expected authored V-band heights on 4.0m trim boards
TRIM1896_H = {
    "stone": (0.00, 0.16, 0.64),
    "moldura_zocalo": (0.32, 0.44, 0.48),
    "narra": (0.44, 0.58, 0.56),
    "capiz_ventanilla": (0.58, 0.74, 0.64),
    "terracotta_teja": (0.74, 0.88, 0.56),
}
TRIM2026_H = {
    "curb_yb": (0.00, 0.09, 0.36),
    "rolap_steel": (0.46, 0.60, 0.56),
    "lrt_fascia": (0.74, 0.85, 0.44),
}


def measure_fbx(path):
    reset_scene()
    bpy.ops.import_scene.fbx(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("UCX_")]
    stats = {}
    z_min_all = 1e9
    z_max_all = -1e9
    total_tris = 0

    for ob in meshes:
        me = ob.data
        mw = ob.matrix_world
        uv_l = me.uv_layers.active.data if me.uv_layers.active else None
        for v in me.vertices:
            w = mw @ v.co
            z_min_all = min(z_min_all, w.z)
            z_max_all = max(z_max_all, w.z)
        total_tris += sum(max(1, len(p.vertices) - 2) for p in me.polygons)
        if not uv_l:
            continue
        for poly in me.polygons:
            mname = me.materials[poly.material_index].name.split(".")[0] if poly.material_index < len(me.materials) and me.materials[poly.material_index] else "NONE"
            pts = [mw @ me.vertices[me.loops[li].vertex_index].co for li in poly.loop_indices]
            uvs = [uv_l[li].uv for li in poly.loop_indices]
            if len(pts) < 3:
                continue
            p0, p1, p2 = pts[0], pts[1], pts[2]
            e1, e2 = p1 - p0, p2 - p0
            area = 0.5 * e1.cross(e2).length
            if area < 0.02:
                continue
            du1, dv1 = uvs[1].x - uvs[0].x, uvs[1].y - uvs[0].y
            du2, dv2 = uvs[2].x - uvs[0].x, uvs[2].y - uvs[0].y
            det = du1 * dv2 - du2 * dv1
            if abs(det) < 1e-7:
                continue
            dPdu = (e1 * dv2 - e2 * dv1) / det
            dPdv = (-e1 * du2 + e2 * du1) / det
            m_per_u = dPdu.length
            m_per_v = dPdv.length
            # Tag trim band if Trim1896 or Trim2026
            v_avg = sum(uv.y for uv in uvs) / len(uvs)
            key = mname
            if mname == "M_BRANCH_Trim1896_V3":
                for bn, (va, vb, _) in TRIM1896_H.items():
                    if va <= v_avg <= vb:
                        key = f"{mname}::{bn}"
                        break
            elif mname in ("M_BRANCH_Trim2026_V3", "M_BRANCH_LRT_BlueSteel_V3"):
                for bn, (va, vb, _) in TRIM2026_H.items():
                    if va <= v_avg <= vb:
                        key = f"{mname}::{bn}"
                        break
            st = stats.setdefault(key, {"area": 0.0, "mu_sum": 0.0, "mv_sum": 0.0})
            st["area"] += area
            st["mu_sum"] += m_per_u * area
            st["mv_sum"] += m_per_v * area

    out_mats = {}
    for k, st in stats.items():
        if st["area"] > 0.05:
            out_mats[k] = {
                "area_m2": round(st["area"], 2),
                "m_per_u": round(st["mu_sum"] / st["area"], 3),
                "m_per_v": round(st["mv_sum"] / st["area"], 3),
            }
    return {
        "fbx": os.path.basename(path),
        "mesh_count": len(meshes),
        "tris": total_tris,
        "z_min": round(z_min_all, 4),
        "z_max": round(z_max_all, 4),
        "uv_scale_by_mat": out_mats,
    }


def main():
    report = [measure_fbx(p) for p in TARGETS]
    out_p = os.path.join(SCRIPTS_V3_DIR, "report_v5_uv_scale_and_grounding.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    for r in report:
        print(f"=== {r['fbx']} (meshes={r['mesh_count']}, tris={r['tris']}, z=[{r['z_min']}, {r['z_max']}]) ===")
        for mk, mv in r["uv_scale_by_mat"].items():
            print(f"    {mk:44s} area={mv['area_m2']:6.2f}m2  m/U={mv['m_per_u']:6.3f}  m/V={mv['m_per_v']:6.3f}")


if __name__ == "__main__":
    main()

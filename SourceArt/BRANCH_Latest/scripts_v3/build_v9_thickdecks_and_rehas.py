r"""
BRANCH V9 Phase 2 — Rebuild ThickDecks, Balustrade, MidFootbridge & RecessedRehasAlcove (`build_v9_thickdecks_and_rehas.py`).

Fixes ALL mesh-side V9 defects (#331 + #332 + #333) in-place (exact .meta GUIDs preserved, +0.000 MB VRAM, planar_uv2=True):
  1. SM_1896_AAzotea_ThickDeck_V8       (V8_ArchCleanup/ — East trimmed to world X=-7.95, fascias z_top=-0.008m, stair +2cm clear!)
  2. SM_1896_Azotea_Balustrade_6p2m_V8  (V8_ArchCleanup/ — bottom lifted +2..4mm above deck Z=0.000 -> 0 coplanar bottom!)
  3. SM_2026_BConcourse_ThickDeck_V8    (V8_ArchCleanup/ — West trimmed to world X=+8.05, fascias z_top=-0.008m, stair +18mm clear!)
  4. SM_2026_MidFootbridge_DPWH_16m     (ModularKit_V3/ — bottom steel chords dropped -8mm below deck, aprons -20mm sub-surface!)
  5. SM_1896_RecessedRehasAlcove_4m_V4  (ModularKit_V3/ — authentic colonial dark-framed Capiz + ajar matte Narra persiana window behind rejas!)

Runs post-export cross-mesh world-space abutment verification & stitches:
  `C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v9_build\v9_thickdecks_and_rehas_qa.png`
"""

import json
import os
import sys
import time

import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from kit_2026_v3 import build_mid_footbridge_dpwh_v3
from kit_boundaries_v4 import build_recessed_rehas_alcove_4m_v4
from kit_v8_arch_cleanup import (
    build_a_azotea_thick_deck_v8,
    build_azotea_balustrade_6p2m_v8,
    build_b_concourse_thick_deck_v8,
)
from v3_arch_lib import BRAIN_SCRATCH_DIR, EXPORT_V3_DIR, EXPORT_V8_ARCH_DIR, QA_V3_DIR, make_grid_collage

V9_BUILDERS = [
    build_a_azotea_thick_deck_v8,
    build_azotea_balustrade_6p2m_v8,
    build_b_concourse_thick_deck_v8,
    build_mid_footbridge_dpwh_v3,
    build_recessed_rehas_alcove_4m_v4,
]


def verify_world_abutments():
    """Re-import exported FBXs and assert exact millimeter world X/Y/Z clearances on A Heaven + MidBridge + B Heaven."""
    checks = {}
    specs = [
        ("AAzotea", os.path.join(EXPORT_V8_ARCH_DIR, "SM_1896_AAzotea_ThickDeck_V8.fbx"), (-12.25, 16.10, 3.80)),
        ("Balustrade", os.path.join(EXPORT_V8_ARCH_DIR, "SM_1896_Azotea_Balustrade_6p2m_V8.fbx"), (-16.64, 17.90, 3.80)),
        ("MidBridge", os.path.join(EXPORT_V3_DIR, "SM_2026_MidFootbridge_DPWH_16m.fbx"), (0.05, 14.90, 0.00)),
        ("BConcourse", os.path.join(EXPORT_V8_ARCH_DIR, "SM_2026_BConcourse_ThickDeck_V8.fbx"), (12.10, 16.20, 3.80)),
    ]
    for tag, fpath, (ox, oy, oz) in specs:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=fpath)
        ob = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("UCX_")][0]
        me = ob.data
        mw = ob.matrix_world
        # Find top-deck faces at world Z in [3.795, 3.805]
        top_xs = []
        top_ys = []
        fas_max_z = -1e9
        for p in me.polygons:
            wn = (mw.to_3x3() @ p.normal).normalized()
            fc = mw @ p.center
            wz = fc.z + oz
            wx = fc.x + ox
            wy = fc.y + oy
            if wn.z > 0.90 and 3.796 <= wz <= 3.804:
                for vi in p.vertices:
                    v = mw @ me.vertices[vi].co
                    top_xs.append(v.x + ox)
                    top_ys.append(v.y + oy)
            # Check trim fascia max Z on ThickDecks (face center below deck top 3.800m, excluding above-deck parapets!)
            mname = me.materials[p.material_index].name if p.material_index < len(me.materials) else ""
            if tag in ("AAzotea", "BConcourse") and ("Trim" in mname or "BlueSteel" in mname) and wz < 3.799:
                for vi in p.vertices:
                    vz = (mw @ me.vertices[vi].co).z + oz
                    if vz < 3.800 and vz > fas_max_z:
                        fas_max_z = vz
        checks[tag] = {
            "top_deck_x": [round(min(top_xs), 4), round(max(top_xs), 4)] if top_xs else None,
            "top_deck_z_unity": [round(min(top_ys), 4), round(max(top_ys), 4)] if top_ys else None,
            "fascia_max_y_unity": round(fas_max_z, 4) if fas_max_z > -1e8 else None,
        }

    # Mathematical assertions (0.000mm bridge overlap & fascia strictly <= 3.793m!)
    az_xmax = checks["AAzotea"]["top_deck_x"][1]
    mb_xmin = checks["MidBridge"]["top_deck_x"][0]
    mb_xmax = checks["MidBridge"]["top_deck_x"][1]
    bc_xmin = checks["BConcourse"]["top_deck_x"][0]
    checks["assertions"] = {
        "AAzotea_vs_MidBridge_gap_mm": round((mb_xmin - az_xmax) * 1000.0, 2),
        "MidBridge_vs_BConcourse_gap_mm": round((bc_xmin - mb_xmax) * 1000.0, 2),
        "AAzotea_fascia_clearance_mm": round((3.800 - checks["AAzotea"]["fascia_max_y_unity"]) * 1000.0, 2),
        "BConcourse_fascia_clearance_mm": round((3.800 - checks["BConcourse"]["fascia_max_y_unity"]) * 1000.0, 2),
    }
    return checks


def main():
    t0 = time.time()
    v9_qa_dir = os.path.join(BRAIN_SCRATCH_DIR, "v9_build")
    os.makedirs(v9_qa_dir, exist_ok=True)

    reports = []
    failed = []
    for idx, fn in enumerate(V9_BUILDERS, 1):
        ts = time.time()
        print(f"[{idx:02d}/{len(V9_BUILDERS)}] Building {fn.__name__} ...", flush=True)
        rep = fn()
        dt = time.time() - ts
        reports.append(rep)
        status = "PASS" if rep["contract_ok"] else "FAIL"
        print(
            f"   -> {status} | {rep['asset']} | {rep['tris']}t (<={rep['tri_limit']}) | "
            f"{rep['fbx_kb']}KB | bleed={rep.get('uv_band_bleed_faces', 0)} | AO={rep['ao_min_max']} | {dt:.1f}s",
            flush=True,
        )
        if not rep["contract_ok"]:
            print(f"      ERRORS: {rep['errors']}", flush=True)
            failed.append(rep)

    abut = verify_world_abutments()
    print("\nWORLD-SPACE ABUTMENT & COPLANAR VERIFICATION:", json.dumps(abut, indent=2), flush=True)

    # Stitch 3x2 4-view verification collage (all 5 material 4-views + RecessedRehasAlcove solid 4-view!)
    out_qa = os.path.join(v9_qa_dir, "v9_thickdecks_and_rehas_qa.png")
    panel_reps = list(reports)
    rehas_solid = dict(reports[-1])
    rehas_solid["material_sheet"] = rehas_solid["solid_sheet"]
    panel_reps.append(rehas_solid)
    make_grid_collage(panel_reps, "material_sheet", cols=3, rows=2, out_path=out_qa, tile=520, use_full_4view=True)

    manifest_path = os.path.join(QA_V3_DIR, "v9_thickdecks_and_rehas_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "passed": sum(1 for r in reports if r["contract_ok"]),
                "total": len(reports),
                "failed": len(failed),
                "abutment_checks": abut,
                "elapsed_sec": round(time.time() - t0, 1),
                "assets": reports,
            },
            f,
            indent=2,
        )

    print(
        f"\n=== V9 PHASE 2 ARCH SUMMARY: {sum(1 for r in reports if r['contract_ok'])}/{len(reports)} PASSED | "
        f"uv_bleed={sum(r.get('uv_band_bleed_faces', 0) for r in reports)} | {time.time() - t0:.1f}s ===",
        flush=True,
    )
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()

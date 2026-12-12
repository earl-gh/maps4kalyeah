r"""
BRANCH V8 Phase 2 — Fast Dedicated Architectural Engineering & Cleanup Builder (`build_v8_arch_cleanup.py`).

Rebuilds ONLY the 13 V8-patched existing kits (preserving 100% of existing ModularKit_V3 / Foundations_V5 GUIDs)
+ builds ALL 15 NEW V8 architectural cleanup kits in `Assets/_Project/Maps/BRANCH/V8_ArchCleanup/` (= 28 kits total),
verifies 28/28 strict QA PASS (0 errors, uv_bleed=0, Col.B=[0.502, 0.502], planar UV2), and stitches:
  - `scratch/v8_build/v8_arch_engineering_qa.png` (28-tile Material overview + 12-tile 4-view flagship hero sheet!)
  - `scratch/v8_build/v8_arch_engineering_solid_qa.png` (Solid silhouette & weighted-normal check!)
"""

import json
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from kit_1896_v3 import (
    build_hipped_roof_gable_v3,
    build_hipped_roof_ridge_v3,
    build_imprenta_corner_open,
    build_imprenta_north_wall,
)
from kit_2026_v3 import (
    build_carriedo_bchoke_gantry,
    build_carriedo_blue_vault_16m,
    build_carriedo_station_header,
    build_concourse_stair_v3,
    build_karinderya_corner_open,
    build_mid_footbridge_dpwh_v3,
    build_mid_footbridge_stair_3p80m,
    build_quiapo_portal_hood_v3,
    build_shopfront_low_sarisari,
    build_shopfront_std_half_rolap,
)
from kit_boundaries_v4 import build_seawall_loggia_archbay_4m_v4
from kit_v62_imperfect import (
    build_shopfront_low_sarisari_imperfect_b_v6,
    build_shopfront_std_half_rolap_imperfect_b_v6,
)
from kit_v8_arch_cleanup import BUILDERS_V8_ARCH
from v3_arch_lib import (
    BRAIN_SCRATCH_DIR,
    EXPORT_V3_DIR,
    EXPORT_V5_FOUND_DIR,
    EXPORT_V8_ARCH_DIR,
    QA_V3_DIR,
    make_grid_collage,
)

MODIFIED_EXISTING_V8 = [
    # Defect #2: Mid Bridge doorway + Inner-mounted handrails on Mid & Concourse stairs
    build_mid_footbridge_dpwh_v3,
    build_mid_footbridge_stair_3p80m,
    build_concourse_stair_v3,
    # Defect #3: Sealed watertight roof gables & attic friezes (all 7 affected kits!)
    build_hipped_roof_gable_v3,
    build_hipped_roof_ridge_v3,
    build_imprenta_north_wall,
    build_seawall_loggia_archbay_4m_v4,
    build_shopfront_low_sarisari,
    build_shopfront_std_half_rolap,
    build_shopfront_low_sarisari_imperfect_b_v6,
    build_shopfront_std_half_rolap_imperfect_b_v6,
    # Defect #1: Zero-text architectural fascias (all 6 affected kits!)
    build_carriedo_blue_vault_16m,
    build_carriedo_station_header,
    build_carriedo_bchoke_gantry,
    build_quiapo_portal_hood_v3,
    build_karinderya_corner_open,
    build_imprenta_corner_open,
]

ALL_V8_BUILDERS = MODIFIED_EXISTING_V8 + BUILDERS_V8_ARCH

V8_HERO_4VIEW_LIST = [
    "SM_2026_MidFootbridge_DPWH_16m",
    "SM_2026_MidFootbridge_Stair_3p80m",
    "SM_2026_MidStair_WestPrivacyWall_V8",
    "SM_1896_HippedRoof_GableEnd4m",
    "SM_1896_AAzotea_ThickDeck_V8",
    "SM_1896_Azotea_Balustrade_6p2m_V8",
    "SM_2026_BConcourse_ThickDeck_V8",
    "SM_2026_BLong_StreetKiosk_V8",
    "SM_2026_Carriedo_StationHeader_5p2m",
    "SM_2026_QuiapoUnderpass_PortalHood",
    "SM_1896_CornerQuoin_V8",
    "SM_2026_ViaductShed_Fascia_V8",
]


def main():
    t0 = time.time()
    os.makedirs(EXPORT_V8_ARCH_DIR, exist_ok=True)
    v8_qa_dir = os.path.join(BRAIN_SCRATCH_DIR, "v8_build")
    os.makedirs(v8_qa_dir, exist_ok=True)

    filter_arg = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra:
            filter_arg = extra[0]

    reports = []
    failed = []
    for idx, fn in enumerate(ALL_V8_BUILDERS, 1):
        if filter_arg and filter_arg.lower() not in fn.__name__.lower():
            continue
        ts = time.time()
        print(f"[{idx:02d}/{len(ALL_V8_BUILDERS)}] Building {fn.__name__} ...", flush=True)
        rep = fn()
        dt = time.time() - ts
        reports.append(rep)
        status = "PASS" if rep["contract_ok"] else "FAIL"
        bleed_n = rep.get("uv_band_bleed_faces", 0)
        print(
            f"   -> {status} | {rep['asset']} | {rep['tris']}t (<={rep['tri_limit']}) | "
            f"{rep['fbx_kb']}KB | bleed={bleed_n} | AO={rep['ao_min_max']} (j={rep['max_tri_ao_jump']}) | {dt:.1f}s",
            flush=True,
        )
        if not rep["contract_ok"]:
            print(f"      ERRORS: {rep['errors']}", flush=True)
            failed.append(rep)

    os.makedirs(QA_V3_DIR, exist_ok=True)
    manifest_path = os.path.join(QA_V3_DIR, "v8_arch_cleanup_manifest.json")
    summary = {
        "schema_version": "8.0.0",
        "total_assets": len(reports),
        "passed": sum(1 for r in reports if r["contract_ok"]),
        "failed": len(failed),
        "total_tris_sum": sum(r["tris"] for r in reports),
        "total_uv_band_bleed_faces": sum(r.get("uv_band_bleed_faces", 0) for r in reports),
        "col_b_range": [
            min((r["curv_min_max"][0] for r in reports), default=0.5),
            max((r["curv_min_max"][1] for r in reports), default=0.5),
        ],
        "min_ao": min((r["ao_min_max"][0] for r in reports), default=1.0),
        "elapsed_sec": round(time.time() - t0, 1),
        "export_v3_dir": EXPORT_V3_DIR,
        "export_v5_foundations_dir": EXPORT_V5_FOUND_DIR,
        "export_v8_arch_dir": EXPORT_V8_ARCH_DIR,
        "assets": reports,
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    if len(reports) >= 1 and not filter_arg:
        # 1. Full 8x4 overview of ALL 32 V8-built kits (17 updated existing + 15 new V8)!
        all_mat = os.path.join(v8_qa_dir, "v8_arch_all32_overview_qa.png")
        make_grid_collage(reports, "material_sheet", cols=8, rows=4, out_path=all_mat, tile=256)

        # 2. Primary V8 Flagship 4-view 4x3 Engineering Sheet (requested path: scratch/v8_build/v8_arch_engineering_qa.png!)
        rep_map = {r["asset"]: r for r in reports}
        hero_reps = [rep_map[n] for n in V8_HERO_4VIEW_LIST if n in rep_map]
        if hero_reps:
            hero_mat = os.path.join(v8_qa_dir, "v8_arch_engineering_qa.png")
            make_grid_collage(hero_reps, "material_sheet", cols=4, rows=3, out_path=hero_mat, tile=480, use_full_4view=True)
            hero_sol = os.path.join(v8_qa_dir, "v8_arch_engineering_solid_qa.png")
            make_grid_collage(hero_reps, "solid_sheet", cols=4, rows=3, out_path=hero_sol, tile=480, use_full_4view=True)

    print(
        f"\n=== V8 ARCH ENGINEERING SUMMARY: {summary['passed']}/{summary['total_assets']} PASSED | "
        f"tris={summary['total_tris_sum']} | uv_bleed={summary['total_uv_band_bleed_faces']} | "
        f"ColB={summary['col_b_range']} | min_AO={summary['min_ao']} | {summary['elapsed_sec']}s ===",
        flush=True,
    )
    if failed:
        print("FAILED ASSETS:")
        for r in failed:
            print(f"  - {r['asset']}: {r['errors']}")
        sys.exit(1)


if __name__ == "__main__":
    main()

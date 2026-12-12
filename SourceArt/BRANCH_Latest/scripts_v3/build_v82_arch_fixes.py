r"""
BRANCH V8.2 Phase 2 — Rebuild Affected Arch FBXs w/ Systemic Top-Cap Trim Hygiene & Zero Internal Roof-Piercers.
Rebuilds 26 FBXs (preserving 100% of existing .meta GUIDs, +0.000 MB VRAM, planar_uv2=True):
  - All 15 V8_ArchCleanup/ FBXs (clean concrete/stucco top caps — ZERO yellow-black curb_yb ledges or stretched moldura tops!)
  - All 6 kit_v62_imperfect.py FBXs (0.000m concrete/CHB self-piercing roofs on HalfRolap_ImperfectB & Low_SariSari_ImperfectB;
    roof-safe <=7.76m stepped parapet on BahayNaBato_Std_4m_ImperfectB!)
  - 5 key ModularKit_V3/ piers, pilasters & fillers (Concrete_Pilaster_0p6m, Concrete_Filler_1m, LRT1_HammerheadPier,
    Colonial_Pilaster_0p6m, Colonial_Filler_1m)
Stitches `scratch/v8_build/v82_top_uv_and_roof_fixes_qa.png` (8 flagship fixed kits in 4-view 4x2)!
"""

import json
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from kit_1896_v3 import build_colonial_filler_1m, build_colonial_pilaster_0p6m
from kit_2026_v3 import build_concrete_filler_1m, build_concrete_pilaster_0p6m, build_lrt1_hammerhead_pier_v3
from kit_v62_imperfect import BUILDERS_V62_IMPERFECT
from kit_v8_arch_cleanup import BUILDERS_V8_ARCH
from v3_arch_lib import BRAIN_SCRATCH_DIR, QA_V3_DIR, make_grid_collage

V82_BUILDERS = (
    BUILDERS_V8_ARCH
    + BUILDERS_V62_IMPERFECT
    + [
        build_concrete_pilaster_0p6m,
        build_concrete_filler_1m,
        build_lrt1_hammerhead_pier_v3,
        build_colonial_pilaster_0p6m,
        build_colonial_filler_1m,
    ]
)

V82_HERO_QA_LIST = [
    "SM_2026_Shopfront_Std_HalfRolap_4m_ImperfectB_V6",
    "SM_2026_Shopfront_Low_SariSari_4m_ImperfectB_V6",
    "SM_1896_BahayNaBato_Std_4m_ImperfectB_V6",
    "SM_2026_PortalPier_V8",
    "SM_2026_CornerColumn_V8",
    "SM_1896_CornerQuoin_V8",
    "SM_2026_MidStair_WestPrivacyWall_V8",
    "SM_2026_Concrete_Pilaster_0p6m",
]


def main():
    t0 = time.time()
    v8_qa_dir = os.path.join(BRAIN_SCRATCH_DIR, "v8_build")
    os.makedirs(v8_qa_dir, exist_ok=True)

    reports = []
    failed = []
    for idx, fn in enumerate(V82_BUILDERS, 1):
        ts = time.time()
        print(f"[{idx:02d}/{len(V82_BUILDERS)}] Building {fn.__name__} ...", flush=True)
        rep = fn()
        dt = time.time() - ts
        reports.append(rep)
        status = "PASS" if rep["contract_ok"] else "FAIL"
        print(
            f"   -> {status} | {rep['asset']} | {rep['tris']}t (<={rep['tri_limit']}) | "
            f"bleed={rep.get('uv_band_bleed_faces', 0)} | AO={rep['ao_min_max']} | {dt:.1f}s",
            flush=True,
        )
        if not rep["contract_ok"]:
            print(f"      ERRORS: {rep['errors']}", flush=True)
            failed.append(rep)

    rep_map = {r["asset"]: r for r in reports}
    hero_reps = [rep_map[n] for n in V82_HERO_QA_LIST if n in rep_map]
    if hero_reps:
        out_qa = os.path.join(v8_qa_dir, "v82_top_uv_and_roof_fixes_qa.png")
        make_grid_collage(hero_reps, "material_sheet", cols=4, rows=2, out_path=out_qa, tile=480, use_full_4view=True)

    manifest_path = os.path.join(QA_V3_DIR, "v82_arch_fixes_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "total": len(reports),
                "passed": sum(1 for r in reports if r["contract_ok"]),
                "failed": len(failed),
                "elapsed_sec": round(time.time() - t0, 1),
                "assets": reports,
            },
            f,
            indent=2,
        )

    print(
        f"\n=== V8.2 ARCH FIXES SUMMARY: {sum(1 for r in reports if r['contract_ok'])}/{len(reports)} PASSED | "
        f"uv_bleed={sum(r.get('uv_band_bleed_faces', 0) for r in reports)} | {time.time() - t0:.1f}s ===",
        flush=True,
    )
    if failed:
        for r in failed:
            print(f"  FAILED: {r['asset']} -> {r['errors']}", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

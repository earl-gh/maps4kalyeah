r"""
BRANCH V3 Phase 3A — Master Pure-CPU Anti-Blocky Modular Kit Builder & Visual QA Gate (`build_v3_arch_kits.py`).

Builds, QA-audits, round-trip verifies, and exports ALL 57 V3 curved, lathed, swept, 1:1-scaled architectural kits
to `C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\ModularKit_V3\*.fbx`:
  - 21 x 1896 Spanish-Colonial Kits (staggered 6.8/7.8/9.2m heights, exact 4/2/1/0.6m bays, open IMPRENTA,
    pitched-roof Shot2 jamb buildings, Cloister turret, Imprenta North wall, EsteroBridge w/ real canal water!)
  - 25 x 2026 Manila / LRT-1 Carriedo Kits (sweeping 16-seg royal-blue arched Carriedo barrel vault + Shot6 header + Shot5 gantry,
    airy 12-seg curved Mid Footbridge w/ NO BAWAL TUMAWID, strict SubwayTile quarantine, Quiapo RetainingWall_6p6m + TunnelBay_5p0m,
    open glowing KARINDERYA, Sari-Sari w/ tire-ballasted anti-zebra yero, Unfinished CHB + Ø31mm abang rebar + scaffolding + trapal,
    10.8m Art Deco block, exact 2/1/0.6m pure-concrete fillers & 4.0/4.4m destructible rolap shutters!)
  - 11 x Flush Spline-Swept 1,067mm Tranvia Rails, Organic S-Curve Era-Seam Floor & Rounded Bullnose Curved Curbs!

Outputs:
  - `C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\ModularKit_V3\*.fbx` (57 FBXs)
  - `C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\QA_V3\v3_arch_kits_manifest.json`
  - `scratch/v3_arch_kits_qa.png` (Material overview — all 57 kits!)
  - `scratch/v3_arch_kits_solid_qa.png` (Solid silhouette & normal overview — all 57 kits!)
  - `scratch/v3_arch_heroes_closeup_qa.png` (4-view closeups of 12 flagship V3 anti-blocky hero kits!)
"""

import json
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from kit_1896_v3 import BUILDERS_1896_V3
from kit_2026_v3 import BUILDERS_2026_V3
from kit_boundaries_v4 import BUILDERS_BOUNDARIES_V4
from kit_foundations_v5 import BUILDERS_FOUNDATIONS_V5
from kit_streets_v3 import BUILDERS_STREETS_V3
from kit_v6_5lane import BUILDERS_V6_5LANE
from kit_v62_imperfect import BUILDERS_V62_IMPERFECT
from kit_v8_arch_cleanup import BUILDERS_V8_ARCH
from v3_arch_lib import BRAIN_SCRATCH_DIR, EXPORT_V3_DIR, EXPORT_V5_FOUND_DIR, EXPORT_V8_ARCH_DIR, QA_V3_DIR, make_grid_collage

ALL_BUILDERS_V3 = (
    BUILDERS_1896_V3
    + BUILDERS_2026_V3
    + BUILDERS_STREETS_V3
    + BUILDERS_BOUNDARIES_V4
    + BUILDERS_FOUNDATIONS_V5
    + BUILDERS_V6_5LANE
    + BUILDERS_V62_IMPERFECT
    + BUILDERS_V8_ARCH
)

V62_IMPERFECT_ARCH_QA = [
    # Row 1: 1896 Standard vs ImperfectB Companion Variants (broken skylines, chipped quoins, sagging eaves!)
    "SM_1896_BahayNaBato_Std_4m",
    "SM_1896_BahayNaBato_Std_4m_ImperfectB_V6",
    "SM_1896_BahayNaBato_Low_4m",
    "SM_1896_BahayNaBato_Low_4m_ImperfectB_V6",
    # Row 2: 2026 Standard vs ImperfectB Companion Variants (asymmetric cols, slanted yero, unfinished CHB, excess pour!)
    "SM_2026_Shopfront_Low_SariSari_4m",
    "SM_2026_Shopfront_Low_SariSari_4m_ImperfectB_V6",
    "SM_2026_Shopfront_Std_HalfRolap_4m",
    "SM_2026_Shopfront_Std_HalfRolap_4m_ImperfectB_V6",
    # Row 3: Unfinished CHB Companion, Chipped Curb, Imperfect Hammerhead Pier & Imperfect Barangay Outpost!
    "SM_2026_Shopfront_UnfinishedCHB_ImperfectB_V6",
    "SM_Street_CurbBullnose_Chipped_4m_V6",
    "SM_2026_LRT1_HammerheadPier",
    "SM_2026_BarangayOutpost_SariSari_6m_V4",
]

V6_SCULPTED_AND_5LANE_QA = [
    # Row 1: V6 Continuously Sculpted Top Blocky Architecture (Strict VALORANT Craft!)
    "SM_2026_Shopfront_TallDeco_10p8m",
    "SM_2026_Shopfront_UnfinishedCHB_Abang_4m",
    "SM_2026_Shopfront_Std_HalfRolap_4m",
    "SM_2026_Shopfront_Low_SariSari_4m",
    # Row 2: V6 Sculpted Colonial, Hammerhead Pier, Underpass & Catwalk Ladder
    "SM_1896_AChoke_JambBuilding_4p3m",
    "SM_2026_LRT1_HammerheadPier",
    "SM_2026_QuiapoUnderpass_PortalHood",
    "SM_2026_LRT_TransitFence_Catwalk_6m_V4",
    # Row 3: V6 Non-Straight 5-Lane Stairs, Galleries, Dogleg Cover & 8-Sign Kit!
    "SM_Stair_AShort_SouthUp_V6",
    "SM_Floor_AShort_Entresuelo_V6",
    "SM_Floor_BShort_SunkenGallery_V6",
    "SM_Prop_V6_5LaneSigns_Kit",
]

V6_5LANE_ALL_NEW_QA = [
    "SM_Stair_AShort_SouthUp_V6",
    "SM_Stair_AShort_MidLink_Down_V6",
    "SM_Stair_AShort_ImprentaDown_V6",
    "SM_Floor_AShort_Entresuelo_V6",
    "SM_Stair_BShort_MarketDown_V6",
    "SM_Stair_BShort_SiteBUp_V6",
    "SM_Floor_BShort_SunkenGallery_V6",
    "SM_Cover_MidArcade_NorthDogleg_V6",
    "SM_Floor_AShort_SouthVestibule_V6",
    "SM_Floor_Imprenta_Elevated_V6",
    "SM_Prop_V6_5LaneSigns_Kit",
    "SM_2026_LRT1_VistaPier_Deep_V5",
]

V5_FOUNDATIONS_CLOSEUPS = [
    "SM_1896_BinondoChurch_Embankment_V5",
    "SM_1896_NW_EsteroQuay_RetainingWall_V5",
    "SM_1896_PerimeterQuay_RetainingSkirt_8m_V5",
    "SM_Floor_1896_SangangDaan_West_V5",
    "SM_Floor_1896_CalleEscolta_V5",
    "SM_Floor_1896_ASite_Plaza_V5",
    "SM_Floor_1896_ACloister_V5",
    "SM_Cover_A_ColonialCisternAnchor_2p45m_V5",
    "SM_Cover_B_AvenidaTaxiCubby_0p85m_V5",
    "SM_Cover_LowVault_StepCrate_0p85m_V5",
    "SM_2026_LRT_TactilePlatformStrip_4m_V5",
    "SM_2026_LRT1_VistaPier_Deep_V5",
]

V5_PLAYABILITY_SCALE_HEROES = [
    "SM_1896_Azotea_Terrace_4m",
    "SM_1896_Azotea_Stair_2p2m",
    "SM_2026_Concourse_Deck_4m",
    "SM_2026_Concourse_Stair_2p6m",
    "SM_2026_MidFootbridge_DPWH_16m",
    "SM_2026_MidFootbridge_Stair_3p80m",
    "SM_2026_QuiapoUnderpass_PortalHood",
    "SM_2026_QuiapoUnderpass_TunnelBay_5p0m",
    "SM_2026_CarriedoCanopy_BlueVault_16m",
    "SM_2026_Carriedo_BChokeGantry_3p25m",
    "SM_1896_CanalBalustrade_4m_V4",
    "SM_1896_CollapsedWall_BaleteArch_8m_V4",
]

HERO_V3_CLOSEUPS = [
    "SM_1896_ImprentaCorner_Open_45deg",
    "SM_1896_ImprentaNorthWall_4m",
    "SM_1896_HippedRoof_Ridge4m",
    "SM_1896_EsteroBridge_WithCanalWater",
    "SM_2026_CarriedoCanopy_BlueVault_16m",
    "SM_2026_MidFootbridge_DPWH_16m",
    "SM_2026_MidFootbridge_Stair_3p80m",
    "SM_2026_QuiapoUnderpass_Stairwell",
    "SM_2026_Shopfront_TallDeco_10p8m",
    "SM_2026_Shopfront_UnfinishedCHB_Abang_4m",
    "SM_2026_KarinderyaCorner_Open_45deg",
    "SM_Street_EraSeam_OrganicFork_6m",
]

V41_UV_SEAM_HEROES = [
    "SM_2026_QuiapoUnderpass_TunnelBay_5p0m",
    "SM_2026_QuiapoUnderpass_RetainingWall_6p6m",
    "SM_2026_QuiapoUnderpass_PortalHood",
    "SM_2026_Concourse_Stair_2p6m",
    "SM_2026_Shopfront_Std_HalfRolap_4m",
    "SM_2026_Concrete_Pilaster_0p6m",
    "SM_1896_Colonial_Pilaster_0p6m",
    "SM_1896_Colonial_Filler_1m",
    "SM_1896_ImprentaNorthWall_4m",
    "SM_1896_CollapsedWall_BaleteArch_8m_V4",
    "SM_Street_EraSeam_OrganicFork_6m",
    "SM_1896_TranviaTrack_FlushStraight4m",
]

BOUNDARY_V4_CLOSEUPS = [
    "SM_1896_CanalBalustrade_4m_V4",
    "SM_1896_CollapsedWall_BaleteArch_8m_V4",
    "SM_1896_RecessedRehasAlcove_4m_V4",
    "SM_1896_SeaWallLoggia_ArchBay_4m_V4",
    "SM_1896_AngledPlazaWall_ParkFence_6m_V4",
    "SM_2026_DPWH_RoadworkHoarding_6m_V4",
    "SM_2026_BarangayOutpost_SariSari_6m_V4",
    "SM_2026_LRT_TransitFence_Catwalk_6m_V4",
    "SM_2026_ArtDeco_Corner45_6m_V4",
]


def main():
    t0 = time.time()
    filter_arg = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra:
            filter_arg = extra[0]

    reports = []
    failed = []
    for idx, fn in enumerate(ALL_BUILDERS_V3, 1):
        if filter_arg and filter_arg.lower() not in fn.__name__.lower():
            continue
        ts = time.time()
        print(f"[{idx:02d}/{len(ALL_BUILDERS_V3)}] Building {fn.__name__} ...", flush=True)
        rep = fn()
        dt = time.time() - ts
        reports.append(rep)
        status = "PASS" if rep["contract_ok"] else "FAIL"
        sc_str = f" signs={len(rep['sign_checks'])}" if rep["sign_checks"] else ""
        bleed_n = rep.get("uv_band_bleed_faces", 0)
        print(
            f"   -> {status} | {rep['asset']} | {rep['tris']}t (<={rep['tri_limit']}) | "
            f"{rep['fbx_kb']}KB | bleed={bleed_n} | AO={rep['ao_min_max']} (j={rep['max_tri_ao_jump']}){sc_str} | {dt:.1f}s",
            flush=True,
        )
        if not rep["contract_ok"]:
            print(f"      ERRORS: {rep['errors']}", flush=True)
            failed.append(rep)

    os.makedirs(QA_V3_DIR, exist_ok=True)
    manifest_path = os.path.join(QA_V3_DIR, "v3_arch_kits_manifest.json")
    all_signs = [sc for r in reports for sc in r["sign_checks"]]
    summary = {
        "schema_version": "6.2.0",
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
        "min_top_face_nz": min((r.get("top_face_nz_min", 1.0) for r in reports), default=1.0),
        "max_ao_jump": max((r["max_tri_ao_jump"] for r in reports), default=0.0),
        "max_sign_ar_err_pct": max((sc["err_pct"] for sc in all_signs), default=0.0),
        "sign_panels_verified": len(all_signs),
        "elapsed_sec": round(time.time() - t0, 1),
        "export_dir": EXPORT_V3_DIR,
        "export_v5_foundations_dir": EXPORT_V5_FOUND_DIR,
        "assets": reports,
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    if len(reports) >= 1 and not filter_arg:
        # 10 cols x 10 rows = 100 tiles fits all 95 V6.2 kits cleanly (67 ModularKit_V3 + 28 Foundations_V5)!
        mat_grid = os.path.join(BRAIN_SCRATCH_DIR, "v3_arch_kits_qa.png")
        solid_grid = os.path.join(BRAIN_SCRATCH_DIR, "v3_arch_kits_solid_qa.png")
        make_grid_collage(reports, "material_sheet", cols=10, rows=10, out_path=mat_grid, tile=256)
        make_grid_collage(reports, "solid_sheet", cols=10, rows=10, out_path=solid_grid, tile=256)

        rep_map = {r["asset"]: r for r in reports}
        # REQUIRED V6.2 Flagship QA Sheet (#253): Side-by-Side Standard vs ImperfectB Companion Variants + Chipped Curb!
        v62_reps = [rep_map[n] for n in V62_IMPERFECT_ARCH_QA if n in rep_map]
        if v62_reps:
            v62_mat = os.path.join(BRAIN_SCRATCH_DIR, "v62_imperfect_arch_variants_qa.png")
            make_grid_collage(v62_reps, "material_sheet", cols=4, rows=3, out_path=v62_mat, tile=480, use_full_4view=True)
            v62_sol = os.path.join(BRAIN_SCRATCH_DIR, "v62_imperfect_arch_variants_solid_qa.png")
            make_grid_collage(v62_reps, "solid_sheet", cols=4, rows=3, out_path=v62_sol, tile=480, use_full_4view=True)

        # V6 Flagship QA Sheet (#235): Sculpted Non-Blocky Architecture + 5-Lane Stairs/Galleries/Signs!
        v6_reps = [rep_map[n] for n in V6_SCULPTED_AND_5LANE_QA if n in rep_map]
        if v6_reps:
            v6_mat = os.path.join(BRAIN_SCRATCH_DIR, "v6_sculpted_arch_and_5lane_stairs_qa.png")
            make_grid_collage(v6_reps, "material_sheet", cols=4, rows=3, out_path=v6_mat, tile=480, use_full_4view=True)
            v6_sol = os.path.join(BRAIN_SCRATCH_DIR, "v6_sculpted_arch_and_5lane_stairs_solid_qa.png")
            make_grid_collage(v6_reps, "solid_sheet", cols=4, rows=3, out_path=v6_sol, tile=480, use_full_4view=True)

        # Complete 12-panel sheet of ALL 11 new V6 5-lane kits + sculpted VistaPier!
        v6_new_reps = [rep_map[n] for n in V6_5LANE_ALL_NEW_QA if n in rep_map]
        if v6_new_reps:
            v6_new_mat = os.path.join(BRAIN_SCRATCH_DIR, "v6_5lane_all_new_kits_qa.png")
            make_grid_collage(v6_new_reps, "material_sheet", cols=4, rows=3, out_path=v6_new_mat, tile=480, use_full_4view=True)

        # Dedicated V5 4x3 = Foundations_V5 Contact Sheets
        v5_found_reps = [rep_map[n] for n in V5_FOUNDATIONS_CLOSEUPS if n in rep_map]
        if v5_found_reps:
            v5_f_mat = os.path.join(BRAIN_SCRATCH_DIR, "v5_foundations_and_scale_qa.png")
            make_grid_collage(v5_found_reps, "material_sheet", cols=4, rows=3, out_path=v5_f_mat, tile=480, use_full_4view=True)

    print(
        f"\n=== V6 PHASE 3 SCULPTED ARCH & 5-LANE SUMMARY: {summary['passed']}/{summary['total_assets']} PASSED | "
        f"tris={summary['total_tris_sum']} | uv_bleed={summary['total_uv_band_bleed_faces']} | "
        f"ColB={summary['col_b_range']} | signs={summary['sign_panels_verified']} (max AR err={summary['max_sign_ar_err_pct']}%) | "
        f"min_AO={summary['min_ao']} | min_top_nz={summary['min_top_face_nz']} | {summary['elapsed_sec']}s ===",
        flush=True,
    )
    if failed:
        print("FAILED ASSETS:")
        for r in failed:
            print(f"  - {r['asset']}: {r['errors']}")
        sys.exit(1)


if __name__ == "__main__":
    main()

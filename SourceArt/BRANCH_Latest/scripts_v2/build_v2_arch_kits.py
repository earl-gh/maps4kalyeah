r"""
BRANCH V2 Gate 3A — Master Pure-CPU Modular Architectural Kit Builder & Visual QA Gate (`build_v2_arch_kits.py`).

Builds, verifies, and exports ALL 37 authentic 1896 Spanish-Colonial & 2026 Manila structural modular kits
to `C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH\ModularKit_V2\*.fbx`:
  - Group 1: 1896 Bahay na Bato 2-Story Kit (3 FBXs)
  - Group 2: 1896 40-deg Hipped Teja Roof Kit (4 FBXs)
  - Group 3: 1896 Site, Connector & Cape-Gauge Tranvia Rail Kits (9 FBXs)
  - Group 4: 2026 LRT-1 Viaduct & Carriedo Station Kit (7 FBXs)
  - Group 5: 2026 Mid Footbridge, Quiapo Underpass, Karinderya/Avenida RC Shopfronts & DPWH Curbs (14 FBXs)

Outputs:
  - 37 verified `.fbx` files in `ModularKit_V2/`
  - 37 source `.blend` files in `Blends_V2/`
  - `v2_gate3a_manifest.json` (exact dimensions, tris, materials, AO/grime checks, TPS bounds)
  - Multi-angle visual QA sheets:
      * `scratch/v2_gate3a_arch_kits_qa.png` (material overview — ALL 37 assets!)
      * `scratch/v2_gate3a_arch_kits_solid_qa.png` (workbench solid silhouette overview — ALL 37 assets!)
      * `scratch/v2_gate3a_hero_kits_closeup_qa.png` (high-res 4-view closeups of 9 key hero structural pieces!)
"""

import json
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from kit_1896_v2 import BUILDERS_1896
from kit_2026_v2 import BUILDERS_2026
from kit_streets_v2 import BUILDERS_STREETS
from v2_arch_lib import BRAIN_SCRATCH_DIR, EXPORT_V2_DIR, QA_V2_DIR, make_grid_collage

ALL_BUILDERS = BUILDERS_1896 + BUILDERS_2026 + BUILDERS_STREETS

HERO_CLOSEUP_NAMES = {
    "SM_1896_BahayNaBato_BayA_4m",
    "SM_1896_BahayNaBato_ImprentaCorner_45deg",
    "SM_1896_HippedRoof_HipCorner4m",
    "SM_1896_Azotea_Terrace_4m",
    "SM_1896_EsteroBridge_TwinArch",
    "SM_2026_LRT1_HammerheadPier",
    "SM_2026_MidFootbridge_DPWH_16m",
    "SM_2026_QuiapoUnderpass_PortalHood",
    "SM_2026_RCShopfront_KarinderyaCorner",
}


def main():
    t0 = time.time()
    filter_arg = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra:
            filter_arg = extra[0]

    reports = []
    failed = []
    for idx, fn in enumerate(ALL_BUILDERS, 1):
        if filter_arg and filter_arg.lower() not in fn.__name__.lower():
            continue
        ts = time.time()
        print(f"[{idx:02d}/{len(ALL_BUILDERS)}] Building {fn.__name__} ...", flush=True)
        rep = fn()
        dt = time.time() - ts
        reports.append(rep)
        status = "PASS" if rep["contract_ok"] else "FAIL"
        print(
            f"   -> {status} | {rep['asset']} | {rep['tris']} tris (<= {rep['tri_limit']}) | "
            f"{rep['fbx_kb']} KB | dims={rep['dims_xyz']} | AO={rep['ao_min_max']} (jump={rep['max_tri_ao_jump']}) | "
            f"G>0.74={rep['grime_max_above_0p74m']} | {dt:.1f}s",
            flush=True,
        )
        if not rep["contract_ok"]:
            print(f"      ERRORS: {rep['errors']}", flush=True)
            failed.append(rep)

    # Save JSON manifest for @unity-tech AssembleBranchV2World.cs & @verifier
    os.makedirs(QA_V2_DIR, exist_ok=True)
    manifest_path = os.path.join(QA_V2_DIR, "v2_gate3a_manifest.json")
    summary = {
        "total_assets": len(reports),
        "passed": sum(1 for r in reports if r["contract_ok"]),
        "failed": len(failed),
        "elapsed_sec": round(time.time() - t0, 1),
        "export_dir": EXPORT_V2_DIR,
        "assets": reports,
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Build multi-angle QA contact sheets into shared scratch dir
    if len(reports) >= 1 and not filter_arg:
        # 8 columns x 5 rows = 40 tiles covers all 37 assets crisply!
        mat_grid = os.path.join(BRAIN_SCRATCH_DIR, "v2_gate3a_arch_kits_qa.png")
        solid_grid = os.path.join(BRAIN_SCRATCH_DIR, "v2_gate3a_arch_kits_solid_qa.png")
        make_grid_collage(reports, "material_sheet", cols=8, rows=5, out_path=mat_grid, tile=320)
        make_grid_collage(reports, "solid_sheet", cols=8, rows=5, out_path=solid_grid, tile=320)

        # High-res 3x3 hero close-up contact sheet (4-view sheets for 9 signature structural kits!)
        hero_reps = [r for r in reports if r["asset"] in HERO_CLOSEUP_NAMES]
        if hero_reps:
            hero_grid = os.path.join(BRAIN_SCRATCH_DIR, "v2_gate3a_hero_kits_closeup_qa.png")
            # Use full 4-view sheet (`material_sheet` directly, not just `_three_quarter`) for deep architectural inspection!
            import bpy
            import numpy as np
            cols, rows, tile = 3, 3, 512
            canvas = np.full((rows * tile, cols * tile, 4), 0.14, dtype=np.float32)
            canvas[..., 3] = 1.0
            for i, r in enumerate(hero_reps[:9]):
                im = bpy.data.images.load(r["material_sheet"], check_existing=False)
                w, h = im.size
                buf = np.empty(w * h * 4, dtype=np.float32)
                im.pixels.foreach_get(buf)
                arr = buf.reshape(h, w, 4)
                ys = np.linspace(0, h - 1, tile).astype(int)
                xs = np.linspace(0, w - 1, tile).astype(int)
                rr = rows - 1 - (i // cols)
                cc = i % cols
                canvas[rr * tile:(rr + 1) * tile, cc * tile:(cc + 1) * tile, :] = arr[np.ix_(ys, xs)]
                bpy.data.images.remove(im)
            out_im = bpy.data.images.new("__V2HeroGrid", cols * tile, rows * tile, alpha=False)
            out_im.colorspace_settings.name = "sRGB"
            out_im.pixels.foreach_set(canvas.ravel())
            out_im.filepath_raw = hero_grid
            out_im.file_format = "PNG"
            out_im.save()
            bpy.data.images.remove(out_im)

    print(
        f"\n=== GATE 3A SUMMARY: {summary['passed']}/{summary['total_assets']} PASSED in {summary['elapsed_sec']}s ===",
        flush=True,
    )
    if failed:
        print("FAILED ASSETS:")
        for r in failed:
            print(f"  - {r['asset']}: {r['errors']}")
        sys.exit(1)


if __name__ == "__main__":
    main()

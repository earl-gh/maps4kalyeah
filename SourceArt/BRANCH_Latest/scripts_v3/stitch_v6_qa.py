r"""
Stitch the 6 rendered CPU Cycles V6 Hero Props / Slingshot / LRT / Vista QA panels into
`C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v6_sculpted_heroes_slingshot_lrt_qa.png`
AND print a clean consolidated V6 audit table across all new & upgraded FBXs!
"""

import json
import os
from PIL import Image, ImageDraw, ImageFont

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
SCRATCH_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch"
PANEL_DIR = os.path.join(SCRIPTS_V3_DIR, "_v6_qa_panels")
OUT_SHEET = os.path.join(SCRATCH_DIR, "v6_sculpted_heroes_slingshot_lrt_qa.png")


def stitch():
    panels = [
        ("1. Dried Guava Slingshot V6 (Tirador: Front 3/4 + Pouch/Bato)", "p1_guava_slingshot.png"),
        ("2. Unfinished LRT-1 Terminus + Shoring + Rebar Pier + Tower Crane", "p2_lrt1_construction.png"),
        ("3. 1896 Tranvia Buried Curve + Buffer Stop + Puente de Binondo Bridge", "p3_tranvia_ends_bridge.png"),
        ("4. Sculpted Covers: B Ticket Kiosk, A Kiosk, Cistern & Filled Planter", "p4_sculpted_covers_planter.png"),
        ("5. Smooth 28-Seg Tranvia, 64-Seg Fountain, L300 & Sealed Binondo Church", "p5_smooth_heroes_church.png"),
        ("6. West Intramuros Battered Stone Seawall + Sculpted Baroque Vista", "p6_vista_seawall_skyline.png"),
    ]
    pw, ph = 640, 512
    sheet = Image.new("RGB", (pw * 3, ph * 2), (16, 18, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 15)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, fname) in enumerate(panels):
        p = os.path.join(PANEL_DIR, fname)
        assert os.path.exists(p), f"Missing V6 QA panel: {p}"
        im = Image.open(p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        gx, gy = (idx % 3) * pw, (idx // 3) * ph
        sheet.paste(im, (gx, gy))
        draw.rectangle([gx, gy, gx + pw, gy + 26], fill=(12, 15, 22))
        draw.text((gx + 8, gy + 4), label, fill=(252, 220, 138), font=font)
        draw.rectangle([gx, gy, gx + pw - 1, gy + ph - 1], outline=(76, 88, 114), width=2)

    sheet.save(OUT_SHEET, "PNG")
    print(f"SAVED_V6_QA_SHEET: {OUT_SHEET} ({os.path.getsize(OUT_SHEET) // 1024} KB)")


def print_audit():
    files = [
        "report_v6_hero_props_and_lrt.json",
        "report_v3_landmarks_covers.json",
        "report_v3_vehicles_weapon.json",
        "report_v3_dual_era_vista.json",
    ]
    for fn in files:
        p = os.path.join(SCRIPTS_V3_DIR, fn)
        data = json.load(open(p, "r", encoding="utf-8"))
        items = data["assets"] if isinstance(data, dict) and "assets" in data else data
        print(f"=== {fn} ({len(items)} FBXs) ===")
        for x in items:
            errs = x.get("qa_errors") or []
            print(f"  {x['name']:44s} | {x.get('tris',0):6d} tris | {x.get('fbx_kb',0):7.1f} KB | dims={x.get('dims_xyz')} | errs={len(errs)}")
            for e in errs:
                print(f"      ERR: {e}")


if __name__ == "__main__":
    stitch()
    print_audit()

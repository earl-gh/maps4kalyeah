r"""
Stitch the 6 rendered CPU Cycles V8 Hero Props & Silver Bridge QA panels into:
  `C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v8_build\v8_silver_bridges_and_props_qa.png`
AND print complete verified metrics for all 9 V8 FBXs!
"""

import json
import os
from PIL import Image, ImageDraw, ImageFont

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
OUT_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v8_build"
os.makedirs(OUT_DIR, exist_ok=True)
PANEL_DIR = os.path.join(SCRIPTS_V3_DIR, "_v8_hero_qa")
OUT_SHEET = os.path.join(OUT_DIR, "v8_silver_bridges_and_props_qa.png")


def stitch():
    panels = [
        ("1. Bridge A Thick Silver Organic-Crack Plate (0 Collars!)", "p1_bridge_a_silver.png"),
        ("2. Bridge B Thick Silver Organic-Crack Plate (0 Collars!)", "p2_bridge_b_silver.png"),
        ("3. Close-Up: Smooth Baroque Fountain + 12cm Silver Cracks", "p3_fountain_and_crack_closeup.png"),
        ("4. Meralco Pole 10m V3 — Wrapped Manila Street Flyers",     "p4_meralco_pole_flyers.png"),
        ("5. 4 New V8 VALORANT Props (Crate, Switchgear, Bollard, Buffer)", "p5_four_new_v8_props.png"),
        ("6. Upgraded Sculpted Manila LRT-1 2-Car Train (~1.7k tris)", "p6_lrt1_train_v8.png"),
    ]
    pw, ph = 800, 540
    cols, rows = 3, 2
    sheet = Image.new("RGB", (pw * cols, ph * rows), (14, 17, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, fname) in enumerate(panels):
        p = os.path.join(PANEL_DIR, fname)
        assert os.path.exists(p), f"Missing V8 QA panel: {p}"
        im = Image.open(p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        gx = (idx % cols) * pw
        gy = (idx // cols) * ph
        sheet.paste(im, (gx, gy))
        draw.rectangle([gx, gy, gx + pw, gy + 28], fill=(12, 16, 24))
        draw.text((gx + 10, gy + 6), label, fill=(138, 240, 255), font=font)
        draw.rectangle([gx, gy, gx + pw - 1, gy + ph - 1], outline=(76, 102, 134), width=2)

    sheet.save(OUT_SHEET, "PNG")
    print(f"SAVED_V8_HERO_QA_SHEET: {OUT_SHEET} ({os.path.getsize(OUT_SHEET) // 1024} KB)")


def print_audit():
    all_items = []
    for rf in ("report_v8_silver_bridges.json", "report_v8_hero_props_and_fountain.json"):
        p = os.path.join(SCRIPTS_V3_DIR, rf)
        if os.path.exists(p):
            all_items.extend(json.load(open(p, "r", encoding="utf-8")))
    print(f"=== V8 @hero-props-artist AUDIT ({len(all_items)} FBXs) ===")
    for x in all_items:
        errs = x.get("qa_errors") or []
        print(
            f"  {x['name']:42s} | {x.get('tris',0):5d} tris | {x.get('fbx_kb',0):6.1f} KB "
            f"| dims={x.get('dims_xyz')} | z={x.get('z_min_max')} | errs={len(errs)}"
        )
        for e in errs:
            print(f"      ERR: {e}")


if __name__ == "__main__":
    stitch()
    print_audit()

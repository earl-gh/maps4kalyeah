r"""
Stitch the 2 rendered CPU Cycles V7C Bridge Metal Containment Plate QA panels into
`C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v7_bridge_metalplates_qa.png`
AND print exact verified metrics for both FBXs!
"""

import json
import os
from PIL import Image, ImageDraw, ImageFont

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
SCRATCH_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch"
PANEL_DIR = os.path.join(SCRIPTS_V3_DIR, "_v7c_plates_qa")
OUT_SHEET = os.path.join(SCRATCH_DIR, "v7_bridge_metalplates_qa.png")


def stitch():
    panels = [
        ("1. Bridge A Metal Rift Plate V7 (9.8x9.6m, Fountain/Cistern/Cargo/Kiosk Collars + Under-Glow)", "p1_bridge_a_metal_plate.png"),
        ("2. Bridge B Metal Rift Plate V7 (10.2x10.0m, TicketKiosk L-Pocket/Turnstile/LRT Pier + Under-Glow)", "p2_bridge_b_metal_plate.png"),
    ]
    pw, ph = 960, 640
    sheet = Image.new("RGB", (pw * 2, ph), (14, 17, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 15)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, fname) in enumerate(panels):
        p = os.path.join(PANEL_DIR, fname)
        assert os.path.exists(p), f"Missing V7C QA panel: {p}"
        im = Image.open(p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        gx = idx * pw
        sheet.paste(im, (gx, 0))
        draw.rectangle([gx, 0, gx + pw, 30], fill=(12, 15, 22))
        draw.text((gx + 10, 6), label, fill=(130, 232, 255), font=font)
        draw.rectangle([gx, 0, gx + pw - 1, ph - 1], outline=(72, 92, 124), width=2)

    sheet.save(OUT_SHEET, "PNG")
    print(f"SAVED_V7C_PLATES_QA_SHEET: {OUT_SHEET} ({os.path.getsize(OUT_SHEET) // 1024} KB)")


def print_audit():
    p = os.path.join(SCRIPTS_V3_DIR, "report_v7c_bridge_metal_plates.json")
    items = json.load(open(p, "r", encoding="utf-8"))
    print(f"=== V7C BRIDGE METAL CONTAINMENT PLATES AUDIT ({len(items)} FBXs) ===")
    for x in items:
        errs = x.get("qa_errors") or []
        print(f"  {x['name']:36s} | {x.get('tris',0):5d} tris | {x.get('fbx_kb',0):6.1f} KB | dims={x.get('dims_xyz')} | z={x.get('z_min_max')} | mats={x.get('materials')} | errs={len(errs)}")
        for e in errs:
            print(f"      ERR: {e}")


if __name__ == "__main__":
    stitch()
    print_audit()

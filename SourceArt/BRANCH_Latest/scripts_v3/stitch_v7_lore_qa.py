r"""
Stitch the 3 rendered CPU Cycles V7 Bridge Lore & Splitter QA panels into
`C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v7_bridge_lore_and_splitter_qa.png`
AND print exact verified metrics for all 3 new FBXs!
"""

import json
import os
from PIL import Image, ImageDraw, ImageFont

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
SCRATCH_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch"
PANEL_DIR = os.path.join(SCRIPTS_V3_DIR, "_v7_lore_qa_panels")
OUT_SHEET = os.path.join(SCRATCH_DIR, "v7_bridge_lore_and_splitter_qa.png")


def stitch():
    panels = [
        ("1. Dried Guava Splitter V7 (Upright Grip + Stabbed Tip-Down)", "p1_guava_splitter_v7.png"),
        ("2. Bridge Ancestral Rift Seal V7 (4.6m Ø, <=0.022m Flat + Splitter)", "p2_ancestral_seal_v7.png"),
        ("3. Rift-Touched Odd Berry Bush V7 (Small-Leaf + Luminous Berries)", "p3_rift_berry_bush_v7.png"),
    ]
    pw, ph = 640, 540
    sheet = Image.new("RGB", (pw * 3, ph), (14, 17, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, fname) in enumerate(panels):
        p = os.path.join(PANEL_DIR, fname)
        assert os.path.exists(p), f"Missing V7 Lore QA panel: {p}"
        im = Image.open(p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        gx = idx * pw
        sheet.paste(im, (gx, 0))
        draw.rectangle([gx, 0, gx + pw, 28], fill=(12, 15, 22))
        draw.text((gx + 8, 6), label, fill=(130, 232, 255), font=font)
        draw.rectangle([gx, 0, gx + pw - 1, ph - 1], outline=(72, 92, 124), width=2)

    sheet.save(OUT_SHEET, "PNG")
    print(f"SAVED_V7_LORE_QA_SHEET: {OUT_SHEET} ({os.path.getsize(OUT_SHEET) // 1024} KB)")


def print_audit():
    p = os.path.join(SCRIPTS_V3_DIR, "report_v7_bridge_lore_and_splitter.json")
    items = json.load(open(p, "r", encoding="utf-8"))
    print(f"=== V7 BRIDGE LORE & SPLITTER AUDIT ({len(items)} FBXs) ===")
    for x in items:
        errs = x.get("qa_errors") or []
        print(f"  {x['name']:42s} | {x.get('tris',0):5d} tris | {x.get('fbx_kb',0):6.1f} KB | dims={x.get('dims_xyz')} | z={x.get('z_min_max')} | mats={x.get('materials')} | errs={len(errs)}")
        for e in errs:
            print(f"      ERR: {e}")


if __name__ == "__main__":
    stitch()
    print_audit()

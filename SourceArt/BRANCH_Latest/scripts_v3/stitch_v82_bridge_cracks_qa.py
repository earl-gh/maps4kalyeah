r"""
Stitch 4 V8.2 Bridge A & Bridge B Top-Down + 3/4 QA panels into:
  `C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v8_build\v82_organic_bridge_cracks_qa.png`
"""

import json
import os
from PIL import Image, ImageDraw, ImageFont

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
OUT_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v8_build"
os.makedirs(OUT_DIR, exist_ok=True)
PANEL_DIR = os.path.join(SCRIPTS_V3_DIR, "_v82_bridges_qa")
OUT_SHEET = os.path.join(OUT_DIR, "v82_organic_bridge_cracks_qa.png")


def main():
    panels = [
        ("1. Bridge A Top-Down — Random SW->NE Tectonic Shatter (0 Grid, 5 Y-Forks, 3 Blind Cracks)", "p1_a_topdown.png"),
        ("2. Bridge A 3/4 — 12cm Thick Silver + Variable-Width Cyan Cracks + Smooth Fountain (0 Collars)", "p2_a_34.png"),
        ("3. Bridge B Top-Down — Opposite NW->SE Tectonic Shatter (0 Grid, 5 Y-Forks, 3 Blind Cracks)", "p3_b_topdown.png"),
        ("4. Bridge B 3/4 — 12cm Thick Silver + Variable-Width Cyan Cracks + Site B Covers (0 Collars)", "p4_b_34.png"),
    ]
    pw, ph = 800, 640
    sheet = Image.new("RGB", (pw * 2, ph * 2), (14, 17, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, fname) in enumerate(panels):
        p = os.path.join(PANEL_DIR, fname)
        assert os.path.exists(p), f"Missing V8.2 panel: {p}"
        im = Image.open(p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        gx = (idx % 2) * pw
        gy = (idx // 2) * ph
        sheet.paste(im, (gx, gy))
        draw.rectangle([gx, gy, gx + pw, gy + 28], fill=(12, 16, 24))
        draw.text((gx + 10, gy + 6), label, fill=(138, 240, 255), font=font)
        draw.rectangle([gx, gy, gx + pw - 1, gy + ph - 1], outline=(76, 102, 134), width=2)

    sheet.save(OUT_SHEET, "PNG")
    print(f"SAVED_V82_BRIDGES_QA: {OUT_SHEET} ({os.path.getsize(OUT_SHEET) // 1024} KB)")
    rep = json.load(open(os.path.join(SCRIPTS_V3_DIR, "report_v8_silver_bridges.json"), "r", encoding="utf-8"))
    for x in rep:
        print(f"  {x['name']:34s} | {x['tris']:5d} tris | {x['fbx_kb']:6.1f} KB | dims={x['dims_xyz']} | errs={len(x['qa_errors'])} {x['qa_errors']}")


if __name__ == "__main__":
    main()

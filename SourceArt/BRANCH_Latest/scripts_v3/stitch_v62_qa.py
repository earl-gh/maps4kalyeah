r"""
Stitch the 6 rendered V6.2 Organic Imperfection QA panels into
`C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v62_imperfect_props_covers_vista_qa.png`
AND print a clean consolidated V6.2 audit summary!
"""

import json
import os
from PIL import Image, ImageDraw, ImageFont

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
SCRATCH_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch"
PANEL_DIR = os.path.join(SCRIPTS_V3_DIR, "_v62_qa_panels")
OUT_SHEET = os.path.join(SCRATCH_DIR, "v62_imperfect_props_covers_vista_qa.png")


def stitch():
    panels = [
        ("1. Chipped & Canted Covers: Ticket, Colonial, Octagonal, Planter & Jersey", "p1_chipped_site_covers.png"),
        ("2. Chipped Cistern, Twisted CargoStack, Puente de Binondo & Church Steps", "p2_cistern_cargo_bridge_church.png"),
        ("3. Rough-Pour Unfinished LRT-1 Terminus & Uneven Splayed Rebar Pier", "p3_lrt1_rough_pour_rebar.png"),
        ("4. Street Furniture: MeralcoPole, HeritageLamp, Trapal, Crates & Bamboo", "p4_street_furniture_asymmetry.png"),
        ("5. Crooked 3D Signage (0.00% AR) & Imperfect 2026 Rooftops (AC & Tank)", "p5_rooftops_and_crooked_signs.png"),
        ("6. Broken 2026 Manila Vista: Unfinished Rooftop Frames, Penthouses & Tanks", "p6_broken_vista_skyline.png"),
    ]
    pw, ph = 640, 512
    sheet = Image.new("RGB", (pw * 3, ph * 2), (16, 18, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, fname) in enumerate(panels):
        p = os.path.join(PANEL_DIR, fname)
        assert os.path.exists(p), f"Missing V6.2 QA panel: {p}"
        im = Image.open(p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        gx, gy = (idx % 3) * pw, (idx // 3) * ph
        sheet.paste(im, (gx, gy))
        draw.rectangle([gx, gy, gx + pw, gy + 26], fill=(12, 15, 22))
        draw.text((gx + 8, gy + 5), label, fill=(252, 220, 138), font=font)
        draw.rectangle([gx, gy, gx + pw - 1, gy + ph - 1], outline=(76, 88, 114), width=2)

    sheet.save(OUT_SHEET, "PNG")
    print(f"SAVED_V62_QA_SHEET: {OUT_SHEET} ({os.path.getsize(OUT_SHEET) // 1024} KB)")


def print_audit():
    p = os.path.join(SCRIPTS_V3_DIR, "report_v62_imperfect_props_covers_vista.json")
    items = json.load(open(p, "r", encoding="utf-8"))
    print(f"=== V6.2 IMPERFECT EXPORT AUDIT ({len(items)} FBXs) ===")
    total_errs = 0
    for x in items:
        errs = x.get("qa_errors") or []
        total_errs += len(errs)
        extra = f" | max_ar_err={x['max_ar_error_pct']}%" if "max_ar_error_pct" in x else ""
        print(f"  {x['name']:44s} | {x.get('tris',0):6d} tris | {x.get('fbx_kb',0):7.1f} KB | dims={x.get('dims_xyz')}{extra} | errs={len(errs)}")
        for e in errs:
            print(f"      ERR: {e}")
    print(f"TOTAL_QA_ERRORS={total_errs}")


if __name__ == "__main__":
    stitch()
    print_audit()

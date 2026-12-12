r"""Stitch the 6 V4.1 close-up proof panels into a crisp 1920x1024 QA sheet at scratch/v41_hero_bevel_and_fountain_qa.png."""

import os
from PIL import Image, ImageDraw, ImageFont

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
SCRATCH_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch"
TMP_V41_DIR = os.path.join(SCRIPTS_V3_DIR, "_v41_qa_panels")
OUT_V41_SHEET = os.path.join(SCRATCH_DIR, "v41_hero_bevel_and_fountain_qa.png")


def main():
    panels = [
        ("1. Binondo Church Arches V4.1 (0deg Normal Dev, ZERO Blue Stripes!)", "v41_p1_church_arches.png"),
        ("2. Baroque Fountain V4.1 (48-Seg Silky Basin Rim + FountainJet)",      "v41_p2_fountain_smooth.png"),
        ("3. B Ticket Kiosk V4.1 (ZERO 1px Seams + Clean Turnstile Caps)",     "v41_p3_kiosk_seams.png"),
        ("4. NEW Organic 12-Seg Warm-Bark Balete Roots + CrackFern",           "v41_p4_balete_roots.png"),
        ("5. West 1896 Vista V4.1 (Organic Layered Groves, ZERO N64 Balls!)",  "v41_p5_vista_west_trees.png"),
        ("6. Hero Vehicles & Covers V4.1 (0 Cross-Band UV, Neutral Col.B)",    "v41_p6_heroes_clean.png"),
    ]
    pw, ph = 640, 512
    sheet = Image.new("RGB", (pw * 3, ph * 2), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, fname) in enumerate(panels):
        p = os.path.join(TMP_V41_DIR, fname)
        assert os.path.exists(p), f"Missing V4.1 panel: {p}"
        im = Image.open(p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        gx, gy = (idx % 3) * pw, (idx // 3) * ph
        sheet.paste(im, (gx, gy))
        draw.rectangle([gx, gy, gx + pw, gy + 28], fill=(12, 15, 22))
        draw.text((gx + 10, gy + 6), label, fill=(250, 218, 138), font=font)
        draw.rectangle([gx, gy, gx + pw - 1, gy + ph - 1], outline=(70, 82, 108), width=2)

    sheet.save(OUT_V41_SHEET, "PNG")
    print(f"SAVED V4.1 QA SHEET: {OUT_V41_SHEET} ({os.path.getsize(OUT_V41_SHEET) // 1024} KB)")


if __name__ == "__main__":
    main()

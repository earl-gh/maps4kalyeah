r"""Stitch the 6 V5 Hero/Props/Vista CPU Cycles QA panels into scratch/v5_hero_props_vista_qa.png."""

import os
from PIL import Image, ImageDraw, ImageFont

SCRIPTS_V3_DIR = r"C:\Users\Jnorlynne\Downloads\maps\SourceArt\BRANCH\scripts_v3"
SCRATCH_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch"
TMP_DIR = os.path.join(SCRIPTS_V3_DIR, "_v5_qa_panels")
OUT_SHEET = os.path.join(SCRATCH_DIR, "v5_hero_props_vista_qa.png")

PANELS = [
    ("1. Landmarks V5 (World-Planar Masonry, Rose Glow, Smooth Fountain)", "v5_p1_landmarks_calibrated.png"),
    ("2. Vista V5 Aerial (West Bay + North Estero ONLY, Solid City Skirt!)", "v5_p2_vista_ground_skirt.png"),
    ("3. Grounded Props V5 (Trapal Posts, Flush Coil, Z=0 Spout, Bottles)", "v5_p3_grounded_props.png"),
    ("4. Scale-Calibrated V5 (L300 3-Band, 2.4m Yero, 2x2 Crates, Lit Kiosk)", "v5_p4_covers_l300_scale.png"),
    ("5. NEW 1896 Dressing V5 (Lit Arch Insert, Striped Awning, Clean Bark)", "v5_p5_new_1896_dressing.png"),
    ("6. NEW 2026 Dressing V5 (AC+Laundry, Tank Cradle, Underpass Niche)", "v5_p6_new_2026_dressing.png"),
]

pw, ph = 640, 512
sheet = Image.new("RGB", (pw * 3, ph * 2), (16, 18, 24))
draw = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 15)
except Exception:
    font = ImageFont.load_default()

for idx, (label, fname) in enumerate(PANELS):
    p = os.path.join(TMP_DIR, fname)
    assert os.path.exists(p), f"Missing V5 QA panel: {p}"
    im = Image.open(p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
    gx, gy = (idx % 3) * pw, (idx // 3) * ph
    sheet.paste(im, (gx, gy))
    draw.rectangle([gx, gy, gx + pw, gy + 28], fill=(10, 13, 20))
    draw.text((gx + 10, gy + 5), label, fill=(252, 222, 144), font=font)
    draw.rectangle([gx, gy, gx + pw - 1, gy + ph - 1], outline=(76, 90, 118), width=2)

sheet.save(OUT_SHEET, "PNG")
print(f"SAVED V5 QA SHEET: {OUT_SHEET} ({os.path.getsize(OUT_SHEET) // 1024} KB)")

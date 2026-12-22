"""Label every key view in every camera on one sheet. Run render_views.py for each camera first (see README)."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

from render_minimap import BG, DIM, WHITE, font

HERE = Path(__file__).resolve().parent
W, H, L = 400, 225, 230
COLS = [("Hip", ""), ("Hip, left shoulder", "_hip_left"), ("Shoulder", "_shoulder"), ("Aim", "_ads"), ("Small skill", "_skill"), ("Ultimate", "_ultimate")]
views = json.loads((HERE / "key_views.json").read_text(encoding="utf-8"))
s = Image.new("RGB", (L + W * 6, 60 + (H + 6) * len(views)), BG)
d = ImageDraw.Draw(s)
for c, (name, _) in enumerate(COLS):
    d.text((L + W * c + 10, 30), name, font=font(24, "Bold"), fill=WHITE, anchor="lm")
for r, v in enumerate(views):
    y = 60 + r * (H + 6)
    head, _, tail = v["name"].partition(": ")
    d.text((14, y + 90), head, font=font(20, "Bold"), fill=WHITE, anchor="lm")
    d.text((14, y + 118), tail, font=font(16), fill=DIM, anchor="lm")
    for c, (_, tag) in enumerate(COLS):
        f = HERE / ("review/views" if not tag else "build/cams") / f"{v['id']}{tag}.jpg"
        s.paste(Image.open(f).resize((W - 4, H), Image.LANCZOS), (L + W * c, y))
s.save(HERE / "review" / "cameras.jpg", quality=84)

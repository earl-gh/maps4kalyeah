"""Paste pictures into one sheet: python sheet.py out.jpg columns cell_width files..."""
import sys
from PIL import Image

out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
files = sys.argv[4:]
h = w * 9 // 16
s = Image.new("RGB", (cols * w, -(-len(files) // cols) * h))
for i, p in enumerate(files):
    s.paste(Image.open(p).convert("RGB").resize((w, h)), (i % cols * w, i // cols * h))
s.save(out, quality=88)

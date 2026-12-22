#!/bin/sh
# From the BRANCH_V10 folder: sh corner/draft.sh key|close [size]. Builds, renders one set, joins it into one sheet.
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
SET=${1:-key}
SIZE=${2:-960x540}
if [ "$3" != "keep" ]; then
  LOG=$("$B" -b --factory-startup --python-exit-code 1 -P corner/build_corner.py 2>&1) || { echo "$LOG" | tail -12; echo "BUILD FAILED, nothing rendered"; exit 1; }
  echo "$LOG" | grep CORNER | cut -c1-40
fi
if [ "$SET" = close ]; then ARGS="--views corner/closeups.json"; IDS="21_fountain 22_sign 23_street 24_hell"
else ARGS="--only 03,04,06,02"; IDS="02_a_long 03_a_site 04_imprenta 06_azotea"; fi
"$B" -b build/corner.blend -P render_views.py -- $ARGS --size "$SIZE" --samples 12 --ao --look --out build/corner 2>&1 | grep -E "Error|Traceback|, line"
python - $IDS <<'P'
import sys
from PIL import Image
a = [Image.open(f"build/corner/{i}.jpg") for i in sys.argv[1:]]
w, h = a[0].size
s = Image.new("RGB", (2 * w, 2 * h))
for i, m in enumerate(a):
    s.paste(m, (i % 2 * w, i // 2 * h))
s.save("build/corner/sheet.jpg", quality=90)
P

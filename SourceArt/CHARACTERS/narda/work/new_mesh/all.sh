set -e
blender -b -P uv.py 2>&1 | grep -E "OUT|Error|line" | grep -v islands
python3 ras.py >/dev/null
for k in 0 1 2 3; do python3 near.py $k & done; wait
python3 dens.py | grep head; python3 paint.py

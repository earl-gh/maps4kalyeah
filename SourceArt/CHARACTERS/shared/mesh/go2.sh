set -e
python3 base.py | grep -E "all points"; python3 cuts.py >/dev/null; blender -b -P uv.py 2>&1 | grep -E "OUT sheet|Error"; python3 pack.py; python3 uvq.py | head -4

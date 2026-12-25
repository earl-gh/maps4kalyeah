set -e
python3 base.py | grep -E "round,|all points|lost"
python3 cuts.py
blender -b -P uv.py 2>&1 | grep -E "OUT|Error|line"
python3 uvq.py

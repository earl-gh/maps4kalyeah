#!/usr/bin/env bash
# Check the outline and build everything Review 1 needs: bash outline.sh [rounds of bots]. BLENDER names the program when it is not on the path.
set -uo pipefail
cd "$(dirname "$0")"; mkdir -p build review
B="${BLENDER:-blender}"
python3 validate_layout.py --json review/rules.json > build/rules.txt 2>&1 & rules=$!
python3 render_minimap.py > build/minimap.txt 2>&1 & map=$!
python3 simulate_bots.py --rounds "${1:-600}" --json review/bots.json > build/bots.txt 2>&1 & bots=$!
"$B" -b --factory-startup --python-exit-code 1 -P build_greybox.py > build/greybox.txt 2>&1; grey=$?
bad=0
wait $rules || { bad=1; grep -E "FAIL|Error" build/rules.txt; }
wait $map || { bad=1; tail -3 build/minimap.txt; }
wait $bots || { bad=1; tail -3 build/bots.txt; }
[ $grey = 0 ] || { bad=1; tail -5 build/greybox.txt; }
tail -1 build/rules.txt; grep "attack wins" build/bots.txt; grep GREYBOX build/greybox.txt
[ $bad = 0 ] && echo "OUTLINE passed" || { echo "OUTLINE stopped"; exit 1; }

#!/usr/bin/env bash
# Export the corner and run every local check, one Blender at a time. Run from SourceArt/BRANCH_V10 after build_corner.py.
# BLENDER names the program when it is not on the path. Prints GATE passed, or GATE stopped with the reason above it.
set -uo pipefail
B="${BLENDER:-blender}"; out=build/gate; mkdir -p $out
rm -f build/export.blend $out/*.txt   # a failed export must not leave the old one to be checked
"$B" -b build/corner.blend --python-exit-code 1 -P corner/export_unity.py > $out/export.txt 2>&1 || { tail -20 $out/export.txt; echo "GATE stopped: export"; exit 1; }
"$B" -b build/export.blend -P corner/check_visible.py > $out/visible.txt 2>&1
"$B" -b build/export.blend -P corner/check_double.py > $out/double.txt 2>&1
"$B" -b build/corner.blend -P corner/check_clip.py 2>&1 | grep -E "CLIP|CUT|PLANTS|Error" | python3 corner/clip_groups.py > $out/clip.txt
"$B" -b build/corner.blend -P corner/check_footprint.py > $out/footprint.txt 2>&1
python3 -m unittest discover -s tests > $out/tests.txt 2>&1
python3 validate_layout.py > $out/layout.txt 2>&1
grep -hE "^(CULL|LIFT|VISIBLE|EXPORTED)|SEEN views|DOUBLES|doubled places|^CLIP|FOOTPRINT|rules pass" $out/*.txt
bad=0
need() { grep -qE "$1" "$out/$2.txt" || { echo "FAILED $2: no line like '$1'"; bad=1; }; }
need "missing parts: 0$" visible; need "holes: 0$" visible; need "DOUBLES passed" double; need ", 0 cuts" clip
need "limit 0.15" footprint; need "^OK" tests; need "54 of 54" layout
grep -qiE "error|fail|OUT" $out/footprint.txt $out/clip.txt && { echo "FAILED footprint or clip"; bad=1; }
[ $bad = 0 ] && echo "GATE passed" || { echo "GATE stopped"; exit 1; }

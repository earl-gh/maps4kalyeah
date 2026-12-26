#!/usr/bin/env bash
# Export the corner, then run every local check: one at a time, or side by side with SIDE=1 (about 2 GB of memory per Blender). Run from SourceArt/BRANCH_V10 after build_corner.py.
# BLENDER names the program when it is not on the path. Prints GATE passed, or GATE stopped with the reason above it.
set -uo pipefail
B="${BLENDER:-blender}"; out=build/gate; mkdir -p $out
rm -f build/export.blend $out/*.txt   # a failed export must not leave the old one to be checked
"$B" -b build/corner.blend --python-exit-code 1 -P corner/export_unity.py > $out/export.txt 2>&1 || { tail -20 $out/export.txt; echo "GATE stopped: export"; exit 1; }
run() { if [ "${SIDE:-0}" = 1 ]; then "$@" & else "$@"; fi; }
b() { "$B" -b "build/$1.blend" -P "corner/$2.py" > "$out/$3.txt" 2>&1; }
clip() { "$B" -b build/corner.blend -P corner/check_clip.py 2>&1 | grep -E "CLIP|CUT|PLANTS|Error" | python3 corner/clip_groups.py > $out/clip.txt; }
tests() { python3 -m unittest discover -s tests > $out/tests.txt 2>&1; }
floating() { b export check_floating floating; python3 corner/check_floating.py > $out/floating.txt 2>&1; }
layout() { python3 validate_layout.py > $out/layout.txt 2>&1; }
run b export check_visible visible
run b export check_double double
run b export check_backs backs
run clip
run floating
run b corner check_footprint footprint
run tests
run layout
wait
grep -hE "^(CULL|LIFT|BACKS|ONE-SIDED|VISIBLE|EXPORTED)|SEEN views|DOUBLES|doubled places|^CLIP|FOOTPRINT|^FRONTS|^BOARDS|^FLOATING|rules pass" $out/*.txt
bad=0
need() { grep -qE "$1" "$out/$2.txt" || { echo "FAILED $2: no line like '$1'"; bad=1; }; }
need "missing parts: 0$" visible; need "holes: 0$" visible; need "DOUBLES passed" double; need "ONE-SIDED passed" backs; need ", 0 cuts" clip
need "limit 0.15" footprint; need ", 0 buried" footprint; need ", 0 cropped" footprint; need "cells, 0 parts" floating; need "^OK" tests; need "54 of 54" layout
grep -qiE "error|fail|OUT" $out/footprint.txt $out/clip.txt $out/floating.txt && { echo "FAILED footprint, clip or floating"; bad=1; }
[ $bad = 0 ] && echo "GATE passed" || { echo "GATE stopped"; exit 1; }

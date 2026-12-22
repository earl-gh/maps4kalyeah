#!/bin/sh
# Rebuild the greybox and draft every key view: sh draft.sh [view numbers]
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
"$B" -b --factory-startup -P build_greybox.py 2>&1 | grep -E "GREYBOX|Error|Traceback|, line"
"$B" -b build/greybox.blend -P render_views.py -- --only "${1:-01,02,03,04,05,06,07,08,09,10}" --size 960x540 --samples 12 --out build/draft 2>&1 | grep -E "VIEW|Error|Traceback|, line"

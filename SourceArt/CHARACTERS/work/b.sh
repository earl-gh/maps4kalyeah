#!/usr/bin/env bash
# Runs Blender scripts one after another: bash work/b.sh "narda/work/imp.py" "narda/work/fin.py -- new". BLENDER names the program.
cd "$(dirname "$0")/.."
for j in "$@"; do "${BLENDER:-blender}" -b --factory-startup --python-exit-code 1 --python $j 2>&1 | grep "^OUT\|Error\|line [0-9]"; done

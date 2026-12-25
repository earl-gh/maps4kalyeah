#!/usr/bin/env bash
# one hero onto the current motion code. connect.sh hero.fbx albedo.png work_folder [plain]   Reads the hero, never changes it
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)";K="$H/../../assets/kit";W="$3";mkdir -p "$W/site"
blender -b --python-exit-code 1 -P "$H/read_hero.py" -- "$1" "$W/hero.npz" 2>&1 | grep -E "^OUT|Error|assert"
python3 "$H/make_hero.py" "$W/hero.npz" "$K/gray_kid/kid.json" "$W/site/hero.json"
cp "$H/../motion/core.js" "$H/hero.js" "$K/gray_kid/three.min.js" "$W/site/";cp "$2" "$W/site/a.png"
python3 "$H/page_any.py" "$K/gray_kid/film.html" "$W/site" "${4:-}"
node "$H/check_hero.js" "$W/site/core.js" "$W/site/hero.js" "$W/site/hero.json"

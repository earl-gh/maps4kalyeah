#!/usr/bin/env bash
# Builds the work folder in which Narda runs exactly as she left the first conversation. setup.sh work_folder [SourceArt/CHARACTERS of the repo]
# work/nrd motion, film and checks. work/n43 mesh, texture, cloth pattern. work/play gray kid. work/tirout slingshot
set -euo pipefail
S="$(cd "$(dirname "$0")/.." && pwd)";K="$S/assets/kit";mkdir -p "$1";W="$(cd "$1" && pwd)";C="${2:-/none}";[ -d "$C" ] && C="$(cd "$C" && pwd)"
[ -e "$W/nrd/narda.js" ] && { echo "$W already holds a work folder, choose a new one so nothing is lost";exit 1; }
mkdir -p "$W/nrd/site" "$W/n43" "$W/play/site" "$W/tirout"
cp "$S"/scripts/motion/* "$W/nrd/";cp "$S"/scripts/mesh/* "$W/n43/";cp "$K"/gray_kid/* "$W/play/site/";cp "$K/gray_kid/kid.json" "$W/play/";cp "$K"/narda/sling/* "$W/tirout/"
cp "$K"/narda/mesh/* "$W/n43/";for f in "$K"/narda/film/*;do case "$f" in *.png) cp "$f" "$W/nrd/site/";; *) cp "$f" "$W/nrd/";; esac;done
cp "$W/nrd/narda.json" "$W/n43/";cp "$W/nrd/site/a.png" "$W/n43/alb.png";cp "$W/nrd/site/n.png" "$W/n43/nrm.png";cp "$W/nrd/site/r.png" "$W/n43/ro.png";cp "$W"/nrd/site/w?.png "$W/nrd/site/pouch.png" "$W/n43/"
grep -rlE "__WORK__|__CHARS__" "$W" --include=*.py --include=*.js --include=*.sh | xargs -r sed -i "s#__WORK__#$W#g;s#__CHARS__#$C#g"
cp "$K"/berry/* "$W/nrd/site/";cd "$W/nrd";cp core.js drape.js berry.js narda.js narda.json "$W/play/site/three.min.js" site/;python3 page.py
echo "ready: $W";[ "$C" = /none ] && echo "without the repo folder the steps that read clips0.npz or m0.blend do not run" || true

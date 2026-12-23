#!/usr/bin/env bash
# Puts a `blender` command (5.3.1, no window) on a Linux cloud machine that cannot reach blender.org.
# It uses the official bpy package from PyPI. Needs Python 3.13. Run once per new machine: bash SourceArt/blender_linux.sh
set -euo pipefail
D=/opt/bl; mkdir -p $D
python3 -m venv $D/v
$D/v/bin/pip -q install bpy==5.3.1 numpy scipy pillow
cat > $D/blender.py <<'PY'
"""Stand-in for the blender program using the official bpy package: -b [file] --factory-startup --python-exit-code N -P script -- args."""
import sys, os, runpy, traceback
sys.argv[0] = "blender"
av = sys.argv[1:]; own = av[:av.index("--")] if "--" in av else av
import bpy
if "--version" in own: print("Blender", bpy.app.version_string); sys.exit()
code = 0; i = 0; fact = "--factory-startup" in own
bpy.ops.wm.read_factory_settings() if fact else None
while i < len(own):
    a = own[i]
    if a in ("-b", "--background", "--factory-startup"): pass
    elif a == "--python-exit-code": i += 1; code = int(own[i])
    elif a in ("-P", "--python"):
        i += 1; p = os.path.abspath(own[i]); 
        try: runpy.run_path(p, run_name="__main__")
        except SystemExit as e:
            sys.stdout.flush(); sys.stderr.flush()
            if e.code: print(e.code) if isinstance(e.code, str) else None; sys.stdout.flush(); os._exit(e.code if isinstance(e.code, int) else 1)
        except BaseException:
            traceback.print_exc()
            if code: sys.stdout.flush(); sys.stderr.flush(); os._exit(code)
    elif not a.startswith("-"): bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a))
    else: print("unsupported option", a); os._exit(2)
    i += 1
sys.stdout.flush(); sys.stderr.flush(); os._exit(0)
PY
printf '#!/bin/sh\nexec /opt/bl/v/bin/python /opt/bl/blender.py "$@"\n' > /usr/local/bin/blender
chmod +x /usr/local/bin/blender
blender --version

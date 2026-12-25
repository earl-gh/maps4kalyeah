#!/usr/bin/env bash
# Blender 5.3.1 without a window on a cloud machine: the Python package bpy behind a "blender" command
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)";mkdir -p /opt/bl;python3 -m venv /opt/bl/v;/opt/bl/v/bin/pip -q install bpy==5.3.1 numpy scipy pillow numba || /opt/bl/v/bin/pip -q install bpy==5.3.1 --extra-index-url https://download.blender.org/pypi/ numpy scipy pillow numba
cp "$H/blender.py" /opt/bl/;printf '#!/bin/sh\nexec /opt/bl/v/bin/python /opt/bl/blender.py "$@"\n' > /usr/local/bin/blender;chmod +x /usr/local/bin/blender;blender --version | head -1

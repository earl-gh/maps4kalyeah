# Sourced on the runner: reads the serial from the licence file, hides it, and finds the project's Unity version.
set -euo pipefail
UNITY_SERIAL=$(python3 -c '
import base64, os, re, sys
found = re.search(r"<DeveloperData Value=\"([^\"]+)\"", os.environ["UNITY_LICENSE"])
if not found:
    sys.exit("UNITY_LICENSE holds no DeveloperData field. Copy the whole .ulf file.")
print(base64.b64decode(found.group(1))[4:].decode("ascii"))')
echo "::add-mask::$UNITY_SERIAL"
UNITY_VERSION=$(sed -n 's/^m_EditorVersion: //p' ProjectSettings/ProjectVersion.txt)
export UNITY_SERIAL UNITY_VERSION

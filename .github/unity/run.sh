#!/usr/bin/env bash
# Runs inside the Unity container: take a licence seat, run each method, always give the seat back.
# Arguments: Method or Method:play (play means the method quits Unity by itself).
# The log is public, so only chosen lines are printed.
set -uo pipefail
cd /project
give_back() {
  unity-editor -batchmode -nographics -quit -logFile /dev/null -returnlicense \
    -username "$UNITY_EMAIL" -password "$UNITY_PASSWORD" || echo "Seat return failed"
}
trap give_back EXIT
unity-editor -batchmode -nographics -quit -logFile /dev/null \
  -serial "$UNITY_SERIAL" -username "$UNITY_EMAIL" -password "$UNITY_PASSWORD"
echo "Activation exit code: $?"

if [ -n "${SOFTWARE_GL:-}" ]; then
  (apt-get update && apt-get install -y --no-install-recommends libgl1-mesa-dri libglx-mesa0 mesa-vulkan-drivers) > /tmp/apt.log 2>&1 || tail -5 /tmp/apt.log
fi
for job in "$@"; do
  method="${job%%:*}"
  flags=(-quit)
  [ "$job" = "$method" ] || flags=()
  echo "== $method"
  SECONDS=0
  timeout 85m unity-editor -batchmode -projectPath /project -logFile /tmp/run.log ${GRAPHICS:-} \
    -executeMethod "Branch.Editor.$method" "${flags[@]}" ${TARGET:+-buildTarget "$TARGET"}
  code=$?
  grep -E "^\[V10|error CS|Exception:|Shader error|Error building|GfxDevice|Renderer:|Version:  |Failed to|Aborting|executeMethod" /tmp/run.log \
    | grep -viE "licen|serial|username|password|token" | sort -u -k1,200 --stable | head -900
  grep -A5 "Exception: " /tmp/run.log | grep -viE "licen|serial|username|password|token" | head -14
  echo "== $method exit code $code after ${SECONDS}s"
  if [ $code -ne 0 ]; then
    # Gradle hides its cause above the Unity stack trace, so print that block first.
    grep -E -A8 "What went wrong|FAILURE: Build|Could not (resolve|download|GET)" /tmp/run.log \
      | grep -viE "licen|serial|username|password|token|entitle" | sed -E "s/[A-Za-z0-9_=-]{32,}/<long>/g" | head -60
    grep -E "wasm-ld|emcc|emscripten|undefined symbol|Killed|out of memory|LLVM ERROR|error: |[Ll]ightmap|[Bb]ake" /tmp/run.log | cut -c1-400 | grep -viE "licen|serial|username|password|token|entitle" | sed -E "s/[A-Za-z0-9_=-]{32,}/<long>/g" | tail -20
    grep -viE "licen|serial|username|password|token|entitle" /tmp/run.log | sed -E "s/[A-Za-z0-9_=-]{32,}/<long>/g" | tail -80
    exit $code
  fi
done

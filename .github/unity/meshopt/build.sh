#!/usr/bin/env bash
# Builds libmeshopt.so for the Unity container from the official source: https://github.com/zeux/meshoptimizer (MIT licence, see LICENSE.md).
set -euo pipefail
cd "$(dirname "$0")"; src=$(mktemp -d)
git clone -q --depth 1 -b v1.3 https://github.com/zeux/meshoptimizer "$src"
# No C++ library inside, so it loads on any Linux. The two calls it needs from there are written out here.
printf '#include <stdlib.h>\nvoid* operator new(size_t n){return malloc(n);}\nvoid operator delete(void* p) noexcept {free(p);}\n' > "$src/new.cpp"
g++ -O3 -DNDEBUG -shared -fPIC -fno-math-errno -fno-exceptions -fno-rtti -nostdlib++ -o libmeshopt.so "$src/src/simplifier.cpp" "$src/src/allocator.cpp" "$src/new.cpp"
strip libmeshopt.so; cp "$src/LICENSE.md" .; rm -rf "$src"

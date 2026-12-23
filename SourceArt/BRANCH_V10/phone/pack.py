"""Turn a Unity web build into a page that plays on a phone, in pieces of 16 MB.

Run: python phone/pack.py <folder of test-build-webgl> <new folder>
"""
import gzip
import hashlib
import json
import shutil
import sys
from pathlib import Path

PIECE = 16 * 1024 * 1024
src, out = Path(sys.argv[1]) / "Build", Path(sys.argv[2])
build = out / "build"
build.mkdir(parents=True, exist_ok=False)
sizes = {}
for kind in ("data", "wasm"):
    raw = (src / f"Web.{kind}.unityweb").read_bytes()
    parts = [raw[i:i + PIECE] for i in range(0, len(raw), PIECE)]
    sizes[kind] = [{"url": f"build/{kind}{n}.bin", "id": hashlib.sha256(p).hexdigest()[:16], "size": len(p)} for n, p in enumerate(parts)]
    for q, part in zip(sizes[kind], parts):
        (out / q["url"]).write_bytes(part)
sizes["total"] = sum(q["size"] for kind in ("data", "wasm") for q in sizes[kind])
(build / "framework.js").write_bytes(gzip.decompress((src / "Web.framework.js.unityweb").read_bytes()))
shutil.copy(src / "Web.loader.js", build / "loader.js")
(build / "list.json").write_text(json.dumps(sizes))
shutil.copy(Path(__file__).with_name("index.html"), out / "index.html")
print("packed", round(sizes["total"] / 1e6), "MB in", len(sizes["data"]) + len(sizes["wasm"]), "pieces")

"""Pack the greybox for the walk page: python build_web.py (after build_greybox.py and render_minimap.py).

Writes web/map.json: triangles as whole centimetres, and collision columns straight from layout_core,
so the page walks on exactly what the validator measured.
"""
import base64
import json
from pathlib import Path

import numpy as np
from PIL import Image

import layout_core as lc

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"


def b64(a):
    return base64.b64encode(a.tobytes()).decode()


def mesh():
    data = json.loads((HERE / "build" / "greybox_mesh.json").read_text())
    verts, index, n = [], [], 0
    for g in data.values():
        v = np.array(g["v"], np.int32).reshape(-1, 3)
        shade = np.full((len(v), 1), round(g["grey"] * 1000), np.int32)
        verts.append(np.hstack([v, shade]))
        index.append(np.array(g["i"], np.uint32) + n)
        n += len(v)
    v = np.vstack(verts)
    if np.abs(v).max() > 32767:
        raise ValueError("a vertex is more than 327 m away")
    return {"v": b64(v.astype("<i2")), "i": b64(np.concatenate(index).astype("<u4"))}


def columns(spec):
    """Each 0.1 m cell is solid up to a, and again between b and c. Heights in 5 cm steps."""
    w = lc.World(spec)
    a = np.maximum(w.floor, np.where(w.solid > -50, w.solid, -50))
    c = np.where(w.slab_b < 50, w.slab_t, -50)
    q = lambda h: np.clip(np.round(h * 20), -1000, 1000).astype(np.int32)
    t = np.stack([q(a), q(np.minimum(w.slab_b, 50)), q(c), w.clip.astype(np.int32)], -1).reshape(-1, 4)
    pal, idx = np.unique(t, axis=0, return_inverse=True)
    idx = idx.ravel()
    cut = np.flatnonzero(np.diff(idx)) + 1
    start = np.concatenate([[0], cut])
    run = np.diff(np.concatenate([start, [len(idx)]]))
    return {"w": w.nx, "h": w.nz, "x0": w.x0, "z0": w.z0, "res": lc.RES, "pal": pal.ravel().tolist(),
            "run": b64(run.astype("<u4")), "idx": b64(idx[start].astype("<u2"))}


def main():
    spec = lc.load()
    WEB.mkdir(exist_ok=True)
    out = {"mesh": mesh(), "grid": columns(spec), "cameras": spec["metrics"]["cameras"], "callouts": spec["callouts"],
           "holds": [h["at"] for h in spec["holds"]], "views": json.loads((HERE / "key_views.json").read_text()),
           "map": [-42.5, 46.5, -46.5, 42.5]}
    (WEB / "map.json").write_text(json.dumps(out, separators=(",", ":")))
    im = Image.open(HERE / "review" / "minimap.png").convert("RGB")
    im.resize((1024, 1024), Image.LANCZOS).save(WEB / "minimap.jpg", quality=80)
    print({f.name: f"{f.stat().st_size / 1e6:.2f} MB" for f in WEB.iterdir() if f.is_file()})


if __name__ == "__main__":
    main()

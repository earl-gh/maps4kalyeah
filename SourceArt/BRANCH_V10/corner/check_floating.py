"""Finds things that hang in the air: every part must reach the ground through parts that touch.

Run:  blender -b build/export.blend -P corner/check_floating.py && python3 corner/check_floating.py
Blender writes the triangles the game gets. Plain Python cuts them into cells of CELL metres and joins the cells that touch. Leaves, wires and
the far skyline are left out, so a thing that only hangs on a wire counts as floating too.
"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILE = ROOT / "build/floating.npz"
TABLE = ROOT.parents[1] / "Assets/_Project/Maps/BRANCH_V10/V10_Visibility.json"
CELL = 0.06        # a gap a little wider than this reads as air
SMALL = 0.30       # metres: smaller scraps are not a structure
SKIP = ("foliage", "leaf", "petal", "vine", "vista", "aura", "cable", "bunting", "spark")
REACH = 58
LOW = -0.85         # the river bank and the land outside lie under this. Their sheets are too wide to cut up, so what goes down this far stands on them


def write():
    import bpy
    names = set(json.loads(TABLE.read_text())["names"])   # only what the game loads
    tris, owner, label = [], [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name not in names or any(s in o.name for s in SKIP):
            continue
        m = o.data
        m.calc_loop_triangles()
        v, t = np.empty(len(m.vertices) * 3, "f4"), np.empty(len(m.loop_triangles) * 3, "i4")
        m.vertices.foreach_get("co", v)
        m.loop_triangles.foreach_get("vertices", t)
        v = v.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
        tris.append(v[t].reshape(-1, 3, 3))
        owner.append(np.full(len(t) // 3, len(label)))
        label.append(o.name)
    np.savez(FILE, tris=np.concatenate(tris).astype("f4"), owner=np.concatenate(owner), label=np.array(label))


def cells(tris, owner):
    """Every cell a triangle passes, packed with its owner in one number so sorting stays quick."""
    side = np.ceil(np.linalg.norm(tris - np.roll(tris, 1, 1), axis=2).max(1) / (CELL * 0.85)).astype(int)
    out = []
    for s in np.unique(side):
        pick = np.flatnonzero(side == s)
        a, b = np.meshgrid(np.arange(s + 1), np.arange(s + 1))
        ok = a + b <= s
        u, v = (a[ok] / max(s, 1)).astype("f4"), (b[ok] / max(s, 1)).astype("f4")
        for c in np.array_split(pick, max(1, len(pick) * len(u) // 3000000)):
            x = tris[c]
            p = x[:, None, 0] * (1 - u - v)[None, :, None] + x[:, None, 1] * u[None, :, None] + x[:, None, 2] * v[None, :, None]
            i = np.floor(p / CELL).astype(np.int64) + 1000
            out.append(np.unique((((i[..., 0] << 24) | (i[..., 1] << 12) | i[..., 2]) << 13 | owner[c][:, None]).ravel()))
    return np.unique(np.concatenate(out))


def scan():
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    d = np.load(FILE)
    near = np.abs(d["tris"][:, :, :2]).max((1, 2)) < REACH
    both = cells(d["tris"][near], d["owner"][near])
    place, who = np.unique(both >> 13, return_inverse=True)
    a, b = [], []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                step = (dx << 24) + (dy << 12) + dz
                if step > 0:
                    j = np.minimum(np.searchsorted(place, place + step), len(place) - 1)
                    hit = place[j] == place + step
                    a.append(np.flatnonzero(hit))
                    b.append(j[hit])
    low = np.flatnonzero((place & 4095) - 1000 < LOW / CELL)
    a.append(low[:-1])
    b.append(low[1:])
    a, b = np.concatenate(a), np.concatenate(b)
    n, part = connected_components(coo_matrix((np.ones(len(a), bool), (a, b)), shape=(len(place),) * 2), directed=False)
    at = (np.stack([place >> 24, place >> 12 & 4095, place & 4095], 1) - 1000) * CELL
    count = np.bincount(part)
    bad = []
    for k in np.flatnonzero(np.arange(n) != count.argmax()):
        q = at[part == k]
        size = np.linalg.norm(q.max(0) - q.min(0)) + CELL
        if size >= SMALL:
            bad.append((round(float(size), 2), (q.min(0) + q.max(0)) / 2, [str(d["label"][i]) for i in np.unique(both[part[who] == k] & 8191)][:3]))
    print(f"FLOATING {len(place)} cells, {len(bad)} parts hang in the air")
    for size, c, names in sorted(bad, key=lambda r: -r[0])[:40]:
        print(f"  OUT {size} m at x {c[0]:.1f} z {c[1]:.1f} height {c[2]:.1f}: {', '.join(names)}")
    return not bad


if __name__ == "__main__":
    if "bpy" in sys.modules:
        write()
    else:
        sys.exit(0 if scan() else 1)

"""Does a hero fit where the bots' map says so? Reads the collision model that Unity uses and leaves out steps that a wall or a low deck blocks.
Upright capsule, 1.30 m high, feet step up to .38 m."""
import struct
import zlib
from pathlib import Path

import numpy as np

SOLID = Path(__file__).resolve().parents[2] / "Assets/_Project/Maps/BRANCH_V10/Models/SM_V10_NoAutoLOD_COL.fbx"
CODES = {"f": "<f4", "d": "<f8", "l": "<i8", "i": "<i4", "b": "u1"}


def read(path):
    """Points and triangles of the only mesh in a binary FBX, as x, height, z in Unity."""
    b = path.read_bytes()
    wide = struct.unpack("<I", b[23:27])[0] >= 7500
    found = {}

    def node(at):
        end, n, _ = struct.unpack_from("<QQQ" if wide else "<III", b, at)
        at += 24 if wide else 12
        name = b[at + 1:at + 1 + b[at]].decode()
        at += 1 + b[at]
        if end == 0:
            return at, False
        for _ in range(n):
            t = chr(b[at])
            at += 1
            if t in "YCIFDL":
                at += {"Y": 2, "C": 1, "I": 4, "F": 4, "D": 8, "L": 8}[t]
            elif t in "SR":
                at += 4 + struct.unpack_from("<I", b, at)[0]
            else:
                _, packed, size = struct.unpack_from("<III", b, at)
                at += 12
                if name in ("Vertices", "PolygonVertexIndex"):
                    data = b[at:at + size]
                    found[name] = np.frombuffer(zlib.decompress(data) if packed else data, CODES[t])
                at += size
        while at < end:
            at, more = node(at)
            if not more:
                break
        return end, True

    at, more = 27, True
    while more:
        at, more = node(at)
    tri, face = [], []
    for i in found["PolygonVertexIndex"]:
        face.append(~i if i < 0 else i)
        if i < 0:
            tri += [(face[0], face[k], face[k + 1]) for k in range(1, len(face) - 1)]
            face = []
    return found["Vertices"].reshape(-1, 3)[:, [0, 2, 1]][np.array(tri)]


class Solid:
    def __init__(self, path=SOLID):
        t = read(path)
        self.t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-8]
        self.lo, self.hi = self.t.min(1), self.t.max(1)

    def room(self, q, low=.42, high=1.28):
        """Level distance from an upright line over the place q to the nearest solid, 9 when there is none near."""
        lo, hi, best = self.lo, self.hi, 9.
        near = (lo[:, 0] < q[0] + .45) & (hi[:, 0] > q[0] - .45) & (lo[:, 2] < q[2] + .45) & (hi[:, 2] > q[2] - .45) & (lo[:, 1] < q[1] + high) & (hi[:, 1] > q[1] + low)
        for p in self.t[near]:
            poly = list(p)
            for s, h in ((1, q[1] + low), (-1, q[1] + high)):  # only what stands between the knees and the head
                cut = []
                for i, a in enumerate(poly):
                    c = poly[(i + 1) % len(poly)]
                    da, dc = s * (a[1] - h), s * (c[1] - h)
                    if da >= 0:
                        cut.append(a)
                    if da * dc < 0:
                        cut.append(a + (c - a) * (da / (da - dc)))
                poly = cut
                if not poly:
                    break
            if len(poly) < 2:
                continue
            g = np.array(poly)[:, [0, 2]] - [q[0], q[2]]
            n = np.roll(g, -1, 0)
            e = n - g
            u = np.clip(-(g * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1)
            turn = g[:, 0] * n[:, 1] - g[:, 1] * n[:, 0]
            inside = len(g) > 2 and ((turn > 1e-9).all() or (turn < -1e-9).all())
            best = min(best, 0 if inside else np.linalg.norm(g + e * u[:, None], axis=1).min())
        return best

    def open_steps(self, at, start, to):
        """The same lists of steps without the blocked ones. A place that nobody fits in keeps its number but has no steps."""
        fits = np.array([self.room(p) >= .15 for p in at])
        known, s, t = {}, [0], []
        for i in range(len(at)):
            for j in to[start[i]:start[i + 1]]:
                k = (min(i, j), max(i, j))
                if k not in known:
                    a, b = at[k[0]], at[k[1]]
                    known[k] = fits[i] and fits[j] and (np.hypot(a[0] - b[0], a[2] - b[2]) < .9 or all(self.room(a + (b - a) * u) >= .12 for u in (.33, .5, .67)))
                if known[k]:
                    t.append(j)
            s.append(len(t))
        print("places", len(at), "where nobody fits", int((~fits).sum()), "| steps", len(known), "blocked", len(known) - sum(known.values()))
        return s, t

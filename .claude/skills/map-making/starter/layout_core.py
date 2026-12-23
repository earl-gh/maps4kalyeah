"""Shared geometry for the layout: load, check, walk and look.

x points east, z points north, y points up, all in metres.
The world is a 0.1 m height raster with one optional raised slab per cell, so ground
play continues under decks. Walking and sight both read the same raster.
"""
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
SPEC_PATH = HERE / "layout.json"
RES = 0.1
NAV = 0.4
RADIUS = 0.3
EYE = 1.17
STEP = 0.38
HERO = 1.30
FAR = 1e6
SOLID_LISTS = ("buildings", "covers", "platforms", "decks", "stairs", "pits")


def rect_poly(center, size, yaw=0.0):
    """Corners of a rectangle. yaw turns +z toward +x, as in Unity."""
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    out = []
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, z = u * size[0] / 2, v * size[1] / 2
        out.append([center[0] + x * c + z * s, center[1] - x * s + z * c])
    return out


def poly_of(item):
    if "poly" in item:
        return item["poly"]
    if "radius" in item:
        n = item.get("sides", 16)
        return [[item["center"][0] + item["radius"] * math.cos(2 * math.pi * (i + 0.5) / n),
                 item["center"][1] + item["radius"] * math.sin(2 * math.pi * (i + 0.5) / n)] for i in range(n)]
    return rect_poly(item["center"], item["size"], item.get("yaw", 0.0))


def stair_poly(s):
    ax, az = s["from"]
    bx, bz = s["to"]
    n = math.hypot(bx - ax, bz - az)
    px, pz = -(bz - az) / n * s["width"] / 2, (bx - ax) / n * s["width"] / 2
    return [[ax + px, az + pz], [bx + px, bz + pz], [bx - px, bz - pz], [ax - px, az - pz]]


def check_spec(spec):
    """Reject malformed input at the boundary."""
    for key in ("platforms", "decks", "stairs", "pits", "covers", "roofs", "hideouts", "holds", "callouts"):
        spec.setdefault(key, [])
    for key in ("map_id", "bounds", "buildings", "spawns"):
        if key not in spec:
            raise ValueError(f"layout spec is missing '{key}'")
    seen = set()
    for group in SOLID_LISTS:
        for item in spec.get(group, []):
            name = item.get("id")
            if not name or name in seen:
                raise ValueError(f"{group}: missing or repeated id '{name}'")
            seen.add(name)
            if group == "stairs":
                if item["width"] <= 0 or item["from"] == item["to"]:
                    raise ValueError(f"{name}: stair has no size")
                continue
            poly = poly_of(item)
            if len(poly) < 3 or not all(len(p) == 2 and all(math.isfinite(v) for v in p) for p in poly):
                raise ValueError(f"{name}: needs at least three finite points")
            if group in ("buildings", "covers") and item["top"] <= item.get("base", 0):
                raise ValueError(f"{name}: top must be above base")
    return spec


def load(path=SPEC_PATH):
    return check_spec(json.loads(Path(path).read_text(encoding="utf-8-sig")))


class World:
    def __init__(self, spec):
        self.spec = check_spec(spec)
        self.x0, self.x1, self.z0, self.z1 = spec["bounds"]
        self.nx = int(round((self.x1 - self.x0) / RES))
        self.nz = int(round((self.z1 - self.z0) / RES))
        self.X, self.Z = np.meshgrid(self.x0 + (np.arange(self.nx) + 0.5) * RES,
                                     self.z0 + (np.arange(self.nz) + 0.5) * RES)
        shape = self.X.shape
        self.floor = np.zeros(shape, np.float32)      # solid from below up to here
        self.solid = np.full(shape, -FAR, np.float32)  # building and cover tops
        self.slab_b = np.full(shape, FAR, np.float32)  # raised slab underside
        self.slab_t = np.full(shape, -FAR, np.float32)
        self.deck = np.full(shape, np.nan, np.float32)  # walkable top of a raised slab
        self.clip = np.zeros(shape, bool)
        if "floors" in spec:
            inside = np.zeros(shape, bool)
            for f in spec["floors"]:
                inside |= self.mask(f["poly"])
            self.solid[~inside] = 8.0
        for p in spec.get("pits", []):
            self.floor[self.mask(p["poly"])] = p["y"]
        for p in spec.get("platforms", []):
            self.floor[self.mask(poly_of(p))] = p["y"]
        for s in spec.get("stairs", []):
            m = self.mask(stair_poly(s))
            ax, az = s["from"]
            dx, dz = s["to"][0] - ax, s["to"][1] - az
            t = ((self.X - ax) * dx + (self.Z - az) * dz) / (dx * dx + dz * dz)
            self.floor[m] = (s["y0"] + np.clip(t, 0, 1) * (s["y1"] - s["y0"]))[m]
        for d in spec.get("decks", []):
            m = self.mask(poly_of(d))
            self.slab_b[m] = d["y"] - d.get("thick", 0.35)
            self.slab_t[m] = d["y"]
            self.deck[m] = d["y"]
        for item in spec["buildings"] + spec.get("covers", []):
            m = self.mask(poly_of(item))
            base = item.get("base", 0)
            if item.get("clip"):
                self.clip |= m
            on_floor = m & (self.floor >= base - 0.5)
            self.solid[on_floor] = np.maximum(self.solid[on_floor], item["top"])
            up = m & ~on_floor
            self.slab_b[up] = np.minimum(self.slab_b[up], base)
            self.slab_t[up] = np.maximum(self.slab_t[up], item["top"])
        for f in spec.get("roofs", []):  # ceilings stop sight wherever there is no deck
            m = self.mask(f["poly"]) & (self.slab_b >= FAR)
            self.slab_b[m], self.slab_t[m] = f["y"], f["top"]
        self._build_nav()

    def mask(self, poly):
        p = np.asarray(poly, float)
        out = np.zeros(self.X.shape, bool)
        i0 = max(int((p[:, 0].min() - self.x0) / RES) - 1, 0)
        i1 = min(int((p[:, 0].max() - self.x0) / RES) + 2, self.nx)
        j0 = max(int((p[:, 1].min() - self.z0) / RES) - 1, 0)
        j1 = min(int((p[:, 1].max() - self.z0) / RES) + 2, self.nz)
        if i0 >= i1 or j0 >= j1:
            return out
        X, Z = self.X[j0:j1, i0:i1], self.Z[j0:j1, i0:i1]
        r = np.zeros(X.shape, bool)
        for (ax, az), (bx, bz) in zip(p, np.roll(p, -1, axis=0)):
            if az == bz:
                continue
            r ^= ((az > Z) != (bz > Z)) & (X < (bx - ax) * (Z - az) / (bz - az) + ax)
        out[j0:j1, i0:i1] = r
        return out

    def cell(self, x, z):
        i = np.clip(((np.asarray(x) - self.x0) / RES).astype(int), 0, self.nx - 1)
        j = np.clip(((np.asarray(z) - self.z0) / RES).astype(int), 0, self.nz - 1)
        return j, i

    # Walking -----------------------------------------------------------------
    def _build_nav(self):
        ground_ok = (self.solid <= self.floor + STEP) & ~self.clip
        ground_ok &= ~((self.slab_b < self.floor + HERO) & (self.slab_t > self.floor + STEP))
        deck_ok = ~np.isnan(self.deck) & (self.slab_t <= np.nan_to_num(self.deck, nan=-FAR) + STEP)
        deck_ok &= self.solid <= np.nan_to_num(self.deck, nan=-FAR) + STEP
        self.ground_ok, self.deck_ok = ground_ok, deck_ok
        # Low cover stops walking, walls and cover both keep the capsule 0.3 m away.
        pad = int(round(RADIUS / RES))
        yy, xx = np.ogrid[-pad:pad + 1, -pad:pad + 1]
        disk = xx * xx + yy * yy <= pad * pad
        either = ground_ok | deck_ok
        g = ground_ok & ndimage.binary_erosion(either, disk)
        d = deck_ok & ndimage.binary_erosion(either, disk)
        k = int(round(NAV / RES))
        js, is_ = np.arange(k // 2, self.nz, k), np.arange(k // 2, self.nx, k)
        J, I = np.meshgrid(js, is_, indexing="ij")
        self.shape_nav = J.shape
        n = J.size
        h = np.concatenate([self.floor[J, I].ravel(), np.nan_to_num(self.deck[J, I], nan=-FAR).ravel()])
        ok = np.concatenate([g[J, I].ravel(), d[J, I].ravel()])
        self.nav_xz = np.concatenate([np.stack([self.X[J, I].ravel(), self.Z[J, I].ravel()], 1)] * 2)
        self.nav_y, self.nav_ok = h, ok
        idx = np.arange(n).reshape(J.shape)
        rows, cols, vals = [], [], []
        for dj, di in ((0, 1), (1, 0), (1, 1), (1, -1), (1, 2), (2, 1), (2, -1), (1, -2)):
            a = idx[:J.shape[0] - dj, max(0, -di):J.shape[1] - max(0, di)]
            b = idx[dj:, max(0, di):J.shape[1] - max(0, -di)]
            a, b = a.ravel(), b.ravel()
            dist = math.hypot(dj, di) * NAV
            for oa in (0, n):
                for ob in (0, n):
                    ia, ib = a + oa, b + ob
                    keep = ok[ia] & ok[ib] & (np.abs(h[ia] - h[ib]) <= max(STEP, 0.72 * dist))
                    ia, ib = ia[keep], ib[keep]
                    if dist > NAV * 1.5 and len(ia):  # long hops must not cut a corner
                        mid = (self.nav_xz[ia] + self.nav_xz[ib]) / 2
                        mj, mi = self.cell(mid[:, 0], mid[:, 1])
                        clear = (g | d)[mj, mi]
                        ia, ib = ia[clear], ib[clear]
                    rows.append(ia)
                    cols.append(ib)
                    vals.append(np.hypot(dist, h[ia] - h[ib]))
        rows, cols, vals = map(np.concatenate, (rows, cols, vals))
        self.graph = coo_matrix((vals, (rows, cols)), shape=(2 * n, 2 * n)).tocsr()

    def height(self, p):
        """Floor height at a point. Pass a third value to pick the nearest level."""
        j, i = self.cell(p[0], p[1])
        ground, deck = float(self.floor[j, i]), float(self.deck[j, i])
        if len(p) > 2 and not math.isnan(deck) and abs(deck - p[2]) < abs(ground - p[2]):
            return deck
        return ground

    def nodes(self, pts, reach=1.2):
        """Nearest standing point for each (x, z, y) row, or -1 when none is in reach."""
        if not hasattr(self, "_tree"):
            self._ok_index = np.flatnonzero(self.nav_ok)
            self._tree = cKDTree(np.column_stack([self.nav_xz[self._ok_index], 2 * self.nav_y[self._ok_index]]))
        d, k = self._tree.query(np.atleast_2d(np.asarray(pts, float)) * (1, 1, 2))
        return np.where(d <= reach, self._ok_index[np.minimum(k, len(self._ok_index) - 1)], -1)

    def node(self, p, reach=1.2):
        k = int(self.nodes([[p[0], p[1], p[2] if len(p) > 2 else self.height(p)]], reach)[0])
        return None if k < 0 else k

    def distances(self, points, blocked=None):
        nodes = [k for k in (self.node(p) for p in points) if k is not None]
        if not nodes:
            return np.full(self.graph.shape[0], np.inf)
        graph = self.graph
        if blocked is not None:
            keep = (~blocked).astype(float)
            graph = graph.multiply(keep[:, None]).multiply(keep[None, :]).tocsr()
            graph.eliminate_zeros()
        return dijkstra(graph, directed=False, indices=nodes, min_only=True)

    def path_length(self, a, b, blocked=None):
        k = self.node(b)
        return float("inf") if k is None else float(self.distances([a], blocked)[k])

    def path(self, a, b, blocked=None):
        s, t = self.node(a), self.node(b)
        if s is None or t is None:
            return []
        graph = self.graph
        if blocked is not None:
            keep = (~blocked).astype(float)
            graph = graph.multiply(keep[:, None]).multiply(keep[None, :]).tocsr()
            graph.eliminate_zeros()
        _, pred = dijkstra(graph, directed=False, indices=s, return_predecessors=True)
        out = [t]
        while out[-1] != s:
            if pred[out[-1]] < 0:
                return []
            out.append(int(pred[out[-1]]))
        return [(*self.nav_xz[k], self.nav_y[k]) for k in reversed(out)]

    def reachable(self):
        sp = self.spec["spawns"]
        return np.isfinite(self.distances(sp["attackers"] + sp["defenders"]))

    def leaks(self):
        """Reachable points on the edge of the map box: a hole in the outer wall."""
        r = self.reachable()
        xz = self.nav_xz[r]
        edge = ((xz[:, 0] < self.x0 + 0.6) | (xz[:, 0] > self.x1 - 0.6)
                | (xz[:, 1] < self.z0 + 0.6) | (xz[:, 1] > self.z1 - 0.6))
        return [tuple(np.round(p, 1)) for p in xz[edge]]

    # Looking -----------------------------------------------------------------
    def rays(self, a, b, ya, yb, step=0.2):
        """True where b is visible from a. a and b are (n, 2), ya and yb eye heights."""
        a, b = np.atleast_2d(a).astype(float), np.atleast_2d(b).astype(float)
        ya, yb = np.broadcast_to(ya, len(a)).astype(float), np.broadcast_to(yb, len(a)).astype(float)
        dist = np.hypot(*(b - a).T)
        clear = np.ones(len(a), bool)
        for s in np.arange(step, dist.max() if len(dist) else 0, step):
            k = np.flatnonzero(clear & (dist > s))
            if not len(k):
                break
            t = s / dist[k]
            j, i = self.cell(a[k, 0] + (b[k, 0] - a[k, 0]) * t, a[k, 1] + (b[k, 1] - a[k, 1]) * t)
            y = ya[k] + (yb[k] - ya[k]) * t
            hit = (y < self.floor[j, i]) | (y < self.solid[j, i])
            hit |= (y > self.slab_b[j, i]) & (y < self.slab_t[j, i])
            clear[k[hit]] = False
        return clear

    def sees(self, a, b, eye_a=EYE, eye_b=EYE):
        return bool(self.rays([a[:2]], [b[:2]], self.height(a) + eye_a, self.height(b) + eye_b)[0])

    def clear_width(self, p, direction, reach=12.0, height=0.5):
        """Width across a lane at p, square to its direction, between anything knee high or taller."""
        n = math.hypot(*direction)
        nx, nz = direction[1] / n, -direction[0] / n
        y = self.height(p) + height
        total = 0.0
        for sign in (1, -1):
            for s in np.arange(0, reach, RES / 2):
                j, i = self.cell(p[0] + sign * nx * s, p[1] + sign * nz * s)
                if y < self.solid[j, i] or y < self.floor[j, i] or self.clip[j, i] \
                        or self.slab_b[j, i] < y < self.slab_t[j, i]:
                    break
            total += s
        return total

    def sample_nodes(self, spacing=1.0):
        """Reachable standing points about one spacing apart: (n, 2) positions and floor heights."""
        r = np.flatnonzero(self.reachable())
        n = self.nav_ok.size // 2
        key = np.round(self.nav_xz[r] / spacing).astype(int)
        key = np.column_stack([key, r >= n])
        d = np.hypot(*(self.nav_xz[r] - key[:, :2] * spacing).T)
        order = np.lexsort((d, key[:, 2], key[:, 1], key[:, 0]))
        _, first = np.unique(key[order], axis=0, return_index=True)
        pick = r[order[first]]
        return self.nav_xz[pick], self.nav_y[pick]

    def visibility(self, xz, y, eye=EYE, limit=80.0, chunk=150000):
        """Square table of who can see whom, standing."""
        n = len(xz)
        ia, ib = np.triu_indices(n, 1)
        near = np.hypot(*(xz[ia] - xz[ib]).T) <= limit
        ia, ib = ia[near], ib[near]
        table = np.eye(n, dtype=bool)
        def part(s):
            a, b = ia[s:s + chunk], ib[s:s + chunk]
            return a, b, self.rays(xz[a], xz[b], y[a] + eye, y[b] + eye, step=0.25)
        # Two cores stay free for the rest of the computer.
        with ThreadPoolExecutor(max(1, min(6, (os.cpu_count() or 4) - 2))) as pool:
            for a, b, v in pool.map(part, range(0, len(ia), chunk)):
                table[a[v], b[v]] = table[b[v], a[v]] = True
        return table


def in_poly(xz, poly):
    xz = np.atleast_2d(xz)
    r = np.zeros(len(xz), bool)
    p = np.asarray(poly, float)
    for (ax, az), (bx, bz) in zip(p, np.roll(p, -1, axis=0)):
        if az != bz:
            r ^= ((az > xz[:, 1]) != (bz > xz[:, 1])) & (xz[:, 0] < (bx - ax) * (xz[:, 1] - az) / (bz - az) + ax)
    return r

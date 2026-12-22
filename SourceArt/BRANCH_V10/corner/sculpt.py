"""Curved bodies. A form is a row of cross-sections, joined and rounded, then shaded as one surface.

Stacked boxes read as toys. Pressed steel, canvas and turned wood are one skin that bends, so they are built as one skin here.
"""
import math

import bmesh
import bpy
from mathutils import Vector

from kit import G
import kit as K


def oval(w, h, power=3.2, n=20, cy=0.0, foot=None):
    """A rounded box outline (across, up). A higher power is squarer. foot flattens the lower half."""
    out = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        p = foot if foot and s < 0 else power
        out.append((w * math.copysign(abs(c) ** (2 / p), c), cy + h * math.copysign(abs(s) ** (2 / p), s)))
    return out


def skin(m, rings, closed=True, caps=(True, True), smooth=0, crease=()):
    """Join rings of world points into one surface. smooth subdivides it; crease keeps the listed rings sharp."""
    n = len(rings[0])
    v = [tuple(p) for r in rings for p in r]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n if closed else n - 1)]
    if closed and caps[0]:
        f.append(tuple(range(n))[::-1])
    if closed and caps[1]:
        f.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    sharp = {(k * n + i, k * n + (i + 1) % n) for k in crease for i in range(n)}
    surface(m, v, f, smooth, sharp)


def surface(m, v, f, smooth=0, sharp=()):
    if smooth:
        me = bpy.data.meshes.new("cage")
        me.from_pydata(v, [], f)
        bm = bmesh.new()
        bm.from_mesh(me)
        layer = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
        want = {tuple(sorted(e)) for e in sharp}
        for e in bm.edges:
            if tuple(sorted((e.verts[0].index, e.verts[1].index))) in want:
                e[layer] = 1.0
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("cage", me)
        bpy.context.scene.collection.objects.link(ob)
        mod = ob.modifiers.new("s", "SUBSURF")
        mod.levels = mod.render_levels = smooth
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        v, f = [tuple(p.co) for p in ev.vertices], [tuple(q.vertices) for q in ev.polygons]
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    c = Vector([sum(p[i] for p in v) / len(v) for i in range(3)])
    vol = 0.0
    for q in f:
        a = Vector(v[q[0]]) - c
        for i in range(1, len(q) - 1):
            vol += a.dot((Vector(v[q[i]]) - c).cross(Vector(v[q[i + 1]]) - c))
    K.stone()
    K.put(m, v, f if vol >= 0 else [q[::-1] for q in f])


def sweep(m, path, section, up=(0, 0, 1), caps=True, scale=None):
    """Carry an outline (side, up) along a path of points, for rolled edges, pipes and mouldings."""
    path = [Vector(p) for p in path]
    up = Vector(up)
    rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        s = t.cross(up)
        s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0))
        u = s.cross(t)
        k = scale(i / (len(path) - 1)) if scale else 1.0
        rings.append([p + s * a * k + u * b * k for a, b in section])
    skin(m, rings, caps=(caps, caps))


def pipe(m, path, r, n=8):
    sweep(m, path, [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)])


def curve(points, steps=6):
    """A smooth line through points of any dimension (Catmull-Rom)."""
    p = [points[0]] + list(points) + [points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * q + (r - o) * t + (2 * o - 5 * q + 4 * r - s) * t * t + (3 * q - o - 3 * r + s) * t ** 3) for o, q, r, s in zip(a, b, c, d)))
    return out + [tuple(points[-1])]


def round_poly(p, r, n=5):
    """Round every corner of a counter-clockwise outline."""
    out = []
    for i in range(len(p)):
        a, b, c = Vector(p[i - 1]), Vector(p[i]), Vector(p[(i + 1) % len(p)])
        u, w = (a - b).normalized(), (c - b).normalized()
        q = min(r, (a - b).length * 0.45, (c - b).length * 0.45)
        s, e = b + u * q, b + w * q
        for k in range(n + 1):
            t = k / n
            out.append(tuple(s.lerp(b, t).lerp(b.lerp(e, t), t)))
    return out


def canopy(p, y, rise, out, inset, mats, ribs=5, drop=0.17, sag=0.10):
    """A cloth roof on four hips. It sags between its ribs, and the valance is cut in scallops."""
    q = G.ccw(p)
    low, high = G.offset(q, [out] * 4), G.offset(q, [-inset] * 4)
    for i in range(4):
        a, b, c, d = low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]
        n = max(ribs, round(math.dist(a, b) / 0.42))
        for k in range(n):
            K.stone()
            m = mats[k % len(mats)]
            grid = []
            for r in range(6):
                t = r / 5
                row = []
                for s in range(5):
                    u = (k + s / 4) / n
                    x0, z0 = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
                    x1, z1 = d[0] + (c[0] - d[0]) * u, d[1] + (c[1] - d[1]) * u
                    dip = sag * math.sin(math.pi * t) + 0.035 * math.sin(math.pi * s / 4) * math.sin(math.pi * min(t + 0.25, 1))
                    row.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, y + rise * (t ** 0.82) - dip))
                grid.append(row)
            v = [x for row in grid for x in row]
            f = [(r * 5 + s, r * 5 + s + 1, (r + 1) * 5 + s + 1, (r + 1) * 5 + s) for r in range(5) for s in range(4)]
            K.put(m, v, f)
            K.stone()
            K.put(m, [(x, z, h - 0.012) for x, z, h in v], [g[::-1] for g in f])
            w = K.Wall(a, b)
            u0, u1 = w.len * k / n, w.len * (k + 1) / n
            line = [(u1, y + 0.005), (u0, y + 0.005), (u0, y - drop * 0.55)] + [(u0 + (u1 - u0) * j / 6, y - drop * 0.55 - drop * 0.45 * math.sin(math.pi * j / 6)) for j in range(1, 6)] + [(u1, y - drop * 0.55)]
            w.slab(m, line, -0.008, 0.004, 0, back=True)


def post(m, x, z, y0, y1, r=0.05):
    """A turned post: foot, ring, swelling shaft, ring, square head."""
    h = y1 - y0
    K.turned(m, (x, z), [(r * 1.35, y0), (r * 1.35, y0 + h * 0.05), (r * 0.8, y0 + h * 0.08), (r * 1.1, y0 + h * 0.11), (r * 0.72, y0 + h * 0.15), (r * 1.0, y0 + h * 0.36), (r * 0.94, y0 + h * 0.6), (r * 0.66, y0 + h * 0.86), (r * 1.05, y0 + h * 0.89), (r * 0.75, y0 + h * 0.92), (r * 1.25, y0 + h * 0.95), (r * 1.25, y1)], 12)

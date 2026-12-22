"""Part surfaces that lie in the same place, so they never flicker through each other or bake dark.

The smaller part of each pair is the trim, the board or the sign, so its face moves out by a few millimetres. The choice is made for
whole parts, never for single triangles: else a wall and its trim could both move and still meet. Runs in the export only;
the collision shape is another file and never changes.
"""
import random
import time

LIFT = 0.006       # metres: clear at every distance a phone's depth buffer can tell apart
NEAR = 0.0025      # closer than this counts as the same place
SOFT = ("__foliage", "__aura", "__abyss", "__rift", "__cable")


def order(area_a, area_b, a, b):
    """The one that moves: the smaller, and for twins the later one."""
    return (a, b) if (area_a, -a) < (area_b, -b) else (b, a)


def parts(count, faces):
    """A part number for every face: faces that share corners belong to one part."""
    up = list(range(count))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for f in faces:
        a = root(f[0])
        for i in f[1:]:
            up[root(i)] = a
    return [root(f[0]) for f in faces]


def add_push(pushes, normal, size=LIFT):
    """Collect the moves of one corner. Two faces that look the same way move it once, not twice."""
    if not any(sum(p * n for p, n in zip(push, normal)) > 0.7 * size for push in pushes):
        pushes.append(tuple(size * n for n in normal))


def cells(low, high, size=3.0):
    """Every cell of a coarse grid that a box touches."""
    spans = [range(int(l // size), int(h // size) + 1) for l, h in zip(low, high)]
    return [(x, y, z) for x in spans[0] for y in spans[1] for z in spans[2]]


def twins(planes, boxes, step=NEAR * 2):
    """Indices of faces that share a plane with another face close by. planes: (nx, ny, nz, offset), boxes: (low, high)."""
    seen = {}
    for i, ((x, y, z, d), (low, high)) in enumerate(zip(planes, boxes)):
        way = (round(x * 20), round(y * 20), round(z * 20))
        for cell in cells(low, high):
            seen.setdefault((way, cell), []).append((d, i))
    out = set()
    for group in seen.values():
        group.sort()
        for (d0, i), (d1, j) in zip(group, group[1:]):
            if d1 - d0 < step:
                out |= {i, j}
    return out


def points(corners, rng, spacing=0.3, most=40):
    """Test spots on a convex face: just inside each corner, the middle, and more on a large one."""
    from mathutils import Vector
    middle = sum(corners, Vector()) / len(corners)
    yield middle
    reach = max((c - middle).length for c in corners)
    for c in corners if reach > 0.1 else corners[::2]:
        yield c.lerp(middle, 0.12)
    for _ in range(min(most, int((reach / spacing) ** 2))):
        i = rng.randrange(len(corners))
        a, b = corners[i], corners[(i + 1) % len(corners)]
        yield middle.lerp(a.lerp(b, rng.random()), rng.random() ** 0.5 * 0.96)


def once(objects, only=None):
    """Moves faces once and tells which. only: the faces that moved before, the sole ones that can meet a new neighbour."""
    from mathutils.bvhtree import BVHTree
    rng = random.Random(6)
    verts, polys, home = [], [], []
    for o in objects:
        base = len(verts)
        verts += [o.matrix_world @ v.co for v in o.data.vertices]
        for p in o.data.polygons:
            polys.append([base + i for i in p.vertices])
            home.append((o, p))
    normals = [(o.matrix_world.to_3x3() @ p.normal).normalized() for o, p in home]
    areas = [p.area for _, p in home]
    part = parts(len(verts), polys)
    whole = {}
    for c, a in zip(part, areas):
        whole[c] = whole.get(c, 0) + a
    planes = [(*n, n.dot(verts[q[0]])) for n, q in zip(normals, polys)]
    boxes = [([min(verts[i][c] for i in q) for c in range(3)], [max(verts[i][c] for i in q) for c in range(3)]) for q in polys]
    tree = BVHTree.FromPolygons(verts, polys)
    move = set()
    for k in twins(planes, boxes) if only is None else only:
        if areas[k] < 2e-4:
            continue
        n = normals[k]
        for p in points([verts[i] for i in polys[k]], rng):
            start, left = p + n * NEAR, 2 * NEAR
            while left > 0:
                hit, hn, i, d = tree.ray_cast(start, -n, left)
                if hit is None:
                    break
                if part[i] != part[k] and normals[i].dot(n) > 0.995:
                    a, b = order(whole[part[k]], whole[part[i]], part[k], part[i])
                    move.add(k if a == part[k] else i)
                start, left = hit - n * 1e-5, left - d - 1e-5
    flat = {}   # the rest of the same flat side goes along, so it stays flat
    for k in range(len(polys)):
        flat.setdefault((part[k], *(round(c * 50) for c in normals[k]), round(planes[k][3] * 500)), []).append(k)
    move = {i for k in move for i in flat[(part[k], *(round(c * 50) for c in normals[k]), round(planes[k][3] * 500))]}
    pushes = {}
    for k in move:
        o, p = home[k]
        for i in p.vertices:
            add_push(pushes.setdefault((o.name, i), []), normals[k])
    by = {o.name: o for o in objects}
    for (name, i), push in pushes.items():
        o = by[name]
        turn = o.matrix_world.to_3x3().inverted()
        for q in push:
            o.data.vertices[i].co += turn @ type(o.data.vertices[i].co)(q)
    for name in {name for name, _ in pushes}:
        by[name].data.update()
    return move


def lift(objects, rounds=6):
    t = time.time()
    objects = [o for o in objects if not any(s in o.name for s in SOFT)]
    moved, last = [], None
    while len(moved) < rounds and last != set():
        last = once(objects, last)
        moved.append(len(last))
    print("LIFT faces moved out per round", moved, round(time.time() - t), "s")

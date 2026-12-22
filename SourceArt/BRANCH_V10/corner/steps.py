"""Steps without buried faces. A buried face bakes black, and that black spreads over the part of the riser that players see."""
import math

NOSE, LIP = 0.05, 0.05  # metres of stone on the front edge, along the tread and down the riser


def flight(a, b, y0, y1, width):
    """Faces of one flight as (kind, four corners, direction it faces). Kind is tread, nose or side. Corners are x, z, height."""
    if y1 < y0:  # a flight down is the same shape seen from its other end
        a, b, y0, y1 = b, a, y1, y0
    n, run = max(3, round((y1 - y0) / 0.17)), math.dist(a, b)
    u = ((b[0] - a[0]) / run, (b[1] - a[1]) / run)
    w = (u[1], -u[0])
    h = width / 2
    at = lambda s, d, y: (a[0] + u[0] * s + w[0] * d, a[1] + u[1] * s + w[1] * d, y)
    front, out = (-u[0], -u[1], 0), []
    for i in range(n):
        s0, s1 = run * i / n, run * (i + 1) / n
        low, top = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
        out.append(("tread", [at(s0, -h, low), at(s0, h, low), at(s0, h, top - LIP), at(s0, -h, top - LIP)], front))
        out.append(("nose", [at(s0, -h, top - LIP), at(s0, h, top - LIP), at(s0, h, top), at(s0, -h, top)], front))
        out.append(("nose", [at(s0, -h, top), at(s0, h, top), at(s0 + NOSE, h, top), at(s0 + NOSE, -h, top)], (0, 0, 1)))
        out.append(("tread", [at(s0 + NOSE, -h, top), at(s0 + NOSE, h, top), at(s1, h, top), at(s1, -h, top)], (0, 0, 1)))
        for side in (-1, 1):
            d = side * (h - 0.01)
            out.append(("side", [at(s0, d, y0), at(s1, d, y0), at(s1, d, top), at(s0, d, top)], (w[0] * side, w[1] * side, 0)))
    out.append(("side", [at(run, -h, y0), at(run, h, y0), at(run, h, y1), at(run, -h, y1)], (u[0], u[1], 0)))
    return [(kind, turned(p, d), d) for kind, p, d in out]


def turned(p, d):
    """The corners in the order that makes the face look along d."""
    e, f = [p[1][k] - p[0][k] for k in range(3)], [p[2][k] - p[0][k] for k in range(3)]
    n = (e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0])
    return p if sum(x * y for x, y in zip(n, d)) > 0 else p[::-1]

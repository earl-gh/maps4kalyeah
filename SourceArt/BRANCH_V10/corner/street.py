"""The street itself: tram and track, trodden earth, trees, posts with their cables, lamps, and the props that people trade from.

Every part answers one question: what holds it up, and where does it lead? A rail ends at a buffer, a cable at an insulator,
a pot on a shelf. Solid shapes stay inside the approved covers of the layout spec.
"""
import math
import random

import kit as K
import sculpt as C
import signs as N
import smart
from mathutils import Vector
from kit import G, Wall, piece

TAU = 2 * math.pi


class Spot:
    """Local axes on a turned prop: x across, l along, y up."""

    def __init__(self, c):
        a = math.radians(c.get("yaw", 0))
        self.c, self.s, self.o = math.cos(a), math.sin(a), c["center"]

    def at(self, x, l):
        return (self.o[0] + x * self.c + l * self.s, self.o[1] - x * self.s + l * self.c)

    def p(self, x, l, y):
        return (*self.at(x, l), y)

    def way(self, x, l):
        return (x * self.c + l * self.s, -x * self.s + l * self.c)

    def wall(self, x0, l0, x1, l1, out):
        return Wall(self.at(x0, l0), self.at(x1, l1), outward=self.way(*out))

    def box(self, m, x0, x1, l0, l1, y0, y1, c=0.012):
        K.prism(m, [self.at(x0, l0), self.at(x1, l0), self.at(x1, l1), self.at(x0, l1)], y0, y1, c)


def sheet(m, line, prof, both=False, fold=None):
    """A thin skin along a plan line. prof is (d outward, y). fold(k, r) adds depth, so cloth can hang in folds."""
    n = len(line)
    out = []
    for i in range(n):
        a, b = line[max(i - 1, 0)], line[min(i + 1, n - 1)]
        k = math.dist(a, b) or 1
        out.append(((b[1] - a[1]) / k, -(b[0] - a[0]) / k))
    v = []
    for r, (d, y) in enumerate(prof):
        for i in range(n):
            e = d + (fold(i, r) if fold else 0)
            v.append((line[i][0] + out[i][0] * e, line[i][1] + out[i][1] * e, y))
    f = [(r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i) for r in range(len(prof) - 1) for i in range(n - 1)]
    a, b, c = (Vector(v[i]) for i in f[0][:3])
    if (b - a).cross(c - b).dot(Vector((*out[0], 0))) < 0:
        f = [q[::-1] for q in f]
    K.stone()
    K.put(m, v, f)
    if both:
        K.stone()
        K.put(m, v, [q[::-1] for q in f])


# The horse tram ----------------------------------------------------------------
def tranvia(c):
    """A mule car of the Compania de los Tranvias de Filipinas, 1896: no wire above, a clerestory roof and two open platforms.

    It waits at the end of the line with louvres shut and storm canvas down, so nobody sees through it."""
    piece("tranvia")
    K.zone = ""
    s = Spot(c)
    a, b = -2.12, 1.52       # the closed saloon
    ends = (-3.12, 2.52)     # the bowed platforms
    mid = (a + b) / 2
    # Truck: two axles, leaf springs, side beams, brake shoes. Daylight under the car makes it a vehicle.
    for x in (-0.60, 0.60):
        s.box("iron", x - 0.045, x + 0.045, mid - 1.45, mid + 1.45, 0.40, 0.50)
    s.box("iron", -0.36, 0.36, mid - 0.55, mid + 0.55, 0.08, 0.60)
    for l in (mid - 0.92, mid + 0.92):
        K.tube("iron", s.p(-0.72, l, 0.36), s.p(0.72, l, 0.36), 0.05, 8)
        for sx in (-1, 1):
            w = s.wall(sx * 0.53, l - 0.5, sx * 0.53, l + 0.5, (sx, 0))
            spoked(w, 0.5, 0.36, 0.33, 0.0)
            w.block("iron", 0.36, 0.64, 0.28, 0.46, 0.16, 0.26, 0.02)
            C.pipe("iron", [w.p(0.5 + 0.42 * t, 0.50 - 0.09 * (1 - t * t), 0.21) for t in (-1, -0.6, -0.2, 0.2, 0.6, 1)], 0.022, 6)
            C.pipe("iron", [w.p(0.5 + 0.30 * t, 0.475 - 0.08 * (1 - t * t), 0.21) for t in (-1, -0.4, 0.4, 1)], 0.02, 6)
            w.block("joinery", 0.88, 0.96, 0.18, 0.46, 0.0, 0.09, 0.015)
    # Sills and floor
    s.box("hardwood", -0.90, 0.90, a, b, 0.52, 0.62)
    for sx in (-1, 1):
        w = s.wall(sx * 1.0, a, sx * 1.0, b, (sx, 0))
        L = w.len
        # The lower side curves in towards the wheels, the way coach builders shaped it.
        w.run("tram", 0, L, [(-0.4, 0.58), (-0.10, 0.58), (-0.065, 0.70), (-0.02, 0.86), (0.012, 1.02), (0.02, 1.14), (0.02, 1.30), (-0.4, 1.30)])
        n = 5
        for k in range(n):
            u0, u1 = L * k / n + 0.07, L * (k + 1) / n - 0.07
            prof = lambda e: [(-0.02 + e, 0.90), (0.012 + e, 1.02), (0.02 + e, 1.14), (0.02 + e, 1.24)]
            w.run("tram_red", u0, u1, prof(0.008) + [(0.0, 1.24), (-0.05, 0.90)])
            for x in (u0, u1):
                C.pipe("gilt", [w.p(x, y, d) for d, y in prof(0.012)], 0.007, 5)
            for d, y in (prof(0.012)[0], prof(0.012)[-1]):
                w.bar("gilt", (u0, y, d), (u1, y, d), 0.007, 5)
        w.run("hardwood", -0.02, L + 0.02, [(-0.2, 1.29), (0.05, 1.29), (0.065, 1.315), (0.05, 1.345), (-0.2, 1.36)])
        w.run("hardwood", -0.01, L + 0.01, [(-0.2, 0.555), (-0.05, 0.555), (-0.045, 0.60), (-0.2, 0.60)])
        holes = []
        for k in range(n):
            u0, u1 = L * k / n + 0.075, L * (k + 1) / n - 0.075
            holes.append(K.arch_line(u0, u1, 1.40, 2.20, rise=0.13, steps=8))
        w.panel("tram", [(0, 1.35), (L, 1.35), (L, 2.36), (0, 2.36)], holes, 0.0)
        for line in holes:
            w.reveal("hardwood", line, 0.0, -0.075)
            u0, u1 = line[0][0], line[1][0]
            w.panel("hardwood", line, [], -0.075)
            for x0, x1, y0, y1 in ((u0, u0 + 0.045, 1.40, 2.10), (u1 - 0.045, u1, 1.40, 2.10), (u0, u1, 1.40, 1.45)):
                w.block("shutter", x0, x1, y0, y1, -0.075, -0.03, 0.008)
            for q in range(9):
                y = 1.46 + 0.073 * q
                K.stone()
                K.face("shutter", [w.p(u0 + 0.045, y, -0.034), w.p(u1 - 0.045, y, -0.034), w.p(u1 - 0.045, y + 0.062, -0.066), w.p(u0 + 0.045, y + 0.062, -0.066)], w.dir(0, 0.4, 1))
            C.pipe("gilt", [w.p(x, y, 0.004) for x, y in line[2:]], 0.008, 5)
        for k in range(n + 1):
            u = min(max(L * k / n, 0.05), L - 0.05)
            w.block("hardwood", u - 0.035, u + 0.035, 1.35, 2.30, 0.0, 0.022, 0.008)
        w.run("tram_red", 0, L, [(-0.05, 2.30), (0.035, 2.30), (0.035, 2.44), (-0.05, 2.44)])
        w.bar("bronze", (0.2, 2.265, 0.03), (L - 0.2, 2.265, 0.03), 0.009, 5)
        K.piece("signs")
        N.art(w, [(0.28, 0.655), (L - 0.28, 0.655), (L - 0.28, 0.845), (0.28, 0.845)], N.ONES["tram"], 0.28, L - 0.28, 0.655, 0.845, -0.012)
        K.piece("tranvia")
    # Bulkheads with a shut sliding door
    for l, out in ((a, -1), (b, 1)):
        w = s.wall(-1.0, l, 1.0, l, (0, out))
        w.panel("tram", [(0.06, 0.6), (1.94, 0.6), (1.98, 1.2), (1.98, 2.5), (0.02, 2.5), (0.02, 1.2)], [], 0)
        w.block("joinery", 0.68, 1.32, 0.64, 2.24, 0.0, 0.035, 0.012)
    s.box("tram_red", -0.93, 0.93, a + 0.1, b - 0.1, 0.62, 2.40)   # keeps the saloon dark and solid
    for l0, l1 in ((a, ends[0]), (b, ends[1])):
        g = 1 if l1 > l0 else -1
        s.box("hardwood", -0.86, 0.86, min(l0, l1 - g * 0.36), max(l0, l1 - g * 0.36), 0.50, 0.58)
        half = [(0.98 * math.cos(t), l1 - g * 0.40 + g * 0.40 * math.sin(t)) for t in [math.pi * k / 14 for k in range(15)]]
        line = [s.at(*q) for q in (half if g > 0 else half[::-1])]
        if G.ccw(line + [s.at(0, l0)])[0] != line[0]:
            line = line[::-1]
        sheet("tram", line, [(-0.10, 0.52), (-0.05, 0.60), (0.0, 0.86), (0.015, 1.10), (0.0, 1.30)], both=True)
        sheet("tram_red", line[3:12], [(-0.012, 0.80), (0.006, 0.86), (0.024, 1.08), (0.018, 1.20), (-0.01, 1.21)])
        fr = lambda d, y: [(q[0], q[1], y) for q in G_shift(line[3:12], d)]
        for d, y in ((-0.006, 0.80), (0.022, 1.21)):
            C.pipe("gilt", fr(d, y), 0.008, 5)
        C.sweep("hardwood", [(*q, 1.31) for q in line], [(-0.04, -0.02), (0.04, -0.02), (0.045, 0.012), (0.0, 0.035), (-0.045, 0.012)])
        C.sweep("hardwood", [(*q, 0.52) for q in line], [(-0.04, -0.05), (0.03, -0.05), (0.03, 0.05), (-0.04, 0.05)])
        # Storm canvas, laced to the rail and rolled at the foot
        cloth = [s.at(q[0] * 0.975, q[1] - g * 0.02) for q in (half if g > 0 else half[::-1])]
        cloth = cloth if math.dist(cloth[0], line[0]) < 0.3 else cloth[::-1]
        side = [s.at(math.copysign(0.955, x), l0 + g * e) for x, e in ()]
        fine = C.curve(cloth, 4)
        sheet("curtain", fine, [(0, 1.33), (0, 1.60), (0, 2.0), (0, 2.42)], fold=lambda i, r: 0.018 * math.sin(i * 1.05) * (1.0, 1.0, 0.7, 0.25)[r])
        C.sweep("curtain", [(*q, 1.375) for q in fine], [(0.035 * math.cos(TAU * k / 7), 0.035 * math.sin(TAU * k / 7)) for k in range(7)])
        for sx in (-1, 1):  # the entrance side: canvas, a grab rail and two iron steps
            w = s.wall(sx * 0.955, l0, sx * 0.955, l1 - g * 0.40, (sx, 0))
            m = 13
            row = [w.at(w.len * k / m, 0) for k in range(m + 1)]
            row = row if (row[1][1] - row[0][1]) * w.n[0] - (row[1][0] - row[0][0]) * w.n[1] > 0 else row[::-1]
            sheet("curtain", row, [(0, 0.60), (0, 1.2), (0, 2.42)], both=True, fold=lambda i, r: 0.02 * math.sin(i * 1.5) * (1, 0.8, 0.2)[r])
            for u in (0.05, w.len - 0.03):
                C.pipe("bronze", [w.p(u, 0.62, 0.03), w.p(u, 0.72, 0.06), w.p(u, 1.75, 0.06), w.p(u, 1.86, 0.03)], 0.015, 7)
            w.block("joinery", 0.05, w.len - 0.04, 0.25, 0.285, -0.18, 0.06, 0.008, back=True)
            for u in (0.09, w.len - 0.09):
                C.pipe("iron", [w.p(u, 0.56, -0.12), w.p(u, 0.27, -0.10), w.p(u, 0.25, 0.04)], 0.012, 5)
        for x in (-0.80, 0.80):
            C.post("hardwood", *s.at(x, l1 - g * 0.17), 1.32, 2.44, 0.03)
        # Brake staff, headlamp, coupling
        q = s.p(0.42, l1 - g * 0.10, 0)
        K.tube("bronze", (q[0], q[1], 1.30), (q[0], q[1], 1.46), 0.018, 8)
        lampc = s.at(0, l1 - g * 0.02)
        K.turned("bronze", lampc, [(0.05, 1.34), (0.085, 1.37), (0.085, 1.40), (0.07, 1.41), (0.07, 1.57), (0.10, 1.585), (0.05, 1.65), (0.05, 1.69), (0.0, 1.70)], 14)
        w = s.wall(-0.3, l1, 0.3, l1, (0, g))
        K.turned_out(w, "capiz", 0.3, 1.49, 0.04, 0.055, 0.015, 14)
        w.block("iron", 0.23, 0.37, 0.40, 0.50, -0.4, 0.03, 0.02, back=True)
    # Roof: painted canvas over boards. The ends droop and round off like a coach.
    def shell(m, stations, rise, dip, n=12):
        rings = []
        for l, w, y, r in stations:
            rings.append([s.p(w * math.cos(math.pi * k / n), l, y + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
                         + [s.p(-w * 0.96, l, y - dip), s.p(w * 0.96, l, y - dip)])
        C.skin(m, rings)
    e0, e1 = ends[0] - 0.05, ends[1] + 0.05
    shell("teal", [(e0, 0.62, 2.43, 0.05), (e0 + 0.06, 0.82, 2.445, 0.09), (e0 + 0.24, 1.02, 2.46, 0.14), (a, 1.13, 2.47, 0.19), (mid, 1.14, 2.475, 0.20),
                   (b, 1.13, 2.47, 0.19), (e1 - 0.24, 1.02, 2.46, 0.14), (e1 - 0.06, 0.82, 2.445, 0.09), (e1, 0.62, 2.43, 0.05)], 0.2, 0.035)
    for sx in (-1, 1):
        w = s.wall(sx * 0.52, a + 0.25, sx * 0.52, b - 0.25, (sx, 0))
        w.block("tram", 0, w.len, 2.60, 2.90, -0.3, 0.0, 0.01)
        for k in range(8):
            u0, u1 = w.len * k / 8 + 0.05, w.len * (k + 1) / 8 - 0.05
            w.block("capiz", u0, u1, 2.715, 2.855, 0.0, 0.012, 0.004)
            for x in (u0 - 0.018, u1):
                w.block("hardwood", x, x + 0.018, 2.70, 2.87, 0.0, 0.024, 0.004)
    shell("teal", [(a - 0.42, 0.20, 2.64, 0.02), (a - 0.20, 0.42, 2.77, 0.05), (a + 0.12, 0.58, 2.885, 0.10), (mid, 0.60, 2.90, 0.125),
                   (b - 0.12, 0.58, 2.885, 0.10), (b + 0.20, 0.42, 2.77, 0.05), (b + 0.42, 0.20, 2.64, 0.02)], 0.1, 0.03)
    # The swingletree rests on its hook: the mules have been led away.
    C.pipe("hardwood", [s.p(x, ends[0] - 0.045, 0.43 - 0.03 * abs(x)) for x in (-0.46, -0.2, 0, 0.2, 0.46)], 0.026, 8)
    buffer_stop(s, 2.64, 3.18)


def G_shift(line, d):
    return [(p[0] + n[0] * d, p[1] + n[1] * d) for p, n in zip(line, normals(line))]


def spoked(w, u, y, r, d):
    """An iron tram wheel: flanged tyre, eight spokes, hub."""
    n = 20
    ring = lambda q, e: [w.p(u + q * math.cos(TAU * k / n), y + q * math.sin(TAU * k / n), e) for k in range(n)]
    C.skin("iron", [ring(r - 0.05, d - 0.02), ring(r + 0.03, d - 0.02), ring(r + 0.03, d + 0.0), ring(r, d + 0.012), ring(r, d + 0.09), ring(r - 0.05, d + 0.09), ring(r - 0.05, d - 0.02)], caps=(False, False))
    for k in range(8):
        a = TAU * (k + 0.5) / 8
        w.bar("iron", (u + 0.04 * math.cos(a), y + 0.04 * math.sin(a), d + 0.045), (u + (r - 0.04) * math.cos(a), y + (r - 0.04) * math.sin(a), d + 0.04), 0.02, 5)
    K.turned_out(w, "iron", u, y, d + 0.02, 0.075, 0.12, 12)


def buffer_stop(s, l0, l1):
    """The end of the line: two squared posts, a sprung beam, rakers down to a granite block, and boards that close the gap."""
    s.box("adobe", -1.02, 1.02, l0 + 0.10, l1, 0.0, 0.26, 0.03)
    for x in (-0.62, 0.62):
        s.box("hardwood", x - 0.11, x + 0.11, l0 + 0.14, l0 + 0.36, 0.0, 1.86, 0.018)
        C.sweep("hardwood", [s.p(x, l0 + 0.30, 1.52), s.p(x, l1 - 0.07, 0.24)], [(-0.08, -0.07), (0.08, -0.07), (0.08, 0.07), (-0.08, 0.07)], up=(*s.way(0, 1), 0.3))
        for y in (0.62, 0.98):
            s.box("iron", x - 0.13, x + 0.13, l0 + 0.10, l0 + 0.38, y - 0.03, y + 0.03, 0.006)
    s.box("tram_red", -1.06, 1.06, l0 + 0.0, l0 + 0.15, 0.62, 0.96, 0.03)   # the beam that takes the blow, at the height of the coupling
    front = s.wall(-1.06, l0, 1.06, l0, (0, -1))
    back = s.wall(-1.06, l0 + 0.36, 1.06, l0 + 0.36, (0, 1))
    for x in (0.52, 1.60):
        K.turned_out(front, "iron", x, 0.79, 0.0, 0.10, 0.03, 14)
    rng = random.Random(5)
    for k, y in enumerate((1.06, 1.30, 1.54, 1.78, 2.0)):  # boards, nailed by hand and a little uneven
        j = rng.uniform(-0.012, 0.012)
        for w in ((front, back) if k else (back,)):
            d = -0.14 if w is front else 0.0
            w.slab("joinery", [(0.03 + abs(j), y + j), (2.09, y - j), (2.09 - abs(j), y + 0.20 - j), (0.03, y + 0.20 + j)], d, d + 0.035, 0.008, back=True)
            for x in (0.44, 1.68):
                K.turned_out(w, "iron", x, y + 0.1, d + 0.03, 0.016, 0.01, 6)
    p = s.at(0, l0 + 0.25)
    s.box("hardwood", -0.05, 0.05, l0 + 0.20, l0 + 0.30, 2.12, 2.3, 0.01)
    K.turned("iron", p, [(0.05, 2.28), (0.085, 2.30), (0.085, 2.33), (0.075, 2.34), (0.075, 2.50), (0.10, 2.52), (0.04, 2.58), (0.0, 2.60)], 12)
    for w, m in ((front, 0.02), (back, 0.02)):
        K.turned_out(w, "tram_red", 1.06, 2.42, -0.18 if w is front else -0.05, 0.055, 0.02, 12)


# Track and street ------------------------------------------------------------------
# The car leaves its cochera inside the bodega, swings into Calle Escolta and stops at the buffer.
LINE = C.curve([(-18.75, -25.45), (-18.95, -24.1), (-20.15, -22.0), (-22.5, -18.6), (-25.7, -13.6), (-28.45, -8.9), (-29.25, -5.8), (-28.95, -2.6), (-28.60, 0.40)], 8)
# Wheel ruts of carts and calesas, where drivers keep clear of the rails.
CARTS = [C.curve([(-9.0, -22.6), (-14.0, -22.4), (-18.0, -23.2), (-22.8, -21.6), (-27.6, -14.8), (-30.9, -8.4), (-31.6, -2.5), (-30.6, 2.6), (-28.6, 6.2)], 6),
         C.curve([(-10.8, -23.6), (-13.8, -17.0), (-13.6, -9.0), (-13.2, -1.0), (-14.0, 6.5)], 6)]
EARTH = ((-36, -10.2, -26, 8.2), (-10.2, -5, -7, -2), (-35.6, -14, 27, 32), (-35.6, -31, 25, 27))


def normals(p):
    out = []
    for i in range(len(p)):
        a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]
        k = math.dist(a, b)
        out.append(((b[1] - a[1]) / k, -(b[0] - a[0]) / k))
    return out


def walk(p, step):
    """Points at even distances along a line."""
    out, left = [p[0]], step
    for a, b in zip(p, p[1:]):
        k = math.dist(a, b)
        while left <= k:
            t = left / k
            a = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            out.append(a)
            k, left = math.dist(a, b), step
        left -= k
    return out


def rails():
    """Grooved rail on metre gauge, laid flush. Granite setts hold it, because hooves would dig earth out between the rails."""
    piece("tram_track")
    K.zone = ""
    p = walk(LINE, 0.36)
    n = normals(p)
    at = lambda i, o, y: (p[i][0] + n[i][0] * o, p[i][1] + n[i][1] * o, y)
    rng = random.Random(8)
    for sx in (-1, 1):
        for lo, hi, y, m in ((-0.052, -0.004, 0.024, "iron"), (-0.004, 0.026, 0.012, "groove"), (0.026, 0.044, 0.022, "iron")):
            K.stone()
            for i in range(len(p) - 1):
                a, b = sorted((sx * 0.535 - sx * lo, sx * 0.535 - sx * hi))
                K.face(m, [at(i, a, y), at(i + 1, a, y), at(i + 1, b, y), at(i, b, y)], (0, 0, 1))
    free = lambda v: not any(G.inside(v[:2], q) for _, q, base, _ in G.BLOCKS if base < 1)
    for i in range(len(p) - 1):
        cuts = [-0.47, -0.24 + rng.uniform(-0.03, 0.03), 0.0 + rng.uniform(-0.03, 0.03), 0.24 + rng.uniform(-0.03, 0.03), 0.47]
        cells = list(zip(cuts, cuts[1:])) + [(-0.60 - rng.uniform(0.24, 0.34), -0.60), (0.60, 0.60 + rng.uniform(0.24, 0.34))]
        for lo, hi in cells:
            g, h = 0.012, 0.018 + rng.uniform(-0.005, 0.003)
            j = rng.uniform(-0.02, 0.02) if i else 0.02
            q = [at(i, lo + g, 0), at(i, hi - g, 0), at(i + 1, hi - g, 0), at(i + 1, lo + g, 0)]
            if not all(free(v) for v in q):
                continue
            c = [sum(v[k] for v in q) / 4 for k in (0, 1)]
            top = [(v[0] + (c[0] - v[0]) * 0.17, v[1] + (c[1] - v[1]) * 0.13, h) for v in q]
            low = [(v[0], v[1], 0.002) for v in q]
            K.stone()
            K.put("granite", low + top, [f if G.area(q) > 0 else f[::-1] for f in [(4, 5, 6, 7)] + [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)]])


def near_line(p, line):
    best = 9e9
    for a, b in zip(line, line[1:]):
        L = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
        t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L))
        best = min(best, math.dist(p, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))))
    return best


def rut(p):
    """0 on open ground, 1 in the middle of a wheel rut."""
    d = min(abs(near_line(p, q) - 0.68) for q in CARTS)
    return math.exp(-(d / 0.24) ** 2)


def earth(free):
    """Packed earth from wall to wall. Carts press two ruts in it; feet and brooms keep the rest nearly level."""
    piece("street_1896")
    for x0, x1, z0, z1 in EARTH:
        nx, nz = round((x1 - x0) / 0.5), round((z1 - z0) / 0.5)
        K.zone = f"{x0}_{z0}"
        K.stone()
        pt = lambda i, j: (x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz)
        ok = {(i, j): free(pt(i, j)) for i in range(nx + 1) for j in range(nz + 1)}
        high = {}
        for i in range(nx + 1):
            for j in range(nz + 1):
                x, z = pt(i, j)
                high[i, j] = 0.012 + 0.004 * math.sin(x * 1.3 + z * 0.4) * math.sin(z * 1.1 - x * 0.3) - 0.009 * rut((x, z))
        v = [(*pt(i, j), max(high[i, j], 0.003)) for i in range(nx + 1) for j in range(nz + 1)]
        w = nz + 1
        f = []
        for i in range(nx):
            for j in range(nz):
                mid = pt(i + 0.5, j + 0.5)
                if -30.8 < mid[0] < -26.2 and mid[1] > 4.6 and z0 < 5:
                    continue
                if any((ok[i, j], ok[i + 1, j], ok[i, j + 1], ok[i + 1, j + 1], free(mid))):
                    f.append((i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1))
        used = sorted({k for q in f for k in q})
        back = {k: n for n, k in enumerate(used)}
        K.put("earth", [v[k] for k in used], [tuple(back[k] for k in q) for q in f])
    K.zone = "edge"
    rng = random.Random(17)
    inside = lambda v: any(x0 < v[0] < x1 and z0 < v[1] < z1 for x0, x1, z0, z1 in EARTH)
    for bid, poly, base, _ in G.BLOCKS:  # one row of granite kerb stones along the houses keeps rain off the wall foot
        if base > 0.1:
            continue
        q = G.ccw(poly)
        flags = G.exposed(q, bid)
        for i in range(len(q)):
            w = Wall(q[i], q[(i + 1) % len(q)])
            if not flags[i] or w.len < 1.2 or not inside(w.at(w.len / 2, 0.5)):
                continue
            u = 0.0
            while u < w.len - 0.05:
                e = min(u + rng.uniform(0.7, 1.15), w.len)
                m = (u + e) / 2
                gate = min(math.dist(w.at(m, 0.3), v) for v in LINE[:3]) < 1.15
                if free(w.at(m, 0.6)) and inside(w.at(m, 0.6)) and not gate:
                    h = 0.024 + rng.uniform(-0.004, 0.004)
                    d = 0.62 + rng.uniform(-0.04, 0.05)
                    w.run("granite", u + 0.008, e - 0.008, [(0, 0), (d, 0), (d - 0.02, h - 0.008), (d - 0.05, h), (0, h)])
                    if rng.random() < 0.30:  # weeds root in the joint, against the wall
                        tuft(w.at(e, 0.07), rng)
                u = e
    K.zone = ""


def tuft(c, rng):
    K.stone()
    for _ in range(rng.randint(4, 7)):
        a, r = rng.uniform(0, TAU), rng.uniform(0.03, 0.065)
        h = rng.uniform(0.07, 0.17)
        b = Vector((c[0], c[1], 0.0))
        tip = b + Vector((r * math.cos(a), r * math.sin(a), h))
        side = Vector((-math.sin(a), math.cos(a), 0)) * 0.012
        for g in (1, -1):
            K.face("leaf", [b - side, b + side, tip], Vector((math.cos(a), math.sin(a), 0.3)) * -g)


def ground_tint(p):
    """Dry crown, damp ruts, pale dust blown against the houses. Multipliers for the painted ground."""
    import numpy as np
    out = np.ones((len(p), 3))
    seen = {}
    for i, q in enumerate(p):
        k = (round(float(q[0]), 2), round(float(q[1]), 2))
        if k not in seen:
            r = rut(k)
            t = near_line(k, LINE)
            wash = 0.5 + 0.5 * math.sin(k[0] * 0.53 + 1.3 * math.sin(k[1] * 0.31)) * math.sin(k[1] * 0.47 + 0.6)
            hoof = math.exp(-(t / 1.3) ** 2)
            seen[k] = (1.06 - 0.34 * r - 0.09 * hoof + 0.07 * wash, 1.03 - 0.36 * r - 0.09 * hoof + 0.05 * wash, 1.0 - 0.36 * r - 0.07 * hoof + 0.01 * wash)
        out[i] = seen[k]
    return out


smart.TINTS.append(("V10_street_1896", "__earth", ground_tint))


# Trees ----------------------------------------------------------------------------
def prune(spots):
    """Linemen cut a street tree back from the posts, so no crown swallows one."""
    posts = [c["center"] for c in G.COVERS if c["kind"] == "pole"]
    out = []
    for px, pz, py, q in spots:
        for a, b in posts:
            d = math.hypot(px - a, pz - b)
            want = q * 1.25 + 0.35
            if d < want:
                q = max(q * 0.72, 0.6)
                want = q * 1.25 + 0.35
                k = max(want - d, 0) / max(d, 0.05)
                px, pz = px + (px - a) * k, pz + (pz - b) * k
        out.append((px, pz, py, q))
    return out


def masses():
    """Everything a branch may not enter: each building with its overhanging upper floor and its roof, the decks, and the train line."""
    if not _MASS:
        for bid, q, base, top in G.BLOCKS:
            _MASS.append((q, base - 0.3 if base > 1 else -1.0, top + 1.0, 0.75))
        _MASS.append((G.rect((-25.5, 46.2), (15.2, 13.4)), -1.0, 17.0, 0.3))   # the church and its tower
        for c in G.COVERS:
            if c["kind"] == "pole":
                _POSTS.append((G.rect(c["center"], (0.8, 0.8)), 2.4, c["top"] + 0.5, 0.45))
        for r in G.SPEC["platforms"]:
            _MASS.append((G.ccw(r["poly"]), -1.0, r["top"] + 0.9 if "top" in r else 4.8, 0.15))
        for r in G.SPEC["roofs"]:
            if r["id"] == "LRT_Viaduct":
                _MASS.append((G.ccw(r["poly"]), 5.8, 10.6, 0.25))
            else:
                _MASS.append((G.ccw(r["poly"]), r["y"] - 0.2, r.get("top", r["y"]) + 1.6, 0.6))
    return _MASS


_MASS = []
_POSTS = []   # only a growing tree has to keep clear of the posts


def into(p, gap=0.0):
    """How deep a point stands in a building, and the way out. None when it is free."""
    best = None
    for q, lo, hi, over in masses() + (_POSTS if _GROW else []):
        if not lo < p[2] < hi:
            continue
        want = over + gap
        near = min(((v[0] - p[0]) ** 2 + (v[1] - p[1]) ** 2) for v in _edge(q, p))
        d = math.sqrt(near)
        inside = G.inside((p[0], p[1]), q)
        if not inside and d >= want:
            continue
        e = min(_edge(q, p), key=lambda v: (v[0] - p[0]) ** 2 + (v[1] - p[1]) ** 2)
        out = Vector((e[0] - p[0], e[1] - p[1])) * (1 if inside else -1)
        out = out.normalized() if out.length > 1e-6 else Vector((1, 0))
        move = want + d if inside else want - d
        if best is None or move > best[0]:
            best = (move, out)
    return best


def _edge(q, p):
    """The nearest point on every side of an outline."""
    for a, b in zip(q, q[1:] + q[:1]):
        L = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 or 1e-9
        t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L))
        yield a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def outdoors(p, gap):
    """Move a branch end out of the buildings, the way a tree grows towards the light and a gardener cuts the rest."""
    p = Vector(p)
    for _ in range(6):
        hit = into(p, gap)
        if not hit:
            break
        p.x += hit[1].x * (hit[0] + 0.02)
        p.y += hit[1].y * (hit[0] + 0.02)
    return p


def limb(m, a, b, r0, r1, rng, bow=0.18, n=8, smooth=3):
    a, b = Vector(a), Vector(b)
    k = (b - a).length
    j = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.4)) * bow * k
    pts = C.curve([tuple(a), tuple(a.lerp(b, 0.36) + j), tuple(a.lerp(b, 0.72) + j * 0.7), tuple(b)], smooth)
    C.sweep(m, pts, [(math.cos(TAU * i / n), math.sin(TAU * i / n)) for i in range(n)], up=(0.3, 0.2, 1), scale=lambda t: r0 + (r1 - r0) * t)


# Five trees that really stand in Manila, drawn from photographs of each one. Numbers are shares of the tree's height or radius.
KINDS = {
    # Plaza Roma's flame trees: dark S-shaped stems that part low, flat feather layers, fire on top.
    "flame": dict(bark="bark_smooth", leaf="foliage_flame", bloom="foliage_bloom_flame", fork=0.30, limbs=6, twigs=5, sway=0.20, flat=0.30, top=0.95, size=1.75, tilt=0.50, droop=0.22, flare=0.20, cards=5),
    # Rain tree: a short thick bole, long bare arms and a wide thin umbrella.
    "rain": dict(bark="bark", leaf="foliage_rain", bloom=None, fork=0.27, limbs=5, twigs=5, sway=0.13, flat=0.26, top=0.97, size=1.45, tilt=0.30, droop=0.05, flare=0.26, cards=3),
    # Narra: roots like fins, a straight bole, a billowing crown whose branch ends hang.
    "narra": dict(bark="bark_flaky", leaf="foliage_narra", bloom="foliage_bloom_narra", fork=0.40, limbs=5, twigs=5, sway=0.12, flat=0.62, top=0.96, size=1.25, tilt=0.55, droop=0.45, flare=0.55, cards=4),
    # Mango: a dense dark dome that starts low.
    "mango": dict(bark="bark_flaky", leaf="foliage_mango", bloom=None, fork=0.32, limbs=5, twigs=6, sway=0.10, flat=0.70, top=0.95, size=1.15, tilt=0.75, droop=0.55, flare=0.22, cards=4),
    # Talisay: one straight leader with flat storeys of whorls, like a pagoda.
    "talisay": dict(bark="bark_smooth", leaf="foliage_talisay", bloom=None, storeys=4, limbs=5, size=0.92, flare=0.24),
}


def bole(m, x, z, y0, y1, lean, thick, flare, seed):
    """A trunk that grips the ground: root fins below, a slow twist above."""
    n = 14
    rings = []
    for t, q in ((-0.03, 1.55), (0.02, 1.32), (0.07, 1.16), (0.16, 1.05), (0.32, 0.98), (0.55, 0.92), (0.80, 0.90), (1.0, 0.98)):
        ring = []
        for i in range(n):
            a = TAU * i / n
            fin = 1 + (flare * max(0, 1 - t * 5.5) + 0.05) * (0.5 + 0.5 * math.cos(5 * a + seed + t * 1.2)) ** 1.6 * 1.6
            bow = math.sin(t * math.pi) * 0.5
            ring.append((x + lean[0] * (t + bow) + thick * q * fin * math.cos(a), z + lean[1] * (t - bow * 0.5) + thick * q * fin * math.sin(a), y0 + (y1 - y0) * t))
        rings.append(ring)
    C.skin(m, rings)


_GROW = []   # filled while a free-standing tree grows; climbers sit on walls and need no such rule


def spray(m, at, out, up, size, wide=0.92):
    """One leafy branch end. It starts at the twig, and its far edge is the longer one, so the picture knows which way it grows."""
    out = out.normalized()
    up = (up - out * up.dot(out)).normalized()
    side = out.cross(up)
    a, b = Vector(at) - out * size * 0.06, Vector(at) + out * size * 0.94
    h = size * wide / 2
    if _GROW and any(into(v, 0.02) for v in (b, b - side * h, b + side * h, a - side * h, a + side * h)):   # leaves never pass a wall: turn away, or be cut
        hit = into(b, 0.02) or into(b - side * h, 0.02) or into(b + side * h, 0.02) or into(a, 0.02) or into(a - side * h, 0.02) or into(a + side * h, 0.02)
        way = Vector((hit[1].x, hit[1].y, 0.25)).normalized()
        out = (out + way * 1.6).normalized()
        up = (up - out * up.dot(out)).normalized()
        side = out.cross(up)
        a, b = Vector(at) - out * size * 0.06, Vector(at) + out * size * 0.94
        if any(into(v, 0.02) for v in (b, b - side * h, b + side * h, a - side * h, a + side * h)):
            return
    q = [tuple(b - side * h), tuple(b + side * h), tuple(a + side * h * 0.97), tuple(a - side * h * 0.97)]
    K.put(m, q, [(0, 1, 2, 3)])
    K.put(m, q, [(3, 2, 1, 0)])


def tree(x, z, h, r, seed, kind="rain", y0=0.0, thick=0.19):
    """Bole, arms, twigs and leaf ends, each joined to the one before. Nothing floats, and the sky shows between the masses."""
    piece("tree")
    keep = K.zone
    K.zone = f"t{seed}"
    _GROW[:] = [True]
    k = KINDS[kind]
    rng = random.Random(seed)
    H = h - y0
    wild = lambda s: Vector((rng.uniform(-s, s), rng.uniform(-s, s), rng.uniform(-s, s)))
    turn = rng.uniform(0, TAU)
    if kind == "talisay":
        lean = (rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06))
        bole(k["bark"], x, z, y0, y0 + H * 0.40, lean, thick, k["flare"], seed)
        top = Vector((x + lean[0], z + lean[1], y0 + H * 0.38))
        tip = Vector((x + lean[0] * 1.6, z + lean[1] * 1.6, y0 + H * 0.93))
        limb(k["bark"], top, tip, thick * 0.98, thick * 0.25, rng, 0.02)
        for s in range(k["storeys"]):
            t = s / (k["storeys"] - 1)
            c = top.lerp(tip, 0.10 + 0.84 * t)
            reach = r * (1.0 - 0.60 * t ** 1.3)
            K.stone()
            leaves = []
            for i in range(k["limbs"]):
                a = turn + TAU * (i + 0.5 * (s % 2)) / k["limbs"] + rng.uniform(-0.15, 0.15)
                d = Vector((math.cos(a), math.sin(a), 0))
                (ex, ez, _, _), = prune([(c.x + d.x * reach, c.y + d.y * reach, 0, 0.45)])
                e = outdoors((ex, ez, c.z + 0.05 * H + 0.10 * reach), 0.35)
                limb(k["bark"], c, e, thick * (0.36 - 0.14 * t), 0.022, rng, 0.05, n=6, smooth=2)
                for f, w in ((1.0, 0.0), (0.80, 0.42), (0.80, -0.42), (0.52, 0.34), (0.50, -0.36)):
                    p = outdoors(c.lerp(e, f) + Vector((-d.y, d.x, 0)) * w * reach * 0.62 + Vector((0, 0, 0.10 + 0.05 * f)), 0.25)
                    if w:
                        limb(k["bark"], c.lerp(e, f * 0.72), p, 0.022, 0.012, rng, 0.05, n=5, smooth=1)
                    leaves.append(p)
            K.stone()
            for p in leaves:   # whorls look up and tilt a little outwards
                up = (Vector((p.x - c.x, p.y - c.y, 0)) * 0.30 / max(reach, 0.1) + Vector((0, 0, 1)) + wild(0.14)).normalized()
                a = rng.uniform(0, TAU)
                out = Vector((math.cos(a), math.sin(a), 0))
                spray(k["leaf"], p - out * k["size"] * 0.5, out, up, k["size"] * rng.uniform(0.85, 1.1), 1.0)
        K.zone = keep
        _GROW.clear()
        return
    lean = (rng.uniform(-0.16, 0.16), rng.uniform(-0.16, 0.16))
    fork = max(y0 + H * k["fork"], 2.15)
    bole(k["bark"], x, z, y0, fork, lean, thick, k["flare"], seed)
    top = Vector((x + lean[0], z + lean[1], fork - 0.06))
    edge = lambda q: y0 + H * (k["top"] - k["flat"] * q ** 1.8)   # height of the crown skin at q of its radius
    n = k["limbs"]
    ends = [(turn + TAU * i / n + rng.uniform(-0.22, 0.22), rng.uniform(0.50, 0.66)) for i in range(n)] + [(rng.uniform(0, TAU), 0.12)]
    for i, (a, q) in enumerate(ends):
        (ex, ez, _, _), = prune([(x + r * q * math.cos(a), z + r * q * math.sin(a), 0, 0.6)])
        e = outdoors((ex, ez, edge(q) - 0.13 * H), 0.45)
        r0 = thick * (0.66 if q > 0.2 else 0.52)
        # the arm, kept as points so twigs can start on it
        d = e - top
        side = Vector((-d.y, d.x, 0)).normalized() * d.length * k["sway"] * (1 if i % 2 else -1)
        path = C.curve([tuple(top), tuple(outdoors(top + d * 0.30 + side + Vector((0, 0, 0.04 * H)), 0.15)), tuple(outdoors(top + d * 0.66 - side * 0.55, 0.2)), tuple(e)], 5)
        C.sweep(k["bark"], path, [(math.cos(TAU * j / 8), math.sin(TAU * j / 8)) for j in range(8)], up=(0.3, 0.2, 1), scale=lambda t: r0 * (1 - 0.72 * t))
        tips = []
        m = k["twigs"] if q > 0.2 else 4
        for j in range(m):
            t = 0.52 + 0.48 * j / (m - 1)
            s = Vector(path[min(len(path) - 1, round(t * (len(path) - 1)))])
            b = a + (0.95 if j % 2 else -0.95) * (1.15 - 0.8 * (j / (m - 1))) + rng.uniform(-0.15, 0.15)
            if q < 0.2:
                b = TAU * j / m + turn
            L = r * rng.uniform(0.34, 0.44)
            px, pz = s.x + L * math.cos(b), s.y + L * math.sin(b)
            (px, pz, _, _), = prune([(px, pz, 0, 0.5)])
            far = min(1.05, math.hypot(px - x, pz - z) / r)
            p = outdoors((px, pz, max(edge(far) - 0.03 * H * rng.random(), s.z + 0.10)), 0.30)
            limb(k["bark"], s, p, r0 * (1 - 0.72 * t) * 0.62, 0.016, rng, 0.10, n=5, smooth=2)
            tips.append((p, b, s))
        K.stone()   # one arm carries one leaf mass
        bloom = []
        for p, b, s in tips:
            for c in range(k["cards"]):
                w = b + (c - (k["cards"] - 1) / 2) * 1.25 + rng.uniform(-0.25, 0.25)
                out = Vector((math.cos(w), math.sin(w), -k["droop"] * rng.uniform(0.6, 1.3)))
                up = Vector((math.cos(w) * k["tilt"], math.sin(w) * k["tilt"], 1)) + wild(0.16)
                base = p.lerp(s, 0.10 * c) + Vector((0, 0, 0.07 * c))
                spray(k["leaf"], base, out, up, k["size"] * r / 2.9 * rng.uniform(0.86, 1.12) + 0.10)
            # a second, smaller layer inside keeps the crown from looking like one sheet
            w = b + math.pi + rng.uniform(-0.7, 0.7)
            mid = p.lerp(s, 0.45) + Vector((0, 0, 0.16))
            spray(k["leaf"], mid, Vector((math.cos(w), math.sin(w), 0.18)), Vector((0, 0, 1)) + wild(0.25), k["size"] * r / 2.9 * 0.86)
            if k["bloom"] and rng.random() < (0.85 if kind == "flame" else 0.40):
                bloom.append(p)
        K.stone()
        for p in bloom:
            for c in range(2):
                w = rng.uniform(0, TAU)
                out = Vector((math.cos(w), math.sin(w), 0.10))
                q_ = p + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0.20 + 0.12 * c))
                spray(k["bloom"], q_ - out * 0.35, out, Vector((0, 0, 1)) + wild(0.45), rng.uniform(0.80, 1.10), 1.0)
    K.zone = keep
    _GROW.clear()


# Who stands where, and why it would be there.
SPECIES = {"Tree_Plaza": "flame",      # the plazas of old Manila bloom red in the dry months
           "Tree_Aduana": "rain",      # rain trees shaded the river roads from the 1860s on
           "Tree_YardW": "mango",      # every house yard kept one for its fruit
           "Tree_BSite": "narra",      # the national tree, planted along city streets today
           "Tree_Hardware": "talisay"} # sows itself beside esteros and car parks


PITS = {"Tree_Aduana": ((-10.56, -32.93), (1.04, 0.80))}   # this pit is cut against the plinth of the customs house, not through it


def soil_box(c):
    """A tree pit that the street built: cut tuff in 1896, cast concrete in 2026. A low rail or a tiled lip, real soil inside."""
    piece("planter")
    K.zone = c["id"]
    if c["id"] in PITS:
        c = {**c, "center": PITS[c["id"]][0], "size": PITS[c["id"]][1]}
    old = c["center"][0] < -5
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    top = c["top"]
    rng = random.Random(sum(map(ord, c["id"])))
    if old:
        K.prism("adobe", G.offset(p, [-0.05] * 4), 0, top - 0.14)
        for i in range(4):
            w = Wall(p[i], p[(i + 1) % 4])
            n = max(2, round(w.len / 0.5))
            for k in range(n):
                w.block("adobe", w.len * k / n + 0.005, w.len * (k + 1) / n - 0.005, 0.0, top - 0.12, -0.08, rng.uniform(-0.012, 0.012), 0.022)
        K.band("stone", p, [True] * 4, [(-0.05, top - 0.13), (0.03, top - 0.13), (0.045, top - 0.09), (0.045, top - 0.03), (0.02, top), (-0.16, top), (-0.18, top - 0.04), (-0.18, top - 0.13)])
    else:
        K.prism("concrete", G.offset(p, [-0.05] * 4), 0, top - 0.14)
        K.band("concrete", p, [True] * 4, [(-0.06, 0), (0.02, 0), (0.0, 0.03), (-0.02, top - 0.12), (0.03, top - 0.10), (0.03, top - 0.02), (0.01, top), (-0.13, top), (-0.15, top - 0.02), (-0.15, top - 0.13)])
        K.band("tile", p, [True] * 4, [(0.004, 0.13), (0.012, 0.135), (-0.004, 0.36), (-0.012, 0.365)])
    q = G.offset(p, [-0.16] * 4)
    ctr = c["center"]
    K.stone()
    K.put("earth", [(*v, top - 0.09) for v in q] + [(*ctr, top - 0.02)], [(i, (i + 1) % 4, 4) for i in range(4)])
    for k in range(5):
        a = TAU * k / 5 + 0.4
        bush((ctr[0] + (c["size"][0] / 2 - 0.21) * math.cos(a), ctr[1] + (c["size"][1] / 2 - 0.21) * math.sin(a)), top - 0.07, 0.16, rng, flowers=0)
    h = {"Tree_Plaza": 6.9, "Tree_Aduana": 7.0, "Tree_YardW": 6.8, "Tree_BSite": 6.4, "Tree_Hardware": 6.6}[c["id"]]
    tree(*ctr, h, {"Tree_Plaza": 2.3, "Tree_BSite": 2.4}.get(c["id"], 2.6), seed=sum(map(ord, c["id"])) % 97, kind=SPECIES[c["id"]], y0=top - 0.10)
    K.zone = ""


def blossom(m, c, up, r, eye="petal_yellow", petals=5):
    """Five cupped petals round a small heart."""
    c, up = Vector(c), Vector(up).normalized()
    s = up.cross(Vector((0.31, 0.95, 0.1))).normalized()
    t = up.cross(s)
    K.stone()
    for k in range(petals):
        a = TAU * k / petals
        d = lambda e: s * math.cos(a + e) + t * math.sin(a + e)
        q = [c, c + d(-0.52) * r * 0.72 + up * r * 0.30, c + d(0) * r * 1.05 + up * r * 0.20, c + d(0.52) * r * 0.72 + up * r * 0.30]
        K.face(m, [tuple(v) for v in q], up)
        K.face(m, [tuple(v) for v in q], -up)
    K.stone()
    e = r * 0.26
    K.put(eye, [tuple(c + (s * math.cos(TAU * k / 5) + t * math.sin(TAU * k / 5)) * e + up * r * 0.14) for k in range(5)] + [tuple(c + up * r * 0.42)], [(k, (k + 1) % 5, 5) for k in range(5)])


def leaf(base, tip, wide, up, m="leaf"):
    """A folded blade with a mid rib: four faces a side."""
    a, b = Vector(base), Vector(tip)
    side = (b - a).cross(Vector(up)).normalized() * wide
    n = side.cross(b - a).normalized()
    if n.dot(Vector(up)) < 0:
        n = -n
    p, q = a.lerp(b, 0.34) + n * wide * 0.5, a.lerp(b, 0.70) + n * wide * 0.3
    for g in (1, -1):
        for s in (1, -1):
            e, f = p + side * s + n * wide * 0.35, q + side * s * 0.78 + n * wide * 0.3
            K.face(m, [tuple(v) for v in (a, e, p)], n * g)
            K.face(m, [tuple(v) for v in (p, e, f, q)], n * g)
            K.face(m, [tuple(v) for v in (q, f, b)], n * g)


def bush(c, y, r, rng, flowers=3, m="petal_red"):
    """Leaves spring from the root in two whorls. Flowers sit on the tips, never in the air."""
    K.stone()
    for ring, n, rise in ((1.0, 7, 0.75), (0.62, 5, 1.35)):
        for k in range(n):
            a = TAU * k / n + ring * 3 + rng.uniform(-0.25, 0.25)
            d = Vector((math.cos(a), math.sin(a), 0))
            L = r * ring * rng.uniform(0.88, 1.1)
            leaf(Vector((c[0], c[1], y + 0.02)) + d * r * 0.10, Vector((c[0], c[1], y + r * rise * rng.uniform(0.85, 1.1))) + d * L, r * 0.24, (0, 0, 1))
    for k in range(flowers):
        a = TAU * k / max(flowers, 1) + rng.uniform(-0.4, 0.4)
        d = Vector((math.cos(a), math.sin(a), 0))
        p = Vector((c[0], c[1], y + r * rng.uniform(1.25, 1.55))) + d * r * 0.42
        K.tube("leaf", (c[0], c[1], y + r * 0.3), tuple(p), 0.007, 4)
        blossom(m, p, d * 0.7 + Vector((0, 0, 1)), r * 0.34)


def planter(c):
    """Tuff trough on Calle Escolta: a kalachuchi grows out of it, gumamela fills the foot."""
    piece("planter")
    K.zone = ""
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    rng = random.Random(9)
    top = c["top"]
    K.prism("adobe", G.offset(p, [-0.05] * 4), 0, top - 0.2)
    K.band("stone", p, [True] * 4, [(-0.05, 0), (0.03, 0), (0.03, 0.12), (-0.04, 0.18), (-0.05, 0.18)])
    K.band("stone", p, [True] * 4, [(-0.05, top - 0.25), (0.0, top - 0.23), (0.05, top - 0.15), (0.05, top - 0.05), (0.0, top), (-0.12, top), (-0.13, top - 0.05), (-0.13, top - 0.2)])
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        n = max(2, round(w.len / 0.45))
        for r in range(2):
            off = 0.5 if r else 0.0
            for k in range(n + (1 if r else 0)):
                u0, u1 = max(0, w.len * (k - off) / n), min(w.len, w.len * (k + 1 - off) / n)
                w.block("adobe", u0 + 0.004, u1 - 0.004, 0.18 + 0.21 * r, 0.385 + 0.21 * r, -0.06, rng.uniform(-0.01, 0.01), 0.02)
    q = G.offset(p, [-0.12] * 4)
    K.stone()
    K.put("earth", [(*v, top - 0.10) for v in q] + [(*c["center"], top - 0.05)], [(i, (i + 1) % 4, 4) for i in range(4)])
    w = max((Wall(p[i], p[(i + 1) % 4]) for i in range(4)), key=lambda e: e.len)
    for k in range(6):
        if k in (2, 3):
            continue
        bush(w.at(w.len * (k + 0.5) / 6, -c["size"][0] / 2 + (0.10 if k % 2 else -0.10)), top - 0.09, 0.21, rng, 2)
    for e in (0.36, 0.64):
        for d in (0.24, c["size"][0] - 0.24):
            bush(w.at(w.len * e, -d), top - 0.09, 0.17, rng, 1)
    kalachuchi(c["center"], top - 0.08, rng)


def kalachuchi(c, y, rng):
    """Frangipani: grey elbows that fork in twos, a rosette of long leaves and white flowers at every tip."""
    piece("tree")
    limb("bark_smooth", (*c, y - 0.1), (c[0] + 0.05, c[1] - 0.04, 2.15), 0.105, 0.085, rng, 0.03)
    tips = []
    for i in range(3):
        a = TAU * i / 3 + 0.5
        e = Vector((c[0] + 0.05 + 0.48 * math.cos(a), c[1] - 0.04 + 0.48 * math.sin(a), 2.80 + 0.12 * i))
        e = outdoors(e, 0.05)
        limb("bark_smooth", (c[0] + 0.05, c[1] - 0.04, 2.10), e, 0.08, 0.055, rng, 0.06)
        for j in (-0.55, 0.55):
            t = outdoors(e + Vector((0.42 * math.cos(a + j), 0.42 * math.sin(a + j), 0.52 + 0.08 * i)), 0.20)
            limb("bark_smooth", e - Vector((0, 0, 0.03)), t, 0.052, 0.035, rng, 0.05)
            tips.append(t)
    for t in tips:
        K.stone()
        for k in range(9):
            a = TAU * k / 9 + rng.uniform(-0.2, 0.2)
            d = Vector((math.cos(a), math.sin(a), rng.uniform(0.15, 0.75)))
            leaf(t, t + d * rng.uniform(0.30, 0.42), 0.055, (0, 0, 1))
        for k in range(4):
            a = TAU * k / 4 + rng.uniform(-0.3, 0.3)
            blossom("petal", t + Vector((0.09 * math.cos(a), 0.09 * math.sin(a), 0.12)), (math.cos(a) * 0.5, math.sin(a) * 0.5, 1), 0.075)
    piece("planter")


# Posts, cables and lamps --------------------------------------------------------------
def droop(m, a, b, sag, r=0.014, n=10, sides=4):
    a, b = Vector(a), Vector(b)
    C.pipe(m, [tuple(a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n)))) for i in range(n + 1)], r, sides)


ARMS = {}


WOODEN = {"Post_Lotto_E", "Post_Hardware", "Post_BSpawn"}   # old creosoted logs stand between the newer cement ones


def adverts(ctr, radius, seed, turn, lean=(0.0, 0.0)):
    """Paper on a post, in layers: whole sheets, half of a torn one, pale patches where glue was left. radius gives the post at a height."""
    rng = random.Random(seed)
    order = N.POSTS[:]
    rng.shuffle(order)
    keep = K._card

    def sheet_(a, y, spec, tall=0.42, wide=0.30, part=1.0, lift=0.0):
        r = radius(y + tall / 2)
        out = (math.cos(a), math.sin(a))
        mid = y + tall / 2
        o = (ctr[0] + lean[0] * mid + out[0] * r, ctr[1] + lean[1] * mid + out[1] * r)
        tip = lean[0] * out[0] + lean[1] * out[1]   # the sheet follows the lean of its post
        w = Wall((o[0] + out[1] * wide / 2, o[1] - out[0] * wide / 2), (o[0] - out[1] * wide / 2, o[1] + out[0] * wide / 2), outward=out)
        curl = lambda u, y_: math.sqrt(max(radius(y_) ** 2 - (u - wide / 2) ** 2, 0.0004)) - r + 0.004 + lift + (y_ - mid) * tip
        cols, rows = 6, 3
        for j in range(rows):
            for i in range(cols):
                u0, u1 = wide * i / cols, wide * (i + 1) / cols
                h0, h1 = y + tall * part * j / rows, y + tall * part * (j + 1) / rows
                q = [(u0, h0), (u1, h0), (u1, h1), (u0, h1)]
                if part < 1 and j == rows - 1:   # a ragged tear
                    q[2] = (u1, h1 - 0.05 * ((i * 7 + 3) % 5) / 5)
                    q[3] = (u0, h1 - 0.05 * (((i - 1) * 7 + 3) % 5) / 5)
                N.art(w, q, spec, 0.0, wide, y, y + tall, curl, same=i + j > 0)
    K.piece("signs")
    for k, (a, y) in enumerate(((0.35, 1.28), (2.35, 1.16), (4.25, 1.34), (0.10, 1.76), (2.60, 1.66), (4.45, 1.82))):
        sheet_(turn + a + rng.uniform(-0.15, 0.15), y + rng.uniform(-0.04, 0.04), order[k], part=0.6 if k == 4 else 1.0, lift=0.002 * (k // 3))
    K._card = keep


# Posts on a narrow pavement: the crew sets the foot off the wall and lets the post lean over the street, clear of ledges and eaves.
# Foot shift in metres (at most 0.15, the footprint rule) and lean in metres for every metre of height.
STAND = {"Post_Lotto_W": ((0.0, -0.06), (0.0, -0.026)), "Post_Lotto_E": ((0.0, -0.05), (0.0, -0.026)), "Post_Mid": ((-0.03, -0.05), (-0.010, -0.022)),
         "Post_BSpawn": ((-0.05, -0.02), (-0.016, -0.018)), "Post_Hardware": ((-0.06, 0.0), (-0.022, 0.0))}


HEAVY = ("Post_Lotto_W", "Post_Tip", "Post_BSite", "Post_Mid")   # these carry a transformer


METERED = ("Post_Lotto_E", "Post_Hardware", "Post_BSpawn")   # these carry the meters of the street, on the side people can read


def free_arms(c, axis, turn):
    """The turn and the slide of the crossarms that keep arms, transformer and irons out of every building. A crew bolts an arm off centre for the same reason."""
    best = None
    h = c["top"]
    for slide in (0.0, 0.35, -0.35, 0.65, -0.65):
        for k in range(16):
            t = turn + TAU * k / 16
            u, s = Vector((math.cos(t), math.sin(t))), Vector((-math.sin(t), math.cos(t)))
            spots = [(0.11, half * q + slide, y) for y, half in ((h - 0.42, 1.0), (h - 1.25, 0.72)) for q in (-1, -0.5, 0.5, 1)]
            spots += [(-0.68, w, y) for y in (h - 2.75, h - 1.7) for w in (-0.25, 0.25) if c["id"] in HEAVY] + [(-0.22 if c["id"] in HEAVY else 0.22, 0, h - 3.6)] + [(0.28, e, 3.4) for e in (-0.32, 0.32) if c["id"] in METERED]
            hits = sum(1 for a, b, y in spots if into((axis(y)[0] + u.x * a + s.x * b, axis(y)[1] + u.y * a + s.y * b, y), -0.15))
            cost = hits * 10 + abs(slide) + 0.05 * min(k, 16 - k)
            if best is None or cost < best[0]:
                best = (cost, t, slide)
    return best


def pole(c, turn=0.0):
    """Set the post on its foot, choose its turn, then draw it leaning."""
    foot, lean = STAND.get(c["id"], ((0.0, 0.0), (0.0, 0.0)))
    # A post is taller than the roof it stands beside, or its wires could not pass
    c = {**c, "center": (c["center"][0] + foot[0], c["center"][1] + foot[1]), "top": {"Post_Mid": 11.0, "Post_BSpawn": 12.4, "Post_Hardware": 11.2}.get(c["id"], c["top"])}
    axis = lambda y: (c["center"][0] + lean[0] * y, c["center"][1] + lean[1] * y)
    _, free, slide = free_arms(c, axis, turn)
    put = K.put

    def leaning(m, v, f):
        return put(m, v if K._card == "signs" else [(p[0] + lean[0] * p[2], p[1] + lean[1] * p[2], p[2]) for p in v], f)
    K.put = leaning
    try:
        post(c, free, slide, lean, turn)
    finally:
        K.put = put
    move = lambda p: (p[0] + lean[0] * p[2], p[1] + lean[1] * p[2], p[2])
    arms, low, ctr = ARMS[c["id"]]
    ARMS[c["id"]] = ([[move(p) for p in row] for row in arms], [move(p) for p in low], axis(c["top"] * 0.6))


def post(c, turn, slide, lean, papers):
    """A post of the power company with everything it carries: crossarms, insulators, transformer, meters, spare cable and paper adverts.
    Newer ones are spun cement, the old ones are logs that lean a little."""
    piece("pole")
    K.zone = c["id"]
    rng = random.Random(sum(map(ord, c["id"])))
    x, z = c["center"]
    h = c["top"]
    ctr = (x, z)
    log = c["id"] in WOODEN
    if log:
        # an uneven log: flats from the axe, long drying cracks, a tarred foot, a capped top, a tin number plate
        ph = [rng.uniform(0, TAU) for _ in range(4)]
        size = lambda y: 0.172 - 0.066 * min(max(y, 0) / h, 1)
        bump = lambda a, y: 1 + 0.030 * math.sin(3 * a + ph[0] + y * 0.25) + 0.018 * math.sin(7 * a + ph[1] - y * 0.6) + 0.012 * math.sin(11 * a + ph[2])
        rows_ = [0, 0.04, 0.5, 0.52, 1.1, 1.9, 2.8, 3.9, 5.1, 6.4, 7.6, h - 0.04, h]
        ringed = lambda y, k=1.0: [(x + size(y) * k * bump(TAU * i / 16, y) * math.cos(TAU * i / 16), z + size(y) * k * bump(TAU * i / 16, y) * math.sin(TAU * i / 16), y) for i in range(16)]
        C.skin("postwood", [ringed(y) for y in rows_])
        C.skin("iron", [ringed(h - 0.05, 1.08), ringed(h + 0.01, 1.10), ringed(h + 0.03, 0.9)])
        for k in range(5):
            a, y0, y1 = rng.uniform(0, TAU), rng.uniform(0.8, 4.0), rng.uniform(0.7, 2.0)
            ln = [(x + size(y) * 1.028 * bump(a, y) * math.cos(a + 0.05 * t), z + size(y) * 1.028 * bump(a, y) * math.sin(a + 0.05 * t), y) for t in range(6) for y in [y0 + y1 * t / 5]]
            C.pipe("iron", ln, 0.0045, 4)
    else:
        size = lambda y: 0.17 - 0.005 * min(y, 1) if y < 1 else 0.165 - 0.06 * (y - 1) / (h - 1.05)
        K.turned("concrete", ctr, [(0.17, 0), (0.17, 0.05), (0.165, 1.0), (0.105, h - 0.05), (0.09, h), (0.0, h + 0.02)], 14)
    if not c["id"].startswith("Far"):
        adverts(ctr, lambda y: size(y) * (1.05 if log else 1.0), sum(map(ord, c["id"])), papers, lean)
    along = Vector((math.cos(turn), math.sin(turn), 0))
    side = Vector((-along.y, along.x, 0))
    o = lambda a, s, y: (x + along.x * a + side.x * s, z + along.y * a + side.y * s, y)
    for y in () if log else (0.55, 0.78):
        K.turned("lrtyellow" if y < 0.6 else "iron", ctr, [(0.172, y), (0.170, y + 0.20)], 14, cap=False)
    for k in range(9):  # climbing irons start above a child's reach
        y, s = 2.75 + 0.42 * k, 1 if k % 2 else -1
        C.pipe("steel", [o(0, 0.10 * s, y), o(0, 0.27 * s, y), o(0, 0.28 * s, y + 0.03)], 0.009, 5)
    w = Wall(o(0.11, slide - 1.05, 0)[:2], o(0.11, slide + 1.05, 0)[:2], outward=(along.x, along.y))
    arms = []
    for y, half in ((h - 0.42, 1.0), (h - 1.25, 0.72)):
        w.block("wood", 1.05 - half, 1.05 + half, y - 0.055, y + 0.055, -0.045, 0.045, 0.012, back=True)
        for s in (-1, 1):
            w.bar("steel", (1.05 + s * half * 0.62, y - 0.05, 0.0), (1.05 - slide, y - 0.46, -0.02), 0.014, 5)
        K.turned("steel", ctr, [(0.125, y - 0.10), (0.135, y - 0.08), (0.135, y - 0.02), (0.125, y)], 12, cap=False)
        row = []
        for s in (-0.88, -0.30, 0.88) if half > 0.9 else (-0.84, 0.84):
            p = o(0.11, s * half + slide, 0)
            K.turned("ceramic", p[:2], [(0.018, y + 0.05), (0.018, y + 0.10), (0.055, y + 0.105), (0.040, y + 0.145), (0.060, y + 0.15), (0.030, y + 0.20), (0.035, y + 0.225), (0.0, y + 0.235)], 10)
            row.append((p[0], p[1], y + 0.215))
        arms.append(row)
    if c["id"] in HEAVY:  # the transformer hangs on two brackets
        t = o(-0.42, 0, 0)[:2]
        y = h - 2.75
        K.turned("steel", t, [(0.19, y), (0.235, y + 0.03), (0.235, y + 0.74), (0.25, y + 0.76), (0.25, y + 0.80), (0.17, y + 0.87), (0.0, y + 0.89)], 18)
        for k in range(10):
            a = TAU * k / 10
            f = Wall((t[0], t[1]), (t[0] + math.cos(a), t[1] + math.sin(a)))
            f.block("steel", 0.22, 0.285, y + 0.10, y + 0.62, -0.006, 0.006, 0, back=True)
        for a in (0.6, 2.2):
            q = (t[0] + 0.10 * math.cos(a), t[1] + 0.10 * math.sin(a))
            K.turned("ceramic", q, [(0.03, y + 0.86), (0.05, y + 0.90), (0.03, y + 0.93), (0.05, y + 0.97), (0.03, y + 1.0), (0.045, y + 1.04), (0.012, y + 1.10)], 9)
            C.pipe("iron", [(*q, y + 1.09), (q[0], q[1], y + 1.30), arms[1][0 if a < 1 else 1]], 0.009, 4)
        for yy in (y + 0.16, y + 0.62):
            K.tube("steel", o(-0.08, 0, yy), o(-0.24, 0, yy), 0.03, 6)
    # The secondary rack and the famous knot
    rack = h - 3.35 if h > 8 else h - 2.6
    t_ = -1 if c["id"] in HEAVY else 1   # under the transformer, on the street side
    g = Wall(o(0.12 * t_, -0.05, 0)[:2], o(0.12 * t_, 0.05, 0)[:2], outward=(along.x * t_, along.y * t_))
    g.block("steel", 0.02, 0.08, rack - 0.55, rack + 0.12, 0.0, 0.03, 0.005)
    low = []
    for k in range(4):
        yy = rack - 0.48 + 0.17 * k
        K.turned("ceramic", o(0.20 * t_, 0, 0)[:2], [(0.022, yy - 0.04), (0.042, yy - 0.035), (0.026, yy), (0.042, yy + 0.035), (0.0, yy + 0.04)], 9)
        low.append((*o(0.235 * t_, 0, 0)[:2], yy))
    for k in range(3):  # spare cable, coiled and tied
        r, yy = 0.17 + 0.035 * k, rack - 0.95 - 0.05 * k
        C.pipe("cable", [o((0.17 + 0.02 * math.sin(3 * a)) * t_, r * math.cos(a), yy + r * 1.15 * math.sin(a)) for a in [TAU * i / 14 for i in range(15)]], 0.011, 4)
    # Meters: a plywood board with three glass domes, above head height
    m = Wall(o(0, -0.30, 0)[:2], o(0, 0.30, 0)[:2], outward=(along.x, along.y)) if c["id"] in METERED else None
    if m:
        m.block("wood", 0.0, 0.6, 3.0, 3.62, 0.15, 0.18, 0.006, back=True)
        for u in (0.12, 0.30, 0.48):
            m.block("steel", u - 0.07, u + 0.07, 3.10, 3.28, 0.18, 0.25, 0.012)
            K.turned_out(m, "glass", u, 3.42, 0.18, 0.075, 0.09, 14)
            C.pipe("cable", [m.p(u, 3.48, 0.20), m.p(u, 3.75, 0.16), m.p(0.30, 4.2, 0.14)], 0.009, 4)
    ARMS[c["id"]] = (arms, low, (x, z))
    K.zone = ""


def clear(a, b):
    """True when a sagging cable passes above every roof on its way."""
    for i in range(1, 24):
        t = i / 24
        p, y = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), a[2] + (b[2] - a[2]) * t - 0.45
        if any(G.inside(p, q) and base + top > y for _, q, base, top in G.BLOCKS):
            return False
    return True


FAR_POSTS = {"Far_4": (-3.5, 47.2, 10.0)}   # beyond the yard, in the open: a post inside a building helps nobody


def cables():
    """Lines run post to post along the streets and leave the map at far posts. Each house that is near one gets a drop."""
    piece("pole")
    for name, (x, z, h) in FAR_POSTS.items():
        pole({"id": name, "center": (x, z), "top": h}, turn=0.0)
        K.zone = name
        K.turned("concrete", (x, z), [(0.22, -2.45), (0.18, 0.1)], 12)   # the ground beyond the yard lies lower
        K.zone = ""
    piece("pole")
    K.zone = "cables"
    pairs = [("Post_Lotto_W", "Post_Lotto_E"), ("Post_Lotto_E", "Post_Tip"), ("Post_Hardware", "Post_Lotto_W"),
             ("Post_BSpawn", "Far_4"), ("Post_Mid", "Post_Lotto_W"), ("Post_Mid", "Post_BSite")]
    drawn = 0
    for p, q in pairs:
        (ua, la, pa), (ub, lb, pb) = ARMS[p], ARMS[q]
        d = math.dist(pa, pb)
        for ra, rb in zip(ua, ub):
            for a, b in zip(ra, rb):
                if clear(a, b):
                    droop("cable", a, b, d / 85, 0.010)
                    drawn += 1
        rng = random.Random(d)
        for a, b in zip(la, lb):
            if clear(a, b):
                droop("cable", a, b, d / rng.uniform(36, 62), rng.choice((0.011, 0.014, 0.019)))
                drawn += 1
    drops = 0
    for name, (_, low, p) in ARMS.items():
        if name.startswith("Far"):
            continue
        near = []
        for bid, poly, base, top in G.BLOCKS:
            q = G.ccw(poly)
            for a, b in zip(q, q[1:] + q[:1]):
                w = Wall(a, b)
                if base > 0.1 or w.len < 2 or top < 5:
                    continue
                u = min(max((p[0] - a[0]) * w.u[0] + (p[1] - a[1]) * w.u[1], 0.6), w.len - 0.6)
                e = w.at(u, 0.06)
                if 2.0 < math.dist(e, p) < 13 and (p[0] - a[0]) * w.n[0] + (p[1] - a[1]) * w.n[1] > 0.5:
                    near.append((math.dist(e, p), bid, w, u, min(top - 0.5, 5.6)))
        seen = set()
        for d, bid, w, u, y in sorted(near, key=lambda e: e[0]):
            if bid in seen or len(seen) > 2 or not clear((*w.at(u, 0.3), y + 0.6), low[1]):
                continue
            seen.add(bid)
            C.pipe("steel", [w.p(u, y - 0.06, 0.0), w.p(u, y - 0.04, 0.13), w.p(u, y + 0.03, 0.165)], 0.014, 6)  # an iron hook with its insulator
            K.turned("ceramic", w.at(u, 0.165), [(0.022, y - 0.01), (0.036, y), (0.022, y + 0.03), (0.036, y + 0.05), (0.0, y + 0.055)], 8)
            droop("cable", low[len(seen)], w.p(u, y + 0.03, 0.16), d / 26, 0.011)
            drops += 1
    print("CABLES", drawn, "spans", drops, "house drops")
    K.zone = ""


LAMPS_AT = {"Farola_Tip": (0.0, -0.05, 2.62, False), "Farola_Convento_S": (0.06, 0.0, 2.62, True), "Farola_Convento_N": (0.06, 0.0, 2.62, True),
            "Farola_Teatro": (0.13, 0.0, 2.75, True), "Farola_Almacen": (0.06, 0.0, 2.62, True)}


def farola(c):
    """A gas lamp of the ayuntamiento: fluted foot, ringed shaft, ladder bar, six-sided lantern."""
    piece("lamp")
    K.zone = c["id"]
    # Beside a wall the lamp stops under the oversailing floor, stands a little off, and its ladder bar runs along the wall.
    dx, dz, h, along = LAMPS_AT.get(c["id"], (0.0, 0.0, c["top"], False))
    x, z = c["center"][0] + dx, c["center"][1] + dz
    ex, ez = (0.0, 1.0) if along else (1.0, 0.0)
    ctr = (x, z)
    put, thin = K.put, 0.84 if along else 1.0   # the lamps that hug a wall are a size slimmer
    K.put = lambda m, v, f: put(m, [(x + (q[0] - x) * thin, z + (q[1] - z) * thin, q[2]) for q in v], f)
    K.turned("iron", ctr, [(0.17, 0), (0.17, 0.06), (0.135, 0.10), (0.125, 0.16), (0.12, 0.62), (0.145, 0.68), (0.145, 0.73), (0.09, 0.80), (0.068, 0.92)], 16,
             lambda a, k, r: r * (1 - 0.09 * abs(math.cos(4 * a)) ** 3) if 3 <= k <= 4 else r)
    K.turned("iron", ctr, [(0.062, 0.9), (0.050, 1.5), (0.068, 1.54), (0.068, 1.60), (0.046, 1.64), (0.038, h - 0.72), (0.07, h - 0.68), (0.045, h - 0.62), (0.055, h - 0.56), (0.10, h - 0.50), (0.0, h - 0.49)], 12)
    K.tube("iron", (x - 0.24 * ex, z - 0.24 * ez, h - 0.80), (x + 0.24 * ex, z + 0.24 * ez, h - 0.80), 0.014, 6)
    for s in (-1, 1):
        K.turned("iron", (x + s * 0.24 * ex, z + s * 0.24 * ez), [(0.0, h - 0.835), (0.028, h - 0.80), (0.0, h - 0.765)], 8)
        C.pipe("iron", [(x + s * q * ex, z + s * q * ez, y) for q, y in C.curve([(0.05, h - 1.05), (0.13, h - 1.02), (0.17, h - 0.92), (0.12, h - 0.82)], 4)], 0.010, 5)
    hexa = lambda r, y: [(x + r * math.cos(TAU * k / 6), z + r * math.sin(TAU * k / 6), y) for k in range(6)]
    C.skin("lampglow", [hexa(0.115, h - 0.48), hexa(0.175, h - 0.06)])
    for k in range(6):
        a = TAU * k / 6
        K.tube("iron", (x + 0.12 * math.cos(a), z + 0.12 * math.sin(a), h - 0.49), (x + 0.182 * math.cos(a), z + 0.182 * math.sin(a), h - 0.05), 0.011, 5)
    C.skin("iron", [hexa(0.20, h - 0.07), hexa(0.215, h - 0.045), hexa(0.20, h - 0.025), hexa(0.10, h + 0.09), hexa(0.075, h + 0.10), hexa(0.075, h + 0.16), hexa(0.095, h + 0.17), hexa(0.03, h + 0.24)])
    K.LAMPS.append(((x, h - 0.1, z), "FFB866", 5.0, 1.5))
    K.turned("iron", ctr, [(0.018, h + 0.22), (0.032, h + 0.27), (0.006, h + 0.36), (0.0, h + 0.37)], 8)
    K.put = put
    K.zone = ""


# Where people of Manila let something climb: a terrace, a cloister wall, the back wall of a yard. Never over a sign, never below 2.6 m.
CLIMBERS = [  # wall from, to, looks towards, height of its top, how far it hangs, plant
    ((-16.5, 20.6), (-16.5, 18.0), (-1, 0), 4.62, 1.1, "bougain"),
    ((-16.5, 14.6), (-16.5, 12.6), (-1, 0), 4.62, 0.8, "vine"),
    ((-31.0, 25.0), (-26.6, 25.0), (0, -1), 4.60, 1.3, "bougain"),
    ((-19.6, 25.0), (-16.2, 25.0), (0, -1), 4.60, 1.0, "vine"),
    ((34.0, 12.2), (34.0, 16.4), (-1, 0), 8.0, 2.2, "bougain"),
    ((29.6, 25.0), (33.6, 25.0), (0, -1), 5.55, 1.5, "vine"),
    ((27.7, 6.6), (27.7, 8.9), (-1, 0), 6.15, 1.7, "bougain"),
    ((13.0, -12.0), (13.0, -7.4), (-1, 0), 10.2, 2.2, "vine"),
    ((26.2, -7.2), (24.6, -5.2), (1, 0), 6.0, 1.0, "vine"),
    ((-10.65, 15.35), (-9.15, 15.35), (0, -1), 6.32, 1.0, "bougain"),
]


def climber(a, b, out, y, fall, kind, seed):
    """A plant that spills over a wall top: a runner along the coping, shoots that rise a little, and curtains that thin out as they hang."""
    piece("tree")
    K.zone = f"c{seed}"
    rng = random.Random(seed)
    w = Wall(a, b, outward=out)
    leaf_, S = f"foliage_{kind}", 0.95 if kind == "bougain" else 0.85
    wave = lambda u: 0.55 + 0.45 * math.sin(u * 2.3 + seed) * math.sin(u * 0.9 + 1.7 * seed)
    line = [w.p(w.len * t, y + 0.05 + 0.05 * math.sin(9 * t + seed), 0.02 + 0.05 * math.sin(7 * t)) for t in [k / 10 for k in range(11)]]
    C.pipe("bark", C.curve(line, 2), 0.022, 5)
    K.stone()
    n = max(3, round(w.len / 0.30))
    green = "foliage_narra" if kind == "bougain" else leaf_   # old wood carries leaves, only young ends flower
    for k in range(n):
        u = w.len * (k + 0.5) / n + rng.uniform(-0.16, 0.16)
        full = max(0.0, wave(u)) * min(1.0, 0.35 + 2.4 * min(u, w.len - u) / w.len)
        side = rng.uniform(-0.9, 0.9)
        spray(green, w.p(u, y - 0.02, 0.04), Vector(w.dir(side, 0.35, 0.8)), Vector(w.dir(0, 0.8, -0.5)), S * rng.uniform(0.7, 0.95))
        if rng.random() < 0.35 + 0.6 * full:   # some shoots stand up and arch over
            spray(leaf_, w.p(u, y + 0.02, rng.uniform(-0.12, 0.06)), Vector(w.dir(side * 0.7, 1.0, rng.uniform(-0.2, 0.45))), Vector(w.dir(rng.uniform(-0.4, 0.4), 0.2, 1)), S * rng.uniform(0.55, 1.05))
        h, d = rng.uniform(0.0, 0.25), rng.uniform(0.10, 0.18)
        drift = rng.uniform(-0.25, 0.25)
        while h < fall * full * rng.uniform(0.8, 1.15):   # each step hangs from the one above, and no two curtains end level
            s_ = S * rng.uniform(0.62, 1.0) * (1 - 0.30 * h / max(fall, 0.1))
            bloom = rng.random() < (0.30 + 0.65 * h / max(fall, 0.1) if kind == "bougain" else 1.0)
            spray(leaf_ if bloom else green, w.p(u + drift * h + rng.uniform(-0.1, 0.1), y - h + 0.06, d), Vector(w.dir(rng.uniform(-0.75, 0.75), -1, 0.22)), Vector(w.dir(rng.uniform(-0.45, 0.45), 0.2, 1)), s_)
            h += rng.uniform(0.30, 0.46)
    K.zone = ""


def weed(x, z, n, rng, h=0.15, y=0.0):
    """Grass that found a crack. Each blade is one bent sheet, green on both sides."""
    K.stone()
    for _ in range(rng.randint(6, 9)):
        a = rng.uniform(0, TAU)
        out = Vector((math.cos(a) * 0.6 + n[0] * 0.75, math.sin(a) * 0.6 + n[1] * 0.75, 0))
        side = Vector((-out.y, out.x, 0)).normalized() * 0.011
        foot = Vector((x, z, y)) + out * 0.02
        tall = h * rng.uniform(0.55, 1.1)
        mid, tip = foot + out * tall * 0.28 + Vector((0, 0, tall * 0.65)), foot + out * tall * 0.75 + Vector((0, 0, tall))
        v = [tuple(q) for q in (foot - side, foot + side, mid + side * 0.8, mid - side * 0.8, tip)]
        K.put("leaf", v, [(0, 1, 2, 3), (3, 2, 4)])
        K.put("leaf", v, [(3, 2, 1, 0), (4, 2, 3)])


def near_cover(c, x, z):
    if "center" not in c:
        return G.inside((x, z), c["poly"])
    r = c["radius"] if "radius" in c else math.hypot(*c["size"]) / 2
    return math.dist((x, z), c["center"]) < r + 0.05


def growth():
    """Life at the seams: grass where walls meet the ground, petals and leaves below what drops them. Small, flat, and never on the bridge."""
    import bridge as R
    piece("tree")
    K.zone = "tufts"
    rng = random.Random(77)
    solid = [(i, q) for i, q, base, _ in G.BLOCKS if base < 1]
    ground = lambda x, z: not any(G.inside((x, z), q) for _, q in solid) and not any(a - 0.2 < x < b + 0.2 and c - 0.2 < z < d + 0.2 for a, b, c, d in R.PIT.values())
    count = 0
    for bid, poly in solid:
        q = G.ccw(poly)
        for w, open_ in zip([Wall(a, b) for a, b in zip(q, q[1:] + q[:1])], G.exposed(q, bid)):
            if not open_ or w.len < 1.2:
                continue
            old = w.at(w.len / 2, 0.5)[0] < 3
            for _ in range(round(w.len / (2.4 if old else 4.2))):
                u = w.len * rng.choice((rng.uniform(0.02, 0.16), rng.uniform(0.84, 0.98), rng.random()))
                x, z = w.at(u, 0.17 if old else 0.13)
                if -41 < x < 43 and -41 < z < 44 and all(ground(x + a, z + b) and not any(near_cover(c, x + a, z + b) for c in G.COVERS) for a, b in ((0.14, 0), (-0.14, 0), (0, 0.14), (0, -0.14)) if not G.inside((x + a, z + b), q)):
                    weed(x, z, w.n, rng, 0.17 if old else 0.12)
                    count += 1
    drops = [((c["center"][0], c["center"][1]), 2.2, {"flame": "petal_red", "narra": "petal_yellow"}.get(SPECIES.get(c["id"]), "leaf"), 34) for c in G.COVERS if c["kind"] == "treebox"]
    drops += [(((a[0] + b[0]) / 2 + n[0] * 0.8, (a[1] + b[1]) / 2 + n[1] * 0.8), 1.3, "petal_red" if kind == "bougain" else "leaf", 22) for a, b, n, y, fall, kind in CLIMBERS if y < 6]
    for (cx, cz), r, m, n in drops:
        for _ in range(n):
            a, d = rng.uniform(0, TAU), r * math.sqrt(rng.random())
            x, z = cx + d * math.cos(a), cz + d * math.sin(a)
            if not ground(x, z) or any(G.inside((x, z), G.rect(c["center"], (c["size"][0] + 0.2, c["size"][1] + 0.2))) for c in G.COVERS if c["kind"] == "treebox"):
                continue
            t, s = rng.uniform(0, TAU), rng.uniform(0.028, 0.05)
            K.stone()
            K.put("leaf" if rng.random() < 0.35 else m, [(x + s * k * math.cos(t + e), z + s * k * math.sin(t + e), 0.032 + 0.006 * (e == 0)) for e, k in ((0, 1), (1.57, 0.55), (3.14, 1), (4.71, 0.55))], [(0, 1, 2, 3)])
    K.zone = ""
    print("GROWTH", count, "tufts")


def dress():
    """Everything that breaks the skyline: outer trees and palms, the cables, and fiesta bunting between real hooks."""
    import surroundings as S
    for x, z, h, r, s, kind in ((-45.4, 26, 10, 3.8, 1, "rain"), (-46, 12, 11, 4.6, 3, "rain"), (47, 20, 12, 3.8, 4, "narra"), (-35.6, 42.5, 9.5, 3.8, 2, "flame"),
                             (46, -26, 11, 3.6, 6, "talisay"), (14, 49.4, 11.5, 3.5, 7, "narra"), (-8, -46, 10, 4.2, 8, "rain")):
        tree(x, z, h, r, s, kind, thick=0.32)
        K.turned(KINDS[kind]["bark"], (x, z), [(0.55, -2.45), (0.50, -0.6), (0.42, 0.12)], 12)   # the ground out there lies 2.3 m lower
    for x, z, h, s in ((-35.6, 37.4, 8, 1), (-33.8, 36.4, 9.5, 2), (-18.4, 36.6, 10.4, 3), (47, -8, 13, 5)):
        S.palm(x, z, h, s)
        K.turned("hardwood", (x, z), [(0.34, -2.45), (0.24, -0.6)], 12)
    for n, c in enumerate(CLIMBERS):
        climber(*c, n + 1)
    growth()
    cables()
    piece("bunting")
    for n, (a, b, y) in enumerate((((-26.2, -9), (-33, -11.5), 6.4), ((-27, 0), (-34.3, 0.5), 5.9), ((-16.4, -10), (-11.6, -10), 5.8), ((-16.9, -13), (-12.2, -13.5), 6.2))):
        K.zone = f"b{n}"
        L = math.dist(a, b)
        sag = L / 13
        k = round(L / 0.36)
        at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, y - sag * 4 * t * (1 - t))
        C.pipe("cable", [at(i / 14) for i in range(15)], 0.006, 4)
        u = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        rng = random.Random(n)
        for i in range(1, k):  # cut-paper flags curl a little, each its own way
            p = Vector(at(i / k))
            out = Vector((-u.y, u.x, 0)) * rng.uniform(-0.09, 0.09)
            K.stone()
            q = [p - u * 0.12, p + u * 0.12, p + u * 0.10 + out * 0.6 - Vector((0, 0, 0.17)), p + out - Vector((0, 0, 0.30)), p - u * 0.10 + out * 0.6 - Vector((0, 0, 0.17))]
            for g in (1, -1):
                K.face(("bd_red", "bd_yellow", "bd_white", "bd_blue")[i % 4], [tuple(v) for v in q], (-u.y * g, u.x * g, 0))
    K.zone = ""


# Things people trade from -------------------------------------------------------------
def cup(m, w, u, y, d, r, h, n=12, lip=0.012):
    """An open pot or tub that stands on a surface."""
    K.turned(m, w.at(u, d), [(r * 0.78, y), (r * 0.95, y + h * 0.3), (r, y + h - lip), (r + lip, y + h - lip), (r + lip, y + h), (r - 0.012, y + h), (r - 0.03, y + h * 0.75), (0.0, y + h * 0.75)], n)


def cart(c):
    """A fishball kariton at work: bicycle wheels, a boarded body, a wok of hot oil on its burner, sauces, sticks, prices, and the big umbrella."""
    piece("cart")
    K.zone = c["id"]
    c = {**c, "center": (c["center"][0] - 0.06, c["center"][1]), "size": (c["size"][0] - 0.12, c["size"][1] - 0.10)}   # it stands off the shop wall
    s = Spot(c)
    W, D = c["size"]
    top = c["top"]
    x, l = W / 2, D / 2
    s.box("crate", -x + 0.14, x - 0.14, -l + 0.12, l - 0.12, 0.20, top - 0.05, 0.02)
    s.box("iron", -x + 0.10, x - 0.10, -l + 0.08, l - 0.08, 0.13, 0.21, 0.01)
    for sx in (-1, 1):
        w = s.wall(sx * (x - 0.13), -l + 0.12, sx * (x - 0.13), l - 0.12, (sx, 0))
        for k in range(3):
            w.block("bd_red", 0, w.len, 0.23 + 0.185 * k, 0.405 + 0.185 * k, 0, 0.022, 0.008)
        w.block("bd_yellow", 0.62, w.len - 0.62, 0.32, 0.70, 0.022, 0.034, 0.008)
        bike_wheel(w, 0.42, 0.33, 0.32, 0.075)
        bike_wheel(w, w.len - 0.42, 0.33, 0.32, 0.075)
    for sl in (-1, 1):
        w = s.wall(-x + 0.14, sl * (l - 0.12), x - 0.14, sl * (l - 0.12), (0, sl))
        w.block("crate", 0.02, w.len - 0.02, 0.24, 0.76, 0, 0.02, 0.01)
        K.piece("signs")
        N.art(w, [(0.06, 0.30), (w.len - 0.06, 0.30), (w.len - 0.06, 0.70), (0.06, 0.70)], N.ONES["kariton"], 0.06, w.len - 0.06, 0.30, 0.70, 0.026)
        K.piece("cart")
    C.pipe("steel", [s.p(-x + 0.25, -l + 0.10, 0.70), s.p(-x + 0.25, -l + 0.02, 0.74), s.p(-x + 0.40, -l - 0.05, 0.76), s.p(x - 0.40, -l - 0.05, 0.76), s.p(x - 0.25, -l + 0.02, 0.74), s.p(x - 0.25, -l + 0.10, 0.70)], 0.018, 8)
    p = C.round_poly(G.ccw(G.rect(c["center"], (W, D), c.get("yaw", 0))), 0.06, 3)
    K.band("steel", p, [True] * len(p), [(-0.10, top - 0.06), (0.0, top - 0.055), (0.012, top - 0.04), (0.012, top - 0.012), (0.0, top), (-0.10, top)])
    K.prism("steel", G.offset(p, [-0.02] * len(p)), top - 0.03, top - 0.004)
    w = s.wall(-x, -l, -x, l, (-1, 0))
    K.turned("iron", w.at(0.62, -0.62), [(0.30, top - 0.01), (0.31, top + 0.02), (0.29, top + 0.03), (0.27, top + 0.02), (0.15, top - 0.0), (0.0, top - 0.003)], 20)
    for k, m in enumerate(("bd_brown", "bd_red", "bd_orange")):
        cup("glass", w, 1.28 + 0.20 * k, top - 0.004, -0.30, 0.07, 0.13)
        K.turned(m, w.at(1.28 + 0.20 * k, -0.30), [(0.058, top), (0.058, top + 0.085), (0.0, top + 0.09)], 12)
    # The wok is full: oil, fishballs and flat kikiam, with a skimmer resting on the rim
    rng = random.Random(41)
    wok = w.at(0.62, -0.62)
    K.turned("iron", wok, [(0.24, top - 0.004), (0.25, top + 0.05), (0.24, top + 0.06)], 16)
    K.turned("steel", wok, [(0.20, top + 0.03), (0.30, top + 0.12), (0.345, top + 0.155), (0.35, top + 0.165), (0.335, top + 0.16), (0.30, top + 0.135)], 24, cap=False)
    K.turned("bd_orange", wok, [(0.315, top + 0.138), (0.0, top + 0.140)], 24)
    for k in range(26):
        r, a = 0.27 * math.sqrt(rng.random()), rng.uniform(0, TAU)
        c_, q = (wok[0] + r * math.cos(a), wok[1] + r * math.sin(a)), 0.027 if k % 4 else 0.034
        K.stone()
        K.turned("bd_tan" if k % 4 else "bd_brown", c_, [(q, top + 0.138), (q * 0.86, top + 0.138 + q * 0.5), (q * 0.45, top + 0.138 + q * 0.86), (0.0, top + 0.138 + q)], 8)
    for s_ in (-1, 1):
        C.pipe("iron", C.curve([w.p(0.62 + s_ * 0.34, top + 0.155, -0.68), w.p(0.62 + s_ * 0.42, top + 0.18, -0.62), w.p(0.62 + s_ * 0.34, top + 0.155, -0.56)], 4), 0.012, 6)
    C.pipe("steel", [w.p(0.70, top + 0.15, -0.55), w.p(0.92, top + 0.22, -0.40), w.p(1.10, top + 0.27, -0.28)], 0.008, 6)
    # Sticks in a tin, squeeze bottles, a napkin box, a stool stacked for the customer
    cup("bd_white", w, 1.02, top - 0.004, -0.92, 0.055, 0.11)
    for k in range(11):
        a = rng.uniform(0, TAU)
        w.bar("bd_tan", (1.02, top + 0.02, -0.92), (1.02 + 0.05 * math.cos(a), top + 0.25, -0.92 + 0.05 * math.sin(a)), 0.0035, 4)
    for u, m in ((1.34, "bd_red"), (1.46, "bd_brown"), (1.58, "bd_white")):
        K.turned(m, w.at(u, -0.58), [(0.040, top - 0.004), (0.043, top + 0.02), (0.043, top + 0.13), (0.030, top + 0.155), (0.012, top + 0.165), (0.006, top + 0.215), (0.0, top + 0.216)], 12)
    stool = w.at(2.10, -0.42)
    K.turned("bd_red", stool, [(0.13, top - 0.003), (0.135, top + 0.015), (0.12, top + 0.03), (0.0, top + 0.031)], 16)
    for k in range(4):
        a = TAU * (k + 0.5) / 4
        K.tube("bd_red", (stool[0] + 0.10 * math.cos(a), stool[1] + 0.10 * math.sin(a), top + 0.02), (stool[0] + 0.145 * math.cos(a), stool[1] + 0.145 * math.sin(a), top + 0.30), 0.020, 8)
    ring = [(stool[0] + 0.128 * math.cos(TAU * k / 16), stool[1] + 0.128 * math.sin(TAU * k / 16), top + 0.17) for k in range(17)]
    C.pipe("bd_red", ring, 0.010, 6)
    # Gas bottle on the rear shelf with its hose, water bucket on a hook, prices on card
    end = s.wall(-x + 0.14, -(l - 0.12), x - 0.14, -(l - 0.12), (0, -1))
    g = end.at(end.len - 0.24, -0.10)
    K.turned("bd_blue", g, [(0.10, top + 0.0), (0.125, top + 0.02), (0.13, top + 0.06), (0.13, top + 0.24), (0.11, top + 0.31), (0.05, top + 0.345), (0.05, top + 0.36), (0.0, top + 0.361)], 16)
    K.turned("bd_blue", g, [(0.075, top + 0.33), (0.08, top + 0.345), (0.08, top + 0.42), (0.072, top + 0.42), (0.070, top + 0.335)], 14, cap=False)
    K.turned("silver", g, [(0.014, top + 0.355), (0.014, top + 0.40), (0.026, top + 0.402), (0.026, top + 0.42), (0.0, top + 0.421)], 8)
    C.pipe("bd_orange", C.curve([(g[0], g[1], top + 0.38), (*end.at(end.len - 0.55, -0.12), top + 0.22), (*w.at(0.62, -0.95), top + 0.03)], 6), 0.010, 6)
    pail = w.at(2.12, 0.015)
    K.turned("bd_yellow", pail, [(0.085, 0.36), (0.092, 0.37), (0.112, 0.58), (0.120, 0.585), (0.120, 0.60), (0.105, 0.60), (0.09, 0.40), (0.0, 0.40)], 16)
    C.pipe("silver", C.curve([w.p(2.02, 0.59, 0.015), w.p(2.12, 0.73, 0.0), w.p(2.22, 0.59, 0.015)], 5), 0.005, 5)
    # The umbrella: eight ribs, cloth that sags between them, four colours, a scalloped hem. Its rim clears a tall hero by half a metre
    ux, ul, R_, rim, tip = -0.28, -0.02, 1.00, 2.02, 2.50
    pole_ = s.at(ux, ul)
    K.tube("silver", (*pole_, 0.60), (*pole_, tip + 0.02), 0.020, 10)
    K.turned("bd_red", pole_, [(0.045, tip - 0.01), (0.05, tip + 0.01), (0.03, tip + 0.03), (0.014, tip + 0.05), (0.020, tip + 0.075), (0.0, tip + 0.10)], 10)
    tilt = lambda a: 0.05 * math.cos(a - 0.6)
    skin = lambda r, a, sag=0.0: (pole_[0] + R_ * r * math.cos(a), pole_[1] + R_ * r * math.sin(a), tip - (tip - rim) * (0.55 * r + 0.45 * r ** 2.4) - sag + tilt(a) * r)
    for i in range(8):
        m = ("bd_red", "bd_yellow", "bd_blue", "bd_white")[i % 4]
        a0, n = TAU * i / 8, 4
        K.stone()
        grid = [[skin(r, a0 + TAU / 8 * j / n, 0.05 * r * math.sin(math.pi * j / n)) for j in range(n + 1)] for r in (0.03, 0.36, 0.70, 1.0)]
        grid.append([(q[0] + 0.02 * math.cos(a0 + 0.4), q[1] + 0.02 * math.sin(a0 + 0.4), q[2] - 0.055 - 0.05 * math.sin(math.pi * ((j * 2 / n) % 1 if 0 < j < n else 0))) for j, q in enumerate(grid[-1])])
        for p0, p1 in zip(grid, grid[1:]):
            for j in range(n):
                q = [p0[j], p0[j + 1], p1[j + 1], p1[j]]
                K.put(m, q, [(3, 2, 1, 0)])
                K.put(m, [(v[0], v[1], v[2] - 0.006) for v in q], [(0, 1, 2, 3)])
        C.pipe("silver", [(v[0], v[1], v[2] - 0.012) for v in (skin(0.05, a0), skin(0.5, a0), skin(0.98, a0))], 0.006, 5)
        K.tube("silver", (*pole_, tip - 0.42), tuple(v - (0.014 if k == 2 else 0) for k, v in enumerate(skin(0.5, a0))), 0.005, 5)
    K.piece("signs")
    price = s.wall(-x - 0.005, -l + 0.12, -x - 0.005, l - 0.12, (-1, 0))
    N.art(price, [(1.22, 0.885), (1.72, 0.885), (1.72, 1.245), (1.22, 1.245)], N.ONES["presyo"], 1.22, 1.72, 0.885, 1.245, 0.012)
    K.piece("cart")
    for u in (1.24, 1.70):
        price.bar("crate", (u, top - 0.02, 0.0), (u, 1.25, 0.0), 0.010, 5)
    price.block("crate", 1.21, 1.73, 0.875, 1.255, -0.008, 0.006, 0, back=True)
    K.turned("steel", w.at(1.75, -0.95), [(0.20, top - 0.004), (0.215, top + 0.09), (0.225, top + 0.10), (0.12, top + 0.135), (0.02, top + 0.14), (0.025, top + 0.148), (0.0, top + 0.15)], 18)
    cup("bd_blue", w, 1.30, top - 0.004, -1.0, 0.12, 0.13)
    K.zone = ""


def bike_wheel(w, u, y, r, d):
    n = 22
    ring = lambda q, e: [w.p(u + q * math.cos(TAU * k / n), y + q * math.sin(TAU * k / n), e) for k in range(n)]
    C.skin("rubber", [ring(r - 0.035, d - 0.018), ring(r - 0.004, d - 0.018), ring(r, d), ring(r - 0.004, d + 0.018), ring(r - 0.035, d + 0.018), ring(r - 0.035, d - 0.018)], caps=(False, False))
    for k in range(10):
        a = TAU * k / 10
        w.bar("silver", (u + 0.02 * math.cos(a + 0.6), y + 0.02 * math.sin(a + 0.6), d + (0.02 if k % 2 else -0.02)), (u + (r - 0.03) * math.cos(a), y + (r - 0.03) * math.sin(a), d), 0.0045, 4)
    K.turned_out(w, "silver", u, y, d - 0.03, 0.03, 0.06, 10)


def counter(c):
    """A carinderia counter: tiled front with a rounded steel top, and today's pots with their lids on."""
    piece("cart")
    K.zone = c["id"]
    s = Spot(c)
    W, D = c["size"]
    top = c["top"]
    x, l = W / 2, D / 2
    p = C.round_poly(G.ccw(G.rect(c["center"], (W, D), c.get("yaw", 0))), 0.10, 4)
    n = len(p)
    K.prism("concrete", G.offset(p, [-0.09] * n), 0, top - 0.05)
    K.band("concrete", p, [True] * n, [(-0.10, 0), (-0.06, 0), (-0.06, 0.09), (-0.10, 0.09)])
    K.band("tile", p, [True] * n, [(-0.08, 0.09), (-0.02, 0.09), (-0.02, top - 0.12), (-0.08, top - 0.12)])
    K.band("bd_green", p, [True] * n, [(-0.03, 0.42), (-0.012, 0.425), (-0.012, 0.515), (-0.03, 0.52)])
    K.band("steel", p, [True] * n, [(-0.09, top - 0.13), (0.015, top - 0.115), (0.03, top - 0.09), (0.03, top - 0.025), (0.015, top), (-0.09, top)])
    K.prism("steel", G.offset(p, [-0.05] * n), top - 0.03, top - 0.002)
    w = s.wall(-x, -l, x, -l, (0, -1))
    for k, (r, h) in enumerate(((0.19, 0.105), (0.155, 0.09), (0.19, 0.11), (0.155, 0.09))):
        u = 0.36 + 0.42 * k
        q = w.at(u, -D / 2 + (0.05 if k % 2 else -0.05))
        K.turned("silver", q, [(r * 0.90, top - 0.003), (r, top + 0.02), (r, top + h), (r + 0.015, top + h), (r + 0.015, top + h + 0.008), (r * 0.6, top + h + 0.03), (0.02, top + h + 0.034), (0.024, top + 0.148), (0.0, top + 0.15)], 20)
        for g in (-1, 1):
            C.pipe("silver", [(q[0] + g * (r - 0.01), q[1] - 0.05, top + h * 0.62), (q[0] + g * (r + 0.035), q[1] - 0.035, top + h * 0.66), (q[0] + g * (r + 0.035), q[1] + 0.035, top + h * 0.66), (q[0] + g * (r - 0.01), q[1] + 0.05, top + h * 0.62)], 0.008, 5)
    for k in range(6):
        K.turned("bd_white", w.at(W - 0.22, -D / 2), [(0.05, top + 0.018 * k), (0.115, top + 0.018 * k + 0.014), (0.115, top + 0.018 * k + 0.018)], 18)
    K.zone = ""


def pylon(c):
    """The B Station totem: a tiled foot with a bench lip, a steel frame, a framed line map on every wide side and a lit head."""
    piece("booth")
    K.zone = "pylon"
    top = c["top"]
    base = G.ccw(c["poly"])
    p = C.round_poly(base, 0.12, 4)
    n = len(p)
    yes = [True] * n
    K.prism("concrete", G.offset(p, [-0.10] * n), 0, 3.9)
    K.band("concrete", p, yes, [(-0.10, 0), (0.03, 0), (0.03, 0.10), (0.0, 0.14), (-0.10, 0.15)])
    K.band("tile", p, yes, [(-0.10, 0.14), (0.0, 0.14), (0.0, 0.92), (-0.10, 0.92)])
    K.band("steel", p, yes, [(-0.10, 0.90), (0.035, 0.90), (0.06, 0.93), (0.06, 0.97), (0.035, 1.0), (-0.10, 1.02)])
    K.band("lrtblue", p, yes, [(-0.10, 1.0), (-0.06, 1.02), (-0.06, 3.66), (-0.10, 3.68)])
    K.band("lrtyellow", p, yes, [(-0.07, 3.28), (-0.045, 3.29), (-0.045, 3.41), (-0.07, 3.42)])
    K.band("steel", p, yes, [(-0.10, 3.64), (0.02, 3.66), (0.06, 3.72), (0.06, 3.84), (0.0, 3.92), (-0.10, 3.94)])
    q = C.round_poly(G.offset(base, [-0.10] * len(base)), 0.08, 4)   # rounded anew: shrinking the round corners would fold them
    K.band("steel", q, yes, [(-0.02, 3.9), (0.0, 3.92), (0.0, 4.06), (-0.02, 4.08)])
    head = [[(x, z, y) for x, z in G.offset(q, [o] * n)] for o, y in ((-0.05, 4.04), (0.02, 4.06), (0.045, 4.12), (0.045, top - 0.20), (0.02, top - 0.06), (-0.06, top))]
    mx, mz = sum(x for x, _ in q) / n, sum(z for _, z in q) / n
    head.append([(mx + (x - mx) * 0.7, mz + (z - mz) * 0.7, top) for x, z, _ in head[-1]])   # towards the middle: an offset this deep folds the round corners into spikes
    C.skin("lrtblue", head)
    K.band("lrtyellow", q, yes, [(0.045, 4.24), (0.06, 4.25), (0.06, 4.36), (0.045, 4.37)])
    for i in range(len(base)):
        w = Wall(base[i], base[(i + 1) % len(base)])
        if w.len < 0.9:
            continue
        a, b = 0.17, w.len - 0.17
        frame = N.outline(a, b, 1.22, 3.12, "round")
        w.slab("steel", frame, -0.07, -0.02, 0.012)
        w.slab("white", K.inset(frame, 0.045), -0.02, -0.012, 0.0)
        linemap(w, a + 0.09, b - 0.09, 1.34, 3.0, -0.009)
        for u in (w.len / 2 - 0.2, w.len / 2 + 0.2):  # hooded lamps wash the map at night
            w.block("steel", u - 0.05, u + 0.05, 3.15, 3.20, -0.06, 0.07, 0.01, back=True)
        K.piece("signs")
        N.art(w, [(0.05, 4.52), (w.len - 0.05, 4.52), (w.len - 0.05, 5.55), (0.05, 5.55)], N.ONES["tren"], 0.05, w.len - 0.05, 4.52, 5.55, -0.045)
        K.piece("booth")
    K.zone = ""


def linemap(w, a, b, y0, y1, d):
    """The line as a diagram: one blue route with real stops, a yellow transfer, a header bar. No fake small print."""
    w.strip("lrtblue", a, b, y1 - 0.20, y1, d)
    m = (a + b) / 2
    pts = [(m - 0.16, y0 + 0.08), (m - 0.16, y0 + 0.62), (m + 0.10, y0 + 0.88), (m + 0.10, y1 - 0.32)]
    for p, q in zip(pts, pts[1:]):
        k = math.dist(p, q)
        nx, ny = -(q[1] - p[1]) / k * 0.022, (q[0] - p[0]) / k * 0.022
        K.face("lrtblue", [w.p(p[0] + nx, p[1] + ny, d), w.p(p[0] - nx, p[1] - ny, d), w.p(q[0] - nx, q[1] - ny, d), w.p(q[0] + nx, q[1] + ny, d)], w.dir(0, 0, 1))
    stops = [(pts[0][0], pts[0][1] + 0.17 * k) for k in range(4)] + [(pts[2][0], pts[2][1] + 0.13 * k) for k in range(4)]
    for k, (u, y) in enumerate(stops):
        if y > pts[3][1] + 0.02:
            continue
        K.turned_out(w, "lrtyellow" if k == 5 else "steel", u, y, d, 0.045 if k == 5 else 0.032, 0.006, 14)
        w.strip("steel", u + 0.08, u + 0.08 + (0.20 if k % 3 else 0.14), y - 0.013, y + 0.013, d)


def pier(c):
    """Cast viaduct pier: the round shaft swells into its hammerhead without a break, as formwork makes it."""
    piece("lrt")
    K.zone = c["id"]
    (x, z), r = c["center"], c["radius"]
    K.turned("concrete", (x, z), [(r, 0), (r, 0.84), (r - 0.03, 0.90), (r - 0.14, 0.95), (r - 0.14, 1.0)], 28)
    for y, m in ((0.26, "lrtyellow"), (0.46, "iron"), (0.52, "lrtyellow")):
        K.turned(m, (x, z), [(r + 0.010, y), (r + 0.010, y + (0.2 if m != "iron" else 0.06))], 28, cap=False)
    s = r - 0.14
    rings = []
    for y, hw, hd, power, mx in ((0.95, s, s, 2, x), (1.9, s, s, 2, x), (2.9, s, s, 2, x), (3.7, s, s, 2, x), (4.15, s * 1.10, s * 1.02, 2.3, x), (4.55, s * 1.42, s * 1.04, 3.0, x * 0.8 + 28.5 * 0.2),
                                 (4.95, 2.05, 0.93, 4.5, x * 0.4 + 28.5 * 0.6), (5.30, 2.78, 0.93, 7, 28.5), (5.42, 2.94, 0.93, 9, 28.5), (5.92, 2.94, 0.93, 9, 28.5), (6.0, 2.86, 0.86, 9, 28.5)):
        rings.append([(mx + u, z + v, y) for u, v in C.oval(hw, hd, power, 32)])
    C.skin("concrete", rings)
    for y in (1.9, 2.9, 3.7):  # joints of the steel form
        K.turned("concrete", (x, z), [(s + 0.002, y - 0.02), (s + 0.012, y - 0.008), (s + 0.012, y + 0.008), (s + 0.002, y + 0.02)], 28, cap=False)
    for dx in (-1.9, 1.9):  # the girders rest on bearing blocks
        K.prism("concrete", G.rect((28.5 + dx, z), (0.7, 0.9)), 5.98, 6.07, 0.02)
    out = 1 if x < 28.5 else -1
    w = Wall((x - 0.5, z - s), (x + 0.5, z - s), outward=(0, -1))
    C.pipe("steel", [w.p(0.5, 0.98, 0.04), w.p(0.5, 4.2, 0.04), w.p(0.5, 4.5, 0.08), w.p(0.5, 5.2, 0.10)], 0.05, 10)
    for y in (1.4, 2.6, 3.8):
        w.block("steel", 0.40, 0.60, y - 0.025, y + 0.025, -0.02, 0.10, 0.008)
    K.zone = ""


def barrier(c):
    """Two precast road units: lifting slots, a scupper for rain, a pinned joint and two reflectors."""
    piece("booth")
    K.zone = "barrier"
    p = G.ccw(G.rect(c["center"], c["size"], c.get("yaw", 0)))
    w = max((Wall(p[i], p[(i + 1) % 4]) for i in range(4)), key=lambda q: q.len)
    d = min(c["size"])
    top = c["top"]
    half = [(0, 0), (0, 0.075), (-0.012, 0.09), (-0.16, 0.26), (-0.175, 0.29), (-0.225, top - 0.03), (-0.245, top)]
    prof = half + [(-d - q, y) for q, y in half[::-1]]
    for k in range(2):
        a, b = w.len * k / 2 + 0.02, w.len * (k + 1) / 2 - 0.02
        rings = [[w.p(u, y * f + (0 if y < 0.01 else 0.0), -d / 2 + (q + d / 2) * f) for q, y in prof] for u, f in ((a, 0.965), (a + 0.025, 1.0), (b - 0.025, 1.0), (b, 0.965))]
        C.skin("concrete", rings)
        for t in (0.22, 0.78):
            u = a + (b - a) * t
            for back in (0, 1):
                q = (lambda y, e: w.p(u + e, y, 0.004)) if not back else (lambda y, e: w.p(u + e, y, -d - 0.004))
                K.face("iron", [q(0.0, -0.13), q(0.0, 0.13), q(0.07, 0.10), q(0.07, -0.10)], w.dir(0, 0, -1 if back else 1))
        m = (a + b) / 2
        for g, off in ((1, 0.0), (-1, -d)):
            flat = [(m - 0.62, 0.36), (m + 0.62, 0.36), (m + 0.62, 0.60), (m - 0.62, 0.60)]
            depth = lambda y: (-0.175 - 0.05 * (y - 0.29) / (top - 0.32) + 0.004)
            at = lambda u, y: w.p(u, y, depth(y) if g > 0 else -d - depth(y))
            n = 7
            for j in range(n):  # worn chevrons
                u0, u1 = m - 0.62 + 1.24 * j / n, m - 0.62 + 1.24 * (j + 1) / n
                K.face("lrtyellow" if j % 2 == 0 else "iron", [at(u0, 0.36), at(u1, 0.36), at(min(u1 + 0.10, m + 0.62), 0.60), at(min(u0 + 0.10, m + 0.62), 0.60)], w.dir(0, 0, g))
    for y in (0.34, 0.58):
        w.bar("iron", (w.len / 2 - 0.05, y, -d / 2), (w.len / 2 + 0.05, y, -d / 2), 0.03, 8)
    K.zone = ""


def flower_stall(c):
    """A sampaguita seller's stall: stepped shelves, clay pots, buckets of cut stems and garlands on a rail. Nothing floats, nothing cuts through."""
    piece("flower_stall")
    K.zone = ""
    q = G.ccw(G.rect(c["center"], c["size"], c["yaw"]))
    rng = random.Random(4)
    K.prism("joinery", G.offset(q, [-0.10] * 4), 0, 0.60)
    K.prism("hardwood", G.offset(q, [-0.52] * 4), 0.6, 2.36)          # the shut cupboard behind the flowers
    K.prism("joinery", G.offset(q, [-0.01] * 4), 0.60, 0.66, 0.012)   # wide lower shelf
    K.prism("joinery", G.offset(q, [-0.31] * 4), 0.66, 1.06)
    K.prism("joinery", G.offset(q, [-0.27] * 4), 1.06, 1.11, 0.012)   # upper shelf
    for i in range(4):
        f = Wall(q[i], q[(i + 1) % 4])
        u = 0.03
        while u < f.len - 0.04:
            e = min(u + rng.uniform(0.17, 0.24), f.len - 0.03)
            f.block("joinery", u + 0.004, e - 0.004, 0.06, 0.60, -0.10, -0.04 + rng.uniform(-0.004, 0.004), 0.012)
            u = e
        f.block("hardwood", 0.0, f.len, 0.0, 0.07, -0.12, -0.02, 0.012)
        C.post("hardwood", *f.at(0.05, -0.05), 0.66, 2.36, 0.045)
        g = Wall(f.at(0.52, -0.52), f.at(f.len - 0.52, -0.52), outward=f.n)
        for k in range(2):  # raised panels on the cupboard
            a, b = g.len * k / 2 + 0.05, g.len * (k + 1) / 2 - 0.05
            g.block("joinery", a, b, 1.55, 2.25, 0, 0.02, 0.014)
        n = max(3, int((f.len - 0.36) / 0.33))
        for k in range(n):
            u = f.len * 0.5 + (k - (n - 1) / 2) * 0.33
            ctr = f.at(u, -0.155)
            if (k + i) % 3 == 1:   # tin bucket with cut stems
                K.turned("bucket", ctr, [(0.075, 0.66), (0.105, 0.86), (0.112, 0.865), (0.112, 0.88), (0.095, 0.88), (0.09, 0.84), (0.0, 0.84)], 14)
                stems(ctr, 0.84, rng, rng.choice(("petal", "petal_yellow", "petal_red")))
            else:
                K.turned("pot", ctr, [(0.07, 0.66), (0.10, 0.80), (0.118, 0.805), (0.118, 0.85), (0.10, 0.85), (0.095, 0.825), (0.0, 0.83)], 14)
                bush(ctr, 0.82, 0.135, rng, 3, ("petal_red", "petal", "petal_yellow")[(k + 2 * i) % 3])
        n = max(2, int((f.len - 0.80) / 0.30))
        for k in range(n):
            ctr = f.at(f.len * 0.5 + (k - (n - 1) / 2) * 0.30, -0.40)
            K.turned("pot", ctr, [(0.055, 1.11), (0.08, 1.21), (0.092, 1.215), (0.092, 1.245), (0.075, 1.245), (0.0, 1.235)], 12)
            bush(ctr, 1.23, 0.115, rng, 2, ("petal", "petal_red")[k % 2])
        f.bar("bronze", (0.05, 2.12, -0.05), (f.len - 0.05, 2.12, -0.05), 0.012, 6)
        for k in range(int(f.len / 0.30)):  # sampaguita garlands: beads of buds with a knot
            garland(f, 0.24 + 0.30 * k, 2.12, -0.05, rng)
    C.canopy(q, 2.32, 0.62, 0.34, 0.55, ["canvas"], 4)
    cap(c, 2.32 + 0.62, 0.55)


def cap(c, y, inset):
    """Boards close the top of a cloth roof, so no hole shows round the finial."""
    W, D = c["size"]
    q = G.ccw(G.rect(c["center"], (W - 2 * inset + 0.10, D - 2 * inset + 0.10), c.get("yaw", 0)))
    K.prism("hardwood", q, y - 0.05, y + 0.02, 0.012)
    K.prism("hardwood", G.offset(q, [-0.10] * 4), y + 0.02, y + 0.08, 0.02)
    K.turned("hardwood", c["center"], [(0.16, y + 0.07), (0.15, y + 0.11), (0.07, y + 0.15), (0.10, y + 0.20), (0.10, y + 0.24), (0.035, y + 0.31), (0.012, y + 0.40), (0.0, y + 0.41)], 14)


def stems(c, y, rng, m):
    K.stone()
    for k in range(7):
        a = TAU * k / 7 + rng.uniform(-0.3, 0.3)
        r = 0.055 if k % 2 else 0.105
        d = Vector((math.cos(a), math.sin(a), 0))
        p = Vector((c[0], c[1], y + (0.30 if k % 2 else 0.22) + rng.uniform(-0.02, 0.03))) + d * r
        K.tube("leaf", (c[0] + d.x * 0.03, c[1] + d.y * 0.03, y), tuple(p), 0.006, 4)
        blossom(m, p, d * 0.5 + Vector((0, 0, 1)), 0.055, "petal_yellow" if m != "petal_yellow" else "hardwood")
        leaf(Vector((c[0], c[1], y)) + d * 0.05, Vector((c[0], c[1], y + 0.14)) + d * 0.125, 0.022, (0, 0, 1))


def garland(f, u, y, d, rng):
    L = rng.uniform(0.20, 0.30)
    pts = [(-0.035, 0), (-0.05, -L * 0.45), (-0.02, -L * 0.92), (0.02, -L * 0.92), (0.05, -L * 0.45), (0.035, 0)]
    line = C.curve(pts, 3)
    C.pipe("petal", [f.p(u + a, y + b, d) for a, b in line], 0.014, 5)
    K.turned("petal_yellow", f.at(u, d), [(0.0, y - L - 0.06), (0.028, y - L - 0.02), (0.022, y - L + 0.02), (0.0, y - L + 0.04)], 7)
    f.bar("petal", (u, y - L - 0.05, d), (u, y - L - 0.13, d), 0.009, 4)


COVERS = {"pole": lambda c: pole(c, {"Post_Mid": 1.57, "Post_BSite": 0.0, "Post_BSpawn": 1.57}.get(c["id"], 0.0)), "farola": farola, "treebox": soil_box, "trunk": lambda c: None,
          "pier": pier, "barrier": barrier, "pylon": pylon, "cart": cart, "counter": counter}

"""Build the finished corner (Imprenta passage, A Site entrance, fountain) over the approved greybox.

Run: blender -b --factory-startup -P corner/build_corner.py
Writes build/corner.blend. The rest of the map stays as greybox so every view keeps its real surroundings.
"""
import json
import math
import random
import re
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit as K  # noqa: E402
import bridge as R  # noqa: E402
import sculpt as C  # noqa: E402
import signs as N  # noqa: E402
import smart as Smart  # noqa: E402
import look as L  # noqa: E402
import steps  # noqa: E402
import street as T  # noqa: E402
import surroundings as S  # noqa: E402
import lots as Y  # noqa: E402
from kit import G, Wall, piece  # noqa: E402

TAKEN = {"ForkA_Imprenta", "ForkA_Kiosko", "MidA_Core", "MidW_Sastreria", "W_Casa3", "W_Convento", "NA_Arcade",
         "Imprenta_Passage", "Zaguan", "Fountain_Basin", "Fountain_Core", "A_Cargo", "A_FlowerStall", "Azotea_StairWall", "Azotea_RailS", "Azotea_RailW",
         "Tranvia", "Jeepney", "Escolta_Planter", "Mid_Kiosko", "A_Bales", "Azotea_Aljibe", "Concourse_Machines", "Concourse_StairScreen"} | {c["id"] for c in G.SPEC["covers"] if c["kind"] in S.COVERS} | S.GUARDS
KEEP = ("Lintel", "Gantry", "E_TunnelRoof", "N_EsteroRail")  # small pieces that the greybox still draws
OUTER = {b["id"]: b for b in G.SPEC["buildings"] if b["id"] not in TAKEN and not b["id"].startswith(KEEP)}
TAKEN |= set(OUTER)
Y.reshape(OUTER)
SPEC = {k: {i["id"]: i for i in G.SPEC[k] if i["id"] in TAKEN} for k in ("buildings", "roofs", "covers")}
for key in SPEC:
    G.SPEC[key] = [i for i in G.SPEC[key] if i["id"] not in TAKEN]


# 1896 house ------------------------------------------------------------------
def spread(length, weights, margin):
    total = sum(weights)
    at, out = margin, []
    for w in weights:
        out.append((at, at + (length - 2 * margin) * w / total))
        at = out[-1][1]
    return out


def lower_floor(poly, flags, sill, bays, rng):
    n = len(poly)
    walls = []
    for i in range(n):
        cut = S.parts(Wall(poly[i], poly[(i + 1) % n]), K.zone, 1.2) if flags[i] else []
        for k, (w, ok) in enumerate(cut):
            if ok:
                walls.append((w, bays.get(i) if len(cut) == 1 else None, flags[i - 1] if k == 0 else False, flags[(i + 1) % n] if k == len(cut) - 1 else False))
            else:
                piece("house_lower")
                w.panel("plaster", [(0, 0), (w.len, 0), (w.len, sill), (0, sill)], [], 0)
    for w, own, left, right in walls:
        kinds = own or (["G", "D", "G", "D"][: max(1, round(w.len / 3.2))])
        margin = min(0.35, w.len * 0.12)
        cells = spread(w.len, [{"D": 1.0, "S": 1.35, "G": 0.95, "B": 0.6, "C": 1.7}[k] for k in kinds], margin)
        piece("house_lower")
        solid = []
        w.panel("plaster", [(0, 0), (margin, 0), (margin, sill), (0, sill)], [], 0)
        w.panel("plaster", [(w.len - margin, 0), (w.len, 0), (w.len, sill), (w.len - margin, sill)], [], 0)
        cut = 0.0
        for kind, (u0, u1) in zip(kinds, cells):
            m, size = (u0 + u1) / 2, u1 - u0
            box = [(u0, 0), (u1, 0), (u1, sill), (u0, sill)]
            if size < 1.1 or kind == "B":
                w.panel("plaster", box, [], 0)
                if size > 0.9:  # tuff shows where rain has washed the plaster off, low on the wall
                    for r in range(3):
                        a = m - size * 0.34 + rng.uniform(0, 0.15)
                        while a < m + size * (0.32 - 0.09 * r):
                            b = a + rng.uniform(0.32, 0.5)
                            w.block("adobe", a, b - 0.02, 0.62 + r * 0.27, 0.87 + r * 0.27, -0.02, 0.022 + rng.uniform(0, 0.012), 0.018)
                            a = b
                continue
            if kind in "DC":  # C is the tram depot gate: wide enough for a car and its axle boxes
                r, tall = (1.42, 0.55) if kind == "C" else (min(size * 0.33, 0.98),) * 2
                line = K.arch_line(m - r, m + r, 0, min(sill - 0.55, 2.95), rise=tall)
            elif kind == "S":
                r = min(size * 0.39, 1.55)
                line = K.arch_line(m - r, m + r, 0.92, min(sill - 0.6, 2.85), rise=0.42)
            else:
                r = min(size * 0.30, 0.78)
                line = K.arch_line(m - r, m + r, 1.12, min(sill - 0.65, 2.72), rise=0.2)
            top = max(q[1] for q in line)
            if kind in "DC":
                arch = line[1:] + line[:1]  # right foot, over the head, left foot
                w.panel("plaster", [(u0, 0)] + arch[::-1] + [(u1, 0), (u1, sill), (u0, sill)], [], 0)
                w.reveal("stone", arch, 0, -0.3, closed=False)
                K.plank_door(w, line, -0.2, rng)
                K.surround(w, m - r, m + r, 0, top, tall, rng)
                if kind == "D":
                    w.block("stone", m - r - 0.12, m + r + 0.12, 0, 0.05, -0.3, 0.1, 0.015)
                else:  # guard stones, so a hub never strikes the jamb
                    for e in (-1, 1):
                        K.turned("granite", w.at(m + e * (r + 0.10), 0.02), [(0.13, 0), (0.12, 0.35), (0.07, 0.52), (0.0, 0.56)], 12)
                solid.append((cut, m - r - 0.34))
                cut = m + r + 0.34
            else:
                w.panel("plaster", box, [line], 0)
                w.reveal("stone", line, 0, -0.32)
                if kind == "S":
                    w.panel("joinery", line, [], -0.34)
                else:
                    S.shutters(w, line, -0.24, rng)
                K.surround(w, m - r, m + r, line[0][1], top, 0.42 if kind == "S" else 0.2, rng, width=0.2)
                w.run("stone", m - r - 0.3, m + r + 0.3, [(-0.05, line[0][1] - 0.17), (0.09, line[0][1] - 0.17), (0.13, line[0][1] - 0.08), (0.13, line[0][1]), (-0.05, line[0][1])])
                if kind == "G":
                    K.grille(w, m - r, m + r, line[0][1], line, -0.05)
                else:
                    shop_window(w, m - r, m + r, line[0][1], top, rng)
        solid.append((cut, w.len))
        for a, b in solid:  # tuff plinth, block by block, stops at the doors
            for c in range(2):
                u = a
                while u < b - 0.05:
                    e = min(u + rng.uniform(0.42, 0.78), b)
                    if b - e < 0.25:
                        e = b
                    w.block("adobe", u + 0.006, e - 0.006, 0.285 * c + 0.004, 0.285 * (c + 1) - 0.004, -0.02, 0.065 + rng.uniform(-0.012, 0.012), 0.024)
                    u = e
            if b - a > 0.1:
                w.run("stone", a, b, [(-0.02, 0.57), (0.1, 0.57), (0.1, 0.62), (0.04, 0.68), (-0.02, 0.68)])
        for u, free in ((0.0, left), (w.len, right)):   # where two houses meet, a flat stone pier marks the party wall
            if not free and w.len > 1.2:
                a, b = (u, u + 0.17) if u == 0 else (u - 0.17, u)
                w.block("stone", a, b, 0.0, 0.70, -0.02, 0.11, 0.02)
                w.block("stone", a, b, 0.70, sill - 0.46, -0.02, 0.055, 0.02)
                w.block("stone", a, b, sill - 0.46, sill - 0.34, -0.02, 0.10, 0.025)
        k, y = 0, 0.68  # quoins climb the free corners
        while y < sill - 0.45:
            for u, s in ((0, 1), (w.len, -1)):
                if left if u == 0 else right:
                    q = 0.42 if (k + (u > 0)) % 2 else 0.27
                    w.block("stone", min(u, u + s * q), max(u, u + s * q), y + 0.006, y + 0.324, -0.02, 0.05, 0.022)
            y += 0.33
            k += 1


def shop_window(w, u0, u1, y0, y1, rng):
    """Print shop counter: type cases, a hand press in the shade, prints pinned to a line."""
    piece("print_shop")
    m = (u0 + u1) / 2
    w.block("hardwood", u0 + 0.02, u1 - 0.02, y0, y0 + 0.07, -0.33, 0.02, 0.02)
    for k in range(3):  # shutters slid aside
        w.block("joinery", u0 + 0.03 + 0.15 * k, u0 + 0.15 + 0.15 * k, y0 + 0.08, y1 - 0.38, -0.3 + 0.03 * k, -0.25 + 0.03 * k, 0.012)
    for s in (-0.32, 0.32):
        w.block("iron", m + 0.25 + s - 0.05, m + 0.25 + s + 0.05, y0 + 0.07, y1 - 0.42, -0.33, -0.24, 0.015)
    w.block("iron", m - 0.15, m + 0.65, y1 - 0.62, y1 - 0.46, -0.33, -0.22, 0.02)
    w.block("iron", m + 0.19, m + 0.31, y0 + 0.45, y1 - 0.5, -0.31, -0.24, 0.015)
    w.block("iron", m - 0.02, m + 0.52, y0 + 0.36, y0 + 0.46, -0.33, -0.2, 0.015)
    for k in range(3):
        w.block("paper", u0 + 0.55 + 0.02 * k, u0 + 0.9 + 0.02 * k, y0 + 0.08 + 0.04 * k, y0 + 0.115 + 0.04 * k, -0.28, -0.05 - 0.015 * k, 0.004)
    w.bar("iron", (u0, y1 - 0.3, -0.12), (u1, y1 - 0.3, -0.12), 0.008, 4)
    piece("house_lower")


def bracket(w, u, y, reach, h=0.55, t=0.13):
    """Carved support under the overhang: a scroll seen from the side."""
    d = reach
    w.run("hardwood", u - t / 2, u + t / 2, [(-0.02, y - h), (d * 0.18, y - h * 0.97), (d * 0.34, y - h * 0.80), (d * 0.38, y - h * 0.55), (d * 0.62, y - h * 0.46),
                                            (d * 0.86, y - h * 0.34), (d * 0.93, y - h * 0.14), (d * 0.93, y), (-0.02, y)])


def upper_floor(poly, flags, y0, y1, rng, want=2.35, open_share=0.45, base=True):
    """Timber gallery floor: posts, ventanillas, grooved sill, sliding capiz panels, calado tracery."""
    n = len(poly)
    h = y1 - y0
    s0, s1, t1 = y0 + 0.35 * h, y0 + 0.77 * h, y0 + 0.91 * h
    piece("house_upper")
    core = G.offset(poly, [-0.24 if f else 0 for f in flags])
    K.prism("dark", core, y0, y1)
    if base:
        K.band("hardwood", poly, flags, [(-0.24, y0), (0.02, y0), (0.06, y0 + 0.05), (0.06, y0 + 0.13), (0.02, y0 + 0.17), (-0.24, y0 + 0.17)])
    K.band("hardwood", poly, flags, [(-0.24, s0 - 0.13), (0.03, s0 - 0.13), (0.12, s0 - 0.07), (0.12, s0), (-0.24, s0)])
    K.band("hardwood", poly, flags, [(-0.24, s1), (0.05, s1), (0.05, s1 + 0.07), (0.02, s1 + 0.1), (-0.24, s1 + 0.1)])
    K.band("hardwood", poly, flags, [(-0.24, t1), (0.03, t1), (0.07, t1 + 0.05), (0.07, y1 - 0.09), (0.15, y1 - 0.03), (0.15, y1), (-0.24, y1)])

    def gallery(w, ok):
        if not ok:
            w.panel("joinery", [(0, y0), (w.len, y0), (w.len, y1), (0, y1)], [], -0.02)
            return
        k = max(1, round(w.len / want))
        cells = spread(w.len, [rng.uniform(0.92, 1.08) for _ in range(k)], 0.09)
        for u in [c[0] for c in cells] + [cells[-1][1]]:
            w.block("hardwood", u - 0.095, u + 0.095, y0 + 0.17, y1 - 0.09, -0.24, 0.045, 0.024)
            for y in (s0 + 0.04, s1 - 0.16):  # carved collars on the posts
                w.block("hardwood", u - 0.12, u + 0.12, y, y + 0.09, -0.05, 0.075, 0.02)
        for u0, u1 in cells:
            a, b = u0 + 0.095, u1 - 0.095
            if b - a < 0.45:
                w.block("joinery", a, b, y0 + 0.17, t1, -0.2, -0.08, 0.02)
                continue
            ventanilla(w, a, b, y0 + 0.17, s0 - 0.13, rng)
            capiz_window(w, a, b, s0, s1, rng, open_share)
            calado(w, a, b, s1 + 0.1, t1)

    for i in range(n):
        if not flags[i]:
            continue
        for w, ok in S.parts(Wall(poly[i], poly[(i + 1) % n]), K.zone, (y0 + y1) / 2):
            gallery(w, ok)


FAR = False  # houses players never stand beside keep the outline and drop the hidden edges


def cut(w, line, d0, d1):
    if FAR:
        w.panel("hardwood", line, [], d1)
    else:
        w.slab("hardwood", line, d0, d1, 0)


def ventanilla(w, a, b, y0, y1, rng):
    """Low vents behind flat carved balusters."""
    n = max(4, round((b - a) / 0.2))
    h = y1 - y0
    rng.random()
    w.panel("joinery", [(a, y0), (b, y0), (b, y1), (a, y1)], [], -0.12)
    for k in range(n):
        u = a + (b - a) * (k + 0.5) / n
        out = [(0.035, 0), (0.04, 0.12), (0.072, 0.32), (0.03, 0.58), (0.055, 0.8), (0.035, 1)]
        line = [(u + r, y0 + t * h) for r, t in out] + [(u - r, y0 + t * h) for r, t in out[::-1]]
        cut(w, line, -0.1, -0.03)


def capiz_window(w, a, b, y0, y1, rng, open_share):
    """Two or three sliding frames on a grooved sill, each a grid of small shell panes."""
    n = 3 if b - a > 2.1 else 2
    pw = (b - a) / n
    gone = rng.randrange(n) if rng.random() < open_share else None
    for k in range(n):
        u0, u1, d = a + pw * k, a + pw * (k + 1), -0.09 - 0.045 * (k % 2)
        if k == gone:  # this frame is slid behind its neighbour, so its wooden shutter is closed instead
            S.shutters(w, [(u0, y0), (u1, y0), (u1, y1), (u0, y1)], d - 0.05, rng)
            continue
        w.panel("capiz", [(u0, y0), (u1, y0), (u1, y1), (u0, y1)], [], d - 0.02)
        for x0, x1, z0, z1 in ((u0, u0 + 0.055, y0, y1), (u1 - 0.055, u1, y0, y1), (u0 + 0.055, u1 - 0.055, y0, y0 + 0.065), (u0 + 0.055, u1 - 0.055, y1 - 0.065, y1)):
            w.block("joinery", x0, x1, z0, z1, d - 0.03, d + 0.02, 0.01)
        cols, rows = max(3, round((pw - 0.11) / 0.17)), max(4, round((y1 - y0 - 0.13) / 0.19))
        for c in range(1, cols):
            u = u0 + 0.055 + (pw - 0.11) * c / cols
            w.strip("joinery", u - 0.012, u + 0.012, y0 + 0.065, y1 - 0.065, d - 0.012)
        for r in range(1, rows):
            y = y0 + 0.065 + (y1 - y0 - 0.13) * r / rows
            w.strip("joinery", u0 + 0.055, u1 - 0.055, y - 0.012, y + 0.012, d - 0.011)


def calado(w, a, b, y0, y1):
    """Fretwork over the windows: interlaced leaves cut from one board."""
    h = y1 - y0
    n = max(3, round((b - a) / (h * 1.05)))
    s = (b - a) / n
    for k in range(n):
        m, y = a + s * (k + 0.5), (y0 + y1) / 2
        for q in (0, 1, 2, 3):  # four pointed leaves around a bud
            t = math.pi / 4 + q * math.pi / 2
            c, e = math.cos(t), math.sin(t)
            L, g = min(s, h) * 0.66, min(s, h) * 0.17
            sx = s / min(s, h)
            sy = h / min(s, h)
            pt = lambda f, o: (m + (c * f * L - e * o * g) * sx * 0.98, y + (e * f * L + c * o * g) * sy * 0.98)
            cut(w, [pt(0.12, 0), pt(0.5, -1), pt(1.0, 0), pt(0.5, 1)], -0.1, -0.05)
        r = min(s, h) * 0.11
        w.slab("hardwood", [(m + r, y), (m, y + r), (m - r, y), (m, y - r)], -0.1, -0.02, 0.012)
        if k:
            w.block("hardwood", a + s * k - 0.013, a + s * k + 0.013, y0, y1, -0.1, -0.055, 0)


def party_wall(w, bid, sill, top, rng, floor):
    """The side towards a neighbour. Where the neighbour ends it is in plain view, so there it gets a boarded gable, shutters and a dressed foot."""
    def open_at(u, y):
        x, z = w.at(u, 0.35)
        return -41 < x < 43 and -41 < z < 45 and not any(i != bid and base < y < base + h and G.inside((x, z), q) for i, q, base, h in G.BLOCKS)
    steps = max(4, round(w.len / 0.2))
    for y0, y1, up in (((0.0, sill, False), (sill + 0.1, top, True))[floor],):
        run, runs = [], []
        for k in range(steps + 1):
            u = w.len * k / steps
            if open_at(min(max(u, 0.02), w.len - 0.02), y0 + 0.6):
                run.append(u)
            elif run:
                runs.append(run)
                run = []
        for r in runs + [run]:
            if len(r) < 2 or r[-1] - r[0] < 0.7:
                continue
            a, b = r[0], r[-1]
            m = (a + b) / 2
            if not up:
                piece("house_lower")
                w.block("adobe", a, b, 0.0, 0.62, -0.02, 0.07, 0.02)
                w.block("stone", a, b, 0.62, 0.74, -0.02, 0.10, 0.03)
                w.block("stone", a, b, y1 - 0.30, y1 - 0.02, -0.02, 0.09, 0.03)
                continue
            piece("house_upper")
            shut = b - a > 1.7
            half = min((b - a) / 2 - 0.45, 0.62)
            s0, s1 = y0 + 0.36 * (y1 - y0), y0 + 0.78 * (y1 - y0)
            u = a
            while u < b - 0.04:   # upright boards, lapped, cut by hand
                e = min(u + rng.uniform(0.20, 0.30), b)
                for h0, h1 in ((y0 + 0.16, s0 - 0.08), (s1 + 0.08, y1 - 0.14)) if shut and u < m + half and e > m - half else ((y0 + 0.16, y1 - 0.14),):
                    w.block("joinery", u + 0.005, e - 0.005, h0, h1, -0.02, 0.022 + rng.uniform(-0.005, 0.008), 0.010)
                u = e
            for h0, h1, d in ((y0, y0 + 0.17, 0.06), (y1 - 0.15, y1, 0.08)):
                w.block("hardwood", a, b, h0, h1, -0.02, d, 0.02)
            for e in (a + 0.08, b - 0.08):
                w.block("hardwood", e - 0.08, e + 0.08, y0 + 0.16, y1 - 0.14, -0.02, 0.055, 0.02)
            if shut:
                capiz_window(Wall(w.at(0, 0.15), w.at(w.len, 0.15), outward=w.n), m - half, m + half, s0, s1, rng, 0.0)   # a box window: it stands proud of the boards
                w.block("hardwood", m - half - 0.10, m + half + 0.10, s0 - 0.10, s0, -0.02, 0.20, 0.02)
                w.block("hardwood", m - half - 0.08, m + half + 0.08, s1, s1 + 0.10, -0.02, 0.20, 0.02)
                for e in (m - half - 0.05, m + half + 0.05):
                    w.block("hardwood", e - 0.05, e + 0.05, s0, s1, -0.02, 0.18, 0.015)


def house(bid, sill, jut, rise, seed, bays=None, floors=1, attic=0.0, open_share=0.45, roof=True, far=False):
    global FAR
    FAR = far
    K.zone = bid
    b = SPEC["buildings"][bid]
    poly, top = G.ccw(b["poly"]), b["top"]
    flags = G.exposed(poly, bid)
    rng = random.Random(seed)
    lower_floor(poly, flags, sill, bays or {}, rng)
    piece("house_lower")
    K.prism("plaster", G.offset(poly, [-0.36 if f else 0 for f in flags]), 0, sill)
    K.band("stone", poly, flags, [(-0.05, sill - 0.34), (0.05, sill - 0.34), (0.05, sill - 0.26), (0.13, sill - 0.2), (0.13, sill - 0.12), (0.2, sill - 0.05), (0.2, sill), (-0.05, sill)])
    piece("house_upper")
    upper = G.offset(poly, [jut if f else 0 for f in flags])
    K.prism("hardwood", upper, sill - 0.02, sill + 0.1)
    n = len(poly)
    for i in range(n):
        if flags[i]:
            w = Wall(poly[i], poly[(i + 1) % n])
            k = max(1, round(w.len / (2.0 if far else 1.3)))
            for q in range(k + 1):
                bracket(w, 0.12 + (w.len - 0.24) * q / k, sill, jut)
    y0, y1 = sill + 0.1, top - attic
    for f in range(floors):
        upper_floor(upper, flags, y0 + (y1 - y0) * f / floors, y0 + (y1 - y0) * (f + 1) / floors, rng, open_share=open_share)
    if attic:  # plain boarded frieze with vents: a calm band below the eave
        K.prism("hardwood", upper, y1, top)
        for i in range(n):
            if not flags[i]:
                continue
            w = Wall(upper[i], upper[(i + 1) % n])
            u = 0.0
            while u < w.len - 0.05:
                e = min(u + rng.uniform(0.2, 0.3), w.len)
                w.block("joinery", u + 0.006, e - 0.006, y1, top - 0.1, -0.02, 0.03 + rng.uniform(-0.006, 0.006), 0.012)
                u = e
    for i in range(n):
        if not flags[i]:
            party_wall(Wall(poly[i], poly[(i + 1) % n]), bid, sill, top, rng, 0)
            party_wall(Wall(upper[i], upper[(i + 1) % n]), bid, sill, top, rng, 1)
    if roof:
        piece("roof_1896")
        K.teja_roof(upper, top, rise, [0.85 if f else 0.1 for f in flags], rafters=True)
    if bid in N.TRADES:
        walls = sorted((Wall(poly[i], poly[(i + 1) % n]) for i in range(n) if flags[i]), key=lambda q: -q.len)
        if N.TRADES[bid]["make"] == "mural":  # the tram gate takes the middle of one wall, so the lettering goes on another
            walls = [w for w in walls if math.dist(w.at(w.len / 2, 0), T.LINE[0]) > 2]
        for w in walls[:2]:
            if w.len > 3:
                if N.TRADES[bid]["make"] == "mural":
                    m = min(w.len * 0.46, 2.3)
                    N.mural(w, w.len / 2 - m, w.len / 2 + m, sill - 0.62, sill - 0.12, N.TRADES[bid])
                else:
                    N.hanging(w, w.len * (0.62 if bid == "MidA_Core" else 0.24), 2.64, N.TRADES[bid])
    if bid in N.FACADES:
        w = max((Wall(upper[i], upper[(i + 1) % n]) for i in range(n) if flags[i]), key=lambda q: q.len)
        N.front(w, sill, N.FACADES[bid])
    if bid in N.FIGURES:
        w = max((Wall(poly[i], poly[(i + 1) % n]) for i in range(n) if flags[i]), key=lambda q: q.len)
        long = min(w.len * 0.62, 5.2) / 2 if bid in N.FACADES else 0   # beside the lettering, never before it
        N.figure(w, min(max(w.len * 0.72, w.len / 2 + long + 0.50), w.len - 0.45), 2.66, N.FIGURES[bid])
    return poly, upper, flags


# Imprenta --------------------------------------------------------------------
def passage():
    r = SPEC["roofs"]["Imprenta_Passage"]
    p = G.ccw(r["poly"])
    y, top = r["y"], r["top"]
    flags = [Wall(p[i], p[(i + 1) % 4]).len > 5.2 for i in range(4)]
    piece("house_upper")
    K.prism("hardwood", p, y - 0.02, y + 0.14)
    upper_floor(p, flags, y + 0.98, top, random.Random(5), want=1.85, open_share=0.7)
    piece("roof_1896")
    K.teja_roof(p, top, 1.7, [0.75 if f else 0.05 for f in flags], rafters=True)
    piece("house_upper")
    for i in range(4):
        if not flags[i]:
            continue
        w = Wall(p[i], p[(i + 1) % 4])
        w.block("hardwood", 0, w.len, y - 0.32, y + 0.02, -0.3, 0.05, 0.035, back=True)  # carrying beam
        u = 0.0
        while u < w.len - 0.05:  # boards behind the sign
            e = min(u + 0.26, w.len)
            w.block("joinery", u + 0.006, e - 0.006, y + 0.02, y + 0.98, -0.1, 0.0, 0.014)
            u = e
        for u, s in ((0.1, 1), (w.len - 0.1, -1)):  # knee braces frame the way through, above head height
            t = 0.17
            a, b = (u, 2.62), (u + s * 0.95, y - 0.3)
            w.slab("hardwood", [(a[0], a[1]), (a[0] + s * t, a[1]), (b[0] + s * t, b[1]), (b[0], b[1])], -0.22, 0.0, 0.03, back=True)
    south = min((i for i in range(4) if flags[i]), key=lambda i: p[i][1] + p[(i + 1) % 4][1])
    w = Wall(p[south], p[(south + 1) % 4])
    beams = Wall(p[south], p[south - 1], outward=w.u)
    for k in range(1, 5):  # ceiling joists and strings of drying prints
        z = -4.2 * k / 5
        w.block("hardwood", -0.4 if k > 2 else 0, w.len, y - 0.2, y, z - 0.07, z + 0.07, 0.02, back=True)
    sign(w, y)
    piece("print_shop")
    rng = random.Random(8)
    for d in (-1.25, -2.95):
        w.bar("iron", (0.2, y - 0.34, d), (w.len - 0.2, y - 0.34, d), 0.008, 4)
        u = 0.7
        while u < w.len - 0.9:
            q = rng.uniform(0.26, 0.36)
            if rng.random() < 0.8:
                f = rng.uniform(-0.03, 0.03)
                a, h = y - 0.34, rng.uniform(0.38, 0.44)
                for s in (1, -1):
                    K.face("paper", [w.p(u, a, d), w.p(u + q, a, d), w.p(u + q, a - h, d + f), w.p(u, a - h, d + f)], w.dir(0, 0, s))
            u += q + rng.uniform(0.07, 0.2)


def sign(w, y):
    """A carved hardwood board hung from iron straps: the focal point of A Short."""
    piece("imprenta_sign")
    h = 0.43
    width = N.width("IMPRENTA", "AbrilFatface") * h
    m = w.len / 2 + 0.42  # centred in the gap a player sees between the two overhangs
    a, b = m - width / 2 - 0.28, m + width / 2 + 0.28
    y0, y1 = y + 0.08, y + 0.86
    c = 0.16
    line = [(a + c, y0), (b - c, y0), (b, y0 + c), (b, y1 - c), (b - c, y1), (a + c, y1), (a, y1 - c), (a, y0 + c)]
    w.slab("hardwood", line, 0.0, 0.1, 0.03)
    inner = K.inset(line, 0.08)
    for i in range(8):  # raised gilt bead inside the edge
        K.ridge(w, "gilt", inner[i], inner[(i + 1) % 8], 0.035, 0.1, proud=0.012)
    N.write(w, "IMPRENTA", "AbrilFatface", m, (y0 + y1) / 2 - h / 2, h, 0.1, "gilt", "ink_black", 0.035)
    for u in (a + 0.42, b - 0.42):
        w.block("iron", u - 0.035, u + 0.035, y1 - 0.12, y1 + 0.14, 0.1, 0.125, 0.008)
        K.turned_out(w, "iron", u, y1 - 0.06, 0.12, 0.028, 0.03)


def lamp(w, u, y, reach=0.55):
    """Iron bracket lantern with capiz panes, hung above head height."""
    piece("lamp")
    w.block("iron", u - 0.05, u + 0.05, y - 0.1, y + 0.5, 0, 0.03, 0.01)
    pts = [(0.02, y + 0.42), (reach * 0.4, y + 0.56), (reach * 0.85, y + 0.5), (reach, y + 0.36)]
    for p, q in zip(pts, pts[1:]):
        w.bar("iron", (u, p[1], p[0]), (u, q[1], q[0]), 0.017, 5)
    c = w.at(u, reach)
    K.turned("iron", c, [(0.02, y + 0.36), (0.05, y + 0.3), (0.17, y + 0.2), (0.16, y + 0.17)], 6)
    K.turned("lampglow", c, [(0.10, y - 0.16), (0.145, y + 0.17)], 6)
    K.LAMPS.append(((c[0], y, c[1]), "FFB866", 4.5, 1.4))
    K.turned("iron", c, [(0.01, y - 0.25), (0.05, y - 0.2), (0.115, y - 0.17), (0.115, y - 0.14)], 6)
    for i in range(6):
        t = 2 * math.pi * i / 6
        K.tube("iron", (c[0] + 0.105 * math.cos(t), c[1] + 0.105 * math.sin(t), y - 0.16), (c[0] + 0.15 * math.cos(t), c[1] + 0.15 * math.sin(t), y + 0.17), 0.01, 4)


# Fountain --------------------------------------------------------------------
def fountain():
    """Eight-sided cream stone basin, a stem wrapped in anahaw leaves, two fluted bowls, a sampaguita bud on top."""
    basin, core = SPEC["covers"]["Fountain_Basin"], SPEC["covers"]["Fountain_Core"]
    c, R = basin["center"], basin["radius"]
    piece("fountain")
    K.prism("marble", G.ring(c, R + 0.13, 8), 0, 0.1, 0.03)
    oct_ = G.ring(c, R - 0.13, 8)
    side = [True] * 8
    K.band("marble", oct_, side, [(0.06, 0.1), (0.06, 0.2), (0.0, 0.27), (0.0, 0.6), (0.05, 0.66), (0.13, 0.7), (0.15, 0.76), (0.13, 0.83), (0.08, 0.85), (-0.24, 0.85), (-0.3, 0.8), (-0.32, 0.4)])
    for i in range(8):
        w = Wall(oct_[i], oct_[(i + 1) % 8])
        for u, s in ((0, 1), (w.len, -1)):  # folded pilaster on each corner
            w.block("marble", min(u, u + s * 0.17), max(u, u + s * 0.17), 0.22, 0.64, -0.02, 0.055, 0.02)
        a, b = 0.27, w.len - 0.27
        for x0, x1, y0, y1 in ((a, b, 0.3, 0.335), (a, b, 0.565, 0.6), (a, a + 0.035, 0.335, 0.565), (b - 0.035, b, 0.335, 0.565)):
            w.block("marble", x0, x1, y0, y1, -0.01, 0.03, 0.01)
        m = w.len / 2
        flower(w, m, 0.45, 0.095)
        for s in (-1, 1):  # sampaguita garland: leaves shrink towards the ends
            for k in range(4):
                x, r = m + s * (0.19 + 0.135 * k), 0.085 - 0.012 * k
                y = 0.45 + (0.022 if k % 2 else -0.022)
                w.slab("marble", [(x - s * r, y), (x, y - r * 0.55), (x + s * r * 1.1, y + (0.02 if k % 2 else -0.02)), (x, y + r * 0.55)], -0.01, 0.035, 0.022)
    K.prism("water", G.ring(c, R - 0.44, 8), 0.5, 0.66)
    top = core["top"]
    # Stem foot: eight lobes, then a bell of anahaw leaves carrying the great bowl.
    lobes = lambda n, amp: (lambda a, k, r: r * (1 + amp * abs(math.sin(a * n / 2)) - amp * 0.5))
    K.turned("marble", c, [(0.98, 0.5), (0.98, 0.72), (0.9, 0.8), (0.72, 0.86), (0.62, 0.96), (0.56, 1.1)], 32, lobes(8, 0.1))
    K.turned("marble", c, [(0.56, 1.08), (0.40, 1.12), (0.30, 1.2), (0.27, 1.32), (0.27, 1.6), (0.34, 1.74), (0.6, 1.82)], 32, lobes(8, 0.12))
    K.turned("marble", c, [(0.30, 1.27), (0.35, 1.29), (0.35, 1.34), (0.30, 1.36)], 24, cap=False)
    for k in range(8):
        anahaw(c, 2 * math.pi * k / 8, [(0.30, 1.3), (0.36, 1.45), (0.46, 1.6), (0.62, 1.73), (0.82, 1.79), (0.98, 1.74)], [0.03, 0.09, 0.17, 0.235, 0.22, 0.12], 0.02)
    # Great bowl: gadroons below, a rolled lip that dips where the water falls.
    gad = lambda a, k, r: r * (1 + (0.09 if 1 <= k <= 4 else 0.0) * (abs(math.cos(a * 12)) ** 0.6 - 0.5))
    K.turned("marble", c, [(0.5, 1.76), (0.78, 1.84), (1.08, 1.96), (1.25, 2.09), (1.31, 2.18)], 96, gad, cap=False)
    lip = lambda a, k, r: (r, 2.18 + (0.0, 0.03, 0.09, 0.12, 0.10, 0.02)[k] - 0.035 * max(0, math.cos(a * 8)) ** 6)
    K.turned("marble", c, [(1.31, 0), (1.38, 0), (1.40, 0), (1.35, 0), (1.29, 0), (1.22, 0)], 64, lip, cap=False)
    K.turned("water", c, [(1.24, 2.22), (0.02, 2.225)], 24)
    # Upper stem: a slim baluster with a leaf collar.
    K.turned("marble", c, [(0.42, 2.18), (0.42, 2.27), (0.3, 2.33), (0.22, 2.4), (0.27, 2.5), (0.29, 2.6), (0.2, 2.74), (0.17, 2.86), (0.24, 2.93)], 20)
    for k in range(6):
        anahaw(c, 2 * math.pi * k / 6, [(0.19, 2.56), (0.23, 2.68), (0.31, 2.79), (0.43, 2.87), (0.56, 2.86)], [0.02, 0.07, 0.13, 0.13, 0.06], 0.014)
    small = lambda a, k, r: r * (1 + (0.09 if 1 <= k <= 3 else 0.0) * (abs(math.cos(a * 8)) ** 0.6 - 0.5))
    K.turned("marble", c, [(0.2, 2.9), (0.45, 2.98), (0.68, 3.1), (0.76, 3.18), (0.80, 3.24), (0.78, 3.29), (0.72, 3.3), (0.68, 3.24)], 64, small, cap=False)
    K.turned("water", c, [(0.7, 3.26), (0.02, 3.265)], 16)
    # Sampaguita bud finial, kept above the spec's solid top because nobody can stand there.
    K.turned("marble", c, [(0.24, 3.22), (0.22, 3.32), (0.12, 3.4), (0.1, 3.5), (0.17, 3.56), (0.12, 3.6)], 16)
    bud = lambda a, k, r: r * (1 + 0.16 * (abs(math.cos(a * 2.5)) - 0.5) * min(k, 3) / 3)
    K.turned("marble", c, [(0.08, 3.58), (0.18, 3.68), (0.22, 3.8), (0.19, 3.94), (0.1, 4.06), (0.02, 4.14)], 30, bud)


def flower(w, u, y, r):
    for k in range(6):
        t = 2 * math.pi * k / 6
        c, s = math.cos(t), math.sin(t)
        pt = lambda f, o: (u + (c * f - s * o) * r, y + (s * f + c * o) * r)
        w.slab("marble", [pt(0.15, 0), pt(0.65, -0.34), pt(1.15, 0), pt(0.65, 0.34)], -0.01, 0.045, 0.018)
    K.turned_out(w, "marble", u, y, 0.03, r * 0.3, 0.035)


def anahaw(c, a, spine, widths, pleat):
    """A fan-palm leaf carved in deep pleats. It climbs the stem on a stalk, opens, and bends out under the bowl."""
    n = 8
    rows = []
    for k, ((r, y), wide) in enumerate(zip(spine, widths)):
        p, q = spine[max(k - 1, 0)], spine[min(k + 1, len(spine) - 1)]
        L = math.dist(p, q)
        nr, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L  # outward from the leaf's face
        row = []
        for i in range(n + 1):
            f = 2 * i / n - 1
            lift = (pleat if i % 2 else -pleat) * min(1, wide / max(widths) * 1.1) - 0.32 * wide * f * f
            slide = -0.30 * wide * f * f - (0.05 if k == len(spine) - 1 and i % 2 == 0 else 0)  # rounded, split tip
            tr, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            rr, yy, side = r + nr * lift + tr * slide, y + ny * lift + ty * slide, f * wide
            row.append((c[0] + rr * math.cos(a) - side * math.sin(a), c[1] + rr * math.sin(a) + side * math.cos(a), yy))
        rows.append(row)
    for p, q in zip(rows, rows[1:]):
        for i in range(n):
            K.face("marble", [p[i], p[i + 1], q[i + 1], q[i]], (math.cos(a), math.sin(a), -0.4))
            K.face("marble", [p[i], p[i + 1], q[i + 1], q[i]], (-math.cos(a), -math.sin(a), 0.4))


# Azotea, ground and cover ----------------------------------------------------
def azotea():
    """Terrace over A Hell: tuff retaining wall, wide dressed arch, turned stone balusters."""
    piece("azotea")
    rng = random.Random(21)
    w = Wall((-16.5, 21.2), (-16.5, 12.5))  # faces west, onto the site
    lo, hi = 21.2 - 18.5, 21.2 - 13.5
    for a, b in ((0.0, lo - 0.02), (hi + 0.02, w.len)):
        for r in range(10):
            y, u = 0.33 * r, a - (0.2 if r % 2 else 0)
            while u < b - 0.01:
                e = u + rng.uniform(0.5, 0.82)
                x0, x1 = max(u, a), min(e, b)
                if x1 - x0 > 0.06:
                    w.block("adobe", x0 + 0.005, x1 - 0.005, y + 0.005, y + 0.325, -0.02, 0.035 + rng.uniform(-0.012, 0.014), 0.022)
                u = e
    for u, s in ((lo, -1), (hi, 1)):  # portal jambs
        for k in range(8):
            q = 0.5 if k % 2 == 0 else 0.34
            w.block("stone", min(u, u + s * q), max(u, u + s * q), 0.34 * k + 0.006, 0.34 * (k + 1) - 0.006, -0.35, 0.085, 0.026)
    r, m, n = (hi - lo) / 2, (lo + hi) / 2, 15
    for k in range(n):  # flat arch: every wedge leans toward one centre
        f = lambda t: lo + (hi - lo) * t
        t0, t1 = k / n, (k + 1) / n
        lean = lambda t: (t - 0.5) * 0.55
        key = k == n // 2
        head = lambda t: 2.76 + 0.22 * math.sin(math.pi * t)
        up = 3.42 + (0.1 if key else 0)
        w.slab("stone", [(f(t0) + 0.006, head(t0)), (f(t1) - 0.006, head(t1)), (f(t1) + lean(t1) - 0.006, up), (f(t0) + lean(t0) + 0.006, up)], -0.35, 0.12 if key else 0.08, 0.024, back=True)
    w.run("stone", 0, w.len, [(-0.05, 3.42), (0.06, 3.42), (0.1, 3.5), (0.18, 3.56), (0.18, 3.68), (0.24, 3.74), (0.24, 3.8), (-0.05, 3.8)])
    for a, b, outer in (((-16.5, 12.5), (-6, 12.5), 1), ((-16.5, 20.6), (-16.5, 12.5), 1)):
        balustrade(a, b, rng)


def hell():
    """The room under the terrace: tuff below, lime wash above, three blind arches and heavy joists."""
    piece("azotea")
    rng = random.Random(41)
    for a, b, out in (((-16.4, 13.5), (-11.5, 13.5), (0, 1)), ((-11.5, 13.5), (-11.5, 18.5), (-1, 0)), ((-11.5, 18.5), (-16.4, 18.5), (0, -1))):
        w = Wall(a, b, outward=out)
        w.panel("plaster", [(0, 1.3), (w.len, 1.3), (w.len, 3.4), (0, 3.4)], [], 0.012)
        for r in range(4):
            u = -(0.3 if r % 2 else 0)
            while u < w.len - 0.01:
                e = u + rng.uniform(0.55, 0.85)
                if min(e, w.len) - max(u, 0) > 0.06:
                    w.block("adobe", max(u, 0) + 0.005, min(e, w.len) - 0.005, 0.33 * r + 0.005, 0.33 * (r + 1) - 0.005, -0.01, 0.035 + rng.uniform(-0.01, 0.012), 0.022)
                u = e
        w.run("stone", 0, w.len, [(-0.01, 1.32), (0.07, 1.32), (0.07, 1.39), (0.0, 1.46), (-0.01, 1.46)])
        if out == (-1, 0):
            for m in (0.95, 2.5, 4.05):
                line = K.arch_line(m - 0.5, m + 0.5, 1.62, 2.92, rise=0.5)
                w.panel("adobe", line, [], 0.02)
                K.surround(w, m - 0.5, m + 0.5, 1.62, 2.92, 0.5, rng, width=0.15, d=0.075)
    piece("house_upper")
    beam = Wall((-16.2, 13.5), (-11.5, 13.5), outward=(0, 1))
    for k in range(6):
        u = 0.35 + k * 0.82
        beam.block("hardwood", u - 0.09, u + 0.09, 3.12, 3.4, 0, 5.0, 0.02, back=True)


def stair_wall():
    """The wall that hides the Azotea stair. Tuff below, calm plaster above, one lit niche."""
    c = SPEC["covers"]["Azotea_StairWall"]
    p = G.ccw(c["poly"])
    piece("azotea")
    rng = random.Random(77)
    K.prism("plaster", G.offset(p, [-0.02] * 4), 0, 4.72)
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        for r in range(4 if w.len > 1 else 14):
            u = -(0.3 if r % 2 else 0)
            while u < w.len - 0.01:
                e = u + rng.uniform(0.55, 0.85)
                if min(e, w.len) - max(u, 0) > 0.06:
                    w.block("adobe", max(u, 0) + 0.005, min(e, w.len) - 0.005, 0.33 * r + 0.005, 0.33 * (r + 1) - 0.005, -0.02, 0.03 + rng.uniform(-0.01, 0.012), 0.022)
                u = e
        w.run("stone", 0, w.len, [(-0.05, 1.33), (0.06, 1.33), (0.06, 1.4), (0.0, 1.46), (-0.05, 1.46)])
        w.run("stone", -0.1, w.len + 0.1, [(-0.2, 4.6), (0.04, 4.6), (0.1, 4.7), (0.12, 4.86), (0.02, 5.0), (-0.2, 5.0)])
        if i == 0:
            for m in (1.0, 2.95, 4.9):
                line = K.arch_line(m - 0.52, m + 0.52, 1.75, 3.5, rise=0.52)
                w.panel("adobe", line, [], 0.004)
                K.surround(w, m - 0.52, m + 0.52, 1.75, 3.5, 0.52, rng, width=0.17, d=0.075)
                w.run("stone", m - 0.8, m + 0.8, [(-0.02, 1.6), (0.09, 1.6), (0.13, 1.68), (0.13, 1.75), (-0.02, 1.75)])
            for m in (1.97, 3.93):
                w.block("stone", m - 0.16, m + 0.16, 1.46, 4.6, -0.02, 0.05, 0.022)
            lamp(w, 2.95, 2.88, 0.42)
            piece("azotea")


def balustrade(a, b, rng):
    w = Wall(a, b)
    y = 3.8
    w.block("stone", 0, w.len, y, y + 0.12, -0.3, 0.0, 0.02, back=True)
    w.run("stone", -0.02, w.len + 0.02, [(-0.33, y + 0.73), (0.03, y + 0.73), (0.05, y + 0.77), (0.05, y + 0.82), (0.02, y + 0.85), (-0.32, y + 0.85), (-0.35, y + 0.82), (-0.35, y + 0.77)])
    k = max(1, round(w.len / 2.7))
    for q in range(k + 1):
        u = min(max(w.len * q / k, 0.17), w.len - 0.17)
        w.block("stone", u - 0.17, u + 0.17, y + 0.12, y + 0.73, -0.3, 0.0, 0.03, back=True)
    for q in range(k):
        u0, u1 = w.len * q / k + 0.17, w.len * (q + 1) / k - 0.17
        n = max(3, round((u1 - u0) / 0.27))
        for i in range(n):
            c = w.at(u0 + (u1 - u0) * (i + 0.5) / n, -0.15)
            K.turned("stone", c, [(0.085, y + 0.12), (0.085, y + 0.17), (0.05, y + 0.21), (0.1, y + 0.33), (0.095, y + 0.4), (0.045, y + 0.55), (0.05, y + 0.62), (0.085, y + 0.67), (0.085, y + 0.73)], 7, cap=False)


def paving():
    """Piedra china: worn granite slabs in courses, with rings around the fountain. Flat to one centimetre."""
    piece("paving_1896")
    rng = random.Random(33)
    c = SPEC["covers"]["Fountain_Basin"]["center"]
    for r0, r1, n in ((2.74, 3.4, 26), (3.42, 4.1, 30)):
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n + 0.006, 2 * math.pi * (i + 1) / n - 0.006
            for part in R.outside([(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]):   # none lies under the bridge
                tile(part, rng, "stone" if r0 < 3 else "granite")

    def field(x0, x1, z0, z1, ok, size=1.0, base=0.0, m="granite"):
        z, row = z0, 0
        while z < z1 - 0.05:
            inlay = row % 5 == 4   # a narrow band in a second stone gives a wide square its scale
            d = rng.uniform(0.62, 0.8) * size * (0.45 if inlay else 1)
            x = x0 - rng.uniform(0, 0.7)
            while x < x1:
                q = rng.uniform(0.8, 1.35) * size
                p = [(max(x, x0) + 0.01, z + 0.01), (min(x + q, x1) - 0.01, z + 0.01), (min(x + q, x1) - 0.01, min(z + d, z1) - 0.01), (max(x, x0) + 0.01, min(z + d, z1) - 0.01)]
                if p[1][0] - p[0][0] > 0.12 and any(ok(v) for v in p + [((p[0][0] + p[2][0]) / 2, (p[0][1] + p[2][1]) / 2)]):
                    for part in R.outside(p) if base < 1 else [p]:
                        tile(part, rng, {"slab": "granite", "granite": "stone"}.get(m, m) if inlay else m, base)
                x += q
            z += d
            row += 1
    solid = [q for i, q, base, _ in G.BLOCKS if base < 1]
    free = lambda v: not any(G.inside(v, q) for q in solid)
    away = lambda v: math.dist(v, c) > 4.12
    field(-35.5, -16.5, 8.2, 25, lambda v: free(v) and away(v))
    field(-30.8, -26.2, 4.6, 8.2, free)
    raised = [G.ccw(q["poly"]) for q in G.SPEC["platforms"]]
    open_ = lambda v: free(v) and not any(G.inside(v, q) for q in raised)   # no floor below a floor
    for x0, x1, z0, z1 in ((-16.5, -6, 12.5, 25), (-14.5, -6, 25, 33), (-35.5, -14.5, 31.9, 33)):
        field(x0, x1, z0, z1, open_)
    T.earth(free)
    piece("paving_1896")
    K.zone = "azotea"  # the terrace has its own floor, laid 3.8 m up
    for x0, x1, z0, z1 in ((-16.2, -6.3, 12.8, 20.0), (-16.2, -13.0, 20.0, 25.0)):
        field(x0, x1, z0, z1, lambda v: True, 1.1, 3.8)
    piece("paving_2026")
    K.zone = "concourse"  # the station deck: large terrazzo squares, and the yellow guide path that every Manila station has
    for x0, x1, z0, z1 in ((3.02, 15.48, 12.52, 19.98), (12.02, 15.48, 20.0, 23.38), (15.52, 18.98, 20.02, 24.98)):
        field(x0, x1, z0, z1, lambda v: True, 1.25, 3.8, "slab")
    piece("booth")
    for a, b in (((3.3, 13.9), (13.8, 13.9)), ((13.8, 13.9), (13.8, 22.9))):
        k = round(math.dist(a, b) / 0.42)
        for i in range(k):
            x, z = a[0] + (b[0] - a[0]) * (i + 0.5) / k, a[1] + (b[1] - a[1]) * (i + 0.5) / k
            K.stone()
            K.face("lrtyellow", [(x - 0.19, z - 0.19, 3.8135), (x + 0.19, z - 0.19, 3.8135), (x + 0.19, z + 0.19, 3.8135), (x - 0.19, z + 0.19, 3.8135)], (0, 0, 1))
    piece("paving_2026")
    for x0, x1, z0, z1 in ((13.5, 35, 8, 25), (-5, 5, -21, 0), (-6, 3, 0, 20)):  # squares that people walk on
        K.zone = f"new{x0}_{z0}"
        field(x0, x1, z0, z1, free, 1.5, 0.0, "slab")
    for x0, x1, z0, z1 in ((-6, 13.5, 20, 38), (-8.8, -6, 33, 38), (3, 13.5, 8, 20), (3, 20, 0, 8), (5, 20, -5, 0), (13.5, 31, 25, 34),
                           (35, 39.5, 15, 23.5), (20, 32.2, -26, -23), (6, 10, -31, -26)):  # yards, lanes and the eatery floor
        K.zone = f"new{x0}_{z0}"
        field(x0, x1, z0, z1, open_, 1.5, 0.0, "slab")
    roads(free)
    K.zone = ""


ROADS = ((7, 20, -26, -5), (20, 35, -23, -5), (20, 35, -5, 8), (-14, 6, -37, -21))


def roads(free):
    """Rolled asphalt is one sheet, without joints. Along the houses runs a poured concrete walk with a low kerb."""
    for x0, x1, z0, z1 in ROADS:
        K.zone = f"road{x0}_{z0}"
        nx, nz = round((x1 - x0) / 1.4), round((z1 - z0) / 1.4)
        K.stone()
        for i in range(nx):
            for j in range(nz):
                a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
                c, d = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
                p = [(a, c), (b, c), (b, d), (a, d)]
                if any(free(v) for v in p + [((a + b) / 2, (c + d) / 2)]):
                    K.face("asphalt", [(x, z, 0.006) for x, z in p], (0, 0, 1))
    here = lambda v: any(x0 < v[0] < x1 and z0 < v[1] < z1 for x0, x1, z0, z1 in ROADS)
    for bid, poly, base, _ in G.BLOCKS:
        if base > 0.1:
            continue
        q = G.ccw(poly)
        flags = G.exposed(q, bid)
        for i in range(len(q)):
            w = Wall(q[i], q[(i + 1) % len(q)])
            if not flags[i] or w.len < 1.6 or not here(w.at(w.len / 2, 0.5)):
                continue
            K.zone = "walk"
            n = max(1, round(w.len / 1.6))
            h = 0.022 + 0.004 * (i % 2)
            for k in range(n):
                u0, u1 = w.len * k / n, w.len * (k + 1) / n
                if here(w.at((u0 + u1) / 2, 0.95)) and free(w.at((u0 + u1) / 2, 0.95)):
                    w.block("slab", u0 + 0.006, u1 - 0.006, -0.05, h, -0.05, 0.82, 0.006)
                    w.block("concrete", u0 + 0.003, u1 - 0.003, -0.05, h + 0.002, 0.83, 0.98, 0.008)
    K.zone = "covers"
    for x, z in ((12.5, -17.5), (28.0, -14.5), (31.0, 2.6), (-4.5, -28.5)):  # cast manholes, one per street
        K.turned("iron", (x, z), [(0.42, 0.004), (0.42, 0.014), (0.36, 0.016), (0.355, 0.010), (0.32, 0.010), (0.315, 0.016), (0.02, 0.016)], 28)
        for a in range(8):
            t = math.pi * a / 4
            K.turned("iron", (x + 0.2 * math.cos(t), z + 0.2 * math.sin(t)), [(0.035, 0.014), (0.03, 0.021), (0.005, 0.021)], 8)


def tile(p, rng, m, base=0.0):
    K.stone()
    y = base + 0.006 + rng.uniform(0, 0.005)
    q = K.inset(p, 0.012) if len(p) == 4 else p
    K.face(m, [(x, z, y) for x, z in q], (0, 0, 1))
    for i in range(len(p)):
        j = (i + 1) % len(p)
        K.face(m, [(*p[i], base - 0.002), (*p[j], base - 0.002), (*q[j], y), (*q[i], y)], (p[i][0] + p[j][0] - p[0][0] - p[2][0], p[i][1] + p[j][1] - p[0][1] - p[2][1], 1.0))


def cargo():
    """Shipping crates off the river boats: framed sides, rope-worn corners, stacked by hand."""
    piece("cargo")
    c = SPEC["covers"]["A_Cargo"]
    (W, D), (x, z) = c["size"], c["center"]
    u = -W / 2
    for cw, hs in ((1.55, (1.3, 1.2)), (1.3, (0.9, 1.6)), (1.65, (1.45, 1.05)), (1.5, (1.0, 1.5))):
        y = 0.026   # on top of the bridge plates, never through them
        for h in hs:
            crate(x + u + cw / 2, z, cw - 0.085, D, y, h - 0.02 - (0.026 if y < 0.03 else 0))
            y = h
        u += cw
    c = SPEC["covers"]["A_Bales"]
    rng = random.Random(18)
    for k in range(5):   # five courses, each laid across the one below
        (W, D), (x, z), h = c["size"], c["center"], c["top"] / 5
        for s in (-1, 1):
            j = rng.uniform(-0.03, 0.03)
            if k % 2:
                bale((x + s * W / 4, z + j), W / 2 - 0.03, D - 0.12, h * k, h, 90, rng)
            else:
                bale((x + j * 0.5, z + s * D / 4), D / 2 - 0.05, W - 0.06, h * k, h, 0, rng)


def bale(at, w, d, y, h, turn, rng):
    """Pressed abaca for the river boats: a hard block of sacking that swells between its ropes."""
    f = Wall(*[(at[0] - math.cos(math.radians(turn)) * d / 2, at[1] - math.sin(math.radians(turn)) * d / 2), (at[0] + math.cos(math.radians(turn)) * d / 2, at[1] + math.sin(math.radians(turn)) * d / 2)])
    n = max(2, round(d / 0.45))   # ropes
    ring = lambda u, k, o=0.0: [f.p(u, y + h / 2 + b, a) for a, b in C.oval(w / 2 * k + o, h / 2 * k + o, 7, 12)]
    rows = [ring(0, 0.88), ring(0.03, 0.965)]
    for i in range(n):
        m, s = d * (i + 0.5) / n, d / n / 2
        rows += [ring(m - 0.022, 0.955), ring(m + 0.022, 0.955)] + ([ring(m + s, rng.uniform(0.985, 1.0))] if i < n - 1 else [])
    K.stone()
    C.skin("jute", rows + [ring(d - 0.03, 0.965), ring(d, 0.88)])
    for i in range(n):
        q = ring(d * (i + 0.5) / n, 0.955, 0.006)
        C.pipe("hardwood", q + q[:1], 0.014, 4)


def crate(x, z, w, d, y, h):
    p = G.rect((x, z), (w - 0.07, d - 0.07))
    K.prism("crate", p, y, y + h, 0.02)
    q = G.rect((x, z), (w - 0.07, d - 0.07))
    for i in range(4):
        f = Wall(q[i], q[(i + 1) % 4])
        n = max(3, round(h / 0.24))
        for k in range(1, n):
            f.block("iron", 0.12, f.len - 0.12, y + h * k / n - 0.006, y + h * k / n + 0.006, -0.01, 0.002, 0)
        for a, b, y0, y1 in ((0, 0.13, y, y + h), (f.len - 0.13, f.len, y, y + h), (0.13, f.len - 0.13, y, y + 0.13), (0.13, f.len - 0.13, y + h - 0.13, y + h)):
            f.block("crate", a, b, y0 + 0.004, y1 - 0.004, 0, 0.035, 0.012)
        for u in (0.0, f.len):  # corner irons and nails
            for v in (y + 0.02, y + h - 0.18):
                a, b = (0.0, 0.15) if u == 0 else (f.len - 0.15, f.len)
                f.slab("iron", [(a, v), (b, v), (b, v + 0.05), (a + 0.05, v + 0.16), (a, v + 0.16)] if u == 0 else [(a, v), (b, v), (b, v + 0.16), (b - 0.05, v + 0.16), (a, v + 0.05)], 0.034, 0.042, 0)
                K.turned_out(f, "iron", (a + b) / 2, v + 0.028, 0.042, 0.011, 0.007, 6)
        t = 0.055
        a, b = (0.15, y + 0.15), (f.len - 0.15, y + h - 0.15)
        k = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / k * t, (b[0] - a[0]) / k * t
        f.slab("crate", [(a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny), (b[0] + nx, b[1] + ny), (a[0] + nx, a[1] + ny)], 0, 0.028, 0.01)


def arcade():
    """Cloister that closes the site to the north, low enough to show the church."""
    b = SPEC["buildings"]["NA_Arcade"]
    p = G.ccw(b["poly"])
    piece("azotea")
    K.prism("plaster", G.offset(p, [-0.45] * 4), 0, b["top"])
    for i in range(4):
        w = Wall(p[i], p[(i + 1) % 4])
        rng = random.Random(60 + i)
        n = max(1, round(w.len / 2.9))
        for k in range(n):
            u0, u1 = w.len * k / n, w.len * (k + 1) / n
            m, r = (u0 + u1) / 2, min((u1 - u0) * 0.34, 1.0)
            if w.len < 3:
                w.panel("plaster", [(u0, 0), (u1, 0), (u1, 3.9), (u0, 3.9)], [], 0)
                continue
            line = K.arch_line(m - r, m + r, 0, 3.05, rise=r)
            arch = line[1:] + line[:1]
            w.panel("plaster", [(u0, 0)] + arch[::-1] + [(u1, 0), (u1, 3.9), (u0, 3.9)], [], 0)
            w.reveal("stone", arch, 0, -0.42, closed=False)
            S.blocked(w, line, -0.42, ("cargo", "door", "sacks", "boards", "door", "cargo")[k % 6], rng)
            K.surround(w, m - r, m + r, 0, 3.05, r, rng, width=0.2)
        for k in range(n + 1):
            u = min(max(w.len * k / n, 0.14), w.len - 0.14)
            w.block("stone", u - 0.14, u + 0.14, 0, 3.62, -0.02, 0.085, 0.025)
            w.block("stone", u - 0.19, u + 0.19, 0, 0.5, -0.02, 0.11, 0.03)
        w.run("stone", 0, w.len, [(-0.45, 3.62), (0.05, 3.62), (0.1, 3.72), (0.16, 3.8), (0.24, 3.86), (0.24, 3.98), (-0.45, 3.98)])
        w.block("plaster", 0, w.len, 3.98, b["top"] - 0.1, -0.45, 0.02, 0.01)
        w.run("stone", 0, w.len, [(-0.5, b["top"] - 0.1), (0.07, b["top"] - 0.1), (0.07, b["top"] - 0.03), (0.02, b["top"]), (-0.5, b["top"])])


def zaguan():
    r = SPEC["roofs"]["Zaguan"]
    p = G.ccw(r["poly"])
    piece("house_upper")
    K.prism("hardwood", p, r["y"], r["y"] + 0.14)
    flags = [G.inside(((p[i][0] + p[(i + 1) % 4][0]) / 2 + dx, (p[i][1] + p[(i + 1) % 4][1]) / 2), p) is False and abs(p[i][0] - p[(i + 1) % 4][0]) < 1.0 for i, dx in zip(range(4), (0.0,) * 4)]
    flags = [abs(p[i][0] - p[(i + 1) % 4][0]) < 1.0 for i in range(4)]
    upper_floor(p, flags, r["y"] + 0.14, r["top"], random.Random(12))
    piece("roof_1896")
    K.teja_roof(p, r["top"], 1.3, [0.5 if f else 0.05 for f in flags], rafters=True)


# Output ----------------------------------------------------------------------
def make():
    import time
    t0 = time.time()
    for key, (v, f) in K.parts.items():
        name, m = key
        v, f, stones = Smart.weld(v, f, K.groups[key])
        me = bpy.data.meshes.new(f"{name}__{m}")
        me.from_pydata(v, [], f)
        if me.validate():
            raise ValueError(f"Broken faces in {key}")
        me.update()
        L.dress(me, m, stones)
        ob = bpy.data.objects.new(f"V10_{name}__{m}", me)
        bpy.context.scene.collection.objects.link(ob)
        me.materials.append(L.material(L.name_for(m, name)))
    for ob in bpy.data.objects:  # the greybox around the corner: flat colours only, so it reads as unfinished
        if ob.name.startswith("GB_"):
            ob.data.materials.clear()
            L.dress(ob.data, "gb_" + ob.name[3:], [0] * len(ob.data.polygons))
            ob.data.materials.append(L.material("gb_" + ob.name[3:]))
    print("CLOCK meshes:", round(time.time() - t0))
    every = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("V10_", "GB_")) and "Col" in o.data.color_attributes]
    leaves = [o for o in every if Smart.CUT in o.name]
    every = [o for o in every if o not in leaves and not o.name.endswith("__aura")]   # light takes no shade and gives none
    Smart.paint(every, [not COOL.search(o.name) for o in every])
    Smart.foliage(leaves)
    every = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("V10_", "GB_"))]
    by = {}
    for o in every:
        key = o.name.split("__")[0].split("@")[0]
        by[key] = by.get(key, 0) + sum(len(q.vertices) - 2 for q in o.data.polygons)
    n = sum(by.values())
    print("BY KIND", dict(sorted(by.items(), key=lambda q: -q[1])))
    print("CORNER", n, "triangles after paint and clean-up,", sum(len(o.data.vertices) for o in every), "points")


COOL = re.compile(r"__(concrete|slab|chb|paint2?|rolap|tin|steel|tarp|plastic|white|tile|glass|silver|lrt\w+|bd_(white|blue|navy|cyan|green|black))$|GB_steel")


def depot(b):
    """The bodega wall that faces the street holds the tram gate, right where the rails begin."""
    q = G.ccw(b["poly"])
    n = len(q)
    i = min(range(n), key=lambda k: math.dist(T.LINE[0], ((q[k][0] + q[(k + 1) % n][0]) / 2, (q[k][1] + q[(k + 1) % n][1]) / 2)))
    return {i: ["G", "C", "G"]}


def main():
    house("ForkA_Imprenta", 3.9, 0.5, 2.3, 3, attic=1.35, bays={1: ["D", "G", "S"], 2: ["B", "D", "G"], 4: ["G", "D", "G"]})
    house("ForkA_Kiosko", 3.4, 0.45, 1.6, 6)
    house("MidA_Core", 3.5, 0.45, 2.2, 9)
    house("MidW_Sastreria", 3.8, 0.6, 2.2, 14, far=True)
    house("W_Casa3", 3.7, 0.65, 2.3, 17, far=True)
    house("W_Convento", 3.6, 0.5, 1.9, 23, far=True)
    global FAR
    FAR = False
    K.zone = ""
    passage()
    zaguan()
    for bid, i, u, y in (("ForkA_Imprenta", 1, 5.55, 2.88), ("ForkA_Imprenta", 4, 0.5, 2.88), ("W_Casa3", 3, 0.4, 2.88)):
        p = G.ccw(SPEC["buildings"][bid]["poly"])
        lamp(Wall(p[i], p[(i + 1) % len(p)]), u, y)
    fountain()
    azotea()
    hell()
    stair_wall()
    arcade()
    paving()
    cargo()
    S.aljibe(SPEC["covers"]["Azotea_Aljibe"])
    S.machines(SPEC["covers"]["Concourse_Machines"])
    S.stair_screen(SPEC["covers"]["Concourse_StairScreen"])
    T.flower_stall(SPEC["covers"]["A_FlowerStall"])
    for bid, b in OUTER.items():
        if b["era"] == "2026":
            S.shop(bid, b)
        elif b["era"] == "fork":
            S.civic(bid, b)
        elif b["top"] - 3.4 > 2.4 and min(math.dist(p, q) for p, q in zip(b["poly"], b["poly"][1:])) > 1:
            SPEC["buildings"][bid] = b
            house(bid, 3.4 if b["top"] < 7.5 else 3.8, 0.5, 2.1, sum(map(ord, bid)), far=True, bays=depot(b) if bid == "SW_Almacen" else None)
        else:
            K.zone = bid
            piece("house_lower")
            K.prism("plaster", b["poly"], 0, b["top"], 0.05)
    K.zone = ""
    Y.build()
    S.church()
    S.viaduct()
    T.tranvia(SPEC["covers"]["Tranvia"])
    S.jeepney(SPEC["covers"]["Jeepney"])
    T.planter(SPEC["covers"]["Escolta_Planter"])
    S.newsstand(SPEC["covers"]["Mid_Kiosko"])
    for c in SPEC["covers"].values():
        if c["kind"] in S.COVERS:
            S.COVERS[c["kind"]](c)
        elif c["id"] in S.GUARDS:
            S.guard(c)
    S.undercroft()
    S.stairs()
    S.eatery_sign()
    T.rails()
    S.vista()
    S.bridges()
    for site in G.SPEC["sites"].values():
        site["plants"] = {}  # the bridge plate marks the site now
    G.ground(); G.parts.pop("track", None)
    road = G.parts.pop("sign", ([], []))
    G.buildings()
    G.parts.pop("dark", None), G.parts.pop("hero", None)  # the greybox eatery sign, now a real one
    lintels = G.parts.pop("sign", ([], []))
    G.solid_steps = False
    G.platforms_and_stairs()
    for q in G.SPEC["stairs"]:
        stone = "stone" if q["era"] == "1896" else "concrete"
        for kind, face, _ in steps.flight(q["from"], q["to"], q["y0"], q["y1"], q["width"]):
            G.put(stone if kind == "nose" else "walk", face, [(0, 1, 2, 3)])
    G.put("steel", *G.parts.pop("sign"))  # the beam under the footbridge is structure, not a sign
    G.put("steel", *lintels)
    G.put("sign", *road)
    for item in G.SPEC["covers"]:
        G.cover(item)
    T.dress()
    G.make()
    R.open_ground()
    make()
    (G.HERE / "build/sign_sizes.json").write_text(json.dumps(sorted(N.SIZES), ensure_ascii=False), encoding="utf-8")
    (G.HERE / "corner/lamps.json").write_text('{"lamps": [\n' + ",\n".join("  " + json.dumps({"at": [round(v, 2) for v in p], "tint": c, "range": r, "power": q}) for p, c, r, q in K.LAMPS) + "\n]}\n", encoding="utf-8", newline="\n")
    (G.HERE / "build/pairs.json").write_text(json.dumps(sorted({(m, name.split("@")[1]) for name, m in K.parts if "@" in name})))
    (G.HERE / "build/fronts.json").write_text(json.dumps(S.F.BAYS))
    (G.HERE / "build/boards.json").write_text(json.dumps(S.N.PLACES))
    tris = K.triangles()
    by = {}
    for (name, _), n in tris.items():
        by[name] = by.get(name, 0) + n
    G.OUT.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(G.OUT / "corner.blend"), compress=True)
    print("CORNER", sum(by.values()), "triangles", dict(sorted(by.items(), key=lambda q: -q[1])))


if __name__ == "__main__":
    main()

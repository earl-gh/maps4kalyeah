"""Write what the bots and the HUD know about the map: places to stand, steps between them, who sees whom, zone names, holds, doors, plants,
spawns and the barriers of the Buy Phase. Run again after a change of the layout: python export_nav.py"""
import struct
from pathlib import Path

import numpy as np
from scipy.sparse.csgraph import dijkstra

import layout_core as lc
import simulate_bots as sb
from nav_solid import Solid

OUT = lc.HERE.parents[1] / "Assets/_Project/Maps/BRANCH_V10/Mvp/Branch.nav.bytes"
# the closed ends of both spawn areas: a line from wall to wall, metres
BARRIERS = [[(-11.7, -25.3), (-6.4, -25.3)], [(4.9, -26.2), (10.6, -26.2)], [(-3.4, 20.2), (1.9, 20.2)], [(-9.2, 26.6), (-9.2, 32.5)], [(8.3, 26.6), (8.3, 32.1)]]
NAMES = {"A Site": "Bridge A", "B Site": "Bridge B", "A Hell": "Under Azotea", "B Hell": "Under Concourse", "Attacker Spawn": "Breaker Spawn", "Defender Spawn": "Keeper Spawn"}


def text(s):
    b = s.encode()
    return struct.pack("<B", len(b)) + b


def main():
    spec = lc.load()
    sim = sb.Sim(spec)
    w, xz, y, n = sim.w, sim.xz, sim.y, len(sim.xz)
    near = w.nodes(np.column_stack([xz, y]))
    start, to = [0], []
    for k in range(0, n, 256):
        d = dijkstra(w.graph, directed=False, indices=near[k:k + 256], limit=2.6)[:, near]
        for i, row in enumerate(d):
            e = np.sqrt(((xz - xz[i + k]) ** 2).sum(1) + (y - y[i + k]) ** 2)
            j = np.flatnonzero(np.isfinite(row) & (row > 0) & (row <= e * 1.035 + .01) & (e < 2.3))
            to += list(j)
            start.append(len(to))
    start, to = Solid().open_steps(np.column_stack([xz[:, 0], y, xz[:, 1]]), start, to)
    at3 = np.column_stack([xz[:, 0], y, xz[:, 1]])
    free = np.flatnonzero(np.diff(start) > 0)

    def spot(i):
        """The place itself, or the nearest one on the same level where a hero fits."""
        if start[i] < start[i + 1]:
            return i
        k = free[np.argmin(((at3[free] - at3[i]) ** 2 * [1, 9, 1]).sum(1))]
        print("moved", at3[i], "to", at3[k])
        return k

    # every place belongs to the name that is the shortest walk away; the two sites are their own ground
    calls = spec["callouts"]
    at = [sim.node((c[1], c[2], 3.8) if c[0] in ("Azotea", "Concourse", "Mid Bridge") else c[1:3]) for c in calls]
    zone = np.argmin(sim.far[at], axis=0)
    for s in "AB":
        zone[lc.in_poly(xz, spec["sites"][s]["poly"]) & (y < 1)] = [c[0] for c in calls].index(s + " Site")
    b = struct.pack("<4sIII", b"KNV1", n, len(to), (n + 7) // 8)
    b += np.column_stack([xz[:, 0], y, xz[:, 1]]).astype("<f4").tobytes() + zone.astype("u1").tobytes()
    b += np.array(start, "<u4").tobytes() + np.array(to, "<u2").tobytes() + np.packbits(sim.table, axis=1, bitorder="little").tobytes()
    b += struct.pack("<B", len(calls)) + b"".join(text(NAMES.get(c[0], c[0])) for c in calls)
    for s in ("A", "B", "Mid"):
        b += struct.pack("<B", len(sim.of[s])) + b"".join(struct.pack("<H", spot(sim.holds[h])) for h in sim.of[s])
    for s in "AB":
        b += struct.pack("<B", 3) + b"".join(struct.pack("<H", spot(p)) for p in sim.plants[s])
        b += struct.pack("<B", len(sim.gates[s])) + b"".join(struct.pack("<H", spot(p)) for p in sim.gates[s])
        ways = sb.ROUTES[s]
        b += struct.pack("<B", len(ways))
        for name, route in ways.items():
            stops = [sim.node(p) for p in sb.stops(route)]
            b += struct.pack("<BB", sb.LIKES[name] * 2 // 1 if isinstance(sb.LIKES[name], int) else int(sb.LIKES[name] * 2), len(stops)) + b"".join(struct.pack("<H", spot(p)) for p in stops)
        poly = spec["sites"][s]["poly"]
        b += struct.pack("<B", len(poly)) + np.array(poly, "<f4").tobytes()
    for side in ("attackers", "defenders"):
        b += np.array([p[:2] for p in spec["spawns"][side]], "<f4").tobytes()
    b += struct.pack("<B", len(BARRIERS)) + np.array(BARRIERS, "<f4").tobytes()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(b)
    # the barriers must close: nobody walks from a spawn out of its area
    for side, goal in (("attackers", (-14, -15)), ("defenders", (-22, 29.5)), ("defenders", (-1.5, 15)), ("defenders", (20, 29.5))):
        block = np.zeros(w.graph.shape[0], bool)
        for p, q in np.array(BARRIERS, float):
            u = (q - p) / np.hypot(*(q - p))
            r = w.nav_xz - p
            block |= (np.abs(r[:, 0] * u[1] - r[:, 1] * u[0]) < .45) & (r @ u > 0) & (r @ u < np.hypot(*(q - p)))
        d = w.distances(spec["spawns"][side], block)[w.node(goal)]
        print(side, "to", goal, "closed" if not np.isfinite(d) else f"OPEN {d:.0f} m")
    print(n, "places", len(to), "steps", OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()

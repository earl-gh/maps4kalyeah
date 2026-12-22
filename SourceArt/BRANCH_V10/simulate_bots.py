"""Simple 5v5 bots on the greybox. They expose bad geometry, not true game balance.

Every round: attackers walk one play, defenders hold two on each site and one in Mid.
When two attackers are seen, defenders smoke the door, half fall back, and they retake together. Anyone who sees an enemy fires; the hit rate falls
with distance, moving targets are harder to hit and holding still helps the shooter.
Run: python simulate_bots.py [--rounds 1500] [--json out.json]
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import layout_core as lc

DT = 0.25
SPEED = 5.2
PLAYS = {
    "Fast hit A": ("A", [["A Long"], ["A Long"], ["A Long"], ["A Short"], ["A Short"]], 0),
    "Fast hit B": ("B", [["B Long"], ["B Long"], ["B Long"], ["B Short"], ["B Short"]], 0),
    "Mid split A": ("A", [["A Long"], ["A Long"], ["Mid", "Zaguan", "A Short"], ["Mid", "Bridge W"], ["Mid", "Bridge W"]], 2),
    "Mid split B": ("B", [["B Long"], ["B Long"], ["Mid", "Bridge E"], ["Mid", "Bridge E"], ["B Short"]], 2),
    "Underpass flank B": ("B", [["B Long"], ["B Short"], ["B Short"], ["Underpass"], ["Underpass"]], 1),
    "Late group A": ("A", [["A Long"], ["A Short"], ["A Short"], ["A Long"], ["A Short"]], 14),
    "Late group B": ("B", [["B Long"], ["B Short"], ["B Long"], ["B Long"], ["Underpass"]], 14),
}
# Every point a route must pass, so the shortest path cannot leave the lane it names.
VIA = {"A Long": [(-30.5, -8), (-28.5, 6.8)], "A Short": [(-14.2, -10), (-19, 7.4)], "Zaguan": [(-8.3, -4.4)], "Mid": [(0.5, 1.5)],
       "Bridge W": [(-10, 16, 3.8)], "Bridge E": [(10, 16, 3.8)], "B Long": [(31, -10), (25.2, 7)],
       "B Short": [(21.6, -12), (15.8, 8.2)], "Underpass": [(37.2, 7)]}


def stops(route):
    """Waypoints of a route. After Mid, a lane is joined at its site end only."""
    return [p for i, name in enumerate(route) for p in (VIA[name][-1:] if i else VIA[name])]


class Sim:
    def __init__(self, spec, seed=10):
        self.spec, self.w = spec, lc.World(spec)
        self.xz, self.y = self.w.sample_nodes(1.0)
        self.table = self.w.visibility(self.xz, self.y)
        self.rng = np.random.default_rng(seed)
        self.cache = {}

    def track(self, points):
        """Sample index at every time step along a route."""
        key = tuple(map(tuple, points))
        if key not in self.cache:
            pts = []
            for a, b in zip(points, points[1:]):
                pts += self.w.path(a, b)
            if not pts:
                raise ValueError(f"no route through {points}")
            p = np.array(pts, float)
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
            at = np.arange(0, s[-1] + SPEED * DT, SPEED * DT)
            q = np.column_stack([np.interp(at, s, p[:, i]) for i in range(3)])
            d = (np.hypot(q[:, None, 0] - self.xz[None, :, 0], q[:, None, 1] - self.xz[None, :, 1])
                 + 3 * np.abs(q[:, None, 2] - self.y[None]))
            self.cache[key] = d.argmin(1)
        return self.cache[key]

    def play(self, name, rounds):
        site, routes, wait = PLAYS[name]
        spec, rng = self.spec, self.rng
        plants = [tuple(p) for p in spec["sites"][site]["plants"].values()]
        holds = {s: [tuple(h["at"]) for h in spec["holds"] if h["site"] == s] for s in ("A", "B", "Mid")}
        names = {s: [h["id"] for h in spec["holds"] if h["site"] == s] for s in ("A", "B", "Mid")}
        gate = next(tuple(e["at"]) for e in spec["entrances"] if e["site"] == site and e["side"] == "defend")
        n = rounds
        plant = rng.integers(0, 3, n)
        T = int(100 / DT)
        pos = np.zeros((n, 10, T), np.int32)
        arrive = np.zeros((n, 10), int)
        hold_name = np.empty((n, 5), object)
        starts, homes = spec["spawns"]["attackers"], spec["spawns"]["defenders"]
        for r in range(n):
            goal = plants[plant[r]]
            for i, route in enumerate(routes):
                tr = self.track([tuple(starts[i])] + stops(route) + [goal])
                delay = int((rng.uniform(0, 1.5) + wait * (i > 1 if wait > 5 else 1) * rng.uniform(0.5, 1)) / DT)
                line = np.concatenate([np.full(delay, tr[0]), tr])[:T]
                pos[r, i, :len(line)] = line
                pos[r, i, len(line):] = line[-1]
                arrive[r, i] = len(line)
            other = "B" if site == "A" else "A"
            pick = [("Mid", rng.integers(len(holds["Mid"])))]
            pick += [(site, k) for k in rng.permutation(len(holds[site]))[:2]] + [(other, k) for k in rng.permutation(len(holds[other]))[:2]]
            for i, (s, k) in enumerate(pick):
                hold_name[r, i] = names[s][k]
                h = holds[s][k]
                home = min(homes, key=lambda q: abs(q[0] - h[0]))
                tr = self.track([tuple(home), h])
                pos[r, 5 + i, :len(tr)] = tr[:T]
                pos[r, 5 + i, len(tr):] = tr[-1]
                arrive[r, 5 + i] = len(tr)
        alive = np.ones((n, 10), bool)
        planted = np.full(n, -1)
        progress, defuse = np.zeros(n), np.zeros(n)
        result = np.zeros(n, int)
        called = np.full(n, 10 ** 6)
        kills, deaths, shots = {}, {}, np.zeros(len(self.xz))
        rows = np.arange(n)
        plant_node = np.array([self.track([starts[0], p])[-1] for p in plants])[plant]
        smoke = np.full((n, 2), -1)
        for r in range(n):  # two smokes on the strongest holds as the team arrives
            smoke[r] = rng.permutation(5)[:2]
        for t in range(T):
            live = result == 0
            if not live.any():
                break
            p = pos[:, :, t]
            still = arrive <= t
            A, D = p[:, :5], p[:, 5:]
            sees = self.table[A[:, :, None], D[:, None, :]] & alive[:, :5, None] & alive[:, None, 5:] & live[:, None, None]
            first = np.sort(arrive[:, :5], 1)[:, 0]
            smoked = (t > first - 6 / DT) & (t < first + 2 / DT)
            for q in range(2):
                sees[rows, :, smoke[:, q]] &= ~smoked[:, None]
            gap = np.hypot(self.xz[A][:, :, None, 0] - self.xz[D][:, None, :, 0], self.xz[A][:, :, None, 1] - self.xz[D][:, None, :, 1])
            rate = 0.75 / (1 + (gap / 16) ** 2) * DT
            pa = rate * np.where(still[:, :5, None], 1.25, 0.8) * np.where(still[:, None, 5:], 1, 0.8) * sees
            pd = rate * np.where(still[:, None, 5:], 1.25, 0.8) * np.where(still[:, :5, None], 1, 0.8) * sees
            pa /= np.maximum(sees.sum(2, keepdims=True), 1)
            pd /= np.maximum(sees.sum(1, keepdims=True), 1)
            hit_d = rng.random((n, 5)) < 1 - np.prod(1 - pa, 1)
            hit_a = rng.random((n, 5)) < 1 - np.prod(1 - pd, 2)
            for r, i in zip(*np.nonzero(hit_a & alive[:, :5])):
                share = pd[r, i] / pd[r, i].sum()
                j = rng.choice(5, p=share)
                if still[r, 5 + j] and planted[r] < 0 and (t < called[r] or hold_name[r, j] in names[site]):
                    kills[hold_name[r, j]] = kills.get(hold_name[r, j], 0) + 1
                shots[A[r, i]] += 1
            for r, j in zip(*np.nonzero(hit_d & alive[:, 5:])):
                if still[r, 5 + j] and planted[r] < 0 and (t < called[r] or hold_name[r, j] in names[site]):
                    deaths[hold_name[r, j]] = deaths.get(hold_name[r, j], 0) + 1
                shots[D[r, j]] += 1
            alive[:, :5] &= ~hit_a
            alive[:, 5:] &= ~hit_d
            # The call goes out two seconds after two attackers are seen, or on the plant.
            spotted = live & (called == 10 ** 6) & ((sees.any(2).sum(1) >= 2) | ((planted >= 0) & (planted == t - 1)))
            for r in np.flatnonzero(spotted):
                called[r] = t
                go = t + int(2 / DT)
                goal = plants[plant[r]]
                if planted[r] < 0:  # defender smoke: attackers not yet through the door wait
                    for i in range(5):
                        if alive[r, i] and arrive[r, i] - t > 3 / DT:
                            hold_on = int(rng.uniform(3, 6) / DT)
                            pos[r, i, t + hold_on:] = pos[r, i, t:T - hold_on].copy()
                            pos[r, i, t:t + hold_on] = pos[r, i, t]
                            arrive[r, i] += hold_on
                legs = {}
                for j in range(5):
                    if not alive[r, 5 + j] or go >= T:
                        continue
                    near = hold_name[r, j] in names[site]
                    if near and planted[r] < 0 and rng.random() < 0.5:
                        continue  # half hold their ground, half fall back
                    k = pos[r, 5 + j, go if near else t]
                    here = (*self.xz[k], self.y[k])
                    legs[j] = self.track([here, gate, goal] if near else [here, goal])
                together = max((len(v) for v in legs.values()), default=0)
                for j, tr in legs.items():  # everyone reaches the site at the same time
                    near = hold_name[r, j] in names[site]
                    seg = np.concatenate([tr[:len(tr) // 2], np.full(together - len(tr), tr[len(tr) // 2]), tr[len(tr) // 2:]]) \
                        if near else np.concatenate([np.full(together - len(tr), tr[0]), tr])
                    seg = seg[:T - go]
                    pos[r, 5 + j, go:] = seg[-1]
                    pos[r, 5 + j, go:go + len(seg)] = seg
                    arrive[r, 5 + j] = go + len(seg)
            on = (np.hypot(*(self.xz[A] - self.xz[plant_node][:, None]).transpose(2, 0, 1)) < 2) & alive[:, :5]
            quiet = ~sees.any((1, 2))
            progress = np.where(live & (planted < 0) & on.any(1) & (quiet | (alive[:, 5:].sum(1) <= 2)), progress + DT, 0 * progress + progress * (planted >= 0))
            new = live & (planted < 0) & (progress >= 4)
            planted[new] = t
            for r in np.flatnonzero(new):  # everyone left goes to the plant
                goal = plants[plant[r]]
                for j in range(5):
                    if called[r] < 10 ** 6 and arrive[r, 5 + j] > t:
                        continue  # already on the way back in
                    if alive[r, 5 + j] and t + 4 < T:
                        k = pos[r, 5 + j, t]
                        tr = self.track([(*self.xz[k], self.y[k]), goal])[:T - t - 4]
                        pos[r, 5 + j, t + 4:] = tr[-1]
                        pos[r, 5 + j, t + 4:t + 4 + len(tr)] = tr
                        arrive[r, 5 + j] = t + 4 + len(tr)
            ond = (np.hypot(*(self.xz[D] - self.xz[plant_node][:, None]).transpose(2, 0, 1)) < 2) & alive[:, 5:]
            defuse = np.where((planted >= 0) & ond.any(1) & ~sees.any((1, 2)), defuse + DT, 0)
            na, nd = alive[:, :5].any(1), alive[:, 5:].any(1)
            result[live & (defuse >= 7)] = -1
            result[live & (planted < 0) & ~na] = -1
            result[live & ~nd & (result == 0)] = 1
            result[live & (planted >= 0) & (t - planted >= 45 / DT) & (result == 0)] = 1
        result[result == 0] = -1
        return {"attack_win": round(float((result == 1).mean() * 100), 1), "plant": round(float((planted >= 0).mean() * 100), 1),
                "site": site}, kills, deaths, shots


def one_play(job):
    sim, name, rounds, seed = job
    sim.rng = np.random.default_rng(seed)
    return name, sim.play(name, rounds)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=1500)
    ap.add_argument("--json")
    a = ap.parse_args()
    sim = Sim(lc.load())
    out, K, D, heat = {}, {}, {}, 0
    jobs = [(sim, name, a.rounds, 10 + i) for i, name in enumerate(PLAYS)]
    with ProcessPoolExecutor(4) as pool:  # four workers keep memory use small
        done = list(pool.map(one_play, jobs))
    for name, (score, k, d, s) in done:
        out[name] = score
        heat = heat + s
        for src, dst in ((k, K), (d, D)):
            for h, v in src.items():
                dst[h] = dst.get(h, 0) + v
        print(f"{name:<20} attack wins {out[name]['attack_win']:5.1f} %   plants {out[name]['plant']:5.1f} %")
    holds = {h["id"]: [K.get(h["id"], 0), D.get(h["id"], 0)] for h in sim.spec["holds"]}
    for h, (k, d) in holds.items():
        print(f"  hold {h:<16} kills per death {k / max(d, 1):.2f}  ({k}/{d})")
    if a.json:
        top = np.argsort(-heat)[:400]
        json.dump({"rounds": a.rounds * len(PLAYS), "plays": out, "holds": holds,
                   "heat": [[*sim.xz[i].round(1).tolist(), int(heat[i])] for i in top if heat[i] > 0]}, open(a.json, "w"))


if __name__ == "__main__":
    main()

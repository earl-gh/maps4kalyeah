"""5v5 bots that play whole rounds on the layout. They show how the map is used and where it fails, not true game balance.

No round is scripted. The attackers pick a site, a pace and a way in for each player, wait for each other at the doors, hesitate, step back
from fights they are losing, pick up a dropped spike and may turn to the other site. Some rounds hold a lurker or a fake.
The defenders start in one of several set-ups, stand at real angles, change places, call what they see, rotate, smoke a door, gather and retake.
Everybody who sees an enemy fires at the nearest one. The hit rate falls with distance and with movement, and who stands still is ready sooner.
Run: python simulate_bots.py [--rounds 8000] [--json out.json]
"""
import argparse
import json
import math
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

import layout_core as lc

DT, SPEED, LIMIT = 0.25, 5.2, 100
s_ = lambda seconds: int(seconds / DT)
# Every point a route must pass, so the shortest path cannot leave the lane it names.
VIA = {"A Long": [(-30.5, -8), (-28.5, 6.8)], "A Short": [(-14.2, -10), (-19, 7.4)], "Zaguan": [(-8.3, -4.4)], "Mid": [(0.5, 1.5)],
       "Bridge W": [(-10, 14, 3.8)], "Bridge E": [(10, 14, 3.8)], "B Long": [(31, -10), (25.2, 7)],
       "B Short": [(21.6, -12), (15.8, 8.2)], "Underpass": [(37.2, 7)]}
ROUTES = {"A": {"A Long": ["A Long"], "A Short": ["A Short"], "Zaguan": ["Mid", "Zaguan", "A Short"], "Azotea": ["Mid", "Bridge W"]},
          "B": {"B Long": ["B Long"], "B Short": ["B Short"], "Underpass": ["Underpass"], "Concourse": ["Mid", "Bridge E"]}}
LIKES = {"A Long": 3, "A Short": 3, "Zaguan": 1, "Azotea": 1.5, "B Long": 3, "B Short": 3, "Underpass": 1.2, "Concourse": 1.5}
PACES = {"Rush": (0.3, 0, 1), "Default": (0.45, 6, 14), "Slow": (0.25, 20, 40)}   # share of rounds; seconds the team waits before it goes in
SETUPS = {(2, 1, 2): 0.40, (2, 2, 1): 0.14, (1, 2, 2): 0.14, (3, 1, 1): 0.11, (1, 1, 3): 0.11, (3, 0, 2): 0.05, (2, 0, 3): 0.05}   # A, Mid, B


def stops(route):
    """Waypoints of a route. After Mid, a lane is joined at its site end only."""
    return [p for i, name in enumerate(route) for p in (VIA[name][-1:] if i else VIA[name])]


class Player:
    def __init__(self, node, attacks):
        self.node, self.attacks, self.alive, self.path, self.pause, self.job, self.next_move, self.back = node, attacks, True, [], 0, "", 0, None


class Sim:
    def __init__(self, spec):
        self.spec, self.w = spec, lc.World(spec)
        self.xz, self.y = self.w.sample_nodes(1.0)
        self.table = self.w.visibility(self.xz, self.y)
        self.at3 = np.column_stack([self.xz, self.y * 2])
        self.walk()
        self.holds = {h["id"]: self.angle(h) for h in spec["holds"]}
        self.of = {s: [h["id"] for h in spec["holds"] if h["site"] == s] for s in ("A", "B", "Mid")}
        self.plants = {s: [self.node(p) for p in v["plants"].values()] for s, v in spec["sites"].items()}
        self.gates = {s: [self.node(e["at"]) for e in spec["entrances"] if e["site"] == s and e["side"] != "attack"] for s in "AB"}
        self.doors = {s: [self.node(e["at"]) for e in spec["entrances"] if e["site"] == s and e["side"] == "attack"] for s in "AB"}
        self.posts = {p: self.posts_of(p) for v in self.plants.values() for p in v}

    def walk(self):
        """Walking distance and next step between all places, on a net of steps that the layout really allows."""
        n, near = len(self.xz), self.w.nodes(np.column_stack([self.xz, self.y]))
        rows, cols, long = [], [], []
        for k in range(0, n, 256):
            d = dijkstra(self.w.graph, directed=False, indices=near[k:k + 256], limit=2.0)[:, near]
            i, j = np.nonzero(np.isfinite(d) & (d > 0))
            rows.append(i + k), cols.append(j), long.append(d[i, j])
        net = coo_matrix((np.concatenate(long), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
        far, came = dijkstra(net, directed=False, return_predecessors=True)
        self.far, self.came = far.astype(np.float32), came.astype(np.int32)

    def node(self, p):
        """The place at a point. Without a height it is the lowest floor there, so the underpass is not taken for the street beside it."""
        off = self.y - p[2] if len(p) > 2 else np.maximum(self.y, 0)
        return int(np.hypot(np.hypot(*(self.xz - np.array(p[:2])).T), 3 * off).argmin())

    def angle(self, hold):
        """The place within a few steps of a named hold that sees most of the ways in. A player steps to the angle; the named point may be blind."""
        ways = [VIA["Mid"][0], (1.25, 7)] if hold["site"] == "Mid" else [e["at"] for e in self.spec["entrances"] if e["site"] == hold["site"] and e["side"] == "attack"]
        near = np.flatnonzero(self.far[self.node(hold["at"])] < 3.5)
        view = sum(self.table[np.ix_(near, np.flatnonzero(self.far[self.node(p)] < 3))].mean(1) for p in ways)
        return int(near[np.argmax(view)])

    def posts_of(self, plant):
        """Places that look at the plant from 4 to 16 m."""
        d = np.hypot(*(self.xz - self.xz[plant]).T)
        return np.flatnonzero(self.table[plant] & (d > 4) & (d < 16))

    def way(self, a, b):
        """Places at every time step from a to b."""
        line = [b]
        while line[-1] != a:
            line.append(int(self.came[a, line[-1]]))
        line = line[::-1]
        d = self.far[a, line]
        return [line[k] for k in np.searchsorted(d, np.arange(SPEED * DT, d[-1], SPEED * DT))] + [b] if len(line) > 1 else []

    def round(self, rng):
        return Round(self, rng).run()


class Round:
    def __init__(self, sim, rng):
        self.sim, self.rng = sim, rng
        self.site = str(rng.choice(["A", "B"]))
        self.pace = str(rng.choice(list(PACES), p=[v[0] for v in PACES.values()]))
        self.go_at = s_(rng.uniform(*PACES[self.pace][1:]) + 12)   # the latest moment; they go when all have arrived and the wait is over
        self.setup = list(SETUPS)[rng.choice(len(SETUPS), p=list(SETUPS.values()))]
        self.plan = {1: "Lurk", 2: "Fake"}.get(int(rng.choice(3, p=[0.55, 0.3, 0.15])), "Together") if self.pace != "Rush" else "Together"
        node, sp = sim.node, sim.spec["spawns"]
        self.P = [Player(node(p), True) for p in sp["attackers"]] + [Player(node(p), False) for p in sp["defenders"]]
        self.plant = int(rng.choice(sim.plants[self.site]))
        self.carrier, self.spike, self.planted, self.progress, self.defuse = int(rng.integers(5)), None, None, 0, 0
        self.went, self.turned, self.called, self.call_t, self.seen_at, self.gather = None, 0, None, 0, {}, None
        self.smokes, self.streak = [], np.zeros((10, 10), int)
        self.ways, self.rotated = {}, 0
        n = len(sim.xz)
        self.time, self.fell, self.shot = np.zeros((2, n), np.int32), np.zeros((2, n), np.int32), np.zeros((2, n), np.int32)
        away = {"Together": 0, "Lurk": 1, "Fake": 2}[self.plan]
        order = [i for i in rng.permutation(5) if i != self.carrier]
        main = rng.permutation(list(ROUTES[self.site]))[:rng.integers(1, 5)]   # one to four ways in
        for i in range(5):
            other = i in order[:away]
            s = "BA"["AB".index(self.site)] if other else self.site
            names = list(ROUTES[s]) if other else list(main)
            like = np.array([LIKES[k] for k in names])
            name = str(rng.choice(names, p=like / like.sum()))
            self.ways[i] = name
            self.P[i].job = "away" if other else "site"
            self.route(i, stops(ROUTES[s][name]), int(rng.uniform(0, 1.5) / DT))
        home, spots = {"A": 0, "Mid": 1, "B": 2}, []
        for s, many in zip(("A", "Mid", "B"), self.setup):
            spots += [(s, h) for h in rng.permutation(sim.of[s])[:many]]
        free = list(range(5, 10))
        for s, h in spots:
            j = min(free, key=lambda k: sim.far[self.P[k].node, sim.holds[h]])
            free.remove(j)
            self.P[j].job, self.P[j].hold = s, h
            self.go(j, sim.holds[h])
            self.P[j].next_move = s_(rng.uniform(12, 26))

    # Moving
    def go(self, i, to, pause=0):
        self.P[i].path, self.P[i].pause = self.sim.way(self.P[i].node, to), max(self.P[i].pause, pause)

    def route(self, i, points, pause=0):
        """Through the points of a lane. Attackers stop a few steps short of the door and wait there for each other."""
        line, here = [], self.P[i].node
        for q in points:
            q = self.sim.node(q)
            part = self.sim.way(here, q)
            line, here = line + part, q
        self.P[i].path = line[:max(1, len(line) - int(self.rng.integers(3, 6)))]
        self.P[i].pause = pause

    def post(self, node, wide):
        """A place that watches the plant, one of the closest to a player."""
        p = self.sim.posts[self.plant]
        return int(self.rng.choice(p[np.argsort(self.sim.far[node, p])[:wide]]))

    def hide(self, i, foes, t):
        """Step out of sight of everyone who aims at this player, and look again a little later."""
        safe = np.flatnonzero(~self.sim.table[foes].any(0))
        d = self.sim.far[self.P[i].node, safe]
        if len(d) and d.min() < 5:
            p = self.P[i]
            p.back = (p.path[-1] if p.path else p.node, t + s_(self.rng.uniform(1.0, 3.0)))
            p.path, p.pause = self.sim.way(p.node, int(safe[d.argmin()])), 0

    def attack(self, t):
        """The team goes in: smokes on two likely angles, the spike to the plant, the others to places that watch it."""
        self.went = t
        for h in self.rng.permutation(self.sim.of[self.site])[:2]:
            self.smokes.append((self.sim.holds[h], t + s_(self.rng.uniform(0, 1.5)), t + s_(9)))
        for i in range(5):
            if self.P[i].alive and self.P[i].job == "site":
                self.go(i, self.plant if i == self.carrier else self.post(self.plant, 60), s_(self.rng.exponential(0.6)))

    def turn(self, t):
        """The site is held too well: everyone left goes for the other one."""
        self.site, self.turned, self.went = "BA"["AB".index(self.site)], self.turned + 1, None
        self.plant = int(self.rng.choice(self.sim.plants[self.site]))
        self.go_at = min(t + s_(self.rng.uniform(16, 22)), s_(76))
        for i in range(5):
            p = self.P[i]
            if p.alive:
                p.job, p.back = "site", None
                door = min(self.sim.doors[self.site], key=lambda d: self.sim.far[p.node, d] + self.rng.uniform(0, 12))
                p.path, p.pause = self.sim.way(p.node, door)[:-4], s_(self.rng.uniform(0.3, 1.5))

    # Seeing and fighting
    def look(self, t):
        A, D = [p.node for p in self.P[:5]], [p.node for p in self.P[5:]]
        v = self.sim.table[np.ix_(A, D)] & np.array([p.alive for p in self.P[:5]])[:, None] & np.array([p.alive for p in self.P[5:]])
        for c, a, b in self.smokes:
            if a <= t < b:
                for i, j in zip(*np.nonzero(v)):
                    p, q, o = self.sim.xz[A[i]], self.sim.xz[D[j]], self.sim.xz[c]
                    if abs(self.sim.y[c] - self.sim.y[A[i]]) > 2 and abs(self.sim.y[c] - self.sim.y[D[j]]) > 2:
                        continue
                    e = q - p
                    k = min(max(((o - p) @ e) / max(e @ e, 1e-6), 0), 1)
                    if math.dist(p + e * k, o) < self.sim.spec["metrics"]["smoke"] / 2:
                        v[i, j] = False
        return v

    def fight(self, v, t):
        full = np.zeros((10, 10), bool)
        full[:5, 5:], full[5:, :5] = v, v.T
        self.streak = np.where(full, self.streak + 1, 0)
        down = []
        for i in np.flatnonzero(full.any(1)):
            p = self.P[i]
            still = not p.path or p.pause > 0
            foes = [j for j in np.flatnonzero(full[i]) if self.streak[i, j] >= (1 if still else 2)]
            if foes:
                j = min(foes, key=lambda k: math.dist(self.sim.xz[p.node], self.sim.xz[self.P[k].node]))
                d = math.dist(self.sim.xz[p.node], self.sim.xz[self.P[j].node])
                moving = bool(self.P[j].path) and self.P[j].pause <= 0
                if self.rng.random() < 0.75 / (1 + (d / 16) ** 2) * DT * (1.25 if still else 0.8) * (0.8 if moving else 1):
                    down.append((i, j))
        for i, j in down:
            if self.P[j].alive:
                self.P[j].alive = False
                self.fell[j // 5, self.P[j].node] += 1
                self.shot[i // 5, self.P[i].node] += 1
                if j == self.carrier and self.planted is None:
                    self.spike, self.carrier = self.P[j].node, -1
                for k in range(j // 5 * 5, j // 5 * 5 + 5):   # a friend falls: the others think twice
                    if self.P[k].alive and not full[k].any() and self.rng.random() < 0.4:
                        self.P[k].pause = max(self.P[k].pause, s_(self.rng.uniform(0.5, 2.0)))
        for i in np.flatnonzero(full.any(1)):
            p = self.P[i]
            if p.alive and p.back is None and full[i].sum() >= 2 and self.rng.random() < 0.10:
                self.hide(i, [self.P[j].node for j in np.flatnonzero(full[i])], t)

    # Thinking
    def attackers(self, v, t):
        team = [i for i in range(5) if self.P[i].alive]
        if not team:
            return
        if self.carrier < 0 and self.planted is None:   # the spike lies on the ground
            i = min(team, key=lambda k: self.sim.far[self.P[k].node, self.spike])
            if self.P[i].node == self.spike:
                self.carrier, self.spike = i, None
                self.P[i].job = "site"
                if self.went is not None:
                    self.go(i, self.plant, s_(self.rng.uniform(0.2, 1)))
            elif not self.P[i].path or self.P[i].path[-1] != self.spike:
                self.P[i].back = None
                self.go(i, self.spike)
        if self.planted is not None:
            for i in team:
                p = self.P[i]
                if p.job != "after" and (i != self.carrier or t > self.planted):
                    p.job = "after"
                    self.go(i, self.post(p.node, 14), s_(self.rng.uniform(0, 1.5)))
                    p.next_move = t + s_(self.rng.uniform(6, 14))
                elif t > p.next_move and not v[i].any():
                    self.go(i, self.post(p.node, 10))
                    p.next_move = t + s_(self.rng.uniform(6, 14))
            return
        site = [i for i in team if self.P[i].job == "site"]
        guards = int(v.any(0).sum())
        if self.went is None:
            ready = all(not self.P[i].path for i in site)
            pace = PACES[self.pace][1] if not self.turned else 1
            if (ready and t > s_(9 + pace)) or t > self.go_at or (self.pace == "Rush" and not self.turned and any(not self.P[i].path for i in site)):
                self.attack(t)
        elif self.turned < 1 and t < s_(65) and self.progress == 0:
            left = sum(p.alive for p in self.P[5:])
            if ((len(team) <= 3 and left > len(team)) or guards >= 3) and self.rng.random() < 0.12:
                self.turn(t)
        for i in team:   # the lurker and the fake come over once the team is in
            p = self.P[i]
            if p.job == "away" and not p.path and (self.went is not None and t > self.went + s_(3) or t > s_(60)):
                p.job = "site"
                self.go(i, self.post(self.plant, 60) if i != self.carrier else self.plant, s_(self.rng.uniform(0, 2)))
            if self.went is not None and p.job == "site" and i != self.carrier and not p.path and p.back is None and not v[i].any() and t > p.next_move:
                self.go(i, self.post(self.plant, 60))
                p.next_move = t + s_(self.rng.uniform(3, 7))
        c = self.carrier
        if self.went is not None and c >= 0:
            p = self.P[c]
            if p.node == self.plant and not v[c].any():
                self.progress += DT
                if self.progress >= 4:
                    self.planted = t
            elif not p.path and p.back is None and p.node != self.plant:
                self.go(c, self.plant)

    def defenders(self, v, t):
        team = [j for j in range(5, 10) if self.P[j].alive]
        if not team:
            return
        rng, sim = self.rng, self.sim
        for i in np.flatnonzero(v.any(1)):
            x, z = sim.xz[self.P[i].node]
            self.seen_at[int(i)] = (t, "A" if x < -11 and z > -12 else "B" if x > 12.5 and z > -12 else "Mid")
        fresh = Counter(s for k, s in self.seen_at.values() if t - k < s_(4))
        want = self.site if self.planted is not None else next((s for s in "AB" if fresh[s] >= 2), None)
        if want and want != self.called and (self.planted is not None or t - self.call_t > s_(4)):   # the call: who holds elsewhere comes over
            self.called, self.call_t, self.gather = want, t, None
            if self.planted is None:   # smoke the door they come through
                seen = [self.P[i].node for i in np.flatnonzero(v.any(1))] or [self.plant]
                door = min(sim.doors[want], key=lambda d: sim.far[d, seen[0]])
                a = t + s_(1)
                self.smokes.append((door, a, a + s_(8)))
                for i in range(5):
                    if self.P[i].alive and self.P[i].path and sim.far[self.P[i].node, door] < 9 and rng.random() < 0.6:
                        self.P[i].pause = max(self.P[i].pause, s_(rng.uniform(1, 4)))
            stay = [j for j in team if self.P[j].job not in (want, "Mid", "back")]
            anchor = int(rng.choice(stay)) if stay and self.planted is None and rng.random() < 0.5 else -1
            for j in team:
                p = self.P[j]
                if p.job != want and j != anchor:
                    p.job, p.back = "back", None
                    self.go(j, min(sim.gates[want], key=lambda g: sim.far[p.node, g] + rng.uniform(0, 6)), s_(rng.uniform(1, 3)))
                    self.rotated += 1
        if self.planted is not None:
            for j in team:   # the site is lost: out, and back in together
                p = self.P[j]
                if p.job in "AB":
                    p.job = "back"
                    if not sim.table[p.node, self.plant] and not v[:, j - 5].any():
                        self.go(j, min(sim.gates[self.site], key=lambda g: sim.far[p.node, g]))
            left = 45 - (t - self.planted) * DT
            back = [j for j in team if self.P[j].job == "back"]
            if self.gather is None and back and (all(not self.P[j].path for j in back) or left < 26):
                self.gather = t
                for j in back:
                    self.go(j, self.post(self.P[j].node, 12), s_(rng.uniform(0, 0.8)))
            if self.gather is not None:
                on = [j for j in team if self.P[j].node == self.plant]
                if on:
                    self.defuse = 0 if any(v[:, j - 5].any() for j in on) and left > 9 else self.defuse + DT
                else:
                    self.defuse = 0
                    going = [j for j in team if self.P[j].path and self.P[j].path[-1] == self.plant]
                    quiet = not v.any() and all(not self.P[j].path for j in back)
                    if not going and (quiet or left < 14):
                        self.go(min(team, key=lambda k: sim.far[self.P[k].node, self.plant]), self.plant)
                for j in back:
                    p = self.P[j]
                    if not p.path and p.node != self.plant and p.back is None and not v[:, j - 5].any() and t > p.next_move:
                        self.go(j, self.post(p.node, 14))
                        p.next_move = t + s_(rng.uniform(3, 7))
            return
        for j in team:
            p = self.P[j]
            if p.path or p.back is not None or v[:, j - 5].any():
                continue
            if p.job == "back":   # arrived at the gate: take an angle on the site
                p.job = self.called
                p.hold = str(rng.choice(sim.of[p.job]))
                self.go(j, sim.holds[p.hold], s_(rng.uniform(0, 1)))
            elif t > p.next_move:   # nothing here: another angle on the same site
                taken = {q.hold for q in self.P[5:] if q.alive}
                other = [h for h in sim.of[p.job] if h not in taken]
                if other and rng.random() < 0.6:
                    p.hold = str(rng.choice(other))
                    self.go(j, sim.holds[p.hold])
                p.next_move = t + s_(rng.uniform(8, 20))

    def run(self):
        won, why = False, "time"
        for t in range(s_(LIMIT + 46)):
            for i, p in enumerate(self.P):
                if not p.alive:
                    continue
                self.time[i // 5, p.node] += 1
                if p.pause > 0:
                    p.pause -= 1
                elif p.path:
                    p.node = p.path.pop(0)
                    if p.attacks and self.planted is None and self.rng.random() < 0.03:   # a corner that asks for care
                        p.pause = s_(self.rng.uniform(0.3, 1.6))
                if p.back is not None and t >= p.back[1]:
                    to, p.back = p.back[0], None
                    self.go(i, to)
            v = self.look(t)
            self.fight(v, t)
            v = v & np.array([p.alive for p in self.P[:5]])[:, None] & np.array([p.alive for p in self.P[5:]])
            self.attackers(v, t)
            self.defenders(v, t)
            a, d = any(p.alive for p in self.P[:5]), any(p.alive for p in self.P[5:])
            if not d:
                won, why = True, "defenders down"
            elif self.planted is None and not a:
                why = "attackers down"
            elif self.defuse >= 7:
                why = "defused"
            elif self.planted is not None and t - self.planted >= s_(45):
                won, why = True, "spike"
            elif self.planted is None and t >= s_(LIMIT):
                why = "time"
            else:
                continue
            break
        first = "BA"["AB".index(self.site)] if self.turned else self.site
        used = sorted({self.ways[i] for i in range(5) if self.ways[i] in ROUTES[first]}, key=list(LIKES).index)
        return dict(site=first, end=self.site, pace=self.pace, plan=self.plan, ways=used, guards=self.setup[0 if first == "A" else 2], mid=self.setup[1], turned=self.turned,
                    rotated=self.rotated, planted=self.planted is not None, plant_s=None if self.planted is None else self.planted * DT, won=won, why=why, length=t * DT), self.time, self.fell, self.shot


SIM = None


def part(job):
    seed, rounds = job
    rng, log, maps = np.random.default_rng(seed), [], None
    for _ in range(rounds):
        r, *m = SIM.round(rng)
        log.append(r)
        m = np.array(m)
        half = 0 if r["site"] == "A" else 1
        if maps is None:
            maps = np.zeros((2, *m.shape), np.int64)
        maps[half] += m
    return log, maps


def play(spec, rounds, seed=1):
    """Play rounds on four workers. Returns the record of every round, and per first site: time spent, falls and kills, for both teams, at every place."""
    global SIM
    SIM = Sim(spec)
    jobs = [(seed * 1000 + k, rounds // 16) for k in range(16)]
    with ProcessPoolExecutor(4) as pool:   # the workers share the map
        done = list(pool.map(part, jobs))
    return SIM, [r for log, _ in done for r in log], sum(m for _, m in done)


def rate(rows):
    return dict(n=len(rows), win=round(100 * sum(r["won"] for r in rows) / max(len(rows), 1), 1), plant=round(100 * sum(r["planted"] for r in rows) / max(len(rows), 1), 1))


def summary(log):
    pick = lambda **k: [r for r in log if all(r[a] == b for a, b in k.items())]
    names = Counter(tuple(r["ways"]) for r in log)
    return dict(
        all=rate(log), site={s: rate(pick(site=s)) for s in "AB"}, why=Counter(r["why"] for r in log),
        pace={s: {p: rate(pick(site=s, pace=p)) for p in PACES} for s in "AB"},
        plan={s: {p: rate(pick(site=s, plan=p)) for p in ("Together", "Lurk", "Fake")} for s in "AB"},
        guards={s: {g: rate(pick(site=s, guards=g)) for g in (1, 2, 3)} for s in "AB"},
        mid={m: rate(pick(mid=m)) for m in (0, 1, 2)}, turned={k: rate([r for r in log if bool(r["turned"]) == k]) for k in (False, True)},
        ways={s: {w: rate([r for r in log if r["site"] == s and w in r["ways"]]) for w in ROUTES[s]} for s in "AB"},
        combos={" + ".join(k): dict(rate([r for r in log if tuple(r["ways"]) == k]), site=next(s for s in "AB" if k[0] in ROUTES[s])) for k in names},
        plant_s=round(float(np.median([r["plant_s"] for r in log if r["planted"]])), 1), length=round(float(np.median([r["length"] for r in log])), 1),
        rotated=round(float(np.mean([r["rotated"] for r in log])), 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=8000)
    ap.add_argument("--json")
    a = ap.parse_args()
    sim, log, maps = play(lc.load(), a.rounds)
    out = summary(log)
    for k, v in out.items():
        if k == "combos":
            v = dict(sorted(v.items(), key=lambda q: -q[1]["win"]))
        print(k, json.dumps(v, default=str)) if not isinstance(v, dict) or k == "why" else [print(k, n, json.dumps(q)) for n, q in v.items()]
    if a.json:
        keep = lambda m: [[*sim.xz[i].round(1).tolist(), round(float(sim.y[i]), 1), int(m[i])] for i in np.flatnonzero(m)]
        maps = maps.sum(0)
        json.dump(dict(out, rounds=len(log), maps={n: {t: keep(maps[k, j]) for j, t in enumerate(("attack", "defend"))} for k, n in enumerate(("time", "fell", "shot"))}), open(a.json, "w"))


if __name__ == "__main__":
    main()

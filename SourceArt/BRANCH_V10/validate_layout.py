"""Check every section 2 rule of the V10 plan. Run: python validate_layout.py [--old] [--json out.json]"""
import argparse
import json
import math

import numpy as np
from scipy import ndimage

import layout_core as lc
import legacy_v2

RUN = 6.4


class Report:
    def __init__(self):
        self.rows = []

    def add(self, name, ok, value, want):
        self.rows.append({"rule": name, "ok": bool(ok), "value": value, "want": want})


def list_long(limit):
    """Print each distinct overlong sightline, for fixing the layout."""
    spec = lc.load()
    w = lc.World(spec)
    xz, y = w.sample_nodes(1.4)
    table = w.visibility(xz, y)
    a, b = np.nonzero(np.triu(table))
    d = np.hypot(*(xz[a] - xz[b]).T)
    k = np.flatnonzero(d > limit)
    k = k[np.argsort(-d[k])]
    ends, count = [], []
    for q in k:
        e = np.concatenate([xz[a[q]], xz[b[q]]])
        for i, f in enumerate(ends):
            if min(np.abs(e - f).max(), np.abs(e[[2, 3, 0, 1]] - f).max()) < 7:
                count[i] += 1
                break
        else:
            ends.append(e)
            count.append(1)
            print(f"{d[q]:5.1f} m  {np.round(xz[a[q]], 0)} y{y[a[q]]:.1f}  to  {np.round(xz[b[q]], 0)} y{y[b[q]]:.1f}")
    print(len(k), "pairs", sorted(count)[::-1][:12])


def lane_samples(lane, step=0.5):
    pts = lane["center"]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        n = math.hypot(bx - ax, bz - az)
        for s in np.arange(0, n + 1e-6, step):
            t = s / n
            yield (ax + (bx - ax) * t, az + (bz - az) * t), (bx - ax, bz - az)


def validate(spec):
    w = lc.World(spec)
    r = Report()
    data = {}
    xz, y = w.sample_nodes(1.0)
    table = w.visibility(xz, y)
    dist = np.hypot(xz[:, None, 0] - xz[None, :, 0], xz[:, None, 1] - xz[None, :, 1])
    seen = np.where(table, dist, 0)
    data["points"] = len(xz)

    # Shell
    leaks = w.leaks()
    r.add("Outer wall is sealed", not leaks, f"{len(leaks)} gaps", "0")
    reach = w.reachable()
    missing = [f"{s} {k}" for s, v in spec["sites"].items() for k, p in v["plants"].items()
               if (n := w.node(p)) is None or not reach[n]]
    r.add("Every plant spot is reachable", not missing, ", ".join(missing) or "all", "all")

    # Widths
    data["lanes"] = {}
    for lane in spec["lanes"]:
        widths = [w.clear_width(p, d) for p, d in lane_samples(lane)]
        low, mid = min(widths), float(np.median(widths))
        data["lanes"][lane["id"]] = [round(low, 2), round(mid, 2)]
        r.add(f"Width: {lane['id']}", low >= lane["choke"] - 0.1 and mid >= lane["min"] - 0.15,
              f"narrowest {low:.1f} m, typical {mid:.1f} m", f"{lane['choke']} / {lane['min']} m")
    for s in spec["stairs"]:
        rise = abs(s["y1"] - s["y0"])
        if rise < 1:
            continue
        slope = math.degrees(math.atan2(rise, math.dist(s["from"], s["to"])))
        r.add(f"Stair: {s['id']}", s["width"] >= 3.5 and slope <= 30, f"{s['width']} m wide, {slope:.0f} deg", ">= 3.5 m, <= 30 deg")
    bad = []
    for c in spec["covers"]:
        h = c["top"] - max(c.get("base", 0), w.height(lc.poly_of(c)[0]) if c.get("base", 0) == 0 else c["base"])
        if not (h <= 0.86 or h >= 2.44):
            bad.append(f"{c['id']} {h:.2f}")
    r.add("Cover is 0.85 m or at least 2.45 m", not bad, ", ".join(bad) or f"{len(spec['covers'])} pieces", "none between")

    # Sightlines
    def longest(mask, label, limit):
        idx = np.flatnonzero(mask)
        sub = seen[np.ix_(idx, idx)]
        a, b = np.unravel_index(np.argmax(sub), sub.shape)
        A, B = xz[idx[a]], xz[idx[b]]
        data[label] = {"m": round(float(sub.max()), 1), "from": A.round(1).tolist(), "to": B.round(1).tolist()}
        over = int((sub > limit).sum() // 2)
        r.add(label, sub.max() <= limit + 0.5, f"{sub.max():.1f} m, {A.round(0).tolist()} to {B.round(0).tolist()}, {over} pairs over", f"<= {limit} m")
    longest(np.ones(len(xz), bool), "Longest sightline", 35)
    longest(lc.in_poly(xz, spec["mid"]["poly"]), "Longest sightline in Mid", 28)
    site_mask = {s: lc.in_poly(xz, v["poly"]) & (y < 1) for s, v in spec["sites"].items()}
    spawn = np.zeros(len(xz), bool)
    for p in spec["spawns"]["attackers"]:
        spawn |= np.hypot(*(xz - np.array(p[:2])).T) < 5
    views = sum(int(table[np.ix_(spawn, m)].sum()) for m in site_mask.values())
    r.add("No view from attacker spawn into a site", views == 0, f"{views} sightlines", "0")

    # Timing
    da, dd = w.distances(spec["spawns"]["attackers"]) / RUN, w.distances(spec["spawns"]["defenders"]) / RUN
    data["timing"] = {}
    for s, v in spec["sites"].items():
        k = [w.node(p) for p in v["plants"].values()]
        a, d = float(np.mean(da[k])), float(np.mean(dd[k]))
        data["timing"][s] = [round(a, 1), round(d, 1)]
        r.add(f"Defender lead at {s}", 3.0 <= a - d <= 4.5, f"{a - d:.1f} s (attack {a:.1f}, defend {d:.1f})", "3.0 to 4.5 s")
    k = w.node(spec["mid"]["contact"])
    r.add("Defender lead at Mid", 1.0 <= da[k] - dd[k] <= 2.0, f"{da[k] - dd[k]:.1f} s (attack {da[k]:.1f}, defend {dd[k]:.1f})", "1.0 to 2.0 s")
    data["timing"]["Mid"] = [round(float(da[k]), 1), round(float(dd[k]), 1)]

    # Smokes
    for s in spec["sites"]:
        doors = [e for e in spec["entrances"] if e["site"] == s and e["side"] != "defend"]
        attack = [e for e in doors if e["side"] == "attack"]
        wide = {e["id"]: w.clear_width(e["at"], e["along"]) for e in attack}
        close = [f"{a['id']} + {b['id']}" for i, a in enumerate(attack) for b in attack[i + 1:]
                 if math.dist(a["at"], b["at"]) < 4.1 + min(wide[a["id"]], wide[b["id"]]) / 2]
        ok = all(v <= 8.2 for v in wide.values()) and not close and 2 <= len(attack) <= 3
        r.add(f"Smokes at {s}", ok, f"{len(attack)} smokes; " + ", ".join(f"{k} {v:.1f} m" for k, v in wide.items()), "one 8.2 m smoke per door, 2 or 3 doors")

    # Holding spots
    for h in spec["holds"]:
        p = h["at"]
        k = int(np.argmin(np.hypot(*(xz - np.array(p[:2])).T) + 3 * np.abs(y - (p[2] if len(p) > 2 else 0))))
        v = table[k] & (dist[k] > 3)
        ang = np.degrees(np.arctan2(xz[v, 0] - xz[k, 0], xz[v, 1] - xz[k, 1]))
        spread = 0
        for a in ang[::3]:
            spread = max(spread, float(np.abs((ang - a + 180) % 360 - 180).max()))
        doors = [e["at"] for e in spec["entrances"] if e["side"] == "attack" and (h["site"] == "Mid" or e["site"] == h["site"])]
        exposed = np.zeros(len(xz), bool)
        for d in doors:
            q = int(np.argmin(np.hypot(*(xz - np.array(d)).T) + 3 * np.abs(y)))
            exposed |= table[q]
        out = w.distances([p])
        nodes = w.nodes(np.column_stack([xz, y])[~exposed])
        safe = out[nodes[nodes >= 0]].min(initial=np.inf)
        block = np.zeros(len(w.nav_ok), bool)
        for d in doors:
            block |= (np.hypot(*(w.nav_xz - np.array(d)).T) < 2) & (w.nav_y < 1)
        home = min(w.path_length(p, d, block) for d in spec["spawns"]["defenders"])
        r.add(f"Hold: {h['id']} ({h['site']})", spread >= 45 and safe <= 7 and math.isfinite(home),
              f"attacked from angles {spread:.0f} deg apart, safety {safe:.1f} m away", ">= 45 deg, <= 7 m")

    # Retakes
    worst = 0
    for s, v in spec["sites"].items():
        other = [q for o, u in spec["sites"].items() if o != s for q in u["plants"].values()]
        for p in v["plants"].values():
            worst = max(worst, max(w.path_length(q, p) for q in other) / lc_rifle)
    r.add("Slowest retake plus defuse", worst + 7 < 45, f"{worst:.1f} + 7 = {worst + 7:.1f} s", "< 45 s")
    data["retake_s"] = round(worst, 1)

    # Hideouts: ground in a site that nobody at a door or on the Heaven stair can see
    pockets = []
    for s, m in site_mask.items():
        eyes = [e["at"] for e in spec["entrances"] if e["site"] == s and e["side"] != "defend"]
        vis = np.zeros(len(xz), bool)
        for e in eyes:
            vis |= table[int(np.argmin(np.hypot(*(xz - np.array(e[:2])).T) + 3 * np.abs(y)))]
        grid = np.zeros((90, 90), bool)
        hid = np.flatnonzero(m & ~vis)
        grid[np.round(xz[hid, 1]).astype(int) + 42, np.round(xz[hid, 0]).astype(int) + 42] = True
        lab, n = ndimage.label(grid)
        for i in range(1, n + 1):
            zz, xx = np.nonzero(lab == i)
            if len(zz) >= 8:
                pockets.append((s, float(xx.mean() - 42), float(zz.mean() - 42), len(zz)))
    known = [p for p in pockets if any(lc.in_poly([p[1:3]], h["poly"])[0] for h in spec["hideouts"])]
    extra = [f"{p[0]} [{p[1]:.0f}, {p[2]:.0f}] {p[3]} m2" for p in pockets if p not in known]
    r.add("Hidden pockets are only A Hell and B Hell", not extra, "; ".join(extra) or f"{len(known)} known", "none extra")
    for h in spec["hideouts"]:
        m = lc.in_poly(xz, h["poly"]) & (y < 1)
        q = int(np.argmin(np.hypot(*(xz - np.array(h["clear_from"])).T) + 3 * np.abs(y)))
        part = float(table[q][m].mean())
        r.add(f"{h['id']} clears from one angle", part >= 0.95, f"{part * 100:.0f} % seen", ">= 95 %")

    # Left and right view: who gets to see round a corner without standing past it
    rng = np.random.default_rng(10)
    data["shoulder"] = {}
    areas = {f"{s} Site": m for s, m in site_mask.items()}
    areas["Mid"] = lc.in_poly(xz, spec["mid"]["poly"]) & (y < 1)
    for name, m in areas.items():
        near = np.flatnonzero(m)
        south = np.flatnonzero((xz[:, 1] < xz[near, 1].max()) & (dist[:, near].min(1) < 14) & (y < 1))
        a, b = rng.choice(south, 60000), rng.choice(near, 60000)
        d = dist[a, b]
        keep = (d > 4) & (d < 28) & ~table[a, b] & (da_of(w, da, xz, y, a) < da_of(w, da, xz, y, b))
        a, b = a[keep], b[keep]
        u = (xz[b] - xz[a]) / dist[a, b][:, None]
        right = np.column_stack([u[:, 1], -u[:, 0]]) * 0.48
        gain = {}
        for side, sign in (("left", -1), ("right", 1)):
            attack = w.rays(xz[a] + sign * right, xz[b], y[a] + 1.18, y[b] + 0.9).sum()
            defend = w.rays(xz[b] - sign * right, xz[a], y[b] + 1.18, y[a] + 0.9).sum()
            gain[side] = (int(attack), int(defend))
        la, ra, ld, rd = gain["left"][0], gain["right"][0], gain["left"][1], gain["right"][1]
        sa, sd = 100 * la / max(la + ra, 1), 100 * ld / max(ld + rd, 1)
        data["shoulder"][name] = [round(sa, 1), round(sd, 1)]
        r.add(f"Left or right view at {name}", 42 <= sa <= 58 and 42 <= sd <= 58,
              f"left share: attack {sa:.0f} %, defend {sd:.0f} %", "42 to 58 %")

    # Space use
    south_edge = max(l["center"][0][1] for l in spec["lanes"][:1])
    dead = float(((xz[:, 1] < south_edge - 0.5) & (y < 1)).sum() / (y < 1).sum() * 100)
    data["dead_space"] = round(dead, 1)
    r.add("Ground used by attacker spawn", dead <= 22, f"{dead:.0f} %", "<= 22 %")
    near_sight = seen[np.triu_indices(len(xz), 1)]
    near_sight = near_sight[near_sight > 2]
    data["median_sight"] = round(float(np.median(near_sight)), 1)
    return r.rows, data


lc_rifle = 5.2


def da_of(w, da, xz, y, idx):
    if not hasattr(w, "_node_cache"):
        w._node_cache = np.maximum(w.nodes(np.column_stack([xz, y])), 0)
    return da[w._node_cache[idx]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", action="store_true", help="check the V9 layout with the same rules")
    ap.add_argument("--json")
    ap.add_argument("--long", type=float, help="only list sightlines over this length")
    a = ap.parse_args()
    if a.long:
        return list_long(a.long)
    rows, data = validate(legacy_v2.load() if a.old else lc.load())
    for x in rows:
        print(f"{'PASS' if x['ok'] else 'FAIL'}  {x['rule']:<42} {x['value']}   (want {x['want']})")
    bad = sum(not x["ok"] for x in rows)
    print(f"\n{len(rows) - bad} of {len(rows)} rules pass")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"rules": rows, "data": data}, f, indent=1)
    raise SystemExit(0 if a.old or not bad else 1)


if __name__ == "__main__":
    main()

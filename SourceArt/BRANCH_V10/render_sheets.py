"""Draw the strategy sheet and the before/after sheet from the spec, the rule report and the bot report.

Run after validate_layout.py, simulate_bots.py and render_minimap.py.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import layout_core as lc
import legacy_v2
from render_minimap import ATT, BG, DIM, RED, SPAWN_ROOMS, TEAL, WHITE, draw_map, font, playable

HERE = Path(__file__).resolve().parent / "review"
S = 2
WIN = (-37.5, 41.5, -39.5, 39.5)
CORAL = (255, 112, 92)


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


class Page:
    def __init__(self, w, h, title, sub):
        self.img = Image.new("RGB", (w * S, h * S), BG)
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.box(48, 34, 104, 38, RED)
        self.t(48, 46, title, 46, bold="Bold", anchor="la")
        self.t(50, 102, sub, 20, DIM, anchor="la")

    def t(self, x, y, s, size=18, color=WHITE, bold="SemiBold", anchor="lm"):
        self.d.text((x * S, y * S), s, font=font(size * S, bold), fill=color, anchor=anchor)

    def box(self, x0, y0, x1, y1, fill=None, line=None):
        self.d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill, outline=line, width=S)

    def put(self, m, x, y):
        self.img.paste(m.img, (x * S, y * S))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def save(self, name):
        self.img.resize((self.img.width // S, self.img.height // S), Image.LANCZOS).save(HERE / name, optimize=True)
        print(name)


def warm(m, spec, spots, color, skip=()):
    """Lay a heatmap over a map: one colour, from nothing to bright. Upstairs and downstairs add up. Rooms in skip are left out."""
    raw = np.zeros((m.size[1] // 4, m.size[0] // 4))
    for x, z, _, n in spots:
        if any(a < x < b and c < z < d for a, b, c, d in skip):
            continue
        u, v = m.at(x, z)
        raw[min(int(v / 4), raw.shape[0] - 1), min(int(u / 4), raw.shape[1] - 1)] += n
    raw = ndimage.gaussian_filter(raw, 0.85 * m.px / 4)
    k = np.clip(raw / np.percentile(raw[raw > raw.max() * 0.02], 97), 0, 1) ** 0.6
    k = np.asarray(Image.fromarray((k * 255).astype(np.uint8)).resize(m.size, Image.BICUBIC), float) / 255
    walk = np.asarray(m.raster(playable(spec)[1], spec), float) / 255
    base = np.asarray(m.img, float) * 0.42 + np.array(BG) * 0.58
    k = (k * walk)[..., None]
    glow = np.array(color) * (1 - np.clip(k - 0.7, 0, 1) * 2.2) + 255 * np.clip(k - 0.7, 0, 1) * 2.2   # the hottest places turn white
    m.img = Image.fromarray(np.clip(base * (1 - k) + glow * k, 0, 255).astype(np.uint8))
    m.d = ImageDraw.Draw(m.img, "RGBA")


def strategy():
    """What the bots did, for a phone: four heatmaps on the minimap, then the attack's win rate by pace, guards, way in, plan and mix."""
    spec, bots = lc.load(), read("bots.json")
    W, P, avg = 1400, 660, bots["all"]["win"]
    pg = Page(W, 3180, "BRANCH  SIMULATED ROUNDS", f"{bots['rounds']:,} different 5v5 rounds by bots. They hesitate, reposition, rotate, fake and retake.")
    spawns = list(SPAWN_ROOMS.values())
    names = {"A": (-33.2, 23.4), "B": (31.8, 23.4)}
    maps = [("WHERE ATTACKERS GO", "time", "attack", TEAL, "Time spent. Spawn is left out."), ("WHERE DEFENDERS GO", "time", "defend", CORAL, "Time spent. Spawn is left out."),
            ("WHERE ATTACKERS FALL", "fell", "attack", TEAL, "Deaths of attackers"), ("WHERE DEFENDERS FALL", "fell", "defend", CORAL, "Deaths of defenders")]
    for n, (title, what, team, color, note) in enumerate(maps):
        x, y = 30 + 680 * (n % 2), 150 + 770 * (n // 2)
        m = draw_map(spec, P * S / (WIN[1] - WIN[0]), WIN, labels=False, detail=False)
        warm(m, spec, bots["maps"][what][team], color, spawns if what == "time" else ())
        for s, at in names.items():
            m.text(*at, s, 3.0, bold="Bold")
        pg.put(m, x, y + 62)
        pg.t(x + 18, y + 14, title, 26, bold="Bold")
        pg.t(x + 18, y + 46, note, 19, DIM)
        for k in range(120):   # the scale
            c = tuple(int(b * 0.42 + (v - b * 0.42) * k / 120) for v, b in zip(color, (120, 124, 130)))
            pg.box(x + 440 + k, y + 38, x + 441 + k, y + 52, c)
        pg.t(x + 432, y + 46, "less", 16, DIM, anchor="rm")
        pg.t(x + 570, y + 46, "more", 16, DIM)

    def panel(x, y, w, h, title, note=""):
        pg.box(x, y, x + w, y + h, (16, 21, 30, 255), (52, 62, 78, 255))
        pg.t(x + 24, y + 34, title, 25, bold="Bold")
        pg.t(x + 24, y + 66, note, 18, DIM)

    def bar(x, y, name, v, wide=230, left=210):
        pg.t(x, y, name, 20)
        pg.box(x + left, y - 9, x + left + wide, y + 9, (32, 39, 51, 255))
        pg.d.rounded_rectangle([(x + left) * S, (y - 9) * S, (x + left + wide * v["win"] / 100) * S, (y + 9) * S], 4 * S, fill=ATT, corners=(False, True, True, False))
        pg.box(x + left + wide * avg / 100 - 1, y - 14, x + left + wide * avg / 100 + 1, y + 14, WHITE)
        pg.t(x + left + wide + 14, y, f"{v['win']:.0f} %", 22, bold="Bold")

    y = 1700
    pg.t(30, y, "HOW OFTEN THE ATTACK WINS", 34, bold="Bold")
    pg.t(30, y + 38, f"White line: the average of all rounds, {avg:.0f} %. Compare the bars with each other. Bots do not prove real balance.", 19, DIM)
    y += 72
    both = lambda q: [(s, k, v) for s in "AB" for k, v in q[s].items()]
    panel(30, y, 660, 330, "PACE", "Rush: no waiting. Slow: 20 to 40 s of waiting first.")
    for i, (s, k, v) in enumerate(both(bots["pace"])):
        bar(54, y + 106 + 36 * i, f"{s}   {k}", v)
    panel(710, y, 660, 330, "DEFENDERS ON THE ATTACKED SITE", "At the start, before others rotate in")
    for i, (s, k, v) in enumerate(both(bots["guards"])):
        bar(734, y + 106 + 36 * i, f"{s}   {k} defender{'s' if k != '1' else ''}", v)
    y += 350
    panel(30, y, 660, 400, "WAY IN", "Rounds in which at least one attacker took it")
    for i, (s, k, v) in enumerate(both(bots["ways"])):
        bar(54, y + 106 + 36 * i, f"{s}   {k}", v)
    panel(710, y, 660, 400, "PLAN", "Lurk: one elsewhere. Fake: two. Teams switch when losing.")
    rows = [(f"{s}   {k}", v) for s, k, v in both(bots["plan"])] + [("Stayed on site", bots["turned"]["false"]), ("Switched site", bots["turned"]["true"])]
    for i, (k, v) in enumerate(rows):
        bar(734, y + 106 + 36 * i, k, v)
    y += 420
    mixes = sorted(((k, v) for k, v in bots["combos"].items() if v["n"] >= bots["rounds"] / 80), key=lambda q: -q[1]["win"])
    panel(30, y, 1340, 470, "MIXES OF WAYS IN", f"{len(bots['combos'])} mixes were played. These won most and least.")
    for i, (k, v) in enumerate(mixes[:5] + mixes[-5:]):
        bar(54, y + 106 + 34 * i + (16 if i > 4 else 0), f"{v['site']}   {k}", v, 480, 660)
    y += 490
    panel(30, y, 1340, 110, "THE ROUND", "")
    pg.t(54, y + 78, f"Spike down after {bots['plant_s']:.0f} s  ·  round lasts {bots['length']:.0f} s  ·  {bots['rotated']:.1f} defenders rotate  ·  site A {bots['site']['A']['win']:.0f} %, site B {bots['site']['B']['win']:.0f} %", 21)
    pg.save("strategy_sheet.png")


def before_after():
    new, old = lc.load(), legacy_v2.load()
    rn, ro = read("rules_v10.json"), read("rules_v9.json")
    P = 900
    px = P * S / 90
    pg = Page(1920, 1500, "BRANCH  BEFORE AND AFTER", "Same scale, same rules. Left: V9, now in the repository. Right: V10 greybox.")
    for spec, x, tag in ((old, 40, "V9"), (new, 980, "V10")):
        m = draw_map(spec, px, (-44.5, 45.5, -45, 45), labels=True, detail=False)
        for s, v in spec["sites"].items():
            p = np.array(v["poly"], float)
            m.text(p[:, 0].min() + 2.2 if s == "A" else p[:, 0].max() - 2.2, p[:, 1].max() - 2.2, s, 2.4, bold="Bold")
        pg.put(m, x, 170)
        pg.t(x + 14, 160, tag, 34, bold="Bold")
    pg.box(40, 1090, 1880, 1470, (16, 21, 30, 255), (52, 62, 78, 255))
    a, b = ro["data"], rn["data"]
    score = lambda r: f"{sum(q['ok'] for q in r['rules'])} of {len(r['rules'])}"
    val = lambda r, n: next(q["value"] for q in r["rules"] if q["rule"] == n)
    rows = [("Rules passed", score(ro), score(rn), "all"),
            ("Longest sightline", f"{a['Longest sightline']['m']} m", f"{b['Longest sightline']['m']} m", "35 m (0.5 m tolerance)"),
            ("Typical sightline", f"{a['median_sight']} m", f"{b['median_sight']} m", "shorter, more turns"),
            ("Spawn to site sightlines", val(ro, "No view from attacker spawn into a site").split()[0], "0", "0"),
            ("Ground used by attacker spawn", f"{a['dead_space']:.0f} %", f"{b['dead_space']:.0f} %", "22 % or less"),
            ("Typical A Long width", f"{a['lanes']['A Long'][1]:.1f} m", f"{b['lanes']['A Long'][1]:.1f} m", "about 7 m"),
            ("Defender lead at A / B", " / ".join(f"{a['timing'][s][0] - a['timing'][s][1]:.1f}" for s in "AB") + " s",
             " / ".join(f"{b['timing'][s][0] - b['timing'][s][1]:.1f}" for s in "AB") + " s", "3.0 to 4.5 s"),
            ("Stair width", "2.6 m", "3.5 m", "3.5 m or more")]
    for x, s in ((70, "MEASURED"), (640, "V9"), (980, "V10"), (1330, "TARGET")):
        pg.t(x, 1120, s, 17, DIM)
    for i, (n, o, v, t) in enumerate(rows):
        y = 1158 + i * 38
        pg.t(70, y, n, 20)
        pg.t(640, y, o, 21, RED if i != 2 else WHITE, "Bold")
        pg.t(980, y, v, 21, TEAL, "Bold")
        pg.t(1330, y, t, 19, DIM)
    pg.save("before_after.png")


if __name__ == "__main__":
    strategy()
    before_after()

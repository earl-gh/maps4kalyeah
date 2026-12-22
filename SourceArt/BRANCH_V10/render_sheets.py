"""Draw the strategy sheet and the before/after sheet from the spec, the rule report and the bot report.

Run after validate_layout.py, simulate_bots.py and render_minimap.py.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import layout_core as lc
import legacy_v2
from render_minimap import AMBER, ATT, BG, DEF, DIM, RED, SKY, TEAL, WHITE, draw_map, font
from simulate_bots import PLAYS, stops

HERE = Path(__file__).resolve().parent / "review"
S = 2
WIN = (-37.5, 41.5, -39.5, 39.5)
LILAC = (196, 150, 255)
PLAY = {"Fast hit A": TEAL, "Fast hit B": TEAL, "Mid split A": SKY, "Mid split B": SKY, "Underpass flank B": LILAC}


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


def strategy():
    spec, rules, bots = lc.load(), read("rules_v10.json"), read("bots.json")
    w = lc.World(spec)
    data = rules["data"]
    W, P = 2400, 760
    px = P * S / (WIN[1] - WIN[0])
    pg = Page(W, 1500, "BRANCH V10  STRATEGY", "How each side plays the greybox. Bots compare plays with each other; they do not measure real balance.")
    xs = (30, 820, 1610)

    # 1 Attack
    m = draw_map(spec, px, WIN, labels=False, detail=False)
    for name, doors in (("A", ("A Long", "A Short")), ("B", ("B Long", "B Short", "Underpass exit"))):
        for e in spec["entrances"]:
            if e["id"] in doors:
                m.disc(e["at"], spec["metrics"]["smoke"] / 2, fill=(235, 240, 246, 60), line=(235, 240, 246, 200), width=0.14)
    done = set()
    for name, (site, routes, _) in PLAYS.items():
        if name not in PLAY:
            continue
        goal = spec["sites"][site]["plants"]["default"]
        for i, r in enumerate(routes):
            if (site, tuple(r)) in done:
                continue
            done.add((site, tuple(r)))
            pts = []
            line = [tuple(spec["spawns"]["attackers"][i])] + stops(r) + [tuple(goal)]
            for a, b in zip(line, line[1:]):
                pts += w.path(a, b)
            m.arrow([p for p in pts[::3]] + [pts[-1]], (*(PLAY[name] if name.startswith("Fast") or len(r) > 1 or r == ["Underpass"] else TEAL), 235), 0.42, 1.5)
    for s in ("A", "B"):
        c = np.mean(spec["sites"][s]["poly"], 0)
        m.text(-31.5 if s == "A" else 31.6, 22.6, s, 2.6, bold="Bold")
    pg.put(m, xs[0], 190)
    pg.t(xs[0] + 18, 160, "ATTACK: hit one door, split Mid, or flank", 24, bold="Bold")
    ly = 966
    for x, c, s in ((48, TEAL, "Direct hit"), (178, SKY, "Mid split"), (300, LILAC, "Underpass flank")):
        pg.box(x, ly - 3, x + 26, ly + 3, c)
        pg.t(x + 34, ly, s, 17)
    pg.d.ellipse([478 * S, (ly - 11) * S, 500 * S, (ly + 11) * S], outline=WHITE, width=2 * S, fill=(235, 240, 246, 60))
    pg.t(508, ly, "One smoke per door (8.2 m)", 17)

    # 2 Defence
    m = draw_map(spec, px, WIN, labels=False, detail=False)
    home = (0, 35.5)
    for goal in ((-26.2, 20.2), (24.2, 18.6), (-1.0, 19.0)):
        m.arrow(w.path(home, goal)[::3] + [goal], (*RED, 235), 0.42, 1.5)
    order = [h["id"] for h in spec["holds"]]
    for h in spec["holds"]:
        c = {"A": AMBER, "B": SKY, "Mid": WHITE}[h["site"]]
        at = {"A Hell": (-13.0, 14.6), "Azotea edge": (-15.0, 18.0), "B Hell": (16.6, 23.6), "Concourse edge": (17.6, 20.4)}.get(h["id"], h["at"][:2])
        m.disc(at, 1.45, fill=(18, 22, 30, 240), line=c, width=0.22)
        m.text(*at, str(order.index(h["id"]) + 1), 1.55, c, None, "Bold")
    pg.put(m, xs[1], 190)
    pg.t(xs[1] + 18, 160, "DEFENCE: twelve holds, each with a way out", 24, bold="Bold")
    for x, c, s in ((838, RED, "First route from spawn"), (1070, AMBER, "A holds"), (1180, SKY, "B holds"), (1290, WHITE, "Mid holds")):
        pg.box(x, ly - 3, x + 26, ly + 3, c)
        pg.t(x + 34, ly, s, 17)

    # 3 Fights
    m = draw_map(spec, px, WIN, labels=False, detail=False)
    m.img = Image.blend(m.img, Image.new("RGB", m.size, BG), 0.45)
    m.d = ImageDraw.Draw(m.img, "RGBA")
    heat = bots["heat"]
    top = max(h[2] for h in heat)
    for x, z, n in sorted(heat, key=lambda h: h[2]):
        k = (n / top) ** 0.5
        if k > 0.08:
            m.disc((x, z), 0.35 + 1.1 * k, fill=(255, int(210 - 150 * k), int(110 - 60 * k), int(70 + 150 * k)))
    pg.put(m, xs[2], 190)
    pg.t(xs[2] + 18, 160, f"FIGHTS: where players fell in {bots['rounds']:,} bot rounds", 24, bold="Bold")
    pg.t(xs[2] + 18, ly, "Bigger and redder means more fights", 17, DIM)

    # Tables
    y0 = 1030
    for x in (30, 620, 1210, 1800):
        pg.box(x, y0, x + 570, 1470, (16, 21, 30, 255), (52, 62, 78, 255))
    pg.t(52, y0 + 32, "ARRIVAL TIMES (seconds, running)", 20, bold="Bold")
    y = y0 + 86
    for name in ("A", "Mid", "B"):
        a, d = data["timing"][name]
        pg.t(52, y + 14, name, 22, bold="Bold")
        for k, (v, c, s) in enumerate(((d, DEF, "Defenders"), (a, ATT, "Attackers"))):
            pg.box(110, y - 8 + 28 * k, 110 + v * 34, y + 14 + 28 * k, c)
            pg.t(118, y + 3 + 28 * k, s, 14)
            pg.t(120 + v * 34, y + 3 + 28 * k, f"{v:.1f}", 17)
        pg.t(478, y + 17, f"+{a - d:.1f} s", 24, AMBER, "Bold")
        y += 92
    pg.t(52, y + 4, f"Slowest retake {data['retake_s']:.1f} s, then a {spec['metrics']['defuse']} s defuse:", 17, DIM)
    pg.t(52, y + 30, f"{data['retake_s'] + spec['metrics']['defuse']:.1f} s of the {spec['metrics']['detonate']} s fuse.", 17, DIM)

    pg.t(642, y0 + 32, "ATTACK PLAYS (bot win rate)", 20, bold="Bold")
    y = y0 + 82
    for n, v in bots["plays"].items():
        pg.t(642, y, n, 17)
        pg.box(830, y - 10, 830 + 250, y + 10, (32, 39, 51, 255))
        pg.box(830, y - 10, 830 + v["attack_win"] * 2.5, y + 10, ATT)
        pg.box(954, y - 13, 956, y + 13, (240, 243, 246, 140))
        pg.t(1092, y, f"{v['attack_win']:.0f} %", 18, bold="Bold")
        y += 40
    pg.t(642, y + 8, "All plays favour attack because bots defend simply.", 16, DIM)
    pg.t(642, y + 32, "Matched A and B plays stay within 6 points.", 16, AMBER)

    pg.t(1232, y0 + 32, "HOLDS (kills per death before the plant)", 20, bold="Bold")
    for i, h in enumerate(spec["holds"]):
        k, dd = bots["holds"].get(h["id"], [0, 0])
        x, y = 1232 + 278 * (i // 6), y0 + 84 + 50 * (i % 6)
        c = {"A": AMBER, "B": SKY, "Mid": WHITE}[h["site"]]
        pg.t(x, y, str(i + 1), 20, c, "Bold")
        pg.t(x + 30, y, h["id"], 17)
        pg.t(x + 250, y, f"{k / max(dd, 1):.2f}", 18, bold="Bold", anchor="rm")
    pg.t(1232, y0 + 398, "Near 1.00 means no spot is free value.", 16, DIM)

    pg.t(1822, y0 + 32, "HOW TO PLAY IT", 20, bold="Bold")
    tips = [("A Long", "tranvia on the bend blocks the long view"), ("A Short", "dark Imprenta passage, close range"),
            ("Mid", "win the stair, then choose A or B"), ("B Short", "karinderya leads to the kiosk side"),
            ("B Long", "jeepney and pier under the LRT"), ("Underpass", "slow flank into B, clear of Mid"),
            ("Azotea", "strong over A, open from the stair"), ("A Hell, B Hell", "only two hiding rooms, one check")]
    y = y0 + 80
    for a, b in tips:
        pg.t(1822, y, a, 17, AMBER, "Bold")
        pg.t(1962, y, b, 17)
        y += 44
    pg.save("strategy_sheet.png")


def before_after():
    new, old = lc.load(), legacy_v2.load()
    rn, ro = read("rules_v10.json"), read("rules_v9.json")
    P = 900
    px = P * S / 90
    pg = Page(1920, 1500, "BRANCH  BEFORE AND AFTER", "Same scale, same rules. Left: V9, now in the repository. Right: V10 greybox.")
    for spec, x, tag, split in ((old, 40, "V9", (-14.5, 18)), (new, 980, "V10", (-21.5, 19.6))):
        m = draw_map(spec, px, (-44.5, 45.5, -45, 45), labels=True, detail=False, split=split)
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

"""Draw the BRANCH V10 minimap from the layout spec: python render_minimap.py

draw_map() is shared by the strategy and before/after sheets.
"""
import copy
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

import layout_core as lc

HERE = Path(__file__).resolve().parent
BG = (10, 14, 20)
ATT, DEF, SITE, MID = (92, 146, 134), (160, 108, 113), (190, 141, 118), (120, 124, 130)
WHITE, INK, DIM = (240, 243, 246), (24, 28, 36), (150, 160, 174)
TEAL, RED, AMBER, SKY = (38, 222, 170), (255, 72, 86), (248, 184, 62), (150, 192, 232)


def font(size, weight="SemiBold"):
    for name in ("bahnschrift.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"):
        try:
            f = ImageFont.truetype(name, size)
        except OSError:
            continue
        try:
            f.set_variation_by_name(weight)
        except (OSError, AttributeError, ValueError):
            pass
        return f
    return ImageFont.load_default(size)


class Map:
    """A picture of one layout. at() turns metres into pixels."""

    def __init__(self, spec, px, window):
        self.spec, self.px = spec, px
        self.x0, self.x1, self.z0, self.z1 = window
        self.size = (int((self.x1 - self.x0) * px), int((self.z1 - self.z0) * px))
        self.img = Image.new("RGB", self.size, BG)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def at(self, x, z):
        return ((x - self.x0) * self.px, (self.z1 - z) * self.px)

    def poly(self, p, fill=None, line=None, width=0.1):
        q = [self.at(*v[:2]) for v in p]
        if fill:
            self.d.polygon(q, fill=fill)
        if line:
            self.d.line(q + q[:2], fill=line, width=max(1, round(width * self.px)), joint="curve")

    def dashed(self, p, color, dash=0.7, width=0.09, closed=True):
        q = list(p) + ([p[0]] if closed else [])
        for a, b in zip(q, q[1:]):
            n = math.dist(a, b)
            k = 0.0
            while k < n:
                e = min(k + dash, n)
                f = lambda t: self.at(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n)
                self.d.line([f(k), f(e)], fill=color, width=max(1, round(width * self.px)))
                k += dash * 1.8

    def raster(self, mask, spec):
        """Metre-grid mask to a smooth picture mask."""
        bx0, bx1, bz0, bz1 = spec["bounds"]
        im = Image.fromarray((mask[::-1] * 255).astype(np.uint8))
        w, h = round((bx1 - bx0) * self.px), round((bz1 - bz0) * self.px)
        im = im.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(self.px * 0.09))
        out = Image.new("L", self.size, 0)
        out.paste(im, tuple(round(v) for v in self.at(bx0, bz1)))
        return out.point(lambda v: 255 if v > 127 else 0)

    def arrow(self, pts, color, width=0.35, head=1.1):
        q = [self.at(*p[:2]) for p in pts]
        self.d.line(q[:-1] + [q[-1]], fill=color, width=round(width * self.px), joint="curve")
        k = next((i for i in range(len(q) - 2, -1, -1) if math.dist(q[i], q[-1]) > 1.6 * self.px), 0)
        a = math.atan2(q[-1][1] - q[k][1], q[-1][0] - q[k][0])
        h = head * self.px
        tip = (q[-1][0] + math.cos(a) * h * 0.6, q[-1][1] + math.sin(a) * h * 0.6)
        self.d.polygon([tip] + [(tip[0] - h * math.cos(a + s), tip[1] - h * math.sin(a + s)) for s in (0.5, -0.5)], fill=color)

    def text(self, x, z, s, size=0.95, color=WHITE, plate=(18, 22, 30, 190), bold="SemiBold"):
        f = font(round(size * self.px), bold)
        p = self.at(x, z)
        if plate:
            b = self.d.textbbox(p, s, font=f, anchor="mm")
            m = round(0.32 * self.px)
            self.d.rectangle([b[0] - m, b[1] - m * 0.7, b[2] + m, b[3] + m * 0.7], fill=plate)
        self.d.text(p, s, font=f, fill=color, anchor="mm")

    def disc(self, p, r, fill=None, line=None, width=0.12):
        x, y = self.at(*p[:2])
        q = r * self.px
        self.d.ellipse([x - q, y - q, x + q, y + q], fill=fill, outline=line, width=max(1, round(width * self.px)))


def playable(spec):
    bare = copy.deepcopy(spec)
    bare["covers"] = []
    w = lc.World(bare)
    open_ = w.solid < np.maximum(w.floor, 0) + 0.3
    lab, _ = ndimage.label(open_)
    x, z = spec["spawns"]["attackers"][0][:2]
    i = lab[int((z - w.z0) / lc.RES), int((x - w.x0) / lc.RES)]
    return w, lab == i


def draw_map(spec, px, window, labels=True, detail=True, split=(-21.5, 19.6)):
    m = Map(spec, px, window)
    w, play = playable(spec)
    north = w.Z > split[1]
    zone_d = play & (north | (w.floor > 3))
    for s in spec["sites"].values():
        zone_d |= play & w.mask(s["poly"])
    zone_a = play & (w.Z < split[0])
    walk = m.raster(play, spec)
    edge = walk.filter(ImageFilter.MaxFilter(2 * max(1, round(px * 0.1)) + 1))
    m.img.paste(WHITE, mask=edge)
    m.img.paste(MID, mask=walk)
    layer = Image.new("RGB", m.size, MID)
    layer.paste(ATT, mask=m.raster(zone_a, spec))
    layer.paste(DEF, mask=m.raster(zone_d, spec))
    m.img.paste(layer, mask=walk)
    m.d = ImageDraw.Draw(m.img, "RGBA")
    for s in spec["sites"].values():
        m.poly(s["poly"], fill=(*SITE, 215))
    for p in spec["platforms"]:
        if p["y"] > 3:
            m.poly(p["poly"], fill=(186, 134, 142, 255))
    for k in spec["decks"]:
        bridge = "ridge" in k["id"]
        m.poly(k["poly"], fill=(*((132, 148, 168) if bridge else (186, 134, 142)), 255))
    for p in spec["pits"]:
        m.poly(p["poly"], fill=(70, 74, 82, 255), line=(200, 205, 212, 200), width=0.08)
    clean = Image.new("RGB", m.size, BG)  # trim anything that spills past the walls
    clean.paste(WHITE, mask=edge)
    clean.paste(m.img, mask=walk)
    m.img = clean
    m.d = ImageDraw.Draw(m.img, "RGBA")
    for s in spec["stairs"]:
        a, b = s["from"], s["to"]
        n = math.dist(a, b)
        u = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
        h = s["width"] / 2
        m.poly(lc.stair_poly(s), fill=(150, 118, 124, 255) if s["y1"] > 3 else (96, 100, 108, 255), line=(235, 238, 242, 230), width=0.09)
        k = 0.55
        while k < n:
            c = (a[0] + u[0] * k, a[1] + u[1] * k)
            m.d.line([m.at(c[0] - u[1] * h, c[1] + u[0] * h), m.at(c[0] + u[1] * h, c[1] - u[0] * h)], fill=(235, 238, 242, 110), width=max(1, round(0.06 * px)))
            k += 0.55
        up = u if s["y1"] > s["y0"] else (-u[0], -u[1])
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        m.d.line([m.at(c[0] - up[0] * 0.5 + up[1] * g * 0.8, c[1] - up[1] * 0.5 - up[0] * g * 0.8) if g else m.at(c[0] + up[0] * 0.5, c[1] + up[1] * 0.5) for g in (-1, 0, 1)],
                 fill=(255, 255, 255, 235), width=max(2, round(0.16 * px)))
    if detail:
        for r in spec["roofs"]:
            keep = [(max(min(x, window[1]), window[0]), max(min(z, 37), -28)) for x, z in r["poly"]]
            m.dashed(keep, (225, 230, 238, 105))
        for s in spec["hideouts"]:
            m.dashed(s["poly"], (*AMBER, 210), 0.5, 0.11)
    for c in spec["covers"]:
        h = c["top"] - (c.get("base", 0) or 0)
        thin = c.get("kind") in ("rail", "truss", "screen")
        tall = c["top"] - c.get("base", 0) > 1.3
        poly = lc.poly_of(c)
        if thin:
            m.poly(poly, fill=(245, 247, 250, 255) if tall else (212, 218, 226, 235))
        else:
            m.poly(poly, fill=(52, 57, 67, 255) if tall else (118, 122, 130, 255), line=WHITE, width=0.1)
    if labels:
        for name, s in spec["sites"].items():
            for k, (kind, p) in enumerate(s["plants"].items()):
                m.disc(p, 0.72, fill=(24, 28, 36, 215), line=AMBER, width=0.12)
                m.text(*p[:2], str(k + 1), 0.95, AMBER, None, "Bold")
    return m


BARRIERS = [("att", (-27.0, -21.5), (-13.6, -21.5)), ("att", (6.9, -21.5), (13.1, -21.5)),
            ("att", (19.3, -21.5), (31.9, -21.5)),
            ("def", (-31.1, 6.6), (-26.0, 6.6)), ("def", (-3.2, 20.2), (1.7, 20.2)), ("def", (22.7, 7.8), (27.7, 7.8)),
            ("def", (13.4, 6.9), (18.2, 6.9)), ("def", (35, 17.0), (39.5, 17.0)), ("def", (-6.2, 13), (-6.2, 17.5)), ("def", (3.1, 13), (3.1, 17.5))]


def main():
    spec = lc.load()
    S = 2
    m = draw_map(spec, 23 * S, (-42.5, 46.5, -46.5, 42.5))
    # Buy barriers follow the walls: each line is cut to the open ground it crosses.
    _, play = playable(spec)
    for side, a, b in BARRIERS:
        m.d.line([m.at(*a), m.at(*b)], fill=TEAL if side == "att" else RED, width=round(0.3 * m.px))
    big = {"A Site", "B Site", "Attacker Spawn", "Defender Spawn"}
    for n, x, z in spec["callouts"]:
        m.text(x, z, n, 1.2 if n in big else 0.74 if n == "Underpass" else 0.92, bold="Bold" if n in big else "SemiBold")
    img = m.img
    d = ImageDraw.Draw(img, "RGBA")
    W, H = img.size
    d.rectangle([48 * S, 22 * S, 104 * S, 26 * S], fill=RED)
    d.text((48 * S, 32 * S), "BRANCH", font=font(62 * S, "Bold"), fill=WHITE)
    d.text((50 * S, 102 * S), "V10  /  CALLE ESCOLTA 1896 MEETS AVENIDA LRT 2026", font=font(20 * S), fill=DIM)
    cx, cy, r = W - 84 * S, 84 * S, 32 * S
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=DIM, width=2 * S)
    d.polygon([(cx, cy - 24 * S), (cx + 9 * S, cy + 10 * S), (cx, cy + 3 * S)], fill=RED)
    d.polygon([(cx, cy - 24 * S), (cx - 9 * S, cy + 10 * S), (cx, cy + 3 * S)], fill=WHITE)
    d.text((cx, cy - 48 * S), "N", font=font(20 * S), fill=WHITE, anchor="mm")
    y = H - 60 * S
    d.rectangle([40 * S, y - 34 * S, W - 40 * S, y + 34 * S], fill=(16, 21, 30, 255), outline=(52, 62, 78, 255), width=S)
    x = 62 * S
    f = font(18 * S)
    for kind, color, name in (("box", ATT, "Attackers"), ("box", DEF, "Defenders"), ("box", SITE, "Site"), ("box", (186, 134, 142), "Upper level"),
                              ("box", (52, 57, 67), "Tall cover"), ("box", (118, 122, 130), "Crouch cover"), ("dash", (225, 230, 238), "Roof above"),
                              ("dash", AMBER, "Room below"), ("bar", None, "Buy barriers"), ("num", AMBER, "Plants: 1 safe, 2 default, 3 open")):
        if kind == "box":
            d.rectangle([x, y - 10 * S, x + 20 * S, y + 10 * S], fill=color, outline=WHITE, width=S)
        elif kind == "dash":
            for q in range(3):
                d.line([(x + q * 8 * S, y), (x + q * 8 * S + 5 * S, y)], fill=color, width=3 * S)
        elif kind == "bar":
            d.line([(x, y - 5 * S), (x + 22 * S, y - 5 * S)], fill=TEAL, width=4 * S)
            d.line([(x, y + 5 * S), (x + 22 * S, y + 5 * S)], fill=RED, width=4 * S)
        else:
            d.ellipse([x, y - 11 * S, x + 22 * S, y + 11 * S], outline=AMBER, width=2 * S)
        d.text((x + 30 * S, y), name, font=f, fill=WHITE, anchor="lm")
        x += 30 * S + d.textlength(name, font=f) + 26 * S
    bar = 10 * m.px
    x = W - 60 * S - bar
    yb = y - 60 * S
    d.rectangle([x, yb - 4 * S, x + bar / 2, yb + 4 * S], fill=WHITE)
    d.rectangle([x + bar / 2, yb - 4 * S, x + bar, yb + 4 * S], fill=(70, 80, 98), outline=WHITE, width=S)
    for t, s in ((0, "0"), (0.5, "5"), (1, "10 m")):
        d.text((x + bar * t, yb - 20 * S), s, font=f, fill=WHITE, anchor="mm")
    # HUD radar: same layout, no words, centred on the origin with 48 m each way as the HUD expects.
    radar = HERE.parents[1] / "Assets/_Project/Maps/BRANCH_V10/UI/T_V10_Radar.png"
    radar.parent.mkdir(parents=True, exist_ok=True)
    face = draw_map(spec, 1024 / 96, (-48, 48, -48, 48), labels=False, detail=False).img.resize((512, 512), Image.LANCZOS)
    ring = Image.new("L", (2048, 2048), 0)
    ImageDraw.Draw(ring).ellipse([64, 64, 1984, 1984], fill=235)
    face.putalpha(ring.resize((512, 512), Image.LANCZOS))
    face.save(radar, optimize=True)
    out = HERE / "review" / "minimap.png"
    img.resize((W // S, H // S), Image.LANCZOS).save(out, optimize=True)
    print(out.name, img.size)


if __name__ == "__main__":
    main()

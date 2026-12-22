"""Variants and wear states for every surface of the map, painted with the same strokes as the clean set.

Run: python corner/paint_variants.py [--only plaster_peeled,rolap_rust] [--jobs 4]
A variant is a clean painting plus states. Each state is something Manila does to a wall: rain, sun, salt air, soot, hands, plants.
States stay large, soft and low in contrast between knee and head height, so they never compete with a player.
"""
import argparse
import math
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

import layers
import paint_textures as P
from paint_textures import OUT, S, Canvas, rgb


# Tools -----------------------------------------------------------------------
def cloud(k, size, stretch=1.0):
    """Soft tileable noise, 0 to 1. size is the width of a blob in pixels, stretch pulls it upright."""
    n = np.fft.fft2(k.r.standard_normal((S, S)))
    fy, fx = np.meshgrid(np.fft.fftfreq(S), np.fft.fftfreq(S), indexing="ij")
    h = np.fft.ifft2(n * np.exp(-((fx * size) ** 2 + (fy * size * stretch) ** 2) * 8)).real
    h = np.argsort(np.argsort(h.ravel())).reshape(S, S) / (S * S)  # even spread, so a cover of 0.2 means a fifth of the wall
    return h


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def through(k, mask, paint, lift=0.0):
    """Paint on a copy, then let it show only through the mask."""
    keep, high = k.c.copy(), k.h.copy()
    paint(k)
    m = mask[..., None]
    k.c = keep * (1 - m) + k.c * m
    k.h = high * (1 - mask) + k.h * mask + mask * lift


# States ----------------------------------------------------------------------
def peel(cover=0.2, under="A89778", size=70, deep=2.2):
    """The coat has come off and shows what is below, with a pale broken edge."""
    def f(k):
        n = cloud(k, size) * 0.75 + cloud(k, size / 4) * 0.25
        t = np.quantile(n, 1 - cover)
        rim, hole = step(t - 0.035, t - 0.02, n), step(t, t + 0.012, n)
        k.c = k.c * (1 - rim[..., None] * 0.55) + np.clip(k.c * 1.16, 0, 1) * rim[..., None] * 0.55
        u = rgb(under)
        lo, hi = ("".join(f"{int(np.clip(c * q, 0, 1) * 255):02X}" for c in u) for q in (0.86, 1.12))
        through(k, hole, lambda c: (c.wash(150, 40, 26, [under, lo, hi], 0.9, lift=0.25), c.wash(90, 12, 3, [lo], 0.3, (0.5, 1.1), 0.5)), -deep)
        k.c *= 1 - 0.16 * (step(t, t + 0.01, n) - step(t + 0.02, t + 0.05, n))[..., None]
    return f


def moss(cover=0.16, colours=("73804F", "5F6E43", "86905E"), size=60, alpha=0.75):
    """Green film where water sits."""
    def f(k):
        n = cloud(k, size) * 0.7 + cloud(k, 12) * 0.3
        t = np.quantile(n, 1 - cover)
        through(k, step(t - 0.05, t + 0.09, n) * alpha, lambda c: c.wash(420, 11, 7, colours, 0.75, lift=0.4))
    return f


def runs(n=26, colour="8B7D69", alpha=0.17, long=120):
    """Rain has washed dust down the wall in long soft streaks."""
    def f(k):
        for _ in range(n):
            x, y = k.r.uniform(0, S, 2)
            q = k.r.uniform(0.5, 1.2)
            k.dab(x, y, long * q, k.r.uniform(4, 15), math.pi / 2, rgb(colour), alpha * k.r.uniform(0.5, 1.2), 0, 1.0, 0.45)
    return f


def soot(cover=0.35, colour="5B524C", alpha=0.2):
    """Lamp smoke and traffic: one broad breath of grey."""
    def f(k):
        m = (step(1 - cover - 0.5, 1 - cover + 0.5, cloud(k, 90) * 0.8 + cloud(k, 20) * 0.2) * alpha)[..., None]
        k.c = k.c * (1 - m) + rgb(colour) * m
    return f


def rust(cover=0.14, size=46, drips=14, alpha=0.9):
    """Salt air on steel: orange at the edge, brown inside, and a run below."""
    def f(k):
        n = cloud(k, size) * 0.7 + cloud(k, 10) * 0.3
        t = np.quantile(n, 1 - cover)
        through(k, step(t - 0.05, t, n) * alpha, lambda c: c.wash(300, 12, 8, ["B0683A", "C07C47", "A35C33"], 0.85, lift=0.6), -0.3)
        through(k, step(t + 0.03, t + 0.07, n) * alpha, lambda c: c.wash(260, 10, 7, ["7C4A33", "6B4030", "8A5638"], 0.85, lift=0.8), -0.4)
        ys, xs = np.nonzero(n > t + 0.02)
        for i in k.r.integers(0, len(ys), drips) if len(ys) else []:
            k.dab(xs[i], (ys[i] + 34) % S, 38, 2.6, math.pi / 2, rgb("A8683F"), 0.34, 0, 1.2, 0.2)
    return f


def cracks(n=3, colour="6F6455", steps=16, wide=1.2):
    def f(k):
        for _ in range(n):
            x, y = k.r.uniform(0, S, 2)
            a = k.r.uniform(0, 6.3)
            p = k.wander(x, y, a, steps, 15, 0.75)
            k.line(p, wide, rgb(colour), 0.55, -1.2)
            k.line(k.wander(*p[steps // 2], a + 0.9, steps // 2, 11, 0.6), wide * 0.75, rgb(colour), 0.45, -0.8)
    return f


def lichen(n=60, colours=("D9D6BE", "C9C7A6", "B9A96A")):
    def f(k):
        for _ in range(n // 6):
            cx, cy = k.r.uniform(0, S, 2)
            for _ in range(7):
                q = k.r.uniform(3, 10)
                k.dab((cx + k.r.normal(0, 22)) % S, (cy + k.r.normal(0, 22)) % S, q, q * 0.8, k.r.uniform(0, 3), rgb(colours[k.r.integers(len(colours))]), 0.5, 0.3, 1.8, 0.2)
    return f


def scuffs(n=70, light="FFFFFF", alpha=0.2, angle=(0, math.pi), long=20):
    """Hands, carts and keys leave short pale marks."""
    return lambda k: k.wash(n, long, 1.5, [light], alpha, angle, 0.35, 0.1)


def fade(amount=0.25, to="D8CDBB"):
    def f(k):
        m = (cloud(k, 120)[..., None] * 0.6 + 0.4) * amount
        k.c = k.c * (1 - m) + rgb(to) * m
    return f


def wet(amount=0.3, tint="5E6875"):
    """Rain has just stopped: darker, cooler, calm."""
    def f(k):
        m = step(0.05, 0.95, cloud(k, 80))[..., None] * amount + amount * 0.5
        k.c = k.c * (1 - m) + k.c * rgb(tint) * m * 1.35
        k.h *= 0.6
    return f


def patches(n=3, colours=("E9E0CC",), lift=0.6):
    """Square repairs, brushed on by hand."""
    def f(k):
        for _ in range(n):
            k.dab(*k.r.uniform(0, S, 2), k.r.uniform(40, 84), k.r.uniform(28, 56), k.r.uniform(-0.08, 0.08), rgb(colours[k.r.integers(len(colours))]), 0.62, lift, 5, 0.18)
    return f


# Clean surfaces the first set did not have --------------------------------------
def tones(h, spread=0.1):
    c = rgb(h)
    return ["".join(f"{int(np.clip(q * f, 0, 1) * 255):02X}" for q in c) for f in (1, 1 - spread, 1 + spread, 1 - spread / 2, 1 + spread / 2)]


def wash_of(colour):
    """Lime wash in another pigment: ochre, indigo, brick dust, copper green."""
    def f(k):
        k.wash(260, 74, 40, tones(colour, 0.06), 0.4, lift=0.15)
        k.wash(120, 70, 24, tones(colour, 0.10), 0.16, (-0.5, 0.5), 0.06)
    return f


def painted_wood(colour):
    def f(k):
        k.wash(240, 130, 13, tones(colour, 0.08), 0.5, (-0.03, 0.03), 0.3)
        k.wash(260, 90, 2.2, tones(colour, 0.22)[1:3], 0.22, (-0.02, 0.02), 0.5, 0.1)
    return f


def enamel(colour):
    def f(k):
        k.wash(150, 100, 50, tones(colour, 0.05), 0.35, lift=0.05, bristle=0.1)
        k.wash(60, 60, 6, tones(colour, 0.12), 0.14, (1.4, 1.75), 0.1, 0.2)
    return f


def cast(k):
    """Concrete poured against boards: faint board lines and a few air holes."""
    k.wash(240, 70, 36, ["B7B7B6", "ACADAE", "C2C1BE", "B2B0AC"], 0.36, lift=0.15)
    for y in range(0, S, 128):
        k.line([(x, y + 2) for x in range(0, S + 1, 32)], 1.1, rgb("9C9C9C"), 0.3, -0.6)
    for _ in range(46):
        q = k.r.uniform(1.2, 3)
        k.dab(*k.r.uniform(0, S, 2), q, q, 0, rgb("8F8F90"), 0.5, -0.8, 1.6, 0)


def hollow(k):
    """Raw hollow block, gritty and grey."""
    k.wash(260, 30, 22, ["A9A7A2", "9C9A96", "B5B2AB", "A3A09A"], 0.42, lift=0.4)
    k.wash(900, 2.8, 2.2, ["87857F", "C2BFB7"], 0.45, lift=0.6, bristle=0)


def asphalt(k):
    """Rolled asphalt: an even warm grey with fine stone. No patches, so no tile shows."""
    k.wash(300, 70, 44, ["767375", "7A7778", "737072", "787678"], 0.3, lift=0.08)
    k.wash(2600, 1.8, 1.5, ["8F8B89", "646267"], 0.42, lift=0.45, bristle=0)


def terrazzo(k):
    k.wash(160, 80, 44, ["D9D2C4", "CFC7B7", "E2DCD0"], 0.35, lift=0.0, bristle=0.1)
    k.wash(620, 5, 3.4, ["9FA39C", "B98C74", "8C8478", "F2EEE5"], 0.8, lift=0.0, bristle=0)


def tiles(a, b=None, n=8, line="B9B4A8"):
    """Hand-cut square tile, each with its own tone. The 1896 kind is Machuca-like cement tile, the 2026 kind is white glaze."""
    def f(k):
        q = S // n
        for i in range(n):
            for j in range(n):
                c = a if b is None or (i + j) % 2 == 0 else b
                t = tones(c, 0.05)
                k.c[i * q:(i + 1) * q, j * q:(j + 1) * q] = rgb(t[k.r.integers(5)])
        k.wash(120, 50, 20, ["FFFFFF", "8A8274"], 0.06)
        for i in range(n):
            for h in (0, 1):
                p = [(x, i * q) if h else (i * q, x) for x in range(0, S + 1, 32)]
                k.line(p, 1.4, rgb(line), 0.55, -0.7)
    return f


def sheet(colour):
    """Corrugated yero: soft light and dark bands down the sheet, one lap joint."""
    def f(k):
        k.wash(200, 90, 26, tones(colour, 0.07), 0.35, (1.5, 1.64), 0.05)
        x = np.arange(S)
        wave = np.sin(x * 2 * math.pi / 32)
        k.h += np.tile(wave * 5, (S, 1))
        k.c *= (1 + 0.05 * np.tile(np.cos(x * 2 * math.pi / 32), (S, 1)))[..., None]
        k.line([(x, 256) for x in range(0, S + 1, 32)], 2, rgb(tones(colour, 0.3)[1]), 0.4, -1.5)
    return f


def weave(colour, stripe=None, every=128):
    def f(k):
        k.wash(200, 70, 26, tones(colour, 0.09), 0.4, (1.4, 1.75), 0.3)
        if stripe:
            for x in range(0, S, every):
                k.line([(x + every / 4, y) for y in range(0, S + 1, 16)], every / 5, rgb(stripe), 0.62, 0)
        k.wash(260, 26, 2, tones(colour, 0.2)[1:3], 0.2, (1.5, 1.64), 0.4, 0.1)
    return f


def jute(k):
    """Rice sack: coarse cross weave, honey brown."""
    k.wash(200, 46, 30, ["C6A878", "B99B6B", "D2B687", "BFA170"], 0.4, lift=0.2)
    for y in range(0, S, 8):
        k.line([(x, y) for x in range(0, S + 1, 64)], 1.6, rgb("A68A5C"), 0.22, -0.7)
        k.line([(y, x) for x in range(0, S + 1, 64)], 1.6, rgb("DCC398"), 0.2, 0.7)


def wrought(k):
    """Hammered iron under stove black: soft facets, no shine lines."""
    k.wash(320, 17, 13, ["47454C", "3D3C43", "514E54", "424047"], 0.55, lift=0.8, bristle=0.05)


def cast_bronze(k):
    k.wash(220, 40, 26, ["A6803F", "967238", "B58F4C", "8A6A36"], 0.4, lift=0.2)


def poster(ink, field, sun):
    """A theatre bill or notice: frame, one big shape, three lines of type. No real text and no real brand."""
    def f(k):
        k.wash(60, 80, 50, tones(field, 0.05), 0.4, bristle=0.1)
        for a, b in (((26, 26), (486, 26)), ((26, 486), (486, 486)), ((26, 26), (26, 486)), ((486, 26), (486, 486))):
            k.line([a, b], 4, rgb(ink), 0.9, 0)
        for r in range(0, 96, 3):
            k.dab(256, 230 - r, math.sqrt(max(1, 96 ** 2 - r ** 2)), 2.6, 0, rgb(sun), 0.9, 0, 3, 0)
        for i in range(5):
            k.dab(256, 246 + i * 13, 180 - i * 22, 3.4, 0, rgb(ink), 0.85, 0, 3, 0.2)
        for y, w, t in ((350, 190, 14), (392, 150, 8), (424, 170, 5), (446, 120, 5)):
            k.dab(256, y, w, t, 0, rgb(ink), 0.85, 0, 5, 0.25)
    return f


BASE = {n: (fn, base, s) for n, (fn, base, _, s) in P.PAINT.items()}
HAND = lambda fn, base, s=0.7: (fn, base, s)
# name: (clean painting, states, why it exists here)
V = {
    # Lime plaster, 1896
    "plaster_worn": ("plaster", [runs(20), scuffs(60, "FBF4E4", 0.25)], "Street walls after a rainy season"),
    "plaster_peeled": ("plaster", [runs(16), peel(0.13, "B3A184", 80)], "Lime falls off tuff where the wall sweats"),
    "plaster_mossy": ("plaster", [runs(24, "8C8A6B"), moss(0.13, alpha=0.5)], "North walls beside the estero"),
    "plaster_sooty": ("plaster", [soot(0.4, alpha=0.15), runs(30, "7A6E62", 0.2)], "Oil lamps and cooking smoke"),
    "plaster_patched": ("plaster", [patches(4, ("EFE6D2", "DCCBAA")), cracks(1, "B7A283", 10, 0.9)], "Hand repairs after the 1880 earthquake"),
    "plaster_ochre": (HAND(wash_of("DDB26E"), "DDB26E"), [runs(16, "A98350")], "Ochre lime wash"),
    "plaster_indigo": (HAND(wash_of("9FB6C4"), "9FB6C4"), [runs(16, "78919F"), peel(0.05, "DDD6C6", 50, 1.0)], "Indigo (tina) lime wash, a Philippine export dye"),
    "plaster_rose": (HAND(wash_of("DDAE98"), "DDAE98"), [runs(16, "B08672")], "Brick dust lime wash"),
    "plaster_green": (HAND(wash_of("B4C4A6"), "B4C4A6"), [runs(18, "8A9A7E"), moss(0.06, alpha=0.4)], "Copper green lime wash"),
    # Tuff and dressed stone
    "tuff_worn": ("tuff", [scuffs(50, "DACBAE", 0.3), runs(12)], "Corners rubbed by carts"),
    "tuff_mossy": ("tuff", [moss(0.2)], "Plinths that stay wet"),
    "tuff_dark": ("tuff", [soot(0.5, "57504A", 0.36), lichen(40)], "Black crust on old walls"),
    "stone_worn": ("marble", [scuffs(40, "FFFDF4", 0.25), runs(18, "A79775")], "Arch stones"),
    "stone_lichen": ("marble", [runs(18, "9B8E72"), lichen(80), moss(0.05, alpha=0.4)], "Church cornices"),
    "stone_chipped": ("marble", [peel(0.05, "CBB790", 26, 1.6), runs(12, "A79775")], "Sills and steps"),
    "marble_wet": ("marble", [wet(0.22, "9FB0A8"), moss(0.05, ("93A07B", "A7AE8B"), 40, 0.35)], "Basin stone at the water line"),
    # Timber
    "wood_worn": ("wood", [scuffs(150, "B98A67", 0.3, (-0.03, 0.03), 46)], "Handrails and sills"),
    "wood_silver": ("wood", [fade(0.5, "A3968A"), cracks(2, "4E3B2E", 9, 1.0)], "Sun side boards gone grey"),
    "wood_dark": ("wood", [soot(0.6, "3E2C24", 0.35)], "Beams over a kitchen"),
    "joinery_plain": (HAND(painted_wood("8E6546"), "8E6546", 1.2), [], "Narra doors, oiled"),
    "joinery_worn": (HAND(painted_wood("86603F"), "86603F", 1.2), [scuffs(140, "B78E68", 0.35, (-0.03, 0.03), 40), cracks(1, "4B3324", 8, 1.0)], "Doors at hand height"),
    "joinery_grey": (HAND(painted_wood("8C7B69"), "8C7B69", 1.3), [cracks(2, "54463A", 9, 1.0), moss(0.04, alpha=0.4)], "Old warehouse doors"),
    "shutter_green": (HAND(painted_wood("5F7F67"), "5F7F67", 1.0), [], "Persiana in verde paint"),
    "shutter_green_peeled": (HAND(painted_wood("64836B"), "64836B", 1.0), [peel(0.12, "8A6A4C", 34, 1.2)], "The same, ten summers later"),
    "shutter_blue": (HAND(painted_wood("6A8798"), "6A8798", 1.0), [scuffs(50, "A9BEC6", 0.25, (-0.03, 0.03), 30)], "Blue grey oil paint"),
    "shutter_cream": (HAND(painted_wood("CDBB96"), "CDBB96", 1.0), [], "Cream oil paint, looked after"),
    "shutter_oxide": (HAND(painted_wood("8F4F3D"), "8F4F3D", 1.0), [scuffs(50, "B97C67", 0.25, (-0.03, 0.03), 30)], "Red oxide primer paint"),
    "tram_green": (HAND(painted_wood("4C7059"), "4C7059", 0.6), [scuffs(30, "88A48E", 0.2, (-0.03, 0.03), 30)], "Tranvia side panels"),
    "crate_old": ("crate", [soot(0.4, "6B5136", 0.32), cracks(2, "5B4028", 9, 1.0)], "Cases that crossed the sea twice"),
    "crate_wet": ("crate", [wet(0.32), moss(0.04, alpha=0.4)], "Lower cases on wet paving"),
    # Clay roofs
    "teja_lichen": ("teja", [lichen(110), moss(0.07, alpha=0.5)], "Roofs under trees"),
    "teja_dark": ("teja", [soot(0.55, "5A4038", 0.36), runs(16, "6A4A3E")], "Sixty rainy seasons"),
    "teja_new": (HAND(wash_of("C8714C"), "C8714C", 0.8), [], "Replacement tiles, brighter"),
    # Paving
    "granite_wet": ("granite", [wet(0.34)], "Shaded lanes that never dry"),
    "granite_mossy": ("granite", [moss(0.1, alpha=0.5)], "Beside the estero"),
    "granite_polished": ("granite", [fade(0.24, "B9B4AC"), scuffs(40, "CFCAC2", 0.25)], "Where everybody walks"),
    "tile_cement": (HAND(tiles("C9B48E", "8D6A56", 4, "A08C6E"), "C9B48E", 0.4), [scuffs(50, "E5D6B8", 0.2)], "Cement floor tile on the terrace"),
    # Metal, 1896
    "iron_black": (HAND(wrought, "45434A", 0.8), [], "Stove black grilles"),
    "iron_rust": (HAND(wrought, "45434A", 0.8), [rust(0.22, 30)], "Grilles in salt air"),
    "bronze_clean": (HAND(cast_bronze, "A07A3C", 0.4), [], "Bells and lamps"),
    "bronze_green": (HAND(cast_bronze, "94713A", 0.4), [moss(0.35, ("6F9A86", "82AB97", "5F8A78"), 40, 0.75), runs(16, "6F9A86", 0.25)], "Verdigris on the church bells"),
    # Shell, cloth and paper
    "capiz_amber": ("capiz", [fade(0.3, "E3BC7C")], "Panes yellowed by lamp smoke"),
    "capiz_patched": ("capiz", [patches(3, ("F8F0DC", "DDC591"), 0.2)], "New panes among old"),
    "canvas_ecru": (HAND(weave("D9C9A7"), "D9C9A7", 0.8), [runs(12, "A8946E")], "Duck canvas curtains"),
    "canvas_stripe": (HAND(weave("E2D6BC", "B4554A"), "E2D6BC", 0.8), [fade(0.15)], "Striped shop awning"),
    "canvas_blue": (HAND(weave("6E8DA3"), "6E8DA3", 0.8), [fade(0.2)], "Indigo cloth"),
    "jute": (HAND(jute, "C2A474", 0.8), [], "Rice sacks"),
    "jute_wet": (HAND(jute, "C2A474", 0.8), [wet(0.3), runs(8, "7E6844")], "Sacks on the street side"),
    "paper_teatro": (HAND(poster("3A2E2B", "E9D9B8", "B4452F"), "E9D9B8", 0.0), [fade(0.12)], "Theatre bill"),
    "paper_bodega": (HAND(poster("2F4250", "E4DFCB", "C08A34"), "E4DFCB", 0.0), [fade(0.12)], "Shipping notice"),
    "paper_torn": (HAND(poster("4A3B33", "DCCDAA", "7E8F62"), "DCCDAA", 0.0), [peel(0.16, "B9A98A", 60, 0.6), fade(0.2)], "Old bill under the new one"),
    # Concrete, 2026
    "concrete_clean": (HAND(cast, "B4B4B2"), [], "Fresh cast concrete"),
    "concrete_stained": (HAND(cast, "B4B4B2"), [runs(34, "77746F", 0.24)], "Under every ledge"),
    "concrete_cracked": (HAND(cast, "B0B0AE"), [cracks(3, "716F6C"), runs(12, "85827C")], "Settled footings"),
    "concrete_mossy": (HAND(cast, "AEB0AB"), [runs(24, "7C8069", 0.22), moss(0.1, alpha=0.5)], "Under the viaduct drains"),
    "concrete_worn": (HAND(cast, "BDBBB6"), [peel(0.07, "A39A8C", 40, 1.2), scuffs(50, "D8D6D0", 0.25)], "Curbs and columns"),
    "hollow_block": (HAND(hollow, "A5A29C", 1.4), [], "Openings closed with block"),
    "hollow_block_old": (HAND(hollow, "A5A29C", 1.4), [runs(22, "77736A", 0.25), moss(0.06, alpha=0.4)], "The same, left unpainted"),
    "asphalt": (HAND(asphalt, "6A686B", 1.0), [], "Avenida lanes"),
    "asphalt_patched": (HAND(asphalt, "6A686B", 1.0), [patches(4, ("59585D", "7D7A79"), 0.5), cracks(2, "4D4C50")], "After the water company"),
    "terrazzo": (HAND(terrazzo, "D6CFC1", 0.2), [], "Station floor"),
    "tile_white": (HAND(tiles("E4E3DB", None, 8), "E4E3DB", 0.5), [runs(8, "B7AF9D", 0.15)], "Karinderya counter"),
    "tile_teal": (HAND(tiles("8FB3AE", "DAD9CC", 8), "8FB3AE", 0.5), [], "Barber and bakery fronts"),
    # Painted cement, 2026
    "paint_clean": (HAND(wash_of("DCDDD9"), "DCDDD9", 0.4), [], "New coat"),
    "paint_chalky": (HAND(wash_of("DCDDD9"), "DCDDD9", 0.4), [fade(0.35, "EFEDE6"), runs(22, "9C988E")], "Three summers of sun"),
    "paint_peeling": (HAND(wash_of("DCDDD9"), "DCDDD9", 0.5), [peel(0.12, "AFADA8", 60, 1.4), runs(18, "918C82")], "Cheap paint over damp cement"),
    "paint_stained": (HAND(wash_of("DCDDD9"), "DCDDD9", 0.4), [runs(44, "7F7A72", 0.24), moss(0.05, alpha=0.35)], "Below window units"),
    # Sheet metal and enamel, 2026
    "rolap_clean": (HAND(enamel("D5D9DB"), "D5D9DB", 0.3), [scuffs(30, "F4F6F6", 0.2)], "Shutter in service"),
    "rolap_scratched": (HAND(enamel("CDD1D3"), "CDD1D3", 0.4), [scuffs(170, "9AA0A3", 0.35), soot(0.4, "7D7C7A", 0.25)], "Shutter by a loading bay"),
    "rolap_rust": (HAND(enamel("CDD0D0"), "CDD0D0", 0.6), [rust(0.12)], "Shutter that no longer opens"),
    "tin_clean": (HAND(sheet("B9C0C3"), "B9C0C3", 0.5), [], "Galvanised yero"),
    "tin_rust": (HAND(sheet("ADB1B1"), "ADB1B1", 0.5), [rust(0.3, 70)], "Yero after typhoons"),
    "tin_painted": (HAND(sheet("7E9C8B"), "7E9C8B", 0.5), [rust(0.1, 40), fade(0.15)], "Green roof paint"),
    "steel_painted": (HAND(enamel("6E8494"), "6E8494", 0.4), [], "Blue grey rail paint"),
    "steel_chipped": (HAND(enamel("6E8494"), "6E8494", 0.6), [rust(0.09, 22, 8)], "Rail paint at the joints"),
    "gate_green": (HAND(enamel("6F9088"), "6F9088", 0.4), [rust(0.05, 24, 6), scuffs(40, "A3BBB4", 0.2)], "Sheeted gate"),
    "enamel_green": (HAND(enamel("6F9088"), "6F9088", 0.3), [], "Sheeted gate, looked after"),
    "enamel_oxide": (HAND(enamel("9C5F54"), "9C5F54", 0.3), [], "Primer red gate, looked after"),
    "tin_green": (HAND(sheet("7E9C8B"), "7E9C8B", 0.5), [], "Green roof paint, looked after"),
    "gate_red": (HAND(enamel("9C5F54"), "9C5F54", 0.4), [rust(0.06, 24, 6), fade(0.12)], "Primer red gate"),
    "tarp_blue": (HAND(weave("4F83B4"), "4F83B4", 0.7), [], "Trapal"),
    "tarp_faded": (HAND(weave("7A9DB8"), "7A9DB8", 0.7), [patches(2, ("4F83B4", "9CB4C4"), 0.3), fade(0.2)], "Patched trapal"),
    "plastic_red": (HAND(enamel("BD4E43"), "BD4E43", 0.2), [scuffs(80, "D98A80", 0.3)], "Soft drink cases"),
    "plastic_yellow": (HAND(enamel("DDAB45"), "DDAB45", 0.2), [scuffs(80, "F0D08C", 0.3)], "Beer cases"),
    "plastic_blue": (HAND(enamel("4B79A6"), "4B79A6", 0.2), [scuffs(80, "8FB0CC", 0.3)], "Water cases"),
    "enamel_red": (HAND(enamel("B8433A"), "B8433A", 0.1), [scuffs(20, "DA8379", 0.15)], "Jeepney body"),
    "enamel_white": (HAND(enamel("E6E3DA"), "E6E3DA", 0.1), [runs(10, "BDB7A8", 0.15)], "Window frames and units"),
    "glass_dusty": (HAND(enamel("55707F"), "55707F", 0.1), [fade(0.2, "9CA7A6"), runs(12, "8D9694", 0.14)], "Shop glass by the avenue"),
    "chrome_scratched": ("silver", [scuffs(120, "F1F5F7", 0.25), soot(0.3, "8B9299", 0.2)], "Stepped-on bridge plate"),
}


def silver(k):
    """Brushed silver from the V9 bridge, now painted by the same hand as the rest."""
    k.wash(260, 110, 20, ["C9D0D6", "BCC4CB", "D6DCE0", "C2C9CF"], 0.4, (0.5, 0.62), 0.1)
    k.wash(300, 60, 1.6, ["E6EBEE", "AAB3BB"], 0.26, (0.5, 0.62), 0.3, 0.1)


BASE["silver"] = (silver, "C6CDD3", 0.5)


def paint(name):
    clean, states, _ = V[name] if name in V else ("silver", [], "")
    fn, base, strength = BASE[clean] if isinstance(clean, str) else clean
    k = Canvas(base, 1000 + sum(map(ord, name)) * 7)
    fn(k)
    for s in states:
        s(k)
    to8 = lambda q: Image.fromarray((np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8))
    colour, shine = layers.finish(k.c, k.h, sum(map(ord, name)), name)
    to8(colour).save(OUT / f"T_V10_{name}_BC.png", optimize=True)
    to8(shine).resize((256, 256), Image.BOX).save(OUT / f"T_V10_{name}_ORM.png", optimize=True)
    to8(P.normal(k.h, strength)).resize((256, 256), Image.BOX).save(OUT / f"T_V10_{name}_N.png", optimize=True)
    return name


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only")
    a.add_argument("--jobs", type=int, default=4)
    a = a.parse_args()
    names = a.only.split(",") if a.only else ["silver", *V]
    unknown = [n for n in names if n not in V and n != "silver"]
    if unknown:
        raise SystemExit(f"Unknown variant: {unknown}")
    with ProcessPoolExecutor(a.jobs) as pool:
        done = list(pool.map(paint, names))
    print("PAINTED", len(done))
    w = 10
    sheet_ = Image.new("RGB", (w * 160, (len(names) + w - 1) // w * 160))
    for i, n in enumerate(names):
        sheet_.paste(Image.open(OUT / f"T_V10_{n}_BC.png").resize((158, 158), Image.LANCZOS), (i % w * 160, i // w * 160))
    look = P.HERE.parent / "build/corner/variants.jpg"
    look.parent.mkdir(parents=True, exist_ok=True)
    sheet_.save(look, quality=90)


if __name__ == "__main__":
    main()

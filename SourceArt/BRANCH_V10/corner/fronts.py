"""Street fronts of 2026, all shut. A shop closes the way its trade does, so no two neighbours look alike.

Every front stands between a and b, from y0 to y1, and takes the DEEP metres in front of d. It never passes them: the wall is where the
player's collision is. Nothing can be seen through and nothing glows.
"""
import math

import kit as K
import signs as N

DEEP = 0.125
BAYS = []   # every front made: its kind, the middle of its bay, the way it looks. check_footprint.py proves that none is buried in its wall
# What the board over the door says decides the front below it. A trade that is not listed takes the next front of the street.
TRADE = {
    "HARDWARE": "band", "PAKO": "yero", "UKAY-UKAY": "folding", "Labada": "glazed", "ALING NENA STORE": "tindahan", "BANGKO DE LAS ISLAS": "teller",
    "BOTIKA": "counter", "Salon ni Ligaya": "glazed", "PISONET": "folding", "LOTTO": "teller", "SANGLAAN": "teller", "Halo-Halo": "counter",
    "TAPSILOG": "counter", "VULCANIZING": "tyres", "GUPIT": "glazed", "CELLPHONE": "folding", "BIGASAN": "boards", "Panaderya": "tindahan",
    "AYOS SAPATOS": "boards", "Kapihan": "glazed", "Estasyon": "station", "LABASAN": "station", "PASUKAN": "station", "MACHINE SHOP": "yero",
    "TERMINAL": "band", "MANG TOMAS STORE": "tindahan",
}
STREET = ["rolap", "folding", "boards", "gate", "band", "walled", "counter", "yero"]   # for a bay without a name
NARROW = {"glazed": "boards", "teller": "gate", "tindahan": "boards", "counter": "rolap", "tyres": "yero", "folding": "gate", "walled": "boards"}


class Row:
    """The fronts along one building, in order. A front does not come back before two others have passed."""

    def __init__(self, rng):
        self.rng, self.deck, self.last = rng, [], []

    def next(self, spec, wide):
        kind = TRADE.get(spec["text"]) if spec else None
        if kind is None:
            while True:
                if not self.deck:
                    self.deck = self.rng.sample(STREET, len(STREET))
                k = next((k for k, q in enumerate(self.deck) if q not in self.last and (wide or q not in NARROW)), None)
                if k is not None:
                    kind = self.deck.pop(k)
                    break
                self.deck = []
        elif not wide:
            kind = NARROW.get(kind, kind)
        self.last = (self.last + [kind])[-2:]
        return kind


def rolap(w, a, b, y0, y1, d, m="rolap", stripe=None, hood=0.14):
    """A roll-up steel shutter, always down. The slats are one folded sheet. A stripe is a few slats in the second paint."""
    n = max(4, round((y1 - y0 - 0.12) / 0.17))
    K.stone()
    y, h = y0 + 0.1, (y1 - y0 - 0.1) / n
    for k in range(n):
        p = [(y + h * k, d), (y + h * (k + 0.2), d + 0.035), (y + h * (k + 0.85), d + 0.035), (y + h * (k + 1), d)]
        for (q, e), (r, f) in zip(p, p[1:]):
            K.face(stripe if stripe and n * 0.4 <= k < n * 0.62 else m, [w.p(a, q, e), w.p(b, q, e), w.p(b, r, f), w.p(a, r, f)], w.dir(0, (e - f) / 0.035, 1))
    w.block("steel", a, b, y0, y0 + 0.1, d, d + 0.06, 0.012)
    for u in (a, b - 0.07):
        w.block("steel", u, u + 0.07, y0, y1, d, d + 0.08, 0.01)
    w.block(m, a, b, y1 - 0.02, y1 + hood, d - 0.1, d + DEEP, 0.03)
    w.block("iron", (a + b) / 2 - 0.06, (a + b) / 2 + 0.06, y0 + 0.03, y0 + 0.13, d + 0.06, d + 0.09, 0.01)


def band(w, a, b, y0, y1, d, rng):
    """The shutter of a shop that had paint to spare."""
    rolap(w, a, b, y0, y1, d, "paint2", "white")


def walled(w, a, b, y0, y1, d, rng):
    """A shopfront closed for good with hollow blocks, one bill and one card on it."""
    d += 0.05
    rows, y = max(1, round((y1 - y0) / 0.29)), y0
    h = (y1 - y0) / rows
    for r in range(rows):
        u = a - (0.24 if r % 2 else 0)
        while u < b - 0.01:
            e = min(u + 0.48, b)
            if e - max(u, a) > 0.05:
                w.block("chb", max(u, a) + 0.006, e - 0.006, y + 0.006, y + h - 0.006, d - 0.05, d + rng.uniform(-0.008, 0.01), 0)
            u += 0.48
        y += h
    if b - a > 1.5:   # rooms to let, the barangay league, work
        u = a + (b - a) * rng.uniform(0.2, 0.3)
        K.face("bill", [w.p(u, 1.3, d + 0.015), w.p(u + 0.5, 1.3, d + 0.015), w.p(u + 0.5, 1.98, d + 0.015), w.p(u, 1.98, d + 0.015)], w.dir(0, 0, 1))
        N.card_on(w, a + (b - a) * 0.72, 1.4, d + 0.02, rng.choice(N.CARDS))


def gate(w, a, b, y0, y1, d, rng=None):
    """Sheeted steel gate: nobody sees or shoots through it."""
    d += 0.04
    m = (a + b) / 2
    w.block("paint2", a, b, y0, y1, d - 0.04, d, 0)
    for u0, u1 in ((a, m - 0.012), (m + 0.012, b)):
        for x0, x1, h0, h1 in ((u0, u0 + 0.06, y0, y1), (u1 - 0.06, u1, y0, y1), (u0, u1, y0, y0 + 0.07), (u0, u1, y1 - 0.07, y1), (u0, u1, y0 + 0.95, y0 + 1.02)):
            w.block("steel", x0, x1, h0, h1, d, d + 0.045, 0.008)
        n = max(3, round((u1 - u0) / 0.16))
        for k in range(1, n):
            u = u0 + (u1 - u0) * k / n
            w.block("steel", u - 0.014, u + 0.014, y0 + 1.02, y1 - 0.07, d, d + 0.03, 0)


def bar(w, m, p, q, r, d):
    """A flat bar between two places on the wall, seen from the front only."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    k = (dx * dx + dy * dy) ** 0.5 / r
    nx, ny = -dy / k, dx / k
    K.face(m, [w.p(p[0] + nx, p[1] + ny, d), w.p(p[0] - nx, p[1] - ny, d), w.p(q[0] - nx, q[1] - ny, d), w.p(q[0] + nx, q[1] + ny, d)], w.dir(0, 0, 1))


def folding(w, a, b, y0, y1, d, rng):
    """The scissor gate of the old arcades, drawn across a dark shop window with its paper still up."""
    w.panel("glass", [(a, y0), (b, y0), (b, y1), (a, y1)], [], d + 0.004)
    for k in (1, 2, 3):   # shelves behind the pane
        y = y0 + (y1 - y0) * k / 4
        w.block("white", a, b, y - 0.02, y + 0.02, d + 0.004, d + 0.022, 0)
    n = max(8, round((b - a) / 0.19))
    e = d + 0.05
    for k in range(n + 1):
        u = a + 0.03 + (b - a - 0.06) * k / n
        w.block("steel", u - 0.014, u + 0.014, y0 + 0.05, y1 - 0.06, e, e + 0.03, 0)
    rows = 3
    for r in range(rows):
        lo, hi = y0 + 0.16 + (y1 - y0 - 0.32) * r / rows, y0 + 0.16 + (y1 - y0 - 0.32) * (r + 0.86) / rows
        for k in range(0, n - 1, 2):
            u, v = (a + 0.03 + (b - a - 0.06) * q / n for q in (k, k + 2))
            bar(w, "steel", (u, lo), (v, hi), 0.011, e + 0.034)
            bar(w, "steel", (u, hi), (v, lo), 0.011, e + 0.037)
    for h0, h1 in ((y0, y0 + 0.05), (y1 - 0.07, y1)):   # the rails it runs in
        w.block("steel", a, b, h0, h1, d, d + 0.10, 0.01)
    m = a + (b - a) * rng.uniform(0.35, 0.65)
    w.block("steel", m - 0.05, m + 0.05, y0 + 0.92, y0 + 1.12, e, e + 0.055, 0.012)
    w.block("iron", m - 0.035, m + 0.035, y0 + 0.85, y0 + 0.92, e + 0.01, e + 0.05, 0.008)


def boards(w, a, b, y0, y1, d, rng):
    """Painted boards set in a groove one by one every evening, held by two bars and a lock. Bare wood belongs to 1896."""
    w.panel("dado", [(a, y0), (b, y0), (b, y1), (a, y1)], [], d + 0.012)   # seen in the joints
    n = max(4, round((b - a) / 0.27))
    for k in range(n):
        u, v = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        w.block("dado", u + 0.005, v - 0.005, y0 + 0.02, y1 - 0.08, d, d + 0.045 + rng.uniform(-0.006, 0.006), 0.01)
    w.block("concrete", a, b, y1 - 0.1, y1, d, d + 0.10, 0.015)
    w.block("concrete", a, b, y0, y0 + 0.06, d, d + 0.10, 0.012)
    for y in (y0 + 0.62, y0 + 1.62):
        w.block("steel", a, b, y - 0.03, y + 0.03, d + 0.045, d + 0.08, 0.008)
    m = (a + b) / 2
    w.block("iron", m - 0.05, m + 0.05, y0 + 1.48, y0 + 1.60, d + 0.045, d + 0.095, 0.01)


def pane(w, a, b, y0, y1, d, m="white"):
    """One sheet of dark glass in an aluminium frame."""
    w.panel("glass", [(a, y0), (b, y0), (b, y1), (a, y1)], [], d + 0.01)
    for x0, x1, h0, h1 in ((a, a + 0.05, y0, y1), (b - 0.05, b, y0, y1), (a + 0.05, b - 0.05, y0, y0 + 0.06), (a + 0.05, b - 0.05, y1 - 0.06, y1)):
        w.block(m, x0, x1, h0, h1, d, d + 0.05, 0)


def glazed(w, a, b, y0, y1, d, rng):
    """Shop window and glass door in white aluminium. Half curtains shut the view; the hours hang on the door."""
    door = min(0.95, (b - a) * 0.36)
    left = rng.random() < 0.5
    s, t = (a + door, b) if left else (a, b - door)
    p, q = (a, a + door) if left else (b - door, b)
    top = y1 - 0.5
    w.block("dado", s, t, y0, y0 + 0.5, d, d + 0.09, 0.015)
    w.block("white", s, t, y0 + 0.5, y0 + 0.54, d, d + 0.12, 0.01)
    k = 2 if t - s > 1.7 else 1
    for i in range(k):
        u, v = s + (t - s) * i / k, s + (t - s) * (i + 1) / k
        pane(w, u, v, y0 + 0.54, top, d)
        n = max(5, round((v - u) / 0.13))   # a gathered half curtain on a rod, close behind the glass
        lo, hi = y0 + 0.62, y0 + 1.22
        for j in range(n):
            x0, x1 = u + 0.06 + (v - u - 0.12) * j / n, u + 0.06 + (v - u - 0.12) * (j + 1) / n
            m = (x0 + x1) / 2
            for g, h, e, f in ((x0, m, 0.0, 0.012), (m, x1, 0.012, 0.0)):
                K.face("white", [w.p(g, lo, d + 0.014 + e), w.p(h, lo, d + 0.014 + f), w.p(h, hi, d + 0.014 + f), w.p(g, hi, d + 0.014 + e)], w.dir((e - f) * 20, 0, 1))
    pane(w, p, q, y0, top, d)
    w.block("white", p + 0.05, q - 0.05, y0 + 0.86, y0 + 0.96, d, d + 0.05, 0)
    h = q - 0.13 if left else p + 0.10
    w.block("steel", h, h + 0.03, y0 + 0.98, y0 + 1.42, d + 0.05, d + 0.09, 0.008)
    for i in range(3):   # louvres over the door and the window
        y = top + 0.44 * i / 3 + 0.04
        K.face("white", [w.p(a, y, d + 0.07), w.p(b, y, d + 0.07), w.p(b, y + 0.15, d + 0.02), w.p(a, y + 0.15, d + 0.02)], w.dir(0, 0.4, 1))
    w.panel("steel", [(a, top), (b, top), (b, y1), (a, y1)], [], d + 0.005)
    N.card_on(w, (p + q) / 2, y0 + 1.25, d + 0.02, N.CARDS[5])


def tiles(w, a, b, y0, y1, d):
    """The tiled foot of a food counter with its poured ledge."""
    w.block("tile", a, b, y0 + 0.08, y1 - 0.05, d, d + 0.08, 0.01)
    w.block("dado", a, b, y0, y0 + 0.08, d, d + 0.09, 0.01)
    w.block("concrete", a, b, y1 - 0.05, y1, d, d + DEEP, 0.015)


def counter(w, a, b, y0, y1, d, rng):
    """Food and medicine are sold over a tiled counter. At night two short shutters come down on it."""
    ledge = y0 + 1.02
    tiles(w, a, b, y0, ledge, d)
    m = a + (b - a) * rng.choice((0.42, 0.5, 0.58))
    for u, v in ((a, m - 0.04), (m + 0.04, b)):
        rolap(w, u, v, ledge, y1, d)
    w.block("dado", m - 0.04, m + 0.04, ledge, y1, d, d + 0.10, 0.01)


def tindahan(w, a, b, y0, y1, d, rng):
    """The neighbourhood store: a low wall, a barred hatch full of sachets, a plywood door."""
    door = min(0.85, (b - a) * 0.32)
    left = rng.random() < 0.5
    s, t = (a + door, b) if left else (a, b - door)
    p, q = (a, a + door) if left else (b - door, b)
    low, top = y0 + 0.95, y1 - 0.08
    w.block("paint", s, t, y0, low - 0.05, d, d + 0.08, 0.01)
    w.block("dado", s, t, y0, y0 + 0.3, d, d + 0.09, 0.01)
    w.block("crate", s, t, low - 0.05, low, d, d + DEEP, 0.012)
    w.panel("glass", [(s, low), (t, low), (t, top), (s, top)], [], d + 0.004)
    hang = ("bd_red", "bd_yellow", "bd_blue")
    for r, y in enumerate((top - 0.06, top - 0.50)):   # strips of sachets on a wire
        n = max(6, round((t - s) / 0.13))
        for k in range(n):
            u, tall = s + 0.05 + (t - s - 0.1) * (k + 0.1) / n, rng.choice((0.28, 0.36, 0.40)) - 0.06 * r
            v = u + (t - s - 0.1) * 0.8 / n
            K.stone()
            K.face(hang[(k // 2 + r) % 3], [w.p(u, y - tall, d + 0.03), w.p(v, y - tall, d + 0.03), w.p(v, y, d + 0.018), w.p(u, y, d + 0.018)], w.dir(0, 0.05, 1))
    n = max(6, round((t - s) / 0.17))
    for k in range(n + 1):
        u = s + 0.03 + (t - s - 0.06) * k / n
        w.block("steel", u - 0.011, u + 0.011, low, top, d + 0.05, d + 0.072, 0)
    for y in (low + 0.02, low + 0.42, top - 0.03):
        w.block("steel", s, t, y - 0.015, y + 0.015, d + 0.072, d + 0.09, 0)
    w.block("crate", p, q, y0, y1 - 0.08, d, d + 0.04, 0.01)
    for x0, x1, h0, h1 in ((p, p + 0.08, y0, y1 - 0.08), (q - 0.08, q, y0, y1 - 0.08), (p + 0.08, q - 0.08, y0 + 1.0, y0 + 1.08), (p + 0.08, q - 0.08, y1 - 0.16, y1 - 0.08), (p + 0.08, q - 0.08, y0, y0 + 0.1)):
        w.block("paint2", x0, x1, h0, h1, d + 0.04, d + 0.065, 0.006)
    w.block("dado", a, b, y1 - 0.08, y1, d, d + 0.10, 0.012)


def yero(w, a, b, y0, y1, d, rng):
    """Corrugated sheets nailed on a frame of coco lumber, with a sliding leaf in front."""
    def sheet(u0, u1, h0, h1, e):
        n = max(4, round((u1 - u0) / 0.11))
        K.stone()
        for k in range(n):
            x0, x1 = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            m = (x0 + x1) / 2
            for g, h, s, t in ((x0, m, 0.0, 0.022), (m, x1, 0.022, 0.0)):
                K.face("tin", [w.p(g, h0, e + s), w.p(h, h0, e + t), w.p(h, h1, e + t), w.p(g, h1, e + s)], w.dir((s - t) * 40, 0, 1))
    sheet(a, b, y0, y1 - 0.08, d + 0.004)
    m = a + (b - a) * rng.uniform(0.42, 0.58)
    u0, u1 = (a + 0.05, m) if rng.random() < 0.5 else (m, b - 0.05)
    w.block("crate", u0, u1, y0 + 0.04, y1 - 0.2, d + 0.03, d + 0.05, 0)
    sheet(u0 + 0.07, u1 - 0.07, y0 + 0.12, y1 - 0.28, d + 0.054)
    for h in (y0 + 0.04, y0 + 1.0, y1 - 0.28):
        w.block("crate", u0, u1, h, h + 0.08, d + 0.05, d + 0.09, 0.008)
    for u in (u0, u1 - 0.07):
        w.block("crate", u, u + 0.07, y0 + 0.12, y1 - 0.28, d + 0.05, d + 0.085, 0.008)
    w.block("steel", a, b, y1 - 0.14, y1 - 0.08, d, d + 0.11, 0.01)
    w.block("crate", a, b, y1 - 0.08, y1, d, d + 0.10, 0.01)


def ring(w, m, u, y, r, d, n=16):
    """A worn tyre hung flat on the wall: tread, shoulder, side and the hole."""
    K.stone()
    rows = [(r, d), (r, d + 0.05), (r - 0.025, d + 0.068), (r - 0.085, d + 0.06), (r - 0.1, d)]
    for (p, e), (q, f), (o, g) in zip(rows, rows[1:], ((1, 0), (0.7, 0.7), (-0.1, 1), (-1, 0.1))):
        for k in range(n):
            s, t, v = (2 * math.pi * h / n for h in (k, k + 1, k + 0.5))
            K.face(m, [w.p(u + p * math.cos(s), y + p * math.sin(s), e), w.p(u + p * math.cos(t), y + p * math.sin(t), e),
                       w.p(u + q * math.cos(t), y + q * math.sin(t), f), w.p(u + q * math.cos(s), y + q * math.sin(s), f)], w.dir(o * math.cos(v), o * math.sin(v), g))


def tyres(w, a, b, y0, y1, d, rng):
    """The tyre shop: sheets, and old tyres on hooks for a sign."""
    yero(w, a, b, y0, y1, d - 0.03, rng)
    n = 3 if b - a > 2.2 else 2
    for k in range(n):
        r = 0.27 + 0.03 * (k % 2)
        u, y = a + (b - a) * (k + 0.5) / n, y1 - 0.62 - 0.12 * (k % 2)
        ring(w, "rubber", u, y, r - 0.07, d + 0.05)
        w.block("iron", u - 0.012, u + 0.012, y + r - 0.12, y1 - 0.14, d + 0.05, d + 0.075, 0)


def teller(w, a, b, y0, y1, d, rng):
    """Money is handed through small barred windows in a steel wall, with a ledge to sign on."""
    w.block("paint2", a, b, y0 + 0.9, y1, d, d + 0.03, 0)
    w.block("tile", a, b, y0 + 0.1, y0 + 0.9, d, d + 0.05, 0.01)
    w.block("dado", a, b, y0, y0 + 0.1, d, d + 0.07, 0.01)
    n = 3 if b - a > 3.2 else 2
    for k in range(n):
        m, half = a + (b - a) * (k + 0.5) / n, min(0.42, (b - a) / n * 0.38)
        lo, hi = y0 + 1.12, y0 + 1.92
        w.panel("glass", [(m - half, lo), (m + half, lo), (m + half, hi), (m - half, hi)], [], d + 0.036)
        for x0, x1, h0, h1 in ((m - half - 0.06, m - half, lo - 0.06, hi + 0.06), (m + half, m + half + 0.06, lo - 0.06, hi + 0.06), (m - half, m + half, hi, hi + 0.06), (m - half, m + half, lo - 0.06, lo)):
            w.block("white", x0, x1, h0, h1, d + 0.03, d + 0.075, 0.008)
        for j in range(1, 6):
            u = m - half + half * 2 * j / 6
            w.block("steel", u - 0.012, u + 0.012, lo + (0.14 if j in (2, 3, 4) else 0), hi, d + 0.045, d + 0.068, 0)
        w.block("steel", m - half, m + half, lo + 0.12, lo + 0.15, d + 0.045, d + 0.07, 0)
        w.block("steel", m - half - 0.06, m + half + 0.06, lo - 0.10, lo - 0.06, d + 0.03, d + DEEP, 0.01)
        w.block("white", m - half * 0.6, m + half * 0.6, hi + 0.13, hi + 0.29, d + 0.03, d + 0.045, 0.006)
    for k in range(1, n):   # the joints of the sheets
        u = a + (b - a) * k / n
        w.block("steel", u - 0.02, u + 0.02, y0 + 0.9, y1, d + 0.03, d + 0.045, 0.006)


def station(w, a, b, y0, y1, d, rng):
    """Pressed panels of the LRT with the yellow line of the platform, and an air grille over them."""
    n = max(2, round((b - a) / 0.85))
    top = y1 - 0.5
    w.block("steel", a, b, y0, y1, d, d + 0.02, 0)
    for k in range(n):
        u, v = a + (b - a) * k / n + 0.014, a + (b - a) * (k + 1) / n - 0.014
        w.block("lrtblue", u, v, y0 + 0.14, y0 + 1.05, d + 0.02, d + 0.06, 0.018)
        w.block("white", u, v, y0 + 1.19, top - 0.03, d + 0.02, d + 0.06, 0.018)
    w.block("lrtyellow", a, b, y0 + 1.07, y0 + 1.17, d + 0.02, d + 0.075, 0.008)
    w.block("concrete", a, b, y0, y0 + 0.12, d + 0.02, d + 0.09, 0.012)
    for i in range(4):
        y = top + 0.03 + (y1 - top - 0.06) * i / 4
        K.face("steel", [w.p(a + 0.05, y, d + 0.07), w.p(b - 0.05, y, d + 0.07), w.p(b - 0.05, y + 0.09, d + 0.024), w.p(a + 0.05, y + 0.09, d + 0.024)], w.dir(0, 0.4, 1))
    for u in (a, b - 0.05):
        w.block("steel", u, u + 0.05, top, y1, d + 0.02, d + 0.08, 0)


def build(kind, w, a, b, y0, y1, d, rng):
    BAYS.append([K.zone, kind, *w.at((a + b) / 2, d), *w.n, (b - a) / 2, y0, y1])
    if kind == "rolap":
        rolap(w, a, b, y0, y1, d)
        if rng.random() < 0.4:
            N.card_on(w, (a + b) / 2 + rng.uniform(-0.3, 0.3), 1.35, d + 0.05, rng.choice(N.CARDS))
    else:
        {"band": band, "walled": walled, "gate": gate, "folding": folding, "boards": boards, "glazed": glazed, "counter": counter,
         "tindahan": tindahan, "yero": yero, "tyres": tyres, "teller": teller, "station": station}[kind](w, a, b, y0, y1, d, rng)

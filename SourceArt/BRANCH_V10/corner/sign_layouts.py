"""One composition per business. No template: each sign is laid out the way that trade does it on a real Manila street.

Painted boards use flat house enamel, letters squeezed by eye and a price where the shop has one. Printed ones are flat vinyl.
Places are fractions of the board: x and width of its width, y and letter height of its height.
"""
import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import sign_art as A

rgb = A.rgb


class Page:
    def __init__(self, spec, w, h, printed):
        self.art, self.w, self.h, self.printed = A.Art(w, h), w, h, printed
        self.seed = sum(map(ord, spec["text"])) * 11
        self.n = 0
        self.back = spec["back"]

    def lay(self, mask, colour, rise=66, thin=0.10):
        """Put one flat colour down, by brush or by printer."""
        self.n += 1
        if self.printed:
            self.art.fill(mask, rgb(colour), rise)
        else:
            A.brushed(self.art, A.wobble(mask, self.h * 0.008, self.seed + self.n), rgb(colour), self.seed + self.n, thin, rise)

    def ground(self, colour):
        self.art.im = Image.new("RGB", (self.w, self.h), rgb(colour))
        if not self.printed:
            A.brushed(self.art, Image.new("L", (self.w, self.h), 255), A.tone(colour, 0.03), self.seed, 0.16)

    def poly(self, colour, *pts):
        self.lay(self.art.mask(lambda d: d.polygon([(x * self.w, y * self.h) for x, y in pts], fill=255)), colour)

    def box(self, colour, x0, y0, x1, y1, r=0.0, line=0.0):
        q = (x0 * self.w, y0 * self.h, x1 * self.w, y1 * self.h)
        self.lay(self.art.mask(lambda d: d.rounded_rectangle(q, r * self.h, **({"outline": 255, "width": max(2, int(line * self.h))} if line else {"fill": 255}))), colour)

    def disc(self, colour, x, y, r, line=0.0):
        """r in board heights, so it stays round."""
        X, Y, R = x * self.w, y * self.h, r * self.h
        self.lay(self.art.mask(lambda d: d.ellipse((X - R, Y - R, X + R, Y + R), **({"outline": 255, "width": max(2, int(line * self.h))} if line else {"fill": 255}))), colour)

    def pic(self, name, x, y, r, ink, light="FFF6E0", dark="26222A"):
        A.picture(self.art, name, x * self.w, y * self.h, r * self.h, rgb(ink), rgb(light), rgb(dark))

    def text(self, t, font, x, y, tall, wide, colour, align="m", edge=None, shade=None, lean=0.0, squeeze=(0.72, 1.25), space=0.0):
        """Letters fill the width they are given: a sign painter squeezes or spreads them to fit."""
        H, W = tall * self.h, wide * self.w
        if self.printed or not t.isupper():
            m = A.lettering(t, font, H, 1e9)[0]
            m = m.crop(m.getbbox())
        else:
            m = A.letters_by_hand(t, font, H, 1e9, self.seed + len(t) + self.n, space)
            m = m.crop(m.getbbox())
        k = min(max(W / m.width, squeeze[0]), squeeze[1])
        high = 1.0
        if m.width * k > W:
            high = W / (m.width * k)
        m = m.resize((max(2, int(m.width * k * high)), max(2, int(m.height * high))), Image.LANCZOS)
        if lean:
            e = int(abs(lean) * m.height) + 2
            big = Image.new("L", (m.width + e, m.height), 0)
            big.paste(m, (0 if lean > 0 else e, 0))
            m = big.transform(big.size, Image.AFFINE, (1, lean, -lean * 0 if lean > 0 else 0, 0, 1, 0), Image.BICUBIC)
        cx = x * self.w + {"m": 0, "l": m.width / 2, "r": -m.width / 2}[align]
        body = A.put(self.art, m, cx, y * self.h)
        if edge:
            c, q = edge
            fat = body.filter(ImageFilter.MaxFilter(2 * max(1, int(q * H)) + 1)).filter(ImageFilter.GaussianBlur(0.8))
            self.lay(fat, c)
        if shade:
            c, q = shade
            d = max(2, int(q * H))
            cast = Image.new("L", body.size, 0)
            for i in range(1, d + 1):
                cast = ImageChops.lighter(cast, ImageChops.offset(body, i, i))
            self.lay(cast, c, 60)
        self.lay(body, colour, 74, 0.08)
        return m.width / self.w


def stripes(p, x0, x1, colours, slope=0.35):
    """A barber's stripes, painted between two lines."""
    n = 7
    keep = p.art.im.copy()
    for k in range(-1, n):
        y = k / n
        p.poly(colours[k % len(colours)], (x0, y + slope), (x1, y), (x1, y + 1 / n), (x0, y + slope + 1 / n))
    p.box("F4EEE0", x0, -0.1, x1, 1.1, line=0.025)
    m = p.art.mask(lambda d: d.rectangle((x0 * p.w, 0, x1 * p.w, p.h), fill=255))
    p.art.im = Image.composite(p.art.im, keep, m)


def bottle(p, x, y, s, glass, cap, label):
    q = [(-0.09, 1.0), (-0.11, 0.55), (-0.085, 0.30), (-0.11, 0.05), (-0.09, -0.20), (-0.040, -0.52), (-0.036, -0.82), (0.036, -0.82), (0.040, -0.52), (0.09, -0.20), (0.11, 0.05), (0.085, 0.30), (0.11, 0.55), (0.09, 1.0)]
    k = p.h / p.w
    at = lambda a, b: (x + a * s * k, y + b * s * 0.5)
    p.poly(glass, *[at(a * 1.6, b) for a, b in q])
    p.poly(label, at(-0.16, 0.0), at(0.16, 0.0), at(0.14, 0.32), at(-0.14, 0.32))
    p.poly(cap, at(-0.075, -0.80), at(0.075, -0.80), at(0.085, -0.95), at(-0.085, -0.95))
    p.poly("FFFFFF", at(-0.115, 0.50), at(-0.085, 0.50), at(-0.075, 0.86), at(-0.100, 0.86))


def cupn(p, x, y, s, body, band):
    k = p.h / p.w
    at = lambda a, b: (x + a * s * k, y + b * s * 0.5)
    p.poly(body, at(-0.34, -0.55), at(0.34, -0.55), at(0.25, 0.85), at(-0.25, 0.85))
    p.poly(band, at(-0.315, -0.15), at(0.315, -0.15), at(0.275, 0.45), at(-0.275, 0.45))
    p.poly("FFFFFF", at(-0.38, -0.70), at(0.38, -0.70), at(0.36, -0.52), at(-0.36, -0.52))


# 2026 -------------------------------------------------------------------------
def hardware(p):
    p.ground("F4C531")
    p.box("1F4E9A", 0, 0.70, 1, 1)
    p.text("SAN ROQUE", "LondrinaSolid", 0.035, 0.18, 0.17, 0.30, "1F4E9A", "l")
    p.text("HARDWARE", "Anton", 0.035, 0.475, 0.37, 0.93, "C8281F", "l", shade=("2A1A18", 0.07), squeeze=(0.8, 2.4))
    p.text("PINTURA  TUBO  KABLE  YERO  PAKO", "LondrinaSolid", 0.5, 0.85, 0.15, 0.92, "FFFFFF")


def pako(p):
    p.ground("EFE9DA")
    p.box("C8281F", 0, 0, 1, 0.24)
    p.text("DITO MERON", "LondrinaSolid", 0.5, 0.125, 0.13, 0.62, "FFFFFF")
    for i, t in enumerate(("SEMENTO", "GRABA", "HOLLOW BLOCK", "PLYWOOD", "ALAMBRE", "BISAGRA")):
        p.text(t, "LondrinaSolid", 0.05 + 0.48 * (i % 2), 0.385 + 0.225 * (i // 2), 0.135, 0.42, "23467F" if i % 3 else "C8281F", "l", squeeze=(0.6, 1.0))


def store(name, first, panel, strip):
    def f(p):
        p.printed = True   # the softdrink company prints it on tin and gives it away
        p.ground(panel)
        p.poly("FFFFFF", (0.0, 0.10), (0.22, 0.02), (0.30, 0.42), (0.0, 0.55))
        p.poly("F6B51E", (0.0, 0.55), (0.30, 0.42), (0.315, 0.50), (0.0, 0.64))
        bottle(p, 0.065, 0.50, 0.92, "4A1E14", "D9281E", "D9281E")
        bottle(p, 0.115, 0.54, 0.80, "2C7A45", "F3F0E4", "F6D13A")
        cupn(p, 0.185, 0.62, 0.66, "F3E9CE", "D9281E")
        p.box("FBF7EC", 0.27, 0.10, 0.975, 0.90, 0.05)
        p.text(first, "Arimo", 0.6225, 0.31, 0.17, 0.42, panel if panel != "F6D13A" else "B3261E", squeeze=(0.8, 1.1))
        p.box(strip, 0.27, 0.50, 0.975, 0.90, 0.05)
        p.text(name, "ArchivoBlack", 0.6225, 0.70, 0.24, 0.64, "FFFFFF", squeeze=(0.7, 1.15))
    return f


def botika(p):
    p.ground("FAFBF6")
    p.box("0E7F47", 0, 0, 0.20, 1)
    k = p.h / p.w
    for a, b in ((0.10, 0.31), (0.31, 0.10)):
        p.box("FFFFFF", 0.10 - a * k, 0.5 - b, 0.10 + a * k, 0.5 + b)
    p.text("BOTIKA", "ArchivoBlack", 0.235, 0.33, 0.34, 0.72, "0E7F47", "l", squeeze=(0.8, 1.35))
    p.text("SAN LAZARO", "Arimo", 0.238, 0.645, 0.115, 0.45, "26463A", "l", squeeze=(0.9, 1.5))
    p.box("D9281E", 0.20, 0.80, 1, 1)
    p.text("GENERIC AT BRANDED", "Arimo", 0.24, 0.90, 0.095, 0.6, "FFFFFF", "l", squeeze=(0.9, 1.2))


def salon(p):
    p.ground("F6D9E2")
    p.poly("B8246A", (0.70, 0), (1, 0), (1, 1), (0.60, 1))
    p.text("Ligaya", "Lobster", 0.33, 0.40, 0.46, 0.54, "B8246A", squeeze=(0.8, 1.15))
    p.text("S A L O N", "Arimo", 0.33, 0.80, 0.11, 0.42, "4A2030", squeeze=(0.8, 1.6))
    for i, (a, b) in enumerate((("GUPIT", "80"), ("KULAY", "350"), ("REBOND", "999"))):
        p.text(a, "LondrinaSolid", 0.705, 0.24 + 0.26 * i, 0.135, 0.15, "FFFFFF", "l", squeeze=(0.6, 1.0))
        p.text(b, "LondrinaSolid", 0.965, 0.24 + 0.26 * i, 0.155, 0.10, "FFE27A", "r", squeeze=(0.6, 1.0))


def pisonet(p):
    p.ground("14275C")
    p.poly("2150B8", (0, 0), (0.62, 0), (0.42, 1), (0, 1))
    k = p.h / p.w
    p.disc("C8891C", 0.02 + 0.40 * k, 0.50, 0.37)
    p.disc("F8D24A", 0.02 + 0.40 * k, 0.485, 0.335)
    p.disc("C8891C", 0.02 + 0.40 * k, 0.485, 0.285, 0.02)
    p.text("P1", "ArchivoBlack", 0.02 + 0.40 * k, 0.485, 0.24, 0.12, "8A5A10")
    p.text("PISONET", "Anton", 0.27, 0.34, 0.40, 0.70, "FFE14A", "l", edge=("0A1230", 0.06), lean=0.16, squeeze=(0.8, 1.5))
    p.text("PRINT  XEROX  SCAN  LAMINATE", "Arimo", 0.275, 0.74, 0.115, 0.68, "FFFFFF", "l", squeeze=(0.7, 1.2))


def lotto(p):
    p.ground("FBF8EE")
    p.box("14459A", 0, 0.76, 1, 1)
    k = p.h / p.w
    q = min(0.295, 0.088 / k)
    for i, (ch, c) in enumerate(zip("LOTTO", ("D9281E", "F2A81D", "14459A", "1D8A4B", "D9281E"))):
        x = 0.5 + (i - 2) * min(0.62 * k, 0.186)
        p.disc(c, x, 0.385, q)
        p.disc("FFFFFF", x, 0.385, q * 0.70)
        p.text(ch, "ArchivoBlack", x, 0.385, 0.215, 0.2, "1B1B22")
    p.text("TAYA NA RITO  6/42  6/49  6/58", "Arimo", 0.5, 0.88, 0.115, 0.9, "FFFFFF", squeeze=(0.7, 1.15))


def pawnshop(p):
    p.ground("0F5A38")
    p.box("C8281F", 0.78, 0, 1, 1)
    p.poly("F6C945", (0.77, 0), (0.79, 0), (0.79, 1), (0.77, 1))
    p.pic("gem", 0.085, 0.40, 0.24, "F6C945", "FFF2B8", "0A3A24")
    p.text("VILLA ROSA", "OldStandard", 0.165, 0.20, 0.135, 0.36, "FFF2D2", "l", squeeze=(0.9, 1.4))
    p.text("SANGLAAN", "Anton", 0.165, 0.555, 0.37, 0.585, "F6C945", "l", shade=("072E1C", 0.06), squeeze=(0.8, 1.9))
    p.text("ALAHAS  RELO  GADGET", "LondrinaSolid", 0.165, 0.87, 0.115, 0.56, "FFFFFF", "l", squeeze=(0.8, 1.6))
    p.text("PADALA", "LondrinaSolid", 0.89, 0.36, 0.21, 0.17, "FFFFFF", squeeze=(0.6, 1.1))
    p.text("DITO", "LondrinaSolid", 0.89, 0.66, 0.21, 0.13, "F6C945", squeeze=(0.6, 1.1))


def halohalo(p):
    p.ground("8FD6D8")
    p.poly("F7F3E4", (0, 0.80), (0.2, 0.74), (0.45, 0.82), (0.7, 0.75), (1, 0.81), (1, 1), (0, 1))
    k = p.h / p.w
    x = 0.105
    at = lambda a, b: (x + a * k, b)
    p.poly("FFFFFF", at(-0.21, 0.34), at(0.21, 0.34), at(0.13, 0.90), at(-0.13, 0.90))
    for c, a, b, wa, wb in (("7A3A8C", 0.40, 0.53, .195, .18), ("F2A81D", 0.53, 0.65, .175, .16), ("3E9C52", 0.65, 0.77, .155, .14), ("C8281F", 0.77, 0.87, .137, .125)):
        p.poly(c, at(-wa, a), at(wa, a), at(wb, b), at(-wb, b))
    p.disc("EFF7F7", x, 0.29, 0.155)
    p.disc("8E54A8", x + 0.05 * k, 0.17, 0.095)
    colours = ("C8281F", "7A2E86", "1D7A4B", "E07A1B")
    x0, step = 0.225, 0.745 / 9
    for i, ch in enumerate("HALO-HALO"):
        p.text(ch, "Chango", x0 + step * (i + 0.5), 0.39 + 0.035 * (-1) ** i, 0.34 if ch != "-" else 0.07, step * 0.95, colours[i % 4], edge=("FFFFFF", 0.06), squeeze=(0.6, 1.0))
    p.text("SPECIAL 65     MAIS CON YELO 45", "LondrinaSolid", 0.6, 0.895, 0.125, 0.70, "C8281F", squeeze=(0.7, 1.2))


def silog(p):
    p.ground("FBF1D2")
    p.box("C8281F", 0, 0, 0.27, 1)
    p.pic("egg", 0.135, 0.33, 0.25, "FFFFFF")
    p.text("SILOG", "Ranchers", 0.135, 0.78, 0.24, 0.23, "FFD23F", squeeze=(0.7, 1.3))
    for i, (t, v) in enumerate((("TAPSILOG", "85"), ("LONGSILOG", "75"), ("TOSILOG", "75"), ("BANGSILOG", "95"))):
        x, y = 0.30 + 0.355 * (i % 2), 0.29 + 0.41 * (i // 2)
        p.text(t, "LondrinaSolid", x, y, 0.20, 0.225, "23304F", "l", squeeze=(0.55, 1.0))
        p.disc("C8281F", x + 0.285, y, 0.155)
        p.text(v, "LondrinaSolid", x + 0.285, y, 0.165, 0.08, "FFFFFF", squeeze=(0.6, 1.0))


def vulcanizing(p):
    p.ground("EDE8DA")
    p.pic("tire", 0.13, 0.36, 0.29, "9A958C", "D8D2C4", "26242A")
    p.text("VULCANIZING", "LondrinaSolid", 0.255, 0.34, 0.40, 0.71, "C8281F", "l", squeeze=(0.6, 1.4))
    p.text("HANGIN", "LondrinaSolid", 0.255, 0.77, 0.20, 0.25, "26242A", "l", squeeze=(0.6, 1.2))
    p.text("24 ORAS", "LondrinaSolid", 0.965, 0.77, 0.20, 0.30, "1F4E9A", "r", squeeze=(0.6, 1.2))
    p.box("26242A", 0.05, 0.74, 0.21, 0.79)
    p.poly("26242A", (0.19, 0.66), (0.24, 0.765), (0.19, 0.87))


def barbero(p):
    p.ground("F4EEE0")
    stripes(p, 0.0, 0.10, ("C8281F", "F4EEE0", "23467F", "F4EEE0"))
    stripes(p, 0.90, 1.0, ("23467F", "F4EEE0", "C8281F", "F4EEE0"), -0.35)
    p.text("BARBERO", "AlfaSlab", 0.5, 0.36, 0.34, 0.72, "23467F", squeeze=(0.8, 1.6))
    p.box("C8281F", 0.14, 0.62, 0.86, 0.65)
    p.text("GUPIT 80", "LondrinaSolid", 0.32, 0.81, 0.17, 0.30, "C8281F", squeeze=(0.7, 1.2))
    p.text("AHIT 50", "LondrinaSolid", 0.68, 0.81, 0.17, 0.28, "C8281F", squeeze=(0.7, 1.2))


def cellphone(p):
    p.ground("F5D21F")
    p.poly("D9281E", (0.0, 0.72), (1, 0.60), (1, 1), (0, 1))
    p.poly("16161C", (0.0, 0.70), (1, 0.58), (1, 0.62), (0, 0.74))
    k = p.h / p.w
    for x, c, e in ((0.075, "2F6FD0", 0.0), (0.145, "17A06A", 0.05)):
        p.box("16161C", x - 0.17 * k, 0.12 + e, x + 0.17 * k, 0.80 + e, 0.05)
        p.box(c, x - 0.14 * k, 0.18 + e, x + 0.14 * k, 0.72 + e)
        p.poly("FFFFFF", (x - 0.14 * k, 0.50 + e), (x + 0.02 * k, 0.18 + e), (x + 0.09 * k, 0.18 + e), (x - 0.14 * k, 0.64 + e))
    p.text("CP REPAIR", "Anton", 0.215, 0.335, 0.40, 0.76, "16161C", "l", squeeze=(0.8, 1.6))
    p.text("LCD   BATTERY   CHARGING PIN   OPENLINE", "Arimo", 0.60, 0.835, 0.115, 0.74, "FFFFFF", squeeze=(0.6, 1.1))


def bigasan(p):
    p.ground("F3EFDF")
    p.text("BIGASAN", "SpicyRice", 0.035, 0.30, 0.34, 0.60, "1D6B3F", "l", squeeze=(0.8, 1.6))
    p.text("NI KA ESTER", "LondrinaSolid", 0.965, 0.30, 0.17, 0.28, "C8281F", "r", squeeze=(0.6, 1.3))
    for i, (t, v) in enumerate((("DINORADO", "62"), ("SINANDOMENG", "54"), ("IR-64", "46"), ("MALAGKIT", "80"))):
        x = 0.035 + 0.2375 * i
        p.box("1D6B3F" if i % 2 else "2464A8", x, 0.56, x + 0.2175, 0.95)
        p.text(t, "LondrinaSolid", x + 0.109, 0.655, 0.105, 0.19, "FFFFFF", squeeze=(0.55, 1.1))
        p.text(v, "LondrinaSolid", x + 0.109, 0.825, 0.165, 0.10, "FFE27A", squeeze=(0.6, 1.2))


def panaderya(p):
    p.ground("F1D9A2")
    p.box("7A3A1C", 0.0, 0.80, 1, 1)
    p.text("PANADERYA", "AlfaSlab", 0.5, 0.32, 0.31, 0.90, "7A3A1C", squeeze=(0.8, 1.7))
    p.text("De Luna", "Lobster", 0.5, 0.62, 0.20, 0.34, "B8431F")
    for s in (-1, 1):
        p.box("B8431F", 0.5 + s * 0.31 - 0.10, 0.605, 0.5 + s * 0.31 + 0.10, 0.63)
    p.text("PANDESAL  ENSAYMADA  SPANISH BREAD", "LondrinaSolid", 0.5, 0.90, 0.105, 0.86, "FBEFCF", squeeze=(0.7, 1.3))


def sapatero(p):
    p.ground("22486F")
    p.box("F3EFDF", 0.025, 0.09, 0.975, 0.91, line=0.02)
    p.text("SHOE REPAIR", "LondrinaSolid", 0.06, 0.36, 0.33, 0.88, "F3EFDF", "l", squeeze=(0.7, 1.8))
    p.text("PAYONG   BAG   ZIPPER   SUSI", "LondrinaSolid", 0.06, 0.71, 0.18, 0.88, "F6C945", "l", squeeze=(0.7, 1.5))


def kape(p):
    p.printed = True   # the new kind of shop: one quiet word and a lot of air
    p.ground("EFE8DA")
    p.disc("2A2523", 0.10, 0.5, 0.25)
    p.disc("EFE8DA", 0.10, 0.5, 0.115)
    p.text("kapihan", "Arimo", 0.205, 0.47, 0.35, 0.44, "2A2523", "l", squeeze=(0.95, 1.05))
    p.text("sa kanto", "Arimo", 0.965, 0.60, 0.13, 0.20, "8A6B4E", "r", squeeze=(0.95, 1.05))


def karinderya(p):
    p.ground("1F6A47")
    p.box("F3EFDF", 0, 0.76, 1, 1)
    p.box("C8281F", 0, 0, 0.225, 0.76)
    p.pic("bowl", 0.112, 0.42, 0.22, "F6C945", "FFFFFF", "6A1712")
    p.text("ALING ROSA", "SpicyRice", 0.25, 0.225, 0.21, 0.55, "FFFFFF", "l", squeeze=(0.8, 1.5))
    p.text("KARINDERYA", "LondrinaSolid", 0.25, 0.54, 0.29, 0.72, "F6C945", "l", squeeze=(0.8, 2.0))
    p.text("LUTONG BAHAY    MAY LIBRENG SABAW", "LondrinaSolid", 0.5, 0.885, 0.13, 0.90, "C8281F", squeeze=(0.7, 1.4))


def labada(p):
    p.ground("F7FBFC")
    k = p.h / p.w
    p.box("1C8FB8", 0, 0, 0.23, 1)
    p.disc("FFFFFF", 0.115, 0.5, 0.33)
    p.disc("1C8FB8", 0.115, 0.5, 0.25)
    p.poly("FFFFFF", (0.115 - 0.24 * k, 0.52), (0.115 - 0.10 * k, 0.46), (0.115 + 0.08 * k, 0.55), (0.115 + 0.24 * k, 0.50), (0.115 + 0.16 * k, 0.68), (0.115, 0.735), (0.115 - 0.16 * k, 0.68))
    p.text("Labada", "ArchivoBlack", 0.26, 0.38, 0.36, 0.70, "12466B", "l", squeeze=(0.8, 1.2))
    p.text("WASH  DRY  FOLD  180", "Arimo", 0.263, 0.79, 0.13, 0.70, "1C8FB8", "l", squeeze=(0.7, 1.3))


def ukay(p):
    p.ground("F2EDE0")
    p.text("UKAY-UKAY", "Ranchers", 0.5, 0.38, 0.46, 0.92, "D9281E", edge=("F5D21F", 0.07), squeeze=(0.8, 1.6))
    p.text("LAHAT 50 PESOS", "ArchivoBlack", 0.5, 0.81, 0.17, 0.8, "16161C", squeeze=(0.7, 1.4))


def machine(p):
    p.ground("C9CCC8")
    p.text("R. DIZON", "LondrinaSolid", 0.04, 0.22, 0.17, 0.30, "26303E", "l")
    p.text("MACHINE SHOP", "Anton", 0.04, 0.53, 0.34, 0.92, "26303E", "l", squeeze=(0.8, 1.9))
    p.text("TORNO   HINANG   REBORE", "LondrinaSolid", 0.04, 0.86, 0.14, 0.7, "B3261E", "l", squeeze=(0.7, 1.4))


# Station wayfinding: one system, so every sign has the same margins, the same type and one symbol tile.
def station(top, low, sym, ground="17407F"):
    def f(p):
        k = p.h / p.w
        dark = ground == "F2B72E"
        ink = "15233B" if dark else "FFFFFF"
        p.ground(ground)
        p.box("F2B72E" if not dark else "17407F", 0, 0.92, 1, 1)
        x = 0.10 * k
        if sym:
            s = 0.62
            p.box("FFFFFF" if not dark else "15233B", x, 0.15, x + s * k, 0.15 + s, 0.05)
            c = (x + s * k / 2, 0.15 + s / 2)
            tone = ground if not dark else "F2B72E"
            if sym == "arrow":
                at = lambda a, b: (c[0] + a * k, c[1] + b)
                p.poly(tone, at(-0.21, -0.055), at(0.03, -0.055), at(-0.07, -0.16), at(0.055, -0.16), at(0.215, 0.0), at(0.055, 0.16), at(-0.07, 0.16), at(0.03, 0.055), at(-0.21, 0.055))
            else:
                p.pic(sym, c[0], c[1], 0.225, tone, tone, "FFFFFF" if not dark else "15233B")
            x += (s + 0.11) * k
        room = 1 - x - 0.06 * k
        p.text(top, "Arimo", x, 0.36 if low else 0.46, 0.27 if low else 0.34, room, ink, "l", edge=(ink, 0.022), squeeze=(0.94, 1.0))
        if low:
            p.text(low, "Arimo", x, 0.665, 0.15, room, ink if dark else "C9D8EE", "l", squeeze=(0.94, 1.0))
    return f


def totem(p):
    p.ground("17407F")
    k = p.h / p.w
    if p.w > p.h * 1.8:
        return station("Tren", "Trains", "train")(p)
    s = min(0.60, 0.80 / k)
    p.box("FFFFFF", 0.5 - s * k / 2, 0.07, 0.5 + s * k / 2, 0.07 + s, 0.05)
    p.pic("train", 0.5, 0.07 + s / 2, s * 0.37, "17407F", "17407F", "FFFFFF")
    p.text("Tren", "Arimo", 0.5, 0.80, 0.16, 0.7, "FFFFFF", squeeze=(0.94, 1.0))
    p.box("F2B72E", 0, 0.94, 1, 1)


def diyaryo(p):
    p.ground("1F4E8C")
    p.text("DYARYO", "LondrinaSolid", 0.05, 0.50, 0.58, 0.52, "FFE08A", "l", squeeze=(0.7, 1.4))
    p.text("KOMIKS", "LondrinaSolid", 0.95, 0.31, 0.24, 0.28, "FFFFFF", "r", squeeze=(0.7, 1.4))
    p.text("SIGARILYO", "LondrinaSolid", 0.95, 0.70, 0.24, 0.30, "FFFFFF", "r", squeeze=(0.6, 1.4))


def flank(left):
    """The whole side of a jeepney, as Sarao painters lay it out: stripes that run with the body and climb over the rear wheel, the name
    slanted across the middle, a framed landscape below the driver, small lettering at the foot. Flat enamel, no airbrush."""
    def f(p):
        X = (lambda x: 1 - x) if left else (lambda x: x)   # the front of the car is on the left of one side and on the right of the other
        P = lambda c, *q: p.poly(c, *[(X(x), y) for x, y in q])
        p.ground("B3201C")
        # stripes: a line along the foot that swings up over the wheel and runs out to the tail
        way = lambda x: 0.80 - 0.60 / (1 + math.exp((x - 0.385) * 38)) + 0.05 * math.sin(x * 9)
        xs = [k / 60 for k in range(61)]
        for c, a, b in (("F4C531", -0.015, 0.105), ("F6EFD9", 0.105, 0.140), ("1E4B9C", 0.140, 0.270), ("F6EFD9", 0.270, 0.295), ("E8762B", 0.295, 0.80)):
            P(c, *[(x, way(x) + a * (0.6 + 0.8 * x)) for x in xs], *[(x, way(x) + b * (0.6 + 0.8 * x)) for x in xs[::-1]])
        P("F4C531", (0.0, 0.0), (0.33, 0.0), (0.24, 0.055), (0.0, 0.10))      # a licking flame at the belt line
        P("E8762B", (0.0, 0.0), (0.24, 0.0), (0.17, 0.035), (0.0, 0.055))
        # the landscape: a cone volcano, a low sun, water
        u0, u1 = sorted((X(0.815), X(0.965)))
        mid = (u0 + u1) / 2
        at = lambda x, y: (u0 + (u1 - u0) * x, 0.40 + 0.52 * y)
        p.box("F6EFD9", u0 - 0.006, 0.37, u1 + 0.006, 0.95, 0.06)
        p.poly("F3A73A", at(0, 0), at(1, 0), at(1, 0.60), at(0, 0.60))
        p.poly("F7D36A", at(0, 0.34), at(1, 0.34), at(1, 0.60), at(0, 0.60))
        p.disc("FFF3C4", *at(0.74, 0.34), 0.055)
        p.poly("3A5FA8", at(0.05, 0.62), at(0.36, 0.18), at(0.42, 0.13), at(0.48, 0.13), at(0.54, 0.18), at(0.92, 0.62))
        p.poly("F6EFD9", at(0.34, 0.21), at(0.42, 0.13), at(0.48, 0.13), at(0.56, 0.21), at(0.50, 0.24), at(0.45, 0.20), at(0.40, 0.25))
        p.poly("2E7A4B", at(0, 0.56), at(0.4, 0.60), at(1, 0.55), at(1, 0.74), at(0, 0.74))
        p.poly("2C8FB5", at(0, 0.72), at(1, 0.72), at(1, 1), at(0, 1))
        p.poly("BFE6EE", at(0.55, 0.79), at(0.93, 0.79), at(0.90, 0.82), at(0.60, 0.82))
        p.poly("BFE6EE", at(0.12, 0.89), at(0.52, 0.89), at(0.48, 0.92), at(0.16, 0.92))
        p.text("Reyna ng Quiapo", "Lobster", X(0.592), 0.345, 0.50, 0.40, "FFE27A", shade=("3F0A0A", 0.08), squeeze=(0.7, 1.25))
        p.text("GOD BLESS OUR TRIP", "LondrinaSolid", X(0.60), 0.735, 0.105, 0.30, "FFFFFF", edge=("7A1512", 0.10), squeeze=(0.7, 1.2))
        for k in range(3):
            p.pic("star", X(0.045 + 0.055 * k), 0.66, 0.085, "FFFFFF", "FFFFFF", "B3201C")
    return f


def flyer(*rows, box=None, slips=False, dog=False):
    """A photocopied sheet: a few lines in one or two inks, sometimes with slips to tear off."""
    def f(p):
        p.printed = True
        p.ground(p.back)
        if box:
            p.box(box[0], 0, box[1], 1, box[2])
        for t, font, y, tall, colour in rows:
            p.text(t, font, 0.5, y, tall, 0.88, colour, squeeze=(0.55, 1.5))
        if slips:
            for k in range(9):
                if k not in (2, 5, 6):
                    p.box("1C1C22", 0.04 + 0.104 * k, 0.83, 0.045 + 0.104 * k, 1.0)
                    p.box("8A8A90", 0.075 + 0.104 * k, 0.86, 0.10 + 0.104 * k, 0.97)
                else:
                    p.box("6A655C", 0.045 + 0.104 * k, 0.83, 0.145 + 0.104 * k, 1.0)
        if dog:
            q = lambda *v: [(0.5 + x * 0.42, 0.50 + y * 0.30) for x, y in v]
            p.box("D8D4C8", 0.10, 0.27, 0.90, 0.73)
            p.poly("4A4038", *q((-0.55, 0.75), (-0.50, 0.0), (-0.75, -0.55), (-0.35, -0.42), (0.0, -0.50), (0.35, -0.42), (0.75, -0.55), (0.50, 0.0), (0.55, 0.75)))
            p.poly("C9A878", *q((-0.22, 0.45), (-0.16, -0.05), (0.16, -0.05), (0.22, 0.45), (0.0, 0.60)))
            for x in (-0.24, 0.24):
                p.disc("111114", 0.5 + x * 0.42, 0.47, 0.022)
            p.disc("111114", 0.5, 0.565, 0.030)
    return f


def lote(p):
    """The owner's trapal on an idle lot, bleached by two summers."""
    p.ground("F4F0E2")
    p.box("C8281F", 0, 0, 1, 0.60)
    p.text("LOT FOR SALE", "Anton", 0.5, 0.31, 0.42, 0.90, "FFFFFF", squeeze=(0.7, 1.6))
    p.text("120 SQ.M.  CLEAN TITLE", "ArchivoBlack", 0.5, 0.735, 0.13, 0.86, "1F4E8C", squeeze=(0.6, 1.2))
    p.text("INQUIRE AT THE BARANGAY HALL", "Arimo", 0.5, 0.905, 0.085, 0.80, "26242A", squeeze=(0.6, 1.2))


def basura(p):
    """House paint on plywood. Nobody obeys it."""
    p.ground("E9E2CE")
    p.text("BAWAL", "LondrinaSolid", 0.5, 0.20, 0.27, 0.74, "B3261E", squeeze=(0.8, 1.9))
    p.text("MAGTAPON NG", "LondrinaSolid", 0.5, 0.45, 0.15, 0.80, "26242A", squeeze=(0.7, 1.6))
    p.text("BASURA DITO", "LondrinaSolid", 0.5, 0.66, 0.19, 0.86, "B3261E", squeeze=(0.7, 1.6))
    p.text("MULTA P500", "LondrinaSolid", 0.5, 0.88, 0.12, 0.52, "1F4E8C", squeeze=(0.7, 1.4))


def permiso(p):
    p.ground("F7F3E6")
    p.box("1F4E8C", 0, 0, 1, 0.27)
    p.text("BUILDING PERMIT", "ArchivoBlack", 0.5, 0.14, 0.13, 0.86, "FFFFFF", squeeze=(0.6, 1.3))
    for k, t in enumerate(("PROJECT: 2-STOREY HOUSE", "OWNER: PAMILYA REYES", "START: PAG MAY PERA")):
        p.text(t, "LondrinaSolid", 0.06, 0.42 + 0.20 * k, 0.115, 0.86, "26242A", "l", squeeze=(0.6, 1.1))


def visor(p):
    """The board over the windshield: block letters with a cut-in outline, a star at both ends."""
    p.ground("F4C531")
    p.box("B3201C", 0, 0, 1, 0.11)
    p.box("1E4B9C", 0, 0.89, 1, 1)
    for x in (0.075, 0.925):
        p.pic("star", x, 0.5, 0.25, "B3201C", "FFFFFF", "1E4B9C")
    p.text("ANAK QUIAPO", "Anton", 0.5, 0.5, 0.54, 0.70, "B3201C", edge=("FFFFFF", 0.05), shade=("1E4B9C", 0.08), squeeze=(0.8, 1.6))


def route(p):
    """Route boards are read from the kerb: letters fill the strip."""
    p.ground("FBF6E4")
    for i, (t, c) in enumerate((("QUIAPO", "B3201C"), ("ILALIM", "1E4B9C"), ("ESPA\u00d1A", "B3201C"), ("RECTO", "1E4B9C"))):
        p.text(t, "LondrinaSolid", 0.13 + 0.247 * i, 0.5, 0.64, 0.205, c, squeeze=(0.6, 1.5))


def kariton(p):
    p.ground("F6C945")
    p.box("C8281F", 0, 0.66, 1, 1)
    p.text("FISHBALL", "Ranchers", 0.5, 0.34, 0.42, 0.90, "C8281F", squeeze=(0.8, 1.6))
    p.text("KIKIAM  SQUID  KWEK-KWEK", "LondrinaSolid", 0.5, 0.835, 0.17, 0.92, "FFFFFF", squeeze=(0.6, 1.2))


# 1896 --------------------------------------------------------------------------
def coach(p):
    """Gold leaf on the rocker panel of the tram, with a black drop line on the left, as coach painters do it."""
    p.ground("6E3024")
    p.text("TRANVIAS DE FILIPINAS", "OldStandard", 0.5, 0.52, 0.56, 0.72, "DDB65C", edge=("24100B", 0.05), squeeze=(0.9, 1.9), space=0.05)
    for x in (0.045, 0.955):
        p.text("7", "OldStandard", x, 0.52, 0.60, 0.05, "DDB65C", edge=("24100B", 0.05))


DESIGN = {"HARDWARE": hardware, "PAKO": pako, "ALING NENA STORE": store("ALING NENA", "SARI-SARI STORE", "C8281F", "C8281F"), "MANG TOMAS STORE": store("MANG TOMAS STORE", "ICE   LOAD   ULAM", "1D5AA8", "D9281E"),
          "BOTIKA": botika, "Salon ni Ligaya": salon, "PISONET": pisonet, "LOTTO": lotto, "SANGLAAN": pawnshop, "Halo-Halo": halohalo, "TAPSILOG": silog, "VULCANIZING": vulcanizing,
          "GUPIT": barbero, "CELLPHONE": cellphone, "BIGASAN": bigasan, "Panaderya": panaderya, "AYOS SAPATOS": sapatero, "Kapihan": kape, "Karinderya": karinderya, "Labada": labada,
          "UKAY-UKAY": ukay, "MACHINE SHOP": machine, "Estasyon": station("Puente", "Station", "train"), "LABASAN": station("Labasan", "Exit", "arrow", "F2B72E"),
          "PASUKAN": station("Pasukan", "Entrance", "arrow"), "TERMINAL": station("Terminal", "Jeepney", "jeep", "1F6A47"), "TIKET": station("Tiket", "Tickets", "train"), "TREN": totem,
          "DYARYO": diyaryo, "FISHBALL": kariton, "REYNA ng QUIAPO": flank(False), "REYNA ng QUIAPO (kaliwa)": flank(True), "LOT FOR SALE": lote, "BAWAL MAGTAPON NG BASURA": basura, "BUILDING PERMIT": permiso,
          "ROOM FOR RENT": flyer(("ROOM", "ArchivoBlack", 0.13, 0.15, "B3261E"), ("FOR RENT", "ArchivoBlack", 0.31, 0.13, "1C1C22"), ("BEDSPACER", "Arimo", 0.47, 0.085, "1C1C22"), ("OWN CR  OWN METER", "Arimo", 0.60, 0.06, "1C1C22"), ("TANONG SA TINDAHAN", "Arimo", 0.73, 0.06, "1C1C22"), slips=True),
          "LIPAT BAHAY": flyer(("LIPAT", "Anton", 0.18, 0.24, "1C1C22"), ("BAHAY", "Anton", 0.47, 0.24, "B3261E"), ("TRUCK FOR HIRE", "ArchivoBlack", 0.71, 0.09, "1C1C22"), ("ARAW AT GABI", "Arimo", 0.87, 0.075, "1C1C22")),
          "TUBERO": flyer(("TUBERO", "ArchivoBlack", 0.17, 0.17, "FFFFFF"), ("ELEKTRISYAN", "ArchivoBlack", 0.47, 0.11, "1F4E8C"), ("KARPINTERO", "ArchivoBlack", 0.64, 0.11, "1F4E8C"), ("24 ORAS", "Anton", 0.85, 0.15, "B3261E"), box=("1F4E8C", 0, 0.33)),
          "TUTOR": flyer(("TUTOR", "Anton", 0.17, 0.21, "1C1C22"), ("MATH  SCIENCE", "Arimo", 0.42, 0.10, "1C1C22"), ("ENGLISH", "Arimo", 0.57, 0.10, "1C1C22"), ("GRADE 1 - 6", "ArchivoBlack", 0.72, 0.08, "1F4E8C"), slips=True),
          "SIPSIP POZO NEGRO": flyer(("SIPSIP", "Anton", 0.16, 0.20, "1C1C22"), ("POZO NEGRO", "Anton", 0.43, 0.20, "B3261E"), ("BARADO?  TAWAG NA!", "ArchivoBlack", 0.69, 0.08, "1C1C22"), ("MURA AT MABILIS", "Arimo", 0.85, 0.07, "1C1C22")),
          "PALIGSAHAN SA BASKETBOL": flyer(("LIGA NG", "Anton", 0.13, 0.13, "FFFFFF"), ("BARANGAY", "Anton", 0.34, 0.20, "FFD23F"), ("BASKETBOL", "Anton", 0.62, 0.17, "FFFFFF"), ("SA COURT  7 NG GABI", "ArchivoBlack", 0.86, 0.075, "FFD23F"), box=("D9281E", 0.50, 0.75)),
          "NAWAWALANG ASO": flyer(("NAWAWALA", "ArchivoBlack", 0.14, 0.13, "B3261E"), ("SI BANTAY", "ArchivoBlack", 0.81, 0.10, "1C1C22"), ("MAY PABUYA", "Arimo", 0.93, 0.065, "1C1C22"), dog=True),
          "ANAK QUIAPO": visor, "QUIAPO  ILALIM  ESPA\u00d1A  RECTO": route, "TRANVIAS DE FILIPINAS": coach}


def compose(spec, w, h):
    kind = spec["make"]
    p = Page(spec, w, h, kind in ("tarp", "light", "station"))
    DESIGN[spec["text"]](p)
    a = np.asarray(p.art.im, float)
    y, x = np.mgrid[0:h, 0:w].astype("f4")
    if kind == "light":  # tubes behind the acrylic: a little brighter along two lines, a joint between sheets
        tube = np.exp(-((y / h - 0.30) / 0.16) ** 2) + np.exp(-((y / h - 0.72) / 0.16) ** 2)
        a = a * (0.95 + 0.07 * tube[..., None])
        j = np.abs(x - w * 0.5) < max(1, h * 0.004)
        a[j] *= 0.86
    elif kind == "tarp":  # sun-faded ink and the creases of a folded sheet
        a = a * 0.95 + 10
        for k in (0.25, 0.5, 0.75):
            d = (x - w * k) / (h * 0.02)
            a *= (1 + 0.05 * np.exp(-d ** 2) * np.sign(d))[..., None]
    p.art.im = Image.fromarray(np.clip(a, 0, 255).astype("u1"))
    return A.finish(p.art, spec)

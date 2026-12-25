# Variants of the K + Y, white on black. python variants.py FOLDER [ky] [creative] [blade] writes one PNG and one SVG for each. Needs shapely and pillow.
# Three strokes drawn from their middle lines with one width, so every stroke stays equal: handle and arm (the half slingshot), upper stem, leg.
import math, sys
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from PIL import Image, ImageDraw

BASE = dict(h=720., w=140., gap=56., turn=300., rise=22., arm=68., bend=190., reach=150., bow=160., leg=68., foot=330., slant=0., corner=0., inner=0., ends='flat')
# h height, w stroke, gap. turn: height where the handle turns. rise: angle of the shoulder. bend: where the arm goes up, bow: radius of that bend, 0 for a hard corner.
# arm, leg: angles. foot: where the middle of the leg stands. slant: lean in degrees. corner: radius of the corners. inner: radius of the inner corners. ends: flat or round


def bow(p, q, r, R, n=48):
    """The corner p q r as points: hard for R = 0, or an arc that touches both lines."""
    if not R: return [q]
    u = [(a - b) for a, b in zip(p, q)]; v = [(a - b) for a, b in zip(r, q)]; lu, lv = math.hypot(*u), math.hypot(*v); u = [a / lu for a in u]; v = [a / lv for a in v]
    half = math.acos(sum(a * b for a, b in zip(u, v))) / 2; t = R / math.tan(half); m = [a + b for a, b in zip(u, v)]; lm = math.hypot(*m); c = [b + a / lm * R / math.sin(half) for a, b in zip(m, q)]
    a, b = (math.atan2(q[1] + k[1] * t - c[1], q[0] + k[0] * t - c[0]) for k in (u, v)); d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return [(c[0] + R * math.cos(a + d * i / n), c[1] + R * math.sin(a + d * i / n)) for i in range(n + 1)]


def build(**k):
    """The three pieces."""
    s = {**BASE, **k}; w, h, far = s['w'], s['h'], 2000.; T = lambda x: math.tan(math.radians(x)); lean = T(s['slant']); L = lambda p: (p[0] + p[1] * lean, p[1])
    ends = s['ends'] == 'round'; lo, hi = (w / 2, h - w / 2) if ends else (-far, h + far); cap = 'round' if ends else 'flat'; band = lambda p, j='mitre': LineString([L(q) for q in p]).buffer(w / 2, cap_style=cap, join_style=j, mitre_limit=20, quad_segs=48)
    x = w / 2; a = (x, lo); q = (x, s['turn']); r = (x + s['bend'], s['turn'] + s['bend'] * T(s['rise'])); e = (r[0] + (hi - r[1]) / T(s['arm']), hi)
    path = [a, *bow(a, q, r, s['reach'] if ends else 0), *bow(q, r, e, s['bow']), e]; A = band(path); room = A.buffer(s['gap'], join_style='round' if s['bow'] or ends else 'mitre', mitre_limit=20, quad_segs=48)
    B = band([(x, s['turn']), (x, hi)]); f = s['foot']; leg = lambda y: (f - y / T(s['leg']), y); C = band([leg(h), leg(lo)]); page = box(-far, 0, far, h)
    if ends:                                                                                                          # round ends: shorten the stroke until it keeps the gap
        def fit(p, z):
            u, v = 0., 1.
            for _ in range(40):
                m = (u + v) / 2; i = (p[0] + (z[0] - p[0]) * m, p[1] + (z[1] - p[1]) * m); u, v = (m, v) if band([p, i]).distance(A) > s['gap'] else (u, m)
            return band([p, (p[0] + (z[0] - p[0]) * u, p[1] + (z[1] - p[1]) * u)])
        B = fit((x, hi), (x, s['turn'])); C = fit(leg(lo), leg(h))
        P = [A, B, C]
    else:
        P = [A.intersection(page)]; 
        for g, top in ((B, True), (C, False)):
            parts = g.intersection(page).difference(room); P.append(max(getattr(parts, 'geoms', [parts]), key=lambda t: t.centroid.y if top else t.centroid.x))
    c, i = s['corner'], s['inner']
    return [p.buffer(-c).buffer(c, quad_segs=48).buffer(i, quad_segs=48).buffer(-i, quad_segs=48) for p in P]


VARIANTS = dict(
    sharp=dict(bow=0, gap=44, foot=388),
    sharp_slant=dict(bow=0, gap=44, slant=12, leg=57, foot=448),
    sharp_wide=dict(bow=0, gap=44, h=580, w=150, turn=215, bend=250, arm=56, leg=56, foot=545),
    sharp_tall=dict(bow=0, gap=40, h=880, w=128, turn=390, bend=165, arm=76, leg=76, foot=345),
    friendly=dict(bow=170, corner=34, inner=14, foot=405),
    friendly_slant=dict(bow=170, corner=34, inner=14, slant=10, leg=59, foot=452),
    round=dict(ends='round', bow=170, reach=90, gap=40, w=136, foot=400),
    round_wide=dict(ends='round', bow=170, reach=90, gap=40, h=620, w=144, turn=220, bend=240, arm=60, leg=58, foot=510))


def path(p, radii):
    """A line through points, each corner with its own radius."""
    o = [p[0]]
    for i in range(1, len(p) - 1): o += bow(p[i - 1], p[i], p[i + 1], radii[i - 1])
    return o + [p[-1]]


def free(A, B, C, w=140., gap=44., h=720., c=0., i=0., cap='flat', clip=True):
    """Three strokes from free middle lines, each one points and radii: half slingshot, stem, leg. The stem and the leg keep the gap."""
    A, B, C = (LineString(path(*q)).buffer(w / 2, cap_style=cap, join_style='mitre', mitre_limit=20, quad_segs=48) for q in (A, B, C)); page = box(-3000, 0, 3000, h)
    if clip: A, B, C = (p.intersection(page) for p in (A, B, C))
    room = A.buffer(gap, join_style='mitre', mitre_limit=20, quad_segs=48); big = lambda p: max(getattr(p, 'geoms', [p]), key=lambda q: q.area)
    return [p.buffer(-c).buffer(c, quad_segs=48).buffer(i, quad_segs=48).buffer(-i, quad_segs=48) for p in (A, big(B.difference(room)), big(C.difference(room)))]


def stem(x, y0, y1): return [(x, y0), (x, y1)], []


CREATIVE = dict(
    curve=lambda: free(([(70,-9),(70,340),(390,340),(390,900)],[150,150]),stem(70,300,900),([(100,155),(390,155),(390,-99)],[150])),
    bowl=lambda: free(([(70,-9),(70,325),(430,325),(430,900)],[0,300]),stem(70,200,900),([(80,130),(430,130),(430,-99)],[160]),w=134),
    curve_round=lambda: free(([(68,68),(68,345),(410,345),(410,652)],[160,160]),stem(68,484,652),([(246,158),(410,158),(410,68)],[89]),w=136,gap=40,cap='round',clip=False),
    jump=lambda: free(([(70,-9),(70,330),(270,400),(420,800)],[0,120]),stem(70,300,900),([(70,280),(275,200),(390,-90)],[120]),i=10,c=8),
    bolt=lambda: free(([(67,-9),(67,270),(667,870)],[0]),stem(67,200,900),([(0,560),(660,-100)],[]),w=134),
    gem=lambda: free(([(67,-9),(67,235),(390,558),(390,900)],[0,0]),stem(67,200,900),([(60,470),(390,140),(390,-99)],[0]),w=134,gap=42),
    zig=lambda: free(([(67,-9),(67,250),(250,433),(250,520),(650,920)],[0,0,0]),stem(67,200,900),([(0,480),(600,-120)],[]),w=130),
    heavy=lambda: free(([(104,-9),(104,290),(370,397),(560,867)],[0,0]),stem(104,200,900),([(172,760),(542,-154)],[]),w=208,gap=26))


def blade(w=140., gap=44., h=600., turn=290., bend=200., rise=22., arm=68., leg=62., end=-1):
    """Every end is cut at the angle of the shoulder. The leg starts below the elbow. end: -1 cuts its foot as the mirror of the handle, 1 cuts it the same way."""
    T = lambda a: math.tan(math.radians(a)); k = T(rise); f = 3000.; x = w / 2; big = lambda p: max(getattr(p, 'geoms', [p]), key=lambda q: q.area)
    band = lambda *p: LineString(p).buffer(w / 2, cap_style='flat', join_style='mitre', mitre_limit=20); above = lambda x, y, k: Polygon([(-f, y + (-f - x) * k), (f, y + (f - x) * k), (f, 2 * f), (-f, 2 * f)])
    r = (x + bend, turn + bend * k); A = band((x, -900), (x, turn), r, (r[0] + 1200 / T(arm), r[1] + 1200)); room = A.buffer(gap, join_style='mitre', mitre_limit=20)
    m, d = math.radians((rise + arm) / 2), (w / 2 + gap) / math.cos(math.radians((arm - rise) / 2)); half = w / 2 / math.sin(math.radians(leg)); foot = r[0] + d * math.sin(m) + (r[1] - d * math.cos(m)) / T(leg) - half
    B = band((x, turn - 100), (x, 2000)); C = band((foot - (turn + 100) / T(leg), turn + 100), (foot + 900 / T(leg), -900)); page = above(0, 0, k).difference(above(0, h, k))
    return [A.intersection(page), big(B.intersection(page).difference(room)), big(C.intersection(above(foot - end * half, 0, end * k)).difference(room))]


def box_of(P): x = [p.bounds for p in P]; return min(b[0] for b in x), min(b[1] for b in x), max(b[2] for b in x), max(b[3] for b in x)


def png(P, n, part=.66, ink='white', ground='black'):
    """Centered between the middle of the box and the middle of the weight."""
    x0, y0, x1, y1 = box_of(P); z = 4 if n < 1500 else 3; s = n * z * part / max(x1 - x0, y1 - y0); m = Image.new('RGB', (n * z, n * z), ground); d = ImageDraw.Draw(m); cx = ((x0 + x1) / 2 + unary_union(P).centroid.x) / 2
    for p in P: d.polygon([(n * z / 2 + (x - cx) * s, n * z / 2 - (y - (y0 + y1) / 2) * s) for x, y in p.exterior.coords], fill=ink)
    return m.resize((n, n), Image.LANCZOS)


def svg(P):
    x0, y0, x1, y1 = box_of(P)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x1 - x0:.1f} {y1 - y0:.1f}">\n' + ''.join('  <path d="M' + 'L'.join(f'{x - x0:.2f} {y1 - y:.2f}' for x, y in p.exterior.coords[:-1]) + 'Z"/>\n' for p in P) + '</svg>\n'


if __name__ == '__main__':
    sets = dict(ky=[(n, build(**k)) for n, k in VARIANTS.items()], creative=[(n, f()) for n, f in CREATIVE.items()], blade=[('blade', blade()), ('blade_parallel', blade(end=1))]); first = dict(ky=1, creative=9, blade=17)
    for t in sys.argv[2:] or sets:
        for i, (n, P) in enumerate(sets[t], first[t]): png(P, 2048).save(f'{sys.argv[1]}/kalyeah_ky_{i}_{n}.png'); open(f'{sys.argv[1]}/ky_{i}_{n}.svg', 'w').write(svg(P))

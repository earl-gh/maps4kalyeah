# The logo mark: a tsinelas (slipper), toe down. Its strap is the Y that kalye and yeah share.
# python mark.py FOLDER writes the SVG files and the PNG pictures. Needs shapely and pillow.
# Straight lines and circle arcs only, mirrored on the middle line. y points up, 690 tall, 364 wide.
import math, sys
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from PIL import Image, ImageDraw

SET = dict(high=690., tip=380., toe=128., ball=(280., 182., 208.), waist=1700., heel=(126., 10., 165.),   # radius of the tip and of the toe corner. ball: radius, half width, height of the widest point. waist: radius of the hollow side. heel: corner radius, its distance from the middle, radius of the end
           strap=66., fork=235., foot=76., rise=54., bow=540., edge=22., soft=5.)      # strap width, where the arms meet, end of the stem, first angle of an arm, radius of its curve, sole left beside the strap, corner radius
INK, CYAN, CREAM = '#0d1b20', '#1fc4ea', '#f4ecda'


def arc(c, r, a, b, n=240): return [(c[0] + r * math.cos(a + (b - a) * i / n), c[1] + r * math.sin(a + (b - a) * i / n)) for i in range(n + 1)]


def meet(a, p, b, q):
    """The point at distance p from a and q from b, on the right side of the way from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy); m = (d * d + p * p - q * q) / (2 * d); n = (p * p - m * m) ** .5
    return a[0] + (dx * m + dy * n) / d, a[1] + (dy * m - dx * n) / d


def sole(s):
    """Arcs on each side of the middle line, and each one touches the next: tip, toe corner, ball, hollow side, heel corner, heel end."""
    r, R, (B, half, y), w, (r2, x2, R2), h = s['toe'], s['tip'], s['ball'], s['waist'], s['heel'], s['high']; to = lambda a, b: math.atan2(b[1] - a[1], b[0] - a[0])
    tip, ball, end = (0, R), (half - B, y), (0, h - R2); heel = (x2, h - R2 + ((R2 - r2) ** 2 - x2 * x2) ** .5)
    toe = min((meet(tip, R - r, ball, B - r), meet(ball, B - r, tip, R - r)), key=lambda p: p[1] - p[0]); hollow = meet(ball, B + w, heel, r2 + w)
    side = arc(tip, R, -math.pi / 2, to(tip, toe)) + arc(toe, r, to(tip, toe), to(ball, toe))[1:] + arc(ball, B, to(ball, toe), to(ball, hollow))[1:]
    side += arc(hollow, w, to(ball, hollow) + math.pi, to(heel, hollow) + math.pi)[1:] + arc(heel, r2, to(heel, hollow), to(end, heel))[1:] + arc(end, R2, to(end, heel), math.pi / 2)[1:]
    return Polygon(side + [(-x, y) for x, y in side[-2:0:-1]])


def strap(s):
    """The Y, one width everywhere, round ends. The arms run up until the sole beside them is as wide as edge."""
    t, a, room = s['strap'], math.radians(s['rise']), sole(s).buffer(-s['strap'] / 2 - s['edge'], quad_segs=64); c = (-math.sin(a) * s['bow'], s['fork'] + math.cos(a) * s['bow'])
    lo, hi = 0., .6
    for _ in range(40):
        k = (lo + hi) / 2; p = arc(c, s['bow'], a - math.pi / 2, a - math.pi / 2 + k, 1)[-1]; lo, hi = (k, hi) if room.contains(Point(p)) else (lo, k)
    arm = arc(c, s['bow'], a - math.pi / 2, a - math.pi / 2 + lo); r = s['soft']
    return unary_union([LineString([(k * x, y) for x, y in arm]).buffer(t / 2, quad_segs=64) for k in (1, -1)] + [LineString([(0, s['foot'] + t / 2), (0, s['fork'])]).buffer(t / 2, quad_segs=64)]).buffer(r, quad_segs=32).buffer(-r, quad_segs=32)


def mark(**k):
    """The sole with the strap cut out, and the strap."""
    s = {**SET, **k}; y = strap(s); return sole(s).difference(y), y


def svg(o):
    ring = lambda r: 'M' + 'L'.join(f'{x:.2f} {SET['high'] - y:.2f}' for x, y in r.coords[:-1]) + 'Z'
    d = lambda p: ''.join(ring(r) for q in getattr(p, 'geoms', [p]) for r in (q.exterior, *q.interiors))
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-190 -10 380 710">\n' + ''.join(f'  <path fill="{c}" fill-rule="evenodd" d="{d(p)}"/>\n' for p, c in o) + '</svg>\n'


def png(o, ground, n, part=.7):
    """Draw at four times the size, then scale down for clean edges."""
    z = 4 if n < 1500 else 3; s = n * z * part / SET['high']; m = Image.new('RGB', (n * z, n * z), ground); d = ImageDraw.Draw(m)
    for p, c in o:
        for r, f in [(p.exterior, c)] + [(r, ground) for r in p.interiors]: d.polygon([(n * z / 2 + x * s, n * z / 2 - (y - SET['high'] / 2) * s) for x, y in r.coords], fill=f)
    return m.resize((n, n), Image.LANCZOS)


if __name__ == '__main__':
    out = sys.argv[1]; a, y = mark()
    for n, o, g in (('1_black_on_white', [(a, 'black')], 'white'), ('2_white_on_black', [(a, 'white')], 'black'), ('3_color', [(a, INK), (y.buffer(.5), CYAN)], CREAM)):
        png(o, g, 2560).save(f'{out}/kalyeah_mark_{n}.png'); open(f'{out}/mark_{n}.svg', 'w').write(svg(o))

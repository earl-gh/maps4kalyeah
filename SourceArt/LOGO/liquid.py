# Inside and cracks of the two berry pieces. The liquid, the colors and the crack habits come from SourceArt/CHARACTERS/berry.
import sys, os, numpy as np
from scipy.spatial import cKDTree
_here = os.path.dirname(os.path.abspath(__file__)); _b = os.path.join(_here, '..', 'CHARACTERS', 'berry'); sys.path.insert(0, _b)
from sheet import noise, st, mix, CYAN, GREEN, CORE, FILM, DUSK, NIGHT, BLUSH, DEEP
sys.path.remove(_b)
BALL = 112.      # units of the logo for one radius of the berry

# cracks: points of the line in logo units, widest half width. A leg starts wide and ends thin, a fork is .55 as wide
CRACKS = [
    ([(92, 716), (85, 692), (97, 667), (84, 640), (93, 613), (80, 586), (86, 556)], 5.2), ([(96, 665), (112, 650), (117, 628), (129, 612)], 3.3), ([(85, 638), (66, 622), (59, 601), (43, 585)], 3.0),
    ([(424, 4), (427, 32), (411, 58), (418, 86), (402, 114), (403, 142)], 5.0), ([(411, 57), (394, 72), (392, 95)], 2.9), ([(416, 85), (432, 101), (429, 120), (440, 136)], 3.1),
    ([(404, 240), (386, 228), (391, 207), (377, 188)], 3.0)]


def crack_lines():
    P, W = [], []
    for i, (q, w) in enumerate(CRACKS):
        q = np.array(q, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, d[-1], int(d[-1] / .25)); x = np.stack([np.interp(t, d, q[:, k]) for k in (0, 1)], 1); u = t / d[-1]
        k = np.exp(-.5 * (np.arange(-14, 15) / 5.) ** 2); k /= k.sum(); x = np.stack([np.convolve(np.pad(x[:, j], 14, 'edge'), k, 'valid') for j in (0, 1)], 1); r = np.random.default_rng(40 + i); un = np.interp(u, np.linspace(0, 1, 9), r.uniform(.78, 1.25, 9)); P.append(x); W.append(w * un * ((1 - u) ** .8 * .88 + .12))
    return np.concatenate(P), np.concatenate(W)


def pour(q0, seed, wide, scale):
    """Long currents that wind along the piece, one melts into the next. q0 in berry radii."""
    w = np.stack([noise(q0 / 1.15 + 9 * i, seed + i) for i in range(3)], -1) - .5; t = .9 * np.sin(1.3 * q0[..., 0] + seed) + .30 * q0[..., 1]; q = np.stack([q0[..., 0] * np.cos(t) - q0[..., 1] * np.sin(t), q0[..., 0] * np.sin(t) + q0[..., 1] * np.cos(t), q0[..., 2]], -1) * [.72, .95, 1] + .55 * w
    return st(.5 - wide, .5 + wide, .8 * noise(q / scale + 4, seed + 9) + .2 * noise(q / scale * 2.1 + 8, seed + 11))


def maps(x, y):
    """For points of the page: liquid color, deeper folds, tint of the film, light of the cracks, where the film is closed, relief."""
    q = np.stack([x / BALL, y / BALL, 0 * x], -1); A, B = pour(q, 60, .20, 1.0), pour(q + 3, 80, .20, 1.05); roll = A - pour(q + [-.02, .085, 0], 60, .20, 1.0); top, low = np.clip(roll, 0, 1), np.clip(-roll, 0, 1)
    hue = noise(q / .9 + 40, 9); lit = mix(CYAN, GREEN * [.6, 1.05, 1.15], st(.40, .70, hue) * .6); c = mix(np.array([.003, .27, .36]), lit * .74, A) * (1 - .35 * low)[..., None]; c = mix(c, CORE * .95, np.clip(top * 1.5, 0, .75))
    f = noise(q / .7 + 5, 31); tint = mix(mix(DUSK, NIGHT, st(.35, .70, f)), BLUSH, st(.35, .8, noise(q / .8 + 11, 30)) * .7)
    P, W = crack_lines(); d, i = cKDTree(P).query(np.stack([x, y], -1).reshape(-1, 2), k=24, workers=-1); e = (d - W[i]); j = e.argmin(1)[:, None]; e = np.take_along_axis(e, j, 1)[:, 0].reshape(x.shape); w = np.take_along_axis(W[i], j, 1)[:, 0].reshape(x.shape)
    film = st(-.35, .45, e); mid = st(.10, 1., -e / np.maximum(w, .5)); warm = st(0, 2.2, w); lit = mix(CYAN, GREEN, st(.5, .75, noise(q / .4 + 40, 9)) * .5); E = mix(lit, CORE, st(.02, .7, mid) * (.55 + .45 * warm)) * (1 - film)[..., None] + (lit * .5 + DEEP) * (np.exp(-np.maximum(e, 0) / 5.5) * .10 * film)[..., None] + FILM * (np.exp(-((e - .5) / .6) ** 2) * .16)[..., None]
    return c, B, tint, E, film, -st(.8, -.8, e)

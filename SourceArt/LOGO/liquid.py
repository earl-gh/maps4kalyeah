# Inside of the two berry pieces: glowing liquid, no cracks. The liquid and the colors come from SourceArt/CHARACTERS/berry.
import sys, os, numpy as np
_here = os.path.dirname(os.path.abspath(__file__)); _b = os.path.join(_here, '..', 'CHARACTERS', 'berry'); sys.path.insert(0, _b)
from sheet import noise, st, mix, CYAN, GREEN, CORE, DUSK, NIGHT, BLUSH
sys.path.remove(_b)
BALL = 112.      # units of the logo for one radius of the berry


def pour(q0, seed, wide, scale):
    """Long currents that wind along the piece, one melts into the next. q0 in berry radii."""
    w = np.stack([noise(q0 / 1.15 + 9 * i, seed + i) for i in range(3)], -1) - .5; t = .9 * np.sin(1.3 * q0[..., 0] + seed) + .30 * q0[..., 1]; q = np.stack([q0[..., 0] * np.cos(t) - q0[..., 1] * np.sin(t), q0[..., 0] * np.sin(t) + q0[..., 1] * np.cos(t), q0[..., 2]], -1) * [.72, .95, 1] + .55 * w
    return st(.5 - wide, .5 + wide, .8 * noise(q / scale + 4, seed + 9) + .2 * noise(q / scale * 2.1 + 8, seed + 11))


def maps(x, y):
    """For points of the page: liquid color, deeper folds, tint of the film."""
    q = np.stack([x / BALL, y / BALL, 0 * x], -1); A, B = pour(q, 60, .20, 1.0), pour(q + 3, 80, .20, 1.05); roll = A - pour(q + [-.02, .085, 0], 60, .20, 1.0); top, low = np.clip(roll, 0, 1), np.clip(-roll, 0, 1)
    hue = noise(q / .9 + 40, 9); lit = mix(CYAN, GREEN * [.6, 1.05, 1.15], st(.40, .70, hue) * .6); c = mix(np.array([.003, .27, .36]), lit * .74, A) * (1 - .35 * low)[..., None]; c = mix(c, CORE * .95, np.clip(top * 1.5, 0, .75))
    f = noise(q / .7 + 5, 31); tint = mix(mix(DUSK, NIGHT, st(.35, .70, f)), BLUSH, st(.35, .8, noise(q / .8 + 11, 30)) * .7)
    return c, B, tint

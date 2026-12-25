# The rift as a background: the bright liquid under the bridge panels of the map. python3 rift.py OUT.png SIZE
# The map gives the look and the shares: 75 percent sky blue, 15 percent bluish cyan, 10 percent greenish cyan, never black.
import sys, numpy as np
from PIL import Image
from liquid import noise, st, mix
C = lambda *a: np.array(a, float)
SEED = 4.1
SKY, SKYLO, SKYHI, CYAN, GREEN = C(92, 184, 252), C(76, 168, 238), C(128, 208, 255), C(24, 226, 242), C(28, 236, 208)


def rift(n):
    a = (np.arange(n) + .5) / n; x, y = np.meshgrid(a, a); u, v = .80 * x - .60 * y, .60 * x + .80 * y; p = np.stack([u * 1.25, v * 2.5, 0 * x + SEED], -1) * 1.25; w = lambda q, k, c: np.stack([noise(q / c + 7 * i, k + i) for i in range(2)] + [0 * x + .5], -1) - .5
    p = p + 2.0 * w(p, 3, 1.1); p = p + 1.0 * w(p, 13, .62); f = noise(p / .95 + 3, 21); g = noise(p / .7 + 11, 31); fold = .8 * noise(p / .60 + 17, 41) + .2 * noise(p / .3 + 2, 42)      # stirred twice, so it runs in long folds
    col = mix(mix(SKYLO, SKY, st(.30, .52, fold)), SKYHI, st(.54, .74, fold) * .85); s = 1.2 / n * 3
    f = f + .22 * (g - .5); lo, hi = np.quantile(f, [.75, .85]); soft = .004 + 3 * s                                  # a green ribbon runs along the shore of each cyan pool
    shade = 1 - st(0, .05, lo - f); col = mix(col, SKYHI, shade * .30 * (f < lo + soft)); col = mix(col, GREEN, st(lo - soft, lo + soft, f)); return mix(col, mix(CYAN, CYAN * .94 + 8, st(.4, .6, fold)), st(hi - soft, hi + soft, f))


if __name__ == '__main__': n = int(sys.argv[2]); a = rift(n * 2 if n < 1500 else n); im = Image.fromarray((np.clip(a, 0, 255) + .5).astype(np.uint8)); im.resize((n, n), Image.LANCZOS).save(sys.argv[1])

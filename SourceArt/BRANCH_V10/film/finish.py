"""Makes the film from the frames of a film run: python3 finish.py <folder of frames> <film.mp4> [--only first-last folder]

Lays the clips of film.json over each other, melts them together where both whip past, lets 1896 crack and break like glass with 2026 behind it,
and gives the end to the light of the rift. Needs opencv-python-headless, scipy, ffmpeg.
"""
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import Voronoi

FRAMES, OUT = Path(sys.argv[1]), sys.argv[2]
FILM = json.loads((Path(__file__).resolve().parent / "film.json").read_text())
FPS, N, W, H = 24, 720, 1920, 1080
CLIPS = FILM["clips"]
GLOW = np.array([1.0, 0.86, 0.30], np.float32)  # blue, green, red: the light of the cracks
CRACK, BREAK, GONE = 12.0, 13.5, 14.37  # seconds: the first crack, the burst, the last shard out of the picture
HEART = np.array([W * 0.5, H * 0.43])


def picture(clip, i):
    return (cv2.imread(str(FRAMES / f"{clip['file'] + i - clip['first']:05}.jpg")).astype(np.float32) / 255) ** 2.2


def smear(img, clip, i):
    """A whip is so fast that the pictures of one frame lie a few pixels apart: closes those gaps along the way it goes."""
    f = FILM["frames"][clip["file"] + i - clip["first"]]
    gap = f["blur"] / min(16, max(6, -(-f["blur"] // 7)))
    if gap < 7.5:
        return img
    a, b = np.array(f["a"][3:6]), np.array(f["b"][3:6])
    right = np.cross(f["a"][6:9], a)
    way = (cv2.BORDER_REPLICATE, (int(gap * 1.6) | 1, 1) if abs((b - a) @ right) > abs(b[1] - a[1]) else (1, int(gap * 1.6) | 1))
    return cv2.blur(img, way[1], borderType=way[0])


class Glass:
    """The picture as a pane: pieces small round the heart and large far out, and the way a crack runs through them."""
    def __init__(self):
        r = np.random.default_rng(1896)
        p = [HEART + r.normal(0, 26, 2) for _ in range(2)]
        for ring in np.geomspace(95, 1500, 10):
            n = int(9 + ring ** 0.42)
            for a in np.linspace(0, 2 * np.pi, n, endpoint=False) + r.uniform(0, 6.3):
                a, d = a + r.normal(0, 0.45 / n * 6.3 * 0.5), ring * r.uniform(0.82, 1.2)
                p.append(HEART + d * np.array([np.cos(a), np.sin(a)]))
        v = Voronoi(np.array(p))
        self.points = v.vertices
        self.cells = []
        for k, region in enumerate(v.point_region):
            c = v.regions[region]
            if c and -1 not in c and np.abs(v.vertices[c] - HEART).max() < 4500:
                self.cells.append((v.points[k], v.vertices[c]))
        edges = np.array([e for e in v.ridge_vertices if -1 not in e])
        size = np.linalg.norm(self.points[edges[:, 0]] - self.points[edges[:, 1]], axis=1)
        cost = size * r.uniform(0.6, 2.2, len(edges))
        n = len(self.points)
        self.when, before = dijkstra(coo_matrix((cost, (edges[:, 0], edges[:, 1])), (n, n)), directed=False, indices=int(np.linalg.norm(self.points - HEART, axis=1).argmin()), return_predecessors=True)
        self.tree = [(before[i], i) for i in range(n) if before[i] >= 0]  # the running cracks
        self.edges = edges  # all lines of the broken pane
        m = len(self.cells)
        self.slip = r.normal(0, 1, (m, 2))
        away = np.array([c - HEART for c, _ in self.cells])
        self.far = np.linalg.norm(away, axis=1)
        out = away / np.maximum(self.far, 1)[:, None]
        self.speed = np.column_stack([out * r.uniform(250, 900, (m, 1)) + r.normal(0, 90, (m, 2)), r.uniform(1500, 3600, m)])  # pixels a second: aside, and towards us
        axis = np.column_stack([-out[:, 1], out[:, 0], r.normal(0, 0.5, m)])
        self.axis = axis / np.linalg.norm(axis, axis=1)[:, None]
        self.spin = r.uniform(1.5, 6.0, m) * r.choice([1, 1, 1, -1], m)

    def reach(self, t):
        """How far the cracks have run: a jump on each beat, then they creep."""
        jumps = [(CRACK, 330), (12.75, 420), (13.125, 700), (13.3, 1500)]
        return sum(far * (1 - np.exp(-(t - at) / 0.07)) * (1 + 0.25 * (t - at)) for at, far in jumps if t > at)

    def lines(self, t):
        """The light of the cracks: thin white heart, cyan bloom."""
        reach, mask = self.reach(t), np.zeros((H, W), np.uint8)
        for a, b in self.tree:
            if self.when[a] < reach:
                u = min(1, (reach - self.when[a]) / max(self.when[b] - self.when[a], 1))
                q = self.points[a] + (self.points[b] - self.points[a]) * u
                width = 1 + min(2.6, (reach - self.when[a]) / 600)
                cv2.line(mask, tuple(np.int32(np.clip(self.points[a], -9000, 9000) * 8)), tuple(np.int32(np.clip(q, -9000, 9000) * 8)), 255, int(round(width)), cv2.LINE_AA, 3)
        return mask.astype(np.float32) / 255

    def broken(self, past, now, t):
        """Before the burst: the pieces sit a little askew, and 2026 shines through the gaps."""
        crack = self.lines(t)
        reach, img = self.reach(t), past.copy()
        for k, (c, poly) in enumerate(self.cells):
            loose = np.clip((reach - self.far[k] * 1.3) / 500, 0, 1)
            if loose > 0:
                self.lay(img, past, poly, poly + self.slip[k] * loose * (1.5 + 3 * max(0, t - 12.75)), 1.0)
        gap = np.clip(cv2.GaussianBlur(crack, (0, 0), 1.0) * 1.5, 0, 1)[..., None]
        img = img * (1 - gap) + now * gap
        return self.shine(img, crack, 0.55 + 0.45 * np.exp(-min(abs(t - b) for b in (CRACK, 12.75, 13.125, 13.3) if t >= b) / 0.12))

    @staticmethod
    def shine(img, mask, power):
        small = cv2.resize(mask, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        bloom = sum(cv2.GaussianBlur(small, (0, 0), s) * g for s, g in ((2, .8), (8, .75), (34, .7)))
        return img + (cv2.resize(bloom, (W, H))[..., None] * GLOW * 1.5 + mask[..., None] * (GLOW * 0.4 + 0.45)) * power

    @staticmethod
    def lay(img, tex, poly, to, light, alpha=1.0):
        """Puts one piece of tex, cut along poly, on img with its corners at to. Returns the box it fills."""
        lo, hi = np.floor(to.min(0)).astype(int) - 1, np.ceil(to.max(0)).astype(int) + 2
        lo, hi = np.maximum(lo, 0), np.minimum(hi, (W, H))
        if (hi - lo).min() < 2:
            return
        if len(poly) == 3:
            m = np.vstack([cv2.getAffineTransform(poly.astype(np.float32), to.astype(np.float32)), [0, 0, 1]])
        else:
            m = cv2.findHomography(poly.astype(np.float64), to.astype(np.float64))[0]
        if m is None:
            return
        size = tuple(int(x) for x in hi - lo)
        m = np.array([[1, 0, -lo[0]], [0, 1, -lo[1]], [0, 0, 1.0]]) @ m
        piece = cv2.warpPerspective(tex, m, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        mask = np.zeros(size[::-1], np.uint8)
        cv2.fillPoly(mask, [np.int32((to - lo) * 16)], 255, cv2.LINE_AA, 4)
        mask = mask.astype(np.float32)[..., None] / 255
        rim = np.zeros(size[::-1], np.uint8)
        cv2.polylines(rim, [np.int32((to - lo) * 16)], True, 255, 2, cv2.LINE_AA, 4)
        part = img[lo[1]:hi[1], lo[0]:hi[0]]
        part += (piece * light - part) * mask * alpha
        if light != 1.0 or alpha < 1:
            part += rim.astype(np.float32)[..., None] / 255 * GLOW * 0.5 * alpha

    def burst(self, past, now, t):
        """The pieces fly past us, 2026 is there."""
        total, steps, lens = np.zeros_like(now), 16, 1500.0
        for s in range(steps):
            at = t + (s + 0.5) / steps * 0.5 / FPS - BREAK
            img = now.copy()
            for k in np.argsort(-self.far):  # the middle flies first and is nearest
                c, poly = self.cells[k]
                x = at - self.far[k] / 5200
                x = max(0.0, x)
                x = x * x / (x + 0.16)  # a heartbeat of weight before they rush
                z = self.speed[k, 2] * x * (1 + 1.5 * x)
                if z > lens * 0.93:
                    continue
                a, u = self.spin[k] * x, self.axis[k]
                cross = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
                turn = np.eye(3) + np.sin(a) * cross + (1 - np.cos(a)) * cross @ cross
                p = np.column_stack([poly - c, np.zeros(len(poly))]) @ turn.T
                p[:, :2] += c - HEART + self.speed[k, :2] * x
                depth = lens - z - p[:, 2]
                if depth.min() < 60:
                    continue
                to = p[:, :2] * (lens / depth)[:, None] + HEART
                if np.abs(to).max() > 20000:
                    continue
                self.lay(img, past, poly, to, float(0.62 + 0.55 * abs(turn[2, 2]) ** 3 + 0.9 * max(0, turn[0, 2]) ** 6) + 1e-3, float(np.clip((lens * 0.93 - z) / (lens * 0.3), 0, 1)))
            total += img
        img = total / steps
        x = t - BREAK
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.hypot(xx - HEART[0], yy - HEART[1])
        flash = np.exp(-(d / (260 + 2600 * x)) ** 2) * 0.5 * np.exp(-x / 0.10) + 0.10 * np.exp(-x / 0.09)
        ring = np.exp(-((d - 3400 * x) / (50 + 300 * x)) ** 2) * 0.35 * np.exp(-x / 0.16)
        return img + (flash + ring)[..., None] * (GLOW * 0.75 + 0.25)


GLASS = None


def frame(i):
    global GLASS
    t = i / FPS
    on = [c for c in CLIPS if c["first"] <= i < c["first"] + c["count"]]
    if len(on) == 2 and on[0]["name"] == "past" and on[1]["name"] == "now":
        GLASS = GLASS or Glass()
        past, now = picture(on[0], i), picture(on[1], i)
        img = past if t < CRACK else GLASS.broken(past, now, t) if t < BREAK - 1e-6 else GLASS.burst(past, now, t) if t < GONE else now
    elif len(on) == 2:
        u = (i - on[1]["first"] + 1) / (on[0]["first"] + on[0]["count"] - on[1]["first"] + 1)
        u = u * u * (3 - 2 * u)
        img = smear(picture(on[0], i), on[0], i) * (1 - u) + smear(picture(on[1], i), on[1], i) * u
    else:
        c = on[0] if on else CLIPS[-1]
        j = min(i, c["first"] + c["count"] - 1)
        img = smear(picture(c, j), c, j)
    if i < 16:
        img = img * ((i + 1) / 17) ** 2.2
    k = max(0, (i - (N - 13)) / 6)
    if k > 0:  # the light of the crack takes the picture, then goes out
        img = img + (GLOW * 0.85 + 0.05 - img) * min(k, 1) ** 1.6
        if i >= N - 6:
            img = img * (1 - (i - (N - 6) + 1) / 6) ** 2.6
    img = np.where(img > 0.8, 0.8 + 0.2 * np.tanh((img - 0.8) / 0.2), img)  # bright light rolls off instead of clipping
    return (np.clip(img, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)


def main():
    cv2.setNumThreads(1)
    first, last, folder = 0, N - 1, None
    if "--only" in sys.argv:
        k = sys.argv.index("--only")
        first, last = map(int, sys.argv[k + 1].split("-"))
        folder = Path(sys.argv[k + 2])
        folder.mkdir(parents=True, exist_ok=True)
    else:
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-vf", "scale=out_color_matrix=bt709",
                              "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as pool:
        for i, img in zip(range(first, last + 1), pool.map(frame, range(first, last + 1))):
            if folder:
                cv2.imwrite(str(folder / f"{i:05}.jpg"), img)
            else:
                p.stdin.write(img.tobytes())
    if not folder:
        p.stdin.close()
        sys.exit(p.wait())


if __name__ == "__main__":
    main()

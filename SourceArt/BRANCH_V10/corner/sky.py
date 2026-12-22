"""Paint the sky of V10: one wide picture, warm and gold over 1896 in the west, clear and blue over 2026 in the east.

Run: python corner/sky.py
Clouds are few, large and painted in planes: gold where they face the low sun, rose in the middle, violet underneath.
The picture wraps at its sides. Left to right it covers south, west, north, east, south, the way SH_Env_DuskSkybox reads it.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

W, H = 2048, 1024
OUT = Path(__file__).resolve().parents[3] / "Assets/_Project/Maps/BRANCH_V10/Textures/T_V10_Sky.png"


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], "f4")


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(v, stops):
    """Colour by height. Stops are (height in degrees, colour)."""
    at = [q[0] for q in stops]
    return np.stack([np.interp(v, at, [rgb(q[1])[i] for q in stops]) for i in range(3)], -1)


def noise(r, sx, sy):
    n = nd.gaussian_filter(r.standard_normal((H, W)).astype("f4"), (sy, sx), mode=("nearest", "wrap"))
    return n / n.std()


def main():
    r = np.random.default_rng(1896)
    x = (np.arange(W) + 0.5) / W * 2 * np.pi - np.pi            # 0 is north, as atan2(x, z)
    deg = (0.5 - (np.arange(H) + 0.5) / H) * 180
    X, V = np.meshgrid(x, deg)
    west = 0.5 - 0.5 * np.sin(X)                                  # 1 in the west, 0 in the east
    west = smooth(0.15, 0.85, west)[..., None]
    old = ramp(V, [(-90, "8E7F8C"), (-3, "E9C9A6"), (0, "FBE3B8"), (7, "F9CFA2"), (17, "EDB3A6"), (32, "BFA3C6"), (55, "8E9BD0"), (90, "6F86C4")])
    new = ramp(V, [(-90, "7F8AA0"), (-3, "D3DCE6"), (0, "F0E3DC"), (7, "E2D6E4"), (17, "BFCBEA"), (32, "95B4E6"), (55, "6E97DB"), (90, "567FCB")])
    sky = old * west + new * (1 - west)

    sun = np.array([-0.402, 0.695, -0.596])                       # towards the light, the same sun as the scene
    sun_x = np.arctan2(sun[0], sun[2])
    toward = 0.5 + 0.5 * np.cos(X - sun_x)

    # Clouds lie on a level sheet, so they shrink and crowd towards the horizon. The noise repeats, so the picture has no seam.
    n = 1024
    q = np.random.default_rng(12)
    field = sum(nd.gaussian_filter(q.standard_normal((n, n)).astype("f4"), g, mode="wrap") * k for g, k in ((52, 52), (24, 13), (11, 3.6), (5, 0.95)))
    field = (field - field.mean()) / field.std()
    el = np.radians(np.maximum(V, 0.0))
    reach = np.cos(el) / (np.sin(el) + 0.16)
    px, pz = reach * np.sin(X), reach * np.cos(X)

    def cover(scale, dx, dz, drop=0.0):
        k = n / scale
        at = lambda c, o: (c + o) * k
        return nd.map_coordinates(field, [at(pz, dz) % n, at(px, dx) % n], order=1, mode="grid-wrap")

    to_sun = np.array([np.sin(sun_x), np.cos(sun_x)])
    for scale, dx, dz, low, size, haze in ((7.5, 0.3, 0.9, 0.62, 0.17, 0.30), (5.2, 2.1, 1.4, 0.95, 0.12, 0.10)):
        body = cover(scale, dx, dz)
        near = cover(scale, dx + to_sun[0] * size, dz + to_sun[1] * size)
        solid = smooth(low, low + 0.20, body) * smooth(1.5, 5.0, V) * (0.55 + 0.45 * smooth(3, 14, V))
        thick = smooth(low, low + 1.5, body)
        t = np.clip(0.60 + (body - near) * 1.5 - thick * 0.42 + (toward - 0.5) * 0.30, 0, 1)
        steps = (np.floor(t * 5) + smooth(0.30, 0.70, (t * 5) % 1)) / 5    # brush planes, not an airbrush
        c = np.stack([np.interp(steps, [0, 0.35, 0.65, 1], [rgb(a)[i] for a in ("A690BE", "D3A3B8", "F6C0A4", "FFEBC9")]) for i in range(3)], -1)
        d = np.stack([np.interp(steps, [0, 0.35, 0.65, 1], [rgb(a)[i] for a in ("9DAEDD", "C6C3E6", "F0D3DE", "FFF7EF")]) for i in range(3)], -1)
        c = (c * west + d * (1 - west)) * (1 - haze) + sky * haze
        far = (1 - smooth(4, 20, V))[..., None] * 0.55
        c = c * (1 - far) + sky * far
        sky = sky * (1 - solid[..., None]) + c * solid[..., None]

    # Far streaks, combed by the wind, stronger near the sun.
    s = noise(r, 150, 3.2) + noise(r, 42, 1.9) * 0.5
    veil = smooth(0.7, 1.9, s) * smooth(9, 24, V) * (1 - smooth(48, 74, V))
    tint = rgb("FFDCC4") * west + rgb("FFFFFF") * (1 - west)
    sky = sky + (tint - sky) * (veil * (0.22 + 0.22 * toward))[..., None]
    sky = sky + (rgb("FFE9BF") - sky) * (smooth(0.80, 1.0, toward) * np.exp(-((V - 6) / 20) ** 2) * 0.35)[..., None]
    grain = noise(r, 3, 3) * 0.004
    im = Image.fromarray((np.clip(sky + grain[..., None], 0, 1) * 255 + 0.5).astype(np.uint8))
    im.save(OUT, optimize=True)
    im.resize((1400, 700), Image.LANCZOS).save(Path(__file__).resolve().parents[1] / "build/sky.jpg", quality=90)
    print("SKY", OUT.name, round(OUT.stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()

"""The painter's layers for a tile, in the order artists use in Substance Painter.

Fill (already painted), cavities, edges, colour variation, light gradient, shine.
Shade never turns grey: it moves towards the cool side, and light moves towards the warm side.
Returns the finished colour, plus a map with cavity shade in red and painted shine in green (0.5 means no change).
"""
import numpy as np


# Large walls and floors sit behind players, so they stay calm. Small props and worn wood may be rich.
CALM = {"plaster": 0.42, "silver": 0.35, "chrome": 0.4, "stone": 0.55, "marble": 0.55, "paint": 0.5, "concrete": 0.6, "slab": 0.6, "enamel": 0.55, "canvas": 0.6, "rolap": 0.6}


def strength(name):
    return CALM.get(name.split("_")[0], 0.85)


def soft(a, size):
    """Tileable blur, size in pixels."""
    f = np.fft.fftfreq(a.shape[0])
    g = np.exp(-(f * size) ** 2 * 19.7)
    axes = (0, 1)
    k = np.outer(g, g)
    return np.fft.ifft2(np.fft.fft2(a, axes=axes) * (k if a.ndim == 2 else k[..., None]), axes=axes).real


def noise(r, n, size):
    a = soft(r.standard_normal((n, n)), size)
    return a / (np.abs(a).max() + 1e-9)


def finish(c, h, seed, name=""):
    n = c.shape[0]
    r = np.random.default_rng(seed + 77)
    # Relief comes from the sculpted height, plus a little from the brushwork itself.
    lum = c.mean(axis=2)
    relief = (h - h.mean()) / (h.std() + 0.05) + 0.7 * (lum - soft(lum, 60)) / (lum.std() + 0.03)
    wide, fine = soft(relief, 14), soft(relief, 3)
    cavity = np.clip(soft(relief, 34) - wide, 0, 1.2) * 0.5 + np.clip(wide - fine, 0, 1.2) * 0.6
    edge = np.clip(fine - wide - 0.12, 0, 1.2) * np.clip(0.55 + noise(r, n, 26), 0, 1)  # broken, never a full outline
    s = strength(name) if name else 1.0
    out = c.copy()
    shade = np.array([0.66, 0.57, 0.66])
    out *= 1 - np.clip(cavity * 0.62 * s, 0, 0.62)[..., None] * (1 - shade)
    out *= 1 + np.clip(edge * 0.34 * s, 0, 0.3)[..., None] * np.array([1.0, 0.92, 0.74])
    # Broad brush washes: hue moves warm to cool, saturation breathes, value hardly changes.
    warm, deep = noise(r, n, 150)[..., None], noise(r, n, 90)[..., None]
    out *= 1 + warm * np.array([0.055, 0.012, -0.06]) * s
    g = out.mean(axis=2, keepdims=True)
    out = g + (out - g) * (1 + 0.24 * deep * s)
    out *= 1 + 0.05 * noise(r, n, 120)[..., None] * s
    # Painted light from the upper left, so a flat wall still has form.
    m = soft(relief, 7)
    slope = (np.roll(m, -3, 0) - np.roll(m, 3, 0)) + (np.roll(m, -3, 1) - np.roll(m, 3, 1))
    out *= 1 + np.clip(slope * 0.055 * s, -0.09, 0.09)[..., None] * np.array([1.0, 0.95, 0.85])
    # Shine is painted like a colour: worn edges are smoother, cavities are dusty, and strokes differ.
    shine = 0.5 + s * (0.30 * cavity - 0.34 * edge + 0.13 * noise(r, n, 40) + 0.09 * noise(r, n, 9))
    ao = 1 - np.clip(cavity * 0.55, 0, 0.6)
    return np.clip(out, 0, 1), np.clip(np.stack([ao, shine, np.zeros_like(ao)], 2), 0, 1)

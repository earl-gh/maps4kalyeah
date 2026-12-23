"""The sound effects of the Branch film. All are made here from noise and tones, driven by the camera itself: its speed, its turns and how near it passes a wall.

Run: python3 sfx.py <work folder>. Writes one wav for each kind. near.json, from near.py, holds the metres to the left, the right and above for every frame.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, istft, sosfilt, stft

OUT, SR, LONG = Path(sys.argv[1]) / "sfx", 48000, 30.0
OUT.mkdir(parents=True, exist_ok=True)
N = int(SR * LONG)
T = np.arange(N) / SR
RNG = np.random.default_rng(2026)
FRAMES = json.loads((Path(__file__).resolve().parent.parent / "film.json").read_text())["frames"]
NEAR = np.array(json.loads((Path(__file__).resolve().parent / "near.json").read_text()), float)
CLOCK = (np.arange(720) - 6) / 24  # the film starts six frames in


def at(points):
    """A curve through (time, value) points."""
    a = np.array(points, float)
    return np.interp(T, a[:, 0], a[:, 1])


def bump(t, before, after, power=1.6):
    """Rises to 1 at t and falls away: the shape of something that passes."""
    x = np.where(T < t, 1 + (T - t) / before, 1 - (T - t) / after)
    return np.clip(x, 0, 1) ** power


def fall(t, seconds):
    return np.where(T >= t, np.exp(-(np.maximum(T - t, 0)) / seconds), 0) * np.clip((T - t) * 400, 0, 1)


def band(y, lo, hi, order=2):
    return sosfilt(butter(order, [lo, min(hi, SR * 0.49)], "band", fs=SR, output="sos"), y)


def low(y, hz, order=2):
    return sosfilt(butter(order, hz, "low", fs=SR, output="sos"), y)


def air(centre, width, seed):
    """Noise whose pitch moves: centre in Hz and width in octaves are curves over the film."""
    f, t, z = stft(np.random.default_rng(seed).normal(0, 1, N), SR, nperseg=2048, noverlap=1536)
    c, w = np.interp(t, T, centre * np.ones(N)), np.interp(t, T, width * np.ones(N))
    z *= np.exp(-0.5 * (np.log2(np.maximum(f, 10)[:, None] / c) / w) ** 2)
    y = istft(z, SR, nperseg=2048, noverlap=1536)[1][:N]
    y = np.pad(y, (0, N - len(y)))
    return y / (np.sqrt(np.mean(y ** 2)) + 1e-9) * 0.2


def pan(y, where):
    """where: -1 left, 1 right."""
    a = (np.clip(where, -1, 1) + 1) * np.pi / 4
    return np.stack([y * np.cos(a), y * np.sin(a)], 1) * 1.2


def wide(make):
    """Two different takes of the same noise, left and right."""
    return np.stack([make(1), make(2)], 1)


def tone(hz):
    return np.sin(2 * np.pi * np.cumsum(hz * np.ones(N)) / SR)


def save(name, y):
    wavfile.write(OUT / f"{name}.wav", SR, y.astype(np.float32))
    print(f"SFX {name}: peak {np.abs(y).max():.2f}")


speed = np.array([np.linalg.norm(np.subtract(f["b"][:3], f["a"][:3])) * 24 for f in FRAMES])
turn = np.degrees([np.arccos(np.clip(np.dot(f["a"][3:6], f["b"][3:6]), -1, 1)) * 24 for f in FRAMES])
side = np.array([np.sign(np.cross(f["a"][3:6], f["b"][3:6])[1]) for f in FRAMES]) * np.clip(turn / 90, 0, 1)
smooth = lambda v, s=1.2: np.interp(T, CLOCK, gaussian_filter1d(v.astype(float), s))
flying = at([(17.6, 0), (17.9, 1), (29.3, 1), (29.6, 0)])

# --- wind round the lens: louder and brighter with the speed, leaning into the turns
v = smooth(speed) * flying
wind = wide(lambda k: air(260 + 95 * v, 0.9, k)) * (0.028 * v ** 1.15)[:, None] * 0.55
wind *= np.stack([1 - 0.35 * smooth(side), 1 + 0.35 * smooth(side)], 1)
save("wind", wind)

# --- passing things: each wall, post or beam that comes near makes its own rush, from its own side
rush, near = np.zeros((N, 2)), np.stack([gaussian_filter1d(NEAR[:, k], 0.6) for k in range(3)], 1)
seed = 10
for k, place in enumerate((-0.85, 0.85, 0.0)):
    for i in range(434, 706):
        d = near[i, k]
        if d < 2.75 and d == near[max(0, i - 3):i + 4, k].min() and d < near[max(0, i - 9):i + 10, k].max() - 0.35:
            t, force = CLOCK[i], np.clip(speed[i] / 9, 0.4, 1.2) * np.clip(1.5 / max(d, 0.8), 0.4, 1.4)
            y = air(at([(t - 0.3, 500), (t, 1500), (t + 0.25, 420)]), 0.75, seed) * bump(t, 0.22, 0.26) * force
            y += air(at([(t - 0.3, 140), (t, 230), (t + 0.3, 90)]), 0.6, seed + 1) * bump(t, 0.18, 0.3) * force * 0.9
            rush += pan(y, np.clip(place + 0.3 * np.sign(place) * at([(t - 0.3, -1), (t + 0.3, 1)]), -1, 1))
            print(f"  rush at {t:.2f} s, {d:.1f} m, side {place}")
            seed += 2
for i in range(9):  # the ribs of the bridge flick past, left and right
    t = 26.02 + i * 0.125
    rush += pan(air(900 + 100 * (i % 2), 0.6, 60 + i) * bump(t, 0.05, 0.08) * 0.65, 0.8 if i % 2 else -0.8)
save("rush", rush)

# --- camera moves of the first half, and the big whip through the years
moves = np.zeros((N, 2))
for t, force, hz, before, after, a, b in [(4.22, 1.1, 900, 0.65, 0.22, -0.2, 0.9), (5.62, 0.45, 700, 0.4, 0.25, 0.4, -0.4), (7.85, 0.35, 600, 0.35, 0.2, -0.3, 0.3), (10.44, 0.5, 900, 0.3, 0.25, 0.6, -0.6),
                                          (12.92, 0.8, 520, 0.45, 0.25, 0.2, -0.95), (13.70, 0.9, 800, 0.4, 0.15, -0.6, -0.9), (17.72, 0.8, 1000, 0.55, 0.12, -0.7, 0.4), (23.2, 0.35, 900, 0.4, 0.3, 0.5, 0.2), (28.3, 0.85, 1100, 0.4, 0.35, -0.7, 0.8)]:
    y = air(at([(t - before, hz * 0.4), (t, hz * 1.7), (t + after, hz * 0.5)]), 0.8, int(t * 100)) * bump(t, before, after) * force
    moves += pan(y, at([(t - before, a), (t + after, b)]))
whip = np.interp(T, CLOCK, np.where((CLOCK > 7.87) & (CLOCK < 10.45), speed / 16, 0))
moves += pan(air(200 + 2600 * whip, 0.9, 77) * whip ** 1.3 * 2.0, at([(8.6, 0.6), (9.25, 0), (9.8, -0.8)]))
moves += pan(air(70 + 160 * whip, 0.7, 78) * whip * 1.6, 0 * T)
save("moves", moves)

# --- hits: a deep drop under every great chord, and a crack of air on top
hits = np.zeros(N)
for t, force, seconds in [(9.25, 1.0, 0.75), (10.458, 0.4, 0.35), (12.25, 0.4, 0.35), (17.75, 0.7, 0.5), (26.345, 0.75, 0.55), (29.21, 1.0, 0.34)]:
    x = np.maximum(T - t, 0)
    hits += np.sin(2 * np.pi * (38 * x + 62 * 0.07 * (1 - np.exp(-x / 0.07)))) * fall(t, seconds) * force
    hits += low(RNG.normal(0, 1, N) * fall(t, 0.05), 2600) * force * 0.45
hits = np.tanh(hits * 1.3)
save("hits", np.stack([hits, hits], 1) * 0.8)

# --- risers: breath drawn in before the whip, before the flight, before the bridge, and into the crack
rise = np.zeros((N, 2))
for a, b, force in [(7.9, 9.24, 1.0), (16.0, 17.74, 0.8), (25.0, 26.34, 0.75), (27.9, 29.2, 0.8)]:
    u = np.clip((T - a) / (b - a), 0, 1) * (T < b)
    g = u ** 2.6 * force
    rise += wide(lambda k: air(300 * 2 ** (4.2 * u), 0.5, 200 + k + int(a * 7))) * g[:, None] * 0.9
    glide = 110 * 2 ** (2 * u)
    rise += np.stack([sum(tone(glide * r) for r in (1, 1.5, 2.006)), sum(tone(glide * r) for r in (1.004, 1.497, 2))], 1) * (g * 0.05)[:, None]
save("risers", rise)

# --- the cracks: a glassy hum that grows near them, with sparks. It wakes the film and swallows its end.
glow = np.maximum.reduce([at([(0, 0.0), (0.12, 0.9), (0.7, 0.75), (1.8, 0.12), (2.5, 0)]), at([(20.3, 0), (20.9, 0.35), (21.6, 0.3), (22.3, 0)]), at([(28.2, 0), (28.9, 0.35), (29.45, 0.9), (29.72, 1.35), (29.86, 0.5), (29.95, 0)]),
                         *[at([(a - 0.02, 0), (a + 0.05, 0.22), (b - 0.03, 0.22), (b, 0)]) for a, b in ((14.583, 15.25), (15.75, 16.125), (16.417, 16.667), (16.875, 17.083))]])
bend = 1 + at([(29.2, 0), (29.75, 0.5), (30, 0.5)]) ** 1.5
hum = []
for c in (0, 1):
    y = sum(a * tone(bend * f * (1 + 0.0016 * (c - 0.5)) + 1.5 * np.sin(2 * np.pi * (0.7 + 0.23 * i) * T + c)) * (0.65 + 0.35 * np.sin(2 * np.pi * (2.3 + 1.1 * i) * T + 2 * c + i))
            for i, (f, a) in enumerate([(146.8, 0.55), (293.7, 0.5), (587.3, 0.35), (880.0, 0.24), (1174.7, 0.18), (1760.0, 0.12), (2637.0, 0.06)]))
    hum.append(y * 0.16)
rift = np.stack(hum, 1) * glow[:, None]
for _ in range(170):
    t, f = RNG.uniform(0, 29.8), RNG.choice([1174.7, 1760, 2349.3, 2637, 3520, 4698.6])
    g = np.interp(t, T, glow)
    if g > 0.05:
        i = int(t * SR)
        x = np.arange(min(int(0.22 * SR), N - i)) / SR
        rift[i:i + len(x)] += (np.sin(2 * np.pi * f * x) * np.exp(-x / 0.045) * np.clip(x * 900, 0, 1) * g * 0.06)[:, None] * np.array([RNG.uniform(0.2, 1), RNG.uniform(0.2, 1)])
suck = np.clip((T - 29.3) / 0.43, 0, 1) ** 2 * (T < 29.74) + (T >= 29.74) * np.clip(1 - (T - 29.74) / 0.12, 0, 1)
rift += wide(lambda k: air(500 * 2 ** (3 * np.clip((T - 29.3) / 0.45, 0, 1)), 0.9, 300 + k)) * suck[:, None] * 0.9
save("rift", rift)

# --- the fountain: water that is near or far, as the camera is
flips = [13.75, 14.583, 15.25, 15.75, 16.125, 16.417, 16.667, 16.875, 17.083, 17.75]
water = at([(0, 0.2), (0.6, 0.8), (1.6, 1), (2.52, 0.9), (2.56, 0)])
for a, b in list(zip(flips, flips[1:]))[::2]:
    water = np.maximum(water, at([(a - 0.01, 0), (a + 0.03, 1), (b - 0.03, 1), (b, 0)]))
water = np.maximum(water, at([(20.2, 0), (21.3, 0.7), (22.0, 1), (22.9, 0.2), (23.4, 0)]))
def splash(k):
    r = np.random.default_rng(400 + k)
    y = air(3600, 1.0, 410 + k) * (0.75 + 0.5 * gaussian_filter1d(r.normal(0, 1, N), 700) * 26) * 0.5
    drops = np.zeros(N)
    for t in r.uniform(0, 29.5, 900):  # bubbles: short tones that slide up
        i = int(t * SR)
        if water[i] > 0.02:
            x = np.arange(int(0.05 * SR)) / SR
            f = r.uniform(500, 2300)
            drops[i:i + len(x)] += (np.sin(2 * np.pi * (f * x + f * 4 * x * x)) * np.exp(-x / 0.011) * r.uniform(0.05, 0.22))[:max(0, N - i)]
    return y + drops
save("fountain", wide(splash) * water[:, None])

# --- 1896 outside: birds, and wind over the roofs by the harbour
birds = np.zeros((N, 2))
for t, f, place in [(1.05, 3900, 0.5), (1.32, 4300, 0.55), (1.9, 3500, -0.6), (3.1, 4100, 0.7), (3.3, 4500, 0.7), (5.95, 3800, -0.7), (6.12, 4250, -0.65), (6.3, 3900, -0.6), (6.95, 4600, 0.6), (7.12, 4400, 0.65), (14.1, 4200, 0.6), (21.4, 4000, -0.6), (21.55, 4500, -0.6)]:
    x = T - t
    birds += pan(np.sin(2 * np.pi * (f * x + 90 * np.sin(2 * np.pi * 24 * x) / 24 * 4)) * ((x > 0) & (x < 0.13)) * np.sin(np.pi * np.clip(x / 0.13, 0, 1)) ** 2 * 0.13, place)
save("birds", birds)
save("harbour", wide(lambda k: air(420, 0.8, 500 + k)) * (at([(5.6, 0), (6.1, 0.7), (7.6, 0.8), (7.9, 0)]) * (0.8 + 0.3 * np.sin(2 * np.pi * 0.6 * T)))[:, None])

# --- the tram: two strokes of its bell, iron on rails that grows until it passes
tram = np.zeros((N, 2))
for t in (2.72, 3.02):
    for r, a, s in [(1, 1, 0.5), (2.76, 0.6, 0.28), (5.4, 0.35, 0.14), (8.9, 0.2, 0.07)]:
        tram += pan(tone(1174.7 * r) * fall(t, s) * a * 0.17, 0.05)
come = at([(2.54, 0.12), (3.6, 0.5), (4.12, 1), (4.25, 0.5), (4.45, 0)])
iron = band(RNG.normal(0, 1, N), 60, 420) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 7.2 * T))) * 0.5 + tone(63) * 0.18
tram += pan((iron + air(2900, 0.12, 610) * 0.10 * (0.5 + 0.5 * np.sin(2 * np.pi * 3.1 * T))) * come, at([(2.6, 0), (3.6, 0.15), (4.25, 0.9)]))
save("tram", tram)

# --- 2026: the hum of the city, a train coming in over the station, its chime, and the jeepney
city = np.maximum.reduce([at([(9.1, 0), (9.5, 0.6), (13.72, 0.6), (13.75, 0)]), at([(26.1, 0), (26.8, 0.7), (29.2, 0.7), (29.5, 0)]), *[at([(a - 0.01, 0), (a + 0.03, 0.7), (b - 0.03, 0.7), (b, 0)]) for a, b in list(zip(flips, flips[1:]))[1::2]]])
now = wide(lambda k: air(170, 1.1, 700 + k)) * city[:, None] * 0.8
come = at([(10.4, 0.1), (11.4, 0.8), (12.1, 1), (12.25, 0.25), (12.6, 0)])
rail = (np.abs(np.sin(np.pi * T / 0.31)) ** 30 + np.abs(np.sin(np.pi * (T - 0.09) / 0.31)) ** 30)
now += pan((air(330, 1.0, 710) * (0.8 + 0.9 * rail) + tone(at([(10.4, 410), (12.2, 560)])) * 0.035 + tone(at([(10.4, 822), (12.2, 1118)])) * 0.02) * come * 0.9, at([(10.4, -0.8), (12.25, 0.6)]))
for i, f in enumerate((880.0, 739.99, 587.33)):  # its own three notes, in the key of the music
    now += pan((tone(f) + 0.3 * tone(2 * f)) * fall(10.62 + i * 0.2, 0.3) * 0.10, 0.3)
save("station", now)
come = at([(12.22, 0.15), (12.9, 0.7), (13.6, 1.0), (13.74, 0.9), (13.76, 0)])
beat = at([(12.2, 24), (12.9, 31), (13.75, 38)])
phase = np.cumsum(beat) / SR
motor = np.exp(-((phase % 1) / 0.16)) * (1 + 0.25 * np.sin(np.pi * phase))
motor = np.tanh(low(motor - 0.16, 900) * 2.2 + band(RNG.normal(0, 1, N), 200, 1500) * motor * 0.35)
jeep = pan(motor * come * 0.42, at([(12.2, 0.1), (13.75, -0.5)]))
for t, d in ((12.62, 0.1), (12.78, 0.26)):
    gate = np.clip((T - t) * 90, 0, 1) * np.clip((t + d - T) * 70, 0, 1)
    jeep += pan(sum(np.tanh(3 * tone(f)) * a for f, a in ((440, 0.5), (554.4, 0.45))) * gate * 0.14, -0.1)
save("jeepney", low(jeep.T, 5200).T)

# --- the clock: every flip of the years is a stroke of it, tick for 1896 and tock for 2026
clock = np.zeros((N, 2))
for k, t in enumerate(flips[:-1]):
    f = 2100 if k % 2 == 0 else 1500
    y = (tone(f) * fall(t, 0.018) + 0.5 * tone(f * 2.63) * fall(t, 0.009) + 0.5 * tone(f * 0.31) * fall(t, 0.03)) * 0.5
    y += air(at([(t - 0.1, 5000), (t + 0.12, 900)]), 0.8, 800 + k) * bump(t, 0.07, 0.16) * (0.7 + 0.05 * k)
    clock += pan(y, -0.35 if k % 2 == 0 else 0.35)
save("clock", clock)

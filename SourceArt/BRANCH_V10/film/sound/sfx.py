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
FILM = json.loads((Path(__file__).resolve().parent.parent / "film.json").read_text())


def seen(i):
    """The pose of frame i of the film: of the clip that is on top."""
    c = [c for c in FILM["clips"] if c["first"] + (3 if c["first"] else 0) <= i and not (c["name"] == "now" and i < 324)][-1]
    return FILM["frames"][c["file"] + min(i - c["first"], c["count"] - 1)]


FRAMES = [seen(i) for i in range(720)]
NEAR = np.array(json.loads((Path(__file__).resolve().parent / "near.json").read_text()), float)
CLOCK = np.arange(720) / 24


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
CUTS = {3.0: 1, 5.25: 1, 7.5: -1, 15.75: -1, 18.0: 0, 20.25: 1, 22.5: 1}  # the whips, and to which side they go
BREAK = 13.5
frozen = at([(0, 0), (12, 0), (12.6, 1), (13.45, 1), (13.5, 0), (30, 0)])  # how much time stands still

# --- wind round the lens, all through the film: louder and brighter with the speed, leaning into the turns
v = np.interp(T, CLOCK, gaussian_filter1d(speed, 3)) * (1 - 0.8 * frozen) * at([(0, 0), (1, 1), (29.3, 1), (29.7, 0)])
wind = wide(lambda k: air(250 + 95 * v, 0.9, k)) * (0.05 + 0.028 * v ** 1.15)[:, None] * 0.6
lean = np.interp(T, CLOCK, gaussian_filter1d(side, 2))
save("wind", wind * np.stack([1 - 0.35 * lean, 1 + 0.35 * lean], 1))

# --- each whip of the camera: a rush of air that starts in one place and ends in the next. This sound carries every cut.
moves = np.zeros((N, 2))
for n, (t, way) in enumerate(CUTS.items()):
    y = air(at([(t - 0.6, 260), (t, 1900), (t + 0.6, 300)]), 0.85, 30 + n) * bump(t, 0.6, 0.62, 2.0)
    y += air(at([(t - 0.5, 90), (t, 240), (t + 0.6, 80)]), 0.6, 50 + n) * bump(t, 0.5, 0.6, 2.0) * 0.8
    moves += pan(y, at([(t - 0.45, -0.75 * way), (t + 0.45, 0.75 * way)]))
save("moves", moves)

# --- passing things in the last flight: each wall that comes near makes its own rush, from its own side
rush, near, seed = np.zeros((N, 2)), np.stack([gaussian_filter1d(NEAR[:, k], 0.6) for k in range(3)], 1), 100
for k, place in enumerate((-0.85, 0.85, 0.0)):
    for i in range(550, 700):
        d = near[i, k]
        if d < 2.75 and d == near[max(0, i - 3):i + 4, k].min() and d < near[max(0, i - 9):i + 10, k].max() - 0.35:
            t, much = CLOCK[i], np.clip(speed[i] / 8, 0.4, 1.2) * np.clip(1.5 / max(d, 0.8), 0.4, 1.4)
            y = air(at([(t - 0.35, 420), (t, 1300), (t + 0.3, 380)]), 0.75, seed) * bump(t, 0.28, 0.32) * much
            y += air(at([(t - 0.3, 140), (t, 230), (t + 0.3, 90)]), 0.6, seed + 1) * bump(t, 0.24, 0.36) * much * 0.9
            rush += pan(y, np.clip(place + 0.3 * np.sign(place) * at([(t - 0.3, -1), (t + 0.3, 1)]), -1, 1))
            print(f"  rush at {t:.2f} s, {d:.1f} m, side {place}")
            seed += 2
save("rush", rush)

# --- the break: cracks run on the beat, breath is drawn in, then a pane as large as the sky goes to pieces
def pings(t, count, spread, lo, hi, ring, much, r):
    """Small pieces of glass: each rings on its own few notes."""
    out = np.zeros((N, 2))
    for _ in range(count):
        a, f = t + r.exponential(spread), np.exp(r.uniform(np.log(lo), np.log(hi)))
        i, tau = int(a * SR), ring * r.uniform(0.4, 1.4)
        x = np.arange(min(int(tau * 7 * SR), N - i)) / SR
        if len(x) < 10:
            continue
        y = sum(g * np.sin(2 * np.pi * f * k * x + r.uniform(0, 6)) * np.exp(-x / tau * (1 + 0.6 * j)) for j, (k, g) in enumerate(((1, 1), (2.32, 0.6), (4.25, 0.35))) if f * k < 17000)
        p = r.uniform(0.1, 1)
        out[i:i + len(x)] += (y * np.clip(x * 4000, 0, 1) * r.uniform(0.2, 1) * much)[:, None] * np.array([p, 1.1 - p])
    return out


r = np.random.default_rng(77)
glass = np.zeros((N, 2))
for t, much in ((12.0, 0.45), (12.75, 0.6), (13.125, 0.75), (13.3, 0.9)):
    for _ in range(int(26 * much)):  # ice giving way: a run of dry ticks
        a = t + r.exponential(0.07)
        glass += pan(band(RNG.normal(0, 1, N) * fall(a, r.uniform(0.0015, 0.006)), r.uniform(700, 2500), 9000) * much * r.uniform(0.3, 1.0), r.uniform(-0.8, 0.8))
    glass += pings(t, 14, 0.08, 1800, 7500, 0.05, 0.07 * much, r)
    glass += pan(np.sin(2 * np.pi * (70 * (T - t))) * fall(t, 0.09) * much * 0.5, 0 * T)
glass += wide(lambda k: air(at([(13.4, 5200), (14.6, 1500)]), 1.3, 90 + k) * fall(BREAK, 0.16) * 1.5)
glass += pings(BREAK, 110, 0.10, 900, 6500, 0.06, 0.10, r) + pings(BREAK + 0.1, 130, 0.45, 2200, 9500, 0.10, 0.045, r)
save("glass", glass)
suck = np.clip((T - 12.3) / 1.18, 0, 1) ** 3.2 * (T < 13.47)
save("breath", wide(lambda k: air(300 * 2 ** (4 * np.clip((T - 12.3) / 1.2, 0, 1)), 0.6, 95 + k)) * suck[:, None])

# --- hits under the great downbeats
hits = np.zeros(N)
for t, much, seconds in [(BREAK, 1.0, 0.9), (18.0, 0.35, 0.4), (25.5, 0.4, 0.4), (29.25, 1.0, 0.33)]:
    x = np.maximum(T - t, 0)
    hits += np.sin(2 * np.pi * (36.7 * x + 62 * 0.07 * (1 - np.exp(-x / 0.07)))) * fall(t, seconds) * much
    hits += low(RNG.normal(0, 1, N) * fall(t, 0.05), 2600) * much * 0.4
save("hits", np.stack([np.tanh(hits * 1.3)] * 2, 1) * 0.8)

# --- the rift: a glassy hum under the whole film, faint, near the cracks strong. It swallows the end.
glow = at([(0, 0.05), (7.3, 0.07), (8.2, 0.3), (9.5, 0.14), (11.9, 0.16), (12.05, 0.45), (13.45, 1.0), (13.6, 0.7), (15, 0.22), (16, 0.06), (27, 0.06), (28.2, 0.3), (29.2, 0.85), (29.48, 1.35), (29.72, 0.6), (29.9, 0)])
bend = 1 + at([(29.0, 0), (29.5, 0.5), (30, 0.5)]) ** 1.5
hum = []
for c in (0, 1):
    y = sum(a * tone(bend * f * (1 + 0.0016 * (c - 0.5)) + 1.5 * np.sin(2 * np.pi * (0.7 + 0.23 * i) * T + c)) * (0.65 + 0.35 * np.sin(2 * np.pi * (2.3 + 1.1 * i) * T + 2 * c + i))
            for i, (f, a) in enumerate([(146.8, 0.55), (293.7, 0.5), (440.0, 0.35), (880.0, 0.24), (1174.7, 0.18), (1760.0, 0.12), (2349.3, 0.06)]))
    hum.append(y * 0.16)
rift = np.stack(hum, 1) * glow[:, None]
suck = np.clip((T - 29.05) / 0.43, 0, 1) ** 2 * (T < 29.49) + (T >= 29.49) * np.clip(1 - (T - 29.49) / 0.2, 0, 1)
rift += wide(lambda k: air(500 * 2 ** (3 * np.clip((T - 29.05) / 0.45, 0, 1)), 0.9, 300 + k)) * suck[:, None] * 0.9
save("rift", rift)

# --- places. Each one is heard before it is seen and after it is gone, so one melts into the next.
def splash(k):
    r = np.random.default_rng(400 + k)
    y = air(3600, 1.0, 410 + k) * (0.75 + 0.5 * gaussian_filter1d(r.normal(0, 1, N), 700) * 26) * 0.5
    for t in r.uniform(6.8, 13.4, 420):  # bubbles: short tones that slide up
        i, x, f = int(t * SR), np.arange(int(0.05 * SR)) / SR, r.uniform(500, 2300)
        y[i:i + len(x)] += np.sin(2 * np.pi * (f * x + f * 4 * x * x)) * np.exp(-x / 0.011) * r.uniform(0.05, 0.22)
    return y
water = wide(splash) * at([(6.9, 0), (7.8, 0.9), (11.9, 1), (12.6, 0.35), (13.45, 0.15), (13.55, 0)])[:, None]
save("fountain", water * (1 - frozen)[:, None] + low(water.T, 700).T * frozen[:, None])  # as if under glass while time stands still
birds = np.zeros((N, 2))
for t, f, place in [(0.7, 3900, 0.5), (0.95, 4300, 0.55), (1.8, 3500, -0.6), (2.0, 4100, -0.5), (2.2, 4500, -0.45), (4.6, 3800, 0.7), (6.2, 4250, -0.65), (6.4, 3900, -0.6), (8.3, 4600, 0.6), (8.5, 4400, 0.65), (9.9, 4200, -0.6), (10.05, 4000, -0.6), (11.2, 4500, 0.4)]:
    x = T - t
    birds += pan(np.sin(2 * np.pi * (f * x + 90 * np.sin(2 * np.pi * 24 * x) / 24 * 4)) * ((x > 0) & (x < 0.13)) * np.sin(np.pi * np.clip(x / 0.13, 0, 1)) ** 2 * 0.13, place)
save("birds", birds)
save("harbour", wide(lambda k: air(420, 0.8, 500 + k)) * (at([(0, 0.2), (1.2, 0.8), (2.6, 0.8), (4.2, 0.35), (12, 0.35), (13.4, 0.1), (13.8, 0)]) * (0.8 + 0.3 * np.sin(2 * np.pi * 0.6 * T)))[:, None])
tram = np.zeros((N, 2))
for t in (3.35, 3.6):
    for q, a, s in [(1, 1, 0.5), (2.76, 0.6, 0.28), (5.4, 0.35, 0.14), (8.9, 0.2, 0.07)]:
        tram += pan(tone(1174.7 * q) * fall(t, s) * a * 0.17, 0.05)
come = at([(2.3, 0), (3.2, 0.3), (4.5, 0.65), (5.0, 1), (5.4, 0.6), (6.4, 0)])
iron = band(RNG.normal(0, 1, N), 60, 420) * (0.7 + 0.3 * np.sin(2 * np.pi * 8 * T)) * 0.5 + tone(73.4) * 0.15  # its wheels turn over in time with the music
tram += pan((iron + air(2900, 0.12, 610) * 0.10 * (0.5 + 0.5 * np.sin(2 * np.pi * 3.1 * T))) * come, at([(2.6, -0.4), (4.4, 0.0), (5.2, -0.3), (6.0, -0.9)]))
save("tram", tram)
crowd = wide(lambda k: air(170, 1.1, 700 + k)) * at([(13.5, 0), (14.2, 0.7), (28.8, 0.7), (29.5, 0)])[:, None] * 0.8
come = at([(16.9, 0), (18.0, 0.5), (19.3, 1), (20.3, 0.55), (21.6, 0)])
rail = np.abs(np.sin(np.pi * T / 0.375)) ** 30 + np.abs(np.sin(np.pi * (T - 0.1) / 0.375)) ** 30  # its joints fall on the beat
crowd += pan((air(330, 1.0, 710) * (0.8 + 0.9 * rail) + tone(at([(17, 415), (21, 466)])) * 0.02) * come * 0.9, at([(17, 0.8), (21, -0.6)]))
for t in (18.75, 27.0):
    for i, f in enumerate((880.0, 740.0, 587.33)):  # the chime of the station, in the key of the music
        crowd += pan((tone(f) + 0.3 * tone(2 * f)) * fall(t + i * 0.25, 0.3) * 0.10, 0.3)
save("station", crowd)
come = at([(14.9, 0), (15.8, 0.35), (17.0, 0.7), (17.8, 1.0), (18.3, 0.5), (19.2, 0)])
phase = np.cumsum(at([(15, 24), (16.8, 30), (18, 36), (19.2, 38)])) / SR
motor = np.exp(-((phase % 1) / 0.16)) * (1 + 0.25 * np.sin(np.pi * phase))
motor = np.tanh(low(motor - 0.16, 900) * 2.2 + band(RNG.normal(0, 1, N), 200, 1500) * motor * 0.35)
jeep = pan(motor * come * 0.42, at([(15, 0.7), (16.5, -0.1), (18, -0.4), (19, -0.9)]))
for t, d in ((16.5, 0.1), (16.75, 0.24)):
    gate = np.clip((T - t) * 90, 0, 1) * np.clip((t + d - T) * 70, 0, 1)
    jeep += pan(sum(np.tanh(3 * tone(f)) * a for f, a in ((370.0, 0.5), (493.9, 0.45))) * gate * 0.12, -0.1)
save("jeepney", low(jeep.T, 5200).T)
fry = np.random.default_rng(5).random(N) ** 420  # fish balls in hot oil
save("frying", np.stack([band(np.roll(fry, k * 777) * RNG.normal(0, 1, N), 1800, 9000) * 3 + air(5200, 0.6, 900 + k) * 0.35 for k in (0, 1)], 1) * (at([(19.6, 0), (20.6, 0.5), (21.9, 1), (22.5, 0.7), (23.5, 0)]))[:, None])

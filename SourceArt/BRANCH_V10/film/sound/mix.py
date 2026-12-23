"""Mixes the score and the effects of the Branch film. Run: python3 mix.py <work folder>. Writes mix.wav, 48 kHz, exactly 30 seconds, and measures it."""
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyloudnorm
from pedalboard import HighpassFilter, HighShelfFilter, LowShelfFilter, PeakFilter, Pedalboard
from scipy.ndimage import gaussian_filter1d, minimum_filter1d
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt, sosfiltfilt

warnings.filterwarnings("ignore")
WORK, SR = Path(sys.argv[1]), 48000
N = SR * 30
T = np.arange(N) / SR
METER = pyloudnorm.Meter(SR)
# loudness of each group while it plays (LUFS), how much of it goes to the hall, where it sits (-1 left, 1 right)
MUSIC = dict(guitar=(-22, .22, -.25), rondalla=(-25, .28, .3), harp=(-25, .4, -.35), celesta=(-26, .45, .3), bell=(-30, .5, .2), church=(-26, .5, -.1), violin=(-22, .38, -.3), cello=(-24, .3, .3),
             slow=(-22, .45, 0), fast=(-21.5, .32, -.1), spicc=(-23, .3, .2), trem=(-26, .4, 0), bass=(-24, .15, .15), horns=(-21, .5, -.25), bones=(-24, .35, .25), brass=(-21.5, .38, .1), tuba=(-26, .3, .2), choir=(-23, .6, 0),
             timpani=(-23, .4, -.1), taiko=(-20.5, .32, 0), drum=(-24, .3, 0), wood=(-31, .35, .2), tom=(-28, .3, -.3))
SFX = dict(wind=(-31, .03), rush=(-24, .08), moves=(-23, .12), hits=(-20, .1), risers=(-26, .2), rift=(-25, .35), fountain=(-31, .05), birds=(-34, .3), harbour=(-37, 0), tram=(-28, .2), station=(-27, .22), jeepney=(-25, .1), clock=(-23, .25))


def load(kind, name):
    y = wavfile.read(WORK / kind / f"{name}.wav")[1].astype(np.float32)[:N]
    y = np.pad(y, ((0, N - len(y)), (0, 0)))
    target = (MUSIC if kind == "music" else SFX)[name][0]
    return y * 10 ** ((target - METER.integrated_loudness(y)) / 20)


def hall(seconds, early, seed):
    """A room made of noise that dies away, the highs first."""
    r, n = np.random.default_rng(seed), int(SR * seconds * 1.3)
    x, t, out = r.normal(0, 1, (n, 2)), np.arange(n) / SR, 0
    for lo, hi, k in ((90, 350, 1.1), (350, 1400, 1.0), (1400, 5000, .72), (5000, 11000, .4)):
        out = out + sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x, axis=0) * (10 ** (-3 * t / (seconds * k)))[:, None]
    out *= np.clip(t / early, 0, 1)[:, None] ** .5
    for d, g in ((.013, .5), (.021, .42), (.034, .36), (.047, .28)):
        out[int(d * SR), r.integers(0, 2)] += g * 9
    return out / np.sqrt((out ** 2).sum(0)).mean()


def room(y, ir):
    return np.stack([fftconvolve(y[:, c], ir[:, c])[:N] for c in (0, 1)], 1)


def follow(y, seconds):
    """How loud it is right now, smoothed."""
    return np.sqrt(np.maximum(sosfiltfilt(butter(1, 1 / seconds, "low", fs=SR, output="sos"), (y ** 2).mean(1)), 0))


def at(points):
    a = np.array(points, float)
    return np.interp(T, a[:, 0], a[:, 1])[:, None]


def peak(y):
    return 20 * np.log10(np.abs(resample_poly(y, 4, 1, axis=0)).max())


def limit(y, ceiling):
    """Turns down only the peaks, a moment before they come."""
    need = np.minimum(1, ceiling / np.maximum(np.abs(resample_poly(y, 4, 1, axis=0)).reshape(N, -1).max(1), 1e-9))
    return y * gaussian_filter1d(minimum_filter1d(need, 720), 120)[:, None]


def main():
    with ThreadPoolExecutor(4) as pool:
        music = dict(zip(MUSIC, pool.map(lambda k: load("music", k), MUSIC)))
        sfx = dict(zip(SFX, pool.map(lambda k: load("sfx", k), SFX)))
    dry, send = np.zeros((N, 2)), np.zeros((N, 2))
    for k, y in music.items():
        side = MUSIC[k][2]
        y = y * [1 - max(side, 0) * .6, 1 + min(side, 0) * .6]
        dry += y
        send += y * MUSIC[k][1]
    score = dry + room(send, hall(2.3, .03, 1)) * 1.0
    score = Pedalboard([HighpassFilter(28), PeakFilter(320, -2.0, .8), PeakFilter(2800, 1.5, .7), HighShelfFilter(5500, 5), LowShelfFilter(110, -2)])(score.astype(np.float32).T, SR).T
    # the story in loudness: quiet waking, a breath before the light, then all of it
    score *= at([(0, .42), (2.4, .5), (2.54, .62), (4.2, .62), (5.6, .68), (5.68, .92), (7.8, 1), (7.95, .5), (9.05, .8), (9.13, .1), (9.235, .1), (9.25, 1.3), (10.3, 1.05), (13.7, 1.1), (13.76, .62), (17.05, .9), (17.55, .85), (17.63, .08), (17.735, .08),
                 (17.75, 1.05), (18.2, .72), (20.6, .8), (23.4, .95), (26.1, 1.1), (26.24, .45), (26.33, .45), (26.345, 1.35), (28.9, 1.35), (29.1, 1.1), (29.13, .3), (29.2, .3), (29.21, 1.6)])
    dry, send = np.zeros((N, 2)), np.zeros((N, 2))
    for k, y in sfx.items():
        dry += y
        send += y * SFX[k][1]
    world = dry + room(send, hall(1.3, .012, 2))
    world = Pedalboard([HighpassFilter(26), HighShelfFilter(4000, 4), LowShelfFilter(110, -2)])(world.astype(np.float32).T, SR).T
    duck = 1 / (1 + 2.2 * follow(world, .12))[:, None]  # the music steps back a little for what is happening in the picture
    world *= at([(0, 1), (20.8, 1), (21.6, 1.7), (28.9, 1.8), (29.2, 1.25)])
    both = score * duck + world
    both *= at([(0, 1.9), (7.85, 1.75), (9.2, 1.1), (9.25, 1), (13.7, 1), (13.76, 1.45), (17.0, 1.2), (17.74, 1), (18.3, 1.2), (22, 1.1), (26.3, 1)])  # the quiet parts must still be heard from a phone
    # a phone speaker plays nothing under 200 Hz or so: overtones of the deep hits keep them there
    deep = sosfilt(butter(2, [45, 130], "band", fs=SR, output="sos"), both, axis=0)
    both += sosfilt(butter(2, [160, 900], "band", fs=SR, output="sos"), np.tanh(deep * 5) , axis=0) * .10
    both *= at([(0, 0), (.05, 1), (29.62, 1), (29.97, 0), (30, 0)]) ** 1.3
    for _ in range(4):  # -14 LUFS is what phones and video sites play without turning it down
        both = both * 10 ** ((-14 - METER.integrated_loudness(both)) / 20)
        both = limit(both, 10 ** (-1.5 / 20))
    over = peak(both) + 1.0
    if over > 0:
        both = both * 10 ** (-over / 20)
    wavfile.write(WORK / "mix.wav", SR, (np.clip(both, -1, 1) * 32767).round().astype(np.int16))
    wavfile.write(WORK / "score.wav", SR, score.astype(np.float32))
    wavfile.write(WORK / "world.wav", SR, world.astype(np.float32))
    print(f"MIX {len(both) / SR:.3f} s, {METER.integrated_loudness(both):.1f} LUFS, true peak {peak(both):.1f} dB, left/right {20 * np.log10(both[:, 0].std() / both[:, 1].std()):+.1f} dB, mono keeps {20 * np.log10(both.mean(1).std() / np.sqrt((both ** 2).mean())):+.1f} dB")
    rms = lambda y, a, b: 20 * np.log10(np.sqrt((y[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9)
    for name, a, b in [("wake", 0, 2.54), ("tram", 2.54, 4.25), ("lamp", 4.25, 5.67), ("roofs", 5.67, 7.88), ("passage", 7.88, 9.25), ("2026", 9.25, 10.46), ("station", 10.46, 12.25), ("jeepney", 12.25, 13.75), ("flips", 13.75, 17.75), ("flight 1", 17.75, 22), ("flight 2", 22, 26.34), ("flight 3", 26.34, 29.21), ("end", 29.21, 29.8)]:
        part = both[int(a * SR):int(b * SR)].mean(1)
        f, p = np.fft.rfftfreq(len(part), 1 / SR), np.abs(np.fft.rfft(part)) ** 2
        share = [round(100 * p[(f >= lo) & (f < hi)].sum() / p.sum()) for lo, hi in ((0, 120), (120, 500), (500, 2000), (2000, 6000), (6000, 20000))]
        print(f"  {name:9} {rms(both, a, b):6.1f} dB | music over effects {rms(score * duck, a, b) - rms(world, a, b):+5.1f} dB | low..high % {share}")
    m = 20 * np.log10(np.sqrt((both[:N // 480 * 480] ** 2).mean(1).reshape(-1, 480).mean(1)) + 1e-6)
    print("  each hit, dB over the 0.15 s before it:", {t: round(m[int(t * 100):int(t * 100) + 15].max() - m[int(t * 100) - 15:int(t * 100) - 1].mean(), 1) for t in (2.542, 4.25, 5.667, 9.25, 10.458, 12.25, 13.75, 17.75, 26.345, 29.21)})
    print("  music alone", round(METER.integrated_loudness(score), 1), " effects alone", round(METER.integrated_loudness(world), 1))


if __name__ == "__main__":
    main()

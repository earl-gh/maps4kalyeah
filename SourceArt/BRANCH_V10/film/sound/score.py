"""The score of the Branch film, written to its cuts. 1896 is a kundiman in D minor, three beats to a bar. 2026 is D major.

Run: python3 score.py <work folder>. Needs fluidsynth and MuseScore_General (free licence, MIT). Writes one wav for each group of players.
Times are seconds of the finished film.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import mido
import numpy as np

OUT = Path(sys.argv[1]) / "music"
OUT.mkdir(parents=True, exist_ok=True)
BANK = "/usr/share/sounds/sf3/MuseScore_General_Full.sf3"
RNG = np.random.default_rng(1896)
BURST, FLIGHT, BEAT = 9.25, 17.75, 0.4775  # the whip into 2026; the drone starts; one beat of the flight
BAR = 3 * BEAT
END = FLIGHT + 8 * BAR  # 29.21: the last chord, as the drone drops into the crack
NOTE = {n: i for i, n in enumerate("C Db D Eb E F Gb G Ab A Bb B".split())} | {"F#": 6, "C#": 1}


def m(name):
    return NOTE[name[:-1]] + 12 * (int(name[-1]) + 1)


class Part:
    """One group of players: notes as (start, length, pitch, loudness 1-127). Early: seconds their sound needs to speak."""
    def __init__(self, program, bank=0, early=0.0, loose=0.007):
        self.program, self.bank, self.early, self.loose, self.notes = program, bank, early, loose, []

    def play(self, t, length, pitches, loud):
        for p in ([pitches] if isinstance(pitches, (str, int)) else pitches):
            self.notes.append((max(0, t - self.early + RNG.normal(0, self.loose)), length, m(p) if isinstance(p, str) else p, int(np.clip(loud + RNG.normal(0, 3), 1, 127))))

    def write(self, name):
        track, events = mido.MidiTrack(), []
        track += [mido.MetaMessage("set_tempo", tempo=500000), mido.Message("control_change", control=0, value=self.bank), mido.Message("control_change", control=32, value=0), mido.Message("program_change", program=self.program)]
        for t, d, p, v in self.notes:
            events += [(t, 1, p, v), (t + d, 0, p, 0)]
        now = 0
        for t, on, p, v in sorted(events):
            tick = round(t * 1920)  # 960 ticks a beat, two beats a second
            track.append(mido.Message("note_on" if on else "note_off", note=p, velocity=v, time=tick - now))
            now = tick
        track.append(mido.MetaMessage("end_of_track", time=max(0, round(32 * 1920) - now)))
        f = mido.MidiFile(ticks_per_beat=960)
        f.tracks.append(track)
        f.save(OUT / f"{name}.mid")
        subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.6", "-r", "48000", "-O", "float", "-T", "wav", "-F", str(OUT / f"{name}.wav"), "-o", "synth.midi-bank-select=gs", BANK, str(OUT / f"{name}.mid")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


P = dict(guitar=Part(24), rondalla=Part(25), harp=Part(46), celesta=Part(8), bell=Part(14, 0, 0, 0), church=Part(14, 8, 0, 0),
         violin=Part(40, 0, 0.05), cello=Part(42, 0, 0.05), slow=Part(49, 0, 0.12), fast=Part(48, 0, 0.03), spicc=Part(45, 0, 0.01), trem=Part(44, 0, 0.05),
         bass=Part(43, 0, 0.04), horns=Part(60, 0, 0.05), bones=Part(57, 0, 0.03), brass=Part(61, 0, 0.03), tuba=Part(58, 0, 0.04), choir=Part(52, 0, 0.12),
         timpani=Part(47, 0, 0, 0.003), taiko=Part(116, 0, 0, 0.003), drum=Part(116, 8, 0, 0.003), wood=Part(115, 0, 0, 0.002), tom=Part(117, 0, 0, 0.003))
G = P.__getitem__


def arp(who, t, end, pitches, loud, step=None, count=None, ring=1.2):
    """Broken chord from t up to the next cut, evenly spread, the first note leaning."""
    n = count or round((end - t) / step)
    for i in range(n):
        G(who).play(t + (end - t) * i / n, ring, pitches[i % len(pitches)], loud + (9 if i % 3 == 0 else 0))


def tremolo(t, end, pitch, loud, rate=13.5):
    """The rondalla's sound: a plucked note repeated so fast that it sings."""
    n = max(2, round((end - t) * rate))
    for i in range(n):
        u = i / n
        G("rondalla").play(t + (end - t) * u, 0.14, pitch, loud * (0.72 + 0.28 * np.sin(np.pi * min(1, u * 1.15))) + (6 if i % 2 == 0 else 0))


# ---- 1896, wakes up (0 - 2.54): a bell, a low D, the first notes of the tune
G("church").play(0.35, 5, "D4", 70)
G("bell").play(0.35, 5, "D5", 34)
G("bass").play(0.2, 2.5, ["D2"], 62)
G("cello").play(0.5, 2.1, "D2", 58)
G("slow").play(0.5, 2.2, ["A3", "D4", "F4"], 46)
for i, p in enumerate(["D5", "A5", "D6", "F6"]):
    G("celesta").play(0.42 + i * 0.16, 1.5, p, 44 - i * 3)
arp("guitar", 1.02, 2.54, ["D3", "A3", "D4", "F4", "A4", "D4"], 66, count=6)
G("violin").play(1.5, 0.52, "A4", 62)
G("violin").play(2.02, 0.55, "D5", 70)

# ---- the streets (2.54 - 7.88): guitar, rondalla and strings, a chord at every cut
for t, end, chord, low, loud in [(2.542, 4.25, ["D3", "A3", "D4", "F4", "A4", "F4", "D4"], "D2", 74), (4.25, 5.667, ["G2", "D3", "Bb3", "D4", "G4", "D4"], "G2", 74),
                                 (5.667, 6.77, ["Bb2", "F3", "Bb3", "D4", "F4"], "Bb1", 82), (6.77, 7.875, ["F2", "C3", "A3", "C4", "F4"], "F2", 84)]:
    arp("guitar", t, end, chord, loud, count=len(chord))
    G("bass").play(t, end - t, low, loud)
    G("cello").play(t, end - t, m(low) + 12, loud - 6)
for t, end, chord, loud in [(2.542, 4.3, ["A3", "D4", "F4"], 56), (4.25, 5.72, ["Bb3", "D4", "G4"], 62), (5.667, 6.82, ["Bb3", "D4", "F4", "Bb4"], 80), (6.77, 7.95, ["A3", "C4", "F4", "A4"], 88)]:
    G("slow").play(t, end - t, chord, loud)
tune = [(2.542, 3.36, "F5", 72), (3.36, 3.82, "E5", 64), (3.82, 4.25, "D5", 64), (4.25, 5.17, "G5", 76), (5.17, 5.667, "F5", 66), (5.667, 6.42, "D5", 80), (6.42, 6.77, "F5", 78), (6.77, 7.8, "A5", 90)]
for t, end, p, loud in tune:
    G("violin").play(t, end - t + 0.04, p, loud)
    tremolo(t, end, p, loud - 14)
G("horns").play(5.667, 1.12, ["Bb3", "D4", "F4"], 70)  # the roofs and the ships open up
G("horns").play(6.77, 1.1, ["A3", "C4", "F4"], 80)
G("choir").play(5.667, 2.2, ["F4", "Bb4", "D5"], 58)
arp("harp", 5.55, 6.1, ["Bb3", "D4", "F4", "Bb4", "D5", "F5", "Bb5"], 66, count=7)
G("timpani").play(5.667, 2, "Bb2", 58)

# ---- the passage (7.88 - 9.25): the dominant holds its breath and runs into the light
G("slow").play(7.875, 1.42, ["A3", "D4", "E4"], 58)
G("trem").play(7.95, 1.3, ["A4", "C#5", "E5"], 78)
G("trem").play(8.55, 0.7, ["A5", "C#6"], 88)
G("bass").play(7.875, 1.35, "A1", 74)
G("violin").play(7.875, 0.7, "G5", 60)
G("church").play(7.9, 4, "A3", 44)
for i in range(11):  # rolls faster and louder
    G("timpani").play(9.25 - 1.15 * (1 - i / 11) ** 1.5, 0.3, "A2", 40 + 6.5 * i)
arp("fast", 8.75, 9.25, ["A4", "B4", "C#5", "D5", "E5", "F#5", "G5", "A5"], 92, count=8, ring=0.09)

# ---- 2026 (9.25 - 13.75): the same tune, major, with the whole orchestra
GRID = np.r_[np.linspace(BURST, 10.458, 6)[:-1], np.linspace(10.458, 12.25, 8)[:-1], np.linspace(12.25, 13.75, 7)[:-1]]  # eighths, bent a little so that every cut falls on one
def at_chord(t):
    return (["D3", "F#3", "A3", "D4"] if t < 10.45 else ["G2", "D3", "G3", "B3"] if t < 11.35 else ["B2", "F#3", "B3", "D4"] if t < 12.24 else ["A2", "E3", "A3", "C#4"])
for i, t in enumerate(GRID):
    c = [m(x) for x in at_chord(t)]
    accent = min(abs(t - x) for x in (BURST, 10.458, 12.25)) < 0.02
    G("fast").play(t, 0.17, [c[0] + 24, c[2] + 12], 100 if accent else 80 + 8 * (i % 2 == 0))
    G("spicc").play(t, 0.2, [c[(i % 3) + 1] + 12], 92)
    G("taiko").play(t, 0.6, "D2" if i % 2 == 0 else "G2", 118 if accent else 62 + 14 * (i % 3 == 0))
for t, d, chord, low in [(BURST, 1.2, ["D3", "A3", "D4", "F#4"], "D1"), (10.458, 0.9, ["G3", "B3", "D4", "G4"], "G1"), (11.354, 0.9, ["F#3", "B3", "D4", "F#4"], "B1"), (12.25, 1.5, ["E3", "A3", "C#4", "E4"], "A1")]:
    G("brass").play(t, d * 0.95, chord, 102)
    G("bones").play(t, d * 0.9, [m(chord[0]) - 12, m(chord[1]) - 12], 104)
    G("tuba").play(t, d, m(low) + 12, 100)
    G("bass").play(t, d, [m(low) + 12], 104)
    G("slow").play(t, d + 0.1, [m(x) + 12 for x in chord], 92)
    G("choir").play(t, d + 0.1, [m(x) + 12 for x in chord[1:]], 84)
    G("timpani").play(t, 1, m(low) + 12 if m(low) + 12 >= 38 else m(low) + 24, 108)
    G("drum").play(t, 1.5, "C2", 118)
for t, d, p in [(BURST, 0.72, "A5"), (9.97, 0.49, "F#5"), (10.458, 0.77, "B5"), (11.226, 0.128, "A5"), (11.354, 0.64, "D6"), (12.0, 0.25, "B5"), (12.25, 0.75, "C#6"), (13.0, 0.5, "B5"), (13.5, 0.25, "A5")]:
    G("horns").play(t, d, m(p) - 12, 104)
    G("fast").play(t, d + 0.03, [p, m(p) - 12], 104)
    G("violin").play(t, d + 0.03, p, 100)

# ---- the years flip (13.75 - 17.75): every cut a stroke of the clock, minor guitar against major light
cuts = [13.75, 14.583, 15.25, 15.75, 16.125, 16.417, 16.667, 16.875, 17.083]
for k, t in enumerate(cuts):
    d = (cuts + [17.75])[k + 1] - t
    if k % 2 == 0:  # the fountain, 1896
        G("guitar").play(t, 1.2, ["D3", "A3", "D4", "F4"], 92)
        G("slow").play(t, d, ["D4", "F4", "A4"], 66 + 3 * k)
        G("church").play(t, 2.5, "D4", 62 + 4 * k)
        if d > 0.4:
            tremolo(t, t + d, ["A4", "F5", "D5"][min(k // 2, 2)] if k < 8 else "E5", 66)
    else:  # the ticket booth, 2026
        G("brass").play(t, d * 0.8, ["D4", "F#4", "A4"], 78 + 3 * k)
        G("celesta").play(t, 0.8, ["F#5", "A5", "D6"], 84)
        G("fast").play(t, d, ["F#4", "A4", "D5"], 80 + 3 * k)
    G("taiko").play(t, 1, "D2", 84 + 4 * k)
    G("drum").play(t, 1, "C2", 76 + 5 * k)
    G("wood").play(t, 0.2, "C5" if k % 2 else "G4", 86)
G("bass").play(13.75, 3.35, "D1", 70)
G("trem").play(15.75, 1.36, ["D5", "E5"], 70)
G("trem").play(17.083, 0.62, ["A4", "C#5", "G5"], 84)
G("bass").play(17.083, 0.6, "A1", 90)
for i in range(8):
    G("timpani").play(17.75 - 0.62 * (1 - i / 8) ** 1.3, 0.3, "A2", 46 + 8 * i)

# ---- the flight (17.75 - 29.21): eight bars of three. The bridge between the years is the bar where the key turns.
bars = [("D2", ["D3", "F3", "A3"], [("D5", 0, 2), ("F5", 2, 1)]), ("Bb1", ["D3", "F3", "Bb3"], [("F5", 0, 2), ("D5", 2, 1)]),
        ("F2", ["C3", "F3", "A3"], [("A5", 0, 2), ("G5", 2, 0.5), ("F5", 2.5, 0.5)]), ("C2", ["C3", "E3", "G3"], [("G5", 0, 2), ("E5", 2, 1)]),
        ("G1", ["D3", "G3", "Bb3"], [("Bb5", 0, 1.5), ("A5", 1.5, 0.5), ("G5", 2, 1)]), ("A1", ["C#3", "E3", "A3"], [("A5", 0, 1), ("C#6", 1, 1), ("E6", 2, 1)]),
        ("D2", ["D3", "F#3", "A3"], [("F#6", 0, 1.5), ("E6", 1.5, 0.5), ("D6", 2, 1)]), ("Bb1", ["D3", "F3", "Bb3"], [("D6", 0, 1.5), ("E6", 1.5, 1.5)])]
for b, (low, chord, line) in enumerate(bars):
    t, grow = FLIGHT + b * BAR, b * 3.2
    chords = [(t, chord, low)] if b < 7 else [(t, chord, low), (t + BAR / 2, ["E3", "G3", "C4"], "C2")]
    for i in range(12):  # running sixteenths in the violas and cellos
        s = t + i * BEAT / 4
        c = [m(x) for x in chords[min(len(chords) - 1, i // 6)][1]]
        G("fast").play(s, 0.1, c[[0, 1, 2, 1][i % 4]] + 12, 78 + grow + 16 * (i % 4 == 0))
        if i % 2 == 0:
            G("spicc").play(s, 0.18, [c[[0, 2, 1][i // 2 % 3]] + 12, c[0]], 88 + grow)
    for i, (hit, loud) in enumerate([(0, 118), (0.75, 70), (1.5, 100), (2, 82), (2.5, 88), (2.75, 74)]):  # two against three, so it pushes on
        G("taiko").play(t + hit * BEAT, 0.8, "D2" if i in (0, 2) else "A2", loud * 0.9 + grow * 0.5)
        if b >= 4:
            G("tom").play(t + (hit + 0.25) * BEAT, 0.3, "A2", 64 + grow)
    for s, c, lo in chords:
        d = BAR / len(chords)
        G("bass").play(s, d, [lo], 98 + grow / 2)
        G("cello").play(s, d, m(lo) + 12, 88 + grow / 2)
        G("bones").play(s, d * 0.9, [m(lo) + 12, m(lo) + 19], 78 + grow)
        G("tuba").play(s, d * 0.9, m(lo) + (12 if m(lo) < 36 else 0), 80 + grow)
        G("slow").play(s, d + 0.08, [m(x) + 12 for x in c], 72 + grow)
        G("timpani").play(s, 1, m(lo) + 12 if m(lo) < 38 else m(lo), 96 + grow / 2)
        G("drum").play(s, 1.5, "C2", 100 + grow / 2)
        if b >= 2:
            G("choir").play(s, d + 0.1, [m(x) + 12 for x in c], 64 + grow)
        if b >= 6:
            G("brass").play(s, d * 0.95, [m(x) + 12 for x in c], 108)
    for p, start, d in line:
        s = t + start * BEAT
        G("violin").play(s, d * BEAT + 0.03, p, 92 + grow)
        G("fast").play(s, d * BEAT + 0.03, [p, m(p) - 12], 90 + grow)
        G("horns").play(s, d * BEAT, m(p) - 12 if b < 5 else m(p) - 24, 88 + grow)
        if b < 6 and d >= 1:
            tremolo(s, s + d * BEAT, p, 76)
arp("harp", FLIGHT + 6 * BAR - 0.34, FLIGHT + 6 * BAR, ["D4", "E4", "F#4", "A4", "B4", "D5", "E5", "F#5", "A5"], 84, count=9)
G("church").play(FLIGHT, 4, "D4", 84)
G("church").play(FLIGHT + 6 * BAR, 4, "D4", 92)
G("bell").play(FLIGHT + 6 * BAR, 4, ["D5", "A5"], 88)
for i in range(9):
    G("timpani").play(END - BAR / 2 * (1 - i / 9), 0.3, "A2", 58 + 6 * i)

# ---- home: D major, as the light takes the picture
for who, chord, loud in [("brass", ["D4", "F#4", "A4", "D5"], 118), ("bones", ["D2", "A2", "D3"], 116), ("tuba", ["D2"], 112), ("horns", ["F#4", "A4", "D5"], 116), ("slow", ["D4", "F#4", "A4", "D5", "F#5"], 108),
                         ("fast", ["D5", "A5", "D6"], 112), ("violin", ["D6"], 104), ("choir", ["D4", "A4", "D5", "F#5"], 104), ("bass", ["D1", "D2"], 116), ("timpani", ["D2"], 124), ("taiko", ["D2", "A1"], 124), ("drum", ["C2"], 124), ("church", ["D4"], 100), ("bell", ["D5"], 96)]:
    G(who).play(END, 1.2, chord, loud)

if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda k: P[k].write(k), P))
    print(len(P), "groups,", sum(len(p.notes) for p in P.values()), "notes")

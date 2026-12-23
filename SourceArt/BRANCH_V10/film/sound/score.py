"""The score of the Branch film: one song without a break, in six eighths. 1896 sings it in D minor, 2026 in D major.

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
         timpani=Part(47, 0, 0, 0.003), taiko=Part(116, 0, 0, 0.003), drum=Part(116, 8, 0, 0.003), tom=Part(117, 0, 0, 0.003))
G = P.__getitem__


EIGHTH = 0.25  # six eighths to a bar of 1.5 s. Every cut of the film lies on a half bar.
CHORDS = {"Dm": "D F A", "Bb": "Bb D F", "F": "F A C", "C": "C E G", "Gm": "G Bb D", "A": "A C# E", "D": "D F# A", "Bm": "B D F#", "G": "G B D"}
# the whole piece in one line: when each chord starts. It never stops, it only turns from minor to major as 1896 breaks.
SONG = [(0, "Dm"), (1.5, "Bb"), (3, "F"), (4.5, "C"), (5.25, "Dm"), (6.75, "C"), (7.5, "Bb"), (9, "F"), (10.5, "Gm"), (12, "A"),
        (13.5, "D"), (15, "A"), (15.75, "Bm"), (17.25, "A"), (18, "G"), (19.5, "D"), (20.25, "Bm"), (21.75, "A"), (22.5, "G"), (24, "A"), (25.5, "Bm"), (27, "Bb"), (28.5, "C"), (29.25, "D")]
BREAK, HOME = 13.5, 29.25
FORCE = [(0, 0), (1.5, 6), (3, 14), (7.5, 20), (10.5, 28), (12, 8), (13.49, 26), (13.5, 40), (18, 34), (22.4, 40), (22.5, 26), (25.5, 38), (28.5, 50), (30, 54)]  # how hard everyone plays


def force(t):
    return float(np.interp(t, *zip(*FORCE)))


def near(name, lowest):
    """The notes of a chord from the lowest given pitch up, closest position, over two octaves."""
    kinds = {NOTE[n] for n in CHORDS[name].split()}
    return [p for p in range(m(lowest), m(lowest) + 26) if p % 12 in kinds]


def root(name, lowest):
    p = m(lowest)
    while p % 12 != NOTE[CHORDS[name].split()[0]]:
        p += 1
    return p


for (t, name), (end, _) in zip(SONG, SONG[1:] + [(30.6, "")]):
    f, d = force(t + 0.01), end - t
    # held strings: each chord leans over into the next, so there is never a seam
    G("slow").play(t, d + 0.22, near(name, "A3")[:4], 46 + f)
    G("cello").play(t, d + 0.12, root(name, "C2") + 12, 50 + f)
    G("bass").play(t, d + 0.08, root(name, "C2") if t < BREAK else root(name, "E1"), 56 + f)
    if 7.5 <= t < 12 or t >= BREAK:
        G("choir").play(t, d + 0.25, near(name, "D4")[:3], 34 + f)
    if t >= BREAK:
        G("horns").play(t, d + 0.05, near(name, "A3")[:3], 44 + f)
        G("bones").play(t, d * 0.95, [root(name, "G1") + 12, root(name, "G1") + 19], 40 + f)
        G("tuba").play(t, d * 0.95, root(name, "E1") + 12, 44 + f)
        G("timpani").play(t, 1, root(name, "D2"), 62 + f)
        if t in (13.5, 18, 25.5, 28.5):
            G("brass").play(t, d * 0.95, near(name, "A3")[:4], 56 + f)
    # the pulse: broken chords in eighths, on the guitar in 1896, handed to harp and strings, never missing a beat
    notes = near(name, "D3")
    for k in range(round(d / EIGHTH)):
        s = t + k * EIGHTH
        g, p = force(s), notes[[0, 2, 3, 4, 3, 2][round(s / EIGHTH) % 6]]
        lead = 10 if round(s / EIGHTH) % 3 == 0 else 0
        if s < HOME:
            old = float(np.interp(s, [0, 12, 13.5, 15], [1, 1, 0.7, 0]))  # the guitar fades out only after 2026 is there
            if old > 0.05 and s >= 0.5:
                G("guitar").play(s, 1.4, p, (54 + g * 0.7 + lead) * (0.45 + 0.55 * old))
            if s >= 3:
                G("harp").play(s, 1.2, p + 12, 34 + g * 0.6 + lead)
            if s >= 7.5:
                G("spicc").play(s, 0.2, p + 12 if s < BREAK else p, 40 + g + lead)
            if 9 <= s < 12 or s >= BREAK:
                G("fast").play(s, 0.13, [p], 44 + g + lead)
                G("fast").play(s + EIGHTH / 2, 0.1, [p], 34 + g)
        # drums grow out of the pulse
        beat = round(s / EIGHTH) % 6
        if 3 <= s < 12 and beat in (0, 3):
            G("taiko").play(s, 0.8, "D2", 30 + g + (8 if beat == 0 else 0))
        if BREAK <= s < HOME:
            G("taiko").play(s, 0.8, "D2" if beat in (0, 3) else "A2", [66, 34, 44, 60, 38, 50][beat] + g)
            if beat in (0, 3):
                G("drum").play(s, 1.4, "C2", 50 + g + (12 if beat == 0 else 0))
            if s >= 25.5:
                G("tom").play(s + EIGHTH / 2, 0.3, "A2", 44 + g)

# the tune: sung by one violin and the rondalla in 1896, by the whole orchestra in 2026. The same song.
OLD = [(0.75, .75, "A4"), (1.5, 1, "D5"), (2.5, .25, "E5"), (2.75, .25, "F5"), (3, 1, "A5"), (4, .25, "G5"), (4.25, .25, "F5"), (4.5, .75, "G5"), (5.25, 1, "F5"), (6.25, .25, "E5"), (6.5, .25, "D5"), (6.75, .75, "E5"),
       (7.5, 1, "D5"), (8.5, .5, "F5"), (9, 1, "A5"), (10, .25, "G5"), (10.25, .25, "F5"), (10.5, 1, "Bb5"), (11.5, .25, "A5"), (11.75, .25, "G5"), (12, 1.5, "A5")]
NEW = [(13.5, 1, "D6"), (14.5, .25, "C#6"), (14.75, .25, "D6"), (15, .75, "C#6"), (15.75, 1, "B5"), (16.75, .25, "A5"), (17, .25, "B5"), (17.25, .75, "C#6"), (18, 1, "D6"), (19, .25, "C#6"), (19.25, .25, "B5"), (19.5, .75, "A5"),
       (20.25, 1, "B5"), (21.25, .25, "C#6"), (21.5, .25, "D6"), (21.75, .75, "E6"), (22.5, 1, "D6"), (23.5, .5, "B5"), (24, 1, "C#6"), (25, .5, "E6"), (25.5, 1, "D6"), (26.5, .5, "F#6"), (27, 1, "F6"), (28, .5, "D6"), (28.5, .75, "E6")]
for t, d, p in OLD:
    f = force(t)
    G("violin").play(t, d + 0.06, p, 58 + f)
    if t >= 7.5:
        G("fast").play(t, d + 0.06, p, 46 + f)
    if t >= 3:
        n = round(d * 14)
        for k in range(n):  # the rondalla: a note plucked so fast that it sings
            G("rondalla").play(t + d * k / n, 0.14, p, 40 + f * 0.8 + 14 * np.sin(np.pi * (k + 1) / (n + 1)))
for t, d, p in NEW:
    f = force(t)
    G("violin").play(t, d + 0.05, p, 56 + f)
    G("fast").play(t, d + 0.05, [p, m(p) - 12], 56 + f)
    G("horns").play(t, d + 0.04, m(p) - 12 if m(p) < m("E6") else m(p) - 24, 60 + f)
    if t < 18:
        G("celesta").play(t, 1, p, 50 + f)

# the bells of the church, from the first light to the last
for t, p, v in [(0.1, "D4", 54), (7.5, "D4", 60), (12, "A3", 66), (13.5, "D4", 92), (22.5, "D4", 70), (29.25, "D4", 100)]:
    G("church").play(t, 5, p, v)
for k, p in enumerate(["D5", "A5", "D6"]):
    G("celesta").play(0.3 + k * 0.25, 1.6, p, 38)

# time slows (12 - 13.5): the pulse goes on under a held breath, the drums fall with the cracks
G("trem").play(12, 1.5, ["A4", "C#5", "E5"], 52)
G("trem").play(12.75, 0.75, ["A5", "C#6"], 66)
for t, v in ((12, 86), (12.75, 96), (13.125, 100), (13.3, 106)):
    G("taiko").play(t, 1.2, "D2", v)
    G("drum").play(t, 1.2, "C2", v)
for i in range(12):
    G("timpani").play(13.5 - 1.1 * (1 - i / 12) ** 1.4, 0.3, "A2", 34 + 6 * i)
for k, p in enumerate(["A4", "B4", "C#5", "D5", "E5", "F#5", "G5", "A5", "B5", "C#6"]):
    G("harp").play(13.0 + k * 0.05, 1, p, 60 + 4 * k)
for i in range(9):
    G("timpani").play(29.25 - 0.75 * (1 - i / 9), 0.3, "A2", 58 + 6 * i)
# home
for who, chord, loud in [("brass", ["D4", "F#4", "A4", "D5"], 112), ("violin", ["D6"], 104), ("fast", ["D5", "F#5", "A5", "D6"], 108), ("timpani", ["D2"], 122), ("taiko", ["D2", "A1"], 122), ("drum", ["C2"], 122), ("bell", ["D5"], 90)]:
    G(who).play(HOME, 1.2, chord, loud)

if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda k: P[k].write(k), P))
    print(len(P), "groups,", sum(len(p.notes) for p in P.values()), "notes")

#!/usr/bin/env python3
"""Sound track for the Cowboy DTF Christmas reel (20.4 s).

"We Wish You a Merry Christmas" (traditional English carol, public domain)
arranged as a sleigh-bell waltz in D major, 3/4 at 150 BPM (1.2 s bars), with
effects timed to the picture. Everything is synthesised here: no samples and
no recordings.

    python3 scripts/xmas/audio_xmas.py [output.wav]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sfx  # noqa: E402
from sfx import SR, band_noise, bell, blip, boom, env, pad, place, tt, whoosh  # noqa: E402

DUR = 20.4
sfx.start(DUR)
rng = np.random.default_rng(12)
Q = 0.4                      # quarter note
BAR = 3 * Q
KEY = 2                      # C -> D major
OUT = sys.argv[1] if len(sys.argv) > 1 else 'output/cowboydtf-christmas-sfx.wav'


def hz(name):
    """'C5', 'F#4' ... -> Hz, transposed into the arrangement key."""
    names = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    n = names[name[0]]
    i = 1
    if name[1] in '#b':
        n += 1 if name[1] == '#' else -1
        i = 2
    octave = int(name[i:])
    midi = 12 * (octave + 1) + n + KEY
    return 440.0 * 2 ** ((midi - 69) / 12)


def pluck(f, d=1.2, damp=0.996, bright=0.55):
    n = max(2, int(round(SR / f)))
    ratio = f / (SR / n)
    total = int(d * SR * ratio) + n
    p = rng.standard_normal(n)
    for _ in range(int(1 + (1 - bright) * 6)):
        p = 0.5 * (p + np.roll(p, 1))
    p -= p.mean()
    p /= np.max(np.abs(p)) + 1e-9
    out = np.empty(total)
    i = 0
    while i < total:
        m = min(n, total - i)
        out[i:i + m] = p[:m]
        p = damp * 0.5 * (p + np.roll(p, 1))
        i += n
    x = np.interp(np.arange(int(d * SR)) * ratio, np.arange(total), out)
    t = np.arange(len(x)) / SR
    return x * np.minimum(t / 0.002, 1) * np.clip((d - t) / 0.06, 0, 1)


def glock(f, d=1.4):
    """Glockenspiel / celesta: bright bar partials, fast attack."""
    t = tt(d)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2) + 0.45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 7)
         + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 12) + 0.08 * np.sin(2 * np.pi * f * 8.9 * t) * np.exp(-t * 20))
    return x * np.minimum(t / 0.0015, 1)


def jingle(d=0.16, bright=1.0):
    """One shake of sleigh bells: a cluster of tiny metallic hits."""
    out = np.zeros(int(d * SR))
    for _ in range(5):
        t0 = rng.uniform(0, 0.03)
        i = int(t0 * SR)
        n = len(out) - i
        t = np.arange(n) / SR
        hit = np.zeros(n)
        for f in rng.uniform(2600, 7200, 4) * bright:
            hit += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t * rng.uniform(28, 45))
        out[i:] += hit * rng.uniform(0.5, 1.0)
    return out / 5


def waltz_kick(d=0.35):
    t = tt(d)
    f = 50 + 70 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


# ------------------------------------------------------------------ the carol
# (note, beats) in C major; pickup on beat 3 of the intro bar
PHRASE = [('G4', 1),
          ('C5', 1), ('C5', .5), ('D5', .5), ('C5', .5), ('B4', .5),
          ('A4', 1), ('A4', 1), ('A4', 1),
          ('D5', 1), ('D5', .5), ('E5', .5), ('D5', .5), ('C5', .5),
          ('B4', 1), ('G4', 1), ('G4', 1),
          ('E5', 1), ('E5', .5), ('F5', .5), ('E5', .5), ('D5', .5),
          ('C5', 1), ('A4', 1), ('G4', .5), ('G4', .5),
          ('A4', 1), ('D5', 1), ('B4', 1),
          ('C5', 3)]
# one chord per bar (root, triad) — bar 7 splits Dm | G
CHORDS = [('C3', ['C4', 'E4', 'G4']), ('F2', ['F3', 'A3', 'C4']), ('D3', ['D4', 'F#4', 'A4']), ('G2', ['G3', 'B3', 'D4']),
          ('C3', ['C4', 'E4', 'G4']), ('F2', ['F3', 'A3', 'C4']), ('D3', ['D4', 'F4', 'A4']), ('C3', ['C4', 'E4', 'G4'])]

BAR1 = BAR                                       # melody bar 1 starts at 1.2 s


def melody(start, octave_up=False, gain=0.2):
    t = start - Q                                # pickup
    for note, beats in PHRASE:
        f = hz(note) * (2 if octave_up else 1)
        place(glock(f, 1.2 + beats * Q), t, gain)
        place(pluck(f, 0.5 + beats * Q, bright=0.7), t, gain * 0.35, pan=0.15)
        t += beats * Q


def accompaniment(start, bars=8, gain=1.0, drums=True):
    for b in range(bars):
        t0 = start + b * BAR
        root, triad = CHORDS[b % 8]
        place(pluck(hz(root), 1.1, damp=0.998, bright=0.3), t0, 0.32 * gain)
        chord = triad if not (b % 8 == 6) else ['D4', 'F4', 'A4']
        for beat in (1, 2):
            if b % 8 == 6 and beat == 2:
                chord = ['G3', 'B3', 'D4']
                place(pluck(hz('G2'), 0.8, damp=0.998, bright=0.3), t0 + beat * Q, 0.22 * gain)
            for k, n in enumerate(chord):
                place(pluck(hz(n), 0.6, bright=0.6), t0 + beat * Q + k * 0.006, 0.07 * gain, pan=-0.25)
        if drums:
            place(waltz_kick(), t0, 0.22 * gain)
        for e in range(6):                       # sleigh bells on eighth notes
            place(jingle(0.14), t0 + e * Q / 2, (0.05 if e % 2 else 0.085) * gain, pan=0.35)


# intro bar: bells shaking in, warm swell
for e in range(6):
    place(jingle(0.16), e * Q / 2, 0.03 + 0.012 * e, pan=0.35)
place(pad([hz('C3'), hz('G3'), hz('C4'), hz('E4')], 1.6, 0.6, 0.6, 0.3), 0.0, 0.07)
melody(BAR1)
accompaniment(BAR1, 8, 0.85, drums=True)
melody(BAR1 + 8 * BAR, octave_up=False, gain=0.21)
place(pad([hz('C3'), hz('G3'), hz('C4'), hz('E4')], 8 * BAR, 1.2, 1.2, 0.25), BAR1 + 8 * BAR, 0.05)
accompaniment(BAR1 + 8 * BAR, 7, 1.0, drums=True)
# final bar: big chord, bells ring out
END = BAR1 + 15 * BAR
for n in ['C3', 'G3', 'C4', 'E4', 'G4', 'C5']:
    place(pluck(hz(n), 1.3, damp=0.998, bright=0.6), END, 0.09)
place(glock(hz('C6'), 1.3), END, 0.12)
place(glock(hz('G6'), 1.3), END + 0.02, 0.06)
place(pad([hz('C3'), hz('G3'), hz('C4'), hz('E4'), hz('G4')], 1.25, 0.05, 0.9, 0.3), END, 0.08)
for e in range(4):
    place(jingle(0.2), END + e * 0.1, 0.06 - e * 0.012, pan=0.35)

# ------------------------------------------------------------------ effects on the picture
sparkle = lambda: bell([2637, 3520, 5274], 0.9, 4.5)  # noqa: E731
# shot 1 — Merry Christmas
place(whoosh(0.5, lo=(400, 1600), hi=(1500, 8000), peak=0.7), 0.0, 0.08)
place(sparkle(), 0.14, 0.05)
place(sparkle(), 0.32, 0.04, pan=0.3)
boing = tt(0.3)
place(np.sin(2 * np.pi * np.cumsum(220 + 380 * (boing / 0.3) ** 0.6) / SR) * env(0.3, 0.005, 0.25, 1.4), 0.42, 0.08, pan=-0.3)   # Jimmy pops up
place(blip(1500, 0.06, 60), 1.2, 0.05)                                                                       # chip
hop = tt(0.25)
place(np.sin(2 * np.pi * np.cumsum(300 + 300 * hop / 0.25) / SR) * env(0.25, 0.005, 0.2, 1.5), 2.4, 0.05, pan=-0.3)
place(band_noise(0.12, 150, 900) * env(0.12, 0.004, 0.1, 2), 2.95, 0.12, pan=-0.3)                              # lands in the snow
place(whoosh(0.5, lo=(200, 900), hi=(1500, 9000), peak=0.92, sharp=3), 4.3, 0.2)                              # whip up to the sky
# shot 2 — the map
place(whoosh(2.0, lo=(1500, 6000), hi=(150, 800), peak=0.25, sharp=1.3), 5.0, 0.1)                           # dive into DFW
for i in range(11):
    place(blip(1100 + 90 * i, 0.05, 70), 6.15 + i * 0.03, 0.025, pan=-0.4 if i % 2 else 0.4)                    # skylines pop up
fall = tt(0.28)
place(np.sin(2 * np.pi * np.cumsum(1800 - 1300 * fall / 0.28) / SR) * env(0.28, 0.01, 0.03, 1.0), 6.85, 0.035)  # pin falls
place(boom(0.7, 120, 55, drop=10, decay=7), 7.13, 0.35)                                                      # pin lands
place(bell([1174.7, 1760, 2349.3], 1.1, 3.0), 7.14, 0.07)
place(blip(1400, 0.06, 60), 7.3, 0.04)
place(whoosh(0.5, lo=(150, 700), hi=(1200, 7000), peak=0.92, sharp=3), 9.1, 0.2)                              # pull out
# shot 3 — shipping
for i in range(8):
    st = 10.15 + i * 0.11
    zipf = tt(0.45)
    place(np.sin(2 * np.pi * np.cumsum(500 + 1600 * zipf / 0.45) / SR) * env(0.45, 0.02, 0.2, 1.3), st, 0.016, pan=-0.6 + i * 0.17)
place(whoosh(2.4, lo=(150, 600), hi=(600, 3000), peak=0.5, sharp=1.2), 10.2, 0.08, 0.4)                       # plane fly-by
for i, land in enumerate([10.85, 11.0, 11.1, 11.25, 11.4, 11.35, 11.45, 11.55]):
    place(blip(1600 + 120 * (i % 4), 0.07, 50), land, 0.035, pan=-0.6 + i * 0.17)
place(boom(0.5, 140, 70, drop=12, decay=9), 11.35, 0.16)                                                     # OVERNIGHT
place(boom(0.5, 150, 75, drop=12, decay=9), 11.63, 0.16)                                                     # 2ND DAY AIR
place(sparkle(), 11.4, 0.04, pan=-0.3)
place(sparkle(), 11.68, 0.04, pan=0.3)
place(whoosh(0.4, lo=(150, 700), hi=(1200, 7000), peak=0.92, sharp=3), 14.0, 0.16)
# shot 4 — end card
place(sparkle(), 14.55, 0.05)
place(blip(1300, 0.08, 40), 15.1, 0.05)
for i, tm in enumerate((15.45, 15.6, 15.75)):
    place(blip(1500 + 150 * i, 0.06, 60), tm, 0.035)
place(np.sin(2 * np.pi * np.cumsum(300 + 300 * hop / 0.25) / SR) * env(0.25, 0.005, 0.2, 1.5), 16.2, 0.04, pan=-0.3)
place(np.sin(2 * np.pi * np.cumsum(300 + 300 * hop / 0.25) / SR) * env(0.25, 0.005, 0.2, 1.5), 18.3, 0.04, pan=-0.3)

sfx.finish(OUT)

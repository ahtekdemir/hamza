"""Original score + sound design for "One Sheet. Twelve Shirts." Everything is synthesised here; no samples.
usage: python score.py out.wav"""
import sys, os, math
import numpy as np
from scipy import signal
from scipy.io import wavfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import cues as C
SR = 48000; N = int(C.DUR * SR); TAIL = SR * 2; rng = np.random.default_rng(12)
bus = {k: np.zeros((N + TAIL, 2)) for k in ('drums', 'bass', 'gtr', 'pad', 'sfx', 'hits')}; send = np.zeros((N + TAIL, 2))

def T(d): return np.arange(int(d * SR)) / SR
def env(t, a, d, p=1.0): return np.minimum(t / max(a, 1e-4), 1) * np.exp(-np.maximum(t - a, 0) / d) ** p
def filt(x, kind, f, order=2): return signal.sosfilt(signal.butter(order, f, kind, fs=SR, output='sos'), x)
def noise(d): return rng.normal(size=int(d * SR))
def fade(x, a=.002, r=.01):
    n, m = int(a * SR), int(r * SR); x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); return x
def add(b, t, x, g=1.0, pan=0.0, rv=0.0):
    """pan -1..1 (scalar or per-sample), constant power; rv = reverb send."""
    i = int(round(t * SR)); x = np.asarray(x)
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), N + TAIL - i); x = x[:n] * g
    if x.ndim == 1: p = (np.asarray(pan)[:n] if np.ndim(pan) else pan); a = (p + 1) * math.pi / 4; x = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
    bus[b][i:i + n] += x
    if rv: send[i:i + n] += x * rv

def sweep_noise(d, f, bw=.5, shape=None, seed=0):
    """Noise through a moving band. f(t01) = centre Hz, bw in octaves, shape(t01) = level."""
    r = np.random.default_rng(seed); x = r.normal(size=int(d * SR) + 2048); fr, tt, Z = signal.stft(x, SR, nperseg=1024, noverlap=768); u = np.clip(tt / d, 0, 1); fc = np.array([f(v) for v in u]); k = np.log2(np.maximum(fr, 20)[:, None] / fc[None]); Z *= np.exp(-.5 * (k / bw) ** 2); _, y = signal.istft(Z, SR, nperseg=1024, noverlap=768); y = y[:int(d * SR)]; y /= np.sqrt((y ** 2).mean()) * 3.2 + 1e-9
    return fade(y * (shape(np.linspace(0, 1, len(y))) if shape else 1), .004, .012)
def whoosh(d, lo, hi, peak=.6, bw=.7, seed=0): return sweep_noise(d, lambda u: lo * (hi / lo) ** (math.exp(-((u - peak) / .30) ** 2)), bw, lambda u: np.where(u < peak, (u / peak) ** 2.2, ((1 - u) / (1 - peak)) ** 1.5), seed)

# ---------------------------------------------------------------- instruments
def kick(g=1.0): t = T(.42); ph = 2 * np.pi * np.cumsum(47 + 150 * np.exp(-t / .022) + 20 * np.exp(-t / .09)) / SR; x = np.sin(ph) * env(t, .001, .13) + .35 * filt(noise(.42), 'highpass', 2500) * np.exp(-t / .004); return fade(np.tanh(x * 1.9) * .8 * g)
def clap(): 
    t = T(.30); e = sum(np.exp(-np.maximum(t - o, 0) / .006) * (t >= o) for o in (0, .011, .021)) * .6 + np.exp(-np.maximum(t - .028, 0) / .07) * (t >= .028); return fade(filt(noise(.30), 'bandpass', [900, 5200]) * e * .55)
def hat(d=.035, f=7800): t = T(.12); return fade(filt(noise(.12), 'highpass', f, 4) * env(t, .0008, d) * .5)
def shaker(): t = T(.09); return fade(filt(noise(.09), 'bandpass', [4500, 9500]) * np.sin(np.pi * np.clip(t / .085, 0, 1)) ** 1.6 * .4)
def stomp(): t = T(.35); ph = 2 * np.pi * np.cumsum(78 + 60 * np.exp(-t / .03)) / SR; return fade(np.tanh((np.sin(ph) * env(t, .001, .085) + .5 * filt(noise(.35), 'lowpass', 700) * np.exp(-t / .03)) * 1.6) * .7)
def bass(f, d, g=1.0):
    t = T(d); x = np.sin(2 * np.pi * f * t) + .30 * np.sin(4 * np.pi * f * t + .4); s = signal.sawtooth(2 * np.pi * f * t) + .7 * signal.sawtooth(2 * np.pi * f * 1.004 * t); s = filt(s, 'lowpass', min(900, f * 9), 2) * (.28 + .5 * np.exp(-t / .09)); y = np.tanh((x * .85 + s * .45) * 1.3); return fade(y * env(t, .004, d * 1.4) * g, .003, .025)
def pluck(f, d, bright=.55, pick=.17, bend=0.0, g=1.0, seed=0):
    """Karplus-Strong string with a fractional delay that can bend, plus a pick-position comb: the 'western' twang."""
    n = int(d * SR); r = np.random.default_rng(seed); L0 = SR / f; buf = np.zeros(int(L0 * 1.3) + 4); m = int(L0); ex = r.uniform(-1, 1, m); ex = np.convolve(ex, np.ones(3) / 3, 'same') * (1 - bright) + ex * bright; k = max(1, int(m * pick)); ex = ex - np.r_[np.zeros(k), ex[:-k]]; out = np.zeros(n); out[:m] = ex; dl = SR / (f * 2 ** (np.interp(np.arange(n) / SR, [0, .05, .16, d], [0, 0, bend, bend]) / 12)) - .5; dec = .9965 - .0012 * (f / 200)
    o = out.tolist(); D = dl.tolist()
    for i in range(m + 2, n):
        q = i - D[i]; j = int(q); fr_ = q - j; a = o[j] * (1 - fr_) + o[j + 1] * fr_; b = o[j - 1] * (1 - fr_) + o[j] * fr_; o[i] = dec * (.5 * a + .5 * b)
    y = np.array(o); t = np.arange(n) / SR; y = filt(y, 'highpass', 90); y = y + .5 * filt(y, 'bandpass', [1600, 3400]); y = np.tanh(y * 1.5) * (1 + .22 * np.sin(2 * np.pi * 6.0 * t)); return fade(y * .5 * g, .001, .04)
def impact(sub=46, d=1.2, bright=1.0, seed=0):
    t = T(d); ph = 2 * np.pi * np.cumsum(sub + 95 * np.exp(-t / .045)) / SR; x = np.sin(ph) * env(t, .002, d * .20) * 1.1; n = np.random.default_rng(seed).normal(size=len(t)); x += filt(n, 'lowpass', 2400) * np.exp(-t / .045) * .55 * bright + filt(n, 'highpass', 3000) * np.exp(-t / .012) * .30 * bright; return fade(np.tanh(x * 1.5) * .85, .001, .1)
def metal(fs, d, g=1.0, hit=.5, seed=0): t = T(d); r = np.random.default_rng(seed); x = sum(a * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t / dc) for f, a, dc in fs); x += hit * filt(r.normal(size=len(t)), 'bandpass', [1200, 7000]) * np.exp(-t / .010); return fade(x * g, .0008, .03)
def tick(f=2400, d=.03, g=.5): t = T(.08); return fade((np.sin(2 * np.pi * f * t) * .6 + filt(noise(.08), 'highpass', 3000) * .5) * np.exp(-t / d * 3) * g, .0005)
def thup(f=150, g=1.0, seed=0): t = T(.16); r = np.random.default_rng(seed); ph = 2 * np.pi * np.cumsum(f * (1 + 1.3 * np.exp(-t / .012))) / SR; return fade((np.sin(ph) * np.exp(-t / .035) * .8 + filt(r.normal(size=len(t)), 'bandpass', [500, 3800]) * np.exp(-t / .016) * .55) * g, .0008)
E2, G2, A2, B2, D3, E3, G3, A3, B3, D4, E4, G4, A4, B4 = 82.41, 98, 110, 123.47, 146.83, 164.81, 196, 220, 246.94, 293.66, 329.63, 392, 440, 493.88

# ================================================================ music
def groove(t0, t1, hats=True, claps=True, kicks=True, riff=True, gb=1.0):
    n = int(round((t1 - t0) / .125))
    for i in range(n):
        t = t0 + i * .125; s = i % 16
        if kicks and s in (0, 4, 8, 12, 11): add('drums', t, kick(1.0 if s != 11 else .6), .95)
        if claps and s in (4, 12): add('drums', t, clap(), .62, .05, .18); add('drums', t, stomp(), .30)
        if hats: add('drums', t, hat(.018 if i % 2 else .03), (.20, .12, .26, .13)[i % 4], .28); add('drums', t + .0625 * .12, shaker(), (.10, .18)[i % 2], -.35)
        if riff:
            q = {0: (E2, .30), 3: (E2, .11), 6: (G2, .20), 8: (A2, .24), 11: (E2, .11), 12: (B2, .12), 14: (A2, .11), 15: (G2, .10)}.get(s)
            if q: add('bass', t, bass(q[0] / 2 if q[0] > 100 else q[0] / 1, q[1] + .03, gb), .60)
# opening: low swell, one twang, then the pull-back
add('hits', 0, impact(41, .7, .35, 1), .50, rv=.3); add('gtr', 0.0, pluck(E3, 1.0, .75, .13, 0, 1, 1), .55, -.15, .45); add('gtr', .125, pluck(B3, .7, .7, .13, 0, 1, 2), .34, .2, .4); add('gtr', .25, pluck(G3, .8, .7, .13, 2, 1, 3), .42, .1, .5)
for i in range(4): add('drums', .5 + i * .125, stomp(), .22 + .10 * i)
groove(1.0, 2.0); groove(2.0, 4.0, claps=True); groove(4.0, 4.5, claps=False)
lick = [(1.0, E3, .5, 0), (1.375, G3, .3, 0), (1.5, A3, .45, 0), (1.75, B3, .35, 0), (2.0, D4, .5, 2), (2.5, B3, .3, 0), (2.75, A3, .3, 0), (3.0, E3, .6, 0), (3.0, B3, .6, 0), (3.375, G3, .3, 0), (3.5, A3, .5, 2), (3.875, G3, .25, 0), (4.0, E3, .5, 0)]
for k, (t, f, d, b) in enumerate(lick): add('gtr', t, pluck(f, d + .5, .68, .14, b, 1, 10 + k), .34, (-.3, .3)[k % 2], .35)
# printer: the machine is the rhythm section; music goes under water
for i in range(20):
    t = 4.5 + i * .125
    if i % 8 in (0, 3, 6): add('bass', t, bass(E2 if i < 12 else G2 if i < 16 else A2, .22), .52)
    if i % 4 == 0: add('drums', t, kick(.85), .72)
    if i % 8 == 4: add('drums', t, clap(), .34, 0, .3)
for k, (t, f) in enumerate(((4.5, E4), (5.0, G4), (5.5, B4), (6.0, A4), (6.5, G4))): add('gtr', t, pluck(f, 1.0, .5, .3, 0, 1, 40 + k), .15, (-.4, .4)[k % 2], .7)
# press: build, stop, breathe
add('bass', 7.0, bass(E2, .22), .55); add('bass', 7.25, bass(E2, .20), .55); add('drums', 7.0, kick(), .85); add('drums', 7.25, kick(.8), .7)
for i in range(4): add('drums', 7.25 + i * .0625, stomp(), .15 + .07 * i)
def drone(f, t0, d, g):
    t = T(d); x = sum(signal.sawtooth(2 * np.pi * f * m * t) * a for m, a in ((1, .5), (1.005, .5), (2.003, .25))); y = np.zeros_like(x); n = 24; L = len(x) // n + 1
    zi = None
    for i in range(n):
        sos = signal.butter(2, 180 + 1700 * (i / n) ** 2.2, 'lowpass', fs=SR, output='sos'); zi = np.zeros((1, 2)) if zi is None else zi; y[i * L:(i + 1) * L], zi = signal.sosfilt(sos, x[i * L:(i + 1) * L], zi=zi)
    add('pad', t0, fade(y * np.linspace(.35, 1, len(y)), .08, .02), g, 0, .3)
drone(E2, 8.0, 1.70, .20)
for k, (t, f) in enumerate(((8.0, E3), (8.5, G3), (9.0, A3), (9.25, B3), (9.5, D4))): add('gtr', t, pluck(f, 1.1, .6, .14, 0, 1, 60 + k), .26, (-.3, .3)[k % 2], .6)
for i in range(13): add('drums', 8.0 + i * .125, hat(.015), .07 + .010 * i, .3)
for t in (8.0, 8.5, 9.0): add('drums', t, stomp(), .34)
for i in range(6): add('drums', 9.375 + i * .0625 * (1 - i * .02), clap(), .10 + .05 * i, 0, .2)
# drop: payoff and logo
groove(10.0, 12.0); groove(12.0, 12.375, claps=False, hats=True)
lick2 = [(10.0, E3, .5, 0), (10.0, B3, .5, 0), (10.375, G3, .3, 0), (10.5, A3, .4, 0), (10.75, B3, .3, 0), (11.0, D4, .5, 2), (11.375, B3, .3, 0), (11.5, A3, .4, 2), (11.75, G3, .3, 0), (12.0, E3, .4, 0), (12.125, G3, .3, 0), (12.25, A3, .3, 0)]
for k, (t, f, d, b) in enumerate(lick2): add('gtr', t, pluck(f, d + .5, .72, .14, b, 1, 80 + k), .38, (-.3, .3)[k % 2], .3)
for k, f in enumerate((E2, B2, E3, G3, B3, E4)): add('gtr', C.LOGO + k * .012, pluck(f, 2.3, .72, .14, 0, 1, 100 + k), .30, -.5 + k * .2, .5)
add('bass', C.LOGO, bass(E2 / 2 * 1.0, 1.4), .50); add('bass', C.LOGO, bass(E2, 1.0), .40)
for i in range(12):
    t = 12.5 + i * .125
    if i % 4 == 0 and i: add('drums', t, kick(.8), .62)
    if i in (4, 12): add('drums', t, clap(), .40, 0, .3)
    add('drums', t, hat(.02), .08, .3)
for k, (t, f, b) in enumerate(((13.25, B3, 0), (13.5, D4, 0), (13.625, E4, 0), (13.75, G4, 0), (14.0, E4, 0), (14.0, B3, 0), (14.0, E3, 0))): add('gtr', t, pluck(f, 1.3, .6, .16, b, 1, 120 + k), .24, (-.3, .3)[k % 2], .6)

# ================================================================ sound design
S = 'sfx'
add(S, .22, whoosh(.86, 240, 3600, .62, .8, 1), .85, np.linspace(-.3, .3, int(.86 * SR)), .15); add(S, .30, sweep_noise(.70, lambda u: 60 * 5 ** u, .5, lambda u: u ** 2, 2), .55)
for k, (i, t) in enumerate(C.ARRIVE.items()): x = (i % 3 - 1) * .6; add(S, t - .10, whoosh(.14, 700, 2600, .75, .6, 20 + k), .22, x); add(S, t, thup(120 + 9 * k, 1, k), .55, x, .10)
add('hits', C.POP, impact(44, 1.5, 1.0, 3), 1.0, 0, .30); add('hits', C.POP, metal([(420, .2, .10), (1130, .10, .06)], .4, .5, .3, 3), .4, 0, .3)
for i, t in C.SEPARATE.items(): add(S, t, tick(1500 + 130 * i, .02), .26, (i % 3 - 1) * .7, .2); add(S, t, sweep_noise(.07, lambda u: 2500 * 2 ** u, .5, lambda u: u, 200 + i), .16, (i % 3 - 1) * .7)
add(S, C.SHIRTS_OUT, whoosh(.55, 300, 1900, .5, .8, 5), .50, 0); add(S, 2.10, whoosh(.95, 500, 3000, .55, .7, 6), .34, np.sin(np.linspace(0, 6.28, int(.95 * SR))) * .8, .2)
def crinkle(d, dens, lo, hi, seed, shape):
    """PET film: a cloud of tiny stiff snaps over a papery bed."""
    r = np.random.default_rng(seed); n = int(d * SR); x = np.zeros(n + 400); u = r.random(int(dens * d)); w = np.interp(u, np.linspace(0, 1, 60), shape(np.linspace(0, 1, 60)))
    for p, a in zip((u * n).astype(int), w):
        f = r.uniform(lo, hi); m = int(r.uniform(40, 260)); tt = np.arange(m) / SR; x[p:p + m] += r.normal() * a * np.sin(2 * np.pi * f * tt) * np.exp(-tt * SR / (m * .28))
    b = filt(r.normal(size=n), 'bandpass', [lo, hi]) * .10 * shape(np.linspace(0, 1, n)); return fade(np.tanh((x[:n] + b) * .8), .003, .02)
def wobble(d, f0, f1, g=1.0): t = T(d); ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / SR; return fade(np.sin(ph + 2.2 * np.sin(ph * .5)) * np.exp(-t / (d * .4)) * g * .5, .004)   # thin-sheet 'whup'
add(S, C.UNROLL[0], crinkle(.62, 900, 1800, 7500, 7, lambda u: np.sin(np.pi * np.clip(u, 0, 1)) ** .7), .55, np.linspace(-.2, .2, int(.62 * SR)), .12); add(S, C.UNROLL[0], whoosh(.60, 380, 1500, .8, .6, 8), .40); add(S, C.UNROLL[1], wobble(.30, 120, 62), .5)
for r, c, t in C.LAND: add(S, t, thup(230 + 22 * r, 1, 50 + r * 2 + c), .30, (c - .5) * .9, .1); add(S, t, tick(2600 + 140 * r, .014), .12, (c - .5) * .9)
add('hits', C.SLAM_A, impact(42, 1.4, 1.0, 9), 1.0, -.05, .32); add('hits', C.SLAM_B, impact(48, 1.1, .9, 10), .80, .08, .28); add(S, C.SLAM_A + .02, crinkle(.7, 420, 1500, 6000, 11, lambda u: (1 - u) ** 2), .34, 0, .15); add(S, C.SLAM_A + .02, wobble(.5, 95, 48), .45)
add(S, C.DIVE[0] - .05, whoosh(.66, 260, 4200, .84, .8, 12), .95, 0, .12)
# printer mechanics: servo whine follows the carriage, stepper chirps on every line feed
t = T(2.5); u = (t / C.PASS) % 1; k = np.floor(t / C.PASS); v = np.interp(u, [0, .10, .22, .78, .90, 1], [0, .25, 1, 1, .25, 0]); d = np.where(k % 2 == 0, 1, -1); x = -.8 * d * np.cos(np.pi * u); lvl = np.interp(t, [0, .08, 1.7, 2.3, 2.5], [.3, 1, 1, .35, 0])
f = 210 + 330 * v + 14 * d; ph = 2 * np.pi * np.cumsum(f) / SR; mot = (np.sin(ph) * .5 + .32 * np.sin(2 * ph + .4) + .20 * np.sin(3.01 * ph) + .12 * np.sin(5.02 * ph)) * (.25 + .75 * v); add(S, 4.5, filt(mot, 'bandpass', [180, 3200]) * lvl, .26, x * .8, .10)
jet = filt(rng.normal(size=len(t)), 'bandpass', [5200, 11000]) * v ** 2 * (.7 + .3 * signal.square(2 * np.pi * 120 * t)); add(S, 4.5, jet * lvl, .17, x)
belt = filt(rng.normal(size=len(t)), 'bandpass', [600, 1500]) * v; add(S, 4.5, belt * lvl, .10, x * .8)
for i in range(1, 10):
    tt = T(.055); ch = np.sin(2 * np.pi * np.cumsum(np.interp(tt, [0, .05], [700, 1150])) / SR) * (signal.square(2 * np.pi * 95 * tt) * .5 + .5) * np.exp(-tt / .03); g = float(np.interp(i * .25, [0, 1.7, 2.4], [1, 1, .3])); add(S, 4.5 + i * C.PASS, fade(ch), .22 * g, .1, .1); add(S, 4.5 + i * C.PASS - .004, metal([(1850, .4, .010), (3100, .3, .007)], .06, .6, .5, i), .24 * g, -d[int(i * C.PASS * SR) - 5] * .7, .12)
# three different signatures for three claims
t0 = C.WORDS3[0][1]; t = T(1.1)                                                                       # colour: blooming chord, four inks one after another
for q, fr_ in enumerate((E4, G4, B4, E4 * 2)): add(S, t0 + q * .035, fade(np.sin(2 * np.pi * fr_ * t + 1.5 * np.sin(2 * np.pi * fr_ * 2 * t) * np.exp(-t / .12)) * env(t, .006, .22) * .5), .30, (-.7, -.25, .25, .7)[q], .7)
add(S, t0 - .02, whoosh(.34, 500, 2600, .3, .6, 13), .34); add('hits', t0, impact(52, .5, .4, 14), .42)
t0 = C.WORDS3[1][1]; add(S, t0 - .16, sweep_noise(.17, lambda u: 2500 * 4 ** u, .35, lambda u: u ** 2, 15), .40, .2); add(S, t0, metal([(3150, .40, .20), (4720, .30, .16), (7300, .22, .10), (9400, .12, .07)], .8, .6, .7, 16), .42, .15, .55); add(S, t0, tick(5200, .010), .5)   # detail: a blade
t0 = C.WORDS3[2][1]; add('hits', t0, impact(50, .7, .9, 17), .70, 0, .2); add(S, t0, metal([(310, .5, .05), (640, .3, .04), (980, .2, .03)], .3, .8, .6, 18), .55, 0, .2); add(S, t0 + .055, metal([(1500, .3, .018), (2300, .2, .012)], .1, .7, .4, 19), .35)                          # ready: a stamp with a latch
add(S, C.LIFT[0], crinkle(.60, 380, 1600, 6500, 21, lambda u: np.sin(np.pi * u)), .34, np.linspace(.4, 0, int(.6 * SR)), .15); add(S, C.LIFT[0] + .05, whoosh(.62, 350, 2300, .7, .7, 22), .50); add(S, C.LIFT[0] + .1, wobble(.35, 70, 130), .35)
# heat press
add(S, 7.0, whoosh(.40, 1600, 400, .25, .7, 23), .40); add(S, C.TOUCH, thup(105, 1, 24), .55); add(S, C.TOUCH - .04, crinkle(.12, 400, 1500, 5000, 25, lambda u: 1 - u), .35)
add(S, 7.12, sweep_noise(.38, lambda u: 2600 * .28 ** u, .5, lambda u: .3 + .7 * u ** 2, 26), .42, 0, .1); q = T(.38); add(S, 7.12, fade(np.sin(2 * np.pi * np.cumsum(np.linspace(240, 95, len(q))) / SR) * (q / .38) ** 1.5), .28)
add('hits', C.PRESS, impact(36, 1.5, 1.0, 27), 1.15, 0, .34); add('hits', C.PRESS, metal([(138, .9, .22), (287, .6, .16), (463, .45, .12), (791, .30, .09), (1420, .22, .06), (2310, .15, .04)], .9, 1, .9, 28), .55, 0, .45); add(S, C.PRESS + .045, metal([(980, .4, .02), (1730, .3, .015)], .12, .8, .5, 29), .40, .3, .2)
add(S, C.PRESS + .05, sweep_noise(.46, lambda u: 5200 * .55 ** u, .8, lambda u: np.exp(-u * 2.2), 30), .34, 0, .2)                                       # platen hiss
for i in range(9): add(S, C.PRESS + .02 + i * 3.4 / 60, tick(1250 * (1.0 + .05 * i), .016), .34 + .02 * i, (-.25, .25)[i % 2], .15)                        # eight seconds in half a second
add(S, C.PRESS + .06, sweep_noise(.44, lambda u: 220 * 9 ** u, .4, lambda u: u ** 2.4, 31), .55, np.linspace(-.6, .6, int(.44 * SR)))
add(S, C.OPEN - .01, metal([(720, .4, .025), (1540, .3, .02)], .15, 1, .8, 32), .55, 0, .2); add(S, C.OPEN, sweep_noise(.55, lambda u: 3800 * .45 ** u, .9, lambda u: np.exp(-u * 3.6), 33), .60, 0, .25); add('hits', C.OPEN, impact(55, .6, .5, 34), .5)
add(S, 8.02, whoosh(.36, 300, 1600, .5, .7, 35), .45)
# the peel: adhesive letting go, faster and brighter, then a clean snap
p0, p1 = C.PEEL; d = p1 - p0; n = int(d * SR); u = np.linspace(0, 1, n); lev = np.interp(u, [0, .06, .16, .22, .5, .9, 1], [.0, .55, .28, .6, .72, 1, 1]); r = np.random.default_rng(36); rate = np.interp(u, [0, .2, 1], [260, 420, 1500]); im = (r.random(n) < rate / SR) * r.normal(size=n) * 9
z = np.zeros(n); B = 32; L = n // B + 1; bed = r.normal(size=n) * .20 + im; z1 = np.zeros((2, 2))
for i in range(B): fc = 1500 * 2.6 ** (i / B); sos = signal.butter(1, [fc * .6, min(fc * 2.2, 15000)], 'bandpass', fs=SR, output='sos'); zi = np.zeros((sos.shape[0], 2)) if i == 0 else zi; z[i * L:(i + 1) * L], zi = signal.sosfilt(sos, bed[i * L:(i + 1) * L], zi=zi)
chat = .62 + .38 * np.sin(2 * np.pi * np.cumsum(np.interp(u, [0, 1], [26, 74])) / SR); add(S, p0, fade(np.tanh(z * lev * chat * 1.6), .004, .006), .62, np.linspace(.35, -.35, n), .10); tt = T(d); add(S, p0, fade(np.sin(2 * np.pi * np.cumsum(np.interp(u, [0, 1], [170, 420])) / SR + 1.2 * np.sin(2 * np.pi * 37 * tt[:n])) * lev * chat, .01, .01), .085)
add(S, p1, tick(3400, .02, .8), .75, -.2, .3); add(S, p1, thup(210, 1, 37), .75, 0, .2); add(S, p1, wobble(.32, 150, 70), .55); add(S, p1 - .02, whoosh(.42, 500, 3800, .55, .8, 38), .80, np.linspace(-.2, .5, int(.42 * SR)), .1)
# payoff
add('hits', 10.0, impact(42, 1.3, .9, 39), .95, 0, .28); add(S, 9.98, whoosh(.60, 2600, 350, .2, .8, 40), .45)
for k, dt in enumerate(C.TURN5): x = (-.7, .7, -.5, .5, 0)[k]; add(S, 10 + dt - .34, whoosh(.36, 420, 1700, .7, .6, 41 + k), .34, np.linspace(x * 1.2, x, int(.36 * SR))); add(S, 10 + dt - .02, thup(135 + 12 * k, 1, 60 + k), .42, x, .1)
for (w, t0), pn in zip(C.WORDS5, (-1, 1)): add(S, t0 - .20, whoosh(.24, 600, 3000, .8, .6, int(t0 * 10)), .48, np.linspace(pn, 0, int(.24 * SR))); add('hits', t0, impact(50, .8, .85, int(t0 * 7)), .72, 0, .22)
add(S, C.RED_GO[0], whoosh(.70, 180, 2400, .82, .9, 70), 1.0, np.linspace(-.7, 0, int(.70 * SR)), .1); add(S, C.RED_GO[0] + .22, crinkle(.4, 160, 250, 1100, 71, lambda u: u), .5)
add('hits', C.LOGO, impact(38, 2.2, 1.0, 72), 1.12, 0, .42); add('hits', C.LOGO, metal([(330, .3, .5), (495, .2, .4), (660, .16, .35), (990, .10, .2)], 1.4, .6, .4, 73), .34, 0, .6); add('hits', C.WORDMARK, impact(50, .9, .8, 74), .62, 0, .25)
add(S, C.URL - .14, whoosh(.18, 700, 3200, .8, .6, 75), .40); add('hits', C.URL, impact(47, .9, .9, 76), .72, 0, .25); add(S, C.URL, metal([(1318, .4, .30), (1976, .25, .24), (2637, .18, .18)], 1.0, .5, .3, 77), .34, 0, .6)
for k, t0 in enumerate(C.LINES): add(S, t0, thup(190 + 25 * k, 1, 78 + k), .36, (-.2, 0, .2)[k], .15); add(S, t0, tick(2300 + 300 * k, .014), .26)
q = T(.62); suck = sweep_noise(.62, lambda u: 240 * 14 ** u, .7, lambda u: u ** 3, 81); add(S, C.DUR - .62, suck, .75, 0, 0)                                  # inhale back into frame one

# ================================================================ mix
def ir(d, seed, lo=250, hi=6500): r = np.random.default_rng(seed); n = int(d * SR); t = np.arange(n) / SR; x = r.normal(size=(n, 2)) * np.exp(-t / (d * .19))[:, None]; x = np.stack([filt(filt(x[:, i], 'highpass', lo), 'lowpass', hi) for i in (0, 1)], 1); x[:int(.012 * SR)] *= .15; return x / np.sqrt((x ** 2).sum(0))
I = ir(1.7, 90); wet = np.stack([signal.fftconvolve(send[:, i], I[:, i])[:N + TAIL] for i in (0, 1)], 1)
def duck(times, depth, rel): 
    g = np.ones(N + TAIL); t = np.arange(N + TAIL) / SR
    for a in times: m = t >= a - .004; g[m] = np.minimum(g[m], 1 - depth * np.exp(-(t[m] - a + .004) / rel))
    return g[:, None]
big = [C.POP, C.SLAM_A, C.SLAM_B, C.PRESS, 10.0, C.LOGO, C.URL] + [w[1] for w in C.WORDS5]; kicks = [i * .5 for i in range(2, 9)] + [10 + i * .5 for i in range(4)]
bus['bass'] *= duck(kicks, .55, .09) * duck(big, .7, .16); bus['gtr'] *= duck(big, .45, .15); bus['sfx'] *= duck(big, .35, .10); bus['pad'] *= duck(big, .6, .2)
bus['drums'][int(4.5 * SR):int(7.0 * SR)] = np.stack([filt(bus['drums'][int(4.5 * SR):int(7.0 * SR), i], 'lowpass', 4200) for i in (0, 1)], 1)
G = dict(drums=.95, bass=.60, gtr=1.35, pad=1.0, sfx=.92, hits=.84); mix = sum(bus[k] * G[k] for k in bus) + wet * .55
mix = np.stack([filt(mix[:, i], 'highpass', 28) for i in (0, 1)], 1); low = np.stack([filt(mix[:, i], 'lowpass', 110) for i in (0, 1)], 1); mid = np.stack([filt(mix[:, i], 'bandpass', [1300, 7500], 1) for i in (0, 1)], 1); mix = mix - low + .60 * low.mean(1, keepdims=True) + .50 * mid                # tame + mono the sub, lift presence so it carries on a phone
mix[:TAIL] += mix[N:N + TAIL] * .5; mix = mix[:N]                                                    # reverb tail wraps around, so the loop has no seam
lv = np.sqrt(signal.fftconvolve((mix ** 2).mean(1), np.exp(-np.arange(int(.12 * SR)) / (.03 * SR)) / (.03 * SR))[:N] + 1e-9); g = np.minimum(1, (.34 / lv)) ** .25; mix = mix * g[:, None]           # gentle bus compression
drive = float(os.environ.get('DRIVE', .60)); mix = np.tanh(mix * drive); up = signal.resample_poly(mix, 4, 1, axis=0); pk = np.abs(up).max(); mix = mix / pk * 10 ** (-1.3 / 20)                     # -1.3 dBTP ceiling
wavfile.write(sys.argv[1], SR, (mix * 32767 + rng.uniform(-.5, .5, mix.shape)).astype(np.int16)); print('peak', round(20 * math.log10(np.abs(mix).max()), 2), 'rms', round(20 * math.log10(np.sqrt((mix ** 2).mean())), 2), 'len', len(mix) / SR)

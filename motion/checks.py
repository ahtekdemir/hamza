"""Automatic checks for the reel.

    python checks.py text                 where every word sits, how long it can be read, how much of the frame it covers
    python checks.py film FILE            frozen frames, flashing, blank frames, loop join (reads a rendered film)
"""
import subprocess
import sys

import cv2
import numpy as np
import skia

W, H = 1080, 1920
SAFE = (100, 300, 865, 1248)              # must-read text, clear of the app's buttons and caption
WIDE = (60, 220, 1020, 1150)              # big headlines may be wider above the button column


class Spy:
    """Canvas stand-in that notes where text outlines are drawn."""
    def __init__(self, c, names, log): self._c, self._n, self._log = c, names, log
    def __getattr__(self, k): return getattr(self._c, k)
    def drawPath(self, path, paint):
        n = self._n.get(id(path))
        if n and not self._c.quickReject(path):
            m = self._c.getTotalMatrix(); r = m.mapRect(path.computeTightBounds()); self._log.append((n, (r.left(), r.top(), r.right(), r.bottom()), paint.getAlphaf(), m.hasPerspective()))
        self._c.drawPath(path, paint)


def text():
    import engine
    names = {}; make = engine.Face.layout
    def layout(self, txt, size, *a, **k):
        L = make(self, txt, size, *a, **k)
        for g in L.glyphs: names[id(g.path)] = (txt, g.i, size)
        names[id(L.path)] = (txt, -1, size); L._keep = True
        return L
    engine.Face.layout = layout
    from reel import draw
    k = 0.25; s = skia.Surface(int(W * k), int(H * k)); real = s.getCanvas(); fps = 60; seen = {}; cover = []
    for i in range(1200):
        t = i / fps; log = []; real.save(); real.scale(k, k); real.clear(0); draw(Spy(real, names, log), t); real.restore()
        fr = {}; mask = np.zeros((int(H * k), int(W * k)), np.uint8)
        for (txt, gi, size), b, a, persp in log:
            if persp: continue
            b = [v / k for v in b]; fr.setdefault((txt, size), []).append((gi, b, a))
            if a > 0.5: cv2.rectangle(mask, (int(b[0] * k), int(b[1] * k)), (int(b[2] * k), int(b[3] * k)), 1, -1)
        cover.append(mask.mean())
        for key, gl in fr.items():
            n = len([c for c in key[0].replace('\n', '') if c != ' ']); idx = {g[0] for g in gl}
            full = -1 in idx or len(idx) == n; x0, y0, x1, y1 = min(g[1][0] for g in gl), min(g[1][1] for g in gl), max(g[1][2] for g in gl), max(g[1][3] for g in gl)
            ok = full and min(g[2] for g in gl) > 0.85 and x0 > -4 and y0 > 0 and x1 < W + 4 and y1 < H
            seen.setdefault(key, []).append((t, ok, x0, y0, x1, y1))
    print(f'{"words":24}{"readable":>16}{"secs":>6}{"need":>6}   settled box (x0 y0 x1 y1)      zone')
    for (txt, size), v in sorted(seen.items(), key=lambda q: q[1][0][0]):
        good = [q for j, q in enumerate(v) if q[1] and (j == 0 or abs(q[2] - v[j - 1][2]) + abs(q[3] - v[j - 1][3]) < 30)]
        name = txt.replace('\n', ' / ').replace('\u0131', 'i')
        if not good: print(f'{name:24}  never settled'); continue
        # longest unbroken stretch
        best = cur = [good[0]]
        for q in good[1:]:
            cur = cur + [q] if q[0] - cur[-1][0] < 0.034 else [q]
            if len(cur) > len(best): best = cur
        dur = best[-1][0] - best[0][0] + 1 / fps; m = best[int(len(best) * 0.6)]; box = [round(z) for z in m[2:]]
        zone = 'safe' if box[0] >= SAFE[0] and box[1] >= SAFE[1] and box[2] <= SAFE[2] and box[3] <= SAFE[3] else 'wide ok' if box[0] >= WIDE[0] and box[1] >= WIDE[1] and box[2] <= WIDE[2] and box[3] <= WIDE[3] else 'OUTSIDE'
        need = max(0.5 if len(name) < 6 else 0.6, len(name) / 20)
        print(f'{name:24}{best[0][0]:7.2f}-{best[-1][0]:6.2f}{dur:7.2f}{need:6.2f}   {str(box):32} {zone}{"" if dur >= need else "   SHORT"}')
    print(f'text boxes cover at most {max(cover) * 100:.0f}% of a frame (t = {np.argmax(cover) / fps:.2f}), on average {np.mean(cover) * 100:.0f}%')


def film(path):
    w, h = 270, 480
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={w}:{h}:flags=area,format=rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    fr = np.frombuffer(p.stdout.read(), np.uint8).reshape(-1, h, w, 3); n = len(fr); fps = 60; print(n, 'frames')
    d = np.array([np.abs(fr[i + 1].astype(np.int16) - fr[i]).mean() for i in range(n - 1)] + [np.abs(fr[0].astype(np.int16) - fr[-1]).mean()])
    lin = (fr[::2].astype(np.float32) / 255) ** 2.2; lum = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    # stillness
    run = best = 0; at = 0
    for i, v in enumerate(d):
        run = run + 1 if v < 0.02 else 0
        if run > best: best, at = run, i
    print(f'longest still stretch: {best / fps:.2f} s, ending {at / fps:.2f} s')
    print('calmest half seconds:', [(round(i / fps, 1), round(float(d[i:i + 30].mean()), 2)) for i in np.argsort([d[i:i + 30].mean() for i in range(0, n - 30, 30)])[:5] * 30])
    # general flashes (WCAG): opposing changes of 10 percent luminance over a quarter of the picture
    flips = []; ref = lum[0]; sign = 0
    for i in range(1, len(lum)):
        c = lum[i] - ref; up = ((c > 0.1) & (np.minimum(lum[i], ref) < 0.8)).mean(); dn = ((c < -0.1) & (np.minimum(lum[i], ref) < 0.8)).mean()
        s = 1 if up > 0.25 and up > dn else -1 if dn > 0.25 else 0
        if s: ref = lum[i]
        if s and s != sign: flips.append(i / 30); sign = s
    worst = max((sum(1 for b in flips if a <= b < a + 1.0) for a in flips), default=0)
    print(f'large brightness flips: {len(flips)}, most in one second: {worst} (= {worst // 2} flashes, limit 3)')
    flat = [i / fps for i in range(n) if fr[i].reshape(-1, 3).std(0).max() < 3]; print('blank frames:', [round(x, 2) for x in flat][:20])
    print(f'loop join: change from last to first frame {d[-1]:.1f}, neighbours {d[-3]:.1f} {d[-2]:.1f} | {d[0]:.1f} {d[1]:.1f}')
    top = np.argsort(d)[::-1][:16]; print('biggest changes at', sorted(round((i + 1) / fps, 2) for i in top))


if __name__ == '__main__':
    text() if sys.argv[1] == 'text' else film(sys.argv[2])

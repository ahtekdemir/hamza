"""Cowboy DTF reel. 1080 x 1920, 20 s, 60 fps.

    python reel.py sheet OUT.png COLS SCALE t1 t2 ...     quick look (no motion blur)
    python reel.py still OUT.png t                        one finished frame
    python reel.py render OUT.mkv [scale=1] [n=64] [workers=4] [a=0] [b=1200]   lossless film; finished parts are reused
"""
import os
import subprocess
import sys
import time

import cv2
import numpy as np

import scenes_a as A
import scenes_b as B
from kit import *

FPS = 60


def draw(c, t):
    t = t % DUR
    if t < SHIRT: A.one(c, t)
    elif t < BUT: A.shirt(c, t)
    elif t < MIN: A.but(c, t)
    elif t < 5.50:
        bg(c, CREAM)
        up = (H + 560) * A.whip(t)                           # camera whips down from the phone to the cards
        c.save(); c.translate(0, -up)
        if t < 3.6: A.minimum(c, t)
        if t < YANK: A.minimum_dot(c, t)
        else: A.phone_scene(c, t)
        c.restore()
        if t > A.WHIP - 0.05: A.cards(c, t)
    elif t < 8.04:
        bg(c, CREAM); A.cards(c, t)
        B.circle_wipe(c, t, *B.sun_at(t))
        if t > B.ONE_F: B.herd(c, t, bg_on=False)
        else: B.free_sun(c, t)
    elif t < PRINT: B.herd(c, t)
    elif t < SHIP: B.print_it(c, t)
    elif t < PRESS: B.ship_it(c, t)
    elif t < 13.98:
        B.press(c, t) if t < 13.40 else B.peel(c, t)
        B.steam(c, t); B.peel_word(c, t)
    elif t < 14.92: B.peel(c, t)
    elif t < 16.0: B.reveal(c, t)
    elif t < 16.96: B.fold(c, t)
    else:
        B.end_card(c, t)
        if t > DUR - 0.27: A.one(c, t - DUR, ground=False)     # frame 0 grows out of the last ones


def sheet(out, cols, scale, times, blur=False):
    r = Renderer(draw, scale); ims = []
    for t in times:
        im = np.ascontiguousarray((r.frame(t, 1 / FPS) if blur else r.raw(t))[..., 2::-1])
        cv2.putText(im, f'{t:.2f}', (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4); cv2.putText(im, f'{t:.2f}', (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        ims.append(cv2.copyMakeBorder(im, 0, 6, 0, 6, cv2.BORDER_CONSTANT, value=(90, 90, 90)))
    while len(ims) % cols: ims.append(np.full_like(ims[0], 90))
    cv2.imwrite(out, np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]))


def segment(path, a, b, scale=1.0, nmax=64):
    """Frames a..b-1 as a lossless RGB file."""
    r = Renderer(draw, scale)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{r.w}x{r.h}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264rgb', '-qp', '0', '-preset', 'ultrafast', '-threads', '1', path + '.part.mkv'], stdin=subprocess.PIPE)
    for i in range(a, b): p.stdin.write(np.ascontiguousarray(r.frame(i / FPS, 1 / FPS, nmin=min(8, nmax // 2), nmax=nmax)).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(path + '.part.mkv', path)


def render(out, scale=1.0, nmax=64, workers=4, a=0, b=1200, chunk=12):
    """All frames, in short segments spread over the cores, joined into one lossless file."""
    d = out + '.parts'; os.makedirs(d, exist_ok=True); t0 = time.time()
    jobs = [(f'{d}/{i:05d}.mkv', i, min(b, i + chunk)) for i in range(a, b, chunk)]; todo = [j for j in jobs if not os.path.exists(j[0])]
    run = []
    while todo or run:
        while todo and len(run) < workers:
            j = todo.pop(0); run.append((subprocess.Popen([sys.executable, os.path.abspath(__file__), 'segment', j[0], str(j[1]), str(j[2]), str(scale), str(nmax)], stderr=subprocess.DEVNULL), j))
        time.sleep(0.1); run = [r for r in run if r[0].poll() is None]
    bad = [j for j in jobs if not os.path.exists(j[0])]
    if bad: sys.exit(f'failed: {bad}')
    open(d + '/list.txt', 'w').write(''.join(f"file '{j[0]}'\n" for j in jobs))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', d + '/list.txt', '-c', 'copy', out], check=True)
    print(f'{out}: {b - a} frames in {time.time() - t0:.0f} s')


if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'sheet':
        t0 = time.time(); ts = [float(x) for x in sys.argv[5:]]; sheet(sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), ts); print(round((time.time() - t0) / len(ts), 2), 's per picture')
    elif m == 'blur':
        t0 = time.time(); ts = [float(x) for x in sys.argv[5:]]; sheet(sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), ts, True); print(round((time.time() - t0) / len(ts), 2), 's per picture')
    elif m == 'still':
        cv2.imwrite(sys.argv[2], Renderer(draw).frame(float(sys.argv[3]), 1 / FPS)[..., ::-1])
    elif m == 'segment':
        segment(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6]))
    elif m == 'render':
        o = dict(x.split('=') for x in sys.argv[3:]); render(os.path.abspath(sys.argv[2]), float(o.get('scale', 1)), int(o.get('n', 64)), int(o.get('workers', 4)), int(o.get('a', 0)), int(o.get('b', 1200)))

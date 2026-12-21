"""Assemble the film: grade frames, lay in typography + end card, encode H.264 + AAC.
usage: finish.py <frames_dir> <score.wav> <out.mp4> [--size 1080x1920] [--fps 60] [--crf 14] [--still t out.png]"""
import sys, os, math, subprocess, argparse
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cues as C
from grade import load, grade
import overlay
from concurrent.futures import ThreadPoolExecutor
W, H = 1080, 1920; BRAND = np.array([0x13, 0x06, 0xE1], np.float32) / 255        # BGR of #E10613
F_RED0, F_RED1, F_LOOP = 744, 750, 882                                           # shirt fills the lens -> card -> loop-out

ap = argparse.ArgumentParser(); ap.add_argument('frames'); ap.add_argument('wav'); ap.add_argument('out'); ap.add_argument('--fps', type=int, default=60); ap.add_argument('--crf', type=int, default=14); ap.add_argument('--size', default='1080x1920'); ap.add_argument('--stills'); ap.add_argument('--preset', default='slow'); A = ap.parse_args()
STEP = 60 // A.fps; ow, oh = map(int, A.size.split('x'))

def fr(f):
    p = os.path.join(A.frames, f'{f:04d}.exr'); x = load(p); up = x.shape[1] < W
    y = grade(x, f, grain=0)
    if up: y = cv2.resize(y, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1); b = cv2.GaussianBlur(y, (0, 0), 1.6); y = (y + .45 * (y - b)).clip(0, 1)
    return y
_plate = {}
def plate():
    """The end card sits on the red ink of the mustang print: its real knit relief, normalised onto the exact brand red."""
    if 'p' not in _plate:
        y = fr(880).mean(-1); y = cv2.resize(y, (W, H)); d = y - cv2.GaussianBlur(y, (0, 0), 60); d = d / (np.abs(d).max() + 1e-6) if np.abs(d).max() > .004 else d * 0; _plate['p'] = d.astype(np.float32)
    return _plate['p']
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
def card(f):
    t = f / 60; z = 1.04 + .05 * max(0, t - 12.4) / 2.3; M = np.float32([[z, 0, (1 - z) * 540], [0, z, (1 - z) * 960]]); d = cv2.warpAffine(plate(), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    v = 1.0 + .055 * d - .10 * np.clip(np.hypot((XX - 540) / 900, (YY - 800) / 1250) - .55, 0, 1)                    # knit relief + the faintest fall-off
    for t0, g in ((C.LOGO, .10), (C.WORDMARK, .04), (C.URL, .06)): v = v + g * math.exp(-max(0, t - t0) / .09) * (t >= t0) * np.exp(-((YY - 700) / 800) ** 2)
    return (BRAND * v[..., None]).clip(0, 1)
def zoom(t):   # end card shrinks with the pull-back so it lives on the fabric
    if t < C.OUT: return 1.0
    x0, x = .30, max(0, (15 - t) / .30); return math.exp(-(2.55 * (1 - max(0, x) ** 2.2) + .55 * (t - C.OUT)))
def brand_red(y, f):
    """As the red shirt takes over the screen, settle its cloth onto the exact brand red so the hand-off to the card is seamless."""
    k = min(1, max(0, (f - 728) / 14))
    if k <= 0: return y
    g, r = y[..., :2].max(-1), y[..., 2]; m = np.clip((r - g - .22) / .22, 0, 1)[..., None] * k; lum = cv2.GaussianBlur(r, (0, 0), 3); rel = np.clip(r / np.maximum(np.percentile(lum[m[..., 0] > 0], 70) if (m > 0).any() else 1, .2), .45, 1.08)[..., None]
    return y * (1 - m) + (BRAND * rel).clip(0, 1) * m
def frame(f):
    t = f / 60
    if f < F_RED0: y = brand_red(fr(f), f)
    elif f < F_LOOP:
        y = card(f)
        if f < F_RED1: k = (f - F_RED0 + 1) / (F_RED1 - F_RED0 + 1); y = brand_red(fr(f - f % STEP), f) * (1 - k) + y * k
    else: y = fr(f); k = max(0, 1 - (f - F_LOOP + 1) / 6); y = y * (1 - k) + card(f) * k
    if 4.5 <= t < 7.0: y = y * (1 - .42 * np.clip(1 - (YY - 300) / 640, 0, 1)[..., None] * min(1, (t - 4.5) / .2) * min(1, (7.0 - t) / .1))      # quiet the top third behind white type
    l = overlay.layer(t, zoom)
    if l is not None: y = y * (1 - l[..., 3:]) + l[..., 2::-1]
    n = np.random.default_rng(f).normal(0, 1, (H, W, 1)).astype(np.float32); y = y + .0055 * n * (1.15 - .7 * y.mean(-1, keepdims=True))
    y = y.clip(0, 1)
    if (ow, oh) != (W, H): y = cv2.resize(y, (ow, oh), interpolation=cv2.INTER_AREA)
    return (y * 255 + .5).astype(np.uint8)

if __name__ == '__main__':
    if A.stills:
        for q in A.stills.split(','): cv2.imwrite(f'{A.out}_{int(q):04d}.png', frame(int(q)))
        sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{ow}x{oh}', '-r', str(A.fps), '-i', '-', '-i', A.wav, '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', A.preset, '-crf', str(A.crf), '-profile:v', 'high', '-g', str(A.fps), '-bf', '2', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-t', '15', '-movflags', '+faststart', A.out], stdin=subprocess.PIPE)
    fs = list(range(0, 900, STEP))
    with ThreadPoolExecutor(4) as ex:
        for i in range(0, len(fs), 16):
            for im in ex.map(frame, fs[i:i + 16]): p.stdin.write(im.tobytes())
    p.stdin.close(); sys.exit(p.wait())

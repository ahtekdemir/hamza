"""Builds every picture in props/ from the raw passes.  python assets.py SCRATCH_DIR"""
import os
import sys

import cv2
import numpy as np

import art
from tees import Shirt

SC = sys.argv[1] if len(sys.argv) > 1 else "."
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'props')
os.makedirs(OUT, exist_ok=True)
PRINT_W, PRINT_Y = 0.28, 0.062
NAVY_TEE = '#162C6B'


def rgba(p):
    return cv2.cvtColor(cv2.imread(p, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)


def save(name, img):
    cv2.imwrite(f'{OUT}/{name}.png', cv2.cvtColor(img, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_PNG_COMPRESSION, 9])


def crop(img, pad=6):
    ys, xs = np.where(img[..., 3] > 2)
    y0, y1, x0, x1 = max(0, ys.min() - pad), ys.max() + pad, max(0, xs.min() - pad), xs.max() + pad
    return img[y0:y1, x0:x1], (x0, y0)


def cutout(name, src, alpha, width):
    """Mascot: use the matte, pull the white studio background out of the edge pixels."""
    im = cv2.cvtColor(cv2.imread(src), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    a = np.load(alpha).astype(np.float32) / 255
    a = np.clip((a - 0.06) / 0.88, 0, 1)
    fg = np.where(a[..., None] > 0.02, (im - (1 - a[..., None])) / np.maximum(a[..., None], 0.02), im)
    edge = (a > 0.02) & (a < 0.995)                       # recolour the rim from the inside
    solid = (a >= 0.995).astype(np.float32); k = (31, 31)
    near = cv2.GaussianBlur(im * solid[..., None], k, 6) / np.maximum(cv2.GaussianBlur(solid, k, 6)[..., None], 1e-3)
    fg = np.where(edge[..., None], 0.25 * np.clip(fg, 0, 1) + 0.75 * near, im)
    out = np.dstack([np.clip(fg, 0, 1), a]); out[..., :3] *= a[..., None]
    h = int(round(width * out.shape[0] / out.shape[1])); out = cv2.resize(out, (width, h), interpolation=cv2.INTER_AREA)
    out[..., :3] /= np.maximum(out[..., 3:], 1e-4)
    img, _ = crop((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)); save(name, img); print(name, img.shape)


if __name__ == '__main__':
    only = set(sys.argv[2:])
    want = lambda n: not only or n in only
    if want('tees') or want('hero'):
        s = Shirt(f'{SC}/tee/final/shade.png', f'{SC}/tee/final/uv.npy')
    if want('tees'):
        for n, col in dict(sun='#FFC53A', sky='#7FC4F2', coral='#FF7A66', sage='#A9C3A6', white='#FBFAF6', pink='#FF9CC0', teal='#1FB7A8', orange='#FF8B2E', lilac='#B9A4F0').items():
            save('tee_' + n, crop(s.make(col, size=620))[0])
        for n, col, a, w, y in (('wildcats', '#F7F5EF', 'wildcats', 0.33, 0.085), ('mama', '#FFD9E6', 'mama', 0.27, 0.075), ('sunset', '#22232B', 'sunset', 0.30, 0.07), ('rodeo', '#F3E3C3', 'rodeo', 0.33, 0.095),
                                ('flower', '#B9A4F0', 'flower', 0.27, 0.07), ('star', '#F7F5EF', 'star', 0.27, 0.075), ('bolt', '#3B2C7A', 'bolt', 0.17, 0.06), ('cactus', '#FFE3A3', 'cactus', 0.19, 0.06), ('lucky', '#1E5B46', 'horseshoe', 0.25, 0.065)):
            save('tee_p_' + n, crop(s.make(col, art=rgba(f'{SC}/art/{a}.png'), art_w=w, art_y=y, size=820))[0])
    if want('hero'):
        full, (x0, y0) = crop(s.make(NAVY_TEE)); save('tee_navy', full); print('navy', full.shape)
        h, w = full.shape[:2]; st = {}
        for k in (0.0, 0.5, 1.0):
            st[k] = s.make(NAVY_TEE, art=art.howdy_array(k), art_w=PRINT_W, art_y=PRINT_Y)[y0:y0 + h, x0:x0 + w]
        save('tee_howdy', st[0.0])
        d = np.abs(st[1.0].astype(int) - st[0.0]).max(-1) > 6; ys, xs = np.where(d); b = (xs.min() - 6, ys.min() - 6, xs.max() + 7, ys.max() + 7)
        for i, k in enumerate((0.5, 1.0)): save(f'wink_{i + 1}', st[k][b[1]:b[3], b[0]:b[2]])
        m = Shirt(f'{SC}/tee/final/macro_shade.png', f'{SC}/tee/final/macro_uv.npy', norm=s.norm)
        cv2.imwrite(f'{OUT}/macro_howdy.png', cv2.cvtColor(m.make(NAVY_TEE, art=art.howdy_array(0.0), art_w=PRINT_W, art_y=PRINT_Y)[..., :3], cv2.COLOR_RGB2BGR), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        # where the print sits, in fractions of each picture, for the scenes that animate it
        ys, xs = np.where(~s.inside & (s.a > 0.99) & (np.abs(s.u) < 0.004) & (np.abs(s.v - PRINT_Y) < 0.004)); cx, cy = xs.mean() - x0, ys.mean() - y0
        ppm = 1500 / 0.86                                 # same camera scale formula as the close-up
        ys, xs = np.where(~m.inside & (np.abs(m.u) < 0.002) & (np.abs(m.v - PRINT_Y) < 0.002)); mx, my = xs.mean(), ys.mean(); H2, W2 = m.a.shape
        open(f'{OUT}/layout.py', 'w').write(f'# written by assets.py\nTEE_SIZE = ({w}, {h})\nPRINT_AT = ({cx / w:.5f}, {cy / h:.5f}, {ppm * PRINT_W / w:.5f})\nWINK_BOX = {tuple(int(v) for v in b)}\nMACRO_SIZE = ({W2}, {H2})\nMACRO_PRINT = ({mx / W2:.5f}, {my / H2:.5f}, {1200 / 0.3556 * PRINT_W / W2:.5f})\n')
        print(open(f'{OUT}/layout.py').read())
    if want('mascot'):
        cutout('mascot_main', f'{SC}/cut/mascot-cowboy-main_x4.png', f'{SC}/cut/mascot-cowboy-main_alpha.npy', 1500)
        cutout('mascot_run', f'{SC}/cut/mascot-cowboy-shipping_x4.png', f'{SC}/cut/mascot-cowboy-shipping_alpha.npy', 1700)
    if want('props'):
        for n, w in (('star', 420), ('star2', 420), ('tumbler', 900), ('mug', 800), ('platen', 1300)):
            im = rgba(f'{SC}/p3/{n}.png').astype(np.float32) / 255
            if n == 'mug':                               # livelier decal
                v = im[..., :3] ** 0.80 * 1.05; g = v.mean(-1, keepdims=True); im[..., :3] = np.clip(g + (v - g) * 1.45, 0, 1)
            im[..., :3] *= im[..., 3:]; im = cv2.resize(im, (w, w), interpolation=cv2.INTER_AREA); im[..., :3] /= np.maximum(im[..., 3:], 1e-4)
            save(n, crop((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8))[0])
        # the transfer seen from its adhesive side: mirrored white, colour only peeking out at the rim
        A = art.howdy_array(1.0, 1.0)[:, ::-1].astype(np.float32) / 255; al = A[..., 3]; core = cv2.erode(al, np.ones((9, 9))); core = cv2.GaussianBlur(core, (5, 5), 1.2)
        lum = (A[..., :3] * al[..., None]).mean(-1); ed = np.abs(cv2.Laplacian(cv2.GaussianBlur(lum, (7, 7), 2), cv2.CV_32F, ksize=3)); rng = np.random.default_rng(3)
        powder = cv2.GaussianBlur(rng.normal(0, 1, al.shape).astype(np.float32), (3, 3), 0.8) * 0.045
        wht = np.clip(0.985 - 0.55 * np.clip(ed, 0, 0.4) - np.maximum(powder, 0) - 0.05 * lum, 0, 1)[..., None] * np.array([1.0, 1.0, 1.0], np.float32)
        out = np.dstack([wht * core[..., None] + A[..., :3] * (1 - core[..., None]), al]); save('print_back', (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))
        hat = rgba(os.path.join(os.path.dirname(OUT), '..', 'assets', 'brand', 'hat.png')); hat[..., :3] = (255, 246, 230); save('hat_cream', hat)
        # a gang sheet: many designs packed on one film
        sh = np.zeros((900, 700, 4), np.float32); sh[...] = (0.93, 0.95, 0.99, 1.0)
        for f, x, y, w, r in (('hero', 28, 26, 300, 0), ('sunset', 352, 30, 150, 0), ('sunset', 520, 30, 150, 0), ('bolt', 356, 200, 120, 0), ('mama', 490, 205, 180, 0), ('star', 30, 370, 190, 0), ('wildcats', 240, 372, 250, 0), ('flower', 510, 372, 160, 0),
                              ('horseshoe', 246, 530, 190, 0), ('flower', 30, 570, 130, 0), ('cactus', 175, 560, 60, 0), ('rodeo', 456, 545, 215, 0), ('mama', 30, 715, 170, 0), ('star', 222, 730, 150, 0), ('bolt', 392, 725, 105, 0), ('sunset', 515, 705, 155, 0)):
            im = rgba(f'{SC}/art/{f}.png').astype(np.float32) / 255; im, _ = crop((im * 255).astype(np.uint8), 0); im = im.astype(np.float32) / 255; im[..., :3] *= im[..., 3:]
            im = cv2.resize(im, (w, int(im.shape[0] * w / im.shape[1])), interpolation=cv2.INTER_AREA); hh = min(im.shape[0], 896 - y); im = im[:hh]
            sh[y:y + hh, x:x + w, :3] = im[..., :3] + sh[y:y + hh, x:x + w, :3] * (1 - im[..., 3:])
        yy, xx = np.mgrid[0:900, 0:700]; edge = np.minimum(np.minimum(xx, 699 - xx), np.minimum(yy, 899 - yy)); sh[edge < 3, :3] = (0.80, 0.85, 0.93); sh[..., 3] = 1
        save('sheet', (np.clip(sh, 0, 1) * 255 + 0.5).astype(np.uint8))
        for n, f, w in (('logo', 'logo-full', 1500), ('wordmark', 'wordmark', 1400)):
            im = rgba(os.path.join(os.path.dirname(OUT), '..', 'assets', 'brand', f + '.png')).astype(np.float32) / 255; im[..., :3] *= im[..., 3:]
            im = cv2.resize(im, (w, int(im.shape[0] * w / im.shape[1])), interpolation=cv2.INTER_AREA); im[..., :3] /= np.maximum(im[..., 3:], 1e-4); save(n, (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8))

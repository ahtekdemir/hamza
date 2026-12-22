"""Turns the two Blender passes of tee3d.py into finished shirts.

    python tees.py WORKDIR            (expects WORKDIR/shade.png and WORKDIR/uv.npy, plus macro_*)

light map x fabric colour, with collar ribbing, seams and stitches drawn on the flat pattern, and
artwork laid on through the surface map so that it follows the folds.
"""
import sys

import cv2
import numpy as np
import skia

import tee3d
from engine import *

S = 2600                                                # pattern pixels per metre


def hexrgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)


def lin(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def to_px(p):
    return (p[0] + 0.5) * S, (0.5 - p[1]) * S


def curve(pts, mirror=False):
    p = skia.Path()
    for i, q in enumerate(pts):
        x, y = to_px((-q[0], q[1]) if mirror else q)
        p.moveTo(x, y) if i == 0 else p.lineTo(x, y)
    return p


def offset(pts, d):
    """Shift an open curve sideways by d metres (left of its direction)."""
    pts = np.asarray(pts, float)
    t = np.gradient(pts, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
    return pts + np.c_[-t[:, 1], t[:, 0]] * d


def detail_map(front=True):
    """Grey multiplier (1 = untouched) drawn on the flat pattern."""
    n = S
    surf = skia.Surface(n, n)
    c = surf.getCanvas()
    c.clear(skia.ColorWHITE)
    r = tee3d.half(front)
    k = S / 1000.0                                      # one millimetre
    dark = lambda a: skia.Color4f(0, 0, 0, a)

    def line(pts, w, a, dash=None, blur=0):
        for m in (False, True):
            p = skia.Paint(AntiAlias=True)
            p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w * k); p.setColor4f(dark(a))
            if dash:
                p.setPathEffect(skia.DashPathEffect.Make([d * k for d in dash], 0)); p.setStrokeCap(skia.Paint.kRound_Cap)
            if blur:
                p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur * k))
            c.drawPath(curve(pts, m), p)
    neck = r['neck']
    band = 0.021
    # collar ribs
    fine = tee3d.resample(neck, 0.0022)
    inner = offset(fine, -band)                         # into the fabric
    inner[0] = (0.0, fine[0][1] - band)
    for a, b in zip(fine, inner):
        for m in (False, True):
            p = skia.Paint(AntiAlias=True); p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(0.85 * k); p.setColor4f(dark(0.13))
            c.drawPath(curve([a, b], m), p)
    line(inner, 5.0, 0.20, blur=2.4)                    # seam shadow
    line(inner, 1.1, 0.34)
    line(offset(fine, -band - 0.0045), 0.8, 0.20, dash=(2.6, 1.6))
    line(offset(fine, -0.0008), 2.4, 0.16, blur=1.0)
    # sleeve and hem double stitch
    for run, d in (('cuff', -0.021), ('cuff', -0.0245), ('hem', -0.022), ('hem', -0.0255)):
        line(offset(tee3d.resample(r[run], 0.004), d), 0.8, 0.20, dash=(2.8, 1.7))
    for run in ('cuff', 'hem'):
        line(offset(tee3d.resample(r[run], 0.004), -0.0232), 6.0, 0.07, blur=2.6)
    # armhole seam
    arm = tee3d.bez(tee3d.SHOULDER, (0.212, 0.235), (0.222, 0.165), tee3d.ARMPIT, 60)
    line(arm, 9.0, 0.10, blur=4.0)
    line(arm, 1.1, 0.30)
    line(offset(arm, 0.0042), 0.8, 0.13, dash=(2.8, 1.7))
    a = surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., 0].astype(np.float32) / 255
    return a


def sample(tex, u, v):
    """Bilinear lookup of a pattern-space texture at pattern metres (u, v)."""
    return cv2.remap(tex, ((u + 0.5) * S).astype(np.float32), ((0.5 - v) * S).astype(np.float32), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_CONSTANT, borderValue=0)


class Shirt:
    def __init__(self, shade, uv, norm=None):
        im = cv2.imread(shade, cv2.IMREAD_UNCHANGED).astype(np.float32)
        im /= 65535 if im.max() > 255 else 255
        self.a = im[..., 3]
        light = lin(im[..., :3][..., ::-1]).mean(-1) / 0.8
        ex = np.load(uv)
        r, g, b = ex[..., 0], ex[..., 1], ex[..., 2]
        # half-covered pixels on the outline hold mixed coordinates: take them from the nearest clean pixel
        ok = cv2.erode(((self.a > 0.999) & (ex[..., 3] > 0.999)).astype(np.uint8), np.ones((3, 3), np.uint8))
        _, lab = cv2.distanceTransformWithLabels(1 - ok, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        yy, xx = np.nonzero(ok); my, mx = np.zeros(lab.max() + 1, np.int64), np.zeros(lab.max() + 1, np.int64); my[lab[yy, xx]], mx[lab[yy, xx]] = yy, xx
        near = (my[lab], mx[lab]); r, g, b, light = r[near], g[near], b[near], light[near]
        self.u, self.v, self.inside = r - 0.5, g - 0.5, b > 0.5
        chest = (np.abs(self.u) < 0.12) & (self.v > -0.12) & (self.v < 0.16) & ~self.inside & (self.a > 0.99)
        L = light / (norm or float(np.median(light[chest])))
        self.norm = norm or float(np.median(light[chest]))
        self.light = np.where(L > 1, 1 + 0.52 * (L - 1), L)       # keep highlights from changing hue
        d = sample(detail_map(True), self.u, self.v)
        back = sample(detail_map(False), self.u, self.v)
        self.detail = np.where(self.inside, back, d)

    def make(self, color, art=None, art_w=0.27, art_y=0.075, contrast=1.0, out=None, size=None, ink=0.98, shine=0.0):
        """color: '#rrggbb'. art: RGBA image path or array. art_w: metres wide. art_y: metres above centre."""
        base = lin(hexrgb(color))[None, None]
        L = self.light ** contrast
        lum = float(base.mean())
        # very dark cloth keeps some sheen so that folds stay readable
        sheen = 0.011 * (1 - min(1.0, lum / 0.25)) * (0.35 + 0.65 * base / max(1e-4, float(base.max())))
        det = self.detail ** (1.0 if lum > 0.2 else 1.35)
        rgbf = base * L[..., None] * det[..., None] + sheen * (L ** 2.0)[..., None]
        if art is not None:
            t = art if not isinstance(art, str) else cv2.cvtColor(cv2.imread(art, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)
            h, w = t.shape[:2]
            pw = art_w
            x = (self.u / pw + 0.5) * w
            y = ((art_y - self.v) / pw) * w + h / 2
            scale = (w / pw) / (S * 1.0)
            tex = t.astype(np.float32) / 255
            tex[..., :3] *= tex[..., 3:]
            # mip down to roughly the final pixel density
            du = np.abs(np.diff(self.u, axis=1)); du = np.median(du[(du > 1e-7) & (du < 0.01)])
            f = du * w / pw
            if f > 1.3:
                k = 1 / f * 1.15
                tex = cv2.resize(tex, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); x, y = x * k, y * k
            s = cv2.remap(tex, x.astype(np.float32), y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            s = np.clip(s, 0, 1)
            al = s[..., 3:] * (~self.inside)[..., None] * ink
            col = lin(np.clip(s[..., :3] / np.maximum(s[..., 3:], 1e-4), 0, 1))
            Lp = (0.12 + 0.88 * L)[..., None]            # ink sits on top: slightly flatter shading
            rgbf = rgbf * (1 - al) + (col * Lp + shine * np.maximum(L - 1, 0)[..., None]) * al
        o = np.clip(srgb(np.clip(rgbf, 0, 1)), 0, 1)
        res = np.dstack([o, self.a])
        if size:
            pm = res.copy(); pm[..., :3] *= pm[..., 3:]
            pm = cv2.resize(pm, (size, int(round(size * res.shape[0] / res.shape[1]))), interpolation=cv2.INTER_AREA)
            res = np.dstack([pm[..., :3] / np.maximum(pm[..., 3:], 1e-4), pm[..., 3]])
        img = (np.clip(res, 0, 1) * 255 + 0.5).astype(np.uint8)
        if out:
            cv2.imwrite(out, cv2.cvtColor(img, cv2.COLOR_RGBA2BGRA))
        return img


if __name__ == '__main__':
    wd = sys.argv[1]
    s = Shirt(f'{wd}/shade.png', f'{wd}/uv.npy')
    print('light', np.percentile(s.light[s.a > 0.9], [1, 25, 50, 75, 99]).round(2))
    art = sys.argv[2] if len(sys.argv) > 2 else None
    for n, col in (('navy', '#1B3170'), ('white', '#FBFAF6'), ('sun', '#FFC533'), ('red', '#E23A2E')):
        s.make(col, art=art if n in ('navy', 'white') else None, out=f'{wd}/tee_{n}.png')

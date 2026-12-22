"""Shared helpers for the scenes: text, pictures, reference easing curves."""
import math
import os

import numpy as np
import skia

import parts
from engine import *
from parts import *
from timeline import *

GOLD, GOLD_D, GOLD_L = rgb('#E3A33B'), rgb('#A5661A'), rgb('#FFDD94')
TEAL_D = rgb('#0B8F83')
TEAL = rgb('#12BFAE')
PIX = os.path.join(HERE, 'props')

# ---------------------------------------------------------------- reference curves (f = frames at 30 fps)


def F(t, t0):
    return (t - t0) * 30.0


def settle(f, k=0.30):
    """Offset left on the way in: 1 -> 0, no ease-in."""
    return math.exp(-k * f) if f > 0 else 1.0


def launch(f, cut, m=0.45):
    """0 -> 1 on the cut frame, accelerating."""
    return math.exp(m * (min(f, cut + 6) - cut))


def spr(f, hz=1.75, z=0.45):
    """Unit step of the reference's card spring, f in 30 fps frames."""
    if f <= 0:
        return 0.0
    wd = 2 * math.pi * hz / 30
    d = z * wd / math.sqrt(1 - z * z)
    return 1 - math.exp(-d * f) * (math.cos(wd * f) + d / wd * math.sin(wd * f))


def keys(x, pts):
    """Smooth keyframes: pts = [(x, value)], eased with zero slope at every key."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, v0), (x1, v1) in zip(pts, pts[1:]):
        if x < x1:
            return lerp(v0, v1, smooth((x - x0) / (x1 - x0)))
    return pts[-1][1]


LAND_F = 4.5                                             # frames from the start of drop_word to contact


def drop_word(f):
    """The reference's bounciest move, in units of H above (-) or below (+) rest."""
    if f < 0:
        return -0.40
    if f < 5:
        return lerp(-0.40, 0.030, pow_out(f / 5, 1.8))
    return keys(f, [(5, 0.030), (12, -0.032), (25, 0.0)])


CAM_PUSH = bezier(.37, .18, .11, .85)
CAM_PAN = bezier(.74, .09, .11, .97)
CIRCLE = bezier(.77, .03, .7, .52)
ICON = bezier(.45, .12, .83, .87)
PATHLINE = bezier(.43, .16, .88, 1)
RISE = bezier(.31, .38, 0, .94)
TILT = bezier(.3, .82, .16, 1)

# ---------------------------------------------------------------- text
IDOT_R = {}


def T(text, width=None, size=None, track=-0.055, font=TITLE, align='center', lh=0.90):
    if width:
        size = fit_size(font, text, width, track)
    return face(font).layout(text, size, track, align, lh)


def put(c, L, x, y, paint):
    c.save(); c.translate(x, y); c.drawPath(L.path, paint); c.restore()


def idot(L, n=0):
    """Centre (x, y) and radius of the missing dot of the n-th dotless i in a layout."""
    g = [g for g in L.glyphs if g.ch == '\u0131'][n]
    if L.size not in IDOT_R:
        a = face(TITLE).layout('i', L.size); b = face(TITLE).layout('\u0131', L.size)
        top = -a.bounds.top(); w = b.bounds.width()
        IDOT_R[L.size] = (top - w * 0.58, w * 0.60)
    y, r = IDOT_R[L.size]
    return g.x + g.cx, g.y - y, r


def letters(c, L, x, y, paint_fn, fn):
    """Draw each glyph through fn(i, glyph) -> (dx, dy, rot, scale, alpha) or None to skip."""
    for g in L.glyphs:
        r = fn(g.i, g)
        if r is None or r[4] <= 0.003:
            continue
        dx, dy, rot, s, a = r
        c.save(); c.translate(x + g.x + g.cx + dx, y + g.y + dy)
        if rot: c.rotate(rot)
        if s != 1: c.scale(s, s)
        c.translate(-g.cx, 0)
        c.drawPath(g.path, paint_fn(g, a)); c.restore()


# ---------------------------------------------------------------- pictures
_px = {}


def pic(name):
    """Image from props/, by bare name."""
    if name not in _px:
        for ext in ('.png', '.webp', '.jpg'):
            p = os.path.join(PIX, name + ext)
            if os.path.exists(p):
                _px[name] = image(p); break
        else:
            raise FileNotFoundError(name)
    return _px[name]


_sh = {}


def shadow_of(name, blur=0.035):
    """A blurred black silhouette of a picture, cached at quarter size."""
    if name not in _sh:
        im = pic(name); w = 300; k = w / im.width(); h = int(im.height() * k); pad = int(w * blur * 4) + 4
        s = skia.Surface(w + 2 * pad, h + 2 * pad); cc = s.getCanvas()
        p = skia.Paint(AntiAlias=True)
        p.setColorFilter(skia.ColorFilters.Blend(INK.toColor(), skia.BlendMode.kSrcIn))
        p.setImageFilter(skia.ImageFilters.Blur(w * blur, w * blur))
        cc.drawImageRect(im, skia.Rect.MakeXYWH(pad, pad, w, h), HQ, p)
        _sh[name] = (s.makeImageSnapshot(), pad / w)
    return _sh[name]


def item(c, name, x, y, w, rot=0.0, a=1.0, sx=1.0, sy=1.0, shadow=0.0, sdx=0.0, sdy=0.05, blur=0.035, ax=0.5, ay=0.5):
    """A picture with an optional soft drop shadow. x, y is its anchor, w its width in px."""
    im = pic(name)
    if shadow > 0.004:
        s, pad = shadow_of(name, blur)
        ww = w * (1 + 2 * pad); h = im.height() * w / im.width()
        c.save(); c.translate(x + sdx * w, y + sdy * w)
        if rot: c.rotate(rot)
        c.scale(sx, sy); c.translate((0.5 - ax) * w, (0.5 - ay) * h)
        p = skia.Paint(AntiAlias=True); p.setAlphaf(shadow * a)
        k = ww / s.width(); c.scale(k, k); c.drawImage(s, -s.width() / 2, -s.height() / 2, LINEAR, p); c.restore()
    draw_image(c, im, x, y, w, rot, a, sx, sy, ax, ay)


def bg(c, col):
    c.drawRect(skia.Rect.MakeLTRB(-W, -H, 2 * W, 2 * H), fill(col))


def shine_band(L, u, base, light, spread=0.16):
    """Horizontal gradient with a soft light band whose centre crawls from u=0 (left) to 1 (right)."""
    x0, x1 = L.bounds.left(), L.bounds.right(); m = lerp(-0.2, 1.2, u)
    ps = [clamp(m - spread), clamp(m), clamp(m + spread)]
    ps = [ps[0], max(ps[1], ps[0] + 1e-4), max(ps[2], ps[1] + 2e-4)]
    return lin_grad((x0, 0), (x1, 0), [base, light, base], ps)


def sparkle(c, x, y, r, a=1.0, rot=0.0, col=WHITE, inner=0.16):
    """Four-point twinkle."""
    if r <= 0.2 or a <= 0.01: return
    p = skia.Path()
    for i in range(4):
        t0 = math.radians(rot + i * 90); t1 = math.radians(rot + i * 90 + 45); t2 = math.radians(rot + i * 90 + 90)
        P = lambda t, q: (x + math.cos(t) * q, y + math.sin(t) * q)
        if i == 0: p.moveTo(*P(t0, r))
        p.quadTo(*P(t1, r * inner), *P(t2, r))
    p.close(); c.drawPath(p, fill(col, a))

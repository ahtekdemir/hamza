"""2D typography: printer captions (scene 3) and the end card (scene 6). Vector-drawn, sub-frame motion blur, spring physics."""
import os, sys, math
import numpy as np
import skia
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path[:0] = [ROOT, os.path.join(ROOT, 'art')]
import cues as C
from artlib import text_path, place, fill, stroke, col, star, poly, RED, DEEP, WHITE, BLACK
W, H = 1080, 1920
def pr(t, a, b): return min(1, max(0, (t - a) / (b - a)))
def oc(x): return 1 - (1 - x) ** 3
def ic(x): return x ** 3
def ease(x): return x * x * (3 - 2 * x)
def ring(t, f=4.0, d=.3): return 0 if t <= 0 else math.exp(-d * 2 * math.pi * f * t) * math.sin(2 * math.pi * f * math.sqrt(1 - d * d) * t)
def white_logo(name):
    from PIL import Image
    a = np.asarray(Image.open(os.path.join(ROOT, '..', 'assets', 'brand', name + '.png')).convert('RGBA'))[..., 3]; ys, xs = np.where(a > 8); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; im = np.zeros(a.shape + (4,), np.uint8); im[..., :3] = np.array([0xFA, 0xFA, 0xF8]); im[..., 3] = a
    return skia.Image.fromarray(im, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType) if hasattr(skia.Image, 'fromarray') else None
_c = {}
def tp(s, font, w=None, h=None, x=None, y=0, tr=0, left=None):
    """Cached text outline: ink fitted to width w (or cap height h), centred at x or left-aligned at `left`, vertically centred on y."""
    k = (s, font, w, h, x, y, tr, left)
    if k not in _c:
        p, _ = text_path(s, font, 300, tr); b = p.computeTightBounds(); sc = w / b.width() if w else h / b.height(); cx = x if left is None else left + b.width() * sc / 2; _c[k] = place(p, cx, y, w=b.width() * sc)
    return _c[k]
SMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)

# ------------------------------------------------------------------ scene 3 captions
L, Y1, Y2, CH = 84, 402, 660, 218     # left margin, line centres, cap height -> inside the Reels safe area
def pair(a, b): return tp(a, 'anton-400', h=CH, left=L, y=Y1), tp(b, 'anton-400', h=CH, left=L, y=Y2)
def caption(cv, t):
    for i, (_, t0) in enumerate(C.WORDS3):
        t1 = C.WORDS3[i + 1][1] - .12 if i < 2 else 6.98
        if not (t0 - .20 <= t < t1): continue
        out = ic(pr(t, t1 - .10, t1)); cv.save(); cv.translate(0, -150 * out); al = 1 - out
        if i == 0:      # ink plates slide into register: C + M + Y resolve to white
            k = 1 - oc(pr(t, t0 - .10, t0 + .16)); a = pr(t, t0 - .10, t0 - .02) * al; cv.saveLayer(None, None)
            for j, (c, dx, dy) in enumerate((('#00FFFF', -1, .25), ('#FF00FF', 1, -.35), ('#FFFF00', .15, 1))):
                p = skia.Paint(AntiAlias=True, Color=skia.Color(*[int(int(c[q:q + 2], 16) * .5 + .5) for q in (1, 3, 5)], 255), BlendMode=skia.BlendMode.kPlus); ln = pair('VIBRANT', 'COLOR.')
                for n, q in enumerate(ln): cv.save(); cv.translate(dx * 130 * k * (1 if n == 0 else -1), dy * 60 * k); cv.drawPath(q, p); cv.restore()
            cv.restore()
        elif i == 1:    # racks into focus, then a hairline measures the edge
            k = ic(1 - pr(t, t0 - .13, t0 + .01)); p = fill(WHITE, al * pr(t, t0 - .13, t0 - .05)); sg = 46 * k
            if sg > .3: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sg))
            z = 1 + .10 * k; cv.save(); cv.translate(L, 531); cv.scale(z, z); cv.translate(-L, -531); [cv.drawPath(q, p) for q in pair('SHARP', 'DETAIL.')]; cv.restore()
            m = oc(pr(t, t0 + .02, t0 + .26)); x1 = pair('SHARP', 'DETAIL.')[1].getBounds().right(); y = 806; cv.drawLine(L, y, L + (x1 - L) * m, y, stroke(RED, 7, al, 'butt'))
            for xx in (L, L + (x1 - L) * m): cv.drawLine(xx, y - 17, xx, y + 17, stroke(RED, 7, al, 'butt'))
        else:           # stamped: PRESS lands like a platen
            k = 1 - ic(pr(t, t0 - .11, t0)); b = ring(t - t0, 6, .28); a_, b_ = pair('READY TO', 'PRESS.'); al2 = al * pr(t, t0 - .11, t0 - .05)
            cv.save(); cv.translate(L + 300, 531); z = 1 + .75 * k - .035 * b; cv.scale(z, z); cv.translate(-L - 300, -531); cv.drawPath(a_, fill(WHITE, al2)); bb = b_.getBounds(); cv.drawRect(skia.Rect(bb.left() - 24, bb.top() - 22, bb.right() + 26, bb.bottom() + 22), fill(RED, al2)); cv.drawPath(b_, fill(WHITE, al2)); cv.restore()
        cv.restore()

# ------------------------------------------------------------------ scene 6 end card
def endcard(cv, t, zoom=1.0):
    if t < C.LOGO - .12: return
    a = 1.0 if t < C.OUT else 1 - pr(t, C.OUT + .01, C.OUT + .12); cv.save(); cv.translate(540, 780); cv.scale(zoom, zoom); cv.translate(-540, -780); P = skia.Paint(AntiAlias=True, Alphaf=a)
    if 'hat' not in _c: _c['hat'], _c['wm'] = white_logo('hat'), white_logo('wordmark')
    drift = 1 + .012 * pr(t, C.LOGO, C.OUT); cv.translate(540, 780); cv.scale(drift, drift); cv.translate(-540, -780)
    k = 1 - ic(pr(t, C.LOGO - .11, C.LOGO)); b = ring(t - C.LOGO, 4.6, .3); im = _c['hat']; w = 452; h = w * im.height() / im.width(); z = 1 + 1.1 * k - .05 * b; cv.save(); cv.translate(540, 274 + h / 2); cv.scale(z, z); cv.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), SMP, skia.Paint(AntiAlias=True, Alphaf=a * pr(t, C.LOGO - .11, C.LOGO - .06))); cv.restore()
    im = _c['wm']; w = 900; h = w * im.height() / im.width(); y = 500; k = 1 - oc(pr(t, C.WORDMARK - .10, C.WORDMARK + .12))
    if t > C.WORDMARK - .10: cv.save(); cv.clipRect(skia.Rect(0, y - 6, W, y + h + 6)); cv.translate(0, (h + 20) * k - 5 * ring(t - C.WORDMARK - .1, 4, .35)); cv.drawImageRect(im, skia.Rect(540 - w / 2, y, 540 + w / 2, y + h), SMP, P); cv.restore()
    y0 = y + h + 46; bh = 176                                                          # the call to action: biggest, brightest object on the card
    if t > C.URL - .14:
        k = oc(pr(t, C.URL - .14, C.URL + .02)); pulse = 1 + .028 * ring(t - C.URL, 3.6, .3) + .030 * ring(t - 14.0, 3.0, .32); cv.save(); cv.translate(540, y0 + bh / 2); cv.scale(pulse, pulse); cv.translate(-540, -y0 - bh / 2); bw = 936 * k; r = skia.Rect(540 - bw / 2, y0, 540 + bw / 2, y0 + bh); cv.drawRect(r, fill('#FFFFFF', a)); cv.save(); cv.clipRect(r)
        k2 = 1 - oc(pr(t, C.URL - .05, C.URL + .16)); cv.save(); cv.translate(0, 150 * k2); cv.drawPath(tp('CowboyDTF.com', 'anton-400', w=822, x=540, y=y0 + bh / 2 + 2, tr=5), fill(RED, a)); cv.restore()
        s = pr(t, 13.98, 14.30)
        if 0 < s < 1: x = 20 + 1140 * ease(s); cv.drawPath(poly([(x - 60, y0), (x + 30, y0), (x - 20, y0 + bh), (x - 110, y0 + bh)]), fill('#FFD9DB', .75 * a))
        cv.restore(); cv.restore()
    yl = y0 + bh + 72
    for i, (s, t0) in enumerate(zip(('Same-Day Printing', '24/7 Pickup Box', 'Arlington, TX'), C.LINES)):
        if t < t0 - .08: continue
        k = 1 - oc(pr(t, t0 - .08, t0 + .16)); yy = yl + i * 78; cv.save(); cv.clipRect(skia.Rect(0, yy - 40, W, yy + 42)); cv.translate(0, 84 * k); p = tp(s, 'inter-800', h=None, w=[530, 474, 378][i], x=540, y=yy); cv.drawPath(p, fill(WHITE, a)); bb = p.getBounds()
        for sx in (bb.left() - 44, bb.right() + 44): cv.drawPath(star(sx, yy, 13), fill(WHITE, a))
        cv.restore()
    cv.restore()

def layer(t, zoom=None, sub=8, shutter=.6):
    """Premultiplied RGBA float layer for frame time t, averaged over the shutter."""
    active = (4.5 <= t < 7.0) or t >= C.LOGO - .15
    if not active: return None
    acc = np.zeros((H, W, 4), np.float32); busy = any(abs(t - q) < .32 for q in [w[1] for w in C.WORDS3] + [5.34, 6.09, 6.93, C.LOGO, C.WORDMARK, C.URL, 14.0, 14.15] + C.LINES) or t > C.OUT - .02; n = sub if busy else 1
    for i in range(n):
        tt = t + (i / n - .5 + .5 / n) * shutter / 60; s = skia.Surface(W, H); cv = s.getCanvas(); cv.clear(0)
        if t < 8: caption(cv, tt)
        else: endcard(cv, tt, zoom(tt) if zoom else 1.0)
        q = s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32) / 255; q[..., :3] *= q[..., 3:]; acc += q
    return acc / n

if __name__ == '__main__':       # quick look: overlay.py out.png t1 t2 ...
    import cv2
    ims = []
    for q in sys.argv[2:]:
        t = float(q); bg = np.full((H, W, 3), (.12, .12, .13) if t < 8 else (225 / 255, 6 / 255, 19 / 255), np.float32); l = layer(t); bg = bg if l is None else bg * (1 - l[..., 3:]) + l[..., :3]; ims.append(cv2.resize((bg[..., ::-1] * 255).clip(0, 255).astype(np.uint8), (324, 576), interpolation=cv2.INTER_AREA))
    cv2.imwrite(sys.argv[1], np.hstack(ims))

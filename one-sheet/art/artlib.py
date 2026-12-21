"""Small vector-drawing helper on top of skia-python. Units: 1 = 1/100 inch (950 x 900 = 9.5 x 9 in)."""
import math, os, random
import skia
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', 'fonts')
W, H = 950, 900
RED, DEEP, WHITE, BLACK, SILVER = '#E10613', '#A3000B', '#FAFAF8', '#111111', '#D9D9D9'

def col(c, a=1.0):
    c = c.lstrip('#')
    return skia.Color(int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), int(255 * a))

def fill(c, a=1.0, blend=None):
    p = skia.Paint(AntiAlias=True, Color=col(c, a))
    if blend: p.setBlendMode(blend)
    return p

def stroke(c, w, a=1.0, cap='round', join='round'):
    return skia.Paint(AntiAlias=True, Color=col(c, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
        StrokeCap={'round': skia.Paint.kRound_Cap, 'butt': skia.Paint.kButt_Cap}[cap],
        StrokeJoin={'round': skia.Paint.kRound_Join, 'miter': skia.Paint.kMiter_Join}[join])

ERASE = skia.BlendMode.kClear

_tf = {}
def font(name, size):
    if name not in _tf: _tf[name] = skia.Typeface.MakeFromFile(os.path.join(FONTS, name + '.ttf'))
    f = skia.Font(_tf[name], size); f.setEdging(skia.Font.Edging.kAntiAlias); f.setSubpixel(True); return f

def smooth(pts, closed=True, k=1/6):
    """Catmull-Rom through pts. A third truthy item marks a hard corner."""
    n = len(pts); P = [(p[0], p[1]) for p in pts]; C = [len(p) > 2 and bool(p[2]) for p in pts]
    path = skia.Path(); path.moveTo(*P[0])
    segs = n if closed else n - 1
    def g(i): return P[i % n] if closed else P[max(0, min(n - 1, i))]
    for i in range(segs):
        p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2)
        c1 = p1 if C[i % n] else (p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k)
        c2 = p2 if C[(i + 1) % n] else (p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k)
        path.cubicTo(*c1, *c2, *p2)
    if closed: path.close()
    return path

def poly(pts, closed=True):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    if closed: p.close()
    return p

def union(*paths):
    r = paths[0]
    for p in paths[1:]: r = skia.Op(r, p, skia.PathOp.kUnion_PathOp)
    return r
def inter(a, b): return skia.Op(a, b, skia.PathOp.kIntersect_PathOp)
def diff(a, b): return skia.Op(a, b, skia.PathOp.kDifference_PathOp)

def text_path(s, fname, size, tracking=0):
    """Outline of a single line; origin at baseline-left. Returns (path, advance width)."""
    f = font(fname, size); g = f.textToGlyphs(s); ws = f.getWidths(g); out = skia.Path(); x = 0
    for gid, w in zip(g, ws):
        q = f.getPath(gid)
        if q: out.addPath(q, x, 0)
        x += w + tracking
    return out, x - tracking

def place(path, cx=None, cy=None, w=None, h=None, stretch=False):
    """Centre path on (cx,cy) by ink bounds, optionally fitted to w (or w x h when stretch)."""
    b = path.computeTightBounds(); sx = sy = 1
    if w: sx = sy = w / b.width()
    if h: sy = h / b.height()
    if h and not stretch: sx = sy
    if stretch and w: sx = w / b.width()
    m = skia.Matrix(); m.setTranslate(cx, cy); m.preScale(sx, sy); m.preTranslate(-b.centerX(), -b.centerY())
    q = skia.Path(); path.transform(m, q); return q

def warp(path, fn, step=5):
    """Resample the outline and push every point through fn(x,y)."""
    out = skia.Path()
    pm = skia.PathMeasure(path, False)
    while True:
        L = pm.getLength()
        if L > 0:
            n = max(6, int(L / step)); first = True
            for i in range(n):
                pos, _ = pm.getPosTan(L * i / n)
                q = fn(pos.x(), pos.y())
                if first: out.moveTo(*q); first = False
                else: out.lineTo(*q)
            out.close()
        if not pm.nextContour(): break
    out.setFillType(path.getFillType()); return out

def arc_text(cv, s, fname, size, cx, cy, r, mid_deg, paint, tracking=0, inside=False):
    """Text centred on angle mid_deg (0 = top) of a circle. inside=True reads along the bottom."""
    f = font(fname, size); g = f.textToGlyphs(s); ws = f.getWidths(g)
    total = sum(ws) + tracking * (len(ws) - 1); a = -total / 2
    for gid, w in zip(g, ws):
        mid = a + w / 2; ang = mid / r
        q = f.getPath(gid)
        if q:
            cv.save(); cv.translate(cx, cy)
            if inside: cv.rotate(mid_deg - math.degrees(ang)); cv.translate(-w / 2, r)
            else: cv.rotate(mid_deg + math.degrees(ang)); cv.translate(-w / 2, -r)
            cv.drawPath(q, paint); cv.restore()
        a += w + tracking

def star(cx, cy, r, r2=None, n=5, rot=-90):
    r2 = r2 or r * 0.382; pts = []
    for i in range(2 * n):
        a = math.radians(rot + i * 180 / n); q = r if i % 2 == 0 else r2
        pts.append((cx + q * math.cos(a), cy + q * math.sin(a)))
    return poly(pts)

def circle(cx, cy, r):
    p = skia.Path(); p.addCircle(cx, cy, r); return p

def render(draw, path, scale=3):
    s = skia.Surface(int(W * scale), int(H * scale)); cv = s.getCanvas(); cv.clear(0); cv.scale(scale, scale)
    draw(cv); s.makeImageSnapshot().save(path, skia.kPNG)

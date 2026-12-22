"""Small deterministic 2D/2.5D motion engine on top of Skia.

Every frame is a pure function of time, so frames can be rendered in any order
and by any number of processes. Motion blur is real: each frame averages many
sub-frame renders over the shutter interval, in (gamma 2.0) linear light, and
keeps adding samples until the picture stops changing.
"""
import math, os
import numpy as np
import cv2
import skia
import uharfbuzz as hb

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- easing

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def lerp(a, b, u):
    return a + (b - a) * u

def prog(t, t0, dur):
    """0..1 progress of t through [t0, t0+dur], clamped."""
    return clamp((t - t0) / dur) if dur > 0 else float(t >= t0)

def expo_out(u):
    u = clamp(u)
    return 1.0 if u >= 1 else (1 - 2 ** (-10 * u)) / (1 - 2 ** -10)

def pow_out(u, p=3.0):
    return 1 - (1 - clamp(u)) ** p

def pow_in(u, p=3.0):
    return clamp(u) ** p

def smooth(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)

def back_out(u, s=1.6):
    u = clamp(u) - 1
    return u * u * ((s + 1) * u + s) + 1

def spring(t, freq=2.4, damp=0.42):
    """Unit step response of a damped spring. t in seconds, freq in Hz."""
    if t <= 0:
        return 0.0
    w = 2 * math.pi * freq
    if damp >= 1:
        return 1 - math.exp(-w * t) * (1 + w * t)
    wd = w * math.sqrt(1 - damp * damp)
    return 1 - math.exp(-damp * w * t) * (math.cos(wd * t) + damp * w / wd * math.sin(wd * t))

def bezier(x1, y1, x2, y2):
    """CSS cubic-bezier easing."""
    def f(u):
        u = clamp(u)
        if u in (0.0, 1.0):
            return u
        lo, hi = 0.0, 1.0
        for _ in range(26):
            m = (lo + hi) / 2
            x = 3 * (1 - m) ** 2 * m * x1 + 3 * (1 - m) * m * m * x2 + m ** 3
            if x < u: lo = m
            else: hi = m
        m = (lo + hi) / 2
        return 3 * (1 - m) ** 2 * m * y1 + 3 * (1 - m) * m * m * y2 + m ** 3
    return f

def noise1(x, seed=0.0):
    """Smooth, cheap, periodic-free wobble in about -1..1."""
    return (math.sin(x * 1.0 + seed * 12.9898) * 0.5
            + math.sin(x * 2.17 + seed * 78.233) * 0.3
            + math.sin(x * 3.71 + seed * 37.719) * 0.2)

# ---------------------------------------------------------------- colour

def rgb(hexstr, a=1.0):
    h = hexstr.lstrip('#')
    return skia.Color4f(int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

def mix(c1, c2, u):
    return skia.Color4f(*(lerp(a, b, u) for a, b in zip((c1.fR, c1.fG, c1.fB, c1.fA), (c2.fR, c2.fG, c2.fB, c2.fA))))

def alpha(c, a):
    return skia.Color4f(c.fR, c.fG, c.fB, c.fA * a)

def fill(c, a=1.0, **kw):
    p = skia.Paint(AntiAlias=True, **kw)
    p.setColor4f(alpha(c, a) if a != 1.0 else c)
    return p

def stroke(c, w, a=1.0, cap=skia.Paint.kButt_Cap, join=skia.Paint.kRound_Join, **kw):
    p = fill(c, a, **kw)
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(w); p.setStrokeCap(cap); p.setStrokeJoin(join)
    return p

def lin_grad(p0, p1, colors, pos=None):
    return skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)], [c.toColor() for c in colors], pos)

def rad_grad(center, r, colors, pos=None):
    return skia.GradientShader.MakeRadial(skia.Point(*center), r, [c.toColor() for c in colors], pos)

# ---------------------------------------------------------------- text

class Glyph:
    __slots__ = ('path', 'x', 'y', 'adv', 'ch', 'word', 'line', 'i', 'cx', 'w')

class Layout:
    """Positioned glyph outlines. Origin: horizontal centre, first baseline."""
    def __init__(self, glyphs, width, lines, size, lh, cap, xh):
        self.glyphs, self.width, self.lines, self.size, self.lh, self.cap, self.xh = glyphs, width, lines, size, lh, cap, xh
        self.path = skia.Path()
        for g in glyphs:
            self.path.addPath(g.path, g.x, g.y)
        self.bounds = self.path.computeTightBounds() if glyphs else skia.Rect.MakeEmpty()
        self.nwords = 1 + max((g.word for g in glyphs), default=-1)

    def words(self):
        out = {}
        for g in self.glyphs: out.setdefault(g.word, []).append(g)
        return [out[k] for k in sorted(out)]

class Face:
    _cache = {}
    def __init__(self, name):
        path = name if os.path.isabs(name) else os.path.join(HERE, 'fonts', name)
        self.tf = skia.Typeface.MakeFromFile(path)
        blob = hb.Blob.from_file_path(path)
        self.face = hb.Face(blob); self.hb = hb.Font(self.face)
        self.upem = self.face.upem
        self.f = skia.Font(self.tf, self.upem); self.f.setHinting(skia.FontHinting.kNone); self.f.setSubpixel(True); self.f.setLinearMetrics(True)
        m = self.f.getMetrics()
        self.cap, self.xh = abs(m.fCapHeight) / self.upem, abs(m.fXHeight) / self.upem

    def layout(self, text, size, track=-0.045, align='center', lh=0.98):
        key = (id(self), text, size, track, align, lh)
        if key in Face._cache: return Face._cache[key]
        k = size / self.upem
        lines, glyphs, wi, gi = text.split('\n'), [], 0, 0
        widths = []
        for li, line in enumerate(lines):
            buf = hb.Buffer(); buf.add_str(line); buf.guess_segment_properties()
            hb.shape(self.hb, buf, {'kern': True, 'liga': False, 'calt': False})
            x, row = 0.0, []
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
                ch = line[info.cluster]
                adv = pos.x_advance * k + track * size
                if ch == ' ':
                    x += adv; wi += 1; continue
                p = self.f.getPath(info.codepoint) or skia.Path()
                p = skia.Path(p); p.transform(skia.Matrix.Scale(k, k))
                g = Glyph(); g.path, g.x, g.y, g.adv, g.ch, g.word, g.line, g.i = p, x + pos.x_offset * k, li * lh * size, adv, ch, wi, li, gi
                bb = p.getBounds(); g.w = bb.width(); g.cx = bb.centerX()
                gi += 1; row.append(g); x += adv
            wi += 1
            wd = x - track * size
            widths.append(wd)
            off = {'center': -wd / 2, 'left': 0, 'right': -wd}[align]
            for g in row: g.x += off
            glyphs += row
        L = Layout(glyphs, max(widths), len(lines), size, lh, self.cap * size, self.xh * size)
        Face._cache[key] = L
        return L

_faces = {}
def face(name):
    if name not in _faces: _faces[name] = Face(name)
    return _faces[name]

def fit_size(name, text, width, track=-0.045):
    """Font size at which the widest line of text is exactly `width` px."""
    return 100 * width / face(name).layout(text, 100, track).width

# ---------------------------------------------------------------- 3D helper

def persp(cx, cy, rx=0.0, ry=0.0, rz=0.0, s=1.0, d=2600.0, z=0.0):
    """Matrix that places a flat, origin-centred plane in space. Degrees."""
    ax, ay, az = (math.radians(v) for v in (rx, ry, rz))
    X = np.array([[1, 0, 0, 0], [0, math.cos(ax), -math.sin(ax), 0], [0, math.sin(ax), math.cos(ax), 0], [0, 0, 0, 1]], float)
    Y = np.array([[math.cos(ay), 0, math.sin(ay), 0], [0, 1, 0, 0], [-math.sin(ay), 0, math.cos(ay), 0], [0, 0, 0, 1]], float)
    Z = np.array([[math.cos(az), -math.sin(az), 0, 0], [math.sin(az), math.cos(az), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)
    S = np.diag([s, s, s, 1.0])
    P = np.eye(4); P[3, 2] = -1.0 / d
    T = np.eye(4); T[0, 3], T[1, 3] = cx, cy
    Tz = np.eye(4); Tz[2, 3] = z
    return T @ P @ Z @ X @ Y @ S @ Tz

def concat(canvas, M):
    """Apply a 4x4 numpy matrix (acting on z = 0 points) to the canvas."""
    m = skia.Matrix()
    m.setAll(M[0, 0], M[0, 1], M[0, 3], M[1, 0], M[1, 1], M[1, 3], M[3, 0], M[3, 1], M[3, 3])
    canvas.concat(m)

# ---------------------------------------------------------------- paths

def smooth_closed(pts):
    """Closed Catmull-Rom spline through pts as cubic beziers."""
    n = len(pts); b = skia.PathBuilder(); b.moveTo(*pts[0])
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        b.cubicTo(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6,
                  p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1])
    b.close()
    return b.detach()

def smooth_open(pts, b=None, move=True):
    b = b or skia.PathBuilder(); n = len(pts)
    if move: b.moveTo(*pts[0])
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        b.cubicTo(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6,
                  p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1])
    return b

_pm = {}
def trim(path, a, b, key=None):
    """Sub-path between fractions a and b of the total length."""
    if key is not None and key in _pm: pm, L = _pm[key]
    else:
        pm = skia.PathMeasure(path, False); L = pm.getLength()
        if key is not None: _pm[key] = (pm, L)
    out = skia.Path()
    if b > a: pm.getSegment(a * L, b * L, out, True)
    return out

# ---------------------------------------------------------------- images

_img = {}
def image(path):
    if path not in _img:
        p = path if os.path.isabs(path) else os.path.join(HERE, path)
        im = skia.Image.open(p) if hasattr(skia.Image, 'open') else skia.Image.MakeFromEncoded(skia.Data.MakeFromFileName(p))
        _img[path] = im.makeRasterImage().withDefaultMipmaps() if hasattr(im, 'withDefaultMipmaps') else im
    return _img[path]

HQ = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
LINEAR = skia.SamplingOptions(skia.FilterMode.kLinear)

_half = {}

def smaller(im, k):
    """Pre-shrunk copy for a drawing scale k: sharper and faster than mipmaps, and works under perspective."""
    while k < 0.6 and im.width() > 40:
        key = im.uniqueID()
        if key not in _half:
            s = skia.Surface(max(1, im.width() // 2), max(1, im.height() // 2)); cc = s.getCanvas(); cc.clear(0)
            cc.drawImageRect(im, skia.Rect.MakeWH(s.width(), s.height()), HQ, skia.Paint(AntiAlias=True))
            _half[key] = (im, s.makeImageSnapshot().withDefaultMipmaps())
        im = _half[key][1]; k *= 2
    return im

def draw_image(c, im, cx, cy, w, rot=0.0, a=1.0, sx=1.0, sy=1.0, ax=0.5, ay=0.5, paint=None):
    """Draw an image with its anchor (ax, ay in 0..1) at (cx, cy), w px wide."""
    m = c.getTotalMatrix(); p, q = m.mapXY(cx, cy), m.mapXY(cx + 1, cy)
    im = smaller(im, w * max(abs(sx), abs(sy)) * math.hypot(q.x() - p.x(), q.y() - p.y()) / im.width())
    k = w / im.width()
    c.save(); c.translate(cx, cy)
    if rot: c.rotate(rot)
    c.scale(k * sx, k * sy)
    p = paint or skia.Paint(AntiAlias=True)
    if a != 1.0: p.setAlphaf(a)
    c.drawImage(im, -im.width() * ax, -im.height() * ay, LINEAR, p)
    c.restore()

# ---------------------------------------------------------------- renderer

class Renderer:
    """Averages sub-frames of draw(canvas, time) with adaptive sampling."""
    def __init__(self, draw, scale=1.0):
        self.draw, self.scale = draw, scale
        self.w, self.h = int(round(W * scale)), int(round(H * scale))
        self.buf = np.zeros((self.h, self.w, 4), np.uint8)
        self.surf = skia.Surface(self.buf); self.c = self.surf.getCanvas()
        cv2.setNumThreads(1)

    def raw(self, t):
        c = self.c; c.save(); c.clear(skia.ColorWHITE); c.scale(self.scale, self.scale)
        self.draw(c, t); c.restore()
        return self.buf

    def frame(self, t, shutter=1 / 60, nmin=8, nmax=64, tol=3.0):
        if nmax <= 1:
            return self.raw(t)[..., :3].copy()
        first = self.raw(t).copy()
        last = self.raw(t + shutter * (1 - 1 / 64))
        if not cv2.absdiff(first, last).any():
            mid = self.raw(t + shutter * 0.5)
            if not cv2.absdiff(first, mid).any():
                return first[..., :3]
        acc = np.zeros((self.h, self.w, 4), np.float32)
        cv2.accumulateSquare(first, acc)
        for i in range(1, nmin): cv2.accumulateSquare(self.raw(t + shutter * i / nmin), acc)
        n, prev = nmin, None
        cur = cv2.sqrt(acc / n)
        while n < nmax:
            for i in range(n): cv2.accumulateSquare(self.raw(t + shutter * (i + 0.5) / n), acc)
            n *= 2
            new = cv2.sqrt(acc / n)
            d = cv2.absdiff(new, cur); cur = new
            if float((d[..., :3] > tol).mean()) < 3e-4: break       # visually converged
        self.last_n = n
        return cv2.convertScaleAbs(cur)[..., :3]

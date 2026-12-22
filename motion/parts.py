"""Reusable moving parts: phone, rope and lasso, liquid shapes, film peel, sun-dot."""
import math
import numpy as np
import skia
from engine import *

# ---------------------------------------------------------------- brand palette
RED, RED_D, RED_L = rgb('#E8322C'), rgb('#C4211F'), rgb('#FF6A55')
NAVY, NAVY_L = rgb('#16295C'), rgb('#2A4690')
CREAM, WHITE, INK = rgb('#FFF5E6'), rgb('#FFFFFF'), rgb('#0E1530')
SUN, SUN_D, SUN_L = rgb('#FFC933'), rgb('#FF9F1C'), rgb('#FFE66B')
TITLE = 'InterDisplay-700.ttf'
SEMI = 'InterDisplay-600.ttf'

# ---------------------------------------------------------------- shadows
def soft_shadow(c, path, blur, dx=0, dy=0, a=0.25, col=INK):
    """Blurred silhouette. Big blurs are made small and scaled up: same look, far cheaper."""
    b = path.getBounds(); q = blur / 5.0; pad = blur * 3.2; w, h = (b.width() + 2 * pad) / q, (b.height() + 2 * pad) / q
    if a <= 0.002: return
    if blur < 9 or w > 1500 or h > 1500:
        p = fill(col, a); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
        c.save(); c.translate(dx, dy); c.drawPath(path, p); c.restore(); return
    s = skia.Surface(int(w) + 2, int(h) + 2); k = s.getCanvas(); k.clear(0); k.scale(1 / q, 1 / q); k.translate(pad - b.left(), pad - b.top())
    p = fill(col); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur)); k.drawPath(path, p)
    o = skia.Paint(AntiAlias=True); o.setAlphaf(a); im = s.makeImageSnapshot()
    c.drawImageRect(im, skia.Rect.MakeXYWH(b.left() - pad + dx, b.top() - pad + dy, im.width() * q, im.height() * q), skia.SamplingOptions(skia.FilterMode.kLinear), o)

def rr(x, y, w, h, r):
    return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)

def rr_path(x, y, w, h, r):
    p = skia.Path(); p.addRRect(rr(x, y, w, h, r)); return p

# ---------------------------------------------------------------- phone
PW, PH, PR, BEZ, DEPTH = 440.0, 936.0, 70.0, 14.0, 40.0
SW, SH = PW - 2 * BEZ, PH - 2 * BEZ

def phone(c, M, ui, ry=0.0, glare=0.13):
    """Draw a phone. M: 4x4 placement matrix. ui(canvas) paints the SW x SH screen."""
    n = 22
    for i in range(n):                                   # body, back to front
        z = -DEPTH * (1 - i / (n - 1))
        T = np.eye(4); T[2, 3] = z
        u = i / (n - 1); edge = abs(u - 0.5) * 2
        col = mix(rgb('#23252C'), rgb('#8D919C'), 0.12 + 0.75 * edge ** 3)
        inset = 5 * edge ** 4 if u < 0.5 else 2.0 * edge ** 6
        c.save(); concat(c, M @ T)
        if 0.3 < u < 0.72:                               # side buttons
            b = fill(rgb('#4A4D57'))
            for x, y, h in ((-PW / 2 - 4, -250, 44), (-PW / 2 - 4, -178, 78), (-PW / 2 - 4, -84, 78), (PW / 2 - 4, -160, 122)):
                c.drawRRect(rr(x, y, 8, h, 3), b)
        c.drawRRect(rr(-PW / 2 + inset, -PH / 2 + inset, PW - 2 * inset, PH - 2 * inset, PR - inset), fill(col)); c.restore()
    c.save(); concat(c, M)
    c.drawRRect(rr(-PW / 2 + 1.5, -PH / 2 + 1.5, PW - 3, PH - 3, PR - 1.5), fill(rgb('#5B5F6B')))
    c.drawRRect(rr(-PW / 2 + 4, -PH / 2 + 4, PW - 8, PH - 8, PR - 4), fill(rgb('#07080B')))
    c.save(); c.translate(-SW / 2, -SH / 2)
    c.clipRRect(rr(0, 0, SW, SH, PR - BEZ), True)
    ui(c)
    c.drawRRect(rr(SW / 2 - 60, 13, 120, 34, 17), fill(rgb('#050507')))        # camera island
    c.drawCircle(SW / 2 + 38, 30, 6.5, fill(rgb('#141a33')))
    if glare:
        x = SW * (0.25 + 0.02 * ry); g = skia.Path(); g.moveTo(x - 260, -20); g.lineTo(x + 20, -20); g.lineTo(x - 260, SH * 0.72); g.lineTo(x - 560, SH * 0.72); g.close()
        c.drawPath(g, fill(WHITE, 1, Shader=lin_grad((0, 0), (0, SH * 0.72), [alpha(WHITE, glare), alpha(WHITE, 0.0)])))
    c.restore()
    e = stroke(WHITE, 2.2, 1); e.setShader(lin_grad((-PW / 2, -PH / 2), (PW / 2, PH / 2), [alpha(WHITE, 0.75), alpha(WHITE, 0.06), alpha(WHITE, 0.35)], [0, 0.45, 1]))
    c.drawRRect(rr(-PW / 2 + 2, -PH / 2 + 2, PW - 4, PH - 4, PR - 2), e)
    c.restore()

def phone_shadow(c, M, blur=46, dy=70, a=0.26):
    q = [M @ np.array([x, y, 0, 1.0]) for x, y in ((-PW / 2, -PH / 2), (PW / 2, -PH / 2), (PW / 2, PH / 2), (-PW / 2, PH / 2))]
    q = [(p[0] / p[3], p[1] / p[3]) for p in q]; p = skia.Path(); p.addPoly([skia.Point(*v) for v in q], True)
    soft_shadow(c, p, blur, 0, dy, a)

# ---------------------------------------------------------------- rope
_marks = {}
def rope(c, path, a, b, w=54, key=None, col=RED, dark=RED_D, light=RED_L, caps=True, al=1.0):
    """A flat, twisted rope drawn along `path` from fraction a to b."""
    if b <= a: return
    seg = trim(path, a, b, key)
    c.drawPath(seg, stroke(col, w, al, cap=skia.Paint.kRound_Cap if caps else skia.Paint.kButt_Cap))
    if key is not None and key in _marks: L, ms = _marks[key]
    else:
        pm = skia.PathMeasure(path, False); L = pm.getLength(); ms = []; step = w * 0.62; d = step * 0.5
        while d < L:
            p, t = pm.getPosTan(d); ms.append((d, p.x(), p.y(), t.x(), t.y())); d += step
        if key is not None: _marks[key] = (L, ms)
    q, h = skia.Path(), skia.Path(); r = w * 0.5
    for d, x, y, tx, ty in ms:
        if not (a * L + w * 0.15 < d < b * L - w * 0.15): continue
        nx, ny = -ty, tx
        def P(u, v): return x + tx * u * r + nx * v * r, y + ty * u * r + ny * v * r
        q.moveTo(*P(-0.62, -0.92)); q.cubicTo(*P(0.18, -0.62), *P(-0.18, 0.62), *P(0.62, 0.92))
        h.moveTo(*P(-0.16, -0.74)); h.cubicTo(*P(0.22, -0.5), *P(0.20, -0.32), *P(0.24, -0.12))
    c.drawPath(q, stroke(dark, w * 0.13, al, cap=skia.Paint.kRound_Cap)); c.drawPath(h, stroke(light, w * 0.09, 0.8 * al, cap=skia.Paint.kRound_Cap))

def band(c, path, a, b, w, col, key=None, al=1.0):
    """The reference's plain thick line with a flat end."""
    if b > a: c.drawPath(trim(path, a, b, key), stroke(col, w, al))

# ---------------------------------------------------------------- liquid
def wave_edge(y, t, seed=0.0, amp=90.0, sag=60.0, n=7, drift=0.9, x0=-120, x1=W + 120):
    """Points of a liquid edge around height y; humps drift sideways."""
    pts = []
    for i in range(n):
        u = i / (n - 1); x = lerp(x0, x1, u)
        s = math.sin(u * 7.4 + t * 2.1 * drift + seed) * 0.6 + math.sin(u * 12.3 - t * 1.4 * drift + seed * 2.3) * 0.4
        pts.append((x, y + amp * s - sag * (2 * u - 1) ** 2))
    return pts

def pour(y, t, up=False, **kw):
    """Region above (or below) a liquid edge, as a path."""
    pts = wave_edge(y, t, **kw); b = smooth_open(pts); e = H + 200 if up else -200
    b.lineTo(pts[-1][0], e); b.lineTo(pts[0][0], e); b.close(); return b.detach()

def blob(cx, cy, rx, ry, t, seed=0.0, wob=0.10, n=9, lobe=0.0, lobe_at=2.4):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + wob * noise1(t * 2.0 + i * 1.7, seed + i * 0.37)
        da = math.atan2(math.sin(a - lobe_at), math.cos(a - lobe_at)); k += lobe * math.exp(-(da / 0.42) ** 2)
        e = 2.6; ca, sa = math.cos(a), math.sin(a)       # slightly squared-off ellipse
        q = (abs(ca) ** e + abs(sa) ** e) ** (-1 / e)
        pts.append((cx + rx * k * q * ca, cy + ry * k * q * sa))
    return smooth_closed(pts)

# ---------------------------------------------------------------- sun-dot (the idea)
def sun_dot(c, x, y, r, face=1.0, wink=0.0, rays=0.0, spin=0.0, look=(0.0, 0.0), sx=1.0, sy=1.0, mood=1.0, glow=0.0):
    """The little sun that carries the story. mood 1 = happy, -1 = worried."""
    c.save(); c.translate(x, y); c.scale(sx, sy)
    if glow: c.drawCircle(0, 0, r * 2.6, fill(SUN, 1, Shader=rad_grad((0, 0), r * 2.6, [alpha(SUN, 0.45 * glow), alpha(SUN, 0.0)])))
    if rays > 0.01:
        for k in range(12):
            c.save(); c.rotate(spin + k * 30); q = 1.0 if k % 2 == 0 else 0.86
            p = skia.Path(); p.moveTo(r * 0.92, -r * 0.2); p.quadTo(r * (1.05 + 0.3 * rays), -r * 0.16, r * (1 + 0.62 * rays * q), 0)
            p.quadTo(r * (1.05 + 0.3 * rays), r * 0.16, r * 0.92, r * 0.2); p.close()
            c.drawPath(p, fill(rgb('#FF7A1A') if k % 2 == 0 else rgb('#FF3F86'))); c.restore()
    c.drawCircle(0, 0, r, fill(SUN, 1, Shader=rad_grad((-r * 0.25, -r * 0.3), r * 1.35, [rgb('#FFE66B'), SUN, SUN_D], [0, 0.55, 1])))
    if face > 0.01:
        ink = rgb('#2B1038'); lx, ly = look[0] * r * 0.12, look[1] * r * 0.12
        def eye(ex, closed):
            if closed > 0.5:
                p = skia.Path(); p.moveTo(ex - r * 0.2, -r * 0.02 + ly); p.quadTo(ex, -r * 0.3 + ly, ex + r * 0.2, -r * 0.02 + ly)
                c.drawPath(p, stroke(ink, r * 0.12, face, cap=skia.Paint.kRound_Cap))
            else:
                h = r * 0.24 * (1 - closed); c.drawOval(skia.Rect.MakeLTRB(ex - r * 0.135, -r * 0.13 - h + ly, ex + r * 0.135, -r * 0.13 + h + ly), fill(ink, face))
                c.drawCircle(ex - r * 0.04, -r * 0.24 + ly, r * 0.055, fill(WHITE, face))
        eye(-r * 0.32 + lx, 0.0); eye(r * 0.32 + lx, wink)
        for s in (-1, 1): c.drawOval(skia.Rect.MakeXYWH(s * r * 0.6 + lx - r * 0.16, r * 0.1 + ly, r * 0.32, r * 0.2), fill(rgb('#FF6A6A'), 0.6 * face))
        p = skia.Path(); my = r * (0.24 if mood >= 0 else 0.42) + ly
        p.moveTo(-r * 0.34 + lx, my); p.quadTo(lx, my + r * 0.46 * mood, r * 0.34 + lx, my)
        if mood > 0.3: p.close(); c.drawPath(p, fill(ink, face)); c.drawPath(p, stroke(ink, r * 0.09, face))
        else: c.drawPath(p, stroke(ink, r * 0.12, face, cap=skia.Paint.kRound_Cap))
    c.restore()

# ---------------------------------------------------------------- film peel
def _slice(poly, d, s):
    """Segment where the line {p . d = s} crosses the convex polygon, ordered along the normal."""
    hits = []; n = (-d[1], d[0])
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        da, db = ax * d[0] + ay * d[1] - s, bx * d[0] + by * d[1] - s
        if (da <= 0) != (db <= 0): k = da / (da - db); hits.append((ax + (bx - ax) * k, ay + (by - ay) * k))
        elif da == 0: hits.append((ax, ay))
    if len(hits) < 2: return None
    hits.sort(key=lambda p: p[0] * n[0] + p[1] * n[1]); return hits[0], hits[-1]

def film_peel(c, poly, img, img_rect, dirn, u, R=120.0, persp_k=0.00032, shadow=0.35, back_alpha=0.90):
    """A sheet (convex polygon) printed with img, peeled along unit vector dirn.
    u: 0 = flat, 1 = fold has crossed the whole sheet. Returns fold position."""
    d = dirn; proj = [x * d[0] + y * d[1] for x, y in poly]; s0, s1 = min(proj), max(proj)
    p = lerp(s0 - 0.02 * (s1 - s0), s1 + R * 1.3, u)
    poly_path = skia.Path(); poly_path.addPoly([skia.Point(*v) for v in poly], True)
    big = 4000; n = (-d[1], d[0])
    def half(at):                                         # half-plane ahead of the fold
        o = (d[0] * at, d[1] * at); q = [(o[0] + n[0] * big, o[1] + n[1] * big), (o[0] - n[0] * big, o[1] - n[1] * big)]
        q += [(q[1][0] + d[0] * big, q[1][1] + d[1] * big), (q[0][0] + d[0] * big, q[0][1] + d[1] * big)]
        h = skia.Path(); h.addPoly([skia.Point(*v) for v in q], True); return h
    c.save(); c.clipPath(half(p), True); c.clipPath(poly_path, True)   # (an image shader would be re-encoded on every call)
    c.drawImageRect(img, skia.Rect.MakeXYWH(*img_rect), HQ, skia.Paint(AntiAlias=True)); c.restore()
    if p <= s0: return p
    lo = s0; hi = min(p, s1); pts = sorted({*np.linspace(lo, hi, 90).tolist(), *[q for q in proj if lo < q < hi], *[p - R * math.pi * i / 40 for i in range(41) if lo < p - R * math.pi * i / 40 < hi]}, reverse=True)
    cx, cy = W / 2, H / 2
    rows = []
    for s in pts:
        seg = _slice(poly, d, min(max(s, s0 + 1e-3), s1 - 1e-3))
        if seg is None: continue
        arc = max(0.0, p - s); th = arc / R
        if th < math.pi: x, z = p - R * math.sin(th), R * (1 - math.cos(th))
        else: x, z = p + (arc - math.pi * R), 2 * R + 0.10 * (arc - math.pi * R)
        m = 1 + z * persp_k; row = []
        for q in seg:
            X, Y = q[0] + (x - s) * d[0], q[1] + (x - s) * d[1]; row.append((cx + (X - cx) * m, cy + (Y - cy) * m))
        rows.append((row, seg, th, z))
    if len(rows) < 2: return p
    # contact shadow under the lifted flap
    out = skia.Path(); A = [r[0][0] for r in rows]; B = [r[0][1] for r in rows]
    out.addPoly([skia.Point(*v) for v in A + B[::-1]], True)
    soft_shadow(c, out, 42, -d[0] * 34, -d[1] * 34 + 26, shadow)
    pos, tex, col, idx = [], [], [], []
    for row, seg, th, z in rows:
        t = min(th, math.pi); lit = 0.5 - 0.5 * math.cos(t)
        spec = math.exp(-((t - 2.05) / 0.30) ** 2) * 0.55 + math.exp(-((t - 1.25) / 0.16) ** 2) * 0.35
        v = clamp(0.62 + 0.36 * lit + spec); al = back_alpha if th < math.pi else lerp(back_alpha, back_alpha * 0.93, clamp((th - math.pi) / 6))
        cc = skia.Color4f(clamp(v * 0.985), clamp(v * 0.992), clamp(v * 1.02), al).toColor()
        for q, sq in zip(row, seg): pos.append(skia.Point(*q)); tex.append(skia.Point(*sq)); col.append(cc)
    for i in range(len(rows) - 1): a = i * 2; idx += [a, a + 1, a + 2, a + 1, a + 3, a + 2]
    v = skia.Vertices(skia.Vertices.kTriangles_VertexMode, pos, None, col, idx)
    c.drawVertices(v, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE), skia.BlendMode.kDst)
    return p

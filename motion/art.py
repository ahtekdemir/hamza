"""Original sample artwork, drawn as vectors so it stays sharp at any zoom."""
import math
import skia
from engine import *

PLUM, CREAM, WHITE = rgb('#2B1038'), rgb('#FFF6E4'), rgb('#FFFFFF')
SUN1, SUN2 = rgb('#FFE45C'), rgb('#FFAE1A')
ORANGE, PINK, TEAL, RED = rgb('#FF7A1A'), rgb('#FF3F86'), rgb('#12BFAE'), rgb('#E8322C')

def warp(path, fn, step=3.0):
    """Push every point of an outline through fn(x, y)."""
    out = skia.Path(); pm = skia.PathMeasure(path, True)
    out.setFillType(path.getFillType())
    while True:
        L = pm.getLength()
        if L > 0:
            n = max(8, int(L / step))
            for i in range(n):
                p, _ = pm.getPosTan(L * i / n)
                q = fn(p.x(), p.y())
                out.moveTo(*q) if i == 0 else out.lineTo(*q)
            out.close()
        if not pm.nextContour(): break
    return out

def star_path(cx, cy, r, n=5, inner=0.42, rot=-90.0):
    p = skia.Path()
    for i in range(n * 2):
        a = math.radians(rot + i * 180 / n); q = r if i % 2 == 0 else r * inner
        x, y = cx + math.cos(a) * q, cy + math.sin(a) * q
        p.moveTo(x, y) if i == 0 else p.lineTo(x, y)
    p.close(); return p

def record(draw, w, h):
    rec = skia.PictureRecorder(); c = rec.beginRecording(skia.Rect.MakeWH(w, h)); draw(c)
    return rec.finishRecordingAsPicture()

HOWDY_W, HOWDY_H = 1200, 1240

def _howdy(c, wink=1.0):
    cx, cy, R = 600, 560, 300
    OUT = 20
    c.save(); c.translate(600, 0); c.scale(0.97, 0.97); c.translate(-600, 0)     # room for the shadow under the word
    # rays: long orange petals with short pink ones between
    for k in range(32):
        a = math.radians(k * 360 / 32); long = k % 2 == 0
        r0, r1, w = R * 0.92, R * (1.62 if long else 1.36), 34 if long else 26
        c.save(); c.translate(cx, cy); c.rotate(math.degrees(a))
        p = skia.Path(); p.moveTo(r0, -w); p.cubicTo(r1 * 0.78, -w * 1.25, r1 * 0.96, -w * 0.42, r1, 0)
        p.cubicTo(r1 * 0.96, w * 0.42, r1 * 0.78, w * 1.25, r0, w); p.close()
        c.drawPath(p, stroke(PLUM, OUT * 1.35)); c.restore()
    for k in range(32):
        a = k * 360 / 32; long = k % 2 == 0
        r0, r1, w = R * 0.92, R * (1.62 if long else 1.36), 34 if long else 26
        c.save(); c.translate(cx, cy); c.rotate(a)
        p = skia.Path(); p.moveTo(r0, -w); p.cubicTo(r1 * 0.78, -w * 1.25, r1 * 0.96, -w * 0.42, r1, 0)
        p.cubicTo(r1 * 0.96, w * 0.42, r1 * 0.78, w * 1.25, r0, w); p.close()
        sh = lin_grad((r0, 0), (r1, 0), [rgb('#FFB02E'), ORANGE, rgb('#F2461F')] if long else [rgb('#FF86B0'), PINK])
        c.drawPath(p, fill(WHITE, Shader=sh)); c.restore()
    # face
    c.drawCircle(cx, cy, R + OUT * 0.5, fill(PLUM))
    c.drawCircle(cx, cy, R - OUT * 0.5, fill(WHITE, Shader=rad_grad((cx - 70, cy - 60), R * 1.35, [SUN1, rgb('#FFD03A'), SUN2], [0, 0.55, 1])))
    # shade crescent
    c.save(); clip = skia.Path(); clip.addCircle(cx, cy, R - OUT * 0.5); c.clipPath(clip, True)
    cres = skia.Path(); cres.addCircle(cx, cy, R); hole = skia.Path(); hole.addCircle(cx - 34, cy - 34, R * 0.98)
    c.drawPath(skia.Op(cres, hole, skia.PathOp.kDifference_PathOp), fill(rgb('#FF8F12'), 0.55))
    # cheeks
    for s in (-1, 1): c.drawOval(skia.Rect.MakeXYWH(cx + s * 188 - 52, cy + 34, 104, 70), fill(rgb('#FF6A6A'), 0.75))
    c.restore()
    # eyes: the left stays open, the right one can wink
    def eye(ex):
        c.drawOval(skia.Rect.MakeXYWH(ex - 37, cy - 78, 74, 118), fill(PLUM))
        c.drawOval(skia.Rect.MakeXYWH(ex - 21, cy - 62, 28, 38), fill(WHITE))
        c.drawCircle(ex + 17, cy + 8, 8, fill(WHITE))
    eye(cx - 105)
    if wink < 0.99:                                      # lid comes down over the open eye
        lid = cy - 78 + 118 * wink * 0.62
        c.save(); c.clipRect(skia.Rect.MakeLTRB(cx + 40, lid, cx + 190, cy + 60), True); eye(cx + 108); c.restore()
        if wink > 0.02:
            q = skia.Path(); q.moveTo(cx + 62, lid + 16); q.quadTo(cx + 108, lid - 20, cx + 154, lid + 16)
            c.drawPath(q, stroke(PLUM, 22, cap=skia.Paint.kRound_Cap))
    else:
        w = skia.Path(); w.moveTo(cx + 58, cy + 6); w.cubicTo(cx + 78, cy - 58, cx + 142, cy - 58, cx + 164, cy + 6)
        c.drawPath(w, stroke(PLUM, 26, cap=skia.Paint.kRound_Cap))
    # smile
    m = skia.Path(); m.moveTo(cx - 128, cy + 76); m.cubicTo(cx - 80, cy + 92, cx + 80, cy + 92, cx + 128, cy + 76)
    m.cubicTo(cx + 122, cy + 210, cx - 122, cy + 210, cx - 128, cy + 76); m.close()
    c.drawPath(m, fill(PLUM)); c.save(); c.clipPath(m, True)
    c.drawOval(skia.Rect.MakeXYWH(cx - 78, cy + 140, 156, 96), fill(rgb('#FF4D67')))
    t = skia.Path(); t.moveTo(cx - 128, cy + 70); t.cubicTo(cx - 80, cy + 92, cx + 80, cy + 92, cx + 128, cy + 70)
    t.lineTo(cx + 106, cy + 112); t.cubicTo(cx + 60, cy + 122, cx - 60, cy + 122, cx - 106, cy + 112); t.close()
    c.drawPath(t, fill(WHITE)); c.restore()
    c.drawPath(m, stroke(PLUM, 18))
    # hat
    c.save(); c.translate(cx + 6, cy - 208); c.rotate(-7)
    crown = skia.Path(); crown.moveTo(-196, 6); crown.cubicTo(-196, -120, -182, -262, -122, -276)
    crown.cubicTo(-76, -286, -44, -236, 0, -236); crown.cubicTo(44, -236, 76, -286, 122, -276)
    crown.cubicTo(182, -262, 196, -120, 196, 6); crown.close()
    brim = skia.Path(); brim.moveTo(-430, -92); brim.cubicTo(-400, -128, -360, -120, -336, -84)
    brim.cubicTo(-280, 0, -140, -26, 0, -26); brim.cubicTo(140, -26, 280, 0, 336, -84)
    brim.cubicTo(360, -120, 400, -128, 430, -92); brim.cubicTo(400, 44, 210, 86, 0, 86)
    brim.cubicTo(-210, 86, -400, 44, -430, -92); brim.close()
    both = skia.Op(crown, brim, skia.PathOp.kUnion_PathOp)
    c.drawPath(both, stroke(PLUM, OUT * 1.5))
    c.drawPath(crown, fill(WHITE, Shader=lin_grad((-190, 0), (190, 0), [rgb('#FF5A3C'), RED, rgb('#B5161E')])))
    # crown dent
    d = skia.Path(); d.moveTo(-84, -262); d.cubicTo(-60, -196, -30, -170, 0, -168); d.cubicTo(30, -170, 60, -196, 84, -262)
    c.drawPath(d, stroke(rgb('#9E1019'), 15, cap=skia.Paint.kRound_Cap))
    # band
    c.save(); c.clipPath(crown, True)
    b = skia.Path(); b.moveTo(-220, -96); b.cubicTo(-110, -66, 110, -66, 220, -96); b.lineTo(220, 0); b.lineTo(-220, 0); b.close()
    c.drawPath(b, fill(PLUM)); c.restore()
    c.drawPath(brim, fill(WHITE, Shader=lin_grad((-430, 0), (430, 0), [rgb('#FF6A45'), rgb('#F03A2E'), rgb('#C41B22')])))
    under = skia.Path(); under.moveTo(-404, -72); under.cubicTo(-330, 40, -180, 60, 0, 60); under.cubicTo(180, 60, 330, 40, 404, -72)
    c.drawPath(under, stroke(rgb('#FF9A73'), 11, 0.85, cap=skia.Paint.kRound_Cap))
    c.drawPath(brim, stroke(PLUM, 12))
    c.drawPath(star_path(0, -66, 60), stroke(PLUM, 22)); c.drawPath(star_path(0, -66, 60), fill(SUN1))
    c.restore()
    # HOWDY, arched like a smile, with stacked retro shadows
    L = face('art-bagel-fat-one.ttf').layout('HOWDY', 318, 0.0)
    half = L.width / 2
    def arch(x, y):
        u = x / half; k = 1 + 0.26 * u * u
        return cx + x * 1.0, 1068 + (y + L.cap * 0.5) * k - 70 * u * u
    p = warp(L.path, arch)
    for dx, dy, col in ((0, 40, PLUM), (0, 30, ORANGE), (0, 16, PINK)):
        q = skia.Path(p); q.offset(dx, dy); c.drawPath(q, stroke(PLUM, 50) if col is PLUM else stroke(col, 30)); c.drawPath(q, fill(col))
    c.drawPath(p, stroke(PLUM, 30)); c.drawPath(p, fill(WHITE, Shader=lin_grad((0, 920), (0, 1180), [rgb('#3DF0D6'), TEAL, rgb('#078E8E')])))
    # highlights on the letters
    c.save(); c.clipPath(p, True); q = skia.Path(p); q.offset(10, 14)
    hl = skia.Op(p, q, skia.PathOp.kDifference_PathOp); c.drawPath(hl, fill(WHITE, 0.55)); c.restore()
    for x, y, r in ((84, 330, 46), (1120, 318, 40), (1140, 800, 30), (62, 790, 34)):
        c.drawPath(star_path(x, y, r, 4, 0.34), stroke(PLUM, 16)); c.drawPath(star_path(x, y, r, 4, 0.34), fill(SUN1))
    c.restore()

HOWDY = record(_howdy, HOWDY_W, HOWDY_H)

def howdy_array(wink=1.0, scale=2.0):
    """The artwork as an RGBA array on transparent."""
    s = skia.Surface(int(HOWDY_W * scale), int(HOWDY_H * scale)); c = s.getCanvas(); c.clear(0); c.scale(scale, scale); _howdy(c, wink)
    return s.toarray(colorType=skia.kRGBA_8888_ColorType)

if __name__ == '__main__':
    import sys
    s = skia.Surface(1800, 640); c = s.getCanvas(); c.clear(rgb('#22356F').toColor())
    for i, w in enumerate((0.0, 0.5, 1.0)):
        c.save(); c.translate(i * 600 + 10, 20); c.scale(0.48, 0.48); _howdy(c, w); c.restore()
    s.makeImageSnapshot().save(sys.argv[1])

"""The other eleven original streetwear graphics + texture export."""
import sys
from artlib import *
from mustang import mustang, halftone

def d_globe(cv):  # 2 - white tee
    cx, cy, R = 475, 385, 290
    cv.drawPath(circle(cx, cy, R), fill(RED))
    cv.save(); cv.clipPath(circle(cx, cy, R), True)
    halftone(cv, circle(cx, cy, R), DEEP, 15, lambda x, y: max(0, min(.66, ((x - cx) + (y - cy) + 120) / 620)))
    tilt = math.radians(20)
    def pr(lat, lon):
        x, y, z = math.cos(lat) * math.sin(lon), math.sin(lat), math.cos(lat) * math.cos(lon)
        y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
        return cx + R * x, cy - R * y, z
    for lat in range(-75, 90, 15):
        pts = [pr(math.radians(lat), math.radians(a)) for a in range(-180, 181, 3)]
        for a, b in zip(pts, pts[1:]):
            if a[2] > 0: cv.drawLine(a[0], a[1], b[0], b[1], stroke(WHITE, 7 if lat == 0 else 4.5))
    for lon in range(-180, 180, 18):
        pts = [pr(math.radians(a), math.radians(lon)) for a in range(-90, 91, 3)]
        for a, b in zip(pts, pts[1:]):
            if a[2] > 0: cv.drawLine(a[0], a[1], b[0], b[1], stroke(WHITE, 4.5))
    cv.restore()
    band = smooth([(20, 430, 1), (240, 372), (475, 352), (710, 372), (930, 430, 1), (930, 560, 1), (710, 496), (475, 474), (240, 496), (20, 560, 1)])
    cv.drawPath(band, stroke(WHITE, 16)); cv.drawPath(band, fill(BLACK))
    t, _ = text_path('WORLDWIDE', 'archivo-black-400', 100); t = place(t, 475, 0, w=850, h=92, stretch=True)
    cv.drawPath(warp(t, lambda x, y: (x, y + 413 + ((x - 475) / 455) ** 2 * 82), 3), fill(WHITE))
    cv.drawPath(star(475, 62, 58), stroke(WHITE, 16)); cv.drawPath(star(475, 62, 58), fill(BLACK))
    t, _ = text_path('SMALL BATCH / BIG REACH', 'inter-800', 50, 3); cv.drawPath(place(t, 475, 770, w=700), fill(BLACK))
    for i, y in enumerate((722, 818)): cv.drawPath(poly([(125, y), (825, y), (825, y + 7), (125, y + 7)]), fill(RED))
    t, _ = text_path('EST. ONLINE — SHIPS EVERYWHERE', 'inter-600', 30, 4); cv.drawPath(place(t, 475, 858, w=520), fill(BLACK))

def d_sunset(cv):  # 3 - black tee, vivid
    cx, cy, R = 475, 370, 330
    sky = ['#2A1059', '#5B1A78', '#A21F79', '#E0305F', '#FF5A3C', '#FF8A2A', '#FFB81F', '#FFE14D']
    cv.save(); cv.clipPath(circle(cx, cy, R), True)
    n = len(sky); y = cy - R
    for i, c in enumerate(sky): cv.drawRect(skia.Rect(0, y + i * 62, W, y + (i + 1) * 62 + 2), fill(c))
    sun = circle(cx, 330, 150); cv.drawPath(sun, fill('#FFF3C4'))
    for k in range(7): cv.drawRect(skia.Rect(0, 326 + k * 25, W, 330 + k * 25 + k * 2.6), fill(sky[min(7, 4 + k // 2)]))
    cv.drawPath(poly([(100, 480), (150, 470), (180, 380), (215, 372), (290, 376), (318, 392), (336, 470), (420, 488), (560, 486), (640, 470), (664, 402), (700, 392), (760, 398), (790, 470), (900, 490), (900, 760), (100, 760)]), fill('#B2184E'))
    cv.drawPath(poly([(180, 380), (215, 372), (290, 376), (318, 392), (322, 412), (176, 404)]), fill('#FF7A4A')); cv.drawPath(poly([(664, 402), (700, 392), (760, 398), (768, 420), (660, 420)]), fill('#FF7A4A'))
    cv.drawPath(smooth([(80, 560, 1), (260, 510), (480, 540), (700, 512), (900, 560, 1), (900, 800, 1), (80, 800, 1)]), fill('#3C0F4E'))
    road = poly([(462, 536), (492, 536), (720, 760), (230, 760)]); cv.drawPath(road, fill('#160522'))
    for a, b in ((548, 562), (575, 598), (616, 656), (680, 740)): 
        w1, w2 = (a - 530) * .035 + 1, (b - 530) * .035 + 1; cv.drawPath(poly([(477 - w1, a), (477 + w1, a), (477 + w2, b), (477 - w2, b)]), fill('#FFD33D'))
    cv.restore()
    def cactus(x, y, s, c):
        p = stroke(c, 34 * s); cv.drawLine(x, y, x, y - 190 * s, p)
        cv.drawPath(smooth([(x, y - 70 * s), (x - 48 * s, y - 80 * s), (x - 52 * s, y - 140 * s)], False), stroke(c, 24 * s))
        cv.drawPath(smooth([(x, y - 100 * s), (x + 48 * s, y - 108 * s), (x + 52 * s, y - 165 * s)], False), stroke(c, 24 * s))
        cv.drawLine(x - 6 * s, y - 10 * s, x - 6 * s, y - 186 * s, stroke('#2BC4A4', 6 * s))
    cv.save(); cv.clipPath(circle(cx, cy, R + 14), True); cactus(262, 668, 1.35, '#0B6B62'); cactus(690, 640, 1.0, '#0B6B62'); cv.restore()
    cv.drawPath(circle(cx, cy, R + 7), stroke('#FFE14D', 9)); cv.drawPath(circle(cx, cy, R + 24), stroke('#E0305F', 6))
    t, _ = text_path('GOLDEN HOUR', 'alfa-slab-one-400', 120, 2); t = place(t, 475, 786, w=900, h=118, stretch=True)
    t = warp(t, lambda x, y: (x, y - 26 * (1 - ((x - 475) / 450) ** 2)), 3)
    cv.drawPath(t, stroke(BLACK, 26)); cv.drawPath(t, fill('#FFB81F'))
    cv.save(); cv.clipPath(t, True); cv.drawRect(skia.Rect(0, 772, W, 900), fill('#FF5A3C')); cv.restore()
    t, _ = text_path('LAST LIGHT SUPPLY', 'inter-800', 32, 9); cv.drawPath(place(t, 475, 874, w=470), fill('#FFE14D'))

def d_fullsend(cv):  # 4 - red tee
    cv.save(); cv.translate(475 + 28, 450); cv.scale(.93, .93); cv.translate(-475, -450); _fullsend(cv); cv.restore()

def _fullsend(cv):
    sk = lambda x, y: (x - (y - 450) * .22, y)
    rows = [('FULL', 210), ('SEND', 470)]
    for s, y in rows:
        t, _ = text_path(s, 'anton-400', 300); t = place(t, 500, y, w=800, h=236, stretch=True); t = warp(t, sk, 6)
        sh = skia.Path(); 
        for k in range(1, 15): m = skia.Matrix.Translate(-k * 2.0, k * 2.0); q = skia.Path(); t.transform(m, q); cv.drawPath(q, fill(BLACK))
        cv.drawPath(t, fill(WHITE))
        cv.save(); cv.clipPath(t, True)
        for k in range(6): cv.drawPath(warp(poly([(0, y + 20 + k * 18), (950, y + 20 + k * 18), (950, y + 22 + k * 18 + k * 2.4), (0, y + 22 + k * 18 + k * 2.4)]), sk, 50), fill(BLACK))
        cv.restore()
    n, m = 22, 4
    for i in range(n):
        for j in range(m):
            x, y = 60 + i * 38, 640 + j * 32
            if (i + j) % 2 == 0: cv.drawPath(warp(poly([(x, y), (x + 38, y), (x + 38, y + 32), (x, y + 32)]), sk, 12), fill(WHITE if x > 60 else WHITE))
            else: cv.drawPath(warp(poly([(x, y), (x + 38, y), (x + 38, y + 32), (x, y + 32)]), sk, 12), fill(BLACK))
    t, _ = text_path('NO BRAKES CLUB', 'archivo-black-400', 60, 4); t = warp(place(t, 470, 822, w=780), sk, 3); cv.drawPath(t, fill(WHITE))
    t, _ = text_path('SPEED DEPT.', 'inter-800', 40, 8); cv.drawPath(warp(place(t, 680, 46, w=300), sk, 3), fill(WHITE))
    for k in range(3): cv.drawPath(warp(poly([(120, 30 + k * 14), (480, 30 + k * 14), (480, 37 + k * 14), (120, 37 + k * 14)]), sk, 20), fill(BLACK if k % 2 else WHITE))

def d_star(cv):  # 5 - white tee : engraved star badge
    cx, cy = 475, 450
    cv.drawPath(circle(cx, cy, 430), fill(BLACK)); cv.drawPath(circle(cx, cy, 412), stroke(WHITE, 5)); cv.drawPath(circle(cx, cy, 300), stroke(WHITE, 5))
    for i in range(72):
        a = math.radians(i * 5); cv.drawPath(poly([(cx + 60 * math.cos(a - .02), cy + 60 * math.sin(a - .02)), (cx + 290 * math.cos(a - .018), cy + 290 * math.sin(a - .018)), (cx + 290 * math.cos(a + .018), cy + 290 * math.sin(a + .018)), (cx + 60 * math.cos(a + .02), cy + 60 * math.sin(a + .02))]), fill(DEEP))
    arc_text(cv, 'INDEPENDENT GOODS', 'archivo-black-400', 72, cx, cy, 330, 0, fill(WHITE), 7)
    arc_text(cv, 'MADE TO ORDER', 'archivo-black-400', 58, cx, cy, 378, 0 + 0, fill(WHITE), 9, inside=True)
    for a in (-104, 104): 
        q = math.radians(a - 90); cv.drawPath(star(cx + 355 * math.cos(q), cy + 355 * math.sin(q), 26), fill(RED))
    S = star(cx, cy + 8, 272); cv.drawPath(S, stroke(BLACK, 26)); cv.drawPath(S, stroke(WHITE, 12)); cv.drawPath(S, fill(WHITE))
    for i in range(10):
        a0, a1 = math.radians(-90 + i * 36), math.radians(-90 + (i + 1) * 36); r0, r1 = (272, 104) if i % 2 == 0 else (104, 272)
        f = poly([(cx, cy + 8), (cx + r0 * math.cos(a0), cy + 8 + r0 * math.sin(a0)), (cx + r1 * math.cos(a1), cy + 8 + r1 * math.sin(a1))])
        if i % 2 == 0: cv.drawPath(f, fill(RED)); 
        else:
            cv.drawPath(f, fill(DEEP)); halftone(cv, f, RED, 9, lambda x, y: max(0, min(.6, 1 - math.hypot(x - cx, y - cy) / 230)))
        cv.drawPath(f, stroke(BLACK, 5))

def d_dice(cv):  # 6 - red tee
    def cube(cx, cy, s, faces, cols, rot):
        cv.save(); cv.translate(cx, cy); cv.rotate(rot)
        c, d = math.cos(math.radians(30)) * s, .5 * s
        top = [(0, -s), (c, -s + d), (0, 0), (-c, -s + d)]; left = [(-c, -d), (0, 0), (0, s), (-c, d)]; right = [(0, 0), (c, -d), (c, d), (0, s)]
        out = poly([(0, -s), (c, -d), (c, d), (0, s), (-c, d), (-c, -d)]); cv.drawPath(out, stroke(BLACK, 40)); cv.drawPath(out, stroke(WHITE, 14))
        for q, n, k in ((top, faces[0], cols[0]), (left, faces[1], cols[1]), (right, faces[2], cols[2])):
            cv.drawPath(poly(q), fill(k)); cv.drawPath(poly(q), stroke(BLACK, 9))
            o = q[0]; u = (q[1][0] - o[0], q[1][1] - o[1]); v = (q[3][0] - o[0], q[3][1] - o[1])
            P = {1: [(.5, .5)], 2: [(.27, .27), (.73, .73)], 3: [(.25, .25), (.5, .5), (.75, .75)], 4: [(.27, .27), (.73, .27), (.27, .73), (.73, .73)], 5: [(.25, .25), (.75, .25), (.5, .5), (.25, .75), (.75, .75)], 6: [(.27, .22), (.73, .22), (.27, .5), (.73, .5), (.27, .78), (.73, .78)]}[n]
            for a, b in P:
                pp = [(o[0] + u[0] * (a + .1 * math.cos(t)) + v[0] * (b + .1 * math.sin(t)), o[1] + u[1] * (a + .1 * math.cos(t)) + v[1] * (b + .1 * math.sin(t))) for t in np.linspace(0, 2 * math.pi, 40)[:-1]]
                cv.drawPath(poly(pp), fill(RED if n == 1 else BLACK))
        cv.restore()
    fl = smooth([(60, 640, 1), (30, 480), (110, 330), (120, 200, 1), (190, 290), (230, 200), (250, 60, 1), (340, 170), (370, 280), (440, 170), (450, 40, 1), (560, 150), (580, 270), (660, 190), (690, 80, 1), (760, 200), (770, 310), (840, 270, 1), (900, 420), (910, 560), (870, 660, 1)])
    cv.drawPath(fl, stroke(BLACK, 22)); cv.drawPath(fl, fill('#FFB400'))
    cv.save(); cv.translate(475, 660); cv.scale(.8, .72); cv.translate(-475, -660); cv.drawPath(fl, fill('#FF6A00')); cv.translate(475, 660); cv.scale(.78, .74); cv.translate(-475, -660); cv.drawPath(fl, fill('#FFE14D')); cv.restore()
    cube(310, 440, 200, (5, 3, 1), (WHITE, WHITE, SILVER), -10); cube(655, 520, 178, (6, 4, 2), (WHITE, WHITE, SILVER), 14)
    t, _ = text_path('LUCKY', 'bowlby-one-400', 200); t = warp(place(t, 475, 790, w=850, h=168, stretch=True), lambda x, y: (x, y + 20 * math.cos((x - 475) / 170)), 3)
    cv.drawPath(t, stroke(BLACK, 34)); cv.drawPath(t, fill(WHITE))

def d_flower(cv):  # 7 - white tee
    cx, cy = 475, 385; n = 10
    cs = ['#E10613', '#FF7A00', '#FFC400', '#19A974', '#0077D9', '#E10613', '#FF7A00', '#FFC400', '#19A974', '#0077D9']
    petals = []
    for i in range(n):
        a = i * 2 * math.pi / n - math.pi / 2; r = 262; p = circle(cx + r * math.cos(a), cy + r * math.sin(a), 96); petals.append(p)
    al = petals[0]
    for p in petals[1:]: al = union(al, p)
    al = union(al, circle(cx, cy, 262)); cv.drawPath(al, stroke(BLACK, 26))
    for p, c in zip(petals, cs): cv.drawPath(p, fill(c))
    cv.save()
    for i in range(n):
        a = (i + .5) * 2 * math.pi / n - math.pi / 2; cv.drawLine(cx, cy, cx + 262 * math.cos(a), cy + 262 * math.sin(a), stroke(BLACK, 12))
    cv.restore()
    for i in range(n): a = i * 2 * math.pi / n - math.pi / 2; cv.drawCircle(cx + 286 * math.cos(a) - 18, cy + 286 * math.sin(a) - 24, 17, fill(WHITE, .9))
    cv.drawPath(circle(cx, cy, 190), fill('#FFE14D')); cv.drawPath(circle(cx, cy, 190), stroke(BLACK, 13))
    halftone(cv, circle(cx, cy, 184), '#FFC400', 13, lambda x, y: max(0, min(.62, ((x - cx) + (y - cy)) / 420 + .15)))
    for sx in (-1, 1):
        cv.drawPath(smooth([(cx + sx * 62, cy - 92), (cx + sx * 86, cy - 50), (cx + sx * 62, cy - 8), (cx + sx * 38, cy - 50)]), fill(BLACK)); cv.drawCircle(cx + sx * 62 - 7, cy - 66, 10, fill(WHITE))
        cv.drawCircle(cx + sx * 122, cy + 26, 21, fill('#FF6B6B'))
    cv.drawPath(smooth([(cx - 98, cy + 26, 1), (cx - 60, cy + 50), (cx, cy + 58), (cx + 60, cy + 50), (cx + 98, cy + 26, 1), (cx + 74, cy + 100), (cx, cy + 134), (cx - 74, cy + 100)]), fill(BLACK))
    cv.save(); cv.clipPath(smooth([(cx - 98, cy + 26, 1), (cx - 60, cy + 50), (cx, cy + 58), (cx + 60, cy + 50), (cx + 98, cy + 26, 1), (cx + 74, cy + 100), (cx, cy + 134), (cx - 74, cy + 100)]), True); cv.drawCircle(cx, cy + 138, 50, fill('#E10613')); cv.restore()
    t, _ = text_path('GROW ANYWAY', 'bowlby-one-400', 120); t = warp(place(t, 475, 812, w=880, h=110, stretch=True), lambda x, y: (x, y + 16 * math.sin((x - 60) / 74)), 3)
    cv.drawPath(t, fill(BLACK))

def d_skull(cv):  # 8 - charcoal tee : longhorn
    def sym(pts): return pts + [(950 - p[0],) + tuple(p[1:]) for p in reversed(pts) if p[0] != 475]
    horn = [(368, 236, 1), (300, 246), (214, 232), (130, 176), (76, 92), (48, 18, 1), (34, 120), (72, 230), (156, 312), (262, 338), (372, 324, 1)]
    for m in (False, True):
        h = smooth([((950 - p[0]) if m else p[0], p[1], *(p[2:])) for p in horn]); cv.drawPath(h, stroke(BLACK, 24)); cv.drawPath(h, fill(WHITE))
        sh = smooth([((950 - p[0]) if m else p[0], p[1], *(p[2:])) for p in [(368, 300, 1), (270, 300), (170, 262), (92, 180), (46, 40, 1), (36, 130), (74, 230), (156, 312), (262, 338), (372, 324, 1)]]); cv.drawPath(sh, fill(SILVER))
        cv.save(); cv.clipPath(h, True)
        for k in range(7): x = 352 - k * 19; x2 = 950 - x if m else x; cv.drawLine(x2, 226, x2 + (9 if not m else -9), 350, stroke(BLACK, 5.5 - k * .5))
        cv.restore()
    sk = smooth(sym([(475, 176), (400, 190), (350, 226), (326, 262, 1), (270, 268), (250, 300, 1), (300, 330), (336, 352), (352, 420), (384, 500), (398, 580), (396, 640), (414, 690), (452, 706), (475, 690, 1)]))
    cv.drawPath(sk, stroke(BLACK, 24)); cv.drawPath(sk, fill(WHITE))
    cv.save(); cv.clipPath(sk, True)
    for m in (1, -1):
        X = lambda x: 475 + m * (x - 475)
        cv.drawPath(smooth([(X(352), 350, 1), (X(376), 330), (X(420), 344), (X(432), 382), (X(406), 412), (X(370), 402)]), fill(BLACK))
        cv.drawPath(smooth([(X(400), 372, 1), (X(414), 366), (X(420), 384), (X(404), 396)]), fill(RED))
        cv.drawPath(smooth([(X(440), 660, 1), (X(424), 620), (X(436), 566), (X(462), 540, 1), (X(460), 600)]), fill(BLACK))
        cv.drawPath(smooth([(X(356), 430, 1), (X(400), 520), (X(412), 640), (X(420), 700, 1), (X(380), 700, 1), (X(380), 560)]), fill(SILVER))
        for k in range(6): cv.drawLine(X(362 + k * 7), 440 + k * 30, X(392 + k * 5), 452 + k * 30, stroke(BLACK, 4))
        cv.drawPath(smooth([(X(462), 200, 1), (X(440), 260), (X(446), 330), (X(456), 250)]), fill(SILVER))
    cv.drawPath(smooth([(475, 420, 1), (467, 470), (475, 530, 1), (483, 470)]), fill(BLACK))
    cv.drawPath(star(475, 285, 46), fill(RED)); cv.restore()
    t, _ = text_path('AFTER DARK', 'pirata-one-400', 200); t = place(t, 475, 800, w=850, h=146, stretch=True)
    cv.drawPath(t, stroke(BLACK, 16)); cv.drawPath(t, fill(RED))

def d_eye(cv):  # 9 - white tee : op-art eye
    cx, cy = 475, 390
    lens = smooth([(20, 390, 1), (170, 224), (330, 136), (475, 110), (620, 136), (780, 224), (930, 390, 1), (780, 556), (620, 644), (475, 670), (330, 644), (170, 556)])
    cv.save(); cv.clipPath(lens, True); cv.drawPath(lens, fill(WHITE))
    for i in range(-30, 31):
        pts = []
        for x in range(0, 951, 8):
            y0 = cy + i * 19; dx, dy = x - cx, y0 - cy; r = math.hypot(dx, dy) + 1e-6; push = 150 * math.exp(-(r / 230) ** 2)
            pts.append((x + dx / r * push * .3, y0 + (1 if dy >= 0 else -1) * push * min(1, abs(dy) / 26 + .55)))
        cv.drawPath(smooth(pts, False), stroke(BLACK, 9.5))
    cv.restore(); cv.drawPath(lens, stroke(BLACK, 24))
    cv.drawPath(circle(cx, cy, 206), fill(BLACK)); cv.drawPath(circle(cx, cy, 190), fill(RED))
    for i in range(60):
        a = i * math.pi / 30; r = 182 if i % 2 else 160; cv.drawLine(cx + 96 * math.cos(a), cy + 96 * math.sin(a), cx + r * math.cos(a), cy + r * math.sin(a), stroke(DEEP if i % 2 else '#FF5A3C', 7))
    cv.drawPath(circle(cx, cy, 92), fill(BLACK)); cv.drawPath(star(cx, cy, 58), fill(WHITE)); cv.drawCircle(cx + 78, cy - 88, 27, fill(WHITE)); cv.drawCircle(cx - 84, cy + 92, 13, fill(WHITE))
    for i in range(9):
        a = math.radians(-90 + (i - 4) * 14); cv.drawPath(poly([(cx + 455 * math.cos(a - .035) , cy + 40 + 372 * math.sin(a - .035)), (cx + 480 * math.cos(a), cy + 40 + (430 if i % 2 == 0 else 402) * math.sin(a)), (cx + 455 * math.cos(a + .035), cy + 40 + 372 * math.sin(a + .035))]), fill(RED if i % 2 == 0 else BLACK))
    t, _ = text_path('STAY SHARP', 'anton-400', 200, 4); cv.drawPath(place(t, 475, 790, w=850, h=150, stretch=True), fill(BLACK))

def d_bolt(cv):  # 10 - black tee
    b = poly([(560, 20), (250, 420), (430, 420), (330, 700), (720, 300), (520, 300), (700, 20)])
    hexa = poly([(475 + 400 * math.cos(math.radians(a)), 372 + 372 * math.sin(math.radians(a))) for a in range(0, 360, 60)])
    cv.drawPath(hexa, stroke('#FFC400', 12)); 
    cv.save(); cv.clipPath(hexa, True)
    for i in range(-24, 60): cv.drawLine(i * 26, 760, i * 26 + 440, 0, stroke('#FFC400', 6 if i % 3 else 13))
    cv.restore()
    for k in range(18, 0, -1): q = skia.Path(); b.transform(skia.Matrix.Translate(k * 2.0, k * 2.0), q); cv.drawPath(q, stroke(BLACK, 26)); 
    for k in range(18, 0, -1): q = skia.Path(); b.transform(skia.Matrix.Translate(k * 2.0, k * 2.0), q); cv.drawPath(q, fill(RED))
    cv.drawPath(b, stroke(BLACK, 12)); cv.drawPath(b, fill('#FFE14D')); cv.save(); cv.clipPath(b, True); cv.drawPath(poly([(630, 20), (400, 330), (600, 330), (330, 700), (720, 300), (520, 300), (700, 20)]), fill('#FFB400')); cv.restore()
    t, _ = text_path('HIGH VOLTAGE', 'racing-sans-one-400', 200, 2); t = place(t, 475, 806, w=900, h=138, stretch=True)
    cv.drawPath(t, stroke(BLACK, 30)); cv.drawPath(t, fill(WHITE))

def d_butterfly(cv):  # 11 - black tee
    up = [(468, 330, 1), (420, 220), (330, 110), (210, 46), (90, 40), (30, 96), (44, 190), (100, 280), (180, 344), (290, 376), (400, 384, 1)]
    lo = [(452, 392, 1), (340, 398), (220, 420), (130, 486), (112, 576), (170, 650), (236, 660), (264, 730, 1), (316, 660), (400, 560), (456, 440, 1)]
    for m in (1, -1):
        M = lambda pts: [(475 + m * (p[0] - 475), p[1], *p[2:]) for p in pts]
        for w, c1, c2, c3, o in ((lo, '#1746D1', '#2F8CFF', '#7FE3FF', (330, 470)), (up, '#3A1FC0', '#1E6BFF', '#58D6FF', (380, 270))):
            P = smooth(M(w)); cv.drawPath(P, stroke(WHITE, 22)); cv.drawPath(P, fill(BLACK))
            for s, c in ((.88, c1), (.70, c2), (.46, c3)):
                q = [(o[0] + (p[0] - o[0]) * s, o[1] + (p[1] - o[1]) * s, *p[2:]) for p in w]; cv.drawPath(smooth(M(q)), fill(c))
            cv.save(); cv.clipPath(P, True)
            hub = (475, 372)
            for k in range(1, len(w) - 1): p = M([w[k]])[0]; cv.drawPath(smooth([hub, ((hub[0] + p[0]) / 2, (hub[1] + p[1]) / 2 - 14), (p[0], p[1])], False), stroke(BLACK, 8))
            for k in range(1, len(w) - 1): p = M([(o[0] + (w[k][0] - o[0]) * .94, o[1] + (w[k][1] - o[1]) * .94)])[0]; cv.drawCircle(p[0], p[1], 8, fill(WHITE))
            cv.restore()
        cv.drawPath(smooth([(475 + m * 4, 262), (475 + m * 30, 170), (475 + m * 84, 112)], False), stroke(WHITE, 9)); cv.drawCircle(475 + m * 86, 110, 11, fill(RED))
    cv.drawPath(smooth([(475, 236), (496, 270), (490, 330), (496, 420), (484, 560), (475, 610, 1), (466, 560), (454, 420), (460, 330), (454, 270)]), stroke(BLACK, 14)); cv.drawPath(smooth([(475, 236), (496, 270), (490, 330), (496, 420), (484, 560), (475, 610, 1), (466, 560), (454, 420), (460, 330), (454, 270)]), fill(RED))
    for k in range(9): cv.drawLine(462, 350 + k * 24, 488, 350 + k * 24, stroke(BLACK, 6))
    t, _ = text_path('NEW FORM', 'monoton-400', 170); cv.drawPath(place(t, 475, 806, w=890, h=140, stretch=True), fill(WHITE))

def d_warp(cv):  # 12 - red / silver tee : op-art type
    rows = ['GOOD', 'THINGS', 'TAKE', 'TIME']; y = 20; hs = [200, 150, 230, 250]
    for i, (s, h) in enumerate(zip(rows, hs)):
        t, _ = text_path(s, 'anton-400', 300); t = place(t, 475, y + h / 2, w=850, h=h - 14, stretch=True)
        def f(px, py): 
            u = (px - 475) / 425; v = (py - 450) / 430
            return px + 34 * math.sin(v * 5.2), py + 26 * math.sin(u * 4.4 + v * 1.4)
        t = warp(t, f, 4); cv.drawPath(t, fill(BLACK if i != 2 else RED)); y += h

DESIGNS = [('mustang', mustang), ('globe', d_globe), ('sunset', d_sunset), ('fullsend', d_fullsend), ('star', d_star), ('dice', d_dice),
           ('flower', d_flower), ('skull', d_skull), ('eye', d_eye), ('bolt', d_bolt), ('butterfly', d_butterfly), ('warp', d_warp)]
# shirt colour each graphic was designed for
GARMENT = dict(mustang='black', globe='white', sunset='black', fullsend='red', star='white', dice='red', flower='white', skull='black', eye='white', bolt='black', butterfly='black', warp='silver')

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); scales = [float(s) for s in sys.argv[2].split(',')]
    for n, f in DESIGNS:
        for s in scales: render(f, f'{out}/{n}_{int(W * s)}.png', s)

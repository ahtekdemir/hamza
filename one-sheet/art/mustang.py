from artlib import *

def halftone(cv, clip, c, pitch, size):
    """45-degree dot screen inside clip; size(x,y) returns dot radius as a fraction of pitch."""
    b = clip.computeTightBounds(); cv.save(); cv.clipPath(clip, True); p = fill(c); r = pitch / math.sqrt(2)
    for i in range(int(b.width() / r) + 2):
        for j in range(int(b.height() / r) + 2):
            if (i + j) % 2: continue
            x, y = b.left() + i * r, b.top() + j * r; q = size(x, y) * pitch
            if q > .3: cv.drawCircle(x, y, q, p)
    cv.restore()

RIB = np.polyfit([20, 240, 480, 700, 930], [664, 640, 652, 640, 604], 4)

def mustang(cv):
    cv.save(); cv.translate(475, 450); cv.scale(.925, .925); cv.translate(-474, -458); _mustang(cv); cv.restore()

def _mustang(cv):
    # ---- mane: speed streaks swept back from the crest -------------------------------------------
    streaks = [  # root on crest, tip, belly, thickness
        ((520, 96), (150, 40), -18, 46), ((478, 140), (60, 118), -26, 56), ((452, 196), (96, 206), -22, 54),
        ((428, 256), (18, 292), -26, 62), ((408, 322), (84, 380), -20, 56), ((392, 392), (24, 462), -22, 60),
        ((382, 462), (120, 540), -16, 54), ((376, 530), (60, 622), -14, 52)]
    mane = None; inner = []; hi = []
    for (rx, ry), (tx, ty), b, th in streaks:
        mx, my = (rx * .5 + tx * .5), (ry * .5 + ty * .5) + b
        s = smooth([(rx + 60, ry - th * .4, 1), (mx + 60, my - th * .55), (tx, ty, 1), (mx + 40, my + th * .62), (rx + 60, ry + th * .95, 1)])
        mane = s if mane is None else union(mane, s)
        inner.append(smooth([(rx + 40, ry + th * .30, 1), (mx + 70, my + th * .16), (tx + 74, ty + 3, 1), (mx + 50, my + th * .46), (rx + 40, ry + th * .82, 1)]))
        hi.append(smooth([(rx + 40, ry - th * .16, 1), (mx + 90, my - th * .30), (tx + 120, ty - 2, 1), (mx + 90, my - th * .12), (rx + 40, ry + th * .10, 1)]))
    # ---- head + neck silhouette ------------------------------------------------------------------
    head = smooth([(552, 34, 1), (574, 70), (588, 112), (600, 146), (626, 162), (668, 192), (722, 252), (776, 322), (826, 378),
        (866, 420), (884, 462), (878, 500), (852, 524, 1), (858, 548), (838, 576), (802, 584), (764, 566), (722, 548),
        (680, 552), (640, 574), (594, 580), (556, 566), (534, 548, 1), (528, 590), (540, 640), (572, 690, 1), (300, 690, 1),
        (322, 600), (352, 480), (384, 360), (424, 250), (470, 160), (510, 104)])
    ear2 = smooth([(612, 62, 1), (622, 104), (616, 156), (580, 150, 1), (590, 104)])
    sil = union(mane, head, ear2)
    cv.drawPath(sil, stroke(WHITE, 30)); cv.drawPath(sil, stroke(BLACK, 13)); cv.drawPath(sil, fill(RED))
    cv.save(); cv.clipPath(ear2, True); cv.drawPath(ear2, fill(DEEP)); cv.restore()
    for p in inner: cv.drawPath(p, fill(DEEP))
    for p in hi: cv.drawPath(p, fill(WHITE))
    for p in inner: halftone(cv, p, RED, 8, lambda x, y: max(0, min(.6, (x - 230) / 420)))
    cv.save(); cv.clipPath(head, True)
    cv.drawPath(head, fill(RED))
    # crest line separates mane and neck
    cv.drawPath(smooth([(530, 104, 1), (486, 176), (446, 262), (410, 366), (378, 484), (350, 600), (330, 700, 1), (280, 700, 1), (300, 560), (350, 380), (430, 190), (505, 96, 1)]), fill(BLACK))
    # neck shadow planes
    cv.drawPath(smooth([(536, 520, 1), (506, 452), (500, 380, 1), (470, 440), (452, 530), (450, 620), (462, 700, 1), (600, 700, 1), (548, 640), (534, 590)]), fill(DEEP))
    cv.drawPath(smooth([(536, 548, 1), (512, 500), (506, 470, 1), (494, 540), (500, 620), (520, 700, 1), (600, 700, 1), (552, 640)]), fill(BLACK))
    # racing stripes down the neck
    cv.drawPath(smooth([(520, 150, 1), (470, 250), (432, 372), (404, 500), (384, 700, 1), (412, 700, 1), (430, 510), (458, 384), (496, 268), (532, 186, 1)]), fill(WHITE))
    cv.drawPath(smooth([(540, 204, 1), (506, 290), (474, 396), (446, 520), (428, 700, 1), (440, 700, 1), (460, 524), (488, 404), (520, 300), (548, 232, 1)]), fill(WHITE))
    # jowl: big cheek plane
    cv.drawPath(smooth([(560, 300, 1), (536, 372), (530, 450), (548, 520), (596, 556), (650, 546), (690, 512), (716, 470, 1), (668, 498), (616, 494), (584, 452), (572, 384)]), fill(DEEP))
    cv.drawPath(smooth([(556, 520, 1), (590, 556), (640, 556), (690, 524), (724, 522), (764, 542), (806, 560), (850, 552, 1), (838, 590, 1), (764, 584), (700, 572), (640, 592), (580, 596), (536, 556, 1)]), fill(BLACK))
    # white blaze along the nose bridge
    cv.drawPath(smooth([(604, 152, 1), (660, 192), (716, 254), (772, 326), (824, 384), (862, 424), (836, 432, 1), (792, 398), (736, 336), (690, 280), (644, 232), (606, 204, 1)]), fill(WHITE))
    cv.drawPath(smooth([(612, 214, 1), (652, 248), (700, 306), (748, 366), (796, 414), (770, 418, 1), (720, 384), (672, 330), (632, 276, 1)]), fill(DEEP))
    # muzzle
    cv.drawPath(smooth([(770, 470, 1), (800, 440), (838, 436), (868, 452), (874, 492), (850, 520, 1), (806, 514), (780, 500)]), fill(DEEP))
    cv.drawPath(smooth([(818, 462, 1), (836, 446), (858, 452), (862, 474), (846, 488, 1), (846, 470), (834, 462)]), fill(BLACK))
    cv.drawPath(smooth([(806, 458, 1), (822, 440), (846, 434), (866, 442, 1), (842, 442), (824, 452)]), fill(WHITE))
    cv.drawPath(smooth([(858, 520, 1), (810, 524), (768, 506), (738, 480, 1), (764, 522), (808, 540), (856, 536, 1)]), fill(BLACK))
    cv.drawPath(smooth([(846, 544, 1), (810, 546), (778, 534, 1), (800, 562), (828, 566)]), fill(WHITE))
    # cheek bone cut + highlight
    cv.drawPath(smooth([(616, 372, 1), (668, 400), (720, 448), (752, 476, 1), (704, 462), (654, 430)]), fill(BLACK))
    cv.drawPath(smooth([(588, 330, 1), (584, 392), (602, 448), (640, 480, 1), (612, 440), (598, 392)]), fill(WHITE))
    # eye socket, brow, iris
    cv.drawPath(smooth([(580, 262, 1), (612, 250), (650, 268), (690, 316, 1), (650, 318), (612, 306)]), fill(BLACK))
    cv.drawPath(smooth([(606, 274, 1), (634, 272), (668, 300, 1), (634, 303)]), fill(WHITE))
    cv.drawPath(circle(640, 288, 10), fill(RED)); cv.drawPath(circle(642, 287, 4.6), fill(BLACK))
    cv.drawPath(smooth([(566, 250, 1), (608, 232), (654, 252), (694, 304, 1), (650, 268), (606, 250)]), fill(WHITE))
    # ear
    cv.drawPath(smooth([(550, 62, 1), (566, 104), (572, 150, 1), (548, 140), (540, 104)]), fill(BLACK))
    cv.drawPath(smooth([(553, 88, 1), (562, 116), (564, 142, 1), (550, 130)]), fill(WHITE))
    cv.restore()
    halftone(cv, inter(head, smooth([(446, 700, 1), (470, 470), (530, 330), (560, 470), (530, 700, 1)])), DEEP, 9, lambda x, y: max(0, min(.62, (y - 380) / 420)))
    # ---- checkered ribbon ------------------------------------------------------------------------
    rib = smooth([(28, 664, 1), (240, 640), (480, 652), (700, 640), (930, 604, 1), (922, 668, 1), (700, 704), (480, 716), (240, 704), (20, 728, 1)])
    cv.drawPath(rib, stroke(BLACK, 16)); cv.drawPath(rib, fill(WHITE))
    cv.save(); cv.clipPath(rib, True)
    for i in range(48):
        for j in range(5):
            if (i + j) % 2: continue
            x = 14 + i * 20; y = 600 + j * 21.5
            def f(px, py): 
                return float(np.polyval(RIB, px)) + (py - 600)
            q = [(x, y), (x + 20, y), (x + 20, y + 21.5), (x, y + 21.5)]
            cv.drawPath(poly([(a, f(a, b)) for a, b in q]), fill(BLACK))
    cv.restore()
    # ---- lettering -------------------------------------------------------------------------------
    t, _ = text_path('RUN WILD', 'racing-sans-one-400', 200, -4)
    t = place(t, 470, 778, w=860, h=150, stretch=True)
    t = warp(t, lambda x, y: (x - (y - 778) * .10, y - (x - 470) * .055))
    cv.drawPath(t, stroke(WHITE, 24)); cv.drawPath(t, stroke(BLACK, 11)); cv.drawPath(t, fill(RED))
    cv.save(); cv.clipPath(t, True)
    for k in range(4): cv.drawPath(warp(poly([(0, 806 + k * 13), (950, 806 + k * 13), (950, 810 + k * 13 + k * 1.6), (0, 810 + k * 13 + k * 1.6)]), lambda x, y: (x, y - (x - 470) * .055), 40), fill(WHITE))
    cv.restore()
    s, _ = text_path('RACING DIVISION  No.12  ARLINGTON TX', 'archivo-black-400', 26, 3.2)
    s = place(s, 492, 884, w=690); cv.drawPath(warp(s, lambda x, y: (x, y - (x - 470) * .055 ), 2), fill(WHITE))

if __name__ == '__main__':
    import sys
    render(lambda cv: (cv.clear(col('#1a1a1a')), mustang(cv)), sys.argv[1], 1.4)

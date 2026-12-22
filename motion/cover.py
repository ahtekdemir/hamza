"""Cover picture for the reel: python cover.py OUT.jpg   (1080 x 1920, words inside the area every crop keeps)"""
import sys

from scenes_b import *

PX, PY, PWID = 546, 1340, 556                            # centre and width of the print


def cover(c):
    bg(c, RED); rays(c, 0.55, 540, 1180, 1.0)
    for name, x, y, w, rot in (('star', 150, 372, 150, -16), ('star2', 925, 352, 176, 14)): item(c, name, x, y, w, rot, shadow=0.30, sdy=0.05)
    howdy_tee(c, 0, PX, PY, PWID / PRINT_AT[2])
    k = PWID / MPW; x, y, w, h = FRECT; poly = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]; d = (-0.80, -0.60)
    c.save(); c.translate(PX, PY); c.scale(k, k); c.rotate(-1.0); c.translate(-MX, -MY)
    soft_shadow(c, rr_path(x, y, w, h, 4), 10, 0, 6, 0.10)
    film_peel(c, poly, film_image(''), FRECT, d, 0.585, R=140, persp_k=0.00034, shadow=0.46)
    for sx, sy, r in ((925, 770, 44), (930, 1370, 34), (520, 1512, 30)): sparkle(c, sx, sy, r, 0.98, 18)
    c.restore()
    # words
    a, b = T('just one?', width=560), T('no minimums.', width=880)
    put(c, a, 540, 544, fill(WHITE)); put(c, b, 540, 690, fill(WHITE)); put(c, T('cowboydtf.com', width=400, track=-0.035), 540, 1790, fill(WHITE))


if __name__ == '__main__':
    r = Renderer(lambda c, t: cover(c), 2.0); im = r.raw(0)[..., 2::-1]
    cv2.imwrite(sys.argv[1], cv2.resize(np.ascontiguousarray(im), (W, H), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 95, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0x111111])

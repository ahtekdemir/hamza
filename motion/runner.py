"""The running cowboy as a jointed puppet.

The mascot picture shows one frozen running pose.  Here it is cut into torso, hips, arm, thigh, shin and boot;
hidden parts are painted in, and the pieces are moved by a run cycle whose key pose is the original picture.
Units are pixels of props/mascot_run.png (1064 x 1368).  He runs to the left.
"""
import math
import os

import cv2
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
H_NEAR, H_FAR = (705.0, 985.0), (628.0, 968.0)           # hip joints
KNEE = (566.0, 1047.0)                                   # knee of the picture's front leg
SHOULDER = (782.0, 648.0)
THIGH = math.hypot(H_NEAR[0] - KNEE[0], H_NEAR[1] - KNEE[1])
A_THIGH = math.degrees(math.atan2(H_NEAR[0] - KNEE[0], KNEE[1] - H_NEAR[1]))     # angles: 0 = straight down, + = forward (left)
A_SHIN = 32.0
ANKLE = 168.0                                            # knee to ankle
BOOT_A = (800.0, 1062.0)                                 # ankle of the side-view boot in the picture
BOOT_FLAT = 106.0                                        # turn that puts its sole on the ground

LEG = [(523, 985), (545, 965), (575, 945), (610, 930), (650, 921), (690, 920), (730, 928), (752, 945), (770, 975), (770, 1005), (757, 1022), (735, 1038),
       (700, 1055), (650, 1079), (627, 1091), (617, 1106), (601, 1134), (585, 1160), (562, 1197), (566, 1230), (548, 1268), (530, 1282), (506, 1272), (501, 1266), (509, 1250), (511, 1236), (505, 1215),
       (492, 1195), (470, 1175), (445, 1160), (418, 1152), (399, 1150), (385, 1130), (420, 1080), (450, 1040), (490, 990)]
BOOT_SOLE = [(399, 1150), (418, 1152), (445, 1160), (470, 1175), (492, 1195), (505, 1215), (511, 1236), (509, 1250), (501, 1268), (500, 1368), (200, 1368), (200, 1060), (400, 1060)]
BOOT_SIDE = [(780, 995), (793, 1003), (806, 1022), (814, 1045), (816, 1066), (813, 1090), (803, 1112), (787, 1126), (770, 1131), (770, 1190), (1064, 1190), (1064, 925), (860, 925), (780, 985)]
ARM = [(752, 563), (740, 570), (730, 585), (724, 605), (723, 630), (725, 655), (731, 678), (741, 699), (753, 714), (767, 723), (779, 721), (789, 712), (800, 715), (860, 717),
       (880, 752), (880, 930), (1064, 930), (1064, 540), (760, 540)]
BELT = [(486, 862), (505, 903), (524, 905), (545, 922), (568, 928), (592, 923), (608, 911), (640, 909), (680, 908), (705, 902), (735, 895), (757, 887), (780, 872), (794, 852)]
HIPS = [(503, 850), (508, 905), (514, 945), (526, 982), (550, 1010), (590, 1034), (645, 1050), (700, 1052), (738, 1036), (763, 1010), (782, 980), (793, 950), (796, 905), (791, 850)]


def _mask(shape, poly=None, disc=None):
    m = np.zeros(shape, np.uint8); s = 16
    if poly is not None: cv2.fillPoly(m, [np.int32(np.array(poly) * s)], 255, cv2.LINE_AA, 4)
    if disc is not None: cv2.circle(m, (int(disc[0] * s), int(disc[1] * s)), int(disc[2] * s), 255, -1, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


class Piece:
    """A cut-out with its blurred shadow; drawn so that its joint lands on a given point."""

    def __init__(self, rgb, a, joint, dark=None):
        ys, xs = np.nonzero(a > 0.002); x0, x1, y0, y1 = max(xs.min() - 2, 0), xs.max() + 3, max(ys.min() - 2, 0), ys.max() + 3
        o = np.dstack([rgb[y0:y1, x0:x1], a[y0:y1, x0:x1, None]]); self.at = (x0 - joint[0], y0 - joint[1])
        self.im = self._img(o); self.dark = self._img(np.dstack([o[..., :3] * np.array([0.60, 0.68, 0.78]), o[..., 3:]])) if dark else self.im
        k = 0.125; pad = 90; s = cv2.copyMakeBorder(o[..., 3], pad, pad, pad, pad, cv2.BORDER_CONSTANT); s = cv2.resize(s, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        s = cv2.GaussianBlur(s, (0, 0), 34 * k); self.sh = self._img(np.dstack([np.zeros((*s.shape, 3), np.float32), s])); self.k = 1 / k; self.pad = pad

    @staticmethod
    def _img(o):
        o = (np.clip(o, 0, 1) * 255 + 0.5).astype(np.uint8); return skia.Image.fromarray(np.ascontiguousarray(o), colorType=skia.kRGBA_8888_ColorType, copy=True)

    def draw(self, c, at, deg, shadow=False, far=False):
        c.save(); c.translate(*at); c.rotate(deg); c.translate(*self.at)
        if shadow: c.translate(-self.pad, -self.pad); c.scale(self.k, self.k); im = self.sh
        else: im = self.dark if far else self.im
        c.drawImage(im, 0, 0, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), skia.Paint(AntiAlias=True)); c.restore()


_p = {}


def pieces():
    if _p: return _p
    im = cv2.cvtColor(cv2.imread(os.path.join(HERE, 'props', 'mascot_run.png'), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32) / 255
    rgb, a = im[..., :3], im[..., 3]; h, w = a.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); m = lambda **k: _mask((h, w), **k)

    def spread(src, ok, blur):
        """Colour carried outwards from the pixels in ok (weights 0..1)."""
        num = cv2.GaussianBlur(src * ok[..., None], (0, 0), blur); den = cv2.GaussianBlur(ok, (0, 0), blur); return num / np.maximum(den, 1e-9)[..., None]

    def soft(d, r, q):
        """Disc with a soft rim, so that one cloth piece melts into the next."""
        return np.clip((r - np.hypot(xx - d[0], yy - d[1])) / q, 0, 1)

    leg, arm, sole, side = m(poly=LEG), m(poly=ARM), m(poly=BOOT_SOLE), m(poly=BOOT_SIDE)
    ux, uy = (KNEE[0] - H_NEAR[0]) / THIGH, (KNEE[1] - H_NEAR[1]) / THIGH; s = math.radians(A_SHIN); vx, vy = -math.sin(s), math.cos(s)
    before = np.clip((KNEE[0] - xx) * ux + (KNEE[1] - yy) * uy + 0.5, 0, 1); after = np.clip((xx - KNEE[0]) * vx + (yy - KNEE[1]) * vy + 0.5, 0, 1)
    knee = m(disc=(*KNEE, 77)); hip = soft(H_NEAR, 68, 16)
    # thigh and shin overlap in a round knee, so any bend stays closed
    _p['thigh'] = Piece(rgb, a * np.maximum(leg * np.maximum(before, soft(KNEE, 78, 22)) * np.clip((xx - 470) / 1.0, 0, 1), hip), H_NEAR, True)
    shin = a * leg * np.maximum(after, knee)
    _p['shin'] = Piece(rgb, shin, KNEE, True)
    _p['reach'] = Piece(rgb, np.maximum(shin, a * sole), KNEE, True)                   # shin with the boot seen from below, as in the picture
    # side-view boot: its shaft is continued upwards so that the trouser leg can cover the end
    ok = a * side * (xx > 824) * (xx < 850) * (yy > 990) * (yy < 1100); col = spread(rgb, ok, 24); ext = m(poly=[(738, 1034), (782, 1000), (830, 992), (830, 1122), (780, 1126), (742, 1098)])
    t = np.clip((xx - 800) / 34, 0, 1)[..., None]; body = rgb * t + col * (1 - t); shade = np.clip((xx - 752) / 84, 0, 1)[..., None]
    _p['boot'] = Piece(body * (0.55 + 0.45 * shade), np.maximum(a * side, ext * (1 - side)), BOOT_A, True)
    # arm turns on a round shoulder
    _p['arm'] = Piece(rgb, a * np.maximum(arm, m(disc=(*SHOULDER, 58)) * (xx > 760)), SHOULDER)
    # torso with the vest painted in behind the arm
    top = m(poly=[(0, 0), (w, 0), (w, 852), (794, 852)] + BELT[::-1] + [(486, 880), (0, 880)])
    vest = m(poly=[(640, 700), (640, 580), (700, 552), (752, 564), (772, 590), (784, 640), (788, 712), (788, 730), (700, 760)])
    okv = a * np.clip(1 - m(poly=ARM) * 1.0, 0, 1) * vest * (cv2.erode(1 - arm, np.ones((9, 9))) > 0.9); brown = spread(rgb, okv, 26) * 0.86
    f = (arm * vest)[..., None]; tor = rgb * (1 - f) + brown * f
    _p['torso'] = Piece(tor, a * top * np.maximum(1 - arm, vest), H_NEAR)
    # hips: plain denim where the front leg used to be
    hips = np.clip(cv2.GaussianBlur(m(poly=HIPS), (0, 0), 7) * 9 - 4, 0, 1); denim = a * hips * (yy > 905) * (yy < 1000) * (rgb[..., 2] > rgb[..., 0] + 0.16); smoothd = spread(rgb, denim, 26)
    inside = cv2.distanceTransform((hips > 0.5).astype(np.uint8), cv2.DIST_L2, 5); edge = np.clip(inside / 20, 0, 1)[..., None]
    keep = cv2.GaussianBlur(m(poly=[(640, 850), (800, 850), (800, 925), (752, 925), (690, 912), (640, 912)]), (0, 0), 4)[..., None]
    _p['hips'] = Piece((smoothd * (0.62 + 0.38 * edge)) * (1 - keep) + rgb * keep, hips, H_NEAR)
    return _p


# phase, thigh angle, knee bend, boot pitch (0 flat, - heel up).  Phase 0 = this foot lands.
KEYS = np.array([
    (0.00, 66, 34, 34), (0.06, 60, 54, 2), (0.14, 41, 76, 0), (0.22, 8, 60, -10), (0.30, -24, 42, -46), (0.38, -32, 62, -80),
    (0.47, -24, 82, -108), (0.57, 2, 106, -112), (0.67, 36, 112, -80), (0.77, 66, 92, -28), (0.86, 76, 56, 18), (0.94, 72, 38, 34)], float)


def _cycle(ph, col):
    """Smooth periodic curve through the keys."""
    ph %= 1.0; n = len(KEYS); i = int(np.searchsorted(KEYS[:, 0], ph, side='right')) - 1
    k = lambda j: (KEYS[j % n, 0] + (j // n), KEYS[j % n, col])
    (t0, v0), (t1, v1), (t2, v2), (t3, v3) = k(i - 1), k(i), k(i + 1), k(i + 2); u = (ph - t1) / (t2 - t1)
    m1, m2 = (v2 - v0) / (t2 - t0) * (t2 - t1), (v3 - v1) / (t3 - t1) * (t2 - t1)
    return (2 * u ** 3 - 3 * u * u + 1) * v1 + (u ** 3 - 2 * u * u + u) * m1 + (-2 * u ** 3 + 3 * u * u) * v2 + (u ** 3 - u * u) * m2


def _leg(c, ph, hip, far, shadow):
    P = pieces(); ph %= 1.0; a, k, q = (_cycle(ph, j) for j in (1, 2, 3)); s = a - k
    kx, ky = hip[0] - math.sin(math.radians(a)) * THIGH, hip[1] + math.cos(math.radians(a)) * THIGH
    if ph > 0.90 or ph < 0.03: P['reach'].draw(c, (kx, ky), s - A_SHIN, shadow, far)
    else:
        ax, ay = kx - math.sin(math.radians(s)) * ANKLE, ky + math.cos(math.radians(s)) * ANKLE
        P['boot'].draw(c, (ax, ay), BOOT_FLAT + q, shadow, far); P['shin'].draw(c, (kx, ky), s - A_SHIN, shadow, far)
    P['thigh'].draw(c, hip, a - A_THIGH, shadow, far)


def draw_runner(c, ph, shadow=False):
    """The cowboy at run phase ph (one unit = two steps; the near foot lands at 0, the far foot at 0.5)."""
    P = pieces(); sw = 0.5 - 0.5 * math.cos(2 * math.pi * (ph - 0.95))
    _leg(c, ph + 0.5, H_FAR, True, shadow)
    P['hips'].draw(c, H_NEAR, 0, shadow); _leg(c, ph, H_NEAR, False, shadow)
    P['torso'].draw(c, H_NEAR, 0, shadow); P['arm'].draw(c, SHOULDER, 46 * sw - 4, shadow)


_low = []


def lowest(ph):
    """Height of the lowest boot sole at this phase (picture px), so that the standing foot can be kept on the ground."""
    if not _low:
        k, n = 0.2, 60; v = []
        for i in range(n):
            sf = skia.Surface(260, 330); c = sf.getCanvas(); c.clear(0); c.scale(k, k); c.translate(100, 0)
            _leg(c, i / n + 0.5, H_FAR, True, False); _leg(c, i / n, H_NEAR, False, False)
            a = sf.makeImageSnapshot().toarray()[..., 3]; v.append((np.nonzero(a.max(axis=1) > 128)[0].max() + 1) / k)
        w = np.exp(-0.5 * (np.arange(-4, 5) / 1.6) ** 2); w /= w.sum(); v = np.array(v); _low.extend(sum(w[j + 4] * np.roll(v, -j) for j in range(-4, 5)))
    x = (ph % 1.0) * len(_low); i = int(x); return _low[i % len(_low)] * (1 - x + i) + _low[(i + 1) % len(_low)] * (x - i)


def lift(ph):
    """0 while a foot is on the ground, a jump of height 1 between push-off and landing."""
    u = (2 * ph) % 1.0; return math.sin(math.pi * (u - 0.56) / 0.44) if u > 0.56 else 0.0

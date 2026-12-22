"""Second half: the herd, print, ship, press, peel, reveal, fold, end card."""
from kit import *
from runner import draw_runner, lift, lowest
import art
import scenes_a as A
from props.layout import MACRO_PRINT, MACRO_SIZE, PRINT_AT, TEE_SIZE, WINK_BOX

TEE_AR = TEE_SIZE[1] / TEE_SIZE[0]


# ---------------------------------------------------------------- 7. "just one?" "whole herd?" "no minimums."
def circle_wipe(c, t, x, y):
    """A red disc behind the jumping sun swells until it is the background."""
    if t < 7.60: return
    u = prog(t, 7.60, 0.42); r = lerp(0, 190, back_out(prog(t, 7.60, 0.16), 1.4)) + 1420 * CIRCLE(u)
    c.drawCircle(x, y, r, fill(RED))


def whip(f, dist, over=0.115):
    """Fan whip: constant speed up, 11.5% H overshoot, falls back in 11 frames. Returns y offset."""
    n = 6.0
    if f <= 0: return dist
    if f < n: return lerp(dist, -over * H, f / n)
    return -over * H * (1 - bezier(.23, 0, .36, 1.1)((f - n) / 11))


FAN = ['tee_p_star', 'tee_p_lucky', 'tee_p_mama', 'tee_p_wildcats', 'tee_p_sun', 'tee_p_cactus', 'tee_p_flower', 'tee_p_rodeo', 'tee_p_bolt']
ONE_F, WAIT = 7.93, (540, 1000, 85)                      # the navy shirt starts to whip up; where the sun waits for it


def one_tee_place(t):
    """The shirt of "just one?": middle and width."""
    q = bezier(.5, 0, .2, 1)(prog(t, WHOLE - 0.03, 0.32))
    return 540, lerp(1205, 1262, smooth(prog(t, WHOLE - 0.03, 0.32))) + whip(F(t, ONE_F), 1500), lerp(770, 560, q)


def _catch():
    """The moment the chest of the rising shirt reaches the waiting sun."""
    t = ONE_F
    while one_tee_place(t)[1] + A.SUN_PRINT[1] * one_tee_place(t)[2] > WAIT[1]: t += 0.001
    return t


def free_sun(c, t):
    """From the gang sheet through the air onto the navy shirt."""
    if not A.SUN_OFF <= t < CATCH: return
    x0, y0, r0 = A.sheet_sun(A.SUN_OFF); u = prog(t, A.SUN_OFF, 0.38); v = 4 * u * (1 - u); q = t - A.SUN_OFF - 0.38
    x = lerp(x0, WAIT[0], smooth(u)); y = lerp(y0, WAIT[1], u ** 1.8) - 170 * v * (1 - 0.3 * u) + (-22 * math.sin(clamp(q / 0.22) * math.pi) if q > 0 else 0)
    sun_dot(c, x, y, lerp(r0, WAIT[2], smooth(u)), rays=1.0, spin=8 + 14 * (A.SUN_OFF - 5) + lerp(0, -27, smooth(u)) , sx=1 - 0.08 * v, sy=1 + 0.10 * v, look=(0, 1.6 * smooth(clamp((t - 7.80) / 0.1))))


def sun_at(t):
    x0, y0, _ = A.sheet_sun(A.SUN_OFF); u = prog(t, A.SUN_OFF, 0.38)
    return lerp(x0, WAIT[0], smooth(u)), lerp(y0, WAIT[1], u)


BACK = ['tee_p_bolt', 'tee_p_rodeo', 'tee_p_flower', 'tee_p_lucky', 'tee_p_mama', 'tee_p_star', 'tee_p_wildcats', 'tee_p_cactus']


def fan(c, t):
    pull = bezier(.21, .31, .1, .75)(prog(t, POUR - 0.02, 0.9))
    c.save(); c.translate(540, 1290); z = lerp(1.0, 0.86, pull) * (1 + 0.01 * (t - 8)); c.scale(z, z); c.translate(-540, -1290 + 190 * pull)
    def one_tee(name, x, y, w, rot, f, start, over, sh):
        if f > 0: item(c, name, x, y + whip(f, start, over), w, rot, shadow=sh, sdy=0.05, blur=0.04)
    for j in (0, 7, 1, 6, 2, 5, 3, 4):                   # back row, seen between the shoulders
        i = j - 3.5; k = abs(i); f = F(t, WHOLE + 0.09 + 0.030 * k)
        op = 1 - math.exp(-0.30 * max(0, f - 3))
        one_tee(BACK[j], 540 + i * 212 * op + 5 * noise1(t * 1.9 + j, j), 1010 + k ** 1.7 * 14 * op + 6 * noise1(t * 2.3 + j * 1.7, j + 5), 400, i * 5.0 * op + 1.2 * noise1(t * 1.6 + j, j + 3), f, 1350, 0.06, 0.22)
    for i in (-4, 4, -3, 3, -2, 2, -1, 1, 0):
        k = abs(i); f = F(t, ONE_F) if i == 0 else F(t, WHOLE + 0.01 + 0.040 * k + (0.02 if i > 0 else 0))
        op = 1 - math.exp(-0.30 * max(0, f - 3)) if i else 1
        if i == 0:                                       # the hero: plain until it has caught the sun
            x, y, w = one_tee_place(t); far = smooth(clamp((t - CATCH) / 0.3))
            if f > 0: item(c, FAN[4] if t >= CATCH else 'tee_navy', x, y + 7 * noise1(t * 2.1, 0) * far, w, 1.3 * noise1(t * 1.7, 2) * far + kick_b(t, WHOLE + 0.03, 5), shadow=0.30, sdy=0.05, blur=0.04)
            continue
        w = 480 - 14 * k
        y = 1250 + (k ** 1.6) * 30 * op + 7 * noise1(t * 2.1 + i * 1.3, i)
        one_tee(FAN[i + 4], 540 + i * 196 * op, y, w, i * 7.0 * op + 1.3 * noise1(t * 1.7 + i, i + 2), f, 1350, 0.075, 0.30)
    c.restore()


def kick_b(t, t0, a, hz=2.2, d=6.0):
    x = t - t0
    return a * math.exp(-d * x) * math.sin(2 * math.pi * hz * x) if x > 0 else 0.0


def ripple(c, L, x, y, t, t0, col, exit_t=None, rise=230, stag=0.8, k=0.30, out=0.10):
    """A line of white letters that comes up in a ripple and can launch up again."""
    f = F(t, t0)
    up = -H * out * launch(f, F(exit_t, t0), 0.42) if exit_t else 0.0
    def fx(i, g):
        q = f - i * stag
        return None if q < -2 else (0, rise * settle(q, k) + up, 5 * settle(q, k), 1, 1.0 if q > 0 else 0.0)
    letters(c, L, x, y, lambda g, a: fill(col, a), fx)


CATCH = _catch()


def caught(c, t):
    """Rings and sparks when the shirt has caught the sun."""
    q = t - CATCH
    if not 0 < q < 0.5: return
    x, y, w = one_tee_place(t); x += A.SUN_PRINT[0] * w; y += A.SUN_PRINT[1] * w; r = A.SUN_PRINT[2] * w
    for i in range(2):
        u = prog(q, 0.07 * i, 0.36)
        if 0 < u < 1: c.drawCircle(x, y, lerp(1.5, 3.7, pow_out(u, 2.2)) * r, stroke(SUN, lerp(20, 1, u), 1 - u))
    u = q / 0.5; e = pow_out(u, 2.4)
    for i in range(12):
        a = math.radians(i * 30 + 11); d = r * (1.7 + (2.4 + 0.9 * (i % 3)) * e)
        sparkle(c, x + math.cos(a) * d, y + math.sin(a) * d, (40, 26, 32)[i % 3] * (1 - u ** 2), 1, 60 * u + i * 20, (WHITE, SUN_L)[i % 2], 0.22)


def herd(c, t, bg_on=True):
    if bg_on: bg(c, RED)
    x = -W * 0.20 * launch(F(t, HERD), F(PRINT, HERD), 0.30) if t > 9.9 else 0.0
    c.save(); c.translate(x, 0)
    if t < 9.7:
        if t < WHOLE + 0.12: ripple(c, T('just one?', width=830), 540, 520, t, JUST, WHITE, exit_t=WHOLE, stag=0.55, k=0.34)
        if t > WHOLE - 0.1: ripple(c, T('whole herd?', width=880), 540, 520, t, WHOLE, WHITE, stag=0.40, k=0.36)
    if t > POUR:                                         # cream pours from the top
        u = bezier(.30, .30, .12, .97)(prog(t, POUR, 0.58)); level = lerp(-200, 860, u) + 26 * smooth(prog(t, 9.7, 0.8))
        p = pour(level, t, amp=lerp(135, 48, u), sag=70 * (1 - 0.5 * u), seed=1.7, x0=-200, x1=W + 400)
        c.drawPath(p, fill(CREAM))
    fan(c, t); free_sun(c, t); caught(c, t)
    if t > MINIMUMS - 0.22:
        a, b = T('no', width=400), T('minimums.', width=880)
        fb, fa = F(t, MINIMUMS) + LAND_F, F(t, NO) + LAND_F  # lower word lands first, "no" drops on top of it
        hit = t - NO; q = 0.10 * math.exp(-hit * 12) * math.cos(hit * 30) if hit > 0 else 0.0
        c.save(); c.translate(540, 745 + H * drop_word(fb)); c.scale(1 + 0.35 * q, 1 - q); c.drawPath(b.path, fill(NAVY)); c.restore()
        put(c, a, 540, 545 + H * drop_word(fa), fill(RED))
    c.restore()


# ---------------------------------------------------------------- 8. "we print it."
FILM_W, FILM_H = 560, 640


def film_back(c, w=FILM_W, h=FILM_H):
    """The printed transfer seen through its film. Origin top centre."""
    c.drawRRect(rr(-w / 2, 0, w, h, 16), fill(rgb('#F3F7FF'), 0.34))
    c.save(); c.clipRRect(rr(-w / 2, 0, w, h, 16), True)
    c.save(); c.rotate(24); c.drawRect(skia.Rect.MakeXYWH(-60, -500, 74, 1600), fill(WHITE, 0.13)); c.drawRect(skia.Rect.MakeXYWH(40, -500, 22, 1600), fill(WHITE, 0.13)); c.restore()
    k = w * 0.90 / art.HOWDY_W; c.save(); c.translate(-w * 0.45, h / 2 + 6 - art.HOWDY_H * k / 2); c.scale(k, k); c.drawPicture(art.HOWDY); c.restore()
    c.restore()
    c.drawRRect(rr(-w / 2 + 1.5, 1.5, w - 3, h - 3, 15), stroke(WHITE, 3, 0.65))


def printer(c, t):
    """A friendly navy roll printer. Origin: centre of the body."""
    buzz = 0.0
    for k in range(4):
        q = t - (10.75 + 0.125 * k)
        if 0 < q < 0.10: buzz = 3.0 * math.sin(q * 260) * (1 - q / 0.10)
    c.save(); c.translate(0, buzz)
    body = rr_path(-400, -118, 800, 236, 62)
    soft_shadow(c, body, 34, 0, 30, 0.30)
    c.drawPath(body, fill(NAVY, 1, Shader=lin_grad((0, -118), (0, 118), [rgb('#2C4793'), NAVY, rgb('#0F1D45')], [0, 0.5, 1])))
    c.drawRRect(rr(-372, -96, 744, 44, 22), fill(WHITE, 0.10))
    c.drawRRect(rr(-330, 62, 660, 30, 15), fill(rgb('#070D22')))
    im = pic('hat_cream'); draw_image(c, im, -230, -8, 170)
    on = 1.0 if (t * 8) % 1 < 0.55 else 0.35
    c.drawCircle(300, -4, 17, fill(TEAL, 0.25 + 0.75 * on)); c.drawCircle(250, -4, 11, fill(SUN)); c.drawCircle(212, -4, 11, fill(WHITE, 0.35))
    c.drawRRect(rr(-108, -24, 250, 40, 20), fill(WHITE, 0.10))
    pr = smooth(prog(t, 10.70, 0.55)); c.drawRRect(rr(-102, -18, 238 * max(0.12, pr), 28, 14), fill(RED))
    c.restore()


def feed(t):
    s = 0.0
    for k in range(4): s += pow_out(prog(t, 10.75 + 0.125 * k, 0.105), 3)
    return s / 4


def print_it(c, t):
    bg(c, CREAM)
    f = F(t, PRINT); out = -W * 0.24 * launch(f, F(SHIP, PRINT), 0.34)
    xb = 1180 * settle(f + 4.6, 0.235) + out; x = 1250 * settle(f + 2.8, 0.25) + out
    lobe = 0.30 * math.exp(-((f - 7) / 5) ** 2)
    c.drawPath(blob(540 + xb, 1290, 585 + 30 * math.exp(-0.2 * f), 690, t, 2.0, 0.075, 9, lobe, 2.6), fill(RED))
    c.save(); c.translate(540 + x, 890); c.rotate(2.6 * settle(f, 0.2) - 1.2 * launch(f, 30, 0.3))
    L = 36 + (FILM_H - 4) * feed(t)
    c.save(); c.clipRect(skia.Rect.MakeLTRB(-500, 76, 500, 1200))  # film comes out of the slot
    c.translate(0, 76 + L - FILM_H)
    sw = 1.2 * math.sin(t * 9) * feed(t); c.rotate(sw * 0.4)
    c.save(); c.translate(0, 10); soft_shadow(c, rr_path(-FILM_W / 2, 0, FILM_W, FILM_H, 16), 18, 0, 14, 0.20); c.restore()
    film_back(c); c.restore()
    printer(c, t)
    c.restore()
    # words, spoken rhythm
    La = T('we print it.', width=870); words = La.words()
    for i, w in enumerate(words):
        q = f + 1.0 - i * 3.0
        if q <= 0: continue
        dx = 330 * settle(q, 0.32) + out * 1.05; a = clamp((q + 1.2) / 2.4)
        c.save(); c.translate(540 + dx, 490)
        for g in w: c.save(); c.translate(g.x, g.y); c.drawPath(g.path, fill(RED if i == 1 else NAVY, a)); c.restore()
        c.restore()


# ---------------------------------------------------------------- 9. "we ship it."
def runner_x(t):
    f = F(t, SHIP)
    x = 540 + 1250 * settle(f + 3.0, 0.24) - 2.0 * f
    x += 74 * smooth(prog(t, 12.14, 0.16))                # wind-up
    z = t - 12.30
    return x - (9000 * z * z + 900 * z if z > 0 else 0)


def run_phase(t):
    """A foot lands on every eighth note (11.75, 12.0, 12.25); the legs whirl when he dashes off."""
    z = max(0.0, t - 12.27); return (t - 11.75) / 0.5 + 14 * z * z


def ship_it(c, t):
    bg(c, RED)
    f = F(t, SHIP); x = runner_x(t); gy = 1716
    # speed lines
    for i in range(9):
        y = 640 + i * 118 + 30 * math.sin(i * 2.3); sp = 2300 + 500 * ((i * 37) % 5); ln = 170 + 60 * ((i * 13) % 4)
        xx = ((i * 431 + t * sp) % (W + 900)) - 500
        c.drawRRect(rr(xx, y, ln, 9, 4.5), fill(WHITE, 0.26))
    # the lasso is the road
    ph = run_phase(t); hop = lift(ph)
    pts = []
    for i in range(13):
        px = -160 + i * 120; dip = 24 * math.exp(-((px - (x - 40)) / 150) ** 2) * (1 - hop)
        pts.append((px, gy + 13 * math.sin(px * 0.006 + t * 5) + dip))
    c.save(); shift = (t * 1500) % (54 * 0.62)
    rope(c, smooth_open([(p[0] + shift - 33, p[1]) for p in pts]).detach(), 0, 1, 54, None, GOLD, GOLD_D, GOLD_L); c.restore()
    # dust puffs at each footfall
    for t0 in (11.56, 11.81, 12.06, 12.31, 12.36, 12.41):
        q = t - t0
        if 0 < q < 0.42:
            u = q / 0.42; bx = runner_x(t0) + 60 + 520 * u
            for j, (ox, oy, rr0) in enumerate(((0, 0, 50), (64, -28, 36), (-46, -20, 32), (20, -62, 22))):
                c.drawCircle(bx + ox * (0.5 + u), gy - 30 + oy * (0.6 + 0.8 * u) - 50 * u, rr0 * (0.35 + 0.9 * pow_out(u, 2)) * (1 - u ** 3), fill(CREAM, 0.95))
    z = t - 12.30; lean = 9 * smooth(prog(t, 12.14, 0.16)) - (26 * smooth(clamp(z / 0.10)) if z > 0 else 0)
    sx = 1 + (0.45 * smooth(clamp(z / 0.10)) if z > 0 else 0) + 0.10 * settle(f, 0.18)
    c.save(); c.translate(x, gy + 8 - 44 * hop); c.rotate(lean + 2.0 * math.sin(2 * math.pi * (ph - 0.1)) - 5 * settle(f, 0.2))
    down = math.sin(math.pi * ((2 * ph) % 1.0) / 0.56) if (2 * ph) % 1.0 < 0.56 else 0.0          # weight on the standing leg
    c.scale(sx * (1 + 0.030 * down), (1 - 0.040 * down) / math.sqrt(sx)); k = 800 / 1064; c.scale(k, k); c.translate(-532, -lowest(ph))
    c.save(); c.translate(0, 40); c.saveLayerAlpha(None, 52); draw_runner(c, ph, shadow=True); c.restore(); c.restore()
    draw_runner(c, ph); c.restore()
    L = T('we ship it.', width=850); out = -W * 0.22 * launch(f, 30, 0.36)
    for i, w in enumerate(L.words()):
        q = f + 1.0 - i * 2.7
        if q <= 0: continue
        dx = 420 * settle(q, 0.32) + out
        for g in w: c.save(); c.translate(540 + g.x + dx, 470); c.drawPath(g.path, fill(WHITE, clamp((q + 1.2) / 2.4))); c.restore()
    u = back_out(prog(t, 11.75, 0.22), 1.9)
    if t > 11.75:
        c.save(); c.translate(540 + out, 592); c.scale(lerp(0.2, 1, u), u if u > 0.02 else 0.02); c.rotate(-2.0)
        c.drawRRect(rr(-258, -54, 516, 108, 54), fill(WHITE)); put(c, T('nationwide', size=80, track=-0.045), 0, 27, fill(RED)); c.restore()


# ---------------------------------------------------------------- 10. "press"
TABLE = 1190


def shake(t, t0, amp=30, d=13):
    q = t - t0
    if q <= 0: return 0.0, 0.0
    e = amp * math.exp(-d * q); return e * math.sin(q * 95) * 0.6, e * math.cos(q * 80)


def press(c, t):
    bg(c, CREAM)
    f = F(t, PRESS)
    dx, dy = shake(t, SLAM); c.save(); c.translate(dx, dy)
    # bed of the press with shirt and film on it
    e = 900 * settle(f + 2.2, 0.50)
    c.save(); c.translate(e, 0)
    soft_shadow(c, rr_path(60, TABLE + 26, 960, 90, 30), 30, 0, 40, 0.25)
    c.drawRRect(rr(330, TABLE + 90, 420, 900, 40), fill(rgb('#0F1D45')))
    c.drawRRect(rr(40, TABLE + 26, 1000, 92, 34), fill(NAVY, 1, Shader=lin_grad((0, TABLE + 26), (0, TABLE + 118), [rgb('#34509F'), NAVY])))
    c.drawRRect(rr(96, TABLE + 6, 888, 26, 13), fill(rgb('#24408C'))); c.drawRRect(rr(150, TABLE - 3, 780, 12, 6), fill(WHITE))
    c.restore()
    # the hot plate hovers, winds up, slams
    hover = 572 + 12 * math.sin((t - PRESS) * 9); wind = 70 * smooth(prog(t, 12.70, 0.15)); fall = prog(t, 12.87, SLAM - 12.87)
    py = lerp(hover - wind, TABLE - 8, pow_in(fall, 2.2))
    if t > SLAM: py = TABLE - 8 - 16 * math.exp(-(t - SLAM) * 16) * abs(math.sin((t - SLAM) * 30))
    # the word gets flattened
    L = T('press', width=880); Y = T('you', size=250); lift = L.xh + 88        # "you" stands on "press"
    room = TABLE - 4 - py; asc = lift + Y.xh + 14
    sy = 1.0 if room >= asc else max(0.03, room / asc)
    sx = 1 + 0.11 * (1 - sy)
    c.save(); c.translate(540 + e, TABLE - 1); c.scale(sx, sy); c.drawPath(L.path, fill(RED))
    g = spr(F(t, 12.53), 2.3, 0.5) if t > 12.53 else 0.0
    if g > 0.01: c.save(); c.translate(-232, -lift); c.scale(g, g); c.drawPath(Y.path, fill(NAVY)); c.restore()
    c.restore()
    item(c, 'platen', 540 + 1.25 * 900 * settle(f + 1.6, 0.46) , py, 1010, 3.0 * settle(f, 0.22), shadow=0.0, ay=1.0)
    if t < SLAM: c.drawOval(skia.Rect.MakeLTRB(120, TABLE - 22, 960, TABLE + 22), fill(INK, 0.16 * fall))
    c.restore()


PUFFS = []


def _puffs():
    import random
    r = random.Random(5)
    for i in range(54):
        side = -1 if i % 2 else 1
        a = r.uniform(-0.95, 0.75); d = r.uniform(180, 1250)
        PUFFS.append((side, a, d, r.uniform(180, 380), r.uniform(0, 0.16), r.uniform(0, 6)))


_puffs()


def steam(c, t):
    """Cartoon steam: bursts from the closed press, fills the frame, then parts."""
    q = t - 13.03
    if q <= 0 or t > 13.98: return
    part = pow_in(prog(t, 13.42, 0.48), 1.7)
    cover = smooth(prog(t, 13.22, 0.12)) * (1 - smooth(prog(t, 13.42, 0.08)))      # hides the change of picture behind the clouds
    if cover > 0: bg(c, alpha(mix(CREAM, rgb('#D9C9AE'), 0.35), cover))
    puffs = []
    for i, (s, a, d, r, dl, ph) in enumerate(PUFFS):
        u = pow_out(prog(q, dl * 0.7, 0.40), 2.3)
        if u <= 0: continue
        x = 540 + s * (400 * min(1, u * 1.8) + math.cos(a) * d * u - 480 * u * (i % 3 == 0)); y = TABLE - 10 + math.sin(a) * d * u * 1.25 - 160 * u * u - 170 * q
        x += s * (1500 * part) + (0 if i % 5 else -300 * s * part); y -= 260 * part
        puffs.append((x, y, r * (0.18 + 1.02 * u) * (1 + 0.30 * q + 0.05 * math.sin(t * 7 + ph)) * (1 - 0.35 * part)))
    for j, (x, y, r) in enumerate(puffs):                # each puff is a little cloud: lumps round a soft white heart
        lumps = [(x + 0.60 * r * math.cos(k * 0.785 + j * 1.7 + 1.1 * q), y + 0.60 * r * math.sin(k * 0.785 + j * 1.7 + 1.1 * q), r * (0.40 + 0.09 * math.sin(k * 2.4 + j))) for k in range(8)]
        for lx, ly, lr in sorted(lumps, key=lambda v: v[1]):
            g = skia.GradientShader.MakeRadial((lx - 0.25 * lr, ly - 0.40 * lr), 1.55 * lr, [WHITE, WHITE, rgb('#EFE6D8')], [0, 0.50, 1.0])
            c.drawCircle(lx, ly, lr, fill(WHITE, 1, Shader=g))
        g = skia.GradientShader.MakeRadial((x, y - 0.10 * r), 0.86 * r, [WHITE, WHITE, alpha(WHITE, 0)], [0, 0.62, 1.0])
        c.drawCircle(x, y - 0.10 * r, 0.86 * r, fill(WHITE, 1, Shader=g))


def peel_word(c, t):
    """The word rides on the cloud, so it never covers the print."""
    q = t - 13.20
    if not 0 < q < 0.50: return
    k = back_out(prog(t, 13.20, 0.14), 1.8); out = pow_in(prog(t, 13.56, 0.14), 2)
    c.save(); c.translate(540 - 1100 * out, 900 - 500 * out); c.rotate(-14 * out); c.scale(k, k); put(c, T('peel', width=760), 0, 110, fill(RED)); c.restore()


# ---------------------------------------------------------------- 11. "peel"
MX, MY = MACRO_PRINT[0] * MACRO_SIZE[0] - (MACRO_SIZE[0] - W) / 2, MACRO_PRINT[1] * MACRO_SIZE[1] - (MACRO_SIZE[1] - H) / 2
MPW = MACRO_PRINT[2] * MACRO_SIZE[0]                     # printed width on screen, px
FRECT = (MX - MPW / 2 - 40, MY - MPW * 0.517 - 44, MPW + 80, MPW * 1.034 + 88)
_film = {}


def film_image(word=None):
    """The film lying flat: frosted view of the print, gloss, and the word that leaves with it."""
    if word in _film: return _film[word]
    x, y, w, h = FRECT; s = skia.Surface(int(w), int(h)); c = s.getCanvas(); c.clear(0)
    c.save(); c.translate(-x, -y)
    p = skia.Paint(AntiAlias=True); p.setImageFilter(skia.ImageFilters.Blur(9, 9)); m = pic('macro_howdy')
    p.setColorFilter(skia.ColorFilters.Matrix([0.52, 0.34, 0.10, 0, 0.02, 0.16, 0.70, 0.10, 0, 0.02, 0.16, 0.34, 0.46, 0, 0.03, 0, 0, 0, 1, 0]))
    c.drawImage(m, -(MACRO_SIZE[0] - W) / 2, -(MACRO_SIZE[1] - H) / 2, HQ, p); c.restore()
    c.drawRect(skia.Rect.MakeWH(w, h), fill(rgb('#E9EFFB'), 0.50))
    g = lin_grad((0, 0), (w, h), [alpha(WHITE, a) for a in (0.0, 0.0, 0.30, 0.04, 0.0, 0.16, 0.0)], [0, 0.22, 0.30, 0.38, 0.62, 0.70, 0.80])
    c.drawRect(skia.Rect.MakeWH(w, h), fill(WHITE, 1, Shader=g))
    if word: L = T(word, width=770); c.save(); c.translate(w / 2, h / 2 + L.xh * 0.42); c.drawPath(L.path, fill(NAVY)); c.restore()
    c.drawRect(skia.Rect.MakeLTRB(2, 2, w - 2, h - 2), stroke(WHITE, 4, 0.75))
    _film[word] = s.makeImageSnapshot().withDefaultMipmaps(); return _film[word]


def peel_u(t):
    lift = 0.115 * back_out(prog(t, 13.66, 0.24), 1.7) + (0.006 * math.sin(t * 70) * (1 - prog(t, 13.9, 0.1)) if 13.72 < t < 14.0 else 0)
    return lift + (1.0 - 0.115) * bezier(.48, .02, .62, .96)(prog(t, PEEL, 0.94))


def macro(c, t, which='macro_howdy', z=1.0):
    im = pic(which); c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-im.width() / 2, -im.height() / 2)
    c.drawImage(im, 0, 0, HQ, skia.Paint(AntiAlias=True)); c.restore()


def peel(c, t):
    z = 1.0 + 0.030 * smooth(prog(t, 13.4, 1.6)); dx, dy = (2.5 * noise1(t * 9, 1), 2.5 * noise1(t * 8, 7)) if t > PEEL else (0, 0)
    c.save(); c.translate(W / 2 + dx, MY + dy); c.scale(z, z); c.rotate(-0.8 + 0.8 * smooth(prog(t, 13.4, 1.6))); c.translate(-W / 2, -MY)
    macro(c, t)
    x, y, w, h = FRECT; poly = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    u = peel_u(t)
    if u < 0.995 and t < 15.0:
        soft_shadow(c, rr_path(x, y, w, h, 4), 10, 0, 6, 0.18 * (1 - u))
        d = (-0.80, -0.60); off = 1000 * pow_in(prog(t, 14.78, 0.18), 2.0)      # snaps away at the end
        poly = [(px + d[0] * off, py + d[1] * off) for px, py in poly]
        film_peel(c, poly, film_image(), (x + d[0] * off, y + d[1] * off, w, h), d, u, R=lerp(70, 150, smooth(u * 2)), persp_k=0.00034, shadow=0.42)
        # glints along the lifting edge
        pr = [q[0] * d[0] + q[1] * d[1] for q in poly]; s0, s1 = min(pr), max(pr); at = lerp(s0, s1, u)
        if 0.12 < u < 0.97:
            for i in range(5):
                k = ((i * 0.37 + t * 1.9) % 1.0); n = (-d[1], d[0]); off = (i - 2) * 190
                gx, gy = d[0] * (at - 46 - 60 * k) + n[0] * off, d[1] * (at - 46 - 60 * k) + n[1] * off
                gx += 0; cx0 = (x + w / 2) - ((x + w / 2) * n[0] + (y + h / 2) * n[1]) * 0
                base = (x + w / 2) * n[0] + (y + h / 2) * n[1]; gx += n[0] * base; gy += n[1] * base
                if x < gx < x + w and y < gy < y + h: sparkle(c, gx, gy, 34 * math.sin(math.pi * k), 0.95, 20)
    c.restore()


# ---------------------------------------------------------------- 12. the finished shirt
FULL_W = 1040
TX, TY = 540, 1010                                       # centre of the print on screen when at rest


def howdy_tee(c, t, x, y, w, wink=0):
    """Shirt with the print centred on (x, y), w = shirt width in px."""
    im = pic('tee_howdy'); k = w / TEE_SIZE[0]; ox, oy = PRINT_AT[0] * w, PRINT_AT[1] * w * TEE_AR
    s, pad = shadow_of('tee_howdy', 0.045)
    ww = w * (1 + 2 * pad); p = skia.Paint(AntiAlias=True); p.setAlphaf(0.34); c.save(); c.translate(x - ox + w / 2, y - oy + w * TEE_AR / 2 + 0.05 * w); q = ww / s.width(); c.scale(q, q); c.drawImage(s, -s.width() / 2, -s.height() / 2, HQ, p); c.restore()
    c.save(); c.translate(x - ox, y - oy); c.scale(k, k); c.drawImage(im, 0, 0, HQ, skia.Paint(AntiAlias=True))
    if wink: c.drawImage(pic(f'wink_{wink}'), WINK_BOX[0], WINK_BOX[1], HQ, skia.Paint(AntiAlias=True))
    c.restore()


def rays(c, t, x, y, a):
    if a <= 0: return
    c.save(); c.translate(x, y); c.rotate(t * 11); p = skia.Path()
    for i in range(14):
        b = 2 * math.pi * i / 14; e = 2 * math.pi / 28
        p.moveTo(0, 0); p.lineTo(math.cos(b) * 1900, math.sin(b) * 1900); p.lineTo(math.cos(b + e) * 1900, math.sin(b + e) * 1900); p.close()
    c.drawPath(p, fill(WHITE, 1, Shader=rad_grad((0, 0), 1500, [alpha(rgb('#FF7A5E'), 0.85 * a), alpha(rgb('#FF6A50'), 0.30 * a), alpha(RED, 0)], [0, 0.55, 1]))); c.restore()


POPS = [('star', 200, -62, 700, 150), ('star2', 330, 28, 660, 170), ('star', 120, 205, 690, 140), ('star2', 260, 152, 600, 120), ('star', 180, -118, 640, 120), ('star2', 90, -20, 720, 110)]


def wink_state(t):
    q = t - 15.46
    if q < 0 or q > 0.50: return 0
    return 1 if q < 0.035 or q > 0.465 else 2


def reveal_bg(c, t):
    bg(c, RED); rays(c, t, TX, TY, smooth(prog(t, 14.95, 0.25)) * (1 - smooth(prog(t, 15.95, 0.35))))


def tee_zoom(t):
    """Shirt size after the peel, 1 = resting size when the fold starts."""
    f = F(t, 14.90); ratio = MPW * 1.03 / (PRINT_AT[2] * FULL_W)
    e = math.exp(-0.24 * f) if f > 0 else 1.0
    drift = 1 + 0.20 * (1 - smooth(prog(t, 15.05, 1.05)))
    return drift + (ratio - drift) * e - (0.05 * math.exp(-0.12 * f) * math.sin(min(f, 60) * 0.21) if f > 0 else 0)


def reveal(c, t):
    """14.95 to 16.0: the camera falls back from the cloth to the whole shirt."""
    f = F(t, 14.90)
    pw_end = PRINT_AT[2] * FULL_W; ratio = MPW * 1.03 / pw_end
    s = tee_zoom(t); k = (s - 1) / (ratio - 1); x, y = lerp(TX, W / 2 + (MX - W / 2) * 1.03, clamp(k)), lerp(TY, MY, clamp(k))
    reveal_bg(c, t)
    for i, (n, sp, a, d, w) in enumerate(POPS):          # stars fly out from behind
        q = F(t, 15.0) - i * 0.5
        if q <= 0: continue
        u = 1 - math.exp(-0.17 * q); r = math.radians(a); g = 0.9 * q * q * 0.16
        item(c, n, TX + math.cos(r) * d * u, TY + 60 + math.sin(r) * d * u * 1.05 + g, w * (0.3 + 0.7 * u), sp * u + q * 2.0, shadow=0.22)
    howdy_tee(c, t, x, y, FULL_W * s, wink_state(t))
    a = 1 - smooth(prog(t, 14.94, 0.16))                 # close-up cloth melts into the full picture
    if a > 0:
        z = 1.03 * (s / ratio); p = skia.Paint(); p.setAlphaf(a); w = FULL_W * s
        c.save(); c.clipRect(skia.Rect.MakeXYWH(x - PRINT_AT[0] * w + 2, y - PRINT_AT[1] * w * TEE_AR + 2, w - 4, w * TEE_AR - 4)); c.saveLayer(None, p)
        c.save(); c.translate(x, y); c.scale(z, z); c.translate(-MACRO_PRINT[0] * MACRO_SIZE[0], -MACRO_PRINT[1] * MACRO_SIZE[1])
        c.clipRect(skia.Rect.MakeLTRB(4, 4, MACRO_SIZE[0] - 4, MACRO_SIZE[1] - 4), True); c.drawImage(pic('macro_howdy'), 0, 0, HQ, skia.Paint(AntiAlias=True)); c.restore()
        q = skia.Paint(AntiAlias=True); q.setBlendMode(skia.BlendMode.kDstIn); w = FULL_W * s; qk = w / TEE_SIZE[0]
        c.save(); c.translate(x - PRINT_AT[0] * w, y - PRINT_AT[1] * w * TEE_AR); c.scale(qk, qk); c.drawImage(pic('tee_howdy'), 0, 0, HQ, q); c.restore()
        c.restore(); c.restore()
    q = t - 15.50                                        # the wink twinkle
    if 0 < q < 0.42:
        u = q / 0.42; pw = pw_end * s
        sparkle(c, TX + 0.345 * pw, TY - 0.165 * pw, 60 * math.sin(math.pi * u) ** 0.8, 1, 40 * u); sparkle(c, TX + 0.435 * pw, TY - 0.25 * pw, 34 * math.sin(math.pi * clamp(u * 1.3)), 1, -50 * u, SUN_L)


# ---------------------------------------------------------------- 13. fold, tile, end card
FOLD_X = 0.232                                           # fold lines, fraction of shirt width from the print centre
FOLD_TOP, FOLD_BOT = -0.335, 0.262                       # top of collar and lower fold, same unit
TILE_S, TILE_R, TILE_X, TILE_Y = 326, 78, 540, 452


def strip(c, im, src, dst, shade=0.0):
    c.drawImageRect(im, src, dst, HQ, skia.Paint(AntiAlias=True), skia.Canvas.kStrict_SrcRectConstraint)
    if shade > 0: c.drawRect(dst, fill(INK, shade, BlendMode=skia.BlendMode.kSrcATop))


def folding(c, t, x, y, w, shadow=1.0):
    """Sides swing behind, hem swings up behind: the shirt becomes a neat square."""
    im = pic('tee_howdy'); TW, TH = TEE_SIZE; px, py = PRINT_AT[0] * TW, PRINT_AT[1] * TH; k = w / TW
    fx, ft, fb = FOLD_X * TW, FOLD_TOP * TW, FOLD_BOT * TW
    E = bezier(.5, 0, .35, 1)
    a1, a2, a3 = (180 * E(prog(t, 16.0, 0.20)), 180 * E(prog(t, 16.167, 0.20)), 180 * E(prog(t, 16.333, 0.20)))
    top, bot = py + ft, py + fb
    c.save(); c.translate(x, y); c.scale(k, k); c.translate(-px, -py)
    low = TH if a3 < 90 else bot
    panel = skia.Rect.MakeLTRB(px - fx, 0, px + fx, low)
    soft_shadow(c, rr_path(px - fx - (px - fx) * max(0, math.cos(math.radians(a1))), max(0, top), 2 * fx + (px - fx) * max(0, math.cos(math.radians(a1))) + (TW - px - fx) * max(0, math.cos(math.radians(a2))), min(low, bot + (TH - bot) * max(0, math.cos(math.radians(a3)))) - max(0, top), 40), 50, 0, 60, 0.30 * shadow)
    def flap(axis, at, ang, src):
        """Part of the picture beyond a fold line, turned by ang degrees away from us."""
        if ang >= 89.5: return
        s = math.sin(math.radians(ang)); co = math.cos(math.radians(ang)); d = 3200.0
        c.save()
        # distance from fold u -> z = u sin, plane x' = u cos, perspective 1 / (1 + z / d)
        m = skia.Matrix()
        if axis == 'x':
            sg = 1 if src.left() >= at - 1 else -1
            m.setAll(co, 0, 0, 0, 1, 0, sg * s / d, 0, 1)
            c.translate(at, py); c.concat(m); c.translate(-at, -py)
        else:
            m.setAll(1, 0, 0, 0, co, 0, 0, s / d, 1)
            c.translate(px, at); c.concat(m); c.translate(-px, -at)
        c.saveLayer(src, None); strip(c, im, src, src, 0.50 * s); c.restore(); c.restore()
    if 0 < a3 < 89.5: flap('y', bot, a3, skia.Rect.MakeLTRB(px - fx, bot - 1, px + fx, TH))
    if a1 > 0: flap('x', px - fx, a1, skia.Rect.MakeLTRB(0, 0, px - fx + 1, TH))
    if a2 > 0: flap('x', px + fx, a2, skia.Rect.MakeLTRB(px + fx - 1, 0, TW, TH))
    main = skia.Rect.MakeLTRB(px - fx if a1 > 0 else 0, 0, px + fx if a2 > 0 else TW, bot if a3 > 0 else TH)
    c.saveLayer(main, None); strip(c, im, main, main)
    for ang, x0, x1 in ((a1, px - fx, px - fx + 70), (a2, px + fx, px + fx - 70)):   # rolled edge once folded
        if ang <= 0: continue
        g = lin_grad((x0, 0), (x1, 0), [alpha(INK, 0.34 * clamp(ang / 120)), alpha(INK, 0)]); c.drawRect(main, fill(WHITE, 1, Shader=g, BlendMode=skia.BlendMode.kSrcATop))
    if a3 > 0: g = lin_grad((0, bot), (0, bot - 70), [alpha(INK, 0.34 * clamp(a3 / 120)), alpha(INK, 0)]); c.drawRect(main, fill(WHITE, 1, Shader=g, BlendMode=skia.BlendMode.kSrcATop))
    c.restore(); c.restore()


def fold(c, t):
    """16.0 to 17.0: fold, then the red frame itself shrinks into the logo tile."""
    s0 = tee_zoom(t); lift = 24 * math.sin(math.pi * prog(t, 15.96, 0.5))
    u = ICON(prog(t, 16.46, 0.50)); uw = u; uh = ICON(prog(t, 16.50, 0.46))
    w = lerp(W + 40, TILE_S, uw); h = lerp(H + 40, TILE_S, uh); cx = TILE_X; cy = lerp(H / 2, TILE_Y, uh)
    bg(c, CREAM)
    end_lines(c, t)
    r = lerp(0, TILE_R, clamp(u * 6))
    path = rr_path(cx - w / 2, cy - h / 2, w, h, r)
    if u > 0.01: soft_shadow(c, path, 34, 0, 30, 0.28 * clamp(u * 2))
    c.save(); c.clipPath(path, True); reveal_bg(c, t)
    small = 0.70 * TILE_S / (2 * FOLD_X)
    tw = lerp(FULL_W * s0, small, u); mid = (FOLD_TOP + FOLD_BOT) / 2
    fx, fy = cx, lerp(TY - lift, cy - mid * small, u)
    folding(c, t, fx, fy, tw)
    c.restore()


LASSO = [(-90, 1610), (150, 1475), (420, 1440), (650, 1500), (735, 1630), (640, 1752), (470, 1745), (385, 1630), (465, 1500), (700, 1420), (930, 1470), (1190, 1400)]


def end_lines(c, t):
    """A gold lasso throws its loop across the bottom of the end card."""
    u = bezier(.35, .1, .3, 1)(prog(t, 17.30, 0.95))
    if u <= 0: return
    pts = [(x, y + 6 * math.sin(t * 2.6 + i * 0.9)) for i, (x, y) in enumerate(LASSO)]
    rope(c, smooth_open(pts).detach(), 0, u, 42, None, GOLD, GOLD_D, GOLD_L)


WM = {}


def wordmark(c, x, y, w, t, t0):
    """The real logo lettering, letter by letter."""
    im = pic('wordmark')
    if not WM:
        a = im.toarray(colorType=skia.kRGBA_8888_ColorType)[..., 3]; h = a.shape[0]
        rows = np.where(a.max(1) > 30)[0]; gaps = np.where(np.diff(rows) > 6)[0]; split = int((rows[gaps[0]] + rows[gaps[0] + 1]) / 2) if len(gaps) else int(h * 0.74)
        col = a[:split].max(0) > 30; e = np.flatnonzero(np.diff(np.r_[0, col.astype(int), 0])); WM['cols'] = [(int(p), int(q)) for p, q in zip(e[::2], e[1::2]) if q - p > 8]; WM['split'] = split
    k = w / im.width(); f = F(t, t0); sp = WM['split']
    c.save(); c.translate(x - w / 2, y); c.scale(k, k)
    for i, (a0, a1) in enumerate(WM['cols']):
        q = f - i * 1.1
        if q <= 0: continue
        dy = 260 * (1 - spr(q, 1.9, 0.52)); c.save(); c.clipRect(skia.Rect.MakeLTRB(a0 - 2, -140, a1 + 2, sp + 4))
        p = skia.Paint(AntiAlias=True); p.setAlphaf(clamp(q / 3)); r = skia.Rect.MakeLTRB(a0 - 2, 0, a1 + 2, sp); c.drawImageRect(im, r, r.makeOffset(0, dy), HQ, p, skia.Canvas.kStrict_SrcRectConstraint); c.restore()
    u = smooth(prog(f, 10, 11))
    if u > 0:                                            # "custom print house" opens from the middle
        half = im.width() / 2 * u; r = skia.Rect.MakeLTRB(im.width() / 2 - half, sp, im.width() / 2 + half, im.height()); c.drawImageRect(im, r, r, HQ, skia.Paint(AntiAlias=True), skia.Canvas.kStrict_SrcRectConstraint)
    c.restore()


BEATS = (18.50, 18.75, 19.00, 19.25)                     # the sun lands on cow, boy, dtf, .com
SPOTS = ((0, 3), (3, 6), (6, 9), (9, 13))


def end_dot(t, x, y, r, L2):
    """The sun sits on the i of "idea", then bounces along the address, the last time as a tap on the button."""
    if t < 18.26: return x, y, r, 1, 1
    R = 40; g = L2.glyphs
    land = [((g[a].x + g[b - 1].x + g[b - 1].w) / 2, PILL_Y - 40 - R * 0.86) for a, b in SPOTS]
    stops = [(18.26, x, y, r)] + [(tb, 540 + px, py, R) for tb, (px, py) in zip(BEATS, land)]
    if t < BEATS[-1]:
        for (t0, x0, y0, r0), (t1, x1, y1, r1) in zip(stops, stops[1:]):
            if t < t1:
                u = (t - t0) / (t1 - t0); h = 118 if t0 > 18.3 else 70; k = math.exp(-(t - t0) * 26) if t0 > 18.3 else 0
                v = 4 * u * (1 - u); return lerp(x0, x1, u), lerp(y0, y1, u) - h * v, lerp(r0, r1, u), 1 + 0.30 * k - 0.07 * v, 1 - 0.30 * k + 0.09 * v
    q = t - BEATS[-1]; X, Y = stops[-1][1], stops[-1][2]
    if q < 0.09: return X, Y + 22 * math.sin(math.pi * q / 0.18), R, 1 + 0.34 * (1 - q / 0.09), 1 - 0.34 * (1 - q / 0.09)
    q -= 0.09; return X - 260 * q, Y - 3300 * q - 2600 * q * q, R, 0.9, 1.15


PILL_Y, PILL_W, PILL_H = 1166, 800, 136


def tile(c, t):
    """The tile flips from the folded shirt to the hat."""
    if t < 16.96: return
    f = F(t, 16.96); s = 1 + 0.20 * math.exp(-0.17 * f) * math.sin(f * 0.37)
    a = 180 * pow_out(prog(t, 16.96, 0.30), 2.2); front = a > 90
    M = persp(TILE_X, TILE_Y, 0, a - 180 if front else a, 0, s, d=1500)
    c.save(); concat(c, M); path = rr_path(-TILE_S / 2, -TILE_S / 2, TILE_S, TILE_S, TILE_R)
    soft_shadow(c, path, 34, 0, 30, 0.28)
    c.save(); c.clipPath(path, True); c.drawPath(path, fill(RED))
    if front:
        c.drawPath(path, fill(WHITE, 1, Shader=lin_grad((0, -TILE_S / 2), (0, TILE_S / 2), [alpha(WHITE, 0.14), alpha(WHITE, 0), alpha(INK, 0.10)], [0, 0.45, 1])))
        draw_image(c, pic('hat_cream'), 0, 2, 258, 2.0 * noise1(t * 1.6, 3))
        g = prog(t, 17.18, 0.45)
        if 0 < g < 1: c.save(); c.rotate(20); c.drawRect(skia.Rect.MakeXYWH(lerp(-330, 280, g), -300, 60, 600), fill(WHITE, 0.30)); c.restore()
    else:
        small = 0.70 * TILE_S / (2 * FOLD_X); mid = (FOLD_TOP + FOLD_BOT) / 2; folding(c, t, 0, -mid * small, small)
    c.restore(); c.restore()


def end_card(c, t):
    """17.0 to 20.0"""
    bg(c, CREAM); end_lines(c, t)
    out = smooth(prog(t, 19.62, 0.2))
    tile(c, t)
    wordmark(c, 540, 654, 770, t, 17.06)
    # button
    g = F(t, 17.50)
    if g > 0:
        tap = t - 19.25; sq = 0.10 * math.exp(-tap * 13) * math.cos(tap * 32) if tap > 0 else 0.0
        w = PILL_W * (spr(g, 1.9, 0.52)) if g < 40 else PILL_W; w = max(8, w); h = PILL_H * smooth(prog(g, 0, 5)) * (1 - 1.1 * sq); w *= 1 + 0.5 * sq
        c.save(); c.translate(540, PILL_Y); path = rr_path(-w / 2, -h / 2, w, h, h / 2); soft_shadow(c, path, 24, 0, 20, 0.26); c.drawPath(path, fill(RED)); c.clipPath(path, True)
        L2 = T('cowboydtf.com', width=600, track=-0.035); 
        def bounce(i):                                   # letters dip and glow where the sun lands
            for tb, (a, b) in zip(BEATS, SPOTS):
                if a <= i < b and t > tb: e = math.exp(-(t - tb) * 9); return 15 * e * math.cos((t - tb) * 26), e
            return 0.0, 0.0
        letters(c, L2, 0, 26, lambda gg, a: fill(mix(WHITE, SUN_L, bounce(gg.i)[1]), a), lambda i, gg: (0, 120 * (1 - spr(g - 5 - i * 0.6, 2.0, 0.55)) + bounce(i)[0], 0, 1, 1.0 if g - 5 - i * 0.6 > 0 else 0))
        c.restore()
    L = T('your \u0131dea. our \u0131nk.', width=800, track=-0.05); base = 1012; ix, iy, r = idot(L, 0); q = F(t, 17.42)
    if q > 0 and t < 19.80:
        u = spr(q, 2.1, 0.45); x, y, rr_, sx, sy = end_dot(t, 540 + ix, base + iy - 6, r * 1.62, T('cowboydtf.com', width=600, track=-0.035))
        sun_dot(c, x, y, rr_ * u, wink=1.0 if 17.98 < t < 18.18 else 0.0, sx=sx, sy=sy, rays=0.0)
    # "your idea. our ink.", drawn over the bouncing sun so that it stays readable
    f = F(t, 17.22)
    def col(g, a):
        k = clamp((f - g.i * 1.0) / 13); own = RED if g.word >= 2 else NAVY
        return fill(mix(rgb('#FFC2B5'), own, smooth(k)), clamp(k * 3))
    letters(c, L, 540, base, col, lambda i, g: (0, 26 * math.exp(-0.25 * max(0, f - i * 1.0)), 0, 1, clamp((f - i * 1.0) / 4)))
    ix, iy, r = idot(L, 1); q = F(t, 17.78)
    if q > 0:                                            # ink drop lands
        y = base + iy; yy = lerp(y - 340, y, min(1, (q / 4.2) ** 2)); k = math.exp(-0.45 * (q - 4.2)) if q > 4.2 else 0
        c.save(); c.translate(540 + ix, yy); c.scale(1 + 0.35 * k, 1 - 0.35 * k); p = skia.Path(); R = r * 1.22; tip = lerp(2.3, 1.55, clamp(q / 5)); p.moveTo(0, -R * tip); p.cubicTo(R * 0.25, -R * 1.0, R, -R * 0.62, R, R * 0.05)
        p.arcTo(skia.Rect.MakeLTRB(-R, -R * 0.95, R, R * 1.05), 0, 180, False); p.cubicTo(-R, -R * 0.62, -R * 0.25, -R * 1.0, 0, -R * tip); p.close(); c.drawPath(p, fill(TEAL)); c.drawCircle(-R * 0.32, R * 0.1, R * 0.2, fill(WHITE, 0.8)); c.restore()
    ix, iy, r = idot(L, 0); q = F(t, 18.34)
    if q > 0: c.drawCircle(540 + ix, base + iy, r * 0.98 * spr(q, 2.2, 0.5), fill(NAVY))      # the i gets an ordinary dot back
    # loop: the button swells into the red of the first frame
    e = prog(t, 19.52, 0.34)
    if e > 0:
        k = bezier(.55, 0, .45, 1)(e); w, h = lerp(PILL_W, 2600, k), lerp(PILL_H, 3300, k); c.drawRRect(rr(540 - w / 2, PILL_Y - h / 2, w, h, min(w, h) / 2), fill(RED, clamp(e * 6)))

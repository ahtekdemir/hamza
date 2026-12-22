"""First half: the hook, the lasso, the phone, the two cards."""
import random

from kit import *

# ---------------------------------------------------------------- persistent things
CROWD = (540, 1290)


def _crowd():
    """23 resting places round the hero shirt, nearest first."""
    rnd = random.Random(11)
    out = []
    for n, rx, ry, a0 in ((6, 215, 175, 30), (8, 345, 285, 8), (9, 455, 385, 20)):
        ring = []
        for i in range(n):
            a = math.radians(a0 + i * 360 / n + rnd.uniform(-6, 6))
            x, y = math.cos(a) * rx * rnd.uniform(0.95, 1.05), math.sin(a) * ry * rnd.uniform(0.95, 1.05)
            ring.append((x, y, math.degrees(math.atan2(x, 900)) * 0.55 + rnd.uniform(-15, 15), rnd.uniform(0.94, 1.08)))
        rnd.shuffle(ring)
        out += ring
    return out


CLONES = _crowd()
CLONE_ART = ['tee_sun', 'tee_sky', 'tee_coral', 'tee_sage', 'tee_white', 'tee_pink', 'tee_teal', 'tee_orange', 'tee_lilac']


def kick(t, t0, a, hz=2.3, d=6.0):
    """A little decaying swing that starts at t0."""
    x = t - t0
    return a * math.exp(-d * x) * math.sin(2 * math.pi * hz * x) if x > 0 else 0.0


def hero(t):
    """The one navy shirt: x, y, width, rotation."""
    pop = 1 - 0.92 * math.exp(-(t + 0.26) / 0.115) if t > -0.26 else 0.05
    u = bezier(.55, .05, .12, 1)(prog(t, 1.27, 0.62))
    w = lerp(905 * pop * (1 + 0.02 * max(0, t)), 415, u)
    x = 540 + kick(t, SHIRT - 0.02, -62, 1.9, 7) + kick(t, YANK, 95, 1.7, 4.2)
    y = lerp(1225, 1300, u) + kick(t, BUT - 0.02, -60, 1.9, 7) + 7 * noise1(t * 2.2, 3)
    rot = lerp(-7, -2.2, clamp((t + 0.2) / 0.6)) + kick(t, SHIRT - 0.02, 9) + kick(t, BUT - 0.02, -8) + kick(t, MIN - 0.02, 5) + kick(t, YANK, 17, 1.9, 4.0)
    return x, y, w, rot


def draw_hero(c, t, sh=0.34):
    x, y, w, rot = hero(t)
    item(c, 'tee_navy', x, y, w, rot, shadow=sh, sdy=0.055, blur=0.045)


# ---------------------------------------------------------------- 1. "one"
HOP0, HOP1 = 0.36, 0.70                                  # the sun jumps off as the "o" of "one" and lands as the dot of "shirt"


def one_place(t):
    """Scale of the word "one"; it is still growing a little when the film starts."""
    pop = 1 - 0.92 * math.exp(-(t + 0.24) / 0.105) if t > -0.24 else 0.05
    return pop * (1 + 0.03 * max(0, t))


def ring_o(L):
    """Centre and radius of the first letter, the o."""
    b = L.glyphs[0].path.getBounds(); g = L.glyphs[0]
    return g.x + b.centerX() - 5, b.centerY(), (b.width() + b.height()) / 4 * 0.975


def sun_in_one(t):
    """Where the sun sits while it is the o: x, y, r."""
    s = one_place(t); x, y, r = ring_o(T('one', width=850))
    return 540 + s * x, 640 + s * (145 + y), s * r


def shirt_word(t):
    f = F(t, SHIRT)
    return 540 + 620 * settle(f + 1.0, 0.27), 640 - H * 0.075 * launch(f, 15, 0.42)


def sun_hop(c, t):
    """The same sun in both scenes, so the eye is carried over the cut."""
    if t < HOP0:
        x, y, r = sun_in_one(t); q = clamp((t - (HOP0 - 0.09)) / 0.09); k = 0.16 * smooth(q)          # crouches before it jumps
        sun_dot(c, x, y + r * k, r, wink=1.0 if 0.12 < t < 0.26 else 0.0, sx=1 + 0.7 * k, sy=1 - k, look=(0.5 * smooth(clamp(t / 0.1)), 0)); return
    L = T('sh\u0131rt', width=860); ix, iy, r1 = idot(L); r1 *= 1.28; wx, wy = shirt_word(t); x1, y1 = wx + ix, wy + iy - r1 * 0.22
    if t < HOP1:
        u = (t - HOP0) / (HOP1 - HOP0); x0, y0, r0 = sun_in_one(HOP0); v = 4 * u * (1 - u); e = u ** 1.15
        up = 150 * v; dy = lerp(y0, y1, e) - up
        sun_dot(c, lerp(x0, x1, smooth(u) * 0.5 + 0.5 * u), dy, lerp(r0, r1, smooth(u)), sx=1 - 0.10 * v, sy=1 + 0.14 * v, spin=0); return
    q = t - HOP1; b = math.exp(-q * 9); oy = -46 * abs(math.sin(q * 15)) * b; k = math.exp(-q * 15) * math.cos(q * 34)
    sun_dot(c, x1, y1 + oy, r1, wink=1.0 if 0.84 < t < 0.98 else 0.0, sx=1 + 0.30 * k, sy=1 - 0.30 * k)


def one(c, t, ground=True, sun=True):
    if ground: bg(c, RED)
    dx = -W * 0.16 * launch(F(t, 0), 15, 0.42); s = one_place(t)
    L = T('one', width=850)
    draw_hero(c, t, 0.30)
    c.save(); c.translate(540 + dx, 640); c.scale(s, s); c.translate(0, 145)
    for g in L.glyphs:
        k = back_out(prog(t, HOP0, 0.12), 1.7) if g.i == 0 else 1.0                                   # a plain o takes over when the sun has jumped
        if k > 0.01: c.save(); c.translate(g.x + g.cx, g.y - L.xh / 2); c.scale(k, k); c.translate(-g.cx, L.xh / 2); c.drawPath(g.path, fill(WHITE)); c.restore()
    c.restore()
    if sun: sun_hop(c, t)


# ---------------------------------------------------------------- 2. "shirt"
def shirt(c, t):
    bg(c, CREAM)
    x, y = shirt_word(t)
    draw_hero(c, t, 0.26)
    put(c, T('sh\u0131rt', width=860), x, y, fill(NAVY))
    sun_hop(c, t)


# ---------------------------------------------------------------- 3. "one shirt but the"
def but(c, t):
    bg(c, RED)
    f = F(t, BUT)
    s = 1 - 0.13 * launch(f, 15, 0.40)
    y = 505 + 330 * settle(f + 0.6, 0.30)
    L = T('one sh\u0131rt\nbut the', width=800, lh=0.84)
    draw_hero(c, t, 0.30)
    c.save(); c.translate(540, y + 60); c.scale(s, s); c.translate(0, -60)
    c.drawPath(L.path, fill(WHITE)); ix, iy, r = idot(L)
    sun_dot(c, ix, iy - 2, r * 1.32, wink=0)
    c.restore()


# ---------------------------------------------------------------- 4. "minimum is 24?"
def odometer(c, v, x, y, size, col, extra=1.0):
    """Two rolling digits whose right edge sits at x (baseline y)."""
    fnt = face(TITLE)
    cell = max(fnt.layout(str(d), size, 0).width for d in range(10)) * 0.985
    lh = size * 0.86
    ones, tens = v % 10, int(v) // 10
    frac = ones - int(ones)
    roll = smooth(frac)                                  # each digit clicks into place
    top = skia.Rect.MakeLTRB(x - cell * 2.4, y - size * 0.80, x + cell * 0.2, y + size * 0.10)
    c.save(); c.clipRect(top, True)
    def digit(d, cx, oy):
        k = 1 - smooth(clamp((abs(oy) / lh - 0.15) / 0.70))
        if k > 0.004: put(c, fnt.layout(str(d), size, 0), cx, y + oy, fill(col, k))
    cx1 = x - cell / 2
    digit(int(ones), cx1, -roll * lh); digit((int(ones) + 1) % 10, cx1, (1 - roll) * lh)
    k = roll if int(ones) == 9 else 0.0
    cx2 = cx1 - cell
    if tens > 0: digit(tens, cx2, -k * lh)
    if k > 0 or tens > 0: digit(tens + 1, cx2, (1 - k) * lh)
    c.restore()
    return cell


def yanked(t, delay=0.0):
    """How far the lasso has dragged something, in px along its pull."""
    x = t - YANK - delay
    pre = -26 * smooth(clamp((t - 2.90 - delay) / 0.10)) if x < 0.0 else -26.0
    return pre if x <= 0 else pre + 3300 * (x / 0.24) ** 2.1


def lasso_state(t):
    """Loop centre, radii, tilt; grows as it flies in, then cinches."""
    a = bezier(.2, .5, .25, 1)(prog(t, 2.30, 0.36))      # fly in
    d = bezier(.5, 0, .4, 1)(prog(t, 2.56, 0.14))        # drop round the pile
    q = bezier(.3, 0, .2, 1)(prog(t, 2.74, 0.16))        # cinch
    cx = lerp(lerp(1500, 560, a), CROWD[0], d); cy = lerp(lerp(330, 760, a), CROWD[1] + 20, d)
    rx = lerp(lerp(210, 590, a), 300, q); ry = lerp(lerp(70, 190, a), 92, q)
    tilt = lerp(-16 + 9 * math.sin(t * 34), -7, d) * (1 - 0.3 * q)
    return cx, cy, rx, ry, tilt, q


def draw_lasso(c, t, front):
    if t < 2.28: return
    cx, cy, rx, ry, tilt, q = lasso_state(t)
    p = yanked(t); cx += p; cy -= p * 0.20
    spin = -t * 9.0
    n = 26; w = 40
    def pt(a):
        k = 1 + 0.045 * math.sin(3 * a + t * 13) * (1 - q)
        x, y = math.cos(a) * rx * k, math.sin(a) * ry * k
        r = math.radians(tilt); return cx + x * math.cos(r) - y * math.sin(r), cy + x * math.sin(r) + y * math.cos(r)
    knot = -0.42
    if front:
        arc = [pt(knot + (math.pi + 0.42 - knot) * 0 + (math.pi + 2 * 0.0 - knot) * i / n) for i in range(n + 1)]
        rope(c, smooth_open(arc).detach(), 0, 1, w, None, GOLD, GOLD_D, GOLD_L)
        kx, ky = pt(knot)                                # line running off to the thrower
        tail = [(kx - 6, ky + 4), (kx + 190, ky - 90 - 30 * (1 - q)), (kx + 460, ky - 190), (kx + 900, ky - 330)]
        rope(c, smooth_open(tail).detach(), 0, 1, w, None, GOLD, GOLD_D, GOLD_L)
        c.save(); c.translate(kx, ky); c.rotate(-28 + tilt)
        c.drawRRect(rr(-34, -30, 68, 60, 24), fill(GOLD_D)); c.drawRRect(rr(-34, -34, 68, 58, 24), fill(GOLD))
        for i in (-14, 2, 18): c.drawLine(i, -28, i - 8, 20, stroke(GOLD_D, 5, cap=skia.Paint.kRound_Cap))
        c.restore()
    else:
        arc = [pt(math.pi - 0.04 + (math.pi + knot + 0.08) * i / n) for i in range(n + 1)]
        rope(c, smooth_open(arc).detach(), 0, 1, w, None, mix(GOLD, GOLD_D, 0.35), GOLD_D, GOLD, caps=True)


def crowd(c, t):
    if t > YANK + 0.34: return
    q = lasso_state(t)[5] if t > 2.28 else 0.0
    p = yanked(t)
    for k in range(23, 0, -1):                           # farthest first
        f = F(t, clone_time(k))
        if f <= 0: continue
        dx, dy, rot, s = CLONES[k - 1]
        u = spr(f, 2.5, 0.52); g = 1 - 0.55 * math.exp(-0.42 * f)
        sq = lerp(1, 0.56, q)                            # squeezed by the rope
        x = CROWD[0] + dx * u * sq + 5 * noise1(t * 3 + k, k); y = CROWD[1] + dy * u * lerp(1, 0.86, q) + 5 * noise1(t * 2.6 + k * 2, k + 9)
        r = rot * u + q * (dx * 0.035) + (p * 0.012 * (1 if k % 2 else -1) if p > 0 else 0)
        d = 0.006 * (k % 5)
        pp = yanked(t, d)
        item(c, CLONE_ART[k % len(CLONE_ART)], x + pp, y - pp * 0.20, 335 * s * g, r, sx=lerp(1, 0.86, q), shadow=0.20, sdy=0.03, blur=0.03)


def minimum(c, t):
    """Runs on under the yank and stays the background of the phone scene."""
    f = F(t, MIN)
    s = (1 + 0.42 * math.exp(-0.16 * f) + 0.24 * math.exp(-1.1 * f)) * (1 - 0.0035 * max(0, f - 6))
    top = CROWD
    draw_lasso(c, t, front=False)
    crowd(c, t)
    draw_lasso(c, t, front=True)
    if t < YANK: draw_hero(c, t, 0.34)
    # question
    v = count_at(t)
    hit = t - COUNT1
    punch = 1 + (0.20 * math.exp(-hit * 11) * math.cos(hit * 26) if hit > 0 else 0.0)
    shake = 0.0 if hit > 0 or t < COUNT0 else 3.0 * math.sin(t * 90)
    c.save(); c.translate(540, 560); c.scale(s, s); c.translate(-540, -560)
    L1 = T('m\u0131n\u0131mum', width=800)
    base1 = 500
    def pull(x, extra=0.0):
        d = max(0.0, (980 - x) / 980 * 0.05) + extra
        p = yanked(t, d); return p, -p * 0.20, (p * 0.03 if p > 0 else 0)
    if t < YANK + 0.40:
        for g in L1.glyphs:
            px, py, pr = pull(540 + g.x)
            c.save(); c.translate(540 + g.x + g.cx + px, base1 + py); c.rotate(pr); c.translate(-g.cx, 0); c.drawPath(g.path, fill(NAVY)); c.restore()
        for n in (0, 1):                                 # plain dots, the sun sits further down
            ix, iy, r = idot(L1, n); px, py, _ = pull(540 + ix); c.drawCircle(540 + ix + px, base1 + iy + py, r, fill(NAVY))
        # second line: "is" + rolling number + "?"
        base2 = 778; size2 = 335
        Ls = T('\u0131s', size=212); isx = 232
        for g in Ls.glyphs:
            px, py, pr = pull(isx + g.x, 0.02)
            c.save(); c.translate(isx + g.x + px, base2 + py); c.rotate(pr); c.drawPath(g.path, fill(NAVY)); c.restore()
        px, py, pr = pull(700)
        c.save(); c.translate(610 + px + shake, base2 - 110 + py); c.rotate(pr * 0.4); c.scale(punch, punch); c.translate(-610, -(base2 - 110))
        n = back_out(prog(t, COUNT0 + 0.10, 0.15), 2.0)   # joins when it is already rolling: "minimum is 1" must never be seen
        if n > 0.01: c.save(); c.translate(700, base2 - 110); c.scale(n, n); c.translate(-700, -(base2 - 110)); odometer(c, v, 792, base2, size2, RED); c.restore()
        if hit > -0.02:
            q = back_out(prog(t, COUNT1 - 0.02, 0.16), 2.6); Q = T('?', size=size2)
            c.save(); c.translate(878, base2); c.rotate(18 * (1 - q)); c.scale(q, q); c.drawPath(Q.path, fill(RED)); c.restore()
        c.restore()
    c.restore()


def scared_dot(t):
    """The sun as the dot of "is": worried, then left hanging in mid-air, then falling into the phone."""
    Ls = T('\u0131s', size=212); ix, iy, r = idot(Ls)
    f = F(t, MIN); s = (1 + 0.42 * math.exp(-0.16 * f) + 0.24 * math.exp(-1.1 * f)) * (1 - 0.0035 * max(0, min(f, 45) - 6))
    x0, y0 = 540 + (232 + ix - 540) * s, 560 + (778 + iy - 4 - 560) * s
    return x0, y0, r * 1.36 * s


def minimum_dot(c, t):
    x0, y0, r = scared_dot(t)
    up = clamp((t - COUNT0) / 0.7)
    jit = 3.2 * up * math.sin(t * 75) if t < YANK else 0
    sun_dot(c, x0 + jit, y0, r, mood=lerp(0.9, -1, smooth(up * 1.6)), look=(1.6 * up, 2.2 * up))


# ---------------------------------------------------------------- 5. phone, "not at cowboy dtf."
PH_S, PH_X, PH_Y = 1.27, 540, 1262
UI_TEE = (206, 262, 232)                                 # where the shirt sits on the screen (local px)


def phone_matrix(t):
    f = F(t, 3.06)
    u = RISE(f / 30); k = TILT(f / 25)
    s = PH_S * (1 + 0.62 * math.exp(-0.13 * f)) * (1 - 0.0011 * max(0, f - 20))
    y = lerp(PH_Y + 1580, PH_Y, u)
    rz = lerp(17, -3.6, k) + 0.5 * noise1(t * 1.3, 5); ry = lerp(-24, 7, k) + 1.6 * noise1(t * 1.1, 2); rx = lerp(16, 3, k)
    return persp(PH_X + 16 * (1 - k), y, rx, ry, rz, s, d=2900), ry


def local(M, x, y):
    """Screen position of a point given in phone-screen pixels."""
    q = M @ np.array([x - SW / 2, y - SH / 2, 0, 1.0]); return q[0] / q[3], q[1] / q[3]


def ui_icons(c):
    ink = fill(NAVY)
    put(c, T('9:41', size=17, track=-0.02), 60, 36, ink)
    for i, h in enumerate((5, 7.5, 10, 12.5)): c.drawRRect(rr(316 + i * 5.2, 36 - h, 3.6, h, 1.2), ink)
    c.drawRRect(rr(346, 24, 24, 12, 3.6), stroke(NAVY, 1.4)); c.drawRRect(rr(348, 26, 17, 8, 2.2), ink); c.drawRRect(rr(371.5, 28, 2, 4, 1), ink)
    for i in range(3): c.drawRRect(rr(24, 78 + i * 7, 22 - (4 if i == 1 else 0), 2.6, 1.3), ink)
    p = skia.Path(); p.moveTo(364, 77); p.lineTo(369, 77); p.lineTo(373, 91); p.lineTo(387, 91); p.lineTo(390, 81); p.lineTo(370.4, 81)
    c.drawPath(p, stroke(NAVY, 2.4, cap=skia.Paint.kRound_Cap)); c.drawCircle(375, 97, 2.2, ink); c.drawCircle(385, 97, 2.2, ink)


def qty_lift(t):
    """0 = in its place on the phone, 1 = floating large in front of it."""
    return bezier(.3, 0, .2, 1.12)(prog(t, 4.20, 0.24)) * (1 - bezier(.6, 0, .5, 1)(prog(t, 4.58, 0.15)))


def quantity(c, t):
    put(c, T('Quantity', size=27, track=-0.03, font=SEMI, align='left'), 18, 514, fill(rgb('#4E5B80')))
    g = t - 4.30; b = math.exp(-g * 8) * math.sin(g * 24) if g > 0 else 0.0; hl = clamp(1 - abs(g - 0.20) / 0.34) if g > 0 else 0
    c.drawRRect(rr(222, 476, 174, 58, 29), fill(mix(rgb('#F4EEE2'), SUN, 0.85 * hl)))
    for x, s in ((252, '\u2013'), (366, '+')): put(c, T(s, size=31, track=0), x, 515, fill(rgb('#7C86A3')))
    c.save(); c.translate(309, 505); k = 1 + 0.50 * b + 0.12 * hl; c.scale(k, k); put(c, T('1', size=40, track=0), 0, 14.5, fill(NAVY)); c.restore()


def quantity_card(c, t, M):
    """The quantity row jumps out of the phone so that it can be read on a small screen."""
    v = qty_lift(t)
    if v < 0.02: return
    x0, y0 = local(M, SW / 2, 505); x1, y1 = local(M, SW / 2 + 100, 505)
    k0 = math.hypot(x1 - x0, y1 - y0) / 100; r0 = math.degrees(math.atan2(y1 - y0, x1 - x0))
    c.save(); c.translate(lerp(x0, 540, v), lerp(y0, 1205, v)); c.rotate(lerp(r0, 2.0, v)); k = lerp(k0, 2.28, v); c.scale(k, k)
    p = rr_path(-SW / 2 + 3, -46, SW - 6, 92, 34); u = clamp(v * 2.5)
    soft_shadow(c, p, 14, 0, 14 * v, 0.34 * u); c.drawPath(p, fill(WHITE, u)); c.translate(-SW / 2, -505); quantity(c, t); c.restore()


def added_burst(c, t, M):
    """Little sparks fly off the button when it says "Added!", sideways so that the quantity stays readable."""
    q = t - 4.80
    if not 0 < q < 0.50: return
    u = q / 0.50; e = pow_out(u, 2.6)
    for i in range(14):
        side = -1 if i % 2 else 1; a = math.radians(-90 + side * (50 + 9 * (i // 2))); lx = SW / 2 + math.cos(a) * 150; ly = 592 + math.sin(a) * 36
        x, y = local(M, lx, ly); d = (150 + 60 * ((i * 7) % 3)) * e; x += math.cos(a) * d * 1.3; y += math.sin(a) * d + 90 * u * u
        r = (34, 15, 25)[i % 3] * (1 - u ** 2.2)
        if i % 3 == 1: c.drawCircle(x, y, r, fill((RED, TEAL, GOLD)[i % 2 + (i > 6)]))
        else: sparkle(c, x, y, r, 1.0, 70 * u + i * 20, SUN if i % 2 else GOLD, 0.22)


def ui_shop(c, t):
    """The order screen for a transfer: design previewed on a shirt, quantity 1, add to cart."""
    c.drawRect(skia.Rect.MakeWH(SW, SH), fill(WHITE))
    c.save(); c.translate(0, -16 * smooth(prog(t, 4.9, 0.7)))
    im = pic('logo'); draw_image(c, im, SW / 2, 87, 188)
    c.drawRRect(rr(14, 122, SW - 28, 284, 24), fill(rgb('#F4EEE2')))
    tx, ty, tw = UI_TEE
    if t >= 3.60:
        item(c, 'tee_navy', tx, ty, tw, 0, shadow=0.22, sdy=0.04)
    # design zone
    land = t - 3.96
    if land < 0.12:
        k = 1 + 0.05 * math.sin(t * 9); z = 78 * k; p = stroke(WHITE, 2.6, 0.95 * clamp((t - 3.5) / 0.2)); p.setPathEffect(skia.DashPathEffect.Make([8, 6], t * 40))
        c.drawRRect(rr(tx - z / 2, ty - 14 - z / 2, z, z, 14), p)
        a = clamp((t - 3.5) / 0.2) * (1 if land < 0 else 1 - land / 0.12)
        c.drawLine(tx - 9, ty - 14, tx + 9, ty - 14, stroke(WHITE, 3.4, a, cap=skia.Paint.kRound_Cap)); c.drawLine(tx, ty - 23, tx, ty - 5, stroke(WHITE, 3.4, a, cap=skia.Paint.kRound_Cap))
    if land > 0:
        for i in range(2):                               # happy rings
            u = prog(land, 0.02 + 0.09 * i, 0.42)
            if 0 < u < 1: c.drawCircle(tx, ty - 14, lerp(30, 118, pow_out(u, 2.4)), stroke(SUN, lerp(9, 0.5, u), 1 - u))
    # toast
    u = back_out(prog(t, 4.08, 0.26), 1.9)
    if t > 4.08:
        c.save(); c.translate(tx, 374 + 34 * (1 - u)); c.scale(1.36 * lerp(0.7, 1, u), 1.36 * lerp(0.7, 1, u))
        soft_shadow(c, rr_path(-104, -21, 208, 42, 21), 7, 0, 4, 0.18 * clamp(u)); c.drawRRect(rr(-104, -21, 208, 42, 21), fill(WHITE, clamp(u * 1.4)))
        c.drawCircle(-82, 0, 12.5, fill(TEAL)); q = skia.Path(); q.moveTo(-87.5, 0.5); q.lineTo(-83.5, 4.6); q.lineTo(-76, -4)
        c.drawPath(q, stroke(WHITE, 3.2, cap=skia.Paint.kRound_Cap)); put(c, T('my-idea.png', size=19, track=-0.02, font=SEMI, align='left'), -60, 6.5, fill(NAVY)); c.restore()
    put(c, T('Custom DTF transfer', size=37, track=-0.045, align='left'), 18, 456, fill(NAVY))
    if qty_lift(t) < 0.02: quantity(c, t)
    # button
    g = t - 4.75; pr = clamp(1 - abs(g) / 0.07) if abs(g) < 0.07 else 0.0; done = prog(t, 4.77, 0.17); wob = math.exp(-(g - 0.05) * 9) * math.sin((g - 0.05) * 26) * 0.05 if g > 0.05 else 0
    c.save(); c.translate(SW / 2, 592); k = 1 - 0.07 * pr + wob; c.scale(k, k)
    c.drawRRect(rr(-190, -40, 380, 80, 40), fill(RED)); put(c, T('Add to cart', size=36, track=-0.035), 0, 12, fill(WHITE))
    if done > 0:                                         # green spreads from the fingertip and uncovers the new label
        c.save(); spot = skia.Path(); spot.addCircle(0, 0, 215 * pow_out(done, 1.6)); c.clipRRect(rr(-190, -40, 380, 80, 40), True); c.clipPath(spot, True)
        c.drawPaint(fill(TEAL_D)); put(c, T('Added!', size=36, track=-0.035), 0, 12, fill(WHITE)); c.restore()
    if 0 < g < 0.5: u = g / 0.5; c.save(); c.clipRRect(rr(-190, -40, 380, 80, 40), True); c.drawCircle(0, 0, 230 * pow_out(u, 2), fill(WHITE, 0.28 * (1 - u))); c.restore()
    c.restore()
    # more products below
    for i, (n, w) in enumerate((('tee_p_wildcats', 176), ('tumbler', 104), ('tee_p_mama', 176))):
        x = 104 + i * 196; c.drawRRect(rr(x - 90, 656, 180, 206, 22), fill(rgb('#F4EEE2'))); item(c, n, x, 760, w, shadow=0.16)
    c.restore()
    ui_icons(c)


def headline(c, t):
    f = F(t, 3.10)
    if f < 0: return
    drop = -70 * math.exp(-f / 15 * 1.1)
    out = 0
    L1, L2 = T('not at', size=138), T('cowboy dtf.', width=858)
    y1, y2 = 400 + drop, 545 + drop
    n1 = len(L1.glyphs)
    def fx(i, g):
        q = f - i * 0.78
        if q <= 0: return None
        u = clamp(q / 5); e = math.exp(-0.38 * q)
        return 0, -88 * e, -7 * e, 1 + 0.10 * e, u
    letters(c, L1, 540, y1, lambda g, a: fill(NAVY, a), fx)
    sh = shine_band(L2, smooth(prog(t, 3.70, 0.70)), RED, rgb('#FF7A66'), 0.09)
    def red(g, a):
        p = fill(RED, a); m = skia.Matrix.Translate(-(g.x + 0), 0); p.setShader(sh.makeWithLocalMatrix(m)); p.setAlphaf(a); return p
    letters(c, L2, 540, y2, red, lambda i, g: fx(i + n1, g))


BURST = [  # name, start frame, from (x, y), to (x, y), width, rot0, rot1, layer(0 behind, 1 front)
    ('mascot_main', 15, (430, 1600), (158, 1215), 480, 14, -3, 0),
    ('tumbler', 19, (640, 1500), (928, 985), 330, -26, 9, 0),
    ('tee_p_mama', 23, (640, 1600), (955, 1420), 400, -20, 13, 0),
    ('tee_p_sunset', 25, (440, 1700), (96, 1640), 420, 20, -12, 0),
    ('star', 17, (560, 1300), (948, 668), 168, -120, 14, 0),
    ('star2', 26, (420, 1500), (60, 1452), 176, 160, -10, 1),
    ('star', 30, (620, 1700), (1006, 1230), 126, -200, 20, 1),
]


def burst(c, t, layer):
    for i, (n, f0, a, b, w, r0, r1, ly) in enumerate(BURST):
        if ly != layer: continue
        f = F(t, 3.0) - f0
        if f <= 0: continue
        k = 1 - math.exp(-0.135 * f); over = 0.06 * math.exp(-0.10 * f) * math.sin(f * 0.33)
        x, y = lerp(a[0], b[0], k + over), lerp(a[1], b[1], k + over)
        y += 9 * noise1(t * 1.9 + i * 2.3, i); r = lerp(r0, r1, k) + 2.2 * noise1(t * 1.4 + i, i + 3) + (f * 0.10 if 'star' in n else 0)
        s = lerp(0.42, 1, 1 - math.exp(-0.2 * f))
        item(c, n, x, y, w * s, r, shadow=0.24, sdy=0.05)


def falling_dot(c, t):
    """3.0 to 3.96: hangs in the air, notices, falls, lands on the shirt inside the phone."""
    x0, y0, r = scared_dot(YANK)
    M, _ = phone_matrix(t); tx, ty = local(M, UI_TEE[0], UI_TEE[1] - 14)
    r1 = 30 * PH_S
    if t < 3.96:
        u = prog(t, 3.16, 0.80)
        x = lerp(x0, tx, smooth(u) if u < 1 else 1)
        hop = -150 * math.sin(math.pi * min(1, u * 1.55)) if u < 0.645 else 0
        y = lerp(y0, ty, u ** 2.4) + (hop if u < 0.645 else 0)
        look = 1.0 if t < 3.16 else 0.0
        sun_dot(c, x, y, lerp(r, r1, u), mood=lerp(-1, 1, smooth(prog(t, 3.16, 0.35))), look=(0, 2.0 * look), spin=0, sx=1 - 0.10 * u, sy=1 + 0.12 * u)
    else:
        q = t - 3.96; k = math.exp(-q * 11) * math.cos(q * 30)
        c.save(); concat(c, M); c.translate(-SW / 2, -SH / 2 - 16 * smooth(prog(t, 4.9, 0.7)))
        rr_ = smooth(prog(t, 4.0, 0.25))
        sun_dot(c, UI_TEE[0], UI_TEE[1] - 14, 28 * (1 + 0.06 * math.sin(t * 5)), sx=1 + 0.34 * k, sy=1 - 0.34 * k, rays=back_out(rr_, 2.2), spin=t * 22, wink=1.0 if 4.38 < t < 4.62 else 0.0)
        c.restore()


def tee_into_phone(c, t):
    """The hero shirt shrinks onto the phone screen and becomes the product picture."""
    if not (YANK <= t < 3.60): return
    x, y, w, rot = hero(t); M, _ = phone_matrix(t)
    u = bezier(.45, 0, .15, 1)(prog(t, 3.12, 0.48))
    tx, ty = local(M, UI_TEE[0], UI_TEE[1]); ex, ey = local(M, UI_TEE[0] + 100, UI_TEE[1])
    tw = math.hypot(ex - tx, ey - ty) / 100 * UI_TEE[2]; tr = math.degrees(math.atan2(ey - ty, ex - tx))
    item(c, 'tee_navy', lerp(x, tx, u), lerp(y, ty, u), lerp(w, tw, u), lerp(rot, tr, u), shadow=lerp(0.34, 0.22, u), sdy=0.05)


def phone_scene(c, t):
    """3.0 to 5.5. Camera whips down out of it at the end."""
    f = F(t, CARDS)
    s = 1 - 0.0016 * max(0, F(t, 3.7))
    c.save(); c.translate(540, 1000); c.scale(s, s); c.translate(-540, -1000)
    burst(c, t, 0)
    M, ry = phone_matrix(t)
    if t > 3.05:
        phone_shadow(c, M, 40, 60, 0.24)
        phone(c, M, lambda q: ui_shop(q, t), ry)
    tee_into_phone(c, t)
    headline(c, t)
    burst(c, t, 1)
    added_burst(c, t, M); quantity_card(c, t, M)
    falling_dot(c, t)
    c.restore()


# ---------------------------------------------------------------- 6. three cards
PICK = (5.75, 6.50, 7.25)                                # each product gets its hit; the fourth step of the same length is "just one?" at 8.0
CW, CHH, GAP = 900, 640, 700
CARD = [(540, 760 + i * GAP) for i in range(3)]
SHEET = (226, -292, 408, -2.0)                           # the gang sheet on its card: middle, top, width, tilt
SUN_AT = (-0.236, 0.270, 0.132)                          # the sun's place on the sheet (from the middle of its top edge) and size, in sheet widths
SUN_OFF = 7.50                                           # it jumps off the sheet ...
SUN_PRINT = (0.0, -0.148, 0.1106)                        # ... and becomes the print of the navy shirt: place from the middle and size, in shirt widths


def _route():
    def box(cx, cy, w, h, r):
        """Rounded rectangle as points, clockwise from the middle of the left side."""
        x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
        p = skia.Path(); p.moveTo(x0, cy); p.lineTo(x0, y0 + r); p.arcTo(skia.Rect.MakeXYWH(x0, y0, 2 * r, 2 * r), 180, 90, False); p.lineTo(x1 - r, y0)
        p.arcTo(skia.Rect.MakeXYWH(x1 - 2 * r, y0, 2 * r, 2 * r), 270, 90, False); p.lineTo(x1, y1 - r); p.arcTo(skia.Rect.MakeXYWH(x1 - 2 * r, y1 - 2 * r, 2 * r, 2 * r), 0, 90, False)
        p.lineTo(x0 + r, y1); p.arcTo(skia.Rect.MakeXYWH(x0, y1 - 2 * r, 2 * r, 2 * r), 90, 90, False); p.lineTo(x0, cy + 1)
        return p
    size = lambda q: skia.PathMeasure(q, False).getLength()
    x0 = 540 - CW / 2; p = skia.Path(); p.moveTo(-160, 130); p.cubicTo(180, 60, -60, 420, x0, CARD[0][1]); marks = [size(p)]
    for i, (cx, cy) in enumerate(CARD):
        if i: p.cubicTo(x0 - 10, cy - GAP + 260, x0 - 50, cy - 280, x0, cy); marks.append(size(p))
        p.addPath(box(cx, cy, CW, CHH, 72), skia.Path.kExtend_AddPathMode); marks.append(size(p))
    return p, [m / marks[-1] for m in marks]             # start of box 0, end of box 0, start of box 1, ...


ROUTE, MARKS = _route()


WHIP = 5.16                                              # the camera starts to whip down from phone to cards
WHIP_EASE = bezier(.62, .02, .20, 1)
PAN = bezier(.55, .02, .16, 1)


def whip(t, lag=0.0):
    """0 -> 1 during the camera move."""
    return WHIP_EASE(prog(t, WHIP + lag, 0.48))


def chosen(t):
    """Which card is picked, as a number that slides 0 -> 1 -> 2."""
    return PAN(prog(t, PICK[1] - 0.36, 0.44)) + PAN(prog(t, PICK[2] - 0.36, 0.44))


def card_place(t, i):
    """Middle, scale and tilt of a card on the list. Cards further down trail a little during the whip."""
    cx, cy = CARD[i]; lag = 0.035 * i - 0.05; v = clamp(whip(t, lag)); q = t - WHIP - lag - 0.36; hit = t - PICK[i]
    swing = -44 * math.exp(-7.0 * q) * math.sin(2 * math.pi * 1.9 * q) if q > 0 else 0.0
    bump = 0.045 * math.exp(-hit * 9) * math.cos(hit * 26) if hit > 0 else 0.0
    return cx, cy + 1930 * (1 - v) + swing, (1 + 0.20 * (1 - v)) * lerp(0.92, 1.0, picked(t, i)) * (1 + bump), lerp(5 if i % 2 == 0 else -5, 0, v), bump


def picked(t, i):
    return smooth(clamp(1 - abs(chosen(t) - i)))


def gang_sheet(c, t):
    """A long roll of film full of designs. When its turn comes it unrolls to the bottom of the screen."""
    x, y, w, r = SHEET; im = pic('sheet_long'); k = w / im.width(); u = pow_out(prog(t, PICK[2] - 0.05, 0.42), 2.6)
    n = lerp(430, 1500, u) + 16 * math.sin((t - PICK[2]) * 21) * math.exp(-max(0, t - PICK[2] - 0.30) * 9) * (1 if t > PICK[2] + 0.30 else 0); R = lerp(40, 17, u)
    c.save(); c.translate(x, y); c.rotate(r)
    soft_shadow(c, rr_path(-w / 2, 0, w, n, 6), 20, 0, 18, 0.26)
    c.save(); c.clipRect(skia.Rect.MakeLTRB(-w / 2, 0, w / 2, n), True)
    draw_image(c, im, 0, im.height() * k / 2, w)
    c.drawRect(skia.Rect.MakeLTRB(-w / 2, n - 90, w / 2, n), fill(WHITE, 1, Shader=lin_grad((0, n - 90), (0, n), [alpha(INK, 0), alpha(INK, 0.26)]))); c.restore()
    if t > SUN_OFF:                                      # an empty place stays behind
        p = stroke(rgb('#9FB0D8'), 5, clamp((t - SUN_OFF) / 0.08)); p.setPathEffect(skia.DashPathEffect.Make([16, 12], 0)); c.drawCircle(SUN_AT[0] * w, SUN_AT[1] * w, SUN_AT[2] * w * 1.45, p)
    c.drawRRect(rr(-w / 2 - 5, n - R, w + 10, 2 * R, R * 0.45), fill(WHITE, 1, Shader=lin_grad((0, n - R), (0, n + R), [rgb('#C9D3EA'), rgb('#FFFFFF'), rgb('#E6ECF9'), rgb('#9DABCB')], [0, 0.32, 0.6, 1])))
    c.restore()


def card(c, t, i, label, sub, art, col, spot):
    cx, y, s, rot, bump = card_place(t, i); pop = PICK[i]
    c.save(); c.translate(cx, y); c.scale(s, s); c.rotate(rot)
    path = rr_path(-CW / 2, -CHH / 2, CW, CHH, 72)
    soft_shadow(c, path, 26, 0, 22, 0.16); c.drawPath(path, fill(col))
    c.save(); c.clipPath(path, True); c.drawCircle(262, 40, 300 * (0.80 + 0.20 * picked(t, i) + 1.2 * bump), fill(spot)); c.restore()
    # label letters ripple when the card is picked
    two = '\n' in label; L = T(label, size=150 if two else 166 if len(label) < 7 else 122, align='left', track=-0.06, lh=0.82); lx = -CW / 2 + 50
    letters(c, L, lx, -34 if two else 30, lambda g, al: fill(NAVY, al), lambda k, g: (0, -30 * math.exp(-((t - pop - 0.02 * k - 0.06) / 0.06) ** 2), 0, 1, 1))
    put(c, T(sub, size=56, font=SEMI, align='left', track=-0.035), lx + 5, 188 if two else 116, fill(NAVY))
    for n, x, yy, w, r, d in art:
        q = back_out(prog(t, pop + d, 0.30), 2.2) if t > pop + d else 0.0
        item(c, n, x, yy + 70 * (1 - q), w * (0.80 + 0.20 * q), r * q + 1.6 * noise1(t * 2 + x, 4), shadow=0.28, sdy=0.05)
    c.restore()


def camera(t):
    """Zoom, and the height on the card list that sits at screen height 800."""
    k = chosen(t); push = CAM_PUSH(prog(t, 5.56, 0.60)); y = CARD[0][1] + GAP * k
    speed = 4 * (k % 1) * (1 - k % 1)
    return lerp(0.88, 1.0, push) * (1 + 0.010 * (t - 5.5)) * (1 - 0.05 * speed), y + 60 * (1 - push)


def sheet_sun(t):
    """Where the little sun sits on the gang sheet: x, y, r on screen."""
    x, y, w, r = SHEET; a = math.radians(r); u, v = SUN_AT[0] * w, SUN_AT[1] * w; cx, cy, s, _, _ = card_place(t, 2); z, cam = camera(t)
    px, py = x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)
    return 540 + (cx - 540 + px * s) * z, 800 + (cy + py * s - cam) * z, SUN_AT[2] * w * s * z


def cards(c, t):
    z, cam = camera(t)
    c.save(); c.translate(540, 800); c.scale(z, z); c.translate(-540, -cam)
    card(c, t, 2, 'gang\nsheets', 'upload or build', [], rgb('#FF9CC0'), rgb('#FFC4DA'))
    card(c, t, 1, 'tumblers', 'uv dtf stickers', [('tumbler', 290, -30, 360, 6, 0.0), ('mug', 158, 196, 220, -8, 0.07)], rgb('#4FD3C4'), rgb('#9BEBDF'))
    card(c, t, 0, 'shirts', 'dtf transfers', [('tee_p_bolt', 338, 122, 390, 10, 0.06), ('tee_p_mama', 214, -44, 450, -7, 0.0)], rgb('#FFC93C'), rgb('#FFE08A'))
    # the rope picks a card: head and tail run along one long route
    run = bezier(.45, .05, .3, 1); head = lerp(0, MARKS[1], PATHLINE(prog(t, 5.40, 0.42))); tail = lerp(0, MARKS[0], smooth(prog(t, 5.62, 0.25)))
    for i in (1, 2):
        t0 = PICK[i] - 0.40
        if t > t0: head = lerp(MARKS[2 * i - 1], MARKS[2 * i + 1], run(prog(t, t0, 0.52))); tail = lerp(MARKS[2 * i - 2], MARKS[2 * i], bezier(.55, .1, .35, 1)(prog(t, t0, 0.48)))
    rope(c, ROUTE, tail, head, 36, 'route', GOLD, GOLD_D, GOLD_L)
    cx, y, s, rot, _ = card_place(t, 2)                  # the sheet hangs over the rope and the edge of its card
    c.save(); c.translate(cx, y); c.scale(s, s); c.rotate(rot); gang_sheet(c, t); c.restore()
    c.restore()
    if t < SUN_OFF:
        x, y, r = sheet_sun(t); q = 0.18 * smooth(clamp((t - SUN_OFF + 0.09) / 0.09))
        if y - 2 * r < H: sun_dot(c, x, y + r * q, r, rays=1.0, spin=8 + 14 * (t - 5), wink=1.0 if 7.28 < t < 7.40 else 0.0, sx=1 + 0.7 * q, sy=1 - q)

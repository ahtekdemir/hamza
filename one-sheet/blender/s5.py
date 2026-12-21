"""Scene 5 (10.00-12.50 s): the payoff line-up. The red shirt itself becomes the red screen."""
from common import *
a = args(); S = new_scene(a, spp=10, world=.48, shutter=.62)
LO, HI = 598, 752; F = np.arange(LO, HI + 1); T = F / FPS - 10.0
FAB = dict(black='#0D0D0E', white='#EFEFEC', red='#C90511', silver='#BDBDBD')
# seamless cyclorama
n = 40; th = np.linspace(0, math.pi / 2, n); prof = [(-40, -1.9)] + [(3.2 + 2.6 * math.sin(q), .7 - 2.6 * math.cos(q)) for q in th] + [(5.8, 40)]; v = [(x, y, z) for y, z in prof for x in (-40, 40)]; m = len(prof)
mesh('cyc', v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(m - 1)], mat=flat('cyc', '#FAFAF8', .54, .60))
area('key', (-7, -9, 8.5), (0, 0, 0), 3.6, 1080, (1, .985, .96)); area('fill', (9, -11, 3), (0, 0, 0), 6, 260, (.95, .975, 1)); area('rimL', (-5, 3.6, 5.5), (0, 0, .3), 2.4, 300, size_y=.6); area('rimR', (5, 3.4, 5), (0, 0, .3), 2.4, 260, size_y=.6)
key_ambient([LO, 604, 640, 730, 744, HI], [.24, .24, .48, .48, .86, .86])       # the last lift takes the red shirt up to the exact brand red
tees = [Tee('hang0'), Tee('hang1'), Tee('hang2')]; base = tees[0]
#        design      cloth    variant  x      y     z     yaw  arrival  from  scale
CAST = [('mustang', 'black', 0, 0.0, -1.0, -.80, 0, .92, 0, .80), ('dice', 'red', 1, -1.47, .30, -.44, 12, .62, -1, .80), ('flower', 'white', 2, 1.50, .30, -.44, -12, .74, 1, .80),
        ('sunset', 'black', 1, -1.30, 1.6, .80, 9, .86, -1, .62), ('fullsend', 'red', 2, 1.30, 1.6, .80, -9, .98, 1, .62), ('warp', 'silver', 0, 0, 1.75, .92, 3, 1.10, 0, .62)]
red_go = cues.RED_GO[0] - 10
for i, (n_, col_, var, x, y, z, yaw, ta, sd, scl) in enumerate(CAST):
    P = np.tile([x, y, z], (len(T), 1)).astype(float); R = np.zeros((len(T), 3)); tee = tees[var]; rx, ry, rz_ = (np.zeros(len(T)) for _ in range(3))
    if n_ == 'mustang':   # turns out of the peel macro to face us
        k = bezier(prog(T, -.05, ta), .22, .50, .25, 1); R[:, 2] = np.radians(58) * (1 - k) + .05 * ring(T - ta + .16, 1.6, .35); P[:, 2] += .03 * np.sin(np.maximum(T - .8, 0) * 2.4); HP, HR = P.copy(), R.copy()
    else:                 # swing round from back view, one per eighth, and settle
        t0 = ta - .52; k = bezier(prog(T, t0, ta), .2, .45, .25, 1); st = ring(T - ta + .05, 2.1, .33); P += np.array([sd * 4.2, 2.0, 0 if sd else 4.2]) * (1 - k)[:, None]; P[:, 0] -= sd * .08 * st; R[:, 2] = np.radians(yaw) + sd * -2.7 * (1 - k) + (-sd if sd else 1) * .10 * st; R[:, 1] = -sd * .12 * (1 - k) + .02 * sd * st
        P[:, 2] += .025 * np.sin(T * 2.1 + i)
    if n_ == 'dice':      # the hand-off: lunges at the lens, turning its plain back to us until it is the whole screen
        k = in_quad(prog(T, red_go, 2.38)) ** 1.1; e = smooth(prog(T, red_go, 2.30)); P = P * (1 - k)[:, None] + np.array([.0, -11.75, 1.28]) * k[:, None]; P[:, 0] += -.55 * np.sin(math.pi * k); R[:, 2] += (math.pi - np.radians(yaw)) * e; R[:, 1] += -.30 * np.sin(math.pi * e)
    sc_ = np.full(len(T), scl) * (1 + (.32 * k if n_ == 'dice' else 0))
    data = np.empty((len(T), len(tee.pos), 3), np.float32); tb = ta - .12
    for j, t in enumerate(T): data[j] = tee.pos + (.75 * sd * -1 * base.react('x', t - tb) + .5 * base.react('y', t - tb) if n_ != 'mustang' else .55 * base.react('x', t - .30)) + (1.1 * base.react('x', t - red_go - .12) if n_ == 'dice' else 0)
    o = tee.obj('tee_' + n_, cotton('c_' + n_, FAB[col_], n_, tex=2850 if n_ == 'mustang' else 1026, knit=1.0 if n_ in ('mustang', 'dice') else .7)); cache(o, data, LO); key_xform(o, F, P, R, sc_); so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = .006; so.offset = -1
    if n_ != 'mustang': key_hide(o, [(int((10 + ta - .53) * 60), HI)], LO, HI)
redm, blk = flat('type', RED, .86, .16), flat('typeb', '#111111', .8, .5)
def slam(s, w, z, t0, mat, sx):   # slides in on its baseline behind a hard mask of speed, then kisses its mark
    o, h = type3d(s, 'anton-400', w, mat, depth=.12, bevel=.006); k = bezier(prog(T, t0 - .16, t0), .35, 0, .5, 1); b = ring(T - t0, 4.2, .34); out = in_cubic(prog(T, 2.02, 2.36))
    key_xform(o, F, np.stack([sx * 7.0 * (1 - k) - sx * .10 * b + 0 * T, .9 + 0 * T, z + 0 * T + 3.2 * out], 1), np.stack([0 * T, 0 * T, 0 * T], 1), 1 + 0 * T); key_hide(o, [(int((10 + t0 - .17) * 60), HI)], LO, HI); return h
h1 = slam('YOUR DESIGNS.', 3.55, 2.70, cues.WORDS5[0][1] - 10, redm, -1); h2 = slam('YOUR BRAND.', 3.55, 1.98, cues.WORDS5[1][1] - 10, blk, 1); print('type heights', h1, h2)
from scipy.interpolate import PchipInterpolator
cam = camera(30); k = bezier(prog(T, -.04, .95), .20, .42, .22, 1); D = np.exp(math.log(1.34) * (1 - k) + math.log(13.4) * k) * (1 - .05 * smooth(prog(T, .95, 2.4)))
RM = rotm(HR[:, 0], HR[:, 1], HR[:, 2]); pr = HP + (RM @ np.array([.02, -.40, .02])); nv = RM @ np.array([-.04, -1, .22]); wide = np.array([0, -.4, .78]); kd = bezier(prog(T, .06, .95), .35, 0, .3, 1); tg = pr * (1 - k)[:, None] + wide * k[:, None]; dv = nv * (1 - kd)[:, None] + np.array([0, -1, .045]) * kd[:, None]; dv /= np.linalg.norm(dv, axis=1, keepdims=True); loc = tg + dv * D[:, None]
sh = np.stack([.05 * ring(T - .5, 9, .25) - .05 * ring(T - 1.25, 9, .25), 0 * T, 0 * T], 1); loc += sh; tg = tg + sh; foc = np.where(k < .98, np.linalg.norm(tg - loc, axis=1), 0); foc = np.linalg.norm(np.array([0, -1.4, -.4]) - loc, axis=1) * k + np.linalg.norm(tg - loc, axis=1) * (1 - k)
key_camera(cam, F, loc, tg, np.radians(5) * (1 - k), None, foc, np.exp(np.interp(k, [0, 1], np.log([.6, 1.1]))))
if __name__ == '__main__': render_frames(a, 600, 749, 's5')

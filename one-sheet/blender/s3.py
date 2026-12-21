"""Scene 3 (4.50-7.00 s): macro run through a roll-fed DTF printer. The carriage passes are locked to eighth notes.
Print side is up, so artwork is mirrored here, exactly as it comes off a real machine."""
from common import *
a = args(); S = new_scene(a, spp=10, world=.13, shutter=.5)
LO, HI = 268, 421; F = np.arange(LO, HI + 1); T = F / FPS - 4.5
BP = cues.PASS                                                    # one pass per eighth note (120 bpm)
black = simple('body', '#0E0E10', .42, 0, .5); satin = simple('satin', '#1A1A1D', .32, .6); steel = simple('steel', '#C9CCD0', .22, 1.0); alu = simple('alu', '#8E9297', .38, 1.0); rubber = simple('rubber', '#0B0B0B', .7); redm = simple('redp', RED, .3, 0, .5, coat=.6); plate = simple('nozzle', '#D8D2C2', .18, 1.0)

# ---------------------------------------------------------------- machine
def platen_mat():
    m, g = material('platen'); p = g.node('ShaderNodeNewGeometry').outputs['Position']; x, y, z = g.sep(p); u, v = (x * 11).frac() - .5, (y * 11).frac() - .5; d = (u * u + v * v) ** .5; hole = g.smoothstep(.16, .12, d)
    g.out(principled(g, Base_Color=g.mix(lin('#1B1C1F'), lin('#030303'), hole), Roughness=.35, Metallic=.7, Normal=g.bump(1 - hole, .02))); return m
box('platen', (3.4, 1.5, .10), (0, .45, -.056), platen_mat(), .02); box('apron', (3.4, 1.7, .10), (0, -1.18, -.075), satin, .03)
for i in range(9): box(f'rib{i}', (.03, 1.6, .02), (-1.4 + i * .35, -1.18, -.020), alu, .006)
box('gap', (3.4, .06, .02), (0, -.32, -.05), rubber, .004); box('beam', (3.9, .30, .85), (0, 1.22, .72), black, .05); box('beamlip', (3.9, .03, .05), (0, 1.055, .44), redm, .01); box('hood', (3.9, .9, .10), (0, .95, 1.42), black, .04)
rail1 = cyl('rail1', .032, 3.8, (0, .80, .40), steel); cyl('rail2', .032, 3.8, (0, .80, .72), steel); box('belt', (3.8, .008, .05), (0, .74, .56), rubber, 0)
for sx in (-1, 1): box(f'side{sx}', (.22, 2.4, 1.5), (sx * 1.98, .35, .55), black, .06); box(f'sidered{sx}', (.02, 2.0, .05), (sx * 1.86, .2, .95), redm, .008)
roll = []
for i, x in enumerate(np.arange(-1.35, 1.36, .45)): roll.append(cyl(f'pinch{i}', .055, .16, (x, .46, .058), rubber, n=40, bevel=.012)); 
cyl('shaft', .018, 3.6, (0, .46, .058), steel)
# carriage on its own empty
car = bpy.data.objects.new('carriage', None); S.collection.objects.link(car); GAP = .034
box('cbody', (.66, .46, .40), (0, .22, GAP + .26), black, .035, 4, parent=car); box('cface', (.52, .012, .15), (0, -.014, GAP + .30), satin, .01, parent=car); box('cred', (.66, .014, .028), (0, -.012, GAP + .135), redm, .006, parent=car); box('cplate', (.56, .30, .05), (0, .13, GAP + .025), plate, .008, parent=car); box('cguard', (.68, .035, .06), (0, -.035, GAP + .045), steel, .012, parent=car)
for i, c in enumerate(('#00A9E0', '#E5007E', '#FFD500', '#0A0A0A', '#F4F4F4')):
    m = simple('ink%d' % i, c, .15, 0, .5, coat=1.0); box(f'damper{i}', (.085, .16, .15), (-.22 + i * .11, .16, GAP + .52), m, .015, parent=car)
    cu = bpy.data.curves.new(f'tube{i}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .013; cu.bevel_resolution = 5; sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2); x = -.22 + i * .11
    for bp_, co, h in zip(sp.bezier_points, ((x, .2, GAP + .58), (x * .8 + .02, .42, GAP + .92), (x * .5 + .3, .72, GAP + .80)), ((0, 0, .14), (.03, .13, .02), (.12, .1, -.06))): bp_.co = co; bp_.handle_left = [p - q for p, q in zip(co, h)]; bp_.handle_right = [p + q for p, q in zip(co, h)]
    cu.materials.append(m); o = bpy.data.objects.new(f'tube{i}', cu); S.collection.objects.link(o); o.parent = car
import skia; sys.path.insert(0, os.path.join(ROOT, 'art'))
def label():
    from artlib import text_path, place, fill
    s = skia.Surface(1024, 256); cv = s.getCanvas(); cv.clear(0); cv.drawPath(place(text_path('COWBOY DTF', 'archivo-black-400', 100, 4)[0], 512, 128, w=900), fill('#FAFAF8')); p = os.path.join(TEX, 'label.png'); s.makeImageSnapshot().save(p, skia.kPNG); return p
lm, g = material('label'); t = g.tex(label(), g.uv('uv')); tr = g.node('ShaderNodeBsdfTransparent'); g.out(g.shade_mix(tr.outputs[0], principled(g, Base_Color=t.outputs[0], Roughness=.4), g.v(t.outputs[1]))); q, qf = grid(1, 1); lb = mesh('label', np.c_[(q[:, 0] - .5) * .42, 0 * q[:, 0] - .0215, (q[:, 1] - .5) * .105 + GAP + .30], qf, uv=q, mat=lm); lb.parent = car
def passes(t):
    """Carriage x: trapezoid sweep each pass; it turns around exactly on the eighth-note grid."""
    k = np.floor(t / BP); f = t / BP - k; e = np.interp(f, [0, .12, .88, 1], [0, .055, .945, 1]); e = e * .6 + smooth(f) * .4; d = np.where(k % 2 == 0, 1, -1); return -.525 * 1 + d * (-1.02 + 2.04 * e), k, d
cx, kp, dr = passes(T); slow = np.where(T < 1.0, cx, cx); key_xform(car, F, np.stack([slow, 0 * T, 0 * T], 1))
led = area('led', (0, -.07, GAP + .115), (0, -.16, 0), .5, 1.1, (1, .98, .94), size_y=.02); led.parent = car

# ---------------------------------------------------------------- film feed: advances one band at every turnaround
BAND = .062; NP = 4
def feed(t): k = np.floor(t / BP); f = (t / BP - k); return BAND * (k + bezier(np.clip(f / .26, 0, 1), .4, 0, .2, 1) - 1) + np.where(t > 1.62, .0, 0)
fd = feed(T); web = bpy.data.objects.new('web', None); S.collection.objects.link(web); key_xform(web, F, np.stack([0 * T, -fd, 0 * T], 1))
fu, ff = grid(40, 90); X, Y = (fu[:, 0] - .5) * 2.4, fu[:, 1] * 6.4 - 3.6; Zf = .004 + .004 * np.sin(X * 7 + 1) * np.sin(Y * 3.1) * (Y < -.3)
sag = np.where(Y < -2.0, -.5 * (Y + 2.0) ** 2 * .9, 0); f = mesh('film', np.c_[X, Y, Zf + sag], ff, uv=fu, attrs=dict(edge=np.minimum(fu[:, 0], 1 - fu[:, 0]) * 24), mat=film('webfilm', haze=.13, gloss=.10, tint='#D5DEE4')); f.parent = web

def bnoise():
    """Dot-diffusion threshold tile: jittered dot centres ranked at random, so partial passes look like real droplets."""
    p = os.path.join(TEX, 'dots.png')
    from PIL import Image
    n, c = 1024, 64; rng = np.random.default_rng(2); y, x = np.mgrid[0:n, 0:n] / n * c; out = np.ones((n, n)); ix, iy = np.floor(x).astype(int), np.floor(y).astype(int); jx, jy, rk = rng.uniform(.25, .75, (c, c)), rng.uniform(.25, .75, (c, c)), rng.permutation(c * c).reshape(c, c) / (c * c)
    best = np.full((n, n), 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            a_, b_ = (iy + dy) % c, (ix + dx) % c; d = np.hypot(x - (ix + dx + jx[a_, b_]), y - (iy + dy + jy[a_, b_])); v = rk[a_, b_] * .82 + np.clip(d / .72, 0, 1) ** 3 * .6; best = np.minimum(best, v)
    Image.fromarray((np.clip(best, 0, 1) * 255).astype(np.uint8)).save(p); return p
DOTS = bnoise(); hold = bpy.data.objects.new('hold', None); S.collection.objects.link(hold)
def print_mat(n):
    m, g = material('pr_' + n); t = g.tex(os.path.join(TEX, f'{n}_2850.png'), g.uv('uv')); x, y, z = g.sep(g.node('ShaderNodeNewGeometry').outputs['Position'])
    hx, hd = g.attr('headx', True), g.attr('headd', True); band = (y / BAND).floor()                    # bands 0..3 sit under the nozzle rows
    done = 1 - band / NP; now = ((hx - x) * hd > 0) * (1.0 / NP); dens = done - 1.0 / NP + now; dens = g.math('MINIMUM', g.math('MAXIMUM', dens, 0), 1.0) * ((y < BAND * NP) * 1.0)
    dt = g.v(g.tex(DOTS, g.comb(x * 6.5, (y + g.attr('feed', True)) * 6.5), 'REPEAT', True).outputs[0]); lay = g.math('MAXIMUM', (dens > .97) * 1.0, g.smoothstep(-.03, .03, dens - dt)); fresh = g.smoothstep(-.5, .02, y)
    al = g.v(t.outputs[1]) * lay; tr = g.node('ShaderNodeBsdfTransparent'); wet = principled(g, Base_Color=t.outputs[0], Roughness=.34 - fresh * .22, Specular_IOR_Level=.35, Coat_Weight=fresh * .5, Coat_Roughness=.06, Normal=g.bump(dt * (1 - lay * .5), .0006)); g.out(g.shade_mix(tr.outputs[0], wet, al)); return m
hs = [];
def art(n, cx_, cy_):
    u, fc = grid(8, 8); o = mesh('pr_' + n, np.c_[cx_ + (u[:, 0] - .5) * .95, cy_ + (u[:, 1] - .5) * .90, 0 * u[:, 0] + .0095], fc, uv=np.c_[1 - u[:, 0], u[:, 1]], mat=print_mat(n)); o.parent = web; hs.append(o); return o
Y0 = .02; art('sunset', -.525, Y0); art('butterfly', .525, Y0); mu = art('mustang', .525, Y0 - .9857); art('flower', -.525, Y0 - .9857); art('eye', .525, Y0 + .9857); art('warp', -.525, Y0 + .9857)
for o in hs:
    for i, fr in enumerate(F):
        o['headx'] = float(cx[i]); o['headd'] = float(dr[i]); o['feed'] = float(fd[i])
        for k in ('headx', 'headd', 'feed'): o.keyframe_insert(f'["{k}"]', frame=int(fr))
# droplets in flight under the nozzle plate
def jet_mat(c, seed):
    m, g = material(f'jet{seed}'); u, v, _ = g.sep(g.uv('uv')); col_ = (u * 64).floor(); r = ((col_ * 12.9898 + seed * 3.1).sin() * 43758.5).frac(); x = (u * 64).frac() - .5; yv = (v * 3 + g.attr('clock', True) * (5 + r * 3) + r * 7).frac() - .5
    d = g.smoothstep(.20, .10, abs(x)) * g.smoothstep(.22, .12, abs(yv)) * (r > .35); tr = g.node('ShaderNodeBsdfTransparent'); g.out(g.shade_mix(tr.outputs[0], principled(g, Base_Color=lin(c), Roughness=.1, Emission_Color=lin(c), Emission_Strength=.5), d)); return m
for i, c in enumerate(('#00A9E0', '#E5007E', '#FFD500', '#0A0A0A')):
    u, fc = grid(1, 1); o = mesh(f'jet{i}', np.c_[(u[:, 0] - .5) * .50, 0 * u[:, 0] + .02 + i * .055, .010 + u[:, 1] * (GAP - .010)], fc, uv=u, mat=jet_mat(c, i + 1)); o.parent = car
    o['clock'] = 0.0; o.keyframe_insert('["clock"]', frame=LO); o['clock'] = float((HI - LO) / 60 * 9); o.keyframe_insert('["clock"]', frame=HI)

# ---------------------------------------------------------------- the finished transfer lifts off, turns over and flies to the shirt
tl = cues.LIFT[0] - 4.5; gu, gf = grid(30, 30); lx, ly = (gu[:, 0] - .5) * 1.05, (gu[:, 1] - .5) * 1.0; TT = T[T >= tl - .05]; FT = F[T >= tl - .05]; dat = np.empty((len(TT), len(gu), 3), np.float32)
base_y = Y0 - .9857 - float(feed(np.array([tl]))[0])
for j, t in enumerate(TT):
    k = float(prog(t, tl, tl + .70)); e = k ** 2.2; cur = .9 * math.sin(math.pi * min(1, k * 1.35)) * (1 if k < .75 else 1); th = ly * cur * 2.2 + .0
    # near edge leads the lift: bend about X, then roll the whole film over so it reads the right way round
    yb = np.where(np.abs(cur) > 1e-3, np.sin(ly * cur * 1.6) / max(cur * 1.6, 1e-3), ly); zb = np.where(np.abs(cur) > 1e-3, (1 - np.cos(ly * cur * 1.6)) / max(cur * 1.6, 1e-3), 0) + .015 * np.sin(lx * 9 + t * 20) * math.sin(math.pi * k)
    ef = float(bezier(np.array(k), .5, 0, .35, 1)); P = np.c_[lx, yb, zb]; R = rotm(1.10 * ef, 0, 0) @ rotm(0, math.pi * float(bezier(prog(t, tl + .06, tl + .60), .5, 0, .3, 1)), .10 * math.sin(math.pi * k)); dat[j] = P @ R.T + np.array([.525 * (1 - ef), lerp(base_y, -1.56, ef), lerp(.016, 1.06, ef ** .8) + .12 * math.sin(math.pi * ef)])
tm = film('tf', 'mustang', 2850, haze=.16, gloss=.08); tr_o = mesh('transfer', dat[0], gf, uv=np.c_[1 - gu[:, 0], gu[:, 1]] * [1.05 / .95, 1.0 / .90] - [(1.05 / .95 - 1) / 2, (1.0 / .90 - 1) / 2], attrs=dict(edge=np.minimum(np.minimum(gu[:, 0], 1 - gu[:, 0]) * 10.5, np.minimum(gu[:, 1], 1 - gu[:, 1]) * 10)), mat=tm); cache(tr_o, dat, int(FT[0]))
key_hide(tr_o, [(int((tl + 4.5) * FPS), HI)], LO, HI); key_hide(mu, [(LO, int((tl + 4.5) * FPS) - 1)], LO, HI)

# ---------------------------------------------------------------- light + camera
area('strip', (-.4, 2.2, 2.6), (0, -.6, 0), 2.6, 46, (1, .97, .93), size_y=.35); area('left', (-2.6, -1.8, 1.9), (0, -.6, 0), .9, 74, (1, 1, 1)); area('redkick', (2.6, .2, .9), (.3, 0, .1), .6, 10, (1, .10, .06)); area('top', (.4, -1.6, 3.4), (.2, -.9, 0), 1.4, 58, (.96, .98, 1))
KT = [-.02, .30, .80, 1.02, 1.55, 1.78, 2.08, 2.52]
KL = np.array([(-.50, -2.55, .92), (-.95, -1.10, .60), (-.72, -1.04, .56), (.16, -1.70, .92), (.24, -1.62, .84), (.40, -2.70, 1.30), (.10, -3.55, 1.95), (0, -3.70, 2.15)])
KG = np.array([(-.52, -1.2, 0), (-.50, .06, .02), (-.46, .06, .02), (.285, -.80, .01), (.285, -.80, .01), (.30, -.95, .06), (.05, -.62, .25), (0, -.95, .75)])
from scipy.interpolate import PchipInterpolator, CubicSpline
lt = lambda Kx: np.stack([PchipInterpolator(KT, Kx[:, i])(T) for i in range(3)], 1); from scipy.ndimage import gaussian_filter1d
loc, tg = lt(KL), lt(KG); ey = (prog(T, .85, 1.02) * (1 - smooth(prog(T, 1.55, 1.8))))[:, None] * np.array([0, 1, 0]) * (Y0 - .9857 + .075 - fd + .93)[:, None]; loc += ey; tg += ey      # track the artwork as it feeds
loc[:, 0] += .012 * noise1(T, 3); loc[:, 2] += .006 * noise1(T, 4)
KF = KG.copy(); KF[3:5, 1] = -.93; ft = lt(KF) + ey; fw = (tg - loc) / np.linalg.norm(tg - loc, axis=1, keepdims=True)      # aim above the horse so the caption gets clear film, but keep focus on its face
cam = camera(34); foc = ((ft - loc) * fw).sum(1); rack = 1 - .38 * bezier(prog(T, .78, .96), .4, 0, .6, 1) * (1 - bezier(prog(T, .98, 1.10), .2, 0, .1, 1)); foc = foc * rack     # focus snaps in on SHARP DETAIL
fst = np.exp(np.interp(T, [0, .3, .95, 1.1, 1.6, 2.0, 2.5], np.log([.55, .42, .42, .55, .55, .8, .8]))); key_camera(cam, F, loc, tg, np.interp(T, KT, np.radians([6, -4, -2, 5, 3, 0, 0, 0])), np.interp(T, KT, [38, 34, 33, 30, 29, 36, 40, 40]), foc, fst)
def calm(*_):   # as the transfer rolls over it mirrors the left softbox straight into the lens; take that one flash out
    bpy.data.objects['left'].visible_glossy = not 398 <= S.frame_current <= 403
bpy.app.handlers.frame_change_post.append(calm)
if __name__ == '__main__': render_frames(a, 270, 419, 's3')

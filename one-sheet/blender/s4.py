"""Scene 4 (7.00-10.00 s): position, press, time-compress, peel."""
from common import *
a = args(); S = new_scene(a, spp=10, world=.46, shutter=.55)
LO, HI = 418, 602; F = np.arange(LO, HI + 1); T = F / FPS - 7.0
SLAM, OPEN = cues.PRESS - 7, cues.OPEN - 7; PE0, PE1 = cues.PEEL[0] - 7, cues.PEEL[1] - 7
# ---------------------------------------------------------------- set
mesh('floor', [(-30, -30, -1.55), (30, -30, -1.55), (30, 30, -1.55), (-30, 30, -1.55)], [(0, 1, 2, 3)], mat=flat('floor', '#FAFAF8', .50, .62)); mesh('back', [(-30, 9, -2), (30, 9, -2), (30, 9, 30), (-30, 9, 30)], [(0, 1, 2, 3)], mat=flat('back', '#FAFAF8', .60, .5))
key = area('key', (-3.4, 1.4, 3.8), (0, 0, 0), 1.5, 170, (1, .98, .95)); area('fill', (3.6, -4.2, 3.4), (0, 0, .2), 3, 95, (.95, .975, 1)); rim = area('rim', (2.4, 3.0, 1.9), (0, 0, .1), 1.2, 70, (1, 1, 1), size_y=.4)
black = simple('blk', '#101012', .38, 0, .5); red = simple('red', '#C90511', .28, 0, .5, coat=.7); steel = simple('steel', '#CFD2D6', .2, 1.0); alu = simple('alu', '#A9ADB2', .33, 1.0); pad = simple('pad', '#2C2C2F', .6); grip = simple('grip', '#0C0C0C', .65); teflon = simple('teflon', '#5E4A35', .42)
box('lower', (1.60, 2.0, .16), (0, 0, -.081), pad, .05, 5); box('lowerplate', (1.52, 1.92, .08), (0, 0, -.19), alu, .02); box('stem', (.42, .9, .7), (0, .3, -.58), black, .05); box('base', (1.7, 2.7, .16), (0, .25, -1.42), black, .06); box('basered', (1.72, .02, .05), (0, -1.10, -1.40), red, .01); box('col', (.62, .42, 1.75), (0, 1.52, -.55), black, .06); box('hinge', (.9, .22, .22), (0, 1.42, .30), alu, .04); cyl('pin', .07, 1.05, (0, 1.42, .30), steel)
# upper platen pivots about the rear pin
piv = bpy.data.objects.new('pivot', None); S.collection.objects.link(piv); piv.location = (0, 1.42, .30)
def up(o, *_): o.parent = piv; return o
up(box('heat', (1.60, 2.0, .10), (0, -1.42, -.232), teflon, .03)); up(box('heat2', (1.58, 1.98, .05), (0, -1.42, -.16), alu, .015)); up(box('hous', (1.46, 1.86, .26), (0, -1.42, -.01), red, .10, 6)); up(box('arm', (.34, .80, .14), (0, -.38, .17), black, .04)); up(box('ctrl', (.86, .56, .15), (0, -1.86, .17), black, .045, 5))
for sx in (-1, 1): up(box(f'hs{sx}', (.05, .62, .05), (sx * .56, -2.52, .06), steel, .02))
up(cyl('handle', .055, 1.30, (0, -2.82, .06), grip, bevel=.03))
glow_m, g = material('glow'); em = g.node('ShaderNodeEmission'); g.link(lin('#FF2A10'), em.inputs[0]); hv = g.node('ShaderNodeValue'); g.link(g.v(hv.outputs[0]), em.inputs[1]); g.out(em.outputs[0])
for fr, v in zip(F, 7 * bezier(prog(T, .50, .62), .3, 0, .3, 1) * (1 - prog(T, 1.02, 1.3))): hv.outputs[0].default_value = float(v) + .02; hv.outputs[0].keyframe_insert('default_value', frame=int(fr))
up(box('seam', (1.612, 2.012, .016), (0, -1.42, -.176), glow_m, 0))
import skia; sys.path.insert(0, os.path.join(ROOT, 'art'))
def decal(name, draw, w, h, size, loc, mat_kw, rot=(0, 0, 0)):
    s = skia.Surface(w, h); cv = s.getCanvas(); cv.clear(0); draw(cv); p = os.path.join(TEX, name + '.png'); s.makeImageSnapshot().save(p, skia.kPNG); m, g = material(name); t = g.tex(p, g.uv('uv')); tr = g.node('ShaderNodeBsdfTransparent'); g.out(g.shade_mix(tr.outputs[0], principled(g, Base_Color=t.outputs[0], Emission_Color=t.outputs[0], **mat_kw), g.v(t.outputs[1]))); q, qf = grid(1, 1); o = mesh(name, np.c_[(q[:, 0] - .5) * size[0], (q[:, 1] - .5) * size[1], 0 * q[:, 0]], qf, uv=q, mat=m); o.location = loc; o.rotation_euler = rot; return up(o)
from artlib import text_path, place, fill, poly
decal('presslogo', lambda cv: cv.drawPath(place(text_path('COWBOY DTF', 'anton-400', 200, 6)[0], 600, 130, w=1120), fill('#FAFAF8')), 1200, 260, (1.12, .243), (0, -1.13, .1225), dict(Roughness=.4))
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg'}
def seg(ch):
    def d(cv):
        P = {'a': (60, 30, 180, 0), 'g': (60, 220, 180, 0), 'd': (60, 410, 180, 0), 'f': (40, 45, 165, 1), 'b': (240, 45, 165, 1), 'e': (40, 235, 165, 1), 'c': (240, 235, 165, 1)}
        for k in SEG[ch]:
            x, y, L, v = P[k]; w = 19; q = [(0, 0), (w, -w), (L - w, -w), (L, 0), (L - w, w), (w, w)]; cv.drawPath(poly([(x + (b if v else a_), y + (a_ if v else b)) for a_, b in q]), fill('#FF2B1A'))
    return d
digs = []
for i in range(9): o = decal(f'dig{i}', seg(str(i)), 280, 440, (.235, .37), (0, -1.86, .2485), dict(Roughness=.3, Emission_Strength=2.6)); digs.append(o)
ct = [int((7 + SLAM + .02) * 60) + int(round(k * 3.4)) for k in range(9)]                     # 8 seconds pass in half a second
for i in range(9): j = 8 - i; key_hide(digs[i], [(LO if i == 8 else ct[j], (ct[j + 1] - 1) if j < 8 else HI)], LO, HI)
op = math.radians(58); close = in_cubic(prog(T, .10, SLAM)); opn = spring(T - OPEN, 1.7, .62) * (T >= OPEN); ang = op * (1 - close) + op * 1.12 * opn + .030 * ring(T - SLAM, 13, .22) * (T < OPEN); ang = np.maximum(ang, 0) + .0
key_xform(piv, F, None, np.stack([-ang, 0 * T, 0 * T], 1))

# ---------------------------------------------------------------- shirt on the platen
tee = Tee('platen'); shirt = tee.obj('shirt', cotton('cot', '#0D0D0E', 'mustang', tex=2850, print_on='prop', label=False)); shirt['print'] = 0.0; shirt.keyframe_insert('["print"]', frame=LO); sf = int((7 + SLAM + .2) * 60); shirt['print'] = 0.0; shirt.keyframe_insert('["print"]', frame=sf); shirt['print'] = 1.0; shirt.keyframe_insert('["print"]', frame=sf + 1)
m = shirt.modifiers.new('sol', 'SOLIDIFY'); m.thickness = .008; m.offset = -1
cotton_fuzz('fuzz', tee, tee.pos, (-6.5, 6.5, 8.5, 23.0), 26000)

# ---------------------------------------------------------------- transfer: arrive, bond, peel
gu, gf = grid(90, 86); FW, FH = 1.05, 1.0; x0, y0 = (gu[:, 0] - .5) * FW, (gu[:, 1] - .5) * FH
surf = tee.surface(x0 * 10, y0 * 10 + 16.5); rest = surf.copy(); rest[:, 2] += .010; cxy = np.array([0, -.01])
def curl(t):
    """Sheet peeled along a moving straight crease. The free side follows curvature k0*exp(-a/rho), i.e. a relaxed elastica: tight at the bond line, straight at the hand."""
    k = prog(t, PE0, PE1); c01 = float(.10 * bezier(prog(t, PE0, PE0 + .22), .4, 0, .4, 1) + .90 * bezier(prog(t, PE0 + .16, PE1), .30, .06, .62, .90)); c01 += .004 * math.sin(t * 74) * math.sin(math.pi * float(k))        # adhesive chatter
    phi = math.radians(lerp(148, 118, float(smooth(k)))); d = np.array([math.cos(phi), math.sin(phi)]); s = x0 * d[0] + y0 * d[1]; lo, hi = s.min(), s.max(); c = lo + (hi - lo + .02) * c01
    A = np.maximum(c - s, 0); th = math.radians(lerp(70, 158, float(smooth(prog(t, PE0, PE0 + .5))))) + .06 * math.sin(t * 9); rho = lerp(.085, .15, float(k)); aa = np.linspace(0, 1.8, 900); an = th * (1 - np.exp(-aa / rho)) - .22 * aa ** 2 * (1 + .25 * math.sin(t * 7)); X = np.r_[0, np.cumsum(np.cos(an))[:-1]] * (aa[1]); Z = np.r_[0, np.cumsum(np.sin(an))[:-1]] * (aa[1])
    q = rest.copy(); m = A > 0; off = c - A - np.interp(A, aa, X) * 1.0      # move back along -d by X(A) from the crease
    q[m, 0] = (x0 + d[0] * ((c - np.interp(A, aa, X)) - s))[m]; q[m, 1] = (y0 + d[1] * ((c - np.interp(A, aa, X)) - s))[m] + cxy[1]; q[m, 2] = np.interp(A, aa, Z)[m] + np.minimum(rest[m, 2], .03)
    per = (-x0 * d[1] + y0 * d[0]); q[m, 2] += (.020 * np.sin(per * 7 + t * 15) * np.clip(A, 0, 1))[m]; return q
dat = np.empty((len(T), len(gu), 3), np.float32); end = curl(PE1 - .004); vel = (end - curl(PE1 - .024)) / .02; mid_end = end.mean(0)
for j, t in enumerate(T):
    if t < .40:   # flies in from the lens, flexing, then settles flat
        k = float(bezier(prog(t, -.03, .40), .30, .10, .35, 1)); e = 1 - k; bend = .55 * e + .10 * math.sin(t * 26) * e; R = rotm(.97 * e, .10 * math.sin(math.pi * k), -.12 * math.sin(math.pi * k)); P = np.c_[x0, y0, bend * (y0 ** 2 * 1.6 + x0 * y0 * .5) + .03 * e * np.sin(x0 * 8 + t * 22)] @ R.T + np.array([-.35 * e, -3.23 * e ** 1.15 - .01, 2.56 * e ** .85]); w = float(smooth(prog(t, .28, .40))); lag = np.clip((k - .80) / .20 * 1.6 - (y0 / FH + .5) * .6, 0, 1); dat[j] = P * (1 - w * lag[:, None]) + (rest + np.array([0, 0, .0])) * (w * lag[:, None])
    elif t < PE0: 
        z = rest.copy(); lift = .035 * max(0, 1 - (t - .40) / .10) * np.maximum(0, np.hypot(x0, y0) - .45); z[:, 2] += lift; dat[j] = z
    elif t < PE1 - .004: dat[j] = curl(t)
    else:         # released: carries its momentum up and out past the lens
        u = t - PE1 + .004; Rr = rotm(-1.6 * u * 2.2, .9 * u * 2.0, .7 * u); rel = end - mid_end; flatten = min(1, u * 5); lag = 1 - math.exp(-u * 9)
        dat[j] = mid_end + rel @ Rr.T + np.array([-1.3, -3.2, 5.2]) * (u * .55 + 3.6 * u * u) + (vel - vel.mean(0)) * (1 - math.exp(-u * 22)) / 22 * .4
fuv = np.c_[gu[:, 0], gu[:, 1]] * [FW / .95, FH / .90] - [(FW / .95 - 1) / 2, (FH / .90 - 1) / 2]; ed = np.minimum(np.minimum(gu[:, 0], 1 - gu[:, 0]) * 10.5, np.minimum(gu[:, 1], 1 - gu[:, 1]) * 10)
f1 = mesh('filmA', dat[0], gf, uv=fuv, attrs=dict(edge=ed), mat=film('fA', 'mustang', 2850, haze=.15, gloss=.09)); cache(f1, dat, LO); key_hide(f1, [(LO, sf)], LO, HI)
f2 = mesh('filmB', dat[0], gf, uv=fuv, attrs=dict(edge=ed), mat=film('fB', haze=.17, gloss=.07, tint='#D9E4EA')); cache(f2, dat, LO); key_hide(f2, [(sf + 1, HI)], LO, HI)

# ---------------------------------------------------------------- time compression: the "day" sweeps over the press while the counter runs
k = prog(T, SLAM + .03, OPEN - .02); sw = np.where((T > SLAM) & (T < OPEN), k, 0); an = math.pi * 2 * smooth(sw); r = 3.7
for i, fr in enumerate(F):
    p = np.array([-3.4 * math.cos(an[i]) - 1.0 * math.sin(an[i]), 1.4 - 2.6 * math.sin(an[i]) ** 2, 3.8]); key.location = p; aim(key, (0, 0, 0)); key.keyframe_insert('location', frame=int(fr)); key.keyframe_insert('rotation_quaternion', frame=int(fr))
# macro lighting for the peel: less ambient, more rake, so film highlights travel
key_ambient([LO, 474, 500, HI], [.46, .46, .26, .26]); mac = area('mac', (-1.6, 1.5, .95), (0, 0, 0), .7, 1, (1, .98, .95), size_y=.35)
for fr, e in ((474, 0), (500, 30)): mac.data.energy = e; mac.data.keyframe_insert('energy', frame=fr)

# ---------------------------------------------------------------- camera
from scipy.interpolate import PchipInterpolator
KT = [-.05, .45, .98, 1.32, 1.95, 2.62, 3.05]
KL = np.array([(-.55, -5.2, 3.9), (-.50, -5.0, 3.7), (.10, -4.5, 3.6), (-.42, -1.60, 1.74), (-.18, -1.52, 1.62), (.12, -1.30, 1.55), (.02, -.72, 1.50)])
KG = np.array([(0, .15, .25), (0, .12, .20), (0, .02, .22), (0, .03, .06), (.0, .06, .12), (0, .05, .08), (0, -.005, .02)])
lt = lambda K_: np.stack([PchipInterpolator(KT, K_[:, i])(T) for i in range(3)], 1); loc, tg = lt(KL), lt(KG); sh = np.stack([.03 * ring(T - SLAM, 11, .2), 0 * T, .085 * ring(T - SLAM, 9, .22)], 1); loc += sh; tg += sh * .7
cam = camera(34); fov = np.interp(T, [0, .98, 1.32, 3.05], [37, 36, 34, 32]); foc = np.linalg.norm(tg - loc, axis=1); fst = np.exp(np.interp(T, [0, .9, 1.35, 2.6, 3.0], np.log([1.6, 1.6, .85, .85, 1.1]))); key_camera(cam, F, loc, tg, np.interp(T, KT, np.radians([0, 0, 0, -3, -1, 2, 0])), fov, foc, fst)
if __name__ == '__main__': render_frames(a, 420, 599, 's4')

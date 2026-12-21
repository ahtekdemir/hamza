"""Scenes 1-2 (0.00-4.50 s) + the loop-out (14.70-15.00 s). One continuous set, one continuous camera move."""
from common import *
from fontTools.ttLib import TTFont

a = args(); S = new_scene(a, spp=10, world=.50, shutter=.62)
GRID = [['globe', 'sunset', 'fullsend'], ['dice', 'mustang', 'flower'], ['bolt', 'star', 'skull'], ['eye', 'butterfly', 'warp']]
GARMENT = dict(mustang='black', globe='white', sunset='black', fullsend='red', star='white', dice='red', flower='white', skull='black', eye='white', bolt='black', butterfly='black', warp='silver')
FAB = dict(black='#0D0D0E', white='#E4E4E0', red='#C90511', silver='#BDBDBD')
SHEET = [['star', 'fullsend'], ['bolt', 'globe'], ['skull', 'dice'], ['eye', 'warp'], ['butterfly', 'sunset'], ['mustang', 'flower']]   # far row first
LO, HI = -20, 270                       # frames baked (negative = loop-out, rendered as 880-899)
F = np.arange(LO, HI + 1); T = F / FPS
SC = .95; PX, PZ = 2.52, 2.62

# ------------------------------------------------------------------ lights + cyc
wall = mesh('wall', [(-40, 1.5, -40), (40, 1.5, -40), (40, 1.5, 40), (-40, 1.5, 40)], [(0, 1, 2, 3)], mat=flat('wall', '#FAFAF8', .56, .62))
area('key', (-14, -21, 16), (0, 0, 0), 7, 4700, (1, .985, .96)); area('fill', (12, -16, 3), (0, 0, 0), 9, 480, (.95, .975, 1)); area('rim', (3, -1.5, 13), (0, 0, 2), 6, 500, size_y=1.2)
mk = area('macro', (-2.4, -.95, 2.9), (0, -.42, 1.3), .55, 135, (1, .97, .92))   # raking light that carves the knit in the opening macro
mk.data.keyframe_insert('energy', frame=22); mk.data.energy = 0; mk.data.keyframe_insert('energy', frame=44)

key_ambient([-20, 14, 44], [.125, .125, .50])
for n_, e_ in (('key', 4700), ('fill', 480)):
    l_ = bpy.data.lights[n_]; l_.energy = e_ * .22; l_.keyframe_insert('energy', frame=14); l_.energy = e_; l_.keyframe_insert('energy', frame=44)

# ------------------------------------------------------------------ shirts
tees = [Tee('hang0'), Tee('hang1'), Tee('hang2')]; base = tees[0]
pop = cues.POP                          # "12 SHIRTS." lands
recoil = spring(T - pop + .012, 2.7, .5)
names = [n for r in GRID for n in r]; tarr = {names[i]: t for i, t in cues.ARRIVE.items()}; tarr['mustang'] = -9
tsep = {n: cues.SEPARATE[i] for i, n in enumerate(names)}
centre = {}; pose = {}
for i, n in enumerate(names):
    r, c = divmod(i, 3); x, z = (c - 1) * PX, (1.5 - r) * PZ; out = np.sign(z)
    P = np.stack([np.full(len(T), x), np.zeros(len(T)), z + out * recoil * 1.06], 1)
    P[:, 2] += out * .05 * np.sin(np.maximum(T - 1.3, 0) * 2.2)                      # the grid keeps breathing
    R = np.zeros((len(T), 3)); s = np.full(len(T), SC); react = {ax: np.zeros(len(T)) for ax in 'xyz'}; dly = 0
    if n != 'mustang':   # fly in past the lens, brake hard, overshoot, settle
        t0 = tarr[n]; dr = np.array([x * 1.9 + (.9 if x == 0 else 0), -15.0, z * 1.5]); k = bezier(prog(T, t0 - .36, t0), .25, .55, .35, 1); land = ring(T - t0, 3.4, .32)
        P += dr * (1 - k)[:, None] - np.sign(dr) * np.array([.10, .16, .06]) * land[:, None]
        R += np.stack([-.9 * np.sign(z) * (1 - k) - .10 * land, (.25 + .2 * (i % 2)) * (1 - k), -.8 * np.sign(x or 1) * (1 - k) + .07 * np.sign(x) * land], 1)
        d = -dr / np.linalg.norm(dr)
    # exit: slide away, staggered, accelerating with a lean
    te = tsep[n] + .16 + .02 * abs(r - 1.5); e = in_cubic(prog(T, te, te + .52)); ex = np.array([[-1, 1][c > 1] * 9.0 if c != 1 else 0, 2.0 if c == 1 else 0, 0 if c != 1 else out * 10.5]); P += ex * e[:, None]; R[:, 1] += -.22 * np.sign(ex[0]) * e; R[:, 2] += .35 * np.sign(ex[0]) * e
    tee = tees[(i * 2 + r) % 3] if n != 'mustang' else base; o = tee.obj('tee_' + n, cotton('cot_' + n, FAB[GARMENT[n]], n, print_on='prop', knit=1.0 if n == 'mustang' else .6, tex=2850 if n == 'mustang' else 475, far_tex=475 if n == 'mustang' else None)); o['print'] = 1.0
    data = np.empty((len(T), len(tee.pos), 3), np.float32)
    for j, t in enumerate(T):
        q = tee.pos.copy()
        if n != 'mustang': q = q + .8 * (d[1] * base.react('y', t - tarr[n]) + d[0] * base.react('x', t - tarr[n]))
        q = q + .8 * out * base.react('z', t - pop - .03) - .9 * np.sign(ex[0]) * base.react('x', t - te - .1) * (1 if c != 1 else 0)
        data[j] = q
    cache(o, data, LO); key_xform(o, F, P, R, s); centre[n], pose[n] = P, R; pose[n + '_shape'] = data
    fs = int(round(tsep[n] * FPS)); o['print'] = 1.0; o.keyframe_insert('["print"]', frame=fs - 1); o['print'] = 0.0; o.keyframe_insert('["print"]', frame=fs)
    key_hide(o, [(LO, 170) if n == 'mustang' else (int((tarr[n] - .37) * FPS), 172)], LO, HI)
    if n == 'mustang':  # thickness reads at the collar in the opening; loose fibres only exist while the lens is close
        for fr_, v_ in ((36, 0.0), (37, 1.0)): o['far'] = v_; o.keyframe_insert('["far"]', frame=fr_)
        fz = cotton_fuzz('fuzz', base, base.pos, (-5.5, 6.5, 8.0, 23.4), 30000); fz.location = P[int(np.argmin(abs(T)))]; fz.scale = (SC,) * 3; key_hide(fz, [(LO, 40)], LO, HI)
        m = o.modifiers.new('sol', 'SOLIDIFY'); m.thickness = .006; m.offset = -1

# ------------------------------------------------------------------ gang sheet: 22 x 60 in, unrolling runway
K = 1.33; W, L = 2.2 * K, 6.0 * K; NEAR = np.array([0, -11.1, -.86]); slam = cues.SLAM_A
def slope(q): return np.radians(-6 + 60 * smoother(clamp01(q)) ** .95)
qs = np.linspace(0, 1, 800); dy, dz = np.cos(slope(qs)), np.sin(slope(qs)); YY = np.r_[0, np.cumsum((dy[1:] + dy[:-1]) / 2)] * L / 799; ZZ = np.r_[0, np.cumsum((dz[1:] + dz[:-1]) / 2)] * L / 799
def sheet_point(x, s, t):
    """x across (-W/2..W/2), s along from near edge (0..L), vectorised; returns world points and normals."""
    q = s / L; u = L * (1 - bezier(prog(t, *cues.UNROLL), .45, .05, .35, 1))           # roll front travels far -> near
    ph = 2 * math.pi * (q * 1.15 - (t - 2.3) * .85); amp = .055 + .30 * np.exp(-max(0, t - 2.86) * 3.2) * (t > 2.3)
    rip = .34 * ring(t - slam - (1 - q) * .20, 3.3, .22) * np.exp(-(1 - q) * .6)     # shock wave from the type landing
    w = amp * np.sin(ph) * (.45 + .55 * (1 - q)) + rip + .05 * np.sin(ph * 1.7 + x * 1.1) + .10 * (x / W * 2) ** 2 * np.sin((t - 2.0) * 3.1 + q * 4)
    y0, z0, th = np.interp(q, qs, YY), np.interp(q, qs, ZZ), slope(q); N = np.stack([np.zeros_like(q), -np.sin(th), np.cos(th)], -1)
    p = np.stack([x, y0, z0], -1) + N * w[..., None]
    if u > 1e-4:   # still rolled below the front: Archimedean spiral
        r0, th_f = .10, .0075; Rr = np.sqrt(r0 ** 2 + th_f * u / math.pi); m = s < u; d = u - s; r = np.sqrt(np.maximum(Rr ** 2 - th_f * d / math.pi, r0 ** 2 * .5)); ang = np.where(m, 2 * (Rr - r) * math.pi / th_f * 1.0, 0)
        yf, zf, tf = np.interp(u / L, qs, YY), np.interp(u / L, qs, ZZ), float(slope(u / L)); tv = np.array([0, -math.cos(tf), -math.sin(tf)]); nv = np.array([0, -math.sin(tf), math.cos(tf)]); ww = np.interp(u, s.ravel()[np.argsort(s.ravel())], w.ravel()[np.argsort(s.ravel())])
        cen = np.array([0, yf, zf]) + nv * (Rr + ww); q2 = cen + (np.sin(ang) * r)[..., None] * tv - (np.cos(ang) * r)[..., None] * nv; q2[..., 0] = x; p = np.where(m[..., None], q2, p)
    return p + NEAR

guv, gf = grid(26, 150); gx, gs = (guv[:, 0] - .5) * W, guv[:, 1] * L
sd = np.stack([sheet_point(gx, gs, t) for t in T[T > 2.2]]); F2 = F[T > 2.2]
def margins(cw, w, h):   # production text printed in the gutter
    import skia; sys.path.insert(0, os.path.join(ROOT, 'art')); from artlib import text_path, place, fill, col, stroke
    cw.clear(0); red = fill('#E10613'); k = fill('#111111')
    for s, cx, cy, wd, c in (('COWBOYDTF.COM', w * .22, h - 16, w * .20, red), ('GANG SHEET 22 x 60 IN', w * .73, h - 16, w * .30, k), ('22 x 60 IN', w * .5, 16, w * .13, k)): cw.drawPath(place(text_path(s, 'archivo-black-400', 40, 2)[0], cx, cy, w=wd), c)
    for i in range(7):
        y = (.43 + 9.857 * i) / 60 * h
        for x in (12, w / 2, w - 12): cw.drawLine(x - 8, y, x + 8, y, stroke('#111111', 2.2)); cw.drawLine(x, y - 8, x, y + 8, stroke('#111111', 2.2))
def margin_tex():
    import skia; p = os.path.join(TEX, 'margin_100.png')
    if os.path.exists(p): return
    w, h = 1100, 3000; s = skia.Surface(w, h); margins(s.getCanvas(), w, h); s.makeImageSnapshot().save(p, skia.kPNG)
margin_tex(); ed = np.minimum(np.minimum(guv[:, 0], 1 - guv[:, 0]) * 22, np.minimum(guv[:, 1], 1 - guv[:, 1]) * 60)
sheet = mesh('sheet', sd[0], gf, uv=guv, attrs=dict(edge=ed), mat=film('film', 'margin', 100, haze=.11, gloss=.05)); cache(sheet, sd, int(F2[0])); key_hide(sheet, [(138, HI)], LO, HI)

# ------------------------------------------------------------------ prints: peel off the cotton, fly, land on the film
from scipy.spatial.transform import Rotation as Rot, Slerp
uvp, fp = grid(22, 21); lx, lz = (uvp[:, 0] - .5) * .95, (uvp[:, 1] - .5) * .90
sidx = {n: (r, c) for r, row in enumerate(SHEET) for c, n in enumerate(row)}
F3 = F[(T > 1.95)]; T3 = F3 / FPS
def ink_mat(n):
    m, g = material('ink_' + n); t = g.tex(os.path.join(TEX, f'{n}_{2850 if n in ("mustang", "flower") else 1026}.png'), g.uv('uv')); tr = g.node('ShaderNodeBsdfTransparent'); bf = g.v(g.node('ShaderNodeNewGeometry').outputs['Backfacing'])
    sh = principled(g, Base_Color=g.mix(t.outputs[0], (.86, .86, .85), bf * 0 + 0), Roughness=.30, Specular_IOR_Level=.22); wb = principled(g, Base_Color=(.85, .85, .84), Roughness=.6)
    g.out(g.shade_mix(tr.outputs[0], g.shade_mix(sh, wb, bf), g.v(t.outputs[1]))); return m
for i, n in enumerate(names):
    r, c = sidx[n]; cx, cs = (c - .5) * (9.5 + 1.0) / 10 * K, L - (.857 + 4.5 + r * 9.857) / 10 * K
    t0, t1 = tsep[n], cues.LAND[r * 2 + c][2]; tee = tees[(i * 2 + i // 3) % 3] if n != 'mustang' else base
    ju = uvp[:, 0] * 9.5 - 4.75; jv = uvp[:, 1] * 9.0 + 12.0; data = np.empty((len(T3), len(uvp), 3), np.float32)
    j0 = int(np.searchsorted(F, int(round(t0 * FPS)))); surf = tee.surface(ju, jv, pose[n + '_shape'][j0]); P0 = centre[n][j0]
    pe = sheet_point(np.array([cx, cx + .1, cx]), np.array([cs, cs, cs + .1]), 9.0); ex = pe[1] - pe[0]; ey = pe[2] - pe[0]; ex /= np.linalg.norm(ex); ey /= np.linalg.norm(ey); en = np.cross(ex, ey); RE = np.stack([ex, -en, ey], 1)   # local (x, y=back, z=up)
    r0, r1 = Rot.from_matrix(rotm(*pose[n][j0])), Rot.from_matrix(RE); sl = Slerp([0, 1], Rot.concatenate([r0, r1])); sgn = 1 if P0[0] > .1 or (abs(P0[0]) < .1 and i % 2) else -1
    c1 = P0 + np.array([sgn * 1.2, -3.8, .9]); c2 = pe[0] + en * 3.4 + np.array([sgn * 1.4, .4, .6]); spin = sgn * (math.pi * 2)
    for j, t in enumerate(T3):
        k = float(bezier(prog(t, t0, t1), .42, .0, .30, 1)); kr = float(bezier(prog(t, t0 + .06, t1 - .02), .45, 0, .35, 1)); ce = sheet_point(np.array([cx]), np.array([cs]), max(t, 2.86) if t < 2.86 else t)[0]
        C = (1 - k) ** 3 * P0 + 3 * (1 - k) ** 2 * k * c1 + 3 * (1 - k) * k * k * c2 + k ** 3 * ce; Rk = sl([kr])[0].as_matrix() @ rotm(0, 0, spin * kr) @ rotm(.35 * math.sin(math.pi * kr) * sgn, 0, 0); sc = SC + (K - SC) * float(smooth(np.array(kr)))
        fl = np.stack([lx, .07 * math.sin(math.pi * kr) * np.sin(lx * 4.2 + t * 21) + .05 * math.sin(math.pi * kr) * np.sin(lz * 5 - t * 17), lz], 1)
        w0 = 1 - float(smooth(prog(t, t0, t0 + .22))); shp = surf * w0 + fl * (1 - w0)
        P = C + sc * shp @ Rk.T - np.array([0, .02, 0]) * (1 if w0 > 0 else 0)
        w1 = float(smoother(prog(t, t1 - .13, t1)))
        if w1 > 0: Q = sheet_point(cx + lx * K, cs + lz * K, t); P = P * (1 - w1) + (Q + en * .014) * w1
        data[j] = P
    o = mesh('ink_' + n, data[0], fp, uv=uvp, mat=ink_mat(n)); cache(o, data, int(F3[0])); key_hide(o, [(int(round(t0 * FPS)), HI)], LO, HI)

# ------------------------------------------------------------------ typography
red3d = flat('type', RED, .86, .16)
def line(parts, font, width):
    """Objects for consecutive substrings of one line, placed by true advance widths so the set line is optically exact."""
    f = TTFont(os.path.join(ROOT, 'fonts', font + '.ttf')); gs, cm, hm = f.getGlyphSet(), f.getBestCmap(), f['hmtx']; from fontTools.pens.boundsPen import BoundsPen
    x = 0; info = []
    for p in parts:
        lo, hi, bo, to = 1e9, -1e9, 1e9, -1e9
        for ch in p:
            b = BoundsPen(gs); gs[cm[ord(ch)]].draw(b)
            if b.bounds: lo, hi, bo, to = min(lo, x + b.bounds[0]), max(hi, x + b.bounds[2]), min(bo, b.bounds[1]), max(to, b.bounds[3])
            x += hm[cm[ord(ch)]][0]
        info.append((p, lo, hi, bo, to))
    A, B = min(q[1] for q in info), max(q[2] for q in info); y0, y1 = min(q[3] for q in info), max(q[4] for q in info); k = width / (B - A); out = []
    for p, lo, hi, bo, to in info: o, h = type3d(p.strip(), font, (hi - lo) * k, red3d, depth=.16, name='t_' + p.strip(), bevel=.008); out.append((o, np.array([((lo + hi) / 2 - (A + B) / 2) * k, 0, ((bo + to) / 2 - (y0 + y1) / 2) * k])))
    return out, (y1 - y0) * k
(one, two, shirts), hA = line(['1', '2', ' SHIRTS.'], 'anton-400', 6.35); (o1, l1), (o2, l2), (o3, l3) = one, two, shirts
(b1, bg), hB = line(['1', ' GANG'], 'anton-400', 5.45); (bs,), hS = line(['SHEET.'], 'anton-400', 5.45); print('type heights', hA, hB, hS)
bpy.data.objects.remove(b1[0]); zB = 5.42 - hB / 2; zS = zB - hB / 2 - .20 - hS / 2
yT = .10; pf = prog(T, pop - .13, pop); hit = np.exp(math.log(8) * (1 - (.40 * pf + .60 * pf ** 3)))      # apparent size 8x -> 1x: it comes past the lens already moving
sq = ring(T - pop, 5, .3)
def fly(l): return np.stack([l[0] * (1 + 0 * T), yT - 27.2 * (1 - 1 / hit), l[2] * (1 + 0 * T)], 1)
up = bezier(prog(T, 2.10, 2.62), .5, 0, .15, 1); kg = hB / hA
P1 = fly(l1); tgt1 = np.array([b1[1][0], yT, zB + b1[1][2]]); P1 = P1 * (1 - up)[:, None] + tgt1 * up[:, None]; P1[:, 1] -= 1.6 * np.sin(math.pi * up); s1 = (1 + .05 * sq) * (1 + (kg - 1) * up); R1 = np.zeros((len(T), 3)); R1[:, 2] = 0
push = ring(T - slam, 4.2, .3)
key_xform(o1, F, P1 + np.stack([0 * T, 0 * T, -.10 * push], 1), R1, s1); key_hide(o1, [(53, HI)], LO, HI)
e2 = in_cubic(prog(T, 2.04, 2.46)); P2 = fly(l2) + np.stack([1.2 * e2, -1.5 * e2, -12 * e2], 1); key_xform(o2, F, P2, np.stack([0 * T, 1.5 * e2, 0 * T], 1), 1 + .05 * sq); key_hide(o2, [(53, 150)], LO, HI)
e3 = in_cubic(prog(T, 2.06, 2.50)); P3 = fly(l3) + np.stack([11 * e3, 0 * T, 0 * T], 1); key_xform(o3, F, P3, np.stack([0 * T, 0 * T, 0 * T], 1), 1 + .05 * sq); key_hide(o3, [(53, 152)], LO, HI)
def drop(o, l, z, t0): 
    d = in_quad(prog(T, t0 - .26, t0)); b = ring(T - t0, 3.6, .34); key_xform(o, F, np.stack([l[0] + 0 * T, yT + 0 * T, z + l[2] + 9.5 * (1 - d) - .16 * b], 1), np.stack([-.5 * (1 - d), 0 * T, 0 * T], 1), 1 + 0 * T); key_hide(o, [(int((t0 - .27) * FPS), HI)], LO, HI)
drop(bg[0], bg[1], zB, slam); drop(bs[0], bs[1], zS, cues.SLAM_B)

# ------------------------------------------------------------------ camera
cam = camera(28); h0 = np.array([0, 0, .5 * PZ]); face = h0 + SC * np.array([.135, -.42, .125]); cheek = h0 + SC * np.array([.1395, -.42, .0765])
D = np.empty(len(T)); tg = np.empty((len(T), 3)); off = np.empty((len(T), 3)); fov = np.empty(len(T)); roll = np.empty(len(T))
v0 = .55     # log-dolly speed at t=0; loop-out arrives with exactly this velocity
for j, t in enumerate(T):
    if t < 0: x = -t / .30; ld = math.log(1.38) - v0 * -t - 2.55 * (x ** 2.2); kk = 0
    else:
        kk = float(bezier(prog(t, .20, .98), .62, .0, .14, 1)); d0 = math.log(1.38) + v0 * min(t, .5) * (1 - kk); ld = d0 * (1 - kk) + math.log(27.2) * kk
    D[j] = math.exp(ld); f0 = face if t >= 0 else cheek + (face - cheek) * (1 - min(1, -t / .30)) ** 2.0; tg[j] = f0 * (1 - kk) + np.array([0, 0, 0]) * kk
    v = np.array([-.42, -1, -.30]); v /= np.linalg.norm(v); w = v * (1 - kk) + np.array([0, -1, 0]) * kk; off[j] = w / np.linalg.norm(w); roll[j] = math.radians(-9) * (1 - kk)
dz = bezier(prog(T, 2.0, 2.95), .55, 0, .25, 1); fov = 28 + 14 * dz; Dz = 19.45 * math.tan(math.radians(21)) / np.tan(np.radians(fov / 2)); D = np.where(T >= 1.0, D * (1 - dz) + Dz * dz, D)
D *= 1 - .035 * smooth(prog(T, 1.05, 2.05)) * (1 - dz) - .03 * smooth(prog(T, 3.0, 4.2)); loc = tg + off * D[:, None]; loc[:, 2] += 4.2 * dz; tg[:, 2] += .15 * dz
shake = lambda t0, am: np.stack([am * ring(T - t0, 11, .22) * .5, 0 * T, am * ring(T - t0, 9, .22)], 1)
loc += shake(pop, .16) + shake(slam, .13) + shake(cues.SLAM_B, .07); tg += (shake(pop, .16) + shake(slam, .13) + shake(cues.SLAM_B, .07)) * .6
dv = in_cubic(prog(T, *cues.DIVE)); m = sheet_point(np.array([-.45 * K]), np.array([L - (.857 + 4.5 + 5 * 9.857) / 10 * K]), 9.0)[0]   # dive to the mustang on the near row
loc = loc * (1 - dv)[:, None] + (m + np.array([.10, -.62, 1.15])) * dv[:, None]; tg = tg * (1 - dv)[:, None] + (m + np.array([.12, .30, 0])) * dv[:, None]; roll += -.10 * dv
foc = np.linalg.norm(tg - loc, axis=1); foc = np.where(T < 1, foc, np.where(T < 2.4, foc, foc)); near = np.abs(m[1] + 1.2 - loc[:, 1]); fd = foc * (1 - dz) + (foc * .74) * dz; fd = fd * (1 - dv) + np.linalg.norm(m - loc, axis=1) * dv
fst = np.exp(np.interp(T, [-.3, 0, .3, .8, 2.0, 2.9, 4.0, 4.5], np.log([3.0, 1.0, .9, 1.2, 1.2, 1.0, 1.0, .5])))
key_camera(cam, F, loc, tg, roll, fov, fd, fst)

if __name__ == '__main__':
    render_frames(a, 0, 269, 's12')
    # loop-out frames 880..899 are time -20..-1
    lo = [f for f in range(880, 900)]
    if a.frames: want = set(sum([list(range(int(p.split('-')[0]), int(p.split('-')[-1]) + 1, a.step)) for p in a.frames.split(',')], [])); lo = [f for f in lo if f in want]
    i, n = map(int, a.part.split('/'))
    for f in lo[i::n]:
        p = os.path.join(a.out, f'{f:04d}.exr')
        if os.path.exists(p) and not os.environ.get('FORCE'): continue
        shoot(a, f, f - 900, p, 'loop')

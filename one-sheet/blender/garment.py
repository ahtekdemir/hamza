"""Cut a T-shirt pattern, sew it, and drape it with Blender's cloth solver.

Pattern units are inches (size S tee: 18.5 in chest, 27 in body). Results are stored in scene units, 1 unit = 10 in.
usage: python garment.py <out_dir> <variant>      variants: hang0 hang1 hang2 platen, plus hang0_x/_y/_z = inertia pulse clips
"""
import sys, os, math, time
import numpy as np
import bpy
from scipy.spatial import Delaunay
from matplotlib.path import Path as MPath

IN = 0.0254
NECK_F = [(3.45, 27.0), (3.15, 25.6), (2.35, 24.5), (1.2, 23.95), (0, 23.8)]
NECK_B = [(3.45, 27.0), (2.6, 26.55), (1.4, 26.3), (0, 26.25)]
SEAM = [(3.45, 27.0), (8.5, 25.4), (11.6, 23.35), (14.6, 20.9)]     # shoulder + sleeve top
CUFF = [(14.6, 20.9), (10.75, 15.75)]
UNDER = [(10.75, 15.75), (9.45, 17.3), (9.25, 16.6), (9.2, 9), (9.25, 0)]
HEM = [(9.25, 0), (0, -.12)]

def resample(p, d):
    p = np.array(p, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = max(2, int(round(s[-1] / d)) + 1)
    t = np.linspace(0, s[-1], n); return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]

def bez(p, d):  # smooth resample
    from scipy.interpolate import PchipInterpolator, CubicSpline
    p = np.array(p, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = max(2, int(round(s[-1] / d)) + 1); t = np.linspace(0, s[-1], n)
    return np.c_[CubicSpline(s, p[:, 0])(t), CubicSpline(s, p[:, 1])(t)]

def pattern(d):
    """Returns verts2d, panel flag, tris. Seam verts are shared between front and back."""
    seam, cuff, under, hem = resample(SEAM, d), resample(CUFF, d), resample(UNDER, d), resample(HEM, d)
    def outline(neck):
        n = bez(neck, d); right = [(n[::-1], 'neck'), (seam, 'seam'), (cuff, 'open'), (under, 'seam'), (hem, 'open')]
        pts, tag = [], []
        for seg, t in right:
            for i, q in enumerate(seg[:-1]): pts.append(tuple(q)); tag.append('seam' if (i == 0 and t != 'neck') else t)
        pts.append(tuple(hem[-1])); tag.append('open'); m = len(pts)
        for i in range(m - 2, 0, -1): pts.append((-pts[i][0], pts[i][1])); tag.append(tag[i])
        # corners between a seam and an opening belong to the seam
        return np.array(pts), np.array(tag)
    V, P, T = [], [], []; shared = {}
    for panel, neck in ((0, NECK_F), (1, NECK_B)):
        o, tag = outline(neck); mp = MPath(np.r_[o, o[:1]])
        xs = np.arange(-15, 15, d); ys = np.arange(-1, 28, d * math.sqrt(3) / 2); g = []
        for j, y in enumerate(ys): g += [(x + (j % 2) * d / 2, y) for x in xs]
        g = np.array(g); inside = mp.contains_points(g); g = g[inside]
        from scipy.spatial import cKDTree
        dist, _ = cKDTree(o).query(g); g = g[dist > d * .62]
        q = np.r_[o, g]; tri = Delaunay(q).simplices; c = q[tri].mean(1); tri = tri[mp.contains_points(c, radius=-1e-6)]
        a = q[tri]; e1, e2 = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; area = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; tri = tri[np.abs(area) > 1e-4 * d]; area = area[np.abs(area) > 1e-4 * d]
        flip = (area < 0) if panel == 0 else (area > 0); tri[flip] = tri[flip][:, ::-1]
        idx = np.empty(len(q), int)
        for i, p in enumerate(q):
            k = (round(p[0], 4), round(p[1], 4)); is_seam = i < len(o) and tag[i] == 'seam'
            if is_seam and k in shared: idx[i] = shared[k]; continue
            idx[i] = len(V); V.append(p); P.append(2 if is_seam else panel)
            if is_seam: shared[k] = idx[i]
        T.append(idx[tri])
    nf = len(T[0]); return np.array(V), np.array(P), np.concatenate(T), nf

def mesh_obj(name, v, f):
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def sdf_body(var):
    """Torso + upper arms as a smooth-union SDF (inches), polygonised with marching cubes."""
    from skimage.measure import marching_cubes
    h = .35; X, Y, Z = np.mgrid[-17:17:h, -6:33:h, -7:7:h]
    hy = [-6, 0, 5, 10, 14, 18, 21.5, 23.6, 25.0, 26.2]; ax = [6.7, 6.9, 6.55, 6.2, 6.7, 7.2, 7.1, 6.5, 4.8, 2.6]; bz = [4.1, 4.2, 3.7, 3.5, 4.0, 4.3, 3.9, 3.2, 2.6, 2.1]
    a, b = np.interp(Y, hy, ax), np.interp(Y, hy, bz); zc = np.interp(Y, [0, 10, 18, 26], [0, -.1, .3, -.5])
    lean = dict(hang0=0, hang1=.35, hang2=-.3).get(var, 0); xc = lean * np.sin((Y - 4) / 8)
    r = np.sqrt(((X - xc) / a) ** 2 + ((Z - zc) / b) ** 2); body = (r - 1) * np.minimum(a, b); body = np.maximum(body, Y - 26.2)
    def cap(p, q, r0, r1):
        p, q = np.array(p, float), np.array(q, float); d = q - p; t = np.clip(((X - p[0]) * d[0] + (Y - p[1]) * d[1] + (Z - p[2]) * d[2]) / (d @ d), 0, 1)
        return np.sqrt((X - p[0] - t * d[0]) ** 2 + (Y - p[1] - t * d[1]) ** 2 + (Z - p[2] - t * d[2]) ** 2) - (r0 + (r1 - r0) * t)
    def smin(a, b, k): q = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - q) + a * q - k * q * (1 - q)
    f = body
    for s in (-1, 1): f = smin(f, cap((s * 6.0, 23.2, 0), (s * 14.6, 14.6, .2), 2.15, 1.75), 1.6)
    f = smin(f, cap((0, 24, -.5), (0, 32, .4), 2.35, 2.2), 1.2)
    v, t, _, _ = marching_cubes(f, 0); v = v * h + np.array([-17, -6, -7]); return v, t

def simulate(var, d, frames, clip=0):
    pulse = var[-1] if '_' in var else ''; var = var.split('_')[0]
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
    V, P, T, nf = pattern(d)
    z = np.where(P == 0, .22, np.where(P == 1, -.22, 0.0))
    if var == 'platen':
        keep = np.arange(nf); used = np.unique(T[keep]); re = -np.ones(len(V), int); re[used] = np.arange(len(used)); V, P, T = V[used], P[used] * 0, re[T[keep]]; nf = len(T)
        rng = np.random.default_rng(3); x, y = V[:, 0], V[:, 1]
        lift = .7 + .10 * np.sin(x * .8 + y * .35) + .08 * np.sin(y * .9 - x * .4 + 1)
        pos = np.c_[x, y - 16.6, lift] * IN
    else: pos = np.c_[V[:, 0], -z, V[:, 1]] * IN
    o = mesh_obj('shirt', pos, T)
    if var == 'platen':
        bpy.ops.mesh.primitive_cube_add(size=1); c = bpy.context.object; c.scale = (16 * IN, 20 * IN, 1.6 * IN); c.location = (0, 0, -.8 * IN)
        bpy.ops.object.transform_apply(location=False, scale=True); b = c.modifiers.new('b', 'BEVEL'); b.width = .5 * IN; b.segments = 5
        bpy.ops.mesh.primitive_cube_add(size=1); t = bpy.context.object; t.scale = (60 * IN, 60 * IN, .4 * IN); t.location = (0, 0, -40 * IN); bpy.ops.object.transform_apply(location=False, scale=True)
        cols = [c, t]
    else:
        v, t = sdf_body(var); c = mesh_obj('body', np.c_[v[:, 0], -v[:, 2], v[:, 1]] * IN, t); cols = [c]
        c.scale = (1, .02, 1); c.keyframe_insert('scale', frame=1); c.scale = (1, 1, 1); c.keyframe_insert('scale', frame=int(frames * .42))
    for c in cols:
        c.modifiers.new('col', 'COLLISION'); c.collision.thickness_outer = .002; c.collision.cloth_friction = 6 if var != 'platen' else 14; c.collision.damping = .8
    m = o.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = 9; s.mass = .22; s.air_damping = 1.5
    s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 6; s.bending_stiffness = {'hang0': .35, 'hang1': .22, 'hang2': .5, 'platen': .3}[var]
    s.tension_damping = s.compression_damping = 8; s.shear_damping = 6; s.bending_damping = .6
    m.collision_settings.distance_min = .0025; m.collision_settings.collision_quality = 4; m.collision_settings.use_self_collision = False
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames + clip + 2; S.frame_start = 1; S.frame_end = frames + clip + 2
    if var == 'platen':  # the pressed area is held by the pad; only the overhang is free
        g = o.vertex_groups.new(name='pin'); inn = np.where((np.abs(pos[:, 0]) < 7.2 * IN) & (np.abs(pos[:, 1]) < 9.2 * IN))[0]; g.add(inn.tolist(), 1.0, 'REPLACE'); s.vertex_group_mass = 'pin'
        me = o.data; q = pos.copy(); q[inn, 2] = .14 * IN + .012 * IN * np.sin(q[inn, 0] / IN * 1.3 + 1) * np.sin(q[inn, 1] / IN * .9); me.vertices.foreach_set('co', q.astype(np.float32).ravel()); me.update()
    t0 = time.time()
    for f in range(1, frames + 1):
        S.frame_set(f)
        if f % 20 == 0: print(var, f, round(time.time() - t0, 1), flush=True)
    def grab():
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); q = np.empty(len(V) * 3, np.float32); m.vertices.foreach_get('co', q); e.to_mesh_clear(); return q.reshape(-1, 3) / IN / 10
    q = grab(); C = []
    if pulse:
        ax = 'xyz'.index(pulse)
        for k in range(clip):   # 24 fps clip; the pseudo-force is what the cloth feels when a moving shirt brakes hard
            g = [0, 0, -9.81]; g[ax] += 26 * max(0, 1 - k / 5) if k < 5 else 0; S.gravity = g; S.frame_set(frames + 1 + k); C.append(grab())
    return V, P, T, nf, q, C

def relax(q, T, it, lam=.5):
    """A touch of Laplacian smoothing removes solver jitter but keeps the folds."""
    n = len(q); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.unique(np.sort(e, 1), axis=0); deg = np.bincount(e.ravel(), minlength=n)[:, None]
    # boundary verts only relax along the boundary
    ec = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, c = np.unique(ec, axis=0, return_counts=True); be = u[c == 1]; bd = np.bincount(be.ravel(), minlength=n)[:, None]; isb = bd[:, 0] > 0
    for _ in range(it):
        s = np.zeros_like(q); np.add.at(s, e[:, 0], q[e[:, 1]]); np.add.at(s, e[:, 1], q[e[:, 0]]); a = s / np.maximum(deg, 1)
        s = np.zeros_like(q); np.add.at(s, be[:, 0], q[be[:, 1]]); np.add.at(s, be[:, 1], q[be[:, 0]]); b = s / np.maximum(bd, 1)
        q = q + lam * (np.where(isb[:, None], b, a) - q)
    return q

if __name__ == '__main__':
    out, var = sys.argv[1], sys.argv[2]; d = float(sys.argv[3]) if len(sys.argv) > 3 else .28; fr = int(sys.argv[4]) if len(sys.argv) > 4 else 110
    os.makedirs(out, exist_ok=True); V, P, T, nf, q, C = simulate(var, d, fr, 48 if '_' in var else 0); r = relax(q, T, 3)
    if C: np.savez(f'{out}/{var}.npz', delta=np.array([relax(c, T, 3) - r for c in C], np.float32)); print('clip', var, np.abs(np.array(C) - q).max((1, 2)).round(3)); sys.exit()
    q = r
    np.savez(f'{out}/{var}.npz', uv=V, panel=P, tris=T, nfront=nf, pos=q); print('saved', var, len(V), len(T), q.min(0), q.max(0))

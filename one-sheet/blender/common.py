"""Shared toolkit: scene setup, motion maths, point caches, materials, garments. 1 scene unit = 10 inches, 60 fps."""
import bpy, math, os, struct, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..')); sys.path.insert(0, ROOT)
import cues
BUILD = os.environ.get('ONESHEET_BUILD', os.path.join(ROOT, 'build'))
TEX, GAR, PC2, FRAMES = (os.path.join(BUILD, d) for d in ('tex', 'garment', 'pc2', 'frames'))
FPS = 60
RED, DEEP, WHITE, BLACK, SILVER = '#E10613', '#A3000B', '#FAFAF8', '#111111', '#D9D9D9'

def lin(h, k=1.0):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) * k; return tuple(float(v) for v in c)

# ---------------------------------------------------------------- motion maths
def clamp01(x): return np.clip(x, 0, 1)
def prog(t, a, b): return clamp01((np.asarray(t, float) - a) / (b - a))
def smooth(x): return x * x * (3 - 2 * x)
def smoother(x): return x ** 3 * (x * (6 * x - 15) + 10)
def out_expo(x): return np.where(x >= 1, 1, (1 - 2.0 ** (-10 * x)) / (1 - 2.0 ** -10))
def in_expo(x): return 1 - out_expo(1 - x)
def out_cubic(x): return 1 - (1 - x) ** 3
def in_cubic(x): return x ** 3
def in_quad(x): return x * x
def in_out(x, p=3): return np.where(x < .5, .5 * (2 * x) ** p, 1 - .5 * (2 - 2 * x) ** p)
def bezier(x, x1, y1, x2, y2):
    """CSS-style cubic-bezier easing."""
    x = np.asarray(x, float); s = x.copy()
    for _ in range(12):
        f = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3 - x; d = 3 * (1 - s) ** 2 * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2); s = np.clip(s - f / np.maximum(d, 1e-4), 0, 1)
    return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3
def spring(t, freq=3.0, damp=.45, v0=0.0):
    """Unit step response of a damped spring; t in seconds since release."""
    t = np.maximum(np.asarray(t, float), 0); w = 2 * math.pi * freq; wd = w * math.sqrt(1 - damp ** 2)
    return 1 - np.exp(-damp * w * t) * (np.cos(wd * t) + (damp * w - v0) / wd * np.sin(wd * t))
def ring(t, freq=4.0, damp=.2):
    """Impulse response, peak about 1."""
    t = np.maximum(np.asarray(t, float), 0); w = 2 * math.pi * freq; return np.exp(-damp * w * t) * np.sin(w * math.sqrt(1 - damp ** 2) * t)
def lerp(a, b, k): return a + (b - a) * k
def noise1(t, seed=0): 
    r = np.random.default_rng(seed); p = r.uniform(0, 6.28, 5); f = np.array([.31, .73, 1.13, 1.9, 2.7]); a = np.array([1, .6, .35, .2, .1]); return (np.sin(np.asarray(t, float)[..., None] * f * 2 * math.pi + p) * a).sum(-1) / 2

def rotm(rx=0, ry=0, rz=0):
    """R = Rz Ry Rx, broadcasting over arrays of angles."""
    rx, ry, rz = np.broadcast_arrays(*(np.asarray(a, float) for a in (rx, ry, rz))); cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    return np.stack([np.stack([cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx], -1), np.stack([sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx], -1), np.stack([-sy, cy * sx, cy * cx], -1)], -2)

# ---------------------------------------------------------------- scene
def args():
    """script.py [--frames a-b] [--step n] [--scale pct] [--spp n] [--out dir] [--part i/n]"""
    import argparse
    p = argparse.ArgumentParser(); p.add_argument('--frames'); p.add_argument('--step', type=int, default=1); p.add_argument('--scale', type=int, default=100); p.add_argument('--spp', type=int); p.add_argument('--out', default=FRAMES); p.add_argument('--threads', type=int, default=0); p.add_argument('--part', default='0/1'); p.add_argument('--res', default='1080x1920'); p.add_argument('--crop', help='x0,x1,y0,y1 fractions, y up')
    return p.parse_args(sys.argv[1:])

def new_scene(a, spp=10, world=.55, shutter=.6):
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.render.fps = FPS; w, h = map(int, a.res.split('x'))
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = w, h, a.scale
    if a.crop: S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = map(float, a.crop.split(','))
    if a.threads: S.render.threads_mode = 'FIXED'; S.render.threads = a.threads
    c = S.cycles; c.samples = a.spp or spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.adaptive_min_samples = max(4, c.samples // 2)
    c.max_bounces = 6; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 14; c.caustics_reflective = c.caustics_refractive = False
    c.use_light_tree = False; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12; c.blur_glossy = .5; c.seed = 7; c.use_animated_seed = False
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = os.environ.get('PREF', 'ACCURATE')
    S.render.use_persistent_data = True; S.render.use_motion_blur = shutter > 0; S.render.motion_blur_shutter = shutter
    S.view_settings.view_transform = 'Standard'; S.render.film_transparent = False
    S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_depth = '16'; S.render.image_settings.exr_codec = 'DWAA'
    studio_world(S, world); return S

def studio_world(S, k):
    """Diffuse rays see an even white dome (noise-free); mirror rays see studio softboxes, which is what draws highlights on film and metal."""
    w = bpy.data.worlds.new('studio'); S.world = w; w.use_nodes = True; g = G(w.node_tree); nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); d = g.node('ShaderNodeTexCoord').outputs['Generated']; x, y, z = g.sep(d)
    lp = g.node('ShaderNodeLightPath'); is_g = g.v(lp.outputs['Is Glossy Ray'])
    def box(u, c, hw, soft): return g.smoothstep(hw + soft, hw - soft * .2, abs(u - c))
    s = box(x, -.62, .16, .05) * box(z, .25, .55, .08) * 5.5 + box(x, .78, .06, .03) * box(z, .2, .7, .08) * 6 + box(z, .86, .09, .05) * box(x, 0, .5, .1) * 6 + box(z, .55, .03, .02) * box(x, .15, .35, .05) * 4
    amb = g.node('ShaderNodeValue'); amb.name = 'ambient'; amb.outputs[0].default_value = k
    st = is_g * (s + .30 + z * .18) * g.math('MINIMUM', g.v(amb.outputs[0]) * 2, 1) + (1 - is_g) * g.v(amb.outputs[0])
    bg = g.node('ShaderNodeBackground'); bg.inputs[0].default_value = (1, .995, .985, 1); g.link(st, bg.inputs[1]); nt.links.new(bg.outputs[0], out.inputs[0])

def key_ambient(frames, vals):
    n = bpy.context.scene.world.node_tree.nodes['ambient'].outputs[0]
    for f, v in zip(frames, vals): n.default_value = v; n.keyframe_insert('default_value', frame=f)

def area(name, loc, target, size, energy, color=(1, 1, 1), size_y=None, spread=None, glossy=True):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.color = color; l.size = size
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    if spread: l.spread = math.radians(spread)
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; aim(o, target); o.visible_glossy = glossy; return o

def look(loc, target, roll=0):
    """Rotation matrix (3x3) for a camera/light at loc looking at target, -Z forward, Y up."""
    loc, target = np.asarray(loc, float), np.asarray(target, float); f = target - loc; f /= np.linalg.norm(f); up = np.array([0, 0, 1.0]) if abs(f[2]) < .999 else np.array([0, 1.0, 0]); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    c, s = math.cos(roll), math.sin(roll); r2, u2 = r * c + u * s, u * c - r * s; return np.stack([r2, u2, -f], 1)
def aim(o, target):
    from mathutils import Matrix
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix(look(o.location, target).tolist()).to_quaternion()

def camera(fov=28):
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c); S = bpy.context.scene; S.collection.objects.link(o); S.camera = o; c.sensor_fit = 'VERTICAL'; c.sensor_height = 24; c.lens = 12 / math.tan(math.radians(fov / 2)); c.clip_start = .01; c.clip_end = 200; o.rotation_mode = 'QUATERNION'; return o

def key_camera(cam, frames, loc, tgt, roll=None, fov=None, focus=None, fstop=None):
    """Bake camera arrays. focus = distance in units; fstop is in real terms because 1 unit = 254 mm is rescaled below."""
    from mathutils import Matrix, Quaternion
    prev = None; C = cam.data
    for i, f in enumerate(frames):
        cam.location = loc[i]; q = Matrix(look(loc[i], tgt[i], 0 if roll is None else roll[i]).tolist()).to_quaternion()
        if prev and prev.dot(q) < 0: q.negate()
        prev = q.copy(); cam.rotation_quaternion = q; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        if fov is not None: C.lens = 12 / math.tan(math.radians(fov[i] / 2)); C.keyframe_insert('lens', frame=f)
        if focus is not None: C.dof.use_dof = True; C.dof.focus_distance = focus[i]; C.dof.keyframe_insert('focus_distance', frame=f)
        if fstop is not None: C.dof.aperture_fstop = fstop[i]; C.dof.keyframe_insert('aperture_fstop', frame=f)

def key_xform(o, frames, loc=None, rot=None, scale=None):
    """rot: (n,3,3) matrices or (n,3) XYZ eulers."""
    from mathutils import Matrix
    prev = None; o.rotation_mode = 'QUATERNION'
    for i, f in enumerate(frames):
        if loc is not None: o.location = loc[i]; o.keyframe_insert('location', frame=f)
        if rot is not None:
            r = rot[i] if np.ndim(rot[i]) == 2 else rotm(*rot[i]); q = Matrix(np.asarray(r).tolist()).to_quaternion()
            if prev and prev.dot(q) < 0: q.negate()
            prev = q.copy(); o.rotation_quaternion = q; o.keyframe_insert('rotation_quaternion', frame=f)
        if scale is not None: s = scale[i]; o.scale = (s, s, s) if np.ndim(s) == 0 else s; o.keyframe_insert('scale', frame=f)

def key_hide(o, spans, lo, hi):
    """Visible only inside [a,b] spans (frames)."""
    vis = lambda f: any(a <= f <= b for a, b in spans); last = None
    for f in range(lo, hi + 1):
        v = not vis(f)
        if v != last: o.hide_render = v; o.keyframe_insert('hide_render', frame=f); last = v

def render_frames(a, lo, hi, tag=''):
    S = bpy.context.scene; os.makedirs(a.out, exist_ok=True)
    if a.frames: 
        fr = []
        for p in a.frames.split(','): q = p.split('-'); fr += list(range(int(q[0]), int(q[-1]) + 1, a.step))
        fr = [f for f in fr if lo <= f <= hi]
    else: fr = list(range(lo, hi + 1, a.step))
    i, n = map(int, a.part.split('/')); fr = fr[i::n]
    for f in fr:
        p = os.path.join(a.out, f'{f:04d}.exr')
        if os.path.exists(p) and os.path.getsize(p) > 1000 and not os.environ.get('FORCE'): continue
        shoot(a, f, f, p, tag)

# Frames dominated by motion blur or a camera whip. Resolution is invisible there but time samples are not, so they trade one for the other.
FAST = [(14, 66), (121, 178), (250, 288), (318, 332), (363, 450), (479, 499), (600, 646), (712, 749), (880, 899)]
def shoot(a, f, scene_frame, p, tag=''):
    """Render one frame; the file only takes its final name once it is complete, so an interrupted run can simply be restarted."""
    S = bpy.context.scene; t = time.time()
    if a.scale == 100 and not a.spp:
        fast = any(x <= f <= y for x, y in FAST); S.render.resolution_percentage = 70 if fast else 100; S.cycles.samples = 7 if fast else 4; S.cycles.adaptive_min_samples = 4
    tmp = p[:-4] + '.part.exr'; S.frame_set(scene_frame); S.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, p); print(f'FRAME {f} {time.time() - t:.1f}s {tag}', flush=True)

# ---------------------------------------------------------------- geometry
def mesh(name, v, f, uv=None, smooth_shade=True, attrs=None, mat=None, uv2=None):
    me = bpy.data.meshes.new(name); f = np.asarray(f); me.vertices.add(len(v)); me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    k = f.shape[1]; me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel().astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, k, dtype=np.int32))
    for nm, u in (('uv', uv), ('uv2', uv2)):
        if u is not None: l = me.uv_layers.new(name=nm); l.data.foreach_set('uv', np.asarray(u, np.float32)[f.ravel()].ravel())
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', [smooth_shade] * len(f))
    for n, d in (attrs or {}).items(): at = me.attributes.new(n, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.asarray(d, np.float32))
    me.validate(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o

def grid(nx, ny):
    """uv in [0,1]^2 (v up) and quads for an (nx x ny)-cell sheet."""
    u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); i = np.arange((nx + 1) * ny).reshape(ny, nx + 1)[:, :-1].ravel()
    return np.c_[u.ravel(), v.ravel()], np.c_[i, i + 1, i + nx + 2, i + nx + 1]

def cache(o, data, start):
    """Attach per-frame vertex positions (frames, verts, 3) as a PC2 point cache; Cycles interpolates it for motion blur."""
    os.makedirs(PC2, exist_ok=True); d = np.asarray(data, '<f4'); p = os.path.join(PC2, f'{o.name}_{os.getpid()}.pc2')
    with open(p, 'wb') as fh: fh.write(b'POINTCACHE2\0' + struct.pack('<iiffi', 1, d.shape[1], float(start), 1.0, d.shape[0])); fh.write(d.tobytes())
    m = o.modifiers.new('cache', 'MESH_CACHE'); m.cache_format = 'PC2'; m.filepath = p; m.frame_start = start; m.interpolation = 'LINEAR'; m.forward_axis = 'POS_Y'; m.up_axis = 'POS_Z'; return m

def box(name, size, loc, mat, bevel=.02, seg=3, rot=None, parent=None):
    x, y, z = (s / 2 for s in size); v = [(i * x, j * y, k * z) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
    o = mesh(name, v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], mat=mat); o.location = loc
    if rot: o.rotation_euler = rot
    if bevel: m = o.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = seg; m.harden_normals = True
    if parent: o.parent = parent
    return o

def cyl(name, r, h, loc, mat, axis='X', n=48, bevel=.01, parent=None):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); prof = [(0, -h / 2), (r - bevel, -h / 2), (r, -h / 2 + bevel), (r, h / 2 - bevel), (r - bevel, h / 2), (0, h / 2)]
    v = np.array([(q * math.cos(t), q * math.sin(t), z) for q, z in prof for t in a]); v = {'X': v[:, [2, 0, 1]], 'Y': v[:, [1, 2, 0]], 'Z': v}[axis]
    i = np.arange(n); j = (i + 1) % n; f = np.concatenate([np.c_[k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i] for k in range(5)]); o = mesh(name, v, f, mat=mat); o.location = loc
    if parent: o.parent = parent
    return o

_fonts = {}
def type3d(s, font, width, mat, depth=.12, name=None, tracking=1.0, bevel=0.0):
    """Extruded lettering, ink-centred on the origin, facing -Y, scaled so its ink width equals `width`. Returns (object, ink height)."""
    if font not in _fonts: _fonts[font] = bpy.data.fonts.load(os.path.join(ROOT, 'fonts', font + '.ttf'))
    c = bpy.data.curves.new(name or s, 'FONT'); c.body = s; c.font = _fonts[font]; c.size = 1; c.space_character = tracking; c.resolution_u = 12
    t = bpy.data.objects.new('tmp', c); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(t.evaluated_get(dg)); co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3); lo, hi = co.min(0), co.max(0); k = width / (hi[0] - lo[0]); bpy.data.meshes.remove(m)
    c.extrude = depth / 2 / k; c.bevel_depth = bevel / k; c.bevel_resolution = 2; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(t.evaluated_get(dg)); co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    mid = (lo + hi) / 2; q = (co - [mid[0], mid[1], 0]) * k; m.vertices.foreach_set('co', np.c_[q[:, 0], -q[:, 2], q[:, 1]].astype(np.float32).ravel()); m.update(); bpy.data.objects.remove(t)
    m.materials.clear(); m.materials.append(mat); o = bpy.data.objects.new(name or s, m); bpy.context.scene.collection.objects.link(o); return o, float((hi[1] - lo[1]) * k)

# ---------------------------------------------------------------- node maths with python operators
class V:
    def __init__(s, g, sock): s.g, s.s = g, sock
    def _m(a, op, *b): return a.g.math(op, a, *b)
    def __add__(a, b): return a._m('ADD', b)
    __radd__ = __add__
    def __sub__(a, b): return a._m('SUBTRACT', b)
    def __rsub__(a, b): return a.g.math('SUBTRACT', b, a)
    def __mul__(a, b): return a._m('MULTIPLY', b)
    __rmul__ = __mul__
    def __truediv__(a, b): return a._m('DIVIDE', b)
    def __rtruediv__(a, b): return a.g.math('DIVIDE', b, a)
    def __neg__(a): return a * -1
    def __abs__(a): return a._m('ABSOLUTE')
    def __lt__(a, b): return a._m('LESS_THAN', b)
    def __gt__(a, b): return a._m('GREATER_THAN', b)
    def __pow__(a, b): return a._m('POWER', b)
    def sin(a): return a._m('SINE')
    def frac(a): return a._m('FRACT')
    def floor(a): return a._m('FLOOR')
    def clamp(a): return a.g.math('MINIMUM', a.g.math('MAXIMUM', a, 0), 1)

class G:
    def __init__(s, nt): s.nt = nt
    def node(s, t, **k):
        n = s.nt.nodes.new(t)
        for a, b in k.items(): setattr(n, a, b)
        return n
    def link(s, a, sock):
        if isinstance(a, V): s.nt.links.new(a.s, sock)
        elif isinstance(a, bpy.types.NodeSocket): s.nt.links.new(a, sock)
        elif isinstance(a, (tuple, list)): sock.default_value = tuple(a) + ((1,) if len(a) == 3 and len(sock.default_value) == 4 else ())
        else: sock.default_value = a
    def v(s, sock): return V(s, sock)
    def math(s, op, *a):
        n = s.node('ShaderNodeMath', operation=op)
        for i, q in enumerate(a): s.link(q, n.inputs[i])
        return V(s, n.outputs[0])
    def smoothstep(s, e0, e1, x): 
        n = s.node('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); s.link(x, n.inputs['Value']); lo, hi = (e0, e1) if e0 < e1 else (e1, e0); n.inputs['From Min'].default_value = lo; n.inputs['From Max'].default_value = hi; r = V(s, n.outputs[0]); return r if e0 < e1 else 1 - r
    def sep(s, vec): n = s.node('ShaderNodeSeparateXYZ'); s.link(vec, n.inputs[0]); return [V(s, o) for o in n.outputs]
    def comb(s, x, y, z=0): 
        n = s.node('ShaderNodeCombineXYZ'); [s.link(q, n.inputs[i]) for i, q in enumerate((x, y, z))]; return n.outputs[0]
    def attr(s, name, obj=False): n = s.node('ShaderNodeAttribute', attribute_name=name, attribute_type='OBJECT' if obj else 'GEOMETRY'); return V(s, n.outputs['Fac'])
    def uv(s, name='uv'): return s.node('ShaderNodeUVMap', uv_map=name).outputs[0]
    def tex(s, path, vec, ext='CLIP', data=False, interp='Linear'):
        img = bpy.data.images.load(path, check_existing=True); n = s.node('ShaderNodeTexImage', image=img, extension=ext, interpolation=interp)
        if data: img.colorspace_settings.name = 'Non-Color'
        else: img.alpha_mode = 'CHANNEL_PACKED' if data else 'STRAIGHT'
        s.link(vec, n.inputs[0]); return n
    def mix(s, a, b, k): n = s.node('ShaderNodeMix', data_type='RGBA'); s.link(k, n.inputs[0]); s.link(a, n.inputs[6]); s.link(b, n.inputs[7]); return n.outputs[2]
    def shade_mix(s, a, b, k): n = s.node('ShaderNodeMixShader'); s.link(k, n.inputs[0]); s.nt.links.new(a, n.inputs[1]); s.nt.links.new(b, n.inputs[2]); return n.outputs[0]
    def bump(s, h, dist, strength=1.0, normal=None):
        n = s.node('ShaderNodeBump'); s.link(h, n.inputs['Height']); s.link(dist, n.inputs['Distance']); s.link(strength, n.inputs['Strength'])
        if normal: s.nt.links.new(normal, n.inputs['Normal'])
        return n.outputs[0]
    def out(s, shader): o = s.node('ShaderNodeOutputMaterial'); s.nt.links.new(shader, o.inputs[0])

def material(name): m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m, G(m.node_tree)

def principled(g, **k):
    n = g.node('ShaderNodeBsdfPrincipled')
    for a, b in k.items(): g.link(b, n.inputs[a.replace('_', ' ')])
    return n.outputs[0]

def simple(name, color, rough=.5, metal=0, spec=.5, emit=0, coat=0, aniso=0):
    m, g = material(name); c = lin(color) if isinstance(color, str) else color
    g.out(principled(g, Base_Color=c, Roughness=rough, Metallic=metal, Specular_IOR_Level=spec, Emission_Color=c, Emission_Strength=emit, Coat_Weight=coat, Coat_Roughness=.08, Anisotropic=aniso)); return m

def flat(name, color, emit=.8, light=.3):
    """Brand-exact colour that still receives soft shadows: part emission, part diffuse."""
    m, g = material(name); c = lin(color); e = g.node('ShaderNodeEmission'); g.link(c, e.inputs[0]); e.inputs[1].default_value = emit; d = g.node('ShaderNodeBsdfDiffuse'); g.link(tuple(v * light for v in c), d.inputs[0]); a = g.node('ShaderNodeAddShader'); g.nt.links.new(e.outputs[0], a.inputs[0]); g.nt.links.new(d.outputs[0], a.inputs[1]); g.out(a.outputs[0]); return m

def knit_texture():
    """Tileable jersey-knit height map: 16 wales x 24 courses."""
    p = os.path.join(TEX, 'knit.png')
    if os.path.exists(p): return p
    from PIL import Image
    n = 1024; y, x = np.mgrid[0:n, 0:n] / n; W, C = 16, 24; rng = np.random.default_rng(5); h = np.zeros((n, n))
    fib = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * np.exp(-((np.fft.fftfreq(n)[None] * 90) ** 2 + (np.fft.fftfreq(n)[:, None] * 26) ** 2))).real; fib /= fib.std()
    for side in (-1, 1):   # each stitch is a V made of two leaning yarn legs
        u = (x * W) % 1 - .5; leg = (u - side * .235); vy = (y * C + side * u * 1.25) % 1 - .5
        yarn = np.sqrt(np.clip(1 - (leg / .27) ** 2, 0, 1)) * np.sqrt(np.clip(1 - (vy / .56) ** 2, 0, 1)); h = np.maximum(h, yarn)
    h = h * .86 + .07 * fib + .06; h = np.clip(h, 0, 1); os.makedirs(TEX, exist_ok=True); Image.fromarray((h * 255).astype(np.uint8)).save(p); return p

def cotton(name, color, design=None, tex=1026, knit=1.0, print_on=True, rough_print=.5, label=True, reveal=None, pitch=.86, depth=1.0, far_tex=None):
    """Heavyweight cotton jersey with an optional DTF print fused on. UVs are pattern inches, so folds carry the print.
    reveal(g, px, py) may return a 0..1 mask that multiplies the print's opacity."""
    m, g = material(name); uv = g.uv('uv'); u, v, _ = g.sep(uv); c = lin(color) if isinstance(color, str) else color
    k = g.tex(knit_texture(), g.comb(u / pitch, v / pitch), 'REPEAT', True); kh = g.v(k.outputs[0]); dark = sum(c) < .25
    base = g.mix(tuple(q * (.55 if not dark else .12) for q in c), tuple(min(1, q * (1.06 if not dark else 3.6)) for q in c), 1 - (1 - kh) * knit)
    nd, hd, cd = g.attr('neckd'), g.attr('hemd'), g.attr('cuffd'); nu = g.attr('necku'); back = g.attr('panel')
    rib = g.smoothstep(.80, .74, nd); ribs = (nu * 26).sin() * .5 + .5; seam = g.smoothstep(.10, .02, abs(nd - .80))
    def stitch(d, at): return g.smoothstep(.055, .015, abs(d - at))
    st = stitch(hd, .82) + stitch(hd, .68) + stitch(cd, .82) + stitch(cd, .68) + stitch(nd, .92) * .8
    h = kh * knit * .020 * depth + rib * (ribs * .018 + .05) - seam * .03 - st * .022
    base = g.mix(base, tuple(q * .55 for q in c), (st * .45 + seam * .6).clamp())
    ink = None
    if design:
        px, py = (u + 4.75) / 9.5, (v - 12.0) / 9.0; t = g.tex(os.path.join(TEX, f'{design}_{tex}.png'), g.comb(px, py)); ink = g.v(t.outputs[1]) * (back < .5)
        rgb = t.outputs[0]
        if far_tex: tf = g.tex(os.path.join(TEX, f'{design}_{far_tex}.png'), g.comb(px, py)); fa = g.attr('far', True); rgb = g.mix(rgb, tf.outputs[0], fa); ink = ink * (1 - fa) + g.v(tf.outputs[1]) * (back < .5) * fa
        if reveal: ink = ink * reveal(g, px, py)
        if print_on is not True: ink = ink * g.attr('print', True)
        base = g.mix(base, rgb, ink); h = h * (1 - ink * .52) + ink * .012
    if label:
        lab = g.smoothstep(1.0, .97, abs(u)) * g.smoothstep(.55, .52, abs(v - 25.15)) * (back > .9) * g.v(g.node('ShaderNodeNewGeometry').outputs['Backfacing']); base = g.mix(base, lin(WHITE), lab)
    n = g.bump(h, .1); r = .86 if ink is None else .86 - ink * (.86 - rough_print); sh = .22 if ink is None else .22 * (1 - ink)
    spec = .10 if ink is None else .10 + ink * .10
    g.out(principled(g, Base_Color=base, Roughness=r, Specular_IOR_Level=spec, Sheen_Weight=sh if not dark else sh * .30, Sheen_Roughness=.45, Normal=n)); return m

def film(name, art=None, tex=1026, haze=.10, art_uv=None, ink=1.0, tint='#E3ECF1', gloss=.10, ghost=0.0, edge='#8FA3AE', art_alpha=None):
    """PET carrier: mostly transparent, faint matte haze, fresnel gloss, bright cut edges. Attribute 'edge' = distance to the cut in inches."""
    m, g = material(name); tr = g.node('ShaderNodeBsdfTransparent'); g.link(lin(tint), tr.inputs[0]); df = g.node('ShaderNodeBsdfDiffuse'); ed = g.attr('edge'); e = g.smoothstep(.16, .04, ed); hc = g.mix(lin('#E4ECF1'), lin(edge), e); g.link(hc, df.inputs[0]); tl = g.node('ShaderNodeBsdfTranslucent'); g.link(hc, tl.inputs[0])
    hz = g.shade_mix(df.outputs[0], tl.outputs[0], .5)
    h = haze + e * .6
    body = g.shade_mix(tr.outputs[0], hz, h if not ghost else h + ghost)
    if art:
        t = g.tex(os.path.join(TEX, f'{art}_{tex}.png'), g.uv('uv')); a = g.v(t.outputs[1]) * ink
        if art_alpha: a = a * art_alpha(g)
        body = g.shade_mix(body, principled(g, Base_Color=t.outputs[0], Roughness=.5, Specular_IOR_Level=.2), a)
    gl = g.node('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = gloss; fr = g.node('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.52
    g.out(g.shade_mix(body, gl.outputs[0], g.math('MINIMUM', g.v(fr.outputs[0]) * .9 + .012, .34))); return m

# ---------------------------------------------------------------- garments
class Tee:
    """Loads a draped shirt and hands out posed copies."""
    lib = {}
    def __init__(s, var='hang0'):
        d = np.load(os.path.join(GAR, var + '.npz')); s.uv, s.panel, s.tris, s.pos = d['uv'], d['panel'], d['tris'], d['pos'].astype(np.float64); s.var = var; s.nf = int(d['nfront'])
        s.pos = s.pos - np.array([0, 0, 1.65]) if var != 'platen' else s.pos    # origin = centre of the print
        from garment import NECK_F, NECK_B, CUFF, bez
        from scipy.spatial import cKDTree
        def nd(curve): c = bez(curve, .05); c = np.r_[c, c * [-1, 1]]; q, i = cKDTree(c).query(s.uv); return q, i
        (f, fi), (b, bi) = nd(NECK_F), nd(NECK_B); bk = s.panel == 1; s.neckd = np.where(bk, b, np.where(s.panel == 2, np.minimum(f, b), f)); s.necku = np.arctan2(s.uv[:, 0], 27.2 - s.uv[:, 1] + 1.0) * 5
        s.hemd = s.uv[:, 1] + .06; a, bb = np.array(CUFF); n = np.array([bb[1] - a[1], a[0] - bb[0]]); n = n / np.hypot(*n); s.cuffd = np.where(np.abs(s.uv[:, 0]) > 9.3, np.abs((np.c_[np.abs(s.uv[:, 0]), s.uv[:, 1]] - a) @ n), 9.0)
        s.clips = {}
        for ax in 'xyz':
            p = os.path.join(GAR, f'hang0_{ax}.npz')
            if os.path.exists(p) and len(np.load(p)['delta'][0]) == len(s.pos): s.clips[ax] = np.load(p)['delta']
    def obj(s, name, mat):
        fk = s.uv.copy(); o = mesh(name, s.pos, s.tris, uv=fk, attrs=dict(neckd=s.neckd, necku=s.necku, hemd=s.hemd, cuffd=s.cuffd, panel=(s.panel == 1) * 1.0), mat=mat); return o
    def react(s, ax, t):
        """Cloth displacement t seconds after a braking impulse along ax (positive)."""
        c = s.clips.get(ax); 
        if c is None or t <= 0: return 0
        x = t * 24; i = int(x); f = x - i; z = np.zeros_like(c[0])
        a = c[i - 1] if 0 < i <= len(c) else z; b = c[i] if i < len(c) else z; return a + (b - a) * f
    def surface(s, u, v, pos=None):
        """Points on the front panel at pattern coords (u,v) in inches."""
        from scipy.interpolate import LinearNDInterpolator
        pos = s.pos if pos is None else pos; fr = np.unique(s.tris[:s.nf])
        if not hasattr(s, '_tri'): from scipy.spatial import Delaunay; s._tri = Delaunay(s.uv[fr]); s._fr = fr
        return LinearNDInterpolator(s._tri, pos[s._fr])(np.c_[u, v])

def fuzz(name, pts, nrm, length, radius, color, seed=0, parent=None):
    """Loose cotton fibres (Cycles hair curves) rooted at pts."""
    rng = np.random.default_rng(seed); n = len(pts); k = 5; t = np.linspace(0, 1, k)[None, :, None]
    a = rng.normal(size=(n, 3)); a -= (a * nrm).sum(1, keepdims=True) * nrm; a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(nrm, a); L = (length * rng.uniform(.35, 1.0, n) ** 1.4)[:, None, None]; w = rng.uniform(1, 5, (n, 1, 1)); ph = rng.uniform(0, 6.28, (n, 1, 1)); tilt = rng.uniform(.5, 1.6, (n, 1, 1))
    p = pts[:, None] + L * (nrm[:, None] * (t * (1 - .45 * t)) * .75 + a[:, None] * t * tilt * .7 + (a[:, None] * np.sin(w * t * 2 + ph) + b[:, None] * np.cos(w * t * 2 + ph) - a[:, None] * np.sin(ph) - b[:, None] * np.cos(ph)) * .16)
    h = bpy.data.hair_curves.new(name); h.add_curves([k] * n); h.position_data.foreach_set('vector', p.astype(np.float32).ravel()); r = np.repeat((radius * (1 - .7 * np.linspace(0, 1, k)))[None], n, 0)
    if 'radius' not in h.attributes: h.attributes.new('radius', 'FLOAT', 'POINT')
    h.attributes['radius'].data.foreach_set('value', r.astype(np.float32).ravel()); m, g = material(name); g.out(principled(g, Base_Color=lin(color), Roughness=.7, Specular_IOR_Level=.3)); h.materials.append(m)
    o = bpy.data.objects.new(name, h); bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def cotton_fuzz(name, tee, pos, box_in, n, length=.022, radius=.00022, color='#3A3A3C', design='mustang', seed=1):
    """Scatter fibres over a pattern-space rectangle (inches), skipping where ink has sealed the cotton."""
    from PIL import Image
    rng = np.random.default_rng(seed); u, v = rng.uniform(box_in[0], box_in[1], n), rng.uniform(box_in[2], box_in[3], n); al = np.asarray(Image.open(os.path.join(TEX, f'{design}_475.png')).convert('RGBA'))[..., 3]; h, w = al.shape
    px, py = (u + 4.75) / 9.5, (v - 12.0) / 9.0; ins = (px > 0) & (px < 1) & (py > 0) & (py < 1); ink = np.zeros(n); ink[ins] = al[np.clip(((1 - py[ins]) * h).astype(int), 0, h - 1), np.clip((px[ins] * w).astype(int), 0, w - 1)] / 255; keep = (ink < .1) | (rng.random(n) < .02); u, v = u[keep], v[keep]
    p, pu, pv = tee.surface(u, v, pos), tee.surface(u + .1, v, pos), tee.surface(u, v + .1, pos); nn = np.cross(pu - p, pv - p); nn /= np.linalg.norm(nn, axis=1, keepdims=True); ok = np.isfinite(nn).all(1); return fuzz(name, p[ok], nn[ok], length, radius, color, seed)

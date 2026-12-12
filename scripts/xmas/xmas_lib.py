"""Shared helpers for the Cowboy DTF Christmas reel (Blender 5.3, EEVEE).

Everything is built from code: materials, text, snow and a per-frame
animation handler. Animation is a pure function of time, so any frame can be
rendered on its own.
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
FPS = 30
W, H = 1080, 1920
FONTS = {
    'anton': 'Anton-Regular.ttf', 'mont': 'Montserrat-ExtraBold.ttf', 'montb': 'Montserrat-Bold.ttf', 'script': 'Pacifico-Regular.ttf',
}


def asset(*p):
    return os.path.join(ROOT, 'assets', *p)


# ---------------------------------------------------------------- maths / easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def sat(x):
    return clamp(x)


def lerp(a, b, t):
    return a + (b - a) * t


def prog(t, a, b):
    return sat((t - a) / (b - a))


def smooth(t):
    t = sat(t)
    return t * t * (3 - 2 * t)


def out_cubic(t):
    t = sat(t)
    return 1 - (1 - t) ** 3


def in_cubic(t):
    t = sat(t)
    return t ** 3


def in_out_cubic(t):
    t = sat(t)
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def in_out_sine(t):
    return -(math.cos(math.pi * sat(t)) - 1) / 2


def out_expo(t):
    t = sat(t)
    return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)


def out_back(t, s=1.70158):
    t = sat(t)
    u = t - 1
    return 1 + (s + 1) * u ** 3 + s * u ** 2


def pulse(t, c, w):
    x = (t - c) / w
    return math.exp(-x * x)


def srgb(h):
    """'#rrggbb' -> linear RGB tuple (what Blender colour sockets expect)."""
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# brand + Christmas palette (sRGB hex)
NAVY, OX, CREAM = '#203869', '#762c2b', '#fff3dc'
RED, GOLD, PINE = '#d42a2f', '#f6b12e', '#1f5a3a'


# ---------------------------------------------------------------- per-frame animation
UPDATERS = []


def on_frame(scene, *_):
    t = (scene.frame_current + scene.frame_subframe - 1) / FPS
    for f in UPDATERS:
        f(t)


def install_handler():
    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(on_frame)


# ---------------------------------------------------------------- scene
def new_scene(scale=1.0, samples=8, bloom=0.55):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    UPDATERS.clear()
    sc = bpy.context.scene
    r = sc.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, int(round(scale * 100))
    r.fps = FPS
    r.use_persistent_data = False      # long runs with it on crashed (software GL); render in short batches instead
    # EEVEE's motion blur re-evaluates other times without running the Python
    # frame handler that drives this animation, so it would smear everything.
    r.use_motion_blur = False
    e = sc.eevee
    e.taa_render_samples = samples
    e.use_shadows = True
    e.shadow_ray_count = 1
    e.shadow_step_count = 6
    e.shadow_resolution_scale = 0.5
    e.use_raytracing = False
    e.use_fast_gi = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 15
    r.use_compositing = True
    compositor(sc, bloom)
    install_handler()
    return sc


def compositor(sc, bloom):
    g = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
    g.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = g.nodes.new('CompositorNodeRLayers')
    gl = g.nodes.new('CompositorNodeGlare')
    gl.inputs['Type'].default_value = 'Bloom'
    gl.inputs['Quality'].default_value = 'High'
    gl.inputs['Threshold'].default_value = 1.0
    gl.inputs['Smoothness'].default_value = 0.3
    gl.inputs['Strength'].default_value = bloom
    gl.inputs['Size'].default_value = 0.65
    out = g.nodes.new('NodeGroupOutput')
    g.links.new(rl.outputs['Image'], gl.inputs['Image'])
    g.links.new(gl.outputs[0], out.inputs['Image'])
    sc.compositing_node_group = g


def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def mesh_obj(name, bm, mat=None, smooth=False, parent=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if mat is not None:
        me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), parent)


def no_shadow(obj):
    obj.visible_shadow = False
    return obj


# ---------------------------------------------------------------- materials
def _mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    return m, nt, nt.nodes.new('ShaderNodeOutputMaterial')


def mat_pbr(name, hexcol, rough=0.5, metal=0.0, coat=0.0, emit=None, estr=0.0, lin=None):
    m, nt, out = _mat(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (*(lin or srgb(hexcol)), 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if coat:
        p.inputs['Coat Weight'].default_value = coat
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        p.inputs['Emission Strength'].default_value = estr
    nt.links.new(p.outputs['BSDF'], out.inputs['Surface'])
    return m


def _alpha_wrap(m, nt, out, shader_out, extra_alpha=None):
    """Mix with transparency by the object's colour alpha (obj.color[3]) and an optional alpha socket."""
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    fac = oi.outputs['Alpha']
    if extra_alpha is not None:
        mul = nt.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        nt.links.new(oi.outputs['Alpha'], mul.inputs[0])
        nt.links.new(extra_alpha, mul.inputs[1])
        fac = mul.outputs[0]
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fac, mx.inputs['Fac'])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(shader_out, mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    m.use_transparency_overlap = False


def mat_emit(name, hexcol=None, strength=1.0, alpha=False, lin=None):
    m, nt, out = _mat(name)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*(lin or srgb(hexcol)), 1)
    em.inputs['Strength'].default_value = strength
    if alpha:
        _alpha_wrap(m, nt, out, em.outputs[0])
    else:
        nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def mat_text(name, top, bottom=None, side='#000000', strength=1.0):
    """Unlit 3D text: vertical gradient on the face, a solid colour on the extruded sides."""
    m, nt, out = _mat(name)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    vt = nt.nodes.new('ShaderNodeVectorTransform')
    vt.vector_type, vt.convert_from, vt.convert_to = 'NORMAL', 'WORLD', 'OBJECT'
    nt.links.new(geo.outputs['Normal'], vt.inputs[0])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(vt.outputs[0], sep.inputs[0])
    face = nt.nodes.new('ShaderNodeMapRange')
    face.inputs['From Min'].default_value, face.inputs['From Max'].default_value = 0.55, 0.9
    nt.links.new(sep.outputs['Z'], face.inputs['Value'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sepg = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sepg.inputs[0])
    grad = nt.nodes.new('ShaderNodeMix')
    grad.data_type = 'RGBA'
    nt.links.new(sepg.outputs['Y'], grad.inputs['Factor'])
    grad.inputs['A'].default_value = (*srgb(bottom or top), 1)
    grad.inputs['B'].default_value = (*srgb(top), 1)
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(face.outputs['Result'], mix.inputs['Factor'])
    mix.inputs['A'].default_value = (*srgb(side), 1)
    nt.links.new(grad.outputs['Result'], mix.inputs['B'])
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = strength
    nt.links.new(mix.outputs['Result'], em.inputs['Color'])
    _alpha_wrap(m, nt, out, em.outputs[0])
    return m


def mat_image(name, path, strength=1.0, tint=None):
    """Unlit image with its own alpha (mascot, logo)."""
    m, nt, out = _mat(name)
    img = bpy.data.images.load(path, check_existing=True)
    img.alpha_mode = 'STRAIGHT'
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Cubic'
    tex.extension = 'CLIP'
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = strength
    if tint:
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        nt.links.new(tex.outputs['Color'], mul.inputs['A'])
        mul.inputs['B'].default_value = (*tint, 1)
        nt.links.new(mul.outputs['Result'], em.inputs['Color'])
    else:
        nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    _alpha_wrap(m, nt, out, em.outputs[0], tex.outputs['Alpha'])
    return m, img


def mat_soft_disc(name, hexcol=None, strength=1.0, power=2.0, lin=None, ring=False):
    """Soft round sprite (bokeh, glows, blob shadows): alpha from a radial falloff."""
    m, nt, out = _mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    grad = nt.nodes.new('ShaderNodeTexGradient')
    grad.gradient_type = 'SPHERICAL'
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    sub = nt.nodes.new('ShaderNodeVectorMath')
    sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = (0.5, 0.5, 0)
    nt.links.new(tc.outputs['UV'], sub.inputs[0])
    sc = nt.nodes.new('ShaderNodeVectorMath')
    sc.operation = 'SCALE'
    sc.inputs['Scale'].default_value = 2.0
    nt.links.new(sub.outputs[0], sc.inputs[0])
    nt.links.new(sc.outputs[0], grad.inputs['Vector'])
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = power
    nt.links.new(grad.outputs['Fac'], pw.inputs[0])
    a = pw.outputs[0]
    if ring:   # bright rim, dim centre (bokeh look)
        rm = nt.nodes.new('ShaderNodeMapRange')
        rm.inputs['From Min'].default_value, rm.inputs['From Max'].default_value = 0.0, 0.25
        rm.inputs['To Min'].default_value, rm.inputs['To Max'].default_value = 1.0, 0.55
        nt.links.new(grad.outputs['Fac'], rm.inputs['Value'])
        mul = nt.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        nt.links.new(pw.outputs[0], mul.inputs[0])
        nt.links.new(rm.outputs['Result'], mul.inputs[1])
        a = mul.outputs[0]
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*(lin or srgb(hexcol)), 1)
    em.inputs['Strength'].default_value = strength
    _alpha_wrap(m, nt, out, em.outputs[0], a)
    return m


# ---------------------------------------------------------------- geometry
def quad(name, w, h, mat, parent=None, origin='CENTER', facing='Z'):
    """A w x h plane with UVs. origin 'CENTER' or 'BOTTOM'. facing 'Z' (+Z normal) or '-Y'."""
    bm = bmesh.new()
    y0 = 0 if origin == 'BOTTOM' else -h / 2
    pts = [(-w / 2, y0), (w / 2, y0), (w / 2, y0 + h), (-w / 2, y0 + h)]
    if facing == 'Z':
        vs = [bm.verts.new((x, y, 0)) for x, y in pts]
    else:
        vs = [bm.verts.new((x, 0, y)) for x, y in pts]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop, (u, v) in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv].uv = (u, v)
    return mesh_obj(name, bm, mat, parent=parent)


def rrect_obj(name, w, h, r, mat, parent=None, seg=10):
    bm = bmesh.new()
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    vs = [bm.verts.new((x, y, 0)) for x, y in pts]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop in f.loops:
        x, y, _ = loop.vert.co
        loop[uv].uv = (x / w + 0.5, y / h + 0.5)
    return mesh_obj(name, bm, mat, parent=parent)


def star_obj(name, r_out, r_in, depth, mat, points=5, parent=None):
    bm = bmesh.new()
    top, bot = [], []
    for i in range(points * 2):
        a = math.pi / 2 + i * math.pi / points
        rr = r_out if i % 2 == 0 else r_in
        top.append(bm.verts.new((rr * math.cos(a), 0, rr * math.sin(a))))
    c_f = bm.verts.new((0, -depth, 0))
    c_b = bm.verts.new((0, depth, 0))
    n = len(top)
    for i in range(n):
        bm.faces.new((top[i], top[(i + 1) % n], c_f))
        bm.faces.new((top[(i + 1) % n], top[i], c_b))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, mat, parent=parent)


def sphere_bm(r, seg=24, rings=12):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    return bm


def box_bm(sx, sy, sz):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    return bm


def gift(name, size, wrap, ribbon, loc, rot=0.0, parent=None):
    """Wrapped present: bevelled box, ribbon cross and a bow."""
    sx, sy, sz = size
    root = link(bpy.data.objects.new(name, None), parent)
    root.location = loc
    root.rotation_euler = (0, 0, rot)
    b = mesh_obj(name + '_box', box_bm(sx, sy, sz), wrap, parent=root)
    b.location.z = sz / 2
    bv = b.modifiers.new('bevel', 'BEVEL')
    bv.width, bv.segments = min(sx, sy, sz) * 0.06, 3
    rw = min(sx, sy) * 0.16
    for rx, ry in ((sx + 0.006, rw), (rw, sy + 0.006)):
        o = mesh_obj(name + '_rib', box_bm(rx, ry, sz + 0.006), ribbon, parent=root)
        o.location.z = sz / 2
    for k in (-1, 1):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=rw * 0.9, radius2=rw * 0.9, depth=rw * 0.55)
        o = mesh_obj(name + '_bow', bm, ribbon, smooth=True, parent=root)
        o.location = (k * rw * 0.75, 0, sz + rw * 0.5)
        o.rotation_euler = (math.radians(90), math.radians(k * 35), 0)
        o.scale = (1.0, 0.55, 1.0)
    return root


# ---------------------------------------------------------------- camera-space overlay
class Overlay:
    """Places flat items in front of the camera by pixel coordinates."""

    def __init__(self, cam, dist=1.0):
        self.cam, self.d = cam, dist
        self.hv = dist * cam.data.sensor_height / cam.data.lens
        self.px = self.hv / H                     # metres per pixel at distance d

    def at(self, obj, px, py, layer=0.0):
        obj.parent = self.cam
        d = self.d + layer
        k = d / self.d
        obj.location = ((px - W / 2) * self.px * k, (H / 2 - py) * self.px * k, -d)
        return obj

    def scale_for(self, layer):
        return (self.d + layer) / self.d


_CAP = {}


def cap_ratio(font):
    """Cap height of a font at size 1 (measured once from an 'H')."""
    if font not in _CAP:
        cu = bpy.data.curves.new('capmeasure', 'FONT')
        cu.body = 'H'
        cu.font = bpy.data.fonts.load(asset('fonts', 'ttf', FONTS[font]), check_existing=True)
        cu.size = 1.0
        o = link(bpy.data.objects.new('capmeasure', cu))
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        bb = [Vector(c) for c in o.evaluated_get(dg).bound_box]
        _CAP[font] = max(v.y for v in bb) - min(v.y for v in bb)
        bpy.data.objects.remove(o)
        bpy.data.curves.remove(cu)
    return _CAP[font]


def text(body, font, cap_px, ov, px, py, mat, align='CENTER', extrude=0.0, bevel=0.0, max_w=None, tracking=0.0, layer=0.0, name=None):
    """Camera-space text with its baseline at pixel y `py`. Sizes are in pixels."""
    cu = bpy.data.curves.new(name or ('T_' + body[:10]), 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(asset('fonts', 'ttf', FONTS[font]), check_existing=True)
    k = ov.scale_for(layer)
    size = cap_px * ov.px * k / cap_ratio(font)
    cu.size = size
    cu.align_x = align
    cu.align_y = 'BOTTOM_BASELINE'
    cu.space_character = 1.0 + tracking
    cu.extrude = extrude * ov.px * k
    cu.bevel_depth = bevel * ov.px * k
    cu.bevel_resolution = 2
    cu.resolution_u = 6
    o = link(bpy.data.objects.new(cu.name, cu))
    o.data.materials.append(mat)
    no_shadow(o)
    ov.at(o, px, py, layer)
    if max_w:
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        bb = [Vector(c) for c in o.evaluated_get(dg).bound_box]
        w_px = (max(v.x for v in bb) - min(v.x for v in bb)) / (ov.px * k)
        if w_px > max_w:
            cu.size *= max_w / w_px
    return o


def text_width_px(o, ov, layer=0.0):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bb = [Vector(c) for c in o.evaluated_get(dg).bound_box]
    return (max(v.x for v in bb) - min(v.x for v in bb)) * o.scale.x / (ov.px * ov.scale_for(layer))


def pop(obj, t, t0, dur=0.45, base=None, rise_px=0.0, ov=None, s=2.0):
    """Pop-in: scale with overshoot, fade, optional rise. Returns progress."""
    base = base or obj['base_loc']
    p = (t - t0) / dur
    e = out_back(p, s) if p > 0 else 0.0
    obj.scale = (max(e, 1e-4),) * 3
    obj.color[3] = sat(p * 3)
    if rise_px and ov:
        obj.location.y = base[1] - (1 - out_cubic(p)) * rise_px * ov.px
    return p


def remember(obj):
    obj['base_loc'] = tuple(obj.location)
    return obj


# ---------------------------------------------------------------- snow
class Snow:
    """Falling flakes instanced on the vertices of three point meshes (three sizes)."""

    def __init__(self, n, lo, hi, mat, seed=1, radius=(0.007, 0.011, 0.017), speed=(0.35, 0.8), parent=None):
        rng = np.random.default_rng(seed)
        self.lo, self.hi = np.array(lo, float), np.array(hi, float)
        self.groups = []
        for gi, r in enumerate(radius):
            m = n // len(radius)
            base = rng.uniform(self.lo, self.hi, size=(m, 3))
            vel = rng.uniform(speed[0], speed[1], size=m) * (0.8 + 0.25 * gi)
            ph = rng.uniform(0, 6.283, size=(m, 2))
            fr = rng.uniform(0.4, 1.1, size=m)
            amp = rng.uniform(0.05, 0.22, size=m)
            me = bpy.data.meshes.new(f'snowpts{gi}')
            me.vertices.add(m)
            pts = link(bpy.data.objects.new(f'snowpts{gi}', me), parent)
            pts.instance_type = 'VERTS'
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
            flake = mesh_obj(f'flake{gi}', bm, mat, smooth=True, parent=pts)
            no_shadow(flake)
            self.groups.append((me, base, vel, ph, fr, amp))
        UPDATERS.append(self.update)

    def update(self, t):
        span = self.hi[2] - self.lo[2]
        for me, base, vel, ph, fr, amp in self.groups:
            p = base.copy()
            p[:, 2] = self.lo[2] + np.mod(base[:, 2] - self.lo[2] - vel * t, span)
            p[:, 0] += amp * np.sin(fr * t + ph[:, 0])
            p[:, 1] += amp * 0.6 * np.cos(fr * 0.8 * t + ph[:, 1])
            me.vertices.foreach_set('co', p.astype(np.float32).ravel())
            me.update()


def bokeh_flakes(ov, n, seed, mat, size_px=(14, 46), layer=(0.05, 0.25), speed=(60, 160)):
    """Big soft out-of-focus flakes drifting down in front of everything (camera space)."""
    rng = random.Random(seed)
    items = []
    for i in range(n):
        lay = rng.uniform(*layer)
        s = rng.uniform(*size_px) * ov.px * ov.scale_for(lay)
        o = no_shadow(quad(f'bokeh{i}', s, s, mat))
        ov.at(o, 0, 0, lay)
        items.append((o, rng.uniform(0, W), rng.uniform(0, H + 200), rng.uniform(*speed), rng.uniform(0, 6.28), rng.uniform(15, 50), lay,
                      rng.uniform(0.35, 0.8)))

    def update(t):
        for o, x0, y0, v, ph, amp, lay, a in items:
            y = (y0 + v * t) % (H + 200) - 100
            x = x0 + amp * math.sin(t * 0.9 + ph)
            k = ov.scale_for(lay)
            o.location.x = (x - W / 2) * ov.px * k
            o.location.y = (H / 2 - y) * ov.px * k
            o.color[3] = a
    UPDATERS.append(update)
    return items


def ground_mesh(name, size, seg, mat, height_fn):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=seg, y_segments=seg, size=size / 2)
    for v in bm.verts:
        v.co.z = height_fn(v.co.x, v.co.y)
    return mesh_obj(name, bm, mat, smooth=True)


def snow_material(name='snow'):
    m, nt, out = _mat(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (*srgb('#e9eef8'), 1)
    p.inputs['Roughness'].default_value = 0.62
    p.inputs['Subsurface Weight'].default_value = 0.0
    # tiny glints
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 140.0
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.06, 0.0
    nt.links.new(vor.outputs['Distance'], mr.inputs['Value'])
    p.inputs['Emission Color'].default_value = (0.85, 0.92, 1.0, 1)
    nt.links.new(mr.outputs['Result'], p.inputs['Emission Strength'])
    nb = nt.nodes.new('ShaderNodeTexNoise')
    nb.inputs['Scale'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], nb.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.15
    nt.links.new(nb.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], p.inputs['Normal'])
    nt.links.new(p.outputs['BSDF'], out.inputs['Surface'])
    return m


def night_world(top='#0b1430', horizon='#2a3a6a', below='#060a18', stars=True, strength=1.0):
    w = bpy.data.worlds.new('night')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = strength
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (*srgb(below), 1)
    cr.elements[1].position, cr.elements[1].color = 1.0, (*srgb(top), 1)
    e = cr.elements.new(0.5)
    e.color = (*srgb(horizon), 1)
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = -0.35, 0.7
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    col = ramp.outputs['Color']
    if stars:
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.inputs['Scale'].default_value = 260.0
        nt.links.new(tc.outputs['Generated'], vor.inputs['Vector'])
        st = nt.nodes.new('ShaderNodeMapRange')
        st.inputs['From Min'].default_value, st.inputs['From Max'].default_value = 0.05, 0.0
        st.inputs['To Max'].default_value = 1.6
        nt.links.new(vor.outputs['Distance'], st.inputs['Value'])
        up = nt.nodes.new('ShaderNodeMapRange')
        up.inputs['From Min'].default_value, up.inputs['From Max'].default_value = 0.05, 0.3
        nt.links.new(sep.outputs['Z'], up.inputs['Value'])
        mul = nt.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        nt.links.new(st.outputs['Result'], mul.inputs[0])
        nt.links.new(up.outputs['Result'], mul.inputs[1])
        add = nt.nodes.new('ShaderNodeMix')
        add.data_type = 'RGBA'
        add.blend_type = 'ADD'
        nt.links.new(mul.outputs[0], add.inputs['Factor'])
        nt.links.new(col, add.inputs['A'])
        add.inputs['B'].default_value = (0.9, 0.93, 1.0, 1)
        col = add.outputs['Result']
    nt.links.new(col, bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    return w


def camera(name, lens=50.0, loc=(0, -8, 1.5), target=(0, 0, 1.5)):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24.0
    cd.clip_start, cd.clip_end = 0.05, 2000.0
    cam = link(bpy.data.objects.new(name, cd))
    cam.location = loc
    tgt = link(bpy.data.objects.new(name + '_target', None))
    tgt.location = target
    c = cam.constraints.new('TRACK_TO')
    c.target = tgt
    c.track_axis, c.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'
    bpy.context.scene.camera = cam
    return cam, tgt


def light(kind, name, energy, color='#ffffff', loc=(0, 0, 5), rot=(0, 0, 0), size=None, angle=None, lin=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = lin or srgb(color)
    if size is not None:
        if kind == 'AREA':
            ld.size = size
        else:
            ld.shadow_soft_size = size
    if angle is not None:
        ld.angle = angle
    o = link(bpy.data.objects.new(name, ld))
    o.location, o.rotation_euler = loc, rot
    return o


def flash_plane(ov, hexcol='#ffffff', layer=-0.02):
    """Full-frame plane for flashes and fades (alpha via obj.color[3])."""
    o = no_shadow(quad('flash', W * ov.px * 1.2, H * ov.px * 1.2, mat_emit('flash_' + hexcol, hexcol, 1.0, alpha=True)))
    ov.at(o, W / 2, H / 2, layer)
    o.color[3] = 0.0
    return o


def gradient_plane(ov, name, top_alpha=0.55, y0=0, y1=900, hexcol='#050812', layer=0.3):
    """Dark gradient behind the headlines so they read on any background."""
    m, nt, out = _mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['UV'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.0, 1.0
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 0.0, top_alpha
    mr.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(sep.outputs['Y'], mr.inputs['Value'])
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*srgb(hexcol), 1)
    _alpha_wrap(m, nt, out, em.outputs[0], mr.outputs['Result'])
    k = ov.scale_for(layer)
    o = no_shadow(quad(name, W * ov.px * k * 1.05, (y1 - y0) * ov.px * k, m))
    ov.at(o, W / 2, (y0 + y1) / 2, layer)
    return o

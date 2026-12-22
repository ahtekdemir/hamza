"""3D product cut-outs rendered with Blender's Python module (pip install bpy).
usage: props3d.py NAME out.png [size] [samples]      NAME: star star2 tumbler mug
"""
import sys, math, os
import bpy
from mathutils import Vector

NAME, OUT = sys.argv[1], os.path.abspath(sys.argv[2])
SIZE = int(sys.argv[3]) if len(sys.argv) > 3 else 900
SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 64
ART = os.environ.get('ART', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'props'))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', '2'))

def srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in v] + [1]

def mat(name, col, rough=0.4, metal=0.0, coat=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.08; b.inputs['Specular IOR Level'].default_value = spec
    return m

def decal(m, img, z0, width, x0=0.0):
    """Mix a transparent PNG over the base colour, projected flat from the front (-Y)."""
    nt = m.node_tree; N, L = nt.nodes, nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); tex = N.new('ShaderNodeTexImage')
    im = bpy.data.images.load(os.path.join(ART, img)); tex.image = im; tex.extension = 'CLIP'; tex.interpolation = 'Cubic'
    h = width * im.size[1] / im.size[0]
    sep = N.new('ShaderNodeSeparateXYZ'); comb = N.new('ShaderNodeCombineXYZ')
    L.new(tc.outputs['Object'], sep.inputs[0])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 1 / width; mx.inputs[2].default_value = 0.5 - x0 / width
    mz = N.new('ShaderNodeMath'); mz.operation = 'MULTIPLY_ADD'; mz.inputs[1].default_value = 1 / h; mz.inputs[2].default_value = 0.5 - z0 / h
    L.new(sep.outputs['X'], mx.inputs[0]); L.new(sep.outputs['Z'], mz.inputs[0])
    L.new(mx.outputs[0], comb.inputs[0]); L.new(mz.outputs[0], comb.inputs[1]); L.new(comb.outputs[0], tex.inputs[0])
    front = N.new('ShaderNodeMath'); front.operation = 'LESS_THAN'; front.inputs[1].default_value = 0.0; L.new(sep.outputs['Y'], front.inputs[0])
    fac = N.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'; L.new(tex.outputs['Alpha'], fac.inputs[0]); L.new(front.outputs[0], fac.inputs[1])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = b.inputs['Base Color'].default_value; L.new(tex.outputs['Color'], mix.inputs[7]); L.new(fac.outputs[0], mix.inputs[0])
    L.new(mix.outputs[2], b.inputs['Base Color'])

def smooth(o, bevel=0.0, seg=5):
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'
    for p in o.data.polygons: p.use_smooth = True
    return o

def lathe(profile, m, seg=160):
    """Surface of revolution from (radius, z) points."""
    v, f = [], []; n = len(profile)
    for s in range(seg):
        a = 2 * math.pi * s / seg
        v += [(r * math.cos(a), r * math.sin(a), z) for r, z in profile]
    for s in range(seg):
        t = (s + 1) % seg
        f += [(s * n + i, t * n + i, t * n + i + 1, s * n + i + 1) for i in range(n - 1)]
    me = bpy.data.meshes.new('l'); me.from_pydata(v, [], f); me.validate(); o = bpy.data.objects.new('l', me); sc.collection.objects.link(o)
    o.data.materials.append(m); return smooth(o)

def round_profile(pts, r=0.05, k=6):
    """Round the corners of a (radius, z) polyline."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        A, B, C = Vector(a), Vector(b), Vector(c); d1, d2 = (A - B), (C - B); q = min(r, d1.length * 0.45, d2.length * 0.45)
        p, s = B + d1.normalized() * q, B + d2.normalized() * q
        for i in range(k + 1):
            u = i / k; out.append(tuple(p * (1 - u) ** 2 + B * 2 * u * (1 - u) + s * u * u))
    return out + [pts[-1]]

def tube(points, r, m, res=20):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 10; cu.resolution_u = res; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points): bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('t', cu); sc.collection.objects.link(o); cu.materials.append(m); return o

def area(loc, size, power, col=(1, 1, 1), target=(0, 0, 0)):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = power; l.size = size; l.color = col; o = bpy.data.objects.new('a', l); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); return o

def world(top='#FFFFFF', bottom='#C9B8A6', strength=0.75, stripes=False):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; bg = N['Background']
    tc = N.new('ShaderNodeTexCoord'); g = N.new('ShaderNodeSeparateXYZ'); r = N.new('ShaderNodeValToRGB'); L.new(tc.outputs['Generated'], g.inputs[0])
    m = N.new('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = 0.5; m.inputs[2].default_value = 0.5
    L.new(g.outputs['Z'], m.inputs[0]); L.new(m.outputs[0], r.inputs[0]); L.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    e = r.color_ramp.elements; e[0].color = srgb(bottom); e[1].color = srgb(top)
    if stripes:
        for pos, c in ((0.30, '#5A3410'), (0.46, '#FFF6DC'), (0.55, '#7A4A16'), (0.72, '#FFFFFF')): x = e.new(pos); x.color = srgb(c)

def camera(dist, height, fov=24, tz=0.0, x=0.0):
    c = bpy.data.cameras.new('c'); c.lens_unit = 'FOV'; c.angle = math.radians(fov); o = bpy.data.objects.new('c', c); o.location = (x, -dist, height)
    o.rotation_euler = (Vector((0, 0, tz)) - o.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o

if NAME.startswith('star'):
    gold = mat('gold', '#FFB52A', 0.2, 1.0); v = []; n = 5
    pts = []
    for i in range(n * 2):
        a = math.radians(90 + i * 36); r = 1.0 if i % 2 == 0 else 0.47; pts.append((r * math.cos(a), r * math.sin(a)))
    # faceted star body: raised centre, thin rim
    verts = [(x, -0.05, z) for x, z in pts] + [(x, 0.13, z) for x, z in pts] + [(0, -0.30, 0), (0, 0.16, 0)]
    N = len(pts); faces = []
    for i in range(N):
        j = (i + 1) % N; faces += [(i, j, 2 * N), (j, i, i + N), (j, i + N, j + N), (j + N, i + N, 2 * N + 1)]
    me = bpy.data.meshes.new('s'); me.from_pydata(verts, [], faces); me.validate(); o = bpy.data.objects.new('s', me); sc.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    md = o.modifiers.new('b', 'BEVEL'); md.width = 0.028; md.segments = 4; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(12)
    o.data.materials.append(gold); parent = bpy.data.objects.new('p', None); sc.collection.objects.link(parent); o.parent = parent
    for i in range(0, N, 2):
        x, z = pts[i]; bpy.ops.mesh.primitive_uv_sphere_add(radius=0.135, location=(x * 1.04, 0.03, z * 1.04), segments=48, ring_count=24)
        b = bpy.context.object; b.data.materials.append(gold); smooth(b); b.parent = parent
    parent.rotation_euler = (math.radians(-14), math.radians(9), math.radians(26 if NAME == 'star' else -32))
    world(stripes=True, strength=0.95); area((-3, -4, 4), 3, 420, (1, .96, .88)); area((4, -3, 1), 2, 180, (1, .8, .55)); area((0, -4, -3), 3, 90, (1, .55, .35))
    camera(9, 0.3, 17)

elif NAME == 'tumbler':
    body = mat('body', '#17337A', 0.38, 0.0, 0.3); steel = mat('steel', '#D8DCE2', 0.22, 1.0); lid = mat('lid', '#F6F3EC', 0.35, 0, 0.3); straw = mat('straw', '#F0392F', 0.3, 0, 0.5)
    decal(body, 'sunset.png', 0.36, 1.34)
    lathe(round_profile([(0, -1.62), (0.60, -1.62), (0.62, -1.50), (0.66, -0.72), (0.86, -0.42), (0.92, 1.16), (0.90, 1.20)], 0.12, 8), body)
    lathe(round_profile([(0.88, 1.17), (0.935, 1.18), (0.94, 1.29), (0.88, 1.30)], 0.03), steel)
    lathe(round_profile([(0.0, 1.46), (0.80, 1.46), (0.92, 1.42), (0.93, 1.28), (0.86, 1.27)], 0.06, 8), lid)
    tube([(0.22, 0.1, 1.3), (0.24, 0.1, 1.9), (0.27, 0.08, 2.45)], 0.075, straw)
    h = tube([(0.86, 0, 0.98), (1.28, 0, 0.93), (1.40, 0, 0.35), (1.28, 0, -0.26), (0.84, 0, -0.34)], 0.115, body)
    world('#FFFFFF', '#7E6E66', 0.36); area((-5, -3.4, 4), 2.6, 420, (1, .98, .95)); area((5, -1.2, 2.0), 1.6, 210, (1, .86, .74)); area((0, 4, 3), 3, 300)
    camera(13, 1.6, 21, 0.32, 0.2)

elif NAME == 'mug':
    cer = mat('cer', '#FBFAF7', 0.16, 0, 0.8); decal(cer, 'flower.png', -0.02, 1.2); inside = mat('in', '#E8322C', 0.2, 0, 0.6)
    lathe(round_profile([(0, -0.95), (0.86, -0.95), (0.90, -0.88), (0.90, 0.95), (0.86, 0.985), (0.825, 0.95)], 0.05, 8), cer)
    lathe(round_profile([(0.827, 0.955), (0.82, -0.82), (0.0, -0.85)], 0.08, 6), inside)
    tube([(0.86, 0, 0.62), (1.30, 0, 0.60), (1.47, 0, 0.02), (1.28, 0, -0.55), (0.86, 0, -0.58)], 0.135, cer)
    world('#FFFFFF', '#8C7F78', 0.42); area((-5, -3.2, 4), 2.4, 250, (1, .98, .95)); area((5, -1.0, 2.0), 1.6, 70, (1, .86, .74)); area((0, 4, 3), 3, 200)
    camera(11, 2.6, 19, 0.02, 0.25)

elif NAME == 'platen':
    # upper half of a heat press, seen from slightly below
    red = mat('red', '#E8322C', 0.3, 0, 0.6); dark = mat('dark', '#1B1D26', 0.5); steel = mat('steel', '#C9CED6', 0.28, 1.0); navy = mat('navy', '#16295C', 0.35, 0, 0.4)
    def box(x, y, z, sx, sy, sz, m, bev):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z)); b = bpy.context.object; b.scale = (sx, sy, sz); bpy.ops.object.transform_apply(scale=True)
        b.data.materials.append(m); return smooth(b, bev, 8)
    box(0, 0, 0.62, 3.9, 2.6, 0.72, red, 0.20); box(0, 0, 0.20, 3.7, 2.4, 0.16, dark, 0.03); box(0, 0, 0.03, 3.95, 2.65, 0.20, steel, 0.05)
    box(0, 0, 1.10, 1.5, 1.2, 0.36, dark, 0.10); box(0, 0, 1.9, 0.46, 0.46, 1.7, steel, 0.08); box(0, 0, 2.55, 1.0, 0.8, 0.3, navy, 0.10)
    world('#FFFFFF', '#6E625C', 0.45); area((-5, -5, 4), 3, 520, (1, .98, .95)); area((5, -3, 1.5), 2, 200, (1, .86, .74)); area((0, -4, -4), 4, 120, (1, .75, .55))
    camera(13, 0.1, 21, 1.15)

sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('saved', OUT)

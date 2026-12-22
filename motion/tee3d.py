"""A cloth-simulated T-shirt (Blender/Cycles).

    python tee3d.py sim   tee.blend [spacing_m]
    python tee3d.py shade tee.blend out.png  WIDTH HEIGHT SAMPLES [cx cz span]
    python tee3d.py uv    tee.blend out.exr  WIDTH HEIGHT         [cx cz span]

`shade` renders the shirt in 80% grey on transparent: divide by 0.8 and it is a light map
that can be multiplied by any fabric colour. `uv` renders where each pixel sits on the flat
pattern (in metres), so any artwork can be laid on the shirt and follow its folds.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


# ---------------------------------------------------------------- pattern
def bez(p0, p1, p2, p3, n):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3)


NECK = (0.086, 0.354)
SHOULDER = (0.232, 0.302)
SLEEVE_TOP = (0.392, 0.148)
SLEEVE_BOT = (0.306, 0.056)
ARMPIT = (0.268, 0.112)
HEM = (0.268, -0.372)


def half(front):
    """Right half of the outline, neck centre to hem centre, as named runs."""
    drop = 0.272 if front else 0.338
    neck = bez((0, drop), (0.050, drop), (NECK[0] - 0.010, drop + (0.042 if front else 0.006)), NECK, 14)
    shoulder = bez(NECK, (0.14, 0.338), (0.19, 0.324), SHOULDER, 14)
    cap = bez(SHOULDER, (0.275, 0.282), (0.345, 0.205), SLEEVE_TOP, 18)
    cuff = bez(SLEEVE_TOP, (0.365, 0.116), (0.335, 0.083), SLEEVE_BOT, 12)
    under = bez(SLEEVE_BOT, (0.292, 0.074), (0.276, 0.092), ARMPIT, 8)
    side = bez(ARMPIT, (0.262, -0.03), (0.264, -0.22), HEM, 40)
    hem = bez(HEM, (0.18, -0.376), (0.09, -0.378), (0, -0.378), 26)
    return dict(neck=neck, shoulder=shoulder, cap=cap, cuff=cuff, under=under, side=side, hem=hem)


def resample(p, h):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(2, int(round(d[-1] / h)) + 1)
    s = np.linspace(0, d[-1], n)
    return np.c_[np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])]


SEWN = ('shoulder', 'cap', 'under', 'side')


def panel(front, h):
    """Boundary points, tags and a triangulated interior."""
    runs = {k: resample(v, h) for k, v in half(front).items()}
    order = ['neck', 'shoulder', 'cap', 'cuff', 'under', 'side', 'hem']
    pts, tags = [], []
    for k in order:                                    # right side, top to bottom
        for i, p in enumerate(runs[k][:-1]):
            pts.append(tuple(p)); tags.append(('R', k, i))
    pts.append((0.0, runs['hem'][-1][1])); tags.append(('C', 'hem', 0))
    for k in reversed(order):                          # left side, bottom to top
        r = runs[k]
        for i in range(len(r) - 2, -1, -1):
            if k == 'neck' and i == 0:
                continue
            pts.append((-r[i][0], r[i][1])); tags.append(('L', k, i))
    pts = np.array(pts)
    # hexagonal interior points kept one spacing inside the edge
    x0, z0 = pts.min(0); x1, z1 = pts.max(0)
    rows = np.arange(z0, z1, h * 0.866)
    inner = np.array([(x, z) for j, z in enumerate(rows) for x in np.arange(x0 + (j % 2) * h / 2, x1, h)])
    import cv2
    S = 4000
    poly = ((pts - [x0, z0]) * S).astype(np.int32)
    m = np.zeros((int((z1 - z0) * S) + 8, int((x1 - x0) * S) + 8), np.uint8)
    cv2.fillPoly(m, [poly], 255)
    dist = cv2.distanceTransform(m, cv2.DIST_L2, 5) / S
    ij = ((inner - [x0, z0]) * S).astype(int)
    inner = inner[dist[ij[:, 1].clip(0, m.shape[0] - 1), ij[:, 0].clip(0, m.shape[1] - 1)] > h * 0.62]
    allp = [Vector(p) for p in np.vstack([pts, inner])]
    n = len(pts)
    out = delaunay_2d_cdt(allp, [(i, (i + 1) % n) for i in range(n)], [list(range(n))], 1, 1e-6)
    v = np.array([tuple(p) for p in out[0]])
    return v, [tuple(f) for f in out[2]], n, tags, out[3]


def build(h):
    fv, ff, fn, ft, fmap = panel(True, h)
    bv, bf, bn, bt, bmap = panel(False, h)
    gap = 0.028
    verts = [(x, -gap, z) for x, z in fv] + [(x, gap, z) for x, z in bv]
    off = len(fv)
    # triangles come out counter-clockwise in (x,z): that normal faces -Y, the camera side
    faces = [tuple(f) for f in ff] + [tuple(off + i for i in reversed(f)) for f in bf]
    fi = {tuple(ft[o]): i for i, src in enumerate(fmap) for o in src if o < fn}
    bi = {tuple(bt[o]): i for i, src in enumerate(bmap) for o in src if o < bn}
    sew = [(fi[k], off + bi[k]) for k in fi if k in bi and (k[1] in SEWN or (k[1] == 'cuff' and k[2] == 0)
                                                        or (k[1] == 'hem' and k[2] == 0 and k[0] != 'C'))]
    me = bpy.data.meshes.new('tee')
    me.from_pydata(verts, sew, faces)
    me.validate(); me.update()
    ob = bpy.data.objects.new('tee', me)
    bpy.context.collection.objects.link(ob)
    # flat-pattern coordinates travel with the mesh as a UV map (metres + 0.5)
    uv = me.uv_layers.new(name='flat')
    co = np.array(verts)
    for loop in me.loops:
        x, _, z = co[loop.vertex_index]
        uv.data[loop.index].uv = (x + 0.5, z + 0.5)
    pin = ob.vertex_groups.new(name='pin')
    idx = [i for k, i in fi.items() if k[1] == 'neck' or (k[1] == 'shoulder' and k[2] < 4)]
    idx += [off + i for k, i in bi.items() if k[1] == 'neck' or (k[1] == 'shoulder' and k[2] < 4)]
    pin.add(idx, 1.0, 'REPLACE')
    fg = ob.vertex_groups.new(name='front'); fg.add(list(range(off)), 1.0, 'REPLACE')
    return ob


def sim(path, h):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ob = build(h)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 70
    sc.gravity = (0, float(os.environ.get('GY', 0)), float(os.environ.get('GZ', -0.5)))
    bpy.context.view_layer.objects.active = ob
    md = ob.modifiers.new('cloth', 'CLOTH')
    s = md.settings
    s.quality = 8
    s.mass = 0.18
    s.air_damping = 2.0
    s.tension_stiffness = s.compression_stiffness = 14
    s.shear_stiffness = 8
    s.bending_model = 'ANGULAR'
    s.bending_stiffness = float(os.environ.get('BEND', 0.35))
    s.tension_damping = s.compression_damping = 8
    s.use_sewing_springs = True
    s.sewing_force_max = 12
    s.use_pressure = True
    s.uniform_pressure_force = float(os.environ.get('PRESS', 2.2))
    if not os.environ.get('NOPIN'):
        s.vertex_group_mass = 'pin'
    s.shrink_min = float(os.environ.get('SHRINK', -0.03))
    if os.environ.get('PLANE'):                        # lay it on a table behind it
        bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0.034, 0), rotation=(math.pi / 2, 0, 0))
        pl = bpy.context.object; pl.name = 'table'
        cm = pl.modifiers.new('c', 'COLLISION'); pl.collision.thickness_outer = 0.004; pl.collision.cloth_friction = 12
        bpy.context.view_layer.objects.active = ob
    md.collision_settings.use_collision = bool(os.environ.get('PLANE'))
    md.collision_settings.distance_min = 0.004
    md.collision_settings.use_self_collision = False
    for f in range(1, sc.frame_end + 1):
        sc.frame_set(f)
    if 'table' in bpy.data.objects:
        bpy.data.objects['table'].hide_render = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear()
    ob.data = me
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    print('verts', len(co), 'bbox', co.min(0).round(3), co.max(0).round(3))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))


# ---------------------------------------------------------------- look
def dress(ob):
    """Weld the seams, thicken, add ribbed collar and hem stitches."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    loose = [e for e in bm.edges if not e.link_faces]
    uvl = bm.loops.layers.uv['flat']
    # collapse each sewing edge to its middle so front and back meet in a clean seam
    parent = {}
    for e in loose:
        a, b = e.verts
        m = (a.co + b.co) / 2
        a.co = m; b.co = m
    bmesh.ops.delete(bm, geom=loose, context='EDGES')
    bm.normal_update()
    bm.to_mesh(ob.data); bm.free()
    calm(ob.data, int(os.environ.get('SMOOTH', 14)), float(os.environ.get('DEPTH', 1.0)))
    sub = ob.modifiers.new('sub', 'SUBSURF'); sub.levels = sub.render_levels = int(os.environ.get('SUB', 2))
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))


def calm(me, n, gain):
    """Iron out small crumples: diffuse depth only, so the outline never moves."""
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    ed = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
    deg = np.bincount(ed.ravel(), minlength=len(co)).astype(float); deg[deg == 0] = 1
    y = co[:, 1].copy()
    for _ in range(n):
        s = np.bincount(ed[:, 0], y[ed[:, 1]], len(co)) + np.bincount(ed[:, 1], y[ed[:, 0]], len(co))
        y = 0.4 * y + 0.6 * s / deg
    m = np.median(y); co[:, 1] = m + (y - m) * gain
    me.vertices.foreach_set('co', co.ravel()); me.update()


def material(ob, mode):
    m = bpy.data.materials.new('cloth'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'flat'
    if mode == 'uv':
        e = nt.nodes.new('ShaderNodeEmission')
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); comb = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(uvn.outputs[0], sep.inputs[0])
        nt.links.new(sep.outputs[0], comb.inputs[0]); nt.links.new(sep.outputs[1], comb.inputs[1])
        nt.links.new(geo.outputs['Backfacing'], comb.inputs[2])
        nt.links.new(comb.outputs[0], e.inputs[0])
        nt.links.new(e.outputs[0], o.inputs[0])
    else:
        p = nt.nodes.new('ShaderNodeBsdfPrincipled')
        p.inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1)
        p.inputs['Roughness'].default_value = 0.92
        p.inputs['Specular IOR Level'].default_value = 0.12
        p.inputs['Sheen Weight'].default_value = 0.12
        # jersey knit: fine vertical wales plus soft noise
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 1)
        nt.links.new(uvn.outputs[0], mp.inputs[0])
        w1 = nt.nodes.new('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'X'
        w1.inputs['Scale'].default_value = float(os.environ.get('WALE', 190)); w1.inputs['Distortion'].default_value = 1.4
        w1.inputs['Detail'].default_value = 1; w1.inputs['Detail Scale'].default_value = 3
        w2 = nt.nodes.new('ShaderNodeTexWave'); w2.wave_type = 'BANDS'; w2.bands_direction = 'Y'
        w2.inputs['Scale'].default_value = float(os.environ.get('WALE', 190)) * 1.25; w2.inputs['Distortion'].default_value = 1.2
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; nz.inputs['Detail'].default_value = 6
        for n in (w1, w2, nz):
            nt.links.new(mp.outputs[0], n.inputs[0])
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        nt.links.new(w1.outputs['Fac'], mul.inputs[0]); nt.links.new(w2.outputs['Fac'], mul.inputs[1])
        add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
        nt.links.new(mul.outputs[0], add.inputs[0]); nt.links.new(nz.outputs['Fac'], add.inputs[1])
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = float(os.environ.get('BUMP', 0.10))
        b.inputs['Distance'].default_value = 0.0012
        nt.links.new(add.outputs[0], b.inputs['Height'])
        nt.links.new(b.outputs[0], p.inputs['Normal'])
        nt.links.new(p.outputs[0], o.inputs[0])
    ob.data.materials.clear(); ob.data.materials.append(m)


def area(name, loc, target, size, power, col=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = power; d.size = size; d.color = col
    o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def stage(w, h, samples, view, mode):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = mode == 'shade'
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    if os.environ.get('THREADS'):
        sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ['THREADS'])
    cx, cz, span = view
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = span * max(1.0, h / w) if h > w else span
    co = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co)
    co.location = (cx, -3, cz); co.rotation_euler = (math.pi / 2, 0, 0); sc.camera = co
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
    wd.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
    wd.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('WORLD', 0.34)) if mode == 'shade' else 0
    if mode == 'shade':
        area('key', (-1.15, -0.62, 1.15), (0, 0, 0.0), 0.5, float(os.environ.get('KEY', 26)))
        area('fill', (1.3, -1.6, 0.1), (0, 0, 0), 1.6, float(os.environ.get('FILL', 5)))
        area('rim', (0.7, 0.9, 1.1), (0, 0, 0.1), 0.7, 12)
        sc.view_settings.view_transform = 'Standard'
        sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
        sc.render.image_settings.color_depth = '16'
    else:
        sc.view_settings.view_transform = 'Raw'
        sc.cycles.pixel_filter_type = 'BOX'
        sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGBA'
        sc.render.image_settings.color_depth = '32'


def exr_to_npy(path):
    im = bpy.data.images.load(os.path.abspath(path)); im.colorspace_settings.name = 'Non-Color'
    w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
    np.save(os.path.splitext(path)[0] + '.npy', px.reshape(h, w, 4)[::-1])


def render(mode, path, out, w, h, samples, view):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    ob = bpy.data.objects['tee']
    dress(ob)
    material(ob, mode)
    stage(w, h, samples, view, mode)
    bpy.context.scene.render.filepath = os.path.abspath(out)
    bpy.ops.render.render(write_still=True)
    if mode == 'uv':
        exr_to_npy(out)
    print('saved', out)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'sim':
        sim(a[1], float(a[2]) if len(a) > 2 else 0.012)
    elif a[0] == 'npy':
        exr_to_npy(a[1])
    else:
        w, h = int(a[3]), int(a[4])
        k = 6 if a[0] == 'shade' else 5
        view = tuple(map(float, a[k:k + 3])) if len(a) > k else (0, -0.01, 0.86)
        render(a[0], a[1], a[2], w, h, int(a[5]) if a[0] == 'shade' else 4, view)

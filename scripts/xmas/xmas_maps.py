"""Shots 2 and 3: the 3D map of Texas / Dallas–Fort Worth with the pickup pin,
and the US map with air shipments leaving Arlington. Boundaries come from
assets/xmas/map.json (Census data, see scripts/xmas/make_map_data.mjs)."""
import json
import math
import random

import bmesh
import bpy
from mathutils import Vector

from xmas_lib import (CREAM, GOLD, NAVY, UPDATERS, Overlay, _mat, asset, box_bm, camera, gift, gradient_plane, in_cubic,
                      in_out_cubic, in_out_sine, lerp, light, link, mat_emit, mat_pbr, mat_soft_disc, mat_text, mesh_obj,
                      night_world, no_shadow, out_back, out_cubic, pop, prog, pulse, quad, remember, rrect_obj, sat, smooth,
                      sphere_bm, srgb, text)


def map_material(name, top, side, noise_amt=0.06):
    """Lit material: `top` colour on upward faces, `side` on the extruded edges."""
    m, nt, out = _mat(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Roughness'].default_value = 0.55
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.55, 0.85
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    vary = nt.nodes.new('ShaderNodeMix')
    vary.data_type = 'RGBA'
    vary.blend_type = 'MULTIPLY'
    nt.links.new(nz.outputs['Fac'], vary.inputs['Factor'])
    vary.inputs['Factor'].default_value = noise_amt
    tcol = srgb(top)
    vary.inputs['A'].default_value = (*tcol, 1)
    vary.inputs['B'].default_value = (0.8, 0.85, 0.95, 1)
    fac = nt.nodes.new('ShaderNodeMath')
    fac.operation = 'MULTIPLY'
    fac.inputs[1].default_value = noise_amt * 2
    nt.links.new(nz.outputs['Fac'], fac.inputs[0])
    nt.links.new(fac.outputs[0], vary.inputs['Factor'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(mr.outputs['Result'], mix.inputs['Factor'])
    mix.inputs['A'].default_value = (*srgb(side), 1)
    nt.links.new(vary.outputs['Result'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], p.inputs['Base Color'])
    nt.links.new(p.outputs['BSDF'], out.inputs['Surface'])
    return m


def rings_curve(name, rings, k, extrude, mat, bevel=0.0, shrink=1.0):
    """Filled, extruded 2D curve from polygon rings (holes handled by the fill)."""
    pts = [p for r in rings for p in r]
    cx = sum(p[0] for p in pts) / len(pts) * k
    cy = sum(p[1] for p in pts) / len(pts) * k
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    cu.resolution_u = 1
    for r in rings:
        sp = cu.splines.new('POLY')
        sp.points.add(len(r) - 1)
        for i, (x, y) in enumerate(r):
            sp.points[i].co = ((x * k - cx) * shrink, (y * k - cy) * shrink, 0, 1)
        sp.use_cyclic_u = True
    o = link(bpy.data.objects.new(name, cu))
    o.data.materials.append(mat)
    o.location = (cx, cy, 0)
    return o


def map_pin(name, h=0.42, color='#d42a2f'):
    root = link(bpy.data.objects.new(name, None))
    red = mat_pbr(name + '_red', color, rough=0.25, coat=0.8)
    r = h * 0.3
    head = mesh_obj(name + '_head', sphere_bm(r, 32, 16), red, smooth=True, parent=root)
    head.location.z = h - r
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.0, radius2=r * 0.62, depth=h - r)
    cone = mesh_obj(name + '_tip', bm, red, smooth=True, parent=root)
    cone.location.z = (h - r) / 2
    dot = mesh_obj(name + '_dot', sphere_bm(r * 0.42, 24, 12), mat_pbr(name + '_w', '#fff6e8', rough=0.3), smooth=True, parent=root)
    dot.location = (0, -r * 0.78, h - r)
    dot.scale = (1, 0.45, 1)
    return root


def ring_mesh(name, r_in, r_out, mat, seg=64):
    bm = bmesh.new()
    a = [bm.verts.new((r_in * math.cos(2 * math.pi * i / seg), r_in * math.sin(2 * math.pi * i / seg), 0)) for i in range(seg)]
    b = [bm.verts.new((r_out * math.cos(2 * math.pi * i / seg), r_out * math.sin(2 * math.pi * i / seg), 0)) for i in range(seg)]
    for i in range(seg):
        bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    return no_shadow(mesh_obj(name, bm, mat))


def headline(ov, lines, y0=300):
    """Big 3D headline lines: (text, font, cap_px, colours, baseline_y)."""
    objs = []
    for body, font, cap, cols, y in lines:
        m = mat_text('h_' + body[:8], *cols)
        objs.append(remember(text(body, font, cap, ov, 540, y, m, extrude=10, bevel=1.2, max_w=960)))
    return objs


# ===================================================================== shot B: Texas -> Dallas–Fort Worth -> pin
def building_material(name):
    """Night facades with warm lit windows, snow on the roofs."""
    m, nt, out = _mat(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Roughness'].default_value = 0.5
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    roof = nt.nodes.new('ShaderNodeMapRange')
    roof.inputs['From Min'].default_value, roof.inputs['From Max'].default_value = 0.6, 0.9
    nt.links.new(sep.outputs['Z'], roof.inputs['Value'])
    col = nt.nodes.new('ShaderNodeMix')
    col.data_type = 'RGBA'
    nt.links.new(roof.outputs['Result'], col.inputs['Factor'])
    col.inputs['A'].default_value = (*srgb('#24365f'), 1)
    col.inputs['B'].default_value = (*srgb('#f4f7fd'), 1)
    nt.links.new(col.outputs['Result'], p.inputs['Base Color'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = 55.0
    br.inputs['Mortar Size'].default_value = 0.012
    br.inputs['Color1'].default_value = (0, 0, 0, 1)
    br.inputs['Color2'].default_value = (1, 1, 1, 1)
    br.offset = 0.0
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    lit = nt.nodes.new('ShaderNodeMapRange')
    lit.inputs['From Min'].default_value, lit.inputs['From Max'].default_value = 0.55, 0.6
    nt.links.new(br.outputs['Color'], lit.inputs['Value'])
    gap = nt.nodes.new('ShaderNodeMath')
    gap.operation = 'SUBTRACT'
    gap.inputs[0].default_value = 1.0
    nt.links.new(br.outputs['Fac'], gap.inputs[1])
    side = nt.nodes.new('ShaderNodeMath')
    side.operation = 'SUBTRACT'
    side.inputs[0].default_value = 1.0
    nt.links.new(roof.outputs['Result'], side.inputs[1])
    m1 = nt.nodes.new('ShaderNodeMath')
    m1.operation = 'MULTIPLY'
    nt.links.new(lit.outputs['Result'], m1.inputs[0])
    nt.links.new(gap.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMath')
    m2.operation = 'MULTIPLY'
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(side.outputs[0], m2.inputs[1])
    m3 = nt.nodes.new('ShaderNodeMath')
    m3.operation = 'MULTIPLY'
    m3.inputs[1].default_value = 2.2
    nt.links.new(m2.outputs[0], m3.inputs[0])
    p.inputs['Emission Color'].default_value = (*srgb('#ffcf7a'), 1)
    nt.links.new(m3.outputs[0], p.inputs['Emission Strength'])
    nt.links.new(p.outputs['BSDF'], out.inputs['Surface'])
    return m


def skyline(name, x, y, mat, seed, n=9, spread=0.22, hmax=0.42):
    rng = random.Random(seed)
    objs = []
    for i in range(n):
        dx, dy = rng.gauss(0, spread * 0.45), rng.gauss(0, spread * 0.35)
        h = hmax * (0.35 + 0.65 * math.exp(-(dx * dx + dy * dy) / (spread * spread * 0.25))) * rng.uniform(0.75, 1.0)
        w = rng.uniform(0.05, 0.085)
        o = mesh_obj(f'{name}{i}', box_bm(w, w * rng.uniform(0.8, 1.2), h), mat)
        o.location = (x + dx, y + dy, h / 2)
        o.rotation_euler.z = math.radians(rng.choice([0, 0, 15, -10]))
        objs.append((o, h))
    return objs


def flat_label(name, body, x, y, size, mat, z=0.004):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(asset('fonts', 'ttf', 'Montserrat-ExtraBold.ttf'), check_existing=True)
    cu.size = size
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    cu.space_character = 1.12
    o = no_shadow(link(bpy.data.objects.new(name, cu)))
    o.data.materials.append(mat)
    o.location = (x, y, z)
    return o


def shot_b(sc, t0, t1, fades, snow_and_bokeh):
    data = json.load(open(asset('xmas', 'map.json')))
    night_world(top='#0a1330', horizon='#1a2a55', below='#081026', stars=True)
    K = 1 / 20.0                                        # units per km
    TX_E = 0.45
    tm = map_material('texas_m', '#f2f6fd', NAVY, 0.05)
    tm.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (0.85, 0.9, 1.0, 1)
    tm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.12
    texas = rings_curve('texas', data['texas'], K, TX_E, tm, bevel=0.05)
    texas.location.z = -(TX_E + 0.05)          # top face (with bevel) at z = 0
    # twinkling lights along the Texas border
    bulbs = [mat_emit(f'tb{g}', c, 5.0) for g, c in enumerate(['#ffd9a0', '#ff6a4d', '#fff1d6', '#7fd08a'])]
    ring = data['texas'][0]
    acc, last, n = 0.0, None, 0
    border = []
    for x, y in ring:
        p = Vector((x * K, y * K))
        if last is not None:
            acc += (p - last).length
        last = p
        if acc >= 1.5:
            acc = 0.0
            b = no_shadow(mesh_obj(f'tbulb{n}', sphere_bm(0.3, 12, 6), bulbs[n % 4], smooth=True))
            b.location = (p.x, p.y, 0.2)
            border.append(b)
            n += 1

    def twinkle(t):
        for g, m in enumerate(bulbs):
            m.node_tree.nodes['Emission'].inputs['Strength'].default_value = 3.0 + 3.0 * (0.5 + 0.5 * math.sin(2 * math.pi * 0.8 * t + g * 1.6))
    UPDATERS.append(twinkle)

    # faint county lines around Dallas–Fort Worth
    line_m = mat_emit('countyline', '#7f94c2', 1.0)
    for name, rings in data['counties'].items():
        for j, r in enumerate(rings):
            cu = bpy.data.curves.new(f'cl_{name}{j}', 'CURVE')
            cu.dimensions = '3D'
            cu.bevel_depth = 0.012
            sp = cu.splines.new('POLY')
            sp.points.add(len(r) - 1)
            for i, (x, y) in enumerate(r):
                sp.points[i].co = (x * K, y * K, 0.006, 1)
            sp.use_cyclic_u = True
            o = no_shadow(link(bpy.data.objects.new(f'cl_{name}{j}', cu)))
            o.data.materials.append(line_m)
    navy = mat_emit('labelnavy', NAVY, 1.0)
    bmat = building_material('bldg')
    cities = []
    for city, side in (('FORT WORTH', -1), ('DALLAS', 1)):
        x, y = data['cities'][city]
        blds = skyline('sky_' + city, x * K, y * K, bmat, 3 if side < 0 else 8, n=11, spread=0.3, hmax=0.62)
        lbl = flat_label('lbl_' + city, city, x * K - side * 0.22, y * K - 0.52, 0.19, navy, z=0.008)
        cities.append((blds, lbl))
    # little snowy pines scattered over North Texas
    import xmas_set
    pm = xmas_set.pine_material('mappine', '#1f5a36', 1.0)
    rng = random.Random(17)
    keep = [Vector((0, 0)), Vector((data['cities']['FORT WORTH'][0] * K, data['cities']['FORT WORTH'][1] * K)),
            Vector((data['cities']['DALLAS'][0] * K, data['cities']['DALLAS'][1] * K))]
    placed = 0
    while placed < 70:
        p = Vector((rng.uniform(-4.5, 4.5), rng.uniform(-3.0, 7.0)))
        if min((p - k).length for k in keep) < 0.75 or abs(p.y - keep[1].y + 0.52) < 0.25 and min(abs(p.x - keep[1].x), abs(p.x - keep[2].x)) < 0.8:
            continue
        h = rng.uniform(0.16, 0.3)
        bm = bmesh.new()
        for tier in range(2):
            bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=h * (0.34 - 0.1 * tier), radius2=0.0, depth=h * 0.62,
                                  matrix=__import__('mathutils').Matrix.Translation((0, 0, h * (0.31 + 0.3 * tier))))
        o = mesh_obj(f'mpine{placed}', bm, pm, smooth=False)
        o.location = (p.x, p.y, 0)
        placed += 1
    pin = map_pin('pin', h=0.4)
    ripple_m = mat_emit('ripple', '#ffd36b', 2.5, alpha=True)
    ripple = ring_mesh('ripple', 0.9, 1.0, ripple_m)
    ripple.location = (0, 0, 0.006)
    glow = no_shadow(quad('pinglow', 1.0, 1.0, mat_soft_disc('pinglow_m', '#ffcf73', 1.4, power=2.2)))
    glow.location = (0, 0, 0.005)

    light('SUN', 'mapsun', 3.2, '#fff1dc', rot=(math.radians(35), math.radians(-12), math.radians(-25)), angle=math.radians(3))
    light('SUN', 'mapfill', 0.8, '#9fbfff', rot=(math.radians(-50), 0, math.radians(150)))
    cam, tgt = camera('camB', 50, (0, -10, 10), (0, 0, 0))
    ov = Overlay(cam, 1.0)
    snow_and_bokeh(ov, (0, 0, 0), (1, 1, 1), n=0, seed=11, bokeh=18)
    gradient_plane(ov, 'topgradB', 0.66, 0, 900)
    h1, h2 = headline(ov, [('LOCAL PICKUP', 'anton', 118, ('#fff7e6', '#ffe2a6', '#8c1a1f'), 412),
                           ('IN ARLINGTON, TX', 'anton', 64, ('#ffd36b', '#f0a92a', '#6b3a0e'), 508)])
    # address card (appears once the pin has landed)
    card = no_shadow(remember(ov.at(rrect_obj('addrcard', 640 * ov.px, 214 * ov.px, 28 * ov.px, mat_emit('cardB', '#fbf4e6', 1.0, alpha=True)), 540, 762, 0.012)))
    band = no_shadow(remember(ov.at(rrect_obj('addrband', 640 * ov.px, 62 * ov.px, 28 * ov.px, mat_emit('bandB', '#c8202a', 1.0, alpha=True)), 540, 686, 0.010)))
    tri_bm = bmesh.new()
    s = 26 * ov.px
    vs = [tri_bm.verts.new(v) for v in ((-s, 0, 0), (s, 0, 0), (0, -s * 1.1, 0))]
    tri_bm.faces.new(vs)
    tri = no_shadow(remember(ov.at(mesh_obj('addrtri', tri_bm, bpy.data.materials['cardB']), 540, 869, 0.012)))
    navyt = mat_emit('navyB', NAVY, 1.0, alpha=True)
    l0 = remember(text('PICK UP AT', 'mont', 22, ov, 540, 698, mat_emit('creamB', '#fff6e8', 1.0, alpha=True), tracking=0.32))
    l1 = remember(text('803 AVE. H #304', 'anton', 50, ov, 540, 779, navyt, tracking=0.03))
    l2 = remember(text('ARLINGTON, TX 76011', 'mont', 28, ov, 540, 831, navyt, tracking=0.08))
    fades(ov, t0, t1, 'white', 'white')

    # camera: the whole of Texas -> Dallas–Fort Worth, with the shop between the two cities
    TXC = Vector((-14.2, -8.8, 0))
    END_T = Vector((0.0, 0.58, 0))
    DIST0, DIST1 = 250.0, 14.0

    def campos(u):
        d = in_out_cubic(prog(u, 0.25, 2.2))
        e = smooth(prog(u, 0.0, 2.2))
        target = TXC.lerp(END_T, in_out_cubic(prog(u, 0.15, 2.0)))
        dist = DIST0 * (DIST1 / DIST0) ** d
        pitch = math.radians(lerp(66, 40, e))
        yaw = math.radians(lerp(-6, 3, e))
        out_ = in_cubic(prog(u, 4.3, 4.8))
        dist *= 1 + out_ * 9
        off = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch))) * dist
        return target + off, target

    def update(t):
        u = t - t0
        p, tg = campos(u)
        drift = prog(u, 2.2, 4.8)
        cam.location = p + Vector((0.25 * drift, 0.15 * drift, -0.35 * drift))
        tgt.location = tg
        bs = max(0.27, min(1.0, (cam.location - tg).length / 120.0))
        for b in border:
            b.scale = (bs, bs, bs)
        pop(h1, u, 0.12, 0.5, rise_px=36, ov=ov)
        pop(h2, u, 0.32, 0.45, rise_px=24, ov=ov)
        for blds, lbl in cities:
            for i, (o, h) in enumerate(blds):
                k = prog(u, 1.35 + i * 0.03, 1.75 + i * 0.03)
                e = max(out_back(k, 1.8), 1e-4) if k > 0 else 1e-4
                o.scale.z = e
                o.location.z = h * e / 2
            a = prog(u, 1.7, 2.0)
            s_ = max(out_back(a, 2.0), 1e-4)
            lbl.scale = (s_, s_, s_)
        a = (u - 2.05) / 0.28
        if a <= 0:
            z = 9.0
        elif a < 1:
            z = 9.0 * (1 - a * a)
        else:
            b = u - 2.33
            z = abs(math.sin(b * 9.0)) * 0.28 * math.exp(-b * 6.0)
        pin.location = (0, 0, z)
        sq = 1.0 - 0.25 * pulse(u, 2.34, 0.04)
        pin.scale = (1 / sq ** 0.5, 1 / sq ** 0.5, sq)
        pin.rotation_euler.z = math.radians(-12) + 0.15 * math.sin(u * 1.3)
        r = prog(u, 2.33, 3.3)
        ripple.scale = (lerp(0.15, 1.6, out_cubic(r)),) * 3
        ripple.color[3] = (1 - r) * 0.9 if r > 0 else 0.0
        glow.scale = (lerp(0.0, 1.3, out_cubic(prog(u, 2.33, 2.8))),) * 3
        glow.color[3] = 0.65 * sat((u - 2.33) * 4)
        pop(card, u, 2.5, 0.45)
        pop(band, u, 2.52, 0.45)
        pop(tri, u, 2.56, 0.4)
        pop(l0, u, 2.62, 0.4)
        pop(l1, u, 2.7, 0.4)
        pop(l2, u, 2.8, 0.4)
    UPDATERS.append(update)
    return cam


# ===================================================================== shot C: US map, air shipping
def bezier_arc(a, b, h):
    """Control points of an arc from a to b peaking at height h."""
    a, b = Vector(a), Vector(b)
    mid = (a + b) / 2
    up = Vector((0, 0, h * 1.33))
    return a, a.lerp(mid, 0.5) + up, b.lerp(mid, 0.5) + up, b


def bez(p0, p1, p2, p3, s):
    u = 1 - s
    return p0 * u ** 3 + p1 * 3 * u * u * s + p2 * 3 * u * s * s + p3 * s ** 3


def bez_d(p0, p1, p2, p3, s):
    u = 1 - s
    return (p1 - p0) * 3 * u * u + (p2 - p1) * 6 * u * s + (p3 - p2) * 3 * s * s


def cargo_plane(name, length=1.0):
    root = link(bpy.data.objects.new(name, None))
    white = mat_pbr(name + '_w', '#f4f6fa', rough=0.3, coat=0.6)
    navy = mat_pbr(name + '_n', NAVY, rough=0.35, coat=0.4)
    red = mat_pbr(name + '_r', '#d42a2f', rough=0.25, coat=0.6)
    L = length
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=L * 0.07, radius2=L * 0.07, depth=L * 0.7)
    body = mesh_obj(name + '_body', bm, white, smooth=True, parent=root)
    body.rotation_euler.y = math.radians(90)
    nose = mesh_obj(name + '_nose', sphere_bm(L * 0.07, 24, 12), red, smooth=True, parent=root)
    nose.location.x = L * 0.35
    nose.scale = (1.6, 1, 1)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=L * 0.07, radius2=L * 0.02, depth=L * 0.25)
    tail = mesh_obj(name + '_tail', bm, white, smooth=True, parent=root)
    tail.rotation_euler.y = math.radians(-90)
    tail.location.x = -L * 0.47
    for nm, sx, sy, sz, x, z, m in (('wing', 0.2, 0.95, 0.025, 0.02, -0.01, navy), ('stab', 0.1, 0.36, 0.02, -0.5, 0.02, navy),
                                    ('fin', 0.16, 0.02, 0.2, -0.5, 0.1, navy)):
        o = mesh_obj(name + '_' + nm, box_bm(sx * L, sy * L, sz * L), m, parent=root)
        o.location = (x * L, 0, z * L)
        bv = o.modifiers.new('b', 'BEVEL')
        bv.width, bv.segments = 0.01 * L, 2
    for k in (-1, 1):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=L * 0.035, radius2=L * 0.035, depth=L * 0.16)
        eng = mesh_obj(name + f'_eng{k}', bm, white, smooth=True, parent=root)
        eng.rotation_euler.y = math.radians(90)
        eng.location = (L * 0.05, k * L * 0.25, -L * 0.04)
    return root


def shot_c(sc, t0, t1, fades, snow_and_bokeh):
    data = json.load(open(asset('xmas', 'map.json')))
    night_world(top='#0a1330', horizon='#1a2a55', below='#081026', stars=True)
    K = 6.0
    E = 0.12
    rng = random.Random(4)
    states = []
    for st in data['us']['states']:
        if not st['rings']:
            continue
        tx = st['id'] == '48'
        top = '#c8202a' if tx else rng.choice(['#f6f8fc', '#eef3fa', '#f2f5fb', '#e9eff8'])
        side = '#7d1018' if tx else '#8fa3c7'
        o = rings_curve('s_' + st['id'], st['rings'], K, E, map_material('sm_' + st['id'], top, side, 0.03), bevel=0.02, shrink=0.985)
        o.location.z = E
        states.append(o)
    shop = Vector((data['shop']['us'][0] * K, data['shop']['us'][1] * K, 2 * E + 0.02))
    sun = light('SUN', 'ussun', 2.8, '#fff1dc', rot=(math.radians(32), math.radians(-10), math.radians(-20)), angle=math.radians(3))
    light('SUN', 'usfill', 0.6, '#9fbfff', rot=(math.radians(-50), 0, math.radians(150)))

    hub = no_shadow(quad('hub', 4.5, 4.5, mat_soft_disc('hub_m', '#ffcf73', 1.6, power=2.2)))
    hub.location = shop + Vector((0, 0, 0.01))
    hub_ring = ring_mesh('hubring', 2.4, 2.75, mat_emit('hubring_m', '#ffd36b', 2.5, alpha=True))
    hub_ring.location = shop + Vector((0, 0, 0.012))

    arc_m = mat_emit('arc', '#ffcc66', 3.2)
    head_m = mat_emit('archead', '#fff3d0', 7.0)
    wraps = [mat_pbr('gw_r', '#c41f2a', rough=0.35, coat=0.4), mat_pbr('gw_n', NAVY, rough=0.35, coat=0.4), mat_pbr('gw_g', '#1f6b45', rough=0.35, coat=0.4)]
    ribb = [mat_pbr('gr_g', '#f2c14e', rough=0.25, metal=0.6), mat_pbr('gr_c', '#fff6e6', rough=0.3)]
    arcs = []
    order = ['New York', 'Los Angeles', 'Chicago', 'Miami', 'Seattle', 'Denver', 'Atlanta', 'Phoenix']
    for i, city in enumerate(order):
        x, y = data['us']['dest'][city]
        end = Vector((x * K, y * K, 2 * E + 0.02))
        dist = (end - shop).length
        P = bezier_arc(shop, end, 1.5 + dist * 0.3)
        cu = bpy.data.curves.new('arc_' + city, 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth = 0.13
        cu.bevel_resolution = 3
        cu.resolution_u = 48
        cu.bevel_factor_mapping_end = 'SPLINE'
        sp = cu.splines.new('BEZIER')
        sp.bezier_points.add(1)
        b0, b1 = sp.bezier_points
        b0.co, b0.handle_left, b0.handle_right = P[0], P[0] - (P[1] - P[0]), P[1]
        b1.co, b1.handle_left, b1.handle_right = P[3], P[2], P[3] + (P[3] - P[2])
        b0.handle_left_type = b0.handle_right_type = b1.handle_left_type = b1.handle_right_type = 'FREE'
        ao = no_shadow(link(bpy.data.objects.new('arc_' + city, cu)))
        ao.data.materials.append(arc_m)
        head = no_shadow(mesh_obj('head_' + city, sphere_bm(0.32, 16, 8), head_m, smooth=True))
        g = gift('dest_' + city, (1.25, 1.25, 1.05), wraps[i % 3], ribb[i % 2], end, rot=rng.uniform(-0.6, 0.6))
        rp = ring_mesh('drip_' + city, 1.6, 1.85, mat_emit('drip_m' + city, '#ffd36b', 2.5, alpha=True))
        rp.location = end + Vector((0, 0, 0.01))
        start = 0.55 + i * 0.11
        arcs.append((cu, head, g, rp, P, start, 0.55 + dist * 0.035))

    plane = cargo_plane('plane', 3.2)
    P_ny = arcs[0][4]

    cam, tgt = camera('camC', 50, (0, -95, 120), (0, 1.0, 0))
    ov = Overlay(cam, 1.0)
    snow_and_bokeh(ov, (-20, -18, 0.5), (20, 14, 16), n=0, seed=21, bokeh=16)
    gradient_plane(ov, 'topgradC', 0.7, 0, 1000)
    h1, h2 = headline(ov, [("CAN'T PICK UP?", 'anton', 112, ('#fff7e6', '#ffe2a6', '#8c1a1f'), 402),
                           ('WE SHIP FAST', 'anton', 60, ('#ffd36b', '#f0a92a', '#6b3a0e'), 492)])
    badges = []
    for i, (label, col, edge) in enumerate((('OVERNIGHT', '#c8202a', None), ('2ND DAY AIR', NAVY, GOLD))):
        x = 300 if i == 0 else 780
        if edge:
            e_o = no_shadow(remember(ov.at(rrect_obj('badgeedge%d' % i, 452 * ov.px, 118 * ov.px, 59 * ov.px, mat_emit('be%d' % i, edge, 1.0, alpha=True)), x, 632, 0.014)))
        else:
            e_o = None
        b_o = no_shadow(remember(ov.at(rrect_obj('badge%d' % i, 440 * ov.px, 106 * ov.px, 53 * ov.px, mat_emit('bm%d' % i, col, 1.0, alpha=True)), x, 632, 0.012)))
        t_o = remember(text(label, 'anton', 50, ov, x, 657, mat_emit('bt%d' % i, '#ffffff', 1.0, alpha=True), tracking=0.06, max_w=380))
        badges.append((e_o, b_o, t_o, 1.75 + i * 0.28))
    sub = remember(text('NATIONWIDE  ·  SHIPPED FROM ARLINGTON, TX', 'mont', 20, ov, 540, 752, mat_emit('subC', CREAM, 1.0, alpha=True), tracking=0.14, max_w=960))
    fades(ov, t0, t1, 'white', 'white')

    def update(t):
        u = t - t0
        e = in_out_sine(prog(u, 0.0, 4.8))
        d = lerp(158.0, 142.0, e)
        pitch, yaw = math.radians(lerp(56, 52, e)), math.radians(lerp(-4, 4, e))
        tg = Vector((lerp(-0.4, 0.4, e), lerp(5.5, 5.0, e), 0))
        tgt.location = tg
        cam.location = tg + Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch))) * d
        pulse_k = (u * 0.9) % 1.0
        hub_ring.scale = (lerp(0.3, 2.2, out_cubic(pulse_k)),) * 3
        hub_ring.color[3] = (1 - pulse_k) * 0.9
        hub.color[3] = 0.55
        for cu, head, g, rp, P, st, dur in arcs:
            k = prog(u, st, st + dur)
            ke = in_out_sine(k)
            cu.bevel_factor_end = max(ke, 0.0001)
            head.location = bez(*P, ke)
            head.scale = (1.0 if 0 < k < 1 else 1e-4,) * 3
            land = u - (st + dur)
            s_ = out_back(prog(land, 0, 0.35), 2.4) if land > 0 else 0.0
            g.scale = (max(s_, 1e-4),) * 3
            r = prog(land, 0, 0.8)
            rp.scale = (lerp(0.2, 1.6, out_cubic(r)),) * 3
            rp.color[3] = (1 - r) * 0.85 if land > 0 else 0.0
        # cargo plane on the New York arc
        k = prog(u, 0.6, 2.9)
        s = in_out_sine(k)
        pos = bez(*P_ny, s)
        d = bez_d(*P_ny, max(min(s, 0.999), 0.001))
        plane.location = pos + Vector((0, 0, 0.6))
        plane.rotation_euler = d.to_track_quat('X', 'Z').to_euler()
        plane.scale = (max(min(1.0, k * 8, (1 - k) * 8), 1e-4),) * 3
        pop(h1, u, 0.12, 0.5, rise_px=36, ov=ov)
        pop(h2, u, 0.35, 0.45, rise_px=24, ov=ov)
        for e_o, b_o, t_o, st in badges:
            if e_o is not None:
                pop(e_o, u, st, 0.45)
            pop(b_o, u, st, 0.45)
            pop(t_o, u, st + 0.05, 0.4)
        pop(sub, u, 2.45, 0.4, rise_px=16, ov=ov)
    UPDATERS.append(update)
    return cam

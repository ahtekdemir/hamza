"""The snowy Christmas set used by the opening and closing shots: ground,
decorated pine tree, presents, a ranch fence, distant pines and lights, and
Jimmy (the Cowboy DTF mascot from the website) standing in the snow."""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise

from xmas_lib import (UPDATERS, asset, gift, ground_mesh, light, link, mat_emit, mat_image, mat_pbr, mat_soft_disc,
                      mesh_obj, no_shadow, quad, smooth, snow_material, srgb, star_obj, _mat)

JIMMY_H = 1.75
JIMMY_PX = (901, 1687)


def pine_material(name='pine', green='#1f5a36', snow_amt=0.75):
    m, nt, out = _mat(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Roughness'].default_value = 0.72
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    up = nt.nodes.new('ShaderNodeMapRange')
    up.inputs['From Min'].default_value, up.inputs['From Max'].default_value = 0.62, 0.9
    nt.links.new(sep.outputs['Z'], up.inputs['Value'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 16.0
    nz.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nm = nt.nodes.new('ShaderNodeMapRange')
    nm.inputs['From Min'].default_value, nm.inputs['From Max'].default_value = 0.5, 0.62
    nt.links.new(nz.outputs['Fac'], nm.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(up.outputs['Result'], mul.inputs[0])
    nt.links.new(nm.outputs['Result'], mul.inputs[1])
    amt = nt.nodes.new('ShaderNodeMath')
    amt.operation = 'MULTIPLY'
    amt.inputs[1].default_value = snow_amt
    nt.links.new(mul.outputs[0], amt.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(amt.outputs[0], mix.inputs['Factor'])
    # needle variation
    nv = nt.nodes.new('ShaderNodeTexNoise')
    nv.inputs['Scale'].default_value = 38.0
    nt.links.new(tc.outputs['Object'], nv.inputs['Vector'])
    gm = nt.nodes.new('ShaderNodeMix')
    gm.data_type = 'RGBA'
    nt.links.new(nv.outputs['Fac'], gm.inputs['Factor'])
    g0 = srgb(green)
    gm.inputs['A'].default_value = (g0[0] * 0.55, g0[1] * 0.55, g0[2] * 0.55, 1)
    gm.inputs['B'].default_value = (g0[0] * 1.25, g0[1] * 1.25, g0[2] * 1.2, 1)
    nt.links.new(gm.outputs['Result'], mix.inputs['A'])
    mix.inputs['B'].default_value = (*srgb('#eef3fb'), 1)
    nt.links.new(mix.outputs['Result'], p.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.35
    nt.links.new(nv.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], p.inputs['Normal'])
    nt.links.new(p.outputs['BSDF'], out.inputs['Surface'])
    return m


def pine_tier(bm, r, h, z0, seed, rings=9, seg=84, waves=11):
    """One skirt of branches: a wavy cone whose lower edge droops."""
    rows = []
    for j in range(rings + 1):
        t = j / rings
        row = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            wav = 1 + 0.085 * math.sin(waves * a + seed) * (1 - t) + 0.05 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, seed + t * 3)))
            rad = r * (1 - t) ** 1.05 * wav
            z = z0 + h * t - 0.16 * r * (1 - t) ** 2 * (1 + 0.5 * math.sin(waves * a + seed))
            row.append(bm.verts.new((rad * math.cos(a), rad * math.sin(a), z)))
        rows.append(row)
    for j in range(rings):
        for i in range(seg):
            bm.faces.new((rows[j][i], rows[j][(i + 1) % seg], rows[j + 1][(i + 1) % seg], rows[j + 1][i]))
    c = bm.verts.new((0, 0, z0 - 0.02))
    for i in range(seg):
        bm.faces.new((rows[0][(i + 1) % seg], rows[0][i], c))


def christmas_tree(name, loc, height=2.7, base_r=1.05, tiers=5, seed=2, lights=True, detail=True):
    rng = random.Random(seed)
    root = link(bpy.data.objects.new(name, None))
    root.location = loc
    bm = bmesh.new()
    spans = []
    for i in range(tiers):
        f = i / (tiers - 1)
        r = base_r * (1 - 0.72 * f)
        h = (height - 0.45) * (0.42 - 0.12 * f)
        z0 = 0.42 + (height - 0.45 - h) * f * 1.02
        pine_tier(bm, r, h, z0, seed + i * 1.7, rings=9 if detail else 5, seg=84 if detail else 40)
        spans.append((r, h, z0))
    tree = mesh_obj(name + '_pine', bm, pine_material(name + '_mat'), smooth=True, parent=root)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.12, radius2=0.09, depth=0.6)
    trunk = mesh_obj(name + '_trunk', bm, mat_pbr('trunk', '#4a2c1a', rough=0.8), smooth=True, parent=root)
    trunk.location.z = 0.3
    out = {'root': root, 'spans': spans, 'height': height}
    if not detail:
        return out

    def surface(t, ang, push=0.02):
        """A point on the outer skin of the tree at relative height t (0..1)."""
        z = 0.5 + t * (height - 0.75)
        rad = 0.0
        for r, h, z0 in spans:
            if z0 - 0.05 <= z <= z0 + h:
                tt = (z - z0) / h
                rad = max(rad, r * (1 - sat01(tt)) ** 1.05)
        return Vector(((rad + push) * math.cos(ang), (rad + push) * math.sin(ang), z))

    # ornaments
    orn_mats = [mat_pbr('orn_red', '#b3121b', rough=0.18, metal=0.55, coat=0.6), mat_pbr('orn_gold', '#e8b04a', rough=0.22, metal=1.0),
                mat_pbr('orn_navy', '#203869', rough=0.2, metal=0.5, coat=0.6), mat_pbr('orn_silver', '#dfe4ec', rough=0.15, metal=1.0)]
    for k in range(38):
        t = rng.uniform(0.04, 0.86)
        ang = rng.uniform(-math.pi * 0.95, math.pi * 0.05) if k % 3 else rng.uniform(-math.pi, math.pi)
        p = surface(t, ang, 0.035)
        rr = rng.uniform(0.045, 0.075) * (1.15 - 0.4 * t)
        o = mesh_obj(f'orn{k}', sphere_bm_small(rr), orn_mats[k % 4], smooth=True, parent=root)
        o.location = p
    out['surface'] = surface
    if lights:
        groups = [mat_emit(f'bulb{g}', c, 6.0) for g, c in enumerate(['#ffd9a0', '#ffc061', '#ff6a4d', '#fff1d6'])]
        bulbs = []
        n = 120
        for k in range(n):
            s = k / n
            ang = s * 2 * math.pi * 6.2 + 0.4
            p = surface(0.02 + s * 0.9, ang, 0.03)
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.021)
            o = no_shadow(mesh_obj(f'bulb{k}', bm, groups[k % 4], smooth=True, parent=root))
            o.location = p
            bulbs.append(o)

        def twinkle(t):
            for g, m in enumerate(groups):
                em = m.node_tree.nodes['Emission']
                em.inputs['Strength'].default_value = 3.5 + 3.0 * (0.5 + 0.5 * math.sin(2 * math.pi * (0.55 + 0.17 * g) * t + g * 1.9))
        UPDATERS.append(twinkle)
        glow = light('POINT', name + '_glow', 140, '#ffb066', loc=(0, 0, 1.2), size=0.8)
        glow.parent = root
        glow.data.use_shadow = False
    # star
    star = star_obj(name + '_star', 0.2, 0.085, 0.05, mat_emit('star', '#ffd36b', 7.0), parent=root)
    star.location = (0, 0, height + 0.08)
    no_shadow(star)
    halo = no_shadow(quad(name + '_halo', 1.2, 1.2, mat_soft_disc('starhalo', '#ffcf73', 1.6, power=2.4), parent=root, facing='-Y'))
    halo.location = (0, -0.06, height + 0.08)
    halo.color[3] = 0.55
    out['star'] = star
    return out


def sat01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def sphere_bm_small(r):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
    return bm


def fence(x0, x1, y, mat, snow, step=1.25, h=0.95):
    n = int((x1 - x0) / step) + 1
    for i in range(n):
        x = x0 + i * step
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.1, 0.1, h), verts=bm.verts)
        o = mesh_obj(f'post{i}', bm, mat, parent=None)
        o.location = (x, y, h / 2 - 0.05)
        o.rotation_euler.z = math.radians(random.uniform(-4, 4))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=0.07)
        c = mesh_obj(f'postcap{i}', bm, snow, smooth=True)
        c.location = (x, y, h - 0.03)
        c.scale = (1.0, 1.0, 0.45)
    for k, zr in enumerate((0.42, 0.78)):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(x1 - x0 + 0.3, 0.06, 0.11), verts=bm.verts)
        o = mesh_obj(f'rail{k}', bm, mat)
        o.location = ((x0 + x1) / 2, y - 0.07, zr)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(x1 - x0 + 0.3, 0.075, 0.035), verts=bm.verts)
        s = mesh_obj(f'railsnow{k}', bm, snow)
        s.location = ((x0 + x1) / 2, y - 0.07, zr + 0.07)
        bv = s.modifiers.new('b', 'BEVEL')
        bv.width, bv.segments = 0.015, 2


def build(seed=3):
    """Builds the set at the origin. Returns handles the shots animate."""
    random.seed(seed)
    snow = snow_material()

    def height(x, y):
        d = math.hypot(x - 0.2, y - 0.4)
        flat = smooth((d - 2.4) / 3.5)
        n = noise.noise(Vector((x * 0.28, y * 0.28, 0.0))) * 0.45 + noise.noise(Vector((x * 1.1, y * 1.1, 5.0))) * 0.06
        back = smooth((y - 3.0) / 9.0) * 0.9
        return n * flat + back + noise.noise(Vector((x * 2.6, y * 2.6, 9.0))) * 0.012
    ground_mesh('ground', 60, 150, snow, height)

    tree = christmas_tree('tree', (1.32, 1.1, 0.0), height=2.45, base_r=1.02)
    wood = mat_pbr('wood', '#6b4426', rough=0.85)
    fence(-4.6, 4.8, 3.1, wood, snow)

    wraps = {
        'red': mat_pbr('w_red', '#c41f2a', rough=0.35, coat=0.4), 'navy': mat_pbr('w_navy', '#203869', rough=0.35, coat=0.4),
        'gold': mat_pbr('w_gold', '#dca233', rough=0.3, metal=0.35, coat=0.3), 'cream': mat_pbr('w_cream', '#f4ead8', rough=0.4, coat=0.3),
        'green': mat_pbr('w_green', '#1f6b45', rough=0.35, coat=0.4),
    }
    rib = {'gold': mat_pbr('r_gold', '#f2c14e', rough=0.25, metal=0.6), 'cream': mat_pbr('r_cream', '#fff6e6', rough=0.3),
           'red': mat_pbr('r_red', '#d42a2f', rough=0.3, coat=0.4), 'ox': mat_pbr('r_ox', '#762c2b', rough=0.3, coat=0.3)}
    gifts = [
        ('g1', (0.62, 0.55, 0.42), 'red', 'gold', (0.62, 0.5, 0), 0.25),
        ('g2', (0.5, 0.5, 0.62), 'navy', 'cream', (1.95, 0.6, 0), -0.35),
        ('g3', (0.42, 0.42, 0.32), 'gold', 'red', (1.25, 0.12, 0), 0.6),
        ('g4', (0.55, 0.45, 0.36), 'cream', 'ox', (2.3, 1.35, 0), 0.1),
        ('g5', (0.36, 0.36, 0.3), 'green', 'red', (-1.25, 0.45, 0), -0.4),
        ('g6', (0.3, 0.3, 0.24), 'red', 'cream', (-0.95, 0.05, 0), 0.5),
    ]
    for name, size, w, r, loc, rot in gifts:
        gift(name, size, wraps[w], rib[r], loc, rot)

    # distant pines and warm town lights (soft discs, like out-of-focus bulbs)
    rng = random.Random(seed + 10)
    far = pine_material('pine_far', '#17342a', 0.8)
    for i in range(16):
        x = rng.uniform(-9, 9)
        y = rng.uniform(5.0, 13.0)
        if abs(x - 1) < 2.5 and y < 7:
            x += 4 * (1 if x >= 1 else -1)
        hgt = rng.uniform(2.2, 4.6)
        bm = bmesh.new()
        for t in range(4):
            f = t / 3
            r = hgt * 0.32 * (1 - 0.65 * f)
            hh = hgt * (0.38 - 0.06 * f)
            pine_tier(bm, r, hh, 0.3 + (hgt - hh - 0.3) * f, i + t, rings=4, seg=36, waves=9)
        o = mesh_obj(f'farpine{i}', bm, far, smooth=True)
        o.location = (x, y, height(x, y) - 0.1)
    for i in range(26):
        col = rng.choice(['#ffd58a', '#ffb35c', '#ff7a5c', '#fff0c8', '#ffc87a'])
        s = rng.uniform(0.25, 0.7)
        o = no_shadow(quad(f'townlight{i}', s, s, mat_soft_disc(f'tl{i}', col, rng.uniform(1.2, 2.2), power=1.6, ring=True), facing='-Y'))
        o.location = (rng.uniform(-10, 10), rng.uniform(16, 22), rng.uniform(0.6, 3.2))
        o.color[3] = rng.uniform(0.35, 0.7)

    # Jimmy
    jm, img = mat_image('jimmy', asset('brand', 'jimmy-tshirt.png'), 1.0)
    jw = JIMMY_H * JIMMY_PX[0] / JIMMY_PX[1]
    jimmy = no_shadow(quad('jimmy', jw, JIMMY_H, jm, origin='BOTTOM', facing='-Y'))
    jimmy.location = (-0.28, -0.25, 0.0)
    blob = no_shadow(quad('jimmy_shadow', 1.0, 1.0, mat_soft_disc('blob', '#0b1022', 1.0, power=1.5)))
    blob.location = (-0.22, -0.1, 0.012)
    blob.scale = (1.35, 0.5, 1)
    blob.color[3] = 0.6

    # lights
    moon = light('SUN', 'moon', 1.8, '#a9c3ff', rot=(math.radians(-52), 0, math.radians(32)), angle=math.radians(1.5))
    moon.data.use_shadow = False
    key = light('AREA', 'warmkey', 650, '#ffd2a0', loc=(-3.4, -4.6, 4.0), size=5.0)
    key.rotation_euler = (Vector((0.4, 0.6, 1.0)) - key.location).to_track_quat('-Z', 'Y').to_euler()
    rim = light('AREA', 'rim', 380, '#9fbfff', loc=(1.5, 4.5, 3.2), size=4.0)
    rim.rotation_euler = (Vector((0.0, 0.0, 1.2)) - rim.location).to_track_quat('-Z', 'Y').to_euler()
    rim.data.use_shadow = False
    return {'tree': tree, 'jimmy': jimmy, 'blob': blob, 'height': height}

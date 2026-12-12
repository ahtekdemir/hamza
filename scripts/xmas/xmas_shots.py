"""The four shots of the Christmas reel. Times are seconds on the reel's clock
(30 fps; 1.2 s bars of the carol at 150 BPM in 3/4)."""
import math
import random

import bmesh
import bpy
from mathutils import Vector

import xmas_lib as L
import xmas_set
from xmas_lib import (CREAM, FPS, GOLD, NAVY, OX, RED, UPDATERS, Overlay, Snow, asset, bokeh_flakes, camera, flash_plane,
                      gradient_plane, in_cubic, in_out_cubic, in_out_sine, lerp, light, link, mat_emit, mat_image, mat_pbr,
                      mat_soft_disc, mat_text, mesh_obj, night_world, no_shadow, out_back, out_cubic, pop, prog, pulse, quad,
                      remember, rrect_obj, sat, smooth, srgb, text)

SHOTS = {'A': (0.0, 4.8), 'B': (4.8, 9.6), 'C': (9.6, 14.4), 'D': (14.4, 20.4)}
DURATION = 20.4


def frames_of(shot):
    a, b = SHOTS[shot]
    return round(a * FPS) + 1, round(b * FPS)


def _fades(ov, t0, t1, fade_in='black', fade_out='white'):
    """Flash / fade planes at the shot's start and end (cuts sit on bar lines)."""
    planes = {}
    for col in {fade_in, fade_out} - {None}:
        planes[col] = flash_plane(ov, '#ffffff' if col == 'white' else '#03050c', layer=-0.02 - 0.001 * len(planes))

    def update(t):
        u = t - t0
        for col, o in planes.items():
            a = 0.0
            if col == fade_in:
                a = max(a, 1 - smooth(prog(u, 0.0, 0.28)))
            if col == fade_out:
                a = max(a, in_cubic(prog(u, (t1 - t0) - 0.22, (t1 - t0))))
            o.color[3] = a
    UPDATERS.append(update)


def _snow_and_bokeh(ov, lo, hi, n=900, seed=5, bokeh=14):
    if n > 0:
        Snow(n, lo, hi, mat_emit('flakes', '#f4f8ff', 1.25), seed=seed)
    bokeh_flakes(ov, bokeh, seed + 2, mat_soft_disc('bokeh', '#eef4ff', 1.05, power=1.25))


def _jimmy_anim(jimmy, blob, t, t_in, hops=()):
    """Pop-up entrance (feet planted), then little hops on given times."""
    a = (t - t_in) / 0.5
    s = out_back(a, 2.2) if a > 0 else 0.0
    sq = 1.0
    z = 0.0
    for h in hops:
        k = (t - h) / 0.55
        if 0 < k < 1:
            z = max(z, 4 * 0.22 * k * (1 - k))
            sq = 1 + 0.07 * math.sin(k * math.pi * 2) * (1 - k)
        land = (t - (h + 0.55)) / 0.25
        if 0 < land < 1:
            sq = 1 - 0.08 * math.sin(land * math.pi) * (1 - land)
    jimmy.scale = (max(s, 1e-4) / sq ** 0.5, 1, max(s, 1e-4) * sq)
    jimmy.location.z = z
    blob.color[3] = 0.6 * sat(s) * (1 - 0.5 * z / 0.22)
    blob.scale = (1.35 * (1 - 0.25 * z / 0.22), 0.5, 1)


# ===================================================================== shot A
def shot_a(sc):
    t0, t1 = SHOTS['A']
    night_world()
    S = xmas_set.build()
    cam, tgt = camera('camA', 50, (0.45, -8.7, 1.2), (0.32, 0, 1.6))
    ov = Overlay(cam, 1.0)
    _snow_and_bokeh(ov, (-4, -6.5, -0.2), (5, 4, 5.5))
    gradient_plane(ov, 'topgrad', 0.62, 0, 1000)
    tm = mat_text('merry', '#fff7e6', '#ffd27a', '#8c1a1f')
    merry = remember(text('Merry', 'script', 118, ov, 540, 420, tm, extrude=12, bevel=1.5, max_w=880))
    xmas = remember(text('Christmas', 'script', 108, ov, 540, 588, tm, extrude=12, bevel=1.5, max_w=940))
    chip = rrect_obj('chipA', 560 * ov.px, 72 * ov.px, 36 * ov.px, mat_emit('chipred', '#c8202a', 1.0, alpha=True))
    ov.at(chip, 540, 672, 0.01)
    no_shadow(remember(chip))
    ctext = remember(text('FROM COWBOY DTF', 'mont', 25, ov, 540, 685, mat_emit('creamA', CREAM, 1.0, alpha=True), tracking=0.22))
    _fades(ov, t0, t1, 'black', 'white')
    tree, jimmy, blob = S['tree'], S['jimmy'], S['blob']

    def update(t):
        u = t - t0
        p = in_out_sine(prog(u, 0, 4.8))
        cam.location = (lerp(0.45, 0.2, p), lerp(-8.7, -7.6, p), lerp(1.2, 1.3, p))
        whip = in_cubic(prog(u, 4.3, 4.8))
        tgt.location = (lerp(0.32, 0.27, p), whip * 6.0, lerp(1.6, 1.66, p) + whip * 9.0)
        pop(merry, u, 0.12, 0.5, rise_px=40, ov=ov)
        pop(xmas, u, 0.3, 0.5, rise_px=40, ov=ov)
        pop(chip, u, 1.2, 0.4)
        pop(ctext, u, 1.28, 0.35)
        _jimmy_anim(jimmy, blob, u, 0.42, hops=(2.4,))
        tree['star'].rotation_euler.y = 0.18 * math.sin(t * 1.4)
    UPDATERS.append(update)
    return cam


# ===================================================================== shot D (end card)
def shot_d(sc):
    t0, t1 = SHOTS['D']
    night_world()
    S = xmas_set.build()
    cam, tgt = camera('camD', 50, (-0.7, -9.4, 1.05), (0.25, 0, 1.95))
    ov = Overlay(cam, 1.0)
    _snow_and_bokeh(ov, (-5, -7, -0.2), (5, 4, 5.5), seed=9)
    gradient_plane(ov, 'topgradD', 0.72, 0, 1060)
    tm = mat_text('merryD', '#fff7e6', '#ffd27a', '#8c1a1f')
    title = remember(text('Merry Christmas', 'script', 84, ov, 540, 395, tm, extrude=9, bevel=1.2, max_w=950))
    gold = mat_emit('goldD', GOLD, 1.0, alpha=True)
    cream = mat_emit('creamD', CREAM, 1.0, alpha=True)
    from_ = remember(text('FROM ALL OF US AT', 'mont', 19, ov, 540, 462, gold, tracking=0.3))
    card = rrect_obj('logocard', 820 * ov.px, 186 * ov.px, 26 * ov.px, mat_emit('cardcream', '#fbf4e6', 1.0, alpha=True))
    ov.at(card, 540, 578, 0.012)
    no_shadow(remember(card))
    lm, limg = mat_image('logo', asset('brand', 'logo-full.png'), 1.0)
    lw = 720
    logo = no_shadow(L.quad('logo', lw * ov.px, lw * limg.size[1] / limg.size[0] * ov.px, lm))
    ov.at(logo, 540, 578, 0.006)
    remember(logo)
    panel = rrect_obj('infopanel', 980 * ov.px, 196 * ov.px, 30 * ov.px, mat_emit('panelD', '#0a1024', 1.0, alpha=True))
    ov.at(panel, 540, 790, 0.016)
    no_shadow(remember(panel))
    url = remember(text('COWBOYDTF.COM', 'mont', 40, ov, 540, 752, cream, tracking=0.12))
    serv = remember(text('LOCAL PICKUP  ·  OVERNIGHT  ·  2ND DAY AIR', 'mont', 21, ov, 540, 804, gold, tracking=0.12, max_w=960))
    addr = remember(text('803 AVE. H #304  ·  ARLINGTON, TX 76011', 'montb', 20, ov, 540, 852, cream, tracking=0.1, max_w=960))
    _fades(ov, t0, t1, 'white', None)
    tree, jimmy, blob = S['tree'], S['jimmy'], S['blob']

    def update(t):
        u = t - t0
        p = in_out_sine(prog(u, 0, 6.0))
        cam.location = (lerp(-0.7, -0.35, p), lerp(-9.4, -8.9, p), lerp(1.05, 1.12, p))
        tgt.location = (lerp(0.25, 0.22, p), 0, lerp(1.95, 1.98, p))
        pop(title, u, 0.15, 0.55, rise_px=36, ov=ov)
        pop(from_, u, 0.55, 0.4)
        pop(card, u, 0.7, 0.45)
        pop(logo, u, 0.78, 0.45)
        pop(panel, u, 0.98, 0.4)
        panel.color[3] = min(panel.color[3], 0.96)
        pop(url, u, 1.05, 0.4, rise_px=20, ov=ov)
        pop(serv, u, 1.2, 0.4, rise_px=20, ov=ov)
        pop(addr, u, 1.35, 0.4, rise_px=20, ov=ov)
        _jimmy_anim(jimmy, blob, u, -1.0, hops=(1.8, 3.9))
        tree['star'].rotation_euler.y = 0.18 * math.sin(t * 1.4)
    UPDATERS.append(update)
    return cam


def shot_b(sc):
    import xmas_maps
    return xmas_maps.shot_b(sc, *SHOTS['B'], _fades, _snow_and_bokeh)


def shot_c(sc):
    import xmas_maps
    return xmas_maps.shot_c(sc, *SHOTS['C'], _fades, _snow_and_bokeh)


BUILDERS = {'A': shot_a, 'B': shot_b, 'C': shot_c, 'D': shot_d}

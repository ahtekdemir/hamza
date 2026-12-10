#!/usr/bin/env python3
"""Renders the Cowboy DTF Christmas reel with Blender (bpy 5.3, EEVEE).

    python render_xmas.py --shot A                     # all frames of shot A
    python render_xmas.py --shot all                   # the whole reel
    python render_xmas.py --shot B --still 160,200     # single frames (global frame numbers)
    options: --scale 0.5 --samples 4 --out DIR --frames 150-200 --blend file.blend

Frames are written as f_00001.png ... (frame 1 = 0.0 s, 30 fps).
Needs Blender's Python module (pip install bpy==5.3.1, Python 3.13). Without a
GPU, EEVEE runs on Mesa's software renderer: set EGL_PLATFORM=surfaceless.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402

import xmas_lib as L  # noqa: E402
import xmas_shots as S  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shot', default='all')
    ap.add_argument('--still', default=None)
    ap.add_argument('--range', default=None, help='render frames a-b one by one (as stills)')
    ap.add_argument('--skip-existing', action='store_true')
    ap.add_argument('--frames', default=None)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--samples', type=int, default=8)
    ap.add_argument('--out', default=os.path.join(L.ROOT, '.frames-xmas'))
    ap.add_argument('--blend', default=None)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    shots = list(S.BUILDERS) if a.shot == 'all' else list(a.shot)
    for shot in shots:
        f0, f1 = S.frames_of(shot)
        sc = L.new_scene(a.scale, a.samples)
        S.BUILDERS[shot](sc)
        sc.frame_start, sc.frame_end = f0, f1
        if a.blend:
            bpy.ops.wm.save_as_mainfile(filepath=a.blend.replace('.blend', f'_{shot}.blend'))
        if a.still or a.range:
            if a.range:
                lo, hi = (int(x) for x in a.range.split('-'))
                want = list(range(lo, hi + 1))
            else:
                want = [int(x) for x in a.still.split(',')]
            todo = [f for f in want if f0 <= f <= f1]
            if a.skip_existing:
                todo = [f for f in todo if not os.path.exists(os.path.join(a.out, f'f_{f:05d}.png'))]
            if not todo:
                continue
            for f in todo:
                t = time.time()
                sc.frame_set(f)
                sc.render.filepath = os.path.join(a.out, f'f_{f:05d}.png')
                bpy.ops.render.render(write_still=True)
                print(f'[xmas] shot {shot} frame {f} ({(f - 1) / L.FPS:.2f}s) {time.time() - t:.1f}s', flush=True)
            continue
        if a.frames:
            lo, hi = (int(x) for x in a.frames.split('-'))
            sc.frame_start, sc.frame_end = max(f0, lo), min(f1, hi)
            if sc.frame_start > sc.frame_end:
                continue
        sc.render.filepath = os.path.join(a.out, 'f_#####')
        t = time.time()
        bpy.ops.render.render(animation=True)
        n = sc.frame_end - sc.frame_start + 1
        print(f'[xmas] shot {shot} frames {sc.frame_start}-{sc.frame_end}: {time.time() - t:.0f}s ({(time.time() - t) / n:.1f}s/frame)', flush=True)


if __name__ == '__main__':
    main()

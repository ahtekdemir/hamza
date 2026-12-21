"""Reel cover: the gang-sheet moment re-framed with room for the headline and the logo bar.
cover.py [--scale pct] [--spp n] [--out dir]   -> <out>/cover.exr (2160x3840 at 100 %)"""
import sys
sys.argv = [sys.argv[0], '--res', '2160x3840'] + sys.argv[1:]
import s12, bpy, os
S = bpy.context.scene; S.frame_set(228); C = s12.cam.data; lens, fd, fs = C.lens, C.dof.focus_distance, C.dof.aperture_fstop; C.animation_data_clear()
C.lens = lens * .83; C.dof.focus_distance = fd; C.dof.aperture_fstop = fs * 2.2; C.shift_y = -.033; S.render.use_motion_blur = False; S.cycles.samples = s12.a.spp or 14
os.makedirs(s12.a.out, exist_ok=True); S.render.filepath = os.path.join(s12.a.out, 'cover.exr'); bpy.ops.render.render(write_still=True)

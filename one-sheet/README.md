# One Sheet. Twelve Shirts. (Cowboy DTF, 15 s Reel)

1080 x 1920, 60 fps, 900 frames, H.264 + AAC 48 kHz. Everything is made in code: artwork, garments, film physics, camera, typography, music and sound effects.

| Folder | What it does |
|---|---|
| `cues.py` | Master timing sheet (120 bpm). Picture and sound both read it, so moving a cue moves both. |
| `art/` | The 12 original shirt graphics, drawn as vectors with skia (`designs.py`, `mustang.py`). |
| `blender/garment.py` | Cuts a size-S tee pattern, sews it, drapes it with Blender's cloth solver, and records how the cloth reacts to a hard stop. |
| `blender/common.py` | Easing, springs, point caches, cotton / ink / PET film materials, studio lighting. |
| `blender/s12.py` | Scenes 1-2 (hook, grid, gang sheet) and the loop-out frames. |
| `blender/s3.py`, `s4.py`, `s5.py` | Printer macro, heat press + peel, payoff line-up. |
| `post/overlay.py` | Printer captions and the end card (uses the official logo in `../assets/brand`). |
| `post/finish.py` | Grade, end-card compositing, grain, encode. |
| `blender/cover.py`, `post/cover.py` | The 2160 x 3840 Reel cover: same set, re-framed, with headline and logo bar. |
| `audio/score.py` | Original score and sound design, synthesised with numpy. No samples. |
| `build.sh` | Runs the whole pipeline. |
| `output/` | Final video, cover image and Facebook caption. |

## Rebuild

```bash
python3.13 -m venv venv && venv/bin/pip install -r requirements.txt   # needs ffmpeg and libegl1
PY=venv/bin/python ./build.sh            # full quality, about 2.5 hours on 4 CPU cores
PY=venv/bin/python ./build.sh draft      # third-size, 30 fps preview
```

Finished frames are kept in `build/frames` and skipped on a re-run. To redo one scene, delete its frames
(s12: 0-269 and 880-899, s3: 270-419, s4: 420-599, s5: 600-749) and run `build.sh` again.

## Physical facts the film respects

- Gang sheet is 22 x 60 in, two columns by six rows, each graphic inside 9.5 x 9 in.
- On the printer, artwork is mirrored because the print side faces up, and coverage builds over four passes.
- One licence taken: the white ink layer that follows the colour is left out of the printer macro, so the colours stay visible.

Fonts are open licensed (SIL OFL), from the Fontsource packages.

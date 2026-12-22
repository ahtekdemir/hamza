# Cowboy DTF — motion reels

Three 1080×1920 (9:16) motion reels for [cowboydtf.com](https://cowboydtf.com),
rendered entirely from code. The first two are Three.js scenes: frame-by-frame
capture in headless Chromium, motion blur by sub-frame accumulation, then bloom,
lens streaks, filmic tone mapping, vignette and grain. The third, "one shirt",
is bright flat motion design drawn with Skia in Python (folder `motion/`).

## Output

| File | What it is |
|---|---|
| `output/cowboydtf-reel.mp4` | Final video with the original sound-effects track |
| `output/cowboydtf-reel-silent.mp4` | Same picture, no audio (for adding trending audio in the app) |
| `output/cowboydtf-reel-sfx.wav` | The sound track on its own |
| `output/cowboydtf-dtf-vs-uv.mp4` | "Fabric or hard surface?" — DTF vs UV DTF ad, 15 s, with sound |
| `output/cowboydtf-dtf-vs-uv-silent.mp4` | Same picture, no audio |
| `output/cowboydtf-dtf-vs-uv-sfx.wav` | Its sound track on its own |
| `output/cowboydtf-one-shirt.mp4` | "one shirt" — no-minimums reel, 20 s, 60 fps, loops, with music and effects |
| `output/cowboydtf-one-shirt-silent.mp4` | Same picture, no audio (for adding trending audio in the app) |
| `output/cowboydtf-one-shirt-sound.wav` | Its sound track on its own |
| `output/cowboydtf-one-shirt-cover.jpg` | Its cover picture (set it by hand when posting) |

## "Press. Peel. Done." — the cut (20 s, 120 BPM grid)

| Time | Scene | File |
|---|---|---|
| 0.0–2.5 s | Ink drops bloom into colour — "Your art." | `src/scenes/ink.js` |
| 2.5–6.0 s | AI gang sheet builder | `src/scenes/sheet.js` |
| 6.0–10.0 s | Heat press, hot peel in 6–8 seconds | `src/scenes/press.js` |
| 10.0–13.0 s | The peel — vibrant, durable, 50+ washes | `src/scenes/peel.js` |
| 13.0–17.0 s | Four punch cards | `src/scenes/cards.js` |
| 17.0–20.0 s | Logo and web address | `src/scenes/logo.js` |

## "Fabric or hard surface?" — DTF vs UV DTF (15 s)

A split-screen ad for Facebook and Instagram Reels: regular DTF on a shirt on the
left, UV DTF on a tumbler on the right. All text stays out of the top 270 px,
the bottom 670 px and 65 px at each side, where the ad interface sits.

| Time | Shot | File |
|---|---|---|
| 0–2 s | Hook — "Same design. Two transfers." | `src/scenes/versus.js` |
| 2–5 s | What it goes on: tee, hoodie, tote vs tumbler, mug, sign | `src/scenes/versus.js` |
| 5–9 s | How it goes on: heat press 6–8 s vs no heat, peel and stick | `src/scenes/versus.js` |
| 9–12 s | Both films peel together | `src/scenes/versus.js` |
| 12–15 s | Logo, "Both at Cowboy DTF. No minimums." | `src/scenes/logo.js` |

## "one shirt" — no minimums (20 s, 120 BPM grid, seamless loop)

For customers who only need one. Lower-case headlines, two alternating
full-screen colours, and one element always turning into the next.

| Time | Scene | File |
|---|---|---|
| 0.0–3.0 s | "one shirt but the minimum is 24?" — a pile of shirts, a lasso | `motion/scenes_a.py` |
| 3.0–5.2 s | The pile is yanked away: "not at cowboy dtf." Order of one transfer on the phone | `motion/scenes_a.py` |
| 5.2–8.0 s | Cards: shirts (DTF transfers), tumblers (UV DTF stickers), gang sheets | `motion/scenes_a.py` |
| 8.0–10.5 s | "just one? whole herd? no minimums." | `motion/scenes_b.py` |
| 10.5–13.0 s | "we print it. we ship it. you press" | `motion/scenes_b.py` |
| 13.0–16.0 s | Steam, the peel, the finished shirt winks | `motion/scenes_b.py` |
| 16.0–20.0 s | The shirt folds into the logo; the last frame grows into the first | `motion/scenes_b.py` |

All on-screen claims come from the live site. The artwork on the transfers is
original sample art drawn in `src/lib/designs.js`; the logo files in
`assets/brand/` are the site's own.

## Re-rendering

Requires Node 20+, ffmpeg, Python 3 with numpy, and Playwright with Chromium.

```bash
npm install
npm run still -- 4.6,11.9 --scale 0.5      # quick single frames into .stills/
npm run preview                             # half-size, low-sample full pass
npm run render -- --workers 3 --no-encode   # full-quality frames into .frames/
npm run audio                               # writes output/cowboydtf-reel-sfx.wav
node scripts/render.mjs --encode-only --audio output/cowboydtf-reel-sfx.wav
```

For the DTF vs UV DTF ad, add `--reel uv` to the render commands and use
`npm run audio:uv`; its frames go to `.frames-uv/`.

To change wording, edit the `drawOverlay` function of the scene; timings are in
seconds from the start of that scene. A single scene can be re-rendered with
`--from <frame> --to <frame>` (30 frames per second).

### "one shirt"

Requires Python 3.11+ with `pip install skia-python numpy opencv-python-headless uharfbuzz`, and ffmpeg.
Run from the `motion/` folder:

```bash
python reel.py still out.png 14.3                     # one frame, no blur
python reel.py sheet out.png 8 0.3 0 0.5 1 1.5 2      # contact sheet: columns, scale, times
python reel.py render film.mkv scale=0.5 n=16         # half-size draft
python reel.py render film.mkv                        # full size, up to 64 pictures averaged per frame
python checks.py text                                 # where every word sits and how long it can be read
python checks.py film film.mkv                        # frozen or blank frames, flashes, loop join
python cover.py cover.jpg
./make.sh film.mkv sound.wav reel.mp4                 # upload file: H.264, BT.709, 48 kHz AAC
```

Wording, sizes and colours are in the scene files; every time is in `timeline.py`, which also
writes the cue sheet for the sound. A render keeps finished parts in `film.mkv.parts/`: delete that
folder after changing the code. The pictures in `props/` are ready to use; `assets.py`, `tees.py`,
`tee3d.py` and `props3d.py` show how they were made (Blender passes and cut-outs, not stored here).
`runner.py` is the running cowboy: the shop's mascot picture cut into joints and driven by a run cycle.

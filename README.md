# Cowboy DTF — motion reels

Six 1080×1920 (9:16) motion reels for [cowboydtf.com](https://cowboydtf.com),
rendered entirely from code: Three.js scenes, frame-by-frame capture in headless
Chromium, motion blur by sub-frame accumulation, then bloom, lens streaks,
filmic tone mapping, vignette and grain.

## Output

| File | What it is |
|---|---|
| `output/cowboydtf-reel.mp4` | Final video with the original sound-effects track |
| `output/cowboydtf-reel-silent.mp4` | Same picture, no audio (for adding trending audio in the app) |
| `output/cowboydtf-reel-sfx.wav` | The sound track on its own |
| `output/cowboydtf-dtf-vs-uv.mp4` | "Fabric or hard surface?" — DTF vs UV DTF ad, 15 s, with sound |
| `output/cowboydtf-dtf-vs-uv-silent.mp4` | Same picture, no audio |
| `output/cowboydtf-dtf-vs-uv-sfx.wav` | Its sound track on its own |
| `output/cowboydtf-thanksgiving.mp4` | "Thanksgiving designs, ready to press." — seasonal reel, 16 s, with music and sound |
| `output/cowboydtf-thanksgiving-silent.mp4` | Same picture, no audio |
| `output/cowboydtf-thanksgiving-sfx.wav` | Its sound track on its own |
| `output/cowboydtf-black-friday.mp4` | Black Friday special — 30% off with code COWBOY30, 15 s, with music and sound |
| `output/cowboydtf-black-friday-silent.mp4` | Same picture, no audio |
| `output/cowboydtf-black-friday-sfx.wav` | Its sound track on its own |
| `output/cowboydtf-black-friday-first-order.mp4` | Black Friday, neon colours — 30% off your first order with code COWBOY30, 15 s, with music and sound |
| `output/cowboydtf-black-friday-first-order-silent.mp4` | Same picture, no audio |
| `output/cowboydtf-black-friday-first-order-sfx.wav` | Its sound track on its own |
| `output/cowboydtf-christmas.mp4` | Christmas reel made in Blender — map of the pickup address, overnight & 2nd Day Air shipping, Jimmy the mascot, 20.4 s, with music |
| `output/cowboydtf-christmas-silent.mp4` | Same picture, no audio |
| `output/cowboydtf-christmas-sfx.wav` | Its sound track on its own |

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

## "Thanksgiving designs, ready to press." — seasonal reel (16 s)

A Thanksgiving follow-up to the store-opening Short, in the same language
(bold condensed headlines, a sheet of transfers with a curling corner, the
designs on shirts) on a warm autumn stage with falling leaves. Headlines stay
between 270 px from the top and 1310 px, clear of the Reels interface.

| Time | Shot | File |
|---|---|---|
| 0–4 s | Hook — "Thanksgiving designs, ready to press." Six designs pop onto a transfer sheet | `src/scenes/tg-sheet.js` |
| 4–8 s | "Press. Peel. Give thanks." Film lands, the platen clamps (hot peel, 6–8 s), the film peels off | `src/scenes/tg-press.js` |
| 8–11.5 s | "For family feasts. Friendsgiving. Turkey trots." Three finished garments | `src/scenes/tg-lineup.js` |
| 11.5–16 s | "Happy Thanksgiving from all of us at Cowboy DTF", logo and web address | `src/scenes/tg-card.js` |

The six Thanksgiving designs, the garments and the leaves are original sample
art drawn in `src/lib/thanks-art.js`; the film, leaf and paper pieces shared by
the four shots are in `src/lib/autumn.js`. The sound track
(`scripts/audio_thanks.py`) is a synthesised plucked-string tune at 120 BPM with
effects timed to the picture — no samples, no licensed music.

## "Black Friday special" — 30% off, code COWBOY30 (15 s)

| Time | Shot | File |
|---|---|---|
| 0–3.5 s | Hook — gold 3D "30% OFF" slams in under "BLACK FRIDAY", confetti | `src/scenes/bf-hook.js` |
| 3.5–7.5 s | "Press. Peel. Save 30%." — the offer is heat-pressed onto a black tee | `src/scenes/tg-press.js` (with options) |
| 7.5–11 s | "Use code" — a coupon ticket types out COWBOY30 and locks in | `src/scenes/bf-code.js` |
| 11–15 s | Logo end card with the code, "30% off · cowboydtf.com", "Black Friday · Nov 27" | `src/scenes/bf-card.js` |

The offer artwork, confetti and coupon are drawn in `src/lib/bf-art.js`. The 3D
lettering uses Anton converted to a three.js typeface
(`assets/fonts/anton-typeface.json`, made by `scripts/make-typeface.mjs`). The
sound track (`scripts/audio_bf.py`) is synthesised: a 120 BPM beat in D minor
with hits on the slam, the press, the typing and a register ring on the code.
The discount (30% off, code COWBOY30, Black Friday Nov 27) is as given by the
shop owner.

### Neon version — "30% off your first order"

The same four shots in a second colour theme: midnight violet with hot pink,
electric cyan and chrome 3D lettering, a white tee, a pink coupon and a
lilac-white end card. The wording says the code is for the first order
("Your first order · code COWBOY30", "On your first order",
"First order · Black Friday", "30% off your first order."). Colours and wording
for both versions live in `src/lib/bf-themes.js` (`GOLD` and `NEON`); render it
with `--reel bf2`. Its sound track is the same arrangement moved up three
semitones: `python3 scripts/audio_bf.py output/cowboydtf-black-friday-first-order-sfx.wav --key 3`.

## Christmas reel — made in Blender (20.4 s)

Rendered with Blender 5.3 (EEVEE) from Python: `scripts/xmas/`. Every set,
material, camera move and text card is built by the scripts; Jimmy, the
mascot, is the site's own artwork (`assets/brand/jimmy-tshirt.png`) and the
logo is `assets/brand/logo-full.png`.

| Time | Shot | File |
|---|---|---|
| 0–4.8 s | "Merry Christmas from Cowboy DTF" — Jimmy pops up in the snow by a decorated tree and presents | `scripts/xmas/xmas_shots.py` (`shot_a`), set in `xmas_set.py` |
| 4.8–9.6 s | "Local pickup in Arlington, TX" — Texas with lights on its border, a dive to Dallas–Fort Worth, the pin drops on the shop, address card | `xmas_maps.py` (`shot_b`) |
| 9.6–14.4 s | "Can't pick up? We ship fast" — US map, shipments fly out of Arlington, OVERNIGHT and 2ND DAY AIR | `xmas_maps.py` (`shot_c`) |
| 14.4–20.4 s | End card: Merry Christmas, logo, cowboydtf.com, services, address, Jimmy | `xmas_shots.py` (`shot_d`) |

The map uses Census boundaries from the `us-atlas` package
(`scripts/xmas/make_map_data.mjs` writes `assets/xmas/map.json`). It is a
stylised county-scale map: the pin marks the shop's area of north-east
Arlington between Fort Worth and Dallas, and the exact address is on the card.
The sound track (`scripts/xmas/audio_xmas.py`) is a synthesised sleigh-bell
waltz of "We Wish You a Merry Christmas" (traditional, public domain).

Rendering needs Blender's Python module (Python 3.13: `pip install bpy==5.3.1`)
and, without a GPU, Mesa's software OpenGL (`libegl1 libegl-mesa0
libgl1-mesa-dri`) with `EGL_PLATFORM=surfaceless`:

```bash
EGL_PLATFORM=surfaceless python scripts/xmas/render_xmas.py --shot A --still 60 --scale 0.5 --samples 4   # test frame
EGL_PLATFORM=surfaceless python scripts/xmas/render_xmas.py --shot all                                   # frames -> .frames-xmas/
python3 scripts/xmas/audio_xmas.py                                                                      # sound track
ffmpeg -framerate 30 -start_number 1 -i .frames-xmas/f_%05d.png -i output/cowboydtf-christmas-sfx.wav \
  -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 256k -shortest -movflags +faststart output/cowboydtf-christmas.mp4
```

On a 4-core machine without a GPU a full-quality frame takes about 15 s.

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
`npm run audio:uv`; its frames go to `.frames-uv/`. For the Thanksgiving reel
use `--reel thanks` and `npm run audio:thanks`; its frames go to
`.frames-thanks/`. For Black Friday use `--reel bf` and `npm run audio:bf`
(frames in `.frames-bf/`); for the neon first-order version `--reel bf2` and
`npm run audio:bf2` (frames in `.frames-bf2/`). `node scripts/render.mjs --designs sheet.png --art sheet`
exports the Thanksgiving design sheet as a flat image.

To change wording, edit the `drawOverlay` function of the scene; timings are in
seconds from the start of that scene. A single scene can be re-rendered with
`--from <frame> --to <frame>` (30 frames per second).

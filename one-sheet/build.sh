#!/usr/bin/env bash
# build.sh [draft]   Renders the whole film. Safe to stop and restart: finished frames are kept.
set -euo pipefail
cd "$(dirname "$0")"; PY="${PY:-python3}"; export ONESHEET_BUILD="${ONESHEET_BUILD:-$PWD/build}"; B="$ONESHEET_BUILD"; mkdir -p "$B/garment" output
[ -f "$B/tex/warp_475.png" ] || "$PY" art/designs.py "$B/tex" 3,1.08,0.5
for v in hang0 hang1 hang2 platen hang0_x hang0_y hang0_z; do [ -f "$B/garment/$v.npz" ] || "$PY" blender/garment.py "$B/garment" $v .34 100; done
"$PY" audio/score.py "$B/score.wav"
if [ "${1:-}" = draft ]; then
  O="--step 2 --scale 34 --spp 5 --out $B/draft"
  "$PY" blender/s12.py --frames 0-268,880-898 $O; "$PY" blender/s3.py --frames 270-418 $O; "$PY" blender/s4.py --frames 420-598 $O; "$PY" blender/s5.py --frames 600-748 $O
  "$PY" post/finish.py "$B/draft" "$B/score.wav" output/draft.mp4 --fps 30 --size 720x1280 --crf 20
else
  # four renders side by side use the CPU far better than one; JOBS=n to change
  printf '%s\n' "s12 0/4" "s3 0/2" "s4 0/2" "s5 0/2" "s12 2/4" "s12 1/4" "s3 1/2" "s4 1/2" "s5 1/2" "s12 3/4" | xargs -P "${JOBS:-4}" -L 1 bash -c '"$0" -u blender/$2.py --part $3 --threads 2 --out "$1/frames"' "$PY" "$B"
  "$PY" post/finish.py "$B/frames" "$B/score.wav" output/Cowboy-DTF-One-Sheet.mp4
  "$PY" blender/cover.py --out "$B/cover"; "$PY" post/cover.py "$B/cover/cover.exr" output/Cowboy-DTF-One-Sheet-Cover.jpg
fi

#!/usr/bin/env bash
# Renders frames FIRST..LAST of the Christmas reel in batches, each batch in a
# fresh Blender process, skipping frames that already exist and retrying a
# batch if Blender crashes (seen with long runs on software OpenGL).
#   scripts/xmas/render_batches.sh FIRST LAST [BATCH] [PYTHON]
set -u
FIRST=$1; LAST=$2; BATCH=${3:-12}; PY=${4:-python}
DIR=$(cd "$(dirname "$0")" && pwd)
export EGL_PLATFORM=${EGL_PLATFORM:-surfaceless}
shot_of() { local f=$1; if ((f <= 144)); then echo A; elif ((f <= 288)); then echo B; elif ((f <= 432)); then echo C; else echo D; fi; }
for ((s = FIRST; s <= LAST; s += BATCH)); do
  e=$((s + BATCH - 1)); ((e > LAST)) && e=$LAST
  shots=$(for ((f = s; f <= e; f++)); do shot_of $f; done | sort -u | tr -d '\n')
  for attempt in 1 2 3 4; do
    "$PY" "$DIR/render_xmas.py" --shot "$shots" --range "$s-$e" --skip-existing --samples 8 && break
    echo "[batch] $s-$e crashed (attempt $attempt), retrying" >&2
  done
done
echo "[batch] done $FIRST-$LAST"

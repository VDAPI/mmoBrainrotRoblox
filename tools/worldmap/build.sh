#!/usr/bin/env bash
# The world's ground as a raster in <dir>/ground.bin (tools/worldmap/raster.luau, four bands side by side) and the
# things standing on it in <dir>/things.json (tools/worldmap/things.luau). bash tools/worldmap/build.sh <dir> [step]
set -euo pipefail
cd "$(dirname "$0")/../.."
DIR="$1"; STEP="${2:-4}"
# the ground read, world studs: every land with its mountains, inside Data/WorldPicture.FRAME (past it paint.py has the
# sea). Room for the lands planned on 2026-12-25 (oldwood in the west, emberlands in the east up to x 4100)
X0=-3104; Z0=-5600; W=7520; H=9600
COLS=$((W / STEP)); ROWS=$((H / STEP)); JOBS=4; PART=$(((ROWS + JOBS * 6 - 1) / (JOBS * 6)))
mkdir -p "$DIR"
seq 0 $((JOBS * 6 - 1)) | xargs -P "$JOBS" -I{} sh -c \
  "f=\$(({} * $PART)); [ \$f -lt $ROWS ] && lune run tools/worldmap/raster.luau '$DIR'/band_\$(printf %02d {}).bin $X0 $Z0 $COLS $ROWS $STEP \$f $PART || true"
lune run tools/worldmap/things.luau "$DIR/things.json"
echo "$X0 $Z0 $COLS $ROWS $STEP" > "$DIR/frame.txt"

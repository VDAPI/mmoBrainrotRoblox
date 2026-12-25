#!/usr/bin/env bash
# The world's ground as a raster in <dir>/ground.bin (tools/worldmap/raster.luau, four bands side by side) and the
# things standing on it in <dir>/things.json (tools/worldmap/things.luau). bash tools/worldmap/build.sh <dir> [step]
set -euo pipefail
cd "$(dirname "$0")/../.."
DIR="$1"; STEP="${2:-4}"
# the frame of the map, world studs (kept in step with Data/WorldMapArt.FRAME)
X0=-1720; Z0=-5600; W=4736; H=9600
COLS=$((W / STEP)); ROWS=$((H / STEP)); JOBS=4; PART=$(((ROWS + JOBS * 6 - 1) / (JOBS * 6)))
mkdir -p "$DIR"
seq 0 $((JOBS * 6 - 1)) | xargs -P "$JOBS" -I{} sh -c \
  "f=\$(({} * $PART)); [ \$f -lt $ROWS ] && lune run tools/worldmap/raster.luau '$DIR'/band_\$(printf %02d {}).bin $X0 $Z0 $COLS $ROWS $STEP \$f $PART || true"
lune run tools/worldmap/things.luau "$DIR/things.json"
echo "$X0 $Z0 $COLS $ROWS $STEP" > "$DIR/frame.txt"

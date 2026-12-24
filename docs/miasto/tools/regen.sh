#!/usr/bin/env bash
# R06: the whole city export: plan -> city.luau + models.luau + test vectors, the street lamps, formatting.
# R13: the street furniture keeps off the lamps (placed first) and the lamps then keep off it (they stay put).
set -euo pipefail
cd "$(dirname "$0")"
python3 export.py
cd ../../..
stylua src/shared/Data/Town tests/fixtures/cityHeights.luau
lune run tools/town_lamps.luau
lune run tools/town_furniture.luau
lune run tools/town_lamps.luau
lune run tools/town_edges.luau # R30: last, off the lamps and the furniture
lune run tools/town_slopes.luau # R31: the slopes' boulders and bushes, off everything else
stylua src/shared/Data/Town

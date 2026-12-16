#!/usr/bin/env bash
# R06: the whole city export: plan -> city.luau + models.luau + test vectors, the street lamps, formatting.
set -euo pipefail
cd "$(dirname "$0")"
python3 export.py
cd ../../..
stylua src/shared/Data/Town tests/fixtures/cityHeights.luau
lune run tools/town_lamps.luau
stylua src/shared/Data/Town

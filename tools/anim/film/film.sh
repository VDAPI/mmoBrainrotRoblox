#!/usr/bin/env bash
# Films skill motions (dump.luau -> render.py). Usage from the repo root:
#   bash tools/anim/film/film.sh OUT_DIR [--no-mp4] [--label L] -- id ... id=art/zespol/animacje/<skill>/vN.luau ...
# Needs lune and python bpy (pip install bpy; apt libegl1 libgl1-mesa-dri ffmpeg). Templates: $VT_TEMPLATES or
# /mnt/project-files/stroje-warstwowe/szablony (BlockyCharacter.fbx for body B's head).
set -euo pipefail
out="$1"; shift
opts=()
while [ $# -gt 0 ] && [ "$1" != "--" ]; do opts+=("$1"); shift; done
[ $# -gt 0 ] && shift
mkdir -p "$out"
json="$(mktemp --suffix .json)"
lune run tools/anim/film/dump.luau "$json" 30 "$@"
python3 -I tools/anim/film/render.py --film "$json" --templates "${VT_TEMPLATES:-/mnt/project-files/stroje-warstwowe/szablony}" \
	--out "$out" "${opts[@]}" 2>&1 | grep -E "^filmed|Error|Traceback|File \"" || true
rm -f "$json"

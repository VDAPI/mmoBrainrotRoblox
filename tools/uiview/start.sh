#!/usr/bin/env bash
# Starts a preview: start.sh <dir> <w> <h> [touch] [class]. First run: also makes api.json, fonts.json and images.json in /tmp.
cd "$(dirname "$0")/../.." || exit 1
[ -f globalTypes.d.luau ] || curl -sfL -o globalTypes.d.luau https://raw.githubusercontent.com/JohnnyMorganz/luau-lsp/main/scripts/globalTypes.d.luau
[ -f /tmp/api.json ] || python3 tools/uiview/api.py globalTypes.d.luau /tmp/api.json
[ -f /tmp/fonts.json ] || python3 tools/uiview/fonts.py art/zespol/hud/_kit/fonts /tmp/fonts.json
[ -f /tmp/images.json ] || python3 tools/uiview/images.py /tmp/images.json
d=$1
pkill -f "serve.luau $d "
mkdir -p "$d" && rm -f "$d"/log "$d"/done "$d"/cmd.luau
nohup lune run tools/uiview/serve.luau "$d" "$2" "$3" "${4:-mouse}" "${5:-Warrior}" > "$d/log" 2>&1 &
for _ in $(seq 110); do sleep 1; grep -q ^ready "$d/log" && break; done
tail -1 "$d/log"

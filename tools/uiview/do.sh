#!/usr/bin/env bash
# Runs a script (stdin) in the running preview <dir> and paints the pictures it made: do.sh <dir> < script.luau
d=$1; rm -f "$d/done"; n=$(wc -l < "$d/log"); touch "$d/mark"; cat > "$d/cmd.tmp"; mv "$d/cmd.tmp" "$d/cmd.luau"
for _ in $(seq 1 1100); do [ -f "$d/done" ] && break; sleep 0.1; done
tail -n +$((n + 1)) "$d/log" | cut -c1-600
new=$(find "$d" -name '*.json' -newer "$d/mark")
[ -n "$new" ] && node "$(dirname "$0")/paint.mjs" "${UIVIEW_IMAGES:-/tmp/images.json}" $new

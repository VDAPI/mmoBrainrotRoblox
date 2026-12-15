#!/usr/bin/env bash
# HUD R02 (F0c): renders an SVG or an HTML page on a transparent background to PNG with headless Chrome (the cloud has
# no rsvg-convert). Usage: render_svg.sh <in.svg|in.html> <out.png> [width=1024] [height=width]
# An SVG is wrapped in a page with no margin; an HTML page must set `background: transparent` itself.
set -euo pipefail
IN=$(readlink -f "$1"); OUT=$(readlink -f "$2" 2>/dev/null || echo "$2"); W=${3:-1024}; H=${4:-$W}
CHROME=$(command -v google-chrome || command -v chromium || command -v chromium-browser || true)
[ -n "$CHROME" ] || { echo "render_svg.sh: no google-chrome / chromium in PATH" >&2; exit 1; }
PAGE="$IN"
TMP=""
if [[ "$IN" == *.svg ]]; then
	TMP=$(mktemp --suffix=.html)
	printf '<!doctype html><html><head><style>html,body{margin:0;padding:0;background:transparent;overflow:hidden}img{display:block;width:%spx;height:%spx}</style></head><body><img src="file://%s"></body></html>' "$W" "$H" "$IN" >"$TMP"
	PAGE="$TMP"
fi
"$CHROME" --headless=new --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
	--default-background-color=00000000 --allow-file-access-from-files --virtual-time-budget=3000 \
	--screenshot="$OUT" --window-size="$W,$H" "file://$PAGE" >/dev/null 2>&1
[ -n "$TMP" ] && rm -f "$TMP"
[ -f "$OUT" ] || { echo "render_svg.sh: no output for $IN" >&2; exit 1; }
echo "ok $OUT"

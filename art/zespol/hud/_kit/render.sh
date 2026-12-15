#!/bin/bash
# Użycie: render.sh plik.html wyjście.png [szer=1280] [wys=720] [rodzina=A|B|C|ALL]
# ALL → wyjście_A.png, wyjście_B.png, wyjście_C.png. Strona musi zmieścić się w oknie (bez przewijania).
IN=$(readlink -f "$1"); OUT="$2"; W=${3:-1280}; H=${4:-720}; R=${5:-A}
shot(){ google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
  --virtual-time-budget=3000 --screenshot="$2" --window-size=$W,$H "file://$IN?r=$1" >/dev/null 2>&1 && echo "ok $2"; }
if [ "$R" = ALL ]; then for x in A B C; do shot $x "${OUT%.png}_$x.png"; done; else shot $R "$OUT"; fi

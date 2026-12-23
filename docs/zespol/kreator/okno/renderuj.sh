#!/bin/bash
# Screenshots of the creator mock-up and each one's self-check: renderuj.sh [OUT_DIR]
cd "$(dirname "$0")" || exit 1
OUT=${1:-/mnt/project-files/zespol/kreator/R01/okno}; mkdir -p "$OUT"
CH="google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --allow-file-access-from-files --virtual-time-budget=4000 --disable-background-networking --disable-component-update"
while read -r name q; do
  s="1920,1080" k=1; [[ $q == *d=tel* ]] && s="998,461" k=1.6914
  u="file://$PWD/makieta.html?$q"
  $CH --user-data-dir="$(mktemp -d)" --force-device-scale-factor=$k --window-size=$s --screenshot="$OUT/$name.png" "$u" >/dev/null 2>&1
  echo "$name: $($CH --user-data-dir="$(mktemp -d)" --window-size=$s --dump-dom "$u" 2>/dev/null | grep -o 'data-check="[^"]*"')"
done <<< "okno_pc_wlosy d=pc&t=wlosy
okno_pc_twarz d=pc&t=twarz
okno_pc_zarost d=pc&t=zarost
okno_pc_sylwetka d=pc&t=sylwetka
okno_telefon_wlosy d=tel&t=wlosy
okno_pc_w_grze d=pc&t=wlosy&o=gra
okno_telefon_twarz d=tel&t=twarz
okno_telefon_zarost d=tel&t=zarost
okno_telefon_sylwetka d=tel&t=sylwetka"

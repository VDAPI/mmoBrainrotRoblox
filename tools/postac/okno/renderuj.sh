#!/bin/bash
# Renders the wardrobe mock-ups and prints each one's self-check: renderuj.sh [OUT_DIR] [grep filter].
# First: render_postaci.py RENDERS_DIR, the same with --light into RENDERS_DIR/L, render_wilk.py RENDERS_DIR/W, then python3 obrazki.py RENDERS_DIR. Last: python3 plansza.py OUT_DIR.
cd "$(dirname "$0")" || exit 1
OUT=${1:-/mnt/project-files/zespol/postac/okno-R03}; mkdir -p "$OUT/en"
CH="google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --allow-file-access-from-files --virtual-time-budget=4000 --disable-background-networking --disable-component-update"
one() { # device page lang
  local f="$OUT/$([ "$3" = en ] && echo en/)$1_$2.png" d=$1 s="1920,1080" k=1
  case $1 in tel) s="998,461" k=1.6914;; tab) s="1210,907" k=0.8463;; pc1280) k=0.66667;; esac
  local u="file://$PWD/makieta.html?d=$d&t=$2&l=$3" p; p=$(mktemp -d)
  $CH --user-data-dir=$p --force-device-scale-factor=$k --window-size=$s --screenshot="$f" "$u" >/dev/null 2>&1
  echo "$1 $2 $3: $($CH --user-data-dir=$p --window-size=$s --dump-dom "$u" 2>/dev/null | grep -o 'data-\(check\|num\)="[^"]*"' | tr '\n' ' ')"
  rm -rf "$p"
}
export -f one; export OUT CH
{ for l in pl en; do for t in stroj efekty swiatla zwierzaki wierzchowce tytuly ramki gesty; do echo pc $t $l; echo tel $t $l; done; echo tel zestawy $l; done; for t in stroj swiatla zwierzaki; do echo pc1280 $t pl; done; echo pc1280 stroj en; echo tab stroj pl; echo tab wierzchowce pl; } |
  grep -E "${2:-.}" | xargs -P 4 -L 1 bash -c 'one "$@"' _ | sort

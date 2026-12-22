#!/bin/bash
# Renders the wardrobe mock-ups and prints each one's self-check: renderuj.sh [OUT_DIR]. First: python3 wytnij.py
cd "$(dirname "$0")" || exit 1
OUT=${1:-/mnt/project-files/zespol/postac/okno-R01}; mkdir -p "$OUT/en"
CH="google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --allow-file-access-from-files --virtual-time-budget=4000 --disable-background-networking --disable-component-update"
one() { # variant device page lang
  local f="$OUT/$([ "$4" = en ] && echo en/)$1_$2_$3.png" u="file://$PWD/makieta.html?v=$1&d=$2&t=$3&l=$4" s="1920,1080" k=1
  [ "$2" = tel ] && s="998,461" k=1.6914
  [ "$4" = pl ] && u="$u&n=1"
  $CH --user-data-dir=$(mktemp -d) --force-device-scale-factor=$k --window-size=$s --screenshot="$f" "$u" >/dev/null 2>&1
  echo "$1 $2 $3 $4: $($CH --user-data-dir=$(mktemp -d) --window-size=$s --dump-dom "$u" 2>/dev/null | grep -o 'data-check="[^"]*"' | head -1)"
}
export -f one; export OUT CH
for l in pl en; do for v in A B; do for d in pc tel; do for t in stroj zwierzaki wierzchowce; do echo $v $d $t $l; done; done; done; echo A pc swiatla $l; done |
  grep -E "${2:-.}" | xargs -P 6 -L 1 bash -c 'one "$@"' _ | sort

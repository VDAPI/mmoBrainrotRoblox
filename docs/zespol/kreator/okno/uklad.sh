#!/bin/bash
# Pictures of the window as the game's code places it (Logic/LookLayout), PC, in game and phone: uklad.sh [OUT_DIR ["pc_outfit ..." [CLASS [NUMBER]]]]
cd "$(dirname "$0")/../../../.." || exit 1
OUT=${1:-/mnt/project-files/zespol/kreator/R02/okno}; mkdir -p "$OUT"
PLACES=$(mktemp --suffix=.js)
lune run docs/zespol/kreator/okno/uklad.luau "$PLACES" || exit 1
CH="google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --allow-file-access-from-files --virtual-time-budget=4000 --disable-background-networking --disable-component-update"
for c in ${2:-pc_outfit tel_outfit pc_hair pc_face pc_beard pc_body gra_hair tel_hair tel_face tel_beard tel_body}; do
  s="1920,1080" k=1; [[ $c == tel_* ]] && s="998,461" k=1.6914
  $CH --user-data-dir="$(mktemp -d)" --force-device-scale-factor=$k --window-size=$s --screenshot="$OUT/$c.png" \
    "file://$PWD/docs/zespol/kreator/okno/uklad.html?o=${c%_*}&t=${c#*_}&u=file://$PLACES&k=${3:-Warrior}&n=${4:-1}" >/dev/null 2>&1
done
rm -f "$PLACES"

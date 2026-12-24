#!/usr/bin/env bash
# The frames of plansza.py: every reworked trail in every mode, <id>_<mode or variant>.json in OUT_DIR.
#   bash tools/postac/slady/klatki.sh OUT_DIR
set -e
cd "$(dirname "$0")/../../.."
mkdir -p "$1"
while read -r id variant; do
	for mode in nowy stary niska garderoba; do
		lune run tools/postac/slady/klatki.luau "$1/${id}_$mode.json" "$id" "$mode" 3.2 0.13 6
	done
	lune run tools/postac/slady/klatki.luau "$1/${id}_$variant.json" "$id" nowy 3.2 0.13 6 60 "$variant"
done <<LIST
trail_s2_pawprints samotny
trail_s1_aurora wstegi
trail_s2_aurora nisko
trail_spark same
trail_s1_snowdrift boczny
trail_vip_thaw plaski
trail_mist plaski
LIST
# the long gust of the Blizzard torn off, and its third sketch (plansza.py)
lune run tools/postac/slady/klatki.luau "$1/trail_s1_snowdrift_zerwanie.json" trail_s1_snowdrift nowy 3.73 0.12 6
lune run tools/postac/slady/klatki.luau "$1/trail_s1_snowdrift_przyziemny.json" trail_s1_snowdrift nowy 3.2 0.13 6 60 przyziemny

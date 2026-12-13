#!/bin/bash
source "${MG_VENV:-/tmp/bpyenv}/bin/activate"
cd "$(dirname "$0")"
run() { python $1 $2 > ${MG_OUT:-/tmp/mg/build}/log_$2.log 2>&1; echo "$2 $(grep -c glb ${MG_OUT:-/tmp/mg/build}/log_$2.log)"; }
export -f run
{
echo "kit_horse.py herald"
for n in dragonslayer meadow gladiator raven dapple; do echo "kits_horse.py $n"; done
for n in cinder lion_sun lion_war lion_desert; do echo "kits_lion.py $n"; done
for n in warg_bone warg_raider warg_frost warg_shadow; do echo "kits_warg.py $n"; done
for n in shade spring lantern stag_moon; do echo "kits_deer.py $n"; done
for n in s1_frost drake_rider drake_obsidian drake_storm; do echo "kits_drake.py $n"; done
for n in ivory griffin_sky griffin_gold griffin_wild; do echo "kits_griffin.py $n"; done
} | xargs -P 4 -L 1 bash -c 'run "$0" "$1"'

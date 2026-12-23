#!/usr/bin/env bash
# Films the bosses' motions (dump.luau -> render.py, two processes). From the repo root:
#   bash tools/anim/bossfilm/film.sh OUT [--no-mp4] [--size 480] -- grimrok grimrok:sweep grimrok:sweep=path/v1.luau ...
# Prints the measures of every motion (also in OUT/pomiary.txt). See README.md.
set -euo pipefail
command -v lune >/dev/null || export PATH="/opt/vt/bin:$PATH"
out="${1:?film.sh OUT [--no-mp4] -- boss[:what[=file.luau]] ...}"; shift
opts=()
while [ $# -gt 0 ] && [ "$1" != "--" ]; do opts+=("$1"); shift; done
[ $# -gt 0 ] && shift
[ $# -gt 0 ] || { echo "nothing to film: give boss[:what[=file.luau]] after --" >&2; exit 2; }
mkdir -p "$out"
json="$(mktemp --suffix .json)"
trap 'rm -f "$json"' EXIT
lune run tools/anim/bossfilm/dump.luau "$json" "$@" | tee "$out/pomiary.txt"
pids=()
for part in 0/2 1/2; do
	python3 -I tools/anim/bossfilm/render.py --film "$json" --out "$out" --part "$part" ${opts[@]+"${opts[@]}"} \
		> >(grep -E '^filmed|Traceback|File "|[A-Za-z]Error:' || true) &
	pids+=($!)
done
status=0
for p in "${pids[@]}"; do wait "$p" || status=1; done
exit $status

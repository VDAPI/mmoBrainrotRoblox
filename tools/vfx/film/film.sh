#!/usr/bin/env bash
# Films skill effects with the game's own effect code (README.md). From the repo root:
#   bash tools/vfx/film/film.sh OUT [--dist N] [--hits N] [--rank N] [--weapon type] [--ally] [--low] [--night]
#        [--el fire|ice|lightning|poison|arcane|none] [--party N]
#        [--extras] [--full] [--motion file.luau] [--window] [--no-mp4] [--label L] [--keep] -- id [id...]
set -uo pipefail
cd "$(dirname "$0")/../../.."
[ $# -gt 0 ] || { sed -n 2,6p tools/vfx/film/film.sh; exit 2; }
out="$1"; shift
sim=(); ren=(); keep=""
while [ $# -gt 0 ] && [ "$1" != "--" ]; do
	case "$1" in
		--dist|--hits|--rank|--weapon|--motion|--seed|--el|--party) sim+=("$1" "$2"); shift ;;
		--low|--extras|--ally|--full) sim+=("$1") ;;
		--window) sim+=("$1"); ren+=(--size 675x425 --no-mp4) ;;
		--label|--size) ren+=("$1" "$2"); shift ;;
		--night|--no-mp4) ren+=("$1") ;;
		--keep) keep=1 ;;
		*) echo "nieznana opcja $1" >&2; exit 2 ;;
	esac
	shift
done
[ $# -gt 0 ] && shift
[ $# -gt 0 ] || { echo "brak identyfikatorów umiejętności" >&2; exit 2; }
mkdir -p "$out"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
status=0
lune run tools/vfx/skillfx_index.luau || status=1 # the list of skills with a file of their own (Data/SkillFx)
for id in "$@"; do
	lune run tools/vfx/film/dump.luau "$tmp" "${sim[@]}" -- "$id" || status=1
done
VFX_REC="$tmp" node tools/vfx/film/render.mjs "$out" "${ren[@]}" -- "$@" || status=1
[ -n "$keep" ] && cp "$tmp"/*.rec.json "$out"/ 2>/dev/null
exit $status

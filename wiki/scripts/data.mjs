// npm run data: regenerates wiki/src/data with the game's exporter (lune run tools/wikidump.luau) and the map SVGs in
// wiki/public/img/maps (lune run tools/wikimap.luau, S37), both run from the repository root. Extra arguments go to
// both tools (e.g. npm run data -- --check). S40: then npm run icons. 2026-12-09: and the relief pictures under the
// region maps (scripts/map-relief.mjs); both skipped with --check.
import { spawnSync } from "node:child_process";
import { runLune } from "./lib/run.mjs";

const extra = process.argv.slice(2);
for (const tool of ["tools/wikidump.luau", "tools/wikimap.luau"]) {
  runLune(tool, tool.endsWith("wikimap.luau") ? extra.filter((a) => a === "--check") : extra);
}
if (!extra.includes("--check")) {
  // 2026-12-09: relief pictures of the region maps (Logic/MapRelief, like the game's world map)
  // S40: item icons from the S35 atlases (no atlases = empty manifest, glyphs)
  // 2026-12-27: pictures of cosmetics, skills and tree nodes from the interface atlases
  for (const script of ["scripts/map-relief.mjs", "scripts/item-icons.mjs", "scripts/ui-icons.mjs"]) {
    const run = spawnSync(process.execPath, [script], { stdio: "inherit" });
    if (run.status !== 0) process.exit(run.status ?? 1);
  }
}

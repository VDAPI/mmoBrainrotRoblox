// npm run data step (2026-12-09): relief pictures under the region maps. The reshaped regions end at a free outline
// (Logic/MapRim), not at a square, and the game's world map draws them as a relief of the land (Logic/MapRelief);
// tools/wikirelief.luau renders the same picture as raw RGBA into a temporary folder and this script writes
// public/img/maps/<map>-relief.webp with sharp. The region SVGs (tools/wikimap.luau) lay them under their vector
// layers with <image href="/img/maps/<map>-relief.webp">. Pictures of maps that no longer have one are deleted.
// Arguments go to the Lune tool (--size 1024, --only meadows,ashen).
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import sharp from "sharp";
import { root, runLune } from "./lib/run.mjs";

const OUT = join(root, "wiki", "public", "img", "maps");
const QUALITY = 78; // WebP: 60–90 KB a map at 1024 px, the relief's light and grain intact
const args = process.argv.slice(2);

const tmp = mkdtempSync(join(tmpdir(), "vw-relief-"));
try {
  runLune("tools/wikirelief.luau", ["--out", tmp, ...args]);
  const manifest = JSON.parse(readFileSync(join(tmp, "manifest.json"), "utf8"));
  mkdirSync(OUT, { recursive: true });
  const written = new Set();
  for (const id of Object.keys(manifest).sort()) {
    const { size } = manifest[id];
    const file = join(OUT, `${id}-relief.webp`);
    await sharp(readFileSync(join(tmp, `${id}.rgba`)), { raw: { width: size, height: size, channels: 4 } })
      .removeAlpha()
      .webp({ quality: QUALITY, effort: 6 })
      .toFile(file);
    written.add(`${id}-relief.webp`);
    console.log(`map-relief: ${id}-relief.webp ${size} px, ${(statSync(file).size / 1024).toFixed(0)} KB`);
  }
  if (!args.includes("--only") && existsSync(OUT)) {
    for (const name of readdirSync(OUT)) {
      if (name.endsWith("-relief.webp") && !written.has(name)) {
        rmSync(join(OUT, name));
        console.log(`map-relief: removed ${name}`);
      }
    }
  }
} finally {
  rmSync(tmp, { recursive: true, force: true });
}

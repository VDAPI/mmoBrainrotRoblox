// The game's interface pictures on the wiki (2026-12-27): crops the published cells of the interface atlases
// (art/ui/ui_<atlas>_<n>.png, places in art/ui/ui_art.json) into public/img/ui/<kind>/<id>-128.webp and -64.webp and
// writes src/generated/ui-icons.json ({ "<kind>/<id>": hash }). Kinds: cosmetic (outfits, mount armours, auras, pets,
// frames...: pictures of the models), map (symbols of the world map), pass (premium passes and services), look (a class's own clothes), emblem (the class signs), skill, node (skill trees). portrait: the painted class
// portraits of art/ui/single for a class without the owner's larger one (squares, 320 and 512 px). Only ids found in src/data, so nothing hidden leaks.
// A remade look has a cell `<id>_b`: it wins, like in the game (Logic/UiArt.remade). Runs at the end of `npm run data`.
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import sharp from "sharp";
import { root } from "./lib/run.mjs";

const CELL = 128;
const GRID = 8;
const WIKI = join(root, "wiki");
const ART = join(root, "art", "ui");
const OUT = join(WIKI, "public", "img", "ui");
const MANIFEST = join(WIKI, "src", "generated", "ui-icons.json");

const read = (name) => JSON.parse(readFileSync(join(WIKI, "src", "data", `${name}.json`), "utf8"));
const { cells: gameCells, hud, singles } = JSON.parse(readFileSync(join(ART, "ui_art.json"), "utf8"));
// a remade picture that shows only a boot at the edge of the cell: the wiki keeps the first drawing, a whole figure
const KEEP_FIRST = new Set(["trail_vip_thaw"]);
const cells = { ...gameCells, ...hud.cells };
const skills = read("skills");
const nodes = skills.paths.flatMap((p) => p.rows.flatMap((r) => r.nodes)).filter((n) => !n.skill);
const wanted = [
  ...[...new Set([...read("cosmetics").cosmetics, ...read("mounts").skins].map((c) => c.id))].map((id) => ["cosmetic", id, KEEP_FIRST.has(id) ? [`kosmetyki/${id}`] : [`kosmetyki/${id}_b`, `kosmetyki/${id}`]]),
  ...read("classes").classes.map((c) => ["look", c.id, [`kosmetyki/outfit_class_${c.id.toLowerCase()}`]]),
  ...read("classes").classes.map((c) => ["emblem", c.id, [`klasy/class_${c.id.toLowerCase()}`]]),
  ...skills.skills.map((s) => ["skill", s.id, [`umiejetnosci/skill_${s.id}`]]),
  ...nodes.map((n) => ["node", n.id, [`drzewka/node_${n.id}`]]),
  ...read("mechanics").mapCategories.filter((c) => c.art).map((c) => ["map", c.id, [`mapa/${c.art}`, `hudicons/${c.art}`]]),
  ["map", "partyground", ["mapa/mark_skull"]],
  ...read("premium").passes.map((p) => ["pass", p.key, [`sklep/pass_${p.key}`]]),
  ...[["rename", "sklep/rename"], ["lure", "sklep/lure"], ["autoPotion", "sklep/autoPotion"], ["autoGrind", "sklep/autoGrind"], ["gold", "hudicons/coins"]].map(([id, key]) => ["pass", id, [key]]),
];

// The free starting outfits have no cell: whole figures on their own sheets (Data/StarterOutfits: two classes a sheet, a
// row each, the class's own clothes first). Cut to the bust, framed like the cells of the other outfits.
const STARTER = { w: 204, h: 480, bust: 236, classes: ["Warrior", "Mage", "Hunter", "Cleric"] };
const starterText = readFileSync(join(root, "src", "shared", "Data", "StarterOutfits.luau"), "utf8");
const starters = {};
STARTER.classes.forEach((cls, row) => {
  const block = starterText.match(new RegExp(`\\n\\t${cls} = \\{([\\s\\S]*?)\\n\\t\\}`))?.[1] ?? "";
  [...block.matchAll(/cut\("\w+", "(\w+)"/g)].forEach((m, n) => {
    const file = `ui_starters_0${Math.floor(row / 2) + 1}.png`;
    starters[`outfit_start_${m[1]}`] = { file, box: { left: (n + 1) * STARTER.w, top: (row % 2) * STARTER.h, width: STARTER.w, height: STARTER.bust } };
  });
});

const old = existsSync(MANIFEST) ? JSON.parse(readFileSync(MANIFEST, "utf8")) : {};
const files = {};
const keep = new Set();
const missing = [];
let built = 0;
for (const [kind, id, keys] of wanted) {
  const cell = cells[keys.find((k) => cells[k])];
  const starter = kind === "cosmetic" ? starters[id] : undefined;
  if (!cell && !starter) {
    missing.push(`${kind}/${id}`);
    continue;
  }
  const key = `${kind}/${id}`;
  const slot = cell ? cell.i % (GRID * GRID) : 0;
  const sheet = join(ART, cell ? `ui_${cell.atlas}_${String(Math.floor(cell.i / (GRID * GRID)) + 1).padStart(2, "0")}.png` : starter.file);
  const box = cell ? { left: (slot % GRID) * CELL, top: Math.floor(slot / GRID) * CELL, width: CELL, height: CELL } : starter.box;
  const print = cell ? `${cell.atlas}:${cell.i}:${cell.h}` : `${JSON.stringify(starter)}:${statSync(sheet).size}`;
  files[key] = createHash("sha256").update(print).digest("hex").slice(0, 12);
  const outs = [128, 64].map((w) => [w, join(OUT, kind, `${id}-${w}.webp`)]);
  for (const [, file] of outs) keep.add(file);
  if (old[key] === files[key] && outs.every(([, file]) => existsSync(file))) continue;
  mkdirSync(join(OUT, kind), { recursive: true });
  const png = await sharp(sheet).extract(box).png().toBuffer();
  for (const [w, file] of outs) await sharp(png).resize(w, w, { fit: "contain", background: { r: 0, g: 0, b: 0, alpha: 0 } }).webp({ quality: 84, alphaQuality: 90, effort: 6 }).toFile(file);
  built += 1;
}

// Only for a class without the owner's larger picture (npm run art).
const own = JSON.parse(readFileSync(join(WIKI, "src", "generated", "art.json"), "utf8")).entries;
for (const { id } of read("classes").classes) {
  if (own[`portrait/${id}`]) continue;
  const art = singles[`klasy/portrait_${id.toLowerCase()}`];
  if (!art) continue;
  const key = `portrait/${id}`;
  files[key] = art.hash;
  const side = Math.min(art.w, art.h);
  const outs = [320, 512].map((w) => [w, join(OUT, "portrait", `${id}-${w}.webp`)]);
  for (const [, file] of outs) keep.add(file);
  if (old[key] === files[key] && outs.every(([, file]) => existsSync(file))) continue;
  mkdirSync(join(OUT, "portrait"), { recursive: true });
  for (const [w, file] of outs) {
    const top = Math.round((art.h - side) * 0.1);
    await sharp(join(ART, "single", art.file)).extract({ left: 0, top, width: side, height: side }).resize(w, w).webp({ quality: 84, effort: 6 }).toFile(file);
  }
  built += 1;
}

let removed = 0;
let bytes = 0;
for (const dir of existsSync(OUT) ? readdirSync(OUT) : []) {
  for (const name of readdirSync(join(OUT, dir))) {
    const file = join(OUT, dir, name);
    if (keep.has(file)) bytes += statSync(file).size;
    else {
      rmSync(file);
      removed += 1;
    }
  }
}
mkdirSync(dirname(MANIFEST), { recursive: true });
writeFileSync(MANIFEST, `${JSON.stringify(Object.fromEntries(Object.entries(files).sort(([a], [b]) => (a < b ? -1 : 1))), null, 2)}\n`);
console.log(`ui-icons: ${Object.keys(files).length} (built ${built}, removed ${removed}), ${(bytes / 1024 / 1024).toFixed(2)} MB; without a cell: ${missing.join(", ") || "none"}`);

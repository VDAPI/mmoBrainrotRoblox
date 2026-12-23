// Skill effect film, step 2 (README.md): renders the recordings of dump.luau in headless Chromium (film.js) into
// <id>.mp4 (game camera | side), <id>_klatki.png and <id>.json (costs, errors, what was left behind).
//   node tools/vfx/film/render.mjs OUT_DIR [--night] [--no-mp4] [--label L] [--size 640x400] -- id [id...]
import { spawn } from "node:child_process";
import { once } from "node:events";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
let playwright;
for (const name of ["playwright", "/opt/node22/lib/node_modules/playwright"]) {
  try { playwright = require(name); break; } catch { /* the next place */ }
}
if (!playwright) throw new Error("no playwright (preinstalled: /opt/node22/lib/node_modules)");

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ART = path.join(HERE, "../../../art/vfx");
const args = process.argv.slice(2);
const out = args.shift();
const ids = args.splice(args.indexOf("--")).slice(1);
const flag = (n) => args.includes(n);
const value = (n, d) => (flag(n) ? args[args.indexOf(n) + 1] : d);
const [w, h] = value("--size", "640x400").split("x").map(Number);
const night = flag("--night"), mp4 = !flag("--no-mp4"), suffix = value("--label", "") ? "_" + value("--label", "") : "";

const textures = {};
for (const f of fs.readdirSync(ART)) if (f.endsWith(".png")) textures[f] = "data:image/png;base64," + fs.readFileSync(path.join(ART, f)).toString("base64");

const browser = await playwright.chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
let failed = 0;
try {
  const page = await browser.newPage();
  page.on("pageerror", (e) => console.error("page:", e.message));
  await page.setContent("<html><body></body></html>");
  await page.addScriptTag({ path: path.join(HERE, "film.js") });
  await page.evaluate(([W, H, t, n]) => window.setup(W, H, t, n), [w, h, textures, night]);
  for (const id of ids) {
    const file = path.join(process.env.VFX_REC || out, id + ".rec.json");
    if (!fs.existsSync(file)) { failed++; continue; }
    const started = Date.now();
    try {
      await one(page, id, file);
      const r = JSON.parse(fs.readFileSync(path.join(out, id + suffix + ".json")));
      report(r, (Date.now() - started) / 1000);
    } catch (e) {
      failed++;
      console.error(`BŁĄD ${id}: ${e.message}`);
    }
  }
} finally {
  await browser.close();
}
process.exit(failed ? 1 : 0);

async function one(page, id, file) {
  const rec = JSON.parse(fs.readFileSync(file));
  for (const k of ["emits", "clears", "sounds", "shakes", "logs", "unknownTextures", "other", "events", "styles"]) if (!Array.isArray(rec[k])) rec[k] = [];
  if (Array.isArray(rec.trails)) rec.trails = {};
  for (const f of rec.frames) for (const k in f) if (k !== "t" && !Array.isArray(f[k])) f[k] = [];
  for (const f of rec.frames) for (const g of f.figures) if (!Array.isArray(g.weapons)) g.weapons = [];
  for (const g of rec.stage.figures) if (!Array.isArray(g.weapons)) g.weapons = [];
  const base = path.join(out, id + suffix);
  const info = await page.evaluate((r) => window.open_(r), rec);
  let ff = null;
  if (mp4) {
    ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", String(rec.fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-preset", "veryfast", "-movflags", "+faststart", base + ".mp4"], { stdio: ["pipe", "inherit", "inherit"] });
  }
  const STEP = 12;
  for (let i = 0; i < info.frames; i += STEP) {
    const shots = await page.evaluate(([a, b, all]) => window.shoot(a, b, all), [i, Math.min(info.frames, i + STEP), mp4]);
    for (const s of shots) if (!ff.stdin.write(Buffer.from(s, "base64"))) await once(ff.stdin, "drain");
  }
  if (ff) {
    ff.stdin.end();
    const [code] = await once(ff, "close");
    if (code) throw new Error("ffmpeg " + code);
  }
  fs.writeFileSync(base + "_klatki.png", Buffer.from(await page.evaluate(() => window.sheet()), "base64"));
  const p = rec.peak, juice = rec.limits.juice, cast = rec.limits.perCast;
  fs.writeFileSync(base + ".json", JSON.stringify({
    id, typ: rec.type, klasa: rec.class, bron: rec.weapon, odleglosc: rec.dist, niska: rec.low,
    szczyt: { emitery: p.emitters, wiazki: p.beams, swiatla: p.lights, obrazy_na_ziemi: p.ground, czesci: p.parts, czastki: info.peak, czastki_w: info.peakAt },
    budzet_na_rzucenie: { ...cast, wspolny_dodatek: juice },
    czastki_razem: info.emitted, czastki_urwane: info.cut,
    zgaslo_po: rec.seconds, skrocone_z: rec.shortened ?? null, nie_skonczylo_sie: rec.cut === true, zostalo: Array.isArray(rec.left) ? {} : rec.left,
    zdarzenia: rec.events, ruch: rec.motion, dzwieki: rec.sounds, wstrzasy: rec.shakes,
    bledy: rec.logs.filter((l) => l.kind !== "print"), nieznane_tekstury: rec.unknownTextures, nierysowane: rec.other,
  }, null, 1));
}

function report(r, seconds) {
  const s = r.szczyt, b = r.budzet_na_rzucenie;
  const over = [["emitery", s.emitery, b.emitters], ["wiązki", s.wiazki, b.beams], ["światła", s.swiatla, b.lights], ["obrazy na ziemi", s.obrazy_na_ziemi, b.decals]];
  console.log(`${r.id}: ${over.map(([n, v, m]) => `${n} ${v}/${m}${v > m ? "!" : ""}`).join(", ")}, cząstki ${s.czastki}, zgasło po ${r.zgaslo_po} s` +
    `${r.skrocone_z ? ` (w grze działa ${r.skrocone_z} s, film skrócony do 6 s: --full)` : ""} [${seconds.toFixed(1)} s]`);
  if (Object.keys(r.zostalo).length && !r.nie_skonczylo_sie) console.log(`  WYCIEK: zostało ${JSON.stringify(r.zostalo)}`);
  if (r.nie_skonczylo_sie) console.log("  UWAGA: nie skończyło się w limicie czasu");
  if (r.czastki_urwane) console.log(`  uwaga: ${r.czastki_urwane} cząstek urwanych w widocznej chwili (Clear / oddanie do puli)`);
  for (const l of r.bledy) console.log(`  ${l.kind === "error" ? "BŁĄD" : "OSTRZEŻENIE"} ${l.t} s x${l.count}: ${l.text.split("\n").slice(0, 6).join("\n    ")}`);
  if (r.nieznane_tekstury.length) console.log(`  nieznane tekstury: ${r.nieznane_tekstury.join(", ")}`);
}

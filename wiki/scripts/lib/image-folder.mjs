// Pictures keep their names when a model or an icon is drawn again, so a browser that already holds the old file would
// go on showing it. The published folder therefore carries a hash of its content: public/img/** is served from
// /img-<hash>/** (cached for good, public/_headers) and a build with any new picture gets a new folder.
// Share pictures (/img/og) keep their plain address: other sites store it.
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const TEXT = /\.(html|json|svg|xml|css)$/;

function files(dir) {
  return readdirSync(dir, { recursive: true, withFileTypes: true })
    .filter((e) => e.isFile())
    .map((e) => join(e.parentPath, e.name))
    .sort();
}

/** "/img-1a2b3c4d" for the pictures in public/img. */
export function imageFolder(publicImg) {
  const hash = createHash("sha256");
  for (const f of files(publicImg)) hash.update(f.slice(publicImg.length)).update(readFileSync(f));
  return `/img-${hash.digest("hex").slice(0, 8)}`;
}

export const versionPaths = (text, folder) => text.replace(/\/img\/(?!og\/)/g, `${folder}/`);

/** Astro integration: moves dist/img/* (but og) to the hashed folder and rewrites the addresses in every text file. */
export function hashedImages(folder) {
  return {
    name: "hashed-images",
    hooks: {
      "astro:build:done": ({ dir }) => {
        const dist = fileURLToPath(dir);
        const target = join(dist, folder);
        mkdirSync(target, { recursive: true });
        for (const name of readdirSync(join(dist, "img"))) {
          if (name !== "og") renameSync(join(dist, "img", name), join(target, name));
        }
        for (const f of files(dist)) {
          if (!TEXT.test(f)) continue;
          const text = readFileSync(f, "utf8");
          const next = versionPaths(text, folder);
          if (next !== text) writeFileSync(f, next);
        }
        if (!existsSync(join(target, "mobs"))) throw new Error("hashed-images: no pictures moved");
      },
    },
  };
}

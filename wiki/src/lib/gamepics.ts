// Pictures taken from the game's own art (2026-12-27, build time only): interface atlas cells (scripts/ui-icons.mjs:
// cosmetics, skills, tree nodes) and renders of the weapon models (tools/wiki-renders/weapons.py).
import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import uiIcons from "../generated/ui-icons.json";
import { artImg, type ArtImg } from "./art";

export type UiIconKind = "cosmetic" | "look" | "emblem" | "skill" | "node" | "map" | "pass";

/** Base URL ("/img/ui/node/guardian_threat") of a picture with files -64.webp / -128.webp, or null. */
export function uiIcon(kind: UiIconKind, id: string | null | undefined): string | null {
  return id && `${kind}/${id}` in uiIcons ? `/img/ui/${kind}/${id}` : null;
}

/** Painted portrait of a class: the owner's large picture, else the one the game shows (art/ui/single). */
export function classPortrait(id: string, size: number, mobile?: number): ArtImg | null {
  const own = artImg("portrait", id, size, mobile);
  if (own || !(`portrait/${id}` in uiIcons)) return own;
  const base = `/img/ui/portrait/${id}`;
  return {
    src: `${base}-320.webp`,
    srcset: `${base}-320.webp 320w, ${base}-512.webp 512w`,
    sizes: mobile !== undefined ? `(max-width: 767px) ${mobile}px, ${size}px` : `${size}px`,
    width: size,
    height: size,
  };
}

/** Render of a mount's model (public/img/mounts, tools/wiki-renders/models.py), or null. */
export function mountPic(id: string): string | null {
  return existsSync(join(process.cwd(), "public", "img", "mounts", `${id}.webp`)) ? `/img/mounts/${id}.webp` : null;
}

export const WEAPONS_DIR = join(process.cwd(), "public", "img", "weapons");
let weapons: Set<string> | null = null;

/** The model of a weapon or off-hand as it looks in the hand: common, and mythic with its ornament. null without one. */
export function weaponPics(id: string): { common: string; mythic: string | null } | null {
  weapons ??= new Set(existsSync(WEAPONS_DIR) ? readdirSync(WEAPONS_DIR) : []);
  if (!weapons.has(`${id}.webp`)) return null;
  return { common: `/img/weapons/${id}.webp`, mythic: weapons.has(`${id}-r5.webp`) ? `/img/weapons/${id}-r5.webp` : null };
}

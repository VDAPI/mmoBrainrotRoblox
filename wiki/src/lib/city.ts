// City topic (S43, 2026-12-28): the pictures of the rebuilt city (public/img/city, npm run images:city) and its
// townsfolk in groups by what a player needs from them. A picture shows only the place its name says: a building
// without one has no picture, never another building's.
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { load } from "./data";
import type { Npc } from "../data/types";

const SIZES = join(process.cwd(), "src", "generated", "city-images.json");
let sizes: Record<string, { w: number; h: number }> | null = null;
const sizeOf = (key: string) => (sizes ??= existsSync(SIZES) ? JSON.parse(readFileSync(SIZES, "utf8")) : {})![key];

export interface CityImage {
  name: string;
  src: string;
  srcset: string;
  width: number;
  height: number;
}

export function cityImage(name: string): CityImage | null {
  const big = sizeOf(`${name}-1000`);
  const small = sizeOf(`${name}-500`);
  if (!big || !small) return null;
  return { name, src: `/img/city/${name}-1000.webp`, srcset: `/img/city/${name}-500.webp ${small.w}w, /img/city/${name}-1000.webp ${big.w}w`, width: big.w, height: big.h };
}

/** NPCs of the city that players talk to (not decorations), in the game's order. */
export function cityNpcs(): Npc[] {
  return load("npcs").npcs.filter((n) => n.map === "city" && !n.decoration);
}

export const CITY_GROUPS = ["craft", "trade", "class", "travel", "quests", "other"] as const;
export type CityGroup = (typeof CITY_GROUPS)[number];

/** The place shown beside a group (one picture a group). */
export const GROUP_IMAGE: Partial<Record<CityGroup, string>> = { craft: "kuznia", trade: "targ", quests: "stol", travel: "brama", class: "koszary" };

const BY_SERVICE: [CityGroup, string[]][] = [
  ["craft", ["blacksmith", "weaponsmith", "armorer", "jeweler", "alchemy"]],
  ["travel", ["mounts", "portalshop"]],
  ["quests", ["quests", "story"]],
  ["other", ["guild", "arena", "expfreeze", "heal", "look"]],
  ["trade", ["auction", "deposit", "backpacks", "vendors", "shop"]],
];

/** The group of a townsperson: the class quartermasters, then by service, then by the quests they give. */
export function cityGroupOf(npc: Npc): CityGroup {
  if (npc.id.startsWith("vendor_")) return "class";
  const found = BY_SERVICE.find(([, services]) => npc.services.some((s) => services.includes(s)));
  if (found) return found[0];
  const quests = load("quests");
  return [...quests.main, ...quests.side].some((q) => q.giver === npc.id) ? "quests" : "other";
}

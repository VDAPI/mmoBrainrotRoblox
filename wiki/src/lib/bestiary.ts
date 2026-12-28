// Bestiary list (S39, build time): one entry per occurring monster variant (a variant with spawns) and one per boss,
// with what the cards, the table and the filters need. Numbers come from the export (monsters.json, bosses.json).
import type { Boss, Monster, MonsterVariant, WorldBoss } from "../data/types";
import type { Lang } from "../i18n/routes";
import { bosses, getItem, getMap, load, monsters, worldBosses } from "./data";
import type { FilterEntry, Rank } from "./bestiary-filters";
import { name } from "./i18n";
import { forgeOnly } from "./items";
import { normalize } from "./search";
import { sectionHref, searchHref } from "./sections";

export type MonsterRank = Exclude<Rank, "boss">;
export const VARIANTS: MonsterRank[] = ["normal", "elite", "elite2"];

/** A material dropped by at most this many monster kinds counts as a signature drop. */
export const SIGNATURE_MAX_KINDS = 5;

export interface Place {
  id: string; // area, cave or dungeon id
  map: string; // map id with the place (region map for areas, the cave map for caves)
  region: string; // region map id
  zone: string;
  name: string;
  wide?: boolean; // the land itself: packs that roam outside its areas
}

export interface BestiaryEntry extends FilterEntry {
  id: string;
  variant: Rank;
  family?: string;
  element?: string;
  damageKind: string;
  placeList: Place[];
  signature?: string; // item id
  href: string;
}

/** Name of a game monster family (S68: monsters.json families, Data/Families), "" when unknown. */
export function familyName(id: string | undefined, lang: Lang): string {
  return id ? name(load("monsters").families[id]?.name, lang) : "";
}

/** Variants that live in the world (have spawns), in rank order. */
export function occurringVariants(m: Monster): MonsterRank[] {
  return VARIANTS.filter((v) => (m.variants[v]?.spawns.length ?? 0) > 0);
}

/** The variant a page / share image opens with: the first occurring one, else normal. */
export function pageVariantsOrNormal(m: Monster): MonsterRank {
  return occurringVariants(m)[0] ?? "normal";
}

/** Final level range of a variant (spawn level + the variant's level bonus). */
export function finalLevels(v: MonsterVariant): [number, number] {
  const levels = v.levels.map((l) => l.finalLevel);
  return levels.length > 0 ? [Math.min(...levels), Math.max(...levels)] : [v.levelMin, v.levelMax];
}

let kindsByMaterial: Map<string, number> | null = null;

/** How many monster kinds drop each material (occurring variants only). */
export function materialKinds(): Map<string, number> {
  if (kindsByMaterial) return kindsByMaterial;
  const sets = new Map<string, Set<string>>();
  for (const m of monsters()) {
    for (const v of occurringVariants(m)) {
      for (const mat of m.variants[v].loot.materials) {
        if (!sets.has(mat.id)) sets.set(mat.id, new Set());
        sets.get(mat.id)!.add(m.id);
      }
    }
  }
  kindsByMaterial = new Map([...sets].map(([id, s]) => [id, s.size]));
  return kindsByMaterial;
}

/** The variant's material dropped by the fewest kinds (usually the monster part); when even that one is common, the likeliest. */
export function signatureDrop(m: Monster, variant: MonsterRank): string | undefined {
  const kinds = materialKinds();
  const all = [...(m.variants[variant]?.loot.materials ?? [])]
    .map((mat) => ({ id: mat.id, kinds: kinds.get(mat.id) ?? 99, chance: mat.chance }))
    .sort((a, b) => a.kinds - b.kinds || a.chance - b.chance || (a.id < b.id ? -1 : 1));
  if (all[0] && all[0].kinds <= SIGNATURE_MAX_KINDS) return all[0].id;
  return all.sort((a, b) => b.chance - a.chance)[0]?.id;
}

type Spawn = MonsterVariant["spawns"][number];

/** Spawns in the order a player meets them: areas and caves by level, then the open land, the Elite II lairs last. */
export function spawnsInOrder(spawns: Spawn[]): Spawn[] {
  const kind = (s: Spawn) => (s.lair ? 2 : s.cave || s.area ? 0 : 1);
  return [...spawns].sort((a, b) => kind(a) - kind(b) || a.levelMin - b.levelMin || b.groups - a.groups);
}

/** The place a pack stands in: a cave, an Elite II lair, a named area, a mountain shortcut, else the open land. */
export const spawnPlace = (s: Spawn): string => s.cave ?? s.lair ?? s.area ?? s.way ?? s.map;

/** Places of a variant from its spawns (areas and caves), unique, in the order of spawnsInOrder. */
export function placesOf(m: Monster, variant: MonsterRank, lang: Lang): Place[] {
  const out: Place[] = [];
  const areas = load("areas").areas;
  const caves = load("caves").caves;
  const lairs = load("areas").lairs ?? [];
  for (const s of spawnsInOrder(m.variants[variant]?.spawns ?? [])) {
    const id = spawnPlace(s);
    if (out.some((p) => p.id === id)) continue;
    if (s.cave) {
      const cave = caves.find((c) => c.id === s.cave);
      out.push({ id, map: s.cave, region: s.map, zone: getMap(s.cave)?.zone ?? "red", name: name(cave?.name, lang) || id });
    } else if (s.lair) {
      // S134i: an Elite II lair of the region map (its own name, the zone of the map)
      const lair = lairs.find((l) => l.id === s.lair) ?? areas.find((a) => a.id === s.lair);
      out.push({ id, map: s.map, region: s.map, zone: getMap(s.map)?.zone ?? "yellow", name: name(lair?.name, lang) || id });
    } else if (s.way) {
      const way = load("maps").ways.find((w) => w.id === s.way);
      out.push({ id, map: s.map, region: s.map, zone: getMap(s.map)?.zone ?? "yellow", name: name(way?.name, lang) || id });
    } else {
      const area = areas.find((a) => a.id === s.area);
      const map = getMap(s.map);
      out.push({ id, map: s.map, region: s.map, zone: map?.zone ?? "yellow", name: name(area?.name ?? map?.name, lang) || id, ...(area ? {} : { wide: true }) });
    }
  }
  return out;
}

/** The element of most of a boss's attacks (the badge by its plain hit would send the player for the wrong resistance). */
export function bossElement(b: Pick<Boss | WorldBoss, "attacks">): string | undefined {
  const count = new Map<string, number>();
  const attacks = b.attacks.filter((a) => !a.grave); // the same blow, listed again for its later phases
  for (const a of attacks) if (a.element) count.set(a.element, (count.get(a.element) ?? 0) + 1);
  const top = [...count].sort((x, y) => y[1] - x[1])[0];
  return top && top[1] * 2 > attacks.length ? top[0] : undefined;
}

export function monsterHref(lang: Lang, id: string, variant: Rank = "normal"): string {
  const base = sectionHref(lang, "bestiary", id) ?? searchHref(lang, id);
  return variant === "normal" || variant === "boss" ? base : `${base}?v=${variant}`;
}

export function bossHref(lang: Lang, id: string): string {
  return sectionHref(lang, "bosses", id) ?? searchHref(lang, id);
}

function bossEntry(b: Boss, lang: Lang, order: number): BestiaryEntry {
  const dungeon = getMap(b.dungeon);
  const cave = b.gateCave ? load("caves").caves.find((c) => c.id === b.gateCave) : undefined;
  const label = name(b.name, lang);
  const places: Place[] = [{ id: b.dungeon, map: b.dungeon, region: b.region, zone: dungeon?.zone ?? "red", name: name(dungeon?.name, lang) || b.dungeon }];
  return {
    id: b.id,
    variant: "boss",
    rank: "boss",
    name: label,
    levelMin: b.level,
    levelMax: b.level,
    element: bossElement(b),
    damageKind: b.damageKind,
    placeList: places,
    places: [b.dungeon, ...(cave ? [cave.id] : [])],
    regions: [b.region],
    signature: b.loot.named.find((id) => !forgeOnly(getItem(id), "mythic")),
    key: normalize(`${label} ${b.id} ${name(b.name, lang === "pl" ? "en" : "pl")}`),
    href: bossHref(lang, b.id),
    order,
  };
}

// WIKI-3: a world boss (its map instead of a dungeon, its first named item as the signature).
function worldBossEntry(b: WorldBoss, lang: Lang, order: number): BestiaryEntry {
  const map = getMap(b.map);
  const label = name(b.name, lang);
  return {
    id: b.id,
    variant: "boss",
    rank: "boss",
    name: label,
    levelMin: b.level,
    levelMax: b.level,
    element: bossElement(b),
    damageKind: b.damageKind,
    placeList: [{ id: b.map, map: b.map, region: b.map, zone: map?.zone ?? "red", name: name(map?.name, lang) || b.map }],
    places: [b.map],
    regions: [b.map],
    signature: b.reward.named.items[0]?.id,
    key: normalize(`${label} ${b.id} ${name(b.name, lang === "pl" ? "en" : "pl")}`),
    href: bossHref(lang, b.id),
    order,
  };
}

/** Every bestiary entry in data order (monsters by kind, variants by rank, then bosses). */
export function bestiaryEntries(lang: Lang): BestiaryEntry[] {
  const out: BestiaryEntry[] = [];
  for (const m of monsters()) {
    for (const v of occurringVariants(m)) {
      const info = m.variants[v];
      const label = name(info.name, lang);
      const places = placesOf(m, v, lang);
      const [min, max] = finalLevels(info);
      out.push({
        id: m.id,
        variant: v,
        rank: v,
        name: label,
        levelMin: min,
        levelMax: max,
        family: m.family,
        element: m.element,
        damageKind: m.damageKind,
        placeList: places,
        places: [...new Set(places.map((p) => p.map))],
        regions: [...new Set(places.map((p) => p.region))],
        signature: signatureDrop(m, v),
        key: normalize(`${label} ${m.id}`),
        href: monsterHref(lang, m.id, v),
        order: out.length,
      });
    }
  }
  for (const b of bosses()) out.push(bossEntry(b, lang, out.length));
  for (const b of worldBosses()) out.push(worldBossEntry(b, lang, out.length));
  return out;
}

/** Highest level in the bestiary (for the level bands). */
export function maxLevel(entries: BestiaryEntry[]): number {
  return Math.max(...entries.map((e) => e.levelMax));
}

/** Region filter rows: each region map with its level range, followed by its caves. */
export function regionTree(lang: Lang): { id: string; name: string; zone: string; min: number; max: number; cave: boolean }[] {
  const out: { id: string; name: string; zone: string; min: number; max: number; cave: boolean }[] = [];
  const caves = load("caves").caves;
  const regions: string[] = [];
  for (const c of caves) if (!regions.includes(c.region)) regions.push(c.region);
  for (const m of load("maps").maps) if (m.kind === "region" && !regions.includes(m.id)) regions.push(m.id); // a region without caves
  regions.sort((a, b) => (getMap(a)?.minLevel ?? 0) - (getMap(b)?.minLevel ?? 0) || (getMap(a)?.maxLevel ?? 0) - (getMap(b)?.maxLevel ?? 0)); // the order of the lands' page
  for (const r of regions) {
    const map = getMap(r);
    if (!map) continue;
    out.push({ id: r, name: name(map.name, lang), zone: map.zone, min: map.minLevel, max: map.maxLevel, cave: false });
    for (const c of caves.filter((x) => x.region === r).sort((a, b) => a.levelMin - b.levelMin)) {
      out.push({ id: c.id, name: name(c.name, lang), zone: getMap(c.id)?.zone ?? "red", min: c.levelMin, max: c.levelMax, cave: true });
    }
  }
  return out;
}

export function itemName(id: string | undefined, lang: Lang): string {
  return id ? name(getItem(id)?.name, lang) : "";
}

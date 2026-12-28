// World pages (S37): the order of the map list like the game's map window (city, then each region followed by its
// caves by level), neighbours from the walked ways and the portals, monsters of a map from the monster spawns, quests with an objective on a
// map, links to region / area / cave pages and to the map. Build time only (reads src/data through data.ts).
import type { Area, Boss, Cave, Lair, MainQuest, MapInfo, MapWay, Monster, Npc, SideQuest } from "../data/types";
import { href, type Lang } from "../i18n/routes";
import { load } from "./data";
import { pluralForm } from "./format";
import { serialize, type MapLink } from "./deeplink";
import { name, t } from "./i18n";

export const maps = (): MapInfo[] => load("maps").maps;
export const areas = (): Area[] => load("areas").areas;
export const caves = (): Cave[] => load("caves").caves;
export const npcs = (): Npc[] => load("npcs").npcs;
export const bosses = (): Boss[] => load("bosses").bosses;
const mapById = () => new Map(maps().map((m) => [m.id, m]));

export function getMapInfo(id: string): MapInfo | undefined {
  return mapById().get(id);
}

/** Regions in the order of the caves file (= the game's REGIONS list), each followed by its caves by level. */
export function regionOrder(): string[] {
  const out: string[] = [];
  for (const c of caves()) if (!out.includes(c.region)) out.push(c.region);
  for (const m of maps()) if (m.kind === "region" && !out.includes(m.id)) out.push(m.id);
  return out;
}

/** S134i: the Elite II lairs of a region map, by level. */
export function lairsOf(region: string): Lair[] {
  return (load("areas").lairs ?? [])
    .filter((l) => l.map === region)
    .sort((a, b) => a.levelMin - b.levelMin || (a.id < b.id ? -1 : 1));
}

export function cavesOf(region: string): Cave[] {
  return caves()
    .filter((c) => c.region === region)
    .sort((a, b) => a.levelMin - b.levelMin || a.levelMax - b.levelMax || (a.id < b.id ? -1 : 1));
}

/** Areas of a map sorted like AreaAdvice.sorted (min level, max level, id). */
export function areasOf(mapId: string): Area[] {
  return areas()
    .filter((a) => a.map === mapId)
    .sort((a, b) => a.levelMin - b.levelMin || a.levelMax - b.levelMax || (a.id < b.id ? -1 : 1));
}

/** The map list of the game's map window: city, then region -> its caves. Dungeons are shown with their cave. */
export function mapList(): MapInfo[] {
  const byId = mapById();
  const out: MapInfo[] = [];
  const city = byId.get("city");
  if (city) out.push(city);
  for (const r of regionOrder()) {
    const region = byId.get(r);
    if (region) out.push(region);
    for (const c of cavesOf(r)) {
      const m = byId.get(c.id);
      if (m) out.push(m);
    }
  }
  return out;
}

/** Walked ways of the open world that start or end on the map, the main roads first. */
export const waysOf = (mapId: string): MapWay[] =>
  load("maps").ways.filter((w) => w.from === mapId || w.to === mapId).sort((a, b) => Number(a.shortcut) - Number(b.shortcut));

/** Maps reachable in one step (walked ways, then portals, in both directions), unique. */
export function neighbours(mapId: string): string[] {
  const out: string[] = [];
  const steps = [...waysOf(mapId).map((w) => [w.from, w.to]), ...load("portals").portals.map((p) => [p.map, p.target])];
  for (const [from, to] of steps) {
    const other = from === mapId ? to : to === mapId ? from : null;
    if (other && other !== mapId && !out.includes(other)) out.push(other);
  }
  return out;
}

export function caveOf(id: string): Cave | undefined {
  return caves().find((c) => c.id === id);
}

export function areaOf(id: string): Area | undefined {
  return areas().find((a) => a.id === id);
}

export function bossOfCave(caveId: string): Boss | undefined {
  return bosses().find((b) => b.gateCave === caveId);
}

export type Rank = "normal" | "elite" | "elite2";

export interface MapMonster {
  monster: Monster;
  rank: Rank;
  levelMin: number;
  levelMax: number;
  groups: number;
  count: number;
  respawnMin: number;
  respawnMax: number;
  areas: string[];
  /** The Elite II lair it stands in, outside the named areas. */
  lair?: string;
  /** The mountain shortcut it guards, outside the named areas. */
  way?: string;
}

/** Levels a rank stands above its spawn (an elite of a level 3 pack is level 5), as the bestiary shows them. */
export const levelAdd = (rank: Rank): number => load("mechanics").variants[rank]?.levelAdd ?? 0;

const RANKS: Rank[] = ["elite2", "elite", "normal"];

/** Monsters living on a map (or only in one area / cave of it) with their rank and levels there. */
export function monstersOn(mapId: string, only?: { area?: string }): MapMonster[] {
  const out: MapMonster[] = [];
  for (const m of load("monsters").monsters) {
    for (const rank of RANKS) {
      const variant = m.variants[rank];
      if (!variant) continue;
      const spawns = variant.spawns.filter((s) => (s.cave ?? s.map) === mapId && (!only?.area || s.area === only.area));
      if (spawns.length === 0) continue;
      const add = levelAdd(rank);
      out.push({
        monster: m,
        rank,
        levelMin: Math.min(...spawns.map((s) => s.levelMin)) + add,
        levelMax: Math.max(...spawns.map((s) => s.levelMax)) + add,
        groups: spawns.reduce((n, s) => n + s.groups, 0),
        count: spawns.reduce((n, s) => n + s.count, 0),
        respawnMin: Math.min(...spawns.map((s) => s.respawnMin)),
        respawnMax: Math.max(...spawns.map((s) => s.respawnMax)),
        areas: [...new Set(spawns.map((s) => s.area).filter((a): a is string => !!a))],
        lair: spawns.find((s) => s.lair)?.lair,
        way: spawns.every((s) => s.way) ? spawns[0].way : undefined,
      });
    }
  }
  return out.sort((a, b) => RANKS.indexOf(a.rank) - RANKS.indexOf(b.rank) || b.levelMax - a.levelMax || a.levelMin - b.levelMin || (a.monster.id < b.monster.id ? -1 : 1));
}

/** Normal monsters that live only in the caves of a region, not on its surface. */
export function caveOnly(region: string): Monster[] {
  const below = new Set(cavesOf(region).map((c) => c.id));
  return load("monsters").monsters.filter((m) => {
    const spawns = m.variants.normal?.spawns ?? [];
    return spawns.some((s) => s.cave && below.has(s.cave)) && !spawns.some((s) => !s.cave && s.map === region);
  });
}

/** The monsters from the weakest up; `strong` = above the land's own levels (they stand by the ways to harder lands). */
export function monstersByLevel(map: MapInfo): { own: MapMonster[]; strong: MapMonster[] } {
  const all = monstersOn(map.id).sort((a, b) => a.levelMin - b.levelMin || a.levelMax - b.levelMax || (a.monster.id < b.monster.id ? -1 : 1));
  const strong = all.filter((m) => m.levelMin - levelAdd(m.rank) > map.maxLevel);
  return { own: all.filter((m) => !strong.includes(m)), strong };
}

export type AnyQuest = (MainQuest | SideQuest) & { side: boolean };

export function allQuests(): AnyQuest[] {
  const q = load("quests");
  return [...q.main.map((x) => ({ ...x, side: false })), ...q.side.map((x) => ({ ...x, side: true }))];
}

/** Quests with an objective on the map (or in the area / cave), plus quests handed out by NPCs of the map. */
export function questsAt(place: { map: string; area?: string; cave?: string }, withGivers = true): AnyQuest[] {
  const npcMap = new Map(npcs().map((n) => [n.id, n.map]));
  return allQuests()
    .filter((q) =>
      q.objectives.some((o) => {
        const w = o.where;
        if (!w) return false;
        if (place.area) return w.area === place.area;
        if (place.cave) return w.cave === place.cave || w.map === place.cave;
        return w.map === place.map;
      }) || (withGivers && !place.area && !place.cave && npcMap.get(q.giver) === place.map),
    )
    .sort((a, b) => a.level - b.level || (a.id < b.id ? -1 : 1));
}

/** First objective of a quest placed on the map / area / cave (for the "Poz. 31 · goal" line). */
export function objectiveAt(q: AnyQuest, place: { map: string; area?: string; cave?: string }) {
  return (
    q.objectives.find((o) => o.where && (place.area ? o.where.area === place.area : place.cave ? o.where.cave === place.cave || o.where.map === place.cave : o.where.map === place.map)) ??
    q.objectives[0]
  );
}

// Addresses -----------------------------------------------------------------------------------------------------

/** Page of a map, area, cave or dungeon (dungeons: the cave with the gate, #boss). */
export function placeHref(lang: Lang, id: string): string | null {
  const map = getMapInfo(id);
  if (map?.kind === "city" || map?.kind === "region") return href(lang, "regions", id);
  const cave = caveOf(id);
  if (cave) return href(lang, "regions", cave.region, cave.id);
  const area = areaOf(id);
  if (area) return href(lang, "regions", area.map, area.id);
  if (map?.kind === "dungeon") {
    const gate = load("portals").portals.find((p) => p.target === id && p.kind === "dungeon");
    const gateCave = gate ? caveOf(gate.map) : undefined;
    return gateCave ? `${href(lang, "regions", gateCave.region, gateCave.id)}#boss` : null;
  }
  return null;
}

export function mapHref(lang: Lang, link: MapLink = {}): string {
  return `${href(lang, "map")}${serialize(link)}`;
}

/** Map link that selects an element: the map it lies on and its id. */
export function mapLinkFor(id: string): MapLink {
  const area = areaOf(id);
  if (area) return { m: area.map, a: id };
  const cave = caveOf(id);
  if (cave) return { m: cave.region, a: id };
  const npc = npcs().find((n) => n.id === id);
  if (npc) return { m: npc.map, a: id };
  const map = getMapInfo(id);
  if (map) return map.kind === "dungeon" ? mapLinkFor(load("portals").portals.find((p) => p.target === id)?.map ?? "") : { a: id };
  return {};
}

// Texts ---------------------------------------------------------------------------------------------------------

export function levels(lang: Lang, min: number, max: number): string {
  return min === max ? t(lang, "level", { level: min }) : t(lang, "levelRangeCap", { min, max });
}

/**
 * Respawn window of several spawns. The Elite of a party ground has none of its own (0: it comes once the ground's groups
 * are down), so it never widens the window of the others; undefined = nothing here comes back by a clock.
 */
export function respawnWindow(spawns: { respawnMin: number; respawnMax: number }[]): [number, number] | undefined {
  const timed = spawns.filter((s) => s.respawnMax > 0);
  return timed.length > 0 ? [Math.min(...timed.map((s) => s.respawnMin)), Math.max(...timed.map((s) => s.respawnMax))] : undefined;
}

/** The respawn of an area's groups. */
export function areaRespawn(area: { id: string; map: string; respawnMin: number; respawnMax: number }): [number, number] {
  return respawnWindow((load("areas").groups[area.map] ?? []).filter((g) => g.area === area.id)) ?? [area.respawnMin, area.respawnMax];
}

/** Respawn time: "30–45 s", "10–20 min", "90 s – 3 min". */
export function respawn(min: number, max: number): string {
  const minutes = (v: number) => v >= 120;
  const fmt = (v: number) => (minutes(v) ? `${Math.round(v / 60)}\u00A0min` : `${v}\u00A0s`);
  if (min === max) return fmt(min);
  if (minutes(min) === minutes(max)) return minutes(min) ? `${Math.round(min / 60)}–${Math.round(max / 60)}\u00A0min` : `${min}–${max}\u00A0s`;
  return `${fmt(min)} – ${fmt(max)}`;
}

/** Description of a map from data (the game has no map descriptions): levels, areas, caves, boss. */
export function mapDescription(lang: Lang, map: MapInfo): string {
  if (map.kind === "city") {
    const n = npcs().filter((x) => x.map === map.id && !x.decoration).length;
    return t(lang, "region.desc.city", { npcs: n });
  }
  if (map.kind === "region") {
    const boss = bosses().find((b) => cavesOf(map.id).some((c) => c.id === b.gateCave));
    const world = load("bosses").world.filter((b) => b.map === map.id).map((b) => name(b.name, lang));
    const text = t(lang, boss ? "region.desc.region" : "region.desc.regionNoBoss", {
      min: map.minLevel,
      max: map.maxLevel,
      places: (["areas", "caves"] as const)
        .map((k) => [k, (k === "areas" ? areasOf(map.id) : cavesOf(map.id)).length] as const)
        .filter(([, n]) => n > 0)
        .map(([k, n]) => t(lang, `region.${k}.${pluralForm(n, lang)}`, { n }))
        .join(", "),
      boss: boss ? name(boss.name, lang) : "",
    });
    return world.length > 0 ? `${text} ${t(lang, "region.desc.worldBoss", { boss: world.join(", ") })}` : text;
  }
  const cave = caveOf(map.id);
  if (cave) {
    const boss = bossOfCave(cave.id);
    return t(lang, boss ? "region.desc.caveBoss" : "region.desc.cave", { min: cave.levelMin, max: cave.levelMax, boss: boss ? name(boss.name, lang) : "" });
  }
  return "";
}

/** Name of a fishing spot (fish.json): its map, or the water of a map with several ("Wybrzeże: Zatoka"). */
export function spotName(id: string, lang: Lang): string {
  const map = getMapInfo(id);
  if (map) return name(map.name, lang);
  const { nodes, placements } = load("gather");
  const node = nodes.find((n) => n.spot === id);
  const on = Object.keys(placements).find((m) => placements[m].some((p) => p.kind === node?.id));
  return [on ? name(getMapInfo(on)?.name, lang) : "", node ? name(node.name, lang) : id].filter(Boolean).join(": ");
}

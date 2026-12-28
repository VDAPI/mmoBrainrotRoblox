// Entries of the Ctrl+K palette (/<lang>/palette.json), built at build time from search.json: short keys keep the
// file small. Links point at the entity pages of ready sections; otherwise null (the palette opens the search page).
import type { Rarity } from "../data/types";
import type { Lang } from "../i18n/routes";
import { load, monsters } from "./data";
import { name, t } from "./i18n";
import { isReady } from "./sections";
import { href } from "../i18n/routes";
import { contentEntries } from "./content";
import { iconFor } from "./icons";
import { finalLevels, monsterHref, occurringVariants } from "./bestiary";
import { npcHref } from "./links";
import { renderFiles } from "./renders";

export interface PaletteEntry {
  t: string; // type: item, monster, boss, map, area, cave, npc, quest, skill, class, guide, mechanic (S43)
  id: string;
  n: string; // name
  h: string | null; // link or null (section not ready)
  m: string; // meta line
  r?: string; // rarity key (items)
  i?: string; // picture (item icon, monster portrait, the land of a place)
}

export function entityHref(lang: Lang, type: string, id: string, map?: string, cls?: string): string | null {
  switch (type) {
    case "item":
      return isReady("items") ? href(lang, "items", id) : null;
    case "monster":
      return isReady("bestiary") ? href(lang, "bestiary", id) : null;
    case "boss":
      return isReady("bosses") ? href(lang, "bosses", id) : null;
    case "map":
      return isReady("regions") ? href(lang, "regions", id) : null;
    case "area":
    case "cave":
      return isReady("regions") && map ? href(lang, "regions", map, id) : null;
    case "quest":
      return isReady("quests") ? href(lang, "quests", id) : null;
    case "skill":
      return isReady("classes") && cls ? `${href(lang, "classes", cls)}?s=${id}#s-${id}` : null;
    case "class":
      return isReady("classes") ? href(lang, "classes", id) : null;
    case "npc":
      return npcHref(lang, id);
    default:
      return null;
  }
}

const LANDS = new Set(["city", "meadows", "duskwood", "ashen", "frostpeak", "coast"]);

/** The small picture of an entry: search results show what they found, not a blank square. */
function pictureOf(e: { type: string; id: string; map?: string }): string | undefined {
  if (e.type === "item") {
    const icon = iconFor(e.id);
    return icon ? `${icon}-64.webp` : undefined;
  }
  if (e.type === "monster" || e.type === "boss") return renderFiles().has(`${e.id}-128.webp`) ? `/img/mobs/${e.id}-128.webp` : undefined;
  const land = LANDS.has(e.id) ? e.id : e.map;
  return ["map", "area", "cave"].includes(e.type) && land && LANDS.has(land) ? `/img/maps/${land}-land.webp` : undefined;
}

/** S43: written articles (guides and mechanics topics of the language) for the palette. */
function articleEntries(lang: Lang): PaletteEntry[] {
  const out: PaletteEntry[] = [];
  for (const [collection, type] of [["guides", "guide"], ["mechanics", "mechanic"]] as const) {
    if (!isReady(collection)) continue;
    for (const e of contentEntries(collection).filter((x) => x.lang === lang)) {
      out.push({ t: type, id: e.key, n: e.title, h: href(lang, collection, e.slug), m: e.levels ? t(lang, "levelRange", { min: e.levels[0], max: e.levels[1] }) : "" });
    }
  }
  return out;
}

export function paletteEntries(lang: Lang): PaletteEntry[] {
  const raritiesByKey = new Map<string, Rarity>(load("rarities").rarities.map((r) => [r.key, r]));
  return [...articleEntries(lang), ...paletteData(lang, raritiesByKey), ...eliteEntries(lang)];
}

/** The elites and Elite IIs have names of their own ("Wilk Zamieci") and open the kind's page on their tab. */
function eliteEntries(lang: Lang): PaletteEntry[] {
  if (!isReady("bestiary")) return [];
  return monsters().flatMap((m) =>
    occurringVariants(m)
      .filter((v) => v !== "normal")
      .map((v) => {
        const [min, max] = finalLevels(m.variants[v]);
        const level = min === max ? t(lang, "level", { level: min }) : t(lang, "levelRangeCap", { min, max });
        return {
          t: "monster",
          id: `${m.id}-${v}`,
          n: name(m.variants[v].name, lang),
          h: monsterHref(lang, m.id, v),
          m: `${name(load("mechanics").variants[v]?.name, lang)} · ${level}`,
          i: pictureOf({ type: "monster", id: m.id }),
        };
      }),
  );
}

function paletteData(lang: Lang, raritiesByKey: Map<string, Rarity>): PaletteEntry[] {
  // the game's own map search has no world bosses: added here
  const worldBosses = load("bosses").world.map((b) => ({ type: "boss" as const, id: b.id, name: b.name, level: b.level, rarity: undefined, map: undefined, class: undefined }));
  return [...load("search").entries, ...worldBosses].map((e) => {
    const parts: string[] = [];
    if (e.rarity && raritiesByKey.has(e.rarity)) parts.push(name(raritiesByKey.get(e.rarity)!.name, lang));
    if (e.level !== undefined) parts.push(t(lang, "level", { level: e.level }));
    return {
      t: e.type,
      id: e.id,
      n: name(e.name, lang),
      h: entityHref(lang, e.type, e.id, e.map, e.class),
      m: parts.join(" · "),
      r: e.type === "item" ? e.rarity : undefined,
      i: pictureOf(e),
    };
  });
}

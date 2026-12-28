// Cards of map elements for the static maps of region / cave pages (S37): svg id -> { title, line, href }.
import type { Lang } from "../i18n/routes";
import { load } from "./data";
import { name, t } from "./i18n";
import { loadMapSvg } from "./mapsvg";
import { sectionHref } from "./sections";
import { areaRespawn, areasOf, cavesOf, getMapInfo, levels, npcs, placeHref, respawn, waysOf } from "./world";

export interface Card {
  title: string;
  line: string;
  href?: string | null;
}

export function cardsFor(lang: Lang, mapId: string): Record<string, Card> {
  const out: Record<string, Card> = {};
  for (const a of areasOf(mapId)) {
    out[`area-${a.id}`] = {
      title: name(a.name, lang),
      line: [levels(lang, a.levelMin, a.levelMax), `${t(lang, "map.respawn").toLowerCase()} ${respawn(...areaRespawn(a))}`].join(" · "),
      href: placeHref(lang, a.id),
    };
  }
  for (const c of cavesOf(mapId)) {
    out[`cave-${c.id}`] = { title: name(c.name, lang), line: `${t(lang, "map.kind.cave")} · ${levels(lang, c.levelMin, c.levelMax)}`, href: placeHref(lang, c.id) };
  }
  for (const p of load("portals").portals.filter((x) => x.map === mapId && x.kind !== "cave")) {
    const target = getMapInfo(p.target);
    if (!target) continue;
    out[`portal-${p.id}`] = {
      title: name(target.name, lang),
      line: `${t(lang, `map.kind.${p.kind}` as Parameters<typeof t>[1])} · ${levels(lang, target.minLevel, target.maxLevel)}`,
      href: placeHref(lang, p.target),
    };
  }
  for (const w of waysOf(mapId)) {
    const target = getMapInfo(w.from === mapId ? w.to : w.from);
    if (!w.name || !target) continue;
    out[`portal-${w.id}_${mapId}`] = { title: name(w.name, lang), line: `${name(target.name, lang)} · ${t(lang, "map.passFrom", { n: w.minLevel })}`, href: placeHref(lang, target.id) };
  }
  for (const b of load("bosses").bosses.filter((x) => x.gateCave === mapId)) {
    out[`boss-${b.id}`] = { title: name(b.name, lang), line: `${t(lang, "rank.boss")} · ${t(lang, "level", { level: b.level })}`, href: placeHref(lang, b.dungeon) };
  }
  for (const b of load("bosses").world.filter((x) => x.map === mapId)) {
    out[`boss-${b.id}`] = { title: name(b.name, lang), line: `${t(lang, "worldboss.rank")} · ${name(b.place.name, lang)}`, href: placeHref(lang, b.id) ?? sectionHref(lang, "bosses", b.id) };
  }
  const monsterNames = new Map(load("monsters").monsters.map((m) => [m.id, m]));
  for (const g of load("areas").groups[mapId] ?? []) {
    if (g.variant === "normal") continue;
    const kinds = g.kinds.map((k) => name(monsterNames.get(k)?.variants[g.variant]?.name ?? monsterNames.get(k)?.name, lang));
    out[`group-${g.id}`] = {
      title: kinds.join(" / "),
      line: [levels(lang, g.levelMin, g.levelMax), name(load("mechanics").variants[g.variant]?.name, lang), g.respawnMax > 0 ? respawn(g.respawnMin, g.respawnMax) : t(lang, "respawn.cleared")].filter(Boolean).join(" · "),
    };
  }
  const services = load("npcs").services;
  for (const n of npcs().filter((x) => x.map === mapId && !x.decoration)) {
    const role = n.role ? name(n.role, lang) : "";
    const list = n.services.filter((s) => s !== "talk" && s !== "story").map((s) => name(services[s], lang).replace(/ ›$/, ""));
    out[`npc-${n.id}`] = { title: name(n.name, lang), line: [role, list.join(", ")].filter(Boolean).join(" · ") };
  }
  return out;
}

/** The signs drawn on a map, in the order of the legend: only what is drawn there. */
export function legendFor(lang: Lang, kind: string, mapId: string): { cls: string; label: string }[] {
  const svg = loadMapSvg(mapId);
  const passages = /class="mk m-(portal|gate|pass)"/.test(svg)
    ? [{ cls: "portal", label: t(lang, /m-pass/.test(svg) ? "map.kind.pass" : "map.legend.portal") }]
    : /class="mk m-exit"/.test(svg)
      ? [{ cls: "exit", label: t(lang, "map.legend.exit") }]
      : [];
  if (kind === "city") {
    return [{ cls: "npc", label: t(lang, "map.legend.npc") }, ...passages];
  }
  const ranks = new Set((load("areas").groups[mapId] ?? []).map((g) => g.variant));
  const elites = (["elite", "elite2"] as const)
    .filter((v) => ranks.has(v))
    .map((v) => ({ cls: v, label: name(load("mechanics").variants[v]?.name, lang) }));
  if (kind === "cave") {
    return [
      ...elites,
      ...(load("bosses").bosses.some((b) => b.gateCave === mapId) ? [{ cls: "boss", label: t(lang, "map.legend.boss") }] : []),
      ...(/class="mk m-dungeon"/.test(svg) ? [{ cls: "cave", label: t(lang, "map.kind.dungeon") }] : []),
      ...passages,
    ];
  }
  return [
    { cls: "area", label: t(lang, "region.areas") },
    ...(cavesOf(mapId).length > 0 ? [{ cls: "cave", label: t(lang, "map.legend.cave") }] : []),
    ...(load("bosses").world.some((b) => b.map === mapId) ? [{ cls: "boss", label: t(lang, "worldboss.rank") }] : []),
    ...elites,
    ...passages,
    { cls: "npc", label: t(lang, "map.legend.npc") },
  ];
}

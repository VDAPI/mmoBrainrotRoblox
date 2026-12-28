// Where an item comes from and what it is used for (S40, build time): source cards of the item page (monsters with
// the chance of this exact item, bosses, shops with the price and NPC, alchemy, quests, fishing, gathering) and the
// "used for" lists of materials. Numbers from items.json sources; links through sectionHref (pages not ready = text).
import type { Item } from "../data/types";
import type { Lang } from "../i18n/routes";
import { bossHref, finalLevels, monsterHref, placesOf } from "./bestiary";
import { getBoss, getWorldBoss, getItem, getMap, getMonster, items, load, rarities } from "./data";
import { bossSure, worldClasses } from "./bossitems";
import { formatChance, formatNumber } from "./format";
import { craftRecipe, forgeOnly, isGenerated } from "./items";
import { name, t, type Key } from "./i18n";
import { mechanicsHref } from "./links";
import { mapHref, mapLinkFor, spotName } from "./world";
import { sectionHref } from "./sections";

export interface SourceCard {
  kind: "monster" | "boss" | "shop" | "alchemy" | "quest" | "fishing" | "chest" | "gathering" | "crafting" | "page";
  title: string;
  href: string | null;
  line: string;
  chance?: string;
  sort: number; // higher first
  monster?: { id: string; variant: "normal" | "elite" | "elite2" | "boss" };
  item?: string; // the item whose icon stands for the source (first ingredient, gathered loot, a fish)
}

/** Line icons (32 px grid) of the sources that have neither a monster nor an item to show. */
export const SOURCE_ICONS: Partial<Record<SourceCard["kind"], string>> = {
  crafting: "M7 24h18 M10 20h12l-2-5h5c0-3-3-5-6-5H7c0 3 2 5 4 5z",
  shop: "M6 12h20v14H6z M11 12V9a5 5 0 0 1 10 0v3",
  quest: "M9 5h14v22H9z M16 11v7 M16 22v1",
  page: "M6 7c4-1 7 0 10 2 3-2 6-3 10-2v17c-4-1-7 0-10 2-3-2-6-3-10-2z M16 9v17",
};

/** A range of chances in percent (`byRarity`) as text: "0,2%" or "0,17–0,25%" when it depends on the class. */
export function chanceRange([low, high]: number[], lang: Lang): string {
  const [a, b] = [formatChance(low / 100, lang), formatChance(high / 100, lang)];
  return a === b ? a : a.startsWith("<") ? `≤ ${b}` : `${a.slice(0, -1)}–${b}`;
}

/** The rarities a monster or a boss drops an item in, low to high. */
export function dropRarities(item: Item): string[] {
  const s = item.sources;
  return rarities()
    .map((r) => r.key as string)
    .filter((k) => [...s.monsters, ...s.bosses].some((x) => x.byRarity?.[k] || ("rarities" in x && (x.rarities as string[] | undefined)?.includes(k))));
}

/** Source cards of an item; equipment is asked for one rarity at a time (`rarity`), with the chance of exactly that. */
export function itemSources(item: Item, lang: Lang, rarity?: string): SourceCard[] {
  const out: SourceCard[] = [];
  const s = item.sources;
  const equipment = rarity !== undefined;
  const variants = load("mechanics").variants;
  for (const src of s.monsters) {
    const m = getMonster(src.monster);
    if (!m) continue;
    const v = (src.variant as "normal" | "elite" | "elite2") ?? "normal";
    const info = m.variants[v];
    if (!info) continue;
    const own = rarity === undefined ? undefined : src.byRarity?.[rarity];
    if (equipment && !own) continue;
    const [min, max] = finalLevels(info);
    const place = placesOf(m, v, lang)[0]?.name ?? "";
    out.push({
      kind: "monster",
      title: name(info.name, lang),
      href: monsterHref(lang, m.id, v),
      line: [name(variants[v]?.name, lang), min === max ? t(lang, "level", { level: min }) : t(lang, "levelRangeCap", { min, max }), place].filter(Boolean).join(" · "),
      chance: own ? chanceRange(own, lang) : formatChance(src.chance, lang),
      sort: own ? own[1] / 100 : src.chance,
      monster: { id: m.id, variant: v },
    });
  }
  for (const src of s.bosses) {
    // WIKI-3: a world boss's own items (bosses.json `world`)
    const b = getBoss(src.boss) ?? getWorldBoss(src.boss);
    if (!b) continue;
    const own = rarity === undefined ? undefined : src.byRarity?.[rarity];
    if (equipment && !own && !(src.rarities as string[] | undefined)?.includes(rarity)) continue;
    const world = "map" in b;
    // the kill (fight) that makes a Mythic or Legendary of this boss certain: any of them, not this item
    const sure = own && rarity ? bossSure(b.id, rarity, lang) : null;
    out.push({
      kind: "boss",
      title: name(b.name, lang),
      href: bossHref(lang, b.id),
      line: [t(lang, world ? "worldboss.rank" : "rank.boss"), t(lang, "level", { level: b.level }), sure, "map" in b && src.personal ? t(lang, "item.src.dropsFor", { classes: worldClasses(b.id, item.id, lang) }) : null, equipment && !own ? t(lang, "item.src.yourLevel") : null].filter(Boolean).join(" · "),
      chance: own ? chanceRange(own, lang) : equipment ? undefined : formatChance(src.chance, lang),
      sort: src.personal ? 2 : own ? own[1] / 100 + 1 : equipment ? 1 : src.chance + 1,
      monster: { id: b.id, variant: "boss" },
    });
  }
  for (const c of equipment ? s.crafting : []) {
    const r = craftRecipe(c.recipe);
    if (!r || r.rarity !== rarity) continue;
    const page = sectionHref(lang, "crafting");
    out.push({ kind: "crafting", title: t(lang, "item.src.forge"), href: page ? `${page}#blacksmith` : null, line: t(lang, "item.src.forgeLine", { gold: formatNumber(r.gold, lang) }), sort: 2.8 });
  }
  const shops = load("shops").shops;
  const npcs = load("npcs").npcs;
  for (const src of s.shops) {
    if (equipment && rarity !== rarities()[0].key) continue; // traders sell Common gear
    const shop = shops.find((x) => x.id === src.shop);
    const npc = npcs.find((n) => shop?.npcs.includes(n.id));
    out.push({
      kind: "shop",
      title: npc ? name(npc.name, lang) : src.shop,
      href: npc ? mapHref(lang, mapLinkFor(npc.id)) : null,
      line: [t(lang, "item.src.shop"), npc ? name(getMap(npc.map)?.name, lang) : null, `${formatNumber(src.gold, lang)} ${t(lang, "item.gold")}`, shop?.weekly ? t(lang, "item.src.weekly") : null].filter(Boolean).join(" · "),
      sort: 3,
    });
  }
  const recipes = load("recipes").recipes;
  for (const id of s.alchemy) {
    const r = recipes.find((x) => x.id === id);
    if (!r) continue;
    out.push({
      kind: "alchemy",
      title: t(lang, "item.src.alchemy"),
      href: sectionHref(lang, "crafting") ? `${sectionHref(lang, "crafting")}#alchemy` : null,
      line: r.ingredients.map((i) => `${name(getItem(i.id)?.name, lang)} ×${i.n}`).join(", "),
      sort: 2.5,
      item: r.ingredients[0]?.id,
    });
  }
  const quests = load("quests");
  for (const q of s.quests) {
    const quest = [...quests.main, ...quests.side].find((x) => x.id === q.quest);
    out.push({
      kind: "quest",
      title: quest ? name(quest.title, lang) : q.quest,
      href: sectionHref(lang, "quests", q.quest),
      line: `${t(lang, "item.src.quest")} · ×${q.n}`,
      sort: 2.4,
    });
  }
  if (s.starting) out.push({ kind: "page", title: t(lang, "item.src.starting"), href: null, line: t(lang, "item.src.startingLine"), sort: 3 });
  if (!equipment) out.push(...contractSources(item, lang));
  if (!equipment && s.dismantle) {
    const from = rarities().filter((r) => (load("crafting").dismantle as Record<string, { id: string }[] | undefined>)[r.key]?.some((x) => x.id === item.id));
    const page = sectionHref(lang, "crafting");
    out.push({ kind: "crafting", title: t(lang, "item.src.dismantle"), href: page ? `${page}#dismantle` : null, line: t(lang, "item.src.dismantleLine", { list: from.map((r) => name(r.name, lang)).join(", ") }), sort: 2.6 });
  }
  const gather = load("gather");
  const nodes = gather.nodes;
  for (const g of s.gathering) {
    const node = nodes.find((n) => n.id === g.node);
    // where it grows: the maps by the number of nodes, then the caves
    const maps = Object.entries(gather.placements)
      .map(([map, list]) => ({ map, n: list.filter((p) => p.kind === g.node).length }))
      .filter((x) => x.n > 0)
      .sort((a, b) => b.n - a.n);
    const inCaves = load("caves").caves.some((c) => c.ores.includes(g.node));
    out.push({
      kind: "gathering",
      title: node ? name(node.name, lang) : g.node,
      href: maps[0] ? mapHref(lang, { m: maps[0].map, l: "gather", n: g.node }) : null,
      line: [
        [...maps.map((x) => name(getMap(x.map)?.name, lang)), inCaves ? t(lang, "item.src.caves") : ""].filter(Boolean).join(", "),
        node?.tool ? name(getItem(node.tool)?.name, lang).toLowerCase() : "",
        t(lang, "item.src.pieces", { n: g.min === g.max ? g.min : `${g.min}–${g.max}` }),
      ].filter(Boolean).join(" · "),
      chance: formatChance(g.chance, lang),
      sort: 1 + g.chance,
      item: item.id,
    });
  }
  for (const f of s.fishing) {
    out.push({
      kind: "fishing",
      title: spotName(f.spot, lang),
      href: sectionHref(lang, "crafting") ? `${sectionHref(lang, "crafting")}#fishing` : null,
      line: t(lang, "item.src.fishing.fish"),
      chance: formatChance(f.chance, lang),
      sort: 1 + f.chance,
      item: item.id,
    });
  }
  if (s.fishingChest) {
    out.push({ kind: "chest", title: t(lang, "item.src.chest"), href: mechanicsHref(lang, "fishing"), line: t(lang, "item.src.fishing"), sort: 0.5, item: "fishing_rod" });
  }
  // the Master Angler's rods (fish.json): sold outside the shops
  const rod = load("fish").rods.find((r) => r.id === item.id);
  const angler = npcs.find((n) => n.services.includes("angler"));
  if (rod && angler) {
    out.push({
      kind: "shop",
      title: name(angler.name, lang),
      href: mapHref(lang, mapLinkFor(angler.id)),
      line: [t(lang, "item.src.shop"), name(getMap(angler.map)?.name, lang), `${formatNumber(rod.gold, lang)} ${t(lang, "item.gold")}`, rod.level > 1 ? t(lang, "item.src.from", { n: rod.level }) : null].filter(Boolean).join(" · "),
      sort: 3,
    });
  }
  // the arena shop: Arena Tokens only, a few items a week
  for (const e of load("arena").shop) {
    if (e.item !== item.id) continue;
    const { minLevel: level, maxLevel } = e;
    out.push({
      kind: "shop",
      title: t(lang, "item.src.arena"),
      href: mechanicsHref(lang, "arena"),
      line: [t(lang, "item.src.tokens", { n: e.tokens }), (e.n ?? 1) > 1 ? `×${e.n}` : null, e.weekly ? t(lang, "item.src.perWeek", { n: e.weekly }) : null, level ? (maxLevel ? t(lang, "levelRangeCap", { min: level, max: maxLevel }) : t(lang, "item.src.from", { n: level })) : null].filter(Boolean).join(" · "),
      sort: 2.3,
    });
  }
  for (const o of s.wanderer ?? []) {
    const price =
      o.marks !== undefined ? t(lang, "item.src.marks", { n: formatNumber(o.marks, lang) })
      : o.goldPerLevel !== undefined ? t(lang, "item.src.goldPerLevel", { n: formatNumber(o.goldPerLevel, lang) })
      : o.goldShare !== undefined ? t(lang, "item.src.goldShare", { pct: Math.round(o.goldShare * 100) })
      : `${formatNumber(o.gold ?? 0, lang)} ${t(lang, "item.gold")}`;
    out.push({
      kind: "shop",
      title: t(lang, "mech.topic.wanderer"),
      href: mechanicsHref(lang, "wanderer"),
      line: [t(lang, o.rare ? "item.src.rare" : "item.src.sometimes"), o.n > 1 ? `×${o.n}` : null, price, o.minLevel > 1 ? t(lang, "item.src.from", { n: o.minLevel }) : null, o.map ? name(getMap(o.map)?.name, lang) : null].filter(Boolean).join(" · "),
      sort: 2.2,
    });
  }
  // an activity with its own page: how to get the item is told there
  // (the fishing page has a row of its own only when no fishing spot or chest is listed)
  // deep fish, finds and legends: the spots, and the water a rod has to reach
  const special = s.page === "fishing" && !rod && s.fishing.length === 0
    ? load("fish").spots.flatMap((spot) => {
        const kind = spot.finds.some((x) => x.id === item.id) ? "find" : spot.legendary === item.id ? "legend" : (spot.deep ?? []).some((x) => x.id === item.id) ? "deep" : null;
        return kind ? [{ spot, kind }] : [];
      })
    : [];
  for (const { spot, kind } of special) {
    out.push({
      kind: "fishing",
      title: spotName(spot.id, lang),
      href: mechanicsHref(lang, "fishing"),
      line: [t(lang, `item.src.fishing.${kind}` as Key), t(lang, "block.fish.waterN", { w: t(lang, `block.fish.water.${spot.water}` as Key) })].join(" · "),
      sort: 1.5,
      item: item.id,
    });
  }
  if ((s.page === "fishing" && !rod && s.fishing.length === 0 && special.length === 0 && !s.fishingChest) || s.page === "pets" || s.page === "cauldron") {
    out.push({ kind: "page", title: t(lang, `mech.topic.${s.page}` as Key), href: mechanicsHref(lang, s.page), line: t(lang, "item.src.page"), sort: 2.6 });
  }
  const pages = [...(load("premium").shop.some((x) => x.item === item.id) ? ["premiumShop"] : []), ...(item.id === "hrimvald_seal" ? ["worldBoss"] : [])];
  for (const topic of pages) out.push({ kind: "page", title: t(lang, `mech.topic.${topic}` as Key), href: mechanicsHref(lang, topic), line: t(lang, "item.src.page"), sort: 0.4 });
  // chests and offers that roll gear for the character's own level and class
  if (rarity && isGenerated(item) && !forgeOnly(item, rarity)) {
    for (const c of load("items").gearChests) {
      if (item.requiredLevel < c.minLevel || !(c.rarities as string[]).includes(rarity)) continue;
      out.push({ kind: c.topic === "wanderer" ? "shop" : "page", title: t(lang, `mech.topic.${c.topic}` as Key), href: mechanicsHref(lang, c.topic), line: t(lang, "item.src.yourLevel"), sort: 0 });
    }
  }
  return out.sort((a, b) => b.sort - a.sort);
}

/** What the contracts give: the daily and weekly ones, their chests, a character without EXP, the Hunter's Marks shop. */
function contractSources(item: Item, lang: Lang): SourceCard[] {
  const out: SourceCard[] = [];
  const { daily, weekly, contracts } = load("quests");
  const has = (list: { id: string }[]) => list.some((x) => x.id === item.id);
  const page = mechanicsHref(lang, "dailies");
  const levels = (list: { level: number }[]) => {
    const all = list.map((x) => x.level);
    const [min, max] = [Math.min(...all), Math.max(...all)];
    // the tables end at level 100 or at the next step of five levels
    return max >= 100 ? (min > 1 ? t(lang, "item.src.from", { n: min }) : null) : t(lang, "levelRangeCap", { min, max: max + 4 });
  };
  const rewards: [Key, { level: number }[]][] = [
    ["item.src.daily", daily.templates.flatMap((x) => x.byLevel).filter((x) => has(x.reward.items))],
    ["item.src.dailyChest", (daily.set?.bonus ?? []).filter((x) => has(x.items))],
    ["item.src.weekly.contract", weekly.templates.flatMap((x) => x.byLevel).filter((x) => has(x.reward.items))],
    ["item.src.weeklyChest", (weekly.bonus ?? []).filter((x) => has(x.items))],
  ];
  for (const [title, rows] of rewards) {
    if (rows.length > 0) out.push({ kind: "quest", title: t(lang, title), href: page, line: [t(lang, "item.src.reward"), levels(rows)].filter(Boolean).join(" · "), sort: 2.35 });
  }
  const noExp = daily.set?.noExp;
  if (noExp?.contract === item.id) out.push({ kind: "quest", title: t(lang, "item.src.daily"), href: page, line: t(lang, "item.src.noExp"), sort: 2.34 });
  if (noExp?.chest === item.id) out.push({ kind: "quest", title: t(lang, "item.src.dailyChest"), href: page, line: t(lang, "item.src.noExp"), sort: 2.34 });
  const master = load("npcs").npcs.find((n) => n.id === contracts.huntmaster);
  for (const e of contracts.shop) {
    if (e.item !== item.id || !master) continue;
    out.push({
      kind: "shop",
      title: name(master.name, lang),
      href: mapHref(lang, mapLinkFor(master.id)),
      line: [t(lang, "item.src.shop"), t(lang, "item.src.marks", { n: e.marks }), (e.n ?? 1) > 1 ? `×${e.n}` : null, e.maxLevel ? t(lang, "levelRangeCap", { min: e.minLevel ?? 1, max: e.maxLevel }) : e.minLevel ? t(lang, "item.src.from", { n: e.minLevel }) : null].filter(Boolean).join(" · "),
      sort: 2.3,
    });
  }
  return out;
}

/** The other levels of a generated type that have a source in a rarity. */
export function tiersWith(item: Item, rarity: string, lang: Lang): Item[] {
  return items()
    .filter((x) => x.type === item.type && isGenerated(x) && itemSources(x, lang, rarity).length > 0)
    .sort((a, b) => a.requiredLevel - b.requiredLevel);
}

/** Alchemy recipes that use an item and their results. */
export function usedInAlchemy(item: Item): { recipe: string; result: string; n: number }[] {
  const recipes = load("recipes").recipes;
  return (item.usedFor?.alchemy ?? [])
    .map((id) => recipes.find((r) => r.id === id))
    .filter((r): r is NonNullable<typeof r> => r !== undefined)
    .map((r) => ({ recipe: r.id, result: r.result.id, n: r.result.n }));
}

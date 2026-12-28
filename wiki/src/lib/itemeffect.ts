// What a used item does, in one sentence (item page): potions, blessings, elixirs, oils and backpacks have no
// description of their own in the game, their tooltip shows the numbers.
import type { Item } from "../data/types";
import type { Lang } from "../i18n/routes";
import { statName, statValue } from "./blocks";
import { load } from "./data";
import { formatChance, formatDuration, formatNumber } from "./format";
import { name, t, type Key } from "./i18n";

export function itemEffect(item: Item, lang: Lang): string | null {
  if (item.capacity) return t(lang, "item.effect.capacity", { n: item.capacity });
  const use = item.use as { kind?: string; target?: string; resource?: string; pct?: number } | undefined;
  const file = load("blessings");
  switch (use?.kind) {
    case "potion":
      return use.pct && use.resource ? t(lang, `item.effect.${use.resource}` as Key, { pct: formatNumber(use.pct, lang) }) : null;
    case "blessing": {
      const b = file.blessings.find((x) => x.item === item.id);
      if (!b) return null;
      const list = Object.entries(b.stats).map(([s, v]) => `${statName(s, lang)} ${statValue(s, v, lang)}`);
      return t(lang, "item.effect.timed", { list: list.join(", "), time: formatDuration(file.duration, lang) });
    }
    case "elixir": {
      const e = file.elixirs.find((x) => x.stat === use.target);
      return e ? t(lang, "item.effect.timed", { list: `${name(e.name, lang)} +${formatNumber(file.elixirValue, lang)}%`, time: formatDuration(file.elixirDuration, lang) }) : null;
    }
    case "oil": {
      const family = load("monsters").families[use.target ?? ""];
      return family ? t(lang, "item.effect.oil", { pct: formatNumber(file.oilValue, lang), family: name(family.name, lang), time: formatDuration(file.oilDuration, lang) }) : null;
    }
    case "strange": {
      const brew = load("cauldron").useful.find((x) => x.id === item.id);
      return brew ? t(lang, "item.effect.timed", { list: name(brew.effect, lang).replace(/ %/g, "%"), time: formatDuration(brew.minutes * 60, lang) }) : null;
    }
    default:
      return null;
  }
}

/** What a rod does in numbers, instead of the game's "a wider zone, quicker bites". */
export function rodEffect(id: string, lang: Lang): string | null {
  const rod = load("fish").rods.find((r) => r.id === id);
  if (!rod) return null;
  const waters = ["fresh", "coastal", "deep", "lava", "ice"].filter((w) => rod.waters.includes(w)).map((w) => t(lang, `block.fish.water.${w}` as Key));
  const pct = (n: number) => formatNumber(Math.round(Math.abs(n - 1) * 100), lang);
  return [
    t(lang, "item.effect.rodWaters", { list: waters.join(", ") }),
    rod.base.zone > 1 ? t(lang, "item.effect.rodBetter", { zone: pct(rod.base.zone), bite: pct(rod.base.bite) }) : "",
    t(lang, "item.effect.rod", { find: formatChance(rod.base.find, lang), range: rod.range }),
  ].filter(Boolean).join(" ");
}

/** How soon the next potion of the kind works (page only, the list is short). */
export function potionCooldown(item: Item, lang: Lang): string {
  return (item.use as { kind?: string } | undefined)?.kind === "potion" ? t(lang, "item.effect.cooldown", { n: load("mechanics").config.PotionCooldown }) : "";
}

/** What a rod gains at its highest level. */
export function rodTop(id: string, lang: Lang): string | null {
  const rod = load("fish").rods.find((r) => r.id === id);
  if (!rod) return null;
  const pct = (n: number) => formatNumber(Math.round(Math.abs(n - 1) * 100), lang);
  return t(lang, "item.effect.rodTop", { max: rod.upgrades.length, zone: pct(rod.top.zone), bite: pct(rod.top.bite), find: formatChance(rod.top.find, lang) });
}

/** The description of an item for its page: a material's bare "A monster part." says less than what it is used for. */
export function pageNote(item: Item, lang: Lang): string {
  const desc = item.desc ? name(item.desc, lang) : "";
  // the tooltip beside it already says that the item is bound
  const text = (itemEffect(item, lang) ? desc : itemNote(item, lang)).replace(/ (Związany z kontem|Account-bound)\.$/, "");
  return [text, item.useHint ? name(item.useHint, lang) : ""].filter(Boolean).join(" ");
}

/** One line for the item list: the effect, else the game's description, else what the material is used for. */
export function itemNote(item: Item, lang: Lang): string {
  const effect = itemEffect(item, lang);
  if (effect) return effect;
  const uses = [
    (item.usedFor?.crafting ?? 0) > 0 ? "forge" : null,
    (item.usedFor?.alchemy ?? []).length > 0 ? "alchemy" : null,
    (item.usedFor?.upgrade ?? []).length > 0 ? "upgrade" : null,
  ].filter((x) => x !== null);
  const desc = item.desc ? name(item.desc, lang) : "";
  // "A monster part." or "A smithing material." alone says nothing the type does not
  if (uses.length === 0 || desc.replace(/\.$/, "").includes(". ") || desc.split(" ").length > 5) return desc;
  return t(lang, "item.note.uses", { list: uses.map((u) => t(lang, `item.note.${u}` as Key)).join(", ") });
}

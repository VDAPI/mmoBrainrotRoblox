// What a used item does, in one sentence (item page): potions, blessings, elixirs, oils and backpacks have no
// description of their own in the game, their tooltip shows the numbers.
import type { Item } from "../data/types";
import type { Lang } from "../i18n/routes";
import { statName, statValue } from "./blocks";
import { load } from "./data";
import { formatDuration, formatNumber } from "./format";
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
    default:
      return null;
  }
}

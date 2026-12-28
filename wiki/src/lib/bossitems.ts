// How the named items of a boss drop (boss items page, item page): the personal roll of a dungeon boss per kill, the
// roll of a world boss per rewarded fight. Numbers from bosses.json.
import type { Lang } from "../i18n/routes";
import { getBoss, getItem, getWorldBoss, load } from "./data";
import { formatChance, formatNumber } from "./format";
import { name, t } from "./i18n";
import { forgeOnly } from "./items";

const oneDecimal = (v: number, lang: Lang) => formatNumber(Math.round(v * 10) / 10, lang);
const share = (v: number, lang: Lang) => t(lang, v === 0.5 ? "bossItems.half" : "bossItems.third");

/** The rule of a boss's Mythics (its named items) or Legendaries (its class weapons). */
export function bossRuleText(id: string, lang: Lang, rarity = "mythic"): string {
  const boss = getBoss(id);
  if (boss) {
    const legendary = rarity === "legendary";
    const m = legendary ? boss.personal.legendary : boss.personal.mythic;
    return t(lang, legendary ? "bossItems.howLegend" : "bossItems.how", {
      chance: formatChance(m.chance, lang),
      step: formatChance(m.step, lang),
      hard: m.hard,
      kills: oneDecimal(m.expectedKills, lang),
      sure: m.sureAt,
      share: share(legendary ? load("bosses").legendShare : load("bosses").namedShare, lang),
    });
  }
  const world = getWorldBoss(id);
  if (!world) return "";
  const m = world.reward.named;
  return t(lang, "bossItems.howWorld", { chance: formatChance(m.chance, lang), step: formatChance(m.step, lang), kills: oneDecimal(m.expectedFights, lang), sure: m.pityAt });
}

/** The classes none of whose items is among the named drops of a dungeon boss: their Mythic is always an ordinary one. */
export function noNamedClasses(id: string, lang: Lang): string | null {
  const dropped = (getBoss(id)?.loot.named ?? []).map((x) => getItem(x)).filter((x) => x !== undefined && !forgeOnly(x, "mythic"));
  const without = load("classes").classes.filter((c) => !dropped.some((x) => !x!.classes || (x!.classes as string[]).includes(c.id)));
  return getBoss(id) && without.length > 0 ? t(lang, "bossItems.noneFor", { classes: without.map((c) => name(c.name, lang)).join(", ") }) : null;
}

/** "some Mythic by kill 60": what the guarantee of a boss covers (null for the rarities without one). */
export function bossSure(id: string, rarity: string, lang: Lang): string | null {
  const boss = getBoss(id);
  if (rarity !== "mythic" && rarity !== "legendary") return null;
  if (boss) return t(lang, `item.src.sureKill.${rarity}`, { n: boss.personal[rarity].sureAt });
  const world = getWorldBoss(id);
  return world && rarity === "mythic" ? t(lang, "item.src.sureFight", { n: world.reward.named.pityAt }) : null;
}

/** The classes a world boss drops one of its named items for (its reward has a list per class). */
export function worldClasses(id: string, item: string, lang: Lang): string {
  const ids = getWorldBoss(id)?.reward.named.items.filter((x) => x.id === item).map((x) => x.class as string) ?? [];
  return load("classes").classes.filter((c) => ids.includes(c.id)).map((c) => name(c.name, lang)).join(", ");
}

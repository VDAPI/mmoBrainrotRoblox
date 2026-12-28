// How the named items of a boss drop (boss items page, item page): the personal roll of a dungeon boss per kill, the
// roll of a world boss per rewarded fight. Numbers from bosses.json.
import type { Lang } from "../i18n/routes";
import { getBoss, getWorldBoss } from "./data";
import { formatChance, formatNumber } from "./format";
import { t } from "./i18n";

export function bossRuleText(id: string, lang: Lang): string {
  const oneDecimal = (v: number) => formatNumber(Math.round(v * 10) / 10, lang);
  const boss = getBoss(id);
  if (boss) {
    const m = boss.personal.mythic;
    return t(lang, "bossItems.how", { chance: formatChance(m.chance, lang), step: formatChance(m.step, lang), hard: m.hard, kills: oneDecimal(m.expectedKills), sure: m.sureAt });
  }
  const world = getWorldBoss(id);
  if (!world) return "";
  const m = world.reward.named;
  return t(lang, "bossItems.howWorld", { chance: formatChance(m.chance, lang), step: formatChance(m.step, lang), kills: oneDecimal(m.expectedFights), sure: m.pityAt });
}

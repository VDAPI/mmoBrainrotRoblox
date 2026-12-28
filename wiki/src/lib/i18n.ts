import { en } from "../i18n/en";
import { pl, type Key } from "../i18n/pl";
import type { Lang } from "../i18n/routes";
import { pluralForm } from "./format";

export type { Key };

const TABLES: Record<Lang, Record<Key, string>> = { pl, en };

/** Interface text of the wiki with {placeholders} replaced. */
/** A number and its unit stay on one line ("3 s", "8 st."), also where the number is still a placeholder ("{n} s"). */
const UNIT = /([\d}]) (?=(?:s|min|h|st\.|studs?)(?![\p{L}\p{N}]))/gu;
const joined = (text: string): string => text.replace(UNIT, "$1\u00A0");

export function t(lang: Lang, key: Key, args?: Record<string, string | number>): string {
  const text = TABLES[lang][key] ?? pl[key] ?? key;
  if (!args) {
    return joined(text);
  }
  return joined(text.replace(/\{(\w+)\}/g, (whole, name: string) => (name in args ? String(args[name]) : whole)));
}

/** A rarity as an adjective of a neuter noun ("błogosławieństwo": Zwykłe, Heroiczne); English has one form. */
export const neuter = (rarity: string, lang: Lang): string => (lang === "pl" ? rarity.replace(/y$/, "e") : rarity);

/** A game text { pl, en } in a language. */
export function name(value: { pl: string; en: string } | undefined | null, lang: Lang): string {
  return value ? joined(value[lang]) : "";
}

/** "10 wyników" / "1 result". */
export function results(lang: Lang, n: number): string {
  const form = pluralForm(n, lang);
  return `${n} ${t(lang, `results.${form}`)}`;
}

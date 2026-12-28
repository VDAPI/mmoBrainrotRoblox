// Item page model (S40): the language-neutral detail of one item (built from the export by src/lib/items.ts, served
// as /data/items/<id>.json) and pure functions on it — the tooltip, the main stat, the list rarity, bonus texts.
// No data imports: the islands use this module with the detail they fetched or got as props.
import { formatNumber } from "./format";

export type Lang = "pl" | "en";
export type Name = { pl: string; en: string };

export interface StatRow {
  key: string; // "dmg", "mdmg", "speed" (weapon) or a base stat key ("armor", "hp", "physAtkPct", ...)
  label?: Name; // base stats; weapon rows use the interface labels
  values: number[]; // +0..+9 (speed: one value)
  pct: boolean;
  decimals?: number;
}

export interface UpgradeStepInfo {
  to: number;
  chance: number;
  failTo?: number;
  protectedTo: number;
  statMultiplier: number;
}

export interface UpgradeCostInfo {
  gold: number;
  materials: { id: string; n: number }[];
}

export interface PoolBonus {
  id: string;
  name: Name; // game template "+{v}% ..."
  percent: boolean;
  decimals: number;
  range: Record<string, [number, number]>; // rarity -> value range on this item's tier
  chance: Record<string, number>; // rarity -> chance of the line (export Monte Carlo)
  boost: boolean; // S68: weight 3 on this type for the chosen class (the line suits the trait)
  variants?: Name[]; // S68: a family / class marker row: the families or classes it becomes
  over?: "family" | "class"; // S68: what the variants are
}

export type BonusTier = "regular" | "legendary" | "mythic";

export interface TraitDetail {
  id: string;
  name: Name;
  info: Record<string, Name[]>; // what it does, rarity -> +0..+9
  pvp: Name;
  cap?: Name;
  line: Record<string, Name[]>; // rarity -> +0..+9
}

export interface RarityInfo {
  key: string;
  name: Name;
  bonusMin: number;
  bonusMax: number;
  legendaryEffects: number; // S134g: skill effects (were legendary / mythic lines)
  mythicEffects: number;
}

/** S134g: a skill effect of a Legendary / Mythic item (items.json `effects`). */
export interface EffectRef {
  id: string;
  name: Name;
  line: Name;
  skillName: Name;
  tier: "legendary" | "mythic";
  className: Name;
}

export interface MaterialRef {
  id: string;
  name: Name;
  glyph: string;
  color: string;
  rarity: string;
  icon: string | null;
}

export interface ItemDetail {
  id: string;
  name: Name;
  nameByElement?: Record<string, Name>;
  category: string;
  categoryName: Name;
  type: string;
  typeName: Name;
  slot?: string;
  slotName?: Name;
  classes: { id: string; name: Name }[];
  allClasses: boolean;
  tier?: number;
  level: number;
  equipment: boolean;
  generated: boolean; // a <type>_<tier> item (tiers, random bonuses)
  rarities: RarityInfo[];
  stats: Record<string, StatRow[]>; // rarity -> rows
  value: Record<string, number[]>;
  noSell: boolean;
  bind: boolean;
  stackable: boolean;
  maxStack: number;
  glyph: string;
  color: string;
  desc?: Name;
  fixed?: { text: Name; tier: BonusTier }[];
  trait?: TraitDetail; // S68: the type's trait
  poolClasses: { id: string; name: Name }[]; // S68: classes with their own pool (chances and x3 weights)
  pool?: Record<string, PoolBonus[]>; // S68: class -> rows
  effectPool?: Record<string, { legendary: EffectRef[]; mythic: EffectRef[] }>; // S134g: class -> effects it can roll
  fixedEffects?: EffectRef[]; // S134g: a named item's fixed effects (every class that can wear it)
  upgrade?: { steps: UpgradeStepInfo[]; costs: Record<string, UpgradeCostInfo[]> };
  materials: Record<string, MaterialRef>; // upgrade / crafting materials by id
  icon: string | null; // base URL without "-64.webp" / "-128.webp"
  iconHd?: string | null; // WIKI-GRAFIKA: 256 px file of an owner's picture (2x screens of the 128 px icon)
  iconByElement?: Record<string, string | null>;
  elements?: { id: string; name: Name }[];
}

export interface TooltipLabels {
  dmg: string;
  mdmg: string;
  speed: string;
  req: string;
  level: string; // "Poz. {level}"
  value: string;
  randomBonus: string;
  legendaryBonus: string;
  mythicBonus: string;
  classEffects: string; // "Efekt zależny od klasy ({n})"
  stack: string; // "Stos do {n}"
}

export interface TooltipRow {
  label: string;
  value: string;
  unmet?: boolean;
}

export interface TooltipData {
  id: string;
  name: string;
  rarity: string;
  rarityName: string;
  type: string;
  up: number;
  pips: boolean;
  rows: TooltipRow[]; // weapon / base stats
  trait?: { name: string; line: string }; // S68: the trait section, after the stats
  bonuses: { text: string; tier: BonusTier; random?: boolean; ofClass?: string }[]; // ofClass: works only for that class
  classEffects?: string; // the heading of the folded lines, when each class has its own effect
  meta: TooltipRow[]; // S68: requirement, value and stack, after the lines (STATY 11 order, as in the game)
  flavor?: string;
  bind: boolean;
  glyph: string;
  color: string;
  level: number;
  icon?: string | null;
  iconHd?: string | null;
}

export interface TooltipOptions {
  rarity?: string;
  upgrade?: number;
  lang: Lang;
  element?: string;
  playerLevel?: number;
}

const fill = (text: string, args: Record<string, string | number>) => text.replace(/\{(\w+)\}/g, (w, k: string) => (k in args ? String(args[k]) : w));

/** The rarity shown by default: the fixed one, otherwise the highest allowed (S36 contract). */
export function defaultRarityOf(detail: Pick<ItemDetail, "rarities">): string {
  return detail.rarities[detail.rarities.length - 1]?.key ?? "common";
}

/** A rarity the item can have, or its default. */
export function pickRarity(detail: Pick<ItemDetail, "rarities">, rarity: string | null | undefined): string {
  return rarity && detail.rarities.some((r) => r.key === rarity) ? rarity : defaultRarityOf(detail);
}

/** "+{v}% Critical chance" with a value or a range ("3–7"). */
export function bonusText(template: string, value: number | [number, number], lang: Lang, decimals = 0): string {
  const fmt = (v: number) => formatNumber(v, lang, decimals || undefined);
  const text = Array.isArray(value) ? (value[0] === value[1] ? fmt(value[0]) : `${fmt(value[0])}–${fmt(value[1])}`) : fmt(value);
  return template.includes("{v}") ? template.replace("{v}", text) : `+${text} ${template}`;
}

/** A quotation in the marks of the language. */
export const quoted = (text: string, lang: Lang) => (lang === "en" ? `“${text}”` : `„${text}”`);

export function statValue(row: StatRow, up: number, lang: Lang): string {
  const v = row.values[Math.min(up, row.values.length - 1)];
  return `${formatNumber(v, lang, row.key === "speed" ? 2 : row.decimals || undefined)}${row.pct ? "%" : ""}`;
}

function statLabel(row: StatRow, lang: Lang, L: TooltipLabels): string {
  if (row.key === "dmg") return L.dmg;
  if (row.key === "mdmg") return L.mdmg;
  if (row.key === "speed") return L.speed;
  return row.label?.[lang] ?? row.key;
}

/** Tooltip lines of an item at a rarity, upgrade level and (mage weapons) element: stats, trait, lines (regular,
 * legendary, mythic), then requirement and value (S68: the game's order, STATY 11). */
export function buildTooltip(detail: ItemDetail, options: TooltipOptions, L: TooltipLabels): TooltipData {
  const { lang } = options;
  const rarityKey = pickRarity(detail, options.rarity);
  const rarity = detail.rarities.find((r) => r.key === rarityKey);
  const up = detail.equipment ? Math.max(0, Math.min(9, Math.floor(options.upgrade ?? 0))) : 0;
  const rows: TooltipRow[] = [];
  for (const row of detail.stats[rarityKey] ?? []) {
    if ((row.key === "dmg" || row.key === "mdmg") && row.values.every((v) => v === 0)) continue;
    rows.push({ label: statLabel(row, lang, L), value: statValue(row, up, lang) });
  }
  const meta: TooltipRow[] = [];
  if (detail.equipment || detail.level > 1) {
    const parts = [fill(L.level, { level: detail.level })];
    if (!detail.allClasses && detail.classes.length > 0) parts.push(detail.classes.map((c) => c.name[lang]).join(", "));
    meta.push({ label: L.req, value: parts.join(" · "), unmet: options.playerLevel !== undefined && options.playerLevel < detail.level });
  }
  const value = detail.value[rarityKey]?.[up];
  if (value !== undefined && !detail.noSell) meta.push({ label: L.value, value: formatNumber(value, lang) });
  if (detail.stackable && detail.maxStack > 1) meta.push({ label: fill(L.stack, { n: detail.maxStack }), value: "" });
  const bonuses: TooltipData["bonuses"] = [];
  const order: Record<BonusTier, number> = { regular: 1, legendary: 2, mythic: 3 };
  if (detail.fixed) {
    const fixed = detail.fixed.map((b, i) => ({ b, i })).sort((x, y) => order[x.b.tier] - order[y.b.tier] || x.i - y.i);
    for (const { b } of fixed) bonuses.push({ text: b.text[lang], tier: b.tier });
    // S134g: a named item's fixed skill effects (with the class when it fits several)
    const classes = new Set((detail.fixedEffects ?? []).map((e) => e.className[lang]));
    for (const e of detail.fixedEffects ?? []) {
      const ofClass = classes.size > 1 ? e.className[lang] : undefined;
      bonuses.push({ text: `${ofClass ? `${ofClass}: ` : ""}${e.name[lang]}: ${e.line[lang]}`, tier: e.tier, ofClass });
    }
  } else if (detail.equipment && rarity) {
    for (let i = 0; i < rarity.bonusMax; i++) bonuses.push({ text: L.randomBonus, tier: "regular", random: true });
    // S134g: Legendary and Mythic roll skill effects instead of extra lines
    for (let i = 0; i < rarity.legendaryEffects; i++) bonuses.push({ text: L.legendaryBonus, tier: "legendary", random: true });
    for (let i = 0; i < rarity.mythicEffects; i++) bonuses.push({ text: L.mythicBonus, tier: "mythic", random: true });
  }
  const traitLine = detail.trait?.line[rarityKey]?.[up];
  const trait = detail.trait && traitLine ? { name: detail.trait.name[lang], line: traitLine[lang] } : undefined;
  const element = options.element && detail.nameByElement?.[options.element] ? options.element : undefined;
  const name = element ? detail.nameByElement![element][lang] : detail.name[lang];
  const rarityName = rarity ? rarity.name[lang] : rarityKey;
  return {
    id: detail.id,
    name,
    rarity: rarityKey,
    rarityName,
    type: [rarityName, detail.typeName[lang]].filter(Boolean).join(" · "),
    up,
    pips: detail.equipment,
    rows,
    trait,
    bonuses,
    classEffects: bonuses.some((b) => b.ofClass) ? L.classEffects : undefined,
    meta,
    flavor: detail.desc ? quoted(detail.desc[lang], lang) : undefined,
    bind: detail.bind,
    glyph: detail.glyph,
    color: detail.color,
    level: detail.level,
    icon: (element ? detail.iconByElement?.[element] : undefined) ?? detail.icon,
    iconHd: element && detail.iconByElement ? null : (detail.iconHd ?? null),
  };
}

/** The main stat of the list: weapon damage (or magic damage), armor, otherwise the first base stat. */
export function mainStat(detail: Pick<ItemDetail, "stats">, rarity: string, lang: Lang): { label?: Name; key: string; text: string } | null {
  const rows = detail.stats[rarity] ?? [];
  // a weapon with both kinds of damage counts by the bigger one, like the game's tooltip and auction list
  const damage = rows.filter((r) => (r.key === "dmg" || r.key === "mdmg") && r.values[0] > 0).sort((a, b) => b.values[0] - a.values[0]);
  const pick =
    damage[0] ??
    rows.find((r) => r.key === "armor") ??
    rows.find((r) => r.key !== "speed" && r.key !== "dmg" && r.key !== "mdmg");
  return pick ? { key: pick.key, label: pick.label, text: statValue(pick, 0, lang) } : null;
}

/** What the trait of a type gains between two upgrade levels ("59,3% → 67,5%"): the numbers of its line that change. */
export function traitGain(detail: Pick<ItemDetail, "trait">, rarity: string, from: number, to: number, lang: Lang): string | null {
  const numbers = (up: number) => detail.trait?.line[rarity]?.[up]?.[lang].match(/\d+(?:[.,]\d+)?%?/g) ?? [];
  const [a, b] = [numbers(from), numbers(to)];
  const changed = a.map((v, i) => [v, b[i]]).filter(([v, w]) => w !== undefined && v !== w);
  return changed.length > 0 ? changed.map(([v, w]) => `${v} → ${w}`).join(", ") : null;
}

/** Rarity a list row shows: the highest allowed one checked in the filter, else the lowest allowed (common). */
export function listRarity(allowed: string[], checked: string[], order: string[]): string {
  const hits = allowed.filter((r) => checked.includes(r)).sort((a, b) => order.indexOf(a) - order.indexOf(b));
  if (hits.length > 0) return hits[hits.length - 1];
  return [...allowed].sort((a, b) => order.indexOf(a) - order.indexOf(b))[0] ?? "common";
}

/**
 * Icon <img> attributes for a size in CSS px from the base URL of an icon. `hd` (WIKI-GRAFIKA) = the 256 px file of an
 * owner's picture, used for 2x screens of icons bigger than 64 px.
 */
export function iconSources(base: string | null | undefined, size: number, hd?: string | null): { src: string; srcset?: string } | null {
  if (!base) return null;
  if (size <= 64) return { src: `${base}-64.webp`, srcset: `${base}-64.webp 1x, ${base}-128.webp 2x` };
  return hd ? { src: `${base}-128.webp`, srcset: `${base}-128.webp 1x, ${hd} 2x` } : { src: `${base}-128.webp` };
}

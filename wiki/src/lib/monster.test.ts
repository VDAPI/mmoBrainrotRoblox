import { describe, expect, it } from "vitest";
import { occurringVariants, placesOf, signatureDrop } from "./bestiary";
import { getBoss, load, getItem, getMonster, monsters } from "./data";
import { formatNumber } from "./format";
import { attackAdvice, attackText, castText, castWhen, contractsFor, levelCells, lootRarities, lootRows, pageVariants } from "./monster";
import { monstersOn } from "./world";

describe("monster page", () => {
  it("shows the variants that have spawns", () => {
    for (const m of monsters()) {
      const live = occurringVariants(m);
      expect(pageVariants(m)).toEqual(live.length > 0 ? live : ["normal"]);
    }
  });

  it("takes the stat cells from the export (wolf lvl 5, an Elite II, a boss with one HP for every party)", () => {
    const wolf = getMonster("wolf")!;
    const row = wolf.variants.normal.levels.find((l) => l.finalLevel === 5)!;
    const cells = levelCells(row, "pl");
    expect(cells.hp).toBe(row.hp);
    expect(cells.dmg).toBe(`${formatNumber(row.dmgMin, "pl")}–${formatNumber(row.dmgMax, "pl")}`);
    expect(cells.exp).toBe(formatNumber(row.exp, "pl"));
    const e2 = monsters().find((m) => occurringVariants(m).includes("elite2") && m.ability)!;
    const r2 = e2.variants.elite2.levels[0];
    const c2 = levelCells(r2, "en");
    expect(c2.armor).toBe(formatNumber(r2.armor, "en"));
    expect(c2.ability).toBe(`${formatNumber(r2.abilityMin!, "en")}–${formatNumber(r2.abilityMax!, "en")}`);
    const boss = getBoss("grimrok")!;
    expect(boss.stats.hp).toBeGreaterThan(0);
    expect(boss.stats.dmgMax).toBeGreaterThanOrEqual(boss.stats.dmgMin);
  });

  it("describes the S134 boss mechanics with their own numbers (mark seconds, split rule, channel without area)", () => {
    const morvane = getBoss("morvane")!;
    const mark = morvane.attacks.find((a) => a.mechanic === "mark")!;
    const markText = attackText(mark, "pl", morvane.damageKind);
    expect(markText).toContain(`${formatNumber(mark.mark!.seconds, "pl")}\u00A0s`);
    expect(markText).toContain(formatNumber(Math.round(mark.dmgMax * mark.mark!.self), "pl"));
    const channel = morvane.attacks.find((a) => a.mechanic === "channel")!;
    expect(attackText(channel, "en", morvane.damageKind)).toContain(`${formatNumber(channel.channel!.seconds, "en")}\u00A0s`);
    const grimrok = getBoss("grimrok")!;
    const split = grimrok.attacks.find((a) => a.mechanic === "split")!;
    expect(attackText(split, "pl", grimrok.damageKind)).toContain(`${Math.round(load("bosses").split.inside * 100)}%`);
    for (const b of [...load("bosses").bosses, ...load("bosses").world]) for (const a of b.attacks) expect(attackAdvice(a, "pl")).toMatch(/\.$/);
  });

  it("describes the attacks the game replaces and the casts outside the list (2026-12-28)", () => {
    const morvane = getBoss("morvane")!;
    const orbs = morvane.attacks.find((a) => a.id === "shadowBolt")!;
    expect(orbs.hazard?.mode).toBe("homing");
    expect(attackAdvice(orbs, "en")).not.toMatch(/circle/);
    expect(morvane.attacks.find((a) => a.id === "soulReap")!.phases).toEqual([1]);
    expect(morvane.attacks.find((a) => a.grave)!.phases).toEqual([2, 3]);
    for (const b of [...load("bosses").bosses, ...load("bosses").world])
      for (const lang of ["pl", "en"] as const) {
        for (const a of b.attacks) expect(attackText(a, lang, b.damageKind)).not.toMatch(/\{|hazard\.|undefined|NaN/);
        for (const c of b.casts) expect(`${castWhen(c, b, lang)} ${castText(c, lang, b.damageKind)}`).not.toMatch(/\{|hazard\.|cast\.|undefined|NaN/);
      }
  });

  it("names the lair of an Elite II that stands outside the areas", () => {
    const elite = monstersOn("duskwood").filter((m) => m.rank === "elite2" && m.areas.length === 0);
    expect(elite.length).toBeGreaterThan(0);
    for (const m of elite) expect(m.lair).toBeTruthy();
  });

  it("gives a boss the HP of the fight, not its base (2026-12-28)", () => {
    for (const b of load("bosses").bosses) {
      expect(b.party.map((p) => p.players)).toEqual([1, 2, 3, 4, 5]);
      expect(b.party[0].hp).toBeGreaterThan(b.stats.hp);
      expect(b.party[4].hp).toBeGreaterThan(b.party[1].hp);
    }
  });

  it("sorts loot rows rarest first with the material chances of the tables", () => {
    for (const m of monsters()) {
      for (const v of occurringVariants(m)) {
        const rows = lootRows(m, v, "pl");
        const chances = rows.slice(0, -1).map((r) => r.chance);
        expect([...chances].sort((a, b) => a - b)).toEqual(chances);
        expect(rows[rows.length - 1].kind).toBe("gold");
        for (const mat of m.variants[v].loot.materials) {
          const row = rows.find((r) => r.key === `m-${mat.id}`)!;
          const twice = m.variants[v].loot.materials.filter((x) => x.id === mat.id).length > 1;
          expect(row.chance).toBe(twice ? mat.measured : mat.chance);
        }
        const top = lootRarities(m.variants[v].loot).at(-1);
        for (const g of rows.filter((r) => r.kind === "group")) {
          // chest armour never drops from Legendary up (Data/LootRules)
          expect(g.itemRarity).toBe(g.key === "g-armor" && (top === "legendary" || top === "mythic") ? "heroic" : top);
        }
      }
    }
  });

  it("picks a rare monster part as the signature drop", () => {
    const wolf = signatureDrop(getMonster("wolf")!, "normal");
    expect(wolf).toBe("wolf_pelt");
    expect(getItem(wolf!)?.category).toBe("material");
  });
});

describe("contractsFor", () => {
  it("lists every hunting contract once, on the page of its monster", () => {
    const all = monsters().flatMap((m) => contractsFor(m.id));
    expect(all.length).toBe(load("quests").contracts.list.length);
  });
});

describe("packs on the mountain shortcuts", () => {
  it("stand under the name of the way, not under the open land", () => {
    const ways = monsters().flatMap((m) => occurringVariants(m).flatMap((v) => m.variants[v].spawns.filter((s) => s.way).map((s) => ({ m, v, way: s.way! }))));
    expect(ways.length).toBeGreaterThan(0);
    for (const { m, v, way } of ways) expect(placesOf(m, v, "pl").find((p) => p.id === way)?.name).toBe(load("maps").ways.find((w) => w.id === way)?.name?.pl);
  });
});

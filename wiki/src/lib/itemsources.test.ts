import { describe, expect, it } from "vitest";
import { getItem, items, load } from "./data";
import { bossRuleText } from "./bossitems";
import { forgeOnly } from "./items";
import { dropRarities, itemSources, tiersWith } from "./itemsources";

describe("item sources by rarity", () => {
  it("chest armour from Legendary up only comes from the Great Forge", () => {
    const item = getItem("armor_heavy_50")!;
    expect(dropRarities(item)).toEqual(["common", "unique", "heroic"]);
    expect(itemSources(item, "pl", "mythic").map((s) => s.kind)).toEqual(["crafting"]);
    expect(itemSources(item, "pl", "heroic").some((s) => s.kind === "monster")).toBe(true);
    // every craft-only item, the bosses' chest armours included: no monster and no boss
    for (const it of items()) for (const r of it.rarities) {
      if (forgeOnly(it, r)) expect(itemSources(it, "en", r).every((s) => s.kind === "crafting"), `${it.id} ${r}`).toBe(true);
    }
  });

  it("a named Mythic shows its own chance, not the chance of any Mythic", () => {
    const boss = load("bosses").bosses.find((b) => b.id === "grimrok")!;
    const own = getItem("unique_grimrok_cleaver")!.sources.bosses[0].byRarity!.mythic;
    expect(own[1] / 100).toBeLessThanOrEqual(boss.personal.mythic.chance * load("bosses").namedShare);
    expect(itemSources(getItem("unique_grimrok_cleaver")!, "en", "mythic")[0].line).toContain(`kill ${boss.personal.mythic.sureAt}`);
    expect(bossRuleText("grimrok", "pl")).toContain("Połowa");
  });

  it("a class weapon of a boss only comes as a Legendary", () => {
    for (const id of load("bosses").bosses.flatMap((b) => b.loot.legends)) {
      expect(getItem(id)!.rarities).toEqual(["legendary"]);
      expect(dropRarities(getItem(id)!)).toEqual(["legendary"]);
    }
  });

  it("a level without a source in a rarity points at the levels that have one", () => {
    const item = getItem("sword2h_35")!;
    expect(itemSources(item, "pl", "mythic")).toEqual([]);
    expect(tiersWith(item, "mythic", "pl").length).toBeGreaterThan(0);
  });
});

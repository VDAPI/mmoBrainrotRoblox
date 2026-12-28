// The rules the wiki's critic set in round 4 (2026-12-28): what a page may not say.
import { describe, expect, it } from "vitest";
import { spawnsInOrder } from "./bestiary";
import { load } from "./data";
import { legendFor } from "./mapcards";
import { paletteEntries } from "./palette";
import { goalText } from "./quests";
import { areaRespawn, areas, mapDescription, maps } from "./world";

describe("wiki texts and lists", () => {
  it("finds the elites by their own names", () => {
    const wolves = paletteEntries("pl").filter((e) => (e.h ?? "").includes("/wolf/"));
    expect(wolves.length).toBeGreaterThan(1);
    expect(wolves.some((e) => (e.h ?? "").includes("v=elite"))).toBe(true);
  });

  it("turns the HUD's counters into amounts", () => {
    expect(goalText("Wilki 0/8", 1, "pl")).toEqual({ text: "Wilki", n: "×8" });
    expect(goalText("Obrona: fala 1/3", 1, "pl")).toEqual({ text: "Obrona", n: "3 fale" });
  });

  it("gives no area a respawn from zero and counts no missing caves", () => {
    for (const a of areas()) expect(areaRespawn(a)[0], a.id).toBeGreaterThan(0);
    for (const m of maps()) for (const lang of ["pl", "en"] as const) expect(mapDescription(lang, m), m.id).not.toMatch(/(^|\s)0 /);
  });

  it("names a land's areas before the open land and the lairs", () => {
    for (const m of load("monsters").monsters) {
      for (const v of Object.values(m.variants)) {
        const spawns = spawnsInOrder(v?.spawns ?? []);
        const firstLair = spawns.findIndex((s) => s.lair && !s.area);
        if (firstLair >= 0) expect(spawns.slice(firstLair).every((s) => s.lair), m.id).toBe(true);
      }
    }
  });

  it("explains on a map only the signs that stand there", () => {
    expect(legendFor("pl", "region", "coast").some((l) => l.cls === "cave")).toBe(false);
    expect(legendFor("pl", "region", "meadows").some((l) => l.cls === "elite2")).toBe(true);
  });
});

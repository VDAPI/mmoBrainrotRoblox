// The rules the wiki's critic set in round 4 (2026-12-28): what a page may not say.
import { describe, expect, it } from "vitest";
import { spawnsInOrder } from "./bestiary";
import { directionCards, plannerPools } from "./classes";
import { load } from "./data";
import { name } from "./i18n";
import { legendFor } from "./mapcards";
import { paletteEntries } from "./palette";
import { goalText } from "./quests";
import { SIGNS } from "./signs";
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

describe("round 6", () => {
  it("draws a sign for every skill pool and branch, none of them twice in a class", () => {
    for (const c of load("classes").classes) {
      const drawn = [...plannerPools(c.id, "pl").map((p) => p.id), ...directionCards(c, "pl").flatMap((d) => d.parts.flatMap((p) => (p.id ? [p.id] : [])))];
      for (const id of drawn) expect(SIGNS[id], id).toBeTruthy();
      expect(new Set(drawn.map((id) => SIGNS[id])).size).toBe(new Set(drawn).size);
    }
  });

  it("keeps a number and its unit on one line", () => {
    expect(name({ pl: "ogłusza na 1 s, zasięg 8 st.", en: "" }, "pl")).toBe("ogłusza na 1\u00A0s, zasięg 8\u00A0st.");
    expect(name({ pl: "3 skrzynie", en: "" }, "pl")).toBe("3 skrzynie");
  });
});

import { describe, expect, it } from "vitest";
import { alternate, href, ROUTES, type RouteKey } from "./routes";

// docs/WIKI.md §4
const TABLE: Record<string, [string, string]> = {
  home: ["/pl/", "/en/"],
  items: ["/pl/przedmioty/", "/en/items/"],
  bossItems: ["/pl/przedmioty/bossy/", "/en/items/bosses/"],
  bestiary: ["/pl/bestiariusz/", "/en/bestiary/"],
  bosses: ["/pl/bossy/", "/en/bosses/"],
  classes: ["/pl/klasy/", "/en/classes/"],
  map: ["/pl/mapa/", "/en/map/"],
  regions: ["/pl/krainy/", "/en/regions/"],
  upgrading: ["/pl/ulepszanie/", "/en/upgrading/"],
  crafting: ["/pl/rzemioslo/", "/en/crafting/"],
  quests: ["/pl/zadania/", "/en/quests/"],
  mechanics: ["/pl/mechaniki/", "/en/mechanics/"],
  guides: ["/pl/poradniki/", "/en/guides/"],
  search: ["/pl/szukaj/", "/en/search/"],
  updates: ["/pl/aktualizacje/", "/en/updates/"],
  rankings: ["/pl/rankingi/", "/en/rankings/"],
  styleguide: ["/pl/styleguide/", "/en/styleguide/"],
};

describe("routes", () => {
  it("builds the addresses of the table for every key", () => {
    for (const key of Object.keys(ROUTES) as RouteKey[]) {
      const [pl, en] = TABLE[key];
      expect(href("pl", key)).toBe(pl);
      expect(href("en", key)).toBe(en);
      expect(alternate(pl)).toBe(en);
      expect(alternate(en)).toBe(pl);
    }
  });

  it("keeps ids (also their case) and maps nested paths", () => {
    expect(href("pl", "classes", "Mage")).toBe("/pl/klasy/Mage/");
    expect(href("en", "regions", "meadows", "meadows_rabbitfields")).toBe("/en/regions/meadows/meadows_rabbitfields/");
    expect(alternate("/pl/krainy/meadows/meadows_rabbitfields/")).toBe("/en/regions/meadows/meadows_rabbitfields/");
    expect(alternate("/pl/nie-ma/")).toBe("/en/");
    expect(alternate("/en/404/")).toBe("/pl/404/");
    expect(alternate("/pl/przedmioty/sword1h_30/")).toBe("/en/items/sword1h_30/");
  });

  it("keeps the boss items segment apart from every item id (S40)", async () => {
    const { items } = await import("../lib/data");
    const ids = new Set(items().map((i) => i.id));
    for (const lang of ["pl", "en"] as const) expect(ids.has(ROUTES.bossItems[lang].split("/")[1])).toBe(false);
  });
});

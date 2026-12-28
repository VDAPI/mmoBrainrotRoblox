import { existsSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { cropViewBox, idsIn, inlineMap, loadMapSvg, parseViewBox, pictureOf } from "./mapsvg";
import { areas, getMapInfo, maps } from "./world";

describe("mapsvg", () => {
  const svg = loadMapSvg("meadows");

  it("reads the viewBox of a generated map: the map's square with its outer grounds", () => {
    const size = getMapInfo("meadows")!.size;
    const v = parseViewBox(svg);
    expect(v.x).toBeLessThanOrEqual(-size.x / 2);
    expect(v.y).toBeLessThanOrEqual(-size.z / 2);
    expect(v.x + v.w).toBeGreaterThanOrEqual(size.x / 2);
    expect(v.y + v.h).toBeGreaterThanOrEqual(size.z / 2);
  });

  it("crops around bounds with padding, a minimum size and inside the map", () => {
    const full = parseViewBox(svg);
    const v = cropViewBox(full, { x1: -100, z1: -50, x2: 100, z2: 50 }, 420 / 260);
    expect(v.w / v.h).toBeCloseTo(420 / 260, 1);
    expect(v.w).toBeGreaterThanOrEqual(320);
    expect(v.x).toBeLessThanOrEqual(-100);
    expect(v.x + v.w).toBeGreaterThanOrEqual(100);
    // bounds in the south-east corner: the view slides back inside the map, still the minimum size
    const right = full.x + full.w;
    const bottom = full.y + full.h;
    const edge = cropViewBox(full, { x1: right - 40, z1: bottom - 40, x2: right - 10, z2: bottom - 10 }, 1);
    expect(edge.x + edge.w).toBeLessThanOrEqual(right);
    expect(edge.y + edge.h).toBeLessThanOrEqual(bottom);
    expect(edge.w).toBeGreaterThanOrEqual(320);
    expect(edge.x + edge.w).toBeGreaterThanOrEqual(right - 1);
  });

  it("highlights by id and dims the rest", () => {
    const out = inlineMap(svg, { highlight: ["area-meadows_rabbitfields"] });
    expect(out).toMatch(/id="area-meadows_rabbitfields"[^>]*class="m-area is-hl"/);
    expect(out).toContain("data-hl");
  });

  it("strips ids so two mini maps on one page never share one", () => {
    const a = inlineMap(svg, { highlight: ["area-meadows_rabbitfields"], stripIds: true });
    const b = inlineMap(svg, { highlight: ["cave-meadows_cave"], stripIds: true });
    expect(idsIn(a + b)).toEqual([]);
    expect(a).toContain("is-hl");
    expect(b).toContain("is-hl");
  });

  it("lays every region on its cut of the painted world map, every hunting ground inside it (2026-12-28)", () => {
    const regions = maps().filter((m) => m.kind === "region");
    expect(regions.length).toBeGreaterThan(0);
    for (const m of regions) {
      const text = loadMapSvg(m.id);
      const picture = pictureOf(text);
      expect(picture, m.id).toBe(`/img/maps/${m.id}-painted.webp`);
      expect(existsSync(join(process.cwd(), "public", picture!)), `${picture} exists`).toBe(true);
      const v = parseViewBox(text);
      expect(text).toContain(`x="${v.x}" y="${v.y}" width="${v.w}" height="${v.h}"`);
      for (const a of areas().filter((x) => x.map === m.id)) {
        expect(text, a.id).toContain(`id="area-${a.id}"`);
        expect(a.rect[0] >= v.x && a.rect[1] >= v.y && a.rect[2] <= v.x + v.w && a.rect[3] <= v.y + v.h, a.id).toBe(true);
      }
    }
    expect(pictureOf(loadMapSvg("city"))).toBe("/img/maps/city-painted.webp");
  });
});

import { existsSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { cropViewBox, idsIn, inlineMap, loadMapSvg, parseViewBox, reliefOf } from "./mapsvg";
import { getMapInfo, maps } from "./world";

describe("mapsvg", () => {
  const svg = loadMapSvg("meadows");
  // 2026-12-08: the regions are no longer 1600-stud squares (Logic/MapRim); every number comes from the map's data
  const size = getMapInfo("meadows")!.size;

  it("reads the viewBox of a generated map: the map's square, centred", () => {
    expect(parseViewBox(svg)).toEqual({ x: -size.x / 2, y: -size.z / 2, w: size.x, h: size.z });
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

  it("lays every region on its relief picture, with the land's free edge over it (2026-12-09)", () => {
    const regions = maps().filter((m) => m.kind === "region");
    expect(regions.length).toBeGreaterThan(0);
    for (const m of regions) {
      const text = loadMapSvg(m.id);
      const relief = reliefOf(text);
      expect(relief, m.id).toBe(`/img/maps/${m.id}-relief.webp`);
      expect(existsSync(join(process.cwd(), "public", relief!)), `${relief} exists`).toBe(true);
      // the picture covers the map's square
      expect(text).toContain(`x="${-m.size.x / 2}" y="${-m.size.z / 2}" width="${m.size.x}" height="${m.size.z}"`);
      expect(text).toMatch(/<g id="layer-edge"><path class="m-edge" d="M/);
    }
    expect(reliefOf(loadMapSvg("city"))).toBeNull();
  });
});

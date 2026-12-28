import { describe, expect, it } from "vitest";
import { placeNames } from "./maplabels";

const frame = { l: 0, r: 400, t: 0, b: 300 };
describe("placeNames", () => {
  it("leaves a free name where it is and moves one off a sign", () => {
    expect(placeNames([{ l: 100, r: 160, t: 100, b: 130 }], [], frame)).toEqual([{ dx: 0, dy: 0 }]);
    const [p] = placeNames([{ l: 100, r: 160, t: 100, b: 130 }], [{ l: 120, r: 140, t: 122, b: 142 }], frame);
    expect(p).toEqual({ dx: 0, dy: -12 });
  });
  it("keeps a name inside the map", () => {
    expect(placeNames([{ l: 380, r: 440, t: 100, b: 130 }], [], frame)[0].dx).toBe(-42);
  });
  it("parts two names, each at its own area", () => {
    const west = { l: 0, r: 200, t: 0, b: 300 };
    const east = { l: 200, r: 400, t: 0, b: 300 };
    const [a, b] = placeNames([{ l: 150, r: 230, t: 100, b: 130 }, { l: 170, r: 250, t: 104, b: 134 }], [], frame, [west, east]);
    expect(190 + a.dx).toBeLessThanOrEqual(200);
    expect(210 + b.dx).toBeGreaterThanOrEqual(200);
    const apart = Math.abs(a.dy - b.dy - 4) >= 30 || Math.abs(20 + b.dx - a.dx) >= 80;
    expect(apart).toBe(true);
  });
});

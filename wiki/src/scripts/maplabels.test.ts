import { describe, expect, it } from "vitest";
import { placeNames } from "./maplabels";

const frame = { l: 0, r: 400, t: 0, b: 300 };
describe("placeNames", () => {
  it("leaves a free name where it is and moves one off a sign", () => {
    expect(placeNames([{ l: 100, r: 160, t: 100, b: 130 }], [], frame)).toEqual([{ dx: 0, dy: 0 }]);
    const [p] = placeNames([{ l: 100, r: 160, t: 100, b: 130 }], [{ l: 120, r: 140, t: 122, b: 142 }], frame);
    expect(p).toEqual({ dx: 0, dy: -14 });
  });
  it("keeps a name inside the map", () => {
    expect(placeNames([{ l: 380, r: 440, t: 100, b: 130 }], [], frame)[0].dx).toBe(-44);
  });
});

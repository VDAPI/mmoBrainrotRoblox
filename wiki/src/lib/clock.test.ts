import { describe, expect, it } from "vitest";
import { nextBoss, nextEvent, polishOffset, resetLabel } from "./clock";
import { load } from "./data";

const clock = load("clock");
const at = (iso: string) => Date.parse(iso) / 1000;
const iso = (t: number) => new Date(t * 1000).toISOString().slice(0, 16);

describe("event clock (2026-12-28)", () => {
  it("knows Polish winter and summer time", () => {
    expect(polishOffset(clock, at("2026-12-28T12:00:00Z"))).toBe(1);
    expect(polishOffset(clock, at("2027-03-28T00:59:00Z"))).toBe(1);
    expect(polishOffset(clock, at("2027-03-28T01:00:00Z"))).toBe(2);
    expect(polishOffset(clock, at("2027-10-31T01:00:00Z"))).toBe(1);
  });
  it("gives the next invasion and champion", () => {
    expect(iso(nextEvent(clock, "invasion", at("2026-12-28T12:00:00Z")))).toBe("2026-12-28T15:40");
    expect(iso(nextEvent(clock, "champion", at("2026-12-28T12:00:00Z")))).toBe("2026-12-28T12:40");
    expect(iso(nextEvent(clock, "champion", at("2026-12-28T12:40:00Z")))).toBe("2026-12-28T16:40");
  });
  it("passes over a start the Blood Moon takes (summer Tuesday)", () => {
    expect(iso(nextEvent(clock, "invasion", at("2027-06-29T17:00:00Z")))).toBe("2027-06-29T22:40");
  });
  it("wakes the world boss every other day at 19:00 Polish time", () => {
    expect(iso(nextBoss(clock, at("2026-12-28T12:00:00Z")))).toBe("2026-12-29T18:00");
    expect(iso(nextBoss(clock, at("2026-12-29T18:00:00Z")))).toBe("2026-12-31T18:00");
    expect(iso(nextBoss(clock, at("2027-06-29T18:00:00Z"))).slice(11)).toBe("17:00");
  });
  it("tells the reset in the reader's own time", () => {
    const monday = new Date("2026-12-28T12:00:00Z");
    expect(resetLabel(monday, false, true, "Europe/Warsaw")).toBe("(u ciebie: 01:00)");
    expect(resetLabel(monday, true, true, "Europe/Warsaw")).toBe("(u ciebie: poniedziałek, 01:00)");
    expect(resetLabel(monday, true, false, "America/New_York")).toBe("(for you: Sunday, 19:00)");
  });
});

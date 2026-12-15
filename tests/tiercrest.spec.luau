--!strict
-- 2026-12-15 arena_ranking_wdr (audit arena_ranking P2): the arena tier crests drawn in code (Logic/TierCrest).

local Arena = require("../src/shared/Data/Arena")
local T = require("./Test")
local TierCrest = require("../src/shared/Logic/TierCrest")
local UiPalette = require("../src/shared/Data/UiPalette")

local function near(a: number, b: number): boolean
	return math.abs(a - b) < 1e-6
end

T.describe("TierCrest", function()
	T.it("every tier has a numeral and a colour", function()
		local seen: { [string]: boolean } = {}
		for i, tier in Arena.TIERS do
			local n = TierCrest.numeral(tier.id)
			T.expect({ tier.id, n }).toEqual({ tier.id, TierCrest.NUMERALS[i] })
			T.expect({ tier.id, seen[n] }).toEqual({ tier.id, nil })
			seen[n] = true
			T.expect({ tier.id, (UiPalette.league :: any)[tier.id] ~= nil }).toEqual({ tier.id, true })
		end
		T.expect(TierCrest.numeral("nope")).toBe("")
	end)

	T.it("the shield's point meets the body's corners and ends at the bottom", function()
		local s = TierCrest.shape(0, 0, 42)
		local h = 42 / TierCrest.ASPECT
		T.expect(near(s.bottom, h)).toBe(true)
		-- the turned square: its lower corner is the bottom, its side corners the body's lower corners
		local half = s.point.side / math.sqrt(2)
		T.expect(near(s.point.cy + half, h)).toBe(true)
		T.expect(near(s.point.cx - half, 0) and near(s.point.cx + half, 42)).toBe(true)
		T.expect(near(s.body.y + s.body.h, s.point.cy)).toBe(true)
		-- the cap overlaps the body (no gap)
		T.expect(s.body.y <= s.cap.y + s.cap.h).toBe(true)
	end)

	T.it("the inner layers stay inside the outline at every size", function()
		for _, height in { 16, 22, 28, 40, 64, 96 } do
			local l = TierCrest.layers(height)
			T.expect(near(l.outline.bottom, height)).toBe(true)
			for _, inner in { l.rim, l.fill } do
				T.expect(inner.cap.x > 0 and inner.cap.y > 0).toBe(true)
				T.expect(inner.cap.x + inner.cap.w < l.width).toBe(true)
				T.expect(inner.bottom < l.outline.bottom).toBe(true)
			end
			T.expect(l.fill.cap.w < l.rim.cap.w).toBe(true)
			T.expect(l.shine.h > 0 and l.shine.h <= l.fill.cap.h).toBe(true)
		end
	end)
end)

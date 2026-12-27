--!strict
-- Logic/PreviewStand (2026-12-27): a preview figure stands on its dais and no gesture sinks into it.

local PreviewStand = require("../src/shared/Logic/PreviewStand")
local T = require("./Test")

local GROUND = -3

T.describe("PreviewStand", function()
	T.it("lifts what is under the ground, whatever the motion does", function()
		for _, lowered in { 0, 0.2, 2 } do
			T.expect(math.abs(PreviewStand.shift(GROUND, -3.22, 0, lowered) - 0.22) < 1e-9).toBe(true)
		end
	end)

	T.it("leaves a jump in the air and lets a seat down", function()
		T.expect(PreviewStand.shift(GROUND, -2, 0, -1)).toBe(0)
		T.expect(PreviewStand.shift(GROUND, -2.8, 0, 0)).toBe(0)
		T.expect(math.abs(PreviewStand.shift(GROUND, -2.8, 0, 2) + 0.2) < 1e-9).toBe(true)
	end)

	T.it("a hand may dip a little, no more", function()
		T.expect(PreviewStand.shift(GROUND, GROUND, GROUND - PreviewStand.DIP, 0)).toBe(0)
		T.expect(math.abs(PreviewStand.shift(GROUND, GROUND, GROUND - 0.5, 0) - 0.25) < 1e-9).toBe(true)
	end)

	T.it("a foot is a box, a limb is round, both exact upright", function()
		T.expect(PreviewStand.half("foot", { 0, 1, 0 }, { 1, 0.5, 2 })).toBe(0.25)
		T.expect(PreviewStand.half("leg", { 0, -1, 0 }, { 1, 1.4, 1 })).toBe(0.7)
		local s = math.sqrt(0.5)
		T.expect(
			PreviewStand.half("leg", { s, s, 0 }, { 1, 1, 1 }) < PreviewStand.half("foot", { s, s, 0 }, { 1, 1, 1 })
		)
			.toBe(true)
	end)
end)

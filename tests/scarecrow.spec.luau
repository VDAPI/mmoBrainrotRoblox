--!strict
-- Owner 2026-12-22: no scarecrow of the generators reads as a cross from afar (Logic/Scarecrow): its arms hang or bend
-- down, at different heights, nothing lies level across the post under the hat, and every generator draws this one.

local Blueprint = require("../src/shared/Logic/TownGen/Blueprint")
local Kit = require("../src/shared/Data/Kit")
local Scarecrow = require("../src/shared/Logic/Scarecrow")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Scarecrow", function()
	for _, simple in { true, false } do
		for _, mirror in { true, false } do
			it(`never makes a cross (simple {simple}, mirror {mirror})`, function()
				local bp = Blueprint.new(1)
				Scarecrow.draw(bp, 0, 0, 0, { simple = simple, mirror = mirror })
				expect(#bp.pieces).toBe(if simple then 7 else 9)
				local arms, hands = 0, {}
				local top = 0
				for i, p in bp.pieces do
					-- the piece's extent along the world's x and y (a box's corners; round pieces: the same bound)
					local ex, ey = 0, 0
					for k = 1, 3 do
						ex += math.abs(p.r[k]) * p.size[k] / 2
						ey += math.abs(p.r[3 + k]) * p.size[k] / 2
					end
					top = math.max(top, p.p[2] + ey)
					-- between the coat's hem and the neck nothing is wider than the stuffed body, but for the arms
					if p.p[2] > 2.6 and p.p[2] < 4.6 and p.s == "box" and p.size[1] ~= 1.9 then
						arms += 1
						-- an arm's long axis (its local x) falls away from the shoulder, never level (the post leans 7)
						local fall = math.deg(math.asin(math.abs(p.r[4])))
						expect(`{i} {fall > 25}`).toBe(`{i} true`)
						table.insert(hands, p.p[2])
					end
					-- nobody spreads the arms: every piece stays within 2.6 studs of the post
					expect(math.abs(p.p[1]) + ex < 2.6).toBe(true)
				end
				expect(arms).toBe(if simple then 2 else 3)
				expect(math.abs(hands[1] - hands[2]) > 0.2).toBe(true)
				expect(math.abs(top - Scarecrow.TOP) < 0.6).toBe(true)
			end)
		end
	end

	it("draws no random numbers and has no kit model with a cross bar in its place", function()
		local a, b = Blueprint.new(7), Blueprint.new(7)
		Scarecrow.draw(a, 0, 0, 0)
		expect(a.rng:float(0, 1)).toBe(b.rng:float(0, 1))
		expect(#a.kits).toBe(0)
		expect((Kit.slots :: any)["prop:scarecrow"]).toBeNil()
	end)
end)

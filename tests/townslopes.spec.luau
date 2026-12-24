--!strict
-- miasto R31: the slopes' boulders and bushes (Data/Town/slopes, Logic/TownSlopes, Logic/TownGen/Slopes) and the sets by
-- the houses' doors (Logic/TownGen/Doors).

local Kit = require("../src/shared/Data/Kit")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownSlopes = require("../src/shared/Logic/TownSlopes")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local slopes = require("../src/shared/Data/Town/slopes")

local ground = TownTerrain.heightAt

T.describe("City slopes and door sets (miasto R31)", function()
	T.it("the slopes are what the plan gives (lune run tools/town_slopes.luau)", function()
		T.expect(slopes).toEqual(TownSlopes.place(Town.city, TownGen.all(Town.city, ground) :: any))
	end)

	T.it("nothing on a slope hangs in the air or drowns in it", function()
		for _, item in slopes do
			local over = ground(item.x, item.z) - item.y
			T.expect(over >= 0 and over <= 2.6).toBe(true)
		end
		T.expect(#slopes >= 100 and #slopes <= 320).toBe(true)
	end)

	T.it("the door sets: every kind is a slot, off the roadways, varied from house to house", function()
		local sets = TownGen.Doors.place(Town.city, ground)
		local kinds: { [string]: number } = {}
		for i, set in sets do
			T.expect(Kit.slots[TownGen.Doors.key(set.kind)] ~= nil).toBe(true)
			T.expect(TownTerrain.rampAt(set.x, set.z)).toBe(nil)
			T.expect(i > 1 and sets[i - 1].kind == set.kind).toBe(false)
			kinds[set.kind] = (kinds[set.kind] or 0) + 1
		end
		T.expect(#sets >= 40).toBe(true)
		for _, kind in { "bench", "wood", "pots", "barrel", "crates" } do
			T.expect((kinds[kind] or 0) >= 1).toBe(true)
		end
	end)
end)

--!strict
-- Owner 2026-12-16 (round lowienie-R02): the Fish Atlas (species, sizes, records, spot titles) and the Master
-- Angler's orders.
local Angler = require("../src/shared/Logic/Angler")
local AtlasData = require("../src/shared/Data/FishAtlas")
local Fish = require("../src/shared/Data/Fish")
local FishAtlas = require("../src/shared/Logic/FishAtlas")
local FishOrders = require("../src/shared/Logic/FishOrders")
local Items = require("../src/shared/Data/Items")
local Rng = require("../src/shared/Logic/Rng")
local Titles = require("../src/shared/Logic/Titles")
local TitleData = require("../src/shared/Data/Titles")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Fish Atlas", function()
	it("has 17 species, 4 legends, a size and an item for each", function()
		local species = FishAtlas.species()
		expect(#species).toBe(17)
		expect(#FishAtlas.legends()).toBe(4)
		for _, id in species do
			expect({ id, AtlasData.SIZES[id] ~= nil, Items.get(id) ~= nil }).toEqual({ id, true, true })
		end
	end)

	it("covers every spot of Data/Fish and has a title for each", function()
		for id in Fish.spots do
			expect({ id, table.find(AtlasData.SPOTS, id) ~= nil, AtlasData.TITLES[id] ~= nil }).toEqual({
				id,
				true,
				true,
			})
		end
		for _, title in AtlasData.TITLES do
			local found = false
			for _, def in TitleData.list do
				if def.id == title then
					found = true
				end
			end
			expect({ title, found }).toEqual({ title, true })
		end
	end)

	it("rolls weights inside the range, big ones rare", function()
		local rng = Rng.new(7)
		local size = AtlasData.SIZES.fish_cod
		local three = 0
		for _ = 1, 2000 do
			local kg = assert(FishAtlas.rollKg(rng, "fish_cod"))
			expect(kg >= size.min and kg <= size.max).toBe(true)
			if FishAtlas.stars("fish_cod", kg) == 3 then
				three += 1
			end
		end
		expect(three > 0 and three < 300).toBe(true)
		expect(FishAtlas.stars("fish_cod", size.min)).toBe(1)
		expect(FishAtlas.stars("fish_cod", size.max)).toBe(3)
	end)

	it("records a new species, then a record only when heavier", function()
		local atlas, r = FishAtlas.record(nil, "fish_carp", 1.2)
		expect(r.new).toBe(true)
		expect(r.record).toBe(false)
		local atlas2, r2 = FishAtlas.record(atlas, "fish_carp", 1.0)
		expect(r2.new or r2.record).toBe(false)
		expect(atlas2.fish_carp.n).toBe(2)
		expect(atlas2.fish_carp.kg).toBe(1.2)
		local atlas3, r3 = FishAtlas.record(atlas2, "fish_carp", 2.5)
		expect(r3.record).toBe(true)
		expect(r3.previous).toBe(1.2)
		expect(atlas3.fish_carp.kg).toBe(2.5)
		expect(atlas.fish_carp.n).toBe(1) -- the input is not changed
	end)

	it("completes a spot with species caught anywhere and unlocks its title", function()
		local atlas: FishAtlas.Atlas = {}
		for _, id in { "fish_carp", "fish_pike", "fish_goldfin" } do
			atlas = (FishAtlas.record(atlas, id, 1))
		end
		expect(FishAtlas.spotDone(atlas, "meadows")).toBe(false)
		atlas = (FishAtlas.record(atlas, "fish_oldwhisker", 20))
		expect(FishAtlas.spotDone(atlas, "meadows")).toBe(true)
		expect(Titles.isUnlocked({ fishAtlas = atlas }, "atlas_meadows")).toBe(true)
		expect(Titles.isUnlocked({ fishAtlas = atlas }, "atlas_duskwood")).toBe(false)
		local totals = FishAtlas.totals(atlas)
		expect(totals.caught).toBe(4)
		expect(totals.legends).toBe(1)
		expect(totals.titles).toBe(1)
	end)
end)

describe("Fish orders", function()
	local simple = assert(Angler.stats("fishing_rod", 0))
	local sea = assert(Angler.stats("rod_sea", 0))

	it("ask only for what the rod reaches near the level, never legends nor chests", function()
		local low = FishOrders.choices(simple, 1)
		expect(#low > 0).toBe(true)
		for _, c in low do
			expect(c.spot == "meadows" or c.spot == "coast_bay").toBe(true)
			expect(c.item ~= "find_pearl").toBe(true) -- the simple rod does not reach the coast's water
		end
		local high = FishOrders.choices(sea, 30)
		local items = {}
		for _, c in high do
			items[c.item] = true
			expect(c.rarity <= AtlasData.ORDER_MAX_RARITY).toBe(true)
		end
		expect(items.find_pearl == true and items.fish_cuttlefish == true).toBe(true)
		expect(items.fish_mistking == nil and items.wreck_chest == nil and items.find_ember_shard == nil).toBe(true)
	end)

	it("rolls 3 different orders a day with gold and dust", function()
		local state = FishOrders.roll(Rng.new(3), FishOrders.choices(sea, 30), 100)
		expect(#state.list).toBe(AtlasData.ORDERS)
		local seen = {}
		for _, order in state.list do
			expect(seen[order.item]).toBe(nil)
			seen[order.item] = true
			expect(order.gold >= AtlasData.GOLD_MIN and order.dust > 0 and order.n >= 1).toBe(true)
		end
		expect(FishOrders.current(state, 100)).toBe(true)
		expect(FishOrders.current(state, 101)).toBe(false)
	end)

	it("hands in only a full order once and swaps once a day", function()
		local state = FishOrders.roll(Rng.new(5), FishOrders.choices(simple, 1), 1)
		local order = state.list[1]
		local have = 0
		local function count(id: string): number
			return if id == order.item then have else 0
		end
		expect(FishOrders.canHandIn(state, 1, count)).toBe("fishorder.missing")
		have = order.n
		expect(FishOrders.canHandIn(state, 1, count)).toBe(nil)
		local _, ready = FishOrders.summary(state, count)
		expect(ready >= 1).toBe(true)
		order.done = true
		expect(FishOrders.canHandIn(state, 1, count)).toBe("fishorder.done")
		expect(FishOrders.canSwap(state, 2)).toBe(nil)
		state.swaps = 1
		expect(FishOrders.canSwap(state, 2)).toBe("fishorder.noSwaps")
		expect(FishOrders.canSwap(state, 9)).toBe("error.badRequest")
	end)
end)

return nil

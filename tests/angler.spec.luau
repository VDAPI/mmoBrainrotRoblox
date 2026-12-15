--!strict
-- Owner 2026-12-15 (round lowienie-R01): rods, finds, shards, upgrades and stand-in ingredients.
local Angler = require("../src/shared/Logic/Angler")
local Crafting = require("../src/shared/Data/Crafting")
local Fish = require("../src/shared/Data/Fish")
local GatherNodes = require("../src/shared/Data/GatherNodes")
local Ingredients = require("../src/shared/Logic/Ingredients")
local Items = require("../src/shared/Data/Items")
local Recipes = require("../src/shared/Data/Recipes")
local Rng = require("../src/shared/Logic/Rng")
local Rods = require("../src/shared/Data/Rods")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Rods", function()
	it("are items with the rod use and rise in every number", function()
		local last: Rods.Rod? = nil
		for _, rod in Rods.list do
			local def = Items.get(rod.id)
			expect(def ~= nil and def.use ~= nil and (def.use :: any).kind == "rod").toBe(true)
			expect(Items.get(rod.fish) ~= nil).toBe(true)
			if last then
				expect(rod.tier > last.tier and rod.level > last.level and rod.price > last.price).toBe(true)
				expect(rod.zone > last.zone and rod.bite < last.bite and rod.luck > last.luck).toBe(true)
			end
			last = rod
		end
		for _, id in Rods.TROPHIES do
			expect(Items.get(id) ~= nil).toBe(true)
		end
	end)

	it("upgrade costs grow and stop at the top", function()
		local a = Angler.upgradeCost("rod_sea", 1)
		local b = Angler.upgradeCost("rod_sea", 5)
		assert(a and b, "costs")
		expect(b.gold > a.gold).toBe(true)
		expect(Angler.upgradeCost("rod_sea", Rods.MAX_PLUS + 1)).toBe(nil)
		local plus5 = Angler.stats("rod_oak", 5) :: Angler.Stats
		local base = Angler.stats("rod_oak", 0) :: Angler.Stats
		expect(plus5.luck).toBe(base.luck + 5)
	end)

	it("carries half the best lower plus to a new rod", function()
		expect(Angler.carriedPlus({ plus = { rod_oak = 5 } }, "rod_sea")).toBe(2)
		expect(Angler.carriedPlus({ plus = { rod_master = 5 } }, "rod_sea")).toBe(0)
	end)

	it("the Leviathan rod needs Master +5 and a trophy", function()
		local function none(_: string): boolean
			return false
		end
		local ok, err = Angler.canBuy("rod_leviathan", 80, 1e9, { plus = { rod_master = 4 } }, none, 1)
		expect(ok).toBe(false)
		expect(err).toBe("angler.needMaster")
		ok, err = Angler.canBuy("rod_leviathan", 80, 1e9, { plus = { rod_master = 5 } }, none, 0)
		expect(err).toBe("angler.needTrophy")
		ok = Angler.canBuy("rod_leviathan", 80, 1e9, { plus = { rod_master = 5 } }, none, 1)
		expect(ok).toBe(true)
	end)
end)

describe("Fishing spots", function()
	it("every spot has items, a gather node and sane minigames", function()
		for id, spot in Fish.spots do
			expect(GatherNodes.get(`fishing_{id}`) ~= nil).toBe(true)
			for _, list in { spot.fish, spot.deep or {}, { spot.legendary } } do
				for _, fish in list do
					expect(Items.get(fish.id) ~= nil).toBe(true)
					expect(fish.zone > 0.05 and fish.zone < 0.5).toBe(true)
				end
			end
			for _, f in spot.finds do
				expect(f.chest == true or Items.get(f.id) ~= nil).toBe(true)
				expect(f.min >= 1 and f.max >= f.min).toBe(true)
			end
		end
	end)

	it("the simple rod never finds anything in lava, the master rod does", function()
		local spot = Fish.get("ashen") :: Fish.Spot
		local simple = Angler.stats("fishing_rod", 5) :: Angler.Stats
		local master = Angler.stats("rod_master", 0) :: Angler.Stats
		expect(Angler.findChance(simple, spot, true)).toBe(0)
		expect(Angler.findChance(master, spot, false) > Fish.FIND_BASE).toBe(true)
		expect(Angler.findChance(master, spot, true) <= Fish.FIND_MAX).toBe(true)
		local rng = Rng.new(7)
		for _ = 1, 300 do
			local c = Angler.roll(rng, simple, spot, true, 3)
			expect(c.kind).toBe("fish")
			expect(c.legendary == true).toBe(false)
		end
	end)

	it("no shard past the daily cap", function()
		local spot = Fish.get("frostpeak") :: Fish.Spot
		local rod = Angler.stats("rod_leviathan", 5) :: Angler.Stats
		local rng = Rng.new(11)
		local finds = 0
		for _ = 1, 2000 do
			local c = Angler.roll(rng, rod, spot, true, 0)
			if c.kind == "find" then
				finds += 1
				expect(c.find ~= nil and c.find.shard == true).toBe(false)
			end
		end
		expect(finds > 0).toBe(true)
		expect(Angler.shardsLeft({ day = 5, shards = 3 }, 5)).toBe(0)
		expect(Angler.shardsLeft({ day = 4, shards = 3 }, 5)).toBe(Fish.SHARD_DAILY)
	end)
end)

describe("Stand-in ingredients", function()
	it("takes the stand-in first, up to its cap", function()
		local have = { find_pearl = 10, crow_feather = 3 }
		local function count(id: string): number
			return (have :: any)[id] or 0
		end
		local entry = { id = "crow_feather", n = 8, alt = "find_pearl", altMax = 4 }
		expect(Ingredients.have(entry, count)).toBe(7)
		expect(Ingredients.plan({ entry }, count)).toBe(nil)
		have.crow_feather = 4
		local plan = Ingredients.plan({ entry }, count) :: { { id: string, n: number } }
		expect(plan[1].id).toBe("find_pearl")
		expect(plan[1].n).toBe(4)
		expect(plan[2].n).toBe(4)
	end)

	it("pearls stand in only for jewellery parts, ink and reed root at the alchemist", function()
		local jewel, weapon = false, false
		for _, recipe in Crafting.list do
			for _, m in recipe.materials do
				if m.alt then
					if recipe.slot == "ring" or recipe.slot == "necklace" or recipe.slot == "talisman" then
						jewel = true
					else
						weapon = true
					end
					expect(Items.get(m.alt) ~= nil).toBe(true)
					expect((m.altMax or 0) <= m.n / 2).toBe(true)
				end
			end
		end
		expect(jewel).toBe(true)
		expect(weapon).toBe(false)
		local scroll = Recipes.get("scroll_protection")
		assert(scroll, "scroll")
		expect(scroll.ingredients[2].alt).toBe("find_ink")
		expect(Recipes.get("transmute_emberheart") ~= nil).toBe(true)
	end)
end)

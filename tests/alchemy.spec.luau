--!strict
-- S07: time helpers, alchemist recipes, blessings, gathering and fishing data.

local Blessings = require("../src/shared/Data/Blessings")
local Families = require("../src/shared/Data/Families")
local Fish = require("../src/shared/Data/Fish")
local GatherNodes = require("../src/shared/Data/GatherNodes")
local Items = require("../src/shared/Data/Items")
local LootTables = require("../src/shared/Data/LootTables")
local Monsters = require("../src/shared/Data/Monsters")
local Npcs = require("../src/shared/Data/Npcs")
local Recipes = require("../src/shared/Data/Recipes")
local Test = require("./Test")
local Time = require("../src/shared/Logic/Time")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Time", function()
	it("computes UTC day numbers", function()
		expect(Time.dayNumber(0)).toBe(0)
		expect(Time.dayNumber(86399)).toBe(0)
		expect(Time.dayNumber(86400)).toBe(1)
	end)

	it("counts down without going negative", function()
		expect(Time.remaining(100, 40)).toBe(60)
		expect(Time.remaining(100, 140)).toBe(0)
	end)

	it("formats durations", function()
		expect(Time.format(5)).toBe("0:05")
		expect(Time.format(247)).toBe("4:07")
		expect(Time.format(3909)).toBe("1:05:09")
		expect(Time.format(-3)).toBe("0:00")
	end)

	it("limits the alchemy queue", function()
		local queue = { { recipeId = "a", readyAt = 10 }, { recipeId = "b", readyAt = 20 } }
		expect(Time.canQueue(queue, 3)).toBe(true)
		table.insert(queue, { recipeId = "c", readyAt = 5 })
		expect(Time.canQueue(queue, 3)).toBe(false)
		expect(Time.canQueue(queue, 4)).toBe(true)
	end)

	it("finds finished orders", function()
		local queue = {
			{ recipeId = "a", readyAt = 10 },
			{ recipeId = "b", readyAt = 20 },
			{ recipeId = "c", readyAt = 5 },
		}
		local ready = Time.readyItems(queue, 10)
		expect(#ready).toBe(2)
		expect(ready[1]).toBe(1)
		expect(ready[2]).toBe(3)
		expect(#Time.readyItems(queue, 0)).toBe(0)
	end)

	it("reports order progress", function()
		local order = { recipeId = "a", readyAt = 100 }
		expect(Time.progress(order, 100, 0)).toBe(0)
		expect(Time.progress(order, 100, 50)).toBe(0.5)
		expect(Time.progress(order, 100, 200)).toBe(1)
	end)
end)

describe("Recipes", function()
	it("has at least 25 recipes", function()
		expect(#Recipes.list >= 25).toBe(true)
	end)

	it("references existing items with positive amounts, gold and time", function()
		for _, recipe in Recipes.list do
			expect(Items.get(recipe.result.id) ~= nil).toBe(true)
			expect(recipe.result.n > 0).toBe(true)
			expect(recipe.time > 0).toBe(true)
			expect(recipe.gold > 0).toBe(true)
			expect(recipe.level >= 1 and recipe.level <= 100).toBe(true)
			expect(#recipe.ingredients > 0).toBe(true)
			for _, ingredient in recipe.ingredients do
				if not Items.get(ingredient.id) then
					error(`{recipe.id}: unknown ingredient {ingredient.id}`)
				end
				expect(ingredient.n > 0).toBe(true)
			end
		end
	end)

	it("brews blessings of every line up to Legendary, Legendary from level 85 (ALCH-1, audit P7)", function()
		for _, line in Blessings.lines do
			for rarity = 1, 5 do
				expect(Recipes.get(`blessing_{line}_{rarity}`) ~= nil).toBe(true)
			end
			local legendary = Recipes.get(`blessing_{line}_5`)
			assert(legendary, "missing data")
			expect(legendary.level).toBe(85)
			expect(legendary.gold).toBe(15000)
			expect(legendary.time).toBe(30 * 60)
			expect(legendary.ingredients).toEqual({
				{ id = "herb_frostleaf", n = 7 },
				{ id = "rare_frostcore", n = 1 },
				{ id = "legend_core", n = 1 },
			})
		end
	end)

	it("never asks for a herb before its region opens (ALCH-1, audit P2)", function()
		local herbLevel: { [string]: number } = {}
		for _, kind in GatherNodes.list do
			if kind.category == "herb" then
				for _, entry in kind.loot do
					herbLevel[entry.id] = kind.level
				end
			end
		end
		for _, recipe in Recipes.list do
			for _, ingredient in recipe.ingredients do
				local herb = herbLevel[ingredient.id]
				if herb and herb > recipe.level then
					error(`{recipe.id} (level {recipe.level}) needs {ingredient.id} (level {herb})`)
				end
			end
		end
	end)

	it("gives every recipe to one of the three alchemists, by its group (ALCH-1)", function()
		local npcs = 0
		for npcId, groups in Recipes.NPC_GROUPS do
			npcs += 1
			local def = Npcs.get(npcId)
			assert(def, `no NPC {npcId}`)
			expect(table.find(def.services, "alchemy" :: any) ~= nil).toBe(true)
			expect(Recipes.groupsOf(npcId)).toEqual(groups)
		end
		expect(npcs).toBe(3)
		expect(Recipes.groupsOf("alchemist")).toEqual({ "blessing" })
		expect(Recipes.groupsOf("merchant")).toEqual({})
		expect(Recipes.groupsOf(nil)).toEqual({})
		for _, recipe in Recipes.list do
			local groups = Recipes.NPC_GROUPS[recipe.npc]
			assert(groups, `{recipe.id}: unknown alchemist {recipe.npc}`)
			expect(table.find(groups, recipe.group) ~= nil).toBe(true)
		end
		for _, group in Recipes.groups do
			local owners = 0
			for _, groups in Recipes.NPC_GROUPS do
				if table.find(groups, group) then
					owners += 1
				end
			end
			expect(owners).toBe(1)
		end
	end)

	it("orders 1, 3 or 5 at once, the everlasting stones one at a time (ALCH-1, audit P3)", function()
		local blessing = Recipes.get("blessing_warrior_1")
		local stone = Recipes.get("stone_map_perm")
		assert(blessing and stone, "missing data")
		expect(Recipes.orderSize(blessing, nil)).toBe(1)
		expect(Recipes.orderSize(blessing, 3)).toBe(3)
		expect(Recipes.orderSize(blessing, 5)).toBe(5)
		expect(Recipes.orderSize(blessing, 4)).toBe(1)
		expect(Recipes.orderSize(blessing, 100)).toBe(1)
		expect(stone.single).toBe(true)
		expect(Recipes.orderSize(stone, 5)).toBe(1)
		for _, recipe in Recipes.list do
			expect(recipe.single == true).toBe(string.sub(recipe.result.id, -5) == "_perm")
		end
	end)

	it("brews herbal potions in batches of 20 for the healer's price, each restoring more (ALCH-1)", function()
		local n = 0
		for _, recipe in Recipes.list do
			if recipe.group == "potion" then
				n += 1
				local resource, quality = string.match(recipe.result.id, "^herbal_(%a+)_(%d)$")
				assert(resource and quality, recipe.id)
				local plain = Items.get(`potion_{resource}_{quality}`)
				local herbal = Items.get(recipe.result.id)
				assert(plain and herbal and plain.use and herbal.use, recipe.id)
				expect(recipe.result.n).toBe(20)
				expect(recipe.gold).toBe((plain.buyPrice or 0) * 20)
				expect(recipe.level).toBe(plain.level)
				expect(herbal.level).toBe(plain.level)
				expect(herbal.use.kind).toBe("potion")
				expect(herbal.use.resource).toBe(plain.use.resource)
				expect((herbal.use.pct or herbal.use.amount or 0) > (plain.use.pct or plain.use.amount or 0)).toBe(true)
				expect(herbal.bind).toBe("pickup")
				expect(herbal.buyPrice).toBeNil()
				expect(herbal.price).toBe(plain.price)
			end
		end
		expect(n).toBe(9)
	end)

	it("brews one bound weapon oil per monster family, with a part of that family (ALCH-1)", function()
		local families: { [string]: boolean } = {}
		for _, oil in Blessings.OILS do
			families[oil.family] = true
			local recipe = Recipes.get(`oil_{oil.family}`)
			local item = Items.get(`oil_{oil.family}`)
			assert(recipe and item and item.use, oil.family)
			expect(recipe.npc).toBe("alchemist_distiller")
			expect(recipe.level).toBe(oil.level)
			expect(item.use.kind).toBe("oil")
			expect(item.use.target).toBe(oil.family)
			expect(item.bind).toBe("pickup")
			expect(item.noSell).toBe(true)
			-- a monster of the family drops the part
			local part = recipe.ingredients[2].id
			local dropped = false
			for _, monster in Monsters.list do
				local loot = LootTables.get(monster.lootTable)
				if monster.family == oil.family and loot then
					for _, entry in loot.materials do
						if entry.id == part then
							dropped = true
						end
					end
				end
			end
			if not dropped then
				error(`oil_{oil.family}: no {oil.family} monster drops {part}`)
			end
		end
		for _, id in Families.ids do
			expect(families[id]).toBe(true)
		end
		expect(Blessings.OIL_VALUE > 0).toBe(true)
		expect(Blessings.OIL_DURATION).toBe(Blessings.DURATION)
	end)

	it("exchanges rare materials only downwards, never into the forbidden ones (ALCH-1)", function()
		local order = { rare_heartwood = 1, rare_moonshard = 2, rare_emberheart = 3, rare_frostcore = 4 }
		local n = 0
		for _, recipe in Recipes.list do
			if recipe.group == "exchange" then
				n += 1
				local into = recipe.result.id
				expect(into ~= "rare_frostcore" and into ~= "rare_starmetal" and into ~= "legend_core").toBe(true)
				expect(#recipe.ingredients).toBe(1)
				local from = recipe.ingredients[1]
				expect(from.n).toBe(3)
				expect(recipe.result.n).toBe(1)
				expect((order[from.id] or 0) > (order[into] or 99)).toBe(true)
			end
		end
		expect(n).toBe(6)
	end)

	it("transmutes essences 10 -> 1 and 8 -> 1", function()
		local shard = Recipes.get("transmute_shard")
		local crystal = Recipes.get("transmute_crystal")
		assert(shard and crystal, "missing data")
		expect(shard.ingredients[1].n).toBe(10)
		expect(crystal.ingredients[1].n).toBe(8)
		expect(shard.time).toBe(300)
	end)

	it("takes 2 to 60 minutes (the everlasting stones up to 6 hours, owner 2026-12-10)", function()
		-- one order of the recipe (ALCH-1: an order of 3 or 5 takes x n)
		for _, recipe in Recipes.list do
			local most = if string.sub(recipe.result.id, -5) == "_perm" then 6 * 3600 else 3600
			expect(recipe.time >= 120 and recipe.time <= most).toBe(true)
		end
	end)
end)

describe("Blessings", function()
	it("has 5 lines x 5 rarities, each with an item", function()
		expect(#Blessings.list).toBe(25)
		for _, blessing in Blessings.list do
			local def = Items.get(blessing.itemId)
			assert(def and def.use, "missing data")
			expect(def.use.kind).toBe("blessing")
			expect(def.use.target).toBe(blessing.id)
			expect(def.rarity).toBe(blessing.rarity)
		end
	end)

	it("matches the Warrior line from DESIGN §11", function()
		local common = Blessings.get("warrior_1")
		local epic = Blessings.get("warrior_4")
		local legendary = Blessings.get("warrior_5")
		assert(common and epic and legendary, "missing data")
		expect(common.stats.maxHp).toBe(100)
		expect(common.stats.str).toBe(5)
		expect(epic.stats.critChance).toBe(3)
		expect(legendary.stats.maxHp).toBe(800)
		expect(legendary.stats.expBonus).toBe(10)
		expect(legendary.stats.dropBonus).toBe(10)
	end)

	it("grows stronger with rarity", function()
		for _, line in Blessings.lines do
			for rarity = 2, 5 do
				local lower = Blessings.get(`{line}_{rarity - 1}`)
				local higher = Blessings.get(`{line}_{rarity}`)
				assert(lower and higher, "missing data")
				for stat, value in lower.stats do
					expect((higher.stats[stat] or 0) >= value).toBe(true)
				end
			end
		end
	end)
end)

describe("Gathering", function()
	-- owner 2026-12-15: + 2 spots of the Misty Coast (coast_bay, coast_deep)
	it("defines 5 ores, 5 herbs and 6 fishing spots", function()
		local counts = { ore = 0, herb = 0, fishing = 0 }
		for _, kind in GatherNodes.list do
			counts[kind.category] += 1
		end
		expect(counts.ore).toBe(5)
		expect(counts.herb).toBe(5)
		expect(counts.fishing).toBe(6)
	end)

	it("uses the DESIGN §12 timings", function()
		local vein = GatherNodes.get("vein_copper")
		local bush = GatherNodes.get("bush_meadowsweet")
		assert(vein and bush, "missing data")
		expect(vein.tool).toBe("pickaxe")
		expect(vein.time).toBe(2.5)
		expect(vein.respawn).toBe(60)
		expect(bush.tool).toBeNil()
		expect(bush.time).toBe(1.5)
		expect(bush.respawn).toBe(45)
	end)

	it("drops existing items", function()
		for _, kind in GatherNodes.list do
			if kind.tool then
				expect(Items.get(kind.tool) ~= nil).toBe(true)
			end
			for _, entry in kind.loot do
				expect(Items.get(entry.id) ~= nil).toBe(true)
			end
			if kind.category == "fishing" then
				expect(Fish.get(kind.spot or "") ~= nil).toBe(true)
			end
		end
	end)

	it("has fish that exist and a sane minigame", function()
		for _, spot in Fish.spots do
			for _, fish in spot.fish do
				expect(Items.get(fish.id) ~= nil).toBe(true)
				expect(fish.zone > 0.05 and fish.zone < 0.5).toBe(true)
				expect(fish.speed > 0).toBe(true)
			end
			expect(spot.chestChance < 0.1).toBe(true)
		end
		for _, entry in Fish.CHEST_LOOT do
			expect(Items.get(entry.id) ~= nil).toBe(true)
		end
	end)

	it("picks fish by weight", function()
		local spot = Fish.get("meadows")
		assert(spot, "missing data")
		expect(Fish.pick(spot, 0).id).toBe("fish_carp")
		expect(Fish.pick(spot, 0.999).id).toBe("fish_goldfin")
	end)
end)

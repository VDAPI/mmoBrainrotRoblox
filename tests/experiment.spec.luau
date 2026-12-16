--!strict
-- alchemia: kociol (2026-12-15): the Cauldron of Experiments (Data/Experiments, Logic/Experiment, Strange Potions).

local Experiment = require("../src/shared/Logic/Experiment")
local Experiments = require("../src/shared/Data/Experiments")
local Items = require("../src/shared/Data/Items")
local Test = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Data/Experiments", function()
	it("holds 30 recipes with unique ids and sets of 2-3 different ingredients", function()
		expect(#Experiments.list).toBe(30)
		local ids: { [string]: boolean } = {}
		local sets: { [string]: string } = {}
		for _, recipe in Experiments.list do
			expect(ids[recipe.id]).toBeNil()
			ids[recipe.id] = true
			expect(#recipe.ingredients).toBeBetween(Experiments.MIN_INGREDIENTS, Experiments.MAX_INGREDIENTS)
			local seen: { [string]: boolean } = {}
			for _, itemId in recipe.ingredients do
				expect(seen[itemId]).toBeNil()
				seen[itemId] = true
				if not Experiment.isIngredient(itemId) then
					error(`{recipe.id}: {itemId} is not a cauldron ingredient`)
				end
			end
			local key = Experiment.key(recipe.ingredients)
			if sets[key] then
				error(`{recipe.id} and {sets[key]} share one set`)
			end
			sets[key] = recipe.id
			expect(Experiments.get(recipe.id)).toBe(recipe)
			expect(Experiments.ofItem(recipe.itemId)).toBe(recipe)
		end
	end)

	it("has exactly four useful potions, each bound and unsellable; the looks are tradable", function()
		local useful = 0
		for _, recipe in Experiments.list do
			local def = Items.get(recipe.itemId)
			if def == nil then
				error(`missing item {recipe.itemId}`)
			end
			local d = def :: any
			expect(d.use and d.use.kind).toBe("strange")
			expect(d.use.target).toBe(recipe.id)
			if recipe.useful then
				useful += 1
				expect(d.bind).toBe("pickup")
				expect(d.noSell).toBe(true)
			else
				expect(d.bind).toBeNil()
			end
		end
		expect(useful).toBe(4)
	end)

	it("has every text in Polish and English", function()
		local keys = { "window.cauldron.title", "cauldron.announce", "cauldron.info", "cosmetic.aura_cauldron" }
		for _, recipe in Experiments.list do
			table.insert(keys, `item.{recipe.itemId}.name`)
			table.insert(keys, `item.{recipe.itemId}.desc`)
			table.insert(keys, `cauldron.fx.{recipe.id}`)
			table.insert(keys, `cauldron.hint.{recipe.id}.1`)
			table.insert(keys, `cauldron.hint.{recipe.id}.2`)
		end
		for _, key in keys do
			if type((pl :: any)[key]) ~= "string" or type((en :: any)[key]) ~= "string" then
				error(`missing text {key}`)
			end
		end
	end)
end)

describe("Logic/Experiment", function()
	local first = Experiments.list[1]

	it("matches a set in any order and misses an unknown one", function()
		local reversed = table.clone(first.ingredients)
		table.sort(reversed, function(a, b)
			return a > b
		end)
		expect(Experiment.match(reversed)).toBe(first)
		expect(Experiment.match({ "herb_meadowsweet", "ore_iron" })).toBeNil()
	end)

	it("checks what the player put in", function()
		expect(Experiment.check(first.ingredients)).toBeNil()
		expect(Experiment.check("x")).toBe("error.badRequest")
		expect(Experiment.check({ "herb_meadowsweet", "herb_meadowsweet" })).toBe("error.badRequest")
		expect(Experiment.check({ "herb_meadowsweet" })).toBe("cauldron.error.count")
		expect(Experiment.check({ "herb_meadowsweet", "ore_copper", "ore_iron", "fish_carp" })).toBe(
			"cauldron.error.count"
		)
		expect(Experiment.check({ "herb_meadowsweet", "no_such_item" })).toBe("cauldron.error.notIngredient")
	end)

	it("costs 20 gold a level", function()
		expect(Experiment.goldCost(1)).toBe(20)
		expect(Experiment.goldCost(37)).toBe(740)
		expect(Experiment.goldCost(0)).toBe(20)
	end)

	it("mixes the liquid's colour from the ingredients", function()
		local liquid, smoke = Experiment.mixColors(first.ingredients)
		expect(string.match(liquid, "^#%x%x%x%x%x%x$") ~= nil).toBe(true)
		expect(string.match(smoke, "^#%x%x%x%x%x%x$") ~= nil).toBe(true)
		expect(Experiment.mixColors({})).toBe(Experiments.MURKY_COLOR)
	end)

	it("sanitizes old or broken saves", function()
		expect(Experiment.sanitize(nil)).toEqual(Experiment.newState())
		local state = Experiment.sanitize({
			found = { [first.id] = 20000.7, nope = 3 },
			fx = { murky = 50, nope = 9, [first.id] = 0 / 0 },
			since = -4,
			brews = 3,
		})
		expect(state.found).toEqual({ [first.id] = 20000 })
		expect(state.fx).toEqual({ murky = 50 })
		expect(state.since).toBe(0)
		expect(state.brews).toBe(3)
	end)

	it("deepens one more hint a day, the lowest undiscovered pages first", function()
		local state = Experiment.newState()
		expect(Experiment.deepCount(state, 100)).toBe(0)
		state.since = 100
		local deep, fresh = Experiment.deepHints(state, 100)
		expect(deep[Experiment.ORDER[1].id]).toBe(true)
		expect(fresh).toBeNil()
		state.found[Experiment.ORDER[1].id] = 100
		deep, fresh = Experiment.deepHints(state, 102)
		expect(deep[Experiment.ORDER[2].id]).toBe(true)
		expect(deep[Experiment.ORDER[4].id]).toBe(true)
		expect(deep[Experiment.ORDER[5].id]).toBeNil()
		expect(fresh).toBe(Experiment.ORDER[4].id)
		local pages = Experiment.pages(state, 102)
		expect(#pages).toBe(30)
		expect(pages[1].found).toBe(true)
		expect(pages[1].hint).toBe(2)
		expect(pages[30].hint).toBe(1)
		expect(pages[4].fresh).toBe(true)
	end)

	it("drinks: the same group replaces, the time never shortens, the miss gives murky fumes", function()
		local giant, shrink = Experiments.get("giant"), Experiments.get("shrink")
		assert(giant and shrink, "size potions")
		local fx = Experiment.drink({}, giant, 1000)
		expect(fx.giant).toBe(1000 + giant.minutes * 60)
		fx = Experiment.drink(fx, shrink, 1010)
		expect(fx.giant).toBeNil()
		expect(fx.shrink).toBe(1010 + shrink.minutes * 60)
		fx = Experiment.drink(fx, nil, 1020)
		expect(fx.murky).toBe(1020 + Experiments.MURKY_SECONDS)
		local state = Experiment.sanitize({ fx = fx })
		expect(Experiment.isActive(state, "shrink", 1030)).toBe(true)
		expect(Experiment.isActive(state, "murky", 1020 + Experiments.MURKY_SECONDS)).toBe(false)
		expect(Experiment.scaleOf(state, 1030, true)).toBe(shrink.look.scale)
		expect(Experiment.scaleOf(state, 1030, false)).toBe(1)
		-- an expired effect is dropped on the next drink
		fx = Experiment.drink(fx, giant, 1010 + shrink.minutes * 60 + 1)
		expect(fx.shrink).toBeNil()
		expect(fx.murky).toBeNil()
	end)

	it("never draws a size change in PvP, the arena, a duel or on a mount", function()
		expect(Experiment.sizeAllowed({})).toBe(true)
		expect(Experiment.sizeAllowed({ pvp = true })).toBe(false)
		expect(Experiment.sizeAllowed({ arena = true })).toBe(false)
		expect(Experiment.sizeAllowed({ duel = true })).toBe(false)
		expect(Experiment.sizeAllowed({ fight = true })).toBe(false)
		expect(Experiment.sizeAllowed({ riding = true })).toBe(false)
	end)

	it("gives the gatherer's bonus every third gathering", function()
		expect(Experiment.gatherBonus(1)).toBe(0)
		expect(Experiment.gatherBonus(2)).toBe(0)
		expect(Experiment.gatherBonus(3)).toBe(Experiments.GATHER_BONUS)
		expect(Experiment.gatherBonus(6)).toBe(Experiments.GATHER_BONUS)
		expect(Experiment.gatherBonus(0)).toBe(0)
	end)
end)

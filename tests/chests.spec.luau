--!strict
-- Dragon Shop chests (Data/Chests, Logic/Chests): Roblox's rules for paid random items and no pay-to-win.

local Chests = require("../src/shared/Data/Chests")
local ChestLogic = require("../src/shared/Logic/Chests")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local Items = require("../src/shared/Data/Items")
local Premium = require("../src/shared/Logic/Premium")
local Products = require("../src/shared/Data/Products")
local Rng = require("../src/shared/Logic/Rng")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local CLASSES = { "Warrior", "Mage", "Hunter", "Cleric" }

local function context(class: string?, extra: { [string]: any }?): ChestLogic.Context
	local ctx: any = {
		classId = class or "Warrior",
		owned = {},
		pets = {},
		mounts = {},
		autoPotionForever = false,
		offered = function(def: Cosmetics.Def): boolean
			return def.hidden ~= true
		end,
	}
	for key, value in extra or {} do
		ctx[key] = value
	end
	return ctx
end

local function sum(list: { ChestLogic.Outcome }): number
	local total = 0
	for _, outcome in list do
		total += outcome.chance
	end
	return total
end

local function groupChances(list: { ChestLogic.Outcome }): { [string]: number }
	local out: { [string]: number } = {}
	for _, outcome in list do
		out[outcome.group] = (out[outcome.group] or 0) + outcome.chance
	end
	return out
end

T.describe("Chests", function()
	T.it("the data is whole: weights, groups, goods and texts", function()
		for _, chest in Chests.list do
			local weight = 0
			local seen: { [string]: boolean } = {}
			for _, group in chest.groups do
				weight += group.weight
				T.expect(seen[group.id]).toBe(nil)
				seen[group.id] = true
				T.expect((group.pool == nil) ~= (group.rewards == nil)).toBe(true)
				for _, reward in group.rewards or {} do
					local entry = Products.getShop(reward.shop)
					if not entry or not ChestLogic.SHOP_KINDS[entry.kind] then
						error(`{chest.key}.{group.id}: {reward.shop} cannot be in a chest`)
					end
				end
			end
			T.expect(weight).toBe(100)
			for _, key in { `premium.chest.{chest.key}`, `premium.chest.{chest.key}.short` } do
				T.expect({ key, pl[key] ~= nil and en[key] ~= nil }).toEqual({ key, true })
			end
			for id in seen do
				local key = `premium.chest.group.{id}`
				T.expect({ key, pl[key] ~= nil and en[key] ~= nil }).toEqual({ key, true })
			end
		end
	end)

	T.it("every class has something in every group but the mount looks, and the chances add up to 1", function()
		for _, class in CLASSES do
			for _, chest in Chests.list do
				local list = ChestLogic.outcomes(chest, context(class))
				T.expect(math.abs(sum(list) - 1) < 1e-9).toBe(true)
				local found: { [string]: boolean } = {}
				local seen: { [string]: boolean } = {}
				for _, outcome in list do
					found[outcome.group] = true
					T.expect(outcome.chance > 0).toBe(true)
					T.expect(ChestLogic.worth(outcome) > 0).toBe(true) -- no outcome is worth nothing
					T.expect({ outcome.id, seen[outcome.id] == nil }).toEqual({ outcome.id, true }) -- one line, one chance
					seen[outcome.id] = true
				end
				for _, group in chest.groups do
					T.expect({ group.id, found[group.id] == true }).toEqual({ group.id, group.id ~= "mountLooks" })
				end
			end
		end
	end)

	T.it("nothing the player owns or cannot use is in the list, and its share goes to the plainer things", function()
		local tailor = Chests.get("chest_tailor") :: Chests.Chest
		for _, outcome in ChestLogic.outcomes(tailor, context("Mage")) do
			local def = Cosmetics.get(outcome.id)
			if def then
				T.expect(def.class == nil or def.class == "Mage").toBe(true)
				T.expect(def.obtain).toBe(nil)
			end
		end
		local before = ChestLogic.outcomes(tailor, context())
		local small = {}
		for _, outcome in before do
			if outcome.group == "trinkets" then
				small[outcome.id] = true
			end
		end
		local rest = groupChances(ChestLogic.outcomes(tailor, context(nil, { owned = small })))
		T.expect(math.abs(rest.elixirs - 0.44) < 1e-9).toBe(true)
		T.expect(math.abs(rest.outfits - 0.2) < 1e-9).toBe(true)
		local after = ChestLogic.outcomes(tailor, context(nil, { owned = { [before[2].id] = true } }))
		T.expect(#after).toBe(#before - 1)
		T.expect(math.abs(sum(after) - 1) < 1e-9).toBe(true)
		T.expect(ChestLogic.signature(before) ~= ChestLogic.signature(after)).toBe(true)

		local dragon = Chests.get("chest_dragon") :: Chests.Chest
		local looks = 0
		for _, outcome in ChestLogic.outcomes(dragon, context(nil, { mounts = { mount_horse = { lvl = 1 } } })) do
			local def = Cosmetics.get(outcome.id)
			if def and def.kind == "mountskin" then
				looks += 1
				T.expect(def.mount).toBe("mount_horse")
			end
		end
		T.expect(looks > 0).toBe(true)

		local traveler = Chests.get("chest_traveler") :: Chests.Chest
		for _, outcome in ChestLogic.outcomes(traveler, context(nil, { autoPotionForever = true })) do
			T.expect(outcome.id ~= "autopotion_1d").toBe(true)
		end
	end)

	T.it("outfits: none that leave the game, only those cut for the character, a pair once", function()
		local dragon = Chests.get("chest_dragon") :: Chests.Chest
		local function outfits(sex: string?, owned: { [string]: boolean }?): { [string]: boolean }
			local out: { [string]: boolean } = {}
			for _, outcome in ChestLogic.outcomes(dragon, context("Mage", { sex = sex, owned = owned or {} })) do
				local def = Cosmetics.get(outcome.id)
				if def and def.kind == "outfit" then
					T.expect({ def.id, def.retiring == true }).toEqual({ def.id, false })
					T.expect(sex == nil or def.body == nil or def.body == sex).toBe(true)
					T.expect(def.pair ~= nil and out[def.pair] == true).toBe(false)
					out[def.id] = true
				end
			end
			return out
		end
		outfits(nil)
		local man, woman = outfits("m"), outfits("f")
		local pairsSeen = 0
		for _, def in Cosmetics.list do
			if def.pair and man[def.id] then
				pairsSeen += 1
				T.expect(woman[def.pair]).toBe(true)
				T.expect(outfits("f", { [def.id] = true })[def.pair]).toBe(nil) -- owned with its other half
			end
		end
		T.expect(pairsSeen > 0).toBe(true)
	end)

	T.it("a chest with nothing left, a restricted country, the limit and the balance refuse", function()
		local tailor = Chests.get("chest_tailor") :: Chests.Chest
		local owned: { [string]: boolean } = {}
		for _, def in Cosmetics.list do
			owned[def.id] = true
		end
		local rich = { dragonShards = 1e6, shopLimits = Premium.emptyLimits() }
		local now = 1_800_000_000
		local none = ChestLogic.outcomes(tailor, context(nil, { owned = owned, pets = owned }))
		T.expect({ ChestLogic.canBuy(tailor, rich, now, false, none) }).toEqual({ false, "premium.error.chestEmpty" })
		local list = ChestLogic.outcomes(tailor, context())
		T.expect((ChestLogic.canBuy(tailor, rich, now, false, list))).toBe(true)
		T.expect({ ChestLogic.canBuy(tailor, rich, now, true, list) })
			.toEqual({ false, "premium.error.randomRestricted" })
		T.expect({ ChestLogic.canBuy(tailor, { dragonShards = tailor.price - 1 }, now, false, list) })
			.toEqual({ false, "premium.error.shards" })
		local limits = Premium.emptyLimits()
		for _ = 1, tailor.dailyLimit do
			limits = Premium.countPurchase(ChestLogic.entryOf(tailor), { shopLimits = limits }, now)
		end
		T.expect({ ChestLogic.canBuy(tailor, { dragonShards = 1e6, shopLimits = limits }, now, false, list) })
			.toEqual({ false, "premium.error.dailyLimit" })
	end)

	T.it("no pay-to-win: no equipment, no power items around their limits, no Dragon Shards", function()
		-- Data/Products entries whose daily limit guards item power never come out of a chest
		for _, chest in Chests.list do
			for _, group in chest.groups do
				for _, reward in group.rewards or {} do
					local entry = Products.getShop(reward.shop) :: Products.ShopEntry
					T.expect({ reward.shop, entry.random == true }).toEqual({ reward.shop, false })
					local def = if entry.itemId then Items.get(entry.itemId) else nil
					T.expect({ reward.shop, def ~= nil and def.category == "equipment" })
						.toEqual({ reward.shop, false })
				end
			end
		end
	end)

	T.it("the average is worth the price for every collection, or the chest is not sold", function()
		local rich = { dragonShards = 1e6, shopLimits = Premium.emptyLimits() }
		for _, chest in Chests.list do
			local fresh = ChestLogic.average(ChestLogic.outcomes(chest, context()))
			if fresh < chest.price * 1.1 or fresh > chest.price * 1.6 then
				error(`{chest.key}: average {fresh} for {chest.price}`)
			end
			-- everything up to a price already owned: the chest never turns into a cheap way to the best things
			for limit = 100, 1800, 100 do
				local owned: { [string]: boolean } = {}
				for _, def in Cosmetics.list do
					if def.price <= limit then
						owned[def.id] = true
					end
				end
				local list = ChestLogic.outcomes(chest, context(nil, { owned = owned, pets = owned }))
				local worth = ChestLogic.average(list)
				if worth > chest.price * 1.7 then
					error(`{chest.key}: average {worth} for {chest.price} with all up to {limit}`)
				end
				T.expect((ChestLogic.canBuy(chest, rich, 1_800_000_000, false, list))).toBe(worth >= chest.price)
			end
		end
	end)

	T.it("gold stays within 1,400 x level a week, whatever the player owns", function()
		local all: { [string]: boolean } = {}
		for _, def in Cosmetics.list do
			all[def.id] = true
		end
		for _, extra in { {}, { owned = all, pets = all, autoPotionForever = true } } do
			local gold = 0
			for _, chest in Chests.list do
				for _, outcome in ChestLogic.outcomes(chest, context(nil, extra)) do
					local entry = Products.getShop(outcome.id)
					if entry and entry.kind == "gold" then
						gold += outcome.chance * Premium.goldOf(entry, 1) * chest.dailyLimit * 7
					end
				end
			end
			T.expect(gold <= 1400.001).toBe(true)
		end
	end)

	T.it("the draw follows the odds shown", function()
		local chest = Chests.get("chest_traveler") :: Chests.Chest
		local list = ChestLogic.outcomes(chest, context())
		local rng = Rng.new(7)
		local count: { [string]: number } = {}
		local n = 40000
		for _ = 1, n do
			local outcome = ChestLogic.pick(list, rng:next()) :: ChestLogic.Outcome
			count[outcome.group] = (count[outcome.group] or 0) + 1
		end
		for _, group in chest.groups do
			T.expect(math.abs(count[group.id] / n * 100 - group.weight) < 1).toBe(true)
		end
		T.expect(ChestLogic.pick(list, 0) == list[1]).toBe(true)
		T.expect(ChestLogic.pick(list, 1 - 1e-12) == list[#list]).toBe(true)
	end)

	T.it("percentages keep four digits after the first one", function()
		T.expect(ChestLogic.percent(0.3)).toBe("30")
		T.expect(ChestLogic.percent(0.16 / 17)).toBe("0.94118")
		T.expect(ChestLogic.percent(0.01 / 12)).toBe("0.083333")
		T.expect(ChestLogic.percent(1)).toBe("100")
	end)
end)

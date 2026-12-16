--!strict
-- Audit 2026-12-15 (przedmioty-plecak P3 / P4, przedmioty-sortowanie P3 / P4): backpack pages of 42, the padlocks that
-- close the last row with the next backpack, the backpack merchant's "+N slots" and refusal of a smaller backpack,
-- the one protection rule of the bulk actions and their plans (count and sum before the click), the split picker's
-- quick amounts, and the Dragon Shop backpacks a merchant takes for 1 gold.

local fs = require("@lune/fs")

local BackpackPages = require("../src/shared/Logic/BackpackPages")
local Inventory = require("../src/shared/Logic/Inventory")
local ItemRoll = require("../src/shared/Logic/ItemRoll")
local ItemValue = require("../src/shared/Logic/ItemValue")
local Items = require("../src/shared/Data/Items")
local Rarities = require("../src/shared/Data/Rarities")
local Rng = require("../src/shared/Logic/Rng")
local T = require("./Test")
local Tidy = require("../src/shared/Logic/Tidy")

local counter = 0
local function uid(): string
	counter += 1
	return `p{counter}`
end

local function gear(id: string, rarity: number): any
	return ItemRoll.rollItem(id, (Items.get(id) :: any).level, rarity, Rng.new(3), uid())
end

T.describe("Backpack pages (audit 2026-12-15)", function()
	T.it("42 slots a page, 7 a row; the last page holds the rest", function()
		T.expect(BackpackPages.PAGE % BackpackPages.COLUMNS).toBe(0)
		T.expect(BackpackPages.count(20)).toBe(1)
		T.expect(BackpackPages.count(42)).toBe(1)
		T.expect(BackpackPages.count(43)).toBe(2)
		T.expect(BackpackPages.count(210)).toBe(5)
		T.expect(BackpackPages.count(0)).toBe(1)
		T.expect({ BackpackPages.range(1, 60) }).toEqual({ 1, 42 })
		T.expect({ BackpackPages.range(2, 60) }).toEqual({ 43, 60 })
		T.expect(BackpackPages.pageOf(42)).toBe(1)
		T.expect(BackpackPages.pageOf(43)).toBe(2)
	end)

	T.it("counts the used slots of a page", function()
		local inv = { ["1"] = {}, ["42"] = {}, ["43"] = {}, ["60"] = {} }
		T.expect(BackpackPages.used(inv, 1, 60)).toBe(2)
		T.expect(BackpackPages.used(inv, 2, 60)).toBe(2)
	end)

	T.it("padlocks close the last row of every backpack size", function()
		for _, def in Items.byId do
			if def.category == "backpack" then
				for _, pockets in { false, true } do
					local shown = Inventory.capacityOf(def.id, pockets)
					local locks = BackpackPages.locks(shown)
					T.expect({ def.id, (shown + locks) % BackpackPages.COLUMNS }).toEqual({ def.id, 0 })
					T.expect(locks < BackpackPages.COLUMNS).toBe(true)
				end
			end
		end
	end)

	T.it("the next backpack is the smallest one for gold with more room", function()
		local after20 = BackpackPages.nextBackpack(20)
		T.expect(after20 and after20.id).toBe("backpack_30")
		local after100 = BackpackPages.nextBackpack(100)
		T.expect(after100 and after100.id).toBe("backpack_130")
		T.expect(BackpackPages.nextBackpack(200)).toBeNil()
		-- a Dragon Shop backpack of 150: the next for gold is 160
		local after150 = BackpackPages.nextBackpack(150)
		T.expect(after150 and after150.id).toBe("backpack_160")
	end)

	T.it("the merchant shows +N and refuses what is not bigger", function()
		local b60, b45, b100 = Items.get("backpack_60"), Items.get("backpack_45"), Items.get("backpack_100")
		assert(b60 and b45 and b100, "backpacks")
		T.expect(BackpackPages.offer(b100, "backpack_60", 60)).toEqual({ state = "bigger", more = 40 })
		T.expect(BackpackPages.offer(b45, "backpack_60", 60)).toEqual({ state = "smaller", more = 0 })
		T.expect(BackpackPages.offer(b60, "backpack_60", 60)).toEqual({ state = "current", more = 0 })
		-- the same size as a worn Dragon Shop backpack is no step up
		T.expect(BackpackPages.offer(b100, "backpack_premium_100", 100).state).toBe("smaller")
	end)

	T.it("the server refuses a smaller backpack and no longer reorders the backpack on a purchase", function()
		local src = fs.readFile("src/server/Services/ShopService.luau")
		local buy = assert(string.match(src, "local function buyBackpack(.-)\nend\n"))
		T.expect(string.find(buy, "BackpackPages.offer(", 1, true) ~= nil).toBe(true)
		T.expect(string.find(buy, '"backpacks.error.smaller"', 1, true) ~= nil).toBe(true)
		-- compact only when items stand above the new capacity (overflow), never otherwise
		T.expect(string.find(buy, "Inventory.lastIndex(char.inventory) > capacity", 1, true) ~= nil).toBe(true)
	end)
end)

T.describe("Tidy: one protection rule, plans with count and sum (audit 2026-12-15)", function()
	T.it("protects locked, bound and named items", function()
		local free = gear("sword1h_1", Rarities.COMMON)
		T.expect(Tidy.protected(free)).toBe(false)
		local locked = table.clone(free)
		locked.locked = true
		T.expect(Tidy.protected(locked)).toBe(true)
		local bound = table.clone(free)
		bound.bound = true
		T.expect(Tidy.protected(bound)).toBe(true)
		for id, def in Items.byId do
			if def.fixedBonuses then
				T.expect({ id, Tidy.protected(ItemRoll.makeStack(id, 1, uid())) }).toEqual({ id, true })
				break
			end
		end
	end)

	T.it("quick sell: the unprotected gear up to the rarity, with the gold it brings", function()
		local common = gear("sword1h_1", Rarities.COMMON)
		local unique = gear("bow_1", Rarities.UNIQUE)
		local lockedCommon = gear("wand_1", Rarities.COMMON)
		lockedCommon.locked = true
		local inv: any = {
			["1"] = common,
			["3"] = unique,
			["4"] = lockedCommon,
			["5"] = ItemRoll.makeStack("essence_dust", 10, uid()),
		}
		local plan = Tidy.sellPlan(inv, Rarities.COMMON)
		T.expect(plan.indices).toEqual({ 1 })
		T.expect(plan.total).toBe(ItemValue.sellPrice(common))
		local both = Tidy.sellPlan(inv, Rarities.UNIQUE)
		T.expect(both.indices).toEqual({ 1, 3 })
		T.expect(both.count).toBe(2)
		T.expect(both.total).toBe(ItemValue.sellPrice(common) + ItemValue.sellPrice(unique))
	end)

	T.it("the server's quick sell takes exactly the plan and keeps the whole batch for buying back", function()
		local src = fs.readFile("src/server/Services/ShopService.luau")
		local sellAll = assert(string.match(src, "local function sellAll(.-)\nend\n"))
		T.expect(string.find(sellAll, "Tidy.sellPlan(", 1, true) ~= nil).toBe(true)
		local sell = assert(string.match(src, "local function sell%(.-\nend\n"))
		-- shop audit 2026-12-15: the saved buyback (Logic/ShopSell.pushSold) drops a batch entry only when nothing else is left
		T.expect(string.find(sell, "batch = if batch then true else nil", 1, true) ~= nil).toBe(true)
		local shopSell = fs.readFile("src/shared/Logic/ShopSell.luau")
		T.expect(string.find(shopSell, "and not out[i].batch then", 1, true) ~= nil).toBe(true)
		-- sorting waits for the end of a trade (a stack on the table must not move)
		local inv = fs.readFile("src/server/Services/InventoryService.luau")
		local sort = assert(string.match(inv, "local function sortInventory(.-)\nend\n"))
		T.expect(string.find(sort, "tradeLocked[player]", 1, true) ~= nil).toBe(true)
	end)

	T.it("putting materials away: the unprotected material stacks", function()
		local dust = ItemRoll.makeStack("essence_dust", 10, uid())
		local lockedDust = ItemRoll.makeStack("essence_shard", 4, uid())
		lockedDust.locked = true
		local inv: any = { ["2"] = dust, ["7"] = lockedDust, ["9"] = gear("sword1h_1", Rarities.COMMON) }
		local plan = Tidy.depositPlan(inv)
		T.expect(plan.indices).toEqual({ 2 })
		T.expect(plan.total).toBe(10)
	end)

	T.it("the split picker's amounts: 1, half, all but one, without repeats", function()
		T.expect(Tidy.splitChoices(2)).toEqual({ 1 })
		T.expect(Tidy.splitChoices(3)).toEqual({ 1, 2 })
		T.expect(Tidy.splitChoices(50)).toEqual({ 1, 25, 49 })
	end)

	T.it("a Dragon Shop backpack sells for 1 gold once replaced (owner 2026-12-15)", function()
		for _, cap in { 100, 150, 200 } do
			local item = ItemRoll.makeStack(`backpack_premium_{cap}`, 1, uid())
			T.expect({ cap, ItemValue.canSell(item) }).toEqual({ cap, true })
			T.expect({ cap, ItemValue.sellPrice(item) }).toEqual({ cap, 1 })
		end
	end)
end)

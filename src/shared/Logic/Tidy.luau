--!strict
-- Bulk tidying of the backpack (audit 2026-12-15, przedmioty-sortowanie P3 / P4): one protection rule for every bulk
-- action and the plan of each, so the menu shows the count and the sum before the click and the server does exactly
-- that. Pure; tested in tests/backpackpages.spec.luau.
--   protected(item, def?)            never taken by a bulk action: locked, bound or a named (boss) item
--   sellPlan(inv, maxRarity)         quick sell: the unprotected equipment up to `maxRarity` (only `quickSell`
--                                    rarities), with the gold it brings
--   depositPlan(inv)                 "put the materials away": the unprotected material stacks
--   splitChoices(n)                  the split picker's quick amounts: 1, half and all but one

local ItemRoll = require("./ItemRoll")
local ItemValue = require("./ItemValue")
local Items = require("../Data/Items")
local Rarities = require("../Data/Rarities")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance

local Tidy = {}

function Tidy.protected(item: ItemInstance, def: Items.ItemDef?): boolean
	local d = def or Items.get(item.id)
	return item.locked == true or item.bound == true or (d ~= nil and d.fixedBonuses ~= nil)
end

export type Plan = { indices: { number }, count: number, total: number }

local function sorted(indices: { number }): { number }
	table.sort(indices)
	return indices
end

-- Gear the character of `level` cannot wear yet stays (2026-12-29: the traders sell it ahead of the level).
function Tidy.sellPlan(inv: { [string]: ItemInstance }, maxRarity: number, level: number?): Plan
	local limit = math.clamp(math.floor(maxRarity), Rarities.COMMON, Rarities.UNIQUE)
	local indices: { number } = {}
	local total = 0
	for key, item in inv do
		local def = Items.get(item.id)
		local index = tonumber(key)
		if
			index
			and def
			and def.category == "equipment"
			and item.rarity <= limit
			and Rarities.get(item.rarity).quickSell
			and not Tidy.protected(item, def)
			and not (level ~= nil and ItemRoll.requiredLevel(item) > level)
			and ItemValue.canSell(item, def)
		then
			table.insert(indices, index)
			total += ItemValue.sellPrice(item, def)
		end
	end
	return { indices = sorted(indices), count = #indices, total = total }
end

function Tidy.depositPlan(inv: { [string]: ItemInstance }): Plan
	local indices: { number } = {}
	local units = 0
	for key, item in inv do
		local def = Items.get(item.id)
		local index = tonumber(key)
		if index and def and def.category == "material" and not Tidy.protected(item, def) then
			table.insert(indices, index)
			units += item.n
		end
	end
	return { indices = sorted(indices), count = #indices, total = units }
end

-- The quick amounts of a stack of `n` (at least 2): one, half (rounded down) and all but one, without repeats.
function Tidy.splitChoices(n: number): { number }
	local out: { number } = {}
	for _, amount in { 1, math.floor(n / 2), n - 1 } do
		if amount >= 1 and amount < n and not table.find(out, amount) then
			table.insert(out, amount)
		end
	end
	return out
end

return Tidy

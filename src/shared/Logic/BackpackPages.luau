--!strict
-- Backpack pages and the next backpack (audit 2026-12-15, przedmioty-plecak P3 / P4; owner: "strony jak torby w
-- Margonem"). Pure; tested in tests/backpackpages.spec.luau.
--   PAGE, COLUMNS                     42 slots a page, 7 a row (the grid's row is always 7: a page is 6 whole rows)
--   count(shown)                      how many pages the slots drawn (capacity, or more with overflow) take
--   range(page, shown)                the first and last slot index of a page
--   pageOf(index)                     the page a slot index is on
--   used(inv, page, shown)            the occupied slots of a page
--   locks(shown)                      the padlock cells that close the last page's last row
--   nextBackpack(capacity)            the smallest backpack sold for gold with more room than `capacity` (nil: none)
--   offer(def, wornCapacity)          the merchant card's state: "current", "smaller" or "bigger" with its +N slots

local Items = require("../Data/Items")

local BackpackPages = {}

BackpackPages.PAGE = 42
BackpackPages.COLUMNS = 7

function BackpackPages.count(shown: number): number
	return math.max(1, math.ceil(shown / BackpackPages.PAGE))
end

function BackpackPages.range(page: number, shown: number): (number, number)
	local first = (page - 1) * BackpackPages.PAGE + 1
	return first, math.min(shown, page * BackpackPages.PAGE)
end

function BackpackPages.pageOf(index: number): number
	return math.max(1, math.ceil(index / BackpackPages.PAGE))
end

function BackpackPages.used(inv: { [string]: any }, page: number, shown: number): number
	local first, last = BackpackPages.range(page, shown)
	local n = 0
	for i = first, last do
		if inv[tostring(i)] ~= nil then
			n += 1
		end
	end
	return n
end

-- The padlocks after the last slot, up to the end of its row (0 when the row is whole).
function BackpackPages.locks(shown: number): number
	return (BackpackPages.COLUMNS - shown % BackpackPages.COLUMNS) % BackpackPages.COLUMNS
end

-- The backpacks the backpack merchant sells (a gold price), by capacity.
local function forSale(): { Items.ItemDef }
	local out = {}
	for _, def in Items.byId do
		if def.category == "backpack" and (def.buyPrice or 0) > 0 then
			table.insert(out, def)
		end
	end
	table.sort(out, function(a, b)
		return (a.capacity or 0) < (b.capacity or 0)
	end)
	return out
end

local SALE = forSale()

function BackpackPages.nextBackpack(capacity: number): Items.ItemDef?
	for _, def in SALE do
		if (def.capacity or 0) > capacity then
			return def
		end
	end
	return nil
end

export type Offer = { state: "current" | "smaller" | "bigger", more: number }

-- `wornCapacity`: the worn backpack's own capacity (without Merchant's Pockets). A backpack as big as the worn one is
-- no step up either ("smaller": the merchant does not sell it), unless it is the worn one itself.
function BackpackPages.offer(def: Items.ItemDef, wornId: string?, wornCapacity: number): Offer
	if wornId == def.id then
		return { state = "current", more = 0 }
	end
	local more = (def.capacity or 0) - wornCapacity
	return { state = if more > 0 then "bigger" else "smaller", more = math.max(0, more) }
end

return BackpackPages

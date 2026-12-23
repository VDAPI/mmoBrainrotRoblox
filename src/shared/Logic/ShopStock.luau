--!strict
-- What a gold shop sells now (Port Mgieł's overseas trader, docs/zespol/swiat/PLAN.md §2, question 5). A shop without
-- `weekly` sells every entry; one with `weekly = { count, salt }` sells `count` of its entries, drawn like the offer of
-- the week (Logic/WeeklyOffer): Logic/Rng seeded with the week number (Monday 00:00 UTC, Logic/Time.weekNumber), so
-- every server and client has the same stock without any messaging. Pure.

local Rng = require("./Rng")
local Shops = require("../Data/Shops")
local Time = require("./Time")

local SEED_STEP = 7919 -- a prime, as in Logic/WeeklyOffer: consecutive weeks get seeds far apart

local ShopStock = {}

local function keyOf(entry: Shops.Entry): string
	return entry.key or entry.item
end

-- The week's draw without the repeat rule (keys of the entries, shuffled).
local function shuffled(shop: Shops.ShopDef, salt: number, week: number): { string }
	local keys: { string } = {}
	for _, entry in shop.entries do
		table.insert(keys, keyOf(entry))
	end
	Rng.new(week * SEED_STEP + salt):shuffle(keys)
	return keys
end

-- The entries `shop` sells in week `week`, in the shop's own order. What the raw draw of the week before had comes last,
-- so with a pool of twice the count the stock is all but new every week.
function ShopStock.forWeek(shop: Shops.ShopDef, week: number): { Shops.Entry }
	local weekly = shop.weekly
	if not weekly or weekly.count >= #shop.entries then
		return shop.entries
	end
	local before: { [string]: boolean } = {}
	for i, key in shuffled(shop, weekly.salt, week - 1) do
		if i <= weekly.count then
			before[key] = true
		end
	end
	-- the goods that were not there last week come first
	local picked: { [string]: boolean } = {}
	local n = 0
	local draw = shuffled(shop, weekly.salt, week)
	for _, fresh in { true, false } do
		for _, key in draw do
			if n < weekly.count and (before[key] ~= true) == fresh then
				picked[key] = true
				n += 1
			end
		end
	end
	local out: { Shops.Entry } = {}
	for _, entry in shop.entries do
		if picked[keyOf(entry)] then
			table.insert(out, entry)
		end
	end
	return out
end

-- The entries `shop` sells at `now` (seconds, Util/Clock).
function ShopStock.at(shop: Shops.ShopDef, now: number): { Shops.Entry }
	return ShopStock.forWeek(shop, Time.weekNumber(now))
end

return ShopStock

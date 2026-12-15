--!strict
-- Auction house and mail balance (DESIGN §18). The auction takes a 1 % deposit when listing (kept on
-- cancel, returned with the payment on a sale) and a 5 % fee from the sale price.

export type Category = {
	id: string,
	nameKey: string,
	slots: { string }?, -- equipment slot groups (Items.Types.SlotGroup)
	itemCategories: { string }?, -- Items.Types.Category for non-equipment
	-- Auction v2 (2026-12-15, P2): equipment is indexed per level band (Auction.levelBand levels per map), so a level
	-- filter reads its own part of the market; the other categories keep one map each
	banded: boolean?,
	-- Auction v2 (P5): part of a stack can be bought (owner question 1, recommended: materials and consumables)
	partBuy: boolean?,
}

local function category(
	id: string,
	slots: { string }?,
	itemCategories: { string }?,
	flags: { banded: boolean?, partBuy: boolean? }?
): Category
	return {
		id = id,
		nameKey = `auction.category.{id}`,
		slots = slots,
		itemCategories = itemCategories,
		banded = flags and flags.banded,
		partBuy = flags and flags.partBuy,
	}
end

local CATEGORIES: { Category } = {
	category("weapon", { "weapon" }, nil, { banded = true }),
	category("offhand", { "offhand" }, nil, { banded = true }),
	category("armor", { "helmet", "armor", "gloves", "boots" }, nil, { banded = true }),
	category("jewelry", { "necklace", "ring", "talisman" }, nil, { banded = true }),
	category("material", nil, { "material" }, { partBuy = true }),
	category("consumable", nil, { "consumable", "scroll", "stone" }, { partBuy = true }),
	category("other", nil, { "backpack", "tool" }),
}

local byId: { [string]: Category } = {}
for _, entry in CATEGORIES do
	byId[entry.id] = entry
end

local Auction = table.freeze({
	depositPct = 1,
	feePct = 5,
	durations = { 24, 48 }, -- hours
	maxListings = 20, -- active listings per character
	minPrice = 1,
	maxPrice = 1000000000,
	pageSize = 20,
	scanLimit = 200, -- index entries read per index map (category, or category + level band) and sort direction
	searchCacheSeconds = 10,
	expireSweepSeconds = 300,
	historySize = 20, -- sales remembered per item id and rarity for the average price
	-- Auction v2 (2026-12-15)
	levelBand = 10, -- P2: levels per index map of a banded category (1-10, 11-20, ...)
	forMeLevels = 10, -- P1 "Dla mnie": items from (level - forMeLevels + 1) up to the character's level
	priceWarnLowPct = 40, -- P3/P7: the listing asks twice when the unit price is under this % of the average
	priceWarnHighPct = 300, -- ... or over this %
})

local Mail = table.freeze({
	lifetimeDays = 30,
	maxParcels = 100, -- per account, counts only for letters from players (2026-12-15)
	-- 2026-12-15: game, auction and admin parcels always fit up to this hard cap (gold from a sale is never lost)
	maxParcelsGame = 300,
	maxItemsPerParcel = 10,
	-- audyt-spolecznosc 2026-12-15: a parcel that will go back or vanish this many days before its term turns red
	-- in the mail window and is named in a notice at login (Logic/Mail.term)
	warnDays = 2,
})

return table.freeze({
	categories = CATEGORIES,
	categoryById = byId,
	getCategory = function(id: string): Category?
		return byId[id]
	end,
	Auction = Auction,
	Mail = Mail,
})

--!strict
-- Auction house rules (DESIGN §18), pure so they run in Lune and inside DataStore UpdateAsync callbacks:
-- listing checks, deposit/fee/payout, the MemoryStore index key and summary, search filtering and the
-- listing state machine active -> sold | cancelled | expired (each transition only from "active").

local Binding = require("./Binding")
local Config = require("../Config")
local Market = require("../Data/Market")
local Rarities = require("../Data/Rarities")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance

local Rules = Market.Auction

export type Status = "active" | "sold" | "cancelled" | "expired"

export type Listing = {
	id: string,
	sellerUserId: number,
	sellerCharId: string,
	sellerName: string,
	item: ItemInstance,
	price: number,
	deposit: number,
	category: string,
	createdAt: number,
	expiresAt: number,
	status: Status,
	buyerName: string?,
	closedAt: number?,
	feePct: number?, -- S121: sale fee percent fixed when listed (VIP); nil = Market.Auction.feePct
	shard: string?, -- Auction v2 (P2): the index map (Auction.shardOf); nil = listed before, in the category's map
}

-- Short index entry (MemoryStore value).
export type Summary = {
	id: string,
	i: string, -- item id
	r: number, -- rarity
	l: number, -- required level
	c: string, -- classes joined by "," ("" = any)
	p: number, -- price
	il: number, -- item level
	u: number, -- upgrade
	n: number, -- stack size
	e: number, -- expires at (os.time)
	sn: string, -- seller name
	su: number, -- seller user id
	q: string, -- folded search text
	v: number?, -- S30: rarity format (Rarities.RV); summaries without it carry a pre-S30 rarity in `r`
}

export type Filter = {
	category: string?,
	slot: string?, -- Auction v2 (P4): one slot group of the category (helmet, ring, ...); checked by the service
	class: string?,
	minLevel: number?,
	maxLevel: number?,
	rarity: number?,
	text: string?, -- folded
}

-- Minimal item definition fields the rules need.
export type DefLike = { category: string, slot: string?, level: number, classes: { string }? }

local Auction = {}

function Auction.categoryOf(def: DefLike): string
	for _, category in Market.categories do
		if def.slot and category.slots and table.find(category.slots, def.slot) then
			return category.id
		end
		if not def.slot and category.itemCategories and table.find(category.itemCategories, def.category) then
			return category.id
		end
	end
	return "other"
end

function Auction.deposit(price: number): number
	return math.max(1, math.floor(price * Rules.depositPct / 100))
end

-- The sale fee; `feePct` is the listing's own percent (S121 VIP), default Market.Auction.feePct.
function Auction.fee(price: number, feePct: number?): number
	return math.floor(price * (feePct or Rules.feePct) / 100)
end

-- What the seller receives by mail after a sale: price minus fee plus the returned deposit.
function Auction.payout(price: number, deposit: number, feePct: number?): number
	return price - Auction.fee(price, feePct) + deposit
end

-- S121: the active listings limit with and without VIP (Config.Vip.auctionExtraListings on top).
function Auction.maxListingsFor(vip: boolean): number
	return Rules.maxListings + (if vip then Config.Vip.auctionExtraListings else 0)
end

-- S121: the sale fee percent of a new listing (VIP: Config.Vip.auctionFeeMul of the base fee).
function Auction.feePctFor(vip: boolean): number
	return Rules.feePct * (if vip then Config.Vip.auctionFeeMul else 1)
end

function Auction.validPrice(price: number): boolean
	return price == math.floor(price) and price >= Rules.minPrice and price <= Rules.maxPrice
end

-- Checks before an item leaves the backpack. Returns (ok, errorKey?).
function Auction.validateListing(
	item: ItemInstance?,
	def: DefLike?,
	price: number,
	hours: number,
	activeCount: number,
	gold: number,
	maxListings: number? -- S121: Auction.maxListingsFor(vip); default Market.Auction.maxListings
): (boolean, string?)
	if not item or not def then
		return false, "auction.error.noItem"
	end
	if item.locked then
		return false, "item.error.locked"
	end
	if Binding.isBound(item) then
		return false, "auction.error.bound"
	end
	if not Auction.validPrice(price) then
		return false, "auction.error.price"
	end
	if not table.find(Rules.durations, hours) then
		return false, "error.badRequest"
	end
	if activeCount >= (maxListings or Rules.maxListings) then
		return false, "auction.error.limit"
	end
	if gold < Auction.deposit(price) then
		return false, "auction.error.deposit"
	end
	return true, nil
end

-- Index keys sort by price (zero padded), ties by listing id.
function Auction.indexKey(price: number, id: string): string
	return string.format("%012d_%s", price, id)
end

function Auction.summary(listing: Listing, def: DefLike?, searchText: string): Summary
	local item = listing.item
	return {
		id = listing.id,
		i = item.id,
		r = item.rarity,
		l = if def then def.level else 1,
		c = if def and def.classes then table.concat(def.classes, ",") else "",
		p = listing.price,
		il = item.ilvl,
		u = item.up or 0,
		n = item.n or 1,
		e = listing.expiresAt,
		sn = listing.sellerName,
		su = listing.sellerUserId,
		q = searchText,
		v = Rarities.RV,
	}
end

-- S30: index entries written before the new rarity ladder are mapped when read (listings live <= 48 h).
-- Mutates and returns the summary; idempotent.
function Auction.upgradeSummary(summary: Summary): Summary
	if summary.v ~= Rarities.RV then
		summary.r = Rarities.fromLegacy[tonumber(summary.r) or 1] or Rarities.COMMON
		summary.v = Rarities.RV
	end
	return summary
end

function Auction.matches(summary: Summary, filter: Filter, now: number): boolean
	if summary.e <= now then
		return false
	end
	if filter.class and summary.c ~= "" and not table.find(string.split(summary.c, ","), filter.class) then
		return false
	end
	if filter.minLevel and summary.l < filter.minLevel then
		return false
	end
	if filter.maxLevel and summary.l > filter.maxLevel then
		return false
	end
	if filter.rarity and summary.r ~= filter.rarity then
		return false
	end
	if filter.text and filter.text ~= "" and not string.find(summary.q, filter.text, 1, true) then
		return false
	end
	return true
end

-- Auction v2 (P5): the price of one piece of a stack (the whole price for a single item).
function Auction.unitPrice(price: number, n: number?): number
	return price / math.max(1, n or 1)
end

-- Sorts summaries by the price of one piece (P5: 50 ores for 500 before 1 ore for 20), then by the whole price, then
-- by id, in place.
function Auction.sort(list: { Summary }, descending: boolean)
	table.sort(list, function(a, b)
		local ua, ub = Auction.unitPrice(a.p, a.n), Auction.unitPrice(b.p, b.n)
		if ua ~= ub then
			return if descending then ua > ub else ua < ub
		end
		if a.p ~= b.p then
			return if descending then a.p > b.p else a.p < b.p
		end
		return a.id < b.id
	end)
end

-- Index maps (Auction v2, P2) ---------------------------------------------------------------------
-- A banded category (equipment) has one map per Market.Auction.levelBand levels ("weapon_3" = levels 21-30), so a
-- level filter reads only its own bands and the scan limit no longer hides offers of other levels; the other
-- categories keep their single map (its name is the category's id, as before).

local MAX_BAND = math.ceil(Config.MaxLevel / Rules.levelBand)

function Auction.bandOf(level: number): number
	return math.clamp(math.ceil(math.max(1, level) / Rules.levelBand), 1, MAX_BAND)
end

function Auction.isBanded(category: string): boolean
	local entry = Market.getCategory(category)
	return entry ~= nil and entry.banded == true
end

-- The index map of a listing of this category and required level.
function Auction.shardOf(category: string, level: number): string
	return if Auction.isBanded(category) then `{category}_{Auction.bandOf(level)}` else category
end

-- The index maps a search of `category` between the levels reads (every band without a level filter).
function Auction.shardsFor(category: string, minLevel: number?, maxLevel: number?): { string }
	if not Auction.isBanded(category) then
		return { category }
	end
	local first = Auction.bandOf(minLevel or 1)
	local last = Auction.bandOf(maxLevel or Config.MaxLevel)
	local out = {}
	for band = first, last do
		table.insert(out, `{category}_{band}`)
	end
	return out
end

-- Every index map of a category.
function Auction.allShards(category: string): { string }
	return Auction.shardsFor(category, nil, nil)
end

-- State machine ------------------------------------------------------------------------------------

local function active(listing: Listing?, now: number): (boolean, string?)
	if not listing then
		return false, "auction.error.gone"
	end
	if listing.status ~= "active" then
		return false, if listing.status == "sold" then "auction.error.sold" else "auction.error.gone"
	end
	if listing.expiresAt <= now then
		return false, "auction.error.expired"
	end
	return true, nil
end

function Auction.buy(listing: Listing?, buyerUserId: number, buyerName: string, now: number): (boolean, string?)
	local ok, err = active(listing, now)
	if not ok then
		return false, err
	end
	local l = listing :: Listing
	if l.sellerUserId == buyerUserId then
		return false, "auction.error.own"
	end
	l.status = "sold"
	l.buyerName = buyerName
	l.closedAt = now
	return true, nil
end

-- Part of a stack (Auction v2, P5) --------------------------------------------------------------------
-- Materials and consumables (Market category `partBuy`) sell in parts when every piece costs at least 1 gold. A part
-- costs its share of the price rounded up; the rest of the stack stays listed for the rest of the price (always >= 1),
-- and the deposit waits for the last piece (it comes back with the payment of the final sale).

function Auction.canBuyPart(category: string, n: number, price: number): boolean
	local entry = Market.getCategory(category)
	return entry ~= nil and entry.partBuy == true and n > 1 and price >= n
end

function Auction.partPrice(price: number, n: number, qty: number): number
	return math.ceil(price * qty / math.max(1, n))
end

-- Takes `qty` pieces off the stack: the listing keeps the rest at the rest of the price. Returns (ok, errorKey?, cost).
function Auction.buyPart(listing: Listing?, buyerUserId: number, qty: number, now: number): (boolean, string?, number?)
	local ok, err = active(listing, now)
	if not ok then
		return false, err, nil
	end
	local l = listing :: Listing
	if l.sellerUserId == buyerUserId then
		return false, "auction.error.own", nil
	end
	local n = l.item.n or 1
	if qty ~= math.floor(qty) or qty < 1 or qty >= n or not Auction.canBuyPart(l.category, n, l.price) then
		return false, "error.badRequest", nil
	end
	local cost = Auction.partPrice(l.price, n, qty)
	l.price -= cost
	l.item.n = n - qty
	return true, nil, cost
end

function Auction.cancel(listing: Listing?, sellerUserId: number, sellerCharId: string, now: number): (boolean, string?)
	if not listing or listing.status ~= "active" then
		return false, if listing and listing.status == "sold" then "auction.error.sold" else "auction.error.gone"
	end
	if listing.sellerUserId ~= sellerUserId or listing.sellerCharId ~= sellerCharId then
		return false, "auction.error.notYours"
	end
	listing.status = "cancelled"
	listing.closedAt = now
	return true, nil
end

-- Only active listings past their time expire; anything else is left alone (idempotent sweeps).
function Auction.expire(listing: Listing?, now: number): (boolean, string?)
	if not listing or listing.status ~= "active" then
		return false, "auction.error.gone"
	end
	if listing.expiresAt > now then
		return false, "auction.error.notExpired"
	end
	listing.status = "expired"
	listing.closedAt = now
	return true, nil
end

-- Price history -----------------------------------------------------------------------------------

function Auction.pushHistory(history: { number }?, price: number): { number }
	local list = if history then table.clone(history) else {}
	table.insert(list, price)
	while #list > Rules.historySize do
		table.remove(list, 1)
	end
	return list
end

-- Auction v2 (P3): the history of one item id at one rarity (a Common and a Legendary sword no longer share an average).
function Auction.historyKey(itemId: string, rarity: number): string
	return `{itemId}:{rarity}`
end

-- Auction v2 (P3, P7): "low" when the unit price is under priceWarnLowPct % of the average, "high" when over
-- priceWarnHighPct %, nil otherwise or without an average.
function Auction.priceWarning(price: number, n: number, average: number?): ("low" | "high")?
	if not average or average <= 0 then
		return nil
	end
	local unit = Auction.unitPrice(price, n)
	if unit * 100 < average * Rules.priceWarnLowPct then
		return "low"
	end
	if unit * 100 > average * Rules.priceWarnHighPct then
		return "high"
	end
	return nil
end

-- Average price per unit, nil without history.
function Auction.average(history: { number }?): number?
	if not history or #history == 0 then
		return nil
	end
	local sum = 0
	for _, price in history do
		sum += price
	end
	return math.floor(sum / #history + 0.5)
end

return Auction

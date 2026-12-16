--!strict
-- Auction house across servers (DESIGN §18). Listings live in the Auction DataStore ("Listing_<id>") with
-- the full item; the search index is a MemoryStore SortedMap per category (Market/Index). Rules and the
-- listing state machine are in Logic/Auction.
--   List   : the item and the 1 % deposit leave the character first (no yield), then the listing is written;
--            on failure both come back. The id is kept in `character.auctions` ("My listings").
--   Buy    : the buyer's gold is taken first, then UpdateAsync flips active -> sold only if the listing is still
--            active, unexpired and at the expected price (two buyers can never both win); on failure the
--            gold comes back. Item -> backpack (or mail when full), payment minus 5 % + deposit -> seller's mail.
--   Cancel : active -> cancelled, the item goes to the seller's mail (the deposit is kept).
--   Expire : every server sweeps the index every 5 min; active -> expired happens once (UpdateAsync), and
--            only the server that made the transition mails the item back.
-- Auction v2 (2026-12-15): equipment is indexed per level band (Auction.shardOf, P2) so no offer hides behind the
-- scan limit; a search says when a map held more than it read (`capped`). Materials and consumables sell in parts
-- (Auction.buyPart, P5). The price hint gives the cheapest offer now and the average per item id and rarity (P3).

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Auction = require(Shared.Logic.Auction)
local Config = require(Shared.Config)
local Index = require(script.Parent.Parent.Market.Index)
local ItemEffects = require(Shared.Logic.ItemEffects)
local ItemName = require(Shared.Logic.ItemName)
local Items = require(Shared.Data.Items)
local KeyStore = require(script.Parent.Parent.Market.KeyStore)
local Log = require(Shared.Util.Log)
local Market = require(Shared.Data.Market)
local Net = require(Shared.Net)
local PaidGold = require(Shared.Logic.PaidGold)
local Notify = require(script.Parent.Parent.Market.Notify)
local Rarities = require(Shared.Data.Rarities)
local StoneRenames = require(Shared.Logic.StoneRenames)
local Types = require(Shared.Types)

-- S30: full listings stored before the new rarity ladder get their item upgraded when read (idempotent). S134g: a
-- Legendary / Mythic gets its skill effects instead of the legendary / mythic lines (Logic/ItemEffects.migrateItem,
-- seeded by the uid; no class known here: the item's own classes).
local function upgraded(listing: any): any
	if type(listing) == "table" and type(listing.item) == "table" then
		StoneRenames.apply(listing.item) -- owner 2026-12-15: old dungeon stones (Logic/StoneRenames)
		local def = Items.get(listing.item.id)
		Rarities.upgradeItem(listing.item, def)
		ItemEffects.migrateItem(listing.item, def, nil)
	end
	return listing
end

local log = Log.new("AuctionService")

type ItemInstance = Types.ItemInstance
type Listing = Auction.Listing

local AuctionService = {
	Name = "AuctionService",
	Deps = {
		"DataService",
		"PlayerStateService",
		"InventoryService",
		"NpcService",
		"MailService",
		"MonetizationService", -- S121: VIP listings limit and fee (depends on none of the above)
		"PlayerPolicyService", -- AUD-sklep: paid gold and IsPaidItemTradingAllowed
	},
}

local Rules = Market.Auction

local DataService: any
local PlayerStateService: any
local MonetizationService: any
local InventoryService: any
local NpcService: any
local MailService: any
local PlayerPolicyService: any

local store: KeyStore.KeyStore
local busy: { [Player]: boolean } = {}
-- (index map .. direction) -> { at, entries, capped }
local searchCache: { [string]: { at: number, entries: { Auction.Summary }, capped: boolean } } = {}

local function key(id: string): string
	return `Listing_{id}`
end

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

local function withLock(player: Player, fn: () -> (boolean, string?)): (boolean, string?)
	if busy[player] then
		return false, "error.busy"
	end
	busy[player] = true
	local ok, result, err = pcall(fn)
	busy[player] = nil
	if not ok then
		log:error("auction request failed for %s: %s", player.Name, tostring(result))
		return false, "error.internal"
	end
	return result, err
end

local function addGold(player: Player, delta: number)
	PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return math.max(0, gold + delta)
	end)
end

local function setOwnListing(player: Player, id: string, present: boolean)
	local char = character(player)
	if char then
		PlayerStateService.Set(player, { "character", "auctions", id }, if present then true else nil)
	end
end

local function activeCount(char: Types.CharacterData): number
	local n = 0
	for _ in (char.auctions or {}) :: { [string]: boolean } do
		n += 1
	end
	return n
end

-- Second sorted index by expiry time (S15): the sweep reads the earliest entries instead of scanning
-- every category, so expired listings are found no matter how big the market is.
local EXPIRY = "expiry"

local function expiryKey(listing: Listing): string
	return Auction.indexKey(listing.expiresAt, listing.id)
end

local function forgetSearch(shard: string)
	searchCache[shard .. "a"] = nil
	searchCache[shard .. "d"] = nil
end

-- The index maps that may hold a listing's entry: its own map; a listing from before the level bands (no `shard`)
-- sits in its category's map or, once moved there (migrateLegacy), in its band's map.
local function shardsOf(listing: Listing): { string }
	if listing.shard then
		return { listing.shard }
	end
	local def = Items.get(listing.item.id)
	local banded = Auction.shardOf(listing.category, if def then def.level else 1)
	return if banded == listing.category then { banded } else { listing.category, banded }
end

-- Removes the search entry of `listing` at `price` (default its own price).
local function dropSearchEntry(listing: Listing, price: number?)
	for _, shard in shardsOf(listing) do
		Index.remove(shard, Auction.indexKey(price or listing.price, listing.id))
		forgetSearch(shard)
	end
end

local function dropFromIndex(listing: Listing)
	dropSearchEntry(listing)
	Index.remove(EXPIRY, expiryKey(listing))
end

local function itemArg(item: ItemInstance): string
	return `#item:{item.id}:{item.up or 0}`
end

-- List ---------------------------------------------------------------------------------------------

local function list(player: Player, index: number, price: number, hours: number): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if not NpcService.NearService(player, "auction") then
		return false, "npc.error.tooFar"
	end
	if InventoryService.IsTradeLocked(player) then
		return false, "trade.error.locked"
	end
	local item = InventoryService.Get(player, index)
	local def = item and Items.get(item.id)
	-- S121: VIP lists more and pays a lower fee, fixed on the listing now (the sale may happen after VIP ends)
	local vip = MonetizationService.HasVip(player)
	local ok, err =
		Auction.validateListing(item, def, price, hours, activeCount(char), char.gold, Auction.maxListingsFor(vip))
	if not ok then
		return false, err
	end
	local listed = item :: ItemInstance
	local deposit = Auction.deposit(price)
	local now = os.time()
	local listing: Listing = {
		id = string.gsub(HttpService:GenerateGUID(false), "-", ""),
		sellerUserId = player.UserId,
		sellerCharId = char.id,
		sellerName = char.name,
		item = listed,
		price = price,
		deposit = deposit,
		category = Auction.categoryOf(def :: any),
		createdAt = now,
		expiresAt = now + hours * 3600,
		status = "active",
		feePct = if vip then Auction.feePctFor(true) else nil,
	}
	listing.shard = Auction.shardOf(listing.category, (def :: any).level)
	-- Item and deposit leave before the yield; they come back if the write fails.
	InventoryService.SetSlot(player, index, nil)
	addGold(player, -deposit)
	local written, _, writeErr = store:update(key(listing.id), function(current: any?)
		if current ~= nil then
			return nil, "market.error.store"
		end
		return listing, nil
	end)
	if not written then
		addGold(player, deposit)
		if InventoryService.Get(player, index) == nil and character(player) == char then
			InventoryService.SetSlot(player, index, listed)
		elseif InventoryService.AddItem(player, listed) > 0 then
			MailService.Send(player.UserId, {
				from = "system",
				subjectKey = "mail.subject.returned",
				items = { listed },
				charId = char.id,
			})
		end
		return false, writeErr or "market.error.store"
	end
	setOwnListing(player, listing.id, true)
	DataService.Save(player)
	local summary = Auction.summary(listing, def :: any, ItemName.searchText(listed.id))
	local shard = listing.shard :: string
	if not Index.set(shard, Auction.indexKey(price, listing.id), summary, hours * 3600 + 3600) then
		log:warn("listing %s written but not indexed", listing.id)
	end
	Index.set(EXPIRY, expiryKey(listing), { id = listing.id, e = listing.expiresAt }, hours * 3600 + 86400)
	forgetSearch(shard)
	log:info("%s listed %s x%d for %d (%s)", player.Name, listed.id, listed.n, price, listing.id)
	return true, nil
end

-- Search -------------------------------------------------------------------------------------------

-- The entries of one index map (cached), and whether the map held more than the scan limit read.
local function entriesFor(shard: string, descending: boolean): ({ Auction.Summary }, boolean)
	local cacheKey = shard .. (if descending then "d" else "a")
	local cached = searchCache[cacheKey]
	if cached and os.clock() - cached.at < Rules.searchCacheSeconds then
		return cached.entries, cached.capped
	end
	local ok, range = Index.range(shard, descending, Rules.scanLimit)
	local entries = {}
	if ok then
		for _, entry in range do
			if type(entry.value) == "table" then
				table.insert(entries, Auction.upgradeSummary(entry.value))
			end
		end
	end
	local capped = ok and #range >= Rules.scanLimit
	searchCache[cacheKey] = { at = os.clock(), entries = entries, capped = capped }
	return entries, capped
end

-- Every slot group of every category (a valid `slot` filter).
local function isSlotOf(category: string?, slot: string): boolean
	for _, c in Market.categories do
		if (category == nil or c.id == category) and c.slots and table.find(c.slots, slot) then
			return true
		end
	end
	return false
end

local function readFilter(raw: { [any]: any }): (Auction.Filter?, string?)
	local category = raw.category
	if category ~= nil and (type(category) ~= "string" or not Market.getCategory(category)) then
		return nil, nil
	end
	local function num(v: any): number?
		return if type(v) == "number" and v == v and v >= 0 and v <= 1000 then math.floor(v) else nil
	end
	local text = if type(raw.text) == "string" then string.sub(raw.text, 1, 40) else nil
	local slot = if type(raw.slot) == "string" and isSlotOf(category, raw.slot) then raw.slot else nil
	return {
		slot = slot,
		class = if type(raw.class) == "string" and #raw.class <= 16 then raw.class else nil,
		minLevel = num(raw.minLevel),
		maxLevel = num(raw.maxLevel),
		rarity = num(raw.rarity),
		text = if text and text ~= "" then ItemName.fold(text) else nil,
	},
		category
end

local function search(player: Player, raw: { [any]: any }, page: number, descending: boolean): (boolean, any)
	local filter, category = readFilter(raw)
	if not filter then
		return false, "error.badRequest"
	end
	local now = os.time()
	local found: { Auction.Summary } = {}
	local categoryOf: { [string]: string } = {} -- listing id -> category (whether a part can be bought)
	local capped = false
	local categories: { string } = {}
	if category then
		table.insert(categories, category)
	else
		for _, c in Market.categories do
			table.insert(categories, c.id)
		end
	end
	for _, c in categories do
		-- P2: only the level bands of the filter
		for _, shard in Auction.shardsFor(c, filter.minLevel, filter.maxLevel) do
			local entries, full = entriesFor(shard, descending)
			capped = capped or full
			for _, summary in entries do
				local def = if filter.slot then Items.get(summary.i) else nil
				if
					Auction.matches(summary, filter, now)
					and (not filter.slot or (def ~= nil and def.slot == filter.slot))
					and not categoryOf[summary.id]
				then
					table.insert(found, summary)
					categoryOf[summary.id] = c
				end
			end
		end
	end
	Auction.sort(found, descending)
	local pages = math.max(1, math.ceil(#found / Rules.pageSize))
	local current = math.clamp(page, 1, pages)
	local results = {}
	for i = (current - 1) * Rules.pageSize + 1, math.min(#found, current * Rules.pageSize) do
		local s = found[i]
		table.insert(results, {
			id = s.id,
			item = { uid = s.id, id = s.i, rarity = s.r, ilvl = s.il, up = s.u, n = s.n, bonuses = {}, bound = false },
			price = s.p,
			level = s.l,
			classes = s.c, -- P1: "" = any class; the row marks another class
			part = Auction.canBuyPart(categoryOf[s.id], s.n, s.p), -- P5: part of the stack can be bought
			expiresAt = s.e,
			seller = s.sn,
			own = s.su == player.UserId,
		})
	end
	-- `capped`: a map held more offers than one read takes (the total is then "at least")
	return true, { results = results, page = current, pages = pages, total = #found, capped = capped }
end

-- Full listing for the tooltip (bonuses are not in the index).
local detailCache: { [string]: { at: number, item: any } } = {}

local function details(player: Player, id: string): (boolean, any)
	if not NpcService.NearService(player, "auction") then
		return false, "npc.error.tooFar"
	end
	local cached = detailCache[id]
	if cached and os.clock() - cached.at < 30 then
		return true, cached.item
	end
	local ok, listing = store:get(key(id))
	if not ok then
		return false, "market.error.store"
	end
	if not listing or listing.status ~= "active" then
		return false, "auction.error.gone"
	end
	upgraded(listing)
	detailCache[id] = { at = os.clock(), item = listing.item }
	return true, listing.item
end

-- Buy ----------------------------------------------------------------------------------------------

-- `qty` and `stackN` (Auction v2, P5): buy `qty` pieces of a stack of `stackN` (both as the buyer saw them); nil, or
-- the whole stack, buys the listing.
local function buy(player: Player, id: string, expectedPrice: number, qty: number?, stackN: number?): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if not NpcService.NearService(player, "auction") then
		return false, "npc.error.tooFar"
	end
	local part = qty ~= nil and stackN ~= nil and qty < stackN
	if part and ((qty :: number) < 1 or not Auction.validPrice(expectedPrice)) then
		return false, "error.badRequest"
	end
	local cost = if part then Auction.partPrice(expectedPrice, stackN :: number, qty :: number) else expectedPrice
	if char.gold < cost or cost < 1 then
		return false, "shop.error.gold"
	end
	-- AUD-sklep (2026-12-15): gold bought in the Dragon Shop pays another player only where PolicyService allows
	-- trading paid items (Logic/PaidGold)
	local paidOk, paidErr = PaidGold.canGive(
		expectedPrice,
		char.gold,
		char.paidGold,
		PlayerPolicyService.PaidTradingAllowed(player),
		"auction.error.paidGold"
	)
	if not paidOk then
		return false, paidErr
	end
	-- Gold is reserved first and refunded on any failure.
	addGold(player, -cost)
	local pieceUid = string.gsub(HttpService:GenerateGUID(false), "-", "")
	local piece: ItemInstance? = nil
	local seen: Listing? = nil -- the listing as the update read it (a stale search entry is dropped on failure)
	local ok, written, err = store:update(key(id), function(current: any?)
		seen = if current then table.clone(current) else nil
		if current and current.price ~= expectedPrice then
			return nil, "auction.error.priceChanged"
		end
		if not part then
			local bought, reason = Auction.buy(current, player.UserId, char.name, os.time())
			if not bought then
				return nil, reason
			end
			return current, nil
		end
		if current and (current.item.n or 1) ~= stackN then
			return nil, "auction.error.priceChanged"
		end
		local split = if current then table.clone(current.item) else nil
		local bought, reason, paid = Auction.buyPart(current, player.UserId, qty :: number, os.time())
		if not bought or not split or paid ~= cost then
			return nil, reason or "auction.error.priceChanged"
		end
		split.uid = pieceUid
		split.n = qty :: number
		split.bonuses = table.clone(split.bonuses or {})
		piece = split
		return current, nil
	end)
	if not ok or not written then
		addGold(player, cost)
		-- a search entry at a price the listing no longer has, or of a closed listing, goes (MemoryStore races of
		-- partial sales and the v2 index move leave such entries until their time ends)
		local stale = seen :: Listing?
		if stale and (stale.price ~= expectedPrice or stale.status ~= "active") then
			dropSearchEntry(stale, expectedPrice)
		end
		return false, err
	end
	local listing = upgraded(written) :: Listing
	local item = if part then piece :: ItemInstance else listing.item
	-- Item to the buyer (backpack, or mail when it does not fit / the character switched meanwhile).
	local fits = character(player) == char and InventoryService.CanFit(player, { item })
	if fits then
		InventoryService.AddItem(player, item)
	else
		MailService.Send(player.UserId, {
			from = "auction",
			subjectKey = "mail.subject.bought",
			args = { item = itemArg(item) },
			items = { item },
			charId = char.id,
		})
	end
	DataService.Save(player)
	local fee = Auction.fee(cost, listing.feePct)
	if part then
		-- P5: the seller gets this part's price less the fee; the deposit waits for the last piece
		MailService.Send(listing.sellerUserId, {
			from = "auction",
			subjectKey = "mail.subject.soldPart",
			args = { item = itemArg(item), n = qty, price = cost, fee = fee, buyer = char.name },
			gold = cost - fee,
			charId = listing.sellerCharId,
		})
		Notify.send(
			listing.sellerUserId,
			"sold",
			{ id = listing.id, item = itemArg(item), price = cost, n = qty, part = true }
		)
		-- the rest of the stack: a new search entry at the rest of the price
		dropSearchEntry(listing, expectedPrice)
		local def = Items.get(listing.item.id)
		local shard = shardsOf(listing)[#shardsOf(listing)]
		local summary = Auction.summary(listing, def :: any, ItemName.searchText(listing.item.id))
		Index.set(shard, Auction.indexKey(listing.price, listing.id), summary, listing.expiresAt - os.time() + 3600)
		forgetSearch(shard)
	else
		-- Payment to the seller.
		MailService.Send(listing.sellerUserId, {
			from = "auction",
			subjectKey = "mail.subject.sold",
			args = {
				item = itemArg(item),
				price = listing.price,
				fee = fee,
				buyer = char.name,
			},
			gold = Auction.payout(listing.price, listing.deposit, listing.feePct),
			charId = listing.sellerCharId,
		})
		Notify.send(listing.sellerUserId, "sold", { id = listing.id, item = itemArg(item), price = listing.price })
		dropFromIndex(listing)
	end
	local n = math.max(1, item.n or 1)
	task.spawn(Index.pushHistory, Auction.historyKey(item.id, item.rarity), math.floor(cost / n))
	detailCache[id] = nil
	log:info("%s bought %s x%d for %d from %s", player.Name, listing.id, n, cost, listing.sellerName)
	return true, if fits then nil else "auction.boughtToMail"
end

-- Cancel / expire ----------------------------------------------------------------------------------

local function cancel(player: Player, id: string): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if not char.auctions[id] then
		return false, "auction.error.notYours"
	end
	local ok, written, err = store:update(key(id), function(current: any?)
		local cancelled, reason = Auction.cancel(current, player.UserId, char.id, os.time())
		if not cancelled then
			return nil, reason
		end
		return current, nil
	end)
	if not ok or not written then
		if err == "auction.error.sold" or err == "auction.error.gone" then
			setOwnListing(player, id, false)
		end
		return false, err
	end
	local listing = upgraded(written) :: Listing
	setOwnListing(player, id, false)
	dropFromIndex(listing)
	MailService.Send(player.UserId, {
		from = "auction",
		subjectKey = "mail.subject.cancelled",
		args = { item = itemArg(listing.item) },
		items = { listing.item },
		charId = listing.sellerCharId,
	})
	return true, nil
end

-- Expires one listing if due. Only the server whose UpdateAsync made the transition mails the item.
local function expireListing(id: string): boolean
	local ok, written = store:update(key(id), function(current: any?)
		local expired, reason = Auction.expire(current, os.time())
		if not expired then
			return nil, reason
		end
		return current, nil
	end)
	if not ok or not written then
		return false
	end
	local listing = upgraded(written) :: Listing
	dropFromIndex(listing)
	MailService.Send(listing.sellerUserId, {
		from = "auction",
		subjectKey = "mail.subject.expired",
		args = { item = itemArg(listing.item) },
		items = { listing.item },
		charId = listing.sellerCharId,
	})
	Notify.send(listing.sellerUserId, "expired", { id = listing.id })
	return true
end

local function sweep(): number
	local now = os.time()
	local expired = 0
	local ok, range = Index.range(EXPIRY, false, Rules.scanLimit)
	if not ok then
		return 0
	end
	for _, entry in range do
		local value = entry.value
		local valid = type(value) == "table" and type(value.e) == "number"
		if valid and value.e > now then
			break -- sorted by time: everything after this is still running
		end
		if valid and expireListing(value.id) then
			expired += 1
		else
			-- Malformed, or already sold / cancelled / expired elsewhere: drop the stale entry.
			Index.remove(EXPIRY, entry.key)
		end
	end
	return expired
end

-- My listings ------------------------------------------------------------------------------------------

local function mine(player: Player): (boolean, any)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local result = {}
	for id in table.clone(char.auctions) do
		local ok, listing = store:get(key(id))
		if ok and listing then
			upgraded(listing)
			if listing.status == "active" and listing.expiresAt <= os.time() then
				expireListing(id)
				listing.status = "expired"
			end
			table.insert(result, {
				id = id,
				item = listing.item,
				price = listing.price,
				expiresAt = listing.expiresAt,
				status = listing.status,
				buyer = listing.buyerName,
			})
			if listing.status ~= "active" then
				setOwnListing(player, id, false) -- closed listings are settled by mail
			end
		elseif ok then
			setOwnListing(player, id, false)
		end
	end
	table.sort(result, function(a, b)
		return a.expiresAt > b.expiresAt
	end)
	return true, result
end

-- P3: the price hint of the "Sell" tab for an item id at a rarity: the average unit price of its last sales at that
-- rarity and the cheapest unit price listed now by someone else (from the search cache of its index map).
local function priceInfo(player: Player, itemId: string, rarity: number?): (boolean, any)
	local def = Items.get(itemId)
	if not def then
		return false, "error.badRequest"
	end
	local r = rarity or 1
	local lowest: number? = nil
	local now = os.time()
	local category = Auction.categoryOf(def :: any)
	for _, summary in (entriesFor(Auction.shardOf(category, def.level), false)) do
		if summary.i == itemId and summary.r == r and summary.e > now and summary.su ~= player.UserId then
			local unit = Auction.unitPrice(summary.p, summary.n)
			if not lowest or unit < lowest then
				lowest = unit
			end
		end
	end
	return true, { average = Auction.average(Index.history(Auction.historyKey(itemId, r))), lowest = lowest }
end

-- Admin --------------------------------------------------------------------------------------------

function AuctionService.AdminStats(): { [string]: number }
	local stats = {}
	for _, category in Market.categories do
		local count = 0
		for _, shard in Auction.allShards(category.id) do
			local ok, range = Index.range(shard, false, Rules.scanLimit)
			count = if ok and count >= 0 then count + #range else -1
		end
		stats[category.id] = count
	end
	return stats
end

-- Studio: makes every indexed listing expire now, then sweeps. Returns the number expired.
function AuctionService.AdminExpireAll(): number
	for _, category in Market.categories do
		for _, shard in Auction.allShards(category.id) do
			local ok, range = Index.range(shard, false, Rules.scanLimit)
			if ok then
				for _, entry in range do
					local summary = entry.value
					if type(summary) == "table" then
						store:update(key(summary.id), function(current: any?)
							if not current or current.status ~= "active" then
								return nil, "auction.error.gone"
							end
							current.expiresAt = os.time() - 1
							return current, nil
						end)
						summary.e = os.time() - 1
						Index.set(shard, entry.key, summary, 600)
						Index.set(EXPIRY, Auction.indexKey(0, summary.id), { id = summary.id, e = 0 }, 600)
					end
				end
			end
		end
	end
	return sweep()
end

-- Auction v2 (P2): entries of the banded categories written before the level bands move from the category's map to
-- their band's map (every server once at start; idempotent: the same key and value, then the old one goes).
local MIGRATE_LIMIT = 5000

local function migrateLegacy(): number
	local moved = 0
	local now = os.time()
	for _, category in Market.categories do
		if category.banded then
			local ok, range = Index.range(category.id, false, MIGRATE_LIMIT)
			if ok then
				for _, entry in range do
					local summary = entry.value
					if type(summary) == "table" and type(summary.e) == "number" and type(summary.l) == "number" then
						if summary.e > now then
							local shard = Auction.shardOf(category.id, summary.l)
							Index.set(shard, entry.key, summary, summary.e - now + 3600)
							forgetSearch(shard)
						end
						moved += 1
					end
					Index.remove(category.id, entry.key)
				end
			end
		end
	end
	return moved
end

function AuctionService.IndexIsLocal(): boolean
	return Index.isMock() or store:isMock()
end

function AuctionService.Init(registry)
	DataService = registry.Get("DataService")
	PlayerStateService = registry.Get("PlayerStateService")
	InventoryService = registry.Get("InventoryService")
	NpcService = registry.Get("NpcService")
	MailService = registry.Get("MailService")
	MonetizationService = registry.Get("MonetizationService")
	PlayerPolicyService = registry.Get("PlayerPolicyService")
	store = KeyStore.new(Config.AuctionStoreName, DataService.HasDataStoreAccess)
end

function AuctionService.Start()
	Net.Handle("AuctionList", function(player: Player, index: number, price: number, hours: number)
		return withLock(player, function()
			return list(player, index, price, hours)
		end)
	end)
	Net.Handle("AuctionSearch", function(player: Player, filter: { [any]: any }, page: number, descending: boolean)
		return search(player, filter, page, descending)
	end)
	Net.Handle("AuctionDetails", details)
	Net.Handle("AuctionBuy", function(player: Player, id: string, price: number, qty: number?, stackN: number?)
		return withLock(player, function()
			return buy(player, id, price, qty, stackN)
		end)
	end)
	Net.Handle("AuctionCancel", function(player: Player, id: string)
		return withLock(player, function()
			return cancel(player, id)
		end)
	end)
	Net.Handle("AuctionMine", function(player: Player)
		if busy[player] then
			return false, "error.busy"
		end
		busy[player] = true
		local ok, result, data = pcall(mine, player)
		busy[player] = nil
		if not ok then
			log:error("my listings failed for %s: %s", player.Name, tostring(result))
			return false, "error.internal"
		end
		return result, data
	end)
	Net.Handle("AuctionPrice", priceInfo)

	Notify.on("sold", function(player: Player, args: { [string]: any })
		local id = args.id
		local char = character(player)
		-- P5: after a part the rest of the stack stays listed
		if type(id) == "string" and char and char.auctions[id] and args.part ~= true then
			setOwnListing(player, id, false)
		end
		if args.part == true then
			Net.Fire(
				player,
				"Toast",
				"auction.soldPartToast",
				{ item = args.item, n = args.n, price = args.price },
				"success"
			)
		else
			Net.Fire(player, "Toast", "auction.soldToast", { item = args.item, price = args.price }, "success")
		end
	end)
	Notify.on("expired", function(player: Player, args: { [string]: any })
		local id = args.id
		local char = character(player)
		if type(id) == "string" and char and char.auctions[id] then
			setOwnListing(player, id, false)
		end
	end)

	Players.PlayerRemoving:Connect(function(player)
		busy[player] = nil
	end)

	-- P2: the pre-band entries move to their bands soon after start (they are not searched where they are)
	task.spawn(function()
		task.wait(math.random(5, 30))
		local ok, result = pcall(migrateLegacy)
		if not ok then
			log:warn("index migration failed: %s", tostring(result))
		elseif result > 0 then
			log:info("moved %d auction entries to level bands", result)
		end
	end)

	-- Expiry sweep with a random offset so servers do not all sweep at once.
	task.spawn(function()
		task.wait(math.random(30, Rules.expireSweepSeconds))
		while true do
			local ok, result = pcall(sweep)
			if not ok then
				log:warn("sweep failed: %s", tostring(result))
			elseif result > 0 then
				log:info("expired %d listings", result)
			end
			task.wait(Rules.expireSweepSeconds)
		end
	end)
end

return AuctionService

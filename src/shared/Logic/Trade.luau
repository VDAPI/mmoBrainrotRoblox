--!strict
-- 1-on-1 trade exchange (DESIGN §18). Pure functions (Lune tests): the server calls `exchange` with both
-- backpacks and offers; nothing is changed unless every check passes, so an item can never be duplicated
-- or lost:
--   * every offered uid must still be in its owner's backpack, unbound, offered only once,
--   * both players must still have the offered gold,
--   * after removing what they give, each backpack must fit what they receive.
-- On success the new backpacks are returned (the caller swaps them in without yielding).
-- Audit 2026-12-15 (audyt-spolecznosc, handel): part of a stack may go on the table (`offerCounts`), an item padlocked
-- after it was put on the table is refused at the exchange too, `diff` tells what the partner changed since the
-- viewer last accepted, `record` / `pushHistory` keep the last trades of a character (with the uids that moved, so a
-- duplicate after a crash between the two saves can be found), `allowed` is the "Trade from" setting.

local Binding = require("./Binding")
local Inventory = require("./Inventory")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance
type Inventory = { [string]: ItemInstance }

local Trade = {}

export type Side = {
	inventory: Inventory,
	capacity: number,
	gold: number, -- gold the player owns
	offerUids: { string },
	offerGold: number,
	-- uid -> how many of that stack go (nil or >= the stack: all of it)
	offerCounts: { [string]: number }?,
}

export type Result = {
	inventoryA: Inventory,
	inventoryB: Inventory,
	goldA: number,
	goldB: number,
	movedA: { ItemInstance }, -- items A gave
	movedB: { ItemInstance }, -- items B gave
}

local MAX_ITEMS = 12

local function clone(inv: Inventory): Inventory
	local copy: Inventory = {}
	for key, item in inv do
		copy[key] = table.clone(item)
	end
	return copy
end

-- How many of `item` go when `want` are offered (nil = the whole stack): 1..item.n.
function Trade.countOf(item: ItemInstance, want: number?): number
	local n = math.max(1, item.n)
	if want == nil or want ~= want then
		return n
	end
	return math.clamp(math.floor(want), 1, n)
end

-- Takes the offered items out of `inv` (a clone). Returns the items or (nil, error). A part of a stack leaves the
-- rest in the backpack and goes under a new uid.
local function take(
	inv: Inventory,
	uids: { string },
	counts: { [string]: number }?,
	newUid: () -> string
): ({ ItemInstance }?, string?)
	if #uids > MAX_ITEMS then
		return nil, "trade.error.tooMany"
	end
	local seen: { [string]: boolean } = {}
	local taken = {}
	for _, uid in uids do
		if seen[uid] then
			return nil, "trade.error.changed"
		end
		seen[uid] = true
		local foundKey: string? = nil
		for key, item in inv do
			if item.uid == uid then
				foundKey = key
				break
			end
		end
		if not foundKey then
			return nil, "trade.error.changed"
		end
		local item = inv[foundKey]
		if (item :: any).locked then
			return nil, "item.error.locked"
		end
		local free, why = Binding.canTransfer(item, "trade.error.bound")
		if not free then
			return nil, why
		end
		local want = if counts then counts[uid] else nil
		if want ~= nil and want > item.n then
			return nil, "trade.error.changed" -- the stack shrank under the offer
		end
		local n = Trade.countOf(item, want)
		if n < item.n then
			item.n -= n
			local part = table.clone(item)
			part.n = n
			part.uid = newUid()
			table.insert(taken, part)
		else
			inv[foundKey] = nil
			table.insert(taken, item)
		end
	end
	return taken, nil
end

-- Whether an item may be put on the table.
function Trade.canOffer(item: ItemInstance?): (boolean, string?)
	if item and (item :: any).locked then
		return false, "item.error.locked"
	end
	if not item then
		return false, "error.badRequest"
	end
	return Binding.canTransfer(item, "trade.error.bound")
end

function Trade.exchange(a: Side, b: Side, newUid: () -> string): (Result?, string?)
	if
		a.offerGold < 0
		or b.offerGold < 0
		or a.offerGold ~= math.floor(a.offerGold)
		or b.offerGold ~= math.floor(b.offerGold)
	then
		return nil, "error.badRequest"
	end
	if a.gold < a.offerGold or b.gold < b.offerGold then
		return nil, "trade.error.gold"
	end
	local invA, invB = clone(a.inventory), clone(b.inventory)
	local fromA, errA = take(invA, a.offerUids, a.offerCounts, newUid)
	if not fromA then
		return nil, errA
	end
	local fromB, errB = take(invB, b.offerUids, b.offerCounts, newUid)
	if not fromB then
		return nil, errB
	end
	if not Inventory.canFit(invA, a.capacity, fromB) or not Inventory.canFit(invB, b.capacity, fromA) then
		return nil, "trade.error.space"
	end
	for _, item in fromB do
		local _, leftover = Inventory.add(invA, a.capacity, table.clone(item), newUid)
		if leftover > 0 then
			return nil, "trade.error.space"
		end
	end
	for _, item in fromA do
		local _, leftover = Inventory.add(invB, b.capacity, table.clone(item), newUid)
		if leftover > 0 then
			return nil, "trade.error.space"
		end
	end
	return {
		inventoryA = invA,
		inventoryB = invB,
		goldA = a.gold - a.offerGold + b.offerGold,
		goldB = b.gold - b.offerGold + a.offerGold,
		movedA = fromA,
		movedB = fromB,
	},
		nil
end

-- What the partner changed since the viewer last accepted (`seen` = the partner's offer then; nil = never accepted,
-- nothing is marked): uids of items that are new or whose count changed, the items taken off (ghosts), the gold of
-- then when it changed, and whether anything changed at all.
export type Snapshot = { items: { ItemInstance }, gold: number }
export type Diff = { fresh: { [string]: boolean }, gone: { ItemInstance }, goldWas: number?, changed: boolean }

function Trade.diff(seen: Snapshot?, items: { ItemInstance }, gold: number): Diff
	local out: Diff = { fresh = {}, gone = {}, goldWas = nil, changed = false }
	if not seen then
		return out
	end
	local before: { [string]: number } = {}
	for _, item in seen.items do
		before[item.uid] = item.n
	end
	local now: { [string]: boolean } = {}
	for _, item in items do
		now[item.uid] = true
		if before[item.uid] ~= item.n then
			out.fresh[item.uid] = true
			out.changed = true
		end
	end
	for _, item in seen.items do
		if not now[item.uid] then
			table.insert(out.gone, item)
			out.changed = true
		end
	end
	if seen.gold ~= gold then
		out.goldWas = seen.gold
		out.changed = true
	end
	return out
end

-- One item of a trade record: id, count, upgrade, rarity and the uid it had in the giver's backpack.
local function line(item: ItemInstance): Types.TradeLine
	return { id = item.id, n = item.n, up = item.up, r = item.rarity, uid = item.uid }
end

-- The record of a finished trade as one side sees it (the same `id` is written into both profiles).
function Trade.record(
	id: string,
	at: number,
	partnerName: string,
	partnerUserId: number,
	gave: { ItemInstance },
	got: { ItemInstance },
	goldGave: number,
	goldGot: number
): Types.TradeRecord
	local g, r = {}, {}
	for _, item in gave do
		table.insert(g, line(item))
	end
	for _, item in got do
		table.insert(r, line(item))
	end
	return { id = id, at = at, with = partnerName, wid = partnerUserId, gave = g, got = r, gg = goldGave, gr = goldGot }
end

-- `list` with `entry` first, at most `max` records (newest first). Returns a new list.
function Trade.pushHistory(list: { Types.TradeRecord }?, entry: Types.TradeRecord, max: number): { Types.TradeRecord }
	local out = { entry }
	local previous: { Types.TradeRecord } = list or {}
	for _, old in previous do
		if #out >= max then
			break
		end
		table.insert(out, old)
	end
	return out
end

-- The "Trade from" setting (account.settings.tradeFrom): "all", "friends" (friends and guild mates, as whispers) or
-- "none". Unknown values read as "all".
function Trade.allowed(setting: string?, isFriend: boolean, sameGuild: boolean): boolean
	if setting == "none" then
		return false
	elseif setting == "friends" then
		return isFriend or sameGuild
	end
	return true
end

Trade.MAX_ITEMS = MAX_ITEMS

return Trade

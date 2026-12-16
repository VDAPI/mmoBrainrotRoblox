--!strict
-- The wandering merchant (owner 2026-10-20, docs/DESIGN.md §8b, Data/WanderingMerchant). Pure (Lune): every server and
-- every client computes the same visits from the clock (Util/Clock.now) and the same stock from the visit number,
-- seeded through Logic/Rng, so nothing travels between servers and the window and the map need no remote to know where
-- he is and what he sells. The purchase rules (WanderingMerchantService and the window) are here too.
-- Shops audit 2026-12-15: one rarity a stop (P2), the goods follow the buyer's level and the place adds only its local
-- materials (P3), Heroic / Legendary gear with its base fixed for the visit and the class, shown before buying (P4).

local Data = require("../Data/WanderingMerchant")
local Items = require("../Data/Items")
local LoginReward = require("./LoginReward")
local Loot = require("./Loot")
local LootRules = require("../Data/LootRules")
local LootTables = require("../Data/LootTables")
local Rarities = require("../Data/Rarities")
local Rng = require("./Rng")
local Classes = require("../Data/Classes")
local Types = require("../Types")

export type Spot = Data.Spot
export type Offer = Data.Offer
export type Visit = {
	index: number, -- the visit number since the epoch (Logic.indexAt)
	id: string, -- tostring(index)
	startsAt: number,
	endsAt: number,
	spot: Spot,
}
-- character.wanderer: the purchases of one visit (a counter of another visit starts over)
export type Bought = { visit: number, counts: { [string]: number } }
export type Crossing = { kind: "warn" | "arrive" | "leaving" | "left", visit: Visit, before: number? }
export type Grant = { id: string, n: number }
-- What canBuy reads of the buyer.
export type Buyer = {
	level: number,
	gold: number,
	marks: number,
	bought: Bought?,
	owned: { [string]: boolean }?, -- account.cosmetics.owned
}

local S = Data.schedule

local WanderingMerchant = {}
WanderingMerchant.Data = Data

-- The number of the visit whose start is at or before `t` (it may already be over).
function WanderingMerchant.indexAt(t: number): number
	return math.floor((t - S.offset) / S.interval)
end

function WanderingMerchant.startOf(index: number): number
	return S.offset + index * S.interval
end

local spotsByMap: { [string]: { Spot } } = {}
for _, spot in Data.spots do
	local list = spotsByMap[spot.map] or {}
	table.insert(list, spot)
	spotsByMap[spot.map] = list
end

-- The spots of `map` in data order (empty for a map without any).
function WanderingMerchant.spotsOf(map: string): { Spot }
	return spotsByMap[map] or {}
end

local function rawSpot(index: number): Spot
	local rng = Rng.new(Rng.seedOf(`wanderer:{index}:{S.salt}`))
	local map = rng:weighted(Data.mapWeights)
	return rng:pick(spotsByMap[map])
end

-- The spot of visit `index`: a weighted map, a spot of it; the next spot of the same map when that is where he stood
-- on the visit before (a short chain of such fixes is followed at most `depth` visits back).
local cache: { [number]: Spot } = {}
local function spotAt(index: number, depth: number): Spot
	local hit = cache[index]
	if hit then
		return hit
	end
	local spot = rawSpot(index)
	if depth < 8 then
		local prev = spotAt(index - 1, depth + 1)
		if prev.id == spot.id then
			local list = spotsByMap[spot.map]
			spot = list[(table.find(list, spot) :: number) % #list + 1]
		end
		if depth == 0 then
			cache[index] = spot
		end
	end
	return spot
end

function WanderingMerchant.spotOf(index: number): Spot
	return spotAt(index, 0)
end

function WanderingMerchant.visit(index: number): Visit
	local startsAt = WanderingMerchant.startOf(index)
	local spot = WanderingMerchant.spotOf(index)
	return {
		index = index,
		id = tostring(index),
		startsAt = startsAt,
		endsAt = startsAt + S.duration,
		spot = spot,
	}
end

-- The visit running at `now` (startsAt <= now < endsAt), nil between visits.
function WanderingMerchant.current(now: number): Visit?
	local index = WanderingMerchant.indexAt(now)
	if now < WanderingMerchant.startOf(index) + S.duration then
		return WanderingMerchant.visit(index)
	end
	return nil
end

-- The next visit starting after `now`.
function WanderingMerchant.nextVisit(now: number): Visit
	return WanderingMerchant.visit(WanderingMerchant.indexAt(now) + 1)
end

-- The visit running now, else the next one (the map's caption, the window's footer).
function WanderingMerchant.shown(now: number): Visit
	return WanderingMerchant.current(now) or WanderingMerchant.nextVisit(now)
end

-- The announcements due in (from, to], in time order: the warnings before the arrival (`before` = seconds), the
-- arrival, "he packs up" and the departure, each only when `schedule.banners` shows it (audit R01 P4: the warning
-- and the arrival). A server loop calls it with the previous and the current time, so every
-- announcement falls once (also after a frozen server or /time), and a server starting at `now` (from = now) never
-- repeats missed ones.
function WanderingMerchant.crossed(from: number, to: number): { Crossing }
	local out: { Crossing } = {}
	if to <= from then
		return out
	end
	local first = WanderingMerchant.indexAt(from) - 1
	local last = WanderingMerchant.indexAt(to) + 1
	for index = first, last do
		local startsAt = WanderingMerchant.startOf(index)
		local endsAt = startsAt + S.duration
		local function due(at: number): boolean
			return from < at and at <= to
		end
		local marks: { { at: number, kind: string, before: number? } } = {}
		for _, before in S.warn do
			table.insert(marks, { at = startsAt - before, kind = "warn", before = before })
		end
		table.insert(marks, { at = startsAt, kind = "arrive" })
		table.insert(marks, { at = endsAt - S.leaving, kind = "leaving" })
		table.insert(marks, { at = endsAt, kind = "left" })
		for _, m in marks do
			if due(m.at) and (S.banners :: any)[m.kind] == true then
				table.insert(out, { kind = m.kind :: any, visit = WanderingMerchant.visit(index), before = m.before })
			end
		end
	end
	return out
end

-- Draws `count` different pool entries a character of `level` may buy (weighted, without repeats).
local function draw(pool: { Data.PoolEntry }, count: number, level: number, rng: Rng.Rng): { Data.PoolEntry }
	local weights: { [string]: number } = {}
	local byKey: { [string]: Data.PoolEntry } = {}
	for i, entry in pool do
		if entry.minLevel <= level then
			weights[tostring(i)] = entry.weight
			byKey[tostring(i)] = entry
		end
	end
	local out: { Data.PoolEntry } = {}
	for _ = 1, count do
		if next(weights) == nil then
			break
		end
		local key = rng:weighted(weights)
		weights[key] = nil
		table.insert(out, byKey[key])
	end
	return out
end

local function fromPool(entry: Data.PoolEntry, group: Data.Group, id: string?): Offer
	return {
		key = entry.key,
		kind = entry.kind,
		group = group,
		id = id or entry.id,
		rarity = entry.rarity,
		n = entry.n,
		currency = entry.currency,
		price = entry.price,
		perLevel = entry.perLevel,
		minLevel = entry.minLevel,
		limit = entry.limit,
	}
end

local function gearOffer(key: string, slot: string, rarity: number): Offer
	-- owner 2026-12-11: Legendary chest armour is crafted only (Data/LootRules.craftOnly): a Heroic one instead
	if LootRules.craftOnly.slots[slot] and rarity >= LootRules.craftOnly.from then
		rarity = LootRules.craftOnly.from - 1
	end
	local price = Data.gear.price[rarity]
	return {
		key = key,
		kind = "gear",
		group = "gear",
		slot = slot,
		rarity = rarity,
		n = 1,
		currency = price.currency,
		price = price.price,
		perLevel = price.perLevel,
		minLevel = 1,
		limit = Data.gear.limit,
	}
end

-- The stock of visit `index` for a character of `level`, in window order: the rarity, the gear, the materials (the
-- local one first), the consumables. The rarity and the gear are the same for every level (and on every server); the
-- materials and the consumables are drawn among what `level` may buy (audit P3).
local stockCache: { [string]: { Offer } } = {}
function WanderingMerchant.stock(index: number, level: number): { Offer }
	local lvl = math.max(1, math.floor(level))
	local cacheKey = `{index}:{lvl}`
	local hit = stockCache[cacheKey]
	if hit then
		return hit
	end
	local rng = Rng.new(Rng.seedOf(`wanderer-stock:{index}:{S.salt}`))
	local out: { Offer } = {}
	local slots: { [string]: number } = table.clone(LootTables.bossSlots)
	-- the rarity of the stop (audit P2)
	local rareWeights: { [string]: number } = {}
	for i, entry in Data.rare do
		rareWeights[tostring(i)] = entry.weight
	end
	local rareEntry = Data.rare[tonumber(rng:weighted(rareWeights)) :: number]
	local rare: Offer
	if rareEntry.kind == "gear" then
		local slot = rng:weighted(slots)
		slots[slot] = nil
		rare = gearOffer(rareEntry.key, slot, rng:weighted(Data.gear.rareRarity))
	else
		local id = if rareEntry.kind == "dye" then rng:pick(Data.dyes) else nil
		rare = fromPool(rareEntry, "gear", id)
	end
	rare.rare = true
	table.insert(out, rare)
	for i = 1, Data.gear.count do
		local slot = rng:weighted(slots)
		slots[slot] = nil
		table.insert(out, gearOffer(`gear{i}`, slot, rng:weighted(Data.gear.rarity)))
	end
	-- the goods: the place's local material, then the level's materials and consumables
	local goods = Rng.new(Rng.seedOf(`wanderer-goods:{index}:{S.salt}`))
	local localPool = Data.localMaterials[WanderingMerchant.spotOf(index).map]
	if localPool then
		table.insert(out, fromPool(goods:pick(localPool), "goods"))
	end
	for _, entry in draw(Data.materials, Data.materialCount, lvl, goods) do
		table.insert(out, fromPool(entry, "goods"))
	end
	for _, entry in draw(Data.consumables, Data.consumableCount, lvl, goods) do
		local id = if entry.kind == "blessing" then goods:pick(Data.blessingLines) else nil
		table.insert(out, fromPool(entry, "goods", id))
	end
	-- keep the cache small: only visits near each other (and a few levels) are asked for
	local cached = 0
	for _ in stockCache do
		cached += 1
	end
	if cached > 32 then
		table.clear(stockCache)
	end
	stockCache[cacheKey] = out
	return out
end

-- The rarity of visit `index` (the arrival's announcement).
function WanderingMerchant.rareOf(index: number): Offer
	return WanderingMerchant.stock(index, 1)[1]
end

function WanderingMerchant.offerOf(index: number, key: string, level: number): Offer?
	for _, offer in WanderingMerchant.stock(index, level) do
		if offer.key == key then
			return offer
		end
	end
	return nil
end

-- The item level of gear bought by a character of `level` (audit P3: the buyer's own, never the map's).
function WanderingMerchant.ilvlOf(level: number): number
	return math.clamp(math.floor(level), 1, 100)
end

-- What an item / potion / blessing offer gives per purchase at `level` (nil for gear and the dye).
function WanderingMerchant.grant(offer: Offer, level: number, classId: string): Grant?
	if offer.kind == "item" and offer.id then
		return { id = offer.id, n = offer.n }
	elseif offer.kind == "potion" then
		local quality = LoginReward.potionQuality(level)
		if offer.id == "hp" then
			return { id = `potion_hp_{quality}`, n = offer.n }
		end
		local class = Classes.get(classId)
		local resource = if class then class.resource else "mana"
		return { id = `potion_{resource}_{quality}`, n = offer.n }
	elseif offer.kind == "blessing" then
		return { id = `blessing_{offer.id}_{offer.rarity or 3}`, n = offer.n }
	end
	return nil
end

-- The price of one purchase of `offer` for a character of `level` and `classId` (in the offer's currency, whole and
-- at least 1).
function WanderingMerchant.priceOf(offer: Offer, level: number, classId: string?): number
	local price: number
	if offer.kind == "potion" then
		local grant = WanderingMerchant.grant(offer, level, classId or "Warrior") :: Grant
		local def = Items.get(grant.id)
		local unit = if def then def.buyPrice or def.price else 1
		price = unit * grant.n * (offer.price or 1)
	elseif offer.perLevel then
		price = offer.perLevel * WanderingMerchant.ilvlOf(level)
	else
		price = offer.price or 1
	end
	return math.max(1, math.floor(price + 0.5))
end

-- Purchases of `key` at visit `index` (0 when the counter is of another visit).
function WanderingMerchant.boughtAt(bought: Bought?, index: number, key: string): number
	if not bought or bought.visit ~= index then
		return 0
	end
	return bought.counts[key] or 0
end

-- The counter after buying `amount` of `key` at visit `index` (a new table).
function WanderingMerchant.counted(bought: Bought?, index: number, key: string, amount: number): Bought
	local counts: { [string]: number } = if bought and bought.visit == index then table.clone(bought.counts) else {}
	counts[key] = (counts[key] or 0) + amount
	return { visit = index, counts = counts }
end

-- Whether `buyer` may buy `amount` (default 1) of `offer` at visit `index`; the reason otherwise:
-- "error.badRequest" | "wanderer.error.level" | "wanderer.error.owned" | "wanderer.error.limit" |
-- "wanderer.error.gold" | "wanderer.error.marks".
function WanderingMerchant.canBuy(
	offer: Offer?,
	index: number,
	buyer: Buyer,
	classId: string?,
	amount: number?
): (boolean, string?)
	if offer == nil then
		return false, "error.badRequest"
	end
	local o = offer :: Offer
	local count = amount or 1
	local stackable = o.kind == "item" or o.kind == "potion" or o.kind == "blessing"
	if count ~= math.floor(count) or count < 1 or (not stackable and count > 1) then
		return false, "error.badRequest"
	end
	if buyer.level < o.minLevel then
		return false, "wanderer.error.level"
	end
	if o.kind == "dye" and o.id and buyer.owned and buyer.owned[o.id] == true then
		return false, "wanderer.error.owned"
	end
	if WanderingMerchant.boughtAt(buyer.bought, index, o.key) + count > o.limit then
		return false, "wanderer.error.limit"
	end
	local total = WanderingMerchant.priceOf(o, buyer.level, classId) * count
	if o.currency == "marks" then
		if buyer.marks < total then
			return false, "wanderer.error.marks"
		end
	elseif buyer.gold < total then
		return false, "wanderer.error.gold"
	end
	return true, nil
end

-- The equipment base of gear offer `offer` of visit `index` for `classId` at `level` (audit P4: the same for the whole
-- visit, so the window shows it before the purchase): an item of the offer's slot the class can use, else of any boss
-- slot the class can use (the window names the real item).
function WanderingMerchant.baseOf(index: number, offer: Offer, level: number, classId: string): string?
	if offer.kind ~= "gear" or not offer.slot then
		return nil
	end
	local ilvl = WanderingMerchant.ilvlOf(level)
	local rng = Rng.new(Rng.seedOf(`wanderer-base:{index}:{offer.key}:{classId}:{ilvl}:{S.salt}`))
	local defId = Loot.pickUsable({ [offer.slot] = 1 }, ilvl, classId, rng)
	local def = if defId then Items.get(defId) else nil
	if def and (def.classes == nil or table.find(def.classes, classId) ~= nil) then
		return defId
	end
	return Loot.pickUsable(LootTables.bossSlots, ilvl, classId, rng)
end

-- The gear offer's item as the window shows it before the purchase: the visit's base at the buyer's level, its
-- rarity, no bonus lines (those are rolled on the purchase); nil when there is no base.
function WanderingMerchant.preview(index: number, offer: Offer, level: number, classId: string): Types.ItemInstance?
	local defId = WanderingMerchant.baseOf(index, offer, level, classId)
	if not defId then
		return nil
	end
	return {
		uid = `preview:wanderer:{offer.key}`,
		id = defId,
		rarity = offer.rarity or Rarities.HEROIC,
		ilvl = WanderingMerchant.ilvlOf(level),
		bonuses = {},
		up = 0,
		bound = false,
		n = 1,
		rv = Rarities.RV,
	}
end

return WanderingMerchant

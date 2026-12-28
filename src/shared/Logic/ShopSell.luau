--!strict
-- Selling to NPC traders (shop audit 2026-12-15, P1 P2 P8). Pure; ShopService and the shop window share it.
--   valuable(item)           Heroic and better, or upgraded: asks before selling, pinned in the buyback list
--   pushSold(list, e, size)  the buyback list after a sale (newest first): junk never pushes out a valuable item
--   live(list, now, ttl)     entries younger than `ttl` seconds (the buyback lasts 24 h, a refund 5 min)
--   junk(inventory)          the "Sell junk" preview: Common / Unique gear and sell-only monster parts, with the
--                            ones ticked by default (not bound, not upgraded, not for a later level)
--   refundable(entry, inv)   whether a purchase can still be returned (the item unused, never worn)

local ItemRoll = require("./ItemRoll")
local Items = require("../Data/Items")
local Rarities = require("../Data/Rarities")
local TooltipModel = require("./TooltipModel")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance

local ShopSell = {}

export type Sold = Types.SoldEntry
export type Bought = Types.BoughtEntry
export type Junk = { key: string, item: ItemInstance, on: boolean }

function ShopSell.valuable(item: ItemInstance): boolean
	return Rarities.get(item.rarity).valuable or (item.up or 0) > 0
end

-- Entries of `list` with `at` within the last `ttl` seconds (order kept).
function ShopSell.live<T>(list: { T }, now: number, ttl: number): { T }
	local out = {}
	for _, entry in list do
		local at = (entry :: any).at
		if type(at) == "number" and now - at < ttl then
			table.insert(out, entry)
		end
	end
	return out
end

-- Puts `entry` first; over `size` the oldest ordinary entry goes, a valuable one or one of the latest quick-sale batch
-- only when nothing else is left.
function ShopSell.pushSold(list: { Sold }, entry: Sold, size: number): { Sold }
	local out = table.clone(list)
	table.insert(out, 1, entry)
	while #out > size do
		local drop = #out
		for i = #out, 1, -1 do
			if not ShopSell.valuable(out[i].item) and not out[i].batch then
				drop = i
				break
			end
		end
		table.remove(out, drop)
	end
	return out
end

-- The buyback list as the window shows it: valuable entries first (the pinned row), each part newest first.
function ShopSell.ordered(list: { Sold }): { Sold }
	local pinned, rest = {}, {}
	for _, entry in list do
		table.insert(if ShopSell.valuable(entry.item) then pinned else rest, entry)
	end
	table.move(rest, 1, #rest, #pinned + 1, pinned)
	return pinned
end

-- A material whose only use is selling (the tooltip's "• sell to traders": no upgrade, alchemy, crafting or quest).
function ShopSell.sellOnly(itemId: string): boolean
	local def = Items.get(itemId)
	if not def or def.category ~= "material" or def.noSell then
		return false
	end
	local usage = TooltipModel.usage(itemId)
	return usage == nil
		or (usage.upgrade == nil and #usage.alchemy == 0 and usage.crafting == nil and #usage.quests == 0)
end

-- The "Sell junk" preview, by slot: Common and Unique gear (the `quickSell` rarities; not locked or named) and
-- sell-only materials. Bound (once worn) and upgraded gear is listed unticked, and so is gear the character of `level`
-- cannot wear yet (2026-12-28: one click sold the ring for three levels later).
function ShopSell.junk(inventory: { [string]: ItemInstance }, level: number?): { Junk }
	local out: { Junk } = {}
	for key, item in inventory do
		local def = Items.get(item.id)
		if not def or item.locked or item.ns then
			continue
		end
		if
			def.category == "equipment"
			and Rarities.get(item.rarity).quickSell
			and def.fixedBonuses == nil
			and not def.noSell
		then
			local later = level ~= nil and ItemRoll.requiredLevel(item) > level
			table.insert(
				out,
				{ key = key, item = item, on = not item.bound and not later and not ShopSell.valuable(item) }
			)
		elseif ShopSell.sellOnly(item.id) then
			table.insert(out, { key = key, item = item, on = true })
		end
	end
	table.sort(out, function(a, b)
		return (tonumber(a.key) or 0) < (tonumber(b.key) or 0)
	end)
	return out
end

-- The inventory key a purchase is returned from, or nil: a single item still unworn, unupgraded and unlocked (by its
-- uid); a stack by its count (the bought amount still in the backpack: stacks merge, and one potion is any other).
function ShopSell.refundable(entry: Bought, inventory: { [string]: ItemInstance }): string?
	local def = Items.get(entry.id)
	if not def then
		return nil
	end
	if def.maxStack <= 1 then
		for key, item in inventory do
			if item.uid == entry.uid then
				return if not item.bound and (item.up or 0) == 0 and not item.locked then key else nil
			end
		end
		return nil
	end
	local count, first = 0, nil
	for key, item in inventory do
		if item.id == entry.id and not item.locked and not item.ns then
			count += item.n
			first = first or key
		end
	end
	return if count >= entry.n then first else nil
end

return ShopSell

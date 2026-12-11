--!strict
-- Groups of the shop's Buy view (FIX 2026-10-14, owner: icons in rows sorted by kind, the name and stats only in
-- the tooltip). Every entry falls into one kind (weapons, off-hand, each armour piece, jewellery, potions, other
-- consumables, scrolls, stones, materials, tools, backpacks); groups come in a fixed order and keep the shop's
-- entry order inside, sorted (stably) by the level the entry asks for, so a class vendor's tiers read 5 → 95. Pure.

local Items = require("../Data/Items")
local Shops = require("../Data/Shops")

local ShopGroups = {}

-- Group ids in display order; the Buy view's header is `shop.group.<id>` (PL and EN).
ShopGroups.ORDER = table.freeze({
	"weapon",
	"offhand",
	"helmet",
	"armor",
	"gloves",
	"boots",
	"jewelry",
	"potion",
	"consumable",
	"scroll",
	"stone",
	"material",
	"tool",
	"backpack",
	"other",
})

local JEWELRY: { [string]: boolean } = { necklace = true, ring = true, talisman = true }
local SLOT_GROUPS: { [string]: boolean } =
	{ weapon = true, offhand = true, helmet = true, armor = true, gloves = true, boots = true }

-- Group id of an item definition (nil definition: "other").
function ShopGroups.of(def: Items.ItemDef?): string
	if not def then
		return "other"
	end
	local slot = def.slot
	if slot and SLOT_GROUPS[slot] then
		return slot
	elseif slot and JEWELRY[slot] then
		return "jewelry"
	elseif def.category == "backpack" or slot == "backpack" then
		return "backpack"
	elseif def.category == "consumable" then
		local use = def.use
		return if use and use.kind == "potion" then "potion" else "consumable"
	elseif def.category == "scroll" or def.category == "stone" or def.category == "material" then
		return def.category
	elseif def.category == "tool" then
		return "tool"
	end
	return "other"
end

-- Level an entry asks for (the entry's own, else the item's).
local function levelOf(entry: Shops.Entry, def: Items.ItemDef?): number
	return entry.level or (if def then def.level else 0)
end

-- 2026-12-11 (owner: "weapons in class shops get mixed up"): the weapons are split into one bar per weapon type,
-- two-handed types first, then one-handed; `kind` is the ORDER id ("weapon" for every weapon bar), `id` is
-- "weapon_<type>" for a weapon bar, `weaponType` / `twoHanded` name its header.
export type Group = {
	id: string,
	kind: string,
	weaponType: string?,
	twoHanded: boolean?,
	entries: { Shops.Entry },
}

-- Weapon bar order: two-handed bars before one-handed, then the bar whose cheapest entry asks the lowest level,
-- then the type id (stable).
local function weaponBars(list: { { entry: Shops.Entry, index: number, level: number } }): { Group }
	local bars: { { group: Group, level: number } } = {}
	local barOf: { [string]: { group: Group, level: number } } = {}
	for _, row in list do
		local def = Items.get(row.entry.item)
		local weaponType = if def then def.type else "other"
		local bar = barOf[weaponType]
		if not bar then
			local twoHanded = def ~= nil and def.weapon ~= nil and def.weapon.twoHanded == true
			local fresh: { group: Group, level: number } = {
				group = {
					id = `weapon_{weaponType}`,
					kind = "weapon",
					weaponType = weaponType,
					twoHanded = twoHanded,
					entries = {},
				},
				level = row.level,
			}
			barOf[weaponType] = fresh
			table.insert(bars, fresh)
			bar = fresh
		end
		bar.level = math.min(bar.level, row.level)
		table.insert(bar.group.entries, row.entry)
	end
	table.sort(bars, function(a, b)
		local a2, b2 = a.group.twoHanded == true, b.group.twoHanded == true
		if a2 ~= b2 then
			return a2
		end
		if a.level ~= b.level then
			return a.level < b.level
		end
		return a.group.id < b.group.id
	end)
	local out: { Group } = {}
	for _, bar in bars do
		table.insert(out, bar.group)
	end
	return out
end

-- Header of a group: Locale key and its args (a weapon bar: "Two-handed: Battle Axe").
function ShopGroups.title(group: Group): (string, { [string]: any }?)
	if group.weaponType then
		local key = if group.twoHanded then "shop.group.weapon2h" else "shop.group.weapon1h"
		return key, { type = `itemBase.{group.weaponType}` }
	end
	return `shop.group.{group.id}`, nil
end

-- The entries in groups (only non-empty ones, in ORDER; weapons as one bar per type, see weaponBars).
function ShopGroups.group(entries: { Shops.Entry }): { Group }
	local byGroup: { [string]: { { entry: Shops.Entry, index: number, level: number } } } = {}
	for index, entry in entries do
		local def = Items.get(entry.item)
		local id = ShopGroups.of(def)
		local list = byGroup[id]
		if not list then
			list = {}
			byGroup[id] = list
		end
		table.insert(list, { entry = entry, index = index, level = levelOf(entry, def) })
	end
	local out: { Group } = {}
	for _, id in ShopGroups.ORDER do
		local list = byGroup[id]
		if not list then
			continue
		end
		table.sort(list, function(a, b)
			if a.level ~= b.level then
				return a.level < b.level
			end
			return a.index < b.index
		end)
		if id == "weapon" then
			for _, bar in weaponBars(list) do
				table.insert(out, bar)
			end
			continue
		end
		local group: Group = { id = id, kind = id, entries = {} }
		for _, row in list do
			table.insert(group.entries, row.entry)
		end
		table.insert(out, group)
	end
	return out
end

return ShopGroups

--!strict
-- Groups of the shop's Buy view (FIX 2026-10-14, owner: icons in rows sorted by kind, the name and stats only in
-- the tooltip). Every entry falls into one kind (weapons, off-hand, each armour piece, jewellery, potions, other
-- consumables, scrolls, stones, materials, tools, backpacks); groups come in a fixed order and keep the shop's
-- entry order inside, sorted (stably) by the level the entry asks for, so a class vendor's tiers read 5 → 95. Pure.
-- Shops 2026-12-15 (audit of the class vendors, owner accepted): `near` keeps the player's tier and the next one (the
-- default view), the armour slots split into one bar per weight where a shop sells two (the Cleric), the elemental
-- weapons into one bar per element (the Mage), and `upgrades` marks what beats the worn gear (▲ / =) and picks the set
-- "Buy upgrades" buys (the best upgrade per slot).

local Elements = require("../Data/Elements")
local ItemCompare = require("./ItemCompare")
local ItemRoll = require("./ItemRoll")
local ItemScore = require("./ItemScore")
local ItemValue = require("./ItemValue")
local ItemWeights = require("../Data/ItemWeights")
local Items = require("../Data/Items")
local Shops = require("../Data/Shops")
local Types = require("../Types")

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
-- The armour groups a weight bar takes in (in this order inside one tier).
local ARMOR_PIECES: { string } = { "helmet", "armor", "gloves", "boots" }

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
-- "weapon_<type>" for a weapon bar, `weaponType` / `twoHanded` name its header. 2026-12-15: an elemental weapon (the
-- Mage's) goes to the bar of its element ("weapon_<element>", `element`), every type of it inside; where a shop sells
-- two armour weights (the Cleric: heavy and light) the four armour pieces become one bar per weight ("armor_<weight>",
-- kind "armor", `weight`).
export type Group = {
	id: string,
	kind: string,
	weaponType: string?,
	twoHanded: boolean?,
	element: string?,
	weight: string?,
	entries: { Shops.Entry },
}

type Row = { entry: Shops.Entry, index: number, level: number }

local function isTwoHanded(def: Items.ItemDef?): boolean
	return def ~= nil and def.weapon ~= nil and def.weapon.twoHanded == true
end

-- The armour weight of a base ("helmet_heavy" -> "heavy").
local function weightOf(def: Items.ItemDef?): string
	return if def and def.type then string.match(def.type, "_(%a+)$") or "" else ""
end

-- Weapon bar order: two-handed bars before one-handed, then the bar whose cheapest entry asks the lowest level,
-- then the type id (stable).
local function weaponBars(list: { Row }): { Group }
	local bars: { { group: Group, level: number, rows: { Row } } } = {}
	local barOf: { [string]: { group: Group, level: number, rows: { Row } } } = {}
	for _, row in list do
		local def = Items.get(row.entry.item)
		local weaponType = if def then def.type else "other"
		local element = row.entry.el
		local barKey = if element then `el:{element}` else weaponType
		local bar = barOf[barKey]
		if not bar then
			local fresh: { group: Group, level: number, rows: { Row } } = {
				group = if element
					then { id = `weapon_{element}`, kind = "weapon", element = element, entries = {} }
					else {
						id = `weapon_{weaponType}`,
						kind = "weapon",
						weaponType = weaponType,
						twoHanded = isTwoHanded(def),
						entries = {},
					},
				level = row.level,
				rows = {},
			}
			barOf[barKey] = fresh
			table.insert(bars, fresh)
			bar = fresh
		end
		bar.level = math.min(bar.level, row.level)
		table.insert(bar.rows, row)
	end
	table.sort(bars, function(a, b)
		local a2, b2 = a.group.twoHanded == true, b.group.twoHanded == true
		if a2 ~= b2 then
			return a2
		end
		if a.level ~= b.level then
			return a.level < b.level
		end
		local ea, eb = a.group.element, b.group.element
		if ea and eb then
			return (table.find(Elements.WEAPON, ea) or 99) < (table.find(Elements.WEAPON, eb) or 99)
		end
		return a.group.id < b.group.id
	end)
	local out: { Group } = {}
	for _, bar in bars do
		if bar.group.element then
			-- an element's bar: each tier two-handed types first, then the shop's order
			table.sort(bar.rows, function(a, b)
				if a.level ~= b.level then
					return a.level < b.level
				end
				local a2, b2 = isTwoHanded(Items.get(a.entry.item)), isTwoHanded(Items.get(b.entry.item))
				if a2 ~= b2 then
					return a2
				end
				return a.index < b.index
			end)
		end
		for _, row in bar.rows do
			table.insert(bar.group.entries, row.entry)
		end
		table.insert(out, bar.group)
	end
	return out
end

-- The armour pieces as one bar per weight (the weights in the shop's order), each tier helmet → boots.
local function armorBars(byGroup: { [string]: { Row } }): { Group }
	local rows: { Row } = {}
	for _, piece in ARMOR_PIECES do
		local list: { Row } = byGroup[piece] or {}
		for _, row in list do
			table.insert(rows, row)
		end
	end
	table.sort(rows, function(a, b)
		if a.level ~= b.level then
			return a.level < b.level
		end
		return a.index < b.index
	end)
	local out: { Group } = {}
	local barOf: { [string]: Group } = {}
	local firstIndex: { [string]: number } = {}
	for _, row in rows do
		local weight = weightOf(Items.get(row.entry.item))
		if not barOf[weight] then
			local fresh: Group = { id = `armor_{weight}`, kind = "armor", weight = weight, entries = {} }
			barOf[weight] = fresh
			firstIndex[weight] = row.index
			table.insert(out, fresh)
		end
		table.insert(barOf[weight].entries, row.entry)
	end
	table.sort(out, function(a, b)
		return firstIndex[a.weight :: string] < firstIndex[b.weight :: string]
	end)
	return out
end

-- True when the armour pieces among `byGroup` come in more than one weight.
local function mixedWeights(byGroup: { [string]: { Row } }): boolean
	local seen: string? = nil
	for _, piece in ARMOR_PIECES do
		local list: { Row } = byGroup[piece] or {}
		for _, row in list do
			local weight = weightOf(Items.get(row.entry.item))
			if seen and weight ~= seen then
				return true
			end
			seen = weight
		end
	end
	return false
end

-- Header of a group: Locale key and its args (a weapon bar: "Two-handed: Battle Axe"; an element's: "Weapons: Fire";
-- a weight's: "Heavy armour"). Args ending in a Locale key: `type`, `element`.
function ShopGroups.title(group: Group): (string, { [string]: any }?)
	if group.element then
		return "shop.group.weaponEl", { element = `element.{group.element}` }
	elseif group.weight then
		return `shop.group.armor_{group.weight}`, nil
	end
	if group.weaponType then
		local key = if group.twoHanded then "shop.group.weapon2h" else "shop.group.weapon1h"
		return key, { type = `itemBase.{group.weaponType}` }
	end
	return `shop.group.{group.id}`, nil
end

-- The Locale key of a group's "i" (the armour weight bars say what each weight gives), or nil.
function ShopGroups.info(group: Group): string?
	return if group.weight then "shop.group.armorWeight.info" else nil
end

-- The entries in groups (only non-empty ones, in ORDER; weapons as one bar per type or element, see weaponBars; two
-- armour weights as one bar per weight, see armorBars).
function ShopGroups.group(entries: { Shops.Entry }): { Group }
	local byGroup: { [string]: { Row } } = {}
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
	local byWeight = mixedWeights(byGroup)
	for _, id in ShopGroups.ORDER do
		if byWeight and table.find(ARMOR_PIECES, id) then
			if id == ARMOR_PIECES[1] then
				for _, bar in armorBars(byGroup) do
					table.insert(out, bar)
				end
			end
			continue
		end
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

-- The entries of one group a character of `level` is shown by default: the highest tier they can wear and the next
-- one (below the first tier: the first tier).
function ShopGroups.near(entries: { Shops.Entry }, level: number): { Shops.Entry }
	local own, nextTier = -math.huge, math.huge
	for _, entry in entries do
		local tier = levelOf(entry, Items.get(entry.item))
		if tier <= level then
			own = math.max(own, tier)
		else
			nextTier = math.min(nextTier, tier)
		end
	end
	local out: { Shops.Entry } = {}
	for _, entry in entries do
		local tier = levelOf(entry, Items.get(entry.item))
		if tier == own or tier == nextTier then
			table.insert(out, entry)
		end
	end
	return out
end

-- "up": equipping the entry's item beats what it takes off (ItemScore over ItemWeights.UPGRADE_MARGIN, the "Better
-- item" rule; a two-hander against the weapon and the off-hand, an empty slot always); "same": at least as good.
export type Mark = "up" | "same"

export type Upgrades = {
	marks: { [string]: Mark }, -- by entry key
	set: { Shops.Entry }, -- the best upgrade per slot (Shops.VENDOR_SLOTS order; no off-hand under a two-hander)
}

-- The mark of one entry and its score gain; nil for an item of another class, a level above the character's, a
-- worse one or no equipment.
local function judge(
	entry: Shops.Entry,
	equipment: { [string]: any },
	ctx: ItemScore.Context,
	level: number
): (Mark?, number)
	local def = Items.get(entry.item)
	if not def or def.category ~= "equipment" or not def.slot then
		return nil, 0
	end
	local item = ItemValue.entryItem(entry)
	if not ItemCompare.comparable(item, equipment, ctx) then
		return nil, 0
	end
	if math.max(levelOf(entry, def), ItemRoll.requiredLevel(item)) > level then
		return nil, 0
	end
	local worn: { Types.ItemInstance } = ItemCompare.replaced(item, equipment, ctx) or {}
	local new = ItemScore.score(item, ctx)
	local old = 0
	for _, piece in worn do
		old += ItemScore.score(piece, ctx)
	end
	if #worn == 0 or new > old * ItemWeights.UPGRADE_MARGIN then
		return "up" :: Mark, new - old
	elseif new >= old then
		return "same" :: Mark, new - old
	end
	return nil, new - old
end

-- The marks of `entries` for a character (the save shape or a view of it: class, level, path, equipment) and the set
-- "Buy upgrades" buys: per slot the upgrade with the highest gain (a tie: the worn weapon's element, then the first).
function ShopGroups.upgrades(entries: { Shops.Entry }, character: any): Upgrades
	local out: Upgrades = { marks = {}, set = {} }
	if type(character) ~= "table" then
		return out
	end
	local equipment: { [string]: any } = if type(character.equipment) == "table" then character.equipment else {}
	local ctx = ItemScore.contextFor(character)
	local level = if type(character.level) == "number" then character.level else 1
	local weapon = equipment.weapon
	local wornEl = if type(weapon) == "table" then weapon.el else nil
	local best: { [string]: { entry: Shops.Entry, gain: number } } = {}
	for _, entry in entries do
		local mark, gain = judge(entry, equipment, ctx, level)
		if not mark then
			continue
		end
		out.marks[entry.key or entry.item] = mark :: Mark
		if mark ~= "up" then
			continue
		end
		local slot: string = (Items.get(entry.item) :: any).slot
		local current = best[slot]
		if
			not current
			or gain > current.gain
			or (gain == current.gain and entry.el ~= nil and entry.el == wornEl and current.entry.el ~= wornEl)
		then
			best[slot] = { entry = entry, gain = gain }
		end
	end
	local chosenWeapon = best.weapon
	local twoHander = chosenWeapon ~= nil and isTwoHanded(Items.get(chosenWeapon.entry.item))
	for _, slot in Shops.VENDOR_SLOTS do
		local pick = best[slot]
		if pick and not (slot == "offhand" and twoHander) then
			table.insert(out.set, pick.entry)
		end
	end
	return out
end

return ShopGroups

--!strict
-- Auction v2 (2026-12-15, audit P1): what a result row of the auction says without a click. The main value of an
-- item (a weapon's damage, else its armour) from the index summary alone (id, rarity, item level, upgrade: the base,
-- no rolled lines, which the summary does not carry), its change against what equipping it would take off (the same
-- choice as the tooltip's comparison, Logic/ItemCompare, base against base), and whether it fits the character
-- (class and level). Pure, tested in tests/market.spec.

local ItemCompare = require("./ItemCompare")
local ItemRoll = require("./ItemRoll")
local ItemScore = require("./ItemScore")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance

export type Main = { kind: "dmg" | "armor", value: number }

local AuctionRow = {}

-- A weapon's higher damage (physical or magic), else the armour; nil for an item without either (jewellery, stacks).
function AuctionRow.mainValue(item: ItemInstance): Main?
	local stats = ItemRoll.itemStats(item)
	local weapon = stats.weapon
	if weapon then
		return { kind = "dmg", value = math.max(weapon.dmg, weapon.mdmg) }
	end
	local armor = stats.base.armor
	if armor and armor > 0 then
		return { kind = "armor", value = armor }
	end
	return nil
end

-- The change of the main value against the worn items it would replace; nil when nothing is compared (another class,
-- nothing worn in the slot, no main value).
function AuctionRow.change(item: ItemInstance, equipment: { [string]: any }, context: ItemScore.Context): number?
	local main = AuctionRow.mainValue(item)
	if not main then
		return nil
	end
	local replaced = ItemCompare.replaced(item, equipment, context)
	if not replaced then
		return nil
	end
	local worn = 0
	for _, other in replaced do
		local value = AuctionRow.mainValue(other)
		if value and value.kind == main.kind then
			worn += value.value
		end
	end
	return ItemCompare.change(main.value, worn, 0)
end

-- True when the character can use it: its class among `classes` ("" or nil = any, else joined by ",") and its level
-- reached.
function AuctionRow.fits(classes: string?, level: number, classId: string, characterLevel: number): boolean
	if level > characterLevel then
		return false
	end
	if classes == nil or classes == "" then
		return true
	end
	return table.find(string.split(classes, ","), classId) ~= nil
end

return AuctionRow

--!strict
-- The equipment slots around the character (audit przedmioty-ekwipunek P1, P4, P5; owner 2026-12-15: the 3D
-- character in the middle of the equipment column, the slots round it). Left: helmet, necklace, armour, gloves, ring;
-- right: talisman, weapon, off-hand, boots, ring; under the figure, between the rings, the backpack. An empty slot
-- says what fits the class ("Broń · Miecz, Topór, Buława") and, as its second line, where such items come from.
-- Pure, tested in tests/gearpower.spec.

local Items = require("../Data/Items")

local GearSlots = {}

-- Top to bottom; the fifth row of each side is a ring, the backpack stands between them under the figure.
GearSlots.LEFT = table.freeze({ "helmet", "necklace", "armor", "gloves", "ring1" })
GearSlots.RIGHT = table.freeze({ "talisman", "weapon", "offhand", "boots", "ring2" })
GearSlots.BOTTOM = "backpack"
GearSlots.ROWS = 5

-- How many base names an empty slot's hint lists at most (the rest as "…").
GearSlots.MAX_NAMES = 3

-- Where the items of a slot come from (Localization "equip.from.<id>").
local FROM: { [string]: string } = {
	weapon = "weapon",
	offhand = "weapon",
	helmet = "armor",
	armor = "armor",
	gloves = "armor",
	boots = "armor",
	necklace = "jewel",
	ring1 = "jewel",
	ring2 = "jewel",
	talisman = "jewel",
	backpack = "backpack",
}

-- The base types (Data/Items/Bases) `classId` can wear in `slotId`, in the bases' own order (one-handed first).
function GearSlots.typesFor(slotId: string, classId: string?): { string }
	local group = Items.slotGroup[slotId]
	local out: { string } = {}
	if not group or group == "backpack" then
		return out
	end
	for _, base in Items.bases.list do
		if base.slot == group and (base.classes == nil or (classId ~= nil and table.find(base.classes, classId))) then
			table.insert(out, base.type)
		end
	end
	return out
end

-- The names an empty slot lists: the base names (`nameOf`) other than the slot's own label, at most MAX_NAMES, then
-- "…"; "" when nothing is left (jewellery: "Naszyjnik" alone).
function GearSlots.namesLine(slotId: string, classId: string?, label: string, nameOf: (string) -> string): string
	local names: { string } = {}
	local seen: { [string]: boolean } = { [label] = true }
	local more = false
	for _, kind in GearSlots.typesFor(slotId, classId) do
		local name = nameOf(kind)
		if not seen[name] then
			seen[name] = true
			if #names < GearSlots.MAX_NAMES then
				table.insert(names, name)
			else
				more = true
			end
		end
	end
	local line = table.concat(names, ", ")
	return if more then line .. "…" else line
end

-- The Localization key of "where from" for a slot.
function GearSlots.fromKey(slotId: string): string
	return `equip.from.{FROM[slotId] or "armor"}`
end

return GearSlots

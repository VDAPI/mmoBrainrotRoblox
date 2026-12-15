--!strict
-- audyt-plecak2 (R01 ikony P1 + P4): the small plaque in a slot's bottom-left corner that tells two items of one kind
-- apart without the tooltip: equipment its tier ("40"), potions and blessings their level in Roman numerals (I-V),
-- the Portal Master's everlasting teleport stones "∞". Everything else: none. Pure (Lune tests read it).

local Items = require("../Data/Items")

local ItemBadge = {}

ItemBadge.ROMAN = table.freeze({ "I", "II", "III", "IV", "V" })
ItemBadge.FOREVER = "∞"

-- The plaque's text for an item definition (or its id); nil = no plaque.
function ItemBadge.of(defOrId: Items.ItemDef | string | nil): string?
	local def: Items.ItemDef? = if type(defOrId) == "string" then Items.get(defOrId) else defOrId
	if not def then
		return nil
	end
	if def.category == "equipment" then
		return if def.tier then tostring(def.tier) else nil
	end
	local use = def.use
	if not use then
		return nil
	end
	if use.keep == true then
		return ItemBadge.FOREVER
	end
	if (use.kind == "potion" or use.kind == "blessing") and def.tier then
		return ItemBadge.ROMAN[def.tier]
	end
	return nil
end

return table.freeze(ItemBadge)

--!strict
-- What the Cloak of Luring looks like on a body B outfit (owner 2026-12-29: a flat red board on the back), pure. The cape
-- is a layered one made for the slim body, so it lies over any outfit's cloth; an outfit with a cape of its own, or with
-- something rigid on its back, keeps its look and only smokes (Util/CosmeticLook.applyLure).

local OutfitsB = require("../Data/OutfitsB")

local LureCape = {}

-- the cape: the torn dark red one of the Iron Lord, in the man's cut (Util/BodyB.womanName: the woman's)
LureCape.LAYER = "lb_zelazny_lord_peleryna"
-- parts drawn for the cloak: the smoke's host (the cape is a layer)
LureCape.PIECES = 1

local OWN_CAPE = { "_peleryn", "_plaszcz" }

local function cape(layer: string): boolean
	for _, word in OWN_CAPE do
		if string.find(layer, word, 1, true) then
			return true
		end
	end
	return false
end

-- Whether the cape goes over the outfit `id`; false for no body B outfit.
function LureCape.fits(id: string?): boolean
	local def = if id then OutfitsB.outfits[id] else nil
	if not def or def.ornament then
		return false
	end
	for _, layer in def.layers do
		if cape(layer) then
			return false
		end
	end
	for name in def.rigid do
		if def.pieces[name] == "UpperTorso" then
			return false
		end
	end
	return true
end

-- Whether the outfit's rigid piece `name` hides under the cape: what hangs from the belt behind (a sash's end, a tail)
-- would swing through it.
function LureCape.covers(id: string, name: string): boolean
	local def = OutfitsB.outfits[id]
	return def ~= nil and def.pieces[name] == "LowerTorso" and def.swing ~= nil and def.swing[name] ~= nil
end

return LureCape

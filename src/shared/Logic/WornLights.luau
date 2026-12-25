--!strict
-- The one limit of the PointLights a player carries (owner 2026-12-22: light, outfit, aura, weapon and pet at once made
-- the night a blob): at most Config.WornLights.max shine (maxLow on a phone or at low quality), in the order of ORDER;
-- the rest is switched off, the glowing pieces stay. Pure; Util/CosmeticLook.markLight tags the lights and
-- Controllers/CosmeticFxController applies `pick` on every client.

local WornLights = {}

-- Who keeps the light first. "other" = a look that is not a cosmetic (a strange potion's).
WornLights.ORDER = table.freeze({ "light", "outfit", "aura", "weapon", "pet", "mount", "other" })

local RANK: { [string]: number } = {}
for i, slot in WornLights.ORDER do
	RANK[slot] = i
end

function WornLights.rank(slot: any): number
	return if type(slot) == "string" and RANK[slot] then RANK[slot] else #WornLights.ORDER
end

-- Which of one player's lights shine: `slots[i]` = the slot of light i; at most `max`, equal ones in their given order.
function WornLights.pick(slots: { any }, max: number): { boolean }
	local order = {}
	for i in slots do
		order[i] = i
	end
	table.sort(order, function(a: number, b: number): boolean
		local ra, rb = WornLights.rank(slots[a]), WornLights.rank(slots[b])
		return if ra ~= rb then ra < rb else a < b
	end)
	local out = table.create(#slots, false)
	for place, i in order do
		out[i] = place <= max
	end
	return out
end

return table.freeze(WornLights)

--!strict
-- Life points of the lands of a map (2026-12-25; Data/LandDefs `life`): the mist, the bats and the wisps of a hunting
-- ground that stands on a land, in the coordinates of the map it belongs to, for Controllers/WorldLifeController. The
-- client does not build a land's Builds (the server writes every piece), so the points are data. Pure.

local Kit = require("./WorldGen/Kit")
local LandDefs = require("../Data/LandDefs")
local Lands = require("../Data/Lands")
local LandTerrain = require("./LandTerrain")
local WorldLayout = require("../Data/WorldLayout")

local LandLife = {}

-- `own` (the map's points, untouched) and after them those of every land of the map.
function LandLife.with(mapId: string, own: { Kit.Life }): { Kit.Life }
	local offset = WorldLayout.offset(mapId)
	local out: { Kit.Life }? = nil
	for _, land in Lands.active() do
		local points = if land.map == mapId and offset then LandDefs[land.id].life else nil
		local L = if points then LandTerrain.get(land.id) else nil
		if points and offset and L then
			local list = out or table.clone(own)
			out = list
			for _, p in points do
				table.insert(list, {
					kind = p.kind,
					x = p.x + land.x - offset.x,
					y = L.height(p.x, p.z) + p.up,
					z = p.z + land.z - offset.z,
					r = p.r,
				})
			end
		end
	end
	return out or own
end

return LandLife

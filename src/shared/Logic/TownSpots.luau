--!strict
-- Start points of the starting city's named places (S29; split from Logic/TownPlaces 2026-12-09, so the Map Stone's
-- places, Logic/StonePlaces, read them without the city generator). Pure, the city plan only.
--
-- `rynek` = the city spawn by the fountain; a special building = its door; a square = the middle of its polygon; the
-- arena = its exit; an NPC id = NPC_FRONT studs in front of the NPC (along its `facing`); a bridge id (R06 follow-up) =
-- BRIDGE_OFF studs past its local +Z end (east for the bridges across the river), "<bridge id>-" past its -Z end, facing
-- the bridge. Logic/TownPlaces.resolve then looks for the first free point around it.

local Town = require("../Data/Town")
local TownGeom = require("./TownGeom")
local TownModels = require("./TownModels")

local TownSpots = {}

TownSpots.NPC_FRONT = 3
TownSpots.BRIDGE_OFF = 6

-- Start point (before the search) and the point to face, or nil for an unknown id. NPC ids work too.
function TownSpots.start(id: string): (number?, number?, number?, number?)
	local city = Town.city
	if id == "rynek" then
		local fx, fz = TownGeom.front(city.spawn.facing)
		return city.spawn.x, city.spawn.z, city.spawn.x + fx * 10, city.spawn.z + fz * 10
	end
	if id == "arena" then
		return city.arena.exit[1], city.arena.exit[2], city.arena.x, city.arena.z
	end
	-- 2026-12-16: a whole Blender building: before its stairs (Data/Town/Models `arrive`)
	local model = Town.model(id)
	if model then
		return TownModels.arrive(model)
	end
	local special = Town.special(id)
	if special then
		local x, z = TownGeom.door(special.x, special.z, special.d, special.rot)
		return x, z, special.x, special.z
	end
	for _, square in city.squares do
		if square.id == id then
			local sx, sz = 0, 0
			for _, point in square.poly do
				sx += point[1]
				sz += point[2]
			end
			local x, z = sx / #square.poly, sz / #square.poly
			return x, z, x, z
		end
	end
	local bridgeId, far = string.match(id, "^(.-)(%-?)$")
	for _, b in city.bridges do
		if b.id == bridgeId then
			local fx, fz = TownGeom.front(b.rot) -- along the deck, towards its local -Z end
			local e = if far == "-" then 1 else -1
			local reach = b.len / 2 + TownSpots.BRIDGE_OFF
			return b.x + fx * e * reach, b.z + fz * e * reach, b.x, b.z
		end
	end
	local spot = Town.npcSpot(id)
	if spot then
		local fx, fz = TownGeom.front(spot.facing)
		return spot.x + fx * TownSpots.NPC_FRONT, spot.z + fz * TownSpots.NPC_FRONT, spot.x, spot.z
	end
	return nil
end

return TownSpots

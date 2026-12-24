--!strict
-- The city's important buildings for the world map (M) and the minimap (owner 2026-12-17): Data/MapLandmarks joined
-- with the city plan (Data/Town city.specials: the building's middle in map-relative studs of the "city" map) and the
-- people who work inside (the plan's NPC spots whose `at` names the building, Town.allNpcSpots). A listed id the plan
-- no longer has is left out, so a rebuilt city never draws a symbol in the wrong place. Pure.

local MapLandmarks = require("../Data/MapLandmarks")
local Town = require("../Data/Town")
local TownSpots = require("./TownSpots")

local CityLandmarks = {}

export type Landmark = {
	id: string,
	nameKey: string,
	art: string?, -- its picture (Data/MapLandmarks)
	x: number,
	z: number,
	major: boolean,
	doorX: number, -- where "Go to" leads: before its door (Logic/TownSpots.start), else its middle
	doorZ: number,
	npcs: { string }, -- sorted NPC ids
}

CityLandmarks.MAP = "city"

local cached: { Landmark }? = nil
local byId: { [string]: Landmark } = {}

-- Every landmark in Data/MapLandmarks order (built once).
function CityLandmarks.list(): { Landmark }
	if cached then
		return cached
	end
	local specials: { [string]: { x: number, z: number } } = {}
	for _, special in Town.city.specials do
		specials[special.id] = special
	end
	local people: { [string]: { string } } = {}
	for npcId, spot in Town.allNpcSpots() do
		local at = spot.at
		if at then
			people[at] = people[at] or {}
			table.insert(people[at], npcId)
		end
	end
	local out: { Landmark } = {}
	for _, def in MapLandmarks do
		local special = specials[def.id]
		if special then
			local npcs = people[def.id] or {}
			table.sort(npcs)
			local doorX, doorZ = TownSpots.start(def.id)
			local landmark: Landmark = {
				id = def.id,
				nameKey = def.nameKey,
				art = def.art,
				x = special.x,
				z = special.z,
				major = def.major == true,
				doorX = doorX or special.x,
				doorZ = doorZ or special.z,
				npcs = npcs,
			}
			table.insert(out, landmark)
			byId[def.id] = landmark
		end
	end
	cached = out
	return out
end

function CityLandmarks.get(id: string): Landmark?
	CityLandmarks.list()
	return byId[id]
end

-- The landmarks a map shows: the city's on the city map, none elsewhere.
function CityLandmarks.onMap(mapId: string): { Landmark }
	return if mapId == CityLandmarks.MAP then CityLandmarks.list() else {}
end

return CityLandmarks

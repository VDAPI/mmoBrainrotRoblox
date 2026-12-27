--!strict
-- When a character has fallen under the world and where it comes back (CharacterService's fall rescue). Pure.
-- 2026-12-27 (owner, live game: thrown to the city's gate while walking): the rescue measured the ground of the map the
-- character is written on. A walked way keeps the old map a little past the border (WorldRegions.HYSTERESIS), where that
-- map's own numbers are its closing mountains: on the first steps of the coast (Nadmorski Trakt) the Meadows' ground is
-- up to 61 studs over the road, so whoever walked there was "rescued"; and off the map's square (its lands) the way back
-- was the map's spawn, by the city's east gate. Now the ground is the one the world really has at that point, whoever's
-- it is, and the character comes back to where it last stood.

local FillerTerrain = require("./FillerTerrain")
local MapTerrain = require("./MapTerrain")
local Maps = require("../Data/Maps")
local WorldLayout = require("../Data/WorldLayout")

local FallRescue = {}

FallRescue.DEPTH = 45 -- studs under the ground that count as fallen (maps without a height function: under y 0)
FallRescue.STAND_UNDER, FallRescue.STAND_OVER = 2, 12 -- a root this far under / over the ground is standing on it
FallRescue.NEAR = 150 -- the last standing place serves only this near the fall (a teleport lies further)
FallRescue.AGAIN = 30 -- seconds; the third fall within them means that place is the hole: the map's spawn
FallRescue.TRIES = 2

-- The world height of the ground under a world point for a character written on `mapId`.
function FallRescue.ground(mapId: string, x: number, z: number): number
	local at = Maps.origin(mapId)
	local ox, oy, oz = 0, 0, 0
	if at then
		ox, oy, oz = at.x, (at :: any).y or 0, at.z
	end
	-- in a walk-in cave's passage or hall the ground is its floor, not the cliff over it
	local tunnel = MapTerrain.tunnelFloor(mapId, x - ox, z - oz)
	if tunnel then
		return oy + tunnel
	end
	if WorldLayout.isOpen(mapId) then
		local filler = FillerTerrain.get()
		return filler.ground(x, z) or filler.height(x, z)
	end
	return oy + (MapTerrain.height(mapId, x - ox, z - oz) or 0)
end

function FallRescue.fell(y: number, ground: number): boolean
	return y < ground - FallRescue.DEPTH
end

function FallRescue.stands(y: number, ground: number): boolean
	return y >= ground - FallRescue.STAND_UNDER and y <= ground + FallRescue.STAND_OVER
end

-- Whether the rescue looks at a character now. Not while it is held in place (`anchored`, `placing`), not when it is dead,
-- and not while a fresh model loads for another map (`moving`): the map is written before the body is there, so a death
-- in Grimrok's chamber was measured against the city's ground (2026-12-27).
export type Body = { anchored: boolean, placing: boolean, moving: boolean, dead: boolean }
function FallRescue.watches(body: Body): boolean
	return not (body.anchored or body.placing or body.moving or body.dead)
end

export type Way = "stood" | "ground" | "spawn"

-- Where a fallen character comes back: "stood" (where it last stood, `away` studs from the fall; nil = unknown),
-- "ground" (the ground over the fall) or "spawn" (the map's), after `falls` rescues within AGAIN seconds.
function FallRescue.back(away: number?, falls: number): Way
	if falls >= FallRescue.TRIES then
		return "spawn"
	end
	return if away and away <= FallRescue.NEAR then "stood" else "ground"
end

return FallRescue

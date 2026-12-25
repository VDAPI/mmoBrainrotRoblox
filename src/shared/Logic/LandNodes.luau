--!strict
-- Gathering nodes on the lands of a map (2026-12-25; Data/LandDefs `nodes`): herbs and ores of the hunting grounds that
-- stand on a land, in the coordinates of the map it belongs to. The map's generator adds them to its own `nodes()`, so
-- the server, the minimap and the tools know them like the square's; the land's generator keeps its trees and scenes off
-- them. On dry gentle ground, off the roads, the kept-off places, the hideouts and the groups, 24+ studs apart. Pure and
-- deterministic.

local AreaSpawns = require("./AreaSpawns")
local Areas = require("../Data/Areas")
local LandDefs = require("../Data/LandDefs")
local Lands = require("../Data/Lands")
local Maps = require("../Data/Maps")
local MapTerrain = require("./MapTerrain")
local Rng = require("./Rng")
local Steps = require("./Steps")
local WorldLayout = require("../Data/WorldLayout")

local LandNodes = {}

export type Placement = { kind: string, x: number, z: number }

LandNodes.APART = 24
LandNodes.GROUP = 20 -- studs to a monster group
LandNodes.ROAD = 6 -- ... to a road's edge, a kept-off place, a lake

local cache: { [string]: { Placement } } = {}

local function near(list: { { x: number, z: number } }, x: number, z: number, d: number): boolean
	for _, p in list do
		if (x - p.x) ^ 2 + (z - p.z) ^ 2 < d * d then
			return true
		end
	end
	return false
end

-- The nodes of every land of `mapId`, map-relative (without the hideouts' own: Logic/WorldGen/Lairs).
function LandNodes.of(mapId: string): { Placement }
	local cached = cache[mapId]
	if cached then
		return cached
	end
	local out: { Placement } = {}
	local map = Maps.get(mapId)
	local groups: { { x: number, z: number } }? = nil
	for _, land in Lands.active() do
		local rules = if land.map == mapId then LandDefs[land.id].nodes else nil
		local def = Areas.lands[land.id]
		if not rules or not def or not map then
			continue
		end
		local taken = groups
		if not taken then
			taken = {}
			for _, s in AreaSpawns.region(Areas.byMap[mapId], map.size) do
				table.insert(taken :: any, { x = s.position.x, z = s.position.z })
			end
			groups = taken
		end
		for i, rule in rules do
			local rect: { number }? = nil
			for _, area in def.areas do
				if area.id == rule.area then
					rect = area.rect
				end
			end
			local r = assert(rect, `{land.id}: nodes on an unknown ground {rule.area}`)
			local rng = Rng.new(Rng.seedOf(`nodes:{land.id}:{i}`))
			local placed, tries = 0, 0
			while placed < rule.count and tries < rule.count * 200 do
				tries += 1
				Steps.pause()
				local x, z = math.floor(rng:float(r[1], r[3]) + 0.5), math.floor(rng:float(r[2], r[4]) + 0.5)
				local kept = false
				for _, list in { def.avoid, def.lakes } do
					for _, c in list do
						kept = kept or (x - c.x) ^ 2 + (z - c.z) ^ 2 < (c.r + LandNodes.ROAD) ^ 2
					end
				end
				if
					not kept
					and not near(out :: any, x, z, LandNodes.APART)
					and not near(taken :: any, x, z, LandNodes.GROUP)
					and not AreaSpawns.nearRoad(def.roads, x, z, LandNodes.ROAD)
					and not AreaSpawns.nearStream(def.streams, x, z, LandNodes.ROAD)
					and not AreaSpawns.reservedAt(def, x, z, LandNodes.ROAD)
					and MapTerrain.walkable(mapId, x, z, 3)
				then
					placed += 1
					table.insert(out, { kind = rule.kind, x = x, z = z })
				end
			end
		end
	end
	cache[mapId] = out
	return out
end

-- The same of one land, land-relative.
function LandNodes.onLand(landId: string): { Placement }
	local land = Lands.get(landId)
	local offset = if land then WorldLayout.offset(land.map) else nil
	local out: { Placement } = {}
	if land and offset then
		for _, n in LandNodes.of(land.map) do
			local x, z = n.x + offset.x - land.x, n.z + offset.z - land.z
			if math.abs(x) <= land.hx and math.abs(z) <= land.hz then
				table.insert(out, { kind = n.kind, x = x, z = z })
			end
		end
	end
	return out
end

return LandNodes

--!strict
-- Spawners per map id, generated from the named areas and caves (S19, Logic/AreaSpawns): every spawner is
-- a monster group of 1–4. S134i: a region map also holds its Elite II hideouts' spawners (after the area groups).
-- Open world (Data/WorldLayout on): a map with ground rules gets its hunting grounds' own groups (Logic/GroundSpawns),
-- then the region's herds (Data/Packs, Logic/FrostPacks), the mountain shortcuts' guards (S5, Logic/PassDangers) and
-- the groups of its tunnel ways (S5, Logic/TunnelWay); the live game has none (`herds(mapId, on)`,
-- `PassDangers.spawners(mapId, on)`, `TunnelWay.spawners(mapId, on)` give them to tests with the layout on).

local AreaSpawns = require("../Logic/AreaSpawns")
local Areas = require("./Areas")
local FrostPacks = require("../Logic/FrostPacks")
local GroundSpawns = require("../Logic/GroundSpawns")
local Maps = require("./Maps")
local Packs = require("./Packs")
local PassDangers = require("../Logic/PassDangers")
local TunnelWay = require("../Logic/TunnelWay")
local Types = require("@self/Types")
local WildHerds = require("../Logic/WildHerds")
local Pace = require("../Util/Pace")

export type Spawner = Types.Spawner

local byMap: { [string]: { Spawner } } = {}

-- The herd spawners of a region map under the given layout (on = prototype); empty without pack data or with it off.
local function herds(mapId: string, on: boolean?): { Spawner }
	local use = if on == nil then true else on
	local data, def, map = Packs.byMap[mapId], Areas.byMap[mapId], Maps.get(mapId)
	if not use or not data or not def or not map then
		return {}
	end
	return FrostPacks.spawners(def, data, map.size)
end

for mapId, data in Areas.byMap do
	local map = Maps.get(mapId)
	if map then
		local list = AreaSpawns.region(data, map.size)
		-- S134i: then the Elite II hideouts (their Elite II and guards)
		for _, spawner in AreaSpawns.lairs(data) do
			table.insert(list, spawner)
		end
		list = GroundSpawns.apply(data, list)
		-- 2026-12-25: the party hunting grounds' groups and Elites
		for _, spawner in AreaSpawns.partyGrounds(data) do
			table.insert(list, spawner)
		end
		-- (2026-12-25: each begins its loop off the groups already standing, Logic/FrostPacks.apart)
		local taken: { { number } } = {}
		for _, spawner in list do
			table.insert(taken, { spawner.position.x, spawner.position.z })
		end
		for _, spawner in herds(mapId) do
			local pack = FrostPacks.apart(data, spawner, taken)
			table.insert(taken, { pack.position.x, pack.position.z })
			table.insert(list, pack)
		end
		-- 2026-12-23: the Elites with their own place in the monster camps' models (Data/WorldModels camp.elite)
		for _, spawner in AreaSpawns.placeElites(data) do
			table.insert(list, spawner)
		end
		-- S5: the mountain shortcuts' guard groups and elites on this map's part of them (open world only)
		for _, spawner in PassDangers.spawners(mapId) do
			table.insert(list, spawner)
		end
		-- S5: the groups waiting in the tunnel ways (Logic/TunnelWay; none when the open world is off)
		for _, spawner in TunnelWay.spawners(mapId) do
			table.insert(list, spawner)
		end
		-- 2026-12-25: the loose herds of the open country between the grounds and round the city (Data/Wilds)
		for _, spawner in WildHerds.spawners(mapId) do
			table.insert(list, spawner)
		end
		byMap[mapId] = list
		Pace.tick()
	end
end
for _, cave in Areas.caves.list do
	byMap[cave.id] = AreaSpawns.cave(cave)
end

Pace.tick()

return table.freeze({
	byMap = byMap,
	herds = herds,
})

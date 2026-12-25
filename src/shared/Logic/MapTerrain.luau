--!strict
--!native
--!optimize 2
-- Height-function terrains by map (S26): the starting city (Logic/TownTerrain), the Whispering Meadows
-- (Logic/MeadowsTerrain) and, since S45, every shaped region with a Data/Terrain/<map> (Logic/RegionTerrain). Maps
-- without one (built from terrain primitives) answer nil / true, and callers keep their old behaviour (raycasts,
-- y = 0). Pure: monster groups (Logic/AreaSpawns), arrivals, the server's ground lookups and the client read the
-- same numbers. S48: caves and boss chambers on the cave engine (Data/CaveShapes, Logic/CaveTerrain) answer with
-- their floor (nil in rock), the water of their pools and streams, and the engine's walkable.

local CaveTerrain = require("./CaveTerrain")
local CaveTunnel = require("./CaveTunnel")
local Lands = require("../Data/Lands")
local Maps = require("../Data/Maps")
local MeadowsTerrain = require("./MeadowsTerrain")
local RegionTerrain = require("./RegionTerrain")
local TownTerrain = require("./TownTerrain")
local TunnelWay = require("./TunnelWay")

local MapTerrain = {}

-- Open world S4 (Data/Lands): a land of `mapId` under its map-relative point, with the land's terrain and the point
-- land-relative; nil off every land. Required on first use: Logic/LandTerrain
-- reads the city's and the Meadows' terrain itself.
local function landAt(mapId: string, x: number, z: number): (any, number, number)
	local at = Maps.origin(mapId)
	if not at then
		return nil, 0, 0
	end
	local wx, wz = at.x + x, at.z + z
	local land = Lands.at(wx, wz)
	if not land or land.map ~= mapId then
		return nil, 0, 0
	end
	local LandTerrain = (require :: any)("./LandTerrain")
	local L = LandTerrain.get(land.id)
	if not L then
		return nil, 0, 0
	end
	return L, wx - land.x, wz - land.z
end

-- Ground height (map-relative) at a point, or nil when the map has no height function.
function MapTerrain.height(mapId: string, x: number, z: number): number?
	local land, lx, lz = landAt(mapId, x, z)
	if land then
		return land.height(lx, lz)
	end
	if mapId == "meadows" then
		return MeadowsTerrain.height(x, z)
	elseif mapId == "city" then
		return TownTerrain.heightAt(x, z)
	end
	local region = RegionTerrain.get(mapId)
	if region then
		return region.height(x, z)
	end
	local cave = CaveTerrain.get(mapId)
	if cave then
		return cave.floor(x, z)
	end
	return nil
end

-- 2026-12-08 (walk-in caves, Logic/CaveTunnel): the floor (map-relative) of a cave mouth's passage or hall under a
-- point and the height of its roof over that floor; nil away from them. The height function there is the rock of the
-- cliff over them (Logic/TunnelCover): the fall rescue, the click-to-walk and the weather read the floor where a
-- player inside stands (Studio: a player in a hall under the glacier was "rescued" onto it).
-- 2026-12-23: the tunnel ways of the open world too (Logic/TunnelWay: Ścieżka Przemytników, Stara Sztolnia). Their
-- halls lie 60 studs and more under the mountain, past the rescue's depth: a player inside was "rescued" onto its top.
local BOXES: { [any]: { number } } = {}
local function wayFloor(mapId: string, x: number, z: number): (number?, number?)
	local ways = TunnelWay.forMap(mapId)
	if #ways == 0 then
		return nil, nil
	end
	local origin = Maps.origin(mapId)
	if not origin then
		return nil, nil
	end
	local wx, wz = origin.x + x, origin.z + z
	for _, t in ways do
		local box = t.line.box
		local reach = 60 -- the halls and the niches past the way's line
		if wx >= box[1] - reach and wx <= box[3] + reach and wz >= box[2] - reach and wz <= box[4] + reach then
			local f = TunnelWay.floorOf(t, wx, wz)
			local roof = TunnelWay.roofOf(t, wx, wz, TunnelWay.FLOOR_PAD)
			if f and roof then
				return f - ((origin :: any).y or 0), roof - f
			end
		end
	end
	return nil, nil
end

function MapTerrain.tunnelFloor(mapId: string, x: number, z: number): (number?, number?)
	local wayY, wayRoof = wayFloor(mapId, x, z)
	if wayY then
		return wayY, wayRoof
	end
	local tunnels = CaveTunnel.onMap(mapId)
	if #tunnels == 0 then
		return nil, nil
	end
	local floors: { [string]: number }? = nil
	if mapId == "meadows" then
		floors = MeadowsTerrain.tunnelFloors
	else
		local region = RegionTerrain.get(mapId)
		floors = if region then region.tunnelFloors else nil
	end
	for _, t in tunnels do
		local box = BOXES[t]
		if not box then
			box = CaveTunnel.bounds(t)
			BOXES[t] = box
		end
		if x >= box[1] and x <= box[3] and z >= box[2] and z <= box[4] then
			local f = CaveTunnel.floorOf(t, x, z)
			if f then
				local y0 = if floors then floors[t.id] or 0 else 0
				local hall = t.hall
				local inHall = (x - hall.x) ^ 2 + (z - hall.z) ^ 2 <= (hall.r + CaveTunnel.FLOOR_PAD) ^ 2
				return y0 + f, if inHall then hall.h else t.h
			end
		end
	end
	return nil, nil
end

-- Water surface at a point (nil when dry or unknown).
function MapTerrain.water(mapId: string, x: number, z: number): number?
	local land, lx, lz = landAt(mapId, x, z)
	if land then
		return land.water(lx, lz)
	end
	if mapId == "meadows" then
		return MeadowsTerrain.water(x, z)
	end
	local region = RegionTerrain.get(mapId)
	if region then
		return region.water(x, z)
	end
	local cave = CaveTerrain.get(mapId)
	if cave then
		local liquid = cave.liquid(x, z)
		return if liquid and liquid.kind == "water" then liquid.level else nil
	end
	return nil
end

-- Whether a map has a height function (the layout, decorations and tools read the ground from it).
function MapTerrain.has(mapId: string): boolean
	return mapId == "meadows" or mapId == "city" or RegionTerrain.has(mapId) or CaveTerrain.has(mapId)
end

-- Whether a monster group or an arriving player can stand here: dry, no cliff within `radius` studs (default 4).
-- On shaped regions (S45) also no water of the terrain (marsh pools, basins) within RegionTerrain.WATER_CLEARANCE
-- and (S46) no lava or glowing crack within RegionTerrain.LAVA_CLEARANCE (region.walkable) or on the ring.
-- Maps without a height function: always true.
function MapTerrain.walkable(mapId: string, x: number, z: number, radius: number?): boolean
	local land, lx, lz = landAt(mapId, x, z)
	if land then
		-- a land of the map (Data/Lands): its own ground, dry and not steep on the point and the ring
		-- (2026-12-25: inside its free edge, away from its lava)
		if not land.T.inside(lx, lz, 0) or land.T.lavaDistance(lx, lz) < RegionTerrain.LAVA_CLEARANCE then
			return false
		end
		local r = radius or 4
		for i = 0, 8 do
			local a = i * math.pi / 4
			local d = if i == 0 then 0 else r
			local px, pz = lx + math.cos(a) * d, lz + math.sin(a) * d
			if land.isWater(px, pz) or land.slope(px, pz, 2) > land.T.WALKABLE_SLOPE then
				return false
			end
		end
		return true
	end
	if mapId == "meadows" then
		if not MeadowsTerrain.walkable(x, z) then
			return false
		end
		local r = radius or 4
		if r > 4 then
			for i = 0, 7 do
				local a = i * math.pi / 4
				local px, pz = x + math.cos(a) * r, z + math.sin(a) * r
				if
					MeadowsTerrain.isWater(px, pz)
					or MeadowsTerrain.slope(px, pz, 2) > MeadowsTerrain.WALKABLE_SLOPE
				then
					return false
				end
			end
		end
		return true
	end
	local region = RegionTerrain.get(mapId)
	if not region then
		local cave = CaveTerrain.get(mapId)
		if cave then
			return cave.walkable(x, z, radius or 4)
		end
		return true
	end
	if not region.walkable(x, z) then
		return false
	end
	local r = radius or 4
	if r > 4 then
		for i = 0, 7 do
			local a = i * math.pi / 4
			local px, pz = x + math.cos(a) * r, z + math.sin(a) * r
			if region.slope(px, pz, 2) > region.WALKABLE_SLOPE or region.lavaDistance(px, pz) < 0 then
				return false
			end
		end
	end
	return region.dryAround(x, z, RegionTerrain.WATER_CLEARANCE)
end

return MapTerrain

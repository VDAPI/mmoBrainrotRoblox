--!strict
-- Shared state of one Frost Peaks generation (S47, like Logic/AshenGen/Env): the generator context
-- (Logic/WorldGen/Kit: ground, life points, sketch), the terrain (Logic/RegionTerrain), the sites and the clearings
-- the trees and rocks keep away from (footprints of everything the modules build). Created by FrostpeakGen.all and passed
-- to every module. Pure.

local AreaTypes = require("../../Data/Areas/Types")
local AreaSpawns = require("../AreaSpawns")
local Areas = require("../../Data/Areas/frostpeak")
local AreasAll = require("../../Data/Areas")
local FrostPacks = require("../FrostPacks")
local Kit = require("../WorldGen/Kit")
local LandTerrain = require("../LandTerrain")
local Maps = require("../../Data/Maps")
local Packs = require("../../Data/Packs")
local RegionTerrain = require("../RegionTerrain")

local Env = {}

export type Clear = { x: number, z: number, r: number }

export type Env = {
	ctx: Kit.Ctx,
	T: RegionTerrain.Terrain,
	sites: { [string]: AreaTypes.Site },
	areas: AreaTypes.MapAreas,
	clearings: { Clear },
	-- 2026-12-25 (Env.land; nil on the map's own square, where Homes plans them from `areas`): every spawn point and
	-- pack rest point on the land, the homes of its packs by area id, the clearings of its models
	spawns: { { number } }?,
	packHomes: { [string]: { { number } } }?,
	models: { { number } }?,
}

function Env.new(): Env
	local T = assert(RegionTerrain.get("frostpeak"), "frostpeak terrain")
	return {
		ctx = Kit.new("frostpeak", T.height),
		T = T,
		sites = assert(Areas.sites, "frostpeak sites"),
		areas = Areas,
		clearings = {},
	}
end

-- 2026-12-25: the same state for a land of the Frost Peaks (Data/Lands), land-relative like its data: the modules that
-- draw a place or a ground's scenes (Slopes, Harpy, SideCamps, Homes) serve the land with it (as DuskwoodGen/Env.land).
-- `clear`: circles { x, z, r } kept so far; `models`: those of the monsters' camps' models.
function Env.land(L: LandTerrain.Land, ctx: Kit.Ctx, clear: { { number } }, models: { { number } }): Env
	local data = LandTerrain.data(L.land.id)
	local T: any = table.clone(L.T :: any)
	T.height, T.water, T.isWater = L.height, L.water, L.isWater
	T.slope = L.slope
	local map = assert(Maps.get(L.land.map), L.land.map)
	local dx, dz = map.offset.x - L.land.x, map.offset.z - L.land.z
	local whole = AreasAll.byMap[L.land.map]
	local spawns: { { number } } = {}
	local function spawn(x: number, z: number)
		if math.abs(x + dx) <= L.hx and math.abs(z + dz) <= L.hz then
			table.insert(spawns, { x + dx, z + dz })
		end
	end
	for _, list in { AreaSpawns.region(whole, map.size), AreaSpawns.partyGrounds(whole), AreaSpawns.lairs(whole) } do
		for _, s in list do
			spawn(s.position.x, s.position.z)
		end
	end
	local packHomes: { [string]: { { number } } } = {}
	local packs = Packs.byMap[L.land.map]
	if packs then
		for _, r in FrostPacks.routes(whole, packs, map.size) do
			if r.area.land == L.land.id then
				for _, p in r.route.points do
					spawn(p[1], p[2])
				end
				local list = packHomes[r.area.id] or {}
				packHomes[r.area.id] = list
				table.insert(list, { r.route.home[1] + dx, r.route.home[2] + dz })
			end
		end
	end
	local clearings: { Clear } = {}
	for _, c in clear do
		table.insert(clearings, { x = c[1], z = c[2], r = c[3] })
	end
	return {
		ctx = ctx,
		T = T,
		sites = data.sites,
		areas = data.areas,
		clearings = clearings,
		spawns = spawns,
		packHomes = packHomes,
		models = models,
	}
end

-- Marks a circle no tree or rock may stand in (a building's footprint, a camp, a path).
function Env.clear(env: Env, x: number, z: number, r: number)
	table.insert(env.clearings, { x = x, z = z, r = r })
end

-- Whether a point is free of every clearing (grown by `extra`).
function Env.isClear(env: Env, x: number, z: number, extra: number): boolean
	for _, c in env.clearings do
		local r = c.r + extra
		if math.abs(x - c.x) < r and math.abs(z - c.z) < r and (x - c.x) ^ 2 + (z - c.z) ^ 2 < r * r then
			return false
		end
	end
	return true
end

-- Build at a site (its rot unless given), registered as a clearing of radius `r`.
function Env.atSite(env: Env, name: string, tag: string, r: number, rot: number?, lift: number?): Kit.Build
	local s = env.sites[name]
	Env.clear(env, s.x, s.z, r)
	return Kit.build(env.ctx, name, tag, s.x, s.z, rot or s.rot, lift)
end

-- Firm ground for props, trees and rocks: dry, off the ice of the lakes and the brook, away from crevasses.
function Env.safe(env: Env, x: number, z: number, crevasse: number): boolean
	local T = env.T
	return not T.isWater(x, z) and T.ice(x, z) == nil and T.crevasseDistance(x, z) > crevasse
end

return Env

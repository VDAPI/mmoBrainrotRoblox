--!strict
-- Shared state of one Duskwood generation (S45): the generator context (Logic/WorldGen/Kit: ground, life points,
-- sketch), the terrain (Logic/RegionTerrain), the sites and the clearings the trees keep away from (footprints of
-- everything the modules build). Created by DuskwoodGen.all and passed to every module. Pure.

local AreaTypes = require("../../Data/Areas/Types")
local Areas = require("../../Data/Areas/duskwood")
local AreaSpawns = require("../AreaSpawns")
local AreasAll = require("../../Data/Areas")
local Kit = require("../WorldGen/Kit")
local LandTerrain = require("../LandTerrain")
local Maps = require("../../Data/Maps")
local RegionTerrain = require("../RegionTerrain")

local Env = {}

export type Clear = { x: number, z: number, r: number }

export type Env = {
	ctx: Kit.Ctx,
	T: RegionTerrain.Terrain,
	sites: { [string]: AreaTypes.Site },
	areas: AreaTypes.MapAreas,
	clearings: { Clear },
	-- W15-16: footprints of the decoration pass (DuskwoodGen/Dress): the trees keep off them, the gathering nodes
	-- and the earlier modules do not read them
	decor: { Clear },
	-- 2026-12-25: the group points of its hunting grounds (Env.land; nil: rolled from `areas`)
	groups: { { number } }?,
}

function Env.new(): Env
	local T = assert(RegionTerrain.get("duskwood"), "duskwood terrain")
	return {
		ctx = Kit.new("duskwood", T.height),
		T = T,
		sites = assert(Areas.sites, "duskwood sites"),
		areas = Areas,
		clearings = {},
		decor = {},
	}
end

-- 2026-12-25: the same state for a land of the Duskwood (Data/Lands), land-relative like its data: the modules that draw
-- a place or a ground's scenes (Hollow, Homes, Quest) serve the land with it. `clear`: circles { x, z, r } kept so far.
function Env.land(L: LandTerrain.Land, ctx: Kit.Ctx, clear: { { number } }): Env
	local data = LandTerrain.data(L.land.id)
	local T: any = table.clone(L.T :: any)
	T.height, T.water, T.isWater = L.height, L.water, L.isWater
	T.slope = L.slope
	local map = assert(Maps.get(L.land.map), L.land.map)
	local groups: { { number } } = {}
	local whole = AreasAll.byMap[L.land.map]
	for _, s in AreaSpawns.region(whole, map.size) do
		local x, z = s.position.x + map.offset.x - L.land.x, s.position.z + map.offset.z - L.land.z
		if math.abs(x) <= L.hx and math.abs(z) <= L.hz then
			table.insert(groups, { x, z })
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
		decor = {},
		groups = groups,
	}
end

-- Marks a circle no tree may stand in (a building's footprint, a camp, a path).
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

-- W15-16: marks a decoration footprint (trees only keep off it).
function Env.decorate(env: Env, x: number, z: number, r: number)
	table.insert(env.decor, { x = x, z = z, r = r })
end

-- Whether a point is free of every decoration footprint (grown by `extra`).
function Env.decorClear(env: Env, x: number, z: number, extra: number): boolean
	for _, c in env.decor do
		local r = c.r + extra
		if r > 0 and (x - c.x) ^ 2 + (z - c.z) ^ 2 < r * r then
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

return Env

--!strict
-- Shared state of one Ashen Wastes generation (S46, like Logic/DuskwoodGen/Env): the generator context
-- (Logic/WorldGen/Kit: ground, life points, sketch), the terrain (Logic/RegionTerrain), the sites and the clearings
-- the trees and rocks keep away from (footprints of everything the modules build). Created by AshenGen.all and passed
-- to every module. Pure.

local AreaSpawns = require("../AreaSpawns")
local AreaTypes = require("../../Data/Areas/Types")
local Areas = require("../../Data/Areas/ashen")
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
	groups: { { number } }?, -- a land: its monster groups' places
}

function Env.new(): Env
	local T = assert(RegionTerrain.get("ashen"), "ashen terrain")
	return {
		ctx = Kit.new("ashen", T.height),
		T = T,
		sites = assert(Areas.sites, "ashen sites"),
		areas = Areas,
		clearings = {},
	}
end

-- 2026-12-25: the same state for a land of the Wastes (Data/Lands), land-relative like its data (as Logic/DuskwoodGen/Env
-- `land`): the modules that draw lava and the grounds' scenes serve the land with it. `clear`: circles { x, z, r } kept
-- so far.
function Env.land(L: LandTerrain.Land, ctx: Kit.Ctx, clear: { { number } }): Env
	local data = LandTerrain.data(L.land.id)
	local T: any = table.clone(L.T :: any)
	T.height, T.water, T.isWater = L.height, L.water, L.isWater
	T.slope = L.slope
	local map = assert(Maps.get(L.land.map), L.land.map)
	local groups: { { number } } = {}
	for _, s in AreaSpawns.region(AreasAll.byMap[L.land.map], map.size) do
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
		groups = groups,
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

-- Dry ground away from lava (props, trees, rocks).
function Env.safe(env: Env, x: number, z: number, lava: number): boolean
	return not env.T.isWater(x, z) and env.T.lavaDistance(x, z) > lava
end

return Env

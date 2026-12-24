--!strict
-- Ground of the filler mountains between the open world's squares (S2; which points: Logic/WorldFiller). World
-- studs in and out (every map's offset has y 0). World/FillerWriter writes it; pure so the tests read the same numbers.
--
--   * the mountains: a base height taken after the maps round the point (WorldFiller.weights: the Frost Peaks stand
--     tallest), value noise and ridges on top; far over anything a player can jump or climb;
--   * the seam: within BLEND studs of a map's written terrain (or a pass's strip, Logic/PassGap) the ground starts at
--     exactly what that map wrote at its edge and climbs into the mountains (smoothstep), so no cliff of void and no
--     step shows where the filler meets a map;
--   * the rock: after the nearest map (noise-dithered border): snow by the Frost Peaks, basalt by the Ashen Wastes,
--     slate and earth by Duskwood, grey rock with grass on the ledges by the Meadows and the city; snow on the tops.
-- Everything else of the filler (which points, the walls) is Logic/WorldFiller's.

local LandTerrain = require("./LandTerrain")
local MeadowsTerrain = require("./MeadowsTerrain")
local PassGap = require("./PassGap")
local RegionTerrain = require("./RegionTerrain")
local Steps = require("./Steps")
local TerrainLayers = require("./TerrainLayers")
local TownTerrain = require("./TownTerrain")
local WorldFiller = require("./WorldFiller")
local Lands = require("../Data/Lands")
local Maps = require("../Data/Maps")

local FillerTerrain = {}

FillerTerrain.BLEND = 56 -- studs over which the ground climbs from a map's edge into the mountains
FillerTerrain.BOTTOM = -16 -- world y of the lowest voxel layer (the maps' grounds stay over it at their edges)
FillerTerrain.MIN_PEAK = 110 -- the mountains' base never under this (players jump about 7 studs)
FillerTerrain.MATERIALS = { "Rock", "Slate", "Basalt", "Snow", "Glacier", "Ground", "LeafyGrass" }

local SEED = 4271

-- Per map round the filler: the mountains' base height, the material of gentle and steep ground, the snow line.
local LOOK: { [string]: { base: number, flat: string, steep: string, snow: number } } = {
	city = { base = 120, flat = "LeafyGrass", steep = "Rock", snow = 215 },
	meadows = { base = 120, flat = "LeafyGrass", steep = "Rock", snow = 215 },
	duskwood = { base = 130, flat = "Ground", steep = "Slate", snow = 205 },
	ashen = { base = 135, flat = "Basalt", steep = "Basalt", snow = 1e9 },
	frostpeak = { base = 165, flat = "Snow", steep = "Rock", snow = 120 },
	coast = { base = 110, flat = "LeafyGrass", steep = "Rock", snow = 1e9 },
}
local DEFAULT_LOOK = { base = 125, flat = "Rock", steep = "Slate", snow = 210 }

export type HeightFn = (x: number, z: number) -> number -- world studs in, world y out

export type Filler = {
	on: boolean,
	strips: { WorldFiller.Rect }, -- the passes' strips (count as a map's own terrain)
	classify: (x: number, z: number) -> WorldFiller.Class,
	-- "is it filler" for the points of one block, nil when none is (Logic/WorldFiller.fillsIn)
	fillsIn: (x1: number, z1: number, x2: number, z2: number) -> ((x: number, z: number) -> boolean)?,
	ground: (x: number, z: number) -> number?, -- what a map or a strip writes at (x, z), nil past them all
	mountain: (x: number, z: number) -> number, -- the filler's own mountains, before the seam
	height: HeightFn,
	material: (x: number, z: number, h: number, slope: number) -> string,
	voxels: (
		x0: number,
		z0: number,
		nx: number,
		nz: number,
		yBottom: number,
		ny: number,
		palette: TerrainLayers.Palette?
	) -> TerrainLayers.Voxels,
	blockTop: (x0: number, z0: number, w: number, d: number) -> number,
	walls: () -> { { number } },
}

local smoothstep = TerrainLayers.smoothstep
local fbm = TerrainLayers.fbm

-- The ground function of an open map in world studs.
local function mapHeight(mapId: string): HeightFn?
	local at = Maps.origin(mapId)
	if not at then
		return nil
	end
	local ox, oz = at.x, at.z
	if mapId == "city" then
		return function(x, z)
			return TownTerrain.heightAt(x - ox, z - oz)
		end
	elseif mapId == "meadows" then
		return function(x, z)
			return MeadowsTerrain.height(x - ox, z - oz)
		end
	end
	local region: RegionTerrain.Terrain? = RegionTerrain.get(mapId)
	if not region then
		return nil
	end
	local height = region.height
	return function(x, z)
		return height(x - ox, z - oz)
	end
end

local cache: { [boolean]: Filler } = {}

-- The filler of the one world (`on` nil = true; false: none, tests). Built once.
function FillerTerrain.get(on: boolean?): Filler
	local layout = if on == nil then true else on
	local cached = cache[layout]
	if cached then
		return cached
	end

	-- sources of the seam: every open map's written terrain and every pass strip
	type Source = { rect: WorldFiller.Rect, height: HeightFn }
	local squares: { { rect: WorldFiller.Rect, height: HeightFn } } = {} -- the maps' own squares (owners first)
	local sources: { Source } = {}
	local strips: { WorldFiller.Rect } = {}
	local gapSources: { Source } = {}
	if layout then
		for _, r in WorldFiller.written(layout) do
			Steps.pause()
			-- S4: a land of the open world (Data/Lands) has its own ground and square
			local land = Lands.get(r.id)
			local landGround = if land then LandTerrain.get(land.id) else nil
			if land and landGround then
				local hx, hz = land.hx, land.hz
				table.insert(squares, {
					rect = { id = r.id, x1 = land.x - hx, z1 = land.z - hz, x2 = land.x + hx, z2 = land.z + hz },
					height = landGround.worldHeight,
				})
				table.insert(sources, { rect = r, height = landGround.worldHeight })
				continue
			end
			local fn = mapHeight(r.id)
			local def = Maps.get(r.id)
			local at = Maps.origin(r.id)
			if fn and def and at then
				local h = def.size.x / 2
				table.insert(squares, {
					rect = { id = r.id, x1 = at.x - h, z1 = at.z - h, x2 = at.x + h, z2 = at.z + h },
					height = fn,
				})
				table.insert(sources, { rect = r, height = fn })
			end
		end
		-- 2026-12-24: `on`, not `layout`: the running layout takes the regions' own terrains (Logic/RegionTerrain.get);
		-- a layout asked for by name made every region between two passes a second time
		for _, gap in PassGap.all(on) do
			Steps.pause()
			local g = gap.rect
			local rect = { id = `pass:{gap.pass.id}`, x1 = g.x0, z1 = g.z0, x2 = g.x1, z2 = g.z1 }
			table.insert(strips, rect)
			table.insert(gapSources, { rect = rect, height = gap.height })
		end
	end

	local function classify(x: number, z: number): WorldFiller.Class
		return WorldFiller.classify(x, z, layout, strips)
	end

	-- the same question for the points of one block (nil: no filler in it)
	local function fillsIn(x1: number, z1: number, x2: number, z2: number)
		return WorldFiller.fillsIn(x1, z1, x2, z2, layout, strips)
	end

	-- what the terrain next to the filler is at (x, z): the square holding it, else a strip, else a written margin
	local function ground(x: number, z: number): number?
		for _, sq in squares do
			if WorldFiller.inRect(sq.rect, x, z) then
				return sq.height(x, z)
			end
		end
		for _, s in gapSources do
			if WorldFiller.inRect(s.rect, x, z) then
				return s.height(x, z)
			end
		end
		for _, s in sources do
			if WorldFiller.inRect(s.rect, x, z) then
				return s.height(x, z)
			end
		end
		return nil
	end

	local function mountain(x: number, z: number): number
		local weights = WorldFiller.weights(x, z, layout)
		local base = 0
		for id, w in weights do
			base += w * (LOOK[id] or LOOK[Lands.mapOf(id)] or DEFAULT_LOOK).base
		end
		base = math.max(base, FillerTerrain.MIN_PEAK)
		local roll = fbm(x, z, 230, SEED, 4)
		local ridge = 1 - math.abs(2 * fbm(x + 517, z - 293, 95, SEED + 7, 3) - 1)
		return base + 70 * roll + 38 * ridge * ridge
	end

	local all: { Source } = table.clone(sources)
	for _, s in gapSources do
		table.insert(all, s)
	end
	local B = FillerTerrain.BLEND

	local function height(x: number, z: number): number
		local h = mountain(x, z)
		local dmin, sum, weight = math.huge, 0, 0
		for _, s in all do
			local r = s.rect
			local _, _, d = WorldFiller.nearestIn(r, x, z)
			if d <= B then
				-- the map's last written column (2 studs inside its rectangle), read from whoever owns that point
				local px = math.clamp(x, r.x1 + 2, r.x2 - 2)
				local pz = math.clamp(z, r.z1 + 2, r.z2 - 2)
				local edge = ground(px, pz) or s.height(px, pz)
				local w = (1 - d / B) ^ 2 + 1e-3
				sum += edge * w
				weight += w
				dmin = math.min(dmin, d)
			end
		end
		if weight <= 0 then
			return h
		end
		local edge = sum / weight
		return edge + (h - edge) * smoothstep(dmin / B)
	end

	local function material(x: number, z: number, h: number, slope: number): string
		-- the nearest map with a noise-dithered border
		local jx = (fbm(x, z, 120, SEED + 31, 2) - 0.5) * 160
		local jz = (fbm(x, z, 120, SEED + 47, 2) - 0.5) * 160
		local near = WorldFiller.nearestMap(x + jx, z + jz, layout)
		local look = LOOK[near] or LOOK[Lands.mapOf(near)] or DEFAULT_LOOK
		local snowLine = look.snow + (fbm(x, z, 60, SEED + 3, 2) - 0.5) * 30
		if h >= snowLine and slope < 1.6 then
			return if slope < 0.5 and look.snow < 200 and fbm(x, z, 80, SEED + 9, 2) > 0.62 then "Glacier" else "Snow"
		end
		if slope >= 1.1 then
			return look.steep
		end
		if look.flat == "LeafyGrass" and h > 150 then
			return "Rock" -- no grass high on the mountains
		end
		return look.flat
	end

	local function sample(x: number, z: number): (number, any)
		return height(x, z), nil
	end

	-- (one function for every block: TerrainLayers.voxels takes the columns two blocks share by it)
	local function paint(x: number, z: number, h: number, slope: number, _info: any): string
		return material(x, z, h, slope)
	end
	local function dry(_x: number, _z: number, _h: number, _info: any): number?
		return nil -- no water in the mountains
	end

	local function voxels(
		x0: number,
		z0: number,
		nx: number,
		nz: number,
		yBottom: number,
		ny: number,
		palette: TerrainLayers.Palette?
	)
		return TerrainLayers.voxels(sample, paint, dry, x0, z0, nx, nz, yBottom, ny, palette)
	end

	-- the highest ground on a 16-stud grid over a block (edges included) and 12 studs of headroom
	local function blockTop(x0: number, z0: number, w: number, d: number): number
		local top = -math.huge
		for i = 0, w, 16 do
			for k = 0, d, 16 do
				top = math.max(top, height(x0 + math.min(i, w), z0 + math.min(k, d)))
			end
		end
		top = math.max(top, height(x0 + w, z0 + d))
		return math.ceil((top + 12) / 4) * 4
	end

	local filler: Filler = {
		on = layout,
		strips = strips,
		classify = classify,
		fillsIn = fillsIn,
		ground = ground,
		mountain = mountain,
		height = height,
		material = material,
		voxels = voxels,
		blockTop = blockTop,
		walls = function(): { { number } }
			return WorldFiller.walls(layout, strips)
		end,
	}
	cache[layout] = filler
	return filler
end

return FillerTerrain

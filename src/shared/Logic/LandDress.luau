--!strict
-- The set dressing of the hunting grounds on a land (Data/Lands/<land>.areas), the scenes of the Meadows' own generator
-- (MeadowsGen/GroundProps): gnawed bones in the wolves' hills, old fences, carcasses and rotting sheaves round the Crows'
-- Field (2026-12-25: they came along when the grounds moved to Mill Vale). Every scene stands inside its ground on gentle
-- dry land, off the roads, the water, everything its generator keeps clear, the packs' loops and the other scenes.
-- Land-relative, pure and deterministic (Logic/LandGen).

local AreaTypes = require("../Data/Areas/Types")
local Areas = require("../Data/Areas")
local GroundProps = require("./MeadowsGen/GroundProps")
local GroundSpawns = require("./GroundSpawns")
local LandKit = require("./LandKit")
local Rng = require("./Rng")
local WorldKit = require("./WorldGen/Kit")
local WorldLayout = require("../Data/WorldLayout")

local LandDress = {}

type Scene = { kind: string, r: number, count: number }

LandDress.SCENES = {
	meadows_wolfhills = { { kind = "boneHeap", r = 4, count = 9 } },
	meadows_crowfield = {
		{ kind = "brokenFence", r = 9, count = 5 },
		{ kind = "carcass", r = 4, count = 6 },
		{ kind = "sheaves", r = 4, count = 5 },
	},
	meadows_wetmeads = {
		{ kind = "reeds", r = 4, count = 9 },
		{ kind = "toadstools", r = 4, count = 7 },
		{ kind = "toadStones", r = 4, count = 5 },
		{ kind = "rooting", r = 5, count = 6 },
		{ kind = "fallenOak", r = 9, count = 5 }, -- willows the floods brought down
		{ kind = "boneHeap", r = 4, count = 3 },
	},
} :: { [string]: { Scene } }

LandDress.EDGE = 20 -- studs inside the ground's rectangle
LandDress.GAP = 4 -- studs past a scene's own radius to a road, water or a pack's loop
LandDress.APART = 45 -- studs between two scenes
LandDress.SLOPE = 0.3

local function segDist(px: number, pz: number, a: { number }, b: { number }): number
	local dx, dz = b[1] - a[1], b[2] - a[2]
	local t = math.clamp(((px - a[1]) * dx + (pz - a[2]) * dz) / math.max(1e-6, dx * dx + dz * dz), 0, 1)
	return math.sqrt((px - a[1] - dx * t) ^ 2 + (pz - a[2] - dz * t) ^ 2)
end

-- Adds the scenes of the land's grounds to its Builds.
function LandDress.all(K: LandKit.Kit, own: AreaTypes.MapAreas)
	local L, T = K.L, K.L.T
	local map = L.land.map
	local offset = assert(WorldLayout.offset(map), map)
	local dx, dz = L.land.x - offset.x, L.land.z - offset.z
	local placed: { { number } } = {}
	local taken = #K.clear -- (the scenes add none: what grows there is low, Logic/LowCover)
	for _, area in own.areas do
		local routes = GroundSpawns.packRoutes(Areas.byMap[map], area.id) -- map-relative
		local rng = Rng.new(Rng.seedOf(`dress:{area.id}`))
		local r = area.rect
		local function free(x: number, z: number, reach: number): boolean
			if
				L.isWater(x, z)
				or T.roadDistance(x, z) < reach + LandDress.GAP
				or T.streamDistance(x, z) < reach + LandDress.GAP
				or T.lakeDistance(x, z) < reach + LandDress.GAP
				or L.slope(x, z) > LandDress.SLOPE
			then
				return false
			end
			for i = 1, taken do
				local c = K.clear[i]
				if (x - c[1]) ^ 2 + (z - c[2]) ^ 2 < (c[3] + reach) ^ 2 then
					return false
				end
			end
			for _, c in own.avoid do
				if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (c.r + reach) ^ 2 then
					return false
				end
			end
			for _, p in placed do
				if (x - p[1]) ^ 2 + (z - p[2]) ^ 2 < LandDress.APART ^ 2 then
					return false
				end
			end
			for _, route in routes do
				for i, a in route do
					if segDist(x + dx, z + dz, a, route[i % #route + 1]) < reach + LandDress.GAP then
						return false
					end
				end
			end
			return true
		end
		local list: { Scene } = LandDress.SCENES[area.id] or {}
		for _, scene in list do
			local n = 0
			for _ = 1, scene.count * 40 do
				if n >= scene.count then
					break
				end
				local x = math.floor(rng:float(r[1] + LandDress.EDGE, r[3] - LandDress.EDGE))
				local z = math.floor(rng:float(r[2] + LandDress.EDGE, r[4] - LandDress.EDGE))
				local yaw = rng:int(0, 359)
				if free(x, z, scene.r) then
					n += 1
					table.insert(placed, { x, z })
					local b = WorldKit.build(K.ctx, `Ground_{scene.kind}_{area.id}_{n}`, "ground", x, z, yaw)
					local draw = (GroundProps :: any)[scene.kind]
					draw(b, function(lx: number, lz: number): number
						return WorldKit.gy(K.ctx, b, lx, lz)
					end, n)
					table.insert(K.out, b)
				end
			end
		end
	end
end

return LandDress

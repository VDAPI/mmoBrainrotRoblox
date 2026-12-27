--!strict
--!native
--!optimize 2
-- Ground height of the starting city (S21): one pure function shared by the terrain writer (server), the house
-- generator, NPC placement and the Lune tests. It matches the Python reference in docs/miasto/tools/plan.py
-- (tests/fixtures/cityHeights.luau holds reference values).
--
-- Layers, in order: base (gentle noise inside the walls, rolling fields outside), plateaus (max; "soft" edges
-- fall off over `blend` studs, "wall"/"cliff" edges are sharp; outside the walls every edge is soft), the moat
-- (outside only), ramps (override: the road height at the nearest point of the ramp polyline), the ground of the
-- whole Blender buildings (2026-12-16, Logic/TownModels) and the river
-- (together `planHeight`), then the level pads of the ordinary houses (2026-10-31, Logic/LotPads).
-- Open world S1: after the moat, the cuttings of the walked ways out of the open gates (Logic/TownWays).
-- Open world S1 (Data/WorldLayout): outside the walls the walked passes from the city's gates (Logic/PassTerrain,
-- Wolf Gorge from the north-west gate) take over the ground near their corridors, after the moat and before the ramps.

local Farmland = require("./Farmland")
local KitSeat = require("./KitSeat")
local LotPads = require("./LotPads")
local PassTerrain = require("./PassTerrain")
local TerrainLayers = require("./TerrainLayers")
local Town = require("../Data/Town")
local TownGeom = require("./TownGeom")
local TownModels = require("./TownModels")
local TownWays = require("./TownWays")
local TownTypes = require("../Data/Town/Types")
local Lands = require("../Data/Lands")

local TownTerrain = {}

local city = Town.city
local T = city.terrain

local smoothstep = TerrainLayers.smoothstep

-- Open world S1: the passes over the city's outside ground.
local PASSES: { PassTerrain.Pass } = PassTerrain.forMap("city")
local NO_PASSES: { PassTerrain.Pass } = {}
TownTerrain.WALL_FOOT = 0.3 -- R15 audit: how much a plateau's fall-off sinks at the outer wall's foot (plan)
TownTerrain.PASS_WALL_CLEAR = 20 -- the passes keep off the walls' foot (studs), then fade in over another 40

-- Weight of the city's own ground against a pass at a point outside the walls `dWall` studs from them (0 at the wall).
local function passMask(dWall: number): number
	return smoothstep((dWall - TownTerrain.PASS_WALL_CLEAR) / 40)
end

-- Smooth deterministic noise from sines, about 0..1 (S26: shared with the Meadows in Logic/TerrainLayers).
TownTerrain.noise = TerrainLayers.sineNoise

-- 2026-12-24 (the client's "Script timeout" on entering the world): how far (x, z) is from a point list's bounding box,
-- a lower bound of its distance to the points' lines. The layers below skip a plateau, a ramp or the lake that is
-- farther than its own reach; the heights are the same to the last bit (tests/townterrain.spec.luau).
type Bounds = { x0: number, z0: number, x1: number, z1: number }
local function boundsOf(pts: { { number } }): Bounds
	local b = { x0 = math.huge, z0 = math.huge, x1 = -math.huge, z1 = -math.huge }
	for _, p in pts do
		b.x0, b.x1 = math.min(b.x0, p[1]), math.max(b.x1, p[1])
		b.z0, b.z1 = math.min(b.z0, p[2]), math.max(b.z1, p[2])
	end
	return b
end
local function past(b: Bounds, x: number, z: number): number
	return math.max(b.x0 - x, x - b.x1, b.z0 - z, z - b.z1)
end
local PLATEAU_BOUNDS: { Bounds } = {}
for i, plateau in T.plateaus do
	PLATEAU_BOUNDS[i] = boundsOf(plateau.poly :: any)
end
local RAMP_BOUNDS: { Bounds } = {}
for i, ramp in T.ramps do
	RAMP_BOUNDS[i] = boundsOf(ramp.pts :: any)
end

-- Road height and ramp at (x, z) when the point lies on a ramp band (nearest ramp wins), else nil.
function TownTerrain.rampAt(x: number, z: number): (number?, any)
	local bestD, bestY, bestRamp = math.huge, nil :: number?, nil :: any
	for r, ramp in T.ramps do
		if past(RAMP_BOUNDS[r], x, z) > ramp.w / 2 then
			continue
		end
		local pts = ramp.pts
		for i = 1, #pts - 1 do
			local a, b = pts[i], pts[i + 1]
			local d, t = TownGeom.segDist(a[1], a[2], b[1], b[2], x, z)
			if d <= ramp.w / 2 and d < bestD then
				bestD, bestY, bestRamp = d, a[3] + (b[3] - a[3]) * t, ramp
			end
		end
	end
	return bestY, bestRamp
end

-- R06 (plan B): the water. `e` = studs past the nearest water edge (negative in the water), `r` = the depth ratio
-- (0 deep .. 1 at the edge, more outside) over the channels (polylines with a width) and the pond (an ellipse round the
-- Mage's Rock, depth ratio over `lakeDepth` studs from its shore). The Python reference: plan.py water_metrics.
local RIVER = T.river
local LAKE: { { number } } = (RIVER.lake or {}) :: any
local ROCK: { { number } } = (RIVER.rock or {}) :: any
local CHANNELS: { { pts: { { number } }, w: number } } = (
	RIVER.channels or { { pts = RIVER.pts, w = RIVER.width } }
) :: any
local LAKE_BOUNDS = boundsOf(LAKE)
local CHANNEL_BOUNDS: { Bounds } = {}
for i, ch in CHANNELS do
	CHANNEL_BOUNDS[i] = boundsOf(ch.pts)
end
-- `reach` (optional): the caller only needs values with e below it (or r below 1): a water farther away is left out.
function TownTerrain.water(x: number, z: number, reach: number?): (number, number)
	local e, r = math.huge, math.huge
	for i, ch in CHANNELS do
		if reach and past(CHANNEL_BOUNDS[i], x, z) > ch.w / 2 + reach then
			continue
		end
		local d = TownGeom.lineDist(ch.pts, x, z)
		local half = ch.w / 2
		e = math.min(e, d - half)
		r = math.min(r, d / half)
	end
	if #LAKE > 0 and not (reach and past(LAKE_BOUNDS, x, z) > reach) then
		local inLake = TownGeom.inPoly(LAKE, x, z)
		local inRock = #ROCK > 0 and TownGeom.inPoly(ROCK, x, z)
		local el
		if inLake and not inRock then
			el =
				-math.min(TownGeom.edgeDist(LAKE, x, z), if #ROCK > 0 then TownGeom.edgeDist(ROCK, x, z) else math.huge)
		elseif inRock then
			el = TownGeom.edgeDist(ROCK, x, z)
		else
			el = TownGeom.edgeDist(LAKE, x, z)
		end
		e = math.min(e, el)
		r = math.min(r, math.max(0, 1 + el / (RIVER.lakeDepth :: number)))
	end
	return e, r
end

function TownTerrain.insideWalls(x: number, z: number): boolean
	return TownGeom.inPoly(city.wall, x, z)
end

-- The plan's ground height (map-relative y) at x/z, without the house pads, whether the pads may raise it (not a
-- ramp's road, not the river and its banks) and whether a prop's spot must keep it (a ramp's road, the moat:
-- Logic/LotPads).
-- Open world S1: the cuttings of the walked ways (Logic/TownWays), off until their start heights are measured below.
local CUTS = TownWays.active
local MOAT_CLEAR = T.moat.center + T.moat.half
local cutsReady = false

-- Owner 2026-12-17 (farmland round the city): with the open world the city's south edge meets Mill Vale's fields
-- (Data/Lands), so the outer rim does not rise there: the ground swells only OPEN_SOUTH_RISE studs towards the seam
-- (the fields run on over it). Owner 2026-12-17 ("Szepczące Łąki all round the city"): every side the open world
-- borders opens the same way: west (Owcze Pastwiska), north (Podgórze; the northern ridge sinks, below) and
-- east (the Meadows' square, whose west edge is this square's east edge, Data/WorldLayout, its rim open there).
-- `on` false (tests): the rim on every side.
TownTerrain.OPEN_SOUTH_RISE = 5
-- ... and the northern ridge (Data/Town plateau "ridge", y 55 behind the north wall) sinks to a low green swell, so
-- the wall walk looks out over Podgórze to Duskwood's mountains; the river's slot and the Wolf Gorge's cutting (now
-- Logic/TownWays', the way's seamY) go through it as before.
TownTerrain.OPEN_RIDGE_Y = 18
TownTerrain.OPEN_RIDGE_BLEND = 90
export type Sides = { north: boolean, south: boolean, east: boolean, west: boolean }
local function openSides(on: boolean?): Sides
	local layout = if on == nil then true else on
	local h = city.size / 2 + 4
	return {
		north = layout and Lands.at(0, -h, layout) ~= nil,
		south = layout and Lands.at(0, h, layout) ~= nil,
		west = layout and Lands.at(-h, 0, layout) ~= nil,
		east = layout,
	}
end
local OPEN_SIDES = openSides()
TownTerrain.openSides = openSides
TownTerrain.southOpen = function(on: boolean?): boolean
	return openSides(on).south
end

-- How far towards a shut side's edge (x, z) lies: max(|x|, |z|) over the sides the rim still closes (-inf when the
-- open world opens all four); the forest band and the rim's rise grow with it.
local function shutEdge(x: number, z: number, sides: Sides): number
	local e = -math.huge
	if not sides.east then
		e = math.max(e, x)
	end
	if not sides.west then
		e = math.max(e, -x)
	end
	if not sides.south then
		e = math.max(e, z)
	end
	if not sides.north then
		e = math.max(e, -z)
	end
	return e
end
TownTerrain.shutEdge = shutEdge

-- The outer rim's rise at (x, z) outside the walls (map-relative studs).
local function rimRise(x: number, z: number, sides: Sides): number
	local o = T.outside
	local r = math.max(0, shutEdge(x, z, sides) - o.riseFrom) * o.rise
	local open = 0
	for _, c in
		{
			if sides.east then x else -math.huge,
			if sides.west then -x else -math.huge,
			if sides.south then z else -math.huge,
			if sides.north then -z else -math.huge,
		}
	do
		open = math.max(open, smoothstep((c - o.riseFrom) / 80))
	end
	return math.max(r, open * TownTerrain.OPEN_SOUTH_RISE)
end

local function plan(
	x: number,
	z: number,
	noRamps: boolean?,
	passes: { PassTerrain.Pass }?,
	open: Sides?
): (number, boolean, boolean)
	local h = 0
	local free = true
	local wet = false
	local inside = TownGeom.inPoly(city.wall, x, z)
	-- (only the ground outside the walls reads the distance to them)
	local dWall = if inside then 0 else TownGeom.edgeDist(city.wall, x, z)
	if not inside then
		local o = T.outside
		local rise = rimRise(x, z, open or OPEN_SIDES)
		local hills = o.base + o.amp * TownTerrain.noise(x / o.scale, z / o.scale, o.seed) + rise
		h = math.max(h, smoothstep(dWall / o.fade) * hills)
	else
		local n = T.insideNoise
		h = math.max(h, (n.base or 0) + n.amp * TownTerrain.noise(x / n.scale, z / n.scale, n.seed))
	end
	local northOpen = (open or OPEN_SIDES).north
	-- R15 audit (2026-12-22): outside, a plateau's fall-off sinks by up to WALL_FOOT at the wall's foot (gone 20 out,
	-- where the moat has passed): the castle hill's bank stood 25-28 high before a wall topped at 30 (plan.py height_at)
	local foot = if inside then 1 else 1 - TownTerrain.WALL_FOOT * (1 - smoothstep(dWall / 20))
	for i, plateau in T.plateaus do
		local blend = if inside then plateau.blend else math.max(plateau.blend, T.outside.fade)
		local py = plateau.y
		if northOpen and plateau.id == "ridge" then
			py = TownTerrain.OPEN_RIDGE_Y
			blend = math.max(blend, TownTerrain.OPEN_RIDGE_BLEND)
		end
		if past(PLATEAU_BOUNDS[i], x, z) > blend then
			continue
		end
		local d = if TownGeom.inPoly(plateau.poly, x, z) then 0 else TownGeom.edgeDist(plateau.poly, x, z)
		if d <= 0 then
			h = math.max(h, py)
		elseif d < blend then
			h = math.max(h, py * (1 - smoothstep(d / blend)) * foot)
		end
	end
	if not inside then
		local m = 1 - smoothstep(math.abs(dWall - T.moat.center) / T.moat.half)
		h += (T.moat.bed - h) * m
		if cutsReady then
			for _, cut in CUTS do
				local y, w = TownWays.apply(cut, x, z, h, dWall, MOAT_CLEAR)
				if w > 0 then
					h = y
					if w > 0.5 then
						free = false
					end
				end
			end
		end
		local over = passes or PASSES
		if #over > 0 then
			h = (PassTerrain.overlay(over, x, z, h, passMask(dWall)))
		end
	end
	if not noRamps then
		local rampY = TownTerrain.rampAt(x, z)
		if rampY then
			h = rampY
			free = false
			wet = true
		end
	end
	-- 2026-12-16: a whole Blender building's ground (Logic/TownModels: its grid, blended into the plan around it)
	local modelY, inGrid = TownModels.ground(x, z, h)
	if modelY then
		h = modelY
		if inGrid then
			free = false
		end
	end
	local river = T.river
	local e, ratio = TownTerrain.water(x, z, river.bank)
	local brim = river.water + 0.5
	if ratio < 1 then
		h = river.bed + (brim - river.bed) * ratio ^ 4
		free = false
		-- R06: the water inside the walls too (the quays: a lamp's spot by a quay never fills the channel)
		wet = true
	elseif e < river.bank then
		local t = smoothstep(e / river.bank)
		h = math.min(h, brim + (h - brim) * t)
		free = false
	end
	return h, free, wet or (not inside and h < river.water - 1)
end

-- The floor of each cutting rises from the plan's ground where it takes the ground fully (Logic/TownWays.FADE_TO).
for _, cut in CUTS do
	local px, pz = TownWays.pointAt(cut, cut.s1)
	cut.y0 = (plan(px, pz))
end
cutsReady = #CUTS > 0

-- The plan's ground (the Python reference, docs/miasto/tools/plan.py): no house pads. `noRamps` skips the ramp layer.
function TownTerrain.planHeight(x: number, z: number, noRamps: boolean?): number
	return (plan(x, z, noRamps))
end

-- Open world S1: the plan's ground with the open world's passes over it (the same as `planHeight` now that the one
-- world is the only layout; kept for the tests and tools).
-- (and its edges open onto the lands and the Meadows, owner 2026-12-17)
local OPEN_PASSES = PassTerrain.forMap("city", true)
local OPEN_ALL = openSides(true)
function TownTerrain.openHeight(x: number, z: number): number
	return (plan(x, z, nil, OPEN_PASSES, OPEN_ALL))
end

-- The bases of the city's small props that stand on the ground (each { x, z, radius }): the street lamps' posts, the
-- wells and the farmyards' wells (Logic/TownGen/Structures, Props, Outside seat them with Logic/KitSeat).
function TownTerrain.propBases(): { { number } }
	local out: { { number } } = {}
	for _, l in city.lamps do
		-- miasto R19: a ramp lantern is the fire on its ramp's post, nothing on the ground
		if l.kind ~= "rampLantern" then
			table.insert(out, { l.x, l.z, KitSeat.LAMP })
		end
	end
	for _, p in city.wells do
		table.insert(out, { p[1], p[2], KitSeat.WELL })
	end
	-- miasto R10: the fillers' 12 x 12 ground patches (Logic/TownGen/Fillers)
	local fillers: { TownTypes.Filler } = city.fillers or {}
	for _, f in fillers do
		table.insert(out, { f.x, f.z, KitSeat.FILL })
	end
	for _, f in city.outside.farms do
		-- the farmyard's well, 6 studs in front of its middle (Logic/TownGen/Outside)
		local r = math.rad(f.rot)
		table.insert(out, { f.x + math.sin(r) * 6, f.z + math.cos(r) * 6, KitSeat.WELL })
	end
	-- owner 2026-12-17: the wells of the farmland's hamlets (on their green's middle) and farmsteads (Logic/FarmBuild)
	for _, site in Farmland.sites("city") do
		local r = math.rad(site.rot)
		local d = if site.kind == "hamlet" then 0 else 6
		table.insert(out, { site.x + math.sin(r) * d, site.z + math.cos(r) * d, KitSeat.WELL })
	end
	return out
end

-- The level pads of the city's ordinary houses and the level spots of its small props on uneven ground
-- (Logic/LotPads), built on first use.
local pads: LotPads.Pads? = nil
function TownTerrain.pads(): LotPads.Pads
	local built = pads
	if not built then
		local made = LotPads.new(city.lots, TownTerrain.planHeight)
		LotPads.addSpots(made, TownTerrain.propBases(), function(x: number, z: number): number
			local h, free, wet = plan(x, z)
			return LotPads.at(made, x, z, h, free, wet)
		end, function(x: number, z: number): boolean
			local _, _, wet = plan(x, z)
			return wet
		end, T.river.water + 0.5)
		built = made
		pads = made
	end
	return built :: LotPads.Pads
end

-- Ground height (map-relative y) at x/z: the plan with the house pads and the props' spots (a ramp's road and the
-- river keep their height outside the houses). `noRamps` skips the ramp layer (used to fit ramp ends).
function TownTerrain.heightAt(x: number, z: number, noRamps: boolean?): number
	local h, free, wet = plan(x, z, noRamps)
	return LotPads.at(TownTerrain.pads(), x, z, h, free, wet)
end

-- Open world S1: `heightAt` without the passes (Logic/PassGap blends the strip past the city's square from it).
function TownTerrain.baseHeight(x: number, z: number): number
	local h, free, wet = plan(x, z, nil, NO_PASSES)
	return LotPads.at(TownTerrain.pads(), x, z, h, free, wet)
end

-- Open world S1: the map-relative top of a terrain block (World/TerrainWriter `topOf`) where a pass's walls and
-- mountains stand over the writer's fixed top; nil when no pass touches the city (the writer keeps its top).
TownTerrain.blockTop = if #PASSES > 0
	then function(x0: number, z0: number, side: number): number
		local top = -math.huge
		for i = 0, side, 16 do
			for k = 0, side, 16 do
				top = math.max(top, TownTerrain.heightAt(x0 + i, z0 + k))
			end
		end
		return math.ceil((top + 12) / 4) * 4
	end
	else nil

-- 2026-12-16: the footprint (w along local X, d along local Z) of a piece of the Rynek's furniture (Data/Town plaza;
-- Logic/TownGen/Props plaza builds it to these sizes)
local PLAZA_SIZE: { [string]: { number } } = {
	planter = { 6, 6 }, -- miasto R21: with the bench round it
	bench = { 6.8, 3.2 },
	Cart = { 10.5, 4.4 },
	Barrels = { 6, 4.4 },
	Crates = { 5.7, 3.5 },
}
function TownTerrain.plazaSize(kind: string): (number, number)
	local s = PLAZA_SIZE[kind] or { 4, 4 }
	return s[1], s[2]
end

-- Open walkable ground for placing a character (S21): inside the walls, not in the river, not inside a house,
-- special building or stall footprint (with `margin` studs around it). Used to validate a saved logout position
-- (an old position may now be inside a building) and admin teleports.
function TownTerrain.isOpen(x: number, z: number, margin: number?): boolean
	local m = margin or 1.5
	if not TownGeom.inPoly(city.wall, x, z) or TownGeom.edgeDist(city.wall, x, z) < 8 then
		return false
	end
	-- (the ground without the props' spots: the street lamps are placed with this, Logic/TownLamps)
	local h, free = plan(x, z)
	if LotPads.at(TownTerrain.pads(), x, z, h, free, true) < T.river.water + 0.5 then
		return false
	end
	-- 2026-12-16: inside a whole Blender building (its walls, terraces and halls are the model's)
	if TownModels.inCore(x, z, m) then
		return false
	end
	local function blocked(cx: number, cz: number, w: number, d: number, rot: number): boolean
		if (x - cx) ^ 2 + (z - cz) ^ 2 > (w + d + 2 * m) ^ 2 then
			return false
		end
		local poly = TownGeom.rect(cx, cz, w, d, rot)
		return TownGeom.inPoly(poly, x, z) or TownGeom.edgeDist(poly, x, z) < m
	end
	for _, lot in city.lots do
		if blocked(lot.x, lot.z, lot.w, lot.d, lot.rot) then
			return false
		end
	end
	for _, sp in city.specials do
		if sp.kind ~= "arena" and blocked(sp.x, sp.z, sp.w, sp.d, sp.rot) then
			return false
		end
	end
	for _, st in city.stalls do
		if blocked(st.x, st.z, 10, 5, st.rot) then
			return false
		end
	end
	-- R06 follow-up: the market props round the stalls
	for _, mp in city.market do
		if blocked(mp.x, mp.z, mp.w, mp.d, mp.rot) then
			return false
		end
	end
	-- 2026-12-16: the Rynek's furniture
	for _, p in (city.plaza or {}) :: { any } do
		local w, d = TownTerrain.plazaSize(p.kind)
		if blocked(p.x, p.z, w, d, p.rot) then
			return false
		end
	end
	return true
end

-- Surface materials (S21) ---------------------------------------------------------------------------------------
-- Material names (Enum.Material) by surface. The writer maps them to Enum values once; tests check the table.

TownTerrain.WATER_LEVEL = T.river.water
TownTerrain.VOXEL = 4
-- Lawns, fields and verges: LeafyGrass, never Grass. Roblox grows its waist-high decoration grass on Grass only
-- (Terrain.Decoration, no script can switch it off), and the owner wants a tidy city with clear streets and roads.
-- The city's look tints LeafyGrass like the old grass (Data/MapLooks city `terrainColors`).
TownTerrain.LAWN = "LeafyGrass"
local LAWN = TownTerrain.LAWN

local GARDEN_MATERIAL: { [string]: string } = {
	orchard = LAWN,
	vegetables = "Ground",
	vineyard = "Ground",
	formal = LAWN,
	yard = "Ground",
	backGarden = LAWN,
	paddock = "Mud",
	herbs = "Ground",
	trainingYard = "Sand",
	meadow = LAWN,
	pasture = LAWN,
}
local STREET_MATERIAL: { [string]: string } = { main = "Cobblestone", lane = "Pavement", alley = "Ground" }
local STEEP = math.tan(math.rad(40))

TownTerrain.MATERIALS = {
	"LeafyGrass",
	"Ground",
	"Mud",
	"Rock",
	"Sand",
	"Cobblestone",
	"Pavement",
	"Limestone",
	"Water",
	"Air",
}

type Box = { x1: number, z1: number, x2: number, z2: number }
type Shape = { box: Box, poly: { { number } }?, pts: { { number } }?, half: number, value: string }

local function boxOf(pts: { { number } }, pad: number): Box
	local b = { x1 = math.huge, z1 = math.huge, x2 = -math.huge, z2 = -math.huge }
	for _, p in pts do
		b.x1, b.z1 = math.min(b.x1, p[1] - pad), math.min(b.z1, p[2] - pad)
		b.x2, b.z2 = math.max(b.x2, p[1] + pad), math.max(b.z2, p[2] + pad)
	end
	return b
end

local function inBox(b: Box, x: number, z: number): boolean
	return x >= b.x1 and x <= b.x2 and z >= b.z1 and z <= b.z2
end

local function polys(list: { any }, value: (any) -> string): { Shape }
	local out: { Shape } = {}
	for _, item in list do
		table.insert(out, { box = boxOf(item.poly, 0), poly = item.poly, half = 0, value = value(item) })
	end
	return out
end

local function lines(list: { any }, value: (any) -> string): { Shape }
	local out: { Shape } = {}
	for _, item in list do
		local pts = item.pts
		table.insert(out, { box = boxOf(pts, item.w / 2), pts = pts, half = item.w / 2, value = value(item) })
	end
	return out
end

local function hit(shapes: { Shape }, x: number, z: number): string?
	for _, shape in shapes do
		if inBox(shape.box, x, z) then
			if shape.poly then
				if TownGeom.inPoly(shape.poly, x, z) then
					return shape.value
				end
			elseif shape.pts and TownGeom.lineDist(shape.pts, x, z) <= shape.half then
				return shape.value
			end
		end
	end
	return nil
end

-- 2026-12-16: the Rynek's paving in three tones, before the squares
local PAVING: { Shape } = {}
for _, v in (city.paving or {}) :: { any } do
	local poly, pts, w = v.poly, v.pts, v.w
	if poly then
		table.insert(PAVING, { box = boxOf(poly, 0), poly = poly, half = 0, value = v.mat })
	elseif pts and w then
		table.insert(PAVING, { box = boxOf(pts, w / 2), pts = pts, half = w / 2, value = v.mat })
	end
end
local SQUARES = polys(city.squares, function(q)
	return q.mat
end)
local STREETS = lines(city.streets, function(s)
	return STREET_MATERIAL[s.kind] or "Pavement"
end)
local GARDENS = polys(city.gardens, function(g)
	return GARDEN_MATERIAL[g.kind] or LAWN
end)
-- owner 2026-12-17: the farmland round the walls (Data/Farmland: ploughed earth, the stubble's straw) per layout
local PAINT = Farmland.paint("city")
-- (open world S1: with the roads along the cuttings, Logic/TownWays)
local roadList: { any } = table.clone(city.outside.roads)
for _, road in TownWays.roads(CUTS) do
	table.insert(roadList, road)
end
local ROADS = lines(roadList, function()
	return "Ground"
end)
-- miasto R37 (2026-12-25, the critic: the city's cobbles stopped at the gate): each road's first studs beyond the wall
-- are paved too, a little wider than the dirt road they pass into
local WAY_OUT, WAY_FADE = 42, 18
-- R40 (the critic: "the paving smears out under the player's feet", "no sign of use"): the last `WAY_FADE` studs lose
-- their stones in patches, and further in some are missing (beaten earth), off the gate itself
local FADES: { { x: number, z: number, ux: number, uz: number } } = {}
local function wornAt(x: number, z: number): boolean
	for _, f in FADES do
		local d = math.sqrt((x - f.x) ^ 2 + (z - f.z) ^ 2)
		if d < WAY_OUT + WAY_FADE + 6 then
			local over = math.clamp((d - WAY_OUT) / WAY_FADE, 0, 1)
			-- the patches are longer the way the wagons go
			local along, across = (x - f.x) * f.ux + (z - f.z) * f.uz, (z - f.z) * f.ux - (x - f.x) * f.uz
			local n = TerrainLayers.hash(along // 9, across // 3.5, 40)
			return d > 20 and n > 0.85 - over * 0.75
		end
	end
	return false
end
local WAYS_OUT: { Shape } = {}
local VERGES: { Shape } = {}
TownTerrain.waysOut = {} :: { { pts: { { number } }, w: number } } -- Logic/TownEdges lines them, past the last stones
for _, road in city.outside.roads :: { any } do
	local line: { { number } } = road.pts
	local half = road.w / 2 + 1
	local function first(left: number): { { number } }
		local pts: { { number } } = { line[1] }
		for k = 2, #line do
			local a, b = line[k - 1], line[k]
			local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			local t = math.min(1, left / len)
			table.insert(pts, { a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t })
			left -= len
			if left <= 0 then
				break
			end
		end
		return pts
	end
	local pts, beside = first(WAY_OUT + WAY_FADE), first(WAY_OUT + WAY_FADE + 10)
	local far = pts[#pts]
	local ux, uz = far[1] - line[1][1], far[2] - line[1][2]
	local len = math.sqrt(ux * ux + uz * uz)
	table.insert(FADES, { x = line[1][1], z = line[1][2], ux = ux / len, uz = uz / len })
	table.insert(WAYS_OUT, { box = boxOf(pts, half), pts = pts, half = half, value = "Cobblestone" })
	table.insert(VERGES, { box = boxOf(beside, half + 3.5), pts = beside, half = half + 3.5, value = "Ground" })
	table.insert(TownTerrain.waysOut, { pts = first(WAY_OUT + WAY_FADE + 34), w = half * 2 })
end
local CEMETERY: { Shape } = { { box = boxOf(city.cemetery, 0), poly = city.cemetery, half = 0, value = LAWN } }

-- W28: the Ristalle's square (sand + stands) plus `margin` studs around it. The colosseum stands on its own stone
-- foundation there (Logic/TownGen/Specials arena); the ground around it is paved, so no grass, tufts or flowers grow
-- through its floor or against its walls (DecorController skips the whole square with ARENA_MARGIN).
local ARENA_CORNER = 98 -- |x| + |z| at its cut corners
TownTerrain.ARENA_MARGIN = 4 -- the nearest gardens start 4.8 studs off the stands
function TownTerrain.inArena(x: number, z: number, margin: number?): boolean
	local a = city.arena
	local r = a.half + a.stands + (margin or 0)
	return math.abs(x - a.x) <= r and math.abs(z - a.z) <= r
end

-- Surface material at (x, z) for ground height `h` and slope `slope` (rise per stud; 0 when unknown).
-- First match wins: river bed, arena sand (W28: its forecourt paved), squares, ramps, streets, river banks, steep ground (rock), gardens,
-- cemetery, then the base: lawn inside the walls; moat, roads, fields and forest outside (no Grass anywhere: LAWN).
-- `open` (nil = the running place): the open world's farmland and south edge (owner 2026-12-17), for the tools.
function TownTerrain.materialAt(
	x: number,
	z: number,
	h: number,
	slope: number,
	passes: { PassTerrain.Pass }?,
	open: boolean?
): string
	local river = T.river
	if h < river.water then
		return "Mud"
	end
	local over = passes or PASSES
	if #over > 0 and PassTerrain.touches(over, x, z) and not TownGeom.inPoly(city.wall, x, z) then
		local mat = PassTerrain.materialOver(over, x, z, h, slope, passMask(TownGeom.edgeDist(city.wall, x, z)))
		if mat then
			return mat
		end
	end
	local arena = city.arena
	if math.abs(x - arena.x) <= arena.half and math.abs(z - arena.z) <= arena.half then
		return "Sand"
	end
	-- W28: under the colosseum's walls and floor; the building is an octagon, so not at the square's corners (the road
	-- round it is paving in Data/Town/city)
	if
		TownTerrain.inArena(x, z, TownTerrain.ARENA_MARGIN)
		and math.abs(x - arena.x) + math.abs(z - arena.z) <= ARENA_CORNER
	then
		return "Pavement"
	end
	local inside = TownGeom.inPoly(city.wall, x, z)
	if inside then
		local square = hit(PAVING, x, z) or hit(SQUARES, x, z)
		if square then
			return square
		end
		if TownTerrain.rampAt(x, z) then
			return "Cobblestone"
		end
		local street = hit(STREETS, x, z)
		if street then
			return street
		end
	end
	if (TownTerrain.water(x, z)) < river.bank then
		-- the critic, 2026-12-24: the high banks (the mage's isle) were brown slopes; above the wash they are bare rock
		return if slope > STEEP and h > TownTerrain.WATER_LEVEL + 3 then "Rock" else "Mud"
	end
	if slope > STEEP then
		return "Rock"
	end
	if inside then
		-- miasto R31: slabs before the town houses, packed earth round the cottages and workshops
		local apron, lot = LotPads.apron(TownTerrain.pads(), x, z)
		local style = apron and city.lots[lot].style
		local bare = if style == "cottage" or style == "craft" then "Ground" else "Pavement"
		if apron == "front" then
			return bare
		end
		return hit(GARDENS, x, z) or hit(CEMETERY, x, z) or (if apron then bare else LAWN)
	end
	local dWall = TownGeom.edgeDist(city.wall, x, z)
	if math.abs(dWall - T.moat.center) < T.moat.half then
		return "Mud"
	end
	local paved = hit(WAYS_OUT, x, z)
	local road = if paved and wornAt(x, z) then hit(ROADS, x, z) or paved else paved or hit(ROADS, x, z)
	if road then
		return road
	end
	-- R40: beaten earth in patches beside the paving, one 4-stud cell wide
	if TerrainLayers.hash(x // 4, z // 4, 41) > 0.45 and hit(VERGES, x, z) then
		return "Ground"
	end
	local field = if open == nil then PAINT(x, z) else Farmland.paint("city", open)(x, z)
	if field then
		return field
	end
	local edge = shutEdge(x, z, if open == nil then OPEN_SIDES else openSides(open))
	if edge >= city.outside.forestStart then
		return if TownTerrain.noise(x / 17, z / 17, 11) > 0.7 then "Mud" else LAWN
	end
	return LAWN
end

export type Voxels = TerrainLayers.Voxels

local function waterAt(_x: number, _z: number, h: number, _info: any): number?
	return if h < TownTerrain.WATER_LEVEL then TownTerrain.WATER_LEVEL else nil
end

-- (one function for every block: TerrainLayers.voxels takes the columns two blocks share by it)
local function sampleOf(x: number, z: number): (number, any)
	return TownTerrain.heightAt(x, z), nil
end
local function paintOf(x: number, z: number, h: number, slope: number, _info: any): string
	return TownTerrain.materialAt(x, z, h, slope)
end

-- Voxel block for Terrain:WriteVoxels (resolution 4): nx * ny * nz cells, cell [i][j][k] covers
-- x0 + 4(i-1) .. x0 + 4i, yBottom + 4(j-1) .. yBottom + 4j, z0 + 4(k-1) .. z0 + 4k (map-relative studs).
-- Ground fills each cell up to the height at its centre column; cells under the river/moat level are water.
-- Material names are strings (see TownTerrain.MATERIALS); the writer converts them to Enum.Material.
function TownTerrain.voxels(
	x0: number,
	z0: number,
	nx: number,
	nz: number,
	yBottom: number,
	ny: number,
	palette: TerrainLayers.Palette?
): Voxels
	return TerrainLayers.voxels(sampleOf, paintOf, waterAt, x0, z0, nx, nz, yBottom, ny, palette)
end

return TownTerrain

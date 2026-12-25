--!strict
-- Wybrzeże Mgieł generator (docs/zespol/swiat/PLAN.md §2 v3; plan data in Data/Areas/coast, Data/Terrain/coast), like
-- Logic/FrostpeakGen but small: one module, Builds out. Pure and deterministic: the server builds the "shell" level of
-- every Build, each client the "detail" and "fine" near its camera from the same list (Logic/WorldGen).
--
--   * Port Mgieł's placeholder (until the Blender port, Data/WorldModels `port_mists`, is imported; the model's
--     `replacesBuilds` drop these then): the stone quay with the promenade on piles, three piers, a row of houses on the
--     land behind the quay, two moored ships and one in the roads, crates, barrels, lanterns, the captain's voyage board;
--   * the lighthouse on the cape (procedural: a red-and-white tower with a warm lamp, the coast's landmark);
--   * placeholders of the R10 sites (keep the site names: the Blender models replace them later): `crabCove` (rocks,
--     rock pools, nets on posts, crab pots, driftwood) and `smugglerWreck` (a hull on its side in the surf, a broken
--     mast, the smugglers' crates and barrels);
--   * the trakt's milestone cairn, the stone bridge of the cove road over the river (Logic/WorldGen/Structures),
--     rocks on the shore, boulders at the foot of the free edge, the seaside pines last (Logic/WorldGen/Flora).
-- Also: the gathering nodes (the coast's fishing spots of Data/Fish: the bay and the deep water), the map sketch.
-- Parts: a few hundred shell parts besides the trees (tests/coast.spec keeps the budget, Data/Maps maxParts).

local AreaSpawns = require("./AreaSpawns")
local Areas = require("../Data/Areas/coast")
local FishingSpots = require("./FishingSpots")
local Flora = require("./WorldGen/Flora")
local Houses = require("./TownGen/Houses")
local Kit = require("./WorldGen/Kit")
local KitSeat = require("./KitSeat")
local LowCover = require("./LowCover")
local Maps = require("../Data/Maps")
local Palette = require("./TownGen/Palette")
local RegionTerrain = require("./RegionTerrain")
local RimScree = require("./WorldGen/RimScree")
local Rng = require("./Rng")
local Shapes = require("../Data/Terrain")
local Steps = require("./Steps")
local Structures = require("./WorldGen/Structures")
local WorldModels = require("./WorldModels")

local o = Kit.o

local CoastGen = {}

export type Build = Kit.Build
export type Life = Kit.Life
export type NodePlacement = { kind: string, x: number, z: number }

local SHAPE = Shapes.byMap.coast
local SEA = SHAPE.lakeLevel

-- Swatches of the coast
local WET_WOOD = { c = "#4A4038", m = "WoodPlanks" }
local DECK = { c = "#8A6240", m = "WoodPlanks" }
local PILE = { c = "#5E4A3A", m = "Wood" }
local QUAY = { c = "#8E8C88", m = "Slate" }
local PAVING = { c = "#77746E", m = "Cobblestone" }
local HULL = { c = "#5A3D28", m = "WoodPlanks" }
local HULL_DARK = { c = "#43301F", m = "WoodPlanks" }
local SAIL = { c = "#DCD0B2", m = "Fabric" }
local NET = { c = "#56625A", m = "Fabric" }
local SHORE_ROCK = { c = "#5C6168", m = "Slate" }
local WHITE = { c = "#E6E2D6", m = "Plaster" }
local RED = { c = "#8C3A2A", m = "Plaster" }
local LAMP = "#FFD58A"

type Clear = { x: number, z: number, r: number }

type Env = {
	ctx: Kit.Ctx,
	T: RegionTerrain.Terrain,
	sites: { [string]: any },
	clearings: { Clear },
}

local cache: { Build }? = nil
local treeCache: { Flora.TreeInfo } = {}
local env: Env? = nil

local function envOf(): Env
	if not env then
		local T = assert(RegionTerrain.get("coast"), "coast terrain")
		env = {
			ctx = Kit.new("coast", T.height),
			T = T,
			sites = assert(Areas.sites, "coast sites"),
			clearings = {},
		}
	end
	return env :: Env
end

local function clear(e: Env, x: number, z: number, r: number)
	table.insert(e.clearings, { x = x, z = z, r = r })
end

local function isClear(e: Env, x: number, z: number, extra: number): boolean
	for _, c in e.clearings do
		local r = c.r + extra
		if (x - c.x) ^ 2 + (z - c.z) ^ 2 < r * r then
			return false
		end
	end
	return true
end

-- A barrel (cylinder standing) or a crate at a local point of a Build, on the frame's floor `y`.
local function barrel(b: Build, x: number, y: number, z: number)
	b.bp:beginProp("prop:barrel", x, y, z, 1, "detail")
	b.bp:add("cyl", 2.2, 1.8, 1.8, x, y + 1.1, z, 0, 0, 90, o(Palette.planks[2], "detail"))
	b.bp:endKit()
end

local function crate(b: Build, x: number, y: number, z: number, s: number?)
	local k = s or 2
	b.bp:beginProp("prop:crate", x, y, z, k / 2, "detail")
	b.bp:box(k, k, k, x, y + k / 2, z, o(Palette.planks[1], "detail"))
	b.bp:endKit()
end

-- A ship's hull along local z at (x, z) of a Build (floor `y` = the water): hull, deck, mast, a furled or set sail.
local function ship(b: Build, x: number, y: number, z: number, length: number, set: boolean)
	local bp = b.bp
	local w = length * 0.28
	bp:box(w, 4, length, x, y + 0.6, z, o(HULL, "shell", { q = false }))
	bp:box(w * 0.7, 2.6, length * 0.2, x, y + 0.2, z - length * 0.58, o(HULL_DARK, "detail")) -- the bow
	bp:box(w - 0.4, 0.3, length - 1, x, y + 2.7, z, o(DECK, "detail"))
	bp:box(w * 0.9, 2, length * 0.22, x, y + 3.8, z + length * 0.36, o(HULL_DARK, "detail")) -- the stern cabin
	bp:add("cyl", 18, 0.7, 0.7, x, y + 11.5, z - 1, 0, 0, 90, o(Palette.timber[1], "detail"))
	if set then
		bp:box(0.2, 9, w * 1.6, x, y + 12, z - 1, o(SAIL, "detail", { col = false }))
	else
		bp:add("cyl", w * 1.4, 0.8, 0.8, x, y + 9, z - 1, 0, 90, 0, o(SAIL, "detail", { col = false }))
	end
end

-- Port Mgieł's placeholder ---------------------------------------------------------------------------------------

-- The port's frame is the model's (Data/WorldModels port_mists): origin on the water at the main pier's root, local
-- z = the art's y (the land at -z, the sea at +z), y 0 = the water, the decks and the land at 3.
local function port(e: Env, out: { Build })
	local s = e.sites.port
	local ctx = e.ctx
	clear(e, s.x, s.z - 70, 80)
	clear(e, s.x, s.z, 70)
	local DZ = 3
	-- the quay: the stone face and the promenade on piles along it
	local quay = Kit.buildAt("PortQuay", "port", s.x, SEA, s.z, 0)
	quay.bp:box(218, 5, 4, 3, DZ - 2.5, -41, o(QUAY, "shell"))
	quay.bp:box(218, 0.4, 10, 3, DZ + 0.1, -48, o(PAVING, "detail", { col = false }))
	quay.bp:box(150, 1, 7, 3, DZ - 0.5, -36.5, o(DECK, "shell"))
	for x = -70, 76, 12 do
		quay.bp:add("cyl", 6, 0.9, 0.9, x, DZ - 3.5, -33.5, 0, 0, 90, o(PILE, "detail"))
	end
	for _, x in { -60, -20, 24, 64 } do
		Kit.lantern(quay.bp, x, DZ, -44, LAMP, 7)
	end
	-- the captain's voyage board by the main pier (the islands over the sea: "Wkrótce")
	quay.bp:box(4, 2.6, 0.3, -14, DZ + 3, -46, o(Palette.planks[3], "detail"))
	quay.bp:box(0.3, 4, 0.3, -15.8, DZ + 2, -46, o(Palette.timber[1], "detail"))
	quay.bp:box(0.3, 4, 0.3, -12.2, DZ + 2, -46, o(Palette.timber[1], "detail"))
	for i, p in { { -30, -44 }, { -28, -45.5 }, { 30, -45 }, { 33, -44 }, { 46, -46 } } do
		if i % 2 == 0 then
			crate(quay, p[1], DZ, p[2])
		else
			barrel(quay, p[1], DZ, p[2])
		end
	end
	table.insert(out, quay)
	Kit.rect(ctx, "building", s.x + 3, s.z - 41, 218, 4, 0)
	-- the piers (where the model's stand: Blender x turns to -x at rot 0): A east, B the main one with its head, C west
	local piers = Kit.buildAt("PortPiers", "port", s.x, SEA, s.z, 0)
	for _, pier in { { 18.5, -33, 15, 5 }, { 0, -33, 34, 6 }, { -61, -33, 30, 6 } } do
		local x, z0, z1, w = pier[1], pier[2], pier[3], pier[4]
		piers.bp:box(w, 1, z1 - z0, x, DZ - 0.5, (z0 + z1) / 2, o(DECK, "shell"))
		for z = z0 + 6, z1, 10 do
			for _, side in { -1, 1 } do
				piers.bp:add("cyl", 7, 0.8, 0.8, x + side * (w / 2 - 0.4), DZ - 4, z, 0, 0, 90, o(PILE, "detail"))
			end
		end
		Kit.line(ctx, "path", { s.x + x, s.z + z0, s.x + x, s.z + z1 }, w)
	end
	piers.bp:box(12, 1, 9, 1, DZ - 0.5, 38.5, o(DECK, "shell")) -- B's head (the fishing spots over the bay)
	piers.bp:box(12, 1, 7, -61, DZ - 0.5, 33.5, o(DECK, "shell")) -- C's head
	Kit.lantern(piers.bp, 4, DZ, 40, LAMP, 6)
	table.insert(out, piers)
	-- the ships: two moored at the piers, one in the roads
	local ships = Kit.buildAt("PortShips", "port", s.x, SEA, s.z, 0)
	ship(ships, -11, 0, 8, 26, false)
	ship(ships, -49, 0, 4, 22, false)
	ship(ships, 40, 0, 58, 28, true)
	table.insert(out, ships)
	-- the houses on the land behind the quay (the city generator's cottages, fronts to the quay)
	for i, h in { { -82, 220, 11, 9 }, { -48, 216, 10, 8 }, { 42, 216, 10, 8 }, { 80, 220, 12, 9 } } do
		local name = `PortHouse_{i}`
		local bp, at = Houses.build({
			id = name,
			kind = if i == 4 then "craft" else "cottage",
			style = if i == 4 then "craft" else "cottage",
			x = s.x + h[1],
			z = h[2],
			w = h[3],
			d = h[4],
			rot = 180,
			floors = 1,
			seed = Kit.seed(name, h[1], h[2]),
		}, e.T.height)
		table.insert(out, { name = name, bp = bp, at = at, tag = "port" })
		Kit.rect(ctx, "building", s.x + h[1], h[2], h[3], h[4], 0)
	end
end

-- The lighthouse on the cape -------------------------------------------------------------------------------------

-- R11: the site is the lighthouse model's origin over its own cape (Data/WorldModels cape_lighthouse); the placeholder
-- stands this far north of it on the terrain's rock table, its door south-west to the path from the wreck
local LIGHTHOUSE_BACK = 42

local function lighthouse(e: Env, out: { Build })
	local s = e.sites.lighthouse
	local x, z = s.x, s.z - LIGHTHOUSE_BACK
	clear(e, x, z, 18)
	local b = Kit.build(e.ctx, "Lighthouse", "landmark", x, z, 225)
	local bp = b.bp
	bp:add("cyl", 4, 12, 12, 0, 1.4, 0, 0, 0, 90, o(Kit.stone, "shell"))
	local y = 3.4
	for i = 1, 4 do
		local r = 9.2 - i * 0.9
		bp:add("cyl", 6, r, r, 0, y + 3, 0, 0, 0, 90, o(if i % 2 == 1 then WHITE else RED, "shell"))
		y += 6
	end
	bp:add("cyl", 0.6, 7.6, 7.6, 0, y + 0.3, 0, 0, 0, 90, o(Kit.darkStone, "detail")) -- the gallery
	bp:add("cyl", 3.6, 4.2, 4.2, 0, y + 2.4, 0, 0, 0, 90, {
		c = LAMP,
		m = "Neon",
		lod = "shell",
		col = false,
		tag = "lamp",
		jitter = 0,
		fxColor = LAMP,
	})
	bp:add("ball", 5.2, 3.2, 5.2, 0, y + 4.6, 0, 0, 0, 0, o(RED, "detail"))
	bp:light(0, y + 2.4, 0, "#FFC773", 60, 2, "lamp")
	bp:box(2.4, 3.6, 0.4, 0, 5, -5.6, o(Palette.door[1], "detail")) -- the door towards the path
	table.insert(out, b)
	Kit.circle(e.ctx, "building", x, z, 6)
end

-- The R10 sites' placeholders ------------------------------------------------------------------------------------

-- the cove's placeholder: this far north of the site (the model's origin on the water) on the beach
local COVE_BACK = 30

local function crabCove(e: Env, out: { Build })
	-- R10: the site is the model's origin on the water at the shore line; the placeholder stands on the beach behind
	local s = e.sites.crabCove
	local x, z = s.x, s.z - COVE_BACK
	clear(e, x, z, 20)
	local b = Kit.build(e.ctx, "crabCove", "camp", x, z, s.rot)
	local bp = b.bp
	local rng = Rng.new(8801)
	for i = 1, 6 do
		local a = i * 1.05
		local lx, lz = math.cos(a) * 12, math.sin(a) * 10
		Kit.rock(bp, lx, Kit.gy(e.ctx, b, lx, lz) - 0.4, lz, rng:float(2.5, 4.5), SHORE_ROCK, "shell")
	end
	-- nets drying on posts, crab pots, driftwood
	for _, x in { -5, 0, 5 } do
		bp:box(0.4, 4, 0.4, x, Kit.gy(e.ctx, b, x, -4) + 2, -4, o(Palette.timber[1], "detail", { col = false }))
	end
	bp:box(10, 3, 0.15, 0, Kit.gy(e.ctx, b, 0, -4) + 2.4, -4, o(NET, "detail", { col = false }))
	for i, p in { { 3, 4 }, { 6, 2 }, { -4, 5 } } do
		bp:box(
			1.6,
			1.2,
			1.6,
			p[1],
			Kit.gy(e.ctx, b, p[1], p[2]) + 0.6,
			p[2],
			o(if i == 2 then NET else WET_WOOD, "detail")
		)
	end
	bp:add("cyl", 9, 0.9, 0.9, -8, Kit.gy(e.ctx, b, -8, 2) + 0.4, 2, 0, 30, 0, o(Kit.deadBark, "detail"))
	table.insert(out, b)
	Kit.circle(e.ctx, "building", x, z, 6)
end

local function smugglerWreck(e: Env, out: { Build })
	local s = e.sites.smugglerWreck
	clear(e, s.x, s.z, 26)
	local b = Kit.buildAt("smugglerWreck", "camp", s.x, SEA, s.z, s.rot)
	local bp = b.bp
	-- the hull on its side, half in the sand and the surf
	bp:rbox(9, 7, 32, 0, 1.5, 0, 0, 0, 28, o(HULL, "shell"))
	bp:rbox(7, 5, 6, 0, 1, -18, 0, 0, 28, o(HULL_DARK, "detail"))
	bp:rbox(0.4, 6, 28, 3.6, 3.8, 0, 0, 0, 28, o(DECK, "detail"))
	-- the broken mast in the sand, a torn sail
	bp:beam(-2, 4, -2, -14, 0.6, 10, 0.8, o(Palette.timber[1], "detail"))
	bp:rbox(0.15, 5, 7, -9, 2, 6, 0, 40, 70, o(SAIL, "detail", { col = false }))
	-- the smugglers' cargo on the dry sand north of the hull
	for i, p in { { -8, -8 }, { -10, -12 }, { -6, -13 }, { -12, -6 }, { -9, -16 } } do
		local y = Kit.gy(e.ctx, b, p[1], p[2])
		if i % 2 == 0 then
			barrel(b, p[1], y, p[2])
		else
			crate(b, p[1], y, p[2], 2.4)
		end
	end
	Kit.lantern(bp, -14, Kit.gy(e.ctx, b, -14, -10), -10, LAMP, 5)
	table.insert(out, b)
	Kit.rect(e.ctx, "building", s.x, s.z, 9, 32, s.rot)
end

local function cairn(e: Env, out: { Build })
	local s = e.sites.traktCairn
	clear(e, s.x, s.z, 6)
	local b = Kit.build(e.ctx, "TraktCairn", "landmark", s.x, s.z, s.rot)
	local y = 0
	for i, r in { 2.6, 2.1, 1.6, 1.1 } do
		b.bp:rbox(r * 1.6, 1.2, r * 1.4, 0, y + 0.6, 0, 0, i * 37, 0, o(Kit.stone, "shell"))
		y += 1.1
	end
	b.bp:box(0.3, 2.2, 0.3, 0, y + 1, 0, o(Palette.timber[1], "detail", { col = false }))
	b.bp:box(1.6, 0.7, 0.1, 0.6, y + 1.8, 0, o({ c = "#3E5A7A", m = "Fabric" }, "detail", { col = false }))
	table.insert(out, b)
end

-- Rocks on the shore (the cove, the headland, the cape and the beach), shell lumps collide.
local ROCKS: { [string]: number } = { cove = 10, headland = 8, cape = 8, shore = 10, wreck = 4 }

local function rocks(e: Env, out: { Build })
	local rng = Rng.new(8802)
	local placed: { [string]: number } = {}
	local tries = 0
	local T = e.T
	while tries < 5000 do
		tries += 1
		Steps.pause()
		local x, z = rng:float(-700, 700), rng:float(-100, 520)
		local theme = T.themeAt(x, z)
		local want = ROCKS[theme]
		local h = T.height(x, z)
		if
			want
			and (placed[theme] or 0) < want
			and T.inside(x, z, 8)
			and isClear(e, x, z, 4)
			and not T.isWater(x, z)
			and h < SEA + 6
			and T.slope(x, z, 3) < 0.8
			and T.roadDistance(x, z) > 6
			and T.streamDistance(x, z) > 6
		then
			placed[theme] = (placed[theme] or 0) + 1
			local b = Kit.build(e.ctx, `Rocks_{theme}_{placed[theme]}`, "rocks", x, z, rng:float(0, 360))
			local size = rng:float(2.5, 5.5)
			Kit.rock(b.bp, 0, -0.3, 0, size, SHORE_ROCK, "shell")
			clear(e, x, z, size)
			table.insert(out, b)
		end
	end
end

local function terrainSketch(e: Env)
	local ctx = e.ctx
	local areas = Areas
	for _, st in (areas.streams or {}) :: { any } do
		Kit.line(ctx, "water", st.points, 24)
	end
	for _, road in areas.roads do
		Kit.line(ctx, "path", road.points, road.width)
	end
end

-- Every Build of the coast in a fixed order (cached; identical on the server and every client).
local function makeAll(): { Build }
	local e = envOf()
	table.clear(e.ctx.life)
	table.clear(e.ctx.sketch)
	table.clear(e.clearings)
	terrainSketch(e)
	-- data clearings: respawn points, crossings, monster groups, the walked way's canyon
	for _, r in SHAPE.respawns do
		clear(e, r.x, r.z, 10)
	end
	for _, c in e.T.crossings() do
		clear(e, c.x, c.z, c.span / 2 + 8)
	end
	local map = Maps.get("coast")
	for _, g in AreaSpawns.region(Areas, if map then map.size else { x = 1504, z = 1504 }) do
		clear(e, g.position.x, g.position.z, 9)
	end
	clear(e, (Areas.sites :: any).watchpost.x, (Areas.sites :: any).watchpost.z, 26) -- the wagon stop (Data/Outposts coast_port)
	-- R10: no tree, rock or prop in the world models' clearings (the wreck, the cove; Logic/WorldModels.clearings)
	for _, c in WorldModels.clearings("coast") do
		clear(e, c[1], c[2], c[3])
	end
	local out: { Build } = {}
	port(e, out)
	lighthouse(e, out)
	crabCove(e, out)
	smugglerWreck(e, out)
	cairn(e, out)
	Structures.bridges(e.ctx, e.T :: any, out)
	for _, b in out do
		if b.tag == "bridge" then
			Kit.circle(e.ctx, "bridge", b.at.x, b.at.z, 6)
		end
	end
	rocks(e, out)
	for _, b in
		RimScree.place(e.ctx, e.T :: any, {
			seed = 8803,
			count = 40,
			swatch = function(_theme: string): Kit.Swatch
				return SHORE_ROCK
			end,
			clear = function(x: number, z: number, r: number): boolean
				return isClear(e, x, z, r) and not e.T.isWater(x, z)
			end,
			placed = function(x: number, z: number, r: number)
				clear(e, x, z, r)
			end,
		})
	do
		table.insert(out, b :: any)
	end
	local tiles, trees = Flora.forest({
		id = "coast",
		ctx = e.ctx,
		ground = e.T :: any,
		rules = SHAPE.flora,
		default = SHAPE.defaultTheme,
		seed = 8804,
		half = 752,
		outer = e.T.HALF,
		rimTrees = SHAPE.rimTrees,
		clear = function(x: number, z: number, extra: number): boolean
			return isClear(e, x, z, extra) and not e.T.isWater(x, z) and e.T.height(x, z) > SEA + 1.5
		end,
	})
	for _, b in tiles do
		table.insert(out, b :: any)
	end
	KitSeat.prune(out, e.T.height, trees)
	LowCover.dropLoose("coast", out, trees) -- 2026-12-25: the tall plants whose tree went
	Kit.lifeOfMarks(e.ctx, out)
	treeCache = trees
	cache = out
	return out
end

-- (Logic/Steps: a paced build makes them in short steps)
local allOnce = Steps.job(makeAll)
function CoastGen.all(): { Build }
	return cache or allOnce()
end

function CoastGen.trees(): { Flora.TreeInfo }
	CoastGen.all()
	return treeCache
end

function CoastGen.life(): { Life }
	CoastGen.all()
	return envOf().ctx.life
end

function CoastGen.sketch(): { { [string]: any } }
	CoastGen.all()
	return envOf().ctx.sketch
end

-- Horizontal reach of a Build from its `at` point.
function CoastGen.radius(build: Build): number
	local r = 0
	for _, piece in build.bp.pieces do
		local p, size = piece.p, piece.size
		r = math.max(r, math.sqrt(p[1] * p[1] + p[3] * p[3]) + math.max(size[1], size[2], size[3]) / 2)
	end
	return r
end

-- Parts per level of detail over all Builds.
function CoastGen.counts(): { shell: number, detail: number, fine: number, builds: number, lights: number }
	local c = { shell = 0, detail = 0, fine = 0, builds = 0, lights = 0 }
	for _, b in CoastGen.all() do
		c.builds += 1
		c.lights += #b.bp.lights
		for _, piece in b.bp.pieces do
			c[piece.lod] += 1
		end
	end
	return c
end

-- The coast's fishing spots (Data/Fish coast_bay, coast_deep; PLAN §12: the lighthouse rocks and by the wreck, the
-- bay at the river's mouth and the crab cove), each the nearest good spot to its wish point.
-- R11 `model`: the wish stands for a world model's own spots (Data/WorldModels `fishing`) and is skipped while that
-- model stands (the lighthouse's jetty head, Data/WorldModels cape_lighthouse).
local FISHING: { { kind: string, x: number, z: number, model: string? } } = {
	{ kind = "fishing_coast_bay", x = -300, z = 160 }, -- west of the river's mouth
	{ kind = "fishing_coast_bay", x = -470, z = 130 }, -- the crab cove's beach
	{ kind = "fishing_coast_deep", x = 470, z = 440, model = "cape_lighthouse" }, -- the rocks under the lighthouse
	{ kind = "fishing_coast_deep", x = 310, z = 321 }, -- the beach east of the wreck (its hull stands at 373, 354)
}

local nodeCache: { NodePlacement }? = nil

function CoastGen.fishingSpots(): { NodePlacement }
	local e = envOf()
	local builds = CoastGen.all()
	local out: { NodePlacement } = {}
	local standing: { [string]: boolean } = {}
	for _, s in WorldModels.fishingSpots("coast") do
		standing[s.id] = true
	end
	for _, wish in FISHING do
		if wish.model and standing[wish.model] then
			continue
		end
		local spot = FishingSpots.find(e.T :: any, builds, wish.x, wish.z, 40)
		if spot then
			table.insert(out, { kind = wish.kind, x = spot.x, z = spot.z })
		end
	end
	-- Port Mgieł's piers (Data/WorldModels port_mists: pier B's end, pier C's head; on the deck with the model); R11: the
	-- lighthouse's jetty head (cape_lighthouse)
	for _, s in WorldModels.fishingSpots("coast") do
		table.insert(out, { kind = s.kind, x = s.x, z = s.z })
	end
	return out
end

-- Gathering node placements: the fishing spots (the coast has no ores or herbs of its own yet).
function CoastGen.nodes(): { NodePlacement }
	if nodeCache then
		return nodeCache
	end
	local out = CoastGen.fishingSpots()
	nodeCache = out
	return out
end

-- The generation's terrain and clearings (tests).
function CoastGen.env(): Env
	CoastGen.all()
	return envOf()
end

return CoastGen

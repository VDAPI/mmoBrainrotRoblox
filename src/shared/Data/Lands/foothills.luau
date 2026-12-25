--!strict
-- Podgórze (the Foothills): the Meadows' land north of the city (Data/Lands; owner 2026-12-17 "Szepczące Łąki should
-- be all around the city ... e.g. the river suddenly ends halfway"). Land-relative studs (x east, z south): world =
-- local + (0, -788), so the land's rectangle x -600..600, z -188..188 is world x -600..600, z -976..-600; its south
-- edge is the city's north edge (the city's ridge, y about 55, with the river's slot at x -148 and the Wolf Gorge's
-- cut at x -566), its north edge Duskwood's south rim, its east edge the Meadows' north-west mountains, its west edge
-- Owcze Pastwiska (Data/Lands sheepdowns).
--
--   * The river (PLAN §13): a brook comes off Duskwood's rim in a cleft, falls as the White Cascade into a pool at the
--     foot of the mountains, and runs south-west through the meadow in a gentle valley into the city's ridge, where
--     its slot leads it to Wodna Brama (the city's river channel starts at the land's south edge, water y 0 both).
--   * The Wolf Gorge's road (Data/WorldWays wilczy_wawoz, points 6-10): out of the cut through the city's ridge, over
--     the meadow west of the river to the canyon in Duskwood's rim (a canyon of this land's rim too).
--   * The valley road: from the Shepherds' Road of Owcze Pastwiska over the Wolf Gorge's road, across the river on a
--     timber bridge to the hamlet of Kamionka (cottages and fields, Data/Farmland) and on to the charcoal burner's hut
--     under the eastern mountains; a path from the road to the pool under the cascade.
--   * The north-east corner stays mountain: the rock over the smugglers' tunnel (Data/Terrain/Tunnels: its passage
--     runs under local x 520..600, z -190..-70; tests/lands.spec checks the cover).

local AreaTypes = require("../Areas/Types")
local ShapeTypes = require("../Terrain/Types")

type Site = AreaTypes.Site

local SITES: { [string]: Site } = {
	hamlet = { x = 190, z = -14, rot = 180 }, -- Kamionka: the green with the well, north of the valley road
	burner = { x = 382, z = -44, rot = 250 }, -- the charcoal burner's hut under the eastern mountains
	pool = { x = 40, z = -86, rot = 0 }, -- the pool under the White Cascade
	lookout = { x = 92, z = -52, rot = 300 }, -- a bench on the pool's east bank, facing the cascade
	lynxRock = { x = -300, z = 82, rot = 0 }, -- Rysia Skała: the boulders on the knoll in the western meadow
}

-- Roads (flat point lists, land-relative). 1 the Wolf Gorge's road (from the city's cut past the south edge to the
-- canyon past the north edge; the way's points 6-10), 2 the valley road (from the west edge over road 1 to the hamlet
-- and the burner's hut), 3 the path to the pool.
local ROADS: { AreaTypes.Road } = {
	{
		points = {
			-566,
			200,
			-563,
			150,
			-560,
			108,
			-548,
			60,
			-540,
			18,
			-527,
			-22,
			-514,
			-62,
			-505,
			-110,
			-498,
			-148,
			-492,
			-200,
		},
		width = 16,
		material = "Ground",
	},
	{
		points = {
			-612,
			44,
			-578,
			42,
			-548,
			40,
			-500,
			34,
			-440,
			26,
			-370,
			18,
			-290,
			12,
			-200,
			10,
			-110,
			14,
			-40,
			20,
			30,
			22,
			110,
			24,
			180,
			26,
			262,
			8,
			330,
			-22,
			372,
			-38,
		},
		width = 10,
		material = "Ground",
	},
	{ points = { 70, 23, 80, 0, 88, -26, 92, -46 }, width = 6, material = "Ground" },
}

-- 1 the brook over the cascade (centre only, from the cleft in Duskwood's rim to the lip), 2 the river from the pool
-- under the cascade to the city's channel (past the south edge, world -148, -588)
local STREAMS: { AreaTypes.Stream } = {
	{
		id = "cascadeBrook",
		points = { 64, -200, 58, -172, 50, -146, 44, -126 },
		widths = { 8, 9, 10, 10 },
		bank = 3,
		depth = 1.6,
		into = "fall",
		centreOnly = true,
	},
	{
		id = "river",
		points = {
			36,
			-60,
			24,
			-26,
			0,
			4,
			-40,
			28,
			-88,
			56,
			-122,
			96,
			-140,
			136,
			-147,
			172,
			-148,
			200,
		},
		widths = { 26, 28, 30, 32, 34, 36, 38, 40, 40 },
		bank = 6,
		depth = 4,
		into = "city",
	},
}

local areas: AreaTypes.MapAreas = {
	map = "foothills",
	roads = ROADS,
	lakes = { { x = SITES.pool.x, z = SITES.pool.z, r = 32 } }, -- the pool under the cascade
	-- 170 studs off the strips of Owcze Pastwiska in the south-west corner (tests/fieldwatch.spec)
	avoid = { { x = -560, z = 190, r = 112 }, { x = SITES.lynxRock.x, z = SITES.lynxRock.z, r = 18 } },
	caves = {},
	-- The hunting ground (2026-12-25): the whole meadow between the Wolf Gorge's road and the river. East of the river
	-- lie Kamionka and its fields.
	areas = {
		{
			id = "meadows_foothills",
			nameKey = "area.meadows_foothills",
			lv = { 3, 7 },
			kinds = { "lynx", "boar" },
			mix = { lynx = 0.5, boar = 0.5 },
			rect = { -580, -110, -125, 150 },
			groups = 8,
			arrive = { x = -142, z = 13 }, -- tools/arrivals.luau, less the land's offset
			landmark = { x = SITES.lynxRock.x, z = SITES.lynxRock.z },
			profile = "gold", -- travellers of the gorge road lose their purses here
			decor = "hills",
		},
	},
	streams = STREAMS,
	sites = SITES,
}

-- The free edge (Logic/MapRim): Duskwood's rim on the north (a canyon for the Wolf Gorge's road), the Meadows'
-- mountains on the east; the outline runs past the south (the city) and west (Owcze Pastwiska) edges.
local rim = {
	seed = 91,
	outline = {
		{ -700, 280 },
		{ -700, -128 },
		-- north, under Duskwood's rim
		{ -600, -126 },
		{ -540, -122 },
		{ -440, -128 },
		{ -340, -120 },
		{ -240, -126 },
		{ -140, -120 },
		{ -40, -126 },
		{ 30, -122 },
		{ 110, -124 },
		{ 200, -118 },
		{ 290, -110 },
		{ 360, -96 },
		-- east, under the Meadows' mountains (over the smugglers' tunnel in the corner)
		{ 420, -60 },
		{ 448, 10 },
		{ 460, 80 },
		{ 470, 150 },
		{ 500, 280 },
	},
	canyons = {
		-- the Wolf Gorge's road through the rim to Duskwood's canyon
		{ half = 20, pts = { { -527, -22 }, { -514, -62 }, { -505, -110 }, { -498, -148 }, { -492, -210 } } },
		-- the brook's cleft down to the lip of the cascade
		{ half = 6, pts = { { 64, -200 }, { 58, -172 }, { 50, -146 }, { 46, -130 } } },
	},
	calm = { { 44, -122, 30, 6 } },
	wobble = { amp = 16, scale = 120 },
	foot = { band = 36, h = 6 },
	cliff = { width = 24, h = 30, vary = 8 },
	peaks = { rise = 0.5, max = 36, amp = 10, scale = 110 },
	wall = 7,
}

local shape: ShapeTypes.Shape = {
	map = "foothills",
	seed = 91,
	writer = { bottom = -24, top = 48, margin = 64 },
	rim = rim,
	rimTrees = 30,
	-- the pool and the river stand at y 0, like the city's river at the seam
	lakeLevel = 0,
	lakeDepth = 6,
	lakeShore = 12,
	swell = { amp = 8, scale = 240 },
	detail = { amp = 4, scale = 70 },
	fine = { amp = 1.2, scale = 16 },
	zones = {
		{ rect = { -600, -120, -360, 188 }, blend = 60, amp = 6 }, -- the knolls by the Wolf Gorge's road
		{ rect = { 120, -20, 300, 120 }, blend = 40, amp = 1 }, -- Kamionka
	},
	hills = {
		-- the meadow rises from the river's valley to the city's ridge and to the mountains' foot
		{ x = -300, z = 130, rx = 220, rz = 130, rot = 0, h = 12, flat = 0.35 },
		{ x = 250, z = 140, rx = 230, rz = 120, rot = 0, h = 13, flat = 0.35 },
		{ x = -40, z = 150, rx = 90, rz = 50, rot = 0, h = 10, flat = 0 },
		-- knolls west of the river
		{ x = -380, z = -50, rx = 70, rz = 56, rot = 20, h = 12, flat = 0.2 },
		{ x = -230, z = -60, rx = 64, rz = 48, rot = 0, h = 9, flat = 0 },
		{ x = -440, z = 90, rx = 60, rz = 50, rot = 0, h = 8, flat = 0 },
		-- the hunting ground (2026-12-25): the knoll of Rysia Skała, a swell by the river
		{ x = -300, z = 82, rx = 84, rz = 64, rot = 0, h = 8, flat = 0.2 },
		{ x = -180, z = 90, rx = 46, rz = 56, rot = 0, h = 9, flat = 0.1 },
		-- east of the river: the downs round Kamionka and up to the mountains
		{ x = 300, z = -60, rx = 90, rz = 60, rot = 0, h = 10, flat = 0.1 },
		{ x = 120, z = 90, rx = 70, rz = 50, rot = 0, h = 8, flat = 0 },
		{ x = 400, z = 60, rx = 80, rz = 90, rot = 0, h = 14, flat = 0 },
		-- the north-east corner: the mountain over the smugglers' tunnel
		{ x = 560, z = -130, rx = 110, rz = 110, rot = 0, h = 40, flat = 0.3 },
	},
	ridges = {},
	plateaus = {},
	gorges = {},
	basins = {},
	marshes = {},
	flats = {
		{ x = SITES.hamlet.x, z = SITES.hamlet.z, r = 30, blend = 20 },
		{ x = SITES.burner.x, z = SITES.burner.z, r = 14, blend = 12 },
		{ x = SITES.lookout.x, z = SITES.lookout.z, r = 6, blend = 8 },
	},
	-- the Wolf Gorge's road holds the seam heights: the city's cut at the south edge, Duskwood's canyon at the north
	ramps = {
		{ w = 26, pts = { { -566, 200, 12.6 }, { -565, 188, 12.6 }, { -563, 150, 13 }, { -560, 108 } } },
		{ w = 26, pts = { { -505, -110 }, { -498, -148, 12.8 }, { -494, -188, 12.6 }, { -492, -200, 12.6 } } },
	},
	crossings = {
		{ x = -38, z = 20, kind = "wood" }, -- the valley road over the river
	},
	themes = {
		{ rect = { -600, -188, 600, -90 }, theme = "rocks" },
		{ rect = { 420, -188, 600, 188 }, theme = "rocks" },
		{ rect = { -600, -90, -330, 188 }, theme = "hills" },
		{ rect = { 130, -20, 270, 90 }, theme = "village" },
		{ rect = { -90, -100, 140, -20 }, theme = "wet" },
		{ rect = { 280, -90, 420, 60 }, theme = "woods" },
		{ rect = { -330, -100, -160, 0 }, theme = "woods" }, -- the oak grove west of the river, under the rim
		{ rect = { -150, -110, -40, -60 }, theme = "woods" },
	},
	defaultTheme = "meadow",
	themeJitter = 30,
	patches = {
		{ x = SITES.hamlet.x, z = SITES.hamlet.z, r = 14, material = "Ground" },
		{ x = SITES.burner.x, z = SITES.burner.z, r = 10, material = "Ground" },
	},
	materialRules = {
		-- the rim: beds of stone on the faces, turf on the ledges and in the gullies (bare earth only here and there)
		{ minRim = 1, minSlope = 36, mat = "@strata" },
		{ minRim = 1, minSlope = 26, minNoise = 0.56, mat = "Rock" },
		{ minRim = 1, minSlope = 26, maxNoise = 0.3, mat = "Ground" },
		{ minRim = 1, maxNoise = 0.5, mat = "LeafyGrass" },
		{ minRim = 1, mat = "Grass" },
		{ minSlope = 40, mat = "Rock" },
		{ minSlope = 30, minNoise = 0.5, mat = "Rock" },
		{ theme = "rocks", minSlope = 20, mat = "Rock" },
		{ theme = "hills", minSlope = 18, minNoise = 0.62, mat = "Rock" },
		{ theme = "wet", minNoise = 0.6, mat = "Grass" },
		{ theme = "wet", mat = "LeafyGrass" },
		{ theme = "woods", maxNoise = 0.36, mat = "Grass" },
		{ theme = "woods", mat = "LeafyGrass" },
		{ minNoise = 0.72, mat = "LeafyGrass" },
		{ maxNoise = 0.3, mat = "LeafyGrass" },
		{ mat = "Grass" },
	},
	-- the beds of the cliffs (rule material "@strata"): grey rock, a dark band, a warm one
	strata = { period = 18, base = "Rock", bands = { { "Slate", 0.1, 0.36 }, { "Sandstone", 0.58, 0.8 } } },
	-- 2026-12-25 (laki-wyglad): fewer trees scattered one by one, the groves come from Data/LandGreens
	flora = {
		meadow = {
			spacing = 30,
			dense = 0.14,
			sparse = 0.006,
			clump = 0.56,
			kinds = { gnarledOak = 70, giantOak = 30 },
		},
		hills = {
			spacing = 30,
			dense = 0.112,
			sparse = 0.0045,
			clump = 0.6,
			kinds = { gnarledOak = 60, darkPine = 40 },
		},
		rocks = { spacing = 26, dense = 0.176, sparse = 0.009, clump = 0.5, kinds = { darkPine = 80, gnarledOak = 20 } },
		woods = {
			spacing = 18,
			dense = 0.36,
			sparse = 0.024,
			clump = 0.4,
			kinds = { darkPine = 50, gnarledOak = 35, giantOak = 15 },
		},
		wet = {
			spacing = 26,
			dense = 0.112,
			sparse = 0.009,
			clump = 0.55,
			kinds = { mossWillow = 80, gnarledOak = 20 },
		},
		village = { spacing = 40, dense = 0.05, sparse = 0.01, clump = 0.7, kinds = { gnarledOak = 100 } },
	},
	respawns = {
		{ x = SITES.hamlet.x, z = SITES.hamlet.z + 20, lookX = SITES.hamlet.x, lookZ = SITES.hamlet.z },
	},
}

return table.freeze({
	shape = shape,
	areas = areas,
	sites = SITES,
})

--!strict
-- Owcze Pastwiska (the Sheep Downs): the Meadows' land west of the city (Data/Lands; owner 2026-12-17 "Szepczące Łąki
-- should be all around the city"). Land-relative studs (x east, z south): world = local + (-900, -188), so the land's
-- rectangle x -300..300, z -788..788 is world x -1200..-600, z -976..600; its east edge is the city's west edge (z -600
-- ..600 world; north of it Podgórze, Data/Lands foothills), its north edge Duskwood's south rim, its south edge Mill
-- Vale's north edge (world x -1000..-600) and the free edge west of it.
--
--   * Brama Wilcza (W gate): its way (Data/WorldWays brama_wilcza) crosses the seam at world (-600, 60) = local
--     (300, 248); the Shepherds' Road runs on west to the crossroads under the elm, then south down the downs into
--     Mill Vale (its Wolf Road on to Wilcze Wzgórza and the village), north along the foot of the city's ridge to
--     Podgórze's valley road, west over the Sheep Brook to the shepherds' hamlet Owczarnia and its folds.
--   * The Sheep Brook rises under Duskwood's rim, runs south through the downs and ends in the Sheep Pond.
--   * Pine woods under the mountains in the north, the shepherd's hut on the western hills, open downs elsewhere.

local AreaTypes = require("../Areas/Types")
local ShapeTypes = require("../Terrain/Types")

type Site = AreaTypes.Site

local SITES: { [string]: Site } = {
	crossroads = { x = 176, z = 250, rot = 0 }, -- the elm at the crossroads
	hamlet = { x = -172, z = 268, rot = 270 }, -- Owczarnia: the green with the well (the west road ends at its east side)
	folds = { x = -128, z = 372, rot = 10 }, -- the sheep folds south of the hamlet
	hut = { x = -150, z = -250, rot = 180 }, -- the shepherd's hut on the western hills
	wolfRocks = { x = 60, z = -610, rot = 200 }, -- Wilcze Głazy: the ring of boulders on the northern downs, the wolves' den
}

-- Roads (flat point lists, land-relative). 1 the Shepherds' Road from the seam at Brama Wilcza to the crossroads,
-- 2 south into Mill Vale (past the south edge: its Wolf Road), 3 north to Podgórze (past the east edge: its valley
-- road), 4 west over the brook to Owczarnia, 5 the path up to the shepherd's hut.
local ROADS: { AreaTypes.Road } = {
	{ points = { 312, 248, 300, 248, 260, 250, 220, 250, 176, 250 }, width = 12, material = "Ground" },
	{
		points = { 176, 250, 170, 330, 160, 420, 150, 520, 146, 620, 142, 720, 140, 800 },
		width = 10,
		material = "Ground",
	},
	{
		points = {
			176,
			250,
			170,
			160,
			160,
			60,
			158,
			-40,
			166,
			-140,
			182,
			-240,
			210,
			-340,
			250,
			-440,
			288,
			-520,
			312,
			-544,
		},
		width = 10,
		material = "Ground",
	},
	{ points = { 176, 250, 100, 246, 20, 240, -40, 236, -90, 248, -150, 268 }, width = 8, material = "Ground" },
	{ points = { -150, 268, -170, 160, -176, 40, -170, -80, -160, -180, -151, -236 }, width = 6, material = "Ground" },
}

local STREAMS: { AreaTypes.Stream } = {
	{
		id = "sheepBrook",
		points = {
			-60,
			-700,
			-80,
			-600,
			-90,
			-480,
			-70,
			-360,
			-50,
			-240,
			-60,
			-120,
			-40,
			0,
			-30,
			120,
			-54,
			236,
			-60,
			330,
			-40,
			430,
			-20,
			500,
		},
		widths = { 6, 7, 8, 8, 9, 10, 10, 11, 11, 12, 12, 12 },
		bank = 4,
		depth = 2,
		into = "lake",
	},
}

local areas: AreaTypes.MapAreas = {
	map = "sheepdowns",
	roads = ROADS,
	lakes = { { x = -10, z = 560, r = 66 } }, -- the Sheep Pond
	-- 170 studs off the Shepherds' Road fields (tests/fieldwatch.spec: a leashed monster never reaches the crops)
	avoid = { { x = 200, z = -370, r = 154 }, { x = SITES.wolfRocks.x, z = SITES.wolfRocks.z, r = 18 } },
	caves = {},
	-- The hunting ground (2026-12-25): the wooded north of the downs, from the western cliffs to the city's side. South of
	-- it there is no room: the fields, Owczarnia and the folds leave a strip 60 studs wide under the cliffs.
	areas = {
		{
			id = "meadows_sheepdowns",
			nameKey = "area.meadows_sheepdowns",
			lv = { 2, 6 },
			kinds = { "wolf", "rabbit", "lynx" },
			mix = { wolf = 0.4, rabbit = 0.35, lynx = 0.25 },
			rect = { -235, -725, 288, -405 },
			groups = 8,
			arrive = { x = 29, z = -565 }, -- tools/arrivals.luau, less the land's offset
			landmark = { x = SITES.wolfRocks.x, z = SITES.wolfRocks.z },
			profile = "exp", -- wolf packs after the flocks
			decor = "hills",
		},
	},
	streams = STREAMS,
	sites = SITES,
}

-- The free edge (Logic/MapRim): Duskwood's rim on the north, grassy hills and grey cliffs on the west and the
-- south-west corner (meeting Mill Vale's west cliffs at world x about -940); the outline runs past the east edge (the
-- city, Podgórze) and the south edge where Mill Vale lies.
local rim = {
	seed = 63,
	outline = {
		{ 400, -726 },
		{ 300, -730 },
		{ 200, -724 },
		{ 100, -732 },
		{ 0, -726 },
		{ -100, -720 },
		{ -180, -700 },
		-- west
		{ -232, -620 },
		{ -248, -500 },
		{ -236, -380 },
		{ -252, -250 },
		{ -244, -120 },
		{ -256, 0 },
		{ -240, 120 },
		{ -252, 240 },
		{ -236, 360 },
		{ -246, 480 },
		{ -224, 600 },
		-- south-west corner, round to Mill Vale's west cliffs
		{ -180, 690 },
		{ -110, 760 },
		{ -60, 860 },
		{ 400, 880 },
	},
	canyons = {},
	calm = {},
	wobble = { amp = 18, scale = 130 },
	foot = { band = 44, h = 6 },
	cliff = { width = 30, h = 26, vary = 10 },
	peaks = { rise = 0.4, max = 34, amp = 10, scale = 120 },
	wall = 7,
}

local shape: ShapeTypes.Shape = {
	map = "sheepdowns",
	seed = 63,
	writer = { bottom = -24, top = 48, margin = 64 },
	rim = rim,
	rimTrees = 40,
	lakeLevel = 2,
	lakeDepth = 5,
	lakeShore = 12,
	swell = { amp = 10, scale = 260 },
	detail = { amp = 5, scale = 80 },
	fine = { amp = 1.2, scale = 16 },
	zones = {
		{ rect = { -300, -700, 0, -100 }, blend = 60, amp = 8 }, -- the western hills
		{ rect = { -200, 220, -100, 320 }, blend = 30, amp = 1 }, -- Owczarnia
	},
	hills = {
		-- the downs: long low swells
		{ x = -120, z = -250, rx = 90, rz = 120, rot = 0, h = 16, flat = 0.3 },
		{ x = 40, z = -420, rx = 110, rz = 80, rot = 10, h = 12, flat = 0.1 },
		{ x = 60, z = -100, rx = 90, rz = 110, rot = 0, h = 10, flat = 0.1 },
		{ x = 60, z = 130, rx = 80, rz = 70, rot = 0, h = 8, flat = 0 },
		{ x = -160, z = 120, rx = 70, rz = 80, rot = 0, h = 10, flat = 0 },
		{ x = 60, z = 420, rx = 80, rz = 70, rot = 0, h = 9, flat = 0 },
		{ x = -150, z = 520, rx = 70, rz = 80, rot = 0, h = 11, flat = 0 },
		{ x = 230, z = 520, rx = 60, rz = 90, rot = 0, h = 8, flat = 0 },
		{ x = 240, z = 40, rx = 50, rz = 80, rot = 0, h = 6, flat = 0 },
		{ x = 230, z = -620, rx = 80, rz = 70, rot = 0, h = 12, flat = 0 },
		{ x = -40, z = -600, rx = 70, rz = 60, rot = 0, h = 10, flat = 0 },
		-- the hunting ground (2026-12-25): the tor of Wilcze Głazy, a ridge over the brook's west bank
		{ x = 60, z = -610, rx = 76, rz = 64, rot = 0, h = 12, flat = 0.25 },
		{ x = -165, z = -480, rx = 48, rz = 96, rot = 8, h = 12, flat = 0.15 },
	},
	ridges = {},
	plateaus = {},
	gorges = {},
	basins = {},
	marshes = {},
	flats = {
		{ x = SITES.hamlet.x, z = SITES.hamlet.z, r = 30, blend = 20 },
		{ x = SITES.folds.x, z = SITES.folds.z, r = 26, blend = 16 },
		{ x = SITES.hut.x, z = SITES.hut.z, r = 12, blend = 12 },
		{ x = SITES.crossroads.x, z = SITES.crossroads.z, r = 14, blend = 14 },
	},
	-- the Shepherds' Road holds the seam's height where Brama Wilcza's cutting meets it
	ramps = {
		{ w = 20, pts = { { 312, 248, 10 }, { 300, 248, 10 }, { 270, 249, 9.8 }, { 230, 250 } } },
	},
	crossings = {
		{ x = -52, z = 237, kind = "wood" }, -- the road to Owczarnia over the Sheep Brook
	},
	themes = {
		{ rect = { -300, -788, 300, -560 }, theme = "woods" },
		{ rect = { -300, -560, -60, 120 }, theme = "hills" },
		{ rect = { -220, 220, -60, 320 }, theme = "village" },
		{ rect = { -120, 480, 100, 640 }, theme = "wet" },
		{ rect = { 200, -400, 300, -200 }, theme = "copse" },
		{ rect = { -100, -320, 80, -140 }, theme = "copse" },
		{ rect = { -300, 380, -140, 560 }, theme = "copse" },
	},
	defaultTheme = "meadow",
	themeJitter = 40,
	patches = {
		{ x = SITES.hamlet.x, z = SITES.hamlet.z, r = 14, material = "Ground" },
		{ x = SITES.hut.x, z = SITES.hut.z, r = 9, material = "Ground" },
		{ x = SITES.folds.x, z = SITES.folds.z, r = 16, material = "Ground" },
	},
	materialRules = {
		{ minRim = 1, minSlope = 38, minNoise = 0.56, mat = "Slate" },
		{ minRim = 1, minSlope = 38, mat = "Rock" },
		{ minRim = 1, minSlope = 24, minNoise = 0.5, mat = "Rock" },
		{ minRim = 1, minSlope = 24, mat = "Ground" },
		{ minRim = 1, mat = "LeafyGrass" },
		{ minSlope = 40, mat = "Rock" },
		{ minSlope = 30, minNoise = 0.5, mat = "Rock" },
		{ theme = "hills", minSlope = 18, minNoise = 0.62, mat = "Rock" },
		{ theme = "wet", minNoise = 0.62, mat = "Mud" },
		{ theme = "woods", maxNoise = 0.3, mat = "Ground" },
		{ theme = "woods", mat = "LeafyGrass" },
		{ minNoise = 0.86, mat = "Ground" },
		{ maxNoise = 0.2, mat = "LeafyGrass" },
		{ mat = "Grass" },
	},
	flora = {
		meadow = {
			spacing = 32,
			dense = 0.16,
			sparse = 0.015,
			clump = 0.58,
			kinds = { gnarledOak = 60, giantOak = 40 },
		},
		hills = { spacing = 30, dense = 0.12, sparse = 0.012, clump = 0.6, kinds = { gnarledOak = 50, darkPine = 50 } },
		woods = {
			spacing = 18,
			dense = 0.34,
			sparse = 0.06,
			clump = 0.45,
			kinds = { darkPine = 65, gnarledOak = 25, giantOak = 10 },
		},
		copse = { spacing = 22, dense = 0.36, sparse = 0.06, clump = 0.42, kinds = { gnarledOak = 70, giantOak = 30 } },
		wet = { spacing = 26, dense = 0.16, sparse = 0.03, clump = 0.55, kinds = { mossWillow = 70, gnarledOak = 30 } },
		village = { spacing = 40, dense = 0.05, sparse = 0.01, clump = 0.7, kinds = { gnarledOak = 100 } },
	},
	respawns = {
		{ x = SITES.hamlet.x + 20, z = SITES.hamlet.z, lookX = SITES.hamlet.x, lookZ = SITES.hamlet.z },
	},
}

return table.freeze({
	shape = shape,
	areas = areas,
	sites = SITES,
})

--!strict
-- Owcze Pastwiska (the Sheep Downs): the Meadows' land west of the city (Data/Lands; owner 2026-12-17 "Szepczące Łąki
-- should be all around the city"). Land-relative studs (x east, z south): world = local + (-1048, -188), so the land's
-- rectangle x -448..448, z -788..788 is world x -1496..-600, z -976..600; its east edge is the city's west edge (z -600
-- ..600 world; north of it Podgórze, Data/Lands foothills), its north edge Duskwood's south rim (world x -1376..-600),
-- its south edge Mill Vale's north edge (world x -1000..-600) and the free edge west of it. 2026-12-25: 296 studs wider
-- to the west (centre -900, half side 300 before), for the hunting ground along the whole west side of the city.
--
--   * Brama Wilcza (W gate): its way (Data/WorldWays brama_wilcza) crosses the seam at world (-600, 60) = local
--     (448, 248); the Shepherds' Road runs on west to the crossroads under the elm, then south down the downs into
--     Mill Vale (its Wolf Road on to Wilcze Wzgórza and the village), north along the foot of the city's ridge to
--     Podgórze's valley road, west over the Sheep Brook to the shepherds' hamlet Owczarnia and its folds.
--   * The city's fields lie between the walls and the Shepherds' Road only; west of the road all is pasture.
--   * The Sheep Brook rises under Duskwood's rim, runs south through the downs and ends in the Sheep Pond, where the
--     flocks drink (a path from Owczarnia by the folds).
--   * Pine woods and the wolves' den Wilcze Głazy in the north, the shepherd's hut, the High Folds in the open downs
--     and the Wolf's Lookout, the tor over the flocks, in the west.

local AreaTypes = require("../Areas/Types")
local ShapeTypes = require("../Terrain/Types")

type Site = AreaTypes.Site

local SITES: { [string]: Site } = {
	crossroads = { x = 324, z = 250, rot = 0 }, -- the elm at the crossroads
	hamlet = { x = -24, z = 268, rot = 270 }, -- Owczarnia: the green with the well (the west road ends at its east side)
	folds = { x = 20, z = 372, rot = 10 }, -- the sheep folds south of the hamlet
	hut = { x = -2, z = -250, rot = 180 }, -- the shepherd's hut on the western hills
	wolfRocks = { x = -70, z = -590, rot = 200 }, -- Wilcze Głazy: the ring of boulders on the northern downs, the wolves' den
	highFolds = { x = -230, z = 64, rot = 100 }, -- Wysokie Koszary: the dry-stone fold of the summer pastures, broken into
	wolfLookout = { x = -290, z = 420, rot = 290 }, -- Wilcza Czatownia: the bare tor the wolves watch the flocks from
	watering = { x = 58, z = 548, rot = 270 }, -- the watering place on the Sheep Pond's west shore
}

-- Roads (flat point lists, land-relative). 1 the Shepherds' Road from the seam at Brama Wilcza to the crossroads,
-- 2 south into Mill Vale (past the south edge: its Wolf Road), 3 north to Podgórze (past the east edge: its valley
-- road), 4 west over the brook to Owczarnia, 5 the path up to the shepherd's hut, 6 past the folds to the watering place
-- on the Sheep Pond, 7 over the downs to the High Folds.
local ROADS: { AreaTypes.Road } = {
	{ points = { 460, 248, 448, 248, 408, 250, 368, 250, 324, 250 }, width = 12, material = "Ground" },
	{
		points = { 324, 250, 318, 330, 308, 420, 298, 520, 294, 620, 290, 720, 288, 800 },
		width = 10,
		material = "Ground",
	},
	{
		points = {
			324,
			250,
			318,
			160,
			308,
			60,
			306,
			-40,
			314,
			-140,
			330,
			-240,
			358,
			-340,
			398,
			-440,
			436,
			-520,
			460,
			-544,
		},
		width = 10,
		material = "Ground",
	},
	{ points = { 324, 250, 248, 246, 168, 240, 108, 236, 58, 248, -2, 268 }, width = 8, material = "Ground" },
	{ points = { -2, 268, -22, 160, -28, 40, -22, -80, -12, -180, -3, -236 }, width = 6, material = "Ground" },
	{ points = { -2, 268, -30, 316, -22, 390, 0, 460, 26, 516, 48, 540 }, width = 5, material = "Ground" },
	{ points = { -28, 40, -90, 34, -150, 46, -206, 60 }, width = 5, material = "Ground" },
}

local STREAMS: { AreaTypes.Stream } = {
	{
		id = "sheepBrook",
		points = {
			88,
			-700,
			68,
			-600,
			58,
			-480,
			78,
			-360,
			98,
			-240,
			88,
			-120,
			108,
			0,
			118,
			120,
			94,
			236,
			88,
			330,
			108,
			430,
			128,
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
	lakes = { { x = 138, z = 560, r = 66 } }, -- the Sheep Pond
	-- where the ground's groups never stand: people's places (the lane from the crossroads to Owczarnia too), and 170
	-- studs off every field (tests/fieldwatch.spec: a leashed monster never reaches the crops)
	avoid = {
		{ x = SITES.hamlet.x, z = SITES.hamlet.z, r = 135 },
		{ x = SITES.folds.x, z = SITES.folds.z, r = 62 },
		{ x = 140, z = 240, r = 70 },
		{ x = SITES.hut.x, z = SITES.hut.z, r = 34 },
		{ x = SITES.watering.x, z = SITES.watering.z, r = 26 },
		{ x = SITES.highFolds.x, z = SITES.highFolds.z, r = 30 },
		{ x = SITES.wolfRocks.x, z = SITES.wolfRocks.z, r = 18 },
		{ x = SITES.wolfLookout.x, z = SITES.wolfLookout.z, r = 16 },
	},
	caves = {},
	-- The hunting ground (2026-12-25): the whole west side, from Duskwood's rim down to the south hills, from the western
	-- cliffs to the edge of the peace round the city's fields and the Shepherds' Road.
	areas = {
		{
			id = "meadows_sheepdowns",
			nameKey = "area.meadows_sheepdowns",
			lv = { 2, 6 },
			kinds = { "wolf", "rabbit", "lynx" },
			mix = { wolf = 0.4, rabbit = 0.35, lynx = 0.25 },
			rect = { -370, -715, 172, 735 },
			groups = 18,
			arrive = { x = -28, z = 40 }, -- tools/arrivals.luau, less the land's offset
			landmark = { x = SITES.wolfRocks.x, z = SITES.wolfRocks.z },
			profile = "exp", -- wolf packs after the flocks
			decor = "hills",
		},
	},
	streams = STREAMS,
	sites = SITES,
}

-- The free edge (Logic/MapRim): Duskwood's rim on the north, grassy hills and grey cliffs on the west and along
-- the south as far as Mill Vale's west cliffs (world x about -940); the outline runs past the east edge (the
-- city, Podgórze) and the south edge where Mill Vale lies.
local rim = {
	seed = 63,
	outline = {
		{ 548, -726 },
		{ 448, -730 },
		{ 348, -724 },
		{ 248, -732 },
		{ 148, -726 },
		{ 48, -720 },
		{ -120, -716 },
		{ -220, -726 },
		{ -310, -704 },
		-- west
		{ -368, -640 },
		{ -392, -540 },
		{ -380, -420 },
		{ -398, -290 },
		{ -386, -160 },
		{ -402, -30 },
		{ -384, 100 },
		{ -398, 230 },
		{ -382, 350 },
		{ -396, 480 },
		{ -376, 590 },
		-- the south hills (the free edge) and round to Mill Vale's west cliffs
		{ -322, 680 },
		{ -220, 722 },
		{ -110, 714 },
		{ -20, 720 },
		-- 2026-12-25 (laki-wyglad): round into Mill Vale's west cliffs on one line (world x -962 at z 600): the two cliffs stood 30
		-- studs apart there and the blend of the seam tore the rock between them
		{ 46, 722 },
		{ 78, 740 },
		{ 87, 780 },
		{ 90, 830 },
		{ 92, 880 },
		{ 548, 880 },
	},
	-- 2026-12-25 (laki-wyglad): three blind gullies in the western cliffs, their floors bare earth (`patches`)
	canyons = {
		{ half = 5, pts = { { -376, -300 }, { -412, -312 }, { -440, -336 } } },
		{ half = 5, pts = { { -384, -24 }, { -418, -14 }, { -444, 6 } } },
		{ half = 5, pts = { { -380, 262 }, { -414, 252 }, { -442, 226 } } },
	},
	calm = {},
	-- ... and the wall between them by turns a tall crag and a lower, broken slope
	moods = {
		{ -410, -560, 84, 0.72, 1.5 },
		{ -410, -430, 76, 1.35, 0.85 },
		{ -410, -190, 80, 1.3, 0.85 },
		{ -410, -96, 60, 0.7, 1.5 },
		{ -410, 100, 84, 1.4, 0.8 },
		{ -410, 350, 76, 1.3, 0.85 },
		{ -410, 470, 80, 0.7, 1.5 },
		{ -390, 600, 80, 1.2, 0.9 },
	},
	wobble = { amp = 18, scale = 130 },
	foot = { band = 44, h = 6 },
	cliff = { width = 30, h = 26, vary = 10 },
	peaks = { rise = 0.4, max = 34, amp = 10, scale = 120, terrace = 8 }, -- ledges over the cliffs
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
		{ rect = { -448, -700, 148, -100 }, blend = 60, amp = 8 }, -- the western hills
		{ rect = { -52, 220, 48, 320 }, blend = 30, amp = 1 }, -- Owczarnia
	},
	hills = {
		-- the downs: long low swells
		{ x = 28, z = -250, rx = 90, rz = 120, rot = 0, h = 16, flat = 0.3 },
		{ x = 188, z = -420, rx = 110, rz = 80, rot = 10, h = 12, flat = 0.1 },
		{ x = 208, z = -100, rx = 90, rz = 110, rot = 0, h = 10, flat = 0.1 },
		{ x = 208, z = 130, rx = 80, rz = 70, rot = 0, h = 8, flat = 0 },
		{ x = -12, z = 120, rx = 70, rz = 80, rot = 0, h = 10, flat = 0 },
		{ x = 208, z = 420, rx = 80, rz = 70, rot = 0, h = 9, flat = 0 },
		{ x = -2, z = 520, rx = 70, rz = 80, rot = 0, h = 11, flat = 0 },
		{ x = 378, z = 520, rx = 60, rz = 90, rot = 0, h = 8, flat = 0 },
		{ x = 388, z = 40, rx = 50, rz = 80, rot = 0, h = 6, flat = 0 },
		{ x = 378, z = -620, rx = 80, rz = 70, rot = 0, h = 12, flat = 0 },
		{ x = 108, z = -600, rx = 70, rz = 60, rot = 0, h = 10, flat = 0 },
		-- the hunting ground (2026-12-25): the tor of Wilcze Głazy, a ridge over the brook's west bank
		{ x = -70, z = -590, rx = 76, rz = 64, rot = 0, h = 12, flat = 0.25 },
		{ x = -17, z = -480, rx = 48, rz = 96, rot = 8, h = 12, flat = 0.15 },
		-- the wide western downs: long swells one behind another, the tor of the Wolf's Lookout over them
		{ x = -240, z = -330, rx = 100, rz = 130, rot = 0, h = 13, flat = 0.2 },
		{ x = -290, z = -570, rx = 80, rz = 90, rot = 0, h = 11, flat = 0.1 },
		{ x = -290, z = -70, rx = 80, rz = 100, rot = 0, h = 10, flat = 0.1 },
		{ x = -120, z = 130, rx = 70, rz = 90, rot = 0, h = 8, flat = 0 },
		{ x = -310, z = 220, rx = 74, rz = 80, rot = 0, h = 9, flat = 0.1 },
		{ x = -290, z = 420, rx = 88, rz = 78, rot = 0, h = 19, flat = 0.28 },
		{ x = -150, z = 470, rx = 70, rz = 60, rot = 0, h = 8, flat = 0 },
		{ x = -190, z = 640, rx = 110, rz = 60, rot = 0, h = 9, flat = 0.1 },
		{ x = 20, z = 670, rx = 90, rz = 50, rot = 0, h = 8, flat = 0 },
	},
	ridges = {},
	plateaus = {},
	gorges = {},
	-- Suchy Parów: a dry dell between the downs, open at both ends (it shoals out north and south)
	basins = {
		{ x = -140, z = -170, rx = 34, rz = 150, rot = 12, depth = 9, flat = 0.3 },
	},
	marshes = {},
	flats = {
		{ x = SITES.hamlet.x, z = SITES.hamlet.z, r = 30, blend = 20 },
		{ x = SITES.folds.x, z = SITES.folds.z, r = 26, blend = 16 },
		{ x = SITES.hut.x, z = SITES.hut.z, r = 12, blend = 12 },
		{ x = SITES.highFolds.x, z = SITES.highFolds.z, r = 26, blend = 18 },
		{ x = SITES.crossroads.x, z = SITES.crossroads.z, r = 14, blend = 14 },
	},
	-- the Shepherds' Road holds the seam's height where Brama Wilcza's cutting meets it
	ramps = {
		{ w = 20, pts = { { 460, 248, 10 }, { 448, 248, 10 }, { 418, 249, 9.8 }, { 378, 250 } } },
	},
	crossings = {
		{ x = 96, z = 237, kind = "wood" }, -- the road to Owczarnia over the Sheep Brook
	},
	themes = {
		{ rect = { -448, -788, 448, -560 }, theme = "woods" },
		{ rect = { -448, -560, 88, 120 }, theme = "hills" },
		{ rect = { -72, 220, 88, 320 }, theme = "village" },
		{ rect = { 28, 480, 248, 640 }, theme = "wet" },
		{ rect = { 348, -400, 448, -200 }, theme = "copse" },
		{ rect = { 48, -320, 228, -140 }, theme = "copse" },
		{ rect = { -152, 380, 8, 560 }, theme = "copse" },
		{ rect = { -448, 300, -200, 540 }, theme = "hills" },
		{ rect = { -448, 580, -60, 788 }, theme = "copse" },
	},
	defaultTheme = "meadow",
	themeJitter = 40,
	patches = {
		{ x = SITES.hamlet.x, z = SITES.hamlet.z, r = 14, material = "Ground" },
		{ x = SITES.hut.x, z = SITES.hut.z, r = 9, material = "Ground" },
		-- the gullies' floors
		{ x = -386, z = -303, x2 = -440, z2 = -336, r = 4, material = "Ground" },
		{ x = -394, z = -21, x2 = -444, z2 = 6, r = 4, material = "Ground" },
		{ x = -390, z = 259, x2 = -442, z2 = 226, r = 4, material = "Ground" },
		{ x = SITES.folds.x, z = SITES.folds.z, r = 16, material = "Ground" },
		{ x = SITES.highFolds.x, z = SITES.highFolds.z, r = 18, material = "Ground" },
		{ x = SITES.watering.x, z = SITES.watering.z, r = 17, material = "Mud" }, -- trampled by the flocks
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
		{ theme = "hills", minSlope = 18, minNoise = 0.62, mat = "Rock" },
		{ theme = "wet", minNoise = 0.58, mat = "LeafyGrass" },
		{ theme = "woods", maxNoise = 0.36, mat = "Grass" },
		{ theme = "woods", mat = "LeafyGrass" },
		{ minNoise = 0.74, mat = "LeafyGrass" },
		{ maxNoise = 0.3, mat = "LeafyGrass" },
		{ mat = "Grass" },
	},
	-- the beds of the cliffs (rule material "@strata"): grey rock, a dark band, a warm one
	strata = { period = 18, base = "Rock", bands = { { "Slate", 0.1, 0.36 }, { "Sandstone", 0.58, 0.8 } } },
	-- 2026-12-25 (laki-wyglad): fewer trees scattered one by one, the groves come from Data/LandGreens
	flora = {
		meadow = {
			spacing = 32,
			dense = 0.08,
			sparse = 0.0037,
			clump = 0.58,
			kinds = { gnarledOak = 60, giantOak = 40 },
		},
		hills = { spacing = 30, dense = 0.072, sparse = 0.003, clump = 0.6, kinds = { gnarledOak = 50, darkPine = 50 } },
		woods = {
			spacing = 18,
			dense = 0.255,
			sparse = 0.015,
			clump = 0.45,
			kinds = { darkPine = 65, gnarledOak = 25, giantOak = 10 },
		},
		copse = {
			spacing = 22,
			dense = 0.198,
			sparse = 0.015,
			clump = 0.42,
			kinds = { gnarledOak = 70, giantOak = 30 },
		},
		wet = {
			spacing = 26,
			dense = 0.096,
			sparse = 0.0075,
			clump = 0.55,
			kinds = { mossWillow = 70, gnarledOak = 30 },
		},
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

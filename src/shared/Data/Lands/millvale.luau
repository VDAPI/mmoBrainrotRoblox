--!strict
-- Mill Vale (Dolina Młyńska): the Meadows' land south and south-west of the city (Data/Lands; S4 Szepczące Łąki round
-- the city, docs/zespol/swiat/PLAN.md §13, map v4 `img/v4/okolice_miasta.png`). Land-relative studs (x east, z south):
-- world = local + (-200, 1400), so the land's square x -800..800, z -800..800 is world x -1000..600, z 600..2200; its
-- north edge (local z -800) is the city's south edge, the east edge meets the Meadows (local x 800, z -800..-392).
--
--   * Brama Młyńska (S gate, -62, 458): the Mill Road leaves the city straight south through a cutting in the outer
--     hills (Data/WorldWays `brama_mlynska`, seam y 10 at world z 600), runs down the west bank of the river past a
--     wayside shrine to Wieś Młyńska (no road crosses the river between the city and the village, PLAN §13).
--   * The Wolf Road (owner 2026-12-17: Brama Wilcza's way now runs west into Owcze Pastwiska, Data/Lands sheepdowns,
--     whose Shepherds' Road comes south over the seam at world x -760) climbs to the saddle of Wilcze Wzgórza (stone
--     circle on the south knoll, a wolf den in the rocks); from the saddle a narrow trail climbs to the smugglers' cairn
--     under the west cliffs (the way towards Kryjówka Przemytników, PLAN §2 pass 2), a side road runs down to the
--     village over the Wolf Brook's ford. Both gates' roads meet again at the village: a loop, not two dead ends.
--   * The river leaves the city through Krata Rzeczna (world 128, 462) into a short ravine (`gorges`), turns south-west
--     and runs through Wieś Młyńska past the watermill; the village road east crosses it on a timber bridge by the mill
--     to Krucze Pole (farmstead, scarecrow, haystacks) and on south to the ruined watchtower over the vale's south edge
--     (the road to the coast leaves the watchtower road for the canyon in the south hills, PLAN §2 pass 8); the river widens into Młyński Staw (the fisher's hut and
--     jetty), whose outflow leaves south-east through a cleft in the south hills towards the coast.
--   * West of the village the woodcutter's road into the oak grove; the Wolf Brook (stream 2) falls from the hills and
--     meets the river north of the village (a ford on the side road, a timber bridge on the Mill Road).
-- Shape types: Data/Terrain/Types (read by Logic/RegionTerrain through Logic/LandTerrain); roads, streams, the lake,
-- the sites: Data/Areas/Types. No monster areas yet (`areas` empty): the hunting grounds come with the next round.

local AreaTypes = require("../Areas/Types")
local ShapeTypes = require("../Terrain/Types")

type Site = AreaTypes.Site

-- Buildings and landmarks (land-relative; rot = yaw in degrees, front (-sin rot, -cos rot): 0 north, 90 west).
local SITES: { [string]: Site } = {
	village = { x = -230, z = -290, rot = 0 }, -- Wieś Młyńska: the green with the well
	mill = { x = -92, z = -294, rot = 45 }, -- the watermill on the west bank, its wheel in the river (back, south-east)
	shrine = { x = 46, z = -652, rot = 270 }, -- wayside shrine by the Mill Road, facing the road
	stoneCircle = { x = -610, z = -455, rot = 0 }, -- on the south knoll of Wilcze Wzgórza
	wolfDen = { x = -655, z = -585, rot = 120 }, -- rocks and gnawed bones under the north knoll
	cairn = { x = -700, z = -684, rot = 120 }, -- the smugglers' cairn at the trail's end under the west cliffs
	farm = { x = 410, z = 80, rot = 135 }, -- Krucze Pole farmstead, its door to the road's end
	scarecrow = { x = 330, z = 170, rot = 30 }, -- the field south-west of the farm
	watchtower = { x = 340, z = 552, rot = 180 }, -- ruined watchtower on the south hill
	woodcutter = { x = -572, z = -177, rot = 286 }, -- woodcutter's hut in the oak grove, its door to the road's end
	fisher = { x = -500, z = 252, rot = 293 }, -- fisher's hut on Młyński Staw's north-west shore, door to the road
}

-- Roads (flat point lists, land-relative). 1 Mill Road (from the seam at the S gate's way), 2 Wolf Road (from the seam
-- at the W gate's way), 3 the side road from the saddle to the village, 4 the smugglers' trail, 5 the village road
-- over the bridge to Krucze Pole, 6 on to the watchtower, 7 the woodcutter's road, 8 the fisher's road.
local ROADS: { AreaTypes.Road } = {
	{
		points = { 100, -800, 100, -720, 70, -640, 10, -560, -70, -470, -140, -380, -185, -335, -230, -290 },
		width = 12,
		material = "Ground",
	},
	{
		points = { -560, -812, -560, -760, -556, -700, -548, -640, -530, -590, -515, -550 },
		width = 10,
		material = "Ground",
	},
	{ points = { -515, -550, -500, -470, -440, -400, -360, -340, -230, -290 }, width = 10, material = "Ground" },
	{ points = { -515, -550, -580, -566, -630, -604, -668, -646, -690, -676 }, width = 6, material = "Ground" },
	{ points = { -230, -290, -160, -250, -20, -180, 100, -90, 240, 20, 370, 120 }, width = 10, material = "Ground" },
	{ points = { 370, 120, 390, 250, 380, 400, 340, 540 }, width = 8, material = "Ground" },
	{ points = { -230, -290, -340, -250, -460, -210, -556, -182 }, width = 8, material = "Ground" },
	{ points = { -230, -290, -270, -170, -330, -20, -400, 130, -486, 246 }, width = 8, material = "Ground" },
	-- 9 Nadmorski Trakt (PLAN §2 pass 8, Data/WorldWays nadmorski_trakt): off the watchtower road south past the east
	-- hills and through the canyon in the south hills (`rim.canyons`) over the edge to Wybrzeże Mgieł
	{
		points = { 380, 400, 440, 470, 452, 560, 430, 650, 394, 730, 362, 790, 350, 830 },
		width = 12,
		material = "Ground",
	},
	-- 10 Handlowy Trakt (2026-12-25): from Zbójecki Kanion (Data/Lands/banditlands road 1) onto Nadmorski Trakt
	{ points = { 840, 398, 800, 400, 700, 392, 590, 404, 500, 420, 440, 470 }, width = 12, material = "Ground" },
}

-- 1 the river (from the city's channel at the seam, local 346, -800 = world 146, 600; water y 0 like the city's)
-- into Młyński Staw; 2 the Wolf Brook into the river north of the village; 3 the pond's outflow.
local STREAMS: { AreaTypes.Stream } = {
	{
		id = "river",
		points = {
			346,
			-812,
			336,
			-720,
			310,
			-620,
			260,
			-520,
			180,
			-430,
			70,
			-350,
			-50,
			-280,
			-130,
			-200,
			-200,
			-100,
			-250,
			20,
			-300,
			140,
			-345,
			250,
			-372,
			300,
		},
		widths = { 40, 38, 36, 34, 32, 30, 30, 30, 30, 30, 32, 34, 36 },
		bank = 6,
		depth = 4,
		into = "lake",
	},
	{
		id = "wolfBrook",
		points = { -680, -446, -520, -400, -380, -385, -250, -360, -140, -335, 4, -312 },
		widths = { 6, 8, 9, 10, 11, 12 },
		bank = 4,
		depth = 2,
		into = "stream:1",
	},
	-- 3 the pond's outflow (owner 2026-12-17): from Młyński Staw's south shore down a gorge through the south hills and
	-- out past the land's edge (`into` "edge": its level the pond's, Logic/RegionTerrain; the coast's river gorge runs on
	-- from the seam to the sea, Data/Areas/coast)
	{
		id = "outflow",
		-- (it bends east in the cleft, so the way it goes on is rock from the pond's shore and the gorge's mouth)
		points = {
			-392,
			460,
			-380,
			530,
			-364,
			600,
			-344,
			656,
			-300,
			680,
			-244,
			690,
			-190,
			698,
			-152,
			716,
			-136,
			752,
			-130,
			800,
			-128,
			860,
		},
		widths = { 20, 20, 22, 22, 22, 22, 22, 22, 22, 22, 22 },
		bank = 5,
		depth = 4,
		into = "edge",
	},
}

local areas: AreaTypes.MapAreas = {
	map = "millvale",
	roads = ROADS,
	lakes = { { x = -400, z = 372, r = 104 } }, -- Młyński Staw
	avoid = {},
	caves = {},
	areas = {},
	streams = STREAMS,
	sites = SITES,
}

-- The free edge (Logic/MapRim): grassy ridges with grey cliffs on the west, south and east; the outline runs past the
-- north edge (no rim along the seam with the city: there the ground meets the city's own, Logic/LandTerrain).
local rim = {
	seed = 77,
	outline = {
		{ 900, -900 },
		{ 400, -900 },
		{ 0, -900 },
		{ -400, -900 },
		-- owner 2026-12-17: the north-west is open onto Owcze Pastwiska (Data/Lands sheepdowns, its Shepherds' Road
		-- comes down into the Wolf Road); the west cliffs start at the corner, the cairn under them
		{ -760, -900 },
		{ -762, -800 },
		{ -748, -720 },
		-- west: behind Wilcze Wzgórza, the oak grove and the lake
		{ -742, -620 },
		{ -730, -480 },
		{ -704, -360 },
		{ -742, -240 },
		{ -760, -100 },
		{ -740, 40 },
		{ -750, 200 },
		{ -724, 330 },
		{ -742, 460 },
		{ -700, 620 },
		-- south
		{ -620, 720 },
		{ -480, 760 },
		{ -300, 740 },
		{ -100, 762 },
		{ 100, 744 },
		{ 280, 772 },
		{ 470, 740 },
		-- east: up to the Meadows' south-west corner
		{ 620, 680 },
		{ 690, 580 },
		-- 2026-12-25: open onto Zbójecki Kanion (Data/Lands/banditlands) between z -285 and 535 (the same points there)
		{ 732, 535 },
		{ 800, 535 },
		{ 868, 535 },
		{ 940, 535 },
		{ 940, -285 },
		{ 868, -285 },
		{ 800, -285 },
		{ 732, -285 },
		{ 716, -330 },
		{ 750, -420 },
		{ 740, -560 },
		{ 722, -700 },
		{ 760, -860 },
	},
	-- owner 2026-12-17 (the river never just stops): the pond's outflow leaves through a cleft in the south hills,
	-- towards the coast (PLAN §2: Wybrzeże Mgieł, the river's mouth west of Port Mgieł)
	canyons = {
		-- Nadmorski Trakt's canyon through the south hills to the coast (the coast's own canyon runs on past the seam)
		{ half = 18, pts = { { 440, 640 }, { 412, 700 }, { 382, 760 }, { 358, 820 }, { 350, 880 } } },
		{
			half = 22,
			pts = {
				{ -344, 656 },
				{ -300, 680 },
				{ -244, 690 },
				{ -190, 698 },
				{ -152, 716 },
				{ -136, 752 },
				{ -130, 800 },
				{ -128, 880 },
			},
		},
	},
	-- the smugglers' cairn stands against the cliff
	calm = { { -706, -686, 60, 8 }, { 800, 535, 110 }, { 800, -285, 110 } },
	wobble = { amp = 20, scale = 140 },
	foot = { band = 50, h = 6 },
	cliff = { width = 30, h = 26, vary = 10 },
	peaks = { rise = 0.4, max = 34, amp = 10, scale = 120 },
	wall = 7,
}

local shape: ShapeTypes.Shape = {
	map = "millvale",
	seed = 77,
	writer = { bottom = -24, top = 48, margin = 64 },
	rim = rim,
	rimTrees = 40,
	-- the river, the brook and the lake stand at y 0, like the city's river at the seam
	lakeLevel = 0,
	lakeDepth = 6,
	lakeShore = 14,
	swell = { amp = 8, scale = 260 },
	detail = { amp = 4.5, scale = 70 },
	fine = { amp = 1.2, scale = 16 },
	zones = {
		{ rect = { -760, -760, -380, -380 }, blend = 60, amp = 7 }, -- Wilcze Wzgórza: rocky humps
		{ rect = { 200, 300, 760, 760 }, blend = 60, amp = 6 }, -- the south hills
		{ rect = { -330, -400, -60, -150 }, blend = 40, amp = 1 }, -- the village
		{ rect = { 250, -40, 560, 260 }, blend = 50, amp = 1.2 }, -- Krucze Pole
	},
	hills = {
		-- along the seam, between the roads and the river: the city's outer hills run on into the vale
		{ x = -90, z = -790, rx = 100, rz = 56, rot = 0, h = 13, flat = 0.1 },
		{ x = -520, z = -800, rx = 150, rz = 60, rot = 0, h = 16, flat = 0.1 },
		{ x = 220, z = -790, rx = 64, rz = 50, rot = 0, h = 9, flat = 0 },
		{ x = 600, z = -760, rx = 150, rz = 90, rot = 0, h = 18, flat = 0 },
		-- Wilcze Wzgórza: the south knoll (stone circle), the north knoll (den), a western hump
		{ x = -610, z = -455, rx = 72, rz = 62, rot = 15, h = 18, flat = 0.32 },
		{ x = -605, z = -640, rx = 70, rz = 58, rot = -10, h = 15, flat = 0.1 },
		{ x = -690, z = -540, rx = 46, rz = 56, rot = 0, h = 9, flat = 0 },
		{ x = -470, z = -660, rx = 56, rz = 42, rot = 0, h = 7, flat = 0 },
		-- the downs between the two gate roads, north of the village
		{ x = -150, z = -560, rx = 90, rz = 64, rot = 20, h = 9, flat = 0.2 },
		{ x = -290, z = -470, rx = 64, rz = 50, rot = 0, h = 6, flat = 0 },
		-- east of the river
		{ x = 520, z = -520, rx = 110, rz = 90, rot = 0, h = 14, flat = 0.1 },
		{ x = 430, z = -330, rx = 70, rz = 60, rot = 0, h = 8, flat = 0 },
		{ x = 620, z = -160, rx = 80, rz = 90, rot = 0, h = 11, flat = 0 },
		-- the oak grove's knolls
		{ x = -600, z = -40, rx = 70, rz = 60, rot = 0, h = 8, flat = 0 },
		{ x = -470, z = -90, rx = 50, rz = 44, rot = 0, h = 5, flat = 0 },
		-- Krucze Pole's gentle rise, the south hills and the watchtower's hill
		{ x = 420, z = 100, rx = 120, rz = 100, rot = 0, h = 4, flat = 0.6 },
		{ x = 340, z = 552, rx = 82, rz = 72, rot = 0, h = 22, flat = 0.34 },
		{ x = 120, z = 520, rx = 90, rz = 70, rot = 0, h = 10, flat = 0 },
		{ x = -160, z = 590, rx = 100, rz = 80, rot = 0, h = 12, flat = 0 },
		{ x = 600, z = 320, rx = 90, rz = 100, rot = 0, h = 14, flat = 0 },
		{ x = -60, z = 120, rx = 90, rz = 70, rot = 0, h = 8, flat = 0 },
		-- swells in the open meadow between the river, the field and the south woods
		{ x = 150, z = -210, rx = 80, rz = 64, rot = 30, h = 9, flat = 0.1 },
		{ x = 40, z = 330, rx = 80, rz = 60, rot = 0, h = 8, flat = 0 },
		{ x = -260, z = 470, rx = 80, rz = 70, rot = 0, h = 10, flat = 0 },
		{ x = 520, z = 500, rx = 80, rz = 70, rot = 0, h = 12, flat = 0 },
		{ x = 200, z = 230, rx = 60, rz = 50, rot = 0, h = 6, flat = 0 },
		-- rolling downs everywhere else (the roads climb over them on their graded profiles)
		{ x = -380, z = -560, rx = 70, rz = 56, rot = 0, h = 10, flat = 0 },
		{ x = -20, z = -420, rx = 80, rz = 60, rot = 20, h = 9, flat = 0 },
		{ x = 200, z = -330, rx = 60, rz = 50, rot = 0, h = 7, flat = 0 },
		{ x = -420, z = -300, rx = 60, rz = 52, rot = 0, h = 8, flat = 0 },
		{ x = -300, z = 0, rx = 70, rz = 60, rot = 0, h = 9, flat = 0 },
		{ x = -60, z = -40, rx = 70, rz = 56, rot = 0, h = 8, flat = 0 },
		{ x = 100, z = 40, rx = 80, rz = 64, rot = 0, h = 9, flat = 0 },
		{ x = 300, z = -120, rx = 70, rz = 60, rot = 0, h = 8, flat = 0 },
		{ x = -520, z = 100, rx = 80, rz = 70, rot = 0, h = 9, flat = 0 },
		{ x = -560, z = 520, rx = 90, rz = 70, rot = 0, h = 12, flat = 0 },
		{ x = 640, z = 40, rx = 70, rz = 70, rot = 0, h = 10, flat = 0 },
		{ x = 680, z = -420, rx = 70, rz = 64, rot = 0, h = 12, flat = 0 },
		{ x = 130, z = -650, rx = 60, rz = 50, rot = 0, h = 8, flat = 0 },
		{ x = -420, z = -720, rx = 60, rz = 50, rot = 0, h = 10, flat = 0 },
	},
	ridges = {},
	plateaus = {},
	-- the river's ravine from the seam (the city's Krata Rzeczna channel) down to the vale's floor
	gorges = {
		-- the outflow's gorge through the south hills (its floor under the pond's level, the water stands at it)
		{
			wall = 16,
			pts = {
				{ x = -366, z = 590, half = 14, floor = -3 },
				{ x = -344, z = 656, half = 14, floor = -4 },
				{ x = -300, z = 680, half = 14, floor = -4 },
				{ x = -244, z = 690, half = 14, floor = -4.5 },
				{ x = -190, z = 698, half = 14, floor = -5 },
				{ x = -152, z = 716, half = 14, floor = -5 },
				{ x = -136, z = 752, half = 14, floor = -5 },
				{ x = -130, z = 800, half = 14, floor = -5 },
				{ x = -128, z = 880, half = 14, floor = -5 },
			},
		},
		{
			wall = 18,
			pts = {
				{ x = 346, z = -820, half = 30, floor = 0.4 },
				{ x = 338, z = -730, half = 30, floor = 0.4 },
				{ x = 316, z = -640, half = 32, floor = 0.3 },
				{ x = 284, z = -566, half = 34, floor = 0.2 },
			},
		},
	},
	basins = {},
	marshes = {},
	flats = {
		{ x = SITES.village.x, z = SITES.village.z, r = 44, blend = 30 },
		{ x = SITES.mill.x, z = SITES.mill.z, r = 12, blend = 10 },
		{ x = SITES.shrine.x, z = SITES.shrine.z, r = 7, blend = 8 },
		{ x = SITES.cairn.x, z = SITES.cairn.z, r = 10, blend = 10 },
		{ x = SITES.farm.x, z = SITES.farm.z, r = 24, blend = 16 },
		{ x = SITES.woodcutter.x, z = SITES.woodcutter.z, r = 16, blend = 12 },
		{ x = SITES.fisher.x, z = SITES.fisher.z, r = 12, blend = 10 },
		-- owner 2026-12-17: the farmland's hamlets and farmstead (Data/Farmland sites; their greens and yards level)
		{ x = -8, z = -628, r = 24, blend = 18 },
		{ x = -500, z = -700, r = 22, blend = 18 },
		{ x = 230, z = -710, r = 22, blend = 16 },
	},
	-- the first studs of both gate roads hold the seam's height (the city's cutting meets them at y 10)
	ramps = {
		{ w = 22, pts = { { 100, -800, 10 }, { 100, -760, 9.6 }, { 98, -700 } } },
	},
	crossings = {
		{ x = -107, z = -223, kind = "wood" }, -- the village road over the river by the mill
		{ x = -177, z = -343, kind = "wood" }, -- the Mill Road over the Wolf Brook
		{ x = -427, z = -390, kind = "ford" }, -- the saddle road through the Wolf Brook
	},
	themes = {
		{ rect = { -800, -800, -380, -380 }, theme = "hills" },
		{ rect = { -800, -380, -380, 120 }, theme = "grove" },
		{ rect = { -340, -410, -60, -140 }, theme = "village" },
		{ rect = { 200, -60, 620, 300 }, theme = "field" },
		{ rect = { -640, 180, -160, 560 }, theme = "wet" },
		{ rect = { -320, 440, 260, 800 }, theme = "woods" },
		{ rect = { 420, -720, 800, -360 }, theme = "woods" },
		{ rect = { 420, -360, 800, 0 }, theme = "copse" },
	},
	defaultTheme = "meadow",
	themeJitter = 44,
	patches = {
		{ x = SITES.village.x, z = SITES.village.z, r = 18, material = "Ground" },
		{ x = SITES.farm.x, z = SITES.farm.z, r = 16, material = "Ground" },
		{ x = SITES.woodcutter.x, z = SITES.woodcutter.z, r = 12, material = "Ground" },
		{ x = SITES.stoneCircle.x, z = SITES.stoneCircle.z, r = 9, material = "Ground" },
		{ x = SITES.mill.x, z = SITES.mill.z, r = 10, material = "Ground" },
		{ x = SITES.watchtower.x, z = SITES.watchtower.z, r = 10, material = "Rock" },
	},
	materialRules = {
		{ minRim = 1, minSlope = 38, minNoise = 0.56, mat = "Slate" },
		{ minRim = 1, minSlope = 38, mat = "Rock" },
		{ minRim = 1, minSlope = 24, minNoise = 0.5, mat = "Rock" },
		{ minRim = 1, minSlope = 24, mat = "Ground" },
		{ minRim = 1, mat = "LeafyGrass" },
		{ minSlope = 40, mat = "Rock" },
		{ minSlope = 26, gorge = true, mat = "Rock" },
		{ minSlope = 30, minNoise = 0.5, mat = "Rock" },
		{ theme = "hills", minSlope = 18, minNoise = 0.62, mat = "Rock" },
		{ theme = "field", minNoise = 0.58, mat = "Ground" },
		{ theme = "field", mat = "Grass" },
		{ theme = "wet", minNoise = 0.62, mat = "Mud" },
		{ theme = "grove", minNoise = 0.7, mat = "Ground" },
		{ theme = "grove", mat = "LeafyGrass" },
		{ theme = "woods", maxNoise = 0.3, mat = "Ground" },
		{ theme = "woods", mat = "LeafyGrass" },
		{ minNoise = 0.84, mat = "Ground" },
		{ maxNoise = 0.22, mat = "LeafyGrass" },
		{ mat = "Grass" },
	},
	-- big trees only on the server (the filler and the undergrowth are client detail, not built for a land yet)
	flora = {
		meadow = {
			spacing = 30,
			dense = 0.14,
			sparse = 0.015,
			clump = 0.6,
			kinds = { gnarledOak = 70, giantOak = 30 },
		},
		hills = {
			spacing = 30,
			dense = 0.12,
			sparse = 0.01,
			clump = 0.6,
			kinds = { gnarledOak = 60, darkPine = 40 },
		},
		grove = {
			spacing = 19,
			dense = 0.34,
			sparse = 0.06,
			clump = 0.45,
			kinds = { gnarledOak = 60, giantOak = 40 },
		},
		woods = {
			spacing = 20,
			dense = 0.3,
			sparse = 0.05,
			clump = 0.48,
			kinds = { gnarledOak = 55, darkPine = 30, giantOak = 15 },
		},
		copse = {
			spacing = 24,
			dense = 0.22,
			sparse = 0.03,
			clump = 0.52,
			kinds = { gnarledOak = 70, giantOak = 30 },
		},
		field = { spacing = 40, dense = 0.03, sparse = 0, clump = 0.8, kinds = { giantOak = 100 } },
		village = { spacing = 40, dense = 0.05, sparse = 0.01, clump = 0.7, kinds = { gnarledOak = 100 } },
		wet = {
			spacing = 26,
			dense = 0.16,
			sparse = 0.03,
			clump = 0.55,
			kinds = { mossWillow = 70, gnarledOak = 30 },
		},
	},
	respawns = {
		{ x = -230, z = -262, lookX = -230, lookZ = -330 }, -- on the village green
	},
}

return table.freeze({
	shape = shape,
	areas = areas,
	sites = SITES,
})

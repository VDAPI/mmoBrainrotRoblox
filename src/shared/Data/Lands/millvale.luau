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
--     whose Shepherds' Road comes south over the seam at world x -760) climbs to the saddle of Wilcze Wzgórza (the
--     Whispering Circle on its hilltop); from the saddle a narrow trail climbs to the smugglers' cairn
--     under the west cliffs (the way towards Kryjówka Przemytników, PLAN §2 pass 2), a side road runs down to the
--     village over the Wolf Brook's ford. Both gates' roads meet again at the village: a loop, not two dead ends.
--   * The river leaves the city through Krata Rzeczna (world 128, 462) into a short ravine (`gorges`), turns south-west
--     and runs through Wieś Młyńska past the watermill; the village road east crosses it on a timber bridge by the mill
--     to Krucze Pole (the Crows' Field west of the road, the burnt mill on its rise behind it) and on south to the ruined
--     watchtower over the vale's south edge
--     (the road to the coast leaves the watchtower road for the canyon in the south hills, PLAN §2 pass 8); the river widens into Młyński Staw (the fisher's hut and
--     jetty), whose outflow leaves south-east through a cleft in the south hills towards the coast.
--   * West of the village the woodcutter's road into the oak grove; the Wolf Brook (stream 2) falls from the hills and
--     meets the river north of the village (a ford on the side road, a timber bridge on the Mill Road).
-- Shape types: Data/Terrain/Types (read by Logic/RegionTerrain through Logic/LandTerrain); roads, streams, the lake,
-- the sites: Data/Areas/Types.
--
-- Owner 2026-12-25 (the Meadows' monsters all round the city, not crowded into the eastern square): the land is hunting
-- ground. West of the river Wilcze Wzgórza (meadows_wolfhills): the Whispering Circle and the Wolves' Lair moved here
-- (Data/WorldModels whisper_circle, wolf_den), a ravine in the south-west with ways out at both ends and in its middle. East
-- and south of the river Krucze Pole (meadows_crowfield): the Crows' Field (crow_field, crow_field_grain) on the very
-- relief it was drawn on (CrowGround, a Stamp) and the burnt mill. The village, the roads, the farmland by the city's
-- wall, the watchtower and the huts keep the groups off (`avoid`).

local AreaTypes = require("../Areas/Types")
local CrowGround = require("./CrowGround")
local ShapeTypes = require("../Terrain/Types")
local WorldModels = require("../../Logic/WorldModels")

type Site = AreaTypes.Site

-- Buildings and landmarks (land-relative; rot = yaw in degrees, front (-sin rot, -cos rot): 0 north, 90 west).
local SITES: { [string]: Site } = {
	village = { x = -230, z = -290, rot = 0 }, -- Wieś Młyńska: the green with the well
	mill = { x = -92, z = -294, rot = 45 }, -- the watermill on the west bank, its wheel in the river (back, south-east)
	shrine = { x = 46, z = -652, rot = 270 }, -- wayside shrine by the Mill Road, facing the road
	stonecircle = { x = -620, z = -412, rot = 321 }, -- the Whispering Circle's hilltop, its avenue to the saddle
	wolfTor = { x = -585, z = 60, rot = 0 }, -- the Wolves' Lair: its trodden bowl's middle, the gate north
	trailCairn = { x = -700, z = -684, rot = 120 }, -- the smugglers' cairn at the trail's end under the west cliffs
	crowOak = { x = 170, z = 230, rot = 0 }, -- the Crows' Field: the middle of its fields, its way in from the east
	burntMill = { x = 136, z = 364, rot = 20 }, -- the burnt post mill on the rise south of the field
	watchtower = { x = 340, z = 552, rot = 180 }, -- ruined watchtower on the south hill
	woodcutter = { x = -572, z = -177, rot = 286 }, -- woodcutter's hut in the oak grove, its door to the road's end
	fisher = { x = -500, z = 252, rot = 293 }, -- fisher's hut on Młyński Staw's north-west shore, door to the road
}

-- Roads (flat point lists, land-relative). 1 Mill Road (from the seam at the S gate's way), 2 Wolf Road (from the seam
-- at the W gate's way), 3 the side road from the saddle to the village, 4 the smugglers' trail, 5 the village road
-- over the bridge to Krucze Pole, 6 on to the watchtower, 7 the woodcutter's road, 8 the fisher's road, 9 Nadmorski Trakt,
-- 10 the path from the woodcutter's hut to the Wolves' Lair, 11 the short cut from the saddle road to the hut, 12 the
-- track through the Crows' Field to the burnt mill.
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
	{
		points = { -515, -550, -502, -540, -499, -470, -440, -400, -360, -340, -230, -290 },
		width = 10,
		material = "Ground",
	},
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
	{ points = { -540, -187, -552, -130, -579, -92, -585, -56 }, width = 8, material = "Ground" },
	{ points = { -400, -370, -462, -300, -520, -230, -540, -187 }, width = 8, material = "Ground" },
	{ points = { 305, 70, 296, 128, 278, 254, 251, 390, 210, 420, 168, 396 }, width = 8, material = "Ground" },
	-- 13 Handlowy Trakt (2026-12-25): from Zbójecki Kanion (Data/Lands/banditlands road 1) onto Nadmorski Trakt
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
		points = { -500, -398, -380, -385, -250, -360, -140, -335, 4, -312 },
		widths = { 6, 8, 10, 11, 12 },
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

-- Where no group stands or walks (the roads, the water and the models' own places apart: Logic/AreaSpawns): the village,
-- the huts and lookouts, the city's farmland and hamlets with the room its guards keep (tests/fieldwatch.spec), the seats.
local function avoidSpots(): { AreaTypes.Circle }
	local list: { AreaTypes.Circle } = {
		{ x = SITES.village.x, z = SITES.village.z, r = 204 },
		{ x = SITES.woodcutter.x, z = SITES.woodcutter.z, r = 40 },
		{ x = SITES.fisher.x, z = SITES.fisher.z, r = 45 },
		{ x = SITES.trailCairn.x, z = SITES.trailCairn.z, r = 40 },
		{ x = SITES.watchtower.x, z = SITES.watchtower.z, r = 45 },
		{ x = SITES.burntMill.x, z = SITES.burntMill.z, r = 32 },
		-- the Whispering Circle, its avenue and the farmland behind the saddle
		{ x = SITES.stonecircle.x, z = SITES.stonecircle.z, r = 200 },
		{ x = SITES.wolfTor.x, z = SITES.wolfTor.z, r = 117 },
		{ x = 410, z = 700, r = 80 }, -- the mouth of the coast road's canyon: nobody waits in ambush there
		{ x = -352, z = 590, r = 66 }, -- the edges of the outflow's gorge
		-- the farmland by the city's wall: 170 studs of peace round its strips (tests/fieldwatch.spec)
		{ x = -400, z = -330, r = 140 },
		{ x = -330, z = -450, r = 90 },
		{ x = 112, z = -308, r = 172 },
		{ x = -10, z = -180, r = 50 },
		{ x = -35, z = -135, r = 42 },
		{ x = 230, z = -300, r = 110 },
	}
	-- the Crows' Field: only its solid things, so the groups roam its fields (land-relative)
	for _, c in WorldModels.keepOff("crow_field") do
		table.insert(list, { x = c.x + 1608 + 200, z = c.z - 1400, r = c.r })
	end
	return list
end

local areas: AreaTypes.MapAreas = {
	map = "millvale",
	roads = ROADS,
	lakes = { { x = -400, z = 372, r = 104 } }, -- Młyński Staw
	avoid = avoidSpots(),
	caves = {},
	areas = {
		{
			id = "meadows_wolfhills",
			nameKey = "area.meadows_wolfhills",
			lv = { 4, 8 },
			kinds = { "wolf", "lynx", "boar" },
			mix = { wolf = 0.55, lynx = 0.25, boar = 0.2 },
			rect = { -745, -455, -370, 690 },
			groups = 16,
			profile = "exp", -- S33: wolf packs on open hills
			arrive = { x = -377, z = 81 },
			landmark = { x = SITES.stonecircle.x, z = SITES.stonecircle.z },
			foe = { x = -613, z = -421 }, -- on the ring's sunken floor, a circle of 26 round it (v03; before: outside the gate)
			decor = "hills",
		},
		{
			id = "meadows_crowfield",
			nameKey = "area.meadows_crowfield",
			lv = { 7, 11 },
			-- (a few of the band that burnt the mill hang about it still: side_mill's arsonist)
			kinds = { "carrionCrow", "boar", "bandit" },
			mix = { carrionCrow = 0.52, boar = 0.36, bandit = 0.12 },
			rect = { -230, -165, 700, 690 },
			groups = 20,
			profile = "gold", -- S33: old battlefield, crows carry off trinkets
			arrive = { x = 26, z = -145 },
			landmark = { x = SITES.burntMill.x, z = SITES.burntMill.z },
			decor = "field",
		},
	},
	streams = STREAMS,
	questAnchors = {
		{ id = "mill_ruin", x = 133, z = 356, y = 1 }, -- before the burnt mill (side_mill)
	},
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
		{ -752, -620 },
		{ -760, -480 },
		{ -758, -360 },
		{ -752, -240 },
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
		{ rect = { 20, 100, 330, 440 }, blend = 50, amp = 1.2 }, -- Krucze Pole
		{ rect = { -740, 220, -480, 700 }, blend = 60, amp = 8 }, -- the wolves' ravine and its humps
	},
	hills = {
		-- along the seam, between the roads and the river: the city's outer hills run on into the vale
		{ x = -90, z = -790, rx = 100, rz = 56, rot = 0, h = 13, flat = 0.1 },
		{ x = -520, z = -800, rx = 150, rz = 60, rot = 0, h = 16, flat = 0.1 },
		{ x = 220, z = -790, rx = 64, rz = 50, rot = 0, h = 9, flat = 0 },
		{ x = 600, z = -760, rx = 150, rz = 90, rot = 0, h = 18, flat = 0 },
		-- Wilcze Wzgórza: the Whispering Circle's hill (its top level: `flats`), the north knoll, a western hump
		{ x = SITES.stonecircle.x, z = SITES.stonecircle.z, rx = 130, rz = 120, rot = 0, h = 10, flat = 0.3 },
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
		-- the humps along the wolves' ravine
		{ x = -590, z = 320, rx = 50, rz = 74, rot = 10, h = 9, flat = 0.1 },
		{ x = -690, z = 520, rx = 60, rz = 80, rot = 0, h = 9, flat = 0 },
		{ x = -540, z = 660, rx = 60, rz = 44, rot = 0, h = 6, flat = 0 },
		-- the south hills and the watchtower's hill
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
		-- 2026-12-25: the wolves' ravine west of the pond: it sinks from the meadow south of the lair and climbs out again in
		-- the south, a third way up its east side (`ramps`)
		{
			wall = 18,
			pts = {
				{ x = -596, z = 216, half = 12, floor = 7 },
				{ x = -636, z = 262, half = 13, floor = 3 },
				{ x = -664, z = 336, half = 14, floor = -0.5 },
				{ x = -650, z = 430, half = 15, floor = -1 },
				{ x = -606, z = 506, half = 14, floor = -0.5 },
				{ x = -556, z = 574, half = 13, floor = 3 },
				{ x = -500, z = 622, half = 12, floor = 7 },
			},
		},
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
		{ x = SITES.trailCairn.x, z = SITES.trailCairn.z, r = 10, blend = 10 },
		-- the Whispering Circle's hilltop, the Wolves' Lair
		{ x = SITES.stonecircle.x, z = SITES.stonecircle.z, r = 62, blend = 40, y = 18 },
		{ x = SITES.wolfTor.x, z = SITES.wolfTor.z, r = 106, blend = 34, y = 10 },
		{ x = SITES.woodcutter.x, z = SITES.woodcutter.z, r = 16, blend = 12 },
		{ x = SITES.fisher.x, z = SITES.fisher.z, r = 12, blend = 10 },
		-- owner 2026-12-17: the farmland's hamlets and farmstead (Data/Farmland sites; their greens and yards level)
		{ x = -8, z = -628, r = 24, blend = 18 },
		{ x = -500, z = -700, r = 22, blend = 18 },
		{ x = 230, z = -710, r = 22, blend = 16 },
		-- a strip by the Wolf Hills' edge, where the crops lie low (Logic/LowCover)
		{ x = -450, z = -448, r = 26, blend = 24 },
	},
	-- the Crows' Field's own relief, the mill's rise with it
	stamps = {
		{
			x = SITES.crowOak.x,
			z = SITES.crowOak.z,
			y = 8,
			ox = CrowGround.x,
			oz = CrowGround.z,
			step = CrowGround.step,
			nx = CrowGround.nx,
			heights = CrowGround.heights,
			blend = 36,
		},
	},
	-- the first studs of both gate roads hold the seam's height (the city's cutting meets them at y 10)
	ramps = {
		{ w = 22, pts = { { 100, -800, 10 }, { 100, -760, 9.6 }, { 98, -700 } } },
		-- the Whispering Circle's way from its gate down to the saddle (the ridge under it; the steps lie on the model's own
		-- ground, Geo.relief)
		{
			w = 20,
			pts = {
				{ -583.5, -457.1, 18 },
				{ -572.8, -470.3, 18 },
				{ -563.4, -481.9, 15.3 },
				{ -553.9, -493.6, 13.3 },
				{ -544.5, -505.3, 11.4 },
				{ -535.0, -516.9, 9.8 },
				{ -525.6, -528.6, 9.6 },
				{ -515, -550 },
			},
		},
		-- the way into the Crows' Field from its track (the gate's ground as high as in the field)
		{ w = 12, pts = { { 258, 229 }, { 266, 229, 7.8 }, { 290, 229, 7.8 }, { 306, 229 } } },
		-- the middle way out of the wolves' ravine, up to the pond
		{ w = 10, pts = { { -650, 430, -1 }, { -612, 420, 4 }, { -576, 414, 9 }, { -550, 410 } } },
	},
	crossings = {
		{ x = -107, z = -223, kind = "wood" }, -- the village road over the river by the mill
		{ x = -177, z = -343, kind = "wood" }, -- the Mill Road over the Wolf Brook
		{ x = -427, z = -390, kind = "ford" }, -- the saddle road through the Wolf Brook
	},
	themes = {
		{ rect = { -800, -800, -380, -380 }, theme = "hills" },
		{ rect = { -800, -380, -380, -60 }, theme = "grove" },
		{ rect = { -800, -60, -540, 700 }, theme = "hills" },
		{ rect = { -340, -410, -60, -140 }, theme = "village" },
		{ rect = { 0, 60, 480, 440 }, theme = "field" },
		{ rect = { -540, 180, -160, 560 }, theme = "wet" },
		{ rect = { -320, 440, 260, 800 }, theme = "woods" },
		{ rect = { 420, -720, 800, -360 }, theme = "woods" },
		{ rect = { 420, -360, 800, 0 }, theme = "copse" },
	},
	defaultTheme = "meadow",
	themeJitter = 44,
	patches = {
		{ x = SITES.village.x, z = SITES.village.z, r = 18, material = "Ground" },
		{ x = SITES.woodcutter.x, z = SITES.woodcutter.z, r = 12, material = "Ground" },
		{ x = SITES.mill.x, z = SITES.mill.z, r = 10, material = "Ground" },
		{ x = SITES.watchtower.x, z = SITES.watchtower.z, r = 10, material = "Rock" },
		{ x = SITES.burntMill.x, z = SITES.burntMill.z, r = 15, material = "Ground" },
		-- the Crows' Field (Data/WorldModels crow_field: X = 170 - x, Z = 230 + y): bare soil under its fields, tracks and
		-- trodden spots, mud under the ditches and the flooded field, so no terrain grass grows through the model's soil
		{ x = 270, z = 166, x2 = 230, z2 = 164, r = 3.5, material = "Mud" }, -- ditch
		{ x = 230, z = 164, x2 = 210, z2 = 167, r = 3.5, material = "Mud" }, -- ditch
		{ x = 210, z = 167, x2 = 196, z2 = 176, r = 3.5, material = "Mud" }, -- ditch
		{ x = 87, z = 202, x2 = 86, z2 = 220, r = 3.5, material = "Mud" }, -- ditch
		{ x = 86, z = 220, x2 = 83, z2 = 258, r = 3.5, material = "Mud" }, -- ditch
		{ x = 224, z = 313, x2 = 174, z2 = 316, r = 3.5, material = "Mud" }, -- ditch
		{ x = 253, z = 188, x2 = 217, z2 = 192, r = 26.2, material = "Ground" }, -- zboze_a
		{ x = 199, z = 297, x2 = 173, z2 = 287, r = 22.8, material = "Ground" }, -- zboze_b
		{ x = 138, z = 180, x2 = 102, z2 = 190, r = 34.2, material = "Ground" }, -- pole_c
		{ x = 63, z = 222, x2 = 61, z2 = 246, r = 26.2, material = "Mud" }, -- pole_d
		{ x = 258, z = 269, x2 = 250, z2 = 275, r = 25.1, material = "Ground" }, -- pole_e
		{ x = 228, z = 325, x2 = 180, z2 = 333, r = 14.8, material = "Ground" }, -- zboze_f
		{ x = 78, z = 304, x2 = 58, z2 = 316, r = 21.7, material = "Ground" }, -- zboze_g
		{ x = 236, z = 143, x2 = 196, z2 = 133, r = 18.2, material = "Ground" }, -- zboze_h
		{ x = 304, z = 210, x2 = 300, z2 = 254, r = 14.8, material = "Ground" }, -- pole_i
		{ x = 141, z = 131, x2 = 103, z2 = 135, r = 13.7, material = "Ground" }, -- zboze_j
		{ x = 301, z = 289, x2 = 295, z2 = 295, r = 14.8, material = "Ground" }, -- pole_k
		{ x = 116, z = 220, x2 = 110, z2 = 236, r = 11.4, material = "Ground" }, -- zboze_l
		{ x = 159, z = 310, x2 = 129, z2 = 314, r = 12.5, material = "Ground" }, -- zboze_m
		{ x = 200, z = 234, r = 23, material = "Ground" },
		{ x = 236, z = 307, r = 12, material = "Ground" },
		{ x = 92, z = 277, r = 14, material = "Ground" },
		{ x = 250, z = 150, r = 11, material = "Ground" },
		{ x = 204, z = 234, x2 = 254, z2 = 230, r = 6, material = "Ground" }, -- track
		{ x = 254, z = 230, x2 = 270, z2 = 229, r = 6, material = "Ground" }, -- track
		{ x = 192, z = 218, x2 = 180, z2 = 192, r = 4.5, material = "Ground" }, -- track
		{ x = 180, z = 192, x2 = 170, z2 = 174, r = 4.5, material = "Ground" }, -- track
		{ x = 170, z = 174, x2 = 167, z2 = 160, r = 4.5, material = "Ground" }, -- track
		{ x = 179, z = 193, x2 = 156, z2 = 188, r = 4.5, material = "Ground" }, -- track
		{ x = 156, z = 188, x2 = 118, z2 = 184, r = 4.5, material = "Ground" }, -- track
		{ x = 118, z = 184, x2 = 90, z2 = 179, r = 4.5, material = "Ground" }, -- track
		{ x = 116, z = 195, x2 = 102, z2 = 208, r = 4.2, material = "Ground" }, -- track
		{ x = 102, z = 208, x2 = 95, z2 = 226, r = 4.2, material = "Ground" }, -- track
		{ x = 95, z = 226, x2 = 92, z2 = 274, r = 4.2, material = "Ground" }, -- track
		{ x = 210, z = 252, x2 = 220, z2 = 272, r = 4.2, material = "Ground" }, -- track
		{ x = 220, z = 272, x2 = 236, z2 = 306, r = 4.2, material = "Ground" }, -- track
	},
	materialRules = {
		-- the rim: beds of stone on the faces, turf on the ledges and in the gullies (bare earth only here and there)
		{ minRim = 1, minSlope = 36, mat = "@strata" },
		{ minRim = 1, minSlope = 26, minNoise = 0.56, mat = "Rock" },
		{ minRim = 1, minSlope = 26, maxNoise = 0.3, mat = "Ground" },
		{ minRim = 1, maxNoise = 0.5, mat = "LeafyGrass" },
		{ minRim = 1, mat = "Grass" },
		{ minSlope = 40, mat = "Rock" },
		{ minSlope = 26, gorge = true, mat = "Rock" },
		{ minSlope = 30, minNoise = 0.5, mat = "Rock" },
		{ theme = "hills", minSlope = 18, minNoise = 0.62, mat = "Rock" },
		{ theme = "field", minNoise = 0.6, mat = "LeafyGrass" }, -- (its bare soil: `patches`)
		{ theme = "field", mat = "Grass" },
		{ theme = "wet", minNoise = 0.58, mat = "LeafyGrass" },
		{ theme = "grove", minNoise = 0.62, mat = "Grass" },
		{ theme = "grove", mat = "LeafyGrass" },
		{ theme = "woods", maxNoise = 0.36, mat = "Grass" },
		{ theme = "woods", mat = "LeafyGrass" },
		{ minNoise = 0.72, mat = "LeafyGrass" },
		{ maxNoise = 0.3, mat = "LeafyGrass" },
		{ mat = "Grass" },
	},
	-- the beds of the cliffs (rule material "@strata"): grey rock, a dark band, a warm one
	strata = { period = 18, base = "Rock", bands = { { "Slate", 0.1, 0.36 }, { "Sandstone", 0.58, 0.8 } } },
	-- big trees only on the server (the filler and the undergrowth are client detail, not built for a land yet)
	-- 2026-12-25 (laki-wyglad): fewer trees scattered one by one, the groves come from Data/LandGreens
	flora = {
		meadow = {
			spacing = 30,
			dense = 0.07,
			sparse = 0.003,
			clump = 0.6,
			kinds = { gnarledOak = 70, giantOak = 30 },
		},
		hills = {
			spacing = 30,
			dense = 0.072,
			sparse = 0.002,
			clump = 0.6,
			kinds = { gnarledOak = 60, darkPine = 40 },
		},
		grove = {
			spacing = 19,
			dense = 0.255,
			sparse = 0.012,
			clump = 0.45,
			kinds = { gnarledOak = 60, giantOak = 40 },
		},
		woods = {
			spacing = 20,
			dense = 0.21,
			sparse = 0.01,
			clump = 0.48,
			kinds = { gnarledOak = 55, darkPine = 30, giantOak = 15 },
		},
		copse = {
			spacing = 24,
			dense = 0.121,
			sparse = 0.006,
			clump = 0.52,
			kinds = { gnarledOak = 70, giantOak = 30 },
		},
		field = { spacing = 40, dense = 0.018, sparse = 0, clump = 0.8, kinds = { giantOak = 100 } },
		village = { spacing = 40, dense = 0.05, sparse = 0.01, clump = 0.7, kinds = { gnarledOak = 100 } },
		wet = {
			spacing = 26,
			dense = 0.096,
			sparse = 0.006,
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

--!strict
-- Zbójecki Kanion (Bandits' Canyon): the Meadows' land south of their square and east of Mill Vale (owner 2026-12-25: the
-- larger Meadows; Data/Lands). Land-relative studs (x east, z south): world = local + (1608, 1604), so its rectangle
-- x -1008..1008, z -596..596 is world x 600..2616, z 1008..2200. The Meadows' own coordinates have the same x and
-- z + 1604. North it meets the Meadows, west Mill Vale (both rims open there); south and east its own cliffs end the world.
--
--   * Handlowy Trakt (road 1) comes from the Meadows' bandit crossroads past the smugglers' rock (their hideout's cave
--     looks north out of it), runs south between the hills west of the canyon and turns west to Mill Vale's coast road.
--     The coast's square does not touch this land (it ends at x 552), so the way to Port Mgieł goes through Mill Vale.
--   * Zbójecki Kanion: from the Meadows' side a gorge 56-80 studs wide on its floor, its brook wadeable all along, sinks
--     between two shoulders of high ground and opens in the south at a small lake. Ways out: the open north head, both
--     ramps of the settlement's road (road 2) in the middle, the goats' trail up the east wall (road 3) and the south mouth
--     with its path back to the trakt (road 4).
--   * The bandits' camp (Data/WorldModels bandit_camp) stands on the west shoulder between the trakt and the canyon's lip,
--     its gate to the road; the merchant's wrecked wagon lies on the trakt before it. The settlement (no monsters) lies
--     east of the canyon: a few houses, a campfire, a wagon stop.
--   * The west is Mokre Łęgi (meadows_wetmeads, 9-13): gentle flood meadows with reed ponds, a wadeable brook, the boars'
--     wallows and fallen willows; its seat the Old Willows (`oldWillows`). A path (road 6) crosses it from the trakt to the
--     Toads' Mire in the north, another (road 7) comes round its west side. The trakt's own strip stays free of its groups.
-- Shape types: Data/Terrain/Types (Logic/RegionTerrain through Logic/LandTerrain); roads, streams, areas: Data/Areas/Types.

local AreaTypes = require("../Areas/Types")
local ShapeTypes = require("../Terrain/Types")

type Site = AreaTypes.Site

local SITES: { [string]: Site } = {
	banditCamp = { x = 196, z = 0, rot = 78 }, -- the camp's middle on the west shoulder, the gate towards the trakt
	wagon = { x = 34, z = -262, rot = 30 }, -- the wrecked merchant wagon beside the trakt
	settlement = { x = 548, z = -104, rot = 0 }, -- the fire on the settlement's green
	-- Mokre Łęgi: the Old Willows, the trodden ground of the toads' home between the great willow, the fallen ones and
	-- boulders, open west to the path; the camp group in its south half, a free circle for an Elite in its north
	oldWillows = { x = -230, z = -190, rot = 90 },
	wagonStop = { x = 508, z = -76, rot = 0 }, -- level ground of the wagon stop (Data/Outposts canyon_hamlet)
}

local ROADS: { AreaTypes.Road } = {
	-- 1 Handlowy Trakt: from the Meadows (their road to the bandit crossroads) to the edge of Mill Vale
	{
		points = {
			240,
			-640,
			236,
			-590,
			212,
			-500,
			164,
			-400,
			112,
			-300,
			72,
			-190,
			46,
			-80,
			36,
			30,
			24,
			120,
			-26,
			210,
			-130,
			286,
			-280,
			332,
			-440,
			326,
			-640,
			270,
			-800,
			222,
			-940,
			200,
			-1008,
			196,
			-1040,
			194,
		},
		width = 12,
		material = "Ground",
	},
	-- 2 the settlement's road: down one ramp into the canyon, up the other
	{
		points = { 72, -190, 150, -208, 230, -214, 300, -204, 360, -190, 420, -172, 486, -142, 530, -112 },
		width = 10,
		material = "Ground",
	},
	-- 3 the goats' trail: from the settlement south along the lip and down the east wall
	{
		points = { 530, -112, 560, -20, 556, 70, 516, 150, 446, 214, 384, 240, 316, 246, 290, 240 },
		width = 6,
		material = "Ground",
	},
	-- 4 from the canyon's south mouth back to the trakt
	{
		points = { 290, 240, 256, 286, 214, 304, 170, 330, 120, 350, 40, 300, -26, 210 },
		width = 8,
		material = "Ground",
	},
	-- 5 to the camp's gate
	{ points = { 46, -80, 76, -44, 108, -20 }, width = 8, material = "Ground" },
	-- 6 through Mokre Łęgi: from the trakt past the reed pond and the Old Willows over the north edge, on to the Toads'
	-- Mire's path (Data/Areas/meadows)
	{
		points = {
			-440,
			326,
			-424,
			250,
			-380,
			170,
			-340,
			90,
			-306,
			10,
			-298,
			-60,
			-304,
			-130,
			-312,
			-206,
			-300,
			-290,
			-274,
			-380,
			-266,
			-460,
			-290,
			-530,
			-312,
			-596,
			-316,
			-640,
		},
		width = 8,
		material = "Ground",
	},
	-- 7 its western path: from the trakt round the marsh, through the brook's ford to road 6
	{
		points = {
			-800,
			222,
			-812,
			140,
			-800,
			40,
			-770,
			-60,
			-710,
			-140,
			-630,
			-195,
			-550,
			-222,
			-470,
			-234,
			-385,
			-238,
			-312,
			-206,
		},
		width = 6,
		material = "Ground",
	},
	-- 8 to the Old Willows
	{ points = { -312, -206, -292, -200, -276, -196 }, width = 8, material = "Ground" },
}

-- The canyon's brook: a spring under the head's east wall, along the floor's edge, into the lake at its mouth.
local STREAMS: { AreaTypes.Stream } = {
	{
		id = "canyonBrook",
		points = {
			446,
			-500,
			390,
			-438,
			326,
			-376,
			306,
			-290,
			334,
			-190,
			384,
			-90,
			388,
			0,
			346,
			110,
			276,
			230,
			206,
			340,
			150,
			402,
			116,
			424,
		},
		widths = { 4, 6, 7, 8, 8, 9, 9, 9, 10, 10, 11, 12 },
		bank = 4,
		depth = 1.1,
		into = "lake",
	},
	-- Mokre Łęgi: from a spring among the northern mounds into the reed pond
	{
		id = "wetBrook",
		points = { -430, -510, -455, -420, -420, -330, -385, -238, -410, -140, -470, -50, -530, 14 },
		widths = { 4, 6, 7, 8, 8, 9, 10 },
		bank = 4,
		depth = 1.1,
		into = "lake",
	},
}

-- 2026-12-25: the hunting ground on this land (land-relative, as the roads; the id is the old one of the Meadows' ground).
-- Its shares and counts belong to the monsters' thread; the groups keep off the settlement, the camp and the wagon.
local AREA: AreaTypes.Area = {
	id = "meadows_banditroad",
	nameKey = "area.meadows_banditroad",
	lv = { 10, 15 },
	kinds = { "bandit", "koboldMiner" },
	rect = { -60, -560, 830, 420 },
	groups = 13,
	profile = "gold", -- S33: bandits with purses
	arrive = { x = 223, z = -543 }, -- on the trakt just past the Meadows' edge
	landmark = { x = SITES.banditCamp.x, z = SITES.banditCamp.z },
	decor = "road",
}

-- 2026-12-25: Mokre Łęgi, the flood meadows between Krucze Pole and the canyon.
local WET_MEADS: AreaTypes.Area = {
	id = "meadows_wetmeads",
	nameKey = "area.meadows_wetmeads",
	lv = { 9, 13 },
	kinds = { "swampToad", "boar", "lynx" },
	mix = { swampToad = 0.5, boar = 0.3, lynx = 0.2 },
	rect = { -996, -584, -62, 420 },
	groups = 20,
	roll = 31, -- groups in every quarter of it (tests/banditlands.spec)
	profile = "gold", -- the flood took many a merchant's purse off the trakt
	arrive = { x = -980, z = 198 },
	landmark = { x = SITES.oldWillows.x, z = SITES.oldWillows.z },
	foe = { x = SITES.oldWillows.x + 14, z = SITES.oldWillows.z - 24 }, -- the free circle (20 studs) before the willows
	decor = "marsh",
}

-- The strip of the trakt through Mokre Łęgi: no group stands within reach of it, so a traveller of the canyon's or the
-- coast's level is not stopped on it, nor one of the meads' own (local x, z along road 1).
local TRAKT_PEACE: { AreaTypes.Circle } = {}
do
	local p = ROADS[1].points
	for i = 1, #p - 3, 2 do
		local ax, az, bx, bz = p[i], p[i + 1], p[i + 2], p[i + 3]
		if ax <= -26 and bx >= -940 then
			local n = math.ceil(math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2) / 40)
			for k = 0, n - 1 do
				local x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
				table.insert(TRAKT_PEACE, { x = math.floor(x + 0.5), z = math.floor(z + 0.5), r = 38 })
			end
		end
	end
end

-- Beside the wagon: Lucjan 9 studs before its left side, his goods 6 studs behind it (Data/Npcs merchant_lucjan, the
-- quests side_wagon and side_goods).
local NPC_SPOTS: { [string]: AreaTypes.NpcSpot } = {
	merchant = { x = 26, z = -257, facing = 120 },
	settler = { x = 551, z = -90, facing = 90 }, -- by the settlement's fire, to its road
	wheelwright = { x = 566, z = -110, facing = 90 }, -- by the crates on the green
}
local QUEST_ANCHORS: { AreaTypes.QuestAnchor } = {
	{ id = "wagon_goods", x = 37, z = -257, y = 1 },
}

local areas: AreaTypes.MapAreas = {
	map = "banditlands",
	roads = ROADS,
	lakes = {
		{ x = 84, z = 440, r = 42 }, -- the lake at the canyon's mouth
		-- Mokre Łęgi: the reed pond (two circles), the northern and the western ponds
		{ x = -560, z = 44, r = 44 },
		{ x = -608, z = 84, r = 30 },
		{ x = -362, z = -432, r = 28 },
		{ x = -872, z = -150, r = 30 },
	},
	avoid = (function(): { AreaTypes.Circle }
		local list: { AreaTypes.Circle } = {
			{ x = SITES.banditCamp.x, z = SITES.banditCamp.z, r = 120 },
			{ x = SITES.wagon.x, z = SITES.wagon.z, r = 26 },
			{ x = SITES.settlement.x, z = SITES.settlement.z, r = 96 },
			{ x = NPC_SPOTS.merchant.x, z = NPC_SPOTS.merchant.z, r = 22 },
			{ x = SITES.oldWillows.x, z = SITES.oldWillows.z, r = 74 },
			-- 2026-12-31: the ambush on the merchants' wagon (Data/QuestPlaces mapStoneToCanyon, point 5): the ground's own
			-- groups (up to level 15) keep out of a fight met from level 8
			{ x = 46, z = -80, r = 58 },
			-- the mountains' tops inside the rectangle's north-west and south-west corners
			{ x = -950, z = -560, r = 90 },
			{ x = -960, z = 410, r = 84 },
			{ x = -312, z = -580, r = 44 }, -- the path's mouth from the Toads' Mire: nobody walks into a group there
		}
		for _, c in TRAKT_PEACE do
			table.insert(list, c)
		end
		return list
	end)(),
	caves = {},
	areas = { AREA, WET_MEADS },
	streams = STREAMS,
	sites = SITES,
	npcSpots = NPC_SPOTS,
	questAnchors = QUEST_ANCHORS,
}

-- The free edge (Logic/MapRim). Along the Meadows and Mill Vale the outline runs out past the rectangle; where it leaves
-- it both sides have the same three points and no noise, so the two walls meet: against the Meadows at x -860 (the
-- corner of the four grounds), -80 and 160 (the smugglers' rock, whose tip ends here) and 868, against Mill Vale at
-- z -489 and 331 (Data/Terrain/meadows, Data/Lands/millvale).
local rim = {
	seed = 1225,
	outline = {
		{ -860, -740 },
		{ -80, -740 },
		{ -80, -664 },
		{ -80, -596 },
		{ -80, -528 },
		{ -46, -462 },
		{ 34, -436 },
		{ 118, -462 },
		{ 160, -528 },
		{ 160, -596 },
		{ 160, -664 },
		{ 160, -740 },
		{ 868, -740 },
		{ 868, -664 },
		{ 868, -596 },
		{ 868, -528 },
		{ 850, -420 },
		{ 896, -270 },
		{ 852, -130 },
		{ 888, 20 },
		{ 826, 160 },
		{ 858, 310 },
		{ 770, 430 },
		{ 620, 500 },
		{ 470, 462 },
		{ 330, 440 },
		{ 220, 496 },
		{ 70, 532 },
		{ -70, 470 },
		{ -250, 506 },
		{ -430, 440 },
		{ -600, 478 },
		{ -760, 430 },
		{ -870, 352 },
		{ -940, 331 },
		{ -1008, 331 },
		{ -1076, 331 },
		{ -1140, 331 },
		{ -1140, -489 },
		{ -1076, -489 },
		{ -1008, -489 },
		{ -940, -489 },
		{ -880, -500 },
		{ -860, -528 },
		{ -860, -596 },
		{ -860, -664 },
	},
	canyons = {},
	calm = {
		{ -860, -596, 110 },
		{ -80, -596, 110 },
		{ 160, -596, 110 },
		{ 868, -596, 110 },
		{ -1008, -489, 110 },
		{ -1008, 331, 110 },
	},
	wobble = { amp = 26, scale = 130 },
	foot = { band = 46, h = 7 },
	cliff = { width = 28, h = 28, vary = 10 },
	peaks = { rise = 0.45, max = 36, amp = 10, scale = 110 },
	wall = 7,
}

local shape: ShapeTypes.Shape = {
	map = "banditlands",
	seed = 1225,
	writer = { bottom = -24, top = 48, margin = 64 },
	rim = rim,
	rimTrees = 40,
	lakeLevel = 0,
	lakeDepth = 5,
	lakeShore = 12,
	valley = { slope = 0.3, reach = 14 }, -- the canyon's floor stays level beside its brook
	swell = { amp = 8, scale = 280 },
	detail = { amp = 5, scale = 72 },
	fine = { amp = 1.2, scale = 16 },
	zones = {
		{ rect = { -968, -584, -88, 300 }, blend = 70, amp = 2.4 }, -- Mokre Łęgi: gentle
		{ rect = { 440, -200, 640, -10 }, blend = 40, amp = 1.2 }, -- the settlement
		{ rect = { 620, -420, 860, 380 }, blend = 60, amp = 8 }, -- the eastern hills
	},
	-- the two shoulders of high ground the canyon is cut through
	lifts = {
		{
			poly = {
				180,
				-420,
				340,
				-500,
				480,
				-420,
				540,
				-280,
				570,
				-60,
				550,
				110,
				440,
				250,
				280,
				330,
				150,
				230,
				104,
				80,
				110,
				-160,
			},
			blend = 120,
			y = 17,
			ragged = 18,
		},
	},
	hills = {
		-- east: the downs under the cliffs
		{ x = 720, z = -300, rx = 90, rz = 80, rot = 20, h = 12, flat = 0.1 },
		{ x = 740, z = 60, rx = 80, rz = 100, rot = 0, h = 13, flat = 0.1 },
		{ x = 660, z = 320, rx = 100, rz = 80, rot = -15, h = 11, flat = 0.15 },
		{ x = 700, z = -480, rx = 90, rz = 60, rot = 0, h = 8, flat = 0 },
		{ x = 480, z = 360, rx = 80, rz = 60, rot = 0, h = 8, flat = 0 },
		-- between the trakt and the wet meadows
		{ x = -60, z = -330, rx = 80, rz = 90, rot = 10, h = 9, flat = 0.1 },
		{ x = -70, z = -60, rx = 74, rz = 90, rot = 0, h = 8, flat = 0.1 },
		{ x = -130, z = 150, rx = 80, rz = 60, rot = 0, h = 7, flat = 0 },
		-- the wet meadows' few swells, the downs by the south cliffs
		{ x = -330, z = -250, rx = 100, rz = 80, rot = 0, h = 3.5, flat = 0 },
		{ x = -620, z = -120, rx = 110, rz = 90, rot = 0, h = 4, flat = 0 },
		{ x = -460, z = 90, rx = 90, rz = 70, rot = 0, h = 3, flat = 0 },
		{ x = -820, z = 60, rx = 90, rz = 80, rot = 0, h = 6, flat = 0 },
		-- Mokre Łęgi's low mounds: dry ground over the flood
		{ x = -760, z = -330, rx = 80, rz = 64, rot = 20, h = 6, flat = 0.25 },
		{ x = -540, z = -420, rx = 60, rz = 50, rot = 0, h = 5, flat = 0.2 },
		{ x = -150, z = -440, rx = 54, rz = 60, rot = 0, h = 5, flat = 0.2 },
		{ x = -900, z = 40, rx = 56, rz = 60, rot = 0, h = 5, flat = 0.1 },
		{ x = -210, z = 60, rx = 60, rz = 56, rot = 0, h = 4.5, flat = 0.2 },
		{ x = -330, z = 430, rx = 100, rz = 56, rot = 0, h = 8, flat = 0 },
		{ x = -660, z = 400, rx = 110, rz = 60, rot = 0, h = 8, flat = 0 },
	},
	ridges = {},
	plateaus = {},
	gorges = {
		{
			wall = 21, -- 2026-12-25 (laki-wyglad): 24 before, low banks from the settlement
			pts = {
				{ x = 474, z = -560, half = 40, floor = 7 },
				{ x = 440, z = -510, half = 36, floor = 6.6 },
				{ x = 376, z = -444, half = 32, floor = 6 },
				{ x = 306, z = -372, half = 30, floor = 5.4 },
				{ x = 288, z = -284, half = 32, floor = 4.8 },
				{ x = 316, z = -190, half = 40, floor = 4.2 },
				{ x = 366, z = -90, half = 34, floor = 3.8 },
				{ x = 372, z = 0, half = 30, floor = 3.4 },
				{ x = 330, z = 110, half = 30, floor = 3 },
				{ x = 258, z = 226, half = 36, floor = 2.6 },
				{ x = 190, z = 330, half = 40, floor = 2.2 },
				{ x = 140, z = 392, half = 40, floor = 1.8 },
			},
		},
	},
	-- the boars' wallows of Mokre Łęgi (mud: `patches`)
	basins = {
		{ x = -640, z = -320, rx = 20, rz = 15, rot = 20, depth = 1.6, flat = 0.4 },
		{ x = -180, z = -340, rx = 18, rz = 14, rot = -30, depth = 1.5, flat = 0.4 },
		{ x = -220, z = 170, rx = 20, rz = 16, rot = 0, depth = 1.6, flat = 0.4 },
		{ x = -880, z = -360, rx = 18, rz = 14, rot = 60, depth = 1.5, flat = 0.4 },
	},
	-- round the reed pond: tussocks and shallow pools
	marshes = {
		{
			x = -580,
			z = 58,
			rx = 140,
			rz = 112,
			edge = 0.45,
			ragged = 0.28,
			level = 0.6,
			amp = 2.8,
			scale = 24,
			strength = 0.9,
			theme = "wet",
		},
	},
	flats = {
		{ x = SITES.banditCamp.x, z = SITES.banditCamp.z, r = 98, blend = 22 },
		{ x = SITES.wagon.x, z = SITES.wagon.z, r = 14, blend = 14 },
		{ x = SITES.settlement.x, z = SITES.settlement.z, r = 48, blend = 26 },
		{ x = SITES.oldWillows.x, z = SITES.oldWillows.z, r = 64, blend = 24 },
	},
	ramps = {
		-- the settlement's road into the canyon and out of it
		{
			w = 10,
			pts = {
				{ 130, -206 },
				{ 190, -212, 15 },
				{ 240, -214, 9.5 },
				{ 292, -205, 4.6 },
				{ 344, -193, 4.6 },
				{ 392, -181, 10 },
				{ 440, -164, 15.5 },
				{ 492, -139 },
			},
		},
		-- the goats' trail down the east wall
		{ w = 7, pts = { { 460, 204 }, { 400, 234, 13 }, { 344, 246, 7 }, { 292, 242, 3 } } },
	},
	crossings = {
		{ x = -385, z = -238, kind = "ford" }, -- Mokre Łęgi: the western path through its brook
		{ x = 327, z = -197, kind = "ford" }, -- the settlement's road through the brook
		{ x = 234, z = 295, kind = "ford" }, -- the path from the goats' trail to the south mouth
	},
	themes = {
		{ rect = { -1008, -596, -620, -230 }, theme = "carr" }, -- the lynxes' willow wood
		{ rect = { -1008, -596, -88, 300 }, theme = "wet" },
		{ rect = { 100, -600, 600, 420 }, theme = "gorge" },
		{ rect = { 600, -560, 1008, 480 }, theme = "copse" },
		{ rect = { -1008, 300, -88, 596 }, theme = "copse" },
	},
	defaultTheme = "meadow",
	themeJitter = 48,
	patches = {
		-- Mokre Łęgi: the wallows, the toads' mud and the trodden ground among the Old Willows
		{ x = -640, z = -320, r = 13, material = "Mud" },
		{ x = -180, z = -340, r = 11, material = "Mud" },
		{ x = -220, z = 170, r = 13, material = "Mud" },
		{ x = -880, z = -360, r = 11, material = "Mud" },
		{ x = SITES.oldWillows.x - 14, z = SITES.oldWillows.z + 22, r = 17, material = "Mud" },
		{ x = SITES.oldWillows.x, z = SITES.oldWillows.z, r = 50, material = "Ground" },
		{ x = SITES.banditCamp.x, z = SITES.banditCamp.z, r = 58, material = "Ground" },
		{ x = SITES.settlement.x, z = SITES.settlement.z, r = 17, material = "Ground" },
		{ x = SITES.wagon.x, z = SITES.wagon.z, r = 10, material = "Ground" },
	},
	materialRules = {
		-- the rim: beds of stone on the faces, turf on the ledges and in the gullies (bare earth only here and there)
		{ minRim = 1, minSlope = 36, mat = "@strata" },
		{ minRim = 1, minSlope = 26, minNoise = 0.56, mat = "Rock" },
		{ minRim = 1, minSlope = 26, maxNoise = 0.3, mat = "Ground" },
		{ minRim = 1, maxNoise = 0.5, mat = "LeafyGrass" },
		{ minRim = 1, mat = "Grass" },
		-- the canyon: beds of stone on its walls, scree at their feet, turf along the brook
		{ minSlope = 30, gorge = true, mat = "@strata" },
		{ minSlope = 14, gorge = true, minNoise = 0.45, mat = "Salt" },
		{ minSlope = 14, gorge = true, mat = "Ground" },
		{ gorge = true, minNoise = 0.7, mat = "Ground" },
		{ minSlope = 38, mat = "Rock" },
		{ minSlope = 30, minNoise = 0.5, mat = "Rock" },
		-- Mokre Łęgi: wet turf; mud only by the water (banks, shores), in the wallows and the marsh round the reed pond
		{ theme = "wet", marsh = true, minNoise = 0.62, mat = "Mud" },
		{ theme = "wet", maxNoise = 0.4, mat = "LeafyGrass" },
		{ minNoise = 0.72, mat = "LeafyGrass" },
		{ maxNoise = 0.3, mat = "LeafyGrass" },
		{ mat = "Grass" },
	},
	-- the beds of the canyon's and the rim's rock (rule material "@strata")
	strata = { period = 16, base = "Rock", bands = { { "Slate", 0.1, 0.36 }, { "Sandstone", 0.36, 0.7 } } },
	-- 2026-12-25 (laki-wyglad): fewer trees scattered one by one, the groves come from Data/LandGreens
	flora = {
		meadow = {
			spacing = 30,
			dense = 0.064,
			sparse = 0.003,
			clump = 0.58,
			kinds = { gnarledOak = 70, giantOak = 30 },
		},
		gorge = {
			spacing = 28,
			dense = 0.084,
			sparse = 0.003,
			clump = 0.58,
			kinds = { gnarledOak = 55, darkPine = 45 },
		},
		copse = {
			spacing = 23,
			dense = 0.11,
			sparse = 0.006,
			clump = 0.5,
			kinds = { gnarledOak = 50, darkPine = 35, giantOak = 15 },
		},
		wet = {
			spacing = 30,
			dense = 0.049,
			sparse = 0.003,
			clump = 0.58,
			kinds = { mossWillow = 70, gnarledOak = 30 },
		},
		carr = {
			spacing = 24,
			dense = 0.125,
			sparse = 0.006,
			clump = 0.5,
			kinds = { mossWillow = 65, gnarledOak = 35 },
		},
	},
	respawns = {
		{ x = 560, z = -76, lookX = 548, lookZ = -104 }, -- by the settlement's fire
	},
}

return table.freeze({
	shape = shape,
	areas = areas,
	sites = SITES,
})

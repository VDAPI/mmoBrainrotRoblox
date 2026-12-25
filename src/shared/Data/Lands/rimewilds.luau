--!strict
-- Szronowa Dzicz (the Rimewilds): the Frost Peaks' land west of their square (owner 2026-12-25: the larger Frost Peaks;
-- Data/Lands). Land-relative studs (x east, z south): world = local + (-1104, -4252), so its rectangle x -712..712,
-- z -992..992 is world x -1816..-392, z -5244..-3260. The Frost Peaks' own coordinates are (x - 1704, z) from here. East
-- it is open to the Ice Wolf Valley over 1070 studs; its south-east corner is shut by the wall over Szlak Olbrzymów, the
-- walked pass from the Duskwood, which stays on the square as it was. West, north and south its own mountains end it.
--
--   * The road (road 1) comes from the valley through the hunters' camp (peace, warm lanterns, a wagon stop) and
--     climbs a broad apron to the gate of the ice hold. Its whole strip is kept free of groups.
--   * North, Zbocza Yeti (frostpeak_slopes, 71-80): three benches of snow climbing to the yeti's caves (Data/WorldModels
--     yeti_caves) under the north wall, a glacier tongue coming down west of them; a way up, a way down and a loop east.
--   * South, Skały Harpii (frostpeak_harpyrocks, 76-83): white highlands with needles of rock, cut by a ravine whose
--     brook froze as it fell; it opens into the bowl of the harpies' rocks (Data/WorldModels harpy_rocks). Ways out: its
--     mouth, the western ramp (road 7), the southern one to the climbers' camp and the frozen tarn (road 6).
--   * West, Lodowa Warownia (frostpeak_icehold, 90-95, a party's ground): a shelf under the western wall for a fortress of
--     three courtyards, its gate east to the road (Data/WorldModels ice_hold_*).
-- Shape types: Data/Terrain/Types (Logic/RegionTerrain through Logic/LandTerrain); roads, areas: Data/Areas/Types.

local AreaTypes = require("../Areas/Types")
local ShapeTypes = require("../Terrain/Types")

type Site = AreaTypes.Site

local FORT_Y = 40 -- the hold's level
local BENCH_1, BENCH_2, BENCH_3 = 20, 34, 50 -- the yeti's benches
local HIGH_Y = 28 -- the harpies' highlands
local BOWL_Y = 8 -- the floor of their bowl

local SITES: { [string]: Site } = {
	peakHunters = { x = 330, z = -34, rot = 0 }, -- the fire of the hunters' camp, north of the road
	peakWagon = { x = 424, z = 62, rot = 0 }, -- level ground of the wagon stop (Data/Outposts hunters_camp)
	-- the origin of the hold's models (Data/WorldModels ice_hold_*; 311 x 392); the gate's face at x -212
	iceHold = { x = -398, z = -48, rot = 270 },
	-- Zbocza Yeti
	yetiDen = { x = 40, z = -745, rot = 180 }, -- Data/WorldModels yeti_caves: the bowl south, the gate of ice west
	avalanche = { x = -112, z = -500, rot = 160 }, -- the avalanche cone under the top bench's step
	yetiBoulders = { x = 250, z = -548, rot = 30 }, -- heaps of throwing boulders on the middle bench
	-- Skały Harpii
	harpyRocks = { x = -150, z = 660, rot = 295 }, -- Data/WorldModels harpy_rocks: its plaza towards the ravine
	frozenFalls = { x = 172, z = 452, rot = 180 }, -- the frozen fall on the ravine's north wall
	harpyQueen = { x = 118, z = 664, rot = 270 }, -- the Queen's Spire with the great nest
	climbersCamp = { x = 160, z = 634, rot = 40 }, -- the fallen climbers' camp at its foot
	tarn = { x = 420, z = 690, rot = 0 }, -- the frozen tarn in the needles
}

local ROADS: { AreaTypes.Road } = {
	-- 1 the main road: from the Ice Wolf Valley (the square's road 1 overlaps it) past the hunters' camp to the hold's gate
	{
		-- stylua: ignore
		points = {
			778, 2, 712, 2, 620, 10, 520, 22, 424, 24, 330, 18, 230, 0, 130, -40, 30, -64, -32, -64, -112, -52, -162, -48,
			-218, -48,
		},
		width = 14,
		material = "Ground",
	},
	-- 2 up the yeti's benches to the gate of ice of their caves
	{
		-- stylua: ignore
		points = {
			130, -40, 142, -120, 148, -200, 142, -290, 118, -372, 78, -450, 30, -530, -14, -604, -52, -640, -64, -684,
		},
		width = 9,
		material = "Salt",
	},
	-- 3 down again in the west, past the avalanche and the glacier's front
	{
		-- stylua: ignore
		points = {
			-14, -604, -100, -596, -180, -540, -226, -450, -222, -350, -186, -260, -142, -176, -96, -130, -36, -106, -18, -64,
		},
		width = 8,
		material = "Salt",
	},
	-- 4 the eastern loop over the middle bench
	{
		-- stylua: ignore
		points = {
			78, -450, 190, -474, 310, -480, 412, -440, 476, -352, 486, -256, 460, -160, 446, -70, 424, 24,
		},
		width = 8,
		material = "Salt",
	},
	-- 5 into the ravine, past the frozen fall to the harpies' bowl
	{
		-- stylua: ignore
		points = {
			520, 22, 530, 110, 510, 200, 446, 286, 366, 368, 266, 438, 160, 476, 70, 534, -10, 592, -64, 620,
		},
		width = 9,
		material = "Salt",
	},
	-- 6 the southern ramp: the climbers' camp, round the tarn through the needles and back to the ravine's mouth
	{
		-- stylua: ignore
		points = {
			266, 438, 250, 510, 236, 580, 226, 660, 268, 752, 370, 792, 480, 760, 540, 670, 548, 560, 530, 440, 512, 320,
			510, 200,
		},
		width = 7,
		material = "Salt",
	},
	-- 7 the western ramp: over the highlands under the hold and back to the main road
	{
		-- stylua: ignore
		points = {
			-10, 592, -56, 540, -108, 494, -196, 440, -290, 374, -330, 290, -300, 206, -226, 150, -150, 112, -96, 84, -40, 20, -18, -64,
		},
		width = 7,
		material = "Salt",
	},
	-- 8 the valley's southern way in (the square's road 2 overlaps it)
	{ points = { 778, 160, 712, 160, 620, 150, 530, 110 }, width = 9, material = "Salt" },
}

-- 2026-12-25: the grounds of this land (the ids of the Frost Peaks' own). Shares and counts belong to the monsters' thread.
local YETI: AreaTypes.Area = {
	id = "frostpeak_slopes",
	nameKey = "area.frostpeak_slopes",
	lv = { 71, 80 },
	kinds = { "yeti", "snowLeopard", "iceWolf" },
	rect = { -560, -930, 640, -212 },
	groups = 15,
	profile = "exp", -- S33: yeti families on the slopes
	arrive = { x = 479, z = -229 },
	landmark = { x = SITES.yetiDen.x, z = SITES.yetiDen.z },
	decor = "snowfield",
}

local HARPIES: AreaTypes.Area = {
	id = "frostpeak_harpyrocks",
	nameKey = "area.frostpeak_harpyrocks",
	lv = { 76, 83 },
	kinds = { "peakHarpy", "yeti" },
	rect = { -600, 124, 640, 900 },
	groups = 15,
	profile = "loot", -- S33: nests full of fallen climbers' gear
	arrive = { x = 624, z = 150 },
	landmark = { x = SITES.harpyQueen.x, z = SITES.harpyQueen.z },
	decor = "harpyrocks",
}

-- A party's ground: three courtyards in a row from the gate, the Elite's place at the end. (The healer is to be the ice
-- wraith, once the monsters' thread lets it into the game.)
local HOLD: AreaTypes.Area = {
	id = "frostpeak_icehold",
	nameKey = "area.frostpeak_icehold",
	lv = { 90, 95 },
	kinds = { "frozenKnight", "peakHarpy", "iceElemental" },
	rect = { -622, -212, -78, 78 },
	groups = 0, -- the party record's own
	arrive = { x = -94, z = -55 }, -- on the way up, well before the gate
	landmark = { x = -218, z = SITES.iceHold.z },
	decor = "icefort",
	party = {
		min = 2,
		max = 4,
		roles = { guard = "frozenKnight", shooter = "peakHarpy", healer = "iceElemental" },
		courtyards = {
			{ x = -277, z = -48, r = 32, groups = 2 },
			{ x = -361, z = -48, r = 36, groups = 3 },
			{ x = -445, z = -48, r = 34, groups = 3 },
		},
		elite = { kind = "iceWraith", x = -527, z = -48, floor = FORT_Y + 7 },
	},
}

-- The road's strip: no group within reach of it, so nobody on the way to a ground of their own level walks into another's.
local PEACE: { AreaTypes.Circle } = {}
do
	local p = ROADS[1].points
	for i = 1, #p - 3, 2 do
		local ax, az, bx, bz = p[i], p[i + 1], p[i + 2], p[i + 3]
		local n = math.ceil(math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2) / 40)
		for k = 0, n - 1 do
			local x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
			if x > -37 then -- (the way up beyond is the hold's own ground, its arrival on it)
				table.insert(PEACE, { x = math.floor(x + 0.5), z = math.floor(z + 0.5), r = 60 })
			end
		end
	end
end

local NPC_SPOTS: { [string]: AreaTypes.NpcSpot } = {
	-- S108: Eskil on the yeti's lowest bench, beside the road up to their caves, facing it
	horn = { x = 170, z = -300, facing = 90 },
	huntsman = { x = 334, z = -18, facing = 180 }, -- by the camp's fire, to the road
	furrier = { x = 311, z = -20, facing = 180 }, -- by the racks of pelts
}

local function atSite(name: string, lx: number, lz: number): (number, number)
	local s = SITES[name]
	local r = math.rad(s.rot)
	local c, sn = math.cos(r), math.sin(r)
	return s.x + c * lx + sn * lz, s.z - sn * lx + c * lz
end

local campX, campZ = atSite("climbersCamp", 0, -6)
campX, campZ = math.floor(campX + 0.5), math.floor(campZ + 0.5)
local cone, heaps = SITES.avalanche, SITES.yetiBoulders
local QUEST_ANCHORS: { AreaTypes.QuestAnchor } = {
	{ id = "climbers_camp", x = campX, z = campZ, y = 1, rot = SITES.climbersCamp.rot }, -- before the climbers' torn tent
	{ id = "fp_avalanche_horn", x = cone.x - 8, z = cone.z + 23, y = 1, rot = 341 }, -- the foot of the avalanche cone
	{ id = "fp_boulders_1", x = heaps.x - 4, z = heaps.z - 8, y = 1, rot = 0 }, -- round the heaps of throwing boulders
	{ id = "fp_boulders_2", x = heaps.x - 4, z = heaps.z + 8, y = 1, rot = 0 },
	{ id = "fp_boulders_3", x = heaps.x + 9, z = heaps.z, y = 1, rot = 0 },
}

-- The needles of the harpies' highlands (the Queen's Spire first: Logic/FrostpeakGen/Harpy nests on the first six).
local spires: { ShapeTypes.Spire } = {
	{ x = 118, z = 664, r = 20, h = 62, lean = 250, asym = 0.25, cap = "Snow" },
	{ x = -300, z = 540, r = 13, h = 42, lean = 200, asym = 0.25, cap = "Snow" },
	{ x = 20, z = 770, r = 14, h = 46, lean = 160, asym = 0.3, cap = "Snow" },
	{ x = -440, z = 620, r = 14, h = 44, lean = 90, asym = 0.25, cap = "Snow" },
	{ x = 330, z = 560, r = 12, h = 38, lean = 220, asym = 0.25, cap = "Snow" },
	{ x = -120, z = 330, r = 12, h = 36, lean = 30, asym = 0.2, cap = "Snow" },
	{ x = -420, z = 440, r = 12, h = 34, lean = 330, asym = 0.2, cap = "Snow" },
	{ x = 470, z = 610, r = 11, h = 32, lean = 60, asym = 0.2, cap = "Snow" },
	{ x = 40, z = 420, r = 11, h = 30, lean = 120, asym = 0.2, cap = "Snow" },
	{ x = 370, z = 262, r = 10, h = 26, lean = 10, asym = 0.2, cap = "Snow" },
	{ x = 590, z = 340, r = 11, h = 30, lean = 300, asym = 0.2, cap = "Snow" },
	{ x = -280, z = 800, r = 12, h = 38, lean = 160, asym = 0.25, cap = "Snow" },
	{ x = 400, z = 470, r = 9, h = 22, lean = 200, asym = 0.2, cap = "Snow" },
	{ x = 150, z = 790, r = 10, h = 28, lean = 40, asym = 0.2, cap = "Snow" },
}

local areas: AreaTypes.MapAreas = {
	map = "rimewilds",
	roads = ROADS,
	lakes = {},
	avoid = (function(): { AreaTypes.Circle }
		local list: { AreaTypes.Circle } = {
			{ x = SITES.peakHunters.x, z = SITES.peakHunters.z, r = 118 },
			{ x = SITES.peakWagon.x, z = SITES.peakWagon.z, r = 60 },
			{ x = SITES.yetiDen.x, z = SITES.yetiDen.z, r = 125 }, -- the caves' cliff, bowl and firs
			{ x = SITES.avalanche.x, z = SITES.avalanche.z, r = 30 },
			{ x = SITES.yetiBoulders.x, z = SITES.yetiBoulders.z, r = 16 },
			{ x = SITES.harpyRocks.x, z = SITES.harpyRocks.z, r = 124 }, -- the rock's plateau, ramp and spires
			{ x = SITES.frozenFalls.x, z = SITES.frozenFalls.z, r = 30 },
			{ x = SITES.harpyQueen.x, z = SITES.harpyQueen.z, r = 34 },
			{ x = SITES.climbersCamp.x, z = SITES.climbersCamp.z, r = 22 },
			{ x = SITES.tarn.x, z = SITES.tarn.z, r = 84 }, -- (no group on its ice)
			{ x = NPC_SPOTS.horn.x, z = NPC_SPOTS.horn.z, r = 35 },
		}
		for _, c in PEACE do
			table.insert(list, c)
		end
		return list
	end)(),
	caves = {},
	areas = { YETI, HARPIES, HOLD },
	sites = SITES,
	npcSpots = NPC_SPOTS,
	questAnchors = QUEST_ANCHORS,
}

-- The free edge (Logic/MapRim). Along the Frost Peaks' square the outline runs out past the rectangle; where it leaves
-- it both sides have the same points and no noise (Data/Terrain/frostpeak `rim`), so the two walls meet: at z -600, 470.
local rim = {
	seed = 4751,
	outline = {
		{ 822, -600 },
		{ 776, -600 },
		{ 712, -600 },
		{ 648, -600 },
		{ 596, -650 },
		{ 624, -750 },
		{ 560, -826 },
		{ 486, -716 },
		{ 436, -690 }, -- a spur of the north wall
		{ 384, -742 },
		{ 310, -884 },
		{ 190, -862 },
		{ 60, -884 },
		{ -50, -866 },
		{ -140, -800 },
		{ -186, -742 }, -- the rock between the caves and the glacier
		{ -238, -800 },
		{ -316, -920 }, -- the glacier's valley
		{ -430, -910 },
		{ -500, -810 },
		{ -440, -700 },
		{ -540, -610 },
		{ -626, -490 },
		{ -560, -400 },
		{ -440, -372 },
		{ -430, -320 }, -- the shoulder over the hold
		{ -560, -262 },
		{ -668, -220 },
		{ -676, -120 },
		{ -676, 20 },
		{ -668, 122 },
		{ -560, 176 },
		{ -440, 206 },
		{ -404, 252 }, -- and the southern one
		{ -450, 330 },
		{ -570, 380 },
		{ -650, 500 },
		{ -620, 620 },
		{ -480, 690 },
		{ -430, 790 },
		{ -350, 896 },
		{ -200, 850 },
		{ -90, 880 },
		{ -20, 850 },
		{ 26, 780 }, -- the spur between the rocks and the tarn
		{ 84, 800 },
		{ 150, 870 },
		{ 270, 884 },
		{ 400, 900 },
		{ 520, 850 },
		{ 590, 760 },
		{ 604, 640 },
		{ 582, 550 },
		{ 648, 470 },
		{ 712, 470 },
		{ 776, 470 },
		{ 822, 470 },
	},
	canyons = {},
	calm = {
		{ 712, -600, 110 },
		{ 712, 470, 110 },
		{ -670, -48, 200, 6 }, -- behind the hold
		{ 40, -870, 130, 8 }, -- behind the yeti's caves
	},
	moods = {
		{ -640, -330, 300, 1.4, 0.9 }, -- the black shoulder over the hold
		{ 40, -900, 300, 1.25, 0.9 }, -- the wall behind the caves
	},
	wobble = { amp = 24, scale = 150 },
	foot = { band = 40, h = 7 },
	cliff = { width = 38, h = 40, vary = 14 },
	peaks = { rise = 0.7, max = 64, amp = 16, scale = 130 },
	wall = 7,
}

local shape: ShapeTypes.Shape = {
	map = "rimewilds",
	seed = 4751,
	writer = { bottom = -24, top = 150, margin = 64 },
	rim = rim,
	rimTrees = 40,
	lakeLevel = -2,
	lakeDepth = 3,
	lakeShore = 10,
	swell = { amp = 5, scale = 300 },
	detail = { amp = 5, scale = 72 },
	fine = { amp = 0.8, scale = 16 },
	zones = {
		{ rect = { 200, -140, 480, 100 }, blend = 50, amp = 1.2 }, -- the hunters' camp
		{ rect = { -622, -220, -72, 130 }, blend = 40, amp = 1 }, -- the hold's shelf
		{ rect = { -560, -930, 640, -210 }, blend = 50, amp = 4 }, -- the benches
	},
	-- Lifts raise the ground in steps (the highest wins), as on the square.
	lifts = {
		-- the whole west, an even climb from the camp
		{ rect = { -712, -992, -120, 992 }, blend = 300, y = 15, ragged = 20, linear = true },
		-- the hold's apron, so that its way up is no dam
		{
			-- stylua: ignore
			poly = { -122, -170, -82, -110, -76, 10, -122, 80, -232, 150, -480, 190, -480, -290, -232, -240 },
			blend = 110,
			y = 23,
			ragged = 14,
		},
		-- its upper step, level with the road by the gate
		{ poly = { -140, -112, -140, 16, -230, 60, -230, -160 }, blend = 50, y = 32, ragged = 8 },
		-- the yeti's benches
		{
			-- stylua: ignore
			poly = { 660, -320, 570, -246, 500, -262, 430, -206, 340, -268, 270, -212, 200, -240, 90, -240, 20, -186, -70, -256, -150, -226, -220, -290, -300, -310, -600, -300, -600, -992, 660, -992 },
			blend = 44,
			y = BENCH_1,
			ragged = 26,
		},
		{
			-- stylua: ignore
			poly = { 560, -540, 480, -420, 430, -402, 350, -446, 290, -372, 210, -436, 150, -394, 80, -410, 10, -446, -60, -372, -130, -440, -180, -410, -260, -424, -330, -500, -420, -440, -500, -520, -600, -470, -600, -992, 560, -992 },
			blend = 30,
			y = BENCH_2,
			ragged = 24,
		},
		{
			-- stylua: ignore
			poly = { 320, -780, 256, -640, 180, -664, 104, -588, 40, -604, -20, -566, -130, -556, -190, -624, -260, -600, -330, -700, -330, -992, 320, -992 },
			blend = 26,
			y = BENCH_3,
			ragged = 18,
		},
		-- the harpies' highlands
		{
			-- stylua: ignore
			poly = { -560, 330, -440, 250, -280, 250, -130, 216, 40, 230, 180, 266, 300, 262, 380, 330, 390, 470, 320, 600, 300, 700, 210, 800, 100, 900, -500, 900 },
			blend = 76,
			y = HIGH_Y,
			ragged = 24,
		},
		-- the needles' ground round the tarn
		{ rect = { 330, 380, 640, 900 }, blend = 90, y = 14, ragged = 20 },
	} :: { any },
	hills = {
		{ x = 620, z = -120, rx = 80, rz = 90, rot = 10, h = 9, flat = 0.2 },
		{ x = 610, z = -400, rx = 60, rz = 90, rot = 0, h = 12, flat = 0.2 },
		{ x = 620, z = 230, rx = 60, rz = 80, rot = 0, h = 9, flat = 0.3 },
		{ x = 330, z = -330, rx = 80, rz = 40, rot = 10, h = 7, flat = 0.4 },
		{ x = -60, z = -310, rx = 70, rz = 40, rot = -10, h = 7, flat = 0.4 },
		{ x = 400, z = -620, rx = 80, rz = 60, rot = 20, h = 10, flat = 0.3 },
		{ x = -460, z = -400, rx = 60, rz = 70, rot = 0, h = 10, flat = 0.3 },
		{ x = 100, z = 130, rx = 110, rz = 50, rot = -10, h = 8, flat = 0.4 },
		{ x = 330, z = 170, rx = 70, rz = 45, rot = 20, h = 7, flat = 0.3 },
		{ x = -20, z = 310, rx = 80, rz = 40, rot = 10, h = 7, flat = 0.5 },
		{ x = -480, z = 520, rx = 60, rz = 80, rot = 0, h = 9, flat = 0.4 },
		{ x = -340, z = 700, rx = 60, rz = 60, rot = 0, h = 8, flat = 0.5 },
		{ x = 60, z = 780, rx = 90, rz = 50, rot = 0, h = 7, flat = 0.5 },
	},
	ridges = {
		-- the broken teeth between the benches' west and the hold
		{
			pts = { { -330, -330, 10, 30 }, { -400, -300, 34, 46 }, { -480, -286, 48, 54 }, { -580, -300, 40, 60 } },
			sharp = 1.2,
			jag = { amp = 9, wave = 34 },
			noGroups = true,
		},
	},
	plateaus = {
		-- the hold's shelf: pale scarps all round, the way up cut into the east one
		{
			-- stylua: ignore
			poly = {
				-194, -196, -162, -120, -162, 20, -196, 100, -242, 130, -322, 124, -412, 136, -512, 126, -612, 140, -720, 120,
				-720, -220, -612, -238, -512, -226, -412, -240, -312, -228, -236, -226,
			},
			cliff = { 14, 12, 12, 14, 12, 14, 12, 14, 20, 30, 30, 20, 14, 12, 14, 12 },
			y = FORT_Y,
			noise = 0.3,
		},
	},
	gorges = {
		-- the ravine of the frozen fall, down into the harpies' bowl
		{
			wall = 14,
			pts = {
				{ x = 450, z = 282, half = 26, floor = 8 },
				{ x = 366, z = 368, half = 28, floor = 6 },
				{ x = 266, z = 438, half = 30, floor = 5 },
				{ x = 160, z = 476, half = 30, floor = 6 },
				{ x = 70, z = 534, half = 28, floor = 7 },
				{ x = -10, z = 592, half = 34, floor = BOWL_Y },
				{ x = -70, z = 622, half = 44, floor = BOWL_Y },
			},
		},
	},
	basins = {
		{ x = 200, z = -330, rx = 40, rz = 24, rot = 0, depth = 3, flat = 0.3 },
		{ x = -200, z = 330, rx = 60, rz = 26, rot = -30, depth = 5, flat = 0.3 },
		{ x = -380, z = -560, rx = 50, rz = 30, rot = 10, depth = 4, flat = 0.3 },
	},
	marshes = {},
	flats = {
		{ x = SITES.peakHunters.x, z = SITES.peakHunters.z, r = 70, blend = 40 },
		{ x = SITES.peakWagon.x, z = SITES.peakWagon.z, r = 26, blend = 24 },
		{ x = SITES.yetiDen.x, z = SITES.yetiDen.z, r = 104, blend = 18, y = BENCH_3 },
		{ x = -60, z = -684, r = 40, blend = 34, y = BENCH_3 }, -- before the gate of ice
		{ x = SITES.yetiBoulders.x, z = SITES.yetiBoulders.z, r = 12, blend = 10 },
		{ x = SITES.harpyRocks.x, z = SITES.harpyRocks.z, r = 104, blend = 18, y = BOWL_Y },
		{ x = SITES.climbersCamp.x, z = SITES.climbersCamp.z, r = 14, blend = 10 },
		{ x = NPC_SPOTS.horn.x, z = NPC_SPOTS.horn.z, r = 12, blend = 12 },
	},
	ramps = {
		-- the way up to the hold: broad, straight, to the gate
		{
			w = 40,
			pts = { { -12, -64 }, { -56, -60 }, { -112, -52, 30 }, { -168, -48, FORT_Y }, { -232, -48, FORT_Y } },
		},
		-- up the benches
		{ w = 12, pts = { { 144, -136 }, { 148, -200, 12.5 }, { 142, -290, BENCH_1 }, { 138, -306, BENCH_1 } } },
		{ w = 12, pts = { { 134, -320, BENCH_1 }, { 118, -372, 26 }, { 78, -450, BENCH_2 }, { 70, -464, BENCH_2 } } },
		{ w = 12, pts = { { 58, -484, BENCH_2 }, { 30, -530, 40 }, { -14, -604, BENCH_3 }, { -30, -632, BENCH_3 } } },
		-- down in the west
		{
			w = 11,
			pts = {
				{ -24, -603, BENCH_3 },
				{ -100, -596, BENCH_3 },
				{ -180, -540, 40 },
				{ -214, -474, BENCH_2 },
				{ -226, -450, BENCH_2 },
				{ -222, -350, BENCH_1 + 2 },
				{ -200, -296 },
			},
		},
		-- and in the east
		{
			w = 11,
			pts = {
				{ 390, -450, BENCH_2 },
				{ 412, -440, BENCH_2 },
				{ 476, -352, BENCH_1 },
				{ 486, -256, BENCH_1 },
				{ 460, -160, 9 },
				{ 454, -124 },
			},
		},
		-- out of the ravine: south to the climbers, west over the highlands
		{ w = 10, pts = { { 266, 438, 5 }, { 250, 510, 17 }, { 236, 580, HIGH_Y }, { 232, 610 } } },
		{ w = 10, pts = { { -10, 592, BOWL_Y }, { -56, 540, 17.5 }, { -108, 494, HIGH_Y }, { -132, 480 } } },
	},
	crossings = {},
	themes = {
		{ rect = { -712, 130, 712, 992 }, theme = "harpyrocks" },
		{ rect = { -712, -992, 712, -390 }, theme = "snowfield" },
		{ rect = { -712, -250, -70, 150 }, theme = "icefort" },
	},
	defaultTheme = "snowforest",
	themeJitter = 40,
	patches = {
		{ x = SITES.peakHunters.x, z = SITES.peakHunters.z, r = 18, material = "Ground" },
		{ x = SITES.peakWagon.x, z = SITES.peakWagon.z, r = 16, material = "Ground" },
		{ x = SITES.climbersCamp.x, z = SITES.climbersCamp.z, r = 8, material = "Rock" },
		-- the brook that froze on its way to the fall
		{ x = 172, z = 424, x2 = 150, z2 = 340, r = 6, material = "Ice" },
		{ x = 150, z = 340, x2 = 178, z2 = 262, r = 5, material = "Ice" },
		{ x = 178, z = 262, x2 = 160, z2 = 200, r = 4, material = "Glacier" },
		{ x = 172, z = 452, x2 = 150, z2 = 470, r = 9, material = "Ice" },
		-- the trampled courtyards
		{ x = -277, z = -48, r = 46, material = "Salt" },
		{ x = -361, z = -48, r = 50, material = "Cobblestone" },
		{ x = -445, z = -48, r = 50, material = "Salt" },
		{ x = -534, z = -48, r = 34, material = "Cobblestone" },
	},
	materialRules = {
		{ glacier = true, minSlope = 30, mat = "Glacier" },
		{ glacier = true, minNoise = 0.68, mat = "Ice" },
		{ glacier = true, mat = "Glacier" },
		{ moraine = true, mat = "Salt" },
		{ ice = true, mat = "Ice" },
		{ minRim = 1, minSlope = 46, mat = "@strata" },
		{ minRim = 1, minSlope = 30, minNoise = 0.5, mat = "Slate" },
		{ minRim = 1, minSlope = 30, mat = "Rock" },
		{ minRim = 1, maxNoise = 0.14, mat = "Glacier" },
		{ minRim = 1, mat = "Snow" },
		{ minSlope = 48, theme = "icefort", maxNoise = 0.4, mat = "Glacier" },
		{ minSlope = 44, gorge = true, maxNoise = 0.36, mat = "Glacier" },
		{ minSlope = 48, mat = "@strata" },
		{ minSlope = 34, minNoise = 0.46, mat = "Slate" },
		{ minSlope = 34, mat = "Snow" },
		{ rock = true, minSlope = 22, mat = "Rock" },
		{ gorge = true, maxNoise = 0.22, mat = "Ice" },
		{ gorge = true, minNoise = 0.72, mat = "Rock" },
		{ theme = "snowfield", maxNoise = 0.14, mat = "Rock" },
		{ theme = "icefort", maxNoise = 0.2, mat = "Salt" },
		{ theme = "icefort", minNoise = 0.8, mat = "Ice" },
		{ theme = "harpyrocks", maxNoise = 0.18, mat = "Rock" },
		{ theme = "snowforest", minNoise = 0.84, mat = "Ground" },
		{ mat = "Snow" },
	},
	-- the Frost Peaks' own trees (Data/Terrain/frostpeak), wider apart: every trunk of a land is a part of the server's
	flora = {
		snowforest = {
			spacing = 21,
			dense = 0.44,
			sparse = 0.06,
			clump = 0.48,
			kinds = { snowPine = 90, frozenDead = 10 },
		},
		snowfield = {
			spacing = 25,
			dense = 0.28,
			sparse = 0.03,
			clump = 0.52,
			kinds = { snowPine = 76, frozenDead = 24 },
		},
		harpyrocks = {
			spacing = 27,
			dense = 0.24,
			sparse = 0.03,
			clump = 0.55,
			kinds = { snowPine = 70, frozenDead = 30 },
		},
		icefort = {
			spacing = 27,
			dense = 0.14,
			sparse = 0.02,
			clump = 0.58,
			kinds = { frozenDead = 70, snowPine = 30 },
		},
	},
	respawns = {
		{ x = 346, z = -8, lookX = SITES.peakHunters.x, lookZ = SITES.peakHunters.z }, -- by the hunters' fire
	},
	fallback = "Snow",
	capMaterial = "Snow",
	strata = { period = 9, base = "Slate", bands = { { "Basalt", 0.55, 0.68 } } },
	spires = spires,
	winds = {
		{ rect = { -712, -992, 712, 992 }, blend = 10, dir = 100, strength = 0.3, gust = 0.3 },
		{ rect = { -712, -992, 712, -400 }, blend = 80, dir = 110, strength = 0.5, gust = 0.5 },
		{ rect = { -712, 200, 712, 992 }, blend = 80, dir = 80, strength = 0.5, gust = 0.9 }, -- gusts in the needles
	},
	frozenLakes = {
		{
			lobes = {
				{ x = 410, z = 690, rx = 62, rz = 44, rot = 10 },
				{ x = 450, z = 664, rx = 40, rz = 34, rot = 0 },
			},
			ice = 9,
			depth = 8,
			ragged = 6,
			shore = 12,
		},
	},
	glaciers = {
		-- the tongue between the benches and the western wall
		{
			pts = {
				{ -390, -980, 60, 108 },
				{ -384, -880, 54, 92 },
				{ -372, -770, 46, 76 },
				{ -352, -660, 40, 60 },
				{ -336, -580, 32, 48 },
			},
			underRim = true,
			bulge = 4,
			side = 26,
			front = 18,
			seracs = 4,
			seracReach = 40,
			moraine = 3,
			moraineW = 12,
		},
	} :: { ShapeTypes.Glacier },
}

return table.freeze({
	shape = shape,
	areas = areas,
	sites = SITES,
	-- the ores and herbs of both grounds: mithril in the benches' outcrops and at the needles, frostleaf between them
	nodes = {
		{ kind = "vein_mithril", area = "frostpeak_slopes", count = 8 },
		{ kind = "bush_frostleaf", area = "frostpeak_slopes", count = 5 },
		{ kind = "vein_mithril", area = "frostpeak_harpyrocks", count = 5 },
		{ kind = "bush_frostleaf", area = "frostpeak_harpyrocks", count = 7 },
	},
	life = {
		-- the powder avalanche down the top bench's step, steam at the yeti's burrows, snow torn off the walls
		{ kind = "avalanche", x = -126, z = -538, up = 26, r = 30 },
		{ kind = "steam", x = 14, z = -700, up = 2 },
		{ kind = "snowPlume", x = -470, z = -286, up = 4 },
		{ kind = "icicleDust", x = 172, z = 444, up = 14 },
		{ kind = "smoke", x = 330, z = -34, up = 2 },
		-- eagles over the needles, yellow glints in the nests at night
		{ kind = "eagles", x = 118, z = 664, up = 40, r = 60 },
		{ kind = "eagles", x = -300, z = 540, up = 60, r = 60 },
		{ kind = "harpyGlint", x = -300, z = 540, up = -6 },
		{ kind = "harpyGlint", x = 20, z = 770, up = -6 },
		{ kind = "harpyGlint", x = -440, z = 620, up = -6 },
		{ kind = "harpyGlint", x = 330, z = 560, up = -6 },
	} :: { any },
})

--!strict
-- Stary Bór (the Old Wood): the Duskwood's land west of its square (owner 2026-12-25: the larger Duskwood; Data/Lands).
-- Land-relative studs (x east, z south): world = local + (-2088, -2052), so its rectangle x -712..712, z -1024..1024 is
-- world x -2800..-1376, z -3076..-1028. The Duskwood's own coordinates are (x - 1688, z - 100) from here. East it is open
-- to the Duskwood's square over 1166 studs; west, south and north its own cliffs end the world.
--
--   * The road (road 1) comes from the square's Dusk Gate through the foresters' hamlet (peace, warm lanterns, a wagon
--     stop) and ends before the gate of the cult's fortress on its rise. Its whole strip is kept free of groups.
--   * South, Niedźwiedzi Jar (duskwood_bearhollow, 21-29): high mossy woods cut by a winding gorge from the lost hunters'
--     camp down to the black bears' home (Data/WorldModels bear_hollow). Ways out of the gorge: its head (road 4), the
--     western ramp (road 5) and the southern one into the back woods (road 6).
--   * North-east, Krwawe Urwiska (duskwood_bloodcliffs, 38-45): a red scarp over the road, a ravine climbing through it
--     to the bats' bowl (Data/WorldModels bat_cliffs) on the plateau, a second way down over the western scarp.
--   * North-west, Twierdza Kultu (duskwood_cultfortress, 35-40, a party's ground): a level rise for a walled fortress of
--     three courtyards; until its models come a ring of stakes (Logic/LandGenOldwood).
-- Shape types: Data/Terrain/Types (Logic/RegionTerrain through Logic/LandTerrain); roads, areas: Data/Areas/Types.

local AreaTypes = require("../Areas/Types")
local ShapeTypes = require("../Terrain/Types")
local WorldModels = require("../../Logic/WorldModels")

type Site = AreaTypes.Site

local CLIFF_Y = 26 -- top of the Blood Cliffs
local FORT_Y = 18 -- the fortress's level

local SITES: { [string]: Site } = {
	woodHamlet = { x = 352, z = 58, rot = 0 }, -- the fire on the hamlet's green, north of the road
	woodWagon = { x = 420, z = 142, rot = 0 }, -- level ground of the wagon stop (Data/Outposts lumber_hamlet)
	-- the origin of the fortress's models (Data/WorldModels cult_fortress_*; 311 x 392); the gate's face at z -230
	cultFortress = { x = -272, z = -416, rot = 180 },
	-- Niedźwiedzi Jar
	lostCamp = { x = 303, z = 342, rot = 30 }, -- the lost hunters' camp at the head of the gorge
	bearHollow = { x = -240, z = 730, rot = 301.5 }, -- Data/WorldModels bear_hollow
	-- Krwawe Urwiska
	batRoost = { x = 352, z = -330, rot = 270 }, -- under the ravine's western wall, the bats' overhang over it
	batCliffs = { x = 400, z = -700, rot = 160 }, -- Data/WorldModels bat_cliffs
}

local ROADS: { AreaTypes.Road } = {
	-- 1 the main road: from the Duskwood's square (its road starts at the same points) through the hamlet to the fortress
	{
		-- stylua: ignore
		points = {
			778, 100, 712, 100, 640, 100, 560, 106, 470, 112, 368, 104, 250, 96, 130, 70, 10, 36, -120, 14, -210, -4,
			-262, -46, -272, -110, -272, -170, -272, -236,
		},
		width = 12,
		material = "Ground",
	},
	-- 2 the ravine's road: up through the red cliffs to the bats' arch
	{
		-- stylua: ignore
		points = {
			470, 112, 462, 30, 444, -60, 430, -150, 412, -240, 372, -330, 380, -420, 428, -500, 430, -560, 392, -612,
			376, -632,
		},
		width = 9,
		material = "Ground",
	},
	-- 3 the way back from the bowl over the western scarp to the main road
	{
		-- stylua: ignore
		points = {
			392, -612, 320, -590, 236, -606, 170, -600, 100, -574, 44, -520, 10, -430, 6, -320, 28, -200, 26, -80, 10, 36,
		},
		width = 7,
		material = "Ground",
	},
	-- 4 into Niedźwiedzi Jar: past the lost camp down the gorge to the bears' home
	{
		-- stylua: ignore
		points = {
			560, 106, 548, 190, 500, 262, 430, 318, 350, 326, 278, 372, 200, 432, 100, 484, 10, 548, -70, 610, -130, 660,
		},
		width = 8,
		material = "Ground",
	},
	-- 5 out of the gorge by its western ramp and round the high woods back to the road under the fortress
	{
		-- stylua: ignore
		points = {
			10, 548, -50, 498, -120, 452, -210, 420, -320, 370, -400, 270, -410, 160, -350, 60, -262, -46,
		},
		width = 7,
		material = "Ground",
	},
	-- 6 the southern ramp, through the back woods past the pond to the way in
	{
		-- stylua: ignore
		points = {
			100, 484, 128, 556, 170, 640, 270, 716, 390, 720, 490, 660, 560, 560, 580, 440, 548, 320, 500, 262,
		},
		width = 6,
		material = "Ground",
	},
}

-- 2026-12-25: the grounds of this land (the ids of the Duskwood's own). Shares and counts belong to the monsters' thread.
local BEARS: AreaTypes.Area = {
	id = "duskwood_bearhollow",
	nameKey = "area.duskwood_bearhollow",
	lv = { 21, 29 },
	kinds = { "blackBear", "spectralStag" },
	mix = { blackBear = 0.6, spectralStag = 0.4 },
	rect = { -548, 176, 640, 900 },
	groups = 18,
	profile = "loot", -- S33: the hollow keeps the gear of lost hunters
	arrive = { x = 547, z = 192 },
	landmark = { x = SITES.lostCamp.x, z = SITES.lostCamp.z },
	decor = "hollow",
}

local BATS: AreaTypes.Area = {
	id = "duskwood_bloodcliffs",
	nameKey = "area.duskwood_bloodcliffs",
	lv = { 38, 45 },
	kinds = { "bloodBat", "gargoyle" },
	mix = { bloodBat = 0.6, gargoyle = 0.4 },
	rect = { 16, -900, 640, -84 },
	groups = 13,
	arrive = { x = 437, z = -102 },
	landmark = { x = SITES.batRoost.x, z = SITES.batRoost.z },
	decor = "cliffs",
}

-- A party's ground: three courtyards in a row from the gate, the Elite's place at the end.
local FORTRESS: AreaTypes.Area = {
	id = "duskwood_cultfortress",
	nameKey = "area.duskwood_cultfortress",
	lv = { 35, 40 },
	kinds = { "skeletonGuard", "darkCultist", "necromancer" },
	rect = { -452, -640, -92, -96 },
	groups = 0, -- the party record's own
	arrive = { x = -272, z = -138 }, -- on the way up, well before the gate
	landmark = { x = SITES.cultFortress.x, z = -236 },
	decor = "cult",
	party = {
		min = 2,
		max = 4,
		roles = { guard = "skeletonGuard", shooter = "darkCultist", healer = "necromancer" },
		courtyards = {
			{ x = -272, z = -295, r = 32, groups = 2 },
			{ x = -272, z = -379, r = 36, groups = 3 },
			{ x = -272, z = -463, r = 34, groups = 3 },
		},
		elite = { kind = "necromancer", x = -272, z = -545, floor = FORT_Y + 7 },
	},
}

-- The road's strip: no group within reach of it, so nobody on the way to a ground of their own level walks into another's.
local PEACE: { AreaTypes.Circle } = {}
do
	local p = ROADS[1].points
	for i = 1, #p - 3, 2 do
		local ax, az, bx, bz = p[i], p[i + 1], p[i + 2], p[i + 3]
		if az > -60 then
			local n = math.ceil(math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2) / 40)
			for k = 0, n - 1 do
				local x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
				table.insert(PEACE, { x = math.floor(x + 0.5), z = math.floor(z + 0.5), r = 60 })
			end
		end
	end
end

local NPC_SPOTS: { [string]: AreaTypes.NpcSpot } = {
	beekeeper = { x = 446, z = 340, facing = 60 }, -- by the way into the gorge, over the lost camp
	mason = { x = 456, z = -72, facing = 100 }, -- beside the road at the ravine's mouth
	forewoman = { x = 355, z = 75, facing = 180 }, -- by the hamlet's fire, to the road
	sawyer = { x = 331, z = 80, facing = 180 }, -- by the trunk on the trestles
}

local function atSite(name: string, lx: number, lz: number): (number, number)
	local s = SITES[name]
	local r = math.rad(s.rot)
	local c, sn = math.cos(r), math.sin(r)
	return s.x + c * lx + sn * lz, s.z - sn * lx + c * lz
end

local campX, campZ = atSite("lostCamp", -3, -7)
local QUEST_ANCHORS: { AreaTypes.QuestAnchor } = {
	-- the broken chest and the crossbow of the lost hunters
	{ id = "lost_camp", x = campX, z = campZ, y = 1.5, rot = SITES.lostCamp.rot },
	{ id = "dw_hive_2", x = 160, z = 446, y = 2, rot = 0 }, -- on the gorge's floor
	{ id = "dw_hive_3", x = -36, z = 592, y = 2, rot = 0 }, -- its western end
	-- the shoring of the ravine's road, on its verge (the props lean on the wall)
	{ id = "dw_shore_1", x = 422, z = -168, y = 2, rot = 270 },
	{ id = "dw_shore_2", x = 404, z = -236, y = 2, rot = 270 },
	{ id = "dw_shore_3", x = 392, z = -386, y = 2, rot = 90 },
}

local areas: AreaTypes.MapAreas = {
	map = "oldwood",
	roads = ROADS,
	lakes = {
		{ x = 470, z = 566, r = 34 }, -- the forest pond in the back woods
	},
	avoid = (function(): { AreaTypes.Circle }
		local list: { AreaTypes.Circle } = {
			{ x = SITES.woodHamlet.x, z = SITES.woodHamlet.z, r = 118 },
			{ x = SITES.woodWagon.x, z = SITES.woodWagon.z, r = 60 },
			{ x = SITES.lostCamp.x, z = SITES.lostCamp.z, r = 30 },
			{ x = SITES.bearHollow.x, z = SITES.bearHollow.z, r = 148 },
			{ x = SITES.batCliffs.x, z = SITES.batCliffs.z, r = 96 },
			{ x = SITES.batRoost.x, z = SITES.batRoost.z, r = 22 },
			{ x = NPC_SPOTS.beekeeper.x, z = NPC_SPOTS.beekeeper.z, r = 26 },
			{ x = NPC_SPOTS.mason.x, z = NPC_SPOTS.mason.z, r = 34 },
		}
		for _, c in PEACE do
			table.insert(list, c)
		end
		return list
	end)(),
	caves = {},
	areas = { BEARS, BATS, FORTRESS },
	sites = SITES,
	npcSpots = NPC_SPOTS,
	questAnchors = QUEST_ANCHORS,
	lairs = {
		-- in the bat cliffs' bowl (Data/WorldModels bat_cliffs camp.elite)
		WorldModels.hideout("duskwood", "bat_cliffs", {
			id = "duskwood_gallowsknoll",
			nameKey = "lair.duskwood_gallowsknoll.name",
			area = "duskwood_bloodcliffs",
			rot = 160,
			lv = { 42, 44 },
			elite2 = "bloodBat",
			guards = { "bloodBat", "gargoyle" },
			guardGroups = 2,
			nodes = { "vein_silver", "bush_moonpetal" },
			theme = "deadring",
		}, "oldwood"),
	},
}

-- The free edge (Logic/MapRim). Along the Duskwood's square the outline runs out past the rectangle; where it leaves it
-- both sides have the same points and no noise (Data/Terrain/duskwood `rim`), so the two walls meet: at z -230 and 936.
local rim = {
	seed = 2512,
	outline = {
		{ 822, -230 },
		{ 776, -230 },
		{ 712, -230 },
		{ 648, -230 },
		{ 612, -270 },
		{ 636, -370 },
		{ 604, -480 },
		{ 640, -600 },
		{ 608, -720 },
		{ 622, -830 },
		{ 530, -908 },
		{ 410, -880 },
		{ 290, -914 },
		{ 170, -876 },
		{ 60, -800 },
		{ -30, -700 },
		{ -110, -716 },
		{ -200, -690 },
		{ -320, -712 },
		{ -440, -690 },
		{ -540, -620 },
		{ -560, -500 },
		{ -530, -370 },
		{ -580, -240 },
		{ -556, -110 },
		{ -610, 20 },
		{ -574, 150 },
		{ -628, 290 },
		{ -580, 420 },
		{ -616, 560 },
		{ -560, 700 },
		{ -470, 800 },
		{ -400, 890 },
		{ -250, 902 },
		{ -110, 876 },
		{ 20, 920 },
		{ 150, 880 },
		{ 290, 916 },
		{ 420, 872 },
		{ 540, 920 },
		{ 640, 936 },
		{ 712, 936 },
		{ 776, 936 },
		{ 822, 936 },
	},
	canyons = {},
	calm = {
		{ 712, -230, 110 },
		{ 712, 936, 110 },
	},
	moods = {
		{ 400, -900, 330, 1.35, 0.9 }, -- the wall behind the bats' cliffs
		{ -300, -720, 300, 1.5, 0.8 }, -- the black tooth over the fortress
	},
	wobble = { amp = 26, scale = 140 },
	foot = { band = 50, h = 6 },
	cliff = { width = 34, h = 26, vary = 10 },
	peaks = { rise = 0.4, max = 32, amp = 10, scale = 120 },
	wall = 7,
}

local fort = SITES.cultFortress

local shape: ShapeTypes.Shape = {
	map = "oldwood",
	seed = 2512,
	writer = { bottom = -24, top = 64, margin = 64 },
	rim = rim,
	rimTrees = 60,
	lakeLevel = 1,
	lakeDepth = 5,
	lakeShore = 16,
	swell = { amp = 7, scale = 280 },
	detail = { amp = 7, scale = 68 },
	fine = { amp = 1.4, scale = 16 },
	zones = {
		{ rect = { 240, -20, 480, 170 }, blend = 60, amp = 1.4 }, -- the hamlet
		{ rect = { -460, -620, -80, -60 }, blend = 50, amp = 2 }, -- the fortress's rise
		{ rect = { 100, -900, 660, -210 }, blend = 40, amp = 5 }, -- the cliffs' plateau
		{ rect = { -560, 200, 640, 900 }, blend = 60, amp = 8 }, -- the bears' high woods
	},
	-- Niedźwiedzi Jar's high woods, the gorge cut through them
	lifts = {
		{
			-- stylua: ignore
			poly = {
				-420, 430, -260, 370, -60, 360, 120, 330, 250, 300, 350, 390, 370, 500, 330, 640, 180, 770, 20, 830,
				-160, 860, -380, 820, -470, 640,
			},
			blend = 120,
			y = 10,
			ragged = 14,
		},
	},
	hills = {
		-- the woods between the hamlet and the square
		{ x = 620, z = -60, rx = 80, rz = 80, rot = 20, h = 8, flat = 0.2 },
		{ x = 640, z = 330, rx = 60, rz = 90, rot = 0, h = 8, flat = 0.3 },
		{ x = 640, z = 760, rx = 70, rz = 80, rot = 0, h = 8, flat = 0.2 },
		-- north of the road, under the red cliffs
		{ x = 250, z = -90, rx = 90, rz = 50, rot = 10, h = 6, flat = 0.3 },
		{ x = 120, z = -60, rx = 60, rz = 60, rot = 0, h = 5, flat = 0.1 },
		{ x = -50, z = -160, rx = 60, rz = 80, rot = 0, h = 8, flat = 0.3 },
		{ x = -40, z = -560, rx = 50, rz = 90, rot = 10, h = 9, flat = 0.3 },
		-- west and south of the fortress
		{ x = -450, z = -60, rx = 80, rz = 80, rot = 0, h = 9, flat = 0.3 },
		{ x = -500, z = 160, rx = 60, rz = 90, rot = 0, h = 10, flat = 0.2 },
		{ x = -200, z = 180, rx = 110, rz = 70, rot = 10, h = 9, flat = 0.4 },
		{ x = 60, z = 180, rx = 100, rz = 50, rot = -10, h = 7, flat = 0.3 },
		-- terraces of the high woods
		{ x = -470, z = 520, rx = 70, rz = 90, rot = 0, h = 7, flat = 0.5 },
		{ x = -20, z = 410, rx = 70, rz = 40, rot = -20, h = 6, flat = 0.5 },
		{ x = 40, z = 760, rx = 90, rz = 60, rot = 10, h = 7, flat = 0.5 },
		{ x = 330, z = 830, rx = 80, rz = 50, rot = 0, h = 7, flat = 0.4 },
		-- on the cliffs' plateau
		{ x = 230, z = -440, rx = 60, rz = 90, rot = 0, h = 6, flat = 0.5 },
		{ x = 530, z = -420, rx = 40, rz = 80, rot = 0, h = 6, flat = 0.5 },
		{ x = 210, z = -770, rx = 70, rz = 50, rot = 20, h = 6, flat = 0.4 },
	},
	ridges = {},
	plateaus = {
		-- Krwawe Urwiska: the red scarp over the road (south) and over the woods (west); the rest runs under the rim
		{
			-- stylua: ignore
			poly = {
				700, -250, 560, -206, 480, -184, 400, -196, 310, -178, 226, -200, 140, -190, 112, -290, 134, -400, 104, -510,
				136, -640, 96, -760, 120, -960, 700, -960,
			},
			cliff = { 8, 7, 7, 7, 7, 7, 7, 7, 7, 7, 8, 40, 60, 60 },
			y = CLIFF_Y,
			noise = 1.6,
		},
		-- the fortress's rise: dark steep banks all round, the approach cut into the south one
		{
			-- stylua: ignore
			poly = {
				-400, -200, -144, -204, -104, -238, -88, -300, -98, -420, -90, -520, -104, -600, -150, -640,
				-272, -652, -394, -640, -440, -600, -454, -510, -444, -420, -458, -300, -440, -236,
			},
			cliff = { 14, 12, 12, 12, 14, 12, 14, 22, 24, 14, 12, 14, 12, 12, 12 },
			y = FORT_Y,
			noise = 0.4,
		},
	},
	gorges = {
		-- the ravine through the red cliffs, climbing north
		{
			wall = 12,
			pts = {
				{ x = 434, z = -130, half = 30, floor = 6 },
				{ x = 418, z = -230, half = 24, floor = 8 },
				{ x = 374, z = -330, half = 26, floor = 12 },
				{ x = 382, z = -420, half = 23, floor = 16 },
				{ x = 430, z = -500, half = 25, floor = 20 },
				{ x = 432, z = -560, half = 28, floor = 23.5 },
				{ x = 400, z = -606, half = 34, floor = 26 },
			},
		},
		-- Niedźwiedzi Jar
		{
			wall = 14,
			pts = {
				{ x = 376, z = 322, half = 20, floor = 7 },
				{ x = 300, z = 356, half = 26, floor = 4.5 },
				{ x = 200, z = 432, half = 26, floor = 2 },
				{ x = 100, z = 484, half = 28, floor = 0 },
				{ x = 10, z = 548, half = 28, floor = -2 },
				{ x = -70, z = 610, half = 30, floor = -4 },
				{ x = -140, z = 666, half = 34, floor = -5 },
				{ x = -200, z = 706, half = 40, floor = -5 },
			},
		},
	},
	basins = {
		{ x = -300, z = 250, rx = 52, rz = 26, rot = 20, depth = 5, flat = 0.3 }, -- a dell under the high woods
		{ x = 200, z = 230, rx = 60, rz = 20, rot = -12, depth = 5, flat = 0.3 },
		{ x = 590, z = 840, rx = 40, rz = 24, rot = 0, depth = 4, flat = 0.3 },
		{ x = 60, z = -260, rx = 26, rz = 60, rot = 8, depth = 4, flat = 0.3 }, -- under the western scarp
	},
	marshes = {},
	flats = {
		{ x = SITES.woodHamlet.x, z = SITES.woodHamlet.z, r = 78, blend = 40 },
		{ x = SITES.woodWagon.x, z = SITES.woodWagon.z, r = 26, blend = 24 },
		{ x = SITES.lostCamp.x, z = SITES.lostCamp.z, r = 16, blend = 10 },
		{ x = SITES.bearHollow.x, z = SITES.bearHollow.z, r = 106, blend = 16, y = -5 },
		{ x = SITES.batCliffs.x, z = SITES.batCliffs.z, r = 84, blend = 16, y = CLIFF_Y },
		{ x = NPC_SPOTS.beekeeper.x, z = NPC_SPOTS.beekeeper.z, r = 9, blend = 10 },
		{ x = NPC_SPOTS.mason.x, z = NPC_SPOTS.mason.z, r = 9, blend = 12 },
	},
	ramps = {
		-- the approach of the fortress: broad, straight, up to the gate
		{
			w = 38,
			pts = { { -270, -60 }, { -272, -100 }, { -272, -152, 13 }, { -272, -196, FORT_Y }, { -272, -250, FORT_Y } },
		},
		-- from the bats' plateau down the western scarp
		{ w = 9, pts = { { 236, -606 }, { 190, -604, 24 }, { 130, -586, 17 }, { 84, -560, 11 }, { 44, -520 } } },
		-- out of the bears' gorge: west into the high woods, south into the back woods
		{ w = 9, pts = { { 10, 548, -1.5 }, { -40, 505, 3 }, { -90, 470, 8 }, { -140, 445 } } },
		{ w = 9, pts = { { 100, 484, 0.5 }, { 116, 530, 3.5 }, { 138, 580, 8 }, { 160, 624 } } },
	},
	crossings = {},
	themes = {
		{ rect = { 60, -1024, 712, -100 }, theme = "cliffs" },
		{ rect = { -500, -800, -60, -60 }, theme = "cult" },
		{ rect = { -712, 200, 712, 1024 }, theme = "hollow" },
	},
	defaultTheme = "forest",
	themeJitter = 44,
	patches = {
		{ x = SITES.woodHamlet.x, z = SITES.woodHamlet.z, r = 20, material = "Ground" },
		{ x = SITES.woodWagon.x, z = SITES.woodWagon.z, r = 18, material = "Ground" },
		{ x = SITES.lostCamp.x, z = SITES.lostCamp.z, r = 12, material = "Ground" },
		-- the trodden courtyards
		{ x = fort.x, z = -295, r = 46, material = "Ground" },
		{ x = fort.x, z = -379, r = 50, material = "Ground" },
		{ x = fort.x, z = -463, r = 50, material = "Ground" },
		{ x = fort.x, z = -552, r = 34, material = "Ground" },
	},
	materialRules = {
		{ minRim = 1, minSlope = 38, theme = "cliffs", mat = "Sandstone" },
		{ minRim = 1, minSlope = 38, minNoise = 0.6, mat = "Rock" },
		{ minRim = 1, minSlope = 38, mat = "Slate" },
		{ minRim = 1, minSlope = 24, minNoise = 0.45, mat = "Rock" },
		{ minRim = 1, minSlope = 24, mat = "Ground" },
		{ minRim = 1, maxNoise = 0.34, mat = "Mud" },
		{ minRim = 1, mat = "LeafyGrass" },
		{ minSlope = 34, theme = "cliffs", minNoise = 0.62, mat = "Slate" },
		{ minSlope = 34, theme = "cliffs", mat = "Sandstone" },
		{ minSlope = 40, theme = "cult", mat = "Slate" },
		{ minSlope = 36, gorge = true, mat = "Slate" },
		{ minSlope = 40, mat = "Rock" },
		{ minSlope = 24, theme = "cliffs", mat = "Sandstone" },
		{ minSlope = 12, maxSlope = 24, theme = "cliffs", minNoise = 0.48, mat = "Rock" },
		{ minSlope = 26, gorge = true, mat = "Rock" },
		{ minSlope = 30, minNoise = 0.5, mat = "Rock" },
		{ theme = "cliffs", minNoise = 0.64, mat = "Rock" },
		{ theme = "cliffs", maxNoise = 0.26, mat = "LeafyGrass" },
		{ theme = "cliffs", mat = "Ground" },
		{ theme = "hollow", gorge = true, minNoise = 0.55, mat = "Ground" },
		{ theme = "hollow", minNoise = 0.72, mat = "Ground" },
		{ theme = "cult", minNoise = 0.5, mat = "Ground" },
		{ theme = "cult", maxNoise = 0.25, mat = "Mud" },
		{ minNoise = 0.76, mat = "Mud" },
		{ maxNoise = 0.24, mat = "Ground" },
		{ mat = "LeafyGrass" },
	},
	-- the Duskwood's own trees (Data/Terrain/duskwood), wider apart: every trunk of a land is a part of the server's
	flora = {
		forest = {
			spacing = 18,
			dense = 0.36,
			sparse = 0.05,
			clump = 0.46,
			kinds = { gnarledOak = 42, darkPine = 46, duskDead = 12 },
		},
		hollow = {
			spacing = 18,
			dense = 0.36,
			sparse = 0.05,
			clump = 0.46,
			kinds = { gnarledOak = 38, darkPine = 46, duskDead = 10, giantOak = 6 },
		},
		cliffs = {
			spacing = 22,
			dense = 0.14,
			sparse = 0.02,
			clump = 0.58,
			kinds = { duskDead = 55, darkPine = 45 },
		},
		cult = {
			spacing = 21,
			dense = 0.18,
			sparse = 0.03,
			clump = 0.54,
			kinds = { duskDead = 60, darkPine = 40 },
		},
	},
	respawns = {
		{ x = 372, z = 82, lookX = SITES.woodHamlet.x, lookZ = SITES.woodHamlet.z }, -- by the hamlet's fire
	},
}

return table.freeze({
	shape = shape,
	areas = areas,
	sites = SITES,
	-- the ores and herbs that moved with the grounds: silver in the red cliffs, iron and nightshade in the bears' woods
	nodes = {
		{ kind = "vein_silver", area = "duskwood_bloodcliffs", count = 8 },
		{ kind = "bush_moonpetal", area = "duskwood_bloodcliffs", count = 3 },
		{ kind = "vein_iron", area = "duskwood_bearhollow", count = 7 },
		{ kind = "bush_nightshade", area = "duskwood_bearhollow", count = 7 },
	},
	life = {
		-- the mist on the gorge's floor, in the ravine and round the fortress's rise
		{ kind = "mist", x = 200, z = 432, up = 2, r = 30 },
		{ kind = "mist", x = 40, z = 526, up = 2, r = 30 },
		{ kind = "mist", x = -110, z = 640, up = 2, r = 30 },
		{ kind = "mist", x = -240, z = 735, up = 2, r = 34 },
		{ kind = "mist", x = 470, z = 566, up = 2, r = 34 },
		{ kind = "mist", x = 400, z = -280, up = 2, r = 24 },
		{ kind = "mist", x = -190, z = -140, up = 2, r = 34 },
		{ kind = "mist", x = -350, z = -130, up = 2, r = 34 },
		-- the bats of the red cliffs: under the overhang, over the bowl and the plateau
		{ kind = "batRoost", x = 344, z = -326, up = 12, r = 3 },
		{ kind = "batRoost", x = 344, z = -336, up = 12, r = 3 },
		{ kind = "bats", x = 400, z = -680, up = 8, r = 60 },
		{ kind = "bats", x = 240, z = -420, up = 8, r = 60 },
		{ kind = "bats", x = 520, z = -340, up = 8, r = 60 },
		{ kind = "fireflies", x = 430, z = 60, up = 3, r = 20 },
	},
})

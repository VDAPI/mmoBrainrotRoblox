--!strict
-- Kraina Żaru (the Emberlands): the Ashen Wastes' land east of their square (owner 2026-12-25: the larger Wastes;
-- Data/Lands). Land-relative studs (x east, z south): world = local + (3388, -2100), so its rectangle x -712..712,
-- z -1024..1024 is world x 2676..4100, z -3124..-1076. The Wastes' own coordinates are (x + 1688, z) from here. West it
-- is open to the Wastes' square by two gaps, north and south of the Forge Mountain (Deepforge's gate is in its west
-- wall, on the square); its other sides end in its own black cliffs and dunes.
--
--   * The main road (road 1) comes from the square south of the mountain through the caravanserai behind it (peace, a
--     wagon stop) and climbs to the gate of the Lava Citadel. Its whole strip is kept free of groups.
--   * North-west, Szlak Popiołu (ashen_ashroad, 61-69): a black basalt upland split by a winding canyon with glowing
--     cracks at the foot of its walls. The old royal road runs in from the square through the western breach (road 3),
--     the caravans' road (road 2) through its southern mouth up to the basilisks' cauldron; a third way (road 4) climbs
--     over the upland and comes back down the Black Valley beside a river of lava.
--   * The south, Grobowce Pustyni (ashen_tombs, 63-70): golden-grey dunes with half-buried colonnades, the great tombs'
--     way of sentinels (Data/WorldModels desert_tombs), a scarp of rock tombs in the west, the sunken temple in the east.
--   * North-east, Cytadela Lawy (ashen_lavacitadel, 62-68, a party's ground): a level rise for a walled fortress of
--     three courtyards (Data/WorldModels lava_citadel_*).
-- Shape types: Data/Terrain/Types (Logic/RegionTerrain through Logic/LandTerrain); roads, areas: Data/Areas/Types.

local AreaTypes = require("../Areas/Types")
local ShapeTypes = require("../Terrain/Types")
local WorldModels = require("../../Logic/WorldModels")

type Site = AreaTypes.Site

local UPLAND_Y = 22 -- top of the black upland
local FORT_Y = 24 -- the citadel's level
local SCARP_Y = 15 -- top of the rock tombs' scarp

local SITES: { [string]: Site } = {
	emberInn = { x = -396, z = 22, rot = 180 }, -- the caravanserai's court, its gate south to the road
	emberWagon = { x = -470, z = 60, rot = 0 }, -- level ground of the wagon stop (Data/Outposts ember_caravanserai)
	-- the origin of the citadel's models (Data/WorldModels lava_citadel_*; 311 x 392); the gate's face at z -184
	lavaCitadel = { x = 172, z = -370, rot = 180 },
	-- Szlak Popiołu
	basiliskCauldron = { x = -312, z = -742, rot = 180 }, -- the round bowl at the canyon's end
	-- Grobowce Pustyni
	-- Data/WorldModels desert_tombs: the forecourt; the way in's mouth north to the caravans' road (on the square
	-- before: `courtyardWest`)
	greatTombs = { x = -62, z = 470, rot = 0 },
	sunkenTemple = { x = 330, z = 500, rot = 0 }, -- the long hall of columns half under the sand
	sunkenKing = { x = -436, z = 396, rot = 150 }, -- a colossus up to its chest in the western dunes, seen from the road
	carvedTombs = { x = -430, z = 655, rot = 0 }, -- the facades in the scarp
}

local ROADS: { AreaTypes.Road } = {
	-- 1 the main road: from the square (its road starts on the same line) through the caravanserai's yard to the citadel
	{
		-- stylua: ignore
		points = {
			-776, 227, -712, 236, -640, 228, -566, 186, -490, 128, -396, 96, -300, 84, -200, 62, -100, 52, 10, 48,
			104, 34, 158, -4, 172, -56, 172, -120, 172, -190,
		},
		width = 14,
		material = "Pavement",
	},
	-- 2 the caravans' road: through the canyon's southern mouth to the basilisks' cauldron
	{
		-- stylua: ignore
		points = {
			-300, 84, -322, 24, -340, -60, -336, -150, -350, -270, -396, -366, -398, -446, -334, -536, -300, -624,
			-310, -690,
		},
		width = 12,
		material = "Pavement",
	},
	-- 3 the old royal road: from the square's crags over the black plain, by the western breach into the canyon
	{
		-- stylua: ignore
		points = { -776, -284, -712, -300, -648, -320, -588, -372, -520, -424, -450, -446, -398, -446 },
		width = 14,
		material = "Pavement",
	},
	-- 4 out of the canyon over the upland and down the Black Valley, back to the main road
	{
		-- stylua: ignore
		points = {
			-334, -536, -274, -520, -206, -492, -150, -470, -104, -430, -92, -350, -96, -250, -84, -150, -92, -50,
			-100, 52,
		},
		width = 8,
		material = "Ground",
	},
	-- 5 the tomb road: to the pylons of the great tombs' way
	{
		-- stylua: ignore
		points = { 10, 48, 4, 120, -24, 200, -52, 280, -62, 348 },
		width = 12,
		material = "Pavement",
	},
	-- 6 west under the scarp of the carved tombs and round to the main road
	{
		-- stylua: ignore
		points = {
			-52, 280, -150, 300, -238, 364, -282, 470, -330, 580, -430, 628, -530, 590, -590, 480, -600, 360, -566, 186,
		},
		width = 8,
		material = "Sand",
	},
	-- 7 east to the sunken temple, on past the eastern dunes and back to the foot of the citadel's climb
	{
		-- stylua: ignore
		points = {
			-52, 280, 60, 318, 190, 330, 330, 336, 450, 340, 540, 300, 500, 214, 400, 150, 280, 96, 104, 34,
		},
		width = 8,
		material = "Sand",
	},
	{ points = { 330, 336, 330, 420 }, width = 12, material = "Pavement" }, -- 8 up to the temple's front
	-- 9 the back dunes: from the temple round the great tombs' southern side to the scarp
	{
		-- stylua: ignore
		points = {
			450, 340, 500, 450, 490, 580, 400, 680, 260, 720, 120, 700, 0, 690, -130, 700, -240, 660, -330, 580,
		},
		width = 6,
		material = "Sand",
	},
}

-- 2026-12-25: the grounds of this land (the ids of the Wastes' own). Shares and counts belong to the monsters' thread.
local ASH_ROAD: AreaTypes.Area = {
	id = "ashen_ashroad",
	nameKey = "area.ashen_ashroad",
	lv = { 61, 69 }, -- S93: 67 -> 69 (a second hunting ground on 68-69)
	kinds = { "basilisk", "wyvern" },
	mix = { basilisk = 0.6, wyvern = 0.4 },
	rect = { -700, -900, -24, -56 },
	groups = 16,
	profile = "gold", -- S33: robbed caravans along the road
	arrive = { x = -683, z = -309 }, -- (Logic/AreaArrival) on the old royal road, coming from the square
	landmark = { x = SITES.basiliskCauldron.x, z = SITES.basiliskCauldron.z },
	decor = "royalroad",
}

local TOMBS: AreaTypes.Area = {
	id = "ashen_tombs",
	nameKey = "area.ashen_tombs",
	lv = { 63, 70 },
	kinds = { "desertMummy", "tombScarab", "basilisk" },
	mix = { desertMummy = 0.5, tombScarab = 0.35, basilisk = 0.15 },
	rect = { -700, 120, 660, 920 },
	groups = 24,
	arrive = { x = -1, z = 135 }, -- on the tomb road
	landmark = { x = SITES.greatTombs.x, z = SITES.greatTombs.z },
	decor = "necropolis",
}

-- A party's ground: three courtyards in a row from the gate, the Elite's place at the end.
local CITADEL: AreaTypes.Area = {
	id = "ashen_lavacitadel",
	nameKey = "area.ashen_lavacitadel",
	lv = { 62, 68 },
	kinds = { "ashOrc", "ashVulture", "fireImp" },
	rect = { -24, -620, 400, 20 },
	groups = 0, -- the party record's own
	arrive = { x = 172, z = -90 }, -- on the way up, well before the gate
	landmark = { x = SITES.lavaCitadel.x, z = -190 },
	decor = "warcamp",
	party = {
		min = 2,
		max = 4,
		-- the orcs with the vultures of their warcamp, the forge's imps mend (a map's own kinds only, tests/world.spec; the
		-- Wastes have three that fight from afar, and the wyverns are too big for two groups in a courtyard)
		roles = { guard = "ashOrc", shooter = "ashVulture", healer = "fireImp" },
		courtyards = {
			{ x = 172, z = -249, r = 32, groups = 2 },
			{ x = 172, z = -333, r = 36, groups = 3 },
			{ x = 172, z = -417, r = 34, groups = 3 },
		},
		elite = { kind = "magmaGolem", x = 172, z = -499, floor = FORT_Y + 7 },
	},
}

-- The road's strip: no group within reach of it, so nobody on the way to a ground of their own level walks into another's.
local PEACE: { AreaTypes.Circle } = {}
do
	local p = ROADS[1].points
	for i = 1, #p - 3, 2 do
		local ax, az, bx, bz = p[i], p[i + 1], p[i + 2], p[i + 3]
		if az > -50 then
			local n = math.ceil(math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2) / 40)
			for k = 0, n - 1 do
				local x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
				table.insert(PEACE, { x = math.floor(x + 0.5), z = math.floor(z + 0.5), r = 60 })
			end
		end
	end
end

local areas: AreaTypes.MapAreas = {
	map = "emberlands",
	roads = ROADS,
	lakes = {},
	avoid = (function(): { AreaTypes.Circle }
		local list: { AreaTypes.Circle } = {
			{ x = SITES.emberInn.x, z = SITES.emberInn.z, r = 118 },
			{ x = SITES.emberWagon.x, z = SITES.emberWagon.z, r = 60 },
			{ x = SITES.greatTombs.x, z = SITES.greatTombs.z, r = 134 }, -- (Data/WorldModels desert_tombs)
			{ x = SITES.sunkenKing.x, z = SITES.sunkenKing.z, r = 30 },
			{ x = SITES.sunkenTemple.x, z = SITES.sunkenTemple.z - 34, r = 40 },
			{ x = SITES.sunkenTemple.x, z = SITES.sunkenTemple.z + 34, r = 40 },
			{ x = SITES.carvedTombs.x - 66, z = SITES.carvedTombs.z + 12, r = 34 },
			{ x = SITES.carvedTombs.x + 66, z = SITES.carvedTombs.z + 12, r = 34 },
		}
		for _, c in PEACE do
			table.insert(list, c)
		end
		return list
	end)(),
	caves = {},
	areas = { ASH_ROAD, TOMBS, CITADEL },
	sites = SITES,
	npcSpots = {
		caravaneer = { x = -384, z = 66, facing = 180 }, -- before the caravanserai's gate, to the road
		waterseller = { x = -396, z = 34, facing = 180 }, -- in the court, to the gate
	},
	questAnchors = {},
	lairs = {
		-- a fallen-in grave by the desert tombs' avenue (its circle is the model's: Data/WorldModels desert_tombs)
		WorldModels.hideout("ashen", "desert_tombs", {
			id = "ashen_sunkengrave",
			nameKey = "lair.ashen_sunkengrave.name",
			area = "ashen_tombs",
			rot = 5,
			lv = { 67, 69 },
			elite2 = "desertMummy",
			guards = { "desertMummy", "tombScarab" },
			guardGroups = 3,
			nodes = { "vein_mithril", "bush_firebloom" },
			theme = "bonepit",
		}, "emberlands"),
	},
}

-- The free edge (Logic/MapRim). Along the Wastes' square the outline runs out past the rectangle; where it leaves it both
-- sides have the same points and no noise (Data/Terrain/ashen `rim`), so the walls meet: at z -610, -190, 180 and 690.
-- Between the two gaps the Forge Mountain reaches in from the square.
local rim = {
	seed = 4627,
	outline = {
		{ -822, -610 },
		{ -776, -610 },
		{ -712, -610 },
		{ -648, -610 },
		-- north: a bay over the black plain, a headland, the bay of the basilisks' cauldron
		{ -606, -690 },
		{ -636, -790 },
		{ -560, -838 },
		{ -470, -770 },
		{ -436, -850 },
		{ -340, -900 },
		{ -230, -868 },
		{ -176, -760 },
		{ -96, -700 },
		{ -40, -742 },
		-- behind the citadel
		{ 60, -690 },
		{ 170, -720 },
		{ 280, -680 },
		{ 372, -640 },
		{ 402, -540 },
		{ 462, -440 },
		{ 424, -320 },
		-- east: a black spur down to the climb, then the wide bay of the eastern dunes
		{ 388, -210 },
		{ 312, -110 },
		{ 330, -30 },
		{ 440, 30 },
		{ 560, 90 },
		{ 636, 190 },
		{ 600, 310 },
		{ 656, 430 },
		{ 604, 540 },
		{ 640, 650 },
		{ 560, 740 },
		-- south
		{ 470, 770 },
		{ 400, 870 },
		{ 280, 900 },
		{ 180, 820 },
		{ 70, 800 },
		{ -20, 890 },
		{ -140, 916 },
		{ -250, 850 },
		{ -360, 800 },
		{ -470, 850 },
		{ -580, 880 },
		{ -626, 780 },
		{ -648, 690 },
		{ -712, 690 },
		{ -776, 690 },
		{ -822, 690 },
		{ -822, 180 },
		-- the Forge Mountain from the east
		{ -776, 180 },
		{ -712, 180 },
		{ -648, 180 },
		{ -590, 110 },
		{ -548, 20 },
		{ -584, -90 },
		{ -648, -190 },
		{ -712, -190 },
		{ -776, -190 },
		{ -822, -190 },
	},
	canyons = {},
	calm = {
		{ -712, -610, 110 },
		{ -712, -190, 90 },
		{ -712, 180, 90 },
		{ -712, 690, 110 },
	},
	moods = {
		{ 180, -760, 330, 1.7, 0.8 }, -- the black teeth over the citadel
		{ -700, 0, 190, 1.7, 1.3 }, -- the Forge Mountain
		{ 100, 900, 420, 0.6, 2.8 }, -- the southern dune wall
		{ 660, 480, 260, 0.6, 2.6 },
	},
	wobble = { amp = 26, scale = 130 },
	foot = { band = 34, h = 4 },
	cliff = { width = 18, h = 30, vary = 12 },
	peaks = { rise = 0.4, max = 34, amp = 8, scale = 140, terrace = 9 },
	wall = 7,
}

local fort = SITES.lavaCitadel

local shape: ShapeTypes.Shape = {
	map = "emberlands",
	seed = 4627,
	writer = { bottom = -24, top = 80, margin = 64 },
	rim = rim,
	lakeLevel = -8,
	lakeDepth = 3,
	lakeShore = 10,
	swell = { amp = 5, scale = 300 },
	detail = { amp = 3.5, scale = 70 },
	fine = { amp = 0.8, scale = 16 },
	zones = {
		{ rect = { -500, -30, -290, 140 }, blend = 50, amp = 0.8 }, -- the caravanserai
		{ rect = { 0, -590, 344, -40 }, blend = 50, amp = 1.6 }, -- the citadel's rise
		{ rect = { -540, -880, -110, -110 }, blend = 40, amp = 5 }, -- the black upland
		{ rect = { -190, 330, 70, 610 }, blend = 40, amp = 1 }, -- the great tombs
	},
	hills = {
		-- on the upland
		{ x = -470, z = -300, rx = 46, rz = 70, rot = 10, h = 7, flat = 0.4 },
		{ x = -220, z = -260, rx = 60, rz = 80, rot = -8, h = 7, flat = 0.5 },
		{ x = -470, z = -580, rx = 56, rz = 60, rot = 0, h = 8, flat = 0.4 },
		{ x = -190, z = -620, rx = 44, rz = 56, rot = 0, h = 6, flat = 0.4 },
		-- the black plain west of it
		{ x = -640, z = -480, rx = 56, rz = 60, rot = 0, h = 6, flat = 0.3 },
		{ x = -600, z = -250, rx = 40, rz = 34, rot = 20, h = 4, flat = 0.2 },
		-- between the main road and the tombs
		{ x = -190, z = 170, rx = 90, rz = 44, rot = 6, h = 7, flat = 0.3 },
		{ x = 170, z = 190, rx = 100, rz = 50, rot = -8, h = 8, flat = 0.3 },
		{ x = -400, z = 230, rx = 100, rz = 56, rot = 12, h = 7, flat = 0.3 },
		{ x = 560, z = 420, rx = 60, rz = 80, rot = 0, h = 7, flat = 0.3 },
	},
	ridges = {},
	plateaus = {
		-- the black upland; its north runs under the rim
		{
			-- stylua: ignore
			poly = {
				-528, -262, -476, -166, -392, -112, -286, -106, -204, -140, -146, -212, -130, -330, -152, -440, -126, -560,
				-150, -680, -130, -960, -600, -960, -556, -740, -500, -640, -528, -540, -496, -440, -540, -360,
			},
			cliff = { 9, 8, 8, 8, 9, 12, 14, 9, 10, 12, 60, 60, 14, 9, 8, 8, 9 },
			y = UPLAND_Y,
			noise = 1.8,
		},
		-- the citadel's rise: black banks all round, the approach cut into the south one
		{
			-- stylua: ignore
			poly = {
				38, -154, 104, -160, 128, -128, 216, -128, 240, -158, 300, -150, 346, -178, 372, -240, 430, -300, 540, -360, 540, -800,
				-20, -800, -10, -660, 10, -590, -14, -540, -20, -460, 6, -380, -4, -300, -18, -240, 6, -186,
			},
			cliff = { 14, 14, 26, 26, 14, 14, 16, 20, 24, 60, 60, 40, 16, 12, 12, 12, 12, 12, 12, 12 },
			y = FORT_Y,
			noise = 0.4,
		},
		-- the scarp of the carved tombs
		{
			-- stylua: ignore
			poly = {
				-566, 700, -540, 680, -430, 678, -320, 680, -286, 706, -270, 770, -280, 960, -640, 960, -600, 780,
			},
			cliff = { 16, 8, 7, 8, 16, 26, 60, 60, 40 },
			y = SCARP_Y,
			noise = 1,
		},
	},
	gorges = {
		-- the canyon
		{
			wall = 11,
			pts = {
				{ x = -340, z = -84, half = 44, floor = 3 },
				{ x = -336, z = -160, half = 40, floor = 4 },
				{ x = -350, z = -270, half = 38, floor = 5.5 },
				{ x = -396, z = -366, half = 36, floor = 7 },
				{ x = -398, z = -446, half = 48, floor = 8.5 },
				{ x = -334, z = -536, half = 36, floor = 10.5 },
				{ x = -300, z = -624, half = 38, floor = 12.5 },
				{ x = -312, z = -700, half = 60, floor = 14 },
			},
		},
		-- the western breach
		{
			wall = 11,
			pts = {
				{ x = -600, z = -362, half = 26, floor = 5 },
				{ x = -520, z = -424, half = 26, floor = 6.5 },
				{ x = -450, z = -446, half = 30, floor = 8 },
				{ x = -398, z = -446, half = 40, floor = 8.5 },
			},
		},
	},
	basins = {
		{ x = -560, z = 330, rx = 70, rz = 40, rot = 20, depth = 4, flat = 0.4 },
		{ x = 560, z = 640, rx = 50, rz = 36, rot = 0, depth = 4, flat = 0.4 },
	},
	marshes = {},
	flats = {
		{ x = SITES.emberInn.x, z = SITES.emberInn.z, r = 62, blend = 34 },
		{ x = SITES.emberWagon.x, z = SITES.emberWagon.z, r = 26, blend = 24 },
		{ x = SITES.basiliskCauldron.x, z = SITES.basiliskCauldron.z, r = 76, blend = 14, y = 14 },
		{ x = SITES.greatTombs.x, z = SITES.greatTombs.z, r = 122, blend = 22 },
		{ x = SITES.sunkenTemple.x, z = SITES.sunkenTemple.z - 26, r = 36, blend = 20 },
		{ x = SITES.sunkenTemple.x, z = SITES.sunkenTemple.z + 26, r = 36, blend = 20 },
		{ x = SITES.carvedTombs.x - 66, z = SITES.carvedTombs.z - 14, r = 30, blend = 18 },
		{ x = SITES.carvedTombs.x + 66, z = SITES.carvedTombs.z - 14, r = 30, blend = 18 },
	},
	ramps = {
		-- the climb to the citadel's gate: broad, straight
		{
			w = 40,
			pts = { { 166, -16 }, { 172, -40 }, { 172, -100, 15 }, { 172, -156, FORT_Y }, { 172, -210, FORT_Y } },
		},
		-- out of the canyon onto the upland, and down its eastern scarp into the Black Valley
		{ w = 10, pts = { { -334, -536, 10.5 }, { -290, -526, 13.5 }, { -246, -510, 20 }, { -206, -492 } } },
		{ w = 10, pts = { { -190, -486 }, { -150, -470, 19 }, { -116, -442, 11.5 }, { -98, -400 } } },
	},
	crossings = {},
	themes = {
		{ rect = { -560, -1024, -110, -96 }, theme = "upland" },
		{ rect = { -24, -1024, 500, -30 }, theme = "citadel" },
		{ rect = { -110, -1024, -24, 0 }, theme = "citadel" }, -- the Black Valley
		{ rect = { -712, -1024, -560, -190 }, theme = "ash" },
		{ rect = { -712, 260, 712, 1024 }, theme = "dunes" },
		{ rect = { -712, -190, 712, 260 }, theme = "waste" },
	},
	defaultTheme = "waste",
	themeJitter = 44,
	patches = {
		{ x = SITES.emberInn.x, z = SITES.emberInn.z, r = 30, material = "Pavement" },
		{ x = SITES.emberWagon.x, z = SITES.emberWagon.z, r = 18, material = "Ground" },
		{ x = SITES.basiliskCauldron.x, z = SITES.basiliskCauldron.z, r = 30, material = "Ground" },
		-- the courtyards' ash
		{ x = fort.x, z = -249, r = 46, material = "Asphalt" },
		{ x = fort.x, z = -333, r = 50, material = "Asphalt" },
		{ x = fort.x, z = -417, r = 50, material = "Asphalt" },
		{ x = fort.x, z = -506, r = 34, material = "Asphalt" },
	},
	materialRules = {
		{ minRim = 1, theme = "dunes", maxSlope = 48, mat = "Sand" },
		{ minRim = 1, minSlope = 36, theme = { "upland", "citadel", "ash" }, mat = "Basalt" },
		{ minRim = 1, minSlope = 36, mat = "@strata" },
		{ minRim = 1, theme = { "upland", "citadel", "ash" }, minNoise = 0.5, mat = "Slate" },
		{ minRim = 1, theme = { "upland", "citadel", "ash" }, mat = "Asphalt" },
		{ minRim = 1, minNoise = 0.55, mat = "Sandstone" },
		{ minRim = 1, mat = "Ground" },
		-- charred bands round lava and glowing cracks
		{ maxLava = 9, mat = "Basalt" },
		{ maxLava = 20, maxNoise = 0.6, mat = "Asphalt" },
		{ minSlope = 34, theme = { "upland", "citadel", "ash", "waste" }, mat = "Basalt" },
		{ minSlope = 34, mat = "Sandstone" },
		{ dune = true, mat = "@dune" },
		{ minSlope = 20, theme = { "upland", "citadel", "ash" }, mat = "Slate" },
		{ theme = "upland", gorge = true, minNoise = 0.55, mat = "Ground" },
		{ theme = "upland", gorge = true, mat = "Asphalt" },
		-- (black rock with ash in its hollows; the canyon's floor above stays the lighter ash, so its line shows)
		{ theme = "upland", minNoise = 0.66, mat = "Asphalt" },
		{ theme = "upland", maxNoise = 0.24, mat = "Slate" },
		{ theme = "upland", mat = "Basalt" },
		{ theme = "citadel", minNoise = 0.64, mat = "Asphalt" },
		{ theme = "citadel", mat = "Basalt" },
		{ theme = "ash", minNoise = 0.66, mat = "Ground" },
		{ theme = "ash", maxNoise = 0.26, mat = "Basalt" },
		{ theme = "ash", mat = "Asphalt" },
		{ theme = "dunes", minNoise = 0.68, mat = "Ground" },
		{ theme = "dunes", mat = "Sand" },
		{ minNoise = 0.62, mat = "Sand" },
		{ maxNoise = 0.24, mat = "Asphalt" },
		{ mat = "Ground" },
	},
	-- the Wastes' own trees (Data/Terrain/ashen), wider apart: every trunk of a land is a part of the server's
	flora = {
		ash = {
			spacing = 32,
			dense = 0.3,
			sparse = 0.05,
			clump = 0.56,
			kinds = { charredStump = 45, burntTree = 40, blackDead = 15 },
		},
		waste = {
			spacing = 34,
			dense = 0.3,
			sparse = 0.05,
			clump = 0.54,
			kinds = { deadPalm = 30, burntTree = 35, charredStump = 35 },
		},
		upland = {
			spacing = 34,
			dense = 0.28,
			sparse = 0.04,
			clump = 0.56,
			kinds = { blackDead = 55, charredStump = 45 },
		},
		citadel = {
			spacing = 36,
			dense = 0.2,
			sparse = 0.03,
			clump = 0.6,
			kinds = { blackDead = 65, charredStump = 35 },
		},
		dunes = {
			spacing = 42,
			dense = 0.18,
			sparse = 0.02,
			clump = 0.62,
			kinds = { deadPalm = 70, blackDead = 30 },
		},
	},
	respawns = {
		{ x = -350, z = 100, lookX = SITES.emberInn.x, lookZ = SITES.emberInn.z }, -- before the caravanserai's gate
	},
	fallback = "Asphalt",
	capMaterial = "Basalt",
	strata = { period = 7, base = "Sandstone", bands = { { "Ground", 0, 0.14 }, { "Basalt", 0.5, 0.58 } } },
	dunes = {
		-- the wind blows from the west, as on the square's dune sea
		{
			rect = { 90, 200, 660, 880 },
			blend = 60,
			wind = 80,
			wave = 128,
			height = 11,
			lee = 0.22,
			valley = 0.4,
			wander = 34,
			ragged = 70,
		},
		{
			rect = { -680, 230, -220, 600 },
			blend = 60,
			wind = 105,
			wave = 118,
			height = 9,
			lee = 0.22,
			valley = 0.42,
			wander = 30,
			ragged = 70,
		},
		{
			rect = { -230, 640, 90, 900 },
			blend = 50,
			wind = 90,
			wave = 110,
			height = 9,
			lee = 0.22,
			valley = 0.4,
			wander = 26,
			ragged = 70,
		},
	},
	lava = {
		pools = {
			-- where the lava river ends, under the citadel's climb
			{ id = "gateMere", x = 62, z = -86, rx = 40, rz = 28, rot = 20, level = 2.4, wall = 1.4, bank = 6 },
			-- the black plain's open wound
			{ id = "plainPool", x = -640, z = -560, rx = 26, rz = 20, rot = 0, level = 3, wall = 1.2, bank = 5 },
			-- a cooling mere on the other side of the climb
			{
				id = "coolMere",
				x = 262,
				z = -76,
				rx = 26,
				rz = 30,
				rot = 0,
				level = 2.4,
				wall = 1.4,
				bank = 6,
				crust = true,
			},
		},
		rivers = {
			{
				-- the Black Valley's river, from under the northern cliffs along the citadel's western bank
				id = "blackRiver",
				-- stylua: ignore
				points = {
					-72, -650, -48, -590, -54, -530, -40, -470, -56, -410, -34, -350, -40, -290, -56, -240, -46, -180, -12, -140, 30, -100,
				},
				widths = { 7, 9, 12, 9, 10, 14, 10, 9, 13, 12, 13 },
				level = 7,
				sink = 1.6,
				wall = 1.4,
				bank = 6,
				into = "pool:1",
			},
		},
		falls = {},
	},
	-- glowing cracks at the foot of the canyon's walls and on the climb, clear of the roads
	cracks = {
		{ points = { -370, -96, -366, -150, -368, -206, -374, -256 }, width = 6, depth = 2.5, glow = true },
		{ points = { -310, -170, -322, -230, -332, -280, -346, -314 }, width = 6, depth = 2.5, glow = true },
		{ points = { -418, -340, -424, -372, -420, -400 }, width = 6, depth = 2.5, glow = true },
		{ points = { -354, -494, -362, -526 }, width = 5, depth = 2.5, glow = true },
		{ points = { -294, -580, -280, -624, -284, -660 }, width = 6, depth = 2.5, glow = true },
		{ points = { -330, -596, -332, -640, -342, -676, -358, -698 }, width = 6, depth = 2.5, glow = true },
		{ points = { -252, -742, -262, -780, -292, -806, -330, -808 }, width = 6, depth = 2.5, glow = true },
		{ points = { -372, -760, -364, -784, -340, -796 }, width = 5, depth = 2, glow = true },
		-- over the black plain towards the breach
		{ points = { -630, -536, -604, -500, -590, -452, -560, -432 }, width = 6, depth = 2.5, glow = true },
		{ points = { -660, -548, -690, -500, -694, -440 }, width = 5, depth = 2, glow = true },
		-- cold ones on the upland and in the southern waste
		{ points = { -480, -230, -454, -270, -466, -320 }, width = 4, depth = 1, glow = false },
		{ points = { -250, -330, -214, -360, -200, -410 }, width = 4, depth = 1, glow = false },
		{ points = { -480, 200, -430, 240, -380, 230 }, width = 4, depth = 1, glow = false },
	},
}

return table.freeze({
	shape = shape,
	areas = areas,
	sites = SITES,
	nodes = {
		{ kind = "vein_silver", area = "ashen_ashroad", count = 5 },
		{ kind = "vein_mithril", area = "ashen_ashroad", count = 6 },
		{ kind = "bush_firebloom", area = "ashen_ashroad", count = 6 },
		{ kind = "vein_mithril", area = "ashen_tombs", count = 8 },
		{ kind = "bush_firebloom", area = "ashen_tombs", count = 6 },
	},
	life = {
		-- embers and heat over the lava
		{ kind = "lavaBubbles", x = 62, z = -86, up = 0.5, r = 18 },
		{ kind = "haze", x = 62, z = -86, up = 1, r = 28 },
		{ kind = "lavaBubbles", x = -640, z = -560, up = 0.5, r = 12 },
		{ kind = "embers", x = -56, z = -380, up = 1, r = 6 },
		{ kind = "embers", x = -44, z = -260, up = 1, r = 6 },
		{ kind = "embers", x = -370, z = -170, up = 0.5, r = 6 },
		{ kind = "embers", x = -432, z = -400, up = 0.5, r = 6 },
		{ kind = "embers", x = -274, z = -650, up = 0.5, r = 6 },
		{ kind = "embers", x = 62, z = -86, up = 1, r = 14 },
		{ kind = "haze", x = -312, z = -742, up = 1, r = 40 },
		-- vultures over the canyon and the dunes, wisps in the tombs
		{ kind = "vultures", x = -398, z = -446, up = 46, r = 26 },
		{ kind = "vultures", x = 330, z = 500, up = 44, r = 26 },
		{ kind = "wisp", x = -62, z = 440, up = 3, r = 14 },
		{ kind = "wisp", x = 330, z = 470, up = 3, r = 14 },
		{ kind = "wisp", x = -430, z = 650, up = 3, r = 14 },
	},
})

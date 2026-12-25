--!strict
-- Whispering Meadows (1–20): monster areas, roads, water and cave entrances (S19), rebuilt in S26 around a shaped
-- terrain (Logic/MeadowsTerrain, shape in Data/Terrain/meadows): the Whispering Brook falls from the waterfall in
-- Bear Ravine (east), crosses the middle of the map under three bridges and ends in Toad Pond (south-west); its
-- tributary from the Old Forest crosses the forest path at a ford. `sites` are the places of the buildings and
-- landmarks (World/Meadows builds them); the NPC spots and quest anchors of S27 are derived from them below.
-- The layout draws the roads from here; Logic/AreaSpawns places the monster groups.

local Types = require("./Types")
local WorldModels = require("../../Logic/WorldModels")

-- Building and landmark sites: x, z (map-relative), rot (yaw in degrees; the front of a building is local -Z,
-- facing (-sin rot, -cos rot): 0 north, 90 west, 180 south, 270 east).
type Site = Types.Site

local SITES: { [string]: Site } = {
	gate = { x = -736, z = 0, rot = 90 }, -- timber gate over the road behind the city portal
	shrine = { x = -604, z = -70, rot = 200 }, -- old oak with a wayside shrine on a knoll
	farm = { x = -652, z = -196, rot = 180 }, -- farmstead yard (house, barn, well, cabbage field, hives)
	-- R09: the Fisher's Haven (Data/WorldModels fisher_haven): the fisher's cottage, the jetty's middle
	fisher = { x = -506, z = 421, rot = 180 }, -- fisherman's hut on the north shore of Toad Pond
	jetty = { x = -520, z = 459, rot = 180 }, -- jetty from the shore into the pond (with a boat)
	woodcutter = { x = 104, z = -452, rot = 90 }, -- woodcutter's hut on a clearing by the forest path
	ruins = { x = -150, z = -380, rot = 20 },
	wallow = { x = -205, z = -560, rot = 0 }, -- boar wallow in the forest
	stonecircle = { x = -340, z = -150, rot = 0 }, -- on the Wolf Hills ridge
	mill = { x = 40, z = -150, rot = 200 }, -- burnt post mill on Crow Field
	wagon = { x = 172, z = 262, rot = 30 }, -- wrecked merchant wagon by the merchant road
	-- R13: the Merchants' Waystation (Data/WorldModels merchant_waystation): the yard's middle by the campfire, the inn
	-- north-west of it, the merchant road along its south-east kerb
	waystation = { x = 111, z = 311, rot = 322 },
	banditCamp = { x = 350, z = 470, rot = 0 },
	quarry = { x = 560, z = -120, rot = 0 }, -- centre of the Old Quarry pit (R13: of its model's floor and horseshoe)
	minerShed = { x = 462, z = -206, rot = 50 }, -- miner's shed on the quarry rim
	goblinCamp = { x = 665, z = -410, rot = 0 },
	hunterCamp = { x = 618, z = 376, rot = 330 }, -- hunter's camp on the plateau south of Bear Ravine
	waterfall = { x = 742, z = 270, rot = 0 }, -- pool under the waterfall (the lip is north-east of it)
	-- prepared: wolf_den
	wolfTor = { x = -365, z = 190, rot = 0 }, -- the Wolves' Lair (Data/WorldModels wolf_den): its trodden bowl's middle
	-- prepared: bear_ravine
	-- prepared: toad_mire
	toadHall = { x = -330, z = 636, rot = 90 }, -- the Toads' Mire south-east of Toad Pond (Data/WorldModels toad_mire)
	crowOak = { x = 6, z = -16, rot = 180 }, -- the Crows' Field (Data/WorldModels crow_field): the middle of its fields
	-- prepared: old_oakwood
	-- prepared: rabbit_glade
	rabbitHill = { x = -625, z = 190, rot = 0 }, -- the Rabbits' Glade (Data/WorldModels rabbit_glade): the burrow hill
}

-- Point `d` studs in front of a site (its front direction turned by `turn` degrees).
local function ahead(site: Site, d: number, turn: number?): { x: number, z: number }
	local r = math.rad(site.rot + (turn or 0))
	return { x = math.floor(site.x - math.sin(r) * d + 0.5), z = math.floor(site.z - math.cos(r) * d + 0.5) }
end

local function spot(site: Site, d: number, turn: number?, facing: number?): Types.NpcSpot
	local p = ahead(site, d, turn)
	return { x = p.x, z = p.z, facing = facing or site.rot }
end

-- NPC places for S27 (in front of their building or landmark, facing the visitor).
local NPC_SPOTS: { [string]: Types.NpcSpot } = {
	farmer = spot(SITES.farm, 14, 25, 160),
	-- R09: on the haven's cottage porch facing the pond, the Master Angler by the jetty's root
	fisher = { x = -506.5, z = 428, facing = 180 },
	-- owner 2026-12-15: the Master Angler waits by Wit's hut until Port Mgieł is built (plan świata §12), then moves
	angler = { x = -517, z = 432, facing = 180 },
	woodcutter = spot(SITES.woodcutter, 11, 0, 90),
	merchant = spot(SITES.wagon, 9, 90, 120),
	miner = spot(SITES.minerShed, 9, 0, 70),
	hunter = spot(SITES.hunterCamp, 9, 0, 330),
	shrine = spot(SITES.shrine, 9, 0, 200),
}

-- Quest objects for S27 (invisible parts tagged QuestAnchor).
local function anchor(id: string, site: Site, d: number, turn: number, y: number?): Types.QuestAnchor
	local p = ahead(site, d, turn)
	return { id = id, x = p.x, z = p.z, y = y }
end

local QUEST_ANCHORS: { Types.QuestAnchor } = {
	anchor("shrine_candles", SITES.shrine, 2.5, 0, 1.5),
	-- the farm fence: corners of the vegetable plot (R13: the meadow farm model's garden west of the yard, Data/WorldModels
	-- meadow_farm, Blender x -51..-31, y -20..18, each 1.5 studs out past its corner post; its torn stretch on the
	-- north side between fence_1 and fence_4)
	{ id = "fence_1", x = -704.5, z = -215.5 },
	{ id = "fence_2", x = -704.5, z = -174.5 },
	{ id = "fence_3", x = -681.5, z = -174.5 },
	{ id = "fence_4", x = -681.5, z = -215.5 },
	{ id = "net_shore", x = -496, z = 414 }, -- R09: on the Fisher's Haven's shore, off its cottage
	{ id = "logpile_1", x = 120, z = -440 },
	{ id = "logpile_2", x = 116, z = -470 },
	{ id = "logpile_3", x = -70, z = -560 },
	{ id = "logpile_4", x = -250, z = -470 },
	{ id = "logpile_5", x = 150, z = -640 },
	anchor("mill_ruin", SITES.mill, 9, 0, 1),
	anchor("wagon_goods", SITES.wagon, 6, 180, 1),
	-- boarded tunnels in the wall between the first and the second terrace of the quarry (World/Meadows)
	-- R13: in the old quarry model's floor (Data/WorldModels old_quarry): the first before its adit (Blender (4.3, 30)),
	-- the other two boarded mouths against its lowest face west and east of it (Logic/MeadowsGen/Quarry)
	{ id = "tunnel_1", x = 582, z = -115.7 },
	{ id = "tunnel_2", x = 584.2, z = -125.2 },
	{ id = "tunnel_3", x = 582.5, z = -107.8 },
	-- R08: before the totem (Logic/MeadowsGen/Camps GOBLIN_TOTEM), on the yard of the goblin camp's model
	{ id = "totem_goblin", x = SITES.goblinCamp.x + 5.4, z = SITES.goblinCamp.z - 15.3, y = 2 },
	{ id = "bear_den", x = 700, z = 470 },
	-- S96: the stable arc: the clearing on the highland above Bear Ravine where the wild stallion grazes (2026-12-24: from
	-- (560, 200), the bottom of the cleft under the highland's rock wall)
	{ id = "wild_stallion", x = 578, z = 147 },
}
-- S102 story (frostRuins): the frosted crest on the tower ruins
table.insert(QUEST_ANCHORS, anchor("tower_crest", SITES.ruins, 8, 0, 2))
-- Q-pierwsza-godzina (story firstHunt, the hook of the 4th-5th minute): a frosted wolf carcass in the middle of summer on
-- the rabbit fields, ~100 studs east of Mira's place by the gate, off the merchant road
table.insert(QUEST_ANCHORS, { id = "frost_carcass", x = -640, z = 60 })

local function avoidSpots(): { Types.Circle }
	local list: { Types.Circle } = {
		{ x = -770, z = 0, r = 70 }, -- city portal
		{ x = 730, z = -720, r = 60 }, -- Duskwood portal
		-- respawn points
		{ x = -700, z = 30, r = 40 },
		{ x = -60, z = -250, r = 35 },
		-- (R13: the one at (120, 300) in the merchants' waystation's yard: its circle below)
		{ x = 395, z = -150, r = 35 },
		{ x = 590, z = 284, r = 35 }, -- (2026-12-23: from (680, 322), the way into the Bears' Ravine's model)
		-- buildings and landmarks
		{ x = SITES.shrine.x, z = SITES.shrine.z, r = 30 },
		-- R13: the meadow farm's model (Data/WorldModels meadow_farm) reaches ~70 from its yard: its fields and orchard
		{ x = SITES.farm.x, z = SITES.farm.z, r = 80 },
		-- R09: the Fisher's Haven (its cottages and yard; the jetty)
		{ x = SITES.fisher.x, z = SITES.fisher.z, r = 64 },
		{ x = SITES.jetty.x, z = SITES.jetty.z, r = 30 },
		{ x = SITES.woodcutter.x, z = SITES.woodcutter.z, r = 36 },
		{ x = SITES.ruins.x, z = SITES.ruins.z, r = 32 },
		{ x = SITES.stonecircle.x, z = SITES.stonecircle.z, r = 46 }, -- the ring's stones (Data/WorldModels whisper_circle)
		{ x = SITES.mill.x, z = SITES.mill.z, r = 32 },
		{ x = SITES.wagon.x, z = SITES.wagon.z, r = 26 },
		-- R08: the camps' models (Data/WorldModels bandit_camp, goblin_camp) reach their circles' edges from their sites
		{ x = SITES.banditCamp.x, z = SITES.banditCamp.z, r = 120 },
		{ x = SITES.minerShed.x, z = SITES.minerShed.z, r = 26 },
		-- R13: the old quarry's model (Data/WorldModels old_quarry, the diggings' camp): its horseshoe and the mouth
		{ x = SITES.quarry.x, z = SITES.quarry.z, r = 86 },
		-- R13: the merchants' waystation (Data/WorldModels merchant_waystation; the respawn point in its yard)
		{ x = SITES.waystation.x, z = SITES.waystation.z, r = 66 },
		{ x = SITES.goblinCamp.x, z = SITES.goblinCamp.z, r = 124 },
		{ x = SITES.hunterCamp.x, z = SITES.hunterCamp.z, r = 28 },
		{ x = SITES.waterfall.x, z = SITES.waterfall.z, r = 30 },
		-- prepared: wolf_den
		{ x = SITES.wolfTor.x, z = SITES.wolfTor.z, r = 117 },
		-- 2026-12-25: the cold camps on the glades (Logic/MeadowsGen/Camps)
		{ x = 112, z = -226, r = 22 },
		{ x = -418, z = 118, r = 22 },
		{ x = 478, z = 526, r = 22 },
		-- prepared: bear_ravine
		{ x = 716, z = 300, r = 96 }, -- the Bears' Ravine's model (Data/WorldModels bear_ravine), the bowl round the waterfall
		-- prepared: toad_mire
		{ x = SITES.toadHall.x, z = SITES.toadHall.z, r = 90 },
		-- prepared: old_oakwood
		{ x = SITES.wallow.x, z = SITES.wallow.z, r = 108 }, -- the Old Oakwood (Data/WorldModels old_oakwood)
		-- prepared: rabbit_glade
		{ x = SITES.rabbitHill.x, z = SITES.rabbitHill.z, r = 100 },
	}
	-- the Crows' Field (Data/WorldModels crow_field `keep`): only its solid things, so the groups roam its fields
	for _, c in WorldModels.keepOff("crow_field") do
		table.insert(list, c)
	end
	for _, s in NPC_SPOTS do
		table.insert(list, { x = s.x, z = s.z, r = 22 })
	end
	return list
end

local data: Types.MapAreas = {
	map = "meadows",
	roads = {
		-- the merchant road: city portal -> Wolf Hills saddle -> stone bridge -> bandit crossroads -> Bear Ravine
		{
			points = {
				-878, -- 2026-12-08: from the city portal at the end of the canyon (Data/Terrain/meadows)
				0,
				-790,
				0,
				-640,
				0,
				-520,
				6,
				-420,
				16,
				-300,
				34,
				-200,
				58,
				-120,
				86,
				-40,
				128,
				2,
				140,
				12,
				182,
				60,
				205,
				130,
				250,
				220,
				320,
				300,
				370,
				370,
				345,
				430,
				306,
				500,
				302,
				570,
				300,
				640,
				302,
				700,
				316,
				712,
				326,
			},
			width = 14,
			material = "Ground",
		},
		-- forest path north to the woodcutter (ford over the forest brook)
		{
			points = { -120, 86, -100, -40, -75, -190, -50, -310, -15, -395, 25, -460, 60, -520 },
			width = 10,
			material = "Ground",
		},
		-- from the bandit crossroads north past the quarry to the goblin camp and the Duskwood portal
		{
			points = {
				300,
				370,
				345,
				300,
				370,
				230,
				400,
				150,
				420,
				70,
				405,
				-60,
				415,
				-200,
				470,
				-300,
				545,
				-380,
				600,
				-470,
				660,
				-560,
				705,
				-640,
				728,
				-702,
				-- 2026-12-08: up the pass to the Duskwood portal (Data/Terrain/meadows)
				770,
				-752,
				806,
				-800,
				828,
				-828,
			},
			width = 12,
			material = "Ground",
		},
		-- south to the Smugglers' Hideout
		{ points = { 300, 370, 250, 450, 180, 560, 100, 660, 64, 704 }, width = 10, material = "Ground" },
		-- to the Goblin Warren
		{ points = { 600, -470, 520, -560, 450, -640, 425, -712 }, width = 10, material = "Ground" },
		-- prepared: old_oakwood
		-- off the forest path to the Old Oakwood's gate (Data/WorldModels old_oakwood)
		{ points = { -28, -363, -62, -420, -100, -475, -133, -502 }, width = 8, material = "Ground" },
		-- prepared: rabbit_glade
		-- from the merchant road by the gate to the Rabbits' Glade (Data/WorldModels rabbit_glade)
		{ points = { -620, 4, -617, 30, -615, 60, -620, 94 }, width = 8, material = "Ground" },
		-- S26: from the merchant road south to the jetty on Toad Pond (R09: to the Fisher's Haven's wagon stop)
		{ points = { -520, 6, -506, 140, -492, 270, -546, 364 }, width = 8, material = "Ground" },
		-- 2026-12-25 (bigger Meadows), side paths into the larger grounds:
		-- through the Old Forest from the Duskwood road to the forest path
		{
			points = { 411, -150, 345, -210, 290, -290, 180, -322, 60, -300, -50, -310 },
			width = 8,
			material = "Ground",
		},
		-- from the crossroads to the Bears' Dell's west mouth
		{ points = { 300, 370, 330, 430, 362, 490, 420, 556, 462, 596 }, width = 8, material = "Ground" },
		-- from the hideout's road round the south of Toad Pond to the Toads' Mire's causeway
		{
			points = { 100, 660, -20, 706, -170, 760, -310, 776, -410, 748, -440, 700, -448, 660 },
			width = 8,
			material = "Ground",
		},
	},
	-- Toad Pond (irregular: several circles) and the bandits' pond
	lakes = {
		{ x = -480, z = 530, r = 95 },
		{ x = -560, z = 600, r = 62 },
		{ x = -400, z = 482, r = 52 },
		{ x = -515, z = 655, r = 52 },
		{ x = -615, z = 520, r = 34 },
		{ x = -60, z = 560, r = 34 },
	},
	streams = {
		{
			id = "brook",
			points = {
				740,
				280,
				705,
				268,
				655,
				264,
				600,
				264,
				540,
				268,
				485,
				272,
				440,
				276,
				400,
				268,
				360,
				259,
				310,
				240,
				255,
				215,
				190,
				190,
				125,
				172,
				60,
				163,
				10,
				161,
				-40,
				168,
				-100,
				188,
				-170,
				222,
				-235,
				262,
				-290,
				300,
				-340,
				345,
				-378,
				392,
				-398,
				432,
			},
			widths = { 26, 12, 10, 10, 10, 11, 12, 12, 9, 12, 13, 14, 14, 13, 9, 13, 14, 15, 16, 15, 15, 16, 16 },
			bank = 5,
			depth = 2.6,
			into = "lake",
			shallows = {
				{ x = 672, z = 265, r = 34, depth = 1 }, -- a ford along the Bears' Ravine's model (bear_ravine)
				{ x = 600, z = 264, r = 30, depth = 1.2 },
				{ x = 125, z = 172, r = 24, depth = 1.4 },
			},
		},
		{
			id = "forestBrook",
			points = {
				92,
				-362,
				45,
				-398,
				5,
				-427.5,
				-42,
				-424,
				-95,
				-372,
				-135,
				-318,
				-200,
				-232,
				-240,
				-150,
				-258,
				-60,
				-252,
				30,
				-250,
				46,
				-246,
				120,
				-240,
				200,
				-235,
				262,
			},
			widths = { 12, 7, 8, 7, 8, 8, 8, 8, 9, 7, 7, 9, 9, 9 },
			bank = 4,
			depth = 1.8,
			into = "stream:1",
			shallows = { { x = 5, z = -427.5, r = 16, depth = 0.7 } },
		},
		{
			-- above the waterfall: from the eastern hills to the lip of Bear Ravine
			id = "upperBrook",
			points = { 800, 226, 780, 238, 764, 252, 754, 260 },
			widths = { 8, 8, 9, 9 },
			bank = 3,
			depth = 1.6,
			into = "fall",
			centreOnly = true,
		},
		{
			-- 2026-12-25: through the Old Forest's east, where the crow field's edge was, into the Whispering Brook
			id = "alderBrook",
			points = { 250, -262, 234, -190, 208, -110, 192, -30, 172, 50, 144, 120, 127, 171 },
			widths = { 5, 6, 7, 7, 8, 8, 9 },
			bank = 4,
			depth = 1.7,
			into = "stream:1",
			shallows = { { x = 200, z = -70, r = 20, depth = 0.7 }, { x = 158, z = 85, r = 18, depth = 0.7 } },
		},
	} :: { Types.Stream },
	avoid = avoidSpots(),
	caves = {
		{ cave = "meadows_hideout", x = 60, z = 735, rot = 0 },
		{ cave = "meadows_burrow", x = 420, z = -745, rot = 180 },
		{ cave = "meadows_cave", x = 745, z = 330, rot = 45 }, -- W30: faces the bowl (at 90 its north pillar stood 8 studs in the wall)
	},
	areas = {
		{
			id = "meadows_rabbitfields",
			nameKey = "area.meadows_rabbitfields",
			lv = { 1, 4 },
			kinds = { "rabbit", "wolf" },
			-- 2026-12-25 (bigger Meadows): from the timber gate over the old wolf hills' room to the forest brook, the first
			-- ground of a new player; the seat, the farm and the first quests stay by the gate
			rect = { -840, -700, -265, 280 },
			groups = 12,
			arrive = { x = -672, z = 0 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.shrine.x, z = SITES.shrine.z },
			decor = "meadow",
		},
		{
			id = "meadows_wolfhills",
			nameKey = "area.meadows_wolfhills",
			lv = { 3, 7 },
			kinds = { "wolf", "lynx" },
			rect = { -470, -330, -200, 330 },
			groups = 7,
			profile = "exp", -- S33: wolf packs on open hills
			arrive = { x = -454, z = 13 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.stonecircle.x, z = SITES.stonecircle.z },
			foe = { x = -344, z = -104 }, -- before the ring's gate, on the ridge (inside, the altar leaves a circle of 14)
			decor = "hills",
		},
		{
			id = "meadows_toadmire",
			nameKey = "area.meadows_toadmire",
			lv = { 5, 8 },
			kinds = { "swampToad", "lynx" },
			mix = { swampToad = 0.6, lynx = 0.4 },
			-- 2026-12-25: all the south-west and the south up to the hideout's road
			rect = { -900, 280, 200, 960 },
			groups = 11,
			profile = "loot", -- S33: the bog swallowed many travellers' gear
			arrive = { x = -506, z = 294 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.jetty.x, z = SITES.jetty.z },
			decor = "marsh",
		},
		{
			id = "meadows_oldforest",
			nameKey = "area.meadows_oldforest",
			lv = { 8, 12 },
			kinds = { "boar", "carrionCrow", "bandit" },
			mix = { boar = 0.45, carrionCrow = 0.35, bandit = 0.2 },
			-- 2026-12-25: the north and the middle, over the old crow field, east to the Duskwood road; the merchant road's
			-- belt south of it stays free of it (a level 5 walks there to the waystation)
			rect = { -265, -940, 400, 60 },
			groups = 12,
			profile = "exp", -- S33: boars and crows everywhere
			arrive = { x = -113, z = 44 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.woodcutter.x, z = SITES.woodcutter.z },
			decor = "forest",
		},
		{
			id = "meadows_crowfield",
			nameKey = "area.meadows_crowfield",
			lv = { 8, 12 },
			kinds = { "carrionCrow", "boar", "bandit" },
			rect = { -180, -330, 260, 105 }, -- 2026-12-23: from 40, over all the Crows' Field
			groups = 7, -- (5 on the smaller ground)
			profile = "gold", -- S33: old battlefield, crows carry off trinkets
			arrive = { x = -164, z = 71 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.mill.x, z = SITES.mill.z },
			decor = "field",
		},
		{
			id = "meadows_banditroad",
			nameKey = "area.meadows_banditroad",
			lv = { 9, 14 },
			kinds = { "bandit", "koboldMiner" },
			rect = { -150, 120, 450, 780 },
			groups = 8,
			profile = "gold", -- S33: bandits with purses
			arrive = { x = -40, z = 128 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.banditCamp.x, z = SITES.banditCamp.z },
			decor = "road",
		},
		{
			id = "meadows_diggings",
			nameKey = "area.meadows_diggings",
			lv = { 11, 15 },
			kinds = { "koboldMiner", "goblinScout" },
			mix = { koboldMiner = 0.6, goblinScout = 0.4 },
			-- 2026-12-25: a smaller ground round the Old Quarry, the goblins' land north of it
			rect = { 400, -235, 960, 60 },
			groups = 4,
			profile = "loot", -- S33: ores and the miners' chests
			arrive = { x = 426, z = -219 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.quarry.x, z = SITES.quarry.z },
			decor = "quarry",
		},
		{
			id = "meadows_goblincamp",
			nameKey = "area.meadows_goblincamp",
			lv = { 13, 18 },
			kinds = { "goblinScout", "koboldMiner" },
			mix = { goblinScout = 0.65, koboldMiner = 0.35 },
			-- 2026-12-25: all the north-east, with the diggings' northern ground
			rect = { 400, -900, 960, -235 },
			groups = 11,
			profile = "exp", -- S33: a crowded camp
			arrive = { x = 442, z = -249 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.goblinCamp.x, z = SITES.goblinCamp.z },
			decor = "goblin",
		},
		{
			id = "meadows_bearridge",
			nameKey = "area.meadows_bearridge",
			lv = { 15, 20 },
			kinds = { "brownBear", "goblinScout" },
			mix = { brownBear = 0.65, goblinScout = 0.35 },
			-- 2026-12-25: the east and the south-east, over the old bandit road's room; the Bears' Dell (Data/Terrain/meadows
			-- `gullies`) cuts through its highland
			rect = { 200, 60, 960, 960 },
			groups = 11,
			profile = "loot", -- S33: bears guard the remains of hunters
			arrive = { x = 214, z = 315 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.waterfall.x, z = SITES.waterfall.z },
			decor = "ravine",
		},
	},
	npcSpots = NPC_SPOTS,
	questAnchors = QUEST_ANCHORS,
	sites = SITES,
	-- S134i: Elite II hideouts, the poachers' camps (Logic/WorldGen/Lairs "poachers"); places picked off roads, water,
	-- buildings and every area group (no group moved), facing the nearest road. Two, not three: the other open
	-- Meadows kinds with Elites (wolf, lynx, brown bear) are too strong as an Elite II for the S32 targets (DECYZJE S134i).
	lairs = {
		-- 2026-12-23: on the Toads' Mire's dry meadow beside the way in (Data/WorldModels toad_mire; before: a hummock at
		-- (-608, 368) west of Toad Pond)
		WorldModels.hideout("meadows", "toad_mire", {
			id = "meadows_snarecamp",
			nameKey = "lair.meadows_snarecamp.name",
			area = "meadows_toadmire",
			rot = 90,
			lv = { 7, 8 },
			elite2 = "swampToad",
			guards = { "swampToad", "lynx" },
			guardGroups = 2,
			nodes = { "bush_meadowsweet", "vein_copper" },
			theme = "poachers",
		}),
		-- 2026-12-23: on the Old Oakwood's glade (Data/WorldModels old_oakwood; before: a glade at (-18, -478))
		WorldModels.hideout("meadows", "old_oakwood", {
			id = "meadows_poacherspen",
			nameKey = "lair.meadows_poacherspen.name",
			area = "meadows_oldforest",
			rot = 230,
			lv = { 9, 11 },
			elite2 = "boar",
			guards = { "boar", "carrionCrow" },
			guardGroups = 3,
			nodes = { "bush_nightshade", "vein_copper" },
			theme = "poachers",
		}),
	},
}

return data

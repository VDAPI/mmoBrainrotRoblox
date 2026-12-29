--!strict
-- Shape of the Duskwood terrain (S45), read by Logic/RegionTerrain (types: Data/Terrain/Types). Roads, lakes, the
-- Black Stream and the building sites come from Data/Areas/duskwood. Character: old rooty forest on rolling
-- ground; water and mist gather in hollows; a wall of red cliffs in the east.
--
--   * Werewolf Thicket: humps and roots (amplitude 10), the Moon Glade on a low knoll,
--   * the old gorge (Bear Hollow until 2026-12-25): winding, 11-14 studs deep from the north-east
--     to the south-west, two paths down,
--   * Haunted Ruins: the manor's rise (a plateau 8 studs over the forest), the cemetery below it,
--   * Heart of the Forest: a hollow 12 studs deep around the Elder Tree, root ridges splitting its floor, rot pools,
--   * Misty Crossroads: a broad shallow bowl around the junction where the fog stands,
--   * Troll Swamp and Witch Marsh: big marshes with ragged shores and dry islands for the groups,
--   * Blood Cliffs: a red scarp facing west (14-16 studs), fading out at both ends; the main road climbs it in a
--     cut, the Crypt of the Forgotten opens on the plateau's courtyard by the map edge,
--   * the west rim is open onto Stary Bór (Data/Lands/oldwood), where the grounds Bear Hollow and Blood Cliffs are now.

local Areas = require("../Areas/duskwood")
local Types = require("./Types")

local sites = assert(Areas.sites, "duskwood sites")

local function site(name: string, r: number, blend: number, y: number?): Types.Flat
	local s = sites[name]
	return { x = s.x, z = s.z, r = r, blend = blend, y = y }
end

local CLIFF_Y = 21 -- top of the Blood Cliffs plateau

local respawns: { Types.Respawn } = {
	{ x = -700, z = 52, lookX = 0, lookZ = 0 },
	{ x = -166, z = -196, lookX = -130, lookZ = -436 },
	{ x = 112, z = 84, lookX = 150, lookZ = 372 },
	{ x = 400, z = -262, lookX = 560, lookZ = -560 },
	{ x = 336, z = 140, lookX = 580, lookZ = 520 },
	{ x = 684, z = 44, lookX = 745, lookZ = 0 },
}

local flats: { Types.Flat } = {
	-- 2026-12-08: the portal at the end of its gorge (`rim` below)
	{ x = 856, z = -856, r = 18, blend = 24 }, -- Ashen portal
	-- Wolf Den (R13: the cave cliff's courtyard before its mouth, Data/WorldModels cave_cliff: the model's floor level,
	-- the mouth's old height)
	{ x = -420, z = -712, r = 58, blend = 18, y = 9 },
	{ x = 180, z = -745, r = 24, blend = 22 }, -- Cultists' Barrow
	{ x = 742, z = 0, r = 28, blend = 14, y = CLIFF_Y }, -- Crypt of the Forgotten (courtyard on the plateau)
	-- 2026-12-25: the level north of the Crypt where the bat cliffs' model stood
	{ x = 738, z = -146, r = 82, blend = 12, y = CLIFF_Y, layout = "open" },
	-- the wide level floor of the old gorge's blind end (the bears' home stood there until 2026-12-25)
	{ x = -736, z = 742, r = 106, blend = 14, y = -7.8, layout = "open" },
	-- prepared: rotting_grove
	-- 2026-12-23 (prepared): the rotting grove, in the open world only (rotting_grove)
	{ x = 205, z = 622, r = 102, blend = 14, y = 7.8, layout = "open" },
	{ x = -690, z = -36, r = 9, blend = 12 }, -- the scout
	site("duskGate", 13, 16),
	site("ravagedCamp", 18, 16),
	site("moonstone", 20, 22),
	site("wayShrine", 9, 12), -- R12: on the misty crossroads' terrace (the gallows' flat gone with its site)
	{ x = 560, z = -560, r = 62, blend = 26, layout = "closed" },
	-- 2026-12-23: the enlarged cultists' village (Data/WorldModels cult_village), in the open world only
	{ x = sites.cultVillage.x, z = sites.cultVillage.z, r = 95, blend = 26, layout = "open" },
	-- 2026-12-24: the cult's yard behind the misty crossroads' stone ring (Data/WorldModels misty_crossroads camp): the
	-- plaza, the Elite's circle, the ground between them and the way in from the main road
	{ x = 472, z = -64, r = 30, blend = 14, y = 3, layout = "open" },
	{ x = 444, z = -106, r = 21, blend = 8, y = 3, layout = "open" },
	{ x = 452, z = -84, r = 16, blend = 10, y = 3, layout = "open" },
	{ x = 478, z = -34, r = 12, blend = 12, y = 3, layout = "open" },
	-- 2026-12-24: the witches' mud island (Data/WorldModels witch_hut, water at -1): the plaza, the Elite's circle, the
	-- ground before the hut, the black pool it stands over (2026-12-26, its water: `marshes`), the spit to the
	-- east shore
	{ x = -36, z = 122, r = 28, blend = 7, y = 0.3, layout = "open" },
	{ x = -128, z = 121.6, r = 22, blend = 7, y = 0.3, layout = "open" },
	{ x = -84, z = 125, r = 17, blend = 6, y = 0.3, layout = "open" },
	{ x = -84, z = 164.5, r = 13, blend = 9, y = -3.6, layout = "open" },
	{ x = -2, z = 117, r = 12, blend = 6, y = 0.4, layout = "open" },
	{ x = 16, z = 111, r = 11, blend = 8, y = 0.9, layout = "open" },
	site("cultHall", 16, 14),
	site("ritualCircle", 16, 14),
	site("cemetery", 26, 18),
	site("chapel", 12, 14),
	site("familyCrypt", 9, 12),
	site("hangingTree", 9, 12),
	site("boneTree", 8, 10),
	site("elderTree", 16, 16),
}
for _, r in respawns do
	table.insert(flats, { x = r.x, z = r.z, r = 10, blend = 12 })
end

-- Root ridges of the Elder Tree: five arms falling from the trunk to the floor of the hollow.
local ridges: { Types.Ridge } = {}
local tree = sites.elderTree
for i, a in { 20, 95, 160, 230, 300 } do
	local r = math.rad(a)
	local c, s = math.cos(r), math.sin(r)
	local len = 92 + (i % 2) * 18
	table.insert(ridges, {
		pts = {
			{ tree.x + c * 14, tree.z + s * 14, 5, 13 },
			{ tree.x + c * len * 0.55, tree.z + s * len * 0.55, 3.2, 11 },
			{ tree.x + c * len, tree.z + s * len, 0, 8 },
		},
		sharp = 1.15,
	})
end

-- 2026-12-08 (owner: "the maps are all square"): the land ends at a free edge (Logic/MapRim): wooded ridges with dark
-- slate cliffs, trees climbing their gentle slopes, low mossy banks past the swamp and a tall spur (the Black Tooth)
-- deep in the north. The portals stand at the ends of ravines and a gorge; the caves open at the cliff foot. Calm
-- spots { x, z, r, foot? }, moods { x, z, r, height, width } (Logic/MapRim Config).
local rim = {
	seed = 45,
	half = 976, -- (the outline runs out into Stary Bór; the square stays)
	outline = {
		-- west: open onto the Duskwood's land Stary Bór (Data/Lands/oldwood, 2026-12-25) between the southern ridges and
		-- the north-west shoulder: the outline runs out past the square's edge (x -976), and where it crosses it both
		-- grounds have the same points and no noise, so their walls meet
		{ -860, 842 },
		{ -912, 836 },
		{ -976, 836 },
		{ -1040, 836 },
		{ -1110, 836 },
		{ -1110, -330 },
		{ -1040, -330 },
		{ -976, -330 },
		{ -912, -330 },
		-- NW: a craggy shoulder cuts the corner off
		{ -840, -338 },
		{ -705, -365 },
		{ -610, -445 },
		{ -525, -525 },
		{ -500, -630 },
		-- the Wolf Den at the cliff foot (R13: the edge behind the cave cliff model's arc, its wings round to the courtyard,
		-- Data/WorldModels cave_cliff)
		{ -512, -700 },
		{ -500, -736 },
		{ -470, -752 },
		{ -445, -762 },
		{ -420, -765 },
		{ -395, -762 },
		{ -370, -752 },
		{ -340, -736 },
		-- north: a gully past the ruins
		{ -310, -830 },
		{ -250, -870 },
		{ -205, -950 },
		{ -150, -870 },
		{ -80, -832 },
		{ 0, -845 },
		{ 70, -822 },
		-- the Barrow at the cliff foot
		{ 130, -778 },
		{ 180, -765 },
		{ 228, -778 },
		-- the Black Tooth: a rock spur deep into the forest
		{ 244, -660 },
		{ 252, -540 },
		{ 272, -445 },
		{ 300, -380 },
		{ 330, -428 },
		{ 342, -540 },
		{ 345, -660 },
		{ 365, -790 },
		{ 450, -840 },
		{ 560, -858 },
		{ 650, -842 },
		{ 720, -815 },
		-- NE: the gorge to the Ashen Wastes cuts through
		{ 800, -770 },
		{ 848, -690 },
		{ 852, -590 },
		{ 790, -450 },
		{ 832, -330 },
		{ 850, -200 },
		-- the Crypt at the foot of the red cliffs
		{ 804, -60 },
		{ 787, 0 },
		{ 800, 62 },
		-- a bay of the cliffs east of the swamp
		{ 830, 110 },
		{ 760, 170 },
		{ 708, 232 },
		{ 740, 300 },
		{ 800, 345 },
		{ 840, 430 },
		-- the bog lobe: low mossy banks past the Troll Swamp
		{ 895, 520 },
		{ 960, 620 },
		{ 950, 740 },
		{ 880, 830 },
		-- south
		{ 770, 860 },
		{ 640, 858 },
		{ 540, 875 },
		{ 430, 840 },
		{ 320, 850 },
		{ 230, 835 },
		{ 180, 760 },
		{ 145, 700 },
		{ 110, 780 },
		{ 40, 830 },
		{ -50, 815 },
		{ -112, 760 },
		-- the southern inlet between Bear Hollow and the Heart
		{ -130, 640 },
		{ -152, 530 },
		{ -200, 452 },
		{ -243, 520 },
		{ -268, 640 },
		{ -292, 790 },
		{ -380, 840 },
		{ -500, 820 },
		{ -620, 830 },
		{ -740, 850 },
	},
	canyons = {
		-- to the Ashen Wastes: a dark gorge up from the cult road
		{ half = 14, pts = { { 726, -700 }, { 760, -752 }, { 806, -792 }, { 838, -830 }, { 866, -866 } } },
	},
	calm = {
		{ -976, 836, 110 },
		{ -976, -330, 110 },
		{ 856, -856, 90 },
		{ -420, -752, 100, 6 }, -- R13: round the cave cliff model's wings
		{ 180, -752, 70, 6 },
		{ 758, 0, 70, 6 },
	},
	moods = {
		{ 900, 660, 260, 0.35, 1.8 },
		{ 300, -560, 200, 1.4, 0.8 },
	},
	wobble = { amp = 26, scale = 140 },
	foot = { band = 50, h = 6 },
	cliff = { width = 34, h = 24, vary = 10 },
	peaks = { rise = 0.4, max = 30, amp = 10, scale = 120 },
	wall = 7,
}

local shape: Types.Shape = {
	map = "duskwood",
	seed = 45,
	writer = { bottom = -24, top = 48, margin = 64 },
	rim = rim,
	portals = {
		duskwood_ashen = { 856, -856 },
	},
	rimTrees = 70,
	lakeLevel = -1,
	lakeDepth = 6,
	lakeShore = 14,
	swell = { amp = 6, scale = 280 },
	detail = { amp = 7, scale = 64 },
	fine = { amp = 1.6, scale = 16 },
	zones = {
		{ rect = { -800, -420, -420, 420 }, blend = 70, amp = 11 }, -- Werewolf Thicket: humps and roots
		{ rect = { -760, 420, -300, 800 }, blend = 60, amp = 8 }, -- Bear Hollow rims
		{ rect = { -420, -800, 70, -150 }, blend = 60, amp = 6 }, -- the manor's forest
		{ rect = { 300, -800, 800, -320 }, blend = 60, amp = 3 }, -- the village clearing
		{ rect = { 80, -290, 515, -10 }, blend = 60, amp = 2.5 }, -- crossroads bowl
		{ rect = { 300, 180, 800, 800 }, blend = 60, amp = 2 }, -- swamp
		{ rect = { -230, 10, 300, 200 }, blend = 50, amp = 3 }, -- witch marsh
		{ rect = { -260, 200, 300, 800 }, blend = 60, amp = 6 }, -- heart
	},
	hills = {
		-- Thicket humps and the Moon Glade knoll
		{ x = -606, z = -262, rx = 60, rz = 54, rot = 0, h = 4, flat = 0.55 },
		{ x = -520, z = -330, rx = 70, rz = 55, rot = 30, h = 7, flat = 0 },
		{ x = -700, z = -180, rx = 50, rz = 70, rot = 0, h = 6, flat = 0 },
		{ x = -520, z = 110, rx = 60, rz = 80, rot = 20, h = 6, flat = 0 },
		{ x = -660, z = 300, rx = 70, rz = 60, rot = 0, h = 7, flat = 0 },
		-- the forest between the thicket and the crossroads
		{ x = -300, z = -120, rx = 80, rz = 50, rot = 10, h = 5, flat = 0 },
		{ x = -40, z = -190, rx = 60, rz = 50, rot = 0, h = 4, flat = 0 },
		-- the cemetery knoll and the chapel's hill
		{ x = 10, z = -560, rx = 70, rz = 60, rot = 0, h = 3, flat = 0.5 },
		-- hills north of the village and around the barrow
		{ x = 220, z = -640, rx = 90, rz = 70, rot = 0, h = 7, flat = 0 },
		{ x = 760, z = -420, rx = 60, rz = 70, rot = 0, h = 5, flat = 0 },
	},
	ridges = ridges,
	plateaus = {
		-- Blood Cliffs: the scarp faces west (cliff 6), gentle at the north and south ends.
		{
			poly = { 650, -300, 626, -220, 612, -142, 606, -60, 610, 40, 604, 112, 622, 172, 900, 178, 900, -306 },
			cliff = { 70, 7, 6, 6, 6, 6, 60, 60, 70 },
			y = CLIFF_Y,
			noise = 1.4,
		},
		-- the manor's rise
		-- (2026-12-24: 126 x 102 for 92 x 74 in the open world, under the enlarged ruins)
		{ x = -130, z = -440, rx = 126, rz = 102, rot = 0, y = 13, cliff = 26, noise = 0.5, layout = "open" },
		{ x = -130, z = -440, rx = 92, rz = 74, rot = 0, y = 13, cliff = 26, noise = 0.5, layout = "closed" },
	},
	gorges = {
		{
			wall = 11,
			pts = {
				{ x = -318, z = 446, half = 12, floor = -3.5 },
				{ x = -410, z = 508, half = 18, floor = -4.5 },
				{ x = -514, z = 566, half = 22, floor = -5.5 },
				{ x = -604, z = 650, half = 26, floor = -6.5 },
				{ x = -700, z = 724, half = 24, floor = -7.5 },
				{ x = -760, z = 760, half = 20, floor = -8 },
			},
		},
	},
	basins = {
		{ x = 150, z = 372, rx = 142, rz = 132, rot = 0, depth = 12, flat = 0.42 }, -- the Heart's hollow
		{ x = 320, z = -110, rx = 176, rz = 112, rot = 8, depth = 3, flat = 0.3 }, -- Misty Crossroads
	},
	-- exp-bor (2026-12-17, PLAN §12 "Mroczny Bór nigdy płaski"; open world only, Logic/RegionTerrain `open`): the
	-- flattest hunting grounds get terraces (flat-topped knolls the groups roam on), hillocks and gullies, all 40+
	-- studs off the roads (their graded profiles stay as they are), off the sites, caves, hideouts and story places
	openRelief = {
		hills = {
			-- Werewolf Thicket: two terraces and a knoll among the humps
			{ x = -670, z = -90, rx = 55, rz = 40, rot = 20, h = 9, flat = 0.55 },
			{ x = -560, z = 280, rx = 58, rz = 44, rot = -15, h = 9, flat = 0.5 },
			{ x = -730, z = 380, rx = 46, rz = 40, rot = 0, h = 7, flat = 0.45 },
			-- Haunted Ruins: the old garden terraces west of the manor
			{ x = -270, z = -640, rx = 58, rz = 44, rot = 10, h = 9, flat = 0.55 },
			{ x = -370, z = -470, rx = 40, rz = 54, rot = 0, h = 9, flat = 0.5 },
			{ x = -70, z = -660, rx = 44, rz = 36, rot = 30, h = 8, flat = 0.45 },
			-- Heart of the Forest: knolls on the hollow's rim
			{ x = -130, z = 240, rx = 44, rz = 36, rot = 0, h = 9, flat = 0.45 },
			{ x = -60, z = 600, rx = 48, rz = 40, rot = 20, h = 8, flat = 0.5 },
			{ x = 220, z = 680, rx = 46, rz = 38, rot = -10, h = 8, flat = 0.5 },
			-- Cultist Village: high ground round the clearing
			{ x = 410, z = -730, rx = 50, rz = 34, rot = 0, h = 8, flat = 0.5 },
			{ x = 750, z = -560, rx = 36, rz = 50, rot = 0, h = 9, flat = 0.5 },
			-- Misty Crossroads: terraces on the bowl's rim (the flattest ground of the Duskwood)
			{ x = 112, z = -210, rx = 42, rz = 60, rot = 0, h = 10, flat = 0.55 },
			{ x = 300, z = -250, rx = 52, rz = 28, rot = 8, h = 7, flat = 0.5 },
			{ x = 470, z = -225, rx = 32, rz = 38, rot = 0, h = 8, flat = 0.5 },
			-- Troll Swamp: the dry west bank rises in two steps
			{ x = 335, z = 440, rx = 36, rz = 56, rot = 0, h = 9, flat = 0.5 },
			{ x = 335, z = 690, rx = 36, rz = 56, rot = 0, h = 8, flat = 0.5 },
			-- Witch Marsh: a knoll over its west end
			{ x = -190, z = 110, rx = 34, rz = 50, rot = 0, h = 7, flat = 0.5 },
		},
		basins = {
			-- gullies (narrow, steep-sided dells) through the Thicket, the Ruins' forest, the village's back and the
			-- Crossroads
			{ x = -680, z = 300, rx = 44, rz = 11, rot = 0, depth = 6, flat = 0.2 },
			{ x = -560, z = -150, rx = 56, rz = 11, rot = -20, depth = 5, flat = 0.2 },
			{ x = -280, z = -340, rx = 64, rz = 12, rot = 60, depth = 6, flat = 0.2 },
			{ x = 610, z = -690, rx = 52, rz = 11, rot = 15, depth = 5, flat = 0.2 },
			{ x = 205, z = -150, rx = 46, rz = 10, rot = 70, depth = 5, flat = 0.2 },
		},
	},
	marshes = {
		{
			-- Troll Swamp
			x = 584,
			z = 528,
			rx = 214,
			rz = 236,
			edge = 0.35,
			ragged = 0.3,
			level = -1.4,
			amp = 3.6,
			scale = 22,
			strength = 0.92,
			theme = "bog",
			islands = {
				{ x = sites.trollVillage.x, z = sites.trollVillage.z, r = 44, h = 1.4 },
				{ x = sites.swampJetty.x, z = sites.swampJetty.z - 14, r = 22, h = 1.2 },
				{ x = 500, z = 456, r = 30, h = 1.5 },
				{ x = 676, z = 420, r = 28, h = 1.4 },
				{ x = 530, z = 668, r = 30, h = 1.5 },
				{ x = 606, z = 716, r = 26, h = 1.3 },
			},
		},
		{
			-- Witch Marsh
			x = -56,
			z = 120,
			rx = 138,
			rz = 66,
			edge = 0.4,
			ragged = 0.3,
			level = -2.1,
			amp = 3.4,
			scale = 20,
			strength = 0.9,
			theme = "witch",
			islands = {
				{ x = sites.witchHut.x, z = sites.witchHut.z, r = 18, h = 1.2 },
			},
		},
		{
			-- rot pools on the floor of the Heart's hollow
			x = 150,
			z = 452,
			rx = 104,
			rz = 56,
			edge = 0.5,
			ragged = 0.35,
			level = -7.6,
			amp = 1.8,
			scale = 18,
			strength = 0.85,
			water = -7.1,
			theme = "rot",
		},
		{
			-- 2026-12-26: the black pool the witch's house stands over on its roots (Data/WorldModels witch_hut v03; last:
			-- a marsh's noise goes by its number)
			x = -84,
			z = 167,
			rx = 31,
			rz = 25,
			edge = 0.3,
			ragged = 0,
			level = -2.4,
			amp = 0,
			scale = 20,
			strength = 0.9,
			theme = "witch",
		},
	},
	flats = flats,
	ramps = {
		-- Bear Hollow: down from the north rim by the fallen giant, and from the south rim to the lost camp
		{ w = 8, pts = { { -566, 420 }, { -566, 470, 0 }, { -552, 520, -4 }, { -534, 548, -5.5 } } },
		{ w = 8, pts = { { -700, 610 }, { -676, 640, -2 }, { -652, 664, -6.2 } } },
	},
	crossings = {
		{ x = 389, z = -128, kind = "stone" }, -- the village road over the Black Stream at the crossroads
		{ x = 200, z = -20, kind = "wood" }, -- the main road
		{ x = 226, z = 117, kind = "ford" }, -- the swamp path
	},
	themes = {
		{ rect = { -800, -420, -420, 420 }, theme = "thicket" },
		{ rect = { -800, 420, -290, 800 }, theme = "hollow" },
		{ rect = { -420, -800, 70, -150 }, theme = "ruins" },
		{ rect = { 30, 200, 300, 800 }, theme = "rot" },
		{ rect = { -290, 200, 30, 800 }, theme = "thicket" }, -- 2026-12-29: the thicket's edge (Data/Areas)
		{ rect = { 300, -800, 800, -305 }, theme = "cult" },
		{ rect = { 70, -305, 520, -10 }, theme = "mist" },
		{ rect = { -260, -10, 300, 200 }, theme = "witch" },
		{ rect = { 300, 170, 800, 800 }, theme = "bog" },
		{ rect = { 520, -305, 800, 170 }, theme = "cliffs" },
	},
	defaultTheme = "forest",
	themeJitter = 44,
	patches = {
		{ x = sites.manor.x, z = sites.manor.z + 40, r = 22, material = "Cobblestone" }, -- the manor's courtyard
		{ x = sites.manor.x, z = sites.manor.z, r = 30, material = "Cobblestone" },
		{ x = 560, z = -560, r = 66, material = "Ground" },
		{ x = sites.ravagedCamp.x, z = sites.ravagedCamp.z, r = 14, material = "Ground" },
		{ x = 702, z = 612, r = 20, material = "Ground" },
		{ x = sites.moonstone.x, z = sites.moonstone.z, r = 11, material = "Ground" },
		{ x = 742, z = 0, r = 24, material = "Sandstone" }, -- the Crypt's courtyard
	},
	materialRules = {
		-- 2026-12-08: the free edge: red faces by the Blood Cliffs, dark slate elsewhere, mossy ledges and leaf litter
		{ minRim = 1, minSlope = 38, theme = "cliffs", mat = "Sandstone" },
		{ minRim = 1, minSlope = 38, minNoise = 0.6, mat = "Rock" },
		{ minRim = 1, minSlope = 38, mat = "Slate" },
		{ minRim = 1, minSlope = 24, minNoise = 0.45, mat = "Rock" },
		{ minRim = 1, minSlope = 24, mat = "Ground" },
		{ minRim = 1, maxNoise = 0.34, mat = "Mud" },
		{ minRim = 1, mat = "LeafyGrass" },
		{ minSlope = 40, plateau = true, mat = "Sandstone" },
		{ minSlope = 40, theme = "cliffs", mat = "Sandstone" },
		{ minSlope = 40, gorge = true, mat = "Slate" },
		{ minSlope = 40, mat = "Rock" },
		{ minSlope = 26, plateau = true, mat = "Sandstone" },
		{ minSlope = 12, maxSlope = 26, theme = "cliffs", minNoise = 0.48, mat = "Rock" },
		{ minSlope = 26, gorge = true, mat = "Rock" },
		{ minSlope = 30, minNoise = 0.5, mat = "Rock" },
		{ theme = "cliffs", minNoise = 0.64, mat = "Rock" },
		{ theme = "cliffs", maxNoise = 0.26, mat = "LeafyGrass" },
		{ theme = "cliffs", mat = "Ground" },
		{ theme = "thicket", minNoise = 0.74, mat = "Mud" },
		{ theme = "thicket", maxNoise = 0.26, mat = "Ground" },
		{ theme = "hollow", gorge = true, minNoise = 0.55, mat = "Ground" },
		{ theme = "hollow", minNoise = 0.72, mat = "Ground" },
		{ theme = "ruins", minNoise = 0.7, mat = "Ground" },
		{ theme = "ruins", maxNoise = 0.24, mat = "Mud" },
		{ theme = "rot", minNoise = 0.55, mat = "Mud" },
		{ theme = "rot", maxNoise = 0.2, mat = "Ground" },
		{ theme = "cult", minNoise = 0.5, mat = "Ground" },
		{ theme = "cult", maxNoise = 0.25, mat = "Mud" },
		{ theme = "mist", minNoise = 0.7, mat = "Mud" },
		{ theme = "mist", maxNoise = 0.3, mat = "Ground" },
		{ theme = "bog", marsh = true, mat = "Mud" },
		{ theme = "bog", minNoise = 0.56, mat = "Mud" },
		{ theme = "bog", maxNoise = 0.22, mat = "Ground" },
		{ theme = "witch", marsh = true, mat = "Mud" },
		{ theme = "witch", minNoise = 0.45, mat = "Mud" },
		{ theme = "witch", maxNoise = 0.2, mat = "Ground" },
		{ minNoise = 0.76, mat = "Mud" },
		{ maxNoise = 0.24, mat = "Ground" },
		{ mat = "LeafyGrass" },
	},
	flora = {
		thicket = {
			spacing = 17,
			dense = 0.35,
			sparse = 0.06,
			clump = 0.44,
			kinds = { gnarledOak = 46, darkPine = 34, duskDead = 12, giantOak = 8 },
			filler = 22,
			fillerKinds = { darkPine = 50, gnarledOak = 30, duskDead = 20 },
			under = { n = 34, kinds = { bramble = 5, duskFern = 4, sapling = 2, deadfall = 2, stump = 1 } },
		},
		hollow = {
			spacing = 18,
			dense = 0.3,
			sparse = 0.05,
			clump = 0.48,
			kinds = { gnarledOak = 40, darkPine = 40, duskDead = 20 },
			filler = 16,
			fillerKinds = { darkPine = 60, gnarledOak = 40 },
			under = { n = 32, kinds = { duskFern = 6, berryBush = 3, sapling = 1, deadfall = 2, stump = 1 } },
		},
		ruins = {
			spacing = 19,
			dense = 0.25,
			sparse = 0.04,
			clump = 0.5,
			kinds = { darkPine = 50, duskDead = 30, gnarledOak = 20 },
			filler = 13,
			fillerKinds = { darkPine = 60, duskDead = 40 },
			under = { n = 19, kinds = { bramble = 3, duskFern = 2, stump = 1, deadfall = 1 } },
		},
		rot = {
			spacing = 19,
			dense = 0.23,
			sparse = 0.04,
			clump = 0.5,
			kinds = { gnarledOak = 40, duskDead = 25, giantMushroom = 20, mossWillow = 15 },
			filler = 13,
			fillerKinds = { duskDead = 40, gnarledOak = 40, giantMushroom = 20 },
			under = { n = 23, kinds = { duskFern = 3, toadstools = 4, bramble = 1, deadfall = 1, stump = 1 } },
		},
		cult = {
			spacing = 21,
			dense = 0.18,
			sparse = 0.025,
			clump = 0.56,
			kinds = { darkPine = 60, duskDead = 25, gnarledOak = 15 },
			filler = 10,
			fillerKinds = { darkPine = 80, duskDead = 20 },
			under = { n = 11, kinds = { bramble = 2, duskFern = 1, stump = 1 } },
		},
		mist = {
			spacing = 21,
			dense = 0.15,
			sparse = 0.025,
			clump = 0.58,
			kinds = { duskDead = 40, mossWillow = 30, gnarledOak = 30 },
			filler = 10,
			fillerKinds = { duskDead = 50, mossWillow = 50 },
			under = { n = 12, kinds = { reedbed = 2, duskFern = 2, bramble = 1 } },
		},
		bog = {
			spacing = 21,
			dense = 0.15,
			sparse = 0.03,
			clump = 0.55,
			kinds = { mossWillow = 50, duskDead = 40, darkPine = 10 },
			filler = 13,
			fillerKinds = { mossWillow = 50, duskDead = 50 },
			under = { n = 16, kinds = { reedbed = 6, duskFern = 1 } },
		},
		witch = {
			spacing = 20,
			dense = 0.17,
			sparse = 0.03,
			clump = 0.55,
			kinds = { mossWillow = 40, duskDead = 40, gnarledOak = 20 },
			filler = 10,
			fillerKinds = { mossWillow = 50, duskDead = 50 },
			under = { n = 14, kinds = { reedbed = 4, toadstools = 2, duskFern = 1 } },
		},
		cliffs = {
			spacing = 22,
			dense = 0.12,
			sparse = 0.02,
			clump = 0.6,
			kinds = { duskDead = 55, darkPine = 45 },
			filler = 6,
			fillerKinds = { duskDead = 60, darkPine = 40 },
			under = { n = 10, kinds = { thorns = 4, bramble = 1 } },
		},
		forest = {
			spacing = 18,
			dense = 0.3,
			sparse = 0.05,
			clump = 0.48,
			kinds = { gnarledOak = 45, darkPine = 40, duskDead = 15 },
			filler = 16,
			fillerKinds = { darkPine = 50, gnarledOak = 50 },
			under = { n = 24, kinds = { duskFern = 4, bramble = 3, sapling = 1 } },
		},
	},
	respawns = respawns,
}

return table.freeze(shape)

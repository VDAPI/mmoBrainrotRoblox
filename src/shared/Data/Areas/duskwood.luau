--!strict
-- Duskwood (20–45): monster areas, roads, water and cave entrances (S19), rebuilt in S45 around a shaped terrain
-- (Logic/RegionTerrain, shape in Data/Terrain/duskwood): old rooty forest on rolling ground; the Black Stream
-- falls from the Blood Cliffs (east), runs west through Misty Crossroads under a stone bridge, south under the main
-- road past the Witch Marsh into the Troll Swamp; Bear Hollow is a deep gorge, the haunted manor stands on a rise,
-- the Heart of the Forest is a hollow around the Elder Tree. `sites` are the places of the buildings and landmarks
-- (Logic/DuskwoodGen builds them); the layout draws the roads from here; Logic/AreaSpawns places the groups.

local Types = require("./Types")
local WorldModels = require("../../Logic/WorldModels")

-- Building and landmark sites: x, z (map-relative), rot (yaw in degrees; the front of a building is local -Z,
-- facing (-sin rot, -cos rot): 0 north, 90 west, 180 south, 270 east). Names are unique across all maps (/tparea).
type Site = Types.Site

local SITES: { [string]: Site } = {
	-- Werewolf Thicket
	duskGate = { x = -646, z = 9, rot = 90 }, -- warning gate over the road between two giant gnarled oaks
	ravagedCamp = { x = -598, z = -76, rot = 160 }, -- hunters' camp torn apart at the forest's edge
	moonstone = { x = -606, z = -262, rot = 0 }, -- Moon Glade: clawed menhir in a trampled ring
	boneTree = { x = -540, z = 214, rot = 0 }, -- bones and antlers under a black dead tree
	-- R13: the Wolf Den's cave cliff (Data/WorldModels cave_cliff): the mouth on its cave entry, the courtyard south
	wolfDen = { x = -420, z = -745, rot = 180 },
	-- Bear Hollow
	fallenGiant = { x = -514, z = 566, rot = 0 }, -- giant trunk lying across the gorge (a bridge)
	lostCamp = { x = -626, z = 664, rot = 30 }, -- lost hunters' camp on the gorge floor
	-- Haunted Ruins
	manor = { x = -130, z = -436, rot = 180 }, -- overgrown manor on its rise (courtyard in front)
	cemetery = { x = -6, z = -520, rot = 200 }, -- family cemetery behind a bent iron fence
	chapel = { x = 4, z = -586, rot = 180 }, -- chapel with a broken window
	familyCrypt = { x = 54, z = -560, rot = 270 }, -- open family crypt with a grate (coins inside)
	-- Heart of the Forest
	elderTree = { x = 150, z = 372, rot = 180 }, -- the Elder Tree in its hollow
	-- Cultist Village
	cultVillage = { x = 554, z = -563, rot = 220 }, -- centre of the palisade
	ritualCircle = { x = 596, z = -606, rot = 220 }, -- runestones and the altar with violet fire
	cultHall = { x = 600, z = -528, rot = 51 }, -- long hall of the cult
	serpentPond = { x = 436, z = -640, rot = 0 }, -- fenced pond of the serpents
	-- Misty Crossroads
	-- R12: Mglisty Rozstaj (Data/WorldModels misty_crossroads, its origin the totem's foot at the roads' junction
	-- (364, -30)): the shrine's site on the middle of the stone ring's terrace (the gallows' site gone with it: nothing
	-- shaped like a gallows)
	wayShrine = { x = 398, z = -60, rot = 230 }, -- wayside shrine with a mossy figure and a lantern
	-- Troll Swamp
	trollVillage = { x = 690, z = 647, rot = 300 }, -- domed huts of logs, moss and bones on an island
	sunkenTower = { x = 628, z = 580, rot = 20 }, -- half-sunk leaning watchtower
	swampJetty = { x = 594, z = 506, rot = 180 }, -- jetty with a boat and a lantern (fishing)
	stiltVillage = { x = 452, z = 586, rot = 90 }, -- abandoned village on stilts with walkways
	-- Witch Marsh
	witchHut = { x = -64, z = 135, rot = 160 }, -- crooked hut on stilts (2026-12-24: by the enlarged model's cauldron)
	hangingTree = { x = 66, z = 72, rot = 0 }, -- hanging tree with charms and bone chimes
	-- Blood Cliffs
	cryptGate = { x = 768, z = 0, rot = 90 }, -- monumental gate carved in the rock over the Crypt
	blackFall = { x = 612, z = -142, rot = 270 }, -- black waterfall of the Black Stream
	batRoost = { x = 616, z = -40, rot = 270 }, -- overhang with bat nests in the wall
	-- prepared: bat_cliffs
	-- 2026-12-23 (prepared): Klify Nietoperzy (Data/WorldModels bat_cliffs): the bowl's middle, its arch to the south-west
	batCliffs = { x = 738, z = -146, rot = 160 },
	-- prepared: bear_hollow
	-- 2026-12-23 (prepared): Gawra Czarnych (Data/WorldModels bear_hollow): the gorge's blind end, open to the north-east
	bearHollow = { x = -736, z = 742, rot = 301.5 },
	-- prepared: rotting_grove
	-- 2026-12-23 (prepared): Zgniły Gaj (Data/WorldModels rotting_grove): the grove's floor, its arches to the north
	rottingGrove = { x = 205, z = 622, rot = 15 },
}

-- S103: a point given in a site's local frame (same formula as Logic/WorldGen/Kit.toWorld; tests compare them).
local function atSite(name: string, lx: number, lz: number): (number, number)
	local s = SITES[name]
	local r = math.rad(s.rot)
	local c, sn = math.cos(r), math.sin(r)
	return s.x + c * lx + sn * lz, s.z - sn * lx + c * lz
end

-- S103: places of the Duskwood story NPCs (Data/Npcs regionfolk), inside the avoid circles of existing sites, so no
-- monster group or gathering node moves.
local function spot(site: string, lx: number, lz: number, facing: number): Types.NpcSpot
	local x, z = atSite(site, lx, lz)
	return { x = x, z = z, facing = facing }
end

local NPC_SPOTS: { [string]: Types.NpcSpot } = {
	-- by the cold fire of the ravaged hunters' camp, facing the road
	radomir = spot("ravagedCamp", -6, -11, 160),
	-- before the chapel's door, facing the cemetery the player comes from
	oswin = spot("chapel", 3, -14, 180),
	-- beside the wayside shrine, under its little roof
	jorund = spot("wayShrine", -5, -6, 230),
	-- on the dry west shore by the stilt village (the village itself stands in the water; the first of the planned
	-- points 416 / 592, 418 / 566, 424 / 612 that passes the ground checks of tests/duskwood.spec)
	ragna = { x = 416, z = 592, facing = 0 },
	-- S106: places of the Duskwood side arc NPCs (Data/Npcs regionfolk), inside the avoid circles of existing sites, so
	-- no monster group or gathering node moves.
	huntress = { x = -628, z = 28, facing = 200 }, -- the north edge of the Dusk Gate, off the road
	beekeeper = { x = -494, z = 548, facing = 45 }, -- the gorge's lip at the end of the Fallen Giant
	gravedigger = spot("cemetery", 6, -22, 200), -- before the gap in the cemetery fence
	herbalist = { x = 147.4, z = 342.1, facing = 0 }, -- 30 studs before the Elder Tree, between roots
	-- R12: under the misty crossroads' shelter (Data/WorldModels misty_crossroads, Blender (-32, -18)), facing the
	-- junction, clear of the main road
	warden = { x = 332, z = -12, facing = 300 },
	ferryman = { x = 582, z = 496, facing = 135 }, -- on land at the foot of the jetty
	exorcist = { x = 74, z = 60, facing = 160 }, -- a dry tussock before the hanging tree
	mason = { x = 668, z = 30, facing = 270 }, -- on the Blood Cliffs plateau, off the Crypt's yard
}

-- S103: quest anchors of the story (chapter II), inside the avoid circles of their sites; `rot` = the site's yaw (the
-- frame of the props of Logic/DuskwoodGen/Quest and of the client effects).
local function anchor(id: string, site: string, lx: number, lz: number, y: number): Types.QuestAnchor
	local x, z = atSite(site, lx, lz)
	return { id = id, x = x, z = z, y = y, rot = SITES[site].rot }
end

-- S106: an anchor at a map point of its own (no site frame), `rot` = the yaw of its prop.
local function free(id: string, x: number, z: number, rot: number): Types.QuestAnchor
	return { id = id, x = x, z = z, y = 2, rot = rot }
end

local QUEST_ANCHORS: { Types.QuestAnchor } = {
	anchor("moonstone_rune", "moonstone", 0, -4, 2.5), -- the face of the menhir on the Moon Glade
	anchor("lost_camp", "lostCamp", -3, -7, 1.5), -- the broken chest and the crossbow on the gorge floor
	anchor("chapel_window", "chapel", 0, 4, 2), -- inside the chapel, before the altar, facing the stained glass
	anchor("family_crypt", "familyCrypt", 0, -8, 1.5), -- the crypt's mouth with the grate swung aside
	anchor("elder_tree", "elderTree", 0, -9, 2.5), -- before the crack of the Elder Tree
	anchor("crypt_seal", "cryptGate", 15, -21, 3), -- before the right niche of skulls, 15 studs from the Crypt's mouth
	-- S106: anchors of the Duskwood side arcs (dw_*). Those away from a site stand 10+ studs from every monster group;
	-- `rot` turns their prop (Logic/DuskwoodGen/Quest, local +Z = away from the road or towards the water).
	free("dw_lantern_1", -596, 21, 0), -- the main road through the Werewolf Thicket, north verge
	free("dw_lantern_2", -516, 9, 180), -- south verge, clear of the forest's trees
	free("dw_lantern_3", -440, 16, 0), -- north verge, 10 studs from the road's own lantern
	anchor("dw_bonetree", "boneTree", 0, -6, 2), -- before the Bone Tree's trophies
	free("dw_hive_1", -686, 334, 0), -- by the fallen hive at the Thicket's edge (Thicket Beehive)
	free("dw_hive_2", -470, 600, 0), -- Bear Hollow, on the gorge's floor
	free("dw_hive_3", -600, 700, 0), -- Bear Hollow, the west end of the gorge
	anchor("dw_grave_1", "cemetery", -16, -10.5, 1.5), -- grave n = 1 (row 1, column 1)
	anchor("dw_grave_2", "cemetery", 16, -10.5, 1.5), -- grave n = 5
	anchor("dw_grave_3", "cemetery", 8, -3.5, 1.5), -- grave n = 9
	anchor("dw_grave_4", "cemetery", 16, 10.5, 1.5), -- grave n = 20
	anchor("dw_ossuary", "cemetery", 0, 22, 1.5), -- behind the back fence: the servants' common grave
	free("dw_burrow_1", -2.5, 363.5, 0), -- at the mouth of ghoul burrow 1 (Heart BURROWS[1])
	free("dw_burrow_2", 201, 520, 0), -- burrow 3
	free("dw_burrow_3", 35, 230, 0), -- burrow 4
	free("dw_waymark_1", 416, -202, 73), -- the road to the Cultist Village, east verge
	free("dw_waymark_2", 440, -283, 73),
	free("dw_waymark_3", 475, -380, 68),
	-- before the two cages of the Cultist Village (2026-12-23: in the west yard of the village's model, off the plaza of
	-- the enlarged one, Logic/DuskwoodGen/Cult CAGES; each anchor 4.5 studs before its cage, the cage at its -Z)
	free("dw_cage_1", SITES.cultVillage.x - 54, SITES.cultVillage.z - 42.4, 58.5),
	free("dw_cage_2", SITES.cultVillage.x - 41, SITES.cultVillage.z - 35.4, 238.5),
	-- the Troll Swamp's reed shore is soft marsh; the traps stand on the nearest firm ground by the jetty, the prop
	-- towards the water
	free("dw_trap_1", 572, 502, 296),
	free("dw_trap_2", 606, 500, 45),
	-- R08: on the troll village model's island between the great cauldron and the giant's bones (Blender (6, -21))
	{ id = "dw_troll_hoard", x = 683.5, z = 631.8, y = 1.5, rot = 11.3 },
	anchor("dw_charm_1", "hangingTree", 0, -6, 2), -- under the hanging tree
	free("dw_charm_2", 143, 104, 306), -- the path through the Witch Marsh, west verge
	free("dw_charm_3", 203, 119, 345), -- north verge, before the ford
	anchor("dw_cauldron", "witchHut", 11, -1, 1.5), -- 3 studs before the witches' cauldron
	-- the road's cut up the Blood Cliffs, on the verge (the props lean on the cut's wall)
	free("dw_shore_1", 590, 5, 0),
	free("dw_shore_2", 604, -4, 180),
	free("dw_shore_3", 634, 4, 0),
}

-- The Black Stream and its head on the cliffs (typed apart: only the first has shallows).
local STREAMS: { Types.Stream } = {
	{
		id = "blackStream",
		points = {
			598,
			-140,
			520,
			-150,
			452,
			-142,
			392,
			-128,
			330,
			-104,
			262,
			-74,
			206,
			-40,
			192,
			40,
			226,
			116,
			296,
			196,
			352,
			284,
			430,
			338,
			480,
			380,
		},
		widths = { 6, 7, 8, 9, 9, 10, 10, 10, 11, 11, 12, 12, 12 },
		bank = 5,
		depth = 2.6,
		into = "marsh:1",
		shallows = { { x = 226, z = 117, r = 14, depth = 0.7 } }, -- the ford of the swamp path
	},
	{
		-- on the Blood Cliffs plateau to the lip of the black waterfall
		id = "blackStreamHead",
		-- (2026-12-23, prepared: from the plateau's north side, off the bat cliffs' model; 700,-176 / 664,-158 before; along
		-- the plateau's edge since the cliffs were enlarged)
		points = { 658, -222, 638, -184, 618, -142 },
		widths = { 3, 4, 5 },
		bank = 3,
		depth = 1.2,
		into = "fall",
		centreOnly = true,
	},
}

-- 2026-12-25: narrow forest roads from the two ways that ended in the trees; monsters keep PEACE studs off them (their
-- walkers are 20 and more, the grounds round them up to 44).
-- From Wolf Gorge's canyon (Data/WorldWays wilczy_wawoz, its last point), past the way to the rotting grove, over the
-- Heart's north-west and round the Heart Tree into the werewolves' thicket, the forest's lowest levels, onto the main road.
local GORGE_ROAD: Types.Road = {
	points = {
		-40,
		740,
		-42,
		694,
		-10,
		654,
		10,
		600,
		12,
		540,
		22,
		488,
		-28,
		442,
		-98,
		404,
		-168,
		364,
		-238,
		304,
		-300,
		262,
		-360,
		222,
		-408,
		162,
		-424,
		90,
		-412,
		40,
		-408,
		-3,
	},
	width = 8,
	material = "Ground",
}
-- From the smugglers' tunnel (sciezka_przemytnikow) round the bog's firm east shore, behind the trolls' village, along the
-- cliffs' foot to the swamp path.
local BOG_ROAD: Types.Road = {
	points = {
		792,
		792,
		838,
		728,
		862,
		650,
		842,
		566,
		814,
		486,
		776,
		414,
		716,
		350,
		662,
		300,
		610,
		258,
		556,
		222,
		498,
		198,
		430,
		202,
		365,
		221,
	},
	width = 8,
	material = "Mud",
}
local PEACE = 44

local function peaceOf(roads: { Types.Road }): { Types.Circle }
	local out: { Types.Circle } = {}
	for _, road in roads do
		local p = road.points
		for i = 1, #p - 3, 2 do
			local dx, dz = p[i + 2] - p[i], p[i + 3] - p[i + 1]
			local n = math.ceil(math.sqrt(dx * dx + dz * dz) / 40)
			for k = 0, n do
				table.insert(out, { x = p[i] + dx * k / n, z = p[i + 1] + dz * k / n, r = PEACE })
			end
		end
	end
	return out
end

local data: Types.MapAreas = {
	map = "duskwood",
	roads = {
		-- the main road: Meadows portal -> dusk gate -> forest -> crossroads -> cut up the Blood Cliffs -> Crypt
		{
			points = {
				-888, -- 2026-12-08: from the arch at the end of the ravine (Data/Terrain/duskwood `rim`)
				0,
				-850,
				6,
				-790,
				0,
				-640,
				10,
				-480,
				20,
				-330,
				-28,
				-200,
				-60,
				-60,
				-34,
				80,
				0,
				230,
				-24,
				-- R12: through the misty crossroads' bowl (Data/WorldModels misty_crossroads): its west mouth, the
				-- junction at the totem, its east mouth
				290,
				-19,
				364,
				-30,
				438,
				-12,
				470,
				-12,
				560,
				0,
				640,
				0,
				724,
				0,
			},
			width = 12,
			material = "Ground",
		},
		-- from the city portal (2026-12-08: through its ravine)
		{ points = { -888, 166, -850, 160, -790, 160, -620, 92, -480, 20 }, width = 10, material = "Ground" },
		{ points = { -200, -60, -170, -200, -134, -346 }, width = 10, material = "Ground" }, -- up to the manor
		-- the village (R12: from the misty crossroads' totem out of its north mouth to the Black Stream's crossing)
		{
			points = { 364, -30, 373, -64, 379, -82, 380.4, -110, 392, -150, 446, -330, 500, -462 },
			width = 10,
			material = "Ground",
		},
		{ points = { 80, 0, 150, 96, 240, 120, 330, 180, 400, 262, 430, 310 }, width = 8, material = "Mud" }, -- swamp path
		-- (2026-12-08: up the gorge to the Ashen Wastes' arch)
		{
			points = { 560, 0, 554, -150, 574, -300, 640, -430, 700, -566, 736, -720, 762, -754, 806, -792, 842, -838 },
			width = 10,
			material = "Ground",
		},
		{ points = { -480, 20, -452, -150, -420, -400, -420, -718 }, width = 8, material = "Ground" }, -- Wolf Den
		{ points = { -170, -200, 30, -300, 116, -470, 176, -720 }, width = 8, material = "Ground" }, -- the barrow
		{ points = { -620, 92, -612, 260, -566, 420 }, width = 8, material = "Ground" }, -- into Bear Hollow
		-- prepared: bat_cliffs
		-- 2026-12-23 (prepared): from the main road up to the bat cliffs' arch (Data/WorldModels bat_cliffs)
		{ points = { 696, 0, 707, -40, 713, -74 }, width = 10, material = "Ground" },
		-- prepared: rotting_grove
		-- 2026-12-23 (prepared): a narrow path from the Elder Tree's hollow to the rotting grove (rotting_grove)
		{ points = { 22, 488, 60, 470, 150, 500, 182, 535 }, width = 6, material = "Ground" },
		GORGE_ROAD,
		BOG_ROAD,
	},
	lakes = {
		{ x = 604, z = 566, r = 42 }, -- open water of the Troll Swamp (jetty, sunken tower)
		{ x = 436, z = -640, r = 13 }, -- the serpents' pond
	},
	streams = STREAMS,
	avoid = {
		{ x = -770, z = 0, r = 70 }, -- Meadows portal
		{ x = -770, z = 160, r = 60 }, -- city portal
		{ x = 740, z = -740, r = 60 }, -- Ashen portal
		{ x = -690, z = -36, r = 24 }, -- the scout
		-- respawn points (Data/Terrain/duskwood respawns)
		{ x = -700, z = 52, r = 40 },
		{ x = -166, z = -196, r = 35 },
		{ x = 112, z = 84, r = 35 },
		{ x = 400, z = -262, r = 35 },
		{ x = 336, z = 140, r = 35 },
		{ x = 684, z = 44, r = 35 },
		-- 2026-12-25: the flat tops of the rocks by the two hanging ways, inside the larger grounds but with no way up
		{ x = 674, z = 172, r = 48 },
		{ x = 802, z = 100, r = 32 },
		{ x = 540, z = -850, r = 34 },
		-- buildings and landmarks
		{ x = SITES.duskGate.x, z = SITES.duskGate.z, r = 30 },
		{ x = SITES.ravagedCamp.x, z = SITES.ravagedCamp.z, r = 30 },
		{ x = SITES.moonstone.x, z = SITES.moonstone.z, r = 30 },
		{ x = SITES.boneTree.x, z = SITES.boneTree.z, r = 22 },
		{ x = SITES.fallenGiant.x, z = SITES.fallenGiant.z, r = 30 },
		{ x = SITES.lostCamp.x, z = SITES.lostCamp.z, r = 30 },
		-- R13: the Wolf Den's cave cliff (Data/WorldModels cave_cliff): its arc, its wings and the courtyard
		{ x = SITES.wolfDen.x, z = SITES.wolfDen.z, r = 92 },
		-- R09: the Haunted Ruins (Data/WorldModels haunted_ruins) round the manor's site: their walls and the crypt
		{ x = SITES.manor.x, z = SITES.manor.z, r = 124 },
		{ x = SITES.cemetery.x, z = SITES.cemetery.z, r = 38 },
		{ x = SITES.chapel.x, z = SITES.chapel.z, r = 24 },
		{ x = SITES.familyCrypt.x, z = SITES.familyCrypt.z, r = 20 },
		{ x = SITES.elderTree.x, z = SITES.elderTree.z, r = 40 },
		{ x = SITES.cultVillage.x, z = SITES.cultVillage.z, r = 138 },
		{ x = SITES.serpentPond.x, z = SITES.serpentPond.z, r = 30 },
		{ x = SITES.wayShrine.x, z = SITES.wayShrine.z, r = 22 }, -- R12: inside the crossroads' circle below
		{ x = 364, z = -30, r = 70 }, -- R12: the misty crossroads' bowl (Data/WorldModels misty_crossroads)
		-- 2026-12-24: the cult's yard behind its stone ring (the plaza, the Elite's circle; 2026-12-25: so wide that no
		-- roaming group comes up in the watchers, the heap of lanterns, the throne or the caravan's wreck)
		{ x = 472, z = -64, r = 46 },
		{ x = 444, z = -106, r = 36 },
		{ x = 441, z = -33, r = 18 },
		{ x = 698, z = 662, r = 104 }, -- R08: the village's model (Data/WorldModels troll_village), its middle
		{ x = SITES.swampJetty.x, z = SITES.swampJetty.z, r = 26 },
		{ x = SITES.stiltVillage.x, z = SITES.stiltVillage.z, r = 40 },
		-- 2026-12-24: the witches' mud island: the hut, the plaza, the Elite's circle, the spit (Data/WorldModels witch_hut)
		{ x = -83, z = 158, r = 36 },
		{ x = SITES.witchHut.x, z = SITES.witchHut.z, r = 30 },
		{ x = -36, z = 122, r = 32 },
		{ x = -128, z = 122, r = 24 },
		{ x = 2, z = 116, r = 14 },
		{ x = SITES.hangingTree.x, z = SITES.hangingTree.z, r = 22 },
		{ x = SITES.cryptGate.x, z = SITES.cryptGate.z, r = 30 },
		{ x = SITES.blackFall.x, z = SITES.blackFall.z, r = 26 },
		-- prepared: bat_cliffs
		{ x = SITES.batCliffs.x, z = SITES.batCliffs.z, r = 96 }, -- 2026-12-23 (prepared): the bat cliffs' spires
		-- prepared: bear_hollow
		{ x = SITES.bearHollow.x, z = SITES.bearHollow.z, r = 148 }, -- 2026-12-23 (prepared): the bears' gully
		-- prepared: rotting_grove
		{ x = SITES.rottingGrove.x, z = SITES.rottingGrove.z, r = 116 }, -- 2026-12-23 (prepared): the rotting grove
	},
	peace = peaceOf({ GORGE_ROAD, BOG_ROAD }),
	caves = {
		-- 2026-12-24: its sign out by the clawed trunks at the way in, not in the wolf's jaw
		{ cave = "duskwood_den", x = -420, z = -745, rot = 180, sign = { x = -21, z = -72 } },
		{ cave = "duskwood_barrow", x = 180, z = -745, rot = 180 },
		-- W28: in the gateway of the facade (Logic/DuskwoodGen/Cliffs cryptGate), it stood 6 studs before it
		{ cave = "duskwood_cave", x = 748.5, z = 0, rot = 90 },
	},
	sites = SITES,
	npcSpots = NPC_SPOTS, -- S103
	questAnchors = QUEST_ANCHORS, -- S103
	areas = {
		{
			id = "duskwood_werethicket",
			nameKey = "area.duskwood_werethicket",
			lv = { 20, 27 },
			kinds = { "werewolf", "blackBear" },
			mix = { werewolf = 0.65, blackBear = 0.35 },
			-- R13: north to the Wolf Den, its cave cliff's courtyard the werewolves' camp (Data/WorldModels cave_cliff)
			-- 2026-12-25 (Duskwood twice as large): the whole west of the square, over the gorge the bears left (a seat of the
			-- werewolves), up to the seam with the new land
			rect = { -976, -976, -300, 976 },
			inward = true,
			groups = 14,
			profile = "exp", -- S33: werewolf packs
			arrive = { x = -682, z = 7 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.moonstone.x, z = SITES.moonstone.z },
			decor = "thicket",
		},
		{
			id = "duskwood_bearhollow",
			nameKey = "area.duskwood_bearhollow",
			lv = { 21, 27 },
			kinds = { "blackBear", "werewolf" },
			rect = { -760, 420, -300, 780 },
			groups = 6,
			profile = "loot", -- S33: the hollow keeps the gear of lost hunters
			arrive = { x = -528, z = 596 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.fallenGiant.x, z = SITES.fallenGiant.z },
			decor = "hollow",
		},
		{
			id = "duskwood_ruins",
			nameKey = "area.duskwood_ruins",
			lv = { 24, 31 },
			kinds = { "forestWraith", "ghoul" },
			mix = { forestWraith = 0.6, ghoul = 0.4 },
			-- 2026-12-25: from the thicket to the crossroads, south to the main road
			rect = { -300, -976, 80, -40 },
			inward = true,
			groups = 9,
			profile = "gold", -- S33: wraiths of the old nobles keep their coin
			arrive = { x = 73, z = -384 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.manor.x, z = SITES.manor.z },
			decor = "ruins",
		},
		{
			id = "duskwood_heart",
			nameKey = "area.duskwood_heart",
			lv = { 26, 33 },
			kinds = { "rotEnt", "ghoul" },
			-- 2026-12-25: the whole south between the thicket and the swamp, round the southern inlet
			rect = { -300, 200, 340, 976 },
			inward = true,
			groups = 10,
			profile = "exp", -- S33: ghouls swarm around the rotten heart
			arrive = { x = -287, z = 271 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.elderTree.x, z = SITES.elderTree.z },
			decor = "rot",
		},
		{
			id = "duskwood_cultvillage",
			nameKey = "area.duskwood_cultvillage",
			lv = { 29, 37 },
			kinds = { "darkCultist", "bogSerpent", "forestWraith" },
			mix = { darkCultist = 0.6, bogSerpent = 0.3, forestWraith = 0.1 },
			-- 2026-12-25: the whole north-east down to the main road: the village, the barrow, the crossroads (their own ground
			-- before: `absorbed` in Data/Areas/Absorbed, its camp a second seat) and the cliffs' northern half
			rect = { 80, -976, 976, -10 },
			inward = true,
			groups = 14,
			profile = "gold", -- S33: the cult's tithes
			arrive = { x = 88, z = -415 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.ritualCircle.x, z = SITES.ritualCircle.z },
			-- on the village's yard, between the cultists' plaza and the altar (the old ritual circle's site lies under the
			-- roof of the model's hall: the Apostate stood on it, out of reach)
			foe = { x = 549, z = -554 },
			decor = "cult",
		},
		{
			id = "duskwood_swamp",
			nameKey = "area.duskwood_swamp",
			lv = { 32, 44 },
			kinds = { "swampTroll", "bogSerpent", "marshWitch" },
			-- 2026-12-25: from the main road over the cliffs' southern half and the Crypt's yard to the bog's far shore
			rect = { 340, -10, 976, 976 },
			inward = true,
			groups = 14,
			roll = 14, -- (2026-12-25: none on the rim's foot or by an arrival, the trolls the most)
			profile = "exp", -- S33: trolls and serpents in numbers
			arrive = { x = 351, z = 205 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.sunkenTower.x, z = SITES.sunkenTower.z },
			decor = "bog",
		},
		{
			id = "duskwood_witchmarsh",
			nameKey = "area.duskwood_witchmarsh",
			lv = { 36, 44 },
			kinds = { "marshWitch", "swampTroll" },
			mix = { marshWitch = 0.65, swampTroll = 0.35 },
			-- 2026-12-25: a ground of its own still (its levels are the Heart's neighbours' only here): the marsh with both
			-- shores; the main road's belt north of it, z -40 .. 40, stays free of it
			rect = { -300, 40, 340, 200 },
			inward = true,
			groups = 6,
			profile = "loot", -- S33: witches' charms and trinkets
			arrive = { x = 328, z = 179 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.witchHut.x, z = SITES.witchHut.z },
			decor = "witch",
		},
		{
			id = "duskwood_bloodcliffs",
			nameKey = "area.duskwood_bloodcliffs",
			lv = { 40, 45 },
			kinds = { "bloodBat", "marshWitch" },
			rect = { 520, -300, 780, 160 },
			groups = 6,
			arrive = { x = 536, z = -3 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.cryptGate.x, z = SITES.cryptGate.z },
			decor = "cliffs",
		},
	},
	-- S134i: Elite II hideouts, the rings of dead trees (Logic/WorldGen/Lairs "deadring"); places picked off roads, water,
	-- buildings and every area group (no group moved), facing the nearest road.
	lairs = {
		-- 2026-12-23: in the rotting grove (Data/WorldModels rotting_grove camp.elite; at the Heart's edge, (258, 228), before)
		WorldModels.hideout("duskwood", "rotting_grove", {
			id = "duskwood_hangedring",
			nameKey = "lair.duskwood_hangedring.name",
			area = "duskwood_heart",
			rot = 15,
			lv = { 30, 32 },
			elite2 = "rotEnt",
			guards = { "rotEnt", "ghoul" },
			guardGroups = 2,
			nodes = { "bush_nightshade", "vein_iron" },
			theme = "deadring",
		}),
		{
			id = "duskwood_drownedring", -- a dry islet between the Troll Swamp's pools
			nameKey = "lair.duskwood_drownedring.name",
			area = "duskwood_swamp",
			x = 463,
			z = 266,
			r = 22,
			rot = 120,
			lv = { 35, 37 },
			elite2 = "bogSerpent",
			guards = { "bogSerpent", "swampTroll" },
			guardGroups = 3,
			nodes = { "bush_moonpetal", "vein_iron", "bush_nightshade" },
			theme = "deadring",
		},
		-- 2026-12-23: in the bat cliffs' bowl (Data/WorldModels bat_cliffs camp.elite; on a knoll at (564, 50) before)
		WorldModels.hideout("duskwood", "bat_cliffs", {
			id = "duskwood_gallowsknoll",
			nameKey = "lair.duskwood_gallowsknoll.name",
			area = "duskwood_bloodcliffs",
			rot = 160,
			lv = { 42, 44 },
			elite2 = "bloodBat",
			guards = { "bloodBat", "marshWitch" },
			guardGroups = 2,
			nodes = { "vein_silver", "bush_moonpetal" },
			theme = "deadring",
		}),
	},
}

return data

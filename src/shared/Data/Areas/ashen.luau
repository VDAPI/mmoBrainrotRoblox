--!strict
-- Ashen Wastes (45–70): monster areas, roads, water and cave entrances (S19), rebuilt in S46 around a shaped terrain
-- (Logic/RegionTerrain, shape in Data/Terrain/ashen): a grey ash plain cut by glowing cracks in the west (the portals
-- open under the Ribcage Gate), the ash orc fortress on its basalt plateau in the north-west, the Golem Fields round
-- a lava crater in the middle (the Fire Vein runs from it under a stone bridge into cooling lakes), the burnt town on
-- its knoll in the south, the sea of dunes on a sand plateau in the south-east, the forest of spires in the
-- north-east, the old royal road between them and the necropolis with its pyramid in the east, where the main road
-- ends at the gate of Deepforge. `sites` are the places of the buildings and landmarks (Logic/AshenGen builds them);
-- the layout draws the roads from here; Logic/AreaSpawns places the groups. Lava is not water: it lives in
-- Data/Terrain/ashen (`lava`), `lakes` holds only the two hot pools.

-- 2026-12-25 (the bigger Wastes, docs/zespol/swiat/UKLAD-POTWOROW.md): five large grounds share the whole square; the Dead
-- Oasis and the Burnt Ruins are seats of their neighbours (Data/Areas/Absorbed); the Ash Road's and the Desert Tombs'
-- grounds lie on the land east of it (Data/Lands/emberlands).

local Types = require("./Types")
local WorldModels = require("../../Logic/WorldModels")

-- Building and landmark sites: x, z (map-relative), rot (yaw in degrees; the front of a building is local -Z,
-- facing (-sin rot, -cos rot): 0 north, 90 west, 180 south, 270 east). Names are unique across all maps (/tparea).
type Site = Types.Site

local SITES: { [string]: Site } = {
	-- Salamander Flats
	ribcage = { x = -612, z = 0, rot = 90 }, -- ribs of a giant beast arching over the road from the portals
	hyenaDen = { x = -598, z = -58, rot = 180 }, -- a skull driven into the ash, the hyenas' den under it
	glowPit = { x = -590, z = -190, rot = 0 }, -- the Glowing Pit: a shallow bowl with a lava pool
	fissures = { x = -540, z = -128, rot = 30 }, -- basalt slabs where the salamanders bask by the cracks
	hotSpring = { x = -680, z = 300, rot = 0 }, -- steaming pool with a sulphur rim (fishing)
	-- Dead Oasis
	strandedBoat = { x = -652, z = 650, rot = 30 }, -- a boat stranded on the dry bed far from the water
	oasisJetty = { x = -560, z = 536, rot = 0 }, -- the old jetty running over the dry bed to the last pond
	-- R09: the caravan rest of the Dead Oasis (Data/WorldModels dead_oasis, Blender (43, -27)): its carts and awnings
	caravanGrave = { x = -507, z = 594, rot = 200 }, -- torn tents, overturned wagons, pack animal skeletons
	-- R09: in the caravan rest of the Dead Oasis (Data/WorldModels dead_oasis), off its carts and walls
	caravanChest = { x = -507, z = 583, rot = 160 }, -- the chest in the middle of the bed the vultures circle
	-- Ash Orc Warcamp
	warcampGate = { x = -300, z = -480, rot = 205 }, -- gate of tusks and logs over the ramp
	bloodPit = { x = -217, z = -545, rot = 0 }, -- the Blood Ring: a sunken arena with stakes
	orcForge = { x = -345, z = -575, rot = 90 }, -- forge with an ember hearth, anvils, racks of axes
	warDrum = { x = -250, z = -640, rot = 180 }, -- the great war drum on its dais
	orcCages = { x = -350, z = -520, rot = 90 }, -- cages with the bones of captives
	chiefTent = { x = -340, z = -628, rot = 135 }, -- the warchief's tent
	carrionHeap = { x = -74, z = -560, rot = 270 }, -- carrion dump under the east cliff (vultures)
	-- Golem Fields
	crater = { x = 130, z = 100, rot = 0 }, -- the crater with its lava lake
	lavafall = { x = 92, z = 138, rot = 135 }, -- the Fire Vein falling from the crater's lip
	-- stone bridge over the Fire Vein on the road to the ruins (R11: Kuźnia przy Lawie, Data/WorldModels lava_forge: the
	-- model's origin, the courtyard's middle; its bridge over the Fire Vein north to the hall's porch)
	lavaBridge = { x = -55.8, z = 302.6, rot = 191 },
	colossus = { x = -150, z = 150, rot = 80 }, -- the Sleeping Colossus: a hill shaped like a lying golem
	basaltColumns = { x = 214, z = 330, rot = 0 }, -- field of basalt columns
	impChimneys = { x = -10, z = 60, rot = 0 }, -- fumaroles and charcoal nests of the imps
	-- Burnt Ruins
	-- R12: Spalone Ruiny (Data/WorldModels burnt_ruins, the model's origin on the square): the gate's site at the
	-- foot of the moat's bridge (the gate itself 27 studs on, the road from the lava forge's bridge through both)
	-- (2026-12-23: the model 1.7 times as large and 36 studs west: -12, 536 and 0, 600 before)
	ruinsGate = { x = -57.4, z = 494.9, rot = 11 }, -- the town gate by the road from the bridge
	ruinsSquare = { x = -36, z = 605, rot = 0 }, -- square with the dry fountain full of embers
	chimneyRow = { x = 96, z = 600, rot = 90 }, -- alley of lone chimneys
	burntTemple = { x = 196, z = 640, rot = 90 }, -- temple with a fallen dome
	belltower = { x = 214, z = 604, rot = 90 }, -- the bell tower that still smoulders
	scorpionNests = { x = 250, z = 716, rot = 0 }, -- burrows in the sand drifts on the east side
	-- Scorpion Dunes
	buriedKing = { x = 560, z = 560, rot = 40 }, -- head and arm of a king's statue rising from a dune
	sarcophagi = { x = 620, z = 520, rot = 20 }, -- sarcophagi laid bare by the wind
	-- Wyvern Crags
	wyvernStone = { x = 574, z = -360, rot = 250 }, -- a stone wyvern roaring on a low spire by the road
	nestMesa = { x = 724, z = -500, rot = 270 }, -- the low mesa with the great nest
	-- R10: Turnie Wywern (Data/WorldModels wyvern_crags): the model's origin, the ash plaza at the crags' foot, the way
	-- in east-north-east from the lair road's bend (2026-12-23: enlarged, 390, -540 before)
	wyvernCrags = { x = 362, z = -515, rot = 300 },
	stoneArch = { x = 678, z = -590, rot = 339 }, -- natural rock arch over the road
	-- Ash Road
	kingsAvenue = { x = 220, z = -153, rot = 293 }, -- colossal kings along the old road
	stoneCaravan = { x = 352, z = -168, rot = 290 }, -- a wagon, oxen and people turned to stone
	robbedWagons = { x = 450, z = -196, rot = 250 }, -- robbed and burnt wagons, scattered coins
	-- prepared: basilisk_lair
	-- the basilisks' lair (2026-12-23, prepared: Leże Bazyliszka, Data/WorldModels basilisk_lair, open to the south; the
	-- rocky pit at 120, -252 before) and the inside of its serpent's jaw
	basiliskDen = { x = 118, z = -246, rot = 203 },
	basiliskJaw = { x = 92.8, z = -305.3, rot = 203 },
	-- prepared: salamander_springs
	-- the Salamander Springs (2026-12-23, prepared: Równiny Salamander, Data/WorldModels salamander_springs, open north)
	salamanderSprings = { x = -618.5, z = 180, rot = 12 },
	-- the pyramid field (the Scorpion Dunes' north; the Desert Tombs' own ground until 2026-12-25)
	pyramid = { x = 610, z = 178, rot = 0 }, -- stepped pyramid with a turquoise entrance
	courtyardEast = { x = 724, z = 214, rot = 0 }, -- sunken courtyard with altars
	rockTombs = { x = 520, z = 286, rot = 0 }, -- tombs carved in the scarp under the dunes
	-- 2026-12-23 (prepared): Gniazda Skorpionów (Data/WorldModels scorpion_nests), the way in to the north
	dunesNests = { x = 404, z = 492, rot = 0 },
	forgeGate = { x = 752, z = 0, rot = 90 }, -- the dwarven gate of Deepforge in the Forge Mountain
	-- Cave mouths
	mineMouth = { x = -560, z = -745, rot = 180 }, -- the Abandoned Mine's adit in the ridge
	lairMouth = { x = 420, z = -745, rot = 180 }, -- the Wyvern Lair's scorched mouth in the mesa
}

local function at(name: string, r: number): Types.Circle
	local s = SITES[name]
	return { x = s.x, z = s.z, r = r }
end

-- S104: a point given in a site's local frame (same formula as Logic/WorldGen/Kit.toWorld, like Areas/duskwood).
local function atSite(name: string, lx: number, lz: number): (number, number)
	local s = SITES[name]
	local r = math.rad(s.rot)
	local c, sn = math.cos(r), math.sin(r)
	return s.x + c * lx + sn * lz, s.z - sn * lx + c * lz
end

-- S104: places of the story NPCs of chapter III (Data/Npcs regionfolk), inside the avoid circles of the scout and of
-- existing sites, so no monster group or gathering node moves (tests/ashen.spec). Names differ from the sites (/tparea).
local NPC_SPOTS: { [string]: Types.NpcSpot } = {
	-- Brokk beside Kesra, facing west (the portals); his camp behind him (Logic/AshenGen/Flats RunesmithCamp)
	runesmith = { x = -682, z = -42, facing = 90 },
	-- Ghasha on the east rim of the Hot Spring's bowl, facing east (the trail to the oasis); the first point east of the
	-- pool whose ground passes the standing checks (the bowl's walls are steeper than 15 degrees closer to the water)
	shaman = { x = -642, z = 300, facing = 270 },
	-- Kaspar before the west door of the burnt temple (the nave's front at x 181), beside the door, facing the square
	hermit = { x = 175, z = 634, facing = 90 },
	-- S107: places of the Ashen side arc NPCs (Data/Npcs regionfolk), inside the avoid circles of existing sites and
	-- respawn points, so no monster group or gathering node moves (tests/ashen.spec); on the wiki since S109.
	-- Orren on the dry bed at the root of the old jetty (the bowl's rim behind him is too steep), facing the last pond
	waterkeeper = { x = -546, z = 528, facing = 170 },
	-- Dragan's camp by the respawn point at the fork to the mine and the warcamp, facing the road
	prospector = { x = -238, z = -312, facing = 270 },
	-- Wiesława under the rock arch over the road on the Wyvern Crags, facing the road
	wyvernhunter = { x = 665, z = -602, facing = 270 },
	-- Ezra at the end of the procession road before the pyramid, facing the road
	tombwarden = { x = 594, z = 127, facing = 270 },
	-- Bogna by the robbed wagons on the Ash Road (respawn point), facing the wagons
	wagoner = { x = 478, z = -190, facing = 90 },
}

-- S104: quest anchors of the story (chapter III), each by its landmark and inside the landmark's avoid circle; `rot` =
-- the site's yaw (the frame of the client effects).
local function anchor(id: string, site: string, lx: number, lz: number, y: number): Types.QuestAnchor
	local x, z = atSite(site, lx, lz)
	return { id = id, x = x, z = z, y = y, rot = SITES[site].rot }
end

-- S107: an anchor at a map point of its own (like Areas/duskwood `free`), `rot` = the yaw of its prop and effect.
local function free(id: string, x: number, z: number, rot: number): Types.QuestAnchor
	return { id = id, x = x, z = z, y = 2, rot = rot }
end

local QUEST_ANCHORS: { Types.QuestAnchor } = {
	anchor("caravan_chest", "caravanChest", 0, -4, 1.5), -- before the chest's front on the bed of the Dead Oasis
	anchor("orc_cage", "orcCages", 6, 0, 2), -- beside the middle cage, on the side of the warcamp's yard
	-- the Sleeping Colossus: its head (about -143 / 92, the face looking east) lies on the hill's 40-degree flank, so
	-- the anchor stands at the hill's foot before the face, still inside the colossus circle (51 studs from it)
	{ id = "colossus_eyes", x = -126, z = 102, y = 2, rot = 270 },
	anchor("temple_bell", "belltower", -7, 0, 1.5), -- beside the cracked bell at the tower's foot (the flat east side)
	anchor("stone_caravan", "stoneCaravan", 10, -2, 2), -- beside the stone wagon, clear of it and its people (bug 216)
	-- S107: anchors of the Ashen side arcs (ash_*), each inside the avoid circle of its landmark, 8+ studs from every
	-- other anchor and NPC place, 3+ studs from every solid part (tests/ashen.spec). Those of Logic/AshenGen/Quest PROPS
	-- have a small prop 1.8 studs along their local +Z (`rot`); the others stand by an existing build.
	free("ash_cairn_1", -547, -116, 30), -- the basking slabs by the cracks (fissures)
	free("ash_cairn_2", -594, -162, 0), -- over the Glowing Pit, on its north rim
	free("ash_cairn_3", -624, -22, 90), -- under the Ribcage Gate, south of the road
	free("ash_hyena_skull", -598, -49, 180), -- before the face of the skull over the hyenas' den
	free("ash_stranded_boat", -640, 642, 30), -- beside the stranded boat's hull
	free("ash_well_1", -662, 636, 30), -- the boat's side of the dry bed
	free("ash_well_2", -584, 548, 0), -- by the old jetty
	free("ash_well_3", -483, 622, 200), -- R09: beside the Dead Oasis's well (Data/WorldModels dead_oasis)
	free("ash_spring_stones", -646, 286, 270), -- the Hot Spring's sulphur rim, south of Ghasha
	free("ash_war_drum", -240, -631, 180), -- before the war drum's dais
	free("ash_chief_tent", -350, -618, 135), -- before the warchief's tent
	free("ash_columns_sample", 196, 318, 0), -- the edge of the basalt columns
	free("ash_dragan_claim", 232, 344, 0), -- bare ground among the columns
	free("ash_hearth_1", 76, 596, 0), -- in the chimney alley, at the foot of a chimney
	free("ash_hearth_2", 96, 596, 0),
	free("ash_hearth_3", 106, 604, 0),
	-- R12: by the dry fountain's rim in the model's market (Data/WorldModels burnt_ruins, Blender (9.5, 2): west of
	-- the fountain), off its cracked bell and its stalls
	free("ash_dry_fountain", -51, 611, 0), -- the rim of the dry fountain on the square
	free("ash_wyvern_lookout", 590, -352, 250), -- at the foot of the Stone Wyvern's spire
	-- on the nest mesa's top (its cap is rock: walkable, the rock rule of the other places waived), by the great nest
	free("ash_great_nest", 712, -492, 270),
	free("ash_sarcophagus_1", 610, 517, 20), -- three of the sarcophagi laid bare by the wind
	free("ash_sarcophagus_2", 619, 535, 20),
	free("ash_sarcophagus_3", 634, 520, 20),
	free("ash_courtyard_altar", 724, 200, 0), -- before the altar of the east courtyard
	free("ash_pyramid_door", 608, 142, 0), -- before the pyramid's turquoise door (its north face)
	free("ash_wagon_1", 445, -184, 250), -- by the robbed wagons
	free("ash_wagon_2", 460, -204, 250),
	free("ash_wagon_3", 444, -206, 250),
	free("ash_basilisk_den", 97.2, -275.2, 0), -- between the tongue and the fangs of the basilisks' lair (2026-12-26)
}

local data: Types.MapAreas = {
	map = "ashen",
	roads = {
		-- the main road: portals -> Ribcage Gate -> warcamp junction -> golem fields -> tombs -> Deepforge
		{
			-- 2026-12-08: from the arch at the end of the slot canyon (Data/Terrain/ashen `rim`)
			points = {
				-890,
				2,
				-878,
				6,
				-850,
				-8,
				-818,
				10,
				-790,
				0,
				-480,
				0,
				-240,
				-60,
				0,
				-60,
				260,
				-20,
				520,
				0,
				720,
				0,
			},
			width = 14,
			material = "Pavement",
		},
		-- from the city portal (2026-12-08: through its slot canyon)
		{ points = { -890, 165, -858, 172, -826, 150, -790, 160, -480, 0 }, width = 10, material = "Pavement" },
		{ points = { -240, -60, -200, -420 }, width = 10, material = "Pavement" }, -- to the warcamp
		{ points = { 260, -20, 420, 360 }, width = 10, material = "Sand" }, -- up to the dunes (a cut in the scarp)
		-- (2026-12-08: up the gorge to the Frost Peaks' arch)
		{
			points = { 520, 0, 590, -310, 620, -440, 690, -620, 740, -740, 760, -756, 796, -782, 852, -840 },
			width = 10,
			material = "Pavement",
		},
		-- to the mine at the foot of the plateau
		{ points = { -200, -420, -320, -396, -430, -420, -476, -560, -560, -720 }, width = 8, material = "Pavement" },
		{ points = { 620, -440, 420, -600, 420, -720 }, width = 8, material = "Pavement" }, -- to the lair
		-- S46: the old royal road (straight, broad), the road over the Fire Vein to the ruins, the caravan trail to the
		-- oasis, the procession road to the pyramid
		{ points = { 0, -60, 590, -310 }, width = 14, material = "Pavement" },
		-- (R11: the road to the ruins runs through the lava forge's model on its own walk, Data/WorldModels lava_forge
		-- `throughRoad`: round the hall's west side, along its front, over the model's bridge (the crossing's stone bridge
		-- it stands for) and down the courtyard's road out of the mouth)
		{
			points = {
				-40,
				-60,
				-56,
				120,
				-114.2,
				230.5,
				-104.3,
				273.9,
				-62.9,
				266.0,
				-38.3,
				392.4,
				-40,
				400,
				-62,
				470,
				-43.5, -- R12: through the burnt ruins' gate to the market's kerb (Data/WorldModels burnt_ruins)
				566.6,
			},
			width = 10,
			material = "Cobblestone",
		},
		{ points = { -520, 0, -526, 200, -520, 380, -548, 480 }, width = 8, material = "Ground" },
		{ points = { 600, 0, 606, 132 }, width = 12, material = "Pavement" },
		-- prepared: scorpion_nests
		-- 2026-12-23 (prepared): from the dunes' road's end to the scorpions' nests (Data/WorldModels scorpion_nests)
		{ points = { 420, 360, 413, 380, 404, 404.5 }, width = 10, material = "Sand" },
		-- 2026-12-25: from the old adit's mouth (Data/WorldWays stara_sztolnia, its last point) up the valley between two
		-- dunes and along the foot of the ash scarp to the dunes' road
		{
			points = {
				700,
				740,
				668,
				704,
				650,
				640,
				650,
				560,
				650,
				500,
				632,
				430,
				598,
				366,
				540,
				340,
				478,
				344,
				420,
				360,
			},
			width = 8,
			material = "Sand",
		},
		-- prepared: basilisk_lair
		-- 2026-12-23 (prepared): from the old royal road to the basilisks' lair (Data/WorldModels basilisk_lair)
		{ points = { 166.8, -131, 160.8, -145.2 }, width = 10, material = "Ground" },
		-- prepared: salamander_springs
		-- 2026-12-23 (prepared): from the town's road to the Salamander Springs (Data/WorldModels salamander_springs)
		{ points = { -637, 81, -634.2, 94.4 }, width = 8, material = "Ground" },
		-- 2026-12-25: the two ways out to the land east of the square (Data/Lands/emberlands roads 1 and 3), over its edge at
		-- x 976 on that land's own lines: the main road south of the Forge Mountain ...
		{
			-- stylua: ignore
			points = { 600, 0, 632, 84, 666, 140, 712, 165, 770, 176, 830, 198, 890, 224, 976, 236, 1040, 236 },
			width = 14,
			material = "Pavement",
		},
		-- ... and the old royal road north of it, on east from where it ends in the crags
		{
			points = { 590, -310, 664, -272, 770, -254, 880, -276, 976, -300, 1040, -304 },
			width = 14,
			material = "Pavement",
		},
	},
	lakes = {
		{ x = -560, z = 612, r = 24 }, -- the last pond of the oasis
		{ x = -680, z = 304, r = 22 }, -- the Hot Spring
	},
	avoid = {
		{ x = -770, z = 0, r = 60 }, -- Duskwood portal
		{ x = -770, z = 160, r = 60 }, -- city portal
		{ x = 740, z = -740, r = 60 }, -- Frost Peaks portal
		{ x = 690, z = -690, r = 24 }, -- landing from the Frost Peaks
		{ x = -690, z = -36, r = 24 }, -- the scout
		-- respawn points (Data/Terrain/ashen respawns)
		{ x = -700, z = 52, r = 40 },
		{ x = -226, z = -300, r = 35 },
		{ x = -110, z = 30, r = 35 },
		{ x = 296, z = 250, r = 35 },
		{ x = 470, z = -212, r = 35 },
		{ x = 690, z = 44, r = 35 },
		-- 2026-12-25: the flat tops of the mesas and ledges of the rim inside the larger grounds, with no way up
		{ x = 796, z = 84, r = 64 },
		{ x = 796, z = -84, r = 66 },
		{ x = 772, z = -390, r = 62 },
		{ x = -260, z = -770, r = 74 },
		{ x = -436, z = -786, r = 34 },
		{ x = -752, z = 468, r = 30 },
		{ x = -784, z = 324, r = 44 },
		{ x = 360, z = -776, r = 26 },
		{ x = 500, z = -784, r = 18 },
		-- the road to Kraina Żaru: free of groups, as on the land beyond (Data/Lands/emberlands)
		{ x = 666, z = 140, r = 60 },
		{ x = 704, z = 152, r = 60 },
		{ x = 743, z = 164, r = 60 },
		{ x = 782, z = 176, r = 60 },
		{ x = 821, z = 188, r = 60 },
		{ x = 859, z = 200, r = 60 },
		{ x = 898, z = 212, r = 60 },
		{ x = 937, z = 224, r = 60 },
		{ x = 976, z = 236, r = 60 },
		-- buildings and landmarks (the warcamp's single buildings, not the whole camp: the orcs stand in the yard)
		at("ribcage", 30),
		at("hyenaDen", 22),
		at("glowPit", 34),
		at("fissures", 16),
		at("hotSpring", 40),
		at("strandedBoat", 22),
		at("oasisJetty", 30),
		-- R09: the Dead Oasis (Data/WorldModels dead_oasis) over the caravans' graveyard: its palms, walls, carts and
		-- the gate's ruin (the graveyard's own circle before)
		{ x = -440, z = 614, r = 122 },
		at("caravanChest", 14),
		at("warcampGate", 30),
		-- R08: the orcs' camp (Data/WorldModels orc_camp) over the Blood Ring: its palisade and yurts
		{ x = -217, z = -545, r = 84 },
		at("orcForge", 22),
		at("warDrum", 16),
		at("orcCages", 16),
		at("chiefTent", 18),
		at("carrionHeap", 22),
		at("crater", 80),
		at("lavafall", 26),
		at("colossus", 56),
		at("basaltColumns", 26),
		at("impChimneys", 20),
		at("ruinsGate", 22),
		at("ruinsSquare", 146), -- R12: the burnt ruins' walls and corner towers (Data/WorldModels burnt_ruins)
		at("chimneyRow", 30),
		at("dunesNests", 107), -- 2026-12-23 (prepared): the scorpions' nests
		at("burntTemple", 34),
		at("belltower", 16),
		at("scorpionNests", 14),
		at("buriedKing", 36),
		at("sarcophagi", 18),
		at("wyvernStone", 24),
		at("nestMesa", 60),
		at("wyvernCrags", 119.5), -- R10: the crags, the mesa and its ramp (Data/WorldModels wyvern_crags; v02: 6 studs past every wall)
		at("stoneArch", 20),
		at("kingsAvenue", 30),
		at("stoneCaravan", 20),
		at("robbedWagons", 20),
		-- prepared: salamander_springs
		at("salamanderSprings", 113), -- 2026-12-23 (prepared): the springs, the cone and the cliffs
		-- prepared: basilisk_lair
		at("basiliskDen", 110), -- 2026-12-23 (prepared; 2026-12-26 v02): the lair's columns (30 round the old pit)
		at("pyramid", 56), -- its walls end 38 out; Ezra stands before it
		at("lavaBridge", 119), -- R11: the lava forge's model (Data/WorldModels lava_forge)
		at("courtyardEast", 40),
		at("rockTombs", 30),
		at("forgeGate", 40),
	},
	caves = {
		{ cave = "ashen_mine", x = -560, z = -745, rot = 180 },
		{ cave = "ashen_lair", x = 420, z = -745, rot = 180 },
		{ cave = "ashen_cave", x = 745, z = 0, rot = 90 },
	},
	sites = SITES,
	npcSpots = NPC_SPOTS, -- S104
	questAnchors = QUEST_ANCHORS, -- S104
	-- 2026-12-25: the rects touch; only the junction of the main road and the warcamp's (x -280 .. 0, z -200 .. -100) is
	-- nobody's. Every ground's levels rise from the roads into the wild (`inward`).
	areas = {
		{
			id = "ashen_flats",
			nameKey = "area.ashen_flats",
			lv = { 45, 52 },
			kinds = { "salamander", "wasteHyena", "ashVulture" },
			mix = { salamander = 0.4, wasteHyena = 0.4, ashVulture = 0.2 },
			-- the whole west and south-west, with the Dead Oasis (its own ground until 2026-12-25; the vultures')
			rect = { -976, -200, -280, 976 },
			inward = true,
			groups = 16,
			profile = "exp", -- S33: salamanders and hyena packs
			arrive = { x = -680, z = 0 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.ribcage.x, z = SITES.ribcage.z },
			decor = "ash",
			packs = { homePacks = 15, patrols = 9, size = { 5, 8 }, pause = { 6, 12 } }, -- PLAN §11
		},
		{
			id = "ashen_warcamp",
			nameKey = "area.ashen_warcamp",
			lv = { 46, 56 },
			kinds = { "ashOrc", "ashVulture" },
			mix = { ashOrc = 0.65, ashVulture = 0.35 },
			-- the whole north-west
			rect = { -976, -976, 0, -200 },
			inward = true,
			groups = 13,
			roll = 1, -- (none in the rim's last studs)
			arrive = { x = -220, z = -239 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.bloodPit.x, z = SITES.bloodPit.z },
			decor = "warcamp",
			packs = { homePacks = 12, patrols = 7, size = { 4, 8 }, pause = { 6, 12 } }, -- PLAN §11
		},
		{
			id = "ashen_golemfields",
			nameKey = "area.ashen_golemfields",
			lv = { 52, 61 },
			kinds = { "fireGolem", "fireImp", "desertScorpion" },
			mix = { fireGolem = 0.45, fireImp = 0.4, desertScorpion = 0.15 },
			-- the middle and the south, with the Burnt Ruins (their own ground until 2026-12-25; the scorpions of their drifts)
			rect = { -280, -100, 340, 976 },
			inward = true,
			groups = 15,
			arrive = { x = -237, z = -84 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.colossus.x, z = SITES.colossus.z },
			decor = "lavafield",
			packs = { homePacks = 14, patrols = 8, size = { 4, 8 }, pause = { 6, 12 } }, -- PLAN §11
		},
		{
			id = "ashen_dunes",
			nameKey = "area.ashen_dunes",
			lv = { 55, 63 },
			kinds = { "desertScorpion", "tombScarab", "desertMummy" },
			mix = { desertScorpion = 0.5, tombScarab = 0.25, desertMummy = 0.25 },
			-- the south-east with the pyramid's field (the Desert Tombs' ground until 2026-12-25), up to the seam with the
			-- land east of it
			rect = { 340, -100, 976, 976 },
			inward = true,
			groups = 16,
			profile = "gold", -- S33: mummies buried with their gold
			arrive = { x = 346, z = 185 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.buriedKing.x, z = SITES.buriedKing.z },
			decor = "dunes",
			packs = { homePacks = 15, patrols = 9, size = { 4, 8 }, pause = { 6, 12 } }, -- PLAN §11
		},
		{
			id = "ashen_crags",
			nameKey = "area.ashen_crags",
			lv = { 58, 67 },
			kinds = { "wyvern", "basilisk" },
			mix = { wyvern = 0.6, basilisk = 0.4 },
			-- the whole north-east with the old royal road and the basilisks' lair by it (the Ash Road's ground until
			-- 2026-12-25)
			rect = { 0, -976, 976, -100 },
			inward = true,
			groups = 13,
			profile = "exp", -- S33: wyvern flocks
			arrive = { x = 111, z = -107 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.wyvernStone.x, z = SITES.wyvernStone.z },
			decor = "crags",
			packs = { homePacks = 14, patrols = 8, size = { 5, 8 }, pause = { 6, 12 } }, -- PLAN §11
		},
	},
	-- S134i: Elite II hideouts, the bone pits (Logic/WorldGen/Lairs "bonepit"); places picked off roads, lava, water,
	-- buildings and every area group (no group moved), facing the nearest road.
	lairs = {
		{
			id = "ashen_bonepit", -- a cold patch between the golem fields' cracks, by the ash road
			nameKey = "lair.ashen_bonepit.name",
			area = "ashen_golemfields",
			x = 90,
			z = 4,
			r = 22,
			rot = 350,
			lv = { 55, 57 },
			elite2 = "fireGolem",
			guards = { "fireGolem", "fireImp" },
			guardGroups = 2,
			nodes = { "vein_silver", "bush_firebloom" },
			theme = "bonepit",
		},
		-- before the crags' foot, where the basilisks drag their prey (2026-12-23: moved into the wyvern crags' model, its
		-- circle is the model's; 524, -580 before)
		WorldModels.hideout("ashen", "wyvern_crags", {
			id = "ashen_bonenest",
			nameKey = "lair.ashen_bonenest.name",
			area = "ashen_crags",
			rot = 140,
			lv = { 62, 64 },
			elite2 = "basilisk",
			guards = { "basilisk", "wyvern" },
			guardGroups = 3,
			nodes = { "vein_mithril", "vein_silver", "bush_firebloom" },
			theme = "bonepit",
		}),
	},
}

return data

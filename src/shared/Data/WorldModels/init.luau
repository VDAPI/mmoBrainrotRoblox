--!strict
-- The landmark models of the open world (swiat R03/R04, owner-accepted 2026-12-17; docs/zespol/swiat/PLAN.md §9):
-- where each Blender model stands, how it meets the ground and what it keeps clear. Their geometry (box, colours,
-- collision, lights) is generated from the art: Models/<name>.luau (tools/kit/world_models.py). Placed by
-- World/WorldModelWriter (the one world, owner 2026-12-17) when the model is imported into
-- ReplicatedStorage.Assets.Kit.world; without it nothing is placed and nothing is said. Pure data; positions resolve
-- in Logic/WorldModels.
--
--   * windmill: the Meadows, on a knoll north of the merchant road 250 studs past the timber gate, its door and sails
--     towards the road (the first thing seen coming out of the city's east gate canyon); farm and shrine nearby;
--   * Heart of the Forest: Duskwood, south of the main road between the Werewolf Thicket and the Witch Marsh, its
--     door and landing facing the road (~90 studs off it), a clearing round it;
--   * volcano: north-east of Ashen, in the filler mountains between Ashen and Frostpeak (Popielne Schody climbs its
--     western shoulder), its lava side turned to the city; a backdrop: no collision, streamed to everyone;
--   * Wyrm Spire: past Frostpeak's east rim (the world's edge), facing the end of Popielne Schody by the Ice Watch;
--     a skyline backdrop: no collision, streamed to everyone;
--   * watchtower and gate: across Wolf Gorge's floor near the Duskwood end, the gate's front to the city;
--   * burnt bridge: beside Spalony Bród's ford (the road runs along the ford's stones, the bridge's axis 28 studs to
--     its left), its placeholder timbers (World/PassWriter) go;
--   * the guardians: flanking the foot of Popielne Schody where its stairs begin, facing the Ashen side.
-- R05 (2026-12-17, owner-accepted 100/100):
--   * the outposts' set (`outpost_*`): at every region's outpost (Data/Outposts) its gate across the main road where
--     the west entry's canyon (the Meadows: the city way's last open stretch) opens onto the region, its front (the
--     plaza) towards the region; behind the plaza's north side the stable and the wagon (Data/Outposts `wagon` is the
--     set's wagon, the procedural one of WagonService stays out while the set is imported) with the wagoner beside it,
--     on the south side the notice board, the campfire with its lantern post and the signpost off the road. Every
--     piece stands on the ground under its own footprint; the respawn point, the wandering merchant's spot and the
--     scout keep their room. The city's stable needs none (its building is the station);
--   * the Witch's Hut: Wiedźmie Moczary, its cauldron where the generated hut's stood (the quest anchor dw_cauldron
--     is 3 studs before it), on stilts over the marsh's water, the boardwalk north to the shore (towards the main road);
--     it stands for the generated hut (Build "witchHut");
--   * the Whispering Circle (Krąg Szeptów): on the Wolf Hills' ridge top (site stonecircle, the quest's circle), sunk so
--     its plateau is the ridge, the gate and path turned south down the ridge towards the merchant road; stands for
--     the generated circle and its lintel;
--   * the Ice Watch: on the order's knoll, its gate where the lake road ends (facing west, the road's last stretch
--     runs into it), the patrol road's square round it; stands for the generated walls, towers, gate and keep, the
--     ghost of Brother Halgrim waits in its courtyard before the keep's door (Data/Areas frostpeak npcSpots).
-- R06 (2026-12-17, owner-accepted):
--   * the field watchtower (`fieldwatch_*`, Data/FieldWatch): at each of the three field watch sites, its gate across
--     the road where it leaves the farmland for the wild, the walls either side, the tower beside the road; each piece
--     on the ground under its own footprint. World/FieldWatchPosts leaves out a site's timber placeholder while it stands.
-- R08 (2026-12-18, owner-accepted 100/100): the monster camps (role "camp"), the homes of their hunting grounds'
-- monsters (PLAN §10-§11), each standing for the generator's camp, its camp group in its open plaza (`camp`):
--   * the bandits' camp on its plateau by the merchant road, the gate towards the crossroads; the goblins' camp on its
--     flat, the gate and traps towards the road west; the trolls' village on stilts in the Troll Swamp, its boardwalk
--     north where the causeway from the islands ends; the cultists' settlement with its hall and ritual circle, the
--     gate towards the village road; the orcs' camp on the warcamp's plateau over the Blood Ring, the gate towards
--     the warcamp's gate over the ramp (the procedural palisade, towers, forge, drum, cages and tents stay round it).

local Types = require("@self/Types")

export type Placement = Types.Placement
export type Geo = Types.Geo
export type Pad = Types.Pad
export type Piece = Types.Piece
export type Fx = Types.Fx
export type SetPiece = Types.SetPiece

local GEO: { [string]: Geo } = {
	world_windmill_01 = require("@self/Models/world_windmill_01") :: any,
	world_heart_tree_01 = require("@self/Models/world_heart_tree_01") :: any,
	world_volcano_01 = require("@self/Models/world_volcano_01") :: any,
	world_wyrm_spire_01 = require("@self/Models/world_wyrm_spire_01") :: any,
	world_gorge_tower_01 = require("@self/Models/world_gorge_tower_01") :: any,
	world_burnt_ford_01 = require("@self/Models/world_burnt_ford_01") :: any,
	world_ash_guardians_01 = require("@self/Models/world_ash_guardians_01") :: any,
	world_outpost_set_01 = require("@self/Models/world_outpost_set_01") :: any,
	world_witch_hut_01 = require("@self/Models/world_witch_hut_01") :: any,
	world_whisper_circle_01 = require("@self/Models/world_whisper_circle_01") :: any,
	world_ice_watch_01 = require("@self/Models/world_ice_watch_01") :: any,
	world_field_tower_01 = require("@self/Models/world_field_tower_01") :: any,
	world_bandit_camp_01 = require("@self/Models/world_bandit_camp_01") :: any,
	world_goblin_camp_01 = require("@self/Models/world_goblin_camp_01") :: any,
	world_troll_village_01 = require("@self/Models/world_troll_village_01") :: any,
	world_cult_village_01 = require("@self/Models/world_cult_village_01") :: any,
	world_orc_camp_01 = require("@self/Models/world_orc_camp_01") :: any,
}

-- R05: the outposts' arrangement in the gate's frame (Blender x across the road, the plaza at -y): the wagon on the
-- north side behind the stable's corner, the stable's open front to the road, board, campfire and signpost on the
-- south side, all off the road's floor (the way's 16 studs at Ashen). The wagoner stands at (-37, -42) beside the
-- wagon, a ride lands at (-37, -28) (Data/Outposts).
local OUTPOST_PIECES: { Types.SetPiece } = {
	{ piece = "woz", at = { -27, -38 }, yaw = 0 },
	{ piece = "stajnia", at = { -29, -16.5 }, yaw = 90 },
	{ piece = "tablica", at = { 21, -10 }, yaw = 0 },
	{ piece = "ognisko", at = { 26, -24 }, yaw = 0 },
	{ piece = "drogowskaz", at = { 19, -44 }, yaw = 10 },
}

local function outpost(id: string, map: string, outpostId: string, x: number, z: number, rot: number): Types.Placement
	return {
		id = id,
		model = "world_outpost_set_01",
		map = map,
		role = "outpost",
		outpost = outpostId,
		at = { x = x, z = z },
		rot = rot, -- the front (the plaza) east along the road into the region
		ground = { sink = 0.3 },
		pads = {},
		persistent = false,
		gate = { width = 16, height = 14, approach = 30 },
		pieces = OUTPOST_PIECES,
	}
end

-- R06: the field watchtower (swiat.wieza-polna, Data/FieldWatch): the gate over the road where it leaves the fields
-- (the placement itself: the road's middle under it, Blender -Y the fields' side towards the city, +Y the Meadows),
-- the walls either side closing the road's floor (`wall`), the tower beside the road (moved 1.5 studs out from the art
-- so its stair keeps off a walked way's floor; the left wall with it), the rest by site: the guards' shelter, the hay
-- cart, the teleport stone (only where the site has a Map Stone place), the sheaves and the two lantern posts.
local FIELD_WALLS: { Types.SetPiece } = {
	{ piece = "wieza", at = { -25.5, 2 }, yaw = 0 },
	{ piece = "mur_lewy", at = { -16.7, 0 }, yaw = 0, wall = true },
	{ piece = "mur_prawy", at = { 17.9, 0 }, yaw = 0, wall = true },
	{ piece = "mur_prawy2", at = { 31.9, 0 }, yaw = 0, wall = true },
}

local function fieldWatch(
	site: string,
	map: string,
	land: string?,
	x: number,
	z: number,
	rot: number,
	extra: { Types.SetPiece }
): Types.Placement
	local pieces = table.clone(FIELD_WALLS)
	for _, piece in extra do
		table.insert(pieces, piece)
	end
	return {
		id = `fieldwatch_{site}`,
		model = "world_field_tower_01",
		map = map,
		role = "watch",
		fieldWatch = site,
		land = land,
		world = { x = x, z = z },
		rot = rot, -- the Meadows' side (+Y) along the road out of the fields
		ground = { sink = 0.3 },
		pads = {},
		persistent = false,
		-- the passage between the open leaves (13.8) under the chained lanterns (13.2)
		gate = { width = 13, height = 13, approach = 30 },
		pieces = pieces,
	}
end

local PLACEMENTS: { Placement } = {
	{
		id = "windmill",
		model = "world_windmill_01",
		map = "meadows",
		role = "landmark",
		at = { x = -468, z = -96 },
		rot = 180, -- door, sails and path to the south: the merchant road
		ground = { samples = { { 0, 0 }, { 0, -22 }, { 0, 22 }, { -22, 0 }, { 22, 0 } }, sink = 0.6 },
		-- the knoll under the model's own grass (plateau 5 over r 11, foot at r 27): the terrain just under it
		pads = { { x = 0, y = 0, rIn = 12, rOut = 30, h = 4.5, material = "Grass" } },
		clear = 40,
		persistent = false,
	},
	{
		id = "heart_tree",
		model = "world_heart_tree_01",
		map = "duskwood",
		role = "landmark",
		at = { x = -305, z = 62 },
		rot = 0, -- the door and the landing to the north: the main road
		ground = { samples = { { 0, 0 }, { 0, -30 }, { 0, -45 }, { -30, 0 }, { 30, 0 } }, sink = 0.5 },
		-- a level floor round the trunk and before the door, easing into the forest's relief
		pads = { { x = 0, y = -10, rIn = 42, rOut = 70, h = 0, material = "Ground" } },
		clear = 92,
		persistent = false,
	},
	{
		id = "volcano",
		model = "world_volcano_01",
		map = "ashen",
		role = "backdrop",
		world = { x = 2100, z = -3600 },
		faceTo = { 0, 0 }, -- the lava falls towards the city
		ground = { y = -24 }, -- deep in the filler mountains: their peaks hide the foot
		pads = {},
		persistent = true,
	},
	{
		id = "wyrm_spire",
		model = "world_wyrm_spire_01",
		map = "frostpeak",
		role = "backdrop",
		world = { x = 1850, z = -4400 },
		faceTo = { 1340, -3570 }, -- the ruined gate and the skull's roar towards the end of Popielne Schody
		ground = { y = 0 },
		pads = {},
		persistent = true,
	},
	{
		id = "gorge_tower",
		model = "world_gorge_tower_01",
		map = "duskwood",
		role = "pass",
		way = { id = "wilczy_wawoz", at = { 10, 0.3 } },
		ground = { samples = { { 0, -6 }, { 0, 0 }, { 0, 6 } }, sink = 0.2 },
		-- the tower's and the booth's feet cut level into the gorge's walls
		pads = {
			{ x = -18, y = 0, rIn = 9, rOut = 13, h = 0, material = "Rock" },
			{ x = 20, y = -14.5, rIn = 7, rOut = 11, h = 0, material = "Rock" },
		},
		persistent = false,
		gate = { width = 16, height = 14 },
	},
	{
		id = "burnt_ford",
		model = "world_burnt_ford_01",
		map = "ashen",
		role = "pass",
		way = { id = "spalony_brod", river = true, anchor = { 28, 0 } },
		ground = { samples = { { 28, 0 } }, water = true, sink = 1 }, -- its water level a stud over the river's
		-- banks under the ramps' ends (the old road at 7.5 over the water), off the walk
		pads = {
			{ x = 0, y = -52, rIn = 6, rOut = 12, h = 7, material = "Ground" },
			{ x = 0, y = 52, rIn = 6, rOut = 12, h = 7, material = "Ground" },
		},
		persistent = false,
		walk = 16,
		replaces = { folder = "Pass_spalony_brod", names = { "BurntPost", "BurntBeam" } },
	},
	{
		id = "ash_guardians",
		model = "world_ash_guardians_01",
		map = "ashen",
		role = "pass",
		way = { id = "popielne_schody", at = { 2, 0.66 } },
		ground = { samples = { { 0, -4 }, { 0, 4 } }, sink = 0.3 },
		-- the plinths' feet levelled with the road
		pads = {
			{ x = -18, y = -4, rIn = 10, rOut = 14, h = 0, material = "Basalt" },
			{ x = 18, y = -4, rIn = 10, rOut = 14, h = 0, material = "Basalt" },
		},
		persistent = false,
		gate = { width = 16, height = 40 },
	},
	-- R05: the outposts (Data/Outposts; the gate over the main road, x where the entry's canyon opens)
	outpost("outpost_meadows", "meadows", "meadows_post", -800, -2, 270), -- road z 0, the city way's floor z -4
	outpost("outpost_duskwood", "duskwood", "duskwood_settlement", -744, 3.07, 266.19), -- road -790,0 -> -640,10
	outpost("outpost_ashen", "ashen", "ashen_oasis", -728, 0, 270), -- Spalony Bród's floor out of the canyon
	outpost("outpost_frostpeak", "frostpeak", "frostpeak_camp", -744, 2.97, 266.31), -- road -790,0 -> -480,20
	{
		id = "witch_hut",
		model = "world_witch_hut_01",
		map = "duskwood",
		role = "landmark",
		at = { x = -83.3, z = 137.5 }, -- its cauldron (-5.6, -15.5) on the generated hut's (-77.7, 122)
		rot = 0, -- the porch, the islet and the boardwalk north to the shore
		ground = { y = -1 }, -- the marsh's water (Data/Terrain/duskwood: the Witch Marsh)
		pads = {
			-- the islet's mud just under the model's islet (top 1.1), the shore lowered under the boardwalk's end (1.35)
			{ x = 0.5, y = -17, rIn = 7, rOut = 11, h = 0.9, material = "Mud" },
			{ x = -5, y = -62, rIn = 4, rOut = 9, h = 1.0, material = "Mud" },
		},
		clear = 40,
		persistent = false,
		replacesBuilds = { "witchHut" },
		sites = { "witchHut" },
	},
	{
		id = "whisper_circle",
		model = "world_whisper_circle_01",
		map = "meadows",
		role = "landmark",
		at = { x = -345, z = -150 }, -- the ridge's top (plateau 25-27, the scarp east of x -322)
		rot = 180, -- the gate and the path south down the ridge towards the merchant road
		-- the plateau (8 .. 8.9 over the origin) on the ridge: the origin 8.4 under its lowest top
		ground = { samples = { { 0, 0 }, { 0, -18 }, { 0, 18 }, { -14, 0 }, { 14, 0 } }, sink = 8.4 },
		-- the ridge's top levelled just under the plateau's grass (the model's own slope is cut at r 34)
		pads = { { x = 0, y = 0, rIn = 34, rOut = 52, h = 7.9, material = "Grass" } },
		clear = 40,
		persistent = false,
		replacesBuilds = { "StoneCircle", "CircleLintel" },
		sites = { "stonecircle" },
	},
	{
		id = "ice_watch",
		model = "world_ice_watch_01",
		map = "frostpeak",
		role = "landmark",
		at = { x = 576, z = 570 }, -- the gate's outer face where the lake road ends (site icewatchGate 562, 570)
		rot = 90, -- the gate west, the keep east of the courtyard, the crag and the frozen fall south
		ground = { samples = { { 0, 0 }, { 0, 20 }, { -30, 10 }, { 30, 10 } }, sink = 0.3 },
		pads = {},
		clear = 96,
		persistent = false,
		gate = { width = 16, height = 14, approach = 0 }, -- the lake road ends 10 studs before the gate's front
		replacesBuilds = {
			"IceWatchWall_1",
			"IceWatchWall_2",
			"IceWatchWall_3",
			"IceWatchWall_4",
			"IceWatchWall_5",
			"IceWatchTower_1",
			"IceWatchTower_2",
			"IceWatchTower_3",
			"IceWatchTower_4",
			"icewatchGate",
			"keep",
		},
		sites = { "icewatchGate", "keep" },
		spots = { "halgrim", "squire" }, -- Halgrim in the courtyard, Asmund outside by the gate's left brazier
	},
	-- R06: the field watch (Data/FieldWatch sites), each gate on its road's straight
	-- the Merchant Road (way city_meadows 524, 41 -> 577, 51): the shelter and the cart south of the road clear of its
	-- bend towards the city gate, the lantern posts and the sheaves on the Meadows' side
	fieldWatch("kupiecka", "city", nil, 550.5, 46, 79.32, {
		{ piece = "wartownia", at = { 23.5, -13.2 }, yaw = 0 },
		{ piece = "woz", at = { 31, -27 }, yaw = 0 },
		{ piece = "kamien", at = { -38, -12 }, yaw = 0 },
		{ piece = "snopy", at = { -29, 21 }, yaw = 0 },
		{ piece = "latarnia", at = { 18, 20 }, yaw = 0 },
		{ piece = "latarnia2", at = { -18, 22 }, yaw = 0 },
	}),
	-- Podgórze's valley road (-500, -754 -> -440, -762), the gate west of Kamionka's fields
	fieldWatch("wawozu", "meadows", "foothills", -486, -755.87, 277.6, {
		{ piece = "wartownia", at = { 17.2, -13.2 }, yaw = 0 },
		{ piece = "woz", at = { 25.5, -27 }, yaw = 0 },
		{ piece = "snopy", at = { -20, -18 }, yaw = 0 },
		{ piece = "latarnia", at = { 10.8, -26 }, yaw = 0 },
		{ piece = "latarnia2", at = { -10.8, -26 }, yaw = 0 },
	}),
	-- Mill Vale's Wolf Road (-748, 760 -> -730, 810), south of the last strips: no cart (the downs rise west of it)
	fieldWatch("wilcza", "meadows", "millvale", -733.6, 800, 19.8, {
		{ piece = "wartownia", at = { 17.2, -13.2 }, yaw = 0 },
		{ piece = "latarnia", at = { 10.8, -24 }, yaw = 0 },
		{ piece = "latarnia2", at = { -10.8, 20 }, yaw = 0 },
	}),
	-- R08: the monster camps (role "camp"), each the home of its hunting ground's monsters (PLAN §10-§11): standing
	-- for the generator's camp, its camp group in the open plaza (Data/MeadowsGrounds, Logic/SpawnerPlan,
	-- Logic/AshenGen/Grounds), the gate towards the way in
	{
		id = "bandit_camp",
		model = "world_bandit_camp_01",
		map = "meadows",
		role = "camp",
		at = { x = 350, z = 470 }, -- the plateau of the bandits' camp (site banditCamp)
		rot = 26.6, -- the gate and the toppled wagons towards the crossroads of the merchant road (300, 370)
		ground = { samples = { { 7, 0 }, { -35, 10 }, { 45, 10 }, { 7, -18 }, { 0, 30 } }, sink = 0.3 },
		pads = { { x = 3, y = -4, rIn = 58, rOut = 80, h = 0.3, material = "Ground" } },
		clear = 76,
		persistent = false,
		replacesBuilds = {
			"BanditCamp",
			"StolenCrates",
			"Ground_lootPile_meadows_banditroad_1",
			"Ground_captive_meadows_banditroad_1",
		},
		sites = { "banditCamp" },
		camp = {
			area = "meadows_banditroad",
			kind = "bandit",
			plaza = { { 7, 0, 12 }, { 22, 4, 9 } },
			gate = { 7, -18 },
			door = { 7, -56 },
		},
	},
	{
		id = "goblin_camp",
		model = "world_goblin_camp_01",
		map = "meadows",
		role = "camp",
		at = { x = 665, z = -410 }, -- the goblins' flat (site goblinCamp)
		rot = 60, -- the gate and its traps west towards the road from the Wolf Hills (591, -455)
		ground = { samples = { { 0, -15 }, { -40, 0 }, { 40, 0 }, { 0, -45 }, { 0, 30 } }, sink = 0.3 },
		pads = { { x = 0, y = -5, rIn = 56, rOut = 70, h = 0.3, material = "Ground" } },
		clear = 76,
		persistent = false,
		replacesBuilds = { "GoblinCamp", "GoblinLoot", "Ground_hoard_meadows_goblincamp_1" },
		sites = { "goblinCamp" },
		camp = {
			area = "meadows_goblincamp",
			kind = "goblinScout",
			plaza = { { 0, -18, 15 } },
			gate = { 0, -45 },
			door = { 0, -64 },
		},
	},
	{
		id = "troll_village",
		model = "world_troll_village_01",
		map = "duskwood",
		role = "camp",
		at = { x = 714, z = 614 }, -- the trolls' island in the Troll Swamp (site trollVillage), clear of the sunken tower
		rot = 11.3, -- the boardwalk north, in line with the causeway from the islands (676, 420)
		ground = { y = -1 }, -- the swamp's water (Data/Terrain/duskwood: the Troll Swamp), the huts on stilts
		pads = {
			-- the island's mud just under the model's plaza (top 1.2), the shore under the boardwalk's end (2.8)
			{ x = -8, y = -8, rIn = 26, rOut = 36, h = 1.0, material = "Mud" },
			{ x = 0, y = -57, rIn = 5, rOut = 10, h = 1.8, material = "Mud" },
		},
		clear = 62,
		persistent = false,
		replacesBuilds = { "trollVillage" },
		sites = { "trollVillage" },
		camp = {
			area = "duskwood_swamp",
			kind = "swampTroll",
			plaza = { { -6, -24, 7 } },
			gate = { 0, -50 },
			door = { 0, -60 },
		},
	},
	{
		id = "cult_village",
		model = "world_cult_village_01",
		map = "duskwood",
		role = "camp",
		at = { x = 560, z = -560 }, -- the old palisade's middle: the hall and the ritual circle inside its walls
		rot = 148.5, -- the gate towards the end of the village road (500, -462)
		ground = { samples = { { 0, -25 }, { -40, -10 }, { 40, -10 }, { 0, 7 }, { 0, -50 } }, sink = 0.2 },
		-- the clearing just under the model's own ground (its edges sink 1.2 under it)
		pads = { { x = 0, y = 0, rIn = 50, rOut = 72, h = -0.4, material = "Ground" } },
		clear = 80,
		persistent = false,
		-- the village with its hall and ritual circle (the model's own assembly house and altar circle stand for them)
		replacesBuilds = { "CultVillage", "cultHall", "ritualCircle" },
		sites = { "cultVillage", "cultHall", "ritualCircle" },
		camp = {
			area = "duskwood_cultvillage",
			kind = "darkCultist",
			plaza = { { -2, -18, 9 } },
			gate = { 1.5, -52.5 },
			door = { 1.5, -68 },
		},
	},
	{
		id = "orc_camp",
		model = "world_orc_camp_01",
		map = "ashen",
		role = "camp",
		at = { x = -268, z = -562 }, -- the warcamp's plateau over the Blood Ring, clear of the war drum and the chief
		rot = 164.3, -- the gate towards the warcamp's own gate over the ramp (-300, -478)
		ground = { samples = { { 8, -26 }, { -40, -20 }, { 40, -20 }, { 0, -46 }, { 0, 30 } }, sink = 0.3 },
		-- the plateau levelled under the palisade, the Blood Ring's hollow filled
		pads = { { x = 0, y = -4, rIn = 42, rOut = 54, h = 0.3, material = "Ground" } },
		clear = 76,
		persistent = false,
		replacesBuilds = { "bloodPit" },
		sites = { "bloodPit" },
		camp = {
			area = "ashen_warcamp",
			kind = "ashOrc",
			plaza = { { 8, -26, 12 } },
			gate = { 0, -46.6 },
			door = { 0, -64 },
		},
	},
}

return table.freeze({
	placements = PLACEMENTS,
	geo = GEO,
})

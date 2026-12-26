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
--   * the Witch's Hut: Wiedźmie Moczary, its cauldron on the witches' mud island (the quest anchor dw_cauldron
--     is 4 studs before it), on stilts over the marsh's water, the boardwalk north to the shore (towards the main road);
--     it stands for the generated hut (Build "witchHut");
--   * the Whispering Circle (Krąg Szeptów): on the Wolf Hills' hilltop on Mill Vale (site stonecircle, the quest's circle), sunk so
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
-- R09 (2026-12-18, owner-accepted 100/100): three more homes of hunting grounds' monsters (role "camp") and the
-- fisher's haven:
--   * the Haunted Ruins: Duskwood's manor on its rise (site manor, the ghosts' ground), the gate towards the end of
--     the manor road, the ghosts' camp group in the courtyard before the dry fountain; the crypt's stairs go down a
--     hole cut in the terrain (`holes`); stands for the generated manor;
--   * the Dead Oasis: Ashen's dried pond east of the last pond on the dry lake's bed, its open south field towards the
--     caravan trail's end, the basin a hole in the terrain; stands for the caravans' graveyard (the chest of the
--     quest stands in its caravan rest, the third well beside its well);
--   * the Harpies' Rocks: Frostpeak's rock with its plateau, ramp and spires south of the Harpy Tarn (one procedural
--     spire gave way), its plaza north towards the tarn trail's end; the harpies' camp group on the plaza;
--   * the Fisher's Haven (role "landmark"): the fisher's place on Toad Pond's north shore (sites fisher and jetty),
--     on the pond's water level, the land raised to it by pads; the fisher on the porch, the jetty's four fishing
--     spots (Logic/MeadowsGen.fishingSpots), the road from the merchant road ending at the wagon stop.
-- 2026-12-22 (owner-accepted): the Ruins of the Dragon Temple (a camp since 2026-12-23): Frostpeak's second terrace north of
-- the main road where the generated sanctuary stood (site sanctuary), the stairs and the path with its waymark posts
-- south towards the road; the quest's place before the colossus (temple_colossus) between the baskets of cold fire at
-- the stairs' foot; stands for the sanctuary and the top terrace's north retaining wall under the platform's east side.
-- R10 (2026-12-22, owner-accepted 100/100):
--   * the Smugglers' Wreck (role "camp", the coast's coast_wreck ground): the broken hull on the beach, the cliff with
--     the cave beside it, the reef; at the water's level, the beach raised by pads; stands for the generator's
--     placeholder wreck (site smugglerWreck), the smugglers' camp group on the beach before the bow;
--   * the Crab Cove (role "camp", coast_crabcove): the crescent beach in its ring of cliffs, the gully north to the
--     land; stands for the placeholder cove (site crabCove), the crabs' camp group by the west burrow;
--   * the Trappers' Camp (role "landmark"): the Frozen Lake's north shore (site trapperLodge), the land 2 over the ice
--     by pads, the four stools by the ice holes (`fishing.hole`: the buoys bob in the holes, GatherService);
--   * the Wyvern Crags (role "camp", ashen_crags): the basalt plateau with its crags and ramps in Ashen's crags, where
--     one terrain spire stood (Data/Terrain ashen keeps its entry flat for the others' seeds); the first home of the
--     wyverns' packs on its foot plaza.
-- R11 (2026-12-22, owner-accepted 100/100):
--   * the Cape's Lighthouse (role "landmark"): Wybrzeże Mgieł's east cape (site lighthouse), the model's own table,
--     cliffs, stairs and jetty over the sea south of the terrain's rock table, the cape path from the wreck ending at
--     its land edge; stands for the generator's lighthouse (its placeholder 42 studs north on the table), the deep
--     water's fishing spot by the rocks moved to the jetty's head (two spots, CoastGen FISHING `model`);
--   * the Mammoth Graveyard (role "camp", frostpeak_pass): the hollow of skeletons west of the tundra road (site
--     mammothGraveyard), its tusk gate east to the road with Gunnar between them; stands for the generated graveyard
--     and the tusk arch over the road (the tusk quest's place by the gate's north cairn); the mammoths on the field
--     inside the gate;
--   * the Desert Tombs (role "camp", ashen_tombs): the sunken avenue (a hole in the terrain) west to the area's
--     arrival, the forecourt and the great tomb east (site courtyardWest, its sunken courtyard kept off the open world
--     only); stands for the generated courtyard and the procession's avenue; the mummies on the forecourt;
--   * the Lava Forge (role "camp", ashen_golemfields): on the lower Fire Vein (site lavaBridge), its channel over the
--     river (a rect hole keeps the terrain open, the river's lava on), the hall north, the courtyard south; the road to
--     the ruins runs through it over its bridge (`throughRoad`), which stands for the crossing's stone bridge; the
--     golems' first home in the courtyard.
-- R12 (2026-12-22, owner-accepted 100/100):
--   * the Giants' Statues (role "pass"): the top of Szlak Olbrzymów at its point 11 (straightened onto the line 10 ->
--     12), the road between the two giants through the gate of their plinths; the pass's hollow as wide as the summit
--     plate and its floor level with it (Data/Terrain/Passes `levels`), the Schronisko past the plate, the frost giant
--     Elite on the summit plaza (Data/WayDangers); the cleft under the bridge and the stair's flight are holes in the
--     terrain, the bridge's deck and the stair's wedge walked floors (`deck`);
--   * the Burnt Ruins (role "camp", ashen_burntruins): the burnt town round the square (site ruinsSquare), the gate
--     and the moat's bridge south-south-west to the road from the lava forge (the road through the gate to the
--     square's kerb, `throughRoad`; site ruinsGate at the bridge's foot), the moat a hole in the terrain; stands for
--     the generated gate, square and the two houses under its walls; the imps' camp group on the market's south half;
--   * the Misty Crossroads (role "landmark"): Duskwood's junction moved onto the totem's foot (364, -30), the main road
--     and the village road through its bowl (`throughRoads`), its ground over the terrain (the pad 0.2 under its
--     plaza) as walked floors (`deck`); the way shrine's site on the stone ring's terrace (Jorund between the hearth
--     and the stones), the warden before the shelter; stands for the shrine, the crooked signpost and the gallows
--     (gone with its site: nothing shaped like a gallows).
-- R13 (2026-12-22, owner-accepted 100/100):
--   * the Old Quarry (role "camp", meadows_diggings): its mouth's floor (552, -120) at the old pit's bottom (-12.5), the
--     horseshoe round the pit's middle, open west to the ramp down from the bandit road; the pit is the model's floor
--     and the ground at its edge as high as its rim (Data/Terrain/meadows quarry `rim`, the hill behind it); stands for
--     the generator's scaffolds, rails, ore heaps, kobold lanterns, the winch and the first tunnel (its adit; the other
--     two boarded mouths against its lowest face); the kobolds' camp group on the floor (Data/MeadowsGrounds); its 7
--     ladders and 6 scaffold posts are climbable (collision kind "truss", Util/TownModels);
--   * the Cave Cliff (role "camp", duskwood_werethicket): the Wolf Den's mouth (-420, -745) on the den's cave entry, its
--     passage the walk-in tunnel's (Data/CaveTunnels), the black curtain left out of the model; the courtyard flat
--     before it and the map's edge round its arc (Data/Terrain/duskwood); stands for the generator's WolfDen; the
--     werewolves' camp group in the courtyard (Logic/SpawnerPlan);
--   * the Meadow Farm (role "landmark"): on the farm's site (-652, -196), its path south towards the merchant road;
--     stands for the farmhouse, the barn, the yard and the torn wattle; Bartosz in its yard, the plot's corners
--     (fence_1..4) at its garden, the sheep on its mown meadow;
--   * the Merchants' Waystation (role "landmark"): on the merchant road (111, 311), its kerb along the road, the
--     respawn point (120, 300) in its yard by the campfire.

local Dressing = require("@self/Dressing")
local Types = require("@self/Types")

export type Placement = Types.Placement
export type Geo = Types.Geo
export type Pad = Types.Pad
export type Hole = Types.Hole
export type Fishing = Types.Fishing
export type Piece = Types.Piece
export type Fx = Types.Fx
export type Spin = Types.Spin
export type Relief = Types.Relief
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
	world_outpost_lands_01 = require("@self/Models/world_outpost_lands_01") :: any,
	world_witch_hut_01 = require("@self/Models/world_witch_hut_01") :: any,
	world_whisper_circle_01 = require("@self/Models/world_whisper_circle_01") :: any,
	world_ice_watch_01 = require("@self/Models/world_ice_watch_01") :: any,
	world_field_tower_01 = require("@self/Models/world_field_tower_01") :: any,
	world_bandit_camp_01 = require("@self/Models/world_bandit_camp_01") :: any,
	world_goblin_camp_01 = require("@self/Models/world_goblin_camp_01") :: any,
	world_troll_village_01 = require("@self/Models/world_troll_village_01") :: any,
	world_cult_village_01 = require("@self/Models/world_cult_village_01") :: any,
	world_orc_camp_01 = require("@self/Models/world_orc_camp_01") :: any,
	world_haunted_ruins_01 = require("@self/Models/world_haunted_ruins_01") :: any,
	world_dead_oasis_01 = require("@self/Models/world_dead_oasis_01") :: any,
	world_harpy_rocks_01 = require("@self/Models/world_harpy_rocks_01") :: any,
	world_fisher_haven_01 = require("@self/Models/world_fisher_haven_01") :: any,
	world_dragon_temple_01 = require("@self/Models/world_dragon_temple_01") :: any,
	world_fog_harbor_01 = require("@self/Models/world_fog_harbor_01") :: any,
	world_fog_harbor_town_01 = require("@self/Models/world_fog_harbor_town_01") :: any,
	world_smuggler_wreck_01 = require("@self/Models/world_smuggler_wreck_01") :: any,
	world_crab_cove_01 = require("@self/Models/world_crab_cove_01") :: any,
	world_trapper_camp_01 = require("@self/Models/world_trapper_camp_01") :: any,
	world_wyvern_crags_01 = require("@self/Models/world_wyvern_crags_01") :: any,
	world_cape_lighthouse_01 = require("@self/Models/world_cape_lighthouse_01") :: any,
	world_mammoth_graveyard_01 = require("@self/Models/world_mammoth_graveyard_01") :: any,
	world_desert_tombs_01 = require("@self/Models/world_desert_tombs_01") :: any,
	world_lava_forge_01 = require("@self/Models/world_lava_forge_01") :: any,
	world_giant_statues_01 = require("@self/Models/world_giant_statues_01") :: any,
	world_burnt_ruins_01 = require("@self/Models/world_burnt_ruins_01") :: any,
	world_misty_crossroads_01 = require("@self/Models/world_misty_crossroads_01") :: any,
	world_old_quarry_01 = require("@self/Models/world_old_quarry_01") :: any,
	world_cave_cliff_01 = require("@self/Models/world_cave_cliff_01") :: any,
	world_meadow_farm_01 = require("@self/Models/world_meadow_farm_01") :: any,
	world_merchant_waystation_01 = require("@self/Models/world_merchant_waystation_01") :: any,
}

-- R05: the outposts' arrangement in the gate's frame (Blender x across the road, the plaza at -y): the wagon on the
-- north side behind the stable's corner, the stable's open front to the road, board, campfire and signpost on the
-- south side, all off the road's floor (the way's 16 studs at Ashen). The wagoner stands at (-37, -42) beside the
-- wagon, a ride lands at (-37, -28) (Data/Outposts).
-- 2026-12-26 (v03): what the set wears in each land (Types.Look): its own colours, and from world_outpost_lands_01 (art
-- posterunek/krainy.py) the pieces `<look>_<piece>`: snow and icicles, blown sand and pennants, nets and floats, moss and
-- lanterns. The Meadows have the set as it is.
local LANDS_MODEL = "world_outpost_lands_01"
local LOOKS: { [string]: Types.Look } = {
	mroz = {
		model = LANDS_MODEL,
		colors = { tynk = "#B9B5AA", kamien = "#848B94", kamien2 = "#98A0A8", kamien3 = "#6C747E", bruk = "#666E78" },
	},
	piach = {
		model = LANDS_MODEL,
		colors = {
			dach = "#A9825A",
			dach2 = "#8C6844",
			sztandar = "#B4673C",
			czerwien = "#A65A36",
			plotno = "#E3D2A8",
			plotno2 = "#C4AC7C",
			tynk = "#D0AC7C",
			okiennica = "#5F7F78",
			kamien = "#A48C6C",
			kamien2 = "#B79E7A",
			kamien3 = "#8A7458",
			k_dark = "#5E4E3C",
			bruk = "#80705A",
			drewno = "#80603F",
			deski = "#A07C54",
			belki = "#614630",
			pal = "#94744F",
			pal2 = "#7F623F",
			stare = "#97806A",
		},
	},
	morze = {
		model = LANDS_MODEL,
		colors = {
			dach = "#5C7274",
			dach2 = "#465A5E",
			sztandar = "#285A74",
			czerwien = "#2F6680",
			okiennica = "#8E4A34",
			tynk = "#D6D0BE",
			deski = "#8C7E6A",
			stare = "#8A8378",
			pal = "#7C7060",
			pal2 = "#6A6052",
			drewno = "#6E5C48",
		},
	},
	las = {
		model = LANDS_MODEL,
		colors = {
			dach = "#4C5A4E",
			dach2 = "#3A473E",
			sztandar = "#6A2E3E",
			tynk = "#A89F80",
			kamien = "#767A70",
			kamien2 = "#888A7C",
			kamien3 = "#62675E",
			okiennica = "#4A5A38",
		},
	},
}
local LOOK_OF: { [string]: string } = { frostpeak = "mroz", ashen = "piach", coast = "morze", duskwood = "las" }

local OUTPOST_PIECES: { Types.SetPiece } = {
	{ piece = "woz", at = { -27, -38 }, yaw = 0 },
	{ piece = "stajnia", at = { -29, -16.5 }, yaw = 90 },
	{ piece = "tablica", at = { 21, -10 }, yaw = 0 },
	{ piece = "ognisko", at = { 26, -24 }, yaw = 0 },
	{ piece = "drogowskaz", at = { 19, -44 }, yaw = 10 },
}

-- 2026-12-26 (v02): `pads` levels the ground under a piece where the hillside would bury a part of it.
local function outpost(
	id: string,
	map: string,
	outpostId: string,
	x: number,
	z: number,
	rot: number,
	sinks: { [string]: number },
	pads: { Types.Pad }?
): Types.Placement
	-- the wagon's paving just over the highest ground under its wheels and hoofs, the hearth and the shelter's floor over
	-- the ground they stand on
	local pieces: { Types.SetPiece } = {}
	for i, item in OUTPOST_PIECES do
		local copy = table.clone(item)
		copy.sink = sinks[item.piece]
		pieces[i] = copy
	end
	return {
		id = id,
		model = "world_outpost_set_01",
		map = map,
		role = "outpost",
		outpost = outpostId,
		at = { x = x, z = z },
		rot = rot, -- the front (the plaza) east along the road into the region
		ground = { sink = 0.3 },
		pads = pads or {},
		persistent = false,
		gate = { width = 16, height = 14, approach = 30 },
		look = LOOK_OF[map],
		pieces = pieces,
	}
end

-- Of the set only the wagon, on a land of the map (a settlement with buildings of its own).
local function wagonOnly(
	id: string,
	map: string,
	land: string,
	outpostId: string,
	x: number,
	z: number,
	rot: number,
	sink: number
): Types.Placement
	return {
		id = id,
		model = "world_outpost_set_01",
		map = map,
		land = land,
		role = "outpost",
		outpost = outpostId,
		at = { x = x, z = z },
		rot = rot,
		look = LOOK_OF[map],
		ground = { sink = sink },
		pads = {},
		persistent = false,
		gateless = true,
		pieces = { { piece = "woz", at = { 0, 0 }, yaw = 0 } },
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
		-- 2026-12-24 (v02): the miller's yard (level at 5), its bank and the path's bed are the art's own ground, the terrain
		-- drawn along them (Geo.relief); the path's end lies on the meadow 55 studs south
		pads = {},
		clear = 54,
		persistent = false,
	},
	{
		id = "heart_tree",
		model = "world_heart_tree_01",
		map = "duskwood",
		role = "landmark",
		at = { x = -305, z = 62 },
		rot = 0, -- the folk's door and landing to the north: the main road; the heart's gate and its path to the south
		ground = { samples = { { 0, 0 }, { 0, -30 }, { 0, -45 }, { -30, 0 }, { 30, 0 } }, sink = 0.5 },
		-- a level floor round the trunk and before the door, easing into the forest's relief
		-- (v03: and south of it, under the path, the guardians and the gate of saplings)
		pads = {
			{ x = 0, y = -10, rIn = 42, rOut = 70, h = 0, material = "Ground" },
			{ x = -4, y = 46, rIn = 46, rOut = 74, h = 0, material = "Ground" },
		},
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
		way = { id = "wilczy_wawoz", at = { 11, 0.3 } },
		ground = { samples = { { 0, -6 }, { 0, 0 }, { 0, 6 } }, sink = 0.2 },
		-- (v03: the tower on the gorge's level right side, the bastion and the stair let into its walls: no pads)
		pads = {},
		persistent = false,
		gate = { width = 16, height = 14 },
	},
	{
		id = "burnt_ford",
		-- 2026-12-25 (a frame of the game: small in its valley): with Data/Terrain/Passes' hollow and river
		scale = 1.3,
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
		deck = 1.9, -- the ford's flat stones, walked on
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
			{ x = -18, y = -4, rIn = 14.5, rOut = 22, h = 0, material = "Basalt" },
			{ x = 18, y = -4, rIn = 14.5, rOut = 22, h = 0, material = "Basalt" },
		},
		persistent = false,
		gate = { width = 16, height = 40 },
	},
	-- R05: the outposts (Data/Outposts; the gate over the main road, x where the entry's canyon opens)
	outpost(
		"outpost_meadows",
		"meadows",
		"meadows_post",
		-800,
		-2, -- road z 0, the city way's floor z -4
		270,
		{ woz = 0.36, ognisko = -0.24 },
		{
			{ x = -29, y = -16.5, rIn = 9.5, rOut = 15, h = 0.2, material = "Grass" }, -- the stable on the hill's foot
			{ x = 21.5, y = 6.5, rIn = 7.5, rOut = 13.5, h = 0.5, material = "Grass" }, -- the goods before the right wing
		}
	),
	outpost(
		"outpost_duskwood",
		"duskwood",
		"duskwood_settlement",
		-744,
		3.07,
		266.19,
		{ woz = -0.1, ognisko = 0.42 },
		{ { x = 21.5, y = 6.5, rIn = 7.5, rOut = 13.5, h = 0.5, material = "Grass" } }
	), -- road -790,0 -> -640,10
	outpost("outpost_ashen", "ashen", "ashen_oasis", -728, 0, 270, { woz = 0.31, ognisko = 0.45 }), -- Spalony Bród's floor out of the canyon
	outpost("outpost_frostpeak", "frostpeak", "frostpeak_camp", -744, 2.97, 266.31, { woz = 0.56, ognisko = 0.58 }), -- road -790,0 -> -480,20
	outpost(
		"outpost_coast",
		"coast",
		"coast_port",
		0,
		126,
		180,
		{ woz = 0.08, ognisko = -0.31 },
		{ { x = 21.5, y = 6.5, rIn = 7.5, rOut = 13.5, h = 0.5, material = "Grass" } }
	), -- the trakt above Port Mgieł, the plaza south
	{
		-- 2026-12-22: the Fisher's Haven has its own roofed stop, signpost and notice board (fisher_haven below): of the
		-- set only the wagon, beside the end of the haven's road, turned along it
		id = "outpost_haven",
		model = "world_outpost_set_01",
		map = "meadows",
		role = "outpost",
		outpost = "fisher_haven",
		at = { x = -534.4, z = 367.8 },
		rot = 330.1,
		ground = { sink = 0.09 },
		-- (an earth bank round the wagon's paving where the ground falls away from it: `h` just under its top, 1.2)
		pads = {
			{ x = -2, y = -16.5, rIn = 7, rOut = 13, h = 0.95, material = "Grass", over = true },
			{ x = -1.5, y = -7, rIn = 7.5, rOut = 13, h = 0.95, material = "Grass", over = true },
			{ x = -1, y = 3, rIn = 7.5, rOut = 12.5, h = 0.95, material = "Grass", over = true },
		},
		persistent = false,
		gateless = true,
		pieces = { { piece = "woz", at = { 0, 0 }, yaw = 0 } },
	},
	{
		-- 2026-12-22: the Mill Village (Data/Lands millvale) is getting a model of its own: of the set only the wagon, at
		-- the village's west edge along the woodcutter's road
		id = "outpost_mill",
		model = "world_outpost_set_01",
		map = "meadows",
		land = "millvale",
		role = "outpost",
		outpost = "mill_village",
		at = { x = -2119, z = 1154.3 },
		rot = 290,
		ground = { sink = 0.14 },
		-- (an earth bank round the wagon's paving where the ground falls away from it: `h` just under its top, 1.2)
		pads = {
			{ x = 1, y = -16.5, rIn = 7.5, rOut = 14, h = 0.95, material = "Grass", over = true },
			{ x = 1, y = -7, rIn = 7.5, rOut = 13.5, h = 0.95, material = "Grass", over = true },
			{ x = 0.5, y = 3, rIn = 7.5, rOut = 12.5, h = 0.95, material = "Grass", over = true },
		},
		persistent = false,
		gateless = true,
		pieces = { { piece = "woz", at = { 0, 0 }, yaw = 0 } },
	},
	-- 2026-12-25: the four settlements of the larger regions' lands: only the wagon, on the ground kept for it
	wagonOnly("outpost_canyon", "meadows", "banditlands", "canyon_hamlet", 511, 1516, 18, 1.09),
	wagonOnly("outpost_lumber", "duskwood", "oldwood", "lumber_hamlet", -1264, 31, 265.5, 1.07),
	wagonOnly("outpost_ember", "ashen", "emberlands", "ember_caravanserai", 1222, 74, 108.8, 1.1),
	wagonOnly("outpost_hunters", "frostpeak", "rimewilds", "hunters_camp", -1280, 49, 271.2, 1.07),
	{
		id = "witch_hut",
		-- 2026-12-24 (owner: every place the seat of its monsters): enlarged and moved south to the marsh's shore, a mud
		-- island round it (Data/Terrain/duskwood flats): the witches' plaza east of the hut, the Elite's circle west of it,
		-- a spit of mud to the east shore, the boardwalk over the water to the north one
		scale = 1.4,
		model = "world_witch_hut_01",
		map = "duskwood",
		role = "landmark",
		at = { x = -83.3, z = 158 }, -- its cauldron (-5.6, -15.5) 4 studs behind the quest anchor dw_cauldron
		rot = 0, -- the porch, the islet and the boardwalk north to the shore
		ground = { y = -1 }, -- the marsh's water (Data/Terrain/duskwood: the Witch Marsh)
		pads = {
			-- the islet's mud just under the model's islet (top 1.1), the shore lowered under the boardwalk's end (1.35)
			{ x = 0.5, y = -17, rIn = 7, rOut = 11, h = 0.93, material = "Mud" },
			{ x = -5, y = -62, rIn = 4, rOut = 9, h = 1.0, material = "Mud" },
		},
		clear = 72,
		-- (the hut, its islet and boardwalk, the plaza, the Elite's circle, the spit)
		clears = {
			{ 0, 0, 17 },
			{ 0, -22, 16 },
			{ -4, -42, 12 },
			{ -5, -60, 13 },
			{ -33.8, -25.7, 23 },
			{ 32, -26, 17 },
			{ -62, -31, 9 },
			{ -76, -36, 9 },
		},
		-- v02: the things on the plaza's rim, the ring's stones and the gate of roots (Data/Areas/duskwood `avoid`)
		keep = { { -33.7857, -25.7143, 22.857 }, { 31.9286, -25.7143, 17.143 }, { -60.9286, -30, 10 } },
		persistent = false,
		-- (and the camp's own racks, cages, poles: the model brings its shelf, bench, plants and experiments)
		replacesBuilds = {
			"witchHut",
			"WitchPole_1",
			"WitchPole_2",
			"WitchPole_3",
			"WitchPole_4",
			"WitchPole_5",
			"WitchPole_6",
			"WitchPole_7",
			"WitchPole_8",
			"WitchPole_9",
			"WitchPole_10",
			"WitchYard_1_vialShelf",
			"WitchYard_2_cageToad",
			"WitchYard_3_herbRack",
			"WitchYard_4_cauldron",
			"WitchYard_5_cageRabbit",
		},
		sites = { "witchHut" },
		camp = {
			area = "duskwood_witchmarsh",
			kind = "marshWitch",
			plaza = { { -33.8, -25.7, 18 } },
			gate = { -54, -29.3 },
			door = { -80, -38 },
			elite = { x = 32, y = -26, r = 13.6, variant = "elite" },
		},
	},
	{
		id = "whisper_circle",
		-- 2026-12-24 (owner: too small): half as large again, room to fight all round the altar
		scale = 1.5,
		model = "world_whisper_circle_01",
		map = "meadows",
		-- 2026-12-25 (the Meadows' grounds spread round the city): with the Wolf Hills on Mill Vale, its own hill west of the
		-- saddle (Data/Lands/millvale: flat top, the avenue's ramp)
		land = "millvale",
		role = "landmark",
		world = { x = -820, z = 988 },
		rot = 321, -- the gate and the avenue north-east down to the saddle, where the Wolf Road comes over it
		-- the plateau (8 .. 8.9 over the origin) on the hilltop: the origin 8.4 under its lowest top
		ground = { samples = { { 0, 0 }, { 0, -18 }, { 0, 18 } }, sink = 8.4 },
		-- the hill's top levelled round the model's own hilltop (no collision of its own: feet stand on the terrain under
		-- it, drawn along the art's grass, its bank and the avenue's bed: Geo.relief)
		pads = { { x = 0, y = 0, rIn = 34, rOut = 52, h = 8.6, material = "Grass" } },
		-- (to the levelled ground's edge: a tree keeps the height the map gave it) and along the avenue down to
		-- the saddle (v02)
		clears = { { 0, 0, 52 }, { -6, -62, 13 }, { -6, -74, 13 }, { -3, -87, 13 }, { 0.5, -100, 14 } },
		persistent = false,
		replacesBuilds = { "StoneCircle" },
		sites = { "stonecircle" },
	},
	{
		id = "ice_watch",
		-- 2026-12-23 (owner: the places are too small for a fight): enlarged and moved 26 studs south, off Hrimvald's
		-- barrow; the frozen knights hold the snow before the frozen fall, right of the gate, their Elite the ward behind
		-- the keep: neither sees Halgrim in the courtyard or the squire by the gate
		scale = 1.4,
		model = "world_ice_watch_01",
		map = "frostpeak",
		role = "camp",
		at = { x = 576, z = 596 }, -- the gate's outer face where the lake road ends (site icewatchGate 562, 596)
		rot = 90, -- the gate west, the keep east of the courtyard, the crag and the frozen fall south
		ground = { samples = { { 0, 0 }, { 0, 20 }, { -30, 10 }, { 30, 10 } }, sink = -0.1 }, -- (the courtyard's floor at 0: over the ground, 2026-12-24)
		pads = {},
		keep = { { 60, 5, 50 } }, -- round the crag and the plaza before it (Data/Areas/frostpeak `avoid`)
		clears = { { 0, 14, 66 }, { 62, 26, 48 }, { 66, -20, 24 }, { -2, 78, 24 } },
		persistent = false,
		gate = { width = 16, height = 14, approach = 0 }, -- the lake road ends before the gate's front
		camp = {
			area = "frostpeak_icewatch",
			kind = "frozenKnight",
			plaza = { { 68, -20, 18 } },
			gate = { 36, -22 }, -- past the sledge and the lamp post
			door = { 8, -26 }, -- on the lake road before the gate
			elite = { x = -2, y = 78, r = 15, variant = "elite" },
		},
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
	-- Podgórze's valley road (-40, -768 -> 110, -764), the gate between the bridge and Kamionka's fields
	fieldWatch("wawozu", "meadows", "foothills", 40, -765.75, 268.6, {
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
		-- 2026-12-23 (owner: no room in the places): the bandits' yard beside the fire, the Elite on watch
		-- before the palisade, left of the gate (behind the tents the ways in are only 6 wide)
		scale = 1.55,
		model = "world_bandit_camp_01",
		map = "meadows",
		role = "camp",
		-- 2026-12-25 (the larger Meadows): from (350, 470) of the Meadows to the west shoulder of Zbójecki Kanion, between
		-- the trade road and the canyon's lip (Data/Lands/banditlands site banditCamp)
		land = "banditlands",
		world = { x = 1804, z = 1604 },
		rot = 78, -- the gate and the toppled wagons towards the trade road
		ground = { samples = { { 7, 0 }, { -35, 10 }, { 45, 10 }, { 7, -18 }, { 0, 30 } }, sink = 0.1 },
		pads = { { x = 3, y = -4, rIn = 42, rOut = 50, h = 0, material = "Ground" } },
		clear = 76,
		persistent = false,
		sites = { "banditCamp" },
		camp = {
			area = "meadows_banditroad",
			kind = "bandit",
			plaza = { { 19, 4, 14 } },
			gate = { 7, -18 },
			door = { 7, -56 },
			elite = { x = -36, y = -36, r = 12.5, variant = "elite" },
		},
	},
	{
		id = "goblin_camp",
		-- 2026-12-23 (owner: no room in the places): the scouts by the gate, the Elite before the chief's throne
		scale = 1.5,
		model = "world_goblin_camp_01",
		map = "meadows",
		role = "camp",
		at = { x = 665, z = -410 }, -- the goblins' flat (site goblinCamp)
		rot = 60, -- the gate and its traps west towards the road from the Wolf Hills (591, -455)
		ground = { samples = { { 0, -15 }, { -40, 0 }, { 40, 0 }, { 0, -45 }, { 0, 30 } }, sink = 0.1 },
		pads = {
			{ x = 0, y = -5, rIn = 40, rOut = 45, h = 0, material = "Ground" },
			{ x = 0, y = 37, rIn = 7, rOut = 12, h = 0, material = "Ground" }, -- the throne's back (2026-12-24)
		},
		clear = 84,
		persistent = false,
		replacesBuilds = { "GoblinCamp", "GoblinLoot", "Ground_hoard_meadows_goblincamp_1" },
		sites = { "goblinCamp" },
		camp = {
			area = "meadows_goblincamp",
			kind = "goblinScout",
			plaza = { { -10, -25, 16 } },
			gate = { 0, -45 },
			door = { 0, -64 },
			elite = { x = 12, y = -5, r = 12.5, variant = "elite" },
		},
	},
	{
		id = "troll_village",
		-- 2026-12-23 (owner: no room in the places): enlarged and moved south-west in the swamp, off the sunken tower and
		-- the map's rim: the trolls' plaza on the mud round the entrance boardwalk, the Elite's circle on a mud bank under
		-- the western hut
		scale = 1.45,
		model = "world_troll_village_01",
		map = "duskwood",
		role = "camp",
		at = { x = 698, z = 662 }, -- the trolls' island in the Troll Swamp (site trollVillage), clear of the sunken tower
		rot = 11.3, -- the boardwalk north, in line with the causeway from the islands (676, 420)
		ground = { y = -1 }, -- the swamp's water (Data/Terrain/duskwood: the Troll Swamp), the huts on stilts
		pads = {
			-- the terrain 0.45 under the model's own trodden mud: the island, the plaza, the way in, the Elite's bank
			{ x = 0, y = -3, rIn = 21, rOut = 27, h = 1.0, material = "Mud" },
			{ x = -0.5, y = -38.6, rIn = 20.5, rOut = 24, h = 0.95, material = "Mud" },
			{ x = -33.6, y = -45.8, rIn = 19, rOut = 27, h = 0.9, material = "Mud" },
			{ x = 0, y = -58.5, rIn = 9, rOut = 14, h = 0.85, material = "Mud" },
		},
		-- v03: the swamp's water under the huts and beside the ways: waded, never deep
		holes = {
			{ x = -28, y = 30, rx = 17, ry = 13, depth = 1.2, edge = 0.35, water = 0 },
			{ x = 1, y = 28, rx = 21, ry = 13.5, depth = 1.2, edge = 0.3, water = 0 },
			{ x = 32, y = 28, rx = 17, ry = 14, depth = 1.2, edge = 0.3, water = 0 },
			{ x = -38, y = 9, rx = 15, ry = 13, depth = 1.2, edge = 0.3, water = 0 },
			{ x = -41, y = -18, rx = 16, ry = 10.5, depth = 1.2, edge = 0.3, water = 0 },
			{ x = 37, y = 2, rx = 15, ry = 16, depth = 1.2, edge = 0.3, water = 0 },
			{ x = 35, y = -24, rx = 15, ry = 14, depth = 1.2, edge = 0.3, water = 0 },
			{ x = 26, y = -53, rx = 12, ry = 9, depth = 1.2, edge = 0.3, water = 0 },
			{ x = -17, y = -66, rx = 9, ry = 5.5, depth = 1.2, edge = 0.4, water = 0 },
		},
		deck = 4.1, -- the entrance boardwalk and the first logs of its two branches: walked floors
		-- the village, and (v03) the chief's seat and the ring of tusks round the Elite's bank
		clears = { { 0, -2, 68 }, { -36, -50, 25 } },
		keep = { { -36, -50, 24 } },
		persistent = false,
		replacesBuilds = { "trollVillage" },
		sites = { "trollVillage" },
		camp = {
			area = "duskwood_swamp",
			kind = "swampTroll",
			plaza = { { -0.5, -37.6, 16.5 } },
			gate = { 0, -50 },
			door = { 0, -60 },
			elite = { x = -31.8, y = -45.2, r = 12.9, variant = "elite" },
		},
	},
	{
		id = "cult_village",
		-- 2026-12-23 (owner: no room in the places): enlarged: the yard between the gate and the altar the cultists' plaza,
		-- the eastern lane's square between the huts the Elite's circle; 7 studs west of its first place, the eastern banks' feet
		-- drawn in (pads: rOut 69, 10, 9.5, 6.5, 5), so the gorge road beside it stays clear
		scale = 1.58,
		model = "world_cult_village_01",
		map = "duskwood",
		role = "camp",
		at = { x = 554, z = -563 }, -- the old palisade's middle: the hall and the ritual circle inside its walls
		rot = 148.5, -- the gate towards the end of the village road (500, -462)
		ground = { samples = { { 0, -25 }, { -40, -10 }, { 40, -10 }, { 0, 7 }, { 0, -50 } }, sink = 0.2 },
		-- the clearing round it; under the model the ground follows its own mesh (Geo.relief, 2026-12-24)
		pads = { { x = 0, y = 0, rIn = 50, rOut = 69, h = -0.4, material = "Ground" } },
		clear = 80,
		persistent = false,
		-- the village with its hall and ritual circle (the model's own assembly house and altar circle stand for them)
		replacesBuilds = { "CultVillage", "cultHall", "ritualCircle" },
		sites = { "cultVillage", "cultHall", "ritualCircle" },
		camp = {
			area = "duskwood_cultvillage",
			kind = "darkCultist",
			plaza = { { 0, -24, 16.4 } },
			gate = { 1.5, -52.5 },
			door = { 1.5, -68 },
			elite = { x = 37.9, y = 6.7, r = 11.42, variant = "elite" },
		},
	},
	{
		id = "orc_camp",
		-- 2026-12-23 (owner: no room in the places): enlarged, and moved 50 studs east on the plateau off the war drum, the
		-- cages and the chief's tent (the orcs' forge went to the yard's west side for it); the Elite lies by the east yurts
		scale = 1.36,
		model = "world_orc_camp_01",
		map = "ashen",
		role = "camp",
		at = { x = -217, z = -545 }, -- the warcamp's plateau over the Blood Ring, clear of the war drum and the chief
		rot = 164.3, -- the gate towards the warcamp's own gate over the ramp (-300, -478)
		ground = { samples = { { 8, -26 }, { -40, -20 }, { 40, -20 }, { 0, -46 }, { 0, 30 } }, sink = 0.05 },
		-- the plateau levelled under the palisade, the Blood Ring's hollow filled
		pads = { { x = 0, y = -4, rIn = 42, rOut = 51.5, h = -0.08, material = "Ground" } },
		clear = 76,
		persistent = false,
		replacesBuilds = { "bloodPit", "OrcTent_2", "OrcFire_2" },
		sites = { "bloodPit" },
		camp = {
			area = "ashen_warcamp",
			kind = "ashOrc",
			plaza = { { 2, -23, 17.7 } },
			elite = { x = 26, y = -3, r = 13.3, variant = "elite" },
			gate = { 0, -46.6 },
			door = { 0, -64 },
		},
	},
	-- R09: the haunted ruins, the dead oasis and the harpies' rocks (role "camp"), the fisher's haven
	{
		id = "haunted_ruins",
		-- 2026-12-23 (owner: no room in the places): larger: the wraiths' plaza in the courtyard's west half, the Elite's
		-- circle in the east one. 2026-12-24: 1.45 for 1.1, so that the breach in the west wall (the widest way in; the
		-- gate between its towers is 6.5 in the art) lets a group through
		scale = 1.45,
		model = "world_haunted_ruins_01",
		map = "duskwood",
		role = "camp",
		at = { x = -130, z = -436 }, -- the manor's rise (site manor: the courtyard's middle)
		rot = 180, -- the gate north towards the end of the manor road (-134, -346)
		ground = {
			samples = { { 0, 0 }, { -40, -30 }, { 40, -30 }, { 0, -48 }, { -40, 30 }, { 40, 30 }, { 0, 45 } },
			sink = 0.3,
		},
		-- the rise levelled just under the model's own ground (its edges sink 1.2 under it)
		pads = {
			{ x = 0, y = 0, rIn = 60, rOut = 76, h = -0.5, material = "Ground" },
			{ x = -44, y = 36, rIn = 8, rOut = 11, h = 0, material = "Ground" }, -- the fallen tower's foot
		},
		-- the crypt's stairs (x 38 .. 46, y 26 .. 40 in the art) down a cut in the ground: from 26.65, a stud of the world into the stairs'
		-- wedge (a column of ground is 4 wide: from 25 a ditch 4 deep opened before the first step)
		holes = { { x = 42, y = 34.825, rx = 5, ry = 8.175, depth = 5, rect = true } },
		clear = 84,
		persistent = false,
		replacesBuilds = { "manor" },
		sites = { "manor" },
		camp = {
			area = "duskwood_ruins",
			kind = "forestWraith",
			plaza = { { -26, -24, 21.8 } },
			gate = { 0, -50 },
			door = { 0, -64 },
			elite = { x = 15.9, y = -30.5, r = 15.8, variant = "elite" },
		},
	},
	{
		id = "dead_oasis",
		-- 2026-12-23 (owner: no room in the places): enlarged, and moved 25 studs east off the last pond and the old jetty;
		-- the Elite lies behind the dry basin. 2026-12-26: model v02, the colossus of the Water Mother and the hyenas' dens
		scale = 1.42,
		model = "world_dead_oasis_01",
		map = "ashen",
		role = "camp",
		at = { x = -440, z = 614 }, -- the dry lake's bed east of the last pond (the caravans' graveyard)
		rot = 15, -- the open south field towards the end of the caravan trail (-548, 480)
		ground = { samples = { { 0, -40 }, { -45, 0 }, { 45, -25 }, { 0, 45 }, { 40, 40 } }, sink = 0.2 },
		-- the bed levelled to the model's ground, the basin cut into it (its floor 2.4 under, the rim easing up)
		-- 2026-12-26 (v02): the dunes round it are terrain (martwa-oaza/build_v02.py DUNES), the model has none of its own
		pads = {
			{ x = 0, y = 0, rIn = 58, rOut = 66, h = 0, material = "Ground" },
			{ x = -60, y = 34, rIn = 2, rOut = 15, h = 4.6, material = "Ground", over = true },
			{ x = -52, y = 46, rIn = 2, rOut = 14, h = 5.4, material = "Ground", over = true },
			{ x = -40, y = 55, rIn = 2, rOut = 13, h = 4.4, material = "Ground", over = true },
			{ x = -26, y = 58, rIn = 1.5, rOut = 11, h = 3, material = "Ground", over = true },
			{ x = 50, y = 50, rIn = 2, rOut = 15, h = 4.4, material = "Ground", over = true },
			{ x = 58, y = 38, rIn = 2, rOut = 14, h = 4.8, material = "Ground", over = true },
			{ x = 62, y = 24, rIn = 1.5, rOut = 11, h = 3, material = "Ground", over = true },
			{ x = -62, y = -20, rIn = 2, rOut = 13, h = 3.4, material = "Ground", over = true },
			{ x = -60, y = -33, rIn = 2, rOut = 13, h = 3.8, material = "Ground", over = true },
			{ x = -50, y = -50, rIn = 2, rOut = 13, h = 3.4, material = "Ground", over = true },
			{ x = -37, y = -56, rIn = 1.5, rOut = 10, h = 2.2, material = "Ground", over = true },
			{ x = 39, y = 58, rIn = 2, rOut = 12, h = 3.4, material = "Ground", over = true },
			{ x = -37, y = 41, rIn = 2, rOut = 10, h = 3, material = "Ground", over = true },
		},
		holes = { { x = 0, y = 6, rx = 26, ry = 19, depth = 2.5, edge = 0.25 } },
		clear = 81,
		persistent = false,
		replacesBuilds = { "caravanGrave" },
		sites = { "caravanGrave", "caravanChest" },
		camp = {
			-- 2026-12-25: a second seat of the Flats' one large ground (the oasis's own before)
			area = "ashen_flats",
			kind = "wasteHyena",
			plaza = { { 6, -36, 17 } },
			-- before the fallen twin's head (the leader's den) and hand (its seat)
			elite = { x = 13, y = 42, r = 14.4, variant = "elite" },
			gate = { 5, -56 },
			door = { 5, -70 },
		},
	},
	{
		id = "harpy_rocks",
		-- 2026-12-23 (owner: no room in the places): the plaza under the rock large enough for the harpies and, on its
		-- other side, an Elite
		scale = 1.3,
		model = "world_harpy_rocks_01",
		map = "frostpeak",
		-- 2026-12-25: in the bowl at the end of the ravine on the Frost Peaks' land Szronowa Dzicz (Data/Lands/rimewilds)
		land = "rimewilds",
		role = "camp",
		world = { x = -1254, z = -3592 },
		rot = 295, -- the plaza and the ramp's foot towards the ravine
		ground = {
			samples = { { 0, -38 }, { -35, -45 }, { 35, -45 }, { 0, 14 }, { -20, 30 }, { 20, 30 } },
			sink = 0.08,
		},
		-- the plaza at the foot levelled
		pads = {
			{ x = 0, y = -30, rIn = 20, rOut = 28, h = -0.05, material = "Snow" },
			{ x = -4.7, y = -18.9, rIn = 2.5, rOut = 7, h = 0.2, material = "Snow" }, -- against a low stone
		},
		clear = 92,
		persistent = false,
		replacesBuilds = {},
		sites = { "harpyRocks" },
		camp = {
			area = "frostpeak_harpyrocks",
			kind = "peakHarpy",
			plaza = { { -7.5, -37.4, 18.5 } },
			gate = { 0, -58 },
			door = { 0, -70 },
			elite = { x = 25, y = -35, r = 14, variant = "elite" },
		},
	},
	{
		id = "fisher_haven",
		model = "world_fisher_haven_01",
		map = "meadows",
		role = "landmark",
		at = { x = -520, z = 444 }, -- Toad Pond's north shore: the origin on the water at the jetty's root
		rot = 0, -- the land north, the jetty south into the pond
		ground = { y = -1 }, -- the pond's water level (Data/Areas/meadows lakeLevel), the land 3 over it
		-- the shore raised (or cut) to the land's level 3 over the water; the wagon stop's bay apart (the road ends
		-- before it)
		pads = {
			{ x = -30, y = -34, rIn = 26, rOut = 34, h = 3, material = "Grass" },
			{ x = 8, y = -30, rIn = 22, rOut = 30, h = 3, material = "Grass" },
			{ x = 40, y = -24, rIn = 18, rOut = 26, h = 3, material = "Grass" },
			{ x = 26, y = -52, rIn = 12, rOut = 18, h = 3, material = "Ground" },
			-- 2026-12-25 (v02): the trodden yard under the model's planks, on the same level: from the bay to the jetty's
			-- root and before the ship house
			{ x = 17.5, y = -39.5, rIn = 5, rOut = 6, h = 3, material = "Ground" },
			{ x = 6.5, y = -30, rIn = 5, rOut = 6, h = 3, material = "Ground" },
			{ x = 1.5, y = -19.5, rIn = 5, rOut = 6, h = 3, material = "Ground" },
			{ x = -11, y = -38.5, rIn = 4, rOut = 5, h = 3, material = "Ground" },
		},
		clear = 72,
		persistent = false,
		replacesBuilds = { "FisherHut", "FisherYard", "Jetty" },
		sites = { "fisher", "jetty" },
		spots = { "fisher", "angler" },
		-- the four places on the jetty (A, B, C on the T-head over the pond, D on the side jetty, WPISY)
		fishing = {
			kind = "fishing_meadows",
			deck = 3,
			spots = { { -11, 32, 0, 1 }, { 1.5, 32, 0, 1 }, { 11.5, 32, 0, 1 }, { 5.4, 16.8, 1, 0 } },
		},
	},
	-- the Ruins of the Dragon Temple (swiat.smocza-swiatynia v02): on the second terrace north of the main road, where
	-- the generated sanctuary stood, its stairs and path south towards the road
	{
		id = "dragon_temple",
		-- 2026-12-23 (owner: the places are too small for a fight): half as large again, on its own snow field level with
		-- the second terrace (Data/Terrain/frostpeak `flats`); the dragonspawn east of the path, their Elite west of it
		scale = 1.5,
		model = "world_dragon_temple_01",
		map = "frostpeak",
		role = "camp",
		-- the snow before the stairs; the quest's anchor before the sanctuary's colossus (temple_colossus, 610, -98.4)
		-- comes between the two baskets of cold fire at the stairs' foot
		at = { x = 614, z = -155.4 },
		rot = 180, -- the stairs and the path (to Blender y -64) south towards the main road, the back wall north
		ground = {
			samples = { { 0, -40 }, { -20, -40 }, { 20, -40 }, { 0, 0 }, { -25, 10 }, { 0, 20 }, { -25, 30 } },
			sink = -0.05, -- (v02: the courts' paving lies on the snow, not 0.45 under it)
		},
		-- the snow before the stairs and along the path levelled
		pads = {
			{ x = 0, y = -42, rIn = 14, rOut = 20, h = 0, material = "Snow" },
			{ x = 0, y = -58, rIn = 8, rOut = 12, h = 0, material = "Snow" },
		},
		-- the platform to its back corners, the path and the two grounds before the stairs
		clears = { { 0, 0, 62 }, { 28, -62, 21 }, { -28, -62, 21 }, { 0, -82, 18 } },
		persistent = false,
		-- the generated sanctuary and the terraces' retaining walls on the temple's field
		replacesBuilds = { "sanctuary", "TerraceWall_2_-1", "TerraceWall_3_-1" },
		sites = { "sanctuary" },
		camp = {
			area = "frostpeak_icewatch", -- 2026-12-25: a second seat of the watch's larger ground
			kind = "dragonspawn",
			plaza = { { 28, -62, 17 } }, -- the snow before the east dragon's plinth
			gate = { 0, -64 }, -- on the way, between its pairs of stone ribs
			door = { 0, -86 }, -- by the main road
			elite = { x = -28, y = -62, r = 15, variant = "elite" }, -- before the west dragon
		},
	},
}

-- Wybrzeże Mgieł, Port Mgieł (swiat.port-mgiel v02): one art file in two Import 3D files at the same origin (the
-- water's level under pier B's axis, 40 studs out from the quay's face), the town on the land north of the quay
-- street, the piers south over the sea. Without the files the generator's placeholder port stands (Logic/CoastGen).
local function port(id: string, model: string, extra: { [string]: any }): Types.Placement
	local p: { [string]: any } = {
		id = id,
		model = model,
		map = "coast",
		role = "landmark",
		at = { x = 0, z = 300 }, -- Data/Areas/coast sites.port
		rot = 0, -- the land (Blender -Y) north, the piers south into the sea
		ground = { y = -1 }, -- the sea's level (Data/Terrain/coast lakeLevel), the quay, decks and land 3 over it
		pads = {},
		clear = 120,
		persistent = false,
		sites = { "port" },
		spots = { "captain", "angler", "overseas", "shipwright", "fishmonger" },
	}
	for k, v in extra do
		p[k] = v
	end
	return p :: any
end

-- the harbour: the quay's face, the promenade, the piers, the buildings on piles, the ships; the fishing places at
-- the end of pier B (with its bench) and on pier C's head (WPISY "Punkty łowienia")
table.insert(
	PLACEMENTS,
	port("port_mists", "world_fog_harbor_01", {
		replacesBuilds = { "PortQuay", "PortPiers", "PortShips" },
		fishing = {
			kind = "fishing_coast_bay",
			deck = 3,
			spots = { { -4, 42, 0, 1 }, { 3, 42, 0, 1 }, { 58, 36, 0, 1 }, { 64, 36, 0, 1 } },
		},
	})
)
-- the town: the land behind the quay levelled to the quay's 3 over the sea (the street, the market, the houses up
-- to the road's way in), the lighthouse's cape and the breakwater
table.insert(
	PLACEMENTS,
	port("port_mists_town", "world_fog_harbor_town_01", {
		replacesBuilds = { "PortHouse_1", "PortHouse_2", "PortHouse_3", "PortHouse_4" },
		pads = {
			{ x = -84, y = -62, rIn = 22, rOut = 30, h = 3, material = "Ground" },
			{ x = -50, y = -62, rIn = 22, rOut = 30, h = 3, material = "Ground" },
			{ x = -16, y = -64, rIn = 22, rOut = 30, h = 3, material = "Ground" },
			{ x = 16, y = -64, rIn = 22, rOut = 30, h = 3, material = "Ground" },
			{ x = 50, y = -62, rIn = 22, rOut = 30, h = 3, material = "Ground" },
			{ x = 80, y = -60, rIn = 20, rOut = 28, h = 3, material = "Ground" },
			{ x = 0, y = -82, rIn = 10, rOut = 14, h = 3, material = "Ground" },
			-- the quay street by the shipyard, between two of the circles above (the shipwright stands there)
			{ x = -64, y = -46, rIn = 7, rOut = 11, h = 3, material = "Ground" },
			-- the same dips under the kerb between the other circles (audit 2026-12-23)
			{ x = -104, y = -50, rIn = 9, rOut = 12, h = 3, material = "Ground" },
			{ x = 0, y = -50, rIn = 9, rOut = 12, h = 3, material = "Ground" },
			{ x = 31, y = -50, rIn = 9, rOut = 12, h = 3, material = "Ground" },
			{ x = 66, y = -50, rIn = 9, rOut = 12, h = 3, material = "Ground" },
			-- v03 (2026-12-24): the street under the Port Gate and its toll lodge (both off the coast road and the
			-- wagon stop's circle: the paving itself climbs the last studs to the road)
			{ x = 0, y = -88, rIn = 7.5, rOut = 10.9, h = 3, material = "Ground" },
			{ x = 17, y = -86, rIn = 6, rOut = 10, h = 3, material = "Ground" },
		},
		-- the walled town's far corners, past the circle round the harbour's origin
		clears = { { 0, 0, 120 }, { -80, -78, 36 }, { 68, -78, 36 } },
	})
)

-- R10 (owner-accepted 100/100): Wybrzeże Mgieł's two hunting grounds (role "camp"), the trappers' camp by the Frozen
-- Lake (role "landmark") and the wyvern crags (role "camp")
table.insert(PLACEMENTS, {
	id = "smuggler_wreck",
	-- 2026-12-23 (owner: no room in the places): enlarged as far as the lighthouse's cape leaves room, 10 studs west;
	-- the Elite lies on the beach between the stern and the cliff, the group before the bow
	scale = 1.15,
	model = "world_smuggler_wreck_01",
	map = "coast",
	role = "camp",
	at = { x = 356, z = 344 }, -- Data/Areas/coast sites.smugglerWreck: the water's level at the bow's break
	rot = 333, -- the beach and its land (Blender -Y) north-east, the cliff east-south-east where the cape begins
	ground = { y = -1 }, -- the sea's level (Data/Terrain/coast lakeLevel), the beach 3 over it
	pads = {
		{ x = 28, y = -36, rIn = 20, rOut = 28, h = 3, material = "Sand" },
		{ x = -12, y = -34, rIn = 18, rOut = 26, h = 3, material = "Sand" },
		-- (2026-12-23) the group's beach
		{ x = 46, y = -35, rIn = 17, rOut = 25, h = 3, material = "Sand" },
		-- the beach falls to the water between the hull's halves: their holds' floors stay over the sand (audit 2026-12-23)
		{ x = 3, y = -15, rIn = 8, rOut = 13, h = 2.1, material = "Sand" },
		{ x = 29, y = -14, rIn = 8, rOut = 13, h = 1.1, material = "Sand" },
		{ x = 21, y = -9, rIn = 8, rOut = 12, h = 0.8, material = "Sand" },
		{ x = 13, y = -4, rIn = 8, rOut = 13, h = 0, material = "Sand" },
		{ x = -12, y = 1, rIn = 11, rOut = 18, h = 0.2, material = "Sand" },
		-- the Elite's, last: level under all of its round of planks, also where the beach falls to the ships (2026-12-25)
		{ x = -19, y = -31, rIn = 18.5, rOut = 25, h = 3, material = "Sand" },
	},
	clear = 100,
	persistent = false,
	replacesBuilds = { "smugglerWreck" },
	sites = { "smugglerWreck", "wreckCliffSouth", "wreckCliffNorth" },
	camp = {
		area = "coast_wreck",
		kind = "smuggler",
		plaza = { { 46, -35, 16 } },
		elite = { x = -19, y = -31, r = 18, variant = "elite" },
		gate = { 30, -48 },
		door = { 30, -62 },
	},
})
table.insert(PLACEMENTS, {
	id = "crab_cove",
	-- 2026-12-23 (owner: no room in the places): enlarged round its water line; the Elite lies on a sandbar in the
	-- sheltered shallows, where the art keeps no rock
	scale = 1.46,
	model = "world_crab_cove_01",
	map = "coast",
	role = "camp",
	at = { x = -440, z = 146 }, -- Data/Areas/coast sites.crabCove: the water's level at the shore line's middle
	rot = 0, -- the gully and the land (Blender -Y) north, the cove open south to the bay
	ground = { y = -1 },
	pads = {
		{ x = -14, y = -30, rIn = 22, rOut = 28, h = 3, material = "Sand" },
		{ x = 22, y = -32, rIn = 20, rOut = 26, h = 3, material = "Sand" },
		{ x = -5, y = -60, rIn = 9, rOut = 13, h = 3, material = "Sand" },
		{ x = -37, y = -22, rIn = 8, rOut = 12, h = 3, material = "Sand" }, -- the crabs' plaza by the west burrow
		-- the shore's fall to the water under the model's own sand (audit 2026-12-23)
		{ x = 14, y = 0, rIn = 6, rOut = 14, h = -0.8, material = "Sand" },
		{ x = -12, y = 0, rIn = 6, rOut = 12, h = 0.8, material = "Sand" },
		{ x = -14, y = -12, rIn = 4, rOut = 9, h = 1, material = "Sand" },
		{ x = -1, y = -10, rIn = 4, rOut = 8, h = 0.3, material = "Sand" },
		{ x = 31, y = -2, rIn = 7, rOut = 12, h = -0.3, material = "Sand" },
		{ x = -29, y = -4, rIn = 6, rOut = 11, h = 0.6, material = "Sand" },
		{ x = 50, y = -6, rIn = 8, rOut = 13, h = 2.8, material = "Sand" },
		{ x = -46, y = -5, rIn = 9, rOut = 15, h = 2.4, material = "Sand" },
		-- the sandbar (2026-12-23) under the Elite's circle; its spits and shoals round it (2026-12-24: a perfect round)
		{ x = -8, y = 18, rIn = 18, rOut = 23, h = 0.8, material = "Sand" },
		{ x = -25, y = 27, rIn = 6, rOut = 13, h = 0.5, material = "Sand" },
		{ x = 8, y = 32, rIn = 5, rOut = 13, h = 0.4, material = "Sand" },
		{ x = 12, y = 9, rIn = 5, rOut = 12, h = 0.6, material = "Sand" },
		{ x = -28, y = 9, rIn = 3, rOut = 9, h = 0.3, material = "Sand" },
		-- the shallows' bed (the art's, 3.4 under the water) out under the stacks and the arch's far leg
		{ x = -41, y = 33, rIn = 7, rOut = 13, h = -3.6, material = "Sand" },
		{ x = -55, y = 44, rIn = 7, rOut = 13, h = -3.6, material = "Sand" },
		{ x = 20, y = 43, rIn = 6, rOut = 12, h = -3.6, material = "Sand" },
		{ x = 37, y = 40, rIn = 7, rOut = 13, h = -3.6, material = "Sand" },
		-- v02 (2026-12-24): the shoal under the old wreck past the sandbar, the sand under the giant clam and the whelk
		{ x = -16, y = 40, rIn = 5, rOut = 11, h = -1.7, material = "Sand" },
		{ x = -5, y = 47, rIn = 6, rOut = 12, h = -1.8, material = "Sand" },
		{ x = 7, y = 54.5, rIn = 6, rOut = 12, h = -1.8, material = "Sand" },
		{ x = -13, y = 39.5, rIn = 3.5, rOut = 6, h = 0.3, material = "Sand" }, -- the wet spit under the rim's weed
		{ x = -3, y = 39.5, rIn = 3.5, rOut = 6, h = 0.3, material = "Sand" },
		{ x = -30.4, y = 14, rIn = 3, rOut = 8, h = 0.3, material = "Sand" },
		{ x = 14.5, y = 27, rIn = 4, rOut = 8, h = 0.2, material = "Sand" },
	},
	clear = 80,
	persistent = false,
	replacesBuilds = { "crabCove" },
	sites = { "crabCove" },
	camp = {
		area = "coast_crabcove",
		kind = "shoreCrab",
		-- the open sand by the west burrow (WPISY's burrow (-41, -21), between plazas A and D), the walk out between
		-- the great empty shell and the driftwood trunk (-18, -48) to the gully's mouth (WPISY's path (-6, -71) .. (0, -46))
		plaza = { { -28.7, -27.4, 12.3 } },
		elite = { x = -8, y = 18, r = 17, variant = "elite" },
		gate = { -12, -44 },
		door = { -8, -56 },
	},
})
table.insert(PLACEMENTS, {
	id = "trapper_camp",
	model = "world_trapper_camp_01",
	map = "frostpeak",
	role = "landmark",
	at = { x = 126, z = 516 }, -- Data/Areas/frostpeak sites.trapperLodge: the Frozen Lake's north shore at the ice
	rot = 0, -- the land (Blender -Y) north towards the patrol road, the holes south on the ice
	ground = { y = 22 }, -- the lake's ice (Data/Terrain/frostpeak ICE_Y), the land 2 over it
	pads = {
		{ x = -18, y = -30, rIn = 25, rOut = 30, h = 2, material = "Snow" },
		{ x = 28, y = -28, rIn = 23, rOut = 28, h = 2, material = "Snow" },
		{ x = -50, y = -22, rIn = 14, rOut = 19, h = 2, material = "Snow" },
		-- v02: the shore between them too: the common fire and the arch, the fur yard, the fish rack
		{ x = 1, y = -15, rIn = 11, rOut = 15, h = 2, material = "Snow" },
		{ x = -15, y = -12, rIn = 7.5, rOut = 12, h = 2, material = "Snow" },
		{ x = -38, y = -15, rIn = 11, rOut = 15, h = 2, material = "Snow" },
		{ x = 13, y = -13, rIn = 9, rOut = 13, h = 2, material = "Snow" },
		-- and the lane down from the road's side through the snow bank
		{ x = 11, y = -44, rIn = 6, rOut = 12, h = 2, material = "Snow" },
	},
	clear = 76,
	persistent = false,
	sites = { "trapperLodge" },
	fishing = {
		kind = "fishing_frostpeak",
		deck = 0,
		hole = 1.3,
		spots = { { -21.2, 13.5, -0.8, 2.5 }, { 2, 22.4, 0, 2.6 }, { 21.1, 11.6, 0.9, 2.4 }, { 36.5, 27.9, 1.5, 2.1 } },
	},
})
table.insert(PLACEMENTS, {
	id = "wyvern_crags",
	-- 2026-12-23 (owner: no room in the places): enlarged, and moved off the lair road and the spire east of it (another
	-- gave way, Data/Terrain/ashen); the area's
	-- Elite II (Data/Areas/ashen ashen_bonenest) lies before the crags' foot, the wyverns' packs beside it
	scale = 1.33,
	-- two hollows among the columns a jump does not lead out of at this size (world_audit TRAP)
	fill = {
		{ kind = "box", x = { -27, -24 }, y = { 3, 6 }, z = { 0, 4 } },
		{ kind = "box", x = { 24, 27 }, y = { 3, 6 }, z = { 5, 9 } },
	},
	model = "world_wyvern_crags_01",
	map = "ashen",
	role = "camp",
	at = { x = 362, z = -515 }, -- Data/Areas/ashen sites.wyvernCrags: the ash plaza at the crags' foot
	rot = 300, -- the plaza and the way in (Blender -Y) east-north-east towards the lair road's bend
	ground = {
		samples = { { 8, -40 }, { -30, -33 }, { 40, -30 }, { 8, -56 }, { 0, 16 }, { -40, 20 }, { 40, 20 } },
		sink = 0, -- (2026-12-24: 0.7 buried the lava, the embers and the ash round the camp)
	},
	pads = {}, -- (on its flat, Data/Terrain/ashen; v02: no low heap of the art left on the plaza to bank up against)
	clear = 92,
	persistent = false,
	replacesBuilds = {},
	sites = { "wyvernCrags" },
	camp = {
		area = "ashen_crags",
		kind = "wyvern",
		plaza = { { 29, -40.5, 14 } },
		elite = { x = -4, y = -40.8, r = 18.4, variant = "elite2" },
		gate = { 20, -58 },
		door = { 16, -72 },
	},
})

-- R11 (owner-accepted 100/100): Wybrzeże Mgieł's lighthouse on the cape (role "landmark"), the mammoth graveyard on
-- Frostpeak's tundra, the desert tombs and the lava forge in Ashen (role "camp")
table.insert(PLACEMENTS, {
	id = "cape_lighthouse",
	model = "world_cape_lighthouse_01",
	map = "coast",
	role = "landmark",
	at = { x = 500, z = 434 }, -- Data/Areas/coast sites.lighthouse: the middle of the cape's table
	rot = 12, -- the land end (Blender -Y) north to the cape path's end, the tower and the tip south over the sea
	ground = { y = 12 }, -- the terrain's rock table (Data/Terrain/coast: the cape's plateau)
	-- the sea bed raised to the feet of the three stacks off the tip (audit 2026-12-23); v02 (2026-12-25): the model has no
	-- turf of its own, the plateau is this terrain (Geo.relief), so no pads over its edges any more
	pads = {
		{ x = 24, y = 72, rIn = 5, rOut = 13, h = -14, material = "Rock" },
		{ x = -22, y = 66, rIn = 5, rOut = 13, h = -14, material = "Rock" },
		{ x = 32, y = 62, rIn = 5, rOut = 13, h = -15, material = "Rock" },
	},
	clear = 100,
	persistent = false,
	replacesBuilds = { "Lighthouse" },
	sites = { "lighthouse" },
	-- the jetty's head (WPISY: deck -10.75 under the table, 1.25 over the sea), the buoys out over the water
	fishing = {
		kind = "fishing_coast_deep",
		deck = -10.75,
		spots = { { 68, 1.5, 0, 1 }, { 70, -1.5, 1, 0 } },
	},
})
table.insert(PLACEMENTS, {
	id = "mammoth_graveyard",
	-- 2026-12-23 (owner: no room in the places): twice the art's size, the mammoths between the great skull's tusks, the
	-- tusk hunters' Elite II in the open snow behind the right tusk
	scale = 2,
	-- hollows between the ring's mounds and bones a jump does not lead out of at this size (world_audit TRAP): filled up
	fill = {
		{ kind = "box", x = { -28.4, -24.9 }, y = { 49.6, 52.4 }, z = { 0, 6.5 } },
		{ kind = "box", x = { 34.4, 37.2 }, y = { -30.2, -27.5 }, z = { 0, 3.4 } },
		{ kind = "box", x = { 18.6, 20.6 }, y = { 33.6, 36 }, z = { 0, 4.2 } },
		{ kind = "box", x = { 20.4, 22 }, y = { 35.6, 38.2 }, z = { 0, 4.6 } },
	},
	model = "world_mammoth_graveyard_01",
	map = "frostpeak",
	role = "camp",
	at = { x = 112, z = -491 }, -- Data/Areas/frostpeak sites.mammothGraveyard: the hollow's middle
	rot = 270, -- the tusk gate (Blender -Y) east to the tundra road, Gunnar (262, -488) between them
	ground = {
		samples = { { 0, -30 }, { -40, -20 }, { 40, -20 }, { 0, 0 }, { -30, 30 }, { 30, 30 }, { 0, -50 } },
		sink = -0.1, -- (2026-12-24: the gate's snow at 0 lies over the ground, not level with it)
	},
	pads = {
		{ x = 0, y = 0, rIn = 56, rOut = 64, h = -0.1, material = "Snow" },
		-- a drift over the slab by the tusk's tip: the way from the plaza to the Elite II's ground runs over it
		{ x = 25.8, y = -5.4, rIn = 3, rOut = 7, h = 1.2, material = "Snow" },
	},
	clear = 80,
	persistent = false,
	replacesBuilds = { "mammothGraveyard", "TuskArch" },
	sites = { "mammothGraveyard" },
	camp = {
		area = "frostpeak_pass", -- 2026-12-25: a second seat of the giants' larger ground
		kind = "iceMammoth",
		plaza = { { 0.4, -10.6, 12 } }, -- between the great skull's tusks
		gate = { 5, -50 }, -- (past the calf's skull in the gate's middle)
		door = { 5, -66 },
		elite = { x = 25, y = 17, r = 10.5, variant = "elite2" },
	},
})
table.insert(PLACEMENTS, {
	id = "desert_tombs",
	-- 2026-12-23 (owner: no room in the places): enlarged, and moved off the dunes' road and the rock tombs; the area's Elite
	-- II (Data/Areas/ashen ashen_sunkengrave) lies on the open ground north of the avenue
	scale = 1.48,
	model = "world_desert_tombs_01",
	-- 2026-12-25: on the Wastes' land Kraina Żaru (Data/Lands/emberlands)
	map = "ashen",
	land = "emberlands",
	role = "camp",
	world = { x = 3326, z = -1630 }, -- its sites.greatTombs: the forecourt's middle
	rot = 0, -- the avenue's mouth (Blender -Y) north to the tomb road, the great tomb south
	ground = {
		samples = { { 0, 0 }, { -40, -30 }, { 40, -30 }, { 0, -80 }, { -40, 30 }, { 40, 30 }, { 0, 50 } },
		sink = -0.12, -- (its floors 0.3 up in the art: 0.4 over the sand)
	},
	-- v02 (2026-12-26): everything stands on the ground: no sunken avenue, no hole. One level bed of sand, then the dunes
	-- that swallow the place: over the buried tomb, round the crag's back, behind the side tombs and the third king, against
	-- the way's low walls (all outside the free circles)
	pads = {
		{ x = 0, y = 2, rIn = 68, rOut = 77, h = 0, material = "Sand", keep = true },
		{ x = -57, y = -39, rIn = 5, rOut = 17, h = 5.6, material = "Sand" },
		{ x = -60.5, y = -52, rIn = 2.5, rOut = 11, h = 3.4, material = "Sand" },
		{ x = -40.5, y = -37.5, rIn = 2, rOut = 10, h = 3, material = "Sand" },
		{ x = 0, y = 76, rIn = 7, rOut = 22, h = 7, material = "Sand" },
		{ x = -45, y = 60, rIn = 4, rOut = 18, h = 5.5, material = "Sand" },
		{ x = 43, y = 61, rIn = 4, rOut = 18, h = 5, material = "Sand" },
		{ x = -66, y = 37, rIn = 4, rOut = 14, h = 4.5, material = "Sand" },
		{ x = 66, y = 33, rIn = 4, rOut = 13, h = 4, material = "Sand" },
		{ x = 80, y = -20.3, rIn = 4, rOut = 14, h = 6, material = "Sand" },
		{ x = -40.5, y = 21, rIn = 2.5, rOut = 9, h = 5, material = "Sand" },
		{ x = 42, y = 24, rIn = 3, rOut = 9, h = 5, material = "Sand" },
		{ x = -30, y = -7, rIn = 2, rOut = 8.5, h = 2.6, material = "Sand" },
		{ x = -18.5, y = -60, rIn = 2, rOut = 8, h = 2, material = "Sand" },
		{ x = 18.5, y = -51, rIn = 2, rOut = 8, h = 2, material = "Sand" },
		{ x = 25, y = -76, rIn = 2.5, rOut = 10, h = 3, material = "Sand" },
	},
	clear = 90,
	persistent = false,
	sites = { "greatTombs" },
	camp = {
		area = "ashen_tombs",
		kind = "desertMummy",
		plaza = { { 0, 0, 13.4 } }, -- the forecourt before the great tomb's steps
		elite = { x = 46.5, y = -20.3, r = 16, variant = "elite2" },
		gate = { 0, -40 }, -- down the way between the sentinels
		door = { 0, -80 }, -- before the pylons
	},
})
table.insert(PLACEMENTS, {
	id = "lava_forge",
	-- 2026-12-23 (owner: no room in the places): enlarged round its bridge, which stays on the Fire Vein; the Elite stands on
	-- the iron casting floor east of the road (model v02). The area's Elite II keeps its own hideout: the road through the
	-- yard runs too near
	scale = 1.22,
	model = "world_lava_forge_01",
	map = "ashen",
	role = "camp",
	at = { x = -55.8, z = 302.6 }, -- Data/Areas/ashen sites.lavaBridge: the courtyard's middle
	rot = 191, -- the courtyard and its road (Blender -Y) south to the ruins, the channel on the Fire Vein, the hall north
	ground = {
		samples = { { 0, -12 }, { -40, -20 }, { 40, -20 }, { 0, -50 }, { 0, 50 }, { -40, 45 }, { 40, 45 } },
		sink = -0.05, -- (its slabs 0.2 .. 0.35 up, their joints 0.08: 2026-12-24, 0.3 buried the paving)
	},
	pads = {}, -- the terrain's flat (Data/Terrain/ashen; a pad would fill the river past the channel's ends)
	-- the channel's strip (WPISY x -67 .. 62.5, y 10.4 .. 25.6): the terrain open down to its bed, the model's lava
	holes = { { x = -2, y = 18, rx = 65, ry = 7.6, depth = 4.6, rect = true } },
	clear = 96,
	persistent = false,
	replacesBuilds = { "Bridge_1_stone", "ImpChimney_4" },
	throughRoad = 9,
	sites = { "lavaBridge" },
	camp = {
		area = "ashen_golemfields",
		kind = "fireGolem",
		plaza = { { -2, -14, 20.2 } }, -- the courtyard round the bronze ring
		elite = { x = 26, y = -38.5, r = 14.8, variant = "elite" },
		gate = { 0, -40 },
		door = { 0, -78 }, -- outside the gate's pylons
	},
})

-- R12 (owner-accepted 100/100): the Giants' Statues on Szlak Olbrzymów's top (role "pass"), the Burnt Ruins in
-- Ashen (role "camp") and the Misty Crossroads in Duskwood (role "landmark").
table.insert(PLACEMENTS, {
	id = "giant_statues",
	-- 2026-12-23 (owner: the places are too small for a fight): enlarged with the pass's top (its points 10 and 12, hollow
	-- and level: Data/WorldWays, Data/Terrain/Passes), the frost giant and the yetis on a summit plaza 24 round
	scale = 1.42,
	-- a slot beside the stair's top a jump does not lead out of at this size (world_audit TRAP): filled up
	fill = { { kind = "box", x = { -10.4, -7.8 }, y = { -52, -48.4 }, z = { -9, -1.4 } } },
	model = "world_giant_statues_01",
	map = "frostpeak",
	role = "pass",
	-- the road's middle between the giants at point 11 (80 over the sea, the summit plate's top), +y along the way
	-- towards the Frost Peaks (Data/WorldWays: point 11 on the line 10 -> 12, the giants straight along it)
	way = { id = "szlak_olbrzymow", at = { 11, 0 } },
	ground = { samples = { { 0, 0 }, { -4, 0 }, { 4, 0 } }, sink = 0.2 },
	-- the snow level with the plate's top (its sloping sides buried; the pass's floor is level there already,
	-- Data/Terrain/Passes `levels`)
	pads = {
		{ x = 0, y = 14, rIn = 50, rOut = 58, h = -0.2, material = "Snow" },
		{ x = -44, y = -22, rIn = 20, rOut = 26, h = -0.2, material = "Snow" },
		{ x = 44, y = -22, rIn = 20, rOut = 26, h = -0.2, material = "Snow" },
		{ x = -44, y = 46, rIn = 22, rOut = 28, h = -0.2, material = "Snow" },
		{ x = 44, y = 46, rIn = 22, rOut = 28, h = -0.2, material = "Snow" },
		-- a drift in the nook behind the fallen giant's torso (8 deep, no way out for who climbed over it)
		{ x = -39.5, y = 17.5, rIn = 4, rOut = 7, h = 2.5, material = "Snow" },
	},
	-- the stair's flight (12 steps from -8.4) and the cleft under the bridge (its snowy floor at -16.5; a bank of snow
	-- up its +x end: whoever falls off the bridge walks out)
	holes = {
		{ x = 0, y = -59, rx = 11, ry = 11, depth = 8.8, rect = true } :: Types.Hole,
		{ x = 0, y = -43, rx = 18, ry = 5, depth = 16.8, rect = true, bank = 12 } :: Types.Hole,
	},
	persistent = false,
	-- the road between the plinths (x -8..8), the robes and the torsos over it; the bridge's deck and the stair's
	-- wedge are its floor
	gate = { width = 14, height = 30 },
	deck = 0.1,
})

table.insert(PLACEMENTS, {
	id = "burnt_ruins",
	-- 2026-12-23 (owner: no room in the places): enlarged, and moved 36 studs west so its walls keep off the alley of
	-- chimneys; the imps before the gate's street, the Elite in the market east of the fountain
	scale = 1.7,
	model = "world_burnt_ruins_01",
	map = "ashen",
	role = "camp",
	at = { x = -36, z = 605 }, -- Data/Areas/ashen sites.ruinsSquare: the market's middle (the dry fountain)
	rot = 11, -- the gate (Blender -Y) south-south-west down the road from the lava forge's bridge
	ground = {
		samples = { { 0, 0 }, { -45, -40 }, { 45, -40 }, { -45, 40 }, { 45, 40 }, { 0, -70 } },
		sink = 0, -- (the cobbles lie 0.1 up: 2026-12-24, 0.2 buried them)
	},
	-- the terrain's flat (Data/Terrain/ashen; a pad would reach into the chimney alley's circle east of the walls)
	-- the feet of three heaps of rubble past the paving's edge (2026-12-24)
	pads = {
		{ x = 53.5, y = 25, rIn = 4, rOut = 9, h = 0.4, material = "Ground" },
		{ x = 23.4, y = -47.5, rIn = 3, rOut = 7, h = 0.05, material = "Ground" },
	},
	-- the dry moat before the south wall (its straight part and its round ends; the model's own banks and floor)
	holes = {
		{ x = 0, y = -58, rx = 60, ry = 5.6, depth = 3.7, rect = true } :: Types.Hole,
		{ x = -60, y = -58, rx = 5.6, ry = 5.6, depth = 3.7, edge = 0.3 } :: Types.Hole,
		{ x = 60, y = -58, rx = 5.6, ry = 5.6, depth = 3.7, edge = 0.3 } :: Types.Hole,
	},
	clear = 82,
	persistent = false,
	-- Logic/AshenGen/Ruins: the gate, the square with its fountain, the two houses under the walls; Details: the
	-- child's cart (it would stand in the model's collapsed stall)
	replacesBuilds = {
		"ruinsGate",
		"ruinsSquare",
		"BurntHouse_1",
		"BurntHouse_2",
		"BurntHouse_3",
		"BurntHouse_4",
		"BurntHouse_5",
		"BurntHouse_7",
		"BurntHouse_8",
		"Detail_ChildCart",
	},
	throughRoad = 9,
	deck = 0.5, -- the paving over the terrain: the bridge, the street, the market, the moat's apron
	sites = { "ruinsGate", "ruinsSquare" },
	camp = {
		-- 2026-12-25: a second seat of the Golem Fields' one large ground (the ruins' own before)
		area = "ashen_golemfields",
		kind = "fireImp",
		plaza = { { 0, -23, 14.5 } }, -- the street's mouth into the market
		elite = { x = 25.9, y = -1.8, r = 11, variant = "elite" }, -- the market's east side
		gate = { 0, -50 },
		door = { 0, -70 },
	},
})

table.insert(PLACEMENTS, {
	id = "misty_crossroads",
	model = "world_misty_crossroads_01",
	map = "duskwood",
	role = "landmark",
	at = { x = 364, z = -30 }, -- the roads' junction (Data/Areas/duskwood): the totem's foot
	rot = 180, -- Blender +Y north: the village road out of its north mouth, the main road west and east
	ground = { samples = { { 0, 0 }, { 0, -40 }, { -40, 0 }, { 40, 0 }, { 0, 40 } }, sink = 0.2 },
	-- the terrain 0.3 under the bowl's plaza (its bank, terrace and mound over it are collision: `deck`); out to the
	-- bowl's edge, short of the Black Stream's banks north of it
	pads = {
		{ x = 0, y = 0, rIn = 62, rOut = 70, h = -0.3, material = "Ground" },
		-- the main road's two mouths out of the bowl (2026-12-24)
		{ x = -64, y = -10, rIn = 11, rOut = 25, h = -0.3, material = "Ground" },
		{ x = 63, y = -15, rIn = 10, rOut = 24, h = -0.3, material = "Ground" }, -- (its rise to the road a slope, no lip)
		-- the village road's mouth and the old trail's (the ground stood 0.7 under the one, 4 over the other)
		{ x = 17, y = 67, rIn = 8, rOut = 17, h = -0.3, material = "Ground" },
		{ x = -21, y = -65, rIn = 6, rOut = 20, h = -0.3, material = "Ground" },
		{ x = -56, y = 46, rIn = 4, rOut = 9, h = 0.4, material = "Ground" }, -- a spruce's foot
		{ x = 60, y = 40, rIn = 6, rOut = 11, h = 1.3, material = "Ground" }, -- the way down from the stone ring to the yard
	},
	clear = 72,
	-- 2026-12-24 (owner: every place the seat of its monsters): the roads fill the bowl, so its monsters' seat is the
	-- cult's yard on the levelled ground behind the stone ring's terrace (Data/Terrain/duskwood flats; v02 of the model:
	-- its hooded watchers, the heap of stolen lanterns, the elder's seat, the caravan's wreck; the tents and the ritual
	-- ring Logic/DuskwoodGen/Crossroads SCENES): open to the main road south of it, its narrow way down from the ring
	clears = {
		{ 0, 0, 72 },
		{ 108, 34, 30 },
		{ 80, 76, 23 },
		{ 114, 0, 14 },
		{ 77, 3, 12 }, -- the wreck
		{ 137, 35, 14 }, -- the heap and the watchers either side of it
		{ 126, 62, 11 }, -- the broken watcher, its upper half
		{ 113, 66, 7 },
		{ 90, 99, 11 }, -- the throne behind the Elite, the watchers round it
		{ 103, 88, 10 },
		{ 72, 97, 13 },
		{ 57, 75, 13 },
		{ 95.5, 3.6, 5 }, -- the two watchers at the way in
		{ 133, 5.6, 5 },
		{ 153, 37, 13 }, -- the firs behind the heap
		{ -22, -73, 8 }, -- the old trail's mouth
	},
	-- its yard's own circles in the area's `avoid` (Data/Areas/duskwood): the floors with the watchers, the heap and the
	-- throne round them, the wreck, each 8 studs (a group's own radius) wider than what stands there
	keep = { { 108, 34, 46 }, { 80, 76, 36 }, { 77, 3, 18 } },
	persistent = false,
	-- Logic/DuskwoodGen/Crossroads: the way shrine and the crooked signpost (the gallows went with its site)
	replacesBuilds = { "wayShrine", "CrookedSign" },
	sites = { "wayShrine" },
	spots = { "jorund", "warden" },
	throughRoads = { 1, 4 },
	deck = 3.5,
	camp = {
		-- 2026-12-25: a second seat of the cultists' one large ground (the crossroads' own before)
		area = "duskwood_cultvillage",
		kind = "darkCultist",
		plaza = { { 108, 34, 26 } },
		gate = { 114, 4 },
		door = { 116, -8 },
		elite = { x = 80, y = 76, r = 19, variant = "elite" },
	},
})

-- R13 (owner-accepted 100/100): the Old Quarry (Meadows, role "camp"), the Cave Cliff at the Wolf Den (Duskwood, role
-- "camp"), the Meadow Farm and the Merchants' Waystation (Meadows, role "landmark").
table.insert(PLACEMENTS, {
	id = "old_quarry",
	model = "world_old_quarry_01",
	map = "meadows",
	role = "camp",
	-- the mouth's floor: the horseshoe's middle (Blender (0, 8)) on the pit's middle (site quarry), open west
	at = { x = 552, z = -120 },
	rot = 90,
	-- on the pit's floor (Data/Terrain/meadows quarry: -12.5 under the whole model, no noise)
	ground = { samples = { { 0, 0 }, { 0, -30 }, { -20, 10 }, { 20, 10 }, { 0, 25 } }, sink = -0.12 }, -- (its turf at 0: over the ground, 2026-12-24)
	-- the terrain is shaped for it (the pit's floor, the rim's ground, the hill behind; Data/Terrain/meadows)
	pads = {},
	clear = 90, -- (v03: out to the foreman's seat, Blender (-65, -50))
	keep = { { -50, -50, 39 } }, -- round the foreman's court (Data/Areas/meadows `avoid`)
	persistent = false,
	-- Logic/MeadowsGen/Quarry: the scaffolds, rails, heaps, lanterns, the winch and the three tunnels (v03: the model's adit
	-- and the kobolds' doors at both its shoulders)
	replacesBuilds = {
		"QuarryTunnel_1",
		"QuarryTunnel_2",
		"QuarryTunnel_3",
		"QuarryScaffold_1",
		"QuarryScaffold_2",
		"QuarryScaffold_3",
		"QuarryScaffold_4",
		"QuarryRails_1",
		"QuarryRails_2",
		"OreHeap_1",
		"OreHeap_2",
		"OreHeap_3",
		"OreHeap_4",
		"OreHeap_5",
		"KoboldLamp_1",
		"KoboldLamp_2",
		"KoboldLamp_3",
		"KoboldLamp_4",
		"KoboldLamp_5",
		"QuarryWinch",
	},
	sites = { "quarry" },
	camp = {
		area = "meadows_diggings",
		kind = "koboldMiner",
		plaza = { { 1, -10, 19 } }, -- the floor's open middle (Data/MeadowsGrounds: the kobolds' camp group)
		gate = { 0, -30 }, -- between the horseshoe's ends
		door = { -1, -66 }, -- on the model's road, at the ramp's foot (Data/Terrain/meadows ramps)
		-- (2026-12-23: not enlarged, its pit is cut to the model: Data/Terrain/meadows quarry; the Elite left of the way in, in v03
		-- the foreman's court)
		elite = { x = -34, y = -49, r = 20.5, variant = "elite" },
	},
})

table.insert(PLACEMENTS, {
	id = "cave_cliff",
	model = "world_cave_cliff_01",
	map = "duskwood",
	role = "camp",
	-- the Wolf Den's cave entry (Data/Areas/duskwood caves): the mouth's floor on the cliff's line, its passage north
	at = { x = -420, z = -745 },
	rot = 180,
	-- the courtyard's flat (Data/Terrain/duskwood: the mouth's level)
	ground = { samples = { { 0, -10 }, { -20, -40 }, { 20, -40 }, { 0, -60 } }, sink = -0.05 },
	pads = {},
	clear = 88, -- out to its wings' buttresses
	persistent = false,
	-- Logic/DuskwoodGen/Thicket: the den's dead oak, banks and root arch over the mouth
	replacesBuilds = { "WolfDen" },
	-- the road from the thicket ends in its courtyard (Data/Areas/duskwood roads, the Wolf Den's)
	throughRoad = 7,
	sites = { "wolfDen" },
	camp = {
		area = "duskwood_werethicket",
		kind = "werewolf",
		-- 2026-12-23 (owner: no room in the places): the model keeps the art's size (its mouth holds the den's walk-in
		-- passage, 18 wide whatever the model: Data/CaveTunnels), the pack east of the road, the Elite's circle west of it
		plaza = { { 18, -30, 16 } }, -- v02: off the lower jaw's fangs
		gate = { 0, -62 },
		door = { 0, -80 },
		elite = { x = -14, y = -45, r = 18, variant = "elite" },
	},
})

table.insert(PLACEMENTS, {
	id = "meadow_farm",
	model = "world_meadow_farm_01",
	map = "meadows",
	role = "landmark",
	at = { x = -652, z = -196 }, -- the farm's yard (site farm); v02 (2026-12-25): farmhouse, dovecote, red barn
	rot = 180, -- its path (Blender -Y) south towards the merchant road
	ground = {
		samples = { { 0, -50 }, { -45, -45 }, { 45, -45 }, { 0, 0 }, { -45, 35 }, { 45, 45 } },
		sink = 0.3,
	},
	-- the fields' and the orchard's corners level with the yard (the site's flat: r 66, Data/Terrain/meadows); bare earth
	-- well inside the v02 model's skins of trodden and ploughed ground, so that no blade of grass grows through them
	pads = {
		{ x = 0, y = 0, rIn = 84, rOut = 96, h = 0, material = "Grass" },
		{ x = 4, y = -3, rIn = 14, rOut = 16, h = 0, material = "Ground" }, -- the yard
		{ x = 28, y = -41, rIn = 8, rOut = 10, h = 0, material = "Ground" }, -- the wheat
		{ x = 44, y = -41, rIn = 9, rOut = 11, h = 0, material = "Ground" },
		{ x = -46.5, y = 34.5, rIn = 7.5, rOut = 9.5, h = 0, material = "Ground" }, -- the raided turnips
	},
	clear = 90,
	persistent = false,
	-- Logic/MeadowsGen/Homes farm(): the house, the barn, the yard; Dressing: the torn wattle by the old plot
	-- (no tree in its fields: the fences' corners reach ~88 from the yard)
	replacesBuilds = { "Farmhouse", "Barn", "Farmyard", "TornWattle" },
	sites = { "farm" },
	spots = { "farmer" },
})

table.insert(PLACEMENTS, {
	id = "merchant_waystation",
	model = "world_merchant_waystation_01",
	map = "meadows",
	role = "landmark",
	-- by the merchant road between (130, 250) and (220, 320): the yard's middle (site waystation), the kerb along the
	-- road, the respawn point (120, 300) in the yard south of the campfire
	at = { x = 111, z = 311 },
	rot = 322,
	ground = { samples = { { 0, 0 }, { -30, 38 }, { 30, -27 }, { 36, 34 }, { -45, -17 } }, sink = 0 }, -- (v02: its packed earth, 0.12 up, lies over the lawn)
	-- the site's flat (Data/Terrain/meadows); the north-west corner's trees level with the yard
	pads = { { x = -45, y = 40, rIn = 24, rOut = 34, h = 0, material = "Grass" } },
	clear = 88, -- out to its corners (the inn's and the paddock's, ~86 from the yard's middle)
	persistent = false,
	sites = { "waystation" },
})

-- 2026-12-23: wired before the owner's rating (`prepared`, docs/zespol/swiat/PRZYGOTOWANE.md): each model's
-- geometry and placement between its own marks, one commit each, so any of them can be dropped alone.

-- prepared: wiszacy-most
GEO.world_hanging_bridge_01 = require("@self/Models/world_hanging_bridge_01") :: any
-- the Hanging Bridge over Wiszący Most's chasm (PLAN §1 pass 5): its origin where the way crosses the stream, +Y along
-- the way to Ashen, z 0 the deck's ends (Data/Terrain/Passes `bridge`, the same arc); the pinnacle half-way is reached
-- through the opening of its own east rail
table.insert(PLACEMENTS, {
	id = "hanging_bridge",
	model = "world_hanging_bridge_01",
	map = "duskwood",
	role = "pass",
	way = { id = "wiszacy_most", river = true },
	-- the terraces before both ends (the pass's hollow there: level across it)
	ground = { samples = { { 0, -44 }, { 0, 44 } }, sink = -0.1 }, -- (its end planks over the ground)
	pads = {},
	persistent = false,
	walk = 7,
	deck = 0.1,
	replaces = {
		folder = "Pass_wiszacy_most",
		names = { "BridgePlank", "BridgeTimber", "BridgeRope", "BridgePier", "BridgeRail" },
	},
})
-- (end wiszacy-most)

-- prepared: wies-mlynska
GEO.world_mill_village_01 = require("@self/Models/world_mill_village_01") :: any
-- the Mill Village on the land Dolina Młyńska (Data/Lands millvale; PLAN §1): its road and timber bridge are the
-- land's own, the river's water 3.9 under the origin. Logic/LandGen keeps the trees off it (`clear`)
table.insert(PLACEMENTS, {
	id = "mill_village",
	model = "world_mill_village_01",
	map = "meadows",
	land = "millvale",
	role = "landmark",
	world = { x = -360, z = 1142 },
	rot = 45,
	ground = { y = 3.9 },
	-- the green, the yards and the mill's side levelled in the ground's own materials (the road stays a road)
	pads = {
		{ x = -46, y = 14, rIn = 18, rOut = 26, h = 0, material = "Grass", keep = true },
		{ x = -24, y = -22, rIn = 24, rOut = 32, h = 0, material = "Grass", keep = true },
		{ x = -51, y = -24, rIn = 15, rOut = 18.5, h = 0, material = "Grass", keep = true },
		{ x = -60, y = -8, rIn = 9, rOut = 14, h = 0, material = "Grass", keep = true },
		{ x = 32, y = -8, rIn = 26, rOut = 34, h = 0, material = "Grass", keep = true },
		{ x = 56, y = -28, rIn = 14, rOut = 22, h = 0, material = "Grass", keep = true },
		{ x = 58, y = 14, rIn = 14, rOut = 20, h = 0, material = "Grass", keep = true },
		{ x = 30, y = 26, rIn = 12, rOut = 16, h = 0, material = "Grass", keep = true },
		{ x = 5, y = -52, rIn = 14, rOut = 20, h = 0, material = "Grass", keep = true },
		-- v02: trodden earth under the model's paving and paths (no grass grows through the stones)
		{ x = 18.5, y = -15, rIn = 14, rOut = 17, h = 0, material = "Ground" },
		{ x = 27.5, y = -31, rIn = 5.5, rOut = 8.5, h = 0, material = "Ground" },
		{ x = 35, y = 9.2, rIn = 9, rOut = 12, h = 0, material = "Ground" },
		{ x = 27, y = 9.2, rIn = 6, rOut = 9, h = 0, material = "Ground" },
		{ x = 44, y = 9.2, rIn = 5, rOut = 8, h = 0, material = "Ground" },
		{ x = -40, y = 15.6, rIn = 6, rOut = 9, h = 0, material = "Ground" },
		{ x = -51, y = 15.6, rIn = 5.5, rOut = 8.5, h = 0, material = "Ground" },
		{ x = -29, y = 15.6, rIn = 6, rOut = 9, h = 0, material = "Ground" },
		{ x = -14, y = 14.6, rIn = 4, rOut = 7, h = 0, material = "Ground" },
		{ x = -3, y = -10, rIn = 4, rOut = 7, h = 0, material = "Ground" },
		{ x = -8, y = -17, rIn = 3, rOut = 6, h = 0, material = "Ground" },
		{ x = 8, y = -32, rIn = 3, rOut = 6, h = 0, material = "Ground" },
		{ x = 0, y = -34.5, rIn = 2.5, rOut = 5.5, h = 0, material = "Ground" },
		{ x = -10, y = -38, rIn = 2.5, rOut = 5.5, h = 0, material = "Ground" },
		{ x = 43, y = -29.5, rIn = 2.5, rOut = 5.5, h = 0, material = "Ground" },
		{ x = 47.4, y = -37, rIn = 2.5, rOut = 5.5, h = 0, material = "Ground" },
		{ x = 50.5, y = -0.8, rIn = 2.5, rOut = 5.5, h = 0, material = "Ground" },
		{ x = 39.6, y = 26, rIn = 2.5, rOut = 5.5, h = 0, material = "Ground" },
		{ x = 43, y = 33.5, rIn = 2.5, rOut = 5.5, h = 0, material = "Ground" },
		{ x = -46.4, y = 2, rIn = 2.5, rOut = 5.5, h = 0, material = "Ground" },
		{ x = -45, y = -12, rIn = 2.5, rOut = 5.5, h = 0, material = "Ground" },
		{ x = -42, y = -26, rIn = 3, rOut = 6, h = 0, material = "Ground" },
		{ x = 3, y = 14, rIn = 5, rOut = 8, h = 0, material = "Ground" },
		-- the bank behind the mill, its wing, the round cottage and the jetty's wall: it falls 1 to 2.6 there
		{ x = -28, y = 34, rIn = 10, rOut = 13, h = 0, material = "Grass", keep = true },
		{ x = -64, y = 32, rIn = 8, rOut = 12, h = 0, material = "Grass", keep = true },
		{ x = 46, y = 31, rIn = 8, rOut = 11, h = 0, material = "Grass", keep = true },
		{ x = 58, y = 32, rIn = 6, rOut = 9, h = 0, material = "Grass", keep = true },
		{ x = 14, y = 32, rIn = 6, rOut = 9, h = 0, material = "Grass", keep = true },
		{ x = 26, y = 33, rIn = 8, rOut = 11, h = 0, material = "Grass", keep = true },
	},
	clear = 84,
	-- the village road, from the crossroads over the green to the bridge; the Mill Road's and the fisher's road's ends
	-- at the crossroads only touch the levelled ground's outer rings
	throughRoads = { 1, 5, 8 },
	persistent = false,
	replacesBuilds = {
		"VillageGreen",
		"VillageCottage_1",
		"VillageCottage_2",
		"VillageCottage_3",
		"VillageCottage_4",
		"VillageCottage_5",
		"VillageCottage_6",
		"VillageCottage_7",
		"Watermill",
		"MillWheel",
	},
	sites = { "village", "mill" },
})
-- (end wies-mlynska)

-- prepared: kryjowka-przemytnikow
GEO.world_smuggler_den_01 = require("@self/Models/world_smuggler_den_01") :: any
-- the smugglers' den in Ścieżka Przemytników's hall (PLAN §1 pass 2): its origin the hall's middle on the floor, its
-- front to the Meadows' mouth, the lagoon the hall's own dock (Data/Terrain/Tunnels)
table.insert(PLACEMENTS, {
	id = "smuggler_den",
	model = "world_smuggler_den_01",
	map = "meadows",
	role = "hall",
	tunnel = "sciezka_przemytnikow",
	world = { x = 690, z = -762 },
	rot = 227,
	ground = { y = 9 },
	pads = {},
	persistent = false,
	walk = 8,
})
-- (end kryjowka-przemytnikow)

-- prepared: stara-sztolnia
GEO.world_old_adit_01 = require("@self/Models/world_old_adit_01") :: any
-- the winch hall half-way through Stara Sztolnia (PLAN §1): its origin the hall's middle on the floor, +Y to the Ashen
-- mouth; its shaft is cut by the tunnel's own writer (Data/Terrain/Tunnels Hall.shafts), only while the model stands
table.insert(PLACEMENTS, {
	id = "old_adit",
	model = "world_old_adit_01",
	map = "meadows",
	role = "hall",
	tunnel = "stara_sztolnia",
	world = { x = 2478, z = -1010 },
	rot = 180,
	ground = { y = 13 },
	pads = {},
	persistent = false,
	walk = 8,
})
-- (end stara-sztolnia)

-- prepared: wilcze-legowisko
GEO.world_wolf_den_01 = require("@self/Models/world_wolf_den_01") :: any
-- The Wolves' Lair in the Wolf Hills west of the Mill Village (2026-12-25: Data/Lands/millvale, site wolfTor), the bowl's
-- gate north to the path from the woodcutter's hut. Not the Wolf Den of the Gloomwood (cave_cliff): that one is a hideout's mouth. The generator's den 3 and the
-- trail through it give way (Logic/MeadowsGen).
table.insert(PLACEMENTS, {
	id = "wolf_den",
	-- 2026-12-23 (owner: no room in the places): the pack in the bowl's gate, the Elite under the Howling Rock
	scale = 1.5,
	fill = {
		-- a hollow high in the rocks a jump does not lead out of at this size (world_audit TRAP): filled up
		{ kind = "box", x = { -24, -12 }, y = { 27, 33 }, z = { 1, 9.4 } },
		-- wedges before the landings of the ramp's bends, too high a step at this size
		{ kind = "ramp", x = { 38.4, 47 }, y = { 13.2, 17.6 }, z = { 11.2, 13.5 }, base = 10, yaw = 42.3 },
		{ kind = "ramp", x = { 24.2, 32.9 }, y = { 20.2, 23.7 }, z = { 17.5, 19.4 }, base = 16, yaw = 79 },
	},
	model = "world_wolf_den_01",
	map = "meadows",
	land = "millvale",
	role = "camp",
	world = { x = -785, z = 1460 },
	rot = 0,
	ground = { samples = { { 0, -20 }, { 0, -45 }, { -45, -20 }, { 45, -20 }, { 0, 30 } }, sink = 0 },
	-- just under the edge of the lair's grass (inside it the ground follows the grass: Geo.relief)
	pads = { { x = 0, y = 0, rIn = 64, rOut = 72, h = -0.3, material = "Grass" } },
	clear = 76,
	persistent = false,
	replacesBuilds = { "WolfDen" },
	sites = { "wolfTor" },
	camp = {
		area = "meadows_wolfhills",
		kind = "wolf",
		plaza = { { 0, -38, 12.8 } },
		gate = { 0, -49 },
		door = { 0, -66 },
		elite = { x = -5, y = -9, r = 16.5, variant = "elite" },
	},
})
-- (end wilcze-legowisko)

-- prepared: matecznik-niedzwiedzi
GEO.world_bear_ravine_01 = require("@self/Models/world_bear_ravine_01") :: any
-- The Bears' Ravine in the bowl under the plateau (site waterfall), the merchant road's end through its way in to the
-- Moss Cave's mouth (Data/Areas caves meadows_cave), which its mossy arch frames. Stands for the generated waterfall;
-- the upper brook ends in the ground behind the cliffs (the model's fall springs from its own crown).
table.insert(PLACEMENTS, {
	id = "bear_ravine",
	model = "world_bear_ravine_01",
	map = "meadows",
	role = "camp",
	at = { x = 716, z = 300 },
	rot = 90, -- the way in west, along the ravine
	ground = { samples = { { 4, -12 }, { 5, -40 }, { 20, -4 }, { 2, 28 } }, sink = 0 },
	-- the upper brook's bed level with the plateau
	pads = {
		{ x = -74, y = 82.5, rIn = 8, rOut = 9, h = 22, material = "Grass" },
		{ x = -68, y = 74, rIn = 10, rOut = 14, h = 22, material = "Grass" },
		{ x = -62, y = 64, rIn = 10, rOut = 14, h = 22, material = "Grass" },
		{ x = -55, y = 56, rIn = 10, rOut = 14, h = 22, material = "Grass" },
		{ x = -48, y = 48, rIn = 10, rOut = 14, h = 22, material = "Grass" },
		{ x = -40, y = 38, rIn = 10, rOut = 14, h = 22, material = "Grass" },
	},
	-- the terrain's wall cut back to the model's cliffs: the left side, the corner behind the pond, the den
	holes = {
		{ x = -49, y = -14, rx = 8, ry = 46, depth = 0.1, rect = true },
		{ x = -38, y = 32, rx = 13, ry = 12, depth = 0.1, rect = true },
		-- 2026-12-24: the fall's own basin, open to the pond (its water 0.8 under the base): the fall came down on the bank
		{ x = -29.5, y = 27.5, rx = 8, ry = 7.5, depth = 4.5, edge = 0.4, water = -0.8 } :: any,
		{ x = -1, y = 48, rx = 14, ry = 12, depth = 0.1, rect = true },
	},
	clear = 84,
	persistent = false,
	replacesBuilds = { "Waterfall", "FallsLedge", "UpperFalls" },
	sites = { "waterfall" },
	throughRoad = 1,
	camp = {
		area = "meadows_bearridge",
		kind = "brownBear",
		plaza = { { 4, -12, 14 } },
		gate = { 5, -44 },
		door = { 4, -66 },
		-- (2026-12-23: not enlarged, the Moss Cave's mouth stands in it; the Elite by the brook, off the road to the cave)
		elite = { x = -11, y = -44, r = 18, variant = "elite" },
	},
})
-- (end matecznik-niedzwiedzi)

-- prepared: ropuszy-mokradel
GEO.world_toad_mire_01 = require("@self/Models/world_toad_mire_01") :: any
-- The Toads' Mire south-east of Toad Pond (site toadHall), its way in west towards the ground's arrival (-456, 632). Its
-- own horseshoe pond stands at the lake's level; the lake, its fishing spots and the Fisher's Haven stay as they are.
table.insert(PLACEMENTS, {
	id = "toad_mire",
	-- 2026-12-23 (owner: no room in the places): the toads on their island, the Elite II of the Snarers' Camp on the dry
	-- meadow right of the way in (Data/Areas/meadows lairs), since v02 of the model (2026-12-26) in their trodden wallow
	scale = 1.15,
	-- a ledge under the water between the lily pads of the way to the hall: too high a step from the bed at this size
	fill = { { kind = "box", x = { -9, 3 }, y = { -3, 6 }, z = { -2.4, -1.4 } } },
	model = "world_toad_mire_01",
	map = "meadows",
	role = "camp",
	at = { x = -330, z = 636 },
	rot = 90,
	ground = { y = 0 },
	-- just under the edge of the mire's grass (inside it the ground follows the grass and the pond's bed: Geo.relief)
	pads = { { x = 0, y = 0, rIn = 60, rOut = 72, h = -0.4, material = "Grass" } },
	-- the mire, and the snarers' gear round the Elite's wallow (the model's own since v02)
	clears = { { 0, 0, 78 }, { 52, -52, 30 } },
	keep = { { 51.3, -47.8, 35.6 } },
	persistent = false,
	replacesBuilds = { "Ground_toadstools_meadows_toadmire_1" },
	sites = { "toadHall" },
	deck = 1.95, -- the boardwalk and the lily pads
	camp = {
		area = "meadows_toadmire",
		kind = "swampToad",
		plaza = { { 0, -24, 15 } },
		gate = { 0, -49 },
		door = { 0, -66 },
		elite = { x = 50, y = -50, r = 16.4, variant = "elite2" },
	},
})
-- (end ropuszy-mokradel)

-- prepared: debowy-las
GEO.world_old_oakwood_01 = require("@self/Models/world_old_oakwood_01") :: any
-- The Old Oakwood on the boars' wallow (site wallow), its gate south-east towards the forest path. Stands for the
-- generator's wallow, a fallen tree, its rocks and the rooted earth in its outline.
table.insert(PLACEMENTS, {
	id = "old_oakwood",
	-- 2026-12-23 (owner: no room in the places): the sounder in the gate, the Elite II of the Poachers' Pen on the glade
	-- before the great trunk (Data/Areas/meadows lairs)
	scale = 1.25,
	-- a crack in the knolls' roots nobody jumps out of at this size (world_audit TRAP): filled up
	fill = {
		{ kind = "box", x = { -1.7, -0.7 }, y = { 48.7, 49.7 }, z = { 23, 30.5 } },
		{ kind = "box", x = { -14.6, -12.8 }, y = { 48.6, 50.6 }, z = { -1, 1.8 } },
	},
	model = "world_old_oakwood_01",
	map = "meadows",
	role = "camp",
	at = { x = -205, z = -560 },
	rot = 230,
	ground = { samples = { { 0, -24 }, { -40, -40 }, { 40, -40 }, { -40, 30 }, { 40, 30 } }, sink = 0 },
	pads = { { x = 0, y = 0, rIn = 62, rOut = 68, h = 0, material = "Grass" } },
	clear = 84,
	persistent = false,
	replacesBuilds = { "BoarWallow" },
	sites = { "wallow" },
	camp = {
		area = "meadows_oldforest",
		kind = "boar",
		plaza = { { -1, -46, 14.6 } },
		gate = { 0, -44 },
		door = { 0, -66 },
		elite = { x = -1, y = -11, r = 19, variant = "elite2" },
	},
})
-- (end debowy-las)

-- prepared: polana-krolikow
GEO.world_rabbit_glade_01 = require("@self/Models/world_rabbit_glade_01") :: any
-- The Rabbits' Glade south of the merchant road (site rabbitHill), its gate north towards the road and the ground's
-- arrival (-672, 0). Stands for the generator's warrens in its outline and the shepherd's basket.
table.insert(PLACEMENTS, {
	id = "rabbit_glade",
	-- 2026-12-23 (owner: no room in the places): the rabbits on the glade by the gate, their king (2026-12-26, a wolf
	-- before) between the garden and the hill
	scale = 1.2,
	-- a ledge under the brook's water between the stepping stones: from the bed they are too high a step at this size
	fill = { { kind = "box", x = { -36, -25.5 }, y = { -23, -19 }, z = { -2.2, -0.6 } } },
	model = "world_rabbit_glade_01",
	map = "meadows",
	role = "camp",
	at = { x = -625, z = 190 },
	rot = 0,
	ground = { samples = { { 0, -27 }, { -45, -45 }, { 45, -55 }, { -30, 60 }, { 40, 60 } }, sink = 0 },
	pads = { { x = 0, y = 0, rIn = 66, rOut = 74, h = 0, material = "Grass" } },
	holes = { { x = -47, y = -35.5, rx = 7, ry = 5.5, depth = 1.7, edge = 0.4 } }, -- the bank over the pond's south end
	clear = 82,
	persistent = false,
	replacesBuilds = { "Warren_3", "Warren_5", "PastureBasket" },
	sites = { "rabbitHill" },
	camp = {
		area = "meadows_rabbitfields",
		kind = "rabbit",
		plaza = { { 0, -38, 19 } },
		gate = { 0, -44 },
		door = { 0, -66 },
		elite = { x = 43.7, y = -7.5, r = 15.1, variant = "elite" },
	},
})
-- (end polana-krolikow)

-- krucze-pole v03 (2026-12-26): the Crows' Field round the black oak (site crowOak), a blighted farm of ~250 x 225 in two
-- Import 3D files at the same origin: the ground with all that stands on it, and the plants. The land under it is the art's
-- own (Data/Lands/millvale stamps, CrowGround: terraces up to 11 studs; rot 0: X = 170 - x, Z = 230 + y on the land), so a
-- fixed base, no pads, no relief; the soil under it is painted there (patches). After a change of the art:
-- art/zespol/swiat/krucze-pole/teren_do_gry.py writes the ground and `keep` here.
GEO.world_crow_field_01 = require("@self/Models/world_crow_field_01") :: any
GEO.world_crow_field_grain_01 = require("@self/Models/world_crow_field_grain_01") :: any
table.insert(PLACEMENTS, {
	id = "crow_field",
	model = "world_crow_field_01",
	map = "meadows",
	land = "millvale",
	role = "camp",
	world = { x = -30, z = 1630 },
	rot = 0,
	ground = { y = 8.28 }, -- the ground at its origin (8) and 0.28: its soil lies on the drawn ground, not in it
	pads = {},
	clears = {
		{ 0, 0, 85 },
		{ 50, -56, 75 },
		{ 94, 44, 55 },
		{ -56, 74, 45 },
		{ -46, -76, 50 },
		{ -131, 4, 30 },
		-- the stubble by the burnt mill (Logic/LandCrows)
		{ -38, 140, 30 },
		{ 92, 140, 30 },
	},
	keep = {
		{ 46, 24, 32 },
		{ -3, -67, 20 },
		{ -12, 62, 16 },
		{ 0, 64, 16 },
		{ -24, 58, 15 },
		{ 9, 66, 14 },
		{ 95, -64, 14 },
		{ 80, 82, 9 },
		{ -4.4, -39.6, 9 },
		{ -19, -35.5, 9 },
		{ -33.5, -32.4, 9 },
		{ -59.9, -18, 9 },
		{ -77, -17.7, 9 },
		{ -94.2, -17.5, 9 },
		{ -88.7, 14.7, 9 },
		{ -72, 15.1, 9 },
		{ -58.2, 16.8, 9 },
		{ -31, 36.7, 9 },
		{ -15.6, 37.9, 9 },
		{ -1.6, 39.2, 9 },
		{ 91.7, -38.2, 9 },
		{ 89.5, -54, 9 },
		{ 82.7, -68.8, 9 },
		{ 68.2, -80.6, 9 },
		{ 52.2, -81.7, 9 },
		{ 38.1, -76.3, 9 },
		{ 3.5, 28.5, 8.2 },
		{ -8.5, 21.5, 8 },
		{ 112, 34, 7.6 },
		{ -44, -88, 7.6 },
		{ 30, 88, 7.6 },
		{ -37, 50, 7.4 },
		{ -14, -26.5, 7.2 },
		{ -86, 88, 7.2 },
		{ 84, 66, 7 },
		{ 107.5, 55.5, 7 },
		{ 0.5, -36.5, 6.4 },
		{ -82, 17.5, 6 },
		{ -93, 50, 6 },
		{ 16, 74, 6 },
		{ 126, -18, 6 },
		{ 116, 68, 6 },
		{ 34, -92, 6 },
		{ -24, 93, 6 },
		{ -99, 13.2, 6 },
		{ -99.5, -16.2, 6 },
		{ 83.7, 90.7, 6 },
		{ 78.2, 91.9, 6 },
		{ 72.7, 93.1, 6 },
		{ 68, 93.8, 6 },
		{ 62.7, 94.1, 6 },
		{ 57.3, 94.5, 6 },
		{ 53, 94.9, 6 },
		{ 48.1, 95.5, 6 },
		{ 43.3, 96, 6 },
		{ 39.2, 96.3, 6 },
		{ 34.5, 96.2, 6 },
		{ 29.8, 96.1, 6 },
		{ 15.1, 94, 6 },
		{ 9.8, 94.1, 6 },
		{ 4.5, 94.2, 6 },
		{ -0.5, 95.3, 6 },
		{ -6.7, 97.6, 6 },
		{ -12.8, 99.9, 6 },
		{ -18.4, 101.2, 6 },
		{ -25.3, 102, 6 },
		{ -32.1, 102.8, 6 },
		{ -37.6, 102, 6 },
		{ -43.5, 99.5, 6 },
		{ -49.4, 96.9, 6 },
		{ 124.5, -18.7, 6 },
		{ 127.1, -12.7, 6 },
		{ 129.8, -6.6, 6 },
		{ 131, -1.3, 6 },
		{ 130.9, 5.2, 6 },
		{ 130.9, 11.7, 6 },
		{ 130.8, 17.3, 6 },
		{ 130.8, 24, 6 },
		{ 130.7, 30.8, 6 },
		{ 129.6, 36.3, 6 },
		{ 127.2, 42.6, 6 },
		{ 124.7, 48.8, 6 },
		{ 66.3, -94.2, 6 },
		{ 73.4, -92.9, 6 },
		{ 80.5, -91.6, 6 },
		{ 86.1, -89.3, 6 },
		{ 91.9, -85.3, 6 },
		{ 97.7, -81.3, 6 },
		{ 102.7, -77.6, 6 },
		{ 108.4, -72.9, 6 },
		{ 114.2, -68.1, 6 },
		{ 117.4, -63, 6 },
		{ 119.1, -55.8, 6 },
		{ 120.8, -48.6, 6 },
		{ -24.6, -104.9, 6 },
		{ -17.7, -104.8, 6 },
		{ -10.8, -104.7, 6 },
		{ -5.1, -105.3, 6 },
		{ 1.2, -106.8, 6 },
		{ 7.6, -108.3, 6 },
		{ 13.1, -108.8, 6 },
		{ 19.6, -108.4, 6 },
		{ 26.1, -108.1, 6 },
		{ 31.3, -106.5, 6 },
		{ 37.1, -103, 6 },
		{ 42.8, -99.5, 6 },
		{ -83.8, -80.6, 6 },
		{ -80.3, -83.1, 6 },
		{ -76.7, -85.6, 6 },
		{ -73.4, -87.2, 6 },
		{ -69, -88.5, 6 },
		{ -64.6, -89.8, 6 },
		{ -61.2, -91, 6 },
		{ -57.5, -92.6, 6 },
		{ -53.8, -94.1, 6 },
		{ -50.7, -95.6, 6 },
		{ -47.4, -97.3, 6 },
		{ -44, -99.1, 6 },
		{ 46.9, -22.6, 5 },
		{ 81, -30.7, 5 },
		{ 31.5, -64.1, 5 },
		{ 31, -46, 4 },
		{ 79, 58, 4 },
	},
	persistent = false,
	replacesBuilds = { "CrowField" },
	sites = { "crowOak" },
	camp = {
		area = "meadows_crowfield",
		kind = "carrionCrow",
		-- the yard, the two terraces' ends, behind the crag (Data/MeadowsGrounds posts)
		plaza = { { -28, 3, 26 }, { -68, 76, 15 }, { 92, 47, 14 }, { -80, -70, 14 } },
		gate = { -89, -1 },
		door = { -101, -2 },
		elite = { x = 58, y = -50, r = 25, variant = "elite" }, -- the ring under the colossal scarecrow
	},
})
table.insert(PLACEMENTS, {
	id = "crow_field_grain",
	model = "world_crow_field_grain_01",
	map = "meadows",
	land = "millvale",
	role = "landmark",
	world = { x = -30, z = 1630 },
	rot = 0,
	-- 2026-12-25 (owner: what grows hides the monsters): v03's burnt grain is under 2 studs tall, so all of it stays
	ground = { y = 8.28 },
	pads = {},
	persistent = false,
	sites = { "crowOak" },
})
-- (end krucze-pole)

-- prepared: klify-nietoperzy
-- Klify Nietoperzy (Duskwood, the bats' ground on the Blood Cliffs' plateau): the bowl's middle, the arch towards the
-- main road south-west (Data/Areas/duskwood: its own road branch; the Black Stream's head moved out of its corner).
GEO.world_bat_cliffs_01 = require("@self/Models/world_bat_cliffs_01") :: any
table.insert(PLACEMENTS, {
	id = "bat_cliffs",
	-- 2026-12-23 (owner: no room in the places): a little larger, so the bowl holds the bats' plaza by the arch and the
	-- Elite II's circle behind it (Data/Areas/duskwood lairs); 26 studs north of its first place, off the Crypt's mouth
	scale = 1.1,
	model = "world_bat_cliffs_01",
	-- 2026-12-25: on the Duskwood's land Stary Bór, at the ravine's upper end (Data/Lands/oldwood)
	map = "duskwood",
	land = "oldwood",
	role = "camp",
	world = { x = -1688, z = -2752 },
	rot = 160,
	-- on the plateau's flat (Data/Lands/oldwood)
	ground = { samples = { { 0, 0 }, { 0, -30 }, { -30, 0 }, { 30, 0 }, { 0, 30 } }, sink = 0 },
	-- (2026-12-26, v02: the earth is the terrain itself, Geo.relief: the banks at the walls' feet, the roost's floor)
	pads = {},
	clear = 88,
	persistent = false,
	sites = { "batCliffs" },
	camp = {
		area = "duskwood_bloodcliffs",
		kind = "bloodBat",
		plaza = { { 2, -24.4, 21.4 } },
		gate = { 0, -46 },
		door = { 0, -66 },
		elite = { x = 5, y = 13.5, r = 16.5, variant = "elite2" },
	},
})
-- (end klify-nietoperzy)

-- prepared: gawra-czarnych
-- Gawra Czarnych Niedźwiedzi (Duskwood, the blind end of Bear Hollow's gorge): the floor's middle, the way in towards
-- the lost camp north-east; stands for the generator's three root-plate dens (the fallen giant's bridge stays).
GEO.world_bear_hollow_01 = require("@self/Models/world_bear_hollow_01") :: any
table.insert(PLACEMENTS, {
	id = "bear_hollow",
	-- 2026-12-23 (owner: no room in the places): enlarged so an Elite has its own circle at the back of the hollow, clear
	-- of the bears' plaza by the way in
	scale = 1.7,
	model = "world_bear_hollow_01",
	-- 2026-12-25: at the end of Niedźwiedzi Jar on the Duskwood's land Stary Bór (Data/Lands/oldwood)
	map = "duskwood",
	land = "oldwood",
	role = "camp",
	world = { x = -2328, z = -1322 },
	rot = 301.5,
	-- 2026-12-24: the floor's patches lie -0.17 .. 0.1 round its zero: over the ground, not level with it (it flickered)
	-- on the gorge floor's flat (Data/Lands/oldwood)
	ground = { samples = { { -2, -26 }, { 0, -48 }, { 0, 0 }, { 0, -10 } }, sink = -0.18 },
	-- (2026-12-25, v02: the earth is the terrain itself, Geo.relief: the banks, the brook's bed)
	pads = {},
	clear = 88,
	-- 2026-12-25 (a frame of the game: the den hidden by trees): the gorge's floor before it past the lost camp to the fallen
	-- giant, and the rise over its low southern rim
	views = {
		{ 3, -88, 24 },
		{ 5, -106, 20 },
		{ 8, -124, 18 },
		{ 13, -141, 17 },
		{ 20, -165, 16 },
		{ -97, 0, 27 },
		{ -121, 0, 27 },
		{ -94, -32, 21 },
	},
	persistent = false,
	sites = { "bearHollow" },
	camp = {
		area = "duskwood_bearhollow",
		kind = "blackBear",
		plaza = { { -2, -28, 15.5 } },
		gate = { 0, -48 },
		door = { 0, -66 },
		elite = { x = 7.7, y = 37.1, r = 10.6, variant = "elite" },
	},
})
-- (end gawra-czarnych)

-- prepared: zgnily-gaj
-- Zgniły Gaj (Duskwood, the ghouls' and rotten ents' ground south of the Elder Tree): the grove's floor, its arches to
-- the north. No generated build stands there; the burrows and craters of Logic/DuskwoodGen/Heart stay on the way.
GEO.world_rotting_grove_01 = require("@self/Models/world_rotting_grove_01") :: any
table.insert(PLACEMENTS, {
	id = "rotting_grove",
	-- 2026-12-23 (owner: no room in the places): enlarged: the grove's plaza by the arches, the Elite II's circle before
	-- the great stump (Data/Areas/duskwood lairs)
	scale = 1.35,
	model = "world_rotting_grove_01",
	map = "duskwood",
	role = "camp",
	at = { x = 205, z = 622 },
	rot = 15,
	-- on its flat (Data/Terrain/duskwood, the open world only)
	ground = { samples = { { 0, -18 }, { 0, -48 }, { 0, 0 } }, sink = -0.2 }, -- (its floor -0.18 .. 0.1: over the ground, 2026-12-24)
	pads = {},
	clear = 88,
	persistent = false,
	sites = { "rottingGrove" },
	camp = {
		area = "duskwood_heart",
		kind = "rotEnt",
		plaza = { { 0, -25, 18.4 } },
		gate = { 0, -46 },
		door = { 0, -66 },
		elite = { x = 1, y = 8.6, r = 14.4, variant = "elite2" },
	},
})
-- (end zgnily-gaj)

-- prepared: gniazda-skorpionow
-- Gniazda Skorpionów (Ashen, the Scorpion Dunes' western valley): the bowl's middle at the sand, the way in to the
-- north (its road branch from the dunes' road). The generator's broken columns there (Dunes_column_1) give way to its
-- avoid circle.
GEO.world_scorpion_nests_01 = require("@self/Models/world_scorpion_nests_01") :: any
table.insert(PLACEMENTS, {
	id = "scorpion_nests",
	-- 2026-12-23 (owner: no room in the places): enlarged; the packs in the mouth of the bowl, the Elite by the burrows east
	scale = 1.25,
	model = "world_scorpion_nests_01",
	map = "ashen",
	role = "camp",
	at = { x = 404, z = 492 },
	rot = 0,
	-- on its flat (Data/Terrain/ashen, the open world only)
	ground = { samples = { { 0, -20 }, { -12, -20 }, { 12, -20 }, { 0, -46 }, { 0, 8 } }, sink = -0.06 }, -- (its sand at 0: over the ground, 2026-12-24)
	pads = {},
	clear = 86,
	persistent = false,
	sites = { "dunesNests" },
	camp = {
		area = "ashen_dunes",
		kind = "desertScorpion",
		plaza = { { -2, -38.5, 20 } },
		elite = { x = 24, y = -12, r = 15, variant = "elite" },
		gate = { 0, -60 },
		door = { 0, -70 },
	},
})
-- (end gniazda-skorpionow)

-- prepared: leze-bazyliszka
-- Leże Bazyliszka (Ashen, the Ash Road's basilisks north of the Avenue of Kings): the basin's floor, the way in to the
-- south (its road from the old royal road); stands for the generator's den and the stone beasts round it.
GEO.world_basilisk_lair_01 = require("@self/Models/world_basilisk_lair_01") :: any
table.insert(PLACEMENTS, {
	id = "basilisk_lair",
	-- 2026-12-23 (owner: no room in the places): enlarged; the pack lies in the way in, the Elite in the basin before the jaw
	scale = 1.4,
	-- two hollows in the rock of the way in's shoulders a jump does not lead out of at this size (world_audit TRAP)
	fill = {
		{ kind = "box", x = { -33, -30 }, y = { -48, -45 }, z = { 0, 5 } },
		{ kind = "box", x = { 27, 30 }, y = { -48, -45 }, z = { 3, 9 } },
	},
	model = "world_basilisk_lair_01",
	map = "ashen",
	role = "camp",
	at = { x = 118, z = -246 },
	rot = 203,
	-- on its flat (Data/Terrain/ashen, the open world only: over the old pit and a cold crack)
	ground = { samples = { { 0, -45 }, { -40, -20 }, { 40, -20 }, { -30, 30 }, { 30, 35 } }, sink = 0 },
	pads = {},
	clear = 78,
	persistent = false,
	replacesBuilds = { "basiliskDen", "Detail_StoneBeast_1", "Detail_StoneBeast_2", "Detail_StoneBeast_3" },
	sites = { "basiliskDen", "basiliskJaw" },
	camp = {
		-- 2026-12-25: a second seat of the Crags' one large ground (the Ash Road's before, whose ground moved east)
		area = "ashen_crags",
		kind = "basilisk",
		plaza = { { 0, -48, 14.9 } },
		elite = { x = 0, y = -16, r = 17, variant = "elite" },
		gate = { 0, -62 },
		door = { 0, -70 },
	},
})
-- (end leze-bazyliszka)

-- prepared: rowniny-salamander
-- Równiny Salamander (Ashen, the Salamander Flats): the plain's level, the way in to the north (its spur from the town's
-- road); no named build stood here, only the generator's random grounds.
GEO.world_salamander_springs_01 = require("@self/Models/world_salamander_springs_01") :: any
table.insert(PLACEMENTS, {
	id = "salamander_springs",
	-- 2026-12-23 (owner: no room in the places): enlarged; the Elite basks west of the plaza
	scale = 1.2,
	-- hollows between the rocks of the cliffs and the cone a jump does not lead out of at this size (world_audit TRAP)
	fill = {
		{ kind = "box", x = { 15, 21 }, y = { 45, 48 }, z = { 18, 28.5 } },
		{ kind = "box", x = { -63, -57 }, y = { -33, -30 }, z = { 0, 9 } },
		{ kind = "box", x = { 42, 48 }, y = { 36, 42 }, z = { 6, 11 } },
		{ kind = "box", x = { 48, 51 }, y = { 30, 35 }, z = { 3, 7.5 } },
		{ kind = "box", x = { 31, 36 }, y = { 57, 61 }, z = { -1, 8 } },
		{ kind = "box", x = { 2, 6.5 }, y = { 47.5, 52 }, z = { -1, 9 } },
	},
	model = "world_salamander_springs_01",
	map = "ashen",
	role = "camp",
	at = { x = -618.5, z = 180 },
	rot = 12,
	-- on its flat (Data/Terrain/ashen, the open world only: over a cold crack); the plaza's plates lie 0.16 over it
	ground = { samples = { { 0, 0 }, { 0, -40 }, { -50, -45 }, { 50, -45 }, { -50, 45 }, { 50, 45 } }, sink = -0.08 },
	pads = {},
	clear = 92,
	persistent = false,
	replacesBuilds = {},
	sites = { "salamanderSprings" },
	camp = {
		area = "ashen_flats",
		kind = "salamander",
		plaza = { { 2, -29, 18.8 } },
		elite = { x = -32, y = -32, r = 15.1, variant = "elite" },
		gate = { 0, -56 },
		door = { 0, -70 },
	},
})
-- (end rowniny-salamander)

-- prepared: jaskinie-yeti
GEO.world_yeti_caves_01 = require("@self/Models/world_yeti_caves_01") :: any
table.insert(PLACEMENTS, {
	id = "yeti_caves",
	-- 2026-12-23 (owner: no room in the places): the bowl large enough for the yeti and, by the gate of ice, an Elite
	scale = 1.32,
	model = "world_yeti_caves_01",
	map = "frostpeak",
	-- 2026-12-25: on the top bench of the Frost Peaks' land Szronowa Dzicz (Data/Lands/rimewilds sites.yetiDen)
	land = "rimewilds",
	role = "camp",
	world = { x = -1064, z = -4997 },
	rot = 180, -- the bowl (Blender -Y) south, the cliff's back to the land's edge, the gate of ice west to its road
	ground = { samples = { { 0, -36 }, { -40, -44 }, { 30, -50 }, { 0, -10 }, { -60, -46 } }, sink = 0.2 },
	pads = { { x = 0, y = -30, rIn = 58, rOut = 70, h = 0, material = "Snow" } },
	clear = 92,
	persistent = false,
	replacesBuilds = { "yetiDen" }, -- Logic/FrostpeakGen/Slopes
	sites = { "yetiDen" },
	camp = {
		area = "frostpeak_slopes",
		kind = "yeti",
		plaza = { { 5, -35, 18.2 } },
		gate = { -50, -44 },
		door = { -72, -46 },
		elite = { x = -27, y = -41, r = 13.8, variant = "elite" },
	},
})
-- (end jaskinie-yeti)

-- prepared: dolina-wilkow
GEO.world_ice_wolf_valley_01 = require("@self/Models/world_ice_wolf_valley_01") :: any
table.insert(PLACEMENTS, {
	id = "ice_wolf_valley",
	-- 2026-12-23 (owner: no room in the places): the wolves' field large enough for the pack and, before its north dens,
	-- the valley's Elite II hideout
	scale = 1.5,
	-- pits between the columns of the split glacier a jump does not lead out of at this size (world_audit TRAP): filled
	-- up to the rock round them
	fill = {
		{ kind = "box", x = { 32, 34 }, y = { 42, 48 }, z = { 0, 31.5 } },
		{ kind = "box", x = { 8, 10 }, y = { 24, 30 }, z = { 0, 22.8 } },
		{ kind = "box", x = { -24, -22 }, y = { 16, 20 }, z = { 0, 16 } },
		{ kind = "box", x = { 24, 26 }, y = { 60, 65 }, z = { 0, 13.5 } },
		{ kind = "box", x = { -36, -32 }, y = { 12, 14 }, z = { 0, 13.3 } },
		{ kind = "box", x = { -32, -28 }, y = { 10, 12 }, z = { 0, 10.8 } },
		{ kind = "box", x = { 46, 48 }, y = { 28, 30 }, z = { 0, 23.4 } },
		{ kind = "box", x = { 34, 42 }, y = { 46, 48 }, z = { 0, 19.5 } },
	},
	model = "world_ice_wolf_valley_01",
	map = "frostpeak",
	role = "camp",
	at = { x = -432, z = 245 }, -- Data/Areas/frostpeak sites.iceWolfValley: the pack's field and the glacier's middle
	rot = 90, -- the way in (Blender -Y) west to the tarn trail, the glacier's back to the Step
	ground = { samples = { { 0, -34 }, { -30, -40 }, { 30, -48 }, { 0, -60 }, { 14, -14 } }, sink = 0.2 },
	-- a shelf cut into the valley's side under the split glacier
	pads = { { x = 2, y = 6, rIn = 62, rOut = 78, h = 0, material = "Snow" } },
	clear = 90,
	persistent = false,
	-- stands for no generated Build: the Howling Rock and the trappers' cabin stay, the homes find a place outside
	replacesBuilds = {},
	sites = { "iceWolfValley" },
	camp = {
		area = "frostpeak_valley",
		kind = "iceWolf",
		plaza = { { 4, -32, 16.3 } },
		gate = { 0, -61 },
		door = { 0, -69 },
		elite = { x = -25, y = -30, r = 12.4, variant = "elite2" },
	},
})
-- (end dolina-wilkow)

-- prepared: krysztaly-jeziora
GEO.world_crystal_heart_01 = require("@self/Models/world_crystal_heart_01") :: any
table.insert(PLACEMENTS, {
	id = "crystal_heart",
	-- 2026-12-23 (owner: no room in the places): the open ice before the cave large enough for the elementals and, on its
	-- other side, an Elite
	scale = 1.28,
	model = "world_crystal_heart_01",
	map = "frostpeak",
	role = "camp",
	at = { x = 306, z = 638 }, -- Data/Areas/frostpeak sites.crystals: the Frozen Lake's east lobe
	rot = 0, -- the way in (Blender -Y) north to the shore's ramp and the patrol road
	ground = { y = 22.1 }, -- 0.1 over the lake's ice (Data/Terrain/frostpeak ICE_Y)
	-- (the shore cut back round the ice blocks of its south-east corner)
	pads = { { x = -55, y = 48, rIn = 8, rOut = 14, h = 0, material = "Snow" } },
	clear = 90,
	persistent = false,
	replacesBuilds = { "crystals" }, -- (the three small ones by the shore find no room in the circle any more)
	sites = { "crystals" },
	camp = {
		area = "frostpeak_lake",
		kind = "iceElemental",
		plaza = { { 11.6, -36.7, 18.8 } },
		gate = { 0, -60 },
		door = { 0, -67 },
		elite = { x = -22, y = -40, r = 14.4, variant = "elite" },
	},
})
-- (end krysztaly-jeziora)

-- prepared: twierdza-olbrzymow
-- 2026-12-23 (owner 98): the Frost Giants' Hold, one art file in two Import 3D files at the same origin (as Port Mgieł):
-- the gate, the walls and the outer court; the keep, the upper court (24 up), its ramps and the throne hall.
GEO.world_giants_hold_01 = require("@self/Models/world_giants_hold_01") :: any
GEO.world_giants_hold_keep_01 = require("@self/Models/world_giants_hold_keep_01") :: any
local HOLD_AT = { x = 262, z = 150 } -- on the way in, the outer court's level, 136 inside the gate's face
local HOLD_Y = 33 -- the pass's floor there (Data/Terrain/frostpeak `flats`), one level for both files
table.insert(PLACEMENTS, {
	id = "giants_hold",
	model = "world_giants_hold_01",
	map = "frostpeak",
	role = "camp",
	at = HOLD_AT,
	rot = 0, -- the gate (Blender -Y) north to the pass road, the keep's back to the South Ridge
	ground = { y = HOLD_Y },
	pads = {
		{ x = 0, y = -60, rIn = 84, rOut = 92, h = 0, material = "Snow" },
		{ x = -70, y = -50, rIn = 74, rOut = 82, h = 0, material = "Snow" },
		{ x = 60, y = -50, rIn = 80, rOut = 90, h = 0, material = "Snow" },
		{ x = 0, y = -148, rIn = 20, rOut = 30, h = 0, material = "Snow" }, -- off the pass road before the gate
		{ x = -138, y = 112, rIn = 14, rOut = 24, h = 0, material = "Snow" }, -- under the east rock shoulder's foot
	},
	throughRoad = 11, -- its own spur from the pass road up to the gate
	clear = 205,
	persistent = false,
	replacesBuilds = {
		"giantsFire",
		"thrones",
		"Throne_1",
		"Throne_2",
		"GiantsMeal",
		"RuneStone_0",
		"RuneStone_1",
		"RuneStone_2",
		"RuneStone_3",
		"RuneStone_4",
		"RuneStone_5",
		"PassNest_4",
	},
	sites = { "thrones" },
	camp = {
		area = "frostpeak_pass",
		kind = "frostGiant",
		plaza = { { 0, -66, 37 } },
		gate = { 2, -136 },
		door = { 2, -176 },
		elite = { x = 73, y = -25, r = 18, variant = "elite" }, -- the smith's yard between the forge and the terrace
		upper = { 0, 20, 24, 24 }, -- the upper court before the throne hall (the keep's file)
	},
})
table.insert(PLACEMENTS, {
	id = "giants_hold_keep",
	model = "world_giants_hold_keep_01",
	map = "frostpeak",
	role = "landmark",
	at = HOLD_AT,
	rot = 0,
	ground = { y = HOLD_Y },
	pads = {},
	persistent = false,
	sites = { "thrones" },
})
-- (end twierdza-olbrzymow)

-- prepared: kurhan-hrimvalda
-- 2026-12-23 (owner 100): Hrimvald's Barrow, the world boss's place (Data/WorldBoss.spots), at the foot of the eastern
-- mountains: a floor 270 across in a ring of eight thrones, the king's throne (392) over the gate of his chamber. The
-- ground is shaped for it in Data/Terrain/frostpeak (the floor 0.4 under the slabs, the hill behind the front, the
-- mountains' foot behind the thrones); the generator keeps out of its footprint (Logic/WorldGen/WorldBossArena, whose
-- plain blocks stand in for it until the import).
GEO.world_hrimvald_barrow_01 = require("@self/Models/world_hrimvald_barrow_01") :: any
table.insert(PLACEMENTS, {
	id = "hrimvald_barrow",
	model = "world_hrimvald_barrow_01",
	map = "frostpeak",
	role = "landmark",
	at = { x = 680, z = 304 },
	rot = 112, -- the main way in (Blender -Y) to the lake road's bend, the king's back to the mountains
	ground = { y = 32 },
	pads = {},
	-- the chamber behind the gate, cut into the hill down to the floor (the hill is up to 76 there, `top` over it)
	holes = { { x = 0, y = 191, rx = 64, ry = 33, depth = 0.4, rect = true, top = 116 } },
	clears = { { 0, 0, 225 }, { 0, 245, 90 }, { 0, -245, 85 }, { 225, 50, 60 }, { -207, 62, 46 } },
	keep = { { 0, 0, 225 }, { -0.18, 215.78, 130 } }, -- (Data/Areas/frostpeak `avoid`)
	-- the patrol road's end, the main way in and the northern one run down to the floor
	throughRoads = { 8, 12, 13 },
	persistent = false,
	replacesBuilds = { "WorldBossArena_icewatchPlateau" },
})
-- (end kurhan-hrimvalda)

-- prepared: leze-wyrmow
-- 2026-12-24 (owner 100): the Frost Wyrms' Lair, one art in two Import 3D files at the same origin: the crags, the brood
-- mother's cave and the frozen falls; the old wyrm's skeleton (the Bone Trail runs in under its ribs), the nests and
-- the dragonspawn's terrace. Its bowl is the terrain's own (Data/Terrain/frostpeak `flats`, 3.6 under the plateau).
GEO.world_wyrm_lair_01 = require("@self/Models/world_wyrm_lair_01") :: any
GEO.world_wyrm_lair_bones_01 = require("@self/Models/world_wyrm_lair_bones_01") :: any
local LAIR_AT = { x = 650, z = -484 } -- the middle of the wyrms' plaza
local LAIR_Y = 67.6 -- the plateau round it, one level for both files
table.insert(PLACEMENTS, {
	id = "wyrm_lair",
	model = "world_wyrm_lair_01",
	map = "frostpeak",
	role = "camp",
	at = LAIR_AT,
	rot = 90, -- the gate (Blender -Y) west, to the Bone Trail
	ground = { y = LAIR_Y },
	pads = {},
	throughRoad = 9, -- the Bone Trail ends under the gate's ribs
	-- the bowl and its walls, their back, the north-west crag (not one wide circle: the area's arrival on the Bone Trail,
	-- 516, -526, is 140 off the middle)
	clears = { { 0, 0, 140 }, { -8, 40, 134 }, { -98, -98, 26 } },
	keep = { { 0, 0, 140 }, { -8, 40, 134 }, { -98, -98, 26 } }, -- (Data/Areas/frostpeak `avoid`)
	persistent = false,
	replacesBuilds = { "wyrmBones", "wyrmObelisk" },
	sites = { "wyrmBones", "wyrmObelisk", "summitRite" }, -- the Rite Circle, the game's own, in the northern way out
	camp = {
		area = "frostpeak_wyrmspire",
		kind = "frostWyrm",
		plaza = { { -12, 7, 28 } },
		gate = { -36, -60 },
		door = { -40, -112 },
		elite = { x = 7, y = 73, r = 24, variant = "elite" }, -- the brood's bowl before the cave
		upper = { 25.5, 3, 9, -3.6 }, -- the bowl's floor at the foot of the terrace's steps
		upperKind = "dragonspawn",
	},
})
table.insert(PLACEMENTS, {
	id = "wyrm_lair_bones",
	model = "world_wyrm_lair_bones_01",
	map = "frostpeak",
	role = "landmark",
	at = LAIR_AT,
	rot = 90,
	ground = { y = LAIR_Y },
	pads = {},
	throughRoad = 9,
	clears = { { 0, 0, 140 }, { -8, 40, 134 }, { -98, -98, 26 } }, -- the rock's own circles
	keep = { { 0, 0, 140 }, { -8, 40, 134 }, { -98, -98, 26 } },
	persistent = false,
	sites = { "wyrmBones", "wyrmObelisk", "summitRite" },
})
-- (end leze-wyrmow)

-- prepared: twierdza-kultu
-- 2026-12-25: the cult's fortress (duskwood_cultfortress, a party's ground): one art in four files at one origin, on the
-- axis of the way in at the courtyards' level; the gate (Blender -Y) south to the road (art/zespol/swiat/twierdza-kultu)
for _, part in { "gate", "yard", "ritual", "keep" } do
	local model = `world_cult_fortress_{part}_01`
	table.insert(PLACEMENTS, {
		id = `cult_fortress_{part}`,
		model = model,
		map = "duskwood",
		land = "oldwood",
		role = "landmark",
		world = { x = -2360, z = -2468 },
		rot = 180,
		ground = { y = 18 },
		-- the ground inside the Elite's terrace, 7 up (the Elite's place: party.elite.floor in Data/Lands/oldwood)
		pads = if part == "keep" then { { x = 0, y = 129, rIn = 25, rOut = 29, h = 6.8, material = "Ground" } } else {},
		clear = if part == "gate" then 170 else nil,
		clears = if part == "gate"
			then { { 0, -100, 140 }, { 0, -20, 140 }, { 0, 70, 152 }, { 0, 150, 125 }, { 0, -200, 45 } }
			else nil,
		throughRoad = if part == "gate" then 1 else nil, -- the main road ends in the gate
		persistent = false,
		sites = { "cultFortress" },
	})
end
GEO.world_cult_fortress_gate_01 = require("@self/Models/world_cult_fortress_gate_01") :: any
GEO.world_cult_fortress_yard_01 = require("@self/Models/world_cult_fortress_yard_01") :: any
GEO.world_cult_fortress_ritual_01 = require("@self/Models/world_cult_fortress_ritual_01") :: any
GEO.world_cult_fortress_keep_01 = require("@self/Models/world_cult_fortress_keep_01") :: any
-- (end twierdza-kultu)

-- prepared: cytadela-lawy
-- 2026-12-25: the Lava Citadel (ashen_lavacitadel, a party's ground): one art in four files at one origin, on the
-- axis of the way in at the courtyards' level; the gate (Blender -Y) south to the road (art/zespol/swiat/cytadela-lawy)
for _, part in { "gate", "yard", "forge", "keep" } do
	local model = `world_lava_citadel_{part}_01`
	table.insert(PLACEMENTS, {
		id = `lava_citadel_{part}`,
		model = model,
		map = "ashen",
		land = "emberlands",
		role = "landmark",
		world = { x = 3560, z = -2470 },
		rot = 180,
		ground = { y = 24 },
		-- the ground inside the Elite's terrace, 7 up (the Elite's place: party.elite.floor of the ground = the level + 7)
		pads = if part == "keep" then { { x = 0, y = 129, rIn = 25, rOut = 29, h = 6.8, material = "Basalt" } } else {},
		clear = if part == "gate" then 170 else nil,
		clears = if part == "gate"
			then { { 0, -100, 140 }, { 0, -20, 140 }, { 0, 70, 152 }, { 0, 150, 125 }, { 0, -200, 45 } }
			else nil,
		throughRoad = if part == "gate" then 1 else nil, -- the main road ends in the gate
		persistent = false,
		sites = { "lavaCitadel" },
	})
end
GEO.world_lava_citadel_gate_01 = require("@self/Models/world_lava_citadel_gate_01") :: any
GEO.world_lava_citadel_yard_01 = require("@self/Models/world_lava_citadel_yard_01") :: any
GEO.world_lava_citadel_forge_01 = require("@self/Models/world_lava_citadel_forge_01") :: any
GEO.world_lava_citadel_keep_01 = require("@self/Models/world_lava_citadel_keep_01") :: any
-- (end cytadela-lawy)

-- prepared: lodowa-warownia
-- 2026-12-25: the frozen knights' hold (frostpeak_icehold, a party's ground): one art in four files at one origin, on the
-- axis of the way in at the courtyards' level; the gate (Blender -Y) east to the road (art/zespol/swiat/lodowa-warownia)
for _, part in { "gate", "yard", "hall", "keep" } do
	local model = `world_ice_hold_{part}_01`
	table.insert(PLACEMENTS, {
		id = `ice_hold_{part}`,
		model = model,
		map = "frostpeak",
		land = "rimewilds",
		role = "landmark",
		world = { x = -1502, z = -4300 },
		rot = 270,
		ground = { y = 40 },
		pads = {},
		clear = if part == "gate" then 170 else nil,
		clears = if part == "gate"
			then { { 0, -100, 140 }, { 0, -20, 140 }, { 0, 70, 152 }, { 0, 150, 125 }, { 0, -200, 45 } }
			else nil,
		throughRoad = if part == "gate" then 1 else nil, -- the main road ends in the gate
		persistent = false,
		sites = { "iceHold" },
	})
end
GEO.world_ice_hold_gate_01 = require("@self/Models/world_ice_hold_gate_01") :: any
GEO.world_ice_hold_yard_01 = require("@self/Models/world_ice_hold_yard_01") :: any
GEO.world_ice_hold_hall_01 = require("@self/Models/world_ice_hold_hall_01") :: any
GEO.world_ice_hold_keep_01 = require("@self/Models/world_ice_hold_keep_01") :: any
-- (end lodowa-warownia)

-- 2026-12-24: the seats' props (swiat.ozdoby-siedzib): two sets of small pieces for the rims of the bare plazas and the
-- Elites' places, at the game's final size (their placements carry no `scale`, and `gateless = true`: the wild set has a
-- piece named "brama"; art/zespol/swiat/ozdoby-siedzib/WPISY.md). Which pieces stand where: Dressing; last in the list, so
-- the pads, reliefs and holes of the places they dress are drawn before their ground is measured
GEO.world_seat_set_wild_01 = require("@self/Models/world_seat_set_wild_01") :: any
GEO.world_seat_set_frost_01 = require("@self/Models/world_seat_set_frost_01") :: any
for _, d in Dressing do
	local host: Placement? = nil
	for _, p in PLACEMENTS do
		host = if p.id == d.place then p else host
	end
	local at = assert(host, d.place)
	table.insert(PLACEMENTS, {
		id = `dressing_{d.place}`,
		model = `world_seat_set_{d.set}_01`,
		map = at.map,
		land = at.land,
		role = "dressing",
		dresses = d.place,
		gateless = true,
		ground = { sink = 0.15 }, -- the pieces' feet reach 0.5 to 1 under their origin
		pads = {},
		persistent = false,
		pieces = d.pieces,
	})
end

return table.freeze({
	placements = PLACEMENTS,
	geo = GEO,
	looks = LOOKS,
})

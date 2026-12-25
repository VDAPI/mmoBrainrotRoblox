--!strict
-- Frost Peaks (70–100): monster areas, roads, water and cave entrances (S19), rebuilt in S47 around a shaped terrain
-- (Logic/RegionTerrain, shape in Data/Terrain/frostpeak): the portals open in the U-shaped Ice Wolf Valley in the
-- west (snowy spruces, the frozen Ice Brook under two wooden bridges, the abandoned trappers' camp); the road climbs
-- the Step into the Giants' Pass between the North and South Ridge, through the Giants' Gate (two seated colossi on
-- the spurs) past the Hall of Thrones; north of the pass the Yeti Slopes (three benches, the Ice Grotto on the top
-- one) and the windswept Mammoth Tundra (a glacier tongue swallowed the gate of the Frozen Hold); south, over the
-- saddle, the Frozen Lake (a walkable sheet of ice with an ice hole, the frozen boat and the frozen falls) and the
-- Harpy Rocks round the Harpy Tarn in the south-west; east the terraces of the Dragon Temple climb to the great
-- glacier whose cleft holds the Glacier Heart, the Ice Watch fortress sits on its knoll in the south-east and the
-- Wyrm Spire, the highest horn, rises in the north-east. `sites` are the places of the buildings and landmarks
-- (Logic/FrostpeakGen builds them); `lakes` are only the two ice holes (open water in the frozen lakes).
-- S105 (story chapter IV and the finale): the Rite Circle at the foot of the Wyrm Spire's horn (`summitRite`), the
-- places of the story NPCs (`npcSpots`) and the quest anchors (`questAnchors`), all inside existing avoid circles.
-- S108 (the side arcs): seven more NPC places and 25 fp_* anchors, never added to `avoid` (groups and nodes stay).

local Types = require("./Types")
local WorldModels = require("../../Logic/WorldModels")

-- Building and landmark sites: x, z (map-relative), rot (yaw in degrees; the front of a building is local -Z,
-- facing (-sin rot, -cos rot): 0 north, 90 west, 180 south, 270 east). Names are unique across all maps (/tparea).
type Site = Types.Site

local SITES: { [string]: Site } = {
	-- Ice Wolf Valley
	entryCairn = { x = -646, z = -26, rot = 90 }, -- the stone cairn with horns and ribbons by the road
	trapperCamp = { x = -548, z = -168, rot = 200 }, -- the abandoned trappers' camp
	howlRock = { x = -690, z = 286, rot = 30 }, -- the Howling Rock in a ring of trampled snow
	-- the Ice Wolves' Valley (Data/WorldModels ice_wolf_valley): the model's origin, its way in west to the tarn trail
	iceWolfValley = { x = -432, z = 245, rot = 90 },
	leopardLedge = { x = -586, z = -296, rot = 270 }, -- a boulder ledge over the brook with the leopards' leftovers
	-- Yeti Slopes
	-- the yeti's den on the top bench (the Yeti Caves, Data/WorldModels yeti_caves: the model's origin, its gate of ice
	-- west to the spur of the Grotto road)
	yetiDen = { x = -166, z = -702, rot = 180 },
	avalanche = { x = -86, z = -560, rot = 160 }, -- the avalanche cone at the mouth of the gully
	yetiBoulders = { x = -370, z = -520, rot = 30 }, -- heaps of throwing boulders on the middle bench
	grottoMouth = { x = -300, z = -745, rot = 180 }, -- the Ice Grotto's mouth under icicle fangs
	-- Harpy Rocks
	tarn = { x = -560, z = 612, rot = 0 }, -- the frozen Harpy Tarn with its ice hole (fishing)
	harpyQueen = { x = -420, z = 650, rot = 270 }, -- the Queen's Spire with the great nest
	-- R09: the Harpies' Rocks (Data/WorldModels harpy_rocks): the plateau, the ramp and the spires, the plaza north
	harpyRocks = { x = -434, z = 498, rot = 180 },
	climbersCamp = { x = -470, z = 604, rot = 250 }, -- the fallen climbers' camp at its foot
	-- Giants' Pass
	giantsGate = { x = 94, z = -14, rot = 90 }, -- two seated colossi on the spurs by the road
	-- the Hall of Thrones: the Frost Giants' Hold (Data/WorldModels giants_hold at 262, 150), its outer court at the foot
	-- of the giants' stair to the throne hall (as far as Ragnvald walks: Config.Companion.legMax)
	thrones = { x = 262, z = 114, rot = 0 },
	boulderField = { x = 10, z = 130, rot = 0 }, -- a field of boulders and craters of the giants' throws
	-- Frozen Lake
	-- R10: the trappers' camp on the lake's north shore (Data/WorldModels trapper_camp): the model's origin, the shore at
	-- the ice's level, the camp north on the land, its fishing holes south on the ice
	trapperLodge = { x = 126, z = 516, rot = 0 },
	frozenBoat = { x = 196, z = 566, rot = 30 }, -- a boat frozen into the ice by the ice hole
	frozenFalls = { x = 22, z = 352, rot = 180 }, -- the Frozen Falls on the South Ridge's wall
	-- the garden of crystals growing out of the ice (the Crystal Heart, Data/WorldModels crystal_heart: its origin)
	crystals = { x = 306, z = 638, rot = 0 },
	iceHoard = { x = 96, z = 660, rot = 0 }, -- things locked in the ice (chests, a shield, a sword)
	-- Mammoth Tundra
	-- a field of giant skeletons (R11: Cmentarzysko Mamutów, Data/WorldModels mammoth_graveyard: the model's origin, its
	-- tusk gate east to the tundra road, Gunnar between the gate and the road)
	mammothGraveyard = { x = 112, z = -491, rot = 270 },
	huntingCamp = { x = 100, z = -690, rot = 160 }, -- the giants' hunting camp (2026-12-23: 50 north of the larger graveyard)
	holdGate = { x = 300, z = -745, rot = 180 }, -- the gate of the Frozen Hold swallowed by the glacier tongue
	-- Ruins of the Dragon Temple
	dragonStairs = { x = 560, z = 0, rot = 90 }, -- the Dragon Stairs climbing the terraces east
	sanctuary = { x = 610, z = -104, rot = 180 }, -- the roofless sanctuary with the dragon colossus
	offeringAltars = { x = 618, z = 104, rot = 0 }, -- altars with gold frozen into blocks of ice
	glacierMouth = { x = 745, z = 0, rot = 90 }, -- the cleft in the glacier's front: the Glacier Heart
	-- Ice Watch
	icewatchGate = { x = 562, z = 596, rot = 90 }, -- the gate barred with icicles
	keep = { x = 640, z = 596, rot = 90 }, -- the iced-over keep
	-- Wyrm Spire
	wyrmBones = { x = 560, z = -522, rot = 90 }, -- the wyrm's skeleton, ribs arching over the Bone Trail
	wyrmBurrows = { x = 596, z = -700, rot = 30 }, -- burrows in the ice scarps
	wyrmObelisk = { x = 650, z = -430, rot = 200 }, -- the dragonspawn's obelisk to the wyrms
	summit = { x = 690, z = -650, rot = 0 }, -- the horn's summit (snow plume)
	-- S105: the Winter Rite's ring at the horn's foot (the summit itself is not walkable): the last gentle point on the
	-- line from the horn towards the Bone Trail's end turned 15 degrees (build/s105_rite.luau; the straight line meets
	-- the horn's flank at once), 98 studs from the horn inside its avoid circle; the front looks down the Bone Trail
	summitRite = { x = 628, z = -574, rot = 177 },
}

local function at(name: string, r: number): Types.Circle
	local s = SITES[name]
	return { x = s.x, z = s.z, r = r }
end

-- S105: a point given in a site's local frame (same formula as Logic/WorldGen/Kit.toWorld, like Areas/ashen).
local function atSite(name: string, lx: number, lz: number): (number, number)
	local s = SITES[name]
	local r = math.rad(s.rot)
	local c, sn = math.cos(r), math.sin(r)
	return s.x + c * lx + sn * lz, s.z - sn * lx + c * lz
end

-- NPC places of the story (S105) and the side arcs (S108): inside the existing avoid circles, on firm ground (names
-- differ from every site: /tparea looks at npcSpots first).
local NPC_SPOTS: { [string]: Types.NpcSpot } = {
	-- Sigrun before the abandoned trappers' cabin, on the left of its front (the snares stand on the right), 4+ studs
	-- from the drying racks, the lantern and the buried fire (Logic/FrostpeakGen/Valley trapperCamp)
	trapper = { x = -534, z = -160, facing = 210 },
	-- the ghost of Brother Halgrim in the Ice Watch's courtyard before the keep's door, facing the gate (R05: the
	-- model world_ice_watch_01's courtyard, Data/WorldModels ice_watch, north of its fire and off the line from the
	-- gate's squire, tests/npcplates.spec; the generated keep stood at x ~637)
	halgrim = { x = 607, z = 604, facing = 90 },
	-- S108: places of the side arc NPCs (Data/Npcs regionfolk), each inside an existing avoid circle (a site, a respawn
	-- point or the scout), 6+ studs from a road's edge, with a small camp behind it (Logic/FrostpeakGen/SideCamps);
	-- on the wiki since S109 (tests/frostpeak.spec S108).
	-- Ingrid between the horned cairn and the scout's brazier, facing the road
	cairn = { x = -676, z = -24, facing = 180 },
	-- Eskil on the lower bench of the Yeti Slopes (respawn point), facing the road up to the Grotto
	horn = { x = -226, z = -360, facing = 90 },
	-- Ragnvald by the Giants' Gate, north of the road, facing it
	skald = { x = 100, z = -32, facing = 180 },
	-- Torvi on the Frozen Lake's north shore (respawn point), off the ice, facing the lake
	icefisher = { x = 128, z = 412, facing = 180 },
	-- Gunnar at the edge of the Mammoth Graveyard on the side of the road to the Frozen Hold, facing the road
	bonecarver = { x = 262, z = -488, facing = 270 },
	-- Asmund between the patrol road and the Ice Watch's barred gate (the gatehouse stands at x 576), facing west
	squire = { x = 558, z = 574, facing = 90 },
	-- Vigdis at the foot of the Dragon Stairs (respawn point), south of the main road, facing it
	scholar = { x = 442, z = 30, facing = 0 },
}

-- Quest objects of the story (S105): invisible parts tagged QuestAnchor, inside the existing avoid circles; never added
-- to `avoid`. `rot` = the site's yaw (the frame of the client effects).
local function anchor(id: string, site: string, lx: number, lz: number, y: number): Types.QuestAnchor
	local x, z = atSite(site, lx, lz)
	return { id = id, x = x, z = z, y = y, rot = SITES[site].rot }
end

-- S108: an anchor of the side arcs at a map point of its own (like Areas/ashen `free`); `rot` turns the frame of its
-- client effect (local -Z towards the thing it stands by).
local function free(id: string, x: number, z: number, y: number, rot: number): Types.QuestAnchor
	return { id = id, x = x, z = z, y = y, rot = rot }
end

local QUEST_ANCHORS: { Types.QuestAnchor } = {
	anchor("climbers_camp", "climbersCamp", 0, -6, 1), -- before the torn tent of the fallen climbers
	anchor("hunting_camp", "huntingCamp", 0, -10, 1), -- the heap of the order's armour, between the giants' huts
	anchor("crystal_garden", "crystals", 0, -26, 1.5), -- (2026-12-24: 9 studs out from under the blocks) on the lake's open ice before the crystals' cave
	-- between two offering altars (the brazier stands in the middle, the altars on a ring of 9)
	anchor("temple_altars", "offeringAltars", -2.2, -5.6, 1.5),
	-- 4 studs before the colossus's plinth (Logic/FrostpeakGen/Temple: its front at local z -1.6), in the sanctuary
	anchor("temple_colossus", "sanctuary", 0, -5.6, 1.5),
	anchor("wyrm_obelisk", "wyrmObelisk", 0, -5, 1.5), -- before the dragonspawn's obelisk
	-- the Rite Circle (Logic/FrostpeakGen/Rite): the edge of the ring before the altar, and right before the altar with
	-- the Heart of Winter (the altar's front at local z -2); 5 studs apart, no prompt over the other
	anchor("summit_rite", "summitRite", 0, -9, 1.5),
	anchor("summit_thorn", "summitRite", 0, -4, 2),
	-- Quest objects of the Frost Peaks side arcs (S108): invisible parts tagged QuestAnchor, inside the existing avoid
	-- circles or 12+ studs from every group; never added to `avoid` (groups and nodes stay as they are).
	free("fp_cairn_ribbons", -651, -26, 1.5, 270), -- before the horned cairn (its front looks west)
	free("fp_howl_offering", -695, 275, 1, 204), -- at the Howling Rock, on the side of the trail to the Harpy Tarn
	free("fp_snare_1", -566, -180, 1, 0), -- three snares at the edge of the trappers' camp
	free("fp_snare_2", -540, -188, 1, 0),
	free("fp_snare_3", -528, -160, 1, 0),
	free("fp_trapper_sledge", -561, -165, 1, 297), -- beside the sledge with the cracked runner
	free("fp_avalanche_horn", -94, -537, 1, 341), -- the foot of the avalanche cone, off its blocks of snow
	free("fp_boulders_1", -374, -528, 1, 0), -- round the heaps of throwing boulders on the middle bench
	free("fp_boulders_2", -374, -512, 1, 0),
	free("fp_boulders_3", -361, -520, 1, 0),
	-- the north colossus sits on the spur (no ground to stand on before it): its foot on the gentle south side
	free("fp_colossus_north", 94, -66, 1.5, 0),
	free("fp_colossus_south", 80, 56, 1.5, 270), -- before the south colossus's plinth
	free("fp_saga_stone", 78, 0, 1.5, 166), -- the colossus's fallen head by the road
	free("fp_frozen_boat", 201, 565, 1, 101), -- by the frozen boat's side, on the lake's ice
	free("fp_hoard_1", 100, 673, 1, 15), -- by the blocks of the hoard in the ice: the chest
	free("fp_hoard_2", 85, 668, 1, 304), -- the shield
	free("fp_hoard_3", 84, 651, 1, 230), -- the sword
	-- by the north cairn outside the graveyard's tusk gate (R11: the model's gate, Data/WorldModels mammoth_graveyard;
	-- the procedural tusk arch over the road was at 285, -470)
	free("fp_tusk_arch", 224, -476, 1, 252),
	free("fp_watch_shield_1", 566, 551, 2, 270), -- the Ice Watch's outer west wall, north of the gate
	free("fp_watch_shield_2", 566, 638, 2, 270), -- south of the gate
	free("fp_watch_shield_3", 566, 537, 2, 270), -- the wall's north end (its south tower is no place for a shield)
	free("fp_watch_gate", 564, 596, 1, 270), -- before the barred gate, where the lake road ends
	free("fp_brood_1", 566, -707, 1, 30), -- before the mouths of the three wyrm burrows
	free("fp_brood_2", 590, -691, 1, 50),
	free("fp_brood_3", 614, -703, 1, 70),
}

local data: Types.MapAreas = {
	map = "frostpeak",
	roads = {
		-- the main road: portals -> valley -> the Step -> the pass through the Giants' Gate -> temple -> Glacier Heart
		{
			-- 2026-12-08: from the arch at the end of its pass (Data/Terrain/frostpeak `rim`)
			points = { -892, 2, -852, 4, -790, 0, -480, 20, -200, 0, 0, 0, 260, -40, 500, 0, 720, 0 },
			width = 14,
			material = "Ground",
		},
		-- from the city portal (2026-12-08: through its pass)
		{ points = { -892, 160, -852, 158, -790, 160, -480, 20 }, width = 10, material = "Ground" },
		{ points = { -200, 0, -260, -460, -300, -720 }, width = 10, material = "Salt" }, -- up the Yeti Slopes to the Grotto
		{ points = { 0, 0, 120, 440 }, width = 10, material = "Salt" }, -- over the South Ridge's saddle to the lake
		{ points = { 260, -40, 300, -720 }, width = 8, material = "Salt" }, -- across the tundra to the Frozen Hold
		-- S47: the trail to the Harpy Tarn (east bank of the Ice Brook), the patrol road along the lake's north shore
		-- to the Ice Watch's gate and round its walls, the Bone Trail from the tundra onto the Wyrm Spire's plateau
		{ points = { -480, 20, -540, 180, -560, 330, -550, 470, -530, 548 }, width = 8, material = "Salt" },
		{
			points = { 120, 440, 260, 436, 400, 462, 500, 520, 530, 572, 562, 596 },
			width = 10,
			material = "Cobblestone",
		},
		{
			-- 2026-12-23: the Ice Watch's patrol road without its north side (the world boss's barrow stands there): from the
			-- gate round the south and the east walls and on to the barrow's southern way in, down to its floor's edge
			points = {
				548,
				594,
				520,
				630,
				518,
				690,
				560,
				734,
				690,
				742,
				740,
				700,
				756,
				600,
				836,
				574,
				798,
				472,
				768,
				409,
			},
			width = 8,
			material = "Cobblestone",
		},
		{ points = { 290, -560, 420, -540, 540, -522, 612, -503 }, width = 8, material = "Salt" },
		-- the spur from the Grotto road to the Yeti Caves' gate of ice (Data/WorldModels yeti_caves), on the top bench
		{ points = { -266, -648, -268, -684, -271, -698, -281, -713, -300, -718 }, width = 8, material = "Salt" },
		-- the spur from the patrol road down the shore's ramp (Data/Terrain/frostpeak ramps) to the Crystal Heart
		{ points = { 306, 445, 306, 547 }, width = 8, material = "Salt" },
		-- the spur from the pass road to the Frost Giants' Hold's gate (Data/WorldModels giants_hold)
		{ points = { 260, -40, 260, 6 }, width = 14, material = "Salt" },
		-- 2026-12-23: Hrimvald's barrow (Data/WorldModels hrimvald_barrow): from the lake road's bend up the main way in,
		-- and from the temple's procession road past the respawn point and the altars down the northern one; both reach
		-- the floor's edge
		{ points = { 424, 476, 440, 406, 552, 356 }, width = 10, material = "Cobblestone" },
		{ points = { 676, 5, 664, 44, 655, 101, 663, 169 }, width = 8, material = "Salt" },
	},
	-- Only the ice holes: open water in the frozen lakes (Data/Terrain/frostpeak frozenLakes).
	lakes = {
		{ x = 166, z = 584, r = 20 }, -- the Frozen Lake's ice hole by the frozen boat
		{ x = -560, z = 622, r = 18 }, -- the Harpy Tarn's ice hole
	},
	streams = {
		{
			-- the Ice Brook: from the small glacier in the north-west corner south under both portal roads into the
			-- Harpy Tarn; frozen over (a flat top of ice)
			id = "iceBrook",
			points = {
				-636,
				-664,
				-626,
				-560,
				-614,
				-420,
				-616,
				-280,
				-610,
				-140,
				-610,
				10,
				-614,
				80,
				-620,
				200,
				-612,
				330,
				-600,
				450,
				-586,
				560,
			},
			widths = { 6, 7, 8, 8, 9, 9, 9, 10, 10, 10, 10 },
			bank = 6,
			depth = 1.6,
			into = "lake",
			frozen = true,
		},
	},
	avoid = {
		{ x = -770, z = 0, r = 60 }, -- Ashen portal
		{ x = -770, z = 160, r = 60 }, -- city portal
		{ x = -690, z = -36, r = 24 }, -- the scout
		-- respawn points (Data/Terrain/frostpeak respawns)
		{ x = -700, z = 56, r = 40 },
		{ x = -236, z = -340, r = 35 },
		{ x = -130, z = 40, r = 35 },
		{ x = 108, z = 420, r = 35 },
		-- (the respawn at 430, 44; its circle 7 studs east of it, off the giants' hold's corner tower)
		{ x = 437, z = 44, r = 35 },
		{ x = 690, z = 44, r = 35 },
		{ x = 330, z = -430, r = 35 },
		-- buildings and landmarks (the Hall of Thrones and the hunting camp by their single buildings)
		at("entryCairn", 10),
		at("trapperCamp", 30),
		at("howlRock", 16),
		at("leopardLedge", 14),
		at("iceWolfValley", 135), -- the ice wolf, the split glacier and the dens (Data/WorldModels ice_wolf_valley)
		at("yetiDen", 125), -- the Yeti Caves' cliff, bowl and firs (Data/WorldModels yeti_caves)
		at("avalanche", 30),
		at("yetiBoulders", 16),
		at("harpyQueen", 34),
		at("harpyRocks", 124), -- R09: the rock's plateau, ramp and spires
		at("trapperLodge", 72), -- R10: the trappers' camp, a safe place (Data/WorldModels trapper_camp)
		at("climbersCamp", 22),
		at("giantsGate", 36),
		{ x = 262, z = 150, r = 205 }, -- the Frost Giants' Hold with the Hall of Thrones (Data/WorldModels giants_hold)
		at("boulderField", 16),
		at("frozenBoat", 16),
		at("frozenFalls", 30),
		at("crystals", 115), -- the Crystal Heart (Data/WorldModels crystal_heart)
		at("iceHoard", 20),
		at("mammothGraveyard", 164), -- R11: the model's skeletons, camp and gate (Data/WorldModels mammoth_graveyard)
		-- R11: Gunnar and his camp between the graveyard's gate and the road (the graveyard's old circle held them)
		{ x = 260, z = -488, r = 12 },
		at("huntingCamp", 30),
		at("dragonStairs", 24),
		at("sanctuary", 128), -- the temple and its field (Data/WorldModels dragon_temple)
		at("offeringAltars", 24),
		at("glacierMouth", 40),
		at("icewatchGate", 24),
		at("keep", 110), -- the Ice Watch (Data/WorldModels ice_watch)
		{ x = 583, z = 680, r = 70 }, -- its crag and the frozen knights' ground before the frozen fall
		-- the Frost Wyrms' Lair with the wyrm's bones and the obelisk: the bowl, its back, its north-west crag (Data/WorldModels
		-- wyrm_lair `keep`)
		{ x = 650, z = -484, r = 140 },
		{ x = 690, z = -492, r = 134 },
		{ x = 552, z = -582, r = 26 },
		at("wyrmBurrows", 26),
		at("wyrmObelisk", 14),
		at("summit", 110),
		-- 2026-12-23: Hrimvald's barrow (Data/WorldBoss, Data/WorldModels hrimvald_barrow): the ring of thrones, the hill
		{ x = 680, z = 304, r = 225 },
		{ x = 880, z = 223, r = 130 },
	},
	caves = {
		{ cave = "frostpeak_grotto", x = -300, z = -745, rot = 180 },
		{ cave = "frostpeak_hold", x = 300, z = -745, rot = 180 },
		{ cave = "frostpeak_cave", x = 745, z = 0, rot = 90 },
	},
	sites = SITES,
	npcSpots = NPC_SPOTS, -- S105, S108
	questAnchors = QUEST_ANCHORS, -- S105, S108
	areas = {
		{
			id = "frostpeak_valley",
			nameKey = "area.frostpeak_valley",
			lv = { 70, 75 },
			kinds = { "iceWolf", "snowLeopard" },
			rect = { -760, -330, -420, 420 },
			groups = 8,
			arrive = { x = -682, z = 7 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.trapperCamp.x, z = SITES.trapperCamp.z },
			decor = "snowforest",
		},
		{
			id = "frostpeak_slopes",
			nameKey = "area.frostpeak_slopes",
			lv = { 71, 80 }, -- S94: from 71 (a second hunting ground on 71-73)
			kinds = { "yeti", "snowLeopard" },
			rect = { -480, -780, -20, -340 },
			groups = 7,
			profile = "exp", -- S33: yeti families on the slopes
			arrive = { x = -249, z = -374 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.yetiDen.x, z = SITES.yetiDen.z },
			decor = "snowfield",
		},
		{
			id = "frostpeak_harpyrocks",
			nameKey = "area.frostpeak_harpyrocks",
			lv = { 76, 83 },
			kinds = { "peakHarpy", "yeti" },
			rect = { -760, 440, -200, 780 },
			groups = 6,
			profile = "loot", -- S33: nests full of fallen climbers' gear
			arrive = { x = -551, z = 456 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.harpyQueen.x, z = SITES.harpyQueen.z },
			decor = "harpyrocks",
		},
		{
			id = "frostpeak_pass",
			nameKey = "area.frostpeak_pass",
			lv = { 78, 86 },
			kinds = { "frostGiant", "peakHarpy" },
			rect = { -200, -240, 400, 310 }, -- 2026-12-23: with the whole giants' hold
			groups = 7,
			arrive = { x = -184, z = 0 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.giantsGate.x, z = SITES.giantsGate.z },
			decor = "giants",
		},
		{
			id = "frostpeak_lake",
			nameKey = "area.frostpeak_lake",
			lv = { 82, 90 },
			kinds = { "iceElemental", "iceMammoth" },
			rect = { -60, 400, 420, 780 },
			groups = 6,
			profile = "loot", -- S33: things frozen in the ice
			arrive = { x = 405, z = 465 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.frozenBoat.x, z = SITES.frozenBoat.z },
			decor = "icelake",
		},
		{
			id = "frostpeak_tundra",
			nameKey = "area.frostpeak_tundra",
			lv = { 82, 89 },
			kinds = { "iceMammoth", "frostGiant" },
			rect = { 0, -780, 480, -320 },
			groups = 6,
			profile = "exp", -- S33: mammoth herds
			arrive = { x = 277, z = -336 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.mammothGraveyard.x, z = SITES.mammothGraveyard.z },
			decor = "tundra",
		},
		{
			id = "frostpeak_temple",
			nameKey = "area.frostpeak_temple",
			lv = { 85, 95 },
			kinds = { "dragonspawn", "frozenKnight" },
			rect = { 400, -300, 780, 320 },
			groups = 7,
			profile = "gold", -- S33: the temple's offerings
			arrive = { x = 417, z = -14 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.dragonStairs.x, z = SITES.dragonStairs.z },
			decor = "dragontemple",
		},
		{
			id = "frostpeak_icewatch",
			nameKey = "area.frostpeak_icewatch",
			lv = { 88, 100 }, -- S94: to 100 (a second hunting ground on 96-100)
			kinds = { "frozenKnight", "iceWraith", "iceElemental" },
			mix = { frozenKnight = 0.5, iceWraith = 0.3, iceElemental = 0.2 },
			rect = { 440, 340, 780, 780 },
			groups = 5,
			roll = 2, -- 2026-12-23: its groups round the larger fortress, off the arrival point
			profile = "exp", -- S33: the watch's patrols
			arrive = { x = 455, z = 399 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.icewatchGate.x, z = SITES.icewatchGate.z },
			decor = "icefort",
		},
		{
			id = "frostpeak_wyrmspire",
			nameKey = "area.frostpeak_wyrmspire",
			lv = { 94, 100 },
			kinds = { "frostWyrm", "dragonspawn" },
			mix = { frostWyrm = 0.6, dragonspawn = 0.4 },
			rect = { 500, -780, 780, -320 },
			groups = 5,
			roll = 6, -- 2026-12-24: its groups all round the Frost Wyrms' Lair, more dragonspawn than wyrms
			arrive = { x = 516, z = -526 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.wyrmBones.x, z = SITES.wyrmBones.z },
			foe = { x = 586, z = -524 }, -- under the ribs of the lair's gate, before the wyrms' plaza (20 studs free round it)
			decor = "wyrmpeak",
		},
	},
	-- S134i: Elite II hideouts, the frozen camps (Logic/WorldGen/Lairs "frozencamp"); places picked off roads, ice,
	-- crevasses, buildings and every area group (no group moved), facing the nearest road.
	-- 2026-12-08: the groups keep the old 1600 square's draws (the land grew past it, Logic/MapRim)
	spawnFrame = 1600,
	lairs = {
		-- 2026-12-23: the snow leopard's den stands in the Ice Wolves' Valley, on the field before its north dens (was a
		-- snowed-in camp in a fold of the valley's west side, -554, -34)
		WorldModels.hideout("frostpeak", "ice_wolf_valley", {
			id = "frostpeak_frozencamp",
			nameKey = "lair.frostpeak_frozencamp.name",
			area = "frostpeak_valley",
			rot = 90,
			lv = { 73, 75 },
			elite2 = "snowLeopard",
			guards = { "snowLeopard", "iceWolf" },
			guardGroups = 2,
			nodes = { "vein_mithril", "bush_frostleaf" },
			theme = "frozencamp",
		}),
		-- 2026-12-23: the tusk hunters' last camp stands in the Mammoth Graveyard, in the open snow behind the great
		-- skull's right tusk (was on the open tundra at 242, -598)
		WorldModels.hideout("frostpeak", "mammoth_graveyard", {
			id = "frostpeak_tuskcamp",
			nameKey = "lair.frostpeak_tuskcamp.name",
			area = "frostpeak_tundra",
			rot = 270,
			lv = { 83, 85 },
			elite2 = "iceMammoth",
			guards = { "iceMammoth", "frostGiant" },
			guardGroups = 2,
			nodes = { "vein_adamantite", "bush_frostleaf", "vein_mithril" },
			theme = "frozencamp",
		}),
		{
			id = "frostpeak_buriedcamp", -- a buried pilgrims' camp below the temple terraces
			nameKey = "lair.frostpeak_buriedcamp.name",
			area = "frostpeak_temple",
			x = 546,
			z = 50,
			r = 22,
			rot = 0,
			lv = { 93, 95 },
			elite2 = "dragonspawn",
			guards = { "dragonspawn", "frozenKnight" },
			guardGroups = 3,
			nodes = { "vein_adamantite", "bush_frostleaf" },
			theme = "frozencamp",
		},
	},
}

return data

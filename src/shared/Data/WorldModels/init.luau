--!strict
-- The landmark models of the open world (swiat R03/R04, owner-accepted 2026-12-17; docs/zespol/swiat/PLAN.md §9):
-- where each Blender model stands, how it meets the ground and what it keeps clear. Their geometry (box, colours,
-- collision, lights) is generated from the art: Models/<name>.luau (tools/kit/world_models.py). Placed by
-- World/WorldModelWriter with the open-world prototype on (Data/WorldLayout.proto) and the model imported into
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

local Types = require("@self/Types")

export type Placement = Types.Placement
export type Geo = Types.Geo
export type Pad = Types.Pad

local GEO: { [string]: Geo } = {
	world_windmill_01 = require("@self/Models/world_windmill_01") :: any,
	world_heart_tree_01 = require("@self/Models/world_heart_tree_01") :: any,
	world_volcano_01 = require("@self/Models/world_volcano_01") :: any,
	world_wyrm_spire_01 = require("@self/Models/world_wyrm_spire_01") :: any,
	world_gorge_tower_01 = require("@self/Models/world_gorge_tower_01") :: any,
	world_burnt_ford_01 = require("@self/Models/world_burnt_ford_01") :: any,
	world_ash_guardians_01 = require("@self/Models/world_ash_guardians_01") :: any,
}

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
}

return table.freeze({
	placements = PLACEMENTS,
	geo = GEO,
})

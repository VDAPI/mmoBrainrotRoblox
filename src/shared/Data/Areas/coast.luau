--!strict
-- Wybrzeże Mgieł (Mist Coast, docs/zespol/swiat/PLAN.md §2 v3, `img/v3/wybrzeze.png`): the coast south of Mill Vale
-- (Data/Lands millvale), map-relative studs (x east, z south; world = local + (-200, 2952), Data/WorldLayout). The
-- north edge (z -752) is Mill Vale's south edge: pass 8 Nadmorski Trakt comes over the south hills in a canyon at x 350
-- (Data/WorldWays `nadmorski_trakt`), the Meadows' river (Mill Vale's pond outflow) in a gorge at x -128. The uplands
-- (heath and seaside pines) fall to the dunes and the beach; Port Mgieł stands on the water in the middle of the shore
-- (Data/WorldModels `port_mists`, a procedural placeholder until the model is imported: Logic/CoastGen), the river
-- meets the sea west of it under the stone bridge of the cove road, Zatoka Krabów (10-16) is the bay past the river,
-- Wrak Przemytników (14-20) the smugglers' wreck on the east beach, the lighthouse stands on the cape in the south-east.
-- The sea is `lakes`: big circles past the shore, the water out to the map's south edge (lakeLevel, Data/Terrain/coast).
-- Sites named crabCove and smugglerWreck keep their names: the Blender models of R10 replace the placeholders there.

local Types = require("./Types")

type Site = Types.Site

local SITES: { [string]: Site } = {
	-- Port Mgieł: the origin of the port model, on the water at the main pier's root, 40 studs out from the quay's
	-- face (the quay at z 260, the land town north of it, the piers south over the sea)
	port = { x = 0, z = 300, rot = 0 },
	-- R11: Latarnia na Cyplu (Data/WorldModels cape_lighthouse): the model's origin, the middle of the cape's table where
	-- the path from the wreck comes up (the gate north, the tower and the cape's tip south over the sea)
	lighthouse = { x = 500, z = 434, rot = 12 },
	-- R10: Zatoka Krabów (Data/WorldModels crab_cove): the model's origin, the water's level on the cove's axis at the
	-- middle of its beach's shore line; the gully north to the cove road's end, the cove open south to the bay
	crabCove = { x = -440, z = 146, rot = 0 },
	-- R10: Wrak Przemytników (Data/WorldModels smuggler_wreck): the model's origin, the water's level at the bow's break;
	-- the beach north-east, the cliff with the sea cave east-south-east where the cape begins
	smugglerWreck = { x = 356, z = 344, rot = 333 },
	-- (2026-12-23: the two back corners of that cliff, past the wreck's own avoid circle)
	wreckCliffSouth = { x = 405, z = 427, rot = 333 },
	wreckCliffNorth = { x = 448, z = 330, rot = 333 },
	bridge = { x = -251, z = 118, rot = 74 }, -- the stone bridge of the cove road over the river (Data/Terrain crossings)
	traktCairn = { x = 334, z = -538, rot = 250 }, -- the trakt's milestone cairn where the road leaves the canyon
	watchpost = { x = -20, z = 152, rot = 180 }, -- the port's wagon stop by the trakt above the town (its plaza)
}

-- NPC places (Data/Npcs regionfolk): on the port's quay street (the land 3 over the water), off the model's collision
-- and every road's floor; the wagoner by the wagon stop above the town (Data/Outposts coast_port).
local NPC_SPOTS: { [string]: Types.NpcSpot } = {
	captain = { x = -12, z = 252, facing = 0 }, -- by the main pier's root, facing the town (voyages: "Wkrótce")
	angler = { x = 14, z = 252, facing = 0 }, -- the Master Angler's stall by the pier (rods, Data/Rods)
	-- 2026-12-22: the merchants (art/zespol/swiat/port-mgiel/WPISY.md: map x = minus its x, map z = 300 + its y). The stalls
	-- are solid boxes with their keeper's place inside, so the trader stands before the counter
	overseas = { x = 6.6, z = 235.5, facing = 90 }, -- the market's cloth stall, facing the trakt's way in (west)
	shipwright = { x = 65.7, z = 256, facing = 0 }, -- by the shipyard's corner, facing the quay street (north)
	fishmonger = { x = 78, z = 255, facing = 70 }, -- the street before the fish market, facing the way up from the town
}

local function at(name: string, r: number): Types.Circle
	local s = SITES[name]
	return { x = s.x, z = s.z, r = r }
end

local data: Types.MapAreas = {
	map = "coast",
	roads = {
		-- 1 Nadmorski Trakt: from the canyon in the north hills (the way's end) down the uplands to the port
		{
			points = {
				350,
				-744,
				342,
				-680,
				312,
				-580,
				250,
				-470,
				170,
				-350,
				100,
				-230,
				50,
				-100,
				16,
				30,
				0,
				130,
				0,
				192,
			},
			width = 14,
			material = "Ground",
		},
		-- 2 the cove road west over the river's stone bridge to Zatoka Krabów (R10: it ends before the gully down into
		-- the cove, Data/WorldModels crab_cove)
		{
			points = { 0, 192, -24, 192, -60, 190, -140, 172, -251, 118, -300, 98, -335, 64, -385, 36, -432, 28 },
			width = 10,
			material = "Ground",
		},
		-- 3 the beach road east to the wreck
		{ points = { 0, 192, 24, 192, 60, 188, 140, 176, 250, 196, 318, 246 }, width = 10, material = "Ground" },
		-- 4 the cape path from the wreck to the lighthouse (R10: behind the wreck's beach and round the land end of its
		-- cliff, Data/WorldModels smuggler_wreck; R11: it ends at the land edge of the lighthouse's cape, where the
		-- model's own path goes on to the yard's gate, Data/WorldModels cape_lighthouse)
		{ points = { 318, 246, 364, 258, 436, 286, 476, 340, 485, 370 }, width = 6, material = "Ground" },
	},
	-- the sea: circles past the shore (their union reaches the south edge everywhere)
	lakes = {
		{ x = 0, z = 1060, r = 800 },
		{ x = -420, z = 620, r = 480 }, -- Zatoka Krabów, the bay west of the river's mouth
		{ x = -700, z = 900, r = 600 },
		{ x = 700, z = 1000, r = 560 },
		{ x = 577, z = 459, r = 34 }, -- R11: the cove east of the cape (the lighthouse model's cliffs over the water)
	},
	streams = {
		{
			-- the Meadows' river: Mill Vale's pond outflow comes through the gorge in the north hills (Mill Vale's canyon
			-- runs on into it) and winds over the uplands to its mouth west of the port
			id = "river",
			points = {
				-128,
				-772,
				-122,
				-690,
				-114,
				-610,
				-140,
				-520,
				-180,
				-420,
				-212,
				-320,
				-232,
				-200,
				-244,
				-80,
				-250,
				20,
				-252,
				118,
				-248,
				200,
				-244,
				280,
			},
			widths = { 20, 20, 22, 22, 24, 24, 26, 26, 28, 28, 32, 36 },
			bank = 6,
			depth = 4,
			into = "lake",
		},
	},
	avoid = {
		at("port", 120), -- the port town and its piers (the model's footprint)
		{ x = -20, z = 155, r = 48 }, -- the wagon stop (Data/Outposts coast_port) and the respawn point above the town
		{ x = 318, z = -560, r = 35 }, -- the respawn point where the trakt leaves the canyon
		at("lighthouse", 72), -- R11: the cape, its cliffs, stairs and jetty (Data/WorldModels cape_lighthouse)
		at("bridge", 24),
		at("crabCove", 115), -- R10: the cove's cliffs, stacks and arch (Data/WorldModels crab_cove)
		-- R10: the wreck, its reef and the cliff with the cave (Data/WorldModels smuggler_wreck). 2026-12-23: 100 and the
		-- cliff's two back corners, not one wider circle, which took the corner of the lighthouse's own table
		at("smugglerWreck", 100),
		at("wreckCliffSouth", 23),
		at("wreckCliffNorth", 41), -- (wide: the area's arrival point stays off the path behind the cliff)
		at("traktCairn", 10),
	},
	caves = {},
	sites = SITES,
	npcSpots = NPC_SPOTS,
	questAnchors = {},
	areas = {
		{
			id = "coast_crabcove",
			nameKey = "area.coast_crabcove",
			lv = { 10, 16 },
			-- TODO(swiat): no crab kind exists yet; the cove's toads and gulls (carrion crows) stand in until a crab
			-- monster (Data/Monsters) is made
			kinds = { "swampToad", "carrionCrow" },
			rect = { -640, -60, -290, 150 },
			groups = 5,
			arrive = { x = -306, z = 106 }, -- S22: portal / map stone arrival (Logic/AreaArrival)
			landmark = { x = SITES.crabCove.x, z = SITES.crabCove.z },
			decor = "crabcove",
		},
		{
			id = "coast_wreck",
			nameKey = "area.coast_wreck",
			lv = { 14, 20 },
			-- TODO(swiat): smugglers of their own; the Meadows' bandits and goblin scouts stand in
			kinds = { "bandit", "goblinScout" },
			rect = { 200, 100, 470, 352 }, -- R10: the wreck's model stands at its south-east (sites.smugglerWreck)
			groups = 5,
			arrive = { x = 244, z = 195 }, -- S22: portal / map stone arrival (Logic/AreaArrival; R10: regenerated)
			profile = "loot", -- the smugglers' crates in the surf
			landmark = { x = SITES.smugglerWreck.x, z = SITES.smugglerWreck.z },
			decor = "wreck",
		},
	},
}

return data

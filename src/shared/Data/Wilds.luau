--!strict
-- The wilds (owner 2026-12-25: "monsters on every side, on most of the land, except where people live and trade"):
-- loose herds that walk the open country between the hunting grounds and all round the city. Balance numbers
-- (tools/balance_reasons.luau). Every ground is a rectangle with its levels and kinds; Logic/WildHerds plans one herd
-- per `cell` x `cell` studs of its free land (off villages, NPCs, wagon stops, fields, roads, water, the hunting
-- grounds' own rectangles). The routes are planned offline into Data/WildRoutes: run `lune run tools/wilds_gen.luau`
-- after every change here or of the land under them (tests/wilds.spec says when).
-- Levels rise away from the city's gates.

export type Ground = {
	id: string,
	map: string, -- the map its herds belong to
	land: string?, -- Data/Lands id: `rect` is land-relative (nil: map-relative)
	rect: { number }, -- { minX, minZ, maxX, maxZ }
	lv: { number }, -- { min, max } (narrowed to the herd's kinds)
	kinds: { string }, -- the kinds of its herds; every herd is led by one of them in turn
	cell: number, -- studs: one herd per cell x cell of free land
}

local Wilds = {
	size = table.freeze({ 2, 3 }), -- members of a herd ("loose groups"; Combat.pullLimit is 3 up to level 20)
	reach = 60, -- studs from the home to the rest points
	points = 4,
	speed = 3, -- studs per second of a walking herd
	pause = table.freeze({ 8, 18 }), -- seconds of rest at a rest point
	respawn = table.freeze({ 60, 60 }), -- owner 2026-12-24: ordinary monsters come back after a minute
	spacing = 6, -- studs between the members

	-- studs a herd's rest points keep off people
	keep = table.freeze({
		npc = 60, -- an NPC, a wagon stop, an arrival
		site = 45, -- a named place of a land (a hut, a shrine)
		village = 130, -- a village's or hamlet's green
		farm = 80, -- a farmstead or hamlet of the fields (Data/Farmland)
		field = 44, -- a crop strip: a herd at rest with its strolling members never stands in the crops (Data/FieldWatch)
		city = 110, -- the city's square
		ground = 20, -- a hunting ground's rectangle
	}),
	villages = table.freeze({ "village", "hamlet", "farm" }), -- land sites that are lived in

	grounds = {
		-- 2026-12-25: round the city the land is hunting grounds now (Data/Lands); herds walk what lies between them
		{
			id = "sheepdowns",
			map = "meadows",
			land = "sheepdowns",
			rect = { -448, -788, 448, 788 },
			lv = { 2, 6 },
			kinds = { "wolf", "lynx", "rabbit" },
			cell = 110,
		},
		{
			id = "millvale_north",
			map = "meadows",
			land = "millvale",
			rect = { -800, -800, 800, -300 },
			lv = { 1, 6 },
			kinds = { "wolf", "rabbit", "lynx" },
			cell = 130,
		},
		{
			id = "millvale_south",
			map = "meadows",
			land = "millvale",
			rect = { -800, -300, 800, 800 },
			lv = { 6, 11 },
			kinds = { "carrionCrow", "boar", "bandit" },
			cell = 130,
		},
		{
			id = "banditlands_east",
			map = "meadows",
			land = "banditlands",
			rect = { -88, -596, 1008, 596 },
			lv = { 10, 15 },
			kinds = { "bandit", "koboldMiner" },
			cell = 140,
		},
		-- Wybrzeze Mgiel: the uplands between the trakt, the cove and the wreck
		{
			id = "coast_uplands",
			map = "coast",
			rect = { -752, -752, 100, 260 },
			lv = { 10, 16 },
			kinds = { "carrionCrow", "bandit", "koboldMiner" },
			cell = 140,
		},
		{
			id = "coast_east",
			map = "coast",
			rect = { 100, -752, 752, 400 },
			lv = { 14, 20 },
			kinds = { "brownBear", "goblinScout", "smuggler" },
			cell = 140,
		},
		-- Stary Bor (2026-12-25): the woods round the foresters' hamlet and under the cult's fortress
		{
			id = "oldwood_middle",
			map = "duskwood",
			land = "oldwood",
			rect = { -640, -700, 712, 176 },
			lv = { 24, 30 },
			kinds = { "spectralStag", "ghoul", "werewolf" },
			cell = 130,
		},
		-- Kraina Zaru (2026-12-25): the waste round the caravanserai and behind the citadel
		{
			id = "emberlands_waste",
			map = "ashen",
			land = "emberlands",
			rect = { -712, -1000, 712, 1000 },
			lv = { 58, 66 },
			kinds = { "wyvern", "basilisk", "desertScorpion" },
			cell = 130,
		},
		-- Szronowa Dzicz (2026-12-25): the snows round the hunters' camp and behind the hold
		{
			id = "rimewilds_snows",
			map = "frostpeak",
			land = "rimewilds",
			rect = { -712, -992, 712, 992 },
			lv = { 72, 80 },
			kinds = { "iceWolf", "snowLeopard", "yeti" },
			cell = 130,
		},
	} :: { Ground },
}

return table.freeze(Wilds)

--!strict
-- The wilds (owner 2026-12-25: "monsters on every side, on most of the land, except where people live and trade"):
-- loose herds that walk the open country between the hunting grounds and all round the city. Balance numbers
-- (tools/balance_reasons.luau). Every ground is a rectangle with its levels and kinds; Logic/WildHerds plans one herd
-- per `cell` x `cell` studs of its free land (off villages, NPCs, wagon stops, fields, roads, water, the hunting
-- grounds' own rectangles). The routes are planned offline into Data/WildRoutes: run `lune run tools/wilds_gen.luau`
-- after every change here or of the land under them (tests/wilds.spec says when).
-- Levels rise away from the city's gates. The three northern regions wait for their enlarged land.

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
		field = 44, -- a crop strip: a herd at rest with its strolling members never stands in the crops (Data/FieldWatch)
		city = 110, -- the city's square
		ground = 20, -- a hunting ground's rectangle
	}),
	villages = table.freeze({ "village", "hamlet", "farm" }), -- land sites that are lived in

	grounds = {
		-- Owcze Pastwiska, west of the city: wolves after the sheep, boars and crows up to Duskwood's rim
		{
			id = "sheepdowns_south",
			map = "meadows",
			land = "sheepdowns",
			rect = { -448, -100, 448, 788 },
			lv = { 2, 7 },
			kinds = { "wolf", "lynx", "boar" },
			cell = 110,
		},
		{
			id = "sheepdowns_north",
			map = "meadows",
			land = "sheepdowns",
			rect = { -448, -788, 448, -100 },
			lv = { 6, 12 },
			kinds = { "boar", "carrionCrow", "bandit" },
			cell = 130,
		},
		-- Podgorze, north of the city: the Wolf Gorge's robbers in the west, the kobolds of the mountains in the east
		{
			id = "foothills_west",
			map = "meadows",
			land = "foothills",
			rect = { -600, -188, 0, 188 },
			lv = { 6, 14 },
			kinds = { "boar", "bandit", "carrionCrow" },
			cell = 110,
		},
		{
			id = "foothills_east",
			map = "meadows",
			land = "foothills",
			rect = { 0, -188, 600, 188 },
			lv = { 6, 15 },
			kinds = { "boar", "koboldMiner", "carrionCrow" },
			cell = 90,
		},
		-- Dolina Mlynska, south of the city: from the gates' meadows down to the coast road's bears
		{
			id = "millvale_north",
			map = "meadows",
			land = "millvale",
			rect = { -400, -800, 800, -300 },
			lv = { 1, 6 },
			kinds = { "wolf", "rabbit", "lynx" },
			cell = 130,
		},
		{
			id = "millvale_wolfhills",
			map = "meadows",
			land = "millvale",
			rect = { -800, -800, -400, -200 },
			lv = { 3, 8 },
			kinds = { "wolf", "boar" },
			cell = 120,
		},
		{
			id = "millvale_pond",
			map = "meadows",
			land = "millvale",
			rect = { -800, -200, -150, 800 },
			lv = { 5, 11 },
			kinds = { "swampToad", "boar", "carrionCrow" },
			cell = 130,
		},
		{
			id = "millvale_crowfield",
			map = "meadows",
			land = "millvale",
			rect = { -150, -300, 800, 320 },
			lv = { 6, 12 },
			kinds = { "carrionCrow", "boar", "bandit" },
			cell = 130,
		},
		{
			id = "millvale_south",
			map = "meadows",
			land = "millvale",
			rect = { -150, 320, 800, 800 },
			lv = { 10, 16 },
			kinds = { "bandit", "goblinScout", "brownBear" },
			cell = 130,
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
	} :: { Ground },
}

return table.freeze(Wilds)

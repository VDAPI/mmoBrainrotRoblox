--!strict
-- Open world S2 (docs/zespol/swiat/PLAN.md §2 "Szybka podróż", owner 2026-12-15): the outposts and villages with a wagon
-- (stable) and its wagoner, one or more per map (every outpost or village has a wagon, owner 2026-12-22). The city stable is open from the start; every other outpost opens for a character when its
-- wagoner's quest "Oczyść szlak wozu" (Data/Quests/Wagon: kill monsters on the road from the previous outpost) is handed
-- in. Reaching the outpost alone opens nothing. Then a wagon takes the character between open outposts for a little
-- gold by world distance (Logic/Wagon.price, PRICE below), behind a short fade (FADE_SECONDS), through TravelService.
--
-- The one world (owner 2026-12-17): the wagons are built, the wagoners stand in the world (Data/Npcs `list`), their
-- quests are offered (Data/Quests `npcList`) and the stablemaster has the wagon button.
--
-- Every point is map-relative (x, z) on its own map (Data/Maps offsets place the maps; the S2 layout moved them); an
-- outpost in a land of the map (Data/Lands: the Mill Village, the four settlements of 2026-12-25) has them outside the map's square.
-- Spots: inside an existing avoid circle of Data/Areas (a respawn point by the region's west entry, where the walked way
-- or the old portal canyon lands), so no monster group or gathering node moves; flat, dry ground (tests/outposts.spec).
--   spot   where the wagoner stands (the city: the stablemaster's own place, Data/Town npcExtra) and its facing (yaw,
--          front (-sin, -cos) like Data/Npcs)
--   wagon  the wagon prop (a covered wagon with a mule, World/QuestWagon; front -Z turned by `rot`); nil = the stable
--          building is the station (the city). R05: the outpost set's wagon with two horses (Data/WorldModels
--          world_outpost_set_01, piece "woz") stands on this very spot (tests/worldmodels.spec), north of the road
--          inside its gate; the wagoner stands by its back wheel, facing along it, `land` beside the stable
--   land   where a ride ends, facing `spot` (between the wagon and the wagoner, off both)
--   npc    the wagoner (Data/Npcs id): a new one of OUTPOST_NPCS below, or an NPC who stands there already
--   quest  the Data/Quests/Wagon id that opens it (nil: always open)
--   from   the outpost the cleared road comes from (the quest's hunting grounds lie on that stretch)

local Town = require("./Town")

export type Point = { x: number, z: number }
export type Outpost = {
	id: string,
	map: string,
	nameKey: string,
	npc: string,
	spot: { x: number, z: number, facing: number },
	wagon: { x: number, z: number, rot: number }?,
	land: Point,
	quest: string?,
	from: string?,
}

-- A wagoner of a new outpost (Data/Npcs builds the figure from it; looks: Data/NpcLooks, Data/NpcStyles).
export type Wagoner = {
	id: string,
	outpost: string,
	colors: { body: string, accent: string },
	icon: string,
}

local stable = assert(Town.npcSpot("stablemaster"), "the stablemaster's spot (Data/Town npcExtra)")

local LIST: { Outpost } = {
	{
		-- the stable and wagon station inside the Merchants' Gate (Brama Kupiecka): the stablemaster runs the wagons
		id = "city_stable",
		map = "city",
		nameKey = "outpost.city_stable.name",
		npc = "stablemaster",
		spot = { x = stable.x, z = stable.z, facing = stable.facing },
		wagon = nil,
		land = { x = stable.x, z = stable.z - 12 },
	},
	{
		-- Meadows: the merchant post at the end of the west canyon (the city's Kupiecki road), by the timber gate's
		-- respawn point (avoid circle -700, 30 r 40), north of the merchant road
		id = "meadows_post",
		map = "meadows",
		nameKey = "outpost.meadows_post.name",
		npc = "wagoner_jarek",
		spot = { x = -758, z = 35, facing = 0 },
		wagon = { x = -762, z = 25, rot = 270 },
		land = { x = -772, z = 35 },
		quest = "wagon_meadows",
		from = "city_stable",
	},
	{
		-- Meadows: the Fisher's Haven on Toad Pond (Data/WorldModels fisher_haven): the wagon beside the end of the
		-- haven's road (-546, 364), before the model's roofed stop, its horses up the road; the wagoner between the
		-- wagon's back and the road (in the avoid circle of the haven, -506, 421 r 64)
		id = "fisher_haven",
		map = "meadows",
		nameKey = "outpost.fisher_haven.name",
		npc = "wagoner_radko",
		spot = { x = -542.4, z = 368.9, facing = 60 },
		wagon = { x = -534.4, z = 367.8, rot = 330.1 },
		land = { x = -547, z = 374 },
		quest = "wagon_haven",
		from = "meadows_post",
	},
	{
		-- Meadows: the Mill Village in the land south of the city (Data/Lands millvale, so the point is map-relative but
		-- outside the Meadows' square; land-relative = this + (1808, -1400), world = this + (1608, 0)). At the village's
		-- west edge, on the level grass south of the woodcutter's road, ~95 studs from the well and ~150 from the river:
		-- the wagon along the road, its horses towards the village and the Mill Road; the wagoner by its back, facing the
		-- road; Logic/LandGen keeps the spot clear of trees
		id = "mill_village",
		map = "meadows",
		nameKey = "outpost.mill_village.name",
		npc = "wagoner_lubawa",
		spot = { x = -2127.6, z = 1151.1, facing = 20 },
		wagon = { x = -2119, z = 1154.3, rot = 290 },
		land = { x = -2134.2, z = 1153.5 },
		quest = "wagon_mill",
		from = "city_stable",
	},
	{
		-- Meadows: the hamlet over Zbójecki Kanion (Data/Lands banditlands `wagonStop`; its x is the Meadows' own, z + 1604):
		-- on the level ground kept south-west of the green, the horses north to the road through the canyon, the wagoner
		-- between the wagon and the goats' trail
		id = "canyon_hamlet",
		map = "meadows",
		nameKey = "outpost.canyon_hamlet.name",
		npc = "wagoner_czcibor",
		spot = { x = 518.9, z = 1520.8, facing = 288 },
		wagon = { x = 511, z = 1516, rot = 18 },
		land = { x = 521, z = 1527.5 },
		quest = "wagon_canyon",
		from = "meadows_post",
	},
	{
		-- Duskwood: the forest settlement on the main road behind the Dusk Gate (respawn point -700, 52 r 40)
		id = "duskwood_settlement",
		map = "duskwood",
		nameKey = "outpost.duskwood_settlement.name",
		npc = "wagoner_mirko",
		spot = { x = -704.6, z = 42.8, facing = 356 },
		wagon = { x = -707.9, z = 32.5, rot = 266.2 },
		land = { x = -718.5, z = 41.8 },
		quest = "wagon_duskwood",
		from = "city_stable",
	},
	{
		-- Duskwood: the woodcutters' hamlet in Stary Bór (Data/Lands oldwood `woodWagon`; land-relative = this + (1688, 100)):
		-- south of the main road, the horses east along it, the wagoner between the wagon and the road
		id = "lumber_hamlet",
		map = "duskwood",
		nameKey = "outpost.lumber_hamlet.name",
		npc = "wagoner_przemko",
		spot = { x = -1270.5, z = 24.5, facing = 355.5 },
		wagon = { x = -1264, z = 31, rot = 265.5 },
		land = { x = -1277.5, z = 23.9 },
		quest = "wagon_lumber",
		from = "duskwood_settlement",
	},
	{
		-- Ashen: the caravan oasis where Spalony Bród comes in from Duskwood (respawn point -700, 52 r 40)
		id = "ashen_oasis",
		map = "ashen",
		nameKey = "outpost.ashen_oasis.name",
		npc = "wagoner_tamir",
		spot = { x = -686, z = 37, facing = 0 },
		wagon = { x = -690, z = 27, rot = 270 },
		land = { x = -700, z = 37 },
		quest = "wagon_ashen",
		from = "duskwood_settlement",
	},
	{
		-- Ashen: the caravanserai in Kraina Żaru (Data/Lands emberlands `emberWagon`; land-relative = this - (1688, 0)): west
		-- of its walls, north of the main road, the horses west along it, the wagoner by the wagon's back towards the gate
		id = "ember_caravanserai",
		map = "ashen",
		nameKey = "outpost.ember_caravanserai.name",
		npc = "wagoner_nasim",
		spot = { x = 1230.6, z = 77.4, facing = 198.8 },
		wagon = { x = 1222, z = 74, rot = 108.8 },
		land = { x = 1237.2, z = 75.2 },
		quest = "wagon_ember",
		from = "ashen_oasis",
	},
	{
		-- Frostpeak: the trappers' camp at the foot of the valley (respawn point -700, 56 r 40; Sigrun's cabin is up the
		-- valley at -534, -160)
		id = "frostpeak_camp",
		map = "frostpeak",
		nameKey = "outpost.frostpeak_camp.name",
		npc = "wagoner_ulfa",
		spot = { x = -704.5, z = 42.6, facing = 356 },
		wagon = { x = -707.8, z = 32.4, rot = 266.3 },
		land = { x = -718.4, z = 41.7 },
		quest = "wagon_frostpeak",
		from = "ashen_oasis",
	},
	{
		-- Frostpeak: the hunters' camp in Szronowa Dzicz (Data/Lands rimewilds `peakWagon`; land-relative = this + (1704, 0)):
		-- south of the main road, the horses east along it, the wagoner towards the camp
		id = "hunters_camp",
		map = "frostpeak",
		nameKey = "outpost.hunters_camp.name",
		npc = "wagoner_thora",
		spot = { x = -1287.1, z = 43.1, facing = 1.2 },
		wagon = { x = -1280, z = 49, rot = 271.2 },
		land = { x = -1294.1, z = 43.3 },
		quest = "wagon_hunters",
		from = "frostpeak_camp",
	},
	{
		-- Wybrzeże Mgieł: Port Mgieł's wagon stop on the trakt above the town (the outpost set's gate over the road at
		-- (0, 126), its plaza south; avoid circle -20, 155 r 48, the respawn point -10, 146)
		id = "coast_port",
		map = "coast",
		nameKey = "outpost.coast_port.name",
		npc = "wagoner_morwen",
		spot = { x = -37, z = 168, facing = 270 },
		wagon = { x = -27, z = 164, rot = 180 },
		land = { x = -37, z = 154 },
		quest = "wagon_coast",
		from = "city_stable",
	},
}

local WAGONERS: { Wagoner } = {
	{ id = "wagoner_jarek", outpost = "meadows_post", colors = { body = "#6B5A3A", accent = "#2E4A2E" }, icon = "Ω" },
	{ id = "wagoner_radko", outpost = "fisher_haven", colors = { body = "#4F5E4A", accent = "#C9A574" }, icon = "Ω" },
	{ id = "wagoner_lubawa", outpost = "mill_village", colors = { body = "#B8A888", accent = "#7A3B2E" }, icon = "Ω" },
	{
		id = "wagoner_mirko",
		outpost = "duskwood_settlement",
		colors = { body = "#4A4A36", accent = "#6B4A2B" },
		icon = "Ω",
	},
	{ id = "wagoner_tamir", outpost = "ashen_oasis", colors = { body = "#8A6A44", accent = "#A3282A" }, icon = "Ω" },
	{ id = "wagoner_ulfa", outpost = "frostpeak_camp", colors = { body = "#5A4A3E", accent = "#C9C2B0" }, icon = "Ω" },
	{
		id = "wagoner_czcibor",
		outpost = "canyon_hamlet",
		colors = { body = "#5C5040", accent = "#8A3B2A" },
		icon = "Ω",
	},
	{
		id = "wagoner_przemko",
		outpost = "lumber_hamlet",
		colors = { body = "#4E4632", accent = "#8A5A2E" },
		icon = "Ω",
	},
	{
		id = "wagoner_nasim",
		outpost = "ember_caravanserai",
		colors = { body = "#9A7448", accent = "#4E6E6A" },
		icon = "Ω",
	},
	{ id = "wagoner_thora", outpost = "hunters_camp", colors = { body = "#56606A", accent = "#D8C8A0" }, icon = "Ω" },
	{ id = "wagoner_morwen", outpost = "coast_port", colors = { body = "#2F4652", accent = "#C9A574" }, icon = "Ω" },
}

local byId: { [string]: Outpost } = {}
local byNpc: { [string]: Outpost } = {}
for _, outpost in LIST do
	byId[outpost.id] = outpost
	byNpc[outpost.npc] = outpost
end

return table.freeze({
	list = LIST,
	byId = byId,
	byNpc = byNpc,
	WAGONERS = WAGONERS,
	-- Owner 2026-12-15 / map audit: a ride costs 10-60 gold by the world distance between the two outposts, linear from
	-- `near` studs (and less: min) to `far` studs (and more: max). The S2 layout's pairs run ~480 (city - Meadows, 11
	-- gold) to ~4350 studs (Meadows - Frostpeak, 59 gold): a small fee against the level's income, never a wall.
	PRICE = table.freeze({ min = 10, max = 60, near = 400, far = 4400 }),
	-- map audit: the screen fades to black over these seconds before the teleport (a channel: moving or a hit cancels)
	FADE_SECONDS = 3,
	-- the server's reach to a wagon (studs, flat), besides the wagoner's own (Data/Npcs INTERACT_RANGE)
	WAGON_RANGE = 16,
})

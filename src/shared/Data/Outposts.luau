--!strict
-- Open world S2 (docs/zespol/swiat/PLAN.md §2 "Szybka podróż", owner 2026-12-15): one outpost per region with a wagon
-- (stable) and its wagoner. The city stable is open from the start; every other outpost opens for a character when its
-- wagoner's quest "Oczyść szlak wozu" (Data/Quests/Wagon: kill monsters on the road from the previous outpost) is handed
-- in. Reaching the outpost alone opens nothing. Then a wagon takes the character between open outposts for a little
-- gold by world distance (Logic/Wagon.price, PRICE below), behind a short fade (FADE_SECONDS), through TravelService.
--
-- Prototype only (Data/WorldLayout.proto, Workspace attribute VaelOpenWorld): off, no wagon is built, no wagoner below
-- stands in the world (Data/Npcs keeps them out of `list`), no wagon quest is offered (Data/Quests keeps them out of
-- `npcList`) and the stablemaster has no wagon button: the live game is unchanged.
--
-- Every point is map-relative (x, z) on its own map (Data/Maps offsets place the maps; the S2 layout moved them).
-- Spots: inside an existing avoid circle of Data/Areas (a respawn point by the region's west entry, where the walked way
-- or the old portal canyon lands), so no monster group or gathering node moves; flat, dry ground (tests/outposts.spec).
--   spot   where the wagoner stands (the city: the stablemaster's own place, Data/Town npcExtra) and its facing (yaw,
--          front (-sin, -cos) like Data/Npcs)
--   wagon  the wagon prop (a covered wagon with a mule, World/QuestWagon; front -Z turned by `rot`); nil = the stable
--          building is the station (the city)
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
		spot = { x = -716, z = 54, facing = 0 },
		wagon = { x = -690, z = 56, rot = 90 },
		land = { x = -703, z = 44 },
		quest = "wagon_meadows",
		from = "city_stable",
	},
	{
		-- Duskwood: the forest settlement on the main road behind the Dusk Gate (respawn point -700, 52 r 40)
		id = "duskwood_settlement",
		map = "duskwood",
		nameKey = "outpost.duskwood_settlement.name",
		npc = "wagoner_mirko",
		spot = { x = -668, z = 94, facing = 0 }, -- 12-17 Studio: -716, 76 stood on the canyon wall, 24 above the wagon
		wagon = { x = -690, z = 78, rot = 90 },
		land = { x = -703, z = 66 },
		quest = "wagon_duskwood",
		from = "city_stable",
	},
	{
		-- Ashen: the caravan oasis where Spalony Bród comes in from Duskwood (respawn point -700, 52 r 40)
		id = "ashen_oasis",
		map = "ashen",
		nameKey = "outpost.ashen_oasis.name",
		npc = "wagoner_tamir",
		spot = { x = -668, z = 94, facing = 0 }, -- 12-17 Studio: -716, 76 stood on the canyon wall, 24 above the wagon
		wagon = { x = -690, z = 78, rot = 90 },
		land = { x = -703, z = 66 },
		quest = "wagon_ashen",
		from = "duskwood_settlement",
	},
	{
		-- Frostpeak: the trappers' camp at the foot of the valley (respawn point -700, 56 r 40; Sigrun's cabin is up the
		-- valley at -534, -160)
		id = "frostpeak_camp",
		map = "frostpeak",
		nameKey = "outpost.frostpeak_camp.name",
		npc = "wagoner_ulfa",
		spot = { x = -716, z = 80, facing = 0 },
		wagon = { x = -690, z = 82, rot = 90 },
		land = { x = -703, z = 70 },
		quest = "wagon_frostpeak",
		from = "ashen_oasis",
	},
}

local WAGONERS: { Wagoner } = {
	{ id = "wagoner_jarek", outpost = "meadows_post", colors = { body = "#6B5A3A", accent = "#2E4A2E" }, icon = "Ω" },
	{
		id = "wagoner_mirko",
		outpost = "duskwood_settlement",
		colors = { body = "#4A4A36", accent = "#6B4A2B" },
		icon = "Ω",
	},
	{ id = "wagoner_tamir", outpost = "ashen_oasis", colors = { body = "#8A6A44", accent = "#A3282A" }, icon = "Ω" },
	{ id = "wagoner_ulfa", outpost = "frostpeak_camp", colors = { body = "#5A4A3E", accent = "#C9C2B0" }, icon = "Ω" },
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

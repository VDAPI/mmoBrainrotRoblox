--!strict
-- Gathering nodes (DESIGN §12): ore veins (pickaxe, 2.5 s, respawn 60 s), herb bushes (no tool, 1.5 s,
-- respawn 45 s) and fishing spots (rod, minigame — see Data/Fish). Respawn is per player (2026-12-15: a gathered
-- node is spent only for the player who gathered it, Services/GatherService, Logic/GatherSpot).

export type LootEntry = { id: string, min: number, max: number, chance: number }

export type Category = "ore" | "herb" | "fishing"

export type NodeKind = {
	id: string,
	category: Category,
	tool: string?, -- item id required in the backpack
	time: number, -- hold time (s); fishing uses the minigame instead
	respawn: number, -- seconds a gathered node stays spent for the player who gathered it
	loot: { LootEntry },
	level: number, -- region level, for map placement (S08)
	look: { shape: "rock" | "bush" | "water", color: string, accent: string },
	nameKey: string,
	spot: string?, -- fishing: Data/Fish spot id
}

local kinds: { [string]: NodeKind } = {}
local list: { NodeKind } = {}

local function add(kind: NodeKind)
	kinds[kind.id] = kind
	table.insert(list, kind)
end

local ORES = {
	{ ore = "copper", level = 1, color = "#B87333" },
	{ ore = "iron", level = 20, color = "#8E8E93" },
	{ ore = "silver", level = 45, color = "#D8D8E0" },
	{ ore = "mithril", level = 70, color = "#7FD4E8" },
	{ ore = "adamantite", level = 90, color = "#5A3F7A" },
}
for _, ore in ORES do
	add({
		id = `vein_{ore.ore}`,
		category = "ore",
		tool = "pickaxe",
		time = 2.5,
		respawn = 60, -- S19 (was 90)
		loot = {
			{ id = `ore_{ore.ore}`, min = 1, max = 2, chance = 1 },
			{ id = "essence_dust", min = 1, max = 1, chance = 0.1 },
		},
		level = ore.level,
		look = { shape = "rock", color = "#6B6660", accent = ore.color },
		nameKey = `gather.vein_{ore.ore}`,
	})
end

local HERBS = {
	{ herb = "meadowsweet", level = 1, color = "#E8E4B0" },
	{ herb = "nightshade", level = 20, color = "#6B4A9A" },
	{ herb = "moonpetal", level = 30, color = "#E8E8FF" },
	{ herb = "firebloom", level = 45, color = "#FF7A1A" },
	{ herb = "frostleaf", level = 70, color = "#9FE0FF" },
}
for _, herb in HERBS do
	add({
		id = `bush_{herb.herb}`,
		category = "herb",
		tool = nil,
		time = 1.5,
		respawn = 45, -- S19 (was 60)
		loot = { { id = `herb_{herb.herb}`, min = 1, max = 2, chance = 1 } },
		level = herb.level,
		look = { shape = "bush", color = "#3F6B35", accent = herb.color },
		nameKey = `gather.bush_{herb.herb}`,
	})
end

-- Fishing spots: the catch is rolled from Data/Fish by spot id.
local SPOTS = {
	{ spot = "meadows", level = 1 },
	{ spot = "duskwood", level = 25 },
	{ spot = "ashen", level = 50 },
	{ spot = "frostpeak", level = 75 },
	-- owner 2026-12-15: Wybrzeże Mgieł (placed by the coast's generator in stage S2 of the open-world plan)
	{ spot = "coast_bay", level = 10 },
	{ spot = "coast_deep", level = 15 },
}
for _, spot in SPOTS do
	add({
		id = `fishing_{spot.spot}`,
		category = "fishing",
		tool = "fishing_rod",
		time = 0,
		respawn = 0,
		loot = {},
		level = spot.level,
		look = { shape = "water", color = "#2F6FA3", accent = "#9FD0F0" },
		nameKey = `gather.fishing_{spot.spot}`,
		spot = spot.spot,
	})
end

return table.freeze({
	kinds = kinds,
	list = list,
	get = function(id: string): NodeKind?
		return kinds[id]
	end,
	-- Interaction range (studs) and how far the player may move while gathering.
	RANGE = 10,
	MOVE_LIMIT = 3,
})

--!strict
-- Alchemist recipes (DESIGN §10): fixed results, real-time brewing, unlocked by character level.
-- Groups: blessings (5 lines x Common..Epic), scrolls and stones, material transmutation, resistance elixirs.

local Blessings = require("./Blessings")
local Bosses = require("./Bosses")

export type Ingredient = { id: string, n: number }

export type Group = "blessing" | "travel" | "material" | "elixir"

export type Recipe = {
	id: string,
	group: Group,
	result: { id: string, n: number },
	ingredients: { Ingredient },
	gold: number,
	time: number, -- seconds
	level: number, -- required character level
	-- 2026-12-10: the order's name in the queue is `alchemy.queue.<id>` (a short one), like the resistance elixirs'
	short: boolean?,
}

local list: { Recipe } = {}
local byId: { [string]: Recipe } = {}

local function add(recipe: Recipe)
	assert(byId[recipe.id] == nil, `duplicate recipe {recipe.id}`)
	byId[recipe.id] = recipe
	table.insert(list, recipe)
end

-- Blessings: herb by rarity + one ingredient typical for the line (+ essence shards from Rare up).
local BLESSING_LEVEL = { 1, 15, 35, 60 }
local BLESSING_GOLD = { 100, 400, 1500, 5000 }
-- S29: halved with the blessing duration (30 min); brewing never takes longer than the blessing lasts.
local BLESSING_MINUTES = { 3, 8, 15, 30 }
local BLESSING_HERB = { "herb_meadowsweet", "herb_nightshade", "herb_firebloom", "herb_frostleaf" }
local LINE_INGREDIENT: { [string]: string } = {
	warrior = "wolf_pelt",
	hunter = "spider_silk",
	sage = "herb_moonpetal",
	guardian = "ore_iron",
	fortune = "fish_goldfin",
}
-- S32: Common blessings use parts of the early Meadows (the line's own ingredient comes later).
local LINE_INGREDIENT_COMMON: { [string]: string } = {
	hunter = "toad_venom",
	guardian = "thick_hide",
	fortune = "crow_feather",
}
-- S92: Rare blessings (level 35) use the parts of the Dark Forest.
local LINE_INGREDIENT_RARE: { [string]: string } = {
	warrior = "werewolf_claw",
	hunter = "toad_venom",
	fortune = "crow_feather",
	sage = "ectoplasm",
	guardian = "cursed_bone",
}
-- S93: Epic blessings (level 60) use the parts of the Scorched Wastes (the Magma Shard's first recipe).
local LINE_INGREDIENT_EPIC: { [string]: string } = {
	warrior = "magma_shard",
	hunter = "toad_venom",
	sage = "cursed_bone",
	guardian = "thick_hide",
	fortune = "crow_feather",
}

for _, line in Blessings.lines do
	for rarity = 1, 4 do
		local ingredients: { Ingredient } = {
			{ id = BLESSING_HERB[rarity], n = 2 + rarity },
			{
				id = if rarity == 1
					then LINE_INGREDIENT_COMMON[line] or LINE_INGREDIENT[line]
					elseif rarity == 3 then LINE_INGREDIENT_RARE[line] or LINE_INGREDIENT[line]
					elseif rarity == 4 then LINE_INGREDIENT_EPIC[line] or LINE_INGREDIENT[line]
					else LINE_INGREDIENT[line],
				n = rarity,
			},
		}
		if rarity >= 3 then
			table.insert(ingredients, { id = "essence_shard", n = rarity - 2 })
		end
		add({
			id = `blessing_{line}_{rarity}`,
			group = "blessing",
			result = { id = `blessing_{line}_{rarity}`, n = 1 },
			ingredients = ingredients,
			gold = BLESSING_GOLD[rarity],
			time = BLESSING_MINUTES[rarity] * 60,
			level = BLESSING_LEVEL[rarity],
		})
	end
end

-- Scrolls and teleport stones
add({
	id = "scroll_protection",
	group = "travel",
	result = { id = "scroll_protection", n = 1 },
	ingredients = { { id = "essence_shard", n = 2 }, { id = "herb_moonpetal", n = 2 } },
	gold = 2000,
	time = 20 * 60,
	level = 20,
})
-- Owner 2026-12-10 ("the alchemist should craft sensible things, e.g. permanent stones, but very expensive, not
-- pebbles you can buy cheaply"): the cheap Map Stone and dungeon stone recipes are gone (the Portal Master sells
-- those for gold); the alchemist brews the everlasting stones instead (`*_perm`, never used up, each its own 30-min
-- rest, bound on pickup, Data/Items/Consumables), the gold-and-materials way to what the Portal Master sells for
-- Dragon Shards: a lot of gold, gathered ore and herbs, monster parts and Elite essence, hours of brewing.
add({
	id = "stone_return_perm",
	group = "travel",
	result = { id = "stone_return_perm", n = 1 },
	ingredients = {
		{ id = "ore_iron", n = 60 },
		{ id = "essence_shard", n = 30 },
		{ id = "rare_moonshard", n = 2 }, -- owner 2026-12-11: a premium item, dearer
	},
	gold = 150000,
	time = 3 * 3600,
	level = 25,
})
add({
	id = "stone_map_perm",
	group = "travel",
	result = { id = "stone_map_perm", n = 1 },
	ingredients = {
		{ id = "ore_silver", n = 90 },
		{ id = "essence_crystal", n = 10 },
		{ id = "rare_emberheart", n = 3 },
	},
	gold = 500000,
	time = 5 * 3600,
	level = 45,
})
add({
	id = "stone_dungeon_perm",
	group = "travel",
	result = { id = "stone_dungeon_perm", n = 1 },
	ingredients = {
		{ id = "ore_mithril", n = 90 },
		{ id = "legend_core", n = 2 },
		{ id = "rare_starmetal", n = 1 },
	},
	gold = 1200000,
	time = 6 * 3600,
	level = 70,
})

-- One everlasting stone per boss dungeon (DESIGN §3.2): the region's ore, herb and essence, from the level the
-- dungeon opens (S134c). Owner 2026-12-11 (a premium item): gold 5,000 x the dungeon's level, the region's rare
-- material in place of the herb (`herb` kept for reference).
type DungeonStone =
	{ region: string, level: number, ore: string, herb: string, essence: string, n: number, rare: string }
local DUNGEONS: { DungeonStone } = {
	{
		region = "meadows",
		level = 20,
		ore = "ore_copper",
		herb = "herb_meadowsweet",
		essence = "essence_shard",
		n = 16,
		rare = "rare_heartwood",
	},
	{
		region = "duskwood",
		level = 45,
		ore = "ore_iron",
		herb = "herb_nightshade",
		essence = "essence_shard",
		n = 30,
		rare = "rare_moonshard",
	},
	{
		region = "ashen",
		level = 70,
		ore = "ore_silver",
		herb = "herb_firebloom",
		essence = "essence_crystal",
		n = 6,
		rare = "rare_emberheart",
	},
	{
		region = "frostpeak",
		level = 100,
		ore = "ore_mithril",
		herb = "herb_frostleaf",
		essence = "essence_crystal",
		n = 12,
		rare = "rare_frostcore",
	},
}
for _, dungeon in DUNGEONS do
	local id = `stone_dungeon_{dungeon.region}_perm`
	add({
		id = id,
		group = "travel",
		result = { id = id, n = 1 },
		ingredients = {
			{ id = dungeon.ore, n = 60 },
			{ id = dungeon.essence, n = dungeon.n },
			{ id = dungeon.rare, n = 3 },
		},
		gold = dungeon.level * 5000,
		time = 4 * 3600,
		level = dungeon.level - Bosses.ENTRY_GAP, -- S134c: from the level the dungeon opens
		short = true, -- the four full names read "Wieczny Kamień Lochu: …" in the queue
	})
end

-- Transmutation (DESIGN §10): 10 Dust -> 1 Shard, 8 Shards -> 1 Crystal, 5 min.
add({
	id = "transmute_shard",
	group = "material",
	result = { id = "essence_shard", n = 1 },
	ingredients = { { id = "essence_dust", n = 10 } },
	gold = 50,
	time = 5 * 60,
	level = 20,
})
add({
	id = "transmute_crystal",
	group = "material",
	result = { id = "essence_crystal", n = 1 },
	ingredients = { { id = "essence_shard", n = 8 } },
	gold = 300,
	time = 5 * 60,
	level = 45,
})

-- Resistance elixirs (1 h, +15 %).
local ELIXIR_INGREDIENTS: { [string]: { Ingredient } } = {
	resFire = { { id = "herb_firebloom", n = 3 }, { id = "salamander_scale", n = 2 } },
	resIce = { { id = "herb_frostleaf", n = 3 }, { id = "yeti_fur", n = 2 } },
	resLightning = { { id = "herb_moonpetal", n = 2 }, { id = "fish_eel", n = 3 } },
	resPoison = { { id = "herb_nightshade", n = 3 }, { id = "spider_silk", n = 2 } },
}
-- S93: the fire elixir unlocks with its scale (salamanders from 45); the rest at 30. S94: the ice elixir with yeti
-- fur (the Frost Peaks from 70).
local ELIXIR_LEVEL: { [string]: number } = { resFire = 45, resIce = 70 }
for _, stat in Blessings.ELIXIRS do
	local id = `elixir_{stat}`
	add({
		id = id,
		group = "elixir",
		result = { id = id, n = 2 },
		ingredients = ELIXIR_INGREDIENTS[stat],
		gold = 400,
		time = 15 * 60,
		level = ELIXIR_LEVEL[stat] or 30,
	})
end

return table.freeze({
	list = list,
	byId = byId,
	get = function(id: string): Recipe?
		return byId[id]
	end,
	groups = { "blessing", "travel", "material", "elixir" } :: { Group },
	dungeons = DUNGEONS,
	-- Parallel orders (DESIGN §10); VIP adds one.
	QUEUE_SLOTS = 3,
	QUEUE_SLOTS_VIP = 4,
})

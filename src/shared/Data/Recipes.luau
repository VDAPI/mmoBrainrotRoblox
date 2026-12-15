--!strict
-- Alchemist recipes (DESIGN §10): fixed results, real-time brewing, unlocked by character level.
-- Groups: blessings (5 lines x Common..Epic), scrolls and stones, material transmutation, resistance elixirs.

local Blessings = require("./Blessings")
local Bosses = require("./Bosses")

-- Owner 2026-12-15 (fishing finds, Logic/Ingredients): `alt` may stand in for up to `altMax` of `n` (taken first)
export type Ingredient = { id: string, n: number, alt: string?, altMax: number? }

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
			{
				id = BLESSING_HERB[rarity],
				n = 2 + rarity,
				-- owner 2026-12-15: the Meadows' reed root (fishing find) stands in for the Meadowsweet
				alt = if rarity == 1 then "find_reedroot" else nil,
				altMax = if rarity == 1 then 2 + rarity else nil,
			},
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
	-- owner 2026-12-15: cuttlefish ink (deep-water find) stands in for one Moonpetal
	ingredients = {
		{ id = "essence_shard", n = 2 },
		{ id = "herb_moonpetal", n = 2, alt = "find_ink", altMax = 1 },
	},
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
-- Owner 2026-12-15 (audit R01 teleporty P2): the Everlasting Stone of Travel replaces the Everlasting Map Stone and the
-- five everlasting dungeon stones (a dungeon's entrance is one of its places), brewed as the cheapest of them was (the
-- Meadows dungeon's: from the level that dungeon opens). Owner 2026-12-15 evening: a prestige item, 200k gold (not 100k).
add({
	id = "stone_map_perm",
	group = "travel",
	result = { id = "stone_map_perm", n = 1 },
	ingredients = {
		{ id = "ore_copper", n = 60 },
		{ id = "essence_shard", n = 16 },
		{ id = "rare_heartwood", n = 3 },
	},
	gold = 200000,
	time = 4 * 3600,
	level = 20 - Bosses.ENTRY_GAP,
	short = true, -- "Everlasting Stone of Travel" and "... of Return" read alike in a narrow queue
})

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

-- Owner 2026-12-15 (round lowienie-R01): 5 shards fished from lava / an ice hole make the region's rare material
add({
	id = "transmute_emberheart",
	group = "material",
	result = { id = "rare_emberheart", n = 1 },
	ingredients = { { id = "find_ember_shard", n = 5 } },
	gold = 2000,
	time = 15 * 60,
	level = 45,
})
add({
	id = "transmute_frostcore",
	group = "material",
	result = { id = "rare_frostcore", n = 1 },
	ingredients = { { id = "find_frost_shard", n = 5 } },
	gold = 4000,
	time = 15 * 60,
	level = 70,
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
	-- Parallel orders (DESIGN §10); VIP adds one.
	QUEUE_SLOTS = 3,
	QUEUE_SLOTS_VIP = 4,
})

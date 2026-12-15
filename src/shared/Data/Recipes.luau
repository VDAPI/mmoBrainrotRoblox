--!strict
-- Alchemist recipes (DESIGN §10): fixed results, real-time brewing, unlocked by character level.
-- ALCH-1 (alchemia wariant B, owner 2026-12-15): three alchemists, each brewing its own groups (NPC_GROUPS): Ysolde
-- the blessings (5 lines x I..V), Fabian the Distiller herbal potions, resistance elixirs and weapon oils, Orvel the
-- Master of Transmutation the everlasting stones, the Scroll of Protection, essence transmutations and the rare
-- materials' exchange. One queue per character for all three (QUEUE_SLOTS), collected at any of them; an order may be
-- of 1, 3 or 5 (ORDER_SIZES: one queue place, cost, time and result x n), but never of a `single` recipe.

local Blessings = require("./Blessings")
local Bosses = require("./Bosses")
local Items = require("./Items")

export type Ingredient = { id: string, n: number }

export type Group = "blessing" | "potion" | "elixir" | "oil" | "travel" | "material" | "exchange"

-- ALCH-1: who brews each group (Data/Npcs ids, every one with the "alchemy" service)
local GROUP_NPC: { [string]: string } = {
	blessing = "alchemist",
	potion = "alchemist_distiller",
	elixir = "alchemist_distiller",
	oil = "alchemist_distiller",
	travel = "alchemist_transmuter",
	material = "alchemist_transmuter",
	exchange = "alchemist_transmuter",
}
-- the groups of each alchemist in their tab order
local NPC_GROUPS: { [string]: { Group } } = {
	alchemist = { "blessing" },
	alchemist_distiller = { "potion", "elixir", "oil" },
	alchemist_transmuter = { "travel", "material", "exchange" },
}

export type Recipe = {
	id: string,
	group: Group,
	npc: string, -- ALCH-1: the alchemist who brews it (GROUP_NPC)
	single: boolean?, -- ALCH-1: always one at a time (the everlasting stones: a second copy is worth nothing)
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

-- `npc` comes from the group (GROUP_NPC)
local function add(recipe: any)
	assert(byId[recipe.id] == nil, `duplicate recipe {recipe.id}`)
	recipe.npc = assert(GROUP_NPC[recipe.group], `recipe {recipe.id}: no alchemist brews {recipe.group}`)
	byId[recipe.id] = recipe
	table.insert(list, recipe)
end

-- Blessings: herb by rarity + one ingredient typical for the line (+ essence shards from Rare up).
-- ALCH-1 (audit P7): Legendary (V) from level 85 with the Frost Peaks' rare core and a Legend Core, 30 min.
local BLESSING_LEVEL = { 1, 15, 35, 60, 85 }
local BLESSING_GOLD = { 100, 400, 1500, 5000, 15000 }
-- S29: halved with the blessing duration (30 min); brewing never takes longer than the blessing lasts.
local BLESSING_MINUTES = { 3, 8, 15, 30, 30 }
-- ALCH-1 (audit P2): the herb of the tier's region and level: II the Meadowsweet (the Nightshade grows from 20),
-- III the Moonpetal (30) instead of the Firebloom (45), IV the Firebloom (45) instead of the Frostleaf (70), V the
-- Frostleaf.
local BLESSING_HERB = { "herb_meadowsweet", "herb_meadowsweet", "herb_moonpetal", "herb_firebloom", "herb_frostleaf" }
-- ALCH-1: Legendary takes no line part, the Frost Peaks' rare core and a Legend Core instead
local BLESSING_LEGENDARY: { Ingredient } = { { id = "rare_frostcore", n = 1 }, { id = "legend_core", n = 1 } }
local LINE_INGREDIENT: { [string]: string } = {
	warrior = "wolf_pelt",
	hunter = "spider_silk",
	sage = "goblin_ear", -- ALCH-1 (audit P2): the goblin shaman's ear (13) instead of the Moonpetal (30) at level 15
	guardian = "ore_iron",
	fortune = "fish_goldfin",
}
-- S32: Common blessings use parts of the early Meadows (the line's own ingredient comes later).
local LINE_INGREDIENT_COMMON: { [string]: string } = {
	hunter = "toad_venom",
	guardian = "thick_hide",
	fortune = "crow_feather",
}
-- S92: Rare blessings (level 35) use the parts of the Dark Forest (its bog serpent drops the venom, its blood bat the
-- feather).
local LINE_INGREDIENT_RARE: { [string]: string } = {
	warrior = "werewolf_claw",
	hunter = "toad_venom",
	fortune = "crow_feather",
	sage = "ectoplasm",
	guardian = "cursed_bone",
}
-- S93: Epic blessings (level 60) use the parts of the Scorched Wastes (the Magma Shard's first recipe; the basilisk
-- drops the venom, the waste hyena the hide, the ash vulture the feather, the desert mummy the bone).
local LINE_INGREDIENT_EPIC: { [string]: string } = {
	warrior = "magma_shard",
	hunter = "toad_venom",
	sage = "cursed_bone",
	guardian = "thick_hide",
	fortune = "crow_feather",
}

for _, line in Blessings.lines do
	for rarity = 1, 5 do
		local ingredients: { Ingredient } = { { id = BLESSING_HERB[rarity], n = 2 + rarity } }
		if rarity == 5 then
			for _, ingredient in BLESSING_LEGENDARY do
				table.insert(ingredients, ingredient)
			end
		else
			table.insert(ingredients, {
				id = if rarity == 1
					then LINE_INGREDIENT_COMMON[line] or LINE_INGREDIENT[line]
					elseif rarity == 3 then LINE_INGREDIENT_RARE[line] or LINE_INGREDIENT[line]
					elseif rarity == 4 then LINE_INGREDIENT_EPIC[line] or LINE_INGREDIENT[line]
					else LINE_INGREDIENT[line],
				n = rarity,
			})
		end
		if rarity == 3 or rarity == 4 then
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

-- ALCH-1 (wariant A/B): the distiller's Herbal Potions (Data/Items/Consumables herbal_*): a batch of POTION_BATCH for
-- the healer's price of as many ordinary potions plus the herbs of the potion's level; each restores more (the gain
-- is for gathering, not a discount: the gold still leaves the game).
local POTION_BATCH = 20
local POTION_HERBS = 6
local POTION_MINUTES = 10
local POTION_HERB: { [number]: string } = { [3] = "herb_meadowsweet", [4] = "herb_firebloom", [5] = "herb_frostleaf" }
for _, resource in { "hp", "mana", "energy" } do
	for _, quality in { 3, 4, 5 } do
		local id = `herbal_{resource}_{quality}`
		local shop = assert(Items.get(`potion_{resource}_{quality}`), `Recipes: no potion {resource} {quality}`)
		local def = assert(Items.get(id), `Recipes: no item {id}`)
		add({
			id = id,
			group = "potion",
			result = { id = id, n = POTION_BATCH },
			ingredients = { { id = POTION_HERB[quality], n = POTION_HERBS } },
			gold = (shop.buyPrice or 0) * POTION_BATCH,
			time = POTION_MINUTES * 60,
			level = def.level,
		})
	end
end

-- ALCH-1: weapon oils (Data/Blessings.OILS): the herb of the family's region, a part its monsters drop, gold.
local OIL_GOLD_PER_LEVEL = 50
local OIL_MINUTES = 10
local OIL_INGREDIENTS: { [string]: { Ingredient } } = {
	animal = { { id = "herb_meadowsweet", n = 4 }, { id = "thick_hide", n = 3 } }, -- lynx, bears, hyena, leopard
	beast = { { id = "herb_nightshade", n = 4 }, { id = "werewolf_claw", n = 3 } }, -- werewolf, rot ent
	humanoid = { { id = "herb_nightshade", n = 4 }, { id = "goblin_ear", n = 3 } }, -- bandits and goblins only
	undead = { { id = "herb_moonpetal", n = 4 }, { id = "ectoplasm", n = 3 } }, -- wraith, skeleton, specter
	elemental = { { id = "herb_firebloom", n = 4 }, { id = "golem_core", n = 2 } }, -- the golems only
	dragon = { { id = "herb_frostleaf", n = 4 }, { id = "frost_scale", n = 3 } }, -- dragonspawn, young dragon, wyrm
}
for _, oil in Blessings.OILS do
	local id = `oil_{oil.family}`
	add({
		id = id,
		group = "oil",
		result = { id = id, n = 1 },
		ingredients = assert(OIL_INGREDIENTS[oil.family], `Recipes: no oil ingredients for {oil.family}`),
		gold = OIL_GOLD_PER_LEVEL * oil.level,
		time = OIL_MINUTES * 60,
		level = oil.level,
	})
end

-- Scrolls and teleport stones
-- ALCH-1 (audit P6): the Scroll of Protection (for upgrading) stands with the transmutations ("Inne"), not with the
-- stones; (audit P2) the Nightshade of its level 20 in place of the Moonpetal (30).
add({
	id = "scroll_protection",
	group = "material",
	result = { id = "scroll_protection", n = 1 },
	ingredients = { { id = "essence_shard", n = 2 }, { id = "herb_nightshade", n = 2 } },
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
	gold = 200000, -- owner 2026-12-15 22:40: prestige item, 150-200k compromise (was 500k)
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

-- ALCH-1 (wariant A): the transmuter's exchange of the regions' rare materials, EXCHANGE_IN of a higher region's for
-- one of a lower region's (never up, never into the Frost Peaks' core, Star Metal or a Legend Core): a surplus of a
-- later region's material pays for an earlier recipe.
local EXCHANGE_IN = 3
local EXCHANGE_GOLD_PER_LEVEL = 100
local EXCHANGE_MINUTES = 10
local RARE_CHAIN = { "rare_heartwood", "rare_moonshard", "rare_emberheart", "rare_frostcore" }
local NEVER_EXCHANGED = { rare_frostcore = true, rare_starmetal = true, legend_core = true }
for to = 1, #RARE_CHAIN - 1 do
	local target = RARE_CHAIN[to]
	assert(not NEVER_EXCHANGED[target], `Recipes: {target} is never an exchange's result`)
	for from = to + 1, #RARE_CHAIN do
		local source = RARE_CHAIN[from]
		local def = assert(Items.get(source), `Recipes: no item {source}`)
		local level = def.tier or 1 -- a material's tier is its level (Data/Items/Materials)
		add({
			id = `exchange_{source}_{target}`,
			group = "exchange",
			result = { id = target, n = 1 },
			ingredients = { { id = source, n = EXCHANGE_IN } },
			gold = EXCHANGE_GOLD_PER_LEVEL * level,
			time = EXCHANGE_MINUTES * 60,
			level = level,
		})
	end
end

-- ALCH-1 (audit P3): an order of 1, 3 or 5 takes one queue place; its cost, time and result are x n
local ORDER_SIZES = table.freeze({ 1, 3, 5 })

-- ALCH-1: the everlasting stones are one at a time (a second copy is worth nothing)
for _, recipe in list do
	if string.sub(recipe.result.id, -5) == "_perm" then
		recipe.single = true
	end
end

return table.freeze({
	list = list,
	byId = byId,
	get = function(id: string): Recipe?
		return byId[id]
	end,
	groups = { "blessing", "potion", "elixir", "oil", "travel", "material", "exchange" } :: { Group },
	dungeons = DUNGEONS,
	-- Parallel orders (DESIGN §10); VIP adds one. ALCH-1: one queue for the three alchemists.
	QUEUE_SLOTS = 3,
	QUEUE_SLOTS_VIP = 4,
	ORDER_SIZES = ORDER_SIZES,
	NPC_GROUPS = NPC_GROUPS,
	-- ALCH-1: the groups an alchemist brews (empty for anyone else)
	groupsOf = function(npcId: string?): { Group }
		return if npcId then NPC_GROUPS[npcId] or {} else {}
	end,
	-- ALCH-1: an order's size: one of ORDER_SIZES (else 1), always 1 for a `single` recipe
	orderSize = function(recipe: Recipe, n: number?): number
		if recipe.single or n == nil or table.find(ORDER_SIZES, n) == nil then
			return 1
		end
		return n
	end,
})

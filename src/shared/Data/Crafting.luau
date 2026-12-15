--!strict
-- Blacksmith recipes (DESIGN §8). Owner 2026-12-10 ("crafting makes the items you can easily buy; it should make
-- better Unique / Heroic items from given ingredients, and ore must not be sold by NPCs, only mined or bought from
-- another player"): every equipment base type at every tier has two recipes, a Unique and a Heroic one. The result
-- rolls its random bonuses like a drop of that rarity (ItemRoll.rollItem); the rarity is guaranteed. Crafting stays
-- Unique / Heroic, and (owner 2026-12-11) Legendary for every base from tier 10 and Mythic chest armour from tier 20
-- (plus the named Mythic chest armours of the bosses): expensive, from the rare materials (`rare_*`, Elites, Elite IIs
-- and bosses) and the new monster parts of LEGEND_PARTS. Legendary / Mythic chest armour never drops (Data/LootRules
-- craftOnly); the smith is its only source. The class vendors keep the
-- Common items. Ingredients: the tier's ore (mined, Data/GatherNodes; no NPC sells ore since 2026-12-10), the
-- region's monster part of the slot group and essence (the Unique: Essence Shards from Elites;
-- the Heroic: Essence Crystals from Elite IIs and bosses). Everything except the gold comes from gathering, monsters
-- or the auction house.
-- Recipe id: Unique = item id ("sword1h_30"), Heroic = "h:" .. that id ("h:sword1h_30"), Legendary "l:", Mythic
-- "m:" ("m:unique_morvane_shroud" for a named one); mage weapons have one recipe per element ("wand_30:fire",
-- "h:wand_30:fire", S18).

local Bases = require("./Items/Bases")
local Items = require("./Items")
local LootRules = require("./LootRules")
local ValueData = require("./ItemValue")
local Elements = require("./Elements")
local Rarities = require("./Rarities")

export type Recipe = {
	id: string,
	item: string,
	level: number,
	rarity: number, -- the crafted item's rarity (Unique .. Mythic, owner 2026-12-10 / 2026-12-11)
	gold: number,
	materials: { Material },
	classes: { string }?,
	slot: string,
	el: string?, -- element of a crafted mage weapon (S18)
	named: boolean?, -- a named boss item (Items/Uniques) with its fixed bonuses (owner 2026-12-11)
}

-- Ore by tier band (DESIGN §12: copper .. adamantite by zone).
local function oreFor(tier: number): string
	if tier < 20 then
		return "ore_copper"
	elseif tier < 45 then
		return "ore_iron"
	elseif tier < 70 then
		return "ore_silver"
	elseif tier < 90 then
		return "ore_mithril"
	end
	return "ore_adamantite"
end

-- Region band of a tier: 1 Meadows (< 20), 2 Dark Forest (< 45), 3 Scorched Wastes (< 70), 4 Frost Peaks.
local function bandFor(tier: number): number
	if tier < 20 then
		return 1
	elseif tier < 45 then
		return 2
	elseif tier < 70 then
		return 3
	end
	return 4
end

-- The monster part of a slot group in a region (Data/LootTables PARTS): weapons from the region's beasts' claws and
-- tusks, armour from hides and scales, off-hands and jewellery from the casters' and fliers' parts.
local PARTS: { [string]: { string } } = {
	weapon = { "boar_tusk", "werewolf_claw", "magma_shard", "frost_scale" },
	offhand = { "spider_silk", "ectoplasm", "toad_venom", "cursed_bone" },
	armor = { "thick_hide", "thick_hide", "salamander_scale", "yeti_fur" },
	jewelry = { "crow_feather", "cursed_bone", "crow_feather", "frost_scale" },
}
local SLOT_GROUP: { [string]: string } = {
	weapon = "weapon",
	offhand = "offhand",
	helmet = "armor",
	armor = "armor",
	gloves = "armor",
	boots = "armor",
	necklace = "jewelry",
	ring = "jewelry",
	talisman = "jewelry",
}

-- Owner 2026-12-11: the Legendary recipes' part of a slot group in a region: the monster parts added that day (one
-- kind each, Data/LootTables EXTRA_PARTS) plus the wolf pelt and goblin ear of the Meadows, so every kind of the world
-- drops something the smith wants.
local LEGEND_PARTS: { [string]: { string } } = {
	weapon = { "bear_claw", "troll_tusk", "basilisk_fang", "giant_rune" },
	offhand = { "shaman_totem", "grave_dust", "imp_horn", "rime_crystal" },
	armor = { "wolf_pelt", "ent_bark", "wyvern_hide", "mammoth_hide" },
	jewelry = { "goblin_ear", "witch_charm", "golem_core", "harpy_plume" },
}
-- The rare material of each region (Elites, Elite IIs and the region's boss; Data/LootTables RARE)
local RARE = { "rare_heartwood", "rare_moonshard", "rare_emberheart", "rare_frostcore" }
local STARMETAL = "rare_starmetal"

-- Owner 2026-12-11 ("expensive, obviously"): the gold of a Legendary / Mythic recipe is its item's value x craftMul x
-- this, on top of the rare materials and Legend Cores.
local TOP_GOLD_MUL = 3
local LEGENDARY_FROM = 10 -- the lowest tier with Legendary recipes
local MYTHIC_FROM = 20 -- the lowest tier with Mythic (chest armour) recipes

-- Owner 2026-12-15 ("one smith upgrades, a weaponsmith forges weapons, an armourer forges armour"; a jeweller for the
-- jewellery, owner's pick): the three crafters of the Great Forge, each with the slot tabs of its window. The NPC's
-- service id is the crafter id (Data/Npcs); the server lets a recipe be forged only near the crafter of its slot.
export type CrafterGroup = { id: string, slots: { string } }
local CRAFTERS: { [string]: { CrafterGroup } } = {
	weaponsmith = {
		{ id = "weapon", slots = { "weapon" } },
		{ id = "offhand", slots = { "offhand" } },
	},
	armorer = {
		{ id = "helmet", slots = { "helmet" } },
		{ id = "armor", slots = { "armor" } },
		{ id = "gloves", slots = { "gloves" } },
		{ id = "boots", slots = { "boots" } },
	},
	jeweler = {
		{ id = "necklace", slots = { "necklace" } },
		{ id = "ring", slots = { "ring" } },
		{ id = "talisman", slots = { "talisman" } },
	},
}
local CRAFTER_OF: { [string]: string } = {}
for crafter, groups in CRAFTERS do
	for _, group in groups do
		for _, slot in group.slots do
			CRAFTER_OF[slot] = crafter
		end
	end
end
-- the crafters in the order the dialogue and the wiki list them
local CRAFTER_IDS = { "weaponsmith", "armorer", "jeweler" }

-- Owner 2026-12-15 (round lowienie-R01, Logic/Ingredients): `alt` may stand in for up to `altMax` of `n`; pearls
-- fished on the coast take the place of up to half the monster parts of jewellery (black pearls in Legendary ones), so
-- hunting is still needed.
export type Material = { id: string, n: number, alt: string?, altMax: number? }
local PEARL = { jewelry = "find_pearl" }
local BLACK_PEARL = { jewelry = "find_black_pearl" }

local HEROIC_PREFIX = "h:"
local PREFIX: { [number]: string } = { [3] = "h:", [4] = "l:", [5] = "m:" }

-- The ingredients of one recipe (three, so a phone's recipe row reads them on one line; herbs stay the alchemist's). Dismantling a crafted item never pays back its essence (Rarities.dismantle: a Unique
-- gives ~3 dust + 0.25 shard for the recipe's 1+ shards, a Heroic ~2 shards + 0.2 crystal for 5 shards or 1+ crystals).
local function materialsFor(tier: number, slot: string, rarity: number, region: number?): { Material }
	local band = region or bandFor(tier)
	local group = SLOT_GROUP[slot] or "weapon"
	if rarity == Rarities.LEGENDARY then
		-- four ingredients: ore x5, the region's Legendary part, the region's rare material, Legend Cores
		return {
			{ id = oreFor(tier), n = math.ceil((4 + math.floor(tier / 10)) * 5) },
			(function(): Material
				local n = math.ceil((2 + math.floor(tier / 20)) * 3)
				local alt = BLACK_PEARL[group]
				return {
					id = LEGEND_PARTS[group][band],
					n = n,
					alt = alt,
					altMax = if alt then math.floor(n / 2) else nil,
				}
			end)(),
			{ id = RARE[band], n = 1 + math.floor(tier / 25) },
			{ id = "legend_core", n = 1 + math.floor(tier / 50) },
		}
	elseif rarity == Rarities.MYTHIC then
		-- ore x8, the region's rare material, Star Metal (Elite IIs and bosses only), Legend Cores
		return {
			{ id = oreFor(tier), n = math.ceil((4 + math.floor(tier / 10)) * 8) },
			{ id = RARE[band], n = 3 + math.floor(tier / 20) },
			{ id = STARMETAL, n = 1 + math.floor(tier / 50) },
			{ id = "legend_core", n = 2 + math.floor(tier / 50) },
		}
	end
	local heroic = rarity >= Rarities.HEROIC
	local mul = if heroic then 2.5 else 1
	local list: { Material } = {
		{ id = oreFor(tier), n = math.ceil((4 + math.floor(tier / 10)) * mul) },
		(function(): Material
			local n = math.ceil((2 + math.floor(tier / 20)) * mul)
			local alt = PEARL[group]
			return { id = PARTS[group][band], n = n, alt = alt, altMax = if alt then math.floor(n / 2) else nil }
		end)(),
	}
	if not heroic then
		table.insert(list, { id = "essence_shard", n = 1 + math.floor(tier / 30) })
	elseif tier < 20 then
		table.insert(list, { id = "essence_shard", n = 5 })
	else
		table.insert(list, { id = "essence_crystal", n = 1 + math.floor(tier / 35) })
	end
	return list
end

-- Gold: the crafted item's value (ItemValue: perLevel x tier x slotMul x the rarity's sellMul) x craftMul, so selling
-- a crafted item to a merchant never pays back even the gold.
local function goldFor(tier: number, slot: string, rarity: number): number
	return math.max(
		1,
		math.floor(
			ValueData.perLevel
					* tier
					* (ValueData.slotMul[slot] or ValueData.defaultSlotMul)
					* Rarities.get(rarity).sellMul
					* ValueData.craftMul
					* (if rarity >= Rarities.LEGENDARY then TOP_GOLD_MUL else 1)
				+ 0.5
		)
	)
end

local RECIPES: { [string]: Recipe } = {}
local LIST: { Recipe } = {}

for _, base in Bases.list do
	for _, tier in Bases.tiers do
		local id = `{base.type}_{tier}`
		local elements: { any } = if base.elemental then Elements.WEAPON :: any else { false }
		for _, rarity in { Rarities.UNIQUE, Rarities.HEROIC, Rarities.LEGENDARY, Rarities.MYTHIC } do
			local offered = rarity <= Rarities.HEROIC
				or (rarity == Rarities.LEGENDARY and tier >= LEGENDARY_FROM)
				or (rarity == Rarities.MYTHIC and tier >= MYTHIC_FROM and LootRules.craftOnly.slots[base.slot] == true)
			for _, el in (if offered then elements else {}) :: { any } do
				local element: string? = if el then el else nil
				local plain = if element then `{id}:{element}` else id
				local recipe: Recipe = {
					id = (PREFIX[rarity] or "") .. plain,
					item = id,
					level = tier,
					rarity = rarity,
					gold = goldFor(tier, base.slot, rarity),
					materials = materialsFor(tier, base.slot, rarity),
					classes = base.classes,
					slot = base.slot,
					el = element,
				}
				RECIPES[recipe.id] = recipe
				table.insert(LIST, recipe)
			end
		end
	end
end

-- the region of a named item's boss (its rare material)
local BOSS_REGION: { [string]: number } = { grimrok = 1, morvane = 2, azgor = 3, vaelgrath = 4, hrimvald = 4 }

-- Owner 2026-12-11: the named Mythic chest armours of the bosses (Items/Uniques) no longer drop (LootRules.craftOnly);
-- the smith makes them from the Mythic recipe of their level, their fixed bonuses as they were.
for _, def in Items.uniques do
	if def.category == "equipment" and def.fixedBonuses and def.rarity == Rarities.MYTHIC and def.slot then
		if LootRules.craftOnly.slots[def.slot] then
			local tier = def.level
			local recipe: Recipe = {
				id = PREFIX[Rarities.MYTHIC] .. def.id,
				item = def.id,
				level = tier,
				rarity = Rarities.MYTHIC,
				gold = goldFor(tier, def.slot, Rarities.MYTHIC),
				materials = materialsFor(tier, def.slot, Rarities.MYTHIC, BOSS_REGION[def.bossId or ""]),
				classes = def.classes,
				slot = def.slot,
				named = true,
			}
			RECIPES[recipe.id] = recipe
			table.insert(LIST, recipe)
		end
	end
end

return table.freeze({
	byId = RECIPES,
	list = LIST,
	get = function(id: string): Recipe?
		return RECIPES[id]
	end,
	oreFor = oreFor,
	bandFor = bandFor,
	CRAFTERS = CRAFTERS,
	CRAFTER_IDS = CRAFTER_IDS,
	-- the crafter (NPC service id) that forges items of `slot`; nil for a slot nobody crafts
	crafterFor = function(slot: string): string?
		return CRAFTER_OF[slot]
	end,
	HEROIC_PREFIX = HEROIC_PREFIX,
	-- the rarities crafting makes (owner 2026-12-10, Legendary / Mythic 2026-12-11)
	RARITIES = { Rarities.UNIQUE, Rarities.HEROIC, Rarities.LEGENDARY, Rarities.MYTHIC },
	LEGEND_PARTS = LEGEND_PARTS,
	RARE = RARE,
	STARMETAL = STARMETAL,
})

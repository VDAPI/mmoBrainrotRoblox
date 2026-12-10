--!strict
-- Blacksmith recipes (DESIGN §8). Owner 2026-12-10 ("crafting makes the items you can easily buy; it should make
-- better Unique / Heroic items from given ingredients, and ore must not be sold by NPCs, only mined or bought from
-- another player"): every equipment base type at every tier has two recipes, a Unique and a Heroic one. The result
-- rolls its random bonuses like a drop of that rarity (ItemRoll.rollItem); the rarity is guaranteed. Crafting stays
-- at most Heroic (the source caps of DESIGN §5.5: Legendary and Mythic only drop). The class vendors keep the
-- Common items. Ingredients: the tier's ore (mined, Data/GatherNodes; no NPC sells ore since 2026-12-10), the
-- region's monster part of the slot group and essence (the Unique: Essence Shards from Elites;
-- the Heroic: Essence Crystals from Elite IIs and bosses). Everything except the gold comes from gathering, monsters
-- or the auction house.
-- Recipe id: Unique = item id ("sword1h_30"), Heroic = "h:" .. that id ("h:sword1h_30"); mage weapons have one
-- recipe per element ("wand_30:fire", "h:wand_30:fire", S18).

local Bases = require("./Items/Bases")
local ValueData = require("./ItemValue")
local Elements = require("./Elements")
local Rarities = require("./Rarities")

export type Recipe = {
	id: string,
	item: string,
	level: number,
	rarity: number, -- the crafted item's rarity (Unique or Heroic, owner 2026-12-10)
	gold: number,
	materials: { { id: string, n: number } },
	classes: { string }?,
	slot: string,
	el: string?, -- element of a crafted mage weapon (S18)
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

local HEROIC_PREFIX = "h:"

-- The ingredients of one recipe (three, so a phone's recipe row reads them on one line; herbs stay the alchemist's). Dismantling a crafted item never pays back its essence (Rarities.dismantle: a Unique
-- gives ~3 dust + 0.25 shard for the recipe's 1+ shards, a Heroic ~2 shards + 0.2 crystal for 5 shards or 1+ crystals).
local function materialsFor(tier: number, slot: string, rarity: number): { { id: string, n: number } }
	local band = bandFor(tier)
	local group = SLOT_GROUP[slot] or "weapon"
	local heroic = rarity >= Rarities.HEROIC
	local mul = if heroic then 2.5 else 1
	local list = {
		{ id = oreFor(tier), n = math.ceil((4 + math.floor(tier / 10)) * mul) },
		{ id = PARTS[group][band], n = math.ceil((2 + math.floor(tier / 20)) * mul) },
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
		for _, rarity in { Rarities.UNIQUE, Rarities.HEROIC } do
			for _, el in elements do
				local element: string? = if el then el else nil
				local plain = if element then `{id}:{element}` else id
				local recipe: Recipe = {
					id = if rarity == Rarities.HEROIC then HEROIC_PREFIX .. plain else plain,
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

return table.freeze({
	byId = RECIPES,
	list = LIST,
	get = function(id: string): Recipe?
		return RECIPES[id]
	end,
	oreFor = oreFor,
	bandFor = bandFor,
	HEROIC_PREFIX = HEROIC_PREFIX,
	-- the rarities crafting makes (owner 2026-12-10)
	RARITIES = { Rarities.UNIQUE, Rarities.HEROIC },
})

--!strict
-- Potions (DESIGN §9), teleport stones and scrolls (§13), gathering tools (§12).
-- Potions work since S04; stones and scrolls are defined now and become usable in S06–S07.

local Blessings = require("../Blessings")
local Types = require("./Types")

local LIST: { Types.ItemDef } = {}

-- Five qualities: Small, Medium, Large, Great, Mighty.
-- walka-E (owner 2026-12-15, SPOJNE 13; changes answer 28 / S54): a potion restores a share of the pool it fills
-- (HP, mana or energy alike) instead of a flat amount, so it is a rescue in a fight, not a tap that replaces the rest:
-- Small 30 %, Medium 40 % from level 10, Large 50 % from 25, Great 55 % from 45, Mighty 60 % from 70 (one interval,
-- Config.PotionCooldown, at every level). Before: 150 / 500 / 1500 / 4000 / 10000 (energy 40-250), Large from 1.
local PCT = { 30, 40, 50, 55, 60 }
-- S93: the Great potion 900 -> 700 (gold per HP 0.175 between the Large 0.167 and the Mighty 0.30). S94: the Mighty
-- 3000 -> 1800 (0.18 per HP, just above the Great: chain potions 71-99 as low as the price order allows)
local PRICES = { 10, 60, 250, 700, 1800 }
-- S87 (balance plan D3): Great from 45, Mighty from 70 (HP, mana and energy alike; Logic/Potions.requiredLevel).
-- walka-E: Medium from 10, Large from 25.
local LEVELS = { 1, 10, 25, 45, 70 }

local POTIONS: { { resource: "hp" | "mana" | "energy", color: string } } = {
	{ resource = "hp", color = "#C2352E" },
	{ resource = "mana", color = "#3D6FD6" },
	{ resource = "energy", color = "#D9B23A" },
}

for _, potion in POTIONS do
	for quality = 1, 5 do
		local id = `potion_{potion.resource}_{quality}`
		table.insert(LIST, {
			id = id,
			category = "consumable",
			type = `potion_{potion.resource}`,
			level = LEVELS[quality],
			tier = quality,
			stackable = true,
			maxStack = 999,
			nameKey = `item.{id}.name`,
			icon = { glyph = "⚗", color = potion.color },
			price = math.max(1, math.floor(PRICES[quality] / 4)),
			buyPrice = PRICES[quality],
			use = { kind = "potion", resource = potion.resource, pct = PCT[quality] },
		})
	end
end

-- ALCH-1 (alchemia wariant B, owner 2026-12-15): the distiller's Herbal Potions (Data/Recipes group "potion"), Large,
-- Great and Mighty of every resource: the same level as the ordinary potion, HERBAL_BONUS % more restored. Brewed in
-- batches from herbs for the healer's price (the gold still leaves the game); bound from creation (ItemRoll.makeStack
-- binds `bind = "pickup"` stacks) like every other thing of the alchemists that helps in a fight.
local HERBAL_BONUS = 15
local HERBAL_QUALITIES = { 3, 4, 5 }
for _, potion in POTIONS do
	for _, quality in HERBAL_QUALITIES do
		local id = `herbal_{potion.resource}_{quality}`
		table.insert(LIST, {
			id = id,
			category = "consumable",
			type = `potion_{potion.resource}`,
			level = LEVELS[quality],
			tier = quality,
			stackable = true,
			maxStack = 999,
			nameKey = `item.{id}.name`,
			descKey = "item.herbal.desc",
			icon = { glyph = "⚗", color = potion.color },
			price = math.max(1, math.floor(PRICES[quality] / 4)),
			bind = "pickup",
			use = {
				kind = "potion",
				resource = potion.resource,
				-- walka-E: a share of the pool like the ordinary potion (Large 58 %, Great 63 %, Mighty 69 %)
				pct = math.floor(PCT[quality] * (1 + HERBAL_BONUS / 100) + 0.5),
			},
		})
	end
end

-- S122 (DESIGN-17 §3): Elixir of Wholeness, sold only in the premium shop (Data/Products potion_full_5 / _20).
-- Account-bound from the moment it is created (ItemRoll.makeStack binds `bind = "pickup"` stacks), never sold,
-- traded or listed. Rules: Config.FullElixir, Logic/FullElixir, Logic/UseBlocks.
table.insert(LIST, {
	id = "potion_full",
	category = "consumable",
	type = "potion_full", -- icon pot/<tier> through Logic/ItemIcons (S118: own PNG when the owner adds one)
	level = 1,
	tier = 5,
	stackable = true,
	maxStack = 999,
	nameKey = "item.potion_full.name",
	descKey = "item.potion_full.desc",
	icon = { glyph = "⚗", color = "#E8C25A" },
	price = 1,
	bind = "pickup",
	noSell = true,
	use = { kind = "fullElixir" },
})

local function other(
	id: string,
	category: Types.Category,
	kind: string,
	glyph: string,
	color: string,
	price: number,
	buyPrice: number?,
	use: Types.UseEffect?,
	stackable: boolean?
)
	table.insert(LIST, {
		id = id,
		category = category,
		type = kind,
		level = 1,
		stackable = stackable ~= false,
		maxStack = if stackable == false then 1 else 999,
		nameKey = `item.{id}.name`,
		descKey = `item.{id}.desc`,
		icon = { glyph = glyph, color = color },
		price = price,
		buyPrice = buyPrice,
		use = use,
	})
end

-- Teleport stones (S07). Owner 2026-12-11: buy prices x4 (Data/PortalShop gold).
-- Owner 2026-12-15 (audit R01 teleporty P2, "from 14 stones to 4"): the Stone of Return, the Stone of Travel (the old Map
-- Stone, id kept: a boss dungeon's entrance is one of its places, Logic/StonePlaces "dungeon") and their everlasting
-- copies. The dungeon stones are gone; old copies turn into these on load (Logic/StoneRenames). Each kind its own sign:
-- the Return a house, the Travel a compass, the everlasting ones on a gold tile.
other("stone_return", "stone", "stone", "△", "#4A8FE7", 5, 100, { kind = "teleport", target = "city" })
other("stone_map", "stone", "stone", "⊕", "#B455FF", 50, 800, { kind = "teleport", target = "map" })
-- S160k (owner 2026-10-21): the Portal Master's everlasting stones (Data/PortalShop): one per teleport stone above,
-- the same target, never used up (`use.keep`, TravelService), each its own 30-min rest (owner 2026-11-01). Bound from
-- creation (a bound stack), never sold.
for _, base in { "stone_return", "stone_map" } do
	local source: any = nil
	for _, def in LIST do
		if def.id == base then
			source = def
		end
	end
	assert(source and source.use, `Consumables: no teleport stone {base}`)
	other(`{base}_perm`, "stone", "stone", source.icon.glyph, "#E8C25A", 1, nil, {
		kind = "teleport",
		target = source.use.target,
		keep = true,
	})
	local stone = LIST[#LIST] :: any
	stone.bind = "pickup"
	stone.noSell = true
end
-- Scrolls (S06–S07)
other("scroll_protection", "scroll", "scroll", "≡", "#4FD16B", 200, nil, { kind = "scroll", target = "protection" })
-- S31: the reset scrolls are worth 100 (bought for 500 / 400 x level, so selling never pays off).
other("scroll_oblivion", "scroll", "scroll", "≡", "#C9A45C", 100, nil, { kind = "scroll", target = "oblivion" })
other("scroll_skillreset", "scroll", "scroll", "≡", "#4A8FE7", 100, nil, { kind = "scroll", target = "skillreset" })
other("scroll_unbind", "scroll", "scroll", "≡", "#E8C25A", 500, nil, { kind = "scroll", target = "unbind" })
-- S134d: Scroll of the Hunt, only from bosses (Data/LootTables.BOSSES): Auto Hunt time into the bank. Bound from
-- creation and never sold (nobody buys hunting time for gold or sells it), in no shop (tests/paywall.spec).
other("scroll_hunt", "scroll", "scroll", "≡", "#B5452E", 1, nil, { kind = "autoGrind" })
do
	local hunt = LIST[#LIST] :: any
	hunt.bind = "pickup"
	hunt.noSell = true
end
-- S134j: Stone of Transmutation, sold only in the premium shop (Data/Products reroll_stone). S160k (owner 2026-10-21):
-- the Stone of Bonus Transmutation, 10 a day: every bonus reroll at the smith takes one together with the gold and
-- the essence (Logic/Reroll.payment). Account-bound from creation (ItemRoll.makeStack binds `bind = "pickup"`
-- stacks), never sold, traded, mailed or listed; no material (no dismantling, transmutation or upgrade use). Using it from the
-- backpack only explains it (ScrollService).
other("reroll_stone", "scroll", "scroll", "◈", "#E8C25A", 1, nil, { kind = "scroll", target = "transmute" })
do
	local stone = LIST[#LIST] :: any
	stone.bind = "pickup"
	stone.noSell = true
end
-- S160k (owner 2026-10-21): Stone of Effect Transmutation, sold only in the premium shop (Data/Products effect_stone,
-- 10 a day): the smith's "Change effect" takes one with the gold and the essence (Logic/EffectReroll.payment). Bound
-- and never sold like the bonus stone; no material.
other("effect_stone", "scroll", "scroll", "◈", "#FF9F1C", 1, nil, { kind = "scroll", target = "transmuteFx" })
do
	local stone = LIST[#LIST] :: any
	stone.bind = "pickup"
	stone.noSell = true
end
-- S156 (owner 2026-10-20): Scroll of Transformation, sold only in the premium shop (Data/Products transmute_scroll, 1 a
-- day): the blacksmith rerolls every regular line of one item at once with it (Logic/Reroll.rollAll, gold x
-- Config.Reroll.allGoldMul, no essence). Bound and never sold like the stone; no material.
other("transmute_scroll", "scroll", "scroll", "≡", "#B07CFF", 1, nil, { kind = "scroll", target = "transmuteAll" })
do
	local scroll = LIST[#LIST] :: any
	scroll.bind = "pickup"
	scroll.noSell = true
end
-- Audit lochy R01 P5 (owner 2026-12-15): Pieczęć Hrimvalda, the world boss's named item for a character under the
-- items' level (Data/WorldBoss.reward.named.seal): used from that level it turns into one of the class's Hrimvald items
-- (the missing ones first; WorldBossService). Bound from creation, never sold. Mythic colours (gold and white, no red).
other("hrimvald_seal", "scroll", "scroll", "❄", "#F2E6B8", 1, nil, { kind = "seal" })
do
	local seal = LIST[#LIST] :: any
	seal.bind = "pickup"
	seal.noSell = true
end
-- Gathering tools (S07)
other("pickaxe", "tool", "tool", "⛏", "#8E8E93", 25, 300, { kind = "none" }, false)
-- owner 2026-12-10: using the rod takes it into the hand or puts it away (FishingService); fishing needs it in the hand
other("fishing_rod", "tool", "tool", "≈", "#8A6B4A", 25, 300, { kind = "rod" }, false)
-- Owner 2026-12-15 (round lowienie-R01, Data/Rods): the Master Angler's rods (buy price = Data/Rods price, sold back
-- for a tenth)
other("rod_oak", "tool", "tool", "≈", "#A8864A", 300, 3000, { kind = "rod" }, false)
other("rod_sea", "tool", "tool", "≈", "#3FA8B8", 1500, 15000, { kind = "rod" }, false)
other("rod_master", "tool", "tool", "≈", "#E88A3A", 12000, 120000, { kind = "rod" }, false)
other("rod_leviathan", "tool", "tool", "≈", "#A87AE0", 50000, 500000, { kind = "rod" }, false)

-- Owner 2026-12-15 (pets variant A, Data/PetTreats): treats feed the active pet PD (use.kind "petTreat", PetService).
-- Only the Tracker's Rusk trades and sells back; the Honey Heart and the Dragon Bone bind on pickup and never sell.
other("pet_treat_rusk", "consumable", "pet_treat", "●", "#C9A26B", 5, nil, { kind = "petTreat" })
other("pet_treat_honey", "consumable", "pet_treat", "♥", "#E8A23A", 1, nil, { kind = "petTreat" })
other("pet_treat_bone", "consumable", "pet_treat", "∽", "#EADDBE", 1, nil, { kind = "petTreat" })
for index = #LIST - 1, #LIST do
	local treat = LIST[index] :: any
	treat.bind = "pickup"
	treat.noSell = true
end

-- Blessings (DESIGN §11): one item per line and rarity; using it starts the 1 h blessing.
local BLESSING_COLORS: { [string]: string } = {
	warrior = "#C0503C",
	hunter = "#4FA35A",
	sage = "#4A8FE7",
	guardian = "#8E96A3",
	fortune = "#E8C25A",
}
for _, blessing in Blessings.list do
	table.insert(LIST, {
		id = blessing.itemId,
		category = "consumable",
		type = "blessing",
		level = 1,
		tier = blessing.rarity,
		rarity = blessing.rarity,
		stackable = true,
		maxStack = 999,
		nameKey = blessing.nameKey,
		icon = { glyph = "★", color = BLESSING_COLORS[blessing.line] or "#E8C25A" },
		price = 20 * blessing.rarity * blessing.rarity,
		use = { kind = "blessing", target = blessing.id },
	})
end

-- Resistance elixirs (DESIGN §10): 1 h, +15 % resistance to one element.
local ELIXIR_COLORS = { resFire = "#FF7A1A", resIce = "#9FE0FF", resLightning = "#F2E85A", resPoison = "#7ACB3A" }
for _, stat in Blessings.ELIXIRS do
	local id = `elixir_{stat}`
	table.insert(LIST, {
		id = id,
		category = "consumable",
		type = "elixir",
		level = 1,
		stackable = true,
		maxStack = 999,
		nameKey = `item.{id}.name`,
		icon = { glyph = "⚱", color = ELIXIR_COLORS[stat] },
		price = 60,
		use = { kind = "elixir", target = stat },
	})
end

-- ALCH-1 (alchemia wariant B, owner 2026-12-15): weapon oils (Data/Blessings.OILS), one per monster family; using one
-- fills the oil slot beside the blessing (OilService). Bound from creation, never sold.
local OIL_COLORS: { [string]: string } = {
	animal = "#9C7A4A",
	beast = "#6B8E3A",
	humanoid = "#B04A3A",
	undead = "#C8D0DA",
	elemental = "#D98A2E",
	dragon = "#5A2A6E",
}
for _, oil in Blessings.OILS do
	local id = `oil_{oil.family}`
	table.insert(LIST, {
		id = id,
		category = "consumable",
		type = "oil",
		level = oil.level,
		stackable = true,
		maxStack = 999,
		nameKey = `item.{id}.name`,
		icon = { glyph = "◊", color = OIL_COLORS[oil.family] or "#C9A45C" },
		price = 1,
		bind = "pickup",
		noSell = true,
		use = { kind = "oil", target = oil.family },
	})
end

return LIST

--!strict
-- Materials (DESIGN §6–§12): essences for upgrades, ores, herbs, fish and monster parts. Stack to 999.

local Types = require("./Types")

local LIST: { Types.ItemDef } = {}

local function material(
	id: string,
	kind: string,
	level: number,
	price: number,
	glyph: string,
	color: string,
	noSell: boolean?
)
	table.insert(LIST, {
		id = id,
		category = "material",
		type = kind,
		level = 1,
		tier = level,
		stackable = true,
		maxStack = 999,
		nameKey = `item.{id}.name`,
		descKey = `item.{id}.desc`,
		icon = { glyph = glyph, color = color },
		price = price,
		noSell = noSell,
	})
end

-- Upgrade essences (DESIGN §6–§7)
material("essence_dust", "essence", 1, 8, "★", "#9FB6C9")
material("essence_shard", "essence", 20, 60, "✽", "#4A8FE7")
material("essence_crystal", "essence", 45, 300, "✽", "#B455FF")
material("legend_core", "essence", 60, 2500, "✽", "#FF9F1C")
-- Owner 2026-12-16: what dismantling gives shows the rarity of what it comes from (frame, name colour, pips), not a
-- plain grey: the Legend Core (Legendary / Mythic) is Legendary, the crystal (Heroic and up) Heroic, the shard
-- (Unique and up) Unique; the dust stays Common. A fixed rarity per material (one stack, ItemRoll.makeStack).
local DISMANTLE_RARITY: { [string]: number } = { essence_shard = 2, essence_crystal = 3, legend_core = 4 }
for _, def in LIST do
	def.rarity = DISMANTLE_RARITY[def.id]
end

-- Ores (DESIGN §12): Copper .. Adamantite by zone
material("ore_copper", "ore", 1, 6, "⬢", "#B87333")
material("ore_iron", "ore", 20, 15, "⬢", "#8E8E93")
material("ore_silver", "ore", 45, 35, "⬢", "#D8D8E0")
material("ore_mithril", "ore", 70, 80, "⬢", "#7FD4E8")
material("ore_adamantite", "ore", 90, 160, "⬢", "#5A3F7A")

-- Herbs
material("herb_meadowsweet", "herb", 1, 5, "♧", "#E8E4B0")
material("herb_nightshade", "herb", 20, 12, "♧", "#6B4A9A")
material("herb_firebloom", "herb", 45, 28, "♧", "#FF7A1A")
material("herb_frostleaf", "herb", 70, 60, "♧", "#9FE0FF")
material("herb_moonpetal", "herb", 30, 120, "♧", "#E8E8FF")

-- Fish
material("fish_carp", "fish", 1, 6, "≈", "#B89B5A")
material("fish_pike", "fish", 10, 14, "≈", "#6F8F5A")
material("fish_eel", "fish", 20, 24, "≈", "#4A5A3A")
material("fish_magmafin", "fish", 45, 55, "≈", "#D6542A")
material("fish_icefin", "fish", 70, 110, "≈", "#9FD0F0")
material("fish_goldfin", "fish", 30, 300, "≈", "#E8C25A")
-- Owner 2026-12-15 (round lowienie-R01, Data/Fish): the fish of the coast and the deep fish a better rod reaches
material("fish_mackerel", "fish", 10, 16, "≈", "#5A8FA8")
material("fish_cod", "fish", 15, 22, "≈", "#A89A7A")
material("fish_cuttlefish", "fish", 20, 34, "≈", "#B88AA8")
material("fish_mistshark", "fish", 25, 46, "≈", "#8A9AA8")
material("fish_lanternfish", "fish", 30, 60, "≈", "#E8E07A")
material("fish_emberscale", "fish", 50, 70, "≈", "#FF7A3A")
material("fish_icecatfish", "fish", 75, 125, "≈", "#BFE3F5")
-- the legendary fish of each water, only in shoals (Services/ShoalService); a trophy for the Leviathan rod (Data/Rods)
material("fish_oldwhisker", "fish", 1, 800, "≈", "#C9A45C")
material("fish_mistking", "fish", 15, 1500, "≈", "#9FD0E0")
material("fish_cinderwyrm", "fish", 45, 3000, "≈", "#FF5A1A")
material("fish_frostjaw", "fish", 70, 4500, "≈", "#E8F6FF")

-- Monster parts (1–2 per region and more for flavour)
material("wolf_pelt", "part", 1, 4, "✽", "#8E8E8E")
material("boar_tusk", "part", 5, 7, "✽", "#E8DCC8")
material("spider_silk", "part", 14, 12, "✽", "#D8D2E8")
material("goblin_ear", "part", 13, 10, "✽", "#5E8C3A")
material("werewolf_claw", "part", 20, 22, "✽", "#5A4636")
material("ectoplasm", "part", 35, 30, "✽", "#9FE0C9")
material("salamander_scale", "part", 45, 45, "✽", "#D6542A")
material("magma_shard", "part", 60, 60, "✽", "#FF5A1A")
material("yeti_fur", "part", 70, 80, "✽", "#EEF3F7")
material("frost_scale", "part", 90, 120, "✽", "#7FD4E8")
-- S32: parts of the S19 kinds of the Meadows (docs/SWIAT.md §2): lynx and brown bear, swamp toad, carrion crow.
material("thick_hide", "part", 3, 6, "✽", "#8A6B4A")
material("toad_venom", "part", 4, 6, "✽", "#7FB04A")
material("crow_feather", "part", 6, 7, "✽", "#3A3A44")
-- S92: the part of the Dark Forest's ghoul and marsh witch (docs/SWIAT.md §2), between the claw and the ectoplasm.
material("cursed_bone", "part", 27, 26, "✽", "#CFC6A8")

-- Owner 2026-12-11: the smith's Legendary / Mythic materials are for crafting and the auction house: merchants
-- refuse them (their value still shows), so they never turn into NPC gold.
local CRAFT_ONLY = true

-- Owner 2026-12-11 ("more different crafting items dropping from monsters"): one more part each for kinds that shared
-- a part, the Legendary smith recipes' parts (Data/Crafting LEGEND_PARTS; dropped by Data/LootTables EXTRA_PARTS).
material("bear_claw", "part", 8, 10, "✽", "#6B4A36", CRAFT_ONLY)
material("shaman_totem", "part", 15, 14, "✽", "#9A7A3A", CRAFT_ONLY)
material("ent_bark", "part", 30, 28, "✽", "#5E4A2E", CRAFT_ONLY)
material("troll_tusk", "part", 28, 28, "✽", "#D8CFB4", CRAFT_ONLY)
material("grave_dust", "part", 32, 30, "✽", "#A8A29A", CRAFT_ONLY)
material("witch_charm", "part", 34, 34, "✽", "#7A4A9A", CRAFT_ONLY)
material("imp_horn", "part", 50, 55, "✽", "#B8321E", CRAFT_ONLY)
material("wyvern_hide", "part", 55, 65, "✽", "#7A8A4A", CRAFT_ONLY)
material("golem_core", "part", 60, 70, "✽", "#FF8A3A", CRAFT_ONLY)
material("basilisk_fang", "part", 62, 70, "✽", "#C9D86A", CRAFT_ONLY)
material("harpy_plume", "part", 78, 115, "✽", "#B8C8E0", CRAFT_ONLY)
material("rime_crystal", "part", 80, 120, "✽", "#BFEFFF", CRAFT_ONLY)
material("mammoth_hide", "part", 82, 125, "✽", "#8A7262", CRAFT_ONLY)
material("giant_rune", "part", 85, 130, "✽", "#6FA8D8", CRAFT_ONLY)
-- Owner 2026-12-11: the rare materials of the Legendary / Mythic recipes (one per region from its Elites, Elite IIs and
-- boss; Star Metal only from Elite IIs and bosses). The only way to Legendary / Mythic chest armour.
material("rare_heartwood", "rare", 10, 40, "✽", "#6FCF5A", CRAFT_ONLY)
material("rare_moonshard", "rare", 25, 90, "✽", "#C9C3FF", CRAFT_ONLY)
material("rare_emberheart", "rare", 50, 200, "✽", "#FF6A2A", CRAFT_ONLY)
material("rare_frostcore", "rare", 75, 400, "✽", "#8FE6FF", CRAFT_ONLY)
material("rare_starmetal", "rare", 45, 600, "✽", "#FFE08A", CRAFT_ONLY)

-- Owner 2026-12-15 (round lowienie-R01 variant B): what each water gives besides fish (Data/Fish finds). Craft-only, so
-- fishing never turns finds into merchant gold. The reed root stands in for the Meadowsweet (blessings), pearls for
-- jewellery parts (Data/Crafting), ink for a Moonpetal (Scroll of Protection); 5 shards make a rare material at the
-- alchemist (Data/Recipes).
material("find_reedroot", "find", 1, 6, "♧", "#B8C77A", CRAFT_ONLY)
material("find_pearl", "find", 10, 40, "●", "#F2EEE4", CRAFT_ONLY)
material("find_black_pearl", "find", 20, 150, "●", "#3A3A4A", CRAFT_ONLY)
material("find_ink", "find", 20, 30, "✽", "#2A2A3A", CRAFT_ONLY)
material("find_ember_shard", "find", 45, 60, "✽", "#FF6A2A", CRAFT_ONLY)
material("find_frost_shard", "find", 70, 100, "✽", "#8FE6FF", CRAFT_ONLY)

return LIST

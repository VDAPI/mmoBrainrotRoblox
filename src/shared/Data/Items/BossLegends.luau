--!strict
-- Named Legendary boss weapons (audit lochy-R01 P4, owner 2026-12-15): one per class for every dungeon boss, so a
-- player knows what they come back for ("I still miss the Warlord's Greataxe"). Each is the generated weapon of its
-- type at the boss's level with its own name (`item.<id>.name`) and the boss (`bossLegend`): it rolls its Legendary
-- lines and effects like any Legendary of that type (Logic/ItemRoll; stats scale with the instance's ilvl from the
-- tier) and looks like its type until a model of its own exists. It drops only from its boss (LootTables.bosses
-- `legends`, Loot.rollBossItem: BOSS_LEGEND_SHARE of the boss's Legendaries), never from a monster (Logic/Loot keeps
-- `bossLegend` out of the slot pools). Ids `legend_<boss>_<class lower case>`.

local Bases = require("./Bases")
local Generate = require("./Generate")
local Types = require("./Types")

local LIST: { Types.ItemDef } = {}

-- boss -> level and the base type of each class's weapon
local BOSSES: { { id: string, level: number, types: { [string]: string } } } = {
	{
		id = "grimrok",
		level = 20,
		types = { Warrior = "axe2h", Hunter = "shortbow", Mage = "wand", Cleric = "scepter" },
	},
	{
		id = "morvane",
		level = 45,
		types = { Warrior = "saber1h", Hunter = "crossbow", Mage = "staff", Cleric = "flail1h" },
	},
	{
		id = "azgor",
		level = 70,
		types = { Warrior = "hammer2h", Hunter = "longbow", Mage = "runestaff", Cleric = "holystaff" },
	},
	{
		id = "vaelgrath",
		level = 100,
		types = { Warrior = "spear2h", Hunter = "heavycrossbow", Mage = "staff", Cleric = "scepter" },
	},
}

for _, boss in BOSSES do
	for _, class in { "Warrior", "Hunter", "Mage", "Cleric" } do
		local base = Bases.byType[boss.types[class]]
		assert(base, `BossLegends: unknown base {boss.types[class]}`)
		assert(base.classes and table.find(base.classes, class), `BossLegends: {base.type} is not a {class} weapon`)
		local def = Generate.definition(base, boss.level)
		local id = `legend_{boss.id}_{string.lower(class)}`
		def.id = id
		def.nameKey = `item.{id}.name`
		def.namePrefix = nil
		def.nameBase = nil
		def.bossLegend = boss.id
		table.insert(LIST, def)
	end
end

return LIST

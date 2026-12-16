--!strict
-- alchemia: kociol (2026-12-15): the Strange Potions of the Cauldron of Experiments (Data/Experiments), one per recipe.
-- Using one starts its effect for the recipe's minutes (ExperimentService). Nothing for combat: the useful ones (outside
-- combat) are bound from creation, the looks trade freely. Never in a shop, never for Dragon Shards or Robux.

local Experiments = require("../Experiments")
local Types = require("./Types")

local LIST: { Types.ItemDef } = {}

for _, recipe in Experiments.list do
	table.insert(LIST, {
		id = recipe.itemId,
		category = "consumable",
		type = "strange",
		level = 1,
		stackable = true,
		maxStack = 999,
		nameKey = `item.{recipe.itemId}.name`,
		descKey = `item.{recipe.itemId}.desc`,
		icon = { glyph = "⚗", color = recipe.color },
		price = if recipe.useful then 1 else 15,
		bind = if recipe.useful then "pickup" else nil,
		noSell = if recipe.useful then true else nil,
		use = { kind = "strange", target = recipe.id },
	})
end

return LIST

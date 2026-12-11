--!strict
-- Drop rules shared by Logic/ItemRoll and Logic/Loot (S32, DESIGN §5.5). Data only.

return table.freeze({
	-- Item level of a drop = base level - 0..dropLevelBelow (never above the monster's own level, so drops at the
	-- player's level can always be worn).
	dropLevelBelow = 2,
	-- Owner 2026-12-11 ("Legendary / Mythic armour can't drop, only be crafted from rare materials"): equipment of
	-- these slots at rarity `from` or higher never drops anywhere (monsters, bosses, the world boss, chests, the
	-- wandering merchant); Logic/Loot re-picks another slot. The smith crafts it (Data/Crafting).
	craftOnly = table.freeze({
		slots = table.freeze({ armor = true }) :: { [string]: boolean },
		from = 4, -- Rarities.LEGENDARY
	}),
})

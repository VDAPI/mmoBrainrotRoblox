--!strict
-- Item value constants (S31, DESIGN §5, §18). One "value" per item instance: merchants pay it, NPC shops sell
-- for value x buyMul. Formula lives in Logic/ItemValue; S32 balance may change these numbers, not the formula.

return table.freeze({
	-- Equipment: round(perLevel x ilvl x sellMul x slotMul x (1 + upgradePerLevel x up)).
	-- A Common item of level L is worth about the gold of three kills at that level. Owner 2026-12-10 ("items are worth
	-- nothing, the market means nothing"): perLevel 6 -> 8 and Rarities.sellMul used once with a steep ladder
	-- (Common 1, Unique 2.5, Heroic 6, Legendary 15, Mythic 40; before sellMul² = 1 / 1.25 / 1.56 / 2.10 / 2.89), so a
	-- Legendary of level 70 sells for ~8,400 gold instead of ~880. buyMul and craftMul fall so the NPC prices and the
	-- crafting gold of Common gear stay exactly the same (8 x 3 = 6 x 4, 8 x 2.25 = 6 x 3).
	perLevel = 8,
	upgradePerLevel = 0.1,
	slotMul = table.freeze({
		weapon = 1.0,
		offhand = 0.8,
		helmet = 0.8,
		armor = 0.8,
		gloves = 0.8,
		boots = 0.8,
		necklace = 0.7,
		ring = 0.7,
		talisman = 0.7,
	}) :: { [string]: number },
	defaultSlotMul = 0.8,
	-- Blacksmith crafting gold = the Common item's value x craftMul (S32; the player also brings the ore). Before:
	-- priceAt(tier) x 3, e.g. 6120 for a tier 55 weapon the weapon merchant sells for 1320.
	craftMul = 2.25,
	-- NPC shops sell at value x buyMul unless the entry has a fixed price (DESIGN §8a: 4x the old value, 3x the new).
	-- Owner 2026-12-11 ("ordinary items too cheap in the shops"): 3 -> 5 (Common class-vendor gear +67 %).
	buyMul = 5,
	minValue = 1,
})

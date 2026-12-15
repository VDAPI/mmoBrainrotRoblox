--!strict
-- Character power (audyt R01 postac-okno P5, owner 2026-12-15): one number of how strong a character is, shown on the
-- character card (UI/Screens/CharacterWindow/PowerCard) with a label against the norm of its level. The formula is the
-- balance model's (Logic/FightSim.power: sqrt(DPS x effective HP) against a generic monster of the character's level),
-- so only what makes a character stronger in a fight counts: no Robux bonus raises it. Logic/CharacterPower.
-- The norm per level is generated into Data/PowerNorm by tools/power_norm.luau (the convention player of
-- tests/Balance, the mean of the four classes).

return table.freeze({
	-- shown power = FightSim.power x scale, rounded (a level-34 character reads ~1 200, a level-100 one ~3 300)
	scale = 10,
	-- the label: power / norm of the level below `upTo` (the last band has none)
	bands = table.freeze({
		{ id = "weak", upTo = 0.8 },
		{ id = "fair", upTo = 1.1 },
		{ id = "strong", upTo = 1.4 },
		{ id = "top" },
	} :: { { id: string, upTo: number? } }),
	-- owner question 2 (audyt postac-okno, recommendation accepted 2026-12-15): stat points go by the direction's plan
	-- on their own below this level unless the player turned it off; from it the window asks once whether to go on
	autoStatsUntil = 10,
})

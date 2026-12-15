--!strict
-- Quest EXP budget (S98, docs/DESIGN-15.md §3.2). Quests replace part of the grinding: TARGET is the share of a
-- level's EXP that one-time quests give a player who does the contract, the story and the side quests (daily and
-- weekly contracts are outside the budget). MONSTER_EXP_MUL compensates: monster EXP at character level L is
-- multiplied by it so that the hours of grinding per level stay those of S94. The table between the GENERATED markers
-- is written by `lune run tools/quest_budget.luau` from the real quest data; never edit it by hand.
-- tests/questbudget.spec.luau fails when it is out of date.

-- BEGIN GENERATED (lune run tools/quest_budget.luau)
-- stylua: ignore
local MONSTER_EXP_MUL = table.freeze({ -- index = character level 1-99
	1.000, 1.000, 0.875, 0.649, 0.649, 0.654, 0.621, 0.620, 0.620, 0.651,
	0.651, 0.592, 0.592, 0.592, 0.592, 0.613, 0.613, 0.613, 0.613, 1.246,
	1.175, 1.162, 1.105, 1.027, 0.977, 0.911, 0.944, 0.994, 0.994, 0.927,
	0.936, 0.936, 0.882, 0.882, 0.943, 0.943, 0.982, 0.982, 0.924, 0.924,
	0.951, 0.951, 0.951, 0.892, 0.737, 0.760, 0.788, 0.800, 0.837, 0.781,
	0.859, 0.837, 0.828, 0.876, 0.804, 0.773, 0.721, 0.743, 0.721, 0.800,
	0.839, 0.769, 0.738, 0.769, 0.767, 0.775, 0.839, 0.839, 0.775, 0.744,
	0.833, 0.858, 0.777, 0.766, 0.804, 0.766, 0.804, 0.766, 0.804, 0.749,
	0.768, 0.712, 0.768, 0.712, 0.666, 0.712, 0.743, 0.712, 0.717, 0.712,
	0.768, 0.723, 0.779, 0.832, 0.832, 0.806, 0.806, 0.806, 0.725,
})
-- END GENERATED

return table.freeze({
	TARGET = table.freeze({ contract = 0.12, main = 0.14, side = 0.06, boss = 0.02 }), -- ~30% in total; S109 audited: TARGET met, see docs/BALANS.md; Q-fabula: the story 10% -> 14% (questy R01 SPOJNE §1)
	BANDS = table.freeze({ { 1, 19 }, { 20, 44 }, { 45, 69 }, { 70, 99 } }), -- budget bands (levels that need EXP)
	MUL_MIN = 0.5,
	MUL_MAX = 1.25,
	MONSTER_EXP_MUL = MONSTER_EXP_MUL,
})

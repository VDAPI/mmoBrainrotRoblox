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
	1.000, 1.000, 0.878, 0.650, 0.650, 0.654, 0.573, 0.573, 0.572, 0.652,
	0.652, 0.593, 0.593, 0.593, 0.593, 0.614, 0.614, 0.614, 0.614, 1.221,
	1.154, 1.141, 1.084, 1.009, 0.960, 0.893, 0.929, 0.979, 0.979, 0.911,
	0.920, 0.920, 0.868, 0.868, 0.928, 0.928, 0.970, 0.970, 0.912, 0.912,
	0.939, 0.939, 0.939, 0.880, 0.725, 0.748, 0.776, 0.788, 0.825, 0.769,
	0.847, 0.825, 0.816, 0.863, 0.793, 0.762, 0.709, 0.732, 0.709, 0.788,
	0.828, 0.758, 0.727, 0.758, 0.756, 0.764, 0.828, 0.828, 0.764, 0.733,
	0.822, 0.847, 0.766, 0.755, 0.792, 0.755, 0.792, 0.755, 0.792, 0.738,
	0.757, 0.701, 0.757, 0.701, 0.655, 0.701, 0.732, 0.701, 0.706, 0.701,
	0.757, 0.712, 0.768, 0.821, 0.821, 0.795, 0.795, 0.794, 0.714,
})
-- END GENERATED

return table.freeze({
	TARGET = table.freeze({ contract = 0.12, main = 0.14, side = 0.08, boss = 0.02 }), -- ~30% in total; S109 audited: TARGET met, see docs/BALANS.md; Q-poboczne: side 0.06 -> 0.08, Q-fabula: the story 10% -> 14% (questy R01 SPOJNE §1)
	BANDS = table.freeze({ { 1, 19 }, { 20, 44 }, { 45, 69 }, { 70, 99 } }), -- budget bands (levels that need EXP)
	MUL_MIN = 0.5,
	MUL_MAX = 1.25,
	MONSTER_EXP_MUL = MONSTER_EXP_MUL,
})

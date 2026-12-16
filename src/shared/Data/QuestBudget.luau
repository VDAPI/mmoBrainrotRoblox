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
	1.000, 1.000, 0.878, 0.650, 0.650, 0.654, 0.621, 0.621, 0.621, 0.652,
	0.652, 0.593, 0.593, 0.593, 0.593, 0.614, 0.614, 0.614, 0.614, 1.206,
	1.130, 1.130, 1.130, 1.043, 1.043, 1.043, 1.028, 1.028, 1.028, 1.027,
	1.027, 1.027, 1.029, 1.029, 1.029, 1.029, 0.968, 0.968, 0.956, 0.956,
	0.966, 0.966, 0.966, 0.890, 0.832, 0.832, 0.832, 0.832, 0.831, 0.831,
	0.831, 0.832, 0.831, 0.831, 0.832, 0.832, 0.832, 0.832, 0.832, 0.832,
	0.832, 0.832, 0.832, 0.832, 0.832, 0.833, 0.833, 0.833, 0.833, 0.833,
	0.833, 0.792, 0.792, 0.792, 0.792, 0.792, 0.792, 0.792, 0.792, 0.793,
	0.793, 0.793, 0.793, 0.793, 0.793, 0.793, 0.793, 0.793, 0.793, 0.793,
	0.793, 0.792, 0.792, 0.792, 0.792, 0.792, 0.792, 0.792, 0.792,
})
-- END GENERATED

return table.freeze({
	TARGET = table.freeze({ contract = 0.12, main = 0.10, side = 0.08, boss = 0.02 }), -- ~30% in total; S109 audited: TARGET met, see docs/BALANS.md; Q-poboczne: side 0.06 -> 0.08 (SPOJNE §1)
	BANDS = table.freeze({ { 1, 19 }, { 20, 44 }, { 45, 69 }, { 70, 99 } }), -- budget bands (levels that need EXP)
	MUL_MIN = 0.5,
	MUL_MAX = 1.25,
	MONSTER_EXP_MUL = MONSTER_EXP_MUL,
})

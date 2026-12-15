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
	1.000, 1.000, 0.860, 0.888, 0.889, 0.889, 0.857, 0.857, 0.857, 0.889,
	0.889, 0.831, 0.831, 0.830, 0.830, 0.850, 0.850, 0.850, 0.850, 1.250,
	1.250, 1.250, 1.250, 1.228, 1.228, 1.228, 1.188, 1.188, 1.188, 1.196,
	1.196, 1.196, 1.179, 1.179, 1.179, 1.179, 1.095, 1.095, 1.083, 1.083,
	1.093, 1.093, 1.093, 1.016, 0.958, 0.958, 0.958, 0.958, 0.958, 0.961,
	0.961, 0.961, 0.961, 0.961, 0.953, 0.953, 0.953, 0.953, 0.953, 0.953,
	0.954, 0.948, 0.948, 0.948, 0.948, 0.948, 0.948, 0.948, 0.948, 0.948,
	0.948, 0.911, 0.911, 0.911, 0.911, 0.911, 0.911, 0.911, 0.911, 0.907,
	0.907, 0.907, 0.907, 0.907, 0.907, 0.907, 0.907, 0.907, 0.907, 0.907,
	0.907, 0.912, 0.912, 0.912, 0.912, 0.912, 0.912, 0.912, 0.912,
})
-- END GENERATED

return table.freeze({
	TARGET = table.freeze({ contract = 0.12, main = 0.10, side = 0.06, boss = 0.02 }), -- ~30% in total; S109 audited: TARGET met, see docs/BALANS.md
	BANDS = table.freeze({ { 1, 19 }, { 20, 44 }, { 45, 69 }, { 70, 99 } }), -- budget bands (levels that need EXP)
	MUL_MIN = 0.5,
	MUL_MAX = 1.25,
	MONSTER_EXP_MUL = MONSTER_EXP_MUL,
})

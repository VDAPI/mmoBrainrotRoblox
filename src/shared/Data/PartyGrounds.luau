--!strict
-- Party hunting grounds (2026-12-25, owner: grounds for 2-4 players, marked as harder): the numbers every area with a
-- `party` record (Data/Areas/Types) shares. Its HP, EXP, gold, drop and respawn are Data/AreaProfiles.PARTY.
-- docs/JAK-DODAC.md "Łowisko dla drużyny" is the recipe for a new one.

local MonsterAbilities = require("./MonsterAbilities")

export type Role = "guard" | "shooter" | "healer"

-- The groups of a ground, taken in turn: whole ones, never divided by the pull limit.
local GROUPS: { { Role } } = {
	{ "guard", "guard", "healer", "shooter", "shooter" },
	{ "guard", "guard", "healer", "shooter", "shooter", "shooter" },
}

-- The healer's cast. It never heals itself, one ally at a time, and only one below `below` of its HP; a stun or an
-- interrupting skill breaks it and it waits the cooldown.
local MEND: MonsterAbilities.Ability = table.freeze({
	id = "mend",
	shape = "circle",
	origin = "target",
	radius = 4,
	windup = 2.5,
	damage = 0,
	cooldown = 12,
	heal = table.freeze({ pct = 0.2, below = 0.75, range = 40 }),
}) :: any

return table.freeze({
	GROUPS = GROUPS,
	MEND = MEND,
	-- studs between the middles of two groups of a courtyard: a fight with one leaves the other alone
	GAP = 42,
	-- seconds: every group of every courtyard must fall within them for the Elite to come, and it waits as long
	WINDOW = 900,
	-- studs round the Elite's place in which players are told that it came
	ANNOUNCE = 300,
})

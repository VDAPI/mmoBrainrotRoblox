--!strict
-- walka-ai (2026-12-15, owner accepted the combat audits; docs/zespol audit walka-ai P1-P7, walka-telegrafy P1/P3,
-- walka-statusy P5): how monsters of a family behave in a fight, in ONE table, so a player reads a monster by its
-- family. Data only; Logic/MonsterMind reads it, Entities/Monster applies it.
--
-- Per family (a kind may override any field in KINDS):
--   aggro     studs a normal monster rushes at a player it sees (an Elite / Elite II keeps the larger of this and its
--             variant's Data/Combat.variants aggroRange; bosses keep theirs)
--   aggroAt   { level, range }: from this monster level the aggro grows to `range` (animals: 16 from level 10)
--   calmUntil a normal monster of this level or lower never attacks first (the first meadows are gentle)
--   help      studs: its first shout in a fight pulls the nearest other group whose centre is this close (humanoids)
--   flee      runs from its target once per fight at low HP (timid animals). 2026-12-31 (owner: "the bandits
--             run oddly away from me"): humanoids no longer do, they fight to the end
--   approach  "surround": melee members take free places around the target (RULES.slotStep apart);
--             "direct": straight at the target (the old way)

export type Approach = "surround" | "direct"
export type Temperament = {
	aggro: number,
	aggroAt: { level: number, range: number }?,
	calmUntil: number?,
	help: number?,
	flee: boolean?,
	approach: Approach,
}

local FAMILIES: { [string]: Temperament } = {
	animal = { aggro = 12, aggroAt = { level = 10, range = 16 }, calmUntil = 5, approach = "surround" },
	humanoid = { aggro = 12, help = 20, approach = "surround" },
	undead = { aggro = 12, approach = "direct" },
	beast = { aggro = 14, approach = "surround" },
	elemental = { aggro = 8, approach = "direct" }, -- guards its ground: rushes only from close by
	dragon = { aggro = 14, approach = "direct" },
}

-- Kind overrides (partial records merged over the family's).
local KINDS: { [string]: { [string]: any } } = {
	carrionCrow = { flee = true }, -- timid scavengers
	ashVulture = { flee = true },
	wasteHyena = { flee = true },
	rabbit = { flee = true },
}

-- The rules every temperament shares (seconds, studs, shares).
local RULES = table.freeze({
	-- "!" (P5): a monster that sees a player (a clear line) shows "!" and waits this long before it runs
	alertDelay = table.freeze({ 0.3, 0.5 }),
	-- P2: melee places around one target (degrees apart); a ranged monster stands at standShare x its reach and steps
	-- back stepBack studs when the target comes within backShare x its reach, at most every backGap seconds
	slotStep = 72,
	standShare = 0.8,
	backShare = 0.45,
	stepBack = 7,
	backGap = 3,
	-- P6: a melee monster whose target keeps out of reach for burstAfter s runs x burstMul for burstSeconds, at most
	-- every burstGap s (the Elite II keeps its own answer, the kit's throw and Pounce)
	burstAfter = 2.5,
	burstMul = 1.35,
	burstSeconds = 1.5,
	burstGap = 8,
	-- P7: a new target only with this share of the current one's threat (melee / ranged); a heal on a player a monster
	-- fights gives the healer healThreat threat per HP healed
	switchMelee = 1.1,
	switchRanged = 1.3,
	healThreat = 0.5,
	-- flee: at or below fleeHp of its max HP, once per fight, for fleeSeconds
	fleeHp = 0.25,
	fleeSeconds = 3,
	-- a shout pulls a neighbour group at most once per helpGap seconds (no chains of groups)
	helpGap = 30,
	-- walka-telegrafy P1: a monster whose cast a stun broke waits this long after the stun before its next blow
	interruptStagger = 1,
})

-- P3 (walka-ai) + walka-telegrafy: the light ability of a normal monster and an Elite (the kind's Elite II ability,
-- smaller and weaker, with a short red circle). sizeMul scales radius / length / width, damage replaces the ability's
-- multiplier (x the monster's attack; a basic blow is x1), the windup never goes under minWindup (a fair warning).
local LIGHT = table.freeze({
	sizeMul = 0.7,
	damage = 1.5,
	minWindup = 1.0,
	cooldown = table.freeze({ 10, 14 }),
	firstAfter = table.freeze({ 3, 6 }),
})

-- walka-statusy P5: what an Elite's or an Elite II's ability leaves on the players it hits, by its element (the
-- ability's, else the kind's). No stuns from monsters. tickShare = damage per second x the monster's attack; slow = %.
export type Status = { kind: "poison" | "burn" | "slow", seconds: number, tickShare: number?, slow: number? }
local STATUS: { [string]: Status } = {
	poison = { kind = "poison", seconds = 4, tickShare = 0.15 },
	fire = { kind = "burn", seconds = 3, tickShare = 0.2 },
	ice = { kind = "slow", seconds = 3, slow = 30 },
}
for _, status in STATUS do
	table.freeze(status)
end

local resolved: { [string]: Temperament } = {}
for family, base in FAMILIES do
	table.freeze(base)
	if base.aggroAt then
		table.freeze(base.aggroAt)
	end
	resolved[family] = base
end

for _, over in KINDS do
	table.freeze(over)
end

return table.freeze({
	FAMILIES = table.freeze(FAMILIES),
	KINDS = table.freeze(KINDS),
	RULES = RULES,
	LIGHT = LIGHT,
	STATUS = table.freeze(STATUS),
	-- The temperament of a kind of `family` (its overrides merged over the family's; "humanoid" for an unknown family).
	of = function(kindId: string, family: string): Temperament
		local base = resolved[family] or resolved.humanoid
		local over = KINDS[kindId]
		if not over then
			return base
		end
		local merged = table.clone(base) :: any
		for key, value in over do
			merged[key] = value
		end
		return merged :: Temperament
	end,
})

--!strict
-- Keystone drawbacks (Kapłan A, package Z). Pure. Data turns them on, the engine only reads them:
-- * passive.hooks of a node (any value > 0 = on): `noCrit` (the bearer's hits never crit, not even forced ones;
--   CombatService.DealDamage -> Damage params.noCrit), `noHealCrit` (heals and shields of the bearer never crit;
--   Skills/Context.healFactor), `noSelfHeal` (the bearer's skills, heals over time included, never heal the bearer;
--   shields still do; Skills/Context.healFactor), `uncappedArea` (no maxTargets cap on any skill of the bearer),
--   `selfOnlyDice` (package K, Golden Touch: the bearer's dice and wheel faces land on the bearer only;
--   Skills/Context.rollDice).
-- * modify.bp of a node (Data/Skills/Types Breakpoint): `scale` (Logic/Skills.effective), `maxTargets` and
--   `uncappedArea` (this skill only).
-- * a skill's own `maxTargets` (SkillDef): the cap of one area query (Skills/Context enemiesWhere keeps the nearest).

local Drawbacks = {}

Drawbacks.HOOKS = table.freeze({
	noCrit = "noCrit",
	noHealCrit = "noHealCrit",
	noSelfHeal = "noSelfHeal",
	uncappedArea = "uncappedArea",
	selfOnlyDice = "selfOnlyDice",
})

-- A hook total turns a drawback on when above 0 (two nodes with the same flag still mean one flag).
function Drawbacks.on(value: number?): boolean
	return (value or 0) > 0
end

-- Heal crit chance (0..1) after the noHealCrit hook.
function Drawbacks.healCritChance(chance: number, noHealCrit: number?): number
	return if Drawbacks.on(noHealCrit) then 0 else chance
end

-- Whether a heal (shield = false) or shield of `healer` lands on `target` at all: noSelfHeal stops only heals of the
-- bearer on the bearer.
function Drawbacks.healLands(isSelf: boolean, shield: boolean, noSelfHeal: number?): boolean
	return shield or not isSelf or not Drawbacks.on(noSelfHeal)
end

-- The allies a roll of `caster` gives faces to: `allies` as they are, or only the caster (when among them) under the
-- selfOnlyDice hook.
function Drawbacks.diceAllies<P>(allies: { P }, caster: P, selfOnlyDice: number?): { P }
	if not Drawbacks.on(selfOnlyDice) then
		return allies
	end
	return if table.find(allies, caster) then { caster } else {}
end

-- The enemy cap of one area query: the skill's maxTargets, the behaviour's (a modify node) over it, nil when lifted by
-- the behaviour's uncappedArea or the hook, or when no source sets one. A cap below 1 counts as 1.
function Drawbacks.areaCap(
	skillCap: number?,
	behaviour: { maxTargets: number?, uncappedArea: boolean? }?,
	uncappedHook: number?
): number?
	local cap = (behaviour and behaviour.maxTargets) or skillCap
	if cap == nil or (behaviour and behaviour.uncappedArea) or Drawbacks.on(uncappedHook) then
		return nil
	end
	return math.max(1, math.floor(cap))
end

-- Indices of the entries kept under `cap`: every index in order when there is no cap or room enough; else the `cap`
-- nearest (lower index wins a tie), returned in their original order.
function Drawbacks.nearest(distances: { number }, cap: number?): { number }
	local order: { number } = {}
	for i in distances do
		table.insert(order, i)
	end
	if cap == nil or #order <= cap then
		return order
	end
	table.sort(order, function(a, b)
		if distances[a] ~= distances[b] then
			return distances[a] < distances[b]
		end
		return a < b
	end)
	local kept = table.move(order, 1, cap, 1, {})
	table.sort(kept)
	return kept
end

return Drawbacks

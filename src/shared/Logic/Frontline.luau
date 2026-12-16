--!strict
-- Cleric A, Healer, Frontline road (drzewka/kaplan pakiet H). Pure; numbers in Data/Skills.FRONTLINE, the node numbers
-- are passive hooks (Logic/Paths.passiveTotals) or breakpoint fields of a modify node (Logic/Skills.effective).
--   * bp.healZone on circleSelf (Hallowed Ground: Consecrate heals the allies in its circle every second): a skill
--     without a heal of its own heals pct % of the ally's max HP per tick (zoneHeal); with one, pct % of that heal as
--     every healZone (Skills/Context.healZone, Types/Offense.circleSelf; followZone of pakiet C moves it too).
--   * bp.allyLeap = { range, pct } (Leap to the Wounded): a `target` skill cast on an allied player (never the caster)
--     within `range` studs leaps the caster FRONTLINE.leapGap studs before them and heals them pct % of the skill's
--     hit (attack x dmg %, leapHeal) instead of striking (SkillService target check, Types/Offense.target,
--     Skills/Push.leapTo; the client sends the selected ally: SkillController looks for no nearest enemy then).
--   * hpCost hook (HP per mana point, Sacrifice): a cast the mana cannot pay costs cost x hook HP, never below
--     FRONTLINE.hpFloor % of max HP (hpPay; SkillService.cast, refunds give the HP back).
--   * bp.strikeCount = { every, hpPct, radius } (Rhythm): every `every`-th cast of the skill that lands its main hit
--     heals the party within `radius` (the caster too) hpPct % of their max HP (rhythm; Skills/Context onHit,
--     the count per caster and skill in Skills/Frontline).
--   * damageHealsParty hook (%, Poured Light): that share of every hit the player deals (CombatService.DealDamage)
--     heals the wounded allies within FRONTLINE.partyRadius, the caster never, split evenly (pouredShares).

local SkillData = require("../Data/Skills")

local FRONTLINE = SkillData.FRONTLINE

local Frontline = {}

-- Hook ids on path nodes (passive.hooks), e.g. passive = { hooks = { hpCost = "perMana" } }.
Frontline.HOOKS = table.freeze({
	hpCost = "hpCost",
	damageHealsParty = "damageHealsParty",
})

-- One tick of a healing field: `pct` % of the skill's own heal on the ally (`ownHeal`, Logic/Skills.healAmount) or,
-- for a skill without a heal of its own (Consecrate), `pct` % of the ally's max HP.
function Frontline.zoneHeal(hasOwnHeal: boolean, ownHeal: number, maxHp: number, pct: number): number
	if pct <= 0 then
		return 0
	end
	return (if hasOwnHeal then ownHeal else maxHp) * pct / 100
end

-- Whether a skill's values carry a heal of its own (healZone ticks scale it instead of max HP).
function Frontline.hasOwnHeal(values: { [string]: any }): boolean
	return values.heal ~= nil or values.healHp ~= nil or values.healMag ~= nil
end

-- HP a cast of `cost` mana takes instead of mana with the hpCost hook (`perMana` HP per mana point), or nil when the
-- mana pays (enough mana, no hook, no cost) or the HP would drop below FRONTLINE.hpFloor % of max HP (the cast is
-- refused for want of mana then).
function Frontline.hpPay(cost: number, mana: number, hp: number, maxHp: number, perMana: number): number?
	if cost <= 0 or perMana <= 0 or mana >= cost then
		return nil
	end
	local price = cost * perMana
	if hp - price < maxHp * FRONTLINE.hpFloor / 100 then
		return nil
	end
	return price
end

export type LeapSpec = { range: number, pct: number }

-- Whether a cast on an ally leaps: the breakpoint on, an allied player (not the caster), within the leap's range.
function Frontline.leaps(spec: LeapSpec?, allied: boolean, self: boolean, distance: number): boolean
	return spec ~= nil and allied and not self and distance <= spec.range
end

-- The leap's heal: pct % of the hit the skill would deal (attack x dmg % / 100).
function Frontline.leapHeal(attack: number, dmgPct: number, pct: number): number
	return math.max(0, attack * dmgPct / 100 * pct / 100)
end

-- Where the leap lands on the ground: `gap` studs (FRONTLINE.leapGap) before the ally on the line from the caster;
-- already that close = stay. Flat (x, z).
function Frontline.landing(fromX: number, fromZ: number, toX: number, toZ: number): (number, number)
	local dx, dz = toX - fromX, toZ - fromZ
	local d = math.sqrt(dx * dx + dz * dz)
	local gap = FRONTLINE.leapGap
	if d <= gap then
		return fromX, fromZ
	end
	local k = (d - gap) / d
	return fromX + dx * k, fromZ + dz * k
end

export type RhythmSpec = { every: number, hpPct: number, radius: number }

-- Rhythm: the count after one more landed cast and whether this one heals (the count starts again at it).
function Frontline.rhythm(count: number, spec: RhythmSpec?): (number, boolean)
	if not spec or spec.every <= 0 then
		return 0, false
	end
	local every = math.max(1, math.floor(spec.every))
	local n = count + 1
	if n >= every then
		return 0, true
	end
	return n, false
end

-- Poured Light: the heal of each candidate ally (`fractions[i]` = its HP share; the caster is never a candidate) from
-- a hit of `dealt`: dealt x pct / 100 split evenly between the wounded ones (< 1); the full ones get 0.
function Frontline.pouredShares(dealt: number, pct: number, fractions: { number }): { number }
	local shares: { number } = table.create(#fractions, 0)
	if dealt <= 0 or pct <= 0 then
		return shares
	end
	local wounded = 0
	for _, f in fractions do
		if f < 1 then
			wounded += 1
		end
	end
	if wounded == 0 then
		return shares
	end
	local each = dealt * pct / 100 / wounded
	for i, f in fractions do
		if f < 1 then
			shares[i] = each
		end
	end
	return shares
end

return Frontline

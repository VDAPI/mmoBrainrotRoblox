--!strict
-- walka-ai (2026-12-15): the decisions of a monster's temperament (Data/Temperaments). Pure: Entities/Monster applies
-- the answers. No Roblox API (Lune).
--   aggroRange   studs it rushes a player from (family, level, variant)
--   calm         a normal monster that never attacks first (gentle first meadows, Data passive kinds)
--   slot         P2: the bearing (radians) a melee monster takes around its target, at least `step` from the others
--   rangedStand  P2: where a ranged monster stands and whether it steps back
--   switchTarget P7: whether the best threat takes the target from the current one
--   shouldFlee   whether it runs off now (once per fight, at low HP, only temperaments that flee)
--   burst        P6: whether a melee monster's catch-up run starts now
--   light        P3: the light version of an Elite II ability (normal monsters and Elites)
--   status       walka-statusy P5: what an ability of an Elite / Elite II leaves on the players it hits

local Temperaments = require("../Data/Temperaments")

local MonsterMind = {}

local TAU = math.pi * 2

-- Studs from which a monster of `kindId` (`family`, `level`, `variant`) rushes at a player it sees; `variantRange` =
-- Data/Combat.variants[variant].aggroRange. A boss keeps its own.
function MonsterMind.aggroRange(
	kindId: string,
	family: string,
	level: number,
	variant: string,
	variantRange: number
): number
	if variant == "boss" then
		return variantRange
	end
	local t = Temperaments.of(kindId, family)
	local range = t.aggro
	local at = t.aggroAt
	if at and level >= at.level then
		range = math.max(range, at.range)
	end
	if variant == "normal" then
		return range
	end
	return math.max(range, variantRange)
end

-- Whether a monster never attacks first: the kind is passive, or a normal one at or below its temperament's calmUntil.
function MonsterMind.calm(kindId: string, family: string, level: number, variant: string, passive: boolean): boolean
	if passive then
		return true
	end
	if variant ~= "normal" then
		return false
	end
	local t = Temperaments.of(kindId, family)
	return t.calmUntil ~= nil and level <= t.calmUntil
end

-- The difference of two bearings in (-pi, pi].
local function delta(a: number, b: number): number
	local d = (a - b) % TAU
	if d > math.pi then
		d -= TAU
	end
	return d
end

-- P2: the bearing (radians, around the target) a melee monster takes: its own bearing when every taken one is at least
-- `step` away, else the nearest bearing that is (tried in `step` / 2 steps both ways); its own when none is free.
function MonsterMind.slot(own: number, taken: { number }, step: number): number
	local function free(b: number): boolean
		for _, other in taken do
			if math.abs(delta(b, other)) < step - 1e-6 then
				return false
			end
		end
		return true
	end
	if free(own) then
		return own
	end
	local half = step / 2
	local tries = math.ceil(math.pi / half)
	for i = 1, tries do
		for _, sign in { 1, -1 } do
			local b = own + sign * half * i
			if free(b) then
				return b % TAU
			end
		end
	end
	return own
end

-- 2026-12-31 (owner: "the bandits run oddly away from me"): the bearing a monster asks `slot` for. It keeps its place
-- (`kept`) while it stands within `step` of it; once the target has moved so that the place lies farther round, it takes
-- the side it is on (`own`) instead of running all the way round the target.
function MonsterMind.bearing(kept: number?, own: number, step: number): number
	return if kept and math.abs(delta(kept, own)) <= step then kept else own
end

-- P2: a ranged monster's stand: the distance it keeps (standShare x reach) and whether a target this close
-- (`distance`) makes it step back (backShare x reach; `ready` = its back step gap has passed).
function MonsterMind.rangedStand(reach: number, distance: number, ready: boolean): (number, boolean)
	local rules = Temperaments.RULES
	return reach * rules.standShare, ready and distance < reach * rules.backShare
end

-- P7: whether `best` (threat of the strongest other player) takes the target from `current` (the current target's
-- threat): it needs switchMelee / switchRanged x the current one. No current threat = yes.
function MonsterMind.switchTarget(current: number?, best: number, ranged: boolean): boolean
	if current == nil then
		return true
	end
	local rules = Temperaments.RULES
	local share = if ranged then rules.switchRanged else rules.switchMelee
	return best > math.max(current, 0) * share and best > current
end

-- Whether a monster of `kindId` / `family` runs off now: its temperament flees, it has not fled this fight, its HP
-- share is at or below RULES.fleeHp. Elites, Elite II and bosses never flee.
function MonsterMind.shouldFlee(
	kindId: string,
	family: string,
	variant: string,
	hpShare: number,
	fled: boolean
): boolean
	if fled or variant ~= "normal" or hpShare <= 0 then
		return false
	end
	local t = Temperaments.of(kindId, family)
	return t.flee == true and hpShare <= Temperaments.RULES.fleeHp
end

-- P6: whether a melee monster starts its catch-up run: its target has been out of reach `outFor` seconds (0 = in
-- reach) and the last run started `sinceLast` seconds ago.
function MonsterMind.burst(outFor: number, sinceLast: number): boolean
	local rules = Temperaments.RULES
	return outFor >= rules.burstAfter and sinceLast >= rules.burstGap
end

-- The alert delay ("!" before the run) at a random `k` in 0..1.
function MonsterMind.alertDelay(k: number): number
	local range = Temperaments.RULES.alertDelay
	return range[1] + (range[2] - range[1]) * math.clamp(k, 0, 1)
end

export type Shape = {
	id: string,
	shape: string,
	radius: number?,
	inner: number?,
	length: number?,
	width: number?,
	windup: number,
	damage: number,
	cooldown: number,
	[string]: any,
}

-- P3: the light version of an ability: radius / length / width x LIGHT.sizeMul, damage LIGHT.damage, windup at least
-- LIGHT.minWindup, cooldown the middle of LIGHT.cooldown (the monster rolls its own), no lethal / avoid / leap / kit
-- fields. The id stays (the clients pick the same look and sound); `light = true` marks it.
function MonsterMind.light(ability: Shape): Shape
	local cfg = Temperaments.LIGHT
	local out = table.clone(ability) :: any
	local k = cfg.sizeMul
	out.radius = if ability.radius then ability.radius * k else nil
	out.inner = if ability.inner then ability.inner * k else nil
	out.length = if ability.length then ability.length * k else nil
	out.width = if ability.width then ability.width * k else nil
	out.windup = math.max(cfg.minWindup, ability.windup)
	out.damage = cfg.damage
	out.cooldown = (cfg.cooldown[1] + cfg.cooldown[2]) / 2
	out.lethal = nil
	out.avoid = nil
	out.leap = nil
	out.mechanic = nil
	out.split = nil
	out.kiteOnly = nil
	out.castRange = nil
	out.minRange = nil
	out.gapRamp = nil
	out.firstAfter = nil
	out.light = true
	return out :: Shape
end

-- A light ability's next cooldown at a random `k` in 0..1 (LIGHT.cooldown), or its first readiness (LIGHT.firstAfter).
function MonsterMind.lightCooldown(k: number, first: boolean): number
	local range = if first then Temperaments.LIGHT.firstAfter else Temperaments.LIGHT.cooldown
	return range[1] + (range[2] - range[1]) * math.clamp(k, 0, 1)
end

-- walka-statusy P5: the status an ability of a monster of `variant` leaves on a player it hits: by the ability's
-- element, else the kind's; only Elites and Elite II (normal monsters and bosses: none), never a stun.
function MonsterMind.status(variant: string, abilityElement: string?, kindElement: string?): Temperaments.Status?
	if variant ~= "elite" and variant ~= "elite2" then
		return nil
	end
	local element = abilityElement or kindElement
	return if element then Temperaments.STATUS[element] else nil
end

return MonsterMind

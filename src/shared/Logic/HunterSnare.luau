--!strict
-- Hunter A, the Trapper (lowca/A/PROJEKT.md §2, Data/HunterRules.Snare): the pure rules of Hunter's Snare and "your
-- snares" (Snare.OWN_SNARES = Hunter's Snare of both weapons, Frost Trap and Snarefield of the Crossbow). Flat x, z
-- numbers only (works in Lune), like Logic/SkillGeom. The server keeps the live snares (Skills/HunterSnares) and lays
-- them (Skills/Types/Movement.trap); the client aims a tapped Hunter's Snare with clusterPoint (Logic/SkillAim
-- "cluster", Controllers/SkillController). Every hook works only above 0: a character without the nodes plays as before.

local HunterRules = require("../Data/HunterRules")
local SkillGeom = require("./SkillGeom")

local Snare = HunterRules.Snare

local HunterSnare = {}

export type Point = SkillGeom.Point
-- A live ring of Killing Field: its centre and the radius inside which the hunter stands "in the ring"
export type Ring = { x: number, z: number, radius: number }

-- The hooks a lay of snares reads (CombatService.Hook values; 0 = the node is not taken)
export type Hooks = {
	snareTriple: number?,
	snareRing: number?,
}

local OWN: { [string]: boolean } = {}
for _, id in Snare.OWN_SNARES do
	OWN[id] = true
end

local function dist(ax: number, az: number, bx: number, bz: number): number
	local dx, dz = ax - bx, az - bz
	return math.sqrt(dx * dx + dz * dz)
end

-- Whether a skill is one of "your snares" (the snare hooks act on it).
function HunterSnare.isOwn(skillId: string): boolean
	return OWN[skillId] == true
end

-- Where a tapped Hunter's Snare lands (autoAim "cluster"): `enemies` are offsets from the caster on the ground. Every
-- enemy within range + clusterRadius seeds a group of the enemies within clusterRadius of it; the largest group wins (a
-- tie: the nearer seed), and the snare goes to the middle of that group, pulled back to `range` when it lies farther.
-- nil: nobody near (the usual tap rules aim then).
function HunterSnare.clusterPoint(enemies: { Point }, range: number, radius: number?): Point?
	local around = radius or Snare.clusterRadius
	local reach = range + around
	local bestCount, bestDistance = 0, math.huge
	local best: Point? = nil
	for _, seed in enemies do
		local d = dist(seed.x, seed.z, 0, 0)
		if d <= reach then
			local count, sx, sz = 0, 0, 0
			for _, other in enemies do
				if dist(seed.x, seed.z, other.x, other.z) <= around then
					count += 1
					sx += other.x
					sz += other.z
				end
			end
			if count > bestCount or (count == bestCount and d < bestDistance) then
				bestCount, bestDistance = count, d
				best = { x = sx / count, z = sz / count }
			end
		end
	end
	if not best then
		return nil
	end
	local length = dist(best.x, best.z, 0, 0)
	if length > range and length > 0 then
		return { x = best.x / length * range, z = best.z / length * range }
	end
	return best
end

-- How a cast of `skillId` lays its snares: how many and the ring's radius (0 = the skill's own layout: its `hits`, its
-- ringRadius or side by side), and whether they regrow (Killing Field). Killing Field turns Hunter's Snare and
-- Snarefield into a ring of Snare.ringCount; Dense Snares makes Hunter's Snare lay snareTriple snares in a small ring.
function HunterSnare.layout(skillId: string, hooks: Hooks): (number?, number, boolean)
	if (hooks.snareRing or 0) > 0 and (skillId == "huntersSnare" or skillId == "snarefield") then
		return Snare.ringCount, Snare.ringRadius, true
	end
	local triple = hooks.snareTriple or 0
	if triple > 0 and skillId == "huntersSnare" then
		return math.max(1, math.floor(triple + 0.5)), Snare.denseSpread, false
	end
	return nil, 0, false
end

-- The blast of Blast Snares as % of attack: snareBlast % of the snare's own hit (dmg), of Snare.blastBase without one.
-- 0 without the hook.
function HunterSnare.blastPercent(hook: number, dmg: number?): number
	if hook <= 0 then
		return 0
	end
	local base = if dmg and dmg > 0 then dmg else Snare.blastBase
	return base * hook / 100
end

-- Indices of the snares within `radius` of (x, z) that a blast (or a spring) there sets off (Snare Chain).
function HunterSnare.chained(x: number, z: number, snares: { Point }, radius: number?): { number }
	local within = radius or Snare.chainRadius
	local out: { number } = {}
	for i, p in snares do
		if dist(x, z, p.x, p.z) <= within then
			table.insert(out, i)
		end
	end
	return out
end

-- Whether (x, z) is within `radius` of one of the snares (Fortress).
function HunterSnare.near(x: number, z: number, snares: { Point }, radius: number?): boolean
	local within = radius or Snare.fortressRadius
	for _, p in snares do
		if dist(x, z, p.x, p.z) <= within then
			return true
		end
	end
	return false
end

-- Fortress: % less damage taken (the hook's value) while near one of your snares; 0 otherwise.
function HunterSnare.fortressGuard(hook: number, nearSnare: boolean): number
	return if hook > 0 and nearSnare then hook else 0
end

-- Whether (x, z) stands inside one of the live rings of Killing Field.
function HunterSnare.inRing(x: number, z: number, rings: { Ring }): boolean
	for _, ring in rings do
		if dist(x, z, ring.x, ring.z) <= ring.radius then
			return true
		end
	end
	return false
end

-- Killing Field's drawback: the multiplier of the hunter's hits (1 without the keystone or inside a ring).
function HunterSnare.ringMul(hook: number, inside: boolean): number
	if hook <= 0 or inside then
		return 1
	end
	return 1 - Snare.ringOutsidePenalty / 100
end

-- Thorn Rain (P6e): the slow % the thorns of an A1 cast give (the hook's value), 0 without the node or for any other
-- role (Data/Skills role: the Bow's Arrow Rain, the Crossbow's Piercing Bolt).
function HunterSnare.thornSlow(hook: number, role: string?): number
	return if hook > 0 and role == "A1" then hook else 0
end

-- Exposed (P6e): the multiplier of a hit on an enemy caught in a snare of a hunter with the hook (its value = %), for
-- the hunter and its allies only (`ally`) and only until the mark runs out (`left` seconds, <= 0 = gone).
function HunterSnare.exposedMul(hook: number, ally: boolean, left: number): number
	if hook <= 0 or not ally or left <= 0 then
		return 1
	end
	return 1 + hook / 100
end

return table.freeze(HunterSnare)

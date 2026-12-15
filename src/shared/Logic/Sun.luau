--!strict
-- Cleric A, Slayer, Sun road (drzewka/kaplan pakiet B). Pure; the node numbers are breakpoint fields of modify nodes
-- (Logic/Paths.skillMods -> Logic/Skills.effective -> ctx.bp), the shared rules are Data/Skills.SUN.
--   * pierceMarked { pct, reach } (Pierce): a projectile's main hit on an enemy the caster has marked (Logic/Mark,
--     checked before the hit) goes on to the nearest enemy within `reach` studs behind it (a line SUN.pierceWidth
--     studs to each side) for `pct` % of the hit (Skills/Types/Offense.projectile).
--   * centerOnTarget = reach (Flare on Radiance, Halo on Circle of Light): a circle around the caster becomes a circle
--     on a point up to `reach` studs away; Skills.effective gives the definition target "point" and range `reach`, so
--     the bar aims it (a tap: the enemy we fight; a heal circle: the selected ally or our feet) and SkillService clamps
--     the point (Types/Offense.circleSelf, Types/Support.groupHeal).
--   * selfRing { radius, duration } (Blinding Ring): a cone strikes every enemy within `radius` around the caster
--     instead, its enemy effects lasting x `duration` (Types/Offense.cone).
--   * rampSameTarget { step, max } (Scorch): every landed main hit on the same target makes the next one `step` %
--     stronger, at most `max` %; another target, or SUN.rampWindow s without a hit, starts over (Offense.projectile,
--     a Zenith beam counts once per cast).
--   * beam { growth, max, jumps, radius, silence } (Zenith): the projectile becomes a held beam (Sun.asBeam): a tick
--     every SUN.beamInterval s for at most SUN.beamDuration s, SUN.beamTick x dmg each, `growth` % stronger every
--     second up to `max` %, each tick also striking up to `jumps` other enemies within `radius` studs of the target
--     (SUN.beamJumpPct % of it). The caster stands (no channelMove); a stun, a push or an interrupt breaking it
--     silences the caster `silence` s (SkillService: the global cooldown held for that long); letting go of the key
--     (EndBeam) ends it cleanly after at least one tick.

local SkillData = require("../Data/Skills")

local SUN = SkillData.SUN

type SkillDef = SkillData.SkillDef

local Sun = {}

export type Point = { x: number, z: number }
export type Candidate = { id: string, x: number, z: number }

-- Pierce: the share (%) of the hit that pierces a target; 0 without the field or when the caster has not marked it.
function Sun.pierceShare(spec: { pct: number, reach: number }?, marked: boolean): number
	if not spec or not marked then
		return 0
	end
	return math.max(0, spec.pct)
end

-- Pierce: the enemy behind `at` (seen from `from`) the projectile goes on to: within `reach` studs along the line and
-- SUN.pierceWidth to its side, the nearest along it; never `targetId`. nil without one.
function Sun.pierceTarget(from: Point, at: Point, targetId: string, reach: number, list: { Candidate }): string?
	local dx, dz = at.x - from.x, at.z - from.z
	local length = math.sqrt(dx * dx + dz * dz)
	if length < 0.5 or reach <= 0 then
		return nil
	end
	local ux, uz = dx / length, dz / length
	local best: string? = nil
	local bestAlong = math.huge
	for _, c in list do
		if c.id ~= targetId then
			local ox, oz = c.x - at.x, c.z - at.z
			local along = ox * ux + oz * uz
			local side = math.abs(ox * uz - oz * ux)
			if along > 0 and along <= reach and side <= SUN.pierceWidth and along < bestAlong then
				best, bestAlong = c.id, along
			end
		end
	end
	return best
end

-- centerOnTarget: where a circle of the caster at `caster` lands: the point (already clamped by SkillService to the
-- reach; clamped here again), else the caster.
function Sun.center(caster: Point, point: Point?, reach: number): Point
	if not point or reach <= 0 then
		return caster
	end
	local dx, dz = point.x - caster.x, point.z - caster.z
	local d = math.sqrt(dx * dx + dz * dz)
	if d <= reach then
		return point
	end
	return { x = caster.x + dx / d * reach, z = caster.z + dz / d * reach }
end

-- Scorch: the caster's run of hits on one target.
export type Ramp = { target: string, hits: number, at: number }

-- The bonus (%) of the next main hit on `targetId` at `now`.
function Sun.rampBonus(ramp: Ramp?, targetId: string, now: number, spec: { step: number, max: number }?): number
	if not spec or not ramp or ramp.target ~= targetId or now - ramp.at > SUN.rampWindow then
		return 0
	end
	return math.clamp(spec.step * ramp.hits, 0, math.max(0, spec.max))
end

-- The run after a landed main hit on `targetId` at `now` (another target or a long pause starts a new run).
function Sun.rampAfter(ramp: Ramp?, targetId: string, now: number): Ramp
	if ramp and ramp.target == targetId and now - ramp.at <= SUN.rampWindow then
		return { target = targetId, hits = ramp.hits + 1, at = now }
	end
	return { target = targetId, hits = 1, at = now }
end

-- Zenith: the definition of a skill held as a beam (Logic/Skills.effective, on its clone `def`): type "beam", a tick
-- every SUN.beamInterval s for SUN.beamDuration s at most, no cast cost but SUN.beamDrain % of max mana a tick, it stands
-- (no channelMove) and lasts while held.
function Sun.asBeam(def: any)
	def.type = "beam"
	def.interval = SUN.beamInterval
	def.duration = SUN.beamDuration
	def.channelMove = nil
	def.hold = true
	def.cost = 0 -- the ticks pay (as Arcane Torrent): the bar's cost badge shows one tick
	def.values.drain = SUN.beamDrain
end

-- Zenith: % of the attack tick n (1, 2, ...) deals: SUN.beamTick x dmg, `growth` % more per second of the beam (the
-- first tick none), at most `max` %.
function Sun.beamTickPct(dmg: number, spec: { growth: number, max: number }, n: number, interval: number): number
	local grown = math.clamp(spec.growth * (n - 1) * interval, 0, math.max(0, spec.max))
	return dmg * SUN.beamTick * (1 + grown / 100)
end

-- Zenith: the enemies a tick jumps to: the nearest up to `jumps` within `radius` of the target at `at` (never the
-- target; ties: the lower id).
function Sun.beamJumps(
	targetId: string,
	at: Point,
	spec: { jumps: number, radius: number },
	list: { Candidate }
): { string }
	local found: { { id: string, d: number } } = {}
	local r2 = spec.radius * spec.radius
	for _, c in list do
		local d = (c.x - at.x) ^ 2 + (c.z - at.z) ^ 2
		if c.id ~= targetId and d <= r2 then
			table.insert(found, { id = c.id, d = d })
		end
	end
	table.sort(found, function(a, b)
		if a.d ~= b.d then
			return a.d < b.d
		end
		return a.id < b.id
	end)
	local out = {}
	for i = 1, math.min(#found, math.max(0, math.floor(spec.jumps))) do
		table.insert(out, found[i].id)
	end
	return out
end

-- Zenith: % of the tick each jump deals.
function Sun.jumpPct(tickPct: number): number
	return tickPct * SUN.beamJumpPct / 100
end

-- Zenith's drawback: which ends of the beam (Logic/Channel events) silence the caster: an enemy's doing (a stun or
-- freeze, a push or pull, an interrupt). Letting go, moving, a lost target, no mana or another cast do not.
local BREAKS: { [string]: boolean } = { disabled = true, knockback = true, interrupt = true }

function Sun.breakSilences(event: string?): boolean
	return event ~= nil and BREAKS[event] == true
end

-- Zenith: seconds to wait after the release of the key before the beam ends (it lasts at least one tick:
-- `elapsed` s since it started, ticks every `interval` s).
function Sun.releaseDelay(elapsed: number, interval: number): number
	return math.max(0, interval - elapsed)
end

return Sun

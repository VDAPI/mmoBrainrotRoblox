--!strict
-- Types of a skill's look (2026-12-23, docs/zespol/animacje/BRIEF-EFEKTY.md): the SkillVfx entry (its fields are explained
-- in Data/SkillVfx) and a skill's own file, Data/SkillFx/<id>:
--   entry   the SkillVfx entry
--   pieces  the specs of its pieces, each named <id>_<name>; their code is client/Vfx/SkillFx/<id>:
--     layer  the layer of the three (tests/SkillLooks.PIECE_LAYER): core (the flash), body (the shape), trail (what stays)
--     cost   what the piece holds at once at its peak (emitter / beam / light / ground image holders)
--     phase  where the entry lists it: "impact" (impact, trigger, strike, allies, extras: VfxController.piece), "cast"
--            (castFx: at the cast's start, while the spell gathers), "release" (releaseFx: when the shot leaves the hand /
--            the tip), "flight" (flight: the projectile's own flight instead of Vfx/Library.projectile)
--     immediate  (impact) plays with the event even when the entry's blow lands `d` later (landsAfter)
-- No module of Data/SkillVfx is required here, so Data/SkillFx/<id> can require this one without a cycle.

export type Layer = "core" | "body" | "trail"
export type Phase = "impact" | "cast" | "release" | "flight"
export type Cost = { emitters: number, beams: number, lights: number, decals: number }
export type Spec = { layer: Layer, cost: Cost, phase: Phase, immediate: boolean? }

export type Entry = {
	color: string,
	sound: string,
	projectile: ("orb" | "arrow" | "shard" | "bolt")?,
	impact: { string },
	telegraph: ("circle" | "cone" | "line")?, -- the shape of the area (only a circle is drawn)
	shake: number?,
	size: number?,
	allies: { string }?,
	object: "banner"?,
	trigger: { string }?, -- S77: pieces of a trap's trapTrigger event (default: shockwave + burst)
	everyWave: { string }?, -- S80: pieces of every wave (subset of impact)
	waves: boolean?, -- S80: circleTarget, one impact event per wave
	chargeSize: number?, -- S80: projectile size per Arcane Charge spent
	tex: { [string]: string }?, -- S114: shared piece (snare) -> Data/VfxTextures key
	coreDelay: number?, -- S114: the shake and the sound wait this long after the event
	landsAfter: boolean?, -- S114: circleTarget, the blow (all but the immediate pieces) waits `d`
	launch: ("l" | "r" | "both" | "weapon")?, -- S115: where a projectile leaves (default the tip)
	strike: { string }?, -- S115: pieces of every storm strike (lightningBurst / meteorImpact)
	leadStrike: boolean?, -- S115: the main sound and the shake wait the first strike instead of the event
	-- W30: pieces of the gathering (castFx, from the cast's start until the release) and of the release (releaseFx, where
	-- the shot leaves), a projectile's own flight (flight)
	castFx: { string }?,
	releaseFx: { string }?,
	flight: string?,
	-- owner 2026-12-08: the skill's own pieces draw its gathering and its blow, so the shared juice (Vfx/Juice) keeps only
	-- its light there; the camera kick and the sound stay (true on every skill)
	sg: boolean?,
	-- owner 2026-12-08: the skill's own pieces (impact phase) of an extra event `v` of the skill (falconStrike,
	-- falconDive, detonate, finale, shatter, angelSave, furyConsume) instead of the shared Library stack of that event;
	-- its sound, shake and punch stay (VfxController.onExtra). 2026-12-23: `zenith` = { the held ray, its jump }, `counter`
	-- (Counterspell broke a cast). What the event tells a piece besides (ctx.data): `bl` blocks behind Vindicate (0-3),
	-- `fin` a finisher on a target under its threshold (Execute)
	extras: { [string]: { string } }?,
}

export type SkillFx = {
	entry: Entry,
	pieces: { [string]: Spec },
}

local SkillFxTypes = {}

-- spec("body", "impact", { emitters, beams, lights, ground images }): what the piece holds at once at its peak.
-- `immediate`: an impact piece that plays with the event even when the blow lands later (entry.landsAfter).
function SkillFxTypes.spec(layer: Layer, phase: Phase, cost: { number }, immediate: boolean?): Spec
	return {
		layer = layer,
		phase = phase,
		cost = { emitters = cost[1] or 0, beams = cost[2] or 0, lights = cost[3] or 0, decals = cost[4] or 0 },
		immediate = immediate,
	}
end

return SkillFxTypes

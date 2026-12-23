--!strict
-- Types of a skill's look (2026-12-23, docs/zespol/animacje/BRIEF-EFEKTY.md): the SkillVfx entry (its fields are explained
-- in Data/SkillVfx) and a reworked skill's own file, Data/SkillFx/<id>:
--   entry   the SkillVfx entry (replaces the old one)
--   pieces  the specs of its pieces (layer, phase, cost at the peak: Data/LmVfxPieces), each named <id>_<name>; their code
--           is client/Vfx/SkillFx/<id>. A flight (phase "flight") is listed here too
-- No module of Data/SkillVfx is required here, so Data/SkillFx/<id> can require this one without a cycle.

local LmVfxPieces = require("./LmVfxPieces")

export type Layer = LmVfxPieces.Layer
export type Phase = LmVfxPieces.Phase
export type Cost = LmVfxPieces.Cost
export type Spec = LmVfxPieces.Spec

export type Entry = {
	color: string,
	sound: string,
	trail: boolean?,
	glow: { hand: "r" | "l" | "both" | "weapon", dur: number }?,
	projectile: ("orb" | "arrow" | "shard" | "bolt" | "rock" | "die")?,
	impact: { string },
	land: { string }?,
	slash: { from: number, to: number, tilt: number?, radius: number? }?, -- the `slash` piece; sg Warrior swings too
	telegraph: ("circle" | "cone" | "line")?,
	shake: number?,
	size: number?,
	allies: { string }?,
	allyColor: string?,
	object: "banner"?,
	trigger: { string }?, -- S77: pieces of a trap's trapTrigger event (default: shockwave + burst)
	everyWave: { string }?, -- S80: pieces of every wave (subset of impact)
	waves: boolean?, -- S80: circleTarget, one impact event per wave
	chargeSize: number?, -- S80: projectile size per Arcane Charge spent
	decal: string?, -- S112: Data/VfxTextures key of groundDecal (kind decal)
	circle: string?, -- S112: Data/VfxTextures key of magicCircle / rune (kind beam)
	sparks: string?, -- S112: Data/VfxTextures key of sparks (kind particle)
	tex: { [string]: string }?, -- S114: piece -> Data/VfxTextures key
	flash: number?, -- S114: impactFlash size (default 3 x size)
	pillar: { radius: number, height: number }?, -- S114: the light pillar's size (default 1.5 / 14 x size)
	coreDelay: number?, -- S114: core pieces, the shake and the sound wait this long after the event
	landsAfter: boolean?, -- S114: circleTarget, the blow (all but magicCircle / rune, the shake and the sound) waits `d`
	markRadius: number?, -- S114: groundDecal / cracks size (a local mark) instead of the event's radius
	launch: ("l" | "r" | "both" | "weapon")?, -- S115: where a projectile leaves (default the glow's hand, else the tip)
	strike: { string }?, -- S115: pieces of every storm strike (lightningBurst / meteorImpact)
	leadStrike: boolean?, -- S115: the main sound and the shake wait the first strike instead of the event
	toss: { from: number, to: number }?, -- S115: snares leave the hand between these seconds, land at the hit
	rim: boolean?, -- S115: arrowRain lands on the rim of the circle (The Drive)
	-- lm: W30 (Hunter and Mage, Data/LmVfxPieces, Vfx/LmHunterMage): pieces of the gathering (castFx, from the cast's
	-- start until the release) and of the release (releaseFx, where the shot leaves), a projectile's own flight
	-- (flight) and the options of each lm piece (lmOpts[piece])
	castFx: { string }?,
	releaseFx: { string }?,
	flight: string?,
	lmOpts: { [string]: { [string]: any } }?,
	-- owner 2026-12-08 (skill signatures, Data/SgVfxPieces, Vfx/SgKit): the skill's own sg pieces draw its gathering
	-- and its blow, so the shared juice (Vfx/Juice) keeps only its light there; the camera kick and the sound stay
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

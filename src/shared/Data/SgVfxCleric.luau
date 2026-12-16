--!strict
-- The Cleric's skill signatures (owner 2026-12-08, Data/SgVfxPieces): the `sgc` pieces of client/Vfx/SgCleric, one
-- look of its own per active skill. Columns as Data/LmVfxPieces: layer (core / body / trail), phase (impact / cast /
-- release), cost at the peak (emitter / beam / light / ground-image holders, each 0..8), immediate (impact pieces that
-- play with the event even when the blow lands `d` later). Looks only.
-- Shared cores (sgcFlare sharp star, sgcBloom soft heal bloom, sgcSunFlash rays) and trails (sgcMotes, sgcFeathers,
-- sgcEmbers, sgcLightDust) take the skill's colour and size; every skill has a body piece of its own.

local LmVfxPieces = require("./LmVfxPieces")

type Spec = LmVfxPieces.Spec
type Cost = LmVfxPieces.Cost

local function c(emitters: number, beams: number, lights: number, decals: number): Cost
	return { emitters = emitters, beams = beams, lights = lights, decals = decals }
end

local function spec(layer: LmVfxPieces.Layer, phase: LmVfxPieces.Phase, cost: Cost, immediate: boolean?): Spec
	return { layer = layer, phase = phase, cost = cost, immediate = immediate }
end

local list: { [string]: Spec } = {
	-- shared cores and trails
	sgcFlare = spec("core", "impact", c(4, 0, 1, 0)), -- white-hot core, jagged star, flying stars, a light
	sgcBloom = spec("core", "impact", c(3, 0, 1, 0)), -- slow swelling glow, white heart, twinkles, a light
	sgcSunFlash = spec("core", "impact", c(3, 0, 1, 0)), -- turning star of rays, core, a light
	sgcMotes = spec("trail", "impact", c(2, 0, 0, 0)), -- motes and twinkles rising from the feet
	sgcFeathers = spec("trail", "impact", c(1, 0, 0, 0)), -- feathers drifting down
	sgcEmbers = spec("trail", "impact", c(2, 0, 0, 0)), -- golden embers up, sparks down
	sgcLightDust = spec("trail", "impact", c(2, 0, 0, 0)), -- dust of light rolling out, glitter
	-- casts (the gathering)
	sgcHolyStrikeCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcHealCast = spec("body", "cast", c(2, 0, 0, 1)), -- light gathering on the hand, a small rune under the feet
	sgcRadianceCast = spec("body", "cast", c(2, 0, 0, 1)),
	sgcCircleOfLightCast = spec("body", "cast", c(1, 0, 0, 1)),
	sgcShieldOfFaithCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcJudgementCast = spec("body", "cast", c(2, 1, 0, 0)),
	sgcRenewCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcSanctuaryCast = spec("body", "cast", c(2, 0, 0, 1)),
	sgcDivineInterventionCast = spec("body", "cast", c(3, 0, 0, 0)),
	sgcGuardianAngelCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcResurrectionCast = spec("body", "cast", c(2, 0, 0, 1)),
	sgcFortuneDiceCast = spec("body", "cast", c(1, 4, 0, 0)),
	sgcWheelOfFortuneCast = spec("body", "cast", c(1, 0, 0, 1)),
	sgcPurifyCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcBrandOfLightCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcAuraOfEnduranceCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcHammerCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcLightRayCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcBlindingLightCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcMiracleCast = spec("body", "cast", c(2, 0, 0, 1)),
	sgcConsecrateCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcHolyChainsCast = spec("body", "cast", c(2, 2, 0, 0)),
	sgcHolyNovaCast = spec("body", "cast", c(2, 0, 0, 0)),
	sgcRebukeCast = spec("body", "cast", c(2, 0, 0, 0)),
	-- release
	sgcLightRayShot = spec("body", "release", c(4, 0, 0, 0)), -- the travelling ray, its sparkles, a muzzle spray
	-- bodies (the shape of each skill)
	sgcHolyStrike = spec("body", "impact", c(3, 2, 0, 0)), -- blade of light, crescent of stars, sparks, shock ring
	sgcHeal = spec("body", "impact", c(6, 3, 0, 3)), -- a soft column of light (glow, rays, a bright thread) with motes rising, rune and ring underfoot, spirals, a halo
	sgcRadiance = spec("body", "impact", c(2, 0, 0, 1)), -- radial streaks, the ground sunburst, glitter
	sgcCircleOfLight = spec("body", "impact", c(2, 0, 0, 2)), -- two orbiting rings of rising motes, ring and rune
	sgcShieldOfFaith = spec("body", "impact", c(2, 0, 0, 0)), -- three wrapping ribbons, a shell of twinkles, a ring
	sgcJudgement = spec("body", "impact", c(3, 4, 0, 1)), -- the falling sword (glow, core, guard, grip), sparks, rune, dust
	sgcRenew = spec("body", "impact", c(2, 0, 0, 0)), -- a slow helix dropping leaves, a helix of motes
	sgcSanctuary = spec("body", "impact", c(2, 0, 0, 2)), -- the lasting rune and ring, rising motes, rim band
	sgcDivineIntervention = spec("body", "impact", c(1, 2, 1, 1)), -- pillar of light, motes falling, ground rays
	sgcDivineWard = spec("body", "impact", c(2, 1, 0, 0)), -- an ally's ray from the sky and its core
	sgcGuardianAngel = spec("body", "impact", c(3, 0, 0, 1)), -- wings behind the Cleric, a halo, a ring
	sgcAngelWings = spec("body", "impact", c(2, 0, 0, 0)), -- wings behind an ally
	sgcResurrection = spec("body", "impact", c(2, 2, 0, 1)), -- the long column, rune, rising motes, feathers
	sgcFortuneDice = spec("body", "impact", c(3, 0, 0, 0)), -- pips popping where the dice land, a luck swirl
	sgcLuckSpark = spec("body", "impact", c(3, 0, 0, 0)), -- a sparkle over an ally's head
	sgcPrayer = spec("body", "impact", c(5, 0, 0, 1)), -- glowing hands, the rune, a ring of motes every tick
	sgcWheelOfFortune = spec("body", "impact", c(4, 0, 0, 1)), -- the turning wheel of runes, stars on its rim
	sgcPurify = spec("body", "impact", c(4, 1, 0, 0)), -- dark motes blown away, a white ring, a dark puff, then a soft column of light and rising motes
	sgcBrandOfLight = spec("body", "impact", c(4, 0, 0, 0)), -- the burning glyph, embers, flames, a searing ring
	sgcAuraOfEndurance = spec("body", "impact", c(2, 0, 0, 2)), -- the amber ring, a band of light, glints
	sgcEnduranceMark = spec("body", "impact", c(1, 0, 0, 1)), -- an ally's amber ring and glints
	sgcHammer = spec("body", "impact", c(7, 6, 1, 2), true), -- mark, the falling hammer of light (haft, glow, deep gold band, bar, faces, a cloud of glow) shedding sparks, the slam
	sgcLightRayHit = spec("body", "impact", c(3, 0, 0, 0)), -- streaks through the target, a ring, rays
	sgcZenithBeam = spec("body", "impact", c(4, 3, 0, 0)), -- Kapłan A (B) Zenith: a held tick of the gold ray, sparks, a small sun
	sgcZenithJump = spec("body", "impact", c(1, 2, 0, 0)), -- Zenith: the thin gold ray on to a nearby enemy
	sgcBlindingLight = spec("body", "impact", c(2, 5, 0, 0)), -- a fan of white rays, glints, a white glare
	sgcMiracle = spec("body", "impact", c(2, 1, 0, 1)), -- the burst from above, feather shower, motes, rays
	sgcConsecrate = spec("body", "impact", c(1, 0, 0, 2)), -- the consecrated rune circle and its haze
	sgcConsecratePulse = spec("trail", "impact", c(2, 0, 0, 0)), -- every wave: motes up, glints out
	sgcHolyChains = spec("body", "impact", c(5, 4, 0, 1)), -- four chains of light beads and rays, a binding band
	sgcHolyNova = spec("body", "impact", c(3, 0, 0, 1)), -- a sphere of shards, a globe of light, a ground ring
	sgcRebuke = spec("body", "impact", c(2, 0, 0, 0)), -- golden wind: lit dust, streaks, sweeping gusts
	-- Guardian Angel's save (angelSave: SkillVfx extras)
	sgcAngelSave = spec("body", "impact", c(4, 2, 1, 1)), -- a column of light on the saved ally, a rune, gold, feathers
}

return table.freeze(list)

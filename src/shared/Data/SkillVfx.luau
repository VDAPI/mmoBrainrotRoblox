--!strict
-- How every active skill looks: the entries of the skills' own files, Data/SkillFx/<id> (entry + the specs of its pieces;
-- the pieces themselves are client/Vfx/SkillFx/<id>; docs/zespol/animacje/BRIEF-EFEKTY.md, 2026-12-23), in one table by
-- skill id. VfxController plays the pieces on the skill's events: castFx when the animation starts, releaseFx when the
-- shot leaves, `impact` when the server reports the blow (SkillFx without `v`). Sizes come from the server event (radius,
-- angle, length, width), so breakpoints that grow an area grow the effect too. The fields (type: Data/SkillFxTypes):
--   color: "class" | "element" (weapon element for adaptive skills, else the skill's) | "holy" | "heal" | "#hex"
--   impact: the skill's own pieces (<id>_<name>) and two shared ones: falcon (S77: the Scout's bird over the caster) and
--     snare (S115: a trap on the ground for the event's `d`, gone when it springs; tex.snare = iceShard for a crystal)
--   trigger (S77, traps only): pieces when a trap springs
--   allies (S74): pieces played on every ally of the event's `al` list
--   strike (S115): pieces of every storm strike (the lightningBurst / meteorImpact events)
--   extras: pieces of the skill's extra events (Data/SkillFxTypes)
--   object (S74): "banner" = the skill leaves a server object the client draws (Vfx/Library.banner)
--   shake: camera shake strength (0..1) for players near the impact (setting "Hit feel"), at least the weight's
--     (Data/SkillJuice, which also stops and leans the struck body)
--   sound (S111): Data/Sfx key ("skill.<id>" or a "skill.default.*" key) or "" (= "skill.<id>" when playable, else
--     the default of the skill's kind, Logic/SfxRules.skillKey)
--   everyWave (S80): impact pieces every wave plays (default: the first wave only); waves = circleTarget sends one
--     impact event per wave (`n` = the wave) instead of one at the start; chargeSize = the projectile grows by this much
--     per Arcane Charge spent (`ch` of the event)
--   coreDelay (S114): seconds the shake and the sound wait after the event (Charge: the server deals the damage 0.15 s
--     after it); landsAfter = circleTarget whose blow lands the event's `d` later (only pieces marked `immediate` show at
--     once)
--   launch (S115): where a projectile leaves ("l" / "r" / "both" hands, "weapon" = the weapon's tip, the default); flight =
--     the projectile's own flight; projectile = its shape while a flight is missing
--   leadStrike (S115): the main sound and the shake (`shake`) play with the first strike of the cast, later strikes shake
--     0.3 (Wrath of Elements). Phase sounds skill.<id>.cast / .trigger / .wave and skill.falcon.strike (Data/Sfx) play when
--     they have an id.

local SkillFxIndex = require("./SkillFxIndex")
local SkillFxTypes = require("./SkillFxTypes")

export type Entry = SkillFxTypes.Entry

local SkillVfx: { [string]: Entry } = {}

for id, fx in SkillFxIndex do
	SkillVfx[id] = fx.entry
end

return table.freeze(SkillVfx)

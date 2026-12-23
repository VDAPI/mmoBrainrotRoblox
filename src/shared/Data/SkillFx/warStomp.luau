--!strict
-- War Stomp (E00 efekty-Warrior): the boot leaves a glowing print and seven burning cracks run from it to the edge of the
-- field; every stone on it jumps. Pieces: client/Vfx/SkillFx/warStomp.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#C08A4A",
		sound = "",
		sg = true,
		castFx = { "warStomp_lift" },
		impact = { "warStomp_heel", "warStomp_star", "warStomp_jump", "warStomp_smoulder" },
		telegraph = "circle",
		shake = 0.5,
	},
	pieces = {
		warStomp_lift = spec("trail", "cast", { 1, 0, 0, 1 }), -- pebbles creep in under the lifted foot
		warStomp_heel = spec("core", "impact", { 1, 0, 1, 1 }), -- the stomp's flash, the print that glows to the end
		warStomp_star = spec("body", "impact", { 2, 7, 0, 2 }), -- burning cracks to the true edge, fire and soil out of them
		warStomp_jump = spec("body", "impact", { 4, 0, 0, 0 }), -- stones, dust and sparks over the whole field
		warStomp_smoulder = spec("trail", "impact", { 1, 0, 0, 0 }), -- embers
	},
}

return fx

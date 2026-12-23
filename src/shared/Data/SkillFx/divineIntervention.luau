--!strict
-- Divine Intervention (E00 efekty-Cleric): he tears a curtain of light out of the sky and hangs it between his party and
-- death. Pieces: client/Vfx/SkillFx/divineIntervention.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "divineIntervention_line" },
		impact = {
			"divineIntervention_curtain",
			"divineIntervention_pull",
			"divineIntervention_landing",
			"divineIntervention_threads",
		},
		allies = { "divineIntervention_ward" },
		shake = 0.45,
		size = 2,
		sg = true,
	},
	pieces = {
		divineIntervention_line = spec("body", "cast", { 2, 4, 0, 0 }), -- a fold of light high up, bent by the hand that takes it
		divineIntervention_curtain = spec("body", "impact", { 1, 7, 0, 0 }), -- six sheets run down, sway, lift and thin
		divineIntervention_pull = spec("core", "impact", { 1, 0, 1, 0 }), -- the line bursts alight as he hangs on it
		divineIntervention_landing = spec("body", "impact", { 3, 0, 1, 2 }), -- the hem strikes, light runs to the true edge
		divineIntervention_threads = spec("trail", "impact", { 1, 0, 0, 0 }), -- threads of it rising
		divineIntervention_ward = spec("body", "impact", { 1, 0, 0, 0 }), -- light from head to foot on everybody it covers
	},
}

return fx

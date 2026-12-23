--!strict
-- Judgement (E00 efekty-Cleric): on the one he points at falls a broad leaning blade of light and stays in the ground; the
-- mace knocks the verdict in. Pieces: client/Vfx/SkillFx/judgement.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "judgement_summon" },
		impact = { "judgement_point", "judgement_blade", "judgement_verdict", "judgement_scar" },
		shake = 0.5,
		coreDelay = 0.13, -- the blade is still falling (FALL of the pieces); the mace knocks with it
		sg = true,
	},
	pieces = {
		judgement_summon = spec("body", "cast", { 3, 5, 0, 0 }), -- light runs up out of the mace, the blade gathers over the enemy
		judgement_point = spec("body", "impact", { 1, 1, 0, 0 }), -- dust of the landing, a thread from the pointing hand to the enemy
		judgement_blade = spec("body", "impact", { 1, 5, 0, 0 }), -- the blade falls, quivers and crumbles from its end down
		judgement_verdict = spec("core", "impact", { 6, 0, 1, 0 }), -- the strike: splinters, stone, dust, and the knock of the mace
		judgement_scar = spec("trail", "impact", { 1, 0, 0, 3 }), -- a wave of dust and glowing cracks under it, embers
	},
}

return fx

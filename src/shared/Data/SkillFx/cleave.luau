--!strict
-- Cleave (E00 efekty-Warrior): the reaper. A level sickle of steel leaves the blade and mows on by itself to the edge of
-- the cone, laying the dust down to the right. Pieces: client/Vfx/SkillFx/cleave.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		sg = true,
		castFx = { "cleave_draw" },
		impact = { "cleave_glint", "cleave_sickle", "cleave_swath" },
		telegraph = "cone",
		shake = 0.18,
	},
	pieces = {
		cleave_draw = spec("body", "cast", { 2, 0, 0, 0 }), -- dust sucked toward the blade lying behind the left hip, a glint along it
		cleave_glint = spec("core", "impact", { 1, 0, 1, 0 }), -- one frame of white on the blade as it crosses the middle
		cleave_sickle = spec("body", "impact", { 1, 4, 0, 1 }), -- the sickle: a painted crescent of steel, its band and hot edge, running out to the edge of the cone
		cleave_swath = spec("trail", "impact", { 3, 0, 0, 0 }), -- the mown swath: dust laid down to the right along the edge, chips, sparks to the right
	},
}

return fx

--!strict
-- Blade Whirl (E00 efekty-Warrior): one blade unwinds a single spiral of steel round the Warrior, wider and hotter with
-- every turn, until it brakes on the left at the edge of the circle. Pieces: client/Vfx/SkillFx/bladeWhirl.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		sg = true,
		castFx = { "bladeWhirl_windup" },
		impact = { "bladeWhirl_glint", "bladeWhirl_comet", "bladeWhirl_floor" },
		everyWave = { "bladeWhirl_glint", "bladeWhirl_comet", "bladeWhirl_floor" },
	},
	pieces = {
		bladeWhirl_windup = spec("body", "cast", { 1, 2, 0, 0 }), -- the blade's first quarter turn from the right to the front, dust under the foot
		bladeWhirl_glint = spec("core", "impact", { 1, 0, 1, 0 }), -- a wink of the blade straight ahead, brighter each wave
		bladeWhirl_comet = spec("body", "impact", { 1, 6, 0, 1 }), -- the comet of steel: one turn to the left, its sparks; the last wave is half as wide again and brakes
		bladeWhirl_floor = spec("trail", "impact", { 3, 0, 0, 1 }), -- the wheel of wind over the circle, dust and grass torn round with it
	},
}

return fx

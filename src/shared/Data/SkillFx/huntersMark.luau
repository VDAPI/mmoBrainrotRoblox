--!strict
-- Hunter's Mark (E00 efekty-Hunter): the Hunter's look leaves a trail that runs to the prey and lights a stag's antlers over
-- its head. Pieces: client/Vfx/SkillFx/huntersMark.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FF7A2E",
		sound = "",
		impact = { "huntersMark_trail", "huntersMark_catch", "huntersMark_antlers", "huntersMark_embers" },
		size = 0.5,
		castFx = { "huntersMark_eye" },
		releaseFx = { "huntersMark_send" },
		sg = true,
	},
	pieces = {
		huntersMark_eye = spec("body", "cast", { 3, 0, 0, 0 }), -- a glint at the right eye, sparks drawn into it, then the ember in the hand
		huntersMark_send = spec("body", "release", { 1, 1, 0, 0 }), -- the look thrown down the arm
		huntersMark_trail = spec("trail", "impact", { 2, 1, 0, 0 }), -- hoof prints burning up one after another to the prey, embers kicked up
		huntersMark_catch = spec("core", "impact", { 2, 0, 1, 1 }), -- the prey caught: ember light round it and on the ground, sparks up its body
		huntersMark_antlers = spec("body", "impact", { 1, 6, 0, 0 }), -- the antlers growing over its head, two eyes under them
		huntersMark_embers = spec("trail", "impact", { 2, 0, 0, 0 }), -- embers shed from the antlers
	},
}

return fx

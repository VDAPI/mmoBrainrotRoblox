--!strict
-- Wind Step (E00 efekty-Hunter): the Hunter puts on the wind like a long scarf: three bands stream off to the right as the
-- body glides left, then fall on the shoulders and fly behind for as long as the skill lasts. Pieces:
-- client/Vfx/SkillFx/windstep.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#A8D8C0",
		sound = "",
		impact = { "windstep_push", "windstep_scarf", "windstep_glide" },
		castFx = { "windstep_lean" },
		sg = true,
	},
	pieces = {
		windstep_lean = spec("body", "cast", { 2, 0, 0, 0 }), -- grass and leaves lie down to the right, wind is drawn in from the left
		windstep_push = spec("core", "impact", { 5, 0, 1, 1 }), -- a slanted gust off the right foot: a crescent of air, dust, leaves, streaks
		windstep_scarf = spec("body", "impact", { 0, 6, 0, 0 }), -- the bands of wind, alive for the whole effect
		windstep_glide = spec("trail", "impact", { 3, 0, 0, 0 }), -- the left foot bites, leaves whirl up round the body, a few run at the heels
	},
}

return fx

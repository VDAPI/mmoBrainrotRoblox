--!strict
-- Weave Rune (E00 efekty-Mage): the hand draws a circle of light in the air and the palm presses it into the ground: at the
-- rune's place a great seal drops out of the air and stamps itself in, its rim catching light in four quarters. The rune
-- itself (up to 20 s) is the server's object, drawn by VfxController.watchRune. Pieces: client/Vfx/SkillFx/weaveRune.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "weaveRune_press", "weaveRune_seal", "weaveRune_wax" },
		shake = 0.1,
		castFx = { "weaveRune_draw" },
		releaseFx = { "weaveRune_stamp" },
		sg = true,
	},
	pieces = {
		weaveRune_draw = spec("body", "cast", { 1, 6, 0, 1 }), -- the circle drawn by the left hand, a rune kindling in it once it closes
		weaveRune_stamp = spec("body", "release", { 3, 0, 0, 1 }), -- the small circle stamped flat under the palm
		weaveRune_press = spec("core", "impact", { 1, 0, 1, 1 }), -- a flash running along the lines as the seal meets the ground; the lying rune breathes
		weaveRune_seal = spec("body", "impact", { 0, 4, 0, 1 }), -- the great seal falling and pressing in, its rim lit quarter by quarter
		weaveRune_wax = spec("trail", "impact", { 5, 0, 0, 0 }), -- dust squeezed out from under the rim, eight tongues of the element on it, motes rising
	},
}

return fx

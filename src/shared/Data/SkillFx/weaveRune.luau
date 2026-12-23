--!strict
-- Weave Rune (E00 efekty-Mage): the hand winds a circle of glowing threads in the air and the palm presses it into the ground:
-- at the rune's place a great whorl of them drops out of the air and weaves itself into the earth (no triangles, no stars). The rune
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
		weaveRune_draw = spec("body", "cast", { 1, 6, 0, 1 }), -- the circle drawn by the left hand, threads winding up in it once it closes
		weaveRune_stamp = spec("body", "release", { 4, 0, 0, 1 }), -- the blow's flash at the palm, a small whorl left under it
		weaveRune_press = spec("core", "impact", { 1, 0, 1, 1 }), -- a flash round the rim as the weave meets the ground; the lying rune breathes
		weaveRune_seal = spec("body", "impact", { 0, 7, 0, 1 }), -- the great whorl falling, then seven threads winding out to the rim, crossing one another
		weaveRune_wax = spec("trail", "impact", { 5, 0, 0, 0 }), -- dust squeezed out from under the rim, eight tongues of the element on it, motes rising
	},
}

return fx

--!strict
-- Woven Shields (E00 efekty-Mage): needle and thread: one taut thread of the weapon's element runs from the mage to ally
-- after ally and laces round every body, a lattice on the mage; the weave stays as long as the shield. Pieces:
-- client/Vfx/SkillFx/wovenShields.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "wovenShields_pluck", "wovenShields_lattice", "wovenShields_close", "wovenShields_lint" },
		allies = { "wovenShields_stitch" },
		castFx = { "wovenShields_thread" },
		releaseFx = { "wovenShields_taut" },
		sg = true,
	},
	pieces = {
		wovenShields_thread = spec("body", "cast", { 1, 5, 0, 0 }), -- a slack thread drawn between the left hand and the weapon's head, loose threads running in from all round
		wovenShields_taut = spec("body", "release", { 1, 1, 0, 0 }), -- pulled taut, trembling like a string
		wovenShields_pluck = spec("core", "impact", { 1, 0, 1, 0 }), -- a glint at the middle of the string
		wovenShields_lattice = spec("body", "impact", { 0, 8, 0, 0 }), -- the weave laced up round the mage: three threads each way, a sheet of clear light in its fields; it stays, dimmed
		wovenShields_close = spec("body", "impact", { 3, 0, 1, 1 }), -- it draws tight: a flash of the whole weave, a wave over the ground
		wovenShields_lint = spec("trail", "impact", { 2, 0, 0, 0 }), -- glints on the crossings, the element shed as it tightens
		wovenShields_stitch = spec("body", "impact", { 1, 3, 0, 0 }), -- on an ally: the thread flying in from the one before, the crossed pair laced round him
	},
}

return fx

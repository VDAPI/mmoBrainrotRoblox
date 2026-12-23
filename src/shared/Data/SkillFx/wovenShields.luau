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
		wovenShields_taut = spec("body", "release", { 2, 3, 0, 0 }), -- pulled taut, trembling like a string; a knot of the weave, three studs across, flashes on the chest
		wovenShields_pluck = spec("core", "impact", { 0, 0, 1, 0 }), -- the light of it on the mage
		wovenShields_lattice = spec("body", "impact", { 0, 6, 0, 0 }), -- the weave laced up round the mage: four threads, the fields between them filling with light from below; it stays
		wovenShields_close = spec("body", "impact", { 3, 2, 1, 0 }), -- a flash of the whole weave, a braid eight studs across laid on the ground
		wovenShields_lint = spec("trail", "impact", { 2, 0, 0, 0 }), -- glints on the crossings, the element shed as it tightens
		wovenShields_stitch = spec("body", "impact", { 1, 2, 0, 0 }), -- on an ally: the thread flying in from the one before, then the crossed pair laced round him
	},
}

return fx

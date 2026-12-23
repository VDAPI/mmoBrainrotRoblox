--!strict
-- Guardian Angel (E00 efekty-Cleric): two huge wings close over the party like a roof and press the air out to the edge; the
-- save: they clap shut round the dying one. Pieces: client/Vfx/SkillFx/guardianAngel.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "guardianAngel_rise" },
		impact = { "guardianAngel_roof", "guardianAngel_press", "guardianAngel_fall" },
		allies = { "guardianAngel_ward" },
		extras = { angelSave = { "guardianAngel_save" } },
		shake = 0.3,
		size = 1.6,
		sg = true,
	},
	pieces = {
		guardianAngel_rise = spec("body", "cast", { 4, 2, 0, 0 }), -- feathers start up after the arm, the two leading edges draw themselves
		guardianAngel_roof = spec("body", "impact", { 2, 6, 0, 0 }), -- two wings: a bright leading edge and two rows of quills each, loose feathers
		guardianAngel_press = spec("core", "impact", { 3, 0, 1, 2 }), -- it is pressed down: air, dust and light run to the edge
		guardianAngel_fall = spec("trail", "impact", { 2, 0, 0, 0 }), -- the feathers sink
		guardianAngel_ward = spec("body", "impact", { 2, 2, 0, 0 }), -- light on an ally, small wings folded on the shoulder blades while the ward lasts
		guardianAngel_save = spec("core", "impact", { 4, 4, 1, 1 }), -- the wings clap shut, a seam of light, a burst of feathers
	},
}

return fx

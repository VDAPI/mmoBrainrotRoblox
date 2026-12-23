--!strict
-- Sanctuary (E00 efekty-Cleric): the drawn ring fills with the light of a stained-glass window nobody sees: a rose of
-- curved panes, green and gold, slanting shafts falling into them. Pieces: client/Vfx/SkillFx/sanctuary.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "heal",
		sound = "",
		castFx = { "sanctuary_stroke" },
		impact = { "sanctuary_floor", "sanctuary_shafts", "sanctuary_lift" },
		telegraph = "circle",
		sg = true,
	},
	pieces = {
		sanctuary_stroke = spec("body", "cast", { 2, 4, 0, 0 }), -- the line behind the weapon and the edge it draws
		sanctuary_floor = spec("body", "impact", { 0, 0, 0, 4 }), -- the panes light up one after another and lie still
		sanctuary_shafts = spec("trail", "impact", { 1, 3, 0, 0 }), -- slanting shafts creeping round, motes in them
		sanctuary_lift = spec("core", "impact", { 2, 0, 1, 0 }), -- the light lifted out of the ring
	},
}

return fx

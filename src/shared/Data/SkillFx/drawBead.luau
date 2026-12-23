--!strict
-- Draw a Bead (E00 efekty-Hunter): one point of light climbs the prey to its heart and a hawk's iris closes round it while
-- the leaves in the air hold their breath. Pieces: client/Vfx/SkillFx/drawBead.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FFB640",
		sound = "",
		impact = { "drawBead_mark", "drawBead_iris", "drawBead_breath" },
		size = 0.5,
		castFx = { "drawBead_climb" },
		sg = true,
	},
	pieces = {
		drawBead_climb = spec("body", "cast", { 2, 2, 0, 0 }), -- the bead rises from the prey's feet to its heart, drawing a line of light up it
		drawBead_mark = spec("core", "impact", { 3, 1, 1, 0 }), -- it stops: one glint; the sight line from the weapon, held as he follows the prey
		drawBead_iris = spec("body", "impact", { 0, 6, 0, 1 }), -- a ring drawn shut round the heart, six blades growing in from it to a point
		drawBead_breath = spec("trail", "impact", { 4, 0, 0, 1 }), -- leaves hang still and then fall, the ring lets go; a small bead stays on the chest while it lasts
	},
}

return fx

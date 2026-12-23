--!strict
-- Piercing Bolt (E00 efekty-Hunter): a lance of wind ploughs the whole line, throwing the ground up on both sides of it.
-- Pieces: client/Vfx/SkillFx/piercingArrow.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		impact = { "piercingArrow_lance", "piercingArrow_plough", "piercingArrow_ruts", "piercingArrow_end" },
		telegraph = "line",
		shake = 0.2,
		castFx = { "piercingArrow_draw" },
		releaseFx = { "piercingArrow_burst" },
		sg = true,
	},
	pieces = {
		piercingArrow_draw = spec("body", "cast", { 3, 2, 0, 0 }), -- wind and leaves hauled along the body to the hip, dust of the leap
		piercingArrow_burst = spec("body", "release", { 3, 0, 1, 0 }), -- the air bursts open behind the shot
		piercingArrow_lance = spec("core", "impact", { 1, 3, 1, 0 }), -- one great V-shaped head with two winged waves, as wide as the line
		piercingArrow_plough = spec("body", "impact", { 4, 0, 0, 0 }), -- earth, dust and leaves thrown up to both sides as it passes
		piercingArrow_ruts = spec("trail", "impact", { 0, 4, 0, 0 }), -- two torn ruts on the line's true edges
		piercingArrow_end = spec("trail", "impact", { 3, 0, 0, 0 }), -- the wind breaks at the end of the line, leaves drift down
	},
}

return fx

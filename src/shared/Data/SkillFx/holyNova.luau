--!strict
-- Holy Nova (E00 efekty-Cleric): the Cleric bursts into bloom: a low crown of uneven petals of light, gold burns,
-- green heals. Pieces: client/Vfx/SkillFx/holyNova.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "holyNova_breath" },
		impact = { "holyNova_star", "holyNova_edge", "holyNova_rain" },
		telegraph = "circle",
		shake = 0.22,
		sg = true,
	},
	pieces = {
		holyNova_breath = spec("body", "cast", { 3, 0, 0, 0 }), -- light drawn into the chest, then only a spark
		holyNova_star = spec("core", "impact", { 2, 7, 1, 0 }), -- seven uneven petals bowing to the edge, small ones flying between them
		holyNova_edge = spec("body", "impact", { 2, 0, 0, 2 }), -- gold edge at the true radius, green inside, dust
		holyNova_rain = spec("trail", "impact", { 2, 0, 0, 0 }), -- light hangs a moment, then sinks
	},
}

return fx

--!strict
-- Titan's Wrath (E00 efekty-Warrior): behind the Warrior a giant's ghostly greatsword repeats every blow: down on the left,
-- on the right, and the last one, twice as large, splits the whole field. Pieces: client/Vfx/SkillFx/titansWrath.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#E8C25A",
		sound = "",
		sg = true,
		castFx = { "titansWrath_raise" },
		impact = {
			"titansWrath_edge",
			"titansWrath_furrow",
			"titansWrath_field",
			"titansWrath_blade",
			"titansWrath_cool",
		},
		everyWave = {
			"titansWrath_edge",
			"titansWrath_furrow",
			"titansWrath_field",
			"titansWrath_blade",
			"titansWrath_cool",
		},
		telegraph = "circle",
		shake = 0.8,
	},
	pieces = {
		titansWrath_raise = spec("body", "cast", { 1, 5, 0, 0 }), -- the first giant blade stands up behind him and falls
		titansWrath_edge = spec("core", "impact", { 0, 0, 1, 1 }), -- light on the field; the last: the ground glows to its edge
		titansWrath_furrow = spec("body", "impact", { 6, 0, 0, 2 }), -- the slit it leaves, pointed at both ends: soil, sparks, fire, stones
		titansWrath_blade = spec("body", "impact", { 0, 5, 0, 0 }), -- the next blow's blade
		titansWrath_field = spec("body", "impact", { 3, 0, 0, 1 }), -- the last: dust and light to the true edge, stones jump
		titansWrath_cool = spec("trail", "impact", { 2, 0, 0, 0 }), -- the last: embers sink, the slit smokes
	},
}

return fx

--!strict
-- Shield of Faith (E00 efekty-Cleric): a great shield of light is planted before the ally, takes a test blow and breaks up
-- into small shields that go round him. Pieces: client/Vfx/SkillFx/shieldOfFaith.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "shieldOfFaith_take" },
		impact = { "shieldOfFaith_plant", "shieldOfFaith_pavise", "shieldOfFaith_motes" },
		size = 0.6,
		sg = true,
	},
	pieces = {
		shieldOfFaith_take = spec("body", "cast", { 2, 1, 0, 0 }), -- the light slides off the weapon into the left hand, an edge grows from it
		shieldOfFaith_plant = spec("core", "impact", { 3, 0, 1, 0 }), -- its lower end strikes the ground, the shielded one lights up
		shieldOfFaith_pavise = spec("body", "impact", { 1, 7, 0, 1 }), -- the pavise: two pale leaves, a rim with hard corners, a ridge; the test blow
		shieldOfFaith_motes = spec("trail", "impact", { 1, 0, 0, 0 }), -- small shields of the same make going round him while the ward lasts, chips of light
	},
}

return fx

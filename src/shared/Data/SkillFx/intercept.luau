--!strict
-- Intercept (E00 efekty-Warrior): the golden arc of a leap ends in a roof: two shield halves as wide as gates fall shut over
-- the ally. Pieces: client/Vfx/SkillFx/intercept.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#E8C25A",
		sound = "",
		sg = true,
		castFx = { "intercept_coil" },
		-- the roof on `t`: the protected ally (the Warrior himself in the self variant); 10A: the second ally's own
		impact = { "intercept_leap", "intercept_land", "intercept_roof", "intercept_bond" },
		allies = { "intercept_roof" },
		shake = 0.25,
	},
	pieces = {
		intercept_coil = spec("trail", "cast", { 2, 0, 0, 0 }), -- sparks on the shield, dust kicked back
		intercept_leap = spec("body", "impact", { 1, 5, 0, 0 }), -- the arc of the leap, dust where he left
		intercept_land = spec("core", "impact", { 3, 0, 0, 1 }), -- the knee in the earth
		intercept_roof = spec("body", "impact", { 2, 1, 1, 0 }), -- two halves of a roof (parts), the ridge burns, sparks down it
		intercept_bond = spec("trail", "impact", { 1, 1, 0, 0 }), -- light from the eaves, a thread between the two
	},
}

return fx

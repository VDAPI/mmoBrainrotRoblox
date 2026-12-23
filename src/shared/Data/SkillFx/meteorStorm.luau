--!strict
-- Meteor Storm (E00 efekty-Mage): three blows of the fist crack the sky open, one rift each, and a burning rain slants out
-- of them. Pieces: client/Vfx/SkillFx/meteorStorm.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "meteorStorm_drums", "meteorStorm_sky", "meteorStorm_rain" },
		strike = { "meteorStorm_blaze", "meteorStorm_fountain", "meteorStorm_pit" },
		leadStrike = true,
		telegraph = "circle",
		shake = 0.5,
		castFx = { "meteorStorm_comet", "meteorStorm_rim" },
		sg = true,
	},
	pieces = {
		meteorStorm_comet = spec("body", "cast", { 3, 0, 0, 0 }), -- the mage himself a meteor: fire off his fist, a trail
		meteorStorm_rim = spec("body", "cast", { 2, 0, 0, 1 }), -- the circle catching from its rim inwards
		meteorStorm_drums = spec("body", "impact", { 3, 0, 1, 0 }), -- three blows of the fist: flash, fire and earth under it
		meteorStorm_sky = spec("body", "impact", { 2, 0, 0, 3 }), -- every blow opens one more rift over the circle, wider
		meteorStorm_rain = spec("body", "impact", { 2, 3, 0, 0 }), -- the burning rain, all of it one way
		meteorStorm_blaze = spec("core", "impact", { 2, 1, 1, 0 }), -- a rock lands: the flash, the streak it came along
		meteorStorm_fountain = spec("body", "impact", { 3, 0, 0, 0 }), -- fire, earth and sparks thrown out on the far side
		meteorStorm_pit = spec("trail", "impact", { 4, 0, 0, 1 }), -- the pit burning and cracked; the last rock's wave of heat to the rim
	},
}

return fx

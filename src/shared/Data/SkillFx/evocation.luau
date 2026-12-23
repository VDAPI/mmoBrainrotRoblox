--!strict
-- Evocation (E00 efekty-Mage): the rain falls upwards. Drops of mana leave the ground in seven streams round the mage and carry
-- him; with every breath of the motion they hang still for a moment, bend and pour into his chest. When it ends, what is
-- left falls back as ordinary rain. Pieces: client/Vfx/SkillFx/evocation.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#6FA8FF",
		sound = "",
		impact = { "evocation_puddle", "evocation_rain", "evocation_breath", "evocation_drops" },
		sg = true,
	},
	pieces = {
		evocation_puddle = spec("body", "impact", { 2, 0, 0, 1 }), -- a circle under the feet, drops trembling on it, the first ones coming off
		evocation_rain = spec("body", "impact", { 0, 7, 0, 1 }), -- seven streams of drops running up, 13 studs tall, bending into the chest with every breath
		evocation_breath = spec("core", "impact", { 3, 0, 1, 1 }), -- the mana swallowed: a flash in the chest, a ring closing on the ground
		evocation_drops = spec("trail", "impact", { 5, 0, 0, 0 }), -- single drops between the streams, light over the whole body, the rain falling back at the end
	},
}

return fx

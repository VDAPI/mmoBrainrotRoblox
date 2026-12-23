--!strict
-- Renew (E00 efekty-Cleric): a breath carries leaves to the ally, they close to a laurel wreath that stays with the healing.
-- Pieces: client/Vfx/SkillFx/renew.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "heal",
		sound = "",
		castFx = { "renew_cup" },
		impact = { "renew_breath", "renew_wreath", "renew_bloom" },
		size = 0.5,
		sg = true,
	},
	pieces = {
		renew_cup = spec("body", "cast", { 3, 0, 0, 0 }), -- leaves turn in the cup of both hands
		renew_breath = spec("trail", "impact", { 2, 1, 0, 0 }), -- they fly to the ally on a breath
		renew_wreath = spec("body", "impact", { 3, 2, 0, 0 }), -- the wreath closes at the chest, sinks to the waist and turns there
		renew_bloom = spec("core", "impact", { 5, 0, 1, 1 }), -- light runs down the body, a flash of leaf green as it closes
	},
}

return fx

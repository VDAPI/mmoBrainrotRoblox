--!strict
-- Arcane Discharge (E00 efekty-Mage): a handful of stars crushed on the hip and fired like a cannon. The bolts open into a fan
-- as they leave (three, and one more for every Arcane Charge spent, up to seven), close again on the target and strike one
-- point, which opens into a wheel of light, larger with every charge. Pieces: client/Vfx/SkillFx/arcaneDischarge.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#B07CFF",
		sound = "",
		projectile = "orb",
		flight = "arcaneDischarge_flight",
		launch = "weapon",
		size = 0.8,
		chargeSize = 0.15, -- (the flight reads the charges out of its size)
		impact = { "arcaneDischarge_point", "arcaneDischarge_wheel", "arcaneDischarge_shards" },
		castFx = { "arcaneDischarge_crush" },
		releaseFx = { "arcaneDischarge_cannon" },
		sg = true,
	},
	pieces = {
		arcaneDischarge_crush = spec("body", "cast", { 3, 3, 0, 0 }), -- the charges dragged to the right hip on three threads and crushed into one point
		arcaneDischarge_cannon = spec("body", "release", { 5, 0, 1, 0 }), -- a cone of light out of the weapon, a blast of dust behind the mage
		arcaneDischarge_flight = spec("body", "flight", { 1, 7, 0, 0 }), -- the fan of 3-7 bolts, opening and closing
		arcaneDischarge_point = spec("core", "impact", { 1, 0, 1, 0 }), -- the one point they all strike
		arcaneDischarge_wheel = spec("body", "impact", { 1, 0, 0, 2 }), -- the wheel of strokes opening out of it, facing the mage
		arcaneDischarge_shards = spec("trail", "impact", { 2, 0, 0, 0 }), -- splinters of the bolts, sinking and going out
	},
}

return fx

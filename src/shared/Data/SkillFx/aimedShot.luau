--!strict
-- Aimed Shot (E00 efekty-Hunter): a needle of wind goes straight through the target and tears a cone of splinters out of
-- its back. Pieces: client/Vfx/SkillFx/aimedShot.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		projectile = "arrow",
		launch = "l",
		flight = "aimedShot_flight",
		impact = { "aimedShot_point", "aimedShot_exit", "aimedShot_wake" },
		size = 0.8,
		castFx = { "aimedShot_draw" },
		releaseFx = { "aimedShot_loose" },
		sg = true,
	},
	pieces = {
		aimedShot_draw = spec("body", "cast", { 2, 1, 0, 0 }), -- leaves sinking to the front foot, dust at its stamp, a line of light along the drawn arrow
		aimedShot_loose = spec("body", "release", { 0, 1, 0, 1 }), -- one flat ring of wind across the shot, a flash down the string
		aimedShot_flight = spec("body", "flight", { 0, 1, 0, 0 }), -- the arrow and one long thin needle, dead straight
		aimedShot_point = spec("core", "impact", { 1, 0, 1, 0 }), -- a small flash where it goes in
		aimedShot_exit = spec("body", "impact", { 2, 5, 0, 0 }), -- the needle out of the back, streaks and splinters flaring round it
		aimedShot_wake = spec("trail", "impact", { 1, 0, 0, 0 }), -- dust drawn out along the ground behind the target
	},
}

return fx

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
		aimedShot_draw = spec("body", "cast", { 4, 1, 0, 1 }), -- wind and leaves drawn in from round the whole body, a wheel of wind closing on the arrow, dust at the stamp
		aimedShot_loose = spec("body", "release", { 2, 0, 1, 1 }), -- a burst of wind across the shot, leaves thrown out round the archer
		aimedShot_flight = spec("body", "flight", { 1, 3, 0, 0 }), -- the arrow, a white needle with a long green tail, the grass lying down and leaves torn up under it
		aimedShot_point = spec("core", "impact", { 1, 0, 1, 0 }), -- one bright frame where it goes in
		aimedShot_exit = spec("body", "impact", { 3, 8, 0, 1 }), -- four long tapered blades of wind with dark edges out of the back, a ring of air, feathers, splinters, streaks
		aimedShot_wake = spec("trail", "impact", { 2, 0, 0, 0 }), -- dust and leaves fanned out over the ground behind the target
	},
}

return fx

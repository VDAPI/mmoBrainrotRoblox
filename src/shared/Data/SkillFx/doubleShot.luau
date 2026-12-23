--!strict
-- Double Shot (E00 efekty-Hunter): two arrows leave from both sides and close on the target like a pair of shears. Pieces:
-- client/Vfx/SkillFx/doubleShot.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		projectile = "arrow",
		launch = "l",
		flight = "doubleShot_flight",
		impact = { "doubleShot_cut", "doubleShot_chips", "doubleShot_fletch" },
		size = 0.7,
		castFx = { "doubleShot_slip" },
		releaseFx = { "doubleShot_loose" },
		sg = true,
	},
	-- (per arrow; two or three arrows overlap)
	pieces = {
		doubleShot_slip = spec("body", "cast", { 3, 0, 0, 0 }), -- wind drawn to the bow, leaves and dust swept to the left with the first slip
		doubleShot_loose = spec("body", "release", { 1, 2, 0, 0 }), -- a flash along the bow: level, then upright
		doubleShot_flight = spec("body", "flight", { 1, 2, 0, 0 }), -- the arrow swinging out to its own side and back in, a cream tail with a dark edge, leaves off it
		doubleShot_cut = spec("core", "impact", { 1, 4, 0, 0 }), -- one curved blade over the target, larger than it is: the second closes the shears with a flash
		doubleShot_chips = spec("body", "impact", { 3, 0, 0, 0 }), -- leaves and chips thrown across; with the last one a gust over the ground
		doubleShot_fletch = spec("trail", "impact", { 1, 0, 0, 0 }), -- after the last one: torn fletchings turning down
	},
}

return fx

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
		doubleShot_slip = spec("body", "cast", { 1, 0, 0, 0 }), -- leaves swept to the left with the first slip
		doubleShot_loose = spec("body", "release", { 0, 1, 0, 0 }), -- a flash along the bow: level, then upright
		doubleShot_flight = spec("body", "flight", { 0, 1, 0, 0 }), -- the arrow swinging out to its own side and back in
		doubleShot_cut = spec("core", "impact", { 0, 2, 0, 0 }), -- one curved slash from the arrow's side: two make the shears
		doubleShot_chips = spec("body", "impact", { 1, 0, 0, 0 }), -- a few chips thrown on across
		doubleShot_fletch = spec("trail", "impact", { 1, 0, 0, 0 }), -- after the last one: two torn fletchings turning down
	},
}

return fx

--!strict
-- Pinning Shot (E00 efekty-Hunter): one long arrow nails the enemy's shadow to the ground beside its foot. Pieces:
-- client/Vfx/SkillFx/pinningShot.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		projectile = "arrow",
		launch = "l",
		flight = "pinningShot_flight",
		impact = { "pinningShot_nail", "pinningShot_shaft", "pinningShot_shadow", "pinningShot_ground" },
		size = 0.8,
		shake = 0.14,
		castFx = { "pinningShot_leap" },
		releaseFx = { "pinningShot_loose" },
		sg = true,
	},
	pieces = {
		pinningShot_leap = spec("body", "cast", { 3, 0, 0, 0 }), -- dust and leaves torn off the ground by the hop, wind drawn onto the string
		pinningShot_loose = spec("body", "release", { 1, 0, 0, 1 }), -- a ring of wind across the steep shot, streaks down
		pinningShot_flight = spec("body", "flight", { 1, 1, 0, 0 }), -- the arrow with a broad tail, down to the foot
		pinningShot_nail = spec("core", "impact", { 1, 0, 1, 0 }), -- the strike at the foot
		pinningShot_shaft = spec("body", "impact", { 0, 3, 0, 0 }), -- the long arrow quivering, a shaft of light down it, a rope to the leg
		pinningShot_shadow = spec("body", "impact", { 0, 4, 0, 1 }), -- the shadow drawn in from all sides under the arrow
		pinningShot_ground = spec("trail", "impact", { 6, 0, 0, 0 }), -- earth, dust, leaves pressed flat, leaves falling after the hop
	},
}

return fx

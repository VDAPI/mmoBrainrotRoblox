--!strict
-- Heartseeker (E00 efekty-Hunter): silence, then the shot. A great bow of golden light stands round the Hunter, a thread ties
-- its string to the enemy's heart, a lens closes on it with three heartbeats, and the arrow breaks it like glass.
-- Pieces: client/Vfx/SkillFx/heartseeker.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FFC85A",
		sound = "",
		projectile = "arrow",
		launch = "l",
		flight = "heartseeker_flight",
		impact = { "heartseeker_point", "heartseeker_shatter", "heartseeker_shards", "heartseeker_dust" },
		size = 0.8,
		shake = 0.35,
		castFx = { "heartseeker_bow", "heartseeker_thread" },
		releaseFx = { "heartseeker_loose" },
		sg = true,
	},
	pieces = {
		heartseeker_bow = spec("body", "cast", { 2, 4, 1, 0 }), -- the great bow: two limbs and a string drawn by the right hand, beating with the heart
		heartseeker_thread = spec("body", "cast", { 2, 1, 0, 3 }), -- the thread to the heart, the beats running along it, the lens closing in three steps
		heartseeker_loose = spec("body", "release", { 2, 4, 1, 1 }), -- the limbs spring open, the string rings, the bow falls to dust
		heartseeker_flight = spec("body", "flight", { 1, 2, 0, 0 }), -- a needle of gold along the thread, its whole way stays lit
		heartseeker_point = spec("core", "impact", { 2, 0, 1, 0 }), -- one point of light, a held breath, the break
		heartseeker_shatter = spec("body", "impact", { 1, 6, 0, 2 }), -- cracks of gold through the air, facing the camera
		heartseeker_shards = spec("body", "impact", { 1, 0, 0, 0 }), -- the glass itself flying apart and falling
		heartseeker_dust = spec("trail", "impact", { 3, 0, 0, 0 }), -- gold dust hanging and sinking, the wave over the grass
	},
}

return fx

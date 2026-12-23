--!strict
-- The Drive (E00 efekty-Hunter): the beat. Flat shots stake the ground and a wall of dust and leaves closes on the
-- middle with the game it drives. Pieces: client/Vfx/SkillFx/drive.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		impact = { "drive_fence", "drive_wall", "drive_clash", "drive_ruts" },
		coreDelay = 0.22, -- the shake and the sound come with the clash, when the server deals the damage
		telegraph = "circle",
		shake = 0.36,
		castFx = { "drive_rumble" },
		releaseFx = { "drive_volley", "drive_stamp" },
		sg = true,
	},
	pieces = {
		drive_rumble = spec("body", "cast", { 2, 0, 0, 2 }), -- the ground drumming out from the Hunter, leaves drawn to the bow
		drive_volley = spec("body", "release", { 1, 4, 0, 0 }), -- two horns of driven air from the Hunter's side round both flanks to the far one, low
		drive_stamp = spec("body", "release", { 1, 0, 0, 0 }), -- the right foot down: a bank of dust to both sides
		drive_fence = spec("trail", "impact", { 1, 0, 0, 0 }), -- flat shots driven in as stakes leaning outwards, in pairs from the Hunter's side to the far one, and the bank of dust running with them
		drive_wall = spec("body", "impact", { 8, 4, 0, 1 }), -- the wall closing from the edge to the middle in 0.22 s
		drive_clash = spec("core", "impact", { 4, 0, 1, 1 }), -- the walls meet: a column of dust, leaves thrown high, a wave back out
		drive_ruts = spec("trail", "impact", { 1, 3, 0, 0 }), -- ruts dragged to the middle, leaves coming down
	},
}

return fx

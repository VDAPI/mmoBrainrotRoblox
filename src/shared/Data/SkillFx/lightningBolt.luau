--!strict
-- Lightning Bolt (E00 efekty-Mage): flint and steel. A zigzag jumps out of the struck air in leaps, goes straight through
-- the target and splits into a fork behind it, twice. Pieces: client/Vfx/SkillFx/lightningBolt.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		projectile = "bolt",
		flight = "lightningBolt_flight",
		launch = "r", -- the pointing hand (at the release the staff's tip is over the shoulder)
		impact = { "lightningBolt_crack", "lightningBolt_fork", "lightningBolt_static" },
		size = 0.6,
		castFx = { "lightningBolt_scrape" },
		releaseFx = { "lightningBolt_spark" },
		sg = true,
	},
	pieces = {
		lightningBolt_scrape = spec("body", "cast", { 1, 2, 0, 0 }), -- sparks drawn to the tip, then the scratch of the stroke on the air
		lightningBolt_spark = spec("body", "release", { 2, 0, 1, 0 }), -- the burst where the stroke stops
		lightningBolt_flight = spec("body", "flight", { 1, 4, 0, 0 }), -- a thick zigzag, white in a violet rim, leaping in jumps, a dark frame between them
		lightningBolt_crack = spec("core", "impact", { 1, 0, 1, 0 }), -- a frame of white light in the body
		lightningBolt_fork = spec("body", "impact", { 2, 8, 0, 1 }), -- the whole way of the bolt lit at once and branches bursting out of the body; a dark moment; four more branches
		lightningBolt_static = spec("trail", "impact", { 3, 0, 0, 1 }), -- the forked burn on the ground, smoke, three late snaps on the body
	},
}

return fx

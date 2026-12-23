--!strict
-- Blizzard (E00 efekty-Mage): a wall of driven snow sweeps the circle from one side, then from the other, until the world
-- stands still: at the freezing wave the wind breaks off, the flakes hang in the air and fins of ice stand up the way it
-- blew; the next gust breaks them. Pieces: client/Vfx/SkillFx/blizzard.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "blizzard_flare", "blizzard_gust", "blizzard_ground", "blizzard_still", "blizzard_settle" },
		everyWave = { "blizzard_flare", "blizzard_gust", "blizzard_still", "blizzard_settle" },
		waves = true,
		telegraph = "circle",
		shake = 0.4,
		castFx = { "blizzard_sway" },
		sg = true,
	},
	pieces = {
		blizzard_sway = spec("body", "cast", { 6, 0, 0, 0 }), -- a gust left, a wider one right; snow over the target, the wall banking up
		blizzard_flare = spec("core", "impact", { 1, 0, 1, 0 }), -- cold glints over the circle
		blizzard_gust = spec("body", "impact", { 6, 5, 0, 0 }), -- the front as wide as the circle: an unbroken curtain (blue mass, white crest) 6 studs high, driven snow, flakes, splinters, two slanting bands; at the freezing wave three great fins instead
		blizzard_ground = spec("trail", "impact", { 1, 2, 0, 2 }), -- whitened ground, a bank of snow on the true edge, the storm going round over it to the end
		blizzard_still = spec("body", "impact", { 4, 0, 0, 1 }), -- the freezing wave: hanging snow, a frost seal, small ice, the burst
		blizzard_settle = spec("trail", "impact", { 3, 0, 0, 0 }), -- after the last gust: drifts on the edge, flakes falling straight down
	},
}

return fx

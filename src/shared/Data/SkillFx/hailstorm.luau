--!strict
-- Hailstorm (E00 efekty-Mage): a handful of hail thrown at the ground until the cloud itself comes down. Lumps of ice, not
-- sparks: they fall slanting from the left, then from the right, bounce, and lie there white; the last wave drops the
-- cloud. The hail starts 0.28 s before its damage. Pieces: client/Vfx/SkillFx/hailstorm.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "hailstorm_glints", "hailstorm_bounce", "hailstorm_cloud", "hailstorm_white" },
		everyWave = { "hailstorm_glints", "hailstorm_bounce", "hailstorm_white" },
		waves = true,
		telegraph = "circle",
		shake = 0.15,
		castFx = { "hailstorm_handful", "hailstorm_throw" },
		sg = true,
	},
	pieces = {
		hailstorm_handful = spec("body", "cast", { 1, 0, 0, 0 }), -- lumps of hail closing in the raised left hand
		hailstorm_throw = spec("body", "cast", { 7, 4, 0, 0 }), -- the cloud drawn together over the circle, the first fall: great lumps dragging tails, small hail
		hailstorm_glints = spec("core", "impact", { 1, 0, 1, 0 }), -- one frame of white where each lump strikes
		hailstorm_bounce = spec("body", "impact", { 2, 0, 0, 0 }), -- the lumps bounce once and scatter; the last wave's are big
		hailstorm_cloud = spec("body", "impact", { 8, 5, 0, 0 }), -- the cloud, the falls of the later waves, the last with the cloud itself
		hailstorm_white = spec("trail", "impact", { 2, 0, 0, 0 }), -- splinters of the great lumps, hail lying white on the ground, melting
	},
}

return fx

--!strict
-- Heavy Bolt (E00 efekty-Hunter): an iron ram shaped like a bolt presses the air into the target like a shield. Pieces:
-- client/Vfx/SkillFx/heavyBolt.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#7A5C3A",
		sound = "",
		projectile = "arrow",
		launch = "l",
		flight = "heavyBolt_flight",
		impact = { "heavyBolt_blow", "heavyBolt_press", "heavyBolt_ruts" },
		size = 1.1,
		shake = 0.15,
		castFx = { "heavyBolt_brace" },
		releaseFx = { "heavyBolt_kick" },
		sg = true,
	},
	pieces = {
		heavyBolt_brace = spec("body", "cast", { 1, 0, 0, 1 }), -- a glint of iron at the string, the air before the crossbow packed into a small disc
		heavyBolt_kick = spec("body", "release", { 2, 0, 0, 0 }), -- sparks off the lock, down and aside; dust kicked back from the right heel
		heavyBolt_flight = spec("body", "flight", { 0, 1, 0, 0 }), -- a big bolt with a thick dark tail, sagging a little
		heavyBolt_blow = spec("core", "impact", { 1, 0, 1, 0 }), -- one short warm flash
		heavyBolt_press = spec("body", "impact", { 2, 0, 0, 2 }), -- the disc of pressure standing across the shot, dust and iron thrown out from its rim
		heavyBolt_ruts = spec("trail", "impact", { 1, 2, 0, 0 }), -- two ruts under the target's feet, pushed back
	},
}

return fx

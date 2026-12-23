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
		heavyBolt_brace = spec("body", "cast", { 3, 0, 0, 1 }), -- sparks drawn to the bolt, the air before the crossbow packed into a disc, dust at the feet
		heavyBolt_kick = spec("body", "release", { 3, 0, 1, 0 }), -- a tongue of fire at the lock, sparks, dust kicked back from the right heel
		heavyBolt_flight = spec("body", "flight", { 2, 2, 0, 1 }), -- a big bolt with a glowing head and tail, shoving a swelling shield of air ahead
		heavyBolt_blow = spec("core", "impact", { 1, 0, 1, 0 }), -- one hot flash
		heavyBolt_press = spec("body", "impact", { 3, 6, 0, 0 }), -- the shield of air broken into a ring of sharp splinters flying apart, dust, iron thrown on past the target
		heavyBolt_ruts = spec("trail", "impact", { 3, 2, 0, 0 }), -- a crooked gash with embers in it torn on behind the target, dust and smoke over it
	},
}

return fx

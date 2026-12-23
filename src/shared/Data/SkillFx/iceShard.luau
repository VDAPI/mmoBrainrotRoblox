--!strict
-- Ice Shard (E00 efekty-Mage): a bayonet of ice that drives in and stays. Two hard clicks at the weapon's head, a rigid
-- needle, then a dead still crown of splinters in the target that breaks half a second later. Pieces:
-- client/Vfx/SkillFx/iceShard.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		projectile = "shard",
		flight = "iceShard_flight",
		launch = "both",
		impact = { "iceShard_glint", "iceShard_stuck", "iceShard_break" },
		size = 0.7,
		castFx = { "iceShard_facets" },
		releaseFx = { "iceShard_thrust" },
		sg = true,
	},
	pieces = {
		iceShard_facets = spec("body", "cast", { 0, 0, 0, 2 }), -- two facets click onto the weapon's head and stand still
		iceShard_thrust = spec("body", "release", { 1, 0, 0, 0 }), -- chips of ice knocked off ahead
		iceShard_flight = spec("body", "flight", { 1, 2, 0, 0 }), -- the needle: a ground blade of ice, frost behind it
		iceShard_glint = spec("core", "impact", { 1, 0, 1, 0 }), -- one frame of white where it enters
		iceShard_stuck = spec("body", "impact", { 0, 6, 0, 0 }), -- the needle standing in the body, a crown of three fangs it split off
		iceShard_break = spec("trail", "impact", { 2, 0, 0, 0 }), -- it cracks after 0.45 s: shards fall, a breath of rime
	},
}

return fx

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
		iceShard_facets = spec("body", "cast", { 2, 2, 0, 0 }), -- a bayonet of ice clicks onto the weapon in two steps, flakes drawn to it
		iceShard_thrust = spec("body", "release", { 2, 0, 1, 0 }), -- a cold flash, chips
		iceShard_flight = spec("body", "flight", { 2, 3, 0, 0 }), -- a rigid shard, light ahead and shaded behind, its cold wake
		iceShard_glint = spec("core", "impact", { 1, 0, 1, 0 }), -- one frame of light
		iceShard_stuck = spec("body", "impact", { 1, 8, 0, 0 }), -- four great two-faced crystals through the body, smaller ones round its feet, dead still
		iceShard_break = spec("trail", "impact", { 3, 0, 0, 2 }), -- frost over the ground; at 0.8 s they burst and the pieces fly
	},
}

return fx

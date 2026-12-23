--!strict
-- Deadly Bolt (E00 efekty-Hunter): the headsman. An axe of venom grows over the raised crossbow, flies ahead with the bolt and
-- chops down through the condemned, splitting the ground. Pieces: client/Vfx/SkillFx/deadlyBolt.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#8FDB3C",
		sound = "",
		projectile = "arrow",
		launch = "l",
		flight = "deadlyBolt_flight",
		impact = { "deadlyBolt_bite", "deadlyBolt_halves", "deadlyBolt_gash" },
		size = 0.7,
		shake = 0.3,
		castFx = { "deadlyBolt_raise" },
		releaseFx = { "deadlyBolt_stamp" },
		sg = true,
	},
	pieces = {
		deadlyBolt_raise = spec("body", "cast", { 2, 1, 0, 0 }), -- venom drawn up the weapon into a spectral axe over the head, dripping
		deadlyBolt_stamp = spec("body", "release", { 2, 0, 1, 0 }), -- the blade tears loose; the falling foot kicks up dust
		deadlyBolt_flight = spec("body", "flight", { 2, 3, 0, 0 }), -- the bolt, and the axe swinging over onto the target
		deadlyBolt_bite = spec("core", "impact", { 1, 0, 1, 0 }), -- the edge goes in
		deadlyBolt_halves = spec("body", "impact", { 4, 4, 0, 0 }), -- the venom thrown apart in two halves
		deadlyBolt_gash = spec("trail", "impact", { 4, 4, 0, 1 }), -- the split ground glowing from inside, fumes
	},
}

return fx

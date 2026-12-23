--!strict
-- Shield Wall (E00 efekty-Warrior): behind the shield driven into the ground a rampart of five giants' tower shields breaks out
-- of the earth, takes a blow and holds. Pieces: client/Vfx/SkillFx/shieldWall (the shields are pooled Metal parts).

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#E8C25A",
		sound = "",
		sg = true,
		castFx = { "shieldWall_heave" },
		impact = { "shieldWall_edge", "shieldWall_rampart", "shieldWall_shock", "shieldWall_settle" },
		allies = { "shieldWall_ally" },
		telegraph = "circle",
		shake = 0.45,
	},
	pieces = {
		shieldWall_heave = spec("trail", "cast", { 2, 0, 0, 0 }), -- light to the raised shield, the ground trembles ahead
		shieldWall_edge = spec("core", "impact", { 1, 0, 1, 0 }), -- the edge goes into the stone
		shieldWall_rampart = spec("body", "impact", { 2, 5, 0, 0 }), -- five shields out of the earth, gold burning in them
		shieldWall_shock = spec("body", "impact", { 3, 0, 1, 1 }), -- the blow on the middle one: ring, sparks, dust
		shieldWall_settle = spec("trail", "impact", { 1, 0, 0, 1 }), -- broken ground, dust as they sink
		shieldWall_ally = spec("body", "impact", { 1, 0, 0, 0 }), -- a shield of the same make before an ally
	},
}

return fx

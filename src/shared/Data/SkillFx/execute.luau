--!strict
-- Execute (E00 efekty-Warrior): a guillotine: a black edge three men tall drops through the enemy, splits the ground
-- behind him, and the world goes quiet under falling ash. Pieces: client/Vfx/SkillFx/execute.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#FF8E3C",
		sound = "",
		sg = true,
		castFx = { "execute_wheel" },
		impact = { "execute_edge", "execute_guillotine", "execute_slit", "execute_ash" },
		shake = 0.45,
		extras = { furyConsume = { "execute_fury" } }, -- the Fury spent: one ember per stack, along the blade
	},
	pieces = {
		execute_wheel = spec("body", "cast", { 2, 1, 0, 0 }), -- fire and soot off the wheeling tip, a thread over the enemy
		execute_edge = spec("core", "impact", { 0, 1, 1, 0 }), -- one white frame down the edge
		execute_guillotine = spec("body", "impact", { 2, 1, 0, 0 }), -- a wall of soot, in it a black edge with ember lips, fire down it
		execute_slit = spec("body", "impact", { 6, 4, 0, 0 }), -- the ground split along the blow: soil, sparks, fire, stones
		execute_ash = spec("trail", "impact", { 2, 0, 0, 0 }), -- ash and embers falling straight down
		execute_fury = spec("trail", "impact", { 1, 0, 0, 0 }), -- embers running from the shoulders along the blade
	},
}

return fx

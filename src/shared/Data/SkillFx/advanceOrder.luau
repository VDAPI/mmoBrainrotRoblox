--!strict
-- Order to Advance (E00 efekty-Warrior): a rank of spears of light falls in behind the commander, and on the falling hand it
-- marches past him into the enemy. Pieces: client/Vfx/SkillFx/advanceOrder.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#F2C14E",
		sound = "",
		sg = true,
		castFx = { "advanceOrder_ready" },
		impact = { "advanceOrder_strike", "advanceOrder_line", "advanceOrder_break" },
		allies = { "advanceOrder_ally" },
		telegraph = "circle",
		shake = 0.4,
	},
	pieces = {
		advanceOrder_ready = spec("body", "cast", { 2, 7, 0, 1 }), -- a star over the hand, the row of spears falls in
		advanceOrder_strike = spec("core", "impact", { 2, 0, 1, 1 }), -- the weapon in the earth, the order rolls out to allies
		advanceOrder_line = spec("body", "impact", { 3, 8, 0, 1 }), -- the row marches and leaps: fire behind the points, dust
		advanceOrder_break = spec("trail", "impact", { 3, 0, 1, 0 }), -- it hits home: streaks on ahead, gold leaf sinks
		advanceOrder_ally = spec("body", "impact", { 1, 1, 0, 0 }), -- a spear at an ally's shoulder, light up the body
	},
}

return fx

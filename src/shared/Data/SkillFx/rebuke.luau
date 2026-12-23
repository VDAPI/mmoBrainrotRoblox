--!strict
-- Rebuke (E00 efekty-Cleric): the back of the hand slams a gate of wind and light shut before the enemies and pushes it out
-- to the edge of the cone. Pieces: client/Vfx/SkillFx/rebuke.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#F4F1E0",
		sound = "",
		castFx = { "rebuke_breath" },
		impact = { "rebuke_slam", "rebuke_gate", "rebuke_gust", "rebuke_wake" },
		telegraph = "cone",
		shake = 0.2,
		sg = true,
	},
	pieces = {
		rebuke_breath = spec("body", "cast", { 3, 0, 0, 0 }), -- the air drawn in to the left fist
		rebuke_slam = spec("core", "impact", { 1, 0, 1, 0 }), -- one bright frame at the middle of the cone
		rebuke_gate = spec("body", "impact", { 0, 8, 0, 0 }), -- a wall of upright bars, drawn with the hand, running out to the edge, light at its foot
		rebuke_gust = spec("body", "impact", { 3, 0, 0, 0 }), -- dust, streaks of wind and turf before it
		rebuke_wake = spec("trail", "impact", { 2, 0, 0, 0 }), -- a low bank of dust on the edge where it stopped
	},
}

return fx

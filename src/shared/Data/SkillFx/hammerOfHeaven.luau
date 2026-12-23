--!strict
-- Hammer of Heaven (E00 efekty-Cleric): the smith strikes the ground like an anvil and half a second later the sky answers
-- with the same blow, a hundred times as large. Pieces: client/Vfx/SkillFx/hammerOfHeaven.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		castFx = { "hammerOfHeaven_gather" },
		-- anvil and hammer play with the mace (immediate); the rest lands at the event's `d`
		impact = { "hammerOfHeaven_anvil", "hammerOfHeaven_hammer", "hammerOfHeaven_blow", "hammerOfHeaven_forge" },
		landsAfter = true,
		telegraph = "circle",
		shake = 0.6,
		sg = true,
	},
	pieces = {
		hammerOfHeaven_gather = spec("body", "cast", { 3, 6, 0, 0 }), -- light on the mace, the hammer drawn together over the circle
		hammerOfHeaven_anvil = spec("body", "impact", { 4, 0, 0, 1 }, true), -- the blow of the mace runs over the ground and lights the circle
		hammerOfHeaven_hammer = spec("body", "impact", { 1, 6, 0, 0 }, true), -- draws back, a hush, the swing; stands, rebounds, fades
		hammerOfHeaven_blow = spec("core", "impact", { 5, 0, 1, 1 }), -- sparks high as a tower, stone, a wave to the true edge
		hammerOfHeaven_forge = spec("trail", "impact", { 2, 0, 0, 2 }), -- the ground glows like metal and cools
	},
}

return fx

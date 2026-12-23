--!strict
-- Tempest (E00 efekty-Mage): the mage hangs on a line of lightning, tears it out of the sky and the eye of a cyclone shuts the
-- circle. Its wall of cloud stands on the ground on the true edge and turns as one, the middle stays clear; every bolt
-- leaps in pairs from opposite sides of the wall. After the last the wall falls in on itself. Pieces: client/Vfx/SkillFx/tempest.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "tempest_tear", "tempest_eye", "tempest_floor" },
		strike = { "tempest_struck", "tempest_fork" },
		leadStrike = true,
		telegraph = "circle",
		shake = 0.5,
		castFx = { "tempest_catch" },
		sg = true,
	},
	pieces = {
		tempest_catch = spec("body", "cast", { 5, 5, 1, 0 }), -- a bolt caught in the raised hand, he hangs on it; the sky darkens
		tempest_tear = spec("body", "impact", { 3, 2, 1, 0 }), -- the line snaps taut, is torn down into the fist; the stamp
		tempest_eye = spec("body", "impact", { 7, 5, 1, 1 }), -- the turning wall of cloud with lightning in it; at the end it falls in and bursts
		tempest_floor = spec("trail", "impact", { 2, 0, 0, 1 }), -- the turning shadow, wet dust and last crackling on the edge
		tempest_fork = spec("body", "impact", { 0, 8, 0, 0 }), -- two bolts from opposite sides of the wall into one enemy
		tempest_struck = spec("core", "impact", { 3, 0, 1, 0 }), -- the flash where they meet, sparks, smoke
	},
}

return fx

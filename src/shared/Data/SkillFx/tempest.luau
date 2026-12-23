--!strict
-- Tempest (E00 efekty-Mage): the mage hangs on a line of lightning, tears it out of the sky and the eye of a cyclone shuts the
-- circle. Its wall, three banks of cloud, turns on the true edge, tall behind and low toward the camera, the middle stays
-- clear; one forked bolt after another leaps out of a bank into an enemy (E00 had them in pairs: two bolts meeting in one
-- body read as a loose V). After the last the wall falls into the middle, a trunk of lightning stands there and a wave runs out
-- to the edge. Pieces: client/Vfx/SkillFx/tempest.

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
		tempest_catch = spec("body", "cast", { 5, 4, 1, 0 }), -- a bolt caught in the raised hand, he hangs on it; the sky darkens
		tempest_tear = spec("body", "impact", { 3, 2, 1, 0 }), -- the line snaps taut, is torn down into the fist; the stamp
		tempest_eye = spec("body", "impact", { 7, 6, 1, 1 }), -- the turning banks of cloud with lightning in them; the end: they fall in, the trunk, the wave
		tempest_floor = spec("trail", "impact", { 2, 0, 0, 1 }), -- the turning shadow, wet dust and last crackling on the edge
		tempest_fork = spec("body", "impact", { 1, 8, 0, 0 }), -- a forked bolt out of a bank into one enemy, every fourth far heavier
		tempest_struck = spec("core", "impact", { 2, 0, 1, 0 }), -- the flash where it goes in, sparks
	},
}

return fx

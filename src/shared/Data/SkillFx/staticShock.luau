--!strict
-- Static Shock (E00 efekty-Mage): a finger on the door handle. One thin bridge from the left hand to the target, held for a
-- moment, and a net of current round the body that jumps to a new shape with every twitch of the mage. Pieces:
-- client/Vfx/SkillFx/staticShock.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "staticShock_snap", "staticShock_bridge", "staticShock_net", "staticShock_static" },
		shake = 0.15,
		castFx = { "staticShock_hairs" },
		sg = true,
	},
	pieces = {
		staticShock_hairs = spec("body", "cast", { 2, 2, 0, 0 }), -- hairs of sparks on the cocked left hand, then quiet
		staticShock_snap = spec("core", "impact", { 2, 0, 1, 0 }), -- the snap on the target
		staticShock_bridge = spec("body", "impact", { 2, 4, 0, 0 }), -- the held bridge, the earth behind the mage
		staticShock_net = spec("body", "impact", { 5, 4, 0, 1 }), -- the net thrown over the whole body and drawn tight, three jumps
		staticShock_static = spec("trail", "impact", { 3, 0, 0, 1 }), -- scored ground, current crawling until the stun ends, sparks off the fingers
	},
}

return fx

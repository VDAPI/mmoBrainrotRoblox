--!strict
-- Frozen Orb (E00 efekty-Mage): a spiked boulder of ice bowled from the left hand. One ball rolls through all the waves over
-- the ice it lays itself, every wave throws flat shards to the true edge, the last one splits it. Pieces:
-- client/Vfx/SkillFx/frozenOrb.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "frozenOrb_touch", "frozenOrb_ball", "frozenOrb_wave", "frozenOrb_cold" },
		everyWave = { "frozenOrb_wave" },
		waves = true,
		telegraph = "circle",
		size = 0.8,
		castFx = { "frozenOrb_palm" },
		sg = true,
	},
	pieces = {
		frozenOrb_palm = spec("body", "cast", { 3, 0, 0, 0 }), -- the ball in the swinging left hand, an arc of rime behind it
		frozenOrb_touch = spec("core", "impact", { 1, 0, 1, 0 }), -- it touches the ice
		frozenOrb_ball = spec("body", "impact", { 4, 6, 0, 0 }), -- the rolling faceted block and its short spikes, the smooth track of ice, a few crystals
		frozenOrb_wave = spec("body", "impact", { 7, 0, 0, 1 }), -- flat shards and a frost flower to the true edge; the last wave: it splits in two halves and plates (its splinters replace the spikes)
		frozenOrb_cold = spec("trail", "impact", { 1, 0, 0, 0 }), -- snow hanging along its way
	},
}

return fx

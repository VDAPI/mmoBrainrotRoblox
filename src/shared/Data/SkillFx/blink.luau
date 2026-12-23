--!strict
-- Blink (E00 efekty-Mage): the mage slips out through a seam in the air and dives out of another. The first seam is sewn shut
-- from both ends behind him, three threads run over the ground from one to the other, the second is torn open across his
-- way: he bursts through it with its shreds and skids to a stop. Pieces: client/Vfx/SkillFx/blink.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#B07CFF",
		sound = "",
		impact = { "blink_exit", "blink_threads", "blink_entry", "blink_skid" },
		castFx = { "blink_fold" },
		sg = true,
	},
	pieces = {
		blink_fold = spec("body", "cast", { 2, 0, 0, 0 }), -- the light of the body drawn into one upright line
		blink_entry = spec("body", "impact", { 2, 2, 0, 1 }), -- the seam left behind, sewn shut from the top and the bottom
		blink_threads = spec("trail", "impact", { 1, 3, 0, 0 }), -- three threads over the ground, a streak of motes
		blink_exit = spec("core", "impact", { 4, 2, 1, 1 }), -- the seam torn open across the way, 9 studs tall, its shreds blown out ahead
		blink_skid = spec("body", "impact", { 2, 0, 0, 0 }), -- the skid under the feet, motes dragged behind the body
	},
}

return fx

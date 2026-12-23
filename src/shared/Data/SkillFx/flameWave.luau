--!strict
-- Flame Wave (E00 efekty-Mage): a burning scythe mows the whole cone from right to left and the cut stubble goes up in
-- flames behind it. Pieces: client/Vfx/SkillFx/flameWave.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "flameWave_kindle", "flameWave_scythe", "flameWave_stubble", "flameWave_embers" },
		telegraph = "cone",
		shake = 0.2,
		castFx = { "flameWave_drag" },
		sg = true,
	},
	pieces = {
		flameWave_drag = spec("body", "cast", { 3, 0, 0, 0 }), -- the weapon's head raking sparks and fire along the ground
		flameWave_kindle = spec("core", "impact", { 1, 0, 1, 0 }), -- one pale tongue where the scythe crosses the middle
		flameWave_scythe = spec("body", "impact", { 1, 4, 0, 0 }), -- the scythe of fire, right to left across the cone
		flameWave_stubble = spec("body", "impact", { 8, 0, 0, 0 }), -- tongues rising behind it step by step, sparks thrown on
		flameWave_embers = spec("trail", "impact", { 3, 4, 0, 0 }), -- the glowing edge and an inner swath, burning stubble, smoke
	},
}

return fx

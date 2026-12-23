--!strict
-- Cataclysm (E00 efekty-Mage): the ground gives way. The rim of the circle breaks, everything on it slides round and down
-- into one point for as long as the skill lasts, and with every wave the hole spits a fang of the weapon's element back up,
-- each one taller; the last one tears the whole circle open. Fire: a jet of flame, ice: a sheaf of spires, lightning: a trunk
-- struck upwards, poison: a geyser of bubbles, arcane: a pillar of lines. Pieces: client/Vfx/SkillFx/cataclysm.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "cataclysm_funnel", "cataclysm_fang", "cataclysm_burst", "cataclysm_scar" },
		everyWave = { "cataclysm_fang", "cataclysm_burst" },
		telegraph = "circle",
		waves = true,
		landsAfter = true, -- the body slams 0.2 s after the wave's event (Offense.circleTarget `d`)
		shake = 0.7,
		castFx = { "cataclysm_crumble" },
		sg = true,
	},
	pieces = {
		cataclysm_crumble = spec("body", "cast", { 3, 0, 0, 2 }), -- the rim breaks, stones and dust start to slide in, the middle darkens
		cataclysm_funnel = spec("body", "impact", { 3, 5, 0, 2 }, true), -- five streams winding down into a dark hole, dust, stones and the element drawn in with them
		cataclysm_fang = spec("body", "impact", { 3, 3, 0, 0 }, true), -- every wave: the hole spits a fang of the element, 6 studs tall at first, 15 at last
		cataclysm_burst = spec("core", "impact", { 5, 0, 1, 0 }), -- every wave: its root flares, rocks and dust; the last throws them over the whole circle
		cataclysm_scar = spec("trail", "impact", { 2, 0, 0, 0 }), -- the hole fills with dust and embers of the element
	},
}

return fx

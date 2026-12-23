--!strict
-- Fire Bolt (E00 efekty-Mage): a match struck on the air. The weapon's tip draws a line of ember, a slim tongue of fire
-- leaps off its end and licks up the target in one slanting flame. Pieces: client/Vfx/SkillFx/firebolt.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		projectile = "orb",
		flight = "firebolt_flight",
		launch = "weapon",
		impact = { "firebolt_catch", "firebolt_tongue", "firebolt_ember" },
		size = 0.7,
		castFx = { "firebolt_strike" },
		releaseFx = { "firebolt_kindle" },
		sg = true,
	},
	pieces = {
		firebolt_strike = spec("body", "cast", { 1, 2, 0, 0 }), -- a few sparks at the tip, then the line of ember along its real course
		firebolt_kindle = spec("body", "release", { 2, 0, 0, 0 }), -- the little flame that catches at the line's end
		firebolt_flight = spec("body", "flight", { 1, 2, 0, 0 }), -- a slim teardrop of flame, flakes of fire behind it
		firebolt_catch = spec("core", "impact", { 1, 0, 1, 0 }), -- one frame of pale heat inside the tongue
		firebolt_tongue = spec("body", "impact", { 3, 0, 0, 0 }), -- one tongue of fire leaning with the blow, small licks, sparks flying on
		firebolt_ember = spec("trail", "impact", { 1, 0, 0, 0 }), -- the struck place smoulders on
	},
}

return fx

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
		firebolt_strike = spec("body", "cast", { 2, 2, 0, 0 }), -- flame and sparks at the tip, then the line of ember along its real course
		firebolt_kindle = spec("body", "release", { 3, 0, 1, 0 }), -- the flame that catches at the line's end
		firebolt_flight = spec("body", "flight", { 3, 2, 0, 0 }), -- a comet with a ragged head and a six stud tail, flakes and sparks behind it
		firebolt_catch = spec("core", "impact", { 1, 0, 1, 0 }), -- one frame of pale heat inside the tongue
		firebolt_tongue = spec("body", "impact", { 4, 0, 0, 0 }), -- one tall tongue of fire leaning with the blow, its torn edge, a skirt of flame, sparks
		firebolt_ember = spec("trail", "impact", { 2, 0, 0, 2 }), -- the scorched ground with embers in it, small flames, smoke
	},
}

return fx

--!strict
-- Ball Lightning (E00 efekty-Mage): a ball of storm, dark inside, walks on legs of its own lightning. One ball glides
-- through all the waves; every wave is a step, its feet on the true edge; the finale pulls it in and bursts it. Pieces:
-- client/Vfx/SkillFx/ballLightning.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "ballLightning_shove", "ballLightning_ball", "ballLightning_step", "ballLightning_wake" },
		everyWave = { "ballLightning_step" },
		waves = true,
		telegraph = "circle",
		size = 0.7,
		castFx = { "ballLightning_wind" },
		sg = true,
		extras = { finale = { "ballLightning_burst" } }, -- the ball bursts at the end of its walk
	},
	pieces = {
		ballLightning_wind = spec("body", "cast", { 4, 2, 0, 0 }), -- the dark ball growing before the left hand, wires into the ground
		ballLightning_shove = spec("core", "impact", { 2, 0, 1, 0 }), -- the palm shoves it off
		ballLightning_ball = spec("body", "impact", { 4, 0, 0, 1 }), -- the ball: dark inside, a cracked bright shell that jumps
		ballLightning_step = spec("body", "impact", { 7, 6, 1, 0 }), -- three legs set down on the true edge, standing until the next, glowing footprints
		ballLightning_wake = spec("trail", "impact", { 1, 0, 0, 0 }), -- singed ground smoking behind it
		ballLightning_burst = spec("body", "impact", { 6, 6, 1, 2 }), -- the finale: drawn in, then six legs at once, scored ground
	},
}

return fx

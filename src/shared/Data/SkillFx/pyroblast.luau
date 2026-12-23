--!strict
-- Pyroblast (E00 efekty-Mage): a small sun on a leash that pulls the mage off his feet; at the target it goes out for a
-- blink and opens into a standing corona. Pieces: client/Vfx/SkillFx/pyroblast.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		projectile = "orb",
		flight = "pyroblast_flight",
		launch = "l", -- the motion slings it with the left hand
		impact = { "pyroblast_collapse", "pyroblast_corona", "pyroblast_shell", "pyroblast_scorch" },
		shake = 0.45,
		size = 1.7,
		castFx = { "pyroblast_sun", "pyroblast_heat" },
		releaseFx = { "pyroblast_sling" },
		sg = true,
	},
	pieces = {
		pyroblast_sun = spec("body", "cast", { 4, 0, 0, 1 }), -- the sun swelling in pulses over the left hand, its rays turning
		pyroblast_heat = spec("body", "cast", { 3, 4, 1, 0 }), -- strands of embers over the ground into it, the light growing
		pyroblast_sling = spec("core", "release", { 3, 0, 1, 0 }), -- the flash of the throw, sparks after it
		pyroblast_flight = spec("body", "flight", { 5, 1, 0, 1 }), -- the sun: dark rim, rays, a long tail, the leash tearing
		pyroblast_collapse = spec("core", "impact", { 3, 0, 1, 0 }), -- the sun arrives whole and falls in on itself: a bright point, then the flash
		pyroblast_corona = spec("body", "impact", { 1, 8, 0, 1 }), -- the standing corona: rays and ragged tongues of fire, no two as long
		pyroblast_shell = spec("body", "impact", { 5, 0, 1, 0 }), -- the sun bursts: a shell of fire, tongues, sparks, dust
		pyroblast_scorch = spec("trail", "impact", { 4, 0, 0, 1 }), -- a black spot with a glowing edge, smoke, falling embers
	},
}

return fx

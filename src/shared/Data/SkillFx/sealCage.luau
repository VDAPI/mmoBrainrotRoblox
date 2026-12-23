--!strict
-- Seal Cage (E00 efekty-Mage): two wings of a gate stand open round the place, slam shut with the mage's arms, bars shoot up
-- out of the ground and a bolt drops round them: whoever is inside is locked in, for as long as the bars stand. Pieces:
-- client/Vfx/SkillFx/sealCage.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "sealCage_slam", "sealCage_bars", "sealCage_bolt" },
		telegraph = "circle",
		shake = 0.3,
		castFx = { "sealCage_wings" },
		sg = true,
	},
	pieces = {
		sealCage_wings = spec("body", "cast", { 1, 4, 0, 0 }), -- the two wings on the ground and over it, swinging open and shut with the arms
		sealCage_slam = spec("core", "impact", { 3, 0, 2, 0 }), -- the wings meet: a flash at both seams, dust off the rim
		sealCage_bars = spec("body", "impact", { 8, 7, 0, 0 }), -- seven dark bars with glowing edges shooting up from the seams round
		sealCage_bolt = spec("trail", "impact", { 4, 0, 1, 2 }), -- the hoop falling round the bars and holding, the flash as it shuts, a haze between the bars, sparks off it, the element at the bars' feet
	},
}

return fx

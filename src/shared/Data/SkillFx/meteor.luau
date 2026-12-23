--!strict
-- Meteor (E00 efekty-Mage): the mage hooks the sky with a burning chain and drags a rock down out of it; where it lands the
-- ground stands up in a crater. Pieces: client/Vfx/SkillFx/meteor.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "meteor_fall", "meteor_flash", "meteor_crater", "meteor_geyser", "meteor_smoulder" },
		landsAfter = true, -- the rock falls the event's `d` (1 s, 0.5 s with 5A): the blow, the shake and the sound then
		telegraph = "circle",
		shake = 0.8,
		castFx = { "meteor_hook" },
		sg = true,
	},
	pieces = {
		meteor_hook = spec("body", "cast", { 4, 3, 0, 1 }), -- the chain thrown into the sky, the rift it tears, gravel falling
		meteor_fall = spec("body", "impact", { 5, 2, 1, 3 }, true), -- the rock with its tail and shadow, on the chain until it snaps
		meteor_flash = spec("core", "impact", { 2, 0, 1, 0 }), -- one bright frame, light over the whole circle
		meteor_crater = spec("body", "impact", { 3, 0, 0, 1 }), -- slabs of earth heaved outwards, splinters, dust to the true edge
		meteor_geyser = spec("body", "impact", { 3, 0, 0, 0 }), -- a geyser of fire out of the hole, burning lumps raining
		meteor_smoulder = spec("trail", "impact", { 3, 0, 0, 0 }), -- the hole smoking, fires on its rim
	},
}

return fx

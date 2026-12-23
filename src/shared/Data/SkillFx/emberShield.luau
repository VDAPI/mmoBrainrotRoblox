--!strict
-- Ember Shield (E00 efekty-Mage): the mage tears a palisade of fire out of the ground before him and hides behind it; it sinks
-- to a burning wreath round his feet with three coals circling at his waist, for as long as the shield holds. Pieces:
-- client/Vfx/SkillFx/emberShield.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "emberShield_flare", "emberShield_palisade", "emberShield_wreath" },
		shake = 0.15,
		castFx = { "emberShield_rift" },
		sg = true,
	},
	pieces = {
		emberShield_rift = spec("body", "cast", { 3, 0, 0, 0 }), -- the ground before him smoulders, the stamp throws embers up along a half circle
		emberShield_flare = spec("core", "impact", { 1, 0, 1, 0 }), -- the foot of the wall flares for a frame
		emberShield_palisade = spec("body", "impact", { 5, 0, 0, 1 }), -- seven tall tongues in a half circle before him, smoke off their tips, clods torn up
		emberShield_wreath = spec("trail", "impact", { 3, 0, 0, 1 }), -- the wall sunk to a ring of low flames, three coals circling at the waist, embers climbing
	},
}

return fx

--!strict
-- Mana Shield (E00 efekty-Mage): a thought spreads from the brow and closes as a globe: a sphere of blue light with two hoops
-- locking round it at a slant, like a brass globe of the heavens; hoops, sphere and the stars riding on them turn slowly
-- round the mage for as long as the shield holds. Pieces: client/Vfx/SkillFx/manaShield.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#6FA8FF",
		sound = "",
		impact = { "manaShield_thought", "manaShield_globe", "manaShield_stars" },
		castFx = { "manaShield_breath" },
		sg = true,
	},
	pieces = {
		manaShield_breath = spec("body", "cast", { 2, 0, 0, 0 }), -- motes drift off the body, then rush to the brow
		manaShield_thought = spec("core", "impact", { 2, 0, 1, 0 }), -- the brow lights up, a wave of light runs out of it
		manaShield_globe = spec("body", "impact", { 1, 0, 0, 3 }), -- the sphere's rim swelling out, two slanted hoops snapping shut round it, turning slowly
		manaShield_stars = spec("trail", "impact", { 3, 0, 0, 0 }), -- stars riding on the hoops, a glint where each locks, motes rising inside
	},
}

return fx

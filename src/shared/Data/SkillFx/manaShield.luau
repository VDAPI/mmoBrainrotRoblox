--!strict
-- Mana Shield (E00 efekty-Mage): a wave of light runs from the brow down the body and closes as a globe: a sphere of faint
-- blue glass with three hoops snapping shut round it one after another, like a brass globe of the heavens; hoops and the
-- motes running along them turn round the mage for as long as the shield holds. Pieces: client/Vfx/SkillFx/manaShield.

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
		manaShield_thought = spec("core", "impact", { 2, 0, 1, 0 }), -- a wave of light from the brow over the whole body, motes run out of it
		manaShield_globe = spec("body", "impact", { 2, 0, 0, 4 }), -- the sphere's rim swelling out, three slanted hoops snapping shut round it, faint blue glass and rising motes inside
		manaShield_stars = spec("trail", "impact", { 8, 0, 0, 0 }), -- a flash and chips as each hoop locks, a mote running along each
	},
}

return fx

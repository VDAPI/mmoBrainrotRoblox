--!strict
-- Prayer (E00 efekty-Cleric): the ground under the seated Cleric turns to still, shining water; every breath sends a circle over it.
-- Pieces: client/Vfx/SkillFx/prayer.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		impact = { "prayer_water", "prayer_breath", "prayer_hands" }, -- a channel: no castFx, they last the event's `d`
		size = 0.6,
		sg = true,
	},
	pieces = {
		prayer_water = spec("body", "impact", { 3, 0, 1, 2 }), -- the sheet of water, its glints; it draws together at the end
		prayer_breath = spec("core", "impact", { 4, 0, 0, 1 }), -- in: drops rise off the water; out: a circle runs over it
		prayer_hands = spec("trail", "impact", { 2, 4, 0, 0 }), -- light in both palms, threads from the water into them
	},
}

return fx

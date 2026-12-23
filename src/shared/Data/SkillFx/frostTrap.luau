--!strict
-- Frost Trap (E00 efekty-Hunter): a mouth of ice fangs snaps shut over whoever steps on it. The trap itself is the shared
-- `snare` (it lies there until the server springs it). Pieces: client/Vfx/SkillFx/frostTrap.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "snare", "frostTrap_arm" },
		trigger = { "frostTrap_rush", "frostTrap_jaws", "frostTrap_rime" },
		tex = { snare = "iceShard" },
		size = 0.5,
		shake = 0.06,
		castFx = { "frostTrap_carry" },
		sg = true,
	},
	pieces = {
		frostTrap_carry = spec("body", "cast", { 3, 0, 0, 0 }), -- frost smoking off the trap in the right hand, a glint as it is shown
		frostTrap_arm = spec("body", "impact", { 3, 3, 1, 1 }), -- slammed in: veins of frost from the palm to the trap, a breath of cold
		frostTrap_rush = spec("core", "impact", { 3, 0, 1, 1 }), -- the cold rushing in from the true edge, the snap
		frostTrap_jaws = spec("body", "impact", { 2, 4, 0, 0 }), -- eight fangs swinging up and shutting, later breaking
		frostTrap_rime = spec("trail", "impact", { 4, 0, 0, 1 }), -- frost burst out to the true edge, frozen ground, fog rolling low
	},
}

return fx

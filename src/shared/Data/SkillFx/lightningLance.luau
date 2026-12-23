--!strict
-- Lightning Lance (E00 efekty-Mage): the mage and the lance are one straight line. A thread names the line, its charge
-- runs back to the weapon; at the hit the whole lance is there at once, broad at the weapon and a point at the far end, dark violet between bright
-- edges, tearing three hoops in the air and splitting the ground under it. Pieces: client/Vfx/SkillFx/lightningLance.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "lightningLance_flash", "lightningLance_shaft", "lightningLance_scar" },
		telegraph = "line",
		shake = 0.35,
		castFx = { "lightningLance_aim" },
		sg = true,
	},
	pieces = {
		lightningLance_aim = spec("body", "cast", { 3, 1, 0, 0 }), -- a thread along the line, its charge running back to the weapon
		lightningLance_flash = spec("core", "impact", { 2, 0, 2, 0 }), -- a flash at the weapon and one at the far end
		lightningLance_shaft = spec("body", "impact", { 2, 5, 0, 2 }), -- the lance, lightning wound along it, two hoops, sparks
		lightningLance_scar = spec("trail", "impact", { 4, 2, 0, 1 }), -- a jagged rent in the ground, cracks, dust to both sides, stones, crackling
	},
}

return fx

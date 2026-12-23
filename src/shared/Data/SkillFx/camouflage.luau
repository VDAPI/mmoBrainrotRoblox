--!strict
-- Camouflage (E00 efekty-Hunter): a cloak of forest litter drops out of the air over the crouching cat, and the wood takes
-- him in. No light: this one hides. Pieces: client/Vfx/SkillFx/camouflage.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#5F7A4A",
		sound = "",
		impact = { "camouflage_hush", "camouflage_cloak", "camouflage_prowl" },
		castFx = { "camouflage_stir" },
		sg = true,
	},
	pieces = {
		camouflage_stir = spec("body", "cast", { 3, 0, 0, 1 }), -- the litter lifts off the ground all round and hangs over the hunter
		camouflage_hush = spec("core", "impact", { 3, 0, 0, 1 }), -- it drops at once: a wave of leaves over the ground, the light goes out of the place
		camouflage_cloak = spec("body", "impact", { 3, 0, 0, 0 }), -- the heap that covers him, big leaves in four colours, thinning out
		camouflage_prowl = spec("trail", "impact", { 3, 0, 0, 2 }), -- own eyes only: a few leaves caught on the back, others slide off, pressed prints; a glint when he comes out
	},
}

return fx

--!strict
-- Volley (E00 efekty-Hunter): the scythe. A crescent of wind mows the cone from left to right with the body, the arrows fly
-- in it one after another and stand in a fan on the far arc. Pieces: client/Vfx/SkillFx/volley.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		impact = { "volley_arrows", "volley_scythe", "volley_mown", "volley_fan" },
		coreDelay = 0.12, -- the first arrows reach the cone
		telegraph = "cone",
		shake = 0.12,
		castFx = { "volley_lay" },
		sg = true,
	},
	pieces = {
		volley_lay = spec("body", "cast", { 2, 0, 0, 0 }), -- leaves drawn into a flat belt before the bow, swinging back to the left
		volley_arrows = spec("body", "impact", { 1, 0, 0, 0 }), -- the cast's arrows one by one, low, a blink at the bow for each
		volley_scythe = spec("core", "impact", { 1, 4, 1, 0 }), -- a cream crescent with a dark edge drawn over the whole angle
		volley_mown = spec("body", "impact", { 4, 4, 0, 0 }), -- grass and dust cut loose where it passes, a dark-edged wedge of air on every beat, longer each time (4 to 6 studs)
		volley_fan = spec("trail", "impact", { 2, 0, 0, 0 }), -- earth and dust thrown where each arrow stands on the far arc
	},
}

return fx

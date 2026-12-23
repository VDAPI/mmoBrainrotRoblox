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
		volley_arrows = spec("body", "impact", { 1, 4, 0, 0 }), -- the cast's arrows one by one, low, a blink at the bow for each
		volley_scythe = spec("core", "impact", { 1, 3, 1, 0 }), -- a scythe of wind, blade and snath, swung over the cone
		volley_mown = spec("body", "impact", { 3, 0, 0, 0 }), -- grass and dust cut loose where it passes, a gust on every beat
		volley_fan = spec("trail", "impact", { 2, 0, 0, 0 }), -- the arrows standing on the far arc, earth thrown by each, dust along it
	},
}

return fx

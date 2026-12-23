--!strict
-- Venom Arrow (E00 efekty-Hunter): a wet bolt comes round the corner, sticks, and the venom runs down the target into a
-- pool. Pieces: client/Vfx/SkillFx/venomArrow.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		projectile = "arrow",
		launch = "l",
		flight = "venomArrow_flight",
		impact = { "venomArrow_splat", "venomArrow_fangs", "venomArrow_pool" },
		size = 0.8,
		castFx = { "venomArrow_dip" },
		releaseFx = { "venomArrow_flick" },
		sg = true,
	},
	pieces = {
		venomArrow_dip = spec("body", "cast", { 4, 1, 0, 0 }), -- bubbles, fumes and a jade glow out of the pouch at the right hip, the wet head drawing its low sweep
		venomArrow_flick = spec("body", "release", { 2, 0, 0, 0 }), -- a glint and venom flicked off to the right
		venomArrow_flight = spec("body", "flight", { 2, 4, 0, 0 }), -- the bolt swinging wide to the right and low, a thick jade tail with a dark edge, drops and fumes
		venomArrow_splat = spec("core", "impact", { 3, 0, 1, 0 }), -- a burst of jade, heavy lumps flung out
		venomArrow_fangs = spec("body", "impact", { 1, 6, 0, 0 }), -- six poisoned thorns shut on the target out of the ground like jaws
		venomArrow_pool = spec("trail", "impact", { 2, 0, 0, 2 }), -- the dark pool with light turning on it, bubbles, fumes standing over it
	},
}

return fx

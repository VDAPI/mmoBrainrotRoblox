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
		impact = { "venomArrow_splat", "venomArrow_run", "venomArrow_pool" },
		size = 0.8,
		castFx = { "venomArrow_dip" },
		releaseFx = { "venomArrow_flick" },
		sg = true,
	},
	pieces = {
		venomArrow_dip = spec("body", "cast", { 3, 0, 0, 0 }), -- bubbles and a green glow out of the pouch at the right hip, drops off the wet head
		venomArrow_flick = spec("body", "release", { 1, 0, 0, 0 }), -- venom flicked off to the right
		venomArrow_flight = spec("body", "flight", { 1, 2, 0, 0 }), -- the bolt swinging wide to the right and low, a sticky tail that drips
		venomArrow_splat = spec("core", "impact", { 2, 0, 1, 0 }), -- a splash back toward the side it came from
		venomArrow_run = spec("body", "impact", { 0, 3, 0, 0 }), -- three thick runs crawling down the body
		venomArrow_pool = spec("trail", "impact", { 1, 0, 0, 2 }), -- the pool spreading as they reach it, bubbles bursting in it
	},
}

return fx

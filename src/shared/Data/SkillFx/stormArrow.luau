--!strict
-- Storm Arrow (E00 efekty-Hunter): the lightning rod. The Hunter catches a bolt with his bow under a gathering cloud and
-- sends it on; the arrow stands like a rod and the sky answers over the whole circle. Pieces: client/Vfx/SkillFx/stormArrow.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		projectile = "arrow",
		launch = "l",
		flight = "stormArrow_flight",
		impact = {
			"stormArrow_answer",
			"stormArrow_crown",
			"stormArrow_cloud",
			"stormArrow_scorch",
			"stormArrow_twitch",
		},
		size = 1,
		shake = 0.4,
		castFx = { "stormArrow_call", "stormArrow_charge" },
		releaseFx = { "stormArrow_loose" },
		-- the server's event for the splash: the bolts on the rim already show it, so nothing plays on top
		extras = { lightningBurst = {} },
		sg = true,
	},
	pieces = {
		stormArrow_call = spec("body", "cast", { 5, 4, 1, 1 }), -- the cloud over the Hunter, sparks rising, the bolt into the raised bow, the ground lit
		stormArrow_charge = spec("body", "cast", { 2, 2, 0, 0 }), -- the lightning runs down the arm onto the arrow and falls quiet
		stormArrow_loose = spec("body", "release", { 2, 0, 1, 1 }), -- all the light leaps from the body into the shot
		stormArrow_flight = spec("body", "flight", { 2, 3, 0, 0 }), -- the arrow jumping along a broken line, its bolt behind it
		stormArrow_answer = spec("core", "impact", { 4, 6, 1, 0 }), -- the great bolt out of the sky onto the arrow, then bolts down on the rim one after another
		stormArrow_crown = spec("body", "impact", { 0, 0, 0, 2 }), -- lightning over the ground to the true edge
		stormArrow_cloud = spec("body", "impact", { 2, 0, 0, 0 }), -- the thunder cloud over the circle, lit from inside
		stormArrow_scorch = spec("trail", "impact", { 3, 0, 0, 0 }), -- the shock wave to the edge, smoke, the last crackling
		stormArrow_twitch = spec("trail", "impact", { 1, 0, 0, 0 }), -- sparks jumping out of the ground in the whole circle
	},
}

return fx

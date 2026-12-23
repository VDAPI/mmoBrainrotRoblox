--!strict
-- Light Ray (E00 efekty-Cleric): the archer of light. A bow of light opens round the left palm, is drawn and looses a
-- needle of sun that goes right through the enemy. Pieces: client/Vfx/SkillFx/lightRay.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "holy",
		sound = "",
		projectile = "orb",
		launch = "l",
		flight = "lightRay_flight",
		castFx = { "lightRay_draw" },
		releaseFx = { "lightRay_loose" },
		impact = { "lightRay_flash", "lightRay_pierce", "lightRay_mote" },
		-- Kapłan A (pakiet B): a tick of the ray held as a beam (Zenith)
		extras = { zenith = { "lightRay_held", "lightRay_leap" } },
		size = 0.5,
		sg = true,
	},
	pieces = {
		lightRay_draw = spec("body", "cast", { 1, 4, 0, 0 }), -- the bow round the palm, its string drawn, the needle on it
		lightRay_loose = spec("body", "release", { 3, 0, 1, 0 }), -- the string lets go: a flash on the palm, a fan of streaks ahead
		lightRay_flight = spec("body", "flight", { 2, 4, 0, 0 }), -- the needle: a white line in a golden body and halo, streaks after it, its way staying lit a moment
		lightRay_flash = spec("core", "impact", { 1, 0, 1, 0 }), -- one bright frame on the enemy
		lightRay_pierce = spec("body", "impact", { 1, 5, 0, 0 }), -- it breaks on him as on a prism: a fan of broad shafts behind and over him
		lightRay_mote = spec("trail", "impact", { 3, 0, 0, 1 }), -- he stays lit from within, light flaking off him, green-gold motes of the heal
		lightRay_held = spec("body", "impact", { 2, 3, 0, 0 }), -- Zenith: the held ray, swelling with every tick
		lightRay_leap = spec("body", "impact", { 1, 2, 0, 0 }), -- Zenith: the thinner ray on to the next enemy
	},
}

return fx

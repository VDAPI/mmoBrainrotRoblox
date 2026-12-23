--!strict
-- Arrow Rain (E00 efekty-Hunter): a slanting curtain of arrows out of one dark cloud, thicker with every wave, leaves a
-- forest of shafts on the whole circle. Pieces: client/Vfx/SkillFx/arrowRain.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "class",
		sound = "",
		impact = { "arrowRain_curtain", "arrowRain_strike", "arrowRain_cloud", "arrowRain_last" },
		coreDelay = 0.15, -- the first arrows reach the ground
		telegraph = "circle",
		shake = 0.12,
		castFx = { "arrowRain_handful" },
		releaseFx = { "arrowRain_loose" },
		sg = true,
	},
	pieces = {
		arrowRain_handful = spec("body", "cast", { 2, 0, 0, 0 }), -- a glint of the handful at the quiver, wind drawn up behind the rising bow
		arrowRain_loose = spec("body", "release", { 2, 3, 0, 1 }), -- a sheaf of arrows thrown apart into the sky
		arrowRain_curtain = spec("body", "impact", { 0, 7, 0, 0 }), -- the arrows with a streak behind each, more with every wave; turf torn up round them
		arrowRain_strike = spec("core", "impact", { 4, 0, 1, 0 }), -- earth and dust over the whole circle with every wave
		arrowRain_cloud = spec("body", "impact", { 1, 0, 0, 1 }), -- the cloud overhead and its shadow on the circle
		arrowRain_last = spec("trail", "impact", { 2, 0, 0, 2 }), -- the last wave flashes and drives the dust out to the true edge, leaves come down
	},
}

return fx

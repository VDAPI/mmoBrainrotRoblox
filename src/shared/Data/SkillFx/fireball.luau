--!strict
-- Fireball (E00 efekty-Mage): the smith heaves a heavy, dripping ball from his left hip and it rears up into a mushroom of
-- fire. Pieces: client/Vfx/SkillFx/fireball.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		projectile = "orb",
		flight = "fireball_flight",
		launch = "l", -- the motion heaves it with the left hand
		impact = { "fireball_flash", "fireball_mushroom", "fireball_wave", "fireball_ashes" },
		landsAfter = true, -- the ball flies the event's `d` (Offense.circleTarget, CIRCLE_PROJECTILE_SPEED)
		telegraph = "circle",
		shake = 0.35,
		size = 1.4,
		castFx = { "fireball_forge" },
		releaseFx = { "fireball_heave" },
		sg = true,
	},
	pieces = {
		fireball_forge = spec("body", "cast", { 4, 0, 0, 0 }), -- the ball growing in the left hand, dripping embers, its crust darkening
		fireball_heave = spec("body", "release", { 2, 0, 1, 0 }), -- the crust cracks: a flash, a jet of embers up from the hip
		fireball_flight = spec("body", "flight", { 4, 0, 0, 0 }), -- the ball: flames round a burning heart, a tail of flame, drops falling
		fireball_flash = spec("core", "impact", { 2, 0, 1, 0 }), -- a flat burst low over the ground
		fireball_mushroom = spec("body", "impact", { 5, 0, 0, 0 }), -- the stem and the cap: bright underneath, dark smoke on top
		fireball_wave = spec("body", "impact", { 1, 0, 0, 1 }), -- a low wave of flame to the true edge of the blast, the scorched ground
		fireball_ashes = spec("trail", "impact", { 3, 0, 0, 0 }), -- the dark cap drifting off, small hearths burning on, embers
	},
}

return fx

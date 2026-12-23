--!strict
-- Elemental Burst (E00 efekty-Mage): the mage scoops up his weapon's element like water in a bucket and dashes it: where it
-- lands it splashes up into a crown of seven curling tongues. The shape stays, the weapon's element changes the material:
-- fire burns, ice freezes in mid-splash, lightning forks, poison drips. Pieces: client/Vfx/SkillFx/elementalBurst.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		projectile = "orb",
		flight = "elementalBurst_flight",
		launch = "weapon",
		impact = { "elementalBurst_slap", "elementalBurst_crown", "elementalBurst_puddle" },
		landsAfter = true, -- the splash flies the event's `d` (Offense.circleTarget, CIRCLE_PROJECTILE_SPEED)
		telegraph = "circle",
		shake = 0.2,
		size = 0.8,
		castFx = { "elementalBurst_scoop" },
		releaseFx = { "elementalBurst_slosh" },
		sg = true,
	},
	pieces = {
		elementalBurst_scoop = spec("body", "cast", { 2, 0, 0, 0 }), -- a pool of the element swelling low by the left knee, between the weapon's head and the palm
		elementalBurst_slosh = spec("body", "release", { 2, 2, 1, 0 }), -- the sheet dashed from the low left up to the right, drops torn off it
		elementalBurst_flight = spec("body", "flight", { 3, 0, 0, 0 }), -- a ragged lump with three drops circling it
		elementalBurst_slap = spec("core", "impact", { 1, 0, 1, 0 }), -- one flat frame of light where it lands
		elementalBurst_crown = spec("body", "impact", { 2, 7, 0, 0 }), -- seven tongues curling up and out over the edge, higher on the far side, drops thrown off their tips
		elementalBurst_puddle = spec("trail", "impact", { 1, 0, 0, 1 }), -- the wet stain of the element, the material dying on it
	},
}

return fx

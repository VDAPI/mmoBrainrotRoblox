--!strict
-- Glacial Spike (E00 efekty-Mage): a spear of glacier ice goes through the target and the glacier grows out behind him. The
-- spear clicks together from four pieces between the hands during the aim; behind the target one huge slanting fang and
-- three smaller ones shoot up along the flight, stand dead still and come down. Pieces: client/Vfx/SkillFx/glacialSpike.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		projectile = "shard",
		flight = "glacialSpike_flight",
		launch = "both",
		impact = { "glacialSpike_pierce", "glacialSpike_glacier", "glacialSpike_wake" },
		shake = 0.35,
		size = 1.6,
		castFx = { "glacialSpike_forge" },
		releaseFx = { "glacialSpike_throw" },
		sg = true,
	},
	pieces = {
		glacialSpike_forge = spec("body", "cast", { 6, 4, 0, 0 }), -- a nine-stud spear put together in four clicks, frost creeping to the feet
		glacialSpike_throw = spec("body", "release", { 3, 0, 1, 0 }), -- a cold flash, frost thrown back over the shoulder, chips
		glacialSpike_flight = spec("body", "flight", { 2, 4, 0, 0 }), -- the spear, light and shaded side, its cold wake
		glacialSpike_pierce = spec("core", "impact", { 2, 0, 1, 0 }), -- one flash, chips out through the back
		glacialSpike_glacier = spec("body", "impact", { 2, 8, 0, 0 }), -- the great fang and three smaller, a field of ice, torn ground
		glacialSpike_wake = spec("trail", "impact", { 5, 0, 0, 2 }), -- frost, mist, flakes; the glacier breaks and falls
	},
}

return fx

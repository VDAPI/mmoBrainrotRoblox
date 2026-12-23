--!strict
-- Thunderstorm (id firewall; E00 efekty-Mage): the mage stirs the sky like a cauldron and it boils over with lightning, a
-- turning shield of cloud with a dark eye. Pieces: client/Vfx/SkillFx/firewall.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "firewall_point", "firewall_cauldron", "firewall_rain" },
		strike = { "firewall_glare", "firewall_bolt", "firewall_wet" },
		telegraph = "circle",
		castFx = { "firewall_stir", "firewall_brew" },
		sg = true,
	},
	pieces = {
		firewall_stir = spec("body", "cast", { 2, 2, 0, 0 }), -- a band of dark cloud drawn round overhead by the weapon
		firewall_brew = spec("body", "cast", { 1, 0, 0, 1 }), -- the same turn taking hold over the target
		firewall_point = spec("body", "impact", { 1, 2, 1, 0 }), -- the weapon points: one spark leaps to the cloud
		firewall_cauldron = spec("body", "impact", { 4, 0, 0, 2 }), -- the turning cloud, its eye, lit from inside where the next bolt comes from
		firewall_rain = spec("trail", "impact", { 2, 0, 0, 0 }), -- rain and its splashes over the whole circle
		firewall_glare = spec("core", "impact", { 1, 0, 1, 0 }), -- the star at the struck body
		firewall_bolt = spec("body", "impact", { 0, 8, 0, 0 }), -- a forked bolt out of the cloud, struck twice
		firewall_wet = spec("trail", "impact", { 2, 0, 0, 1 }), -- a crown of water and steam, the forked burn on the ground
	},
}

return fx

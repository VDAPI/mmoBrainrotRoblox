--!strict
-- Thunder Strike (E00 efekty-Mage): the rammed lightning rod calls, the sky comes down to it a step at a time and hits. The
-- half second between the ram and the bolt (the server's delay) is filled by a charge running over the ground and a
-- pale forerunner stepping down out of the cloud. Pieces: client/Vfx/SkillFx/thunderStrike.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "element",
		sound = "",
		impact = { "thunderStrike_rod", "thunderStrike_fall", "thunderStrike_flash", "thunderStrike_ground" },
		landsAfter = true, -- the bolt falls the event's `d` (0.5 s): the blow, the shake and the sound then
		shake = 0.5,
		castFx = { "thunderStrike_name" },
		sg = true,
	},
	pieces = {
		thunderStrike_name = spec("body", "cast", { 3, 1, 0, 0 }), -- a thread naming the target, sparks on the raised weapon, the cloud
		thunderStrike_rod = spec("body", "impact", { 2, 0, 0, 0 }, true), -- sparks and dust kicked up by the rammed rod
		-- the cloud lit from inside, the running charge, the forerunner, then (for the event's `d`) the trunk and its forks, twice
		thunderStrike_fall = spec("body", "impact", { 5, 8, 0, 0 }, true),
		thunderStrike_flash = spec("core", "impact", { 1, 0, 2, 0 }), -- two flashes at the foot of the bolt
		thunderStrike_ground = spec("trail", "impact", { 7, 0, 0, 1 }), -- torn ground, dust, charges creeping in the cracks, smoke
	},
}

return fx

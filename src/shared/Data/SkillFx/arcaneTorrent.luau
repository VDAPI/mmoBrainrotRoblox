--!strict
-- Arcane Torrent (E00 efekty-Mage): a fire hose of pure mana, harder to hold with every second. A dark violet body with two
-- bright strands twisted through it breaks out of the weapon; every tick a swelling in a hoop of light runs down it and bursts
-- on the target as the damage lands, where the stream splashes back in an ever wider umbrella. It ends from the weapon: the
-- last of it runs out into the target. Pieces: client/Vfx/SkillFx/arcaneTorrent.

local SkillFxTypes = require("../SkillFxTypes")

local spec = SkillFxTypes.spec

local fx: SkillFxTypes.SkillFx = {
	entry = {
		color = "#B07CFF",
		sound = "",
		impact = { "arcaneTorrent_hose", "arcaneTorrent_swell", "arcaneTorrent_splash", "arcaneTorrent_recoil" },
		castFx = { "arcaneTorrent_intake" },
		sg = true,
	},
	pieces = {
		arcaneTorrent_intake = spec("body", "cast", { 3, 0, 0, 1 }), -- everything within 4 studs is sucked back to the left hip, then nothing
		arcaneTorrent_hose = spec("body", "impact", { 0, 5, 0, 0 }), -- every tick: the stream, wider each time (2.5 -> 5 studs); made once, the ticks keep it alive
		arcaneTorrent_swell = spec("core", "impact", { 3, 0, 0, 1 }), -- a swelling in a hoop running from the weapon to the target, dust torn up under it
		arcaneTorrent_splash = spec("body", "impact", { 5, 3, 1, 1 }), -- the umbrella it splashes back into, the last tick bursts
		arcaneTorrent_recoil = spec("trail", "impact", { 3, 0, 0, 0 }), -- the mouth of it at the weapon, motes and dust blown out behind the mage
	},
}

return fx

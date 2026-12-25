--!strict
-- Frost Peaks packs and patrols (open world, docs/zespol/swiat/PLAN.md §10-§11; Logic/FrostPacks plans the
-- homes and routes, Data/Spawns adds them). Every hunting ground gets 2-4 packs of
-- 4-8 on top of its groups (tests/frostpeak_homes.spec: about 1.5-2x the monsters of today per hunting ground), each
-- in the way its monsters live:
--   valley    ice wolf packs roam the spruce valley on wide loops, a mixed pack with leopards on a shorter one,
--   slopes    yeti families keep near their caves on the benches (short loops), leopards stalk the slope,
--   harpy     harpy flocks hop between the spires, a few yeti forage round the tarn,
--   pass      frost giant patrols walk the pass between the cairns, a harpy flock over the boulder field,
--   lake      ice elementals drift over the shore, a mammoth herd along the lake,
--   tundra    mammoth herds walk long herd paths over the tundra, a giant hunting party follows them,
--   temple    dragonspawn processions round the sigils, a frozen knight guard,
--   icewatch  frozen knight patrols round the ruined walls, elementals drift by the gate,
--   wyrmspire frost wyrms circle their nests, a dragonspawn band by the obelisk.

local Types = require("./Types")

local data: Types.RegionPacks = {
	speed = 3, -- under every Frost Peaks kind's idle walk (Data/Combat wanderSpeedMul x moveSpeed >= 4.4)
	pause = { 8, 16 },
	respawn = { 60, 60 },
	spacing = 4,
	areas = {
		frostpeak_valley = {
			{ kinds = { "iceWolf" }, size = { 5, 7 }, reach = 120, points = 5 },
			{ kinds = { "iceWolf" }, size = { 5, 7 }, reach = 110, points = 5 },
			{ kinds = { "iceWolf", "snowLeopard" }, size = { 4, 6 }, reach = 90, points = 4 },
		},
		frostpeak_slopes = {
			{ kinds = { "yeti" }, size = { 5, 7 }, reach = 50, points = 3 },
			{ kinds = { "yeti" }, size = { 5, 7 }, reach = 50, points = 3 },
			{ kinds = { "snowLeopard", "yeti" }, size = { 4, 6 }, reach = 100, points = 4 },
		},
		frostpeak_harpyrocks = {
			{ kinds = { "peakHarpy" }, size = { 5, 7 }, reach = 100, points = 5 },
			{ kinds = { "peakHarpy" }, size = { 4, 6 }, reach = 90, points = 4 },
			{ kinds = { "yeti", "peakHarpy" }, size = { 4, 5 }, reach = 60, points = 3 },
			{ kinds = { "peakHarpy" }, size = { 4, 6 }, reach = 80, points = 4 }, -- 2026-12-25
		},
		frostpeak_pass = {
			{ kinds = { "frostGiant" }, size = { 4, 5 }, reach = 120, points = 4 },
			{ kinds = { "frostGiant", "peakHarpy" }, size = { 4, 6 }, reach = 100, points = 4 },
			{ kinds = { "peakHarpy" }, size = { 5, 7 }, reach = 80, points = 4 },
		},
		frostpeak_lake = {
			{ kinds = { "iceElemental" }, size = { 4, 6 }, reach = 70, points = 4 },
			{ kinds = { "iceMammoth" }, size = { 4, 6 }, reach = 120, points = 4 },
			{ kinds = { "iceElemental", "iceMammoth" }, size = { 4, 5 }, reach = 60, points = 3 },
			{ kinds = { "iceElemental" }, size = { 4, 6 }, reach = 70, points = 4 }, -- 2026-12-25
		},
		frostpeak_tundra = {
			{ kinds = { "iceMammoth" }, size = { 5, 8 }, reach = 150, points = 5 },
			{ kinds = { "iceMammoth" }, size = { 5, 7 }, reach = 140, points = 5 },
			{ kinds = { "frostGiant", "iceMammoth" }, size = { 4, 5 }, reach = 110, points = 4 },
		},
		frostpeak_temple = {
			{ kinds = { "dragonspawn" }, size = { 4, 6 }, reach = 70, points = 4 },
			{ kinds = { "dragonspawn", "frozenKnight" }, size = { 4, 6 }, reach = 90, points = 4 },
			{ kinds = { "frozenKnight" }, size = { 4, 5 }, reach = 60, points = 3 },
		},
		frostpeak_icewatch = {
			{ kinds = { "frozenKnight" }, size = { 4, 6 }, reach = 110, points = 5 },
			{ kinds = { "frozenKnight" }, size = { 4, 6 }, reach = 90, points = 4 },
			{ kinds = { "iceElemental", "frozenKnight" }, size = { 4, 5 }, reach = 60, points = 3 },
			{ kinds = { "frozenKnight" }, size = { 4, 6 }, reach = 80, points = 4 }, -- 2026-12-25
		},
		frostpeak_wyrmspire = {
			{ kinds = { "frostWyrm" }, size = { 4, 5 }, reach = 70, points = 4 },
			{ kinds = { "dragonspawn", "frostWyrm" }, size = { 4, 6 }, reach = 80, points = 4 },
			{ kinds = { "frostWyrm" }, size = { 4, 5 }, reach = 60, points = 3 }, -- 2026-12-25
		},
	},
}

return data

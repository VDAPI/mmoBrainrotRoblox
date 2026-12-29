--!strict
-- Frost Peaks packs and patrols (open world, docs/zespol/swiat/PLAN.md §10-§11; Logic/FrostPacks plans the
-- homes and routes, Data/Spawns adds them). Every hunting ground gets 2-7 packs
-- (2026-12-25: more on the larger ones) of 4-8 on top of its groups (tests/frostpeak_homes.spec: about 1.5-2x the monsters of today per hunting ground), each
-- in the way its monsters live:
--   valley    ice wolf packs roam the spruce valley on wide loops, a mixed pack with leopards on a shorter one,
--   slopes    yeti families keep near their caves on the benches (short loops), leopards stalk the slope,
--   harpy     harpy flocks hop between the spires, a few yeti forage round the tarn,
--   pass      frost giant patrols walk the pass between the cairns, a harpy flock over the boulder field,
--   lake      ice elementals drift over the shore, a mammoth herd along the lake,
--             and on its tundra: mammoth herds walk long herd paths, a giant hunting party follows them,
--   icewatch  frozen knight patrols round the ruined walls, elementals drift by the gate, dragonspawn processions
--             round the temple's sigils,
--   wyrmspire frost wyrms circle their nests, a dragonspawn band by the obelisk.

local Types = require("./Types")

-- 2026-12-25: seats of the large grounds whose own packs stay by them: the mammoths' tundra, the dragon temple's terraces.
local TUNDRA = { 0, -800, 420, -330 }
local PASS = { -300, -260, 420, 400 }
local TEMPLE = { 420, -300, 860, 150 }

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
			{ kinds = { "iceWolf" }, size = { 5, 7 }, reach = 110, points = 5 }, -- 2026-12-25: the larger ground's
			{ kinds = { "snowLeopard" }, size = { 4, 5 }, reach = 90, points = 4 },
			-- 2026-12-29: round the tarn, down to the way in from the Duskwood
			{ kinds = { "iceWolf" }, size = { 5, 7 }, reach = 110, points = 5 },
			{ kinds = { "snowLeopard", "iceWolf" }, size = { 4, 6 }, reach = 90, points = 4 },
		},
		frostpeak_slopes = {
			{ kinds = { "yeti" }, size = { 5, 7 }, reach = 50, points = 3 },
			{ kinds = { "yeti" }, size = { 5, 7 }, reach = 50, points = 3 },
			{ kinds = { "snowLeopard", "yeti" }, size = { 4, 6 }, reach = 100, points = 4 },
			{ kinds = { "iceWolf" }, size = { 4, 6 }, reach = 120, points = 5 }, -- 2026-12-25: over the wider benches
		},
		frostpeak_harpyrocks = {
			{ kinds = { "peakHarpy" }, size = { 5, 7 }, reach = 100, points = 5 },
			{ kinds = { "peakHarpy" }, size = { 4, 6 }, reach = 90, points = 4 },
			{ kinds = { "yeti", "peakHarpy" }, size = { 4, 5 }, reach = 60, points = 3 },
			{ kinds = { "peakHarpy" }, size = { 4, 6 }, reach = 80, points = 4 }, -- 2026-12-25
		},
		-- 2026-12-25: with the mammoths' tundra (its herds and the giants' hunting party) and the benches
		frostpeak_pass = {
			{ kinds = { "frostGiant" }, size = { 4, 5 }, reach = 120, points = 4, part = PASS },
			{ kinds = { "iceMammoth" }, size = { 5, 8 }, reach = 150, points = 5, part = TUNDRA },
			{ kinds = { "frostGiant", "peakHarpy" }, size = { 4, 6 }, reach = 100, points = 4, part = PASS },
			{ kinds = { "iceMammoth" }, size = { 5, 7 }, reach = 140, points = 5, part = TUNDRA },
			{ kinds = { "frostGiant", "iceMammoth" }, size = { 4, 5 }, reach = 110, points = 4, part = TUNDRA },
			-- the benches the yeti left
			{ kinds = { "peakHarpy" }, size = { 5, 7 }, reach = 80, points = 4, part = { -300, -800, 0, -330 } },
			{ kinds = { "frostGiant" }, size = { 4, 5 }, reach = 100, points = 4, part = { -300, -800, 0, -330 } },
		},
		frostpeak_lake = {
			{ kinds = { "iceElemental" }, size = { 4, 6 }, reach = 70, points = 4 },
			{ kinds = { "iceMammoth" }, size = { 4, 6 }, reach = 120, points = 4 },
			{ kinds = { "iceElemental", "iceMammoth" }, size = { 4, 5 }, reach = 60, points = 3 },
		},
		-- 2026-12-25: with the dragon temple's processions
		frostpeak_icewatch = {
			{ kinds = { "frozenKnight" }, size = { 4, 6 }, reach = 110, points = 5 },
			{ kinds = { "dragonspawn" }, size = { 4, 6 }, reach = 70, points = 4, part = TEMPLE },
			{ kinds = { "frozenKnight" }, size = { 4, 6 }, reach = 90, points = 4 },
			{ kinds = { "dragonspawn", "frozenKnight" }, size = { 4, 6 }, reach = 90, points = 4, part = TEMPLE },
			{ kinds = { "iceWraith", "frozenKnight" }, size = { 4, 5 }, reach = 60, points = 3 },
			{ kinds = { "dragonspawn" }, size = { 4, 6 }, reach = 80, points = 4, part = TEMPLE },
			{ kinds = { "frozenKnight" }, size = { 4, 6 }, reach = 90, points = 4 },
		},
		frostpeak_wyrmspire = {
			{ kinds = { "frostWyrm" }, size = { 4, 5 }, reach = 70, points = 4 },
			{ kinds = { "dragonspawn", "frostWyrm" }, size = { 4, 6 }, reach = 80, points = 4 },
			{ kinds = { "frostWyrm" }, size = { 4, 5 }, reach = 60, points = 3 }, -- 2026-12-25
			{ kinds = { "dragonspawn" }, size = { 4, 5 }, reach = 80, points = 4 }, -- 2026-12-25: the larger ground's
		},
	},
}

return data

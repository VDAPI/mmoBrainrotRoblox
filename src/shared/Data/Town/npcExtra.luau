--!strict
-- Hand-placed NPC spots in the city (S27), next to the generated plan (city.luau is generated, do not edit it):
-- the side quest givers by their buildings. Same shape as city.npcs (x, z, facing, `at` = building or stall id);
-- Town.npcSpot reads both. tests/town.spec checks open ground, reach from the spawn and the distance to the door.

local Types = require("./Types")

local spots: { [string]: Types.Spot } = {
	granary_keeper = { x = 192, z = 104, facing = 270, at = "spichlerz" },
	brother_anzelm = { x = -124, z = -141, facing = 180, at = "swiatynia" },
	fishwife = { x = 76, z = 24, facing = 0, at = "stall_fish" }, -- owner 2026-10-20: in front of the counter
	innkeeper = { x = 152, z = -17, facing = 180, at = "karczma" },
	miller_widow = { x = -194, z = 209, facing = 180, at = "mlyn" },
	-- 2026-12-16 (miasto-R03): the stable moved to Nadrzeczna (the Hunters' Range took its plot, Town/models): before
	-- its door, facing the lane
	stablemaster = { x = 260, z = 124, facing = 180, at = "stajnia" },
	-- owner 2026-12-15 (pets variant A): the Trainer beside the stablemaster, the same way
	trainer = { x = 272, z = 124, facing = 180, at = "stajnia" },
	sergeant = { x = 256, z = -33, facing = 180, at = "wartownia" },
	-- S132: the barber at the cloth stall on the market (no NPC of its own), next to the merchant's row
	barber = { x = -15, z = 24, facing = 0, at = "stall_cloth" }, -- owner 2026-10-20: in front of the counter
	-- S126: outside the north stands of Ristalle (they end at z = -106), off the spectators' way out (190, -88),
	-- facing the gate and the street; more than 16 studs from the arena's door point, so no `at`
	arenamaster = { x = 194, z = -72, facing = 135 }, -- 2026-12-16: by the arena building's south gate (Data/Town/models)
	-- S134k: the Huntmaster beside the contract board on the market (the board stands at 28, -68 facing 180)
	huntmaster = { x = 40, z = -64, facing = 200 },
	-- S160k: the Portal Master just inside the east gate (the way to the Meadows and the arrival of every region
	-- portal's travellers, 270, 0), across the street from the stablemaster, facing the gate. Owner 2026-10-21 (Studio:
	-- he stood with his back to the gate and the guard behind him showed its plate over his head): facing 270 (east,
	-- the gate) and 11 studs nearer the street, off the line from the town to the guard at 270, -16
	portalmaster = { x = 250, z = -5, facing = 270 },
	-- owner 2026-12-08 (POPRAWKI1 #14): the Monk of Oblivion across the street from the Portal Master (south side, between
	-- the lamps l062, l073 and l074, more than 10 studs from each, so the lamp plan stays), facing the town street (west):
	-- facing north the stablemaster's plate stood behind him (tests/npcplates)
	oblivion_monk = { x = 240, z = 10, facing = 90 },
}

return spots

--!strict
-- Hand-placed NPC spots in the city (S27), next to the generated plan (city.luau is generated, do not edit it):
-- the side quest givers by their buildings. Same shape as city.npcs (x, z, facing, `at` = building or stall id);
-- Town.npcSpot reads both. tests/town.spec checks open ground, reach from the spawn and the distance to the door.
-- R06 (plan B "Miasto Dwóch Brzegów"): every spot moved with its building; the NPCs of a whole Blender building
-- (the innkeeper, Brother Anzelm, the Huntmaster, the Portal Master) take the model's spot (Data/Town).

local Types = require("./Types")

local spots: { [string]: Types.Spot } = {
	granary_keeper = { x = 197, z = 321, facing = 0, at = "spichlerz" }, -- (before the granary's dock, Town/models, R12)
	brother_anzelm = { x = -136.5, z = -38, facing = 270, at = "swiatynia" }, -- (the cathedral's spot, Town/models)
	fishwife = { x = -0.8, z = 121, facing = 300, at = "stall_fish" }, -- before the counter, in the market's west aisle
	innkeeper = { x = 306.4, z = 106.4, facing = 0, at = "karczma" }, -- (the inn's spot, Town/models)
	miller_widow = { x = 3.4, z = 298.6, facing = 180, at = "mlyn" }, -- (the watermill's porch, Town/models, R08)
	-- the stable and wagon station inside the Merchants' Gate; 2026-12-22 (miasto R15): on the plates before the Wagon
	-- Station's loading ramp beside the stable (the model's spot, Town/models stacja, takes this one's place; x and z
	-- stay the old ones: the plan's fillers and greens keep off them, docs/miasto/tools/extras.py)
	stablemaster = { x = 418, z = 88, facing = 0, at = "stacja" },
	-- owner 2026-12-15 (pets variant A): the Trainer beside the stablemaster, the same way
	trainer = { x = 430, z = 88, facing = 0, at = "stajnia" },
	sergeant = { x = 430.5, z = 20, facing = 180, at = "wartownia" }, -- (before the guardhouse, Town/models, R12)
	-- S132: the barber at the cloth stall on the market (no NPC of its own), in front of the counter
	barber = { x = -0.8, z = 99, facing = 300, at = "stall_cloth" },
	-- S126: by the Ristalle's way out (south), off the spectators' path, facing the gate; no `at`
	arenamaster = { x = 284, z = -108, facing = 135 },
	-- S134k: the Huntmaster beside the contract board (the board's model spot, Town/models tablica)
	huntmaster = { x = 188, z = -32, facing = 200 },
	-- S160k: the Portal Master in the Ring of the Waystones inside the Merchants' Gate (the model's spot)
	portalmaster = { x = 404, z = 26, facing = 270 },
	-- owner 2026-12-08 (POPRAWKI1 #14): the Monk of Oblivion across from the Portal Master; 2026-12-22 (miasto R14): on
	-- the step of the Well of Mist across the Rynek's walk from the Ring of the Waystones (the model's spot, Town/models)
	oblivion_monk = { x = 234, z = 65.4, facing = 0, at = "kapliczka" },
}

return spots

--!strict
-- miasto R23 (2026-12-23, art/zespol/miasto/kwiaty-glazy v3): the reeds and water lilies along the city's low banks (2..3
-- studs over the water: the pond's south and east shore, the inflow's and the south river's east bank), drawn by
-- Logic/TownGen/Shore. Each group: clumps of reeds { x, z, scale, turn } 1..1.5 studs off the bank where the bed is at most
-- 2.2 x scale deep (the model's roots), one lily patch 3.5..5 studs further out on the still water. Nothing stands on a
-- quay, by a bridge or on a boulder (tests/townshore.spec).

export type Clump = { number } -- { x, z, scale, turn in degrees }
export type Group = { reeds: { Clump }, lilies: { Clump } }

local shore: { Group } = {
	{
		reeds = { { -88.1, -373.1, 0.98, 25 }, { -85.4, -373.9, 0.95, 275 } },
		lilies = { { -86.6, -369.1, 0.92, 329 } },
	},
	{
		reeds = { { -61.7, -377.0, 1.02, 257 }, { -58.9, -377.3, 1.04, 348 }, { -56.1, -377.7, 0.99, 6 } },
		lilies = { { -58.4, -372.9, 0.95, 220 } },
	},
	{
		reeds = { { -34.0, -376.6, 1.02, 268 }, { -31.2, -376.7, 1.09, 282 }, { -28.4, -376.5, 0.94, 312 } },
		lilies = { { -31.6, -372.1, 0.93, 161 } },
	},
	{
		reeds = { { -7.7, -371.8, 0.90, 112 }, { -4.8, -371.5, 0.86, 235 } },
		lilies = { { -8.0, -367.3, 0.91, 357 } },
	},
	{
		reeds = { { 15.9, -363.5, 0.94, 81 }, { 18.4, -362.2, 1.01, 18 } },
		lilies = { { 15.5, -358.7, 0.85, 321 } },
	},
	{
		reeds = { { 37.5, -350.9, 0.91, 93 }, { 39.7, -349.2, 1.06, 7 } },
		lilies = { { 36.3, -347.0, 0.87, 205 } },
	},
	{
		reeds = { { 56.2, -334.1, 0.89, 313 }, { 57.9, -331.9, 1.09, 264 }, { 59.5, -329.6, 0.95, 90 } },
		lilies = { { 54.8, -329.6, 0.99, 298 } },
	},
	{
		reeds = { { 71.3, -310.1, 0.89, 244 }, { 72.5, -307.5, 0.89, 335 }, { 73.7, -305.0, 1.02, 148 } },
		lilies = { { 68.7, -306.1, 1.03, 91 } },
	},
	{
		reeds = { { -110.7, -431.0, 1.01, 121 }, { -110.3, -428.1, 0.89, 267 } },
		lilies = { { -113.7, -428.4, 0.98, 236 } },
	},
	{
		reeds = { { -103.9, -403.7, 0.99, 272 }, { -102.7, -401.1, 0.91, 294 } },
		lilies = {},
	},
	{
		reeds = { { 58.9, 273.5, 0.91, 246 }, { 59.0, 276.4, 0.87, 230 } },
		lilies = { { 54.7, 274.5, 0.94, 224 } },
	},
	{
		reeds = { { 94.3, 352.2, 0.92, 350 }, { 95.3, 354.8, 0.90, 96 } },
		lilies = {},
	},
	{
		reeds = { { 106.2, 374.6, 1.07, 221 }, { 107.6, 377.0, 0.87, 335 } },
		lilies = { { 102.7, 378.1, 0.88, 316 } },
	},
	{
		reeds = { { 118.1, 396.5, 0.90, 147 }, { 119.5, 399.0, 0.99, 154 } },
		lilies = {},
	},
}

return shore

--!strict
-- Low cover (owner 2026-12-25: "the grass is too tall and hides the mount; in places it hides the monsters"): where
-- everything that grows stays low (Logic/LowCover says where: the hunting grounds, the monsters' camps, the roads and the
-- places below) and how the tall kinds look there. Looks only, no balance.

export type Point = { number } -- { x, z }
export type Low = {
	kind: string?, -- another kind of undergrowth in its place (nil: the same one)
	s: number, -- the plant's scale
	high: number, -- its height against that scale (a low cushion, not a dwarf copy)
}

local LowCover = {}

LowCover.AREA = 20 -- studs past a hunting ground's rectangle, an Elite's hideout or a camp's circle
LowCover.ROAD = 20 -- studs past a road's edge

-- the tallest a plant stands over the ground there (a rabbit's back is about this high)
LowCover.UNDER = 1.2
-- the same for the client's small decorations (Controllers/DecorController)
LowCover.DECOR = 0.9

-- The places of the films (Data/FilmScenes) and the first meadows by the city's gate, map-relative: rects
-- { x1, z1, x2, z2 }, circles { x, z, r }, strips { ax, az, bx, bz, studs either side }.
LowCover.PLACES = {
	meadows = {
		rects = { { -590, -240, -450, -140 } },
		circles = { { 392, -40, 45 } },
		strips = {
			{ -800, 0, -450, 13, 20 },
			{ -140, 478, 130, 550, 20 }, -- the ride by the bandits' road
		},
	},
	-- the warrior's ride in the Wastes
	ashen = { rects = {}, circles = { { -104, -229, 45 } }, strips = {} },
	-- 2026-12-25: the cleric's stand in the main road's belt, north of the Witch Marsh's ground
	duskwood = { rects = {}, circles = { { -186, 17, 45 } }, strips = {} },
} :: { [string]: { rects: { { number } }, circles: { { number } }, strips: { { number } } } }

-- A tall kind may stand by the trunk of a big tree (nobody walks through it): one a tree, HUG_AT studs off its middle, when
-- it was drawn within HUG studs of it.
LowCover.HUG = 9
LowCover.HUG_AT = 3

-- The tall kinds of undergrowth (Logic/MeadowsGen/Nature, Logic/WorldGen/Flora) as they stand in low cover. Real heights
-- (Data/Kit size x the variants' largest scale): bush and berryBush 3.7, bramble 3.3, sapling 6, juniper 5.3, thorns 2.8,
-- deadBush 2.1, stump and poppies 1.8, wildflowers and toadstools 1.6, reedbed 4.1, the fern under 2, the log 1.7,
-- the snowed shrub 1.9; with s x high all of them are under UNDER (tests/lowcover.spec).
LowCover.KINDS = {
	bush = { s = 0.62, high = 0.5 },
	berryBush = { s = 0.62, high = 0.5 },
	bramble = { s = 0.66, high = 0.52 },
	sapling = { kind = "bush", s = 0.62, high = 0.5 },
	juniper = { kind = "bush", s = 0.62, high = 0.5 },
	thorns = { s = 0.72, high = 0.58 },
	deadBush = { s = 0.85, high = 0.65 },
	snowShrub = { s = 0.85, high = 0.6 },
	fern = { s = 0.8, high = 0.7 },
	duskFern = { s = 0.8, high = 0.7 },
	deadfall = { s = 0.8, high = 0.7 },
	stump = { s = 0.8, high = 0.78 },
	poppies = { s = 0.85, high = 0.74 },
	wildflowers = { s = 0.95, high = 0.8 },
	toadstools = { s = 0.85, high = 0.88 },
	reedbed = { s = 0.8, high = 0.34 },
} :: { [string]: Low }

return table.freeze(LowCover)

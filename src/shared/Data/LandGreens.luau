--!strict
-- 2026-12-25 (laki-wyglad): what Logic/LandFlora plants on the lands round the city (Data/Lands) over the trees of their
-- shape's flora: groves with their undergrowth, lone old trees, tree rows (hedgerows, the willows along a brook), reeds, and
-- what grows and lies on the free edge's cliffs. Land-relative studs. Looks only; the places are looked for near the ones
-- written here, off the roads, the water, the monster groups and everything a generator keeps clear.

export type Mix = { [string]: number } -- kind of tree -> weight (Logic/LandFlora draws them)

export type Greens = {
	groves: number, -- groves sought all over the land, GROVE_APART apart
	at: { { number } }?, -- { x, z }: groves wanted here first (the settlements' backs, the canyon's lips)
	lone: { { x: number, z: number, kind: string, s: number } }, -- lone old trees, each on its rise
	rows: { { x1: number, z1: number, x2: number, z2: number, mix: string } }?,
	reeds: number, -- beds of reeds along the still water
	-- pines, bushes and boulders on the free edge: { count of each }, `side`: only where the land's x is below it
	rim: { pines: number, bushes: number, rocks: number, side: number? },
	mixes: { [string]: string }, -- surface theme -> mix of the grove there ("" = the default)
	skirt: number, -- bushes at a grove's trunks
}

local LandGreens = {}

LandGreens.GROVE_APART = 105
LandGreens.TREES = { 5, 11 } -- trees of a grove, the few to the many

LandGreens.MIXES = {
	oak = { oak = 60, giantOak = 12, birch = 28 },
	birch = { birch = 75, oak = 25 },
	pine = { pine = 72, birch = 16, oak = 12 },
	willow = { willow = 68, birch = 32 },
} :: { [string]: Mix }

LandGreens.byLand = {
	sheepdowns = {
		groves = 6,
		at = { { -64, 330 }, { -96, 230 }, { 40, -290 }, { -290, -330 }, { -300, 230 } },
		lone = {
			{ x = -232, z = 128, kind = "giantOak", s = 1.45 }, -- over the High Folds
			{ x = -120, z = -330, kind = "giantOak", s = 1.35 },
			{ x = 196, z = 330, kind = "giantOak", s = 1.3 },
			{ x = 208, z = -104, kind = "oak", s = 1.35 },
		},
		rows = { { x1 = 74, z1 = -350, x2 = 110, z2 = -210, mix = "willow" } },
		reeds = 4,
		rim = { pines = 13, bushes = 13, rocks = 6, side = -300 },
		mixes = { woods = "pine", hills = "pine", wet = "willow", copse = "birch" },
		skirt = 1,
	},
	millvale = {
		groves = 5,
		at = { { 560, -120 }, { 640, 60 }, { -330, -110 } },
		lone = {
			{ x = -60, z = 100, kind = "giantOak", s = 1.45 },
			{ x = 430, z = -260, kind = "giantOak", s = 1.35 },
			{ x = 600, z = 300, kind = "oak", s = 1.35 },
		},
		reeds = 4,
		rim = { pines = 4, bushes = 6, rocks = 0 },
		mixes = { woods = "oak", hills = "pine", wet = "willow", copse = "birch", grove = "oak", field = "birch" },
		skirt = 1,
	},
	foothills = {
		groves = 3,
		at = { { 260, -52 }, { 150, -40 }, { -300, 70 } },
		lone = {
			{ x = -340, z = -40, kind = "giantOak", s = 1.35 },
			{ x = 110, z = 96, kind = "giantOak", s = 1.3 },
		},
		reeds = 4,
		rim = { pines = 9, bushes = 9, rocks = 5 },
		mixes = { rocks = "pine", woods = "oak", hills = "birch", wet = "willow" },
		skirt = 1,
	},
	banditlands = {
		groves = 4,
		at = { { 640, -150 }, { 600, 10 }, { 470, 50 }, { 480, -330 }, { -500, 130 }, { -350, -350 } },
		lone = {
			{ x = -460, z = 96, kind = "giantOak", s = 1.35 },
			{ x = -760, z = -330, kind = "giantOak", s = 1.3 },
			{ x = -150, z = -440, kind = "oak", s = 1.35 },
			{ x = 720, z = -300, kind = "giantOak", s = 1.4 },
		},
		rows = { { x1 = -428, z1 = -390, x2 = -392, z2 = -180, mix = "willow" } },
		reeds = 5,
		rim = { pines = 6, bushes = 5, rocks = 0 },
		mixes = { wet = "willow", carr = "willow", gorge = "pine", copse = "oak" },
		skirt = 1,
	},
} :: { [string]: Greens }

return table.freeze(LandGreens)

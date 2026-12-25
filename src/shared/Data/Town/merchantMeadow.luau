--!strict
-- 2026-12-24: the meadow just beyond the Merchant Gate (Brama Kupiecka), both sides of the Merchant Road up to the field
-- watch's tower (Data/FieldWatch "kupiecka"), set by hand: the generated ring (Data/Farmland) left it bare. City-relative
-- studs, only with the open world. `strips` and `bounds` as Data/Farmland's, read with them by Logic/Farmland (furlongs
-- from 9001: no number of the generated ones); the trees, ricks, bushes and flowers are one Build of
-- Logic/TownGen/Outside. The cart, the goods and the well by the gate: Data/WorldModels/Dressing.
-- All of it off the road, the patrols' loop, the Map Stone and the watch's model (tests/farmland_merchant.spec).

export type Tree = { x: number, z: number, kind: "apple" | "oak", scale: number }

return table.freeze({
	strips = {
		-- north of the road, from the ring's last hedge (x 530) east to the square's edge
		{ x = 543, z = -49, ux = 0, uz = 1, l = 66, w = 13, crop = "barley", seed = 3101, f = 9001, layout = "open" },
		{
			x = 557.2,
			z = -52,
			ux = 0,
			uz = 1,
			l = 60,
			w = 13,
			crop = "stubble",
			seed = 3102,
			f = 9001,
			layout = "open",
		},
		{ x = 571.4, z = -52, ux = 0, uz = 1, l = 60, w = 13, crop = "hay", seed = 3103, f = 9001, layout = "open" },
		-- south of the road, between the ring's hedge and the patrol's path
		{ x = 538.5, z = 134, ux = 0, uz = 1, l = 70, w = 12, crop = "rye", seed = 3104, f = 9002, layout = "open" },
	},
	bounds = {
		{
			kind = "hedge",
			ax = 581,
			az = -84,
			bx = 581,
			bz = -22,
			f = 9001,
			layout = "open",
			trees = { { 581, -72 }, { 581, -36 } },
		},
		-- the headland's wall towards the road and the Map Stone
		{ kind = "wall", ax = 541, az = -12.5, bx = 578, bz = -18, f = 9001, layout = "open", trees = {} },
	},
	trees = {
		-- two short rows of apple trees between the moat and the ring's first wall
		{ x = 500, z = -54, kind = "apple", scale = 1.05 },
		{ x = 499, z = -42, kind = "apple", scale = 1.15 },
		{ x = 501, z = -30, kind = "apple", scale = 0.95 },
		{ x = 499.5, z = -18, kind = "apple", scale = 1.1 },
		{ x = 501, z = 96, kind = "apple", scale = 1.1 },
		{ x = 503, z = 108, kind = "apple", scale = 1 },
		{ x = 501, z = 120, kind = "apple", scale = 1.15 },
		-- the lone oaks of the meadow behind the watch
		{ x = 586, z = -4, kind = "oak", scale = 1.3 },
		{ x = 572, z = 96, kind = "oak", scale = 1.35 },
		{ x = 586, z = 132, kind = "oak", scale = 1.15 },
		{ x = 571, z = 168, kind = "oak", scale = 1.25 },
	} :: { Tree },
	-- miasto R37 (2026-12-25): street lamps either side of the paved way out of the gate (x, z, the arm's turn: over the
	-- road) and the town's banners on the wall's outer face (their place along it, z)
	lamps = { { 507.9, 62.1, 120.6 }, { 497.6, 44.7, -59.4 }, { 522.4, 51.3, 120.6 }, { 514.1, 37.3, -59.4 } },
	banners = { -16, 16, 104, 128 },
	ricks = { { 590, 95, 2.3 }, { 585, 100, 1.9 }, { 505, 84, 2.1 } }, -- x, z, half width
	bushes = {
		{ 508, 30 },
		{ 495, 86 },
		{ 569, 0 },
		{ 578, -8 },
		{ 560, 87 },
		{ 575, 102 },
		{ 582, 116 },
		{ 574, 146 },
		{ 590, 160 },
	},
	flowers = {
		-- the verges on the way out of the gate
		{ 498, 32 },
		{ 501.5, 29.5 },
		{ 503.5, 33 },
		{ 499, 25 },
		{ 506, 23.5 },
		{ 501, 10 },
		{ 503, 82 },
		{ 499, 78 },
		{ 507, 88 },
		{ 511.5, 85 },
		{ 499.5, 88 },
		{ 517, 88 },
		-- by the Map Stone and the tower
		{ 535, 9 },
		{ 533, 14 },
		{ 551, -3 },
		{ 555, 1 },
		{ 561, -6 },
		{ 565, 4 },
		{ 530, 86 },
		{ 535, 91 },
		-- the meadow behind the watch
		{ 571, 3 },
		{ 577, -3 },
		{ 583, 6 },
		{ 589, 10 },
		{ 586, 15 },
		{ 561, 78 },
		{ 561, 94 },
		{ 565, 96 },
		{ 578, 92 },
		{ 577, 97 },
		{ 566, 101 },
		{ 581, 104 },
		{ 588, 108 },
		{ 570, 114 },
		{ 577, 121 },
		{ 584, 126 },
		{ 569, 132 },
		{ 576, 138 },
		{ 588, 146 },
		{ 570, 154 },
		{ 579, 160 },
		{ 585, 172 },
	},
})

--!strict
-- Shapes of the walked passes of the open world (S1 prototype, Data/WorldLayout), read by Logic/PassTerrain. The
-- corridor itself (its points, its floor half-width) is the way in Data/WorldWays; this file says how the ground
-- along it looks: the floor height at every way point, the rock walls, the mountains behind them, where the walls
-- grow out of the neighbour maps' ground, the hollow, the narrowings and boulders, the invisible walls, the canyons
-- it cuts through a region's free edge (Logic/MapRim) and the strip between the maps that only the pass writes.
-- World studs (x east, z south, y up). Positions along the way are { segment, t }: segment i runs from way point i
-- to i + 1, t = 0..1 along it, so refining a way's points keeps the features near their segment.
--
-- Wolf Gorge (Wilczy Wąwóz, PLAN §2 pass 1): from the city's north-west gate (Brama Wąwozu) down into the dip under
-- the upper town, then a grey cut through the city's northern ridge (Data/Town ridge plateau, y 55), over a low
-- saddle by the hollow and down into Duskwood's new south canyon. Five bends (no straight view through), one
-- hollow for a future monster group (PLAN §11), two narrowings with boulders (PLAN §3).
-- S2: Spalony Bród (Duskwood -> Ashen) and Popielne Schody (Ashen -> Frostpeak) join two region maps: both ends are
-- canyons through the regions' rims, the strip between the squares runs along x or z (Logic/PassGap).

export type At = { number } -- { segment index, t 0..1 }

-- How the ground of a pass looks (terrain material names, all in Logic/PassTerrain.MATERIALS and in the neighbour
-- maps' material lists): the floor and its patches, the bare rock of steep faces and boulders, the scree of middling
-- slopes and the gentle ground over the walls.
export type Look = { floor: string, patch: string, rock: string, scree: string, top: string }

export type Zone = {
	at: At,
	flat: number,
	ease: number,
	look: Look,
	trail: { material: string, half: number }?,
	bed: string?,
	bank: string?,
	bankWidth: number?,
}

export type Pass = {
	way: string, -- Data/WorldWays id
	seed: number,
	floor: { number }, -- floor y at every way point (the first three follow the city's ground: no wall there yet)
	dish: number, -- the floor rises this much from the middle to its edge
	-- the rock walls: `h` (+- vary, noise along the way over `scale` studs) over `width` studs past the floor's edge
	cliff: { width: number, h: number, vary: number, scale: number },
	-- behind the walls the rock keeps climbing: `rise` per stud up to `max`, ridge noise `amp` over `scale` studs
	mountains: { rise: number, max: number, amp: number, scale: number },
	-- the pass replaces the neighbour maps' ground out to `core` studs past its walls and fades back over `fade`
	reach: { core: number, fade: number },
	enter: { At }, -- the pass grows out of the first map's ground between these two positions (0 -> 1)
	leave: { At }, -- ... and sinks back into the last map's ground between these two (1 -> 0)
	-- the floor widens to `half` over +- len studs; R12 `flat`: it stays that wide `flat` studs either side of `at`
	-- first (the Giants' Statues' summit plateau)
	hollows: { { at: At, half: number, len: number, flat: number? } },
	narrows: { { at: At, half: number, len: number } }, -- the floor narrows to `half` over +- len studs
	-- rock humps on the floor: `off` studs right (+) or left (-) of the way, radius `r`, `h` studs high
	boulders: { { at: At, off: number, r: number, h: number } },
	-- invisible walls `gap` studs past the floor's edge, from `from` to `to` (World/PassWriter)
	walls: { from: At, to: At, gap: number },
	-- canyons through a region's free edge (Logic/MapRim): the way's points from `land` (on the region's land) to
	-- `out` (in its rim or past it), either direction, floor `half`; keep every point within the map's square less
	-- `half` (the land's square, RegionTerrain HALF, must not grow)
	canyons: { [string]: { land: number, out: number, half: number } },
	-- the strip between the maps' terrains that only the pass writes (World/PassWriter): its range along the seam (x
	-- for a pass between maps north and south of each other, z for east and west); across, it runs between the
	-- maps' written squares (Logic/PassGap). nil: lands fill the gap (Data/Lands, owner 2026-12-17: the Wolf Gorge's
	-- strip is Podgórze's meadow now)
	gap: { lo: number, hi: number }?,
	look: Look?, -- default: grey rock, brown ground, grass over the walls (Wolf Gorge)
	-- a second look the ground turns into between the fractions `from` and `to` of the way's length (dithered)
	turn: { look: Look, from: number, to: number }?,
	-- 2026-12-25: a stretch of the pass with a ground of its own (the Burnt Ford's valley): `look` within `flat` studs either
	-- side of `at`, dithered out over `ease` more; `trail` a worn road down the middle, `half` studs each side; the river's
	-- `bed` and a strip of `bank` (`bankWidth` studs) along its water
	zones: { Zone }?,
	-- the floor climbs in treads and short risers between two positions: `step` studs per stair (rounded so the
	-- stairs meet the floor at both ends), the riser takes `riser` of each stair's length (keep 1.9 x grade / riser
	-- under tan 35 degrees)
	stairs: { { from: At, to: At, step: number, riser: number } }?,
	-- a shallow river across the floor: a polyline { x, z } in world studs (out of one wall, into the other), its
	-- half-width, the water `below` studs under the floor where it crosses the way and `depth` studs over its bed
	river: { pts: { { number } }, half: number, below: number, depth: number }?,
	-- the burnt remains of a timber bridge beside the ford (World/PassWriter): `off` studs right of the way at the
	-- river's crossing, `width` studs between the two rows of posts
	ford: { off: number, width: number }?,
	-- S5: a rope-and-plank bridge over the river's chasm (World/PassWriter, PassTerrain.props) between two positions
	-- on one straight piece of the way: the deck `half` studs wide each side, sagging `sag` studs in the middle, posts
	-- with two rope rails and invisible rails outside them, a stone pier at each end
	bridge: { from: At, to: At, half: number, sag: number }?,
	-- S5: the ground past the floor's edge on one side (`side` 1 right of the direction of travel, -1 left) runs flat
	-- for a lip of `lip` studs, then drops `drop` studs (a ledge over a precipice; the invisible wall stands on the
	-- lip), between two positions, eased in and out over 30 studs
	ledges: { { from: At, to: At, side: number, drop: number, lip: number } }?,
	-- S5: giant cairns on the floor's edge: `off` studs right (+) or left (-) of the way, `h` studs tall
	cairns: { { at: At, off: number, h: number } }?,
	-- R12: the floor held level at `y` from `lo` to `hi` studs along the way from `at` (negative: before it), eased
	-- back into the points' floor over `ease` studs either side (the Giants' Statues' summit plateau, Data/WorldModels)
	levels: { { at: At, lo: number, hi: number, y: number, ease: number } }?,
	-- S5: a mountain hut (the Schronisko) `off` studs right (+) or left (-) of the way, its door facing it
	hut: { at: At, off: number }?,
}

local passes: { [string]: Pass } = {
	wilczy_wawoz = {
		way = "wilczy_wawoz",
		seed = 101,
		-- owner 2026-12-17 (Szepczące Łąki round the city): the pass shapes only Duskwood's side now. From the gate
		-- the way runs in the city's own cutting (Logic/TownWays, the way's seamY) through the low northern ridge, then
		-- over Podgórze (Data/Lands foothills, its road 1) to the canyon in Duskwood's rim; the overlay takes the ground
		-- from Duskwood's south edge (z -976, past point 11) on, down to Duskwood's forest floor (points 12-15, its
		-- ground in the new canyon, tests/passterrain.spec). The floor heights of points 1-11 are the cutting's and the
		-- land's road's, kept for the profile.
		floor = { 14, 14, 14, 5, 6, 9, 12, 12.6, 12.6, 12.6, 13, 11.5, 11, 12, 6 },
		dish = 1.2,
		cliff = { width = 12, h = 62, vary = 14, scale = 150 },
		mountains = { rise = 0.45, max = 40, amp = 12, scale = 110 },
		reach = { core = 60, fade = 50 },
		enter = { { 11, 0 }, { 11, 0.5 } },
		leave = { { 13, 0 }, { 14, 0 } },
		-- (the hollow, the narrowings and their boulders lay between the squares and went with the strip)
		hollows = {},
		narrows = {},
		boulders = {},
		-- from Duskwood's south edge to its rim, where the new canyon's own walls (Logic/MapRim) take over
		walls = { from = { 11, 0.5 }, to = { 13, 0.33 }, gap = 10 },
		canyons = { duskwood = { land = 15, out = 12, half = 16 } },
	},
	-- Spalony Bród (PLAN §2 pass 4, lvl 45, the main road): from the Duskwood road to the old Ashen arch (its point
	-- 1, Data/Areas/duskwood) east through a new canyon in Duskwood's east rim, down a burnt canyon over the gap between
	-- the squares (world x 576..724) to a hollow where the road fords a shallow river beside the charred posts of a
	-- burnt timber bridge, then south-east into Ashen's old slot canyon (the Duskwood portal's, Data/Terrain/ashen) and
	-- out onto the Ashen road. Three bends, the hollow for a future monster group, the slot narrowing at the end.
	spalony_brod = {
		way = "spalony_brod",
		seed = 104,
		-- point 1 is on Duskwood's road (its ground), 2 at its canyon's mouth, 15-16 on Ashen's road in the slot's mouth
		floor = { 7.4, 8.2, 9, 8, 7, 5.5, 3.8, 4.5, 5, 5.2, 5.1, 4.8, 4.8, 5, 3.2, 2.9 },
		dish = 1.2,
		cliff = { width = 12, h = 58, vary = 14, scale = 140 },
		mountains = { rise = 0.45, max = 40, amp = 12, scale = 110 },
		reach = { core = 60, fade = 50 },
		enter = { { 2, 0 }, { 3, 0.6 } },
		-- 2026-12-17 (one world): faded out in the slot (was 14.4..15.6), so Ashen's respawn and road 90 studs on keep
		-- their own ground
		leave = { { 14, 0.1 }, { 14, 0.9 } },
		-- 2026-12-17: wider and longer for the burnt bridge's model beside the ford (Data/WorldModels burnt_ford: its
		-- axis 28 studs left of the road, its abutments 34..50 studs up and down the way); 2026-12-25: and again with the
		-- model's `scale` 1.3 (was 44 over 100)
		hollows = { { at = { 7, 0 }, half = 59, len = 152 } },
		narrows = {
			{ at = { 4, 0.5 }, half = 12, len = 30 },
			{ at = { 11, 0.5 }, half = 11, len = 50 },
			{ at = { 13, 0.5 }, half = 11, len = 50 },
		},
		boulders = {
			{ at = { 5, 0.4 }, off = 12, r = 9, h = 8 },
			{ at = { 9, 0.5 }, off = -11, r = 9, h = 7 },
		},
		-- from the canyon's mouth in Duskwood's rim to the slot, where Ashen's rim walls take over
		walls = { from = { 3, 0.6 }, to = { 14, 0.3 }, gap = 10 },
		canyons = {
			duskwood = { land = 2, out = 4, half = 16 },
			ashen = { land = 15, out = 9, half = 12 },
		},
		-- the strip between Duskwood's written square (to x 652, Logic/WorldSeam split) and Ashen's (from 660)
		gap = { lo = -2700, hi = -1952 },
		look = { floor = "Ground", patch = "Mud", rock = "Slate", scree = "Ground", top = "LeafyGrass" },
		turn = {
			look = { floor = "Ground", patch = "Basalt", rock = "Basalt", scree = "Slate", top = "Ground" },
			from = 0.45,
			to = 0.75,
		},
		-- 2026-12-25 (a frame of the game: model, ground and air one orange-brown): the ford's valley under pale grey ash
		-- between black rock, the old road worn through it, river gravel along the water over dark stones
		zones = {
			{
				at = { 7, 0 },
				flat = 105,
				ease = 50,
				look = { floor = "Asphalt", patch = "Slate", rock = "Basalt", scree = "Basalt", top = "Slate" },
				trail = { material = "Ground", half = 7 },
				bed = "Basalt",
				bank = "Salt",
				bankWidth = 7,
			},
		},
		-- across the hollow at point 7, out of the north-east wall into the south-west one (2026-12-25: with the model's
		-- scale wider, was 7, and longer)
		river = { pts = { { 704, -2359 }, { 671, -2304 }, { 631, -2257 } }, half = 9, below = 0.4, depth = 2.6 },
		ford = { off = 11, width = 6 },
	},
	-- Popielne Schody (PLAN §2 pass 6, lvl 70, the main road): from Ashen's mine road north through a canyon in the
	-- rim behind the warcamp, then four switchbacks climbing the volcano's flank in treads and risers (ash below,
	-- turning to snow towards the top), over a snowy shoulder above the gap between the squares (world z
	-- -3260..-3076) and down a stair to Frostpeak's south land by the Ice Watch. Narrow ledges on two legs, a landing
	-- on the top hairpin for a future monster group. Frostpeak's old Ashen arch is on its west side, out of reach of
	-- Ashen's square (x 724..), so the pass comes down by the Ice Watch's road instead.
	popielne_schody = {
		way = "popielne_schody",
		seed = 106,
		floor = { 2.7, 2.6, 4, 14, 20, 40, 44, 63, 65, 64, 61, 54, 48, 41, 34, 40 },
		dish = 1,
		cliff = { width = 12, h = 56, vary = 12, scale = 120 },
		mountains = { rise = 0.5, max = 50, amp = 14, scale = 120 },
		reach = { core = 60, fade = 50 },
		enter = { { 2, 0 }, { 3, 0.5 } },
		leave = { { 14, 0.5 }, { 15, 0.6 } },
		hollows = { { at = { 8, 0.5 }, half = 20, len = 35 } },
		narrows = {
			{ at = { 5, 0.5 }, half = 10, len = 45 },
			{ at = { 10, 0.5 }, half = 10, len = 45 },
		},
		boulders = {},
		walls = { from = { 3, 0.5 }, to = { 14, 0.4 }, gap = 8 },
		canyons = {
			ashen = { land = 2, out = 5, half = 12 },
			frostpeak = { land = 15, out = 13, half = 12 },
		},
		-- the strip between Frostpeak's written square (to z -3196) and Ashen's (from -3140)
		gap = { lo = 1080, hi = 1592 },
		look = { floor = "Basalt", patch = "Slate", rock = "Basalt", scree = "Slate", top = "Basalt" },
		turn = {
			look = { floor = "Snow", patch = "Rock", rock = "Slate", scree = "Snow", top = "Snow" },
			from = 0.35,
			to = 0.6,
		},
		stairs = {
			{ from = { 3, 0 }, to = { 8, 0 }, step = 3, riser = 0.5 },
			{ from = { 11, 0 }, to = { 15, 0 }, step = 3, riser = 0.5 },
		},
	},
	-- Wiszący Most (PLAN §1 pass 5, lvl 45, a side road; §12: a harder shortcut): from Duskwood's main road under the
	-- Crypt across the Blood Cliffs plateau, up a slate canyon through the east rim to a rope-and-plank bridge over a
	-- chasm 50 studs deep (a thin stream at its bottom) in the gap between the squares, then down a basalt canyon
	-- through Ashen's west rim (falling rocks) past the Hot Spring onto the caravan trail. Two narrowings with boulders.
	wiszacy_most = {
		way = "wiszacy_most",
		seed = 151,
		-- points 1-3 on Duskwood's ground (the road in the cliff cut, the plateau), 11-13 on Ashen's ash plain
		floor = { 13.7, 21.6, 21, 28, 37, 45, 45.5, 45, 38, 24, 4.5, 4.7, 3.7 },
		dish = 1,
		cliff = { width = 12, h = 56, vary = 12, scale = 130 },
		mountains = { rise = 0.45, max = 40, amp = 12, scale = 110 },
		reach = { core = 60, fade = 50 },
		enter = { { 2, 0.2 }, { 3, 0.4 } },
		leave = { { 10, 0.5 }, { 11, 0.6 } },
		hollows = {
			{ at = { 5, 0.2 }, half = 22, len = 35 },
			-- 2026-12-23: the canyon opens round the chasm: level terraces before both ends of the bridge (the Hanging
			-- Bridge's towers and toll hut, Data/WorldModels hanging_bridge)
			{ at = { 7, 0 }, half = 44, len = 34, flat = 58 },
		},
		narrows = {
			{ at = { 4, 0.4 }, half = 9, len = 30 },
			{ at = { 9, 0.5 }, half = 9, len = 35 },
		},
		boulders = {
			{ at = { 4, 0.4 }, off = 10, r = 7, h = 7 },
			{ at = { 9, 0.5 }, off = -10, r = 7, h = 8 },
		},
		walls = { from = { 3, 0.4 }, to = { 10, 0.5 }, gap = 8 },
		canyons = {
			duskwood = { land = 3, out = 5, half = 12 },
			ashen = { land = 11, out = 9, half = 12 },
		},
		-- the strip between Duskwood's written square (to x 650) and Ashen's (from 660), south of Spalony Bród's
		gap = { lo = -1952, hi = -1500 },
		look = { floor = "Ground", patch = "Mud", rock = "Slate", scree = "Ground", top = "LeafyGrass" },
		turn = {
			look = { floor = "Ground", patch = "Basalt", rock = "Basalt", scree = "Slate", top = "Basalt" },
			from = 0.5,
			to = 0.7,
		},
		-- the chasm: a thin stream 48 studs under the bridge, running north and south along the gap
		river = { pts = { { 660, -1900 }, { 650, -1744 }, { 642, -1590 } }, half = 10, below = 48, depth = 2 },
		-- 62 studs from rim to rim, 14 wide
		bridge = { from = { 6, 0.564 }, to = { 7, 0.436 }, half = 7, sag = 3.6 },
	},
	-- Szlak Olbrzymów (PLAN §1 pass 7, lvl 75; §12): a narrow path from the Cultist Village road north past the
	-- serpents' pond, up a canyon through Duskwood's north rim, then a stair carved in the rock and a ledge over a
	-- 40-stud drop to the Schronisko (a mountain hut in a hollow on the top, in the gap between the squares), down
	-- a canyon through Frostpeak's south rim (falling rocks on the climb and the descent) to the Harpy Rocks. Giant
	-- cairns mark the path; the ground turns from Duskwood's slate to snow.
	szlak_olbrzymow = {
		way = "szlak_olbrzymow",
		seed = 157,
		-- points 1-6 on Duskwood's forest floor, 15-19 on Frostpeak's ground by the Harpy Tarn; the top at the Giants'
		-- Statues (11)
		-- R12: 10 at the model's carved stair's foot (2026-12-23: the model 1.42 times the size), 12 past its summit
		-- plateau (74 -> 78: the descent eases out of the plateau's level under 35 degrees)
		floor = { 4.3, 4.1, 3.3, 4.4, 6, 8, 24, 40, 56, 69.2, 80, 78, 57, 29, 3.4, 3.3, 4, 1.5, 3.4 },
		dish = 1,
		cliff = { width = 12, h = 58, vary = 12, scale = 120 },
		mountains = { rise = 0.5, max = 50, amp = 14, scale = 120 },
		reach = { core = 60, fade = 50 },
		enter = { { 5, 0.3 }, { 6, 0.3 } },
		leave = { { 14, 0.5 }, { 15, 0.5 } },
		-- R12: the Giants' Statues (Data/WorldModels giant_statues, the model's origin at point 11, +y along the way):
		-- the hollow as wide as its summit plate (x -65..65 of the art) from its forecourt (y -38) past the Schronisko (y 78), the
		-- floor level with the plate's top (80) from the cleft (y -48) to the hut, easing down the model's stair before
		-- it and into the descent after it
		hollows = { { at = { 11, 0.27 }, half = 102, len = 20, flat = 82 } },
		levels = { { at = { 11, 0 }, lo = -68, hi = 105, y = 80, ease = 32 } },
		narrows = {},
		boulders = {},
		walls = { from = { 6, 0.3 }, to = { 14, 0.5 }, gap = 6 },
		canyons = {
			duskwood = { land = 6, out = 8, half = 8 },
			frostpeak = { land = 15, out = 13, half = 8 },
		},
		-- the strip between Frostpeak's written square (to z -3196) and Duskwood's (from -2992)
		gap = { lo = -288, hi = 320 },
		look = { floor = "Ground", patch = "Rock", rock = "Slate", scree = "Ground", top = "Ground" },
		turn = {
			look = { floor = "Snow", patch = "Rock", rock = "Rock", scree = "Snow", top = "Snow" },
			from = 0.4,
			to = 0.6,
		},
		stairs = { { from = { 7, 0 }, to = { 10, 0 }, step = 2.5, riser = 0.6 } },
		-- R12: ending before the model's stair (point 10: the stair's cheeks and crags past it)
		ledges = { { from = { 8, 0.12 }, to = { 9, 0.8 }, side = 1, drop = 40, lip = 7 } },
		-- at the walls' foot, clear of the walk (the ledge's side keeps none); R12: the top's cairn left to the Giants'
		-- Statues' own seven
		cairns = {
			{ at = { 6, 0.6 }, off = 11, h = 12 },
			{ at = { 9, 0.4 }, off = -11, h = 14 },
			{ at = { 13, 0.4 }, off = -11, h = 13 },
			{ at = { 14, 0.35 }, off = 11, h = 12 },
		},
		-- R12: past the Giants' Statues' summit plate (y 66..78 of the model, beside its western pines)
		hut = { at = { 11, 0.969 }, off = -21 },
	},
}

return table.freeze(passes)

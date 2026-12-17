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
	hollows: { { at: At, half: number, len: number } }, -- the floor widens to `half` over +- len studs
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
	-- maps' written squares (Logic/PassGap)
	gap: { lo: number, hi: number },
	look: Look?, -- default: grey rock, brown ground, grass over the walls (Wolf Gorge)
	-- a second look the ground turns into between the fractions `from` and `to` of the way's length (dithered)
	turn: { look: Look, from: number, to: number }?,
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
}

local passes: { [string]: Pass } = {
	wilczy_wawoz = {
		way = "wilczy_wawoz",
		seed = 101,
		-- way points 1-3: the gate, the bridge's road and the dip under the upper town (the city's own ground there);
		-- then up to the saddle by the hollow (point 8) and down to Duskwood's forest floor (points 11-14, its
		-- ground in the new canyon, tests/passterrain.spec)
		floor = { 14, 14, 5, 6, 9, 12, 15, 18, 16, 13, 11.5, 11, 12, 6 },
		dish = 1.2,
		cliff = { width = 12, h = 62, vary = 14, scale = 150 },
		mountains = { rise = 0.45, max = 40, amp = 12, scale = 110 },
		reach = { core = 60, fade = 50 },
		enter = { { 3, 0 }, { 4, 0 } },
		leave = { { 12, 0 }, { 13, 0 } },
		hollows = { { at = { 7, 0.85 }, half = 40, len = 70 } },
		narrows = { { at = { 6, 0.55 }, half = 12, len = 40 }, { at = { 9, 0.6 }, half = 12, len = 40 } },
		boulders = {
			{ at = { 6, 0.55 }, off = 16, r = 12, h = 11 },
			{ at = { 6, 0.75 }, off = -17, r = 10, h = 8 },
			{ at = { 9, 0.6 }, off = -16, r = 12, h = 12 },
			{ at = { 9, 0.4 }, off = 15, r = 10, h = 8 },
		},
		-- from inside the city's square (its north edge z -600 has a gap there, World/PassWriter) to Duskwood's rim,
		-- where the new canyon's own walls (Logic/MapRim) take over
		walls = { from = { 5, 0.65 }, to = { 12, 0.33 }, gap = 10 },
		canyons = { duskwood = { land = 14, out = 11, half = 16 } },
		-- past the gorge's western mountains to well short of the Meadows' terrain (proto x 536+)
		gap = { lo = -840, hi = 448 },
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
		leave = { { 14, 0.4 }, { 15, 0.6 } },
		hollows = { { at = { 7, 0 }, half = 34, len = 60 } },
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
		-- across the hollow at point 7, out of the north-east wall into the south-west one
		river = { pts = { { 694, -2342 }, { 671, -2304 }, { 642, -2270 } }, half = 7, below = 0.4, depth = 2.2 },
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
}

return table.freeze(passes)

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

export type At = { number } -- { segment index, t 0..1 }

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
	-- canyons through a region's free edge (Logic/MapRim): the way's points from `from` to the last one, land first
	canyons: { [string]: { from: number, half: number } },
	-- the strip between the maps' terrains that only the pass writes (World/PassWriter): its x range; its z range
	-- is the gap between the maps' written squares (Logic/PassGap)
	gap: { x0: number, x1: number },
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
		canyons = { duskwood = { from = 11, half = 16 } },
		-- past the gorge's western mountains to well short of the Meadows' terrain (proto x 536+)
		gap = { x0 = -840, x1 = 448 },
	},
}

return table.freeze(passes)

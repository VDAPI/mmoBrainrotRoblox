--!strict
-- Walked ways of the open world (S1 prototype, Data/WorldLayout): the corridor of every way in WORLD studs, from the
-- city gate to the region's land. Shared by the terrain (the way's floor and walls), the region watcher (a point on a
-- way belongs to the nearer end, with hysteresis), the light/music blend (progress along the way) and the tests.
-- The terrain owners refine the points; keep the first point at the city gate and the last one inside the region.

export type Way = {
	id: string,
	from: string, -- map at the first point
	to: string, -- map at the last point
	pts: { { number } }, -- polyline { x, z } in world studs
	half: number, -- half-width of the walkable floor (studs)
	blend: { number }, -- { a, b }: the light and music blend from `from` to `to` between these fractions of the length
	-- height (y; the maps' offsets have y 0) of the way's floor where it crosses from one map's square into the next:
	-- both terrains meet it there (the city's cutting, Logic/TownWays; the region's canyon or pass). nil = the terrain
	-- owner of the way handles the seam its own way
	seamY: number?,
}

local WorldWays: { Way } = {
	{
		-- city east gate (Brama Kupiecka, 467, 60): over the drawbridge, along the gate road and up a cutting through the
		-- city's outer hills to the square's edge (600, 48), then the Meadows' west canyon (map offset x 1608), cut
		-- through the rim in the prototype (Data/Terrain/meadows `variant`: local -1008, 48 .. -904, 0), to the timber
		-- gate (local -736, 0). Floor 30 wide (the canyon's); the floor meets at y 14 on the seam (Logic/WorldSeam).
		id = "city_meadows",
		from = "city",
		to = "meadows",
		pts = {
			{ 467, 60 },
			{ 473, 60 },
			{ 524, 41 },
			{ 577, 51 },
			{ 600, 48 },
			{ 630, 40 },
			{ 664, 20 },
			{ 704, 0 },
			{ 748, 3 },
			{ 808, -4 },
			{ 872, 0 },
		},
		half = 15,
		blend = { 0.15, 0.85 },
		seamY = 14,
	},
	{
		-- city north-west gate (Brama Wąwozu, -407, -288) -> Wolf Gorge -> Duskwood's new south canyon (map offset
		-- -400, -1952: its land's south edge near local z 810 = world -1142). Points 1-3 follow the city's road to the
		-- dip under the upper town, 4-10 the gorge (the city's square ends at z -600 on segment 6, the strip only the
		-- gorge writes runs from there to Duskwood's written square), 11-14 the canyon through Duskwood's rim; the last
		-- point stands on its forest floor. The shape of the ground: Data/Terrain/Passes, Logic/PassTerrain.
		id = "wilczy_wawoz",
		from = "city",
		to = "duskwood",
		pts = {
			{ -407, -288 },
			{ -466, -298 },
			{ -508, -332 },
			{ -528, -410 },
			{ -520, -500 },
			{ -566, -592 },
			{ -612, -680 },
			{ -596, -772 },
			{ -528, -850 },
			{ -498, -936 },
			{ -476, -1022 },
			{ -452, -1092 },
			{ -444, -1152 },
			{ -440, -1212 },
		},
		half = 16,
		-- from the gorge's mouth under the city's ridge to the canyon's mouth in Duskwood's rim
		blend = { 0.3, 0.88 },
	},
	{
		-- S2 stub (the passes agent owns the shape): Duskwood's east side -> Spalony Bród (a burnt ford over a canyon
		-- river) -> Ashen's west side. Duskwood x -1376..576, Ashen x 724..2676 (Data/WorldLayout); lvl 45.
		id = "spalony_brod",
		from = "duskwood",
		to = "ashen",
		pts = { { 380, -2000 }, { 576, -2000 }, { 650, -2000 }, { 724, -2000 }, { 900, -2000 } },
		half = 16,
		blend = { 0.3, 0.7 },
	},
	{
		-- S2 stub: Ashen's north side -> Popielne Schody (ash stairs climbing to the snow) -> Frostpeak's south side.
		-- Ashen z -3076..-1124, Frostpeak z -5244..-3260; lvl 70.
		id = "popielne_schody",
		from = "ashen",
		to = "frostpeak",
		pts = { { 1200, -2900 }, { 1200, -3076 }, { 1200, -3170 }, { 1200, -3260 }, { 1200, -3450 } },
		half = 16,
		blend = { 0.3, 0.7 },
	},
}

return WorldWays

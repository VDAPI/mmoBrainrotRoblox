--!strict
-- Walked ways of the open world (S1 prototype, Data/WorldLayout): the corridor of every way in WORLD studs, from the
-- first map (a city gate, or a region's land: S2) to the last map's land. Shared by the terrain (the way's floor and
-- walls), the region watcher (a point on a way belongs to the nearer end, with hysteresis), the light/music blend
-- (progress along the way) and the tests.
-- The terrain owners refine the points; keep the first point at the city gate (or on the first region's land) and the
-- last one inside the last region's land.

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
	-- the level the way is meant for (PLAN.md §1: the pass's threshold; the map M's "od N" and the soft warning)
	minLevel: number,
	-- S4 (Szepczące Łąki round the city): the way ends on this land of the `to` map (Data/Lands), not in the map's
	-- own square. Such a way runs inside squares only (the city's, the land's): no pass, no strip, no filler corridor
	land: string?,
}

local WorldWays: { Way } = {
	{
		-- city east gate (Brama Kupiecka, 467, 60): over the drawbridge, along the gate road and up a cutting through the
		-- city's outer hills to the square's edge (600, 48), then the Meadows' west canyon (map offset x 1608), cut
		-- through the rim in the prototype (Data/Terrain/meadows `variant`: local -1008, 48 .. -904, 0), to the timber
		-- gate (local -736, 0). Floor 30 wide (the canyon's); the floor meets at y 14 on the seam (Logic/WorldSeam).
		id = "city_meadows",
		minLevel = 1,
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
		minLevel = 20,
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
		-- S2: Duskwood's east side -> Spalony Bród (a burnt ford over a canyon river) -> Ashen's west side (Duskwood x
		-- -1376..576, Ashen x 724..2676, Data/WorldLayout; lvl 45). Point 1 stands on Duskwood's road to its old Ashen
		-- arch, 2-4 run through the new canyon in its east rim, 5-9 the burnt canyon over the gap with the ford at 7,
		-- 10-15 Ashen's old slot canyon (the Duskwood portal's), 16 Ashen's road on its land. The shape of the ground:
		-- Data/Terrain/Passes, Logic/PassTerrain.
		id = "spalony_brod",
		minLevel = 45,
		from = "duskwood",
		to = "ashen",
		pts = {
			{ 300, -2518 },
			{ 395, -2494 },
			{ 455, -2468 },
			{ 520, -2445 },
			{ 572, -2400 },
			{ 612, -2340 },
			{ 668, -2306 },
			{ 726, -2258 },
			{ 752, -2190 },
			{ 784, -2112 },
			{ 822, -2094 },
			{ 850, -2108 },
			{ 882, -2090 },
			{ 910, -2100 },
			{ 978, -2100 },
			{ 1030, -2100 },
		},
		half = 16,
		-- from Duskwood's canyon mouth to the slot's
		blend = { 0.12, 0.88 },
	},
	{
		-- S2: Ashen's north side -> Popielne Schody (ash stairs climbing to the snow) -> Frostpeak's south side (Ashen z
		-- -3076..-1124, Frostpeak z -5244..-3260; lvl 70). Point 1 stands on Ashen's mine road, 2-3 lead to the canyon
		-- through its north rim, 4-12 the four switchbacks (hairpins 4-5, 6-7, 8-9, 10-11), 13-15 the stair down into
		-- Frostpeak's south canyon, 16 its land by the Ice Watch's road.
		id = "popielne_schody",
		minLevel = 70,
		from = "ashen",
		to = "frostpeak",
		pts = {
			{ 1224, -2660 },
			{ 1270, -2770 },
			{ 1300, -2860 },
			{ 1420, -2905 },
			{ 1430, -2965 },
			{ 1260, -2985 },
			{ 1250, -3045 },
			{ 1420, -3065 },
			{ 1430, -3125 },
			{ 1260, -3145 },
			{ 1250, -3205 },
			{ 1400, -3235 },
			{ 1420, -3300 },
			{ 1400, -3380 },
			{ 1380, -3460 },
			{ 1340, -3570 },
		},
		half = 12,
		blend = { 0.15, 0.85 },
	},
	-- S4 (owner: the Meadows round the city like map v4): the city's west and south gates open onto Mill Vale, the
	-- Meadows' land south of the city (Data/Lands, Data/Lands/millvale). Each way is the city's side only: from the
	-- gate through a cutting in the outer hills (Logic/TownWays) to the seam at z 600, crossed straight south at the
	-- seam height; the land's roads run on from there (Logic/LandTerrain blends the city's edge into them).
	{
		-- Brama Wilcza (W gate, -458, 44): over the drawbridge and west along the gate road between the fields, south
		-- past their west edge (x -558) down the outer hills, crossing the seam at x -466 (the Wolf Road on)
		id = "brama_wilcza",
		minLevel = 1,
		from = "city",
		to = "meadows",
		land = "millvale",
		pts = {
			{ -458, 44 },
			{ -490, 54 },
			{ -514, 64 },
			{ -566, 62 },
			{ -576, 100 },
			{ -566, 140 },
			{ -548, 200 },
			{ -546, 300 },
			{ -540, 400 },
			{ -520, 480 },
			{ -490, 540 },
			{ -470, 580 },
			{ -466, 600 },
			{ -466, 648 },
		},
		half = 10,
		blend = { 0.85, 0.98 },
		seamY = 10,
	},
	{
		-- Brama Młyńska (S gate, -62, 458): over the drawbridge and down the gate road, through the outer hills to the
		-- seam at x -100 (the Mill Road on, west of the river: it never crosses it before the village)
		id = "brama_mlynska",
		minLevel = 1,
		from = "city",
		to = "meadows",
		land = "millvale",
		pts = {
			{ -62, 458 },
			{ -64, 518 },
			{ -88, 564 },
			{ -100, 600 },
			{ -100, 648 },
		},
		half = 10,
		blend = { 0.6, 0.95 },
		seamY = 10,
	},
}

return WorldWays

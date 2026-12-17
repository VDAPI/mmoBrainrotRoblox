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
	{
		-- S5: Duskwood's Blood Cliffs -> Wiszący Most (a rope-and-plank bridge over a deep chasm, next to Grobowiec
		-- Morvane) -> Ashen's west side (lvl 45, the side road; PLAN §1 pass 5, §12: the shortcut is harder). Point 1
		-- stands on Duskwood's main road below the Crypt (Data/Areas/duskwood, local 660, -6), 2-3 cross the plateau south
		-- of the Crypt, 3-5 the new canyon through its east rim, 6-8 the bridge (one straight line, the chasm runs north
		-- and south under point 7 in the gap between the squares), 9-11 a canyon down through Ashen's west rim past the
		-- Hot Spring, 12-13 onto Ashen's caravan trail. The shape of the ground: Data/Terrain/Passes.
		id = "wiszacy_most",
		minLevel = 45,
		from = "duskwood",
		to = "ashen",
		pts = {
			{ 260, -1958 },
			{ 290, -1892 },
			{ 320, -1822 },
			{ 390, -1790 },
			{ 470, -1740 },
			{ 580, -1758 },
			{ 650, -1744 },
			{ 720, -1730 },
			{ 820, -1705 },
			{ 900, -1722 },
			{ 960, -1690 },
			{ 1060, -1680 },
			{ 1165, -1690 },
		},
		half = 12,
		-- from Duskwood's canyon mouth to Ashen's
		blend = { 0.2, 0.82 },
	},
	{
		-- S5: Duskwood's north side -> Szlak Olbrzymów (a narrow high path over giant cairns, past the Schronisko hut on
		-- the top) -> Frostpeak's Harpy Rocks (lvl 75; PLAN §1 pass 7, §12). Point 1 stands on the Cultist Village road
		-- (the side road from the Witch Marsh's main road), 2-6 run north past the serpents' pond between the Black
		-- Tooth and the village, 6-8 a canyon up through Duskwood's north rim, 8-11 a carved stair and a ledge over a
		-- drop up to the hut (point 11, the top, in the gap between the squares), 12-15 down a canyon through
		-- Frostpeak's south rim, 16-19 west of the Harpy Tarn to the end of the harpy trail.
		id = "szlak_olbrzymow",
		minLevel = 75,
		from = "duskwood",
		to = "frostpeak",
		pts = {
			{ 46, -2282 },
			{ 10, -2372 },
			{ -8, -2472 },
			{ -8, -2572 },
			{ 20, -2672 },
			{ 70, -2742 },
			{ 80, -2832 },
			{ 70, -2912 },
			{ 40, -3000 },
			{ -10, -3060 },
			{ -30, -3130 },
			{ -60, -3200 },
			{ -70, -3290 },
			{ -80, -3372 },
			{ -90, -3432 },
			{ -80, -3532 },
			{ -50, -3632 },
			{ 0, -3732 },
			{ 40, -3782 },
		},
		half = 8,
		blend = { 0.3, 0.8 },
	},
}

return WorldWays

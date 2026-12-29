--!strict
-- Walked ways of the open world (S1 prototype, Data/WorldLayout): the corridor of every way in WORLD studs, from the
-- first map (a city gate, or a region's land: S2) to the last map's land. Shared by the terrain (the way's floor and
-- walls), the region watcher (a point on a way belongs to the nearer end, with hysteresis), the light/music blend
-- (progress along the way) and the tests.
-- The terrain owners refine the points; keep the first point at the city gate (or on the first region's land) and the
-- last one inside the last region's land.

-- 2026-12-25: a place on a way with air of its own (the Burnt Ford's cool ash between two orange lands): full between the
-- fractions `full` of the way's length, eased in from `from` and out by `to`, over the ways' blend (Logic/LightBlend.air).
-- `reach`: this many studs off the way it still holds (the bridge and the valley's sides), then fades to the map's look at
-- `reach` + 30. The rest are Data/Maps' and Data/MapLooks' numbers; one left out keeps the blend's.
export type Air = {
	from: number,
	full: { number },
	to: number,
	reach: number,
	ambient: string?,
	outdoorAmbient: string?,
	fogColor: string?,
	fogEnd: number?,
	sun: string?,
	density: number?,
	haze: number?,
	glare: number?,
	airColor: string?,
	decay: string?,
	tint: string?,
	saturation: number?,
	cloudColor: string?,
}

export type Way = {
	id: string,
	from: string, -- map at the first point
	to: string, -- map at the last point
	pts: { { number } }, -- polyline { x, z } in world studs
	half: number, -- half-width of the walkable floor (studs)
	blend: { number }, -- { a, b }: the light and music blend from `from` to `to` between these fractions of the length
	air: Air?,
	-- height (y; the maps' offsets have y 0) of the way's floor where it crosses from one map's square into the next:
	-- both terrains meet it there (the city's cutting, Logic/TownWays; the region's canyon or pass). nil = the terrain
	-- owner of the way handles the seam its own way
	seamY: number?,
	-- the level the way is meant for (PLAN.md §1: the pass's threshold; the map M's "od N" and the soft warning)
	minLevel: number,
	-- S5 tunnels (Data/Terrain/Tunnels, Logic/TunnelWay): part of the way runs under the rock; the filler mountains
	-- grow over it (Logic/WorldFiller leaves it no open corridor) and World/TunnelWriter carves it
	tunnel: boolean?,
	-- S5 (PLAN §12: the shortcuts are harder): a side road off the main roads (the mountain shortcuts, the tunnels).
	-- Go-to (Logic/MapRoute) weighs its walk SHORTCUT_COST times, so it keeps to the main roads
	shortcut: boolean?,
	-- S4 (Szepczące Łąki round the city): the way ends on this land of the `to` map (Data/Lands), not in the map's
	-- own square. Such a way runs inside squares only (the city's, the land's): no pass, no strip, no filler corridor
	land: string?,
	road: number?, -- the width of the road painted along the city's cutting (Logic/TownWays.ROAD_W when nil)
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
			-- (miasto R21) on the drawbridge's axis, 16 past its middle (20 would take the road into the hay strip and the
			-- watch's cart), like the city plan's road
			{ 495.9, 57.6 },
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
		-- dip under the upper town, 4-6 the cut through the city's northern ridge (the city's square ends at z -600 on
		-- segment 6), 6-10 Podgórze's road over the meadow (owner 2026-12-17: the land Data/Lands foothills, no gorge
		-- strip there any more), 10-14 the canyon through Duskwood's rim; the last point stands on its forest floor.
		-- The shape of the ground: Data/Terrain/Passes, Logic/PassTerrain (Duskwood), Logic/TownWays (the city), Data/Lands/foothills.
		id = "wilczy_wawoz",
		minLevel = 20,
		from = "city",
		to = "duskwood",
		pts = {
			{ -407, -288 },
			{ -437.3, -301 }, -- (miasto R21) on the drawbridge's axis
			{ -466, -298 },
			{ -508, -332 },
			{ -528, -410 },
			{ -520, -500 },
			{ -566, -592 },
			{ -560, -680 },
			{ -540, -770 },
			{ -514, -850 },
			{ -498, -936 },
			{ -476, -1022 },
			{ -452, -1092 },
			{ -444, -1152 },
			{ -440, -1212 },
		},
		half = 16,
		-- from the gorge's mouth under the city's ridge to the canyon's mouth in Duskwood's rim
		blend = { 0.3, 0.88 },
		-- owner 2026-12-17: the city's cutting (Logic/TownWays) through the low ridge to Podgórze's road
		seamY = 12.6,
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
		-- 2026-12-25 (a frame of the game: the ford lost in the fog): the sky changes, in the fog peak, in the canyon
		-- before the Burnt Ford (progress 0.47), which stands in Ashen's own clear air
		blend = { 0.1, 0.46 },
		-- 2026-12-25 (the next frame: the ford's model, ground and air one orange-brown): the river's cool air in its valley,
		-- thinner and grey, the low sun paler; Ashen's dust comes back in the slot canyon
		air = {
			-- 2026-12-26 (was 0.34: density 0.49 where the bridge first shows, 125 studs before the ford; now 0.39, and 0.29
			-- instead of 0.39 at 100): right after the fog peak at 0.28, which still hides the sky's change
			from = 0.3,
			full = { 0.4, 0.57 },
			to = 0.68,
			reach = 70,
			ambient = "#5C5E66",
			outdoorAmbient = "#878A92",
			fogColor = "#A3A5AA",
			fogEnd = 900,
			sun = "#FFDDBC",
			density = 0.2,
			haze = 0.6,
			glare = 0.3,
			airColor = "#A3A5AA",
			decay = "#5A5458",
			tint = "#F6F3F0",
			cloudColor = "#C9BDB4",
		},
	},
	{
		-- S2: Ashen's north side -> Popielne Schody (ash stairs climbing to the snow) -> Frostpeak's south side (Ashen z
		-- -3076..-1124, Frostpeak z -5244..-3260; lvl 85: 2026-12-29, its road comes out among the 85-100). Point 1 stands on Ashen's mine road, 2-3 lead to the canyon
		-- through its north rim, 4-12 the four switchbacks (hairpins 4-5, 6-7, 8-9, 10-11), 13-15 the stair down into
		-- Frostpeak's south canyon, 16 its land by the Ice Watch's road.
		id = "popielne_schody",
		minLevel = 85,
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
		shortcut = true,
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
		-- the top) -> Frostpeak's Harpy Rocks (PLAN §1 pass 7, §12). 2026-12-29: the main way into the
		-- Frost Peaks (lvl 70), it comes out in the Ice Wolves' Valley (70-76). Point 1 stands on the Cultist Village road
		-- (the side road from the Witch Marsh's main road), 2-6 run north past the serpents' pond between the Black
		-- Tooth and the village, 6-8 a canyon up through Duskwood's north rim, 8-11 a carved stair and a ledge over a
		-- drop up to the hut (point 11, the top, in the gap between the squares), 12-15 down a canyon through
		-- Frostpeak's south rim, 16-19 west of the Harpy Tarn to the end of the harpy trail.
		id = "szlak_olbrzymow",
		minLevel = 70,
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
			{ 42, -2990 },
			{ -2.4, -3038.72 }, -- 2026-12-23: 10 and 12 as far from 11 as the enlarged Statues' stair and plate reach
			{ -35, -3130 }, -- R12: on the line 10 -> 12 (the Giants' Statues stand straight along it, Data/WorldModels)
			{ -70.3, -3228.84 },
			{ -74, -3296 },
			{ -80, -3372 },
			{ -90, -3432 },
			{ -80, -3532 },
			{ -50, -3632 },
			{ 0, -3732 },
			{ 40, -3782 },
		},
		half = 8,
		-- 2026-12-25 (a frame of the game: the gorge unreadable in the dark): Frostpeak's bright air from the Giants'
		-- Statues (progress 0.57) on; the sky changes in the canyon below them
		blend = { 0.18, 0.55 },
	},
	{
		-- S5 (PLAN §1 pass 2, §12 shortcuts are harder): Ścieżka Przemytników, the smugglers' path from the Meadows' north-west
		-- corner through the rim to Duskwood's Troll Swamp (lvl 32). Points 1-6 a beaten path off the merchant road
		-- (Meadows local -560, 4) north past the farm to the cliff foot, 7 the mouth (Meadows local -716, -588), 7-18
		-- the tunnel under the rims of both maps (the smugglers' den at 10-11), 18 the mouth in Duskwood's south cliff
		-- (local 812, 862), 19-20 the swamp's dry east bank. The rock and its shape: Data/Terrain/Tunnels.
		id = "sciezka_przemytnikow",
		minLevel = 32, -- 2026-12-29: 20 before; it comes out in the Troll Swamp (32-44)
		from = "meadows",
		to = "duskwood",
		tunnel = true,
		shortcut = true,
		pts = {
			{ 1048, 4 },
			{ 1052, -110 },
			{ 1034, -240 },
			{ 992, -370 },
			{ 944, -480 },
			{ 908, -560 },
			{ 892, -588 },
			{ 858, -628 },
			{ 806, -668 },
			{ 744, -716 },
			{ 690, -762 },
			{ 646, -806 },
			{ 604, -860 },
			{ 560, -920 },
			{ 520, -980 },
			{ 470, -1030 },
			{ 432, -1066 },
			{ 412, -1090 },
			{ 404, -1116 },
			{ 392, -1160 },
		},
		half = 9,
		-- round the switch point (0.79, where the way leaves the Meadows' square for Duskwood's), deep in the rock
		-- where the dark of the tunnel hides the swap (Logic/TunnelWay.darkAt)
		blend = { 0.7, 0.87 },
	},
	{
		-- S5 (PLAN §1 pass 3): Stara Sztolnia, the old adit from the Meadows' diggings road to the Ashen Wastes' south
		-- dunes (lvl 45). Points 1-5 the road past the goblin camp up the old Duskwood pass (Meadows local 705, -640 ..
		-- 836, -840), 6 the adit's mouth at the pass's head (local 848, -866), 6-11 the mine under both rims (the old
		-- hall at 8), 11 the mouth in Ashen's south cliff (local 760, 912), 12-14 the dunes.
		id = "stara_sztolnia",
		minLevel = 45,
		from = "meadows",
		to = "ashen",
		tunnel = true,
		shortcut = true,
		pts = {
			{ 2313, -640 },
			{ 2336, -702 },
			{ 2378, -752 },
			{ 2414, -800 },
			{ 2444, -840 },
			{ 2456, -866 },
			{ 2462, -910 },
			{ 2472, -960 },
			{ 2478, -1010 },
			{ 2474, -1070 },
			{ 2466, -1130 },
			{ 2460, -1188 },
			{ 2460, -1220 },
			{ 2448, -1260 },
			{ 2400, -1360 },
		},
		half = 9,
		-- round the switch point (0.61, the middle of the gap between the squares), deep in the rock
		blend = { 0.5, 0.71 },
	},
	-- S4 (owner: the Meadows round the city like map v4): the city's west and south gates open onto the Meadows' lands
	-- (Data/Lands). Each way is the city's side only: from the gate through a cutting in the outer ground
	-- (Logic/TownWays) to the seam, crossed straight at the seam height; the land's roads run on from there
	-- (Logic/LandTerrain blends the city's edge into them).
	{
		-- Brama Wilcza (W gate, -458, 44): over the drawbridge and west along the gate road between the fields to the
		-- seam at x -600 (owner 2026-12-17: onto Owcze Pastwiska, Data/Lands sheepdowns, straight west; its Shepherds'
		-- Road runs on to the crossroads, south into Mill Vale's Wolf Road and north to Podgórze)
		id = "brama_wilcza",
		minLevel = 1,
		from = "city",
		to = "meadows",
		land = "sheepdowns",
		pts = {
			{ -458, 44 },
			{ -490.8, 48 }, -- (miasto R21) on the drawbridge's axis
			{ -514, 64 },
			{ -566, 62 },
			{ -600, 60 },
			{ -648, 60 },
		},
		half = 10,
		blend = { 0.6, 0.95 },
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
			{ -71, 489.7 }, -- (miasto R21) on the drawbridge's axis
			{ -64, 518 },
			{ -88, 564 },
			{ -100, 600 },
			{ -100, 648 },
		},
		half = 10,
		blend = { 0.6, 0.95 },
		seamY = 10,
	},
	{
		-- Furtka Królicza (SE gate, 356, 336), 2026-12-25 with the larger Meadows (the world plan of that day): over the
		-- postern's small drawbridge and down a narrow path through the outer hills to the seam at (600, 480), then over
		-- the Meadows' open west edge: their path (Data/Areas/meadows) runs on to the Fisher's Haven's road by Żabie Oczko
		id = "furtka_krolicza",
		minLevel = 5, -- Żabie Oczko's; the path is calm until its shore
		from = "city",
		to = "meadows",
		pts = {
			{ 356, 336 },
			{ 379.8, 358.9 }, -- on the drawbridge's axis
			{ 408, 366 },
			{ 440, 408 },
			{ 500, 436 },
			{ 552, 446 },
			{ 600, 480 },
			{ 640, 508 },
			{ 708, 490 },
			{ 768, 452 },
		},
		half = 5,
		blend = { 0.45, 0.85 },
		seamY = 10,
		road = 6,
	},
	{
		-- PLAN §2 pass 8, Nadmorski Trakt (Łąki -> Wybrzeże Mgieł, the main road to the port, no level limit): from Mill
		-- Vale's watchtower road south of Krucze Pole (Data/Lands millvale road 9, land-relative 380, 400 = world 180,
		-- 1800) past the east hills, through the canyon in the south hills (Mill Vale's `rim.canyons`, the coast's
		-- `rim.canyons` on the other side), over the seam at world z 2200 (x 150) and down the coast's uplands to the
		-- port's wagon stop (Data/Areas/coast road 1). Both ends are a land and a map that touch: no pass terrain or
		-- strip, the two grounds meet at the seam (Logic/LandTerrain); the way is for the region watcher, the light and
		-- music blend, Go-to and the map.
		id = "nadmorski_trakt",
		minLevel = 1,
		from = "meadows",
		to = "coast",
		pts = {
			{ 180, 1800 },
			{ 240, 1870 },
			{ 252, 1960 },
			{ 230, 2050 },
			{ 194, 2130 },
			{ 162, 2190 },
			{ 150, 2216 },
			{ 142, 2272 },
			{ 112, 2372 },
			{ 50, 2482 },
			{ -30, 2602 },
		},
		half = 7,
		-- the light and the sea's mood come in through the canyon
		blend = { 0.35, 0.75 },
	},
}

return WorldWays

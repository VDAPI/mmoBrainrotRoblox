--!strict
-- Lands of the open world (S4 Szepczące Łąki round the city, docs/zespol/swiat/PLAN.md §13; Data/WorldLayout): a land is
-- a square of walkable ground that belongs to a map (location.map, the zone banner, the music: that map's) but stands
-- outside the map's own square. The Meadows' square lies east of the city; their land "millvale" lies south of it,
-- behind the city's west and south gates (Brama Wilcza, Brama Młyńska), so the Meadows reach round the city as on map
-- v4 without moving the Meadows (the tunnels and passes of the other regions keep their ends) and without a new map id.
--
-- A land has no Data/Maps entry: no portal, no wiki page, no world-map card of its own; it exists only with the open
-- world on. Its terrain is a Logic/RegionTerrain shape of its own (Data/Lands/<id>, Logic/LandTerrain), its Builds come
-- from Logic/LandGen, World/LandWriter writes both in the background. The open world's seams treat it as one more open
-- square (Logic/WorldSeam: the neighbours' margins stop at its edge; Logic/WorldFiller: the mountains round it;
-- Logic/WorldRegions: inside it you are on its map). The walked ways into it end on its land (Data/WorldWays `land`).
-- Pure data; `on` (nil = true; the one world is the only layout since 2026-12-17) lets tests leave the lands out.
--
-- Owner 2026-12-17 ("Szepczące Łąki should be all around the city"): a land is a rectangle (half sides `hx`, `hz`), and
-- three of them ring the city with the Meadows' own square east of it: Podgórze north (between the city and Duskwood's
-- rim), Owcze Pastwiska west (from Duskwood's rim down to Mill Vale) and Mill Vale south. Lands touch maps and each
-- other along whole edges and never overlap a map's square or another land (tests/lands.spec); where two lands touch,
-- the later one in LIST blends into the earlier one's edge (Logic/LandTerrain).

export type Land = {
	id: string,
	map: string, -- the map it belongs to
	x: number, -- world centre (on the 4-stud voxel grid, like the maps' offsets)
	z: number,
	hx: number, -- half sides of its rectangle (studs, multiples of 4)
	hz: number,
	nameKey: string, -- Locale key of the land's name (its zones, the log)
}

local LIST: { Land } = {
	-- Mill Vale (Dolina Młyńska): x -1000..600, z 600..2200; its north edge is the city's south edge (z 600), its east
	-- edge meets the Meadows' south-west corner (x 600, z 600..1008)
	table.freeze({
		id = "millvale",
		map = "meadows",
		x = -200,
		z = 1400,
		hx = 800,
		hz = 800,
		nameKey = "land.millvale.name",
	}),
	-- Owcze Pastwiska (the Sheep Downs): x -1496..-600, z -976..600, west of the city (its whole west edge, Brama
	-- Wilcza), its north edge Duskwood's south edge (x -1376..-600), its south edge Mill Vale's north edge (x -1000..
	-- -600). 2026-12-25: 296 studs wider to the west (x -1200 before), for its hunting ground
	table.freeze({
		id = "sheepdowns",
		map = "meadows",
		x = -1048,
		z = -188,
		hx = 448,
		hz = 788,
		nameKey = "land.sheepdowns.name",
	}),
	-- Podgórze (the Foothills): x -600..600, z -976..-600, north of the city up to Duskwood's rim (the Wolf Gorge's
	-- canyon) and the Meadows' north-west mountains (over the smugglers' tunnel); the river's waterfall and valley
	table.freeze({
		id = "foothills",
		map = "meadows",
		x = 0,
		z = -788,
		hx = 600,
		hz = 188,
		nameKey = "land.foothills.name",
	}),
	-- 2026-12-25 (the larger Meadows): Zbójecki Kanion, x 600..2616, z 1008..2200: its north edge the Meadows' south edge,
	-- its west edge Mill Vale's east edge (z 1008..2200); the bandits' canyon and camp, the trade road to Mill Vale's
	-- coast road, a small settlement, Żabie Oczko's southern part
	table.freeze({
		id = "banditlands",
		map = "meadows",
		x = 1608,
		z = 1604,
		hx = 1008,
		hz = 596,
		nameKey = "land.banditlands.name",
	}),
	-- 2026-12-25 (the larger Duskwood): Stary Bór, x -2800..-1376, z -3076..-1028, the Duskwood's own land: its east edge
	-- is the west edge of the Duskwood's square (z -2928..-1028), open over most of it. Niedźwiedzi Jar, Krwawe Urwiska,
	-- the cult's fortress, the foresters' hamlet on the road between them
	table.freeze({
		id = "oldwood",
		map = "duskwood",
		x = -2088,
		z = -2052,
		hx = 712,
		hz = 1024,
		nameKey = "land.oldwood.name",
	}),
	-- 2026-12-25 (the larger Ashen Wastes): Kraina Żaru, x 2676..4100, z -3124..-1076, the Wastes' own land: its west edge
	-- is the east edge of the Wastes' square, open north and south of the Forge Mountain. Szlak Popiołu's canyon,
	-- Grobowce Pustyni, the Lava Citadel, the caravanserai on the road between them
	table.freeze({
		id = "emberlands",
		map = "ashen",
		x = 3388,
		z = -2100,
		hx = 712,
		hz = 1024,
		nameKey = "land.emberlands.name",
	}),
	-- 2026-12-25 (the larger Frost Peaks): Szronowa Dzicz, x -1816..-392, z -5244..-3260, the Frost Peaks' own land: its
	-- east edge is the west edge of their square, open north of the walled pass from the Duskwood (Szlak Olbrzymów).
	-- Zbocza Yeti, Skały Harpii, Lodowa Warownia, the hunters' camp on the road between them
	table.freeze({
		id = "rimewilds",
		map = "frostpeak",
		x = -1104,
		z = -4252,
		hx = 712,
		hz = 992,
		nameKey = "land.rimewilds.name",
	}),
}

local Lands = {}

Lands.list = table.freeze(LIST)

-- 2026-12-25: invisible walls between the ends of two grounds' rim walls (world studs { ax, az, bx, bz }): where the
-- rims of two neighbours end apart at a shared corner, one could climb out behind them. Written with the land `land`
-- (server LandWriter); tests/lands.spec holds every end on a rim's wall.
Lands.closing = table.freeze({
	-- Owcze Pastwiska's south hills to Dolina Młyńska's west cliffs (one cliff since the corner was rounded)
	{ land = "sheepdowns", points = { { -961.5, 599 }, { -959.5, 601 } } },
	-- Podgórze's east end to the Meadows' north-west mountains, past the city square's corner
	{ land = "foothills", points = { { 530, -600 }, { 600, -546 } } },
	-- Dolina Młyńska's east cliffs to the Meadows' south-west mountains, round the city square's corner
	{ land = "millvale", points = { { 538, 600 }, { 601, 600 }, { 606, 712 } } },
} :: { { land: string, points: { { number } } } })

-- The closing walls written with a land, land-relative segments { ax, az, bx, bz }.
function Lands.closingWalls(id: string): { { number } }
	local land = Lands.get(id)
	local out: { { number } } = {}
	if not land then
		return out
	end
	for _, c in Lands.closing do
		if c.land == id then
			for i = 1, #c.points - 1 do
				local a, b = c.points[i], c.points[i + 1]
				table.insert(out, { a[1] - land.x, a[2] - land.z, b[1] - land.x, b[2] - land.z })
			end
		end
	end
	return out
end

-- 2026-12-22: where a road runs from one land into the next (world studs on the shared edge): Go-to walks over it
-- (Logic/MapRoute). Only lands a walked way ends on count there (Logic/WorldRegions.groundOf).
Lands.SEAMS = table.freeze({
	table.freeze({ a = "sheepdowns", b = "millvale", x = -760, z = 600 }), -- the Shepherds' Road into the Wolf Road
})

local byId: { [string]: Land } = {}
for _, land in LIST do
	byId[land.id] = land
end

-- The land with this id (nil for anything else, maps included).
function Lands.get(id: string): Land?
	return byId[id]
end

-- The lands of the world (`on` nil = true): every land; none with `on` false (tests).
function Lands.active(on: boolean?): { Land }
	local use = if on == nil then true else on
	return if use then LIST else {}
end

-- The map a land belongs to, or the id itself for anything that is not a land.
function Lands.mapOf(id: string): string
	local land = byId[id]
	return if land then land.map else id
end

-- The land whose rectangle holds the world point (x, z) under the layout, nil outside every land.
function Lands.at(x: number, z: number, on: boolean?): Land?
	for _, land in Lands.active(on) do
		if math.abs(x - land.x) <= land.hx and math.abs(z - land.z) <= land.hz then
			return land
		end
	end
	return nil
end

return table.freeze(Lands)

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
-- Pure data; the switch (`on`, nil = Data/WorldLayout.proto) is explicit like the rest of the open world.

local WorldLayout = require("./WorldLayout")

export type Land = {
	id: string,
	map: string, -- the map it belongs to
	x: number, -- world centre (on the 4-stud voxel grid, like the maps' offsets)
	z: number,
	half: number, -- half side of its square (studs)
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
		half = 800,
		nameKey = "land.millvale.name",
	}),
}

local Lands = {}

Lands.list = table.freeze(LIST)

local byId: { [string]: Land } = {}
for _, land in LIST do
	byId[land.id] = land
end

-- The land with this id (nil for anything else, maps included).
function Lands.get(id: string): Land?
	return byId[id]
end

-- The lands of the layout (`on` nil = the running place): every land with the open world on, none off.
function Lands.active(on: boolean?): { Land }
	local use = if on == nil then WorldLayout.proto else on
	return if use then LIST else {}
end

-- The map a land belongs to, or the id itself for anything that is not a land.
function Lands.mapOf(id: string): string
	local land = byId[id]
	return if land then land.map else id
end

-- The land whose square holds the world point (x, z) under the layout, nil outside every land.
function Lands.at(x: number, z: number, on: boolean?): Land?
	for _, land in Lands.active(on) do
		if math.abs(x - land.x) <= land.half and math.abs(z - land.z) <= land.half then
			return land
		end
	end
	return nil
end

return table.freeze(Lands)

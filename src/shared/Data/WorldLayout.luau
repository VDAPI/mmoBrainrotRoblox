--!strict
-- The one world (docs/zespol/swiat/PLAN.md §1, §6): the city and the four regions stand next to each other and are
-- walked between with no portal. Owner 2026-12-17: the open world is the only version of the game (it launches with
-- it); the S1 switch (the Workspace attribute) and the region-to-region portals are gone. Caves, boss dungeons and the
-- arena keep their own places and portals; wagons at the outposts and the teleport stones are the fast travel.
-- The PROTO_ names stay from the prototype (stages S1-S5); they are simply the world's layout now.

local WorldLayout = {}

-- Map offsets of the one world (world studs; y stays 0; Data/Maps takes them as the maps' offsets).
-- City (0, 0) size 1200 spans -600..600.
--   meadows 2016: west edge at x 600 = the city's east edge, its west canyon (z 0) faces the east gate (467, 60);
--   duskwood 1952: x -1376..576, south edge at z -976, about 370 studs of gorge north of the city's edge (z -600).
--   Every offset lies on the 4-stud voxel grid (Terrain:WriteVoxels takes grid-aligned regions only; -1950 was not).
WorldLayout.PROTO_OFFSETS = table.freeze({
	meadows = table.freeze({ x = 1608, z = 0 }),
	duskwood = table.freeze({ x = -400, z = -1952 }),
	-- S2 (owner 2026-12-17 "startuj S2"): every region in the one world, plan layout v4 with today's map sizes
	--   ashen 1952: x 724..2676, z -3076..-1124: east of Duskwood (148 studs: Spalony Bród), 116 north of the Meadows
	--   frostpeak 1984: x -392..1592, z -5244..-3260: north of both (184 to Ashen: Popielne Schody; 332 to Duskwood)
	ashen = table.freeze({ x = 1700, z = -2100 }),
	frostpeak = table.freeze({ x = 600, z = -4252 }),
	-- Wybrzeże Mgieł (PLAN §2 v3, pass 8 Nadmorski Trakt): 1504: x -952..552, z 2200..3704, its north edge Mill Vale's
	-- south edge (Data/Lands millvale, x -1000..600, z 600..2200), the open sea along its south
	coast = table.freeze({ x = -200, z = 2952 }),
})

-- Maps of the one continuous world (walked between; location.map follows the position, server RegionWatcher).
WorldLayout.PROTO_OPEN = table.freeze({ "city", "meadows", "duskwood", "ashen", "frostpeak", "coast" })

-- City gates with no walked way behind them (S2): the gate stays shut, its passage keeps the invisible barrier
-- (Logic/TownGen/Structures, `gateOpen` false). They open when a way gets their name.
-- S4 (Szepczące Łąki round the city): Brama Wilcza (west) and Brama Młyńska (south) opened onto Mill Vale, the Meadows'
-- land south of the city (Data/Lands; the ways brama_wilcza and brama_mlynska); no gate is shut now.
WorldLayout.PROTO_GATES_CLOSED = table.freeze({} :: { [string]: boolean })

-- Walked ways of the world (the points: Data/WorldWays); the terrain threads own the exact shapes (World/Layouts,
-- Logic/PassTerrain). `gate`: the city gate the way starts at, "" for a way from one region to the next (it starts
-- on the `from` map's land). Used by the region watcher (a way belongs to both maps) and tests.
export type Way = { id: string, from: string, to: string, gate: string }
WorldLayout.PROTO_WAYS = table.freeze({
	table.freeze({ id = "city_meadows", from = "city", to = "meadows", gate = "east" }),
	table.freeze({ id = "wilczy_wawoz", from = "city", to = "duskwood", gate = "north" }),
	table.freeze({ id = "spalony_brod", from = "duskwood", to = "ashen", gate = "" }),
	table.freeze({ id = "popielne_schody", from = "ashen", to = "frostpeak", gate = "" }),
	-- S5: the mountain shortcuts (PLAN §1 passes 5 and 7)
	table.freeze({ id = "wiszacy_most", from = "duskwood", to = "ashen", gate = "" }),
	table.freeze({ id = "szlak_olbrzymow", from = "duskwood", to = "frostpeak", gate = "" }),
	-- S5 tunnels (Data/Terrain/Tunnels): from region land to region land under the rims
	table.freeze({ id = "sciezka_przemytnikow", from = "meadows", to = "duskwood", gate = "" }),
	table.freeze({ id = "stara_sztolnia", from = "meadows", to = "ashen", gate = "" }),
	-- S4: the city's west and south gates into Mill Vale, the Meadows' land south of the city (Data/Lands)
	table.freeze({ id = "brama_wilcza", from = "city", to = "meadows", gate = "west" }),
	table.freeze({ id = "brama_mlynska", from = "city", to = "meadows", gate = "south" }),
	-- 2026-12-25: the postern's path to Żabie Oczko
	table.freeze({ id = "furtka_krolicza", from = "city", to = "meadows", gate = "southeast" }),
	-- PLAN §2 pass 8: from Mill Vale's Krucze Pole road over the south hills down to Port Mgieł (no level limit)
	table.freeze({ id = "nadmorski_trakt", from = "meadows", to = "coast", gate = "" }),
} :: { Way })

-- Offset of an open map (nil for a map off the one world: caves, dungeons, the arena keep Data/Maps' own).
function WorldLayout.offset(mapId: string): { x: number, z: number }?
	return (WorldLayout.PROTO_OFFSETS :: any)[mapId]
end

-- True when the city gate opens onto a walked way (no barrier in the passage).
function WorldLayout.gateOpen(gateId: string): boolean
	if gateId == "" or (WorldLayout.PROTO_GATES_CLOSED :: any)[gateId] then
		return false
	end
	for _, way in WorldLayout.PROTO_WAYS do
		if way.gate == gateId then
			return true
		end
	end
	return false
end

-- True when the map belongs to the continuous world.
function WorldLayout.isOpen(mapId: string): boolean
	return table.find(WorldLayout.PROTO_OPEN, mapId) ~= nil
end

return table.freeze(WorldLayout)

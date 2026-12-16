--!strict
-- Open world, stage S1 prototype (docs/zespol/swiat/PLAN.md §6, owner 2026-12-16 "startuj"): the city, the Meadows
-- and Duskwood stand next to each other and are walked between with no portal:
--   * city east gate (Brama Kupiecka) -> the Meadows' west canyon (the old city portal's canyon, cut through),
--   * city north-west gate (Brama Wąwozu) -> Wolf Gorge (Wilczy Wąwóz, grey terrain) -> a new south canyon of Duskwood.
-- Everything else (Ashen, Frostpeak, caves, dungeons, the arena) keeps its place and its portals.
--
-- Off by default: the live game is unchanged. The prototype is switched on per place by the Workspace attribute
-- `VaelOpenWorld = true`, set in Studio (edit mode) before Play; server and client read it once at require time, so
-- both see the same layout. In Lune (tests, tools) there is no `game` and the prototype is off; pure code takes the
-- layout explicitly through `offset(mapId, on)` / `portalOff(id, on)`.
-- Deviation from "no Roblox API in Data" (one guarded attribute read): docs/DECYZJE.md, S1 open world.

local WorldLayout = {}

WorldLayout.ATTRIBUTE = "VaelOpenWorld"

local function readFlag(): boolean
	local ok, value = pcall(function(): any
		local g = game :: any -- nil in Lune
		if g == nil then
			return false
		end
		return g:GetService("Workspace"):GetAttribute(WorldLayout.ATTRIBUTE)
	end)
	return ok and value == true
end

-- Map offsets of the prototype (world studs; y stays 0). City (0, 0) size 1200 spans -600..600.
--   meadows 2016: west edge at x 600 = the city's east edge, its west canyon (z 0) faces the east gate (467, 60);
--   duskwood 1952: x -1376..576, south edge at z -976, about 370 studs of gorge north of the city's edge (z -600).
--   Every offset lies on the 4-stud voxel grid (Terrain:WriteVoxels takes grid-aligned regions only; -1950 was not).
WorldLayout.PROTO_OFFSETS = table.freeze({
	meadows = table.freeze({ x = 1608, z = 0 }),
	duskwood = table.freeze({ x = -400, z = -1952 }),
})

-- Maps of the one continuous world (walked between; location.map follows the position, server RegionWatcher).
WorldLayout.PROTO_OPEN = table.freeze({ "city", "meadows", "duskwood" })

-- Portals that a walked way replaces in the prototype (Data/Portals skips them; the city gate builds no field).
WorldLayout.PROTO_PORTALS_OFF = table.freeze({
	city_meadows = true, -- east gate
	meadows_city = true, -- end of the Meadows' west canyon
	city_duskwood = true, -- north-west gate
	duskwood_city = true, -- Duskwood's west canyon (the way home is the gorge now)
})

-- Walked ways of the prototype, in map-relative points of the map named first ("from"); the terrain threads own the
-- exact shapes (World/Layouts, Logic/PassTerrain). Used by the region watcher (a way belongs to both maps) and tests.
export type Way = { id: string, from: string, to: string, gate: string }
WorldLayout.PROTO_WAYS = table.freeze({
	table.freeze({ id = "city_meadows", from = "city", to = "meadows", gate = "east" }),
	table.freeze({ id = "wilczy_wawoz", from = "city", to = "duskwood", gate = "north" }),
} :: { Way })

WorldLayout.proto = readFlag()

-- Offset of a map under the given layout (on = prototype), nil = keep Data/Maps' own offset.
function WorldLayout.offset(mapId: string, on: boolean?): { x: number, z: number }?
	local use = if on == nil then WorldLayout.proto else on
	if not use then
		return nil
	end
	return (WorldLayout.PROTO_OFFSETS :: any)[mapId]
end

-- True when the walked way replaces this portal under the given layout.
function WorldLayout.portalOff(id: string, on: boolean?): boolean
	local use = if on == nil then WorldLayout.proto else on
	return use and (WorldLayout.PROTO_PORTALS_OFF :: any)[id] == true
end

-- True when the city gate opens onto a walked way (no portal field, no barrier in the passage).
function WorldLayout.gateOpen(gateId: string, on: boolean?): boolean
	local use = if on == nil then WorldLayout.proto else on
	if not use then
		return false
	end
	for _, way in WorldLayout.PROTO_WAYS do
		if way.gate == gateId then
			return true
		end
	end
	return false
end

-- True when the map belongs to the continuous world under the given layout.
function WorldLayout.isOpen(mapId: string, on: boolean?): boolean
	local use = if on == nil then WorldLayout.proto else on
	return use and table.find(WorldLayout.PROTO_OPEN, mapId) ~= nil
end

return table.freeze(WorldLayout)

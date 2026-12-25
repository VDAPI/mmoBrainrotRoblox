--!strict
-- Owner 2026-12-09 ("the map stone should not take you to a map, but to a concrete place on it"): the places of every
-- Map Stone map (Logic/TeleportStone.isMapPlace), one rule for the picker, the server's trip and the tooltip. Pure.
--   region maps  the monster areas (their arrival on a road, S22), the cave mouths (in front of the mouth, where the
--                players leaving the cave arrive) and the people of the map (NPC_FRONT studs in front of them)
--   the capital  the fountain square and the buildings with a service (Logic/TownSpots; the server then looks for
--                a free point, Logic/TownPlaces.resolve)
--   caves        the entrance (the map's spawn); a boss cave also the place in front of its boss dungeon (owner
--                2026-12-15, audit R01 teleporty P2: the dungeon stones became this place of the Stone of Travel)
--   field watch  owner 2026-12-17 (PLAN §14 "Straż pól"): the watchtower of a field watch site with a stone
--                (Data/FieldWatch `stone`), after the map's other places, on the map the site belongs to
-- The Everlasting Map Stone may instead keep the very spot its owner stood on when setting it (HERE; TravelService
-- measures it, the stone keeps it in `sp`). A place in a monster area opens at the area's minimum level, as the areas
-- of the portals do (S22).
-- Place ids: "area:<area id>", "cave:<cave map id>", "npc:<npc id>", "town:<city place id>", "watch:<site id>",
-- "entry", DUNGEON and HERE.

local AreaAdvice = require("./AreaAdvice")
local Areas = require("../Data/Areas")
local FieldWatch = require("./FieldWatch")
local Maps = require("../Data/Maps")
local Npcs = require("../Data/Npcs")
local TownGeom = require("./TownGeom")
local TownSpots = require("./TownSpots")

local StonePlaces = {}

StonePlaces.HERE = "here"
-- The place in front of a boss dungeon's entrance, on its cave (Maps `dungeonEntrance`).
StonePlaces.DUNGEON = "dungeon"
-- A place this close (studs, flat) to the player is where the player already is: no trip.
StonePlaces.NEAR = 30
-- Studs in front of a person, where the stone puts a player who picked them.
StonePlaces.NPC_FRONT = 3
-- A person this close to an own spot names it, as on the own map marks (WorldMap/Cards.markName).
StonePlaces.NAME_RADIUS = 60

export type Kind = "area" | "cave" | "npc" | "town" | "entry" | "dungeon" | "watch"

export type Place = {
	id: string,
	kind: Kind,
	ref: string, -- the area, cave map, NPC, city place or field watch site id, the dungeon's region ("" for the entry)
	x: number, -- map-relative point the trip starts from (the server finds the ground or a free point there)
	z: number,
	y: number?, -- the dungeon's entrance only: its floor height (the trip lands there, as the dungeon stones did)
	lookX: number?, -- map-relative point to face on arrival
	lookZ: number?,
	lock: number?, -- the level the place opens at (the monster area it lies in)
	nameKey: string, -- the name of the area, cave, person or city place ("teleport.place.entry" for a cave's entrance)
}

-- The spot an Everlasting Map Stone keeps (HERE): map-relative feet and the yaw it faced (degrees).
export type Spot = { x: number, y: number, z: number, r: number }

-- A text to show: a locale key and its arguments; an argument "@key" is another key, a table { key, args } a text of
-- its own (NotificationController.ResolveArgs reads the same shape, so the server's toasts can carry it).
export type Text = { key: string, args: { [string]: any }? }

-- The capital's places in the list's order: the fountain square, then the buildings with a service, by the names of
-- their signposts (Data/Localization `town.sign.*`; the tavern and the stable have none).
local CITY: { { id: string, key: string } } = {
	{ id = "rynek", key = "teleport.town.rynek" },
	{ id = "hala", key = "town.sign.hala" },
	{ id = "ratusz", key = "town.sign.ratusz" },
	{ id = "kuznia", key = "town.sign.kuznia" },
	{ id = "zbrojownia", key = "town.sign.zbrojownia" },
	{ id = "apteka", key = "town.sign.apteka" },
	{ id = "karczma", key = "teleport.town.karczma" },
	{ id = "swiatynia", key = "town.sign.swiatynia" },
	{ id = "lecznica", key = "town.sign.lecznica" }, -- 2026-12-16 (miasto-R03): Blender places with a sign
	{ id = "sanktuarium", key = "town.sign.sanktuarium" },
	{ id = "plac", key = "town.sign.plac" }, -- 2026-12-16 (miasto-R04): the Square of the Four Paths
	{ id = "kamienie", key = "town.sign.kamienie" }, -- and the Ring of the Waystones (Teodor)
	{ id = "gildia", key = "town.sign.gildia" },
	{ id = "stajnia", key = "teleport.town.stajnia" },
	{ id = "loza", key = "town.sign.loza" },
	{ id = "wieza", key = "town.sign.wieza" },
	{ id = "donzon", key = "town.sign.donzon" },
	{ id = "arena", key = "town.sign.arena" },
	-- R06 follow-up (plan B): the Isle's market, the High Bank, the five bridges and the Mage's Pond (the shore end of
	-- the Mage's Bridge; Logic/TownSpots: a bridge id = past its east end, "<id>-" past its west end)
	{ id = "targ", key = "teleport.town.targ" },
	{ id = "placKatedralny", key = "teleport.town.wysokiBrzeg" },
	{ id = "mostKupiecki", key = "teleport.town.mostKupiecki" },
	{ id = "mostKrolewski", key = "teleport.town.mostKrolewski" },
	{ id = "mostZamkowy", key = "teleport.town.mostZamkowy" },
	{ id = "mostMlynski", key = "teleport.town.mostMlynski" },
	{ id = "mostMaga-", key = "teleport.town.stawMaga" },
}
StonePlaces.CITY = CITY

-- The level a map-relative point opens at: the minimum level of the monster area it lies in (nil = open).
function StonePlaces.lockAt(mapId: string, x: number, z: number): number?
	local area = Areas.areaAt(mapId, x, z)
	return if area then area.lv[1] else nil
end

-- Whether a person stands on the map for everyone: no guards, quest boards or people shown only from a quest on
-- (Logic/NpcVisibility, the list stays the same for every character).
local function listedNpc(npc: Npcs.NpcDef, mapId: string): boolean
	return npc.map == mapId and not npc.decoration and npc.showFrom == nil and npc.body == nil
end

local function regionPlaces(mapId: string, data: Areas.MapAreas): { Place }
	local out: { Place } = {}
	for _, area in AreaAdvice.sorted(mapId) do
		local x, z = AreaAdvice.centre(area)
		local arrive = area.arrive
		if arrive then
			x, z = arrive.x, arrive.z
		end
		table.insert(out, {
			id = `area:{area.id}`,
			kind = "area",
			ref = area.id,
			x = x,
			z = z,
			lock = area.lv[1],
			nameKey = area.nameKey,
		})
	end
	for _, entrance in data.caves do
		local arrival = Areas.arrivalOf(entrance.cave)
		local cave = Maps.get(entrance.cave)
		if arrival and cave then
			table.insert(out, {
				id = `cave:{entrance.cave}`,
				kind = "cave",
				ref = entrance.cave,
				x = arrival.x,
				z = arrival.z,
				lookX = entrance.x,
				lookZ = entrance.z,
				lock = StonePlaces.lockAt(mapId, arrival.x, arrival.z),
				nameKey = cave.nameKey,
			})
		end
	end
	local people: { Npcs.NpcDef } = {}
	for _, npc in Npcs.list do
		if listedNpc(npc, mapId) then
			table.insert(people, npc)
		end
	end
	table.sort(people, function(a, b)
		return a.id < b.id
	end)
	for _, npc in people do
		local fx, fz = TownGeom.front(npc.facing)
		local x, z = npc.position.x + fx * StonePlaces.NPC_FRONT, npc.position.z + fz * StonePlaces.NPC_FRONT
		table.insert(out, {
			id = `npc:{npc.id}`,
			kind = "npc",
			ref = npc.id,
			x = x,
			z = z,
			lookX = npc.position.x,
			lookZ = npc.position.z,
			lock = StonePlaces.lockAt(mapId, x, z),
			nameKey = npc.nameKey,
		})
	end
	return out
end

local function cityPlaces(): { Place }
	local out: { Place } = {}
	for _, entry in CITY do
		local x, z, lookX, lookZ = TownSpots.start(entry.id)
		if x and z then
			table.insert(out, {
				id = `town:{entry.id}`,
				kind = "town",
				ref = entry.id,
				x = x,
				z = z,
				lookX = lookX,
				lookZ = lookZ,
				nameKey = entry.key,
			})
		end
	end
	return out
end

-- The field watch sites with a stone on the map (Data/FieldWatch): in front of the tower's gate, facing the tower.
local function watchPlaces(mapId: string, out: { Place })
	for _, site in FieldWatch.stoneSites(mapId) do
		local stone = site.stone :: { x: number, z: number, lookX: number, lookZ: number }
		local x, z = FieldWatch.toMap(mapId, stone.x, stone.z)
		local lookX, lookZ = FieldWatch.toMap(mapId, stone.lookX, stone.lookZ)
		table.insert(out, {
			id = `watch:{site.id}`,
			kind = "watch",
			ref = site.id,
			x = x,
			z = z,
			lookX = lookX,
			lookZ = lookZ,
			lock = StonePlaces.lockAt(mapId, x, z),
			nameKey = site.nameKey,
		})
	end
end

local cache: { [string]: { Place } } = {}

-- Every place of a Map Stone map, in the picker's order (areas by level, cave mouths, people by id; the capital's
-- square and buildings; then the field watch towers; a cave's entrance, then its boss dungeon's). Empty for a map that is no Map Stone place.
function StonePlaces.list(mapId: string): { Place }
	local cached = cache[mapId]
	if cached then
		return cached
	end
	local map = Maps.get(mapId)
	local out: { Place } = {}
	if map and map.biome ~= "dungeon" and map.serverModes == nil then
		local data = Areas.byMap[mapId]
		if data then
			out = regionPlaces(mapId, data)
			watchPlaces(mapId, out)
		elseif mapId == "city" then
			out = cityPlaces()
			watchPlaces(mapId, out)
		else
			table.insert(out, {
				id = "entry",
				kind = "entry",
				ref = "",
				x = map.spawn.x,
				z = map.spawn.z,
				nameKey = "teleport.place.entry",
			})
			local door, region = map.dungeonEntrance, map.dungeonRegion
			if door and region then
				table.insert(out, {
					id = StonePlaces.DUNGEON,
					kind = "dungeon",
					ref = region,
					x = door.x,
					z = door.z,
					y = door.y,
					nameKey = `dungeon.{region}`,
				})
			end
		end
	end
	table.freeze(out)
	cache[mapId] = out
	return out
end

-- A place of a map by id, or nil.
-- (2026-12-25: a stone set to an absorbed ground leads to the ground it belongs to now, Data/Areas/Absorbed)
function StonePlaces.get(mapId: string, wanted: string): Place?
	local old = string.match(wanted, "^area:(.+)$")
	local id = if old then `area:{Areas.idOf(old)}` else wanted
	for _, place in StonePlaces.list(mapId) do
		if place.id == id then
			return place
		end
	end
	return nil
end

-- Whether the place is still closed to a character of `level`.
function StonePlaces.locked(place: Place, level: number): boolean
	return place.lock ~= nil and level < place.lock
end

-- Why the stone cannot take a character of `level` to `id` on `mapId` (nil = it can): "error.badRequest" (no such
-- place; HERE is the server's own measure, never a picked place) or "portal.areaLocked".
function StonePlaces.refusal(mapId: string, id: string, level: number): string?
	local place = StonePlaces.get(mapId, id)
	if not place then
		return "error.badRequest"
	end
	return if StonePlaces.locked(place, level) then "portal.areaLocked" else nil
end

-- Whether a value read from a save is a usable own spot.
function StonePlaces.isSpot(value: any): boolean
	if type(value) ~= "table" then
		return false
	end
	for _, key in { "x", "y", "z", "r" } do
		local n = value[key]
		if type(n) ~= "number" or n ~= n or math.abs(n) > 1e5 then
			return false
		end
	end
	return true
end

-- The spot rounded for the save (a tenth of a stud, whole degrees in 0..359).
function StonePlaces.spot(x: number, y: number, z: number, yaw: number): Spot
	local function tenth(n: number): number
		return math.floor(n * 10 + 0.5) / 10
	end
	return { x = tenth(x), y = tenth(y), z = tenth(z), r = math.floor(yaw + 0.5) % 360 }
end

-- The yaw (degrees) a look vector faces, the way the stone keeps it (CFrame.Angles(0, rad(r), 0) looks along it).
function StonePlaces.yawOf(lookX: number, lookZ: number): number
	return math.deg(math.atan2(-lookX, -lookZ)) % 360
end

-- The name of an own spot: the nearest person within NAME_RADIUS, else the monster area it lies in, else nothing.
function StonePlaces.spotName(mapId: string, x: number, z: number): Text
	local best, bestDistance = nil :: Npcs.NpcDef?, StonePlaces.NAME_RADIUS
	for _, npc in Npcs.list do
		if npc.map == mapId and not npc.decoration and npc.body == nil then
			local d = math.sqrt((npc.position.x - x) ^ 2 + (npc.position.z - z) ^ 2)
			if d < bestDistance then
				best, bestDistance = npc, d
			end
		end
	end
	if best then
		return { key = "teleport.place.hereNear", args = { name = `@{best.nameKey}` } }
	end
	local area = Areas.areaAt(mapId, x, z)
	if area then
		return { key = "teleport.place.hereIn", args = { area = `@{area.nameKey}` } }
	end
	return { key = "teleport.place.here" }
end

-- The name of a place (without its map): an area, "Entrance: <cave>", "Near: <person>", a city place, a cave's
-- entrance, "Before the dungeon: <dungeon>", or the own spot `spot` (HERE). Nil for an unknown place.
function StonePlaces.name(mapId: string, id: string, spot: Spot?): Text?
	if id == StonePlaces.HERE then
		return if spot then StonePlaces.spotName(mapId, spot.x, spot.z) else { key = "teleport.place.here" }
	end
	local place = StonePlaces.get(mapId, id)
	if not place then
		return nil
	end
	if place.kind == "cave" then
		return { key = "teleport.place.cave", args = { cave = `@{place.nameKey}` } }
	elseif place.kind == "dungeon" then
		return { key = "teleport.place.dungeon", args = { dungeon = `@{place.nameKey}` } }
	elseif place.kind == "npc" then
		return { key = "worldmap.mark.near", args = { name = `@{place.nameKey}` } }
	end
	return { key = place.nameKey }
end

-- The text of `text` with `translate` (a locale lookup with arguments): "@key" arguments and nested texts first.
function StonePlaces.render(text: Text, translate: (key: string, args: { [string]: any }?) -> string): string
	local args: { [string]: any }? = nil
	if text.args then
		local out: { [string]: any } = {}
		for name, value in text.args do
			if type(value) == "string" and string.sub(value, 1, 1) == "@" then
				out[name] = translate(string.sub(value, 2), nil)
			elseif type(value) == "table" and type(value.key) == "string" then
				out[name] = StonePlaces.render(value :: Text, translate)
			else
				out[name] = value
			end
		end
		args = out
	end
	return translate(text.key, args)
end

-- "<map> · <place>": the full name of a place (the confirmation, the tooltip, the toast).
function StonePlaces.fullName(mapId: string, id: string?, spot: Spot?): Text?
	local map = Maps.get(mapId)
	if not map then
		return nil
	end
	local place = if id then StonePlaces.name(mapId, id, spot) else nil
	if not place then
		return { key = map.nameKey }
	end
	return { key = "teleport.placeOn", args = { map = `@{map.nameKey}`, place = place } }
end

return StonePlaces

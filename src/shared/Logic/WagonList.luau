--!strict
-- Map thread (audit R01 teleporty P1 + P4, owner 2026-12-17): what the travel window (UI/Screens/WagonWindow) and the
-- map symbols of the outposts show, from Data/Outposts and Logic/Wagon. Pure: no Roblox API.
--   WagonList.build(here, quests, gold, level)       the outposts grouped by region (Data/Outposts order), each row
--                                                    with its fare and state, and the row chosen at first (★ for
--                                                    the level, else the first that can be taken)
--   WagonList.nearby(outpostId)                      the levels of the monster areas round an outpost, the nearest one
--   WagonList.view()                                 the route strip: the open world's maps and every outpost as 0..1
--                                                    points of one box (equal scale on both axes: `aspect` = w / h)
--   WagonList.markers(mapId, quests)                 the outposts on a map for the world map and the minimap
--                                                    (map-relative; the wagon prop's spot, else the wagoner's)

local Areas = require("../Data/Areas")
local Lands = require("../Data/Lands")
local Maps = require("../Data/Maps")
local Outposts = require("../Data/Outposts")
local Wagon = require("./Wagon")
local WorldLayout = require("../Data/WorldLayout")

local WagonList = {}

-- Why a row cannot be taken, by priority (a locale key shows it short at the row's right).
export type Reason = "here" | "closed" | "level" | "gold"

export type Row = {
	id: string,
	map: string,
	nameKey: string,
	price: number,
	here: boolean, -- the outpost the player stands at
	open: boolean, -- unlocked for the character (its wagon quest handed in)
	ok: boolean, -- the ride can be taken now
	err: string?, -- why not (a locale key, as the server answers)
	lock: number?, -- the level the landing spot's monster area opens at, when above the character's
	reason: Reason?,
	star: boolean, -- recommended for the character's level
}

export type Group = {
	map: string,
	nameKey: string,
	min: number?, -- the region's levels (nil for the city)
	max: number?,
	rows: { Row },
}

-- Monster areas this close to an outpost (studs, flat, to the area's rectangle) count as its surroundings.
WagonList.NEAR = 500

-- Short reasons at a row's right.
WagonList.REASON_KEYS = table.freeze({
	here = "wagon.row.here",
	closed = "wagon.row.closed",
	level = "portal.choose.fromLevel",
	gold = "shop.error.gold",
})

local function landingLock(outpost: Outposts.Outpost, level: number): number?
	local area = Areas.areaAt(outpost.map, outpost.land.x, outpost.land.z)
	local need = if area then area.lv[1] else nil
	return if need and level < need then need else nil
end

-- A region covers the level (the city never: it is no hunting region).
local function covers(mapId: string, level: number): boolean
	local map = Maps.get(mapId)
	return map ~= nil and mapId ~= "city" and level >= map.minLevel and level <= map.maxLevel
end

function WagonList.build(here: string, quests: any, gold: number, level: number): ({ Group }, string?)
	local offers: { [string]: Wagon.Offer } = {}
	for _, offer in Wagon.offers(here, quests, gold) do
		offers[offer.id] = offer
	end
	local groups: { Group } = {}
	local byMap: { [string]: Group } = {}
	local rows: { Row } = {}
	for _, outpost in Outposts.list do
		local offer = offers[outpost.id]
		local isHere = outpost.id == here
		local open = Wagon.unlocked(outpost, quests)
		local lock = if isHere then nil else landingLock(outpost, level)
		local ok = offer ~= nil and offer.ok and lock == nil
		local err = if offer and not offer.ok then offer.err elseif lock then "portal.areaLocked" else nil
		local reason: Reason? = nil
		if isHere then
			reason = "here"
		elseif not open then
			reason = "closed"
		elseif lock then
			reason = "level"
		elseif offer and offer.err == "shop.error.gold" then
			reason = "gold"
		end
		local row: Row = {
			id = outpost.id,
			map = outpost.map,
			nameKey = outpost.nameKey,
			price = if offer then offer.price else 0,
			here = isHere,
			open = open,
			ok = ok,
			err = if isHere then "wagon.error.same" else err,
			lock = lock,
			reason = reason,
			star = false,
		}
		table.insert(rows, row)
		local found = byMap[outpost.map]
		local group: Group
		if found then
			group = found
		else
			local map = Maps.get(outpost.map)
			local region = map ~= nil and outpost.map ~= "city"
			group = {
				map = outpost.map,
				nameKey = if map then map.nameKey else outpost.map,
				min = if region and map then map.minLevel else nil,
				max = if region and map then map.maxLevel else nil,
				rows = {},
			}
			byMap[outpost.map] = group
			table.insert(groups, group)
		end
		table.insert(group.rows, row)
	end
	-- ★: the reachable row (open, not here, no level lock; short of gold still counts) in the region of the level,
	-- the highest region when several cover it
	local best: Row? = nil
	for _, row in rows do
		local reachable = not row.here and row.open and row.lock == nil
		if reachable and covers(row.map, level) then
			local map = Maps.get(row.map) :: Maps.MapDef
			local bestMap = if best then Maps.get(best.map) else nil
			if not best or (bestMap and map.minLevel > bestMap.minLevel) then
				best = row
			end
		end
	end
	if best then
		best.star = true
		return groups, best.id
	end
	for _, row in rows do
		if row.ok then
			return groups, row.id
		end
	end
	return groups, nil
end

export type Nearby = { min: number, max: number, nearKey: string }

-- The monster areas round an outpost: their levels and the nearest one's name; nil when none (the city).
function WagonList.nearby(outpostId: string): Nearby?
	local outpost = Outposts.byId[outpostId]
	local data = outpost and Areas.byMap[outpost.map]
	if not outpost or not data then
		return nil
	end
	local x, z = outpost.spot.x, outpost.spot.z
	local min, max = math.huge, -math.huge
	local nearest: Areas.Area? = nil
	local nearestD = math.huge
	for _, area in data.areas do
		local r = area.rect
		local dx = math.max(r[1] - x, 0, x - r[3])
		local dz = math.max(r[2] - z, 0, z - r[4])
		local d = math.sqrt(dx * dx + dz * dz)
		if d <= WagonList.NEAR then
			min = math.min(min, area.lv[1])
			max = math.max(max, area.lv[2])
			if d < nearestD then
				nearest, nearestD = area, d
			end
		end
	end
	if not nearest then
		return nil
	end
	return { min = min, max = max, nearKey = nearest.nameKey }
end

export type ViewMap = { id: string, u0: number, v0: number, u1: number, v1: number }
export type View = {
	aspect: number, -- width / height of the box
	maps: { ViewMap },
	points: { [string]: { u: number, v: number } }, -- outpost id -> 0..1 in the box (u east, v south)
}

-- The route strip's geometry: the box round the open world's maps (Data/WorldLayout.PROTO_OPEN) and their lands.
function WagonList.view(): View
	local rects: { { id: string, x0: number, z0: number, x1: number, z1: number } } = {}
	local x0, z0, x1, z1 = math.huge, math.huge, -math.huge, -math.huge
	for _, id in WorldLayout.PROTO_OPEN do
		local map = Maps.get(id)
		local origin = Maps.origin(id)
		if map and origin then
			local r = {
				id = id,
				x0 = origin.x - map.size.x / 2,
				z0 = origin.z - map.size.z / 2,
				x1 = origin.x + map.size.x / 2,
				z1 = origin.z + map.size.z / 2,
			}
			table.insert(rects, r)
			x0, z0 = math.min(x0, r.x0), math.min(z0, r.z0)
			x1, z1 = math.max(x1, r.x1), math.max(z1, r.z1)
		end
	end
	-- the lands round the city (Data/Lands), in their map's colour: the Mill Village's dot stands on ground too
	for _, land in Lands.active() do
		local r = {
			id = land.map,
			x0 = land.x - land.hx,
			z0 = land.z - land.hz,
			x1 = land.x + land.hx,
			z1 = land.z + land.hz,
		}
		table.insert(rects, r)
		x0, z0 = math.min(x0, r.x0), math.min(z0, r.z0)
		x1, z1 = math.max(x1, r.x1), math.max(z1, r.z1)
	end
	local w, h = math.max(x1 - x0, 1), math.max(z1 - z0, 1)
	local maps: { ViewMap } = {}
	for _, r in rects do
		table.insert(maps, {
			id = r.id,
			u0 = (r.x0 - x0) / w,
			v0 = (r.z0 - z0) / h,
			u1 = (r.x1 - x0) / w,
			v1 = (r.z1 - z0) / h,
		})
	end
	local points: { [string]: { u: number, v: number } } = {}
	for _, outpost in Outposts.list do
		local p = Wagon.worldPoint(outpost)
		if p then
			points[outpost.id] = {
				u = math.clamp((p.x - x0) / w, 0, 1),
				v = math.clamp((p.z - z0) / h, 0, 1),
			}
		end
	end
	return { aspect = w / h, maps = maps, points = points }
end

export type Marker = { id: string, nameKey: string, x: number, z: number, open: boolean }

-- The outposts standing on a map, for its symbols.
function WagonList.markers(mapId: string, quests: any): { Marker }
	local out: { Marker } = {}
	for _, outpost in Outposts.list do
		if outpost.map == mapId then
			local at = outpost.wagon or outpost.spot
			table.insert(out, {
				id = outpost.id,
				nameKey = outpost.nameKey,
				x = at.x,
				z = at.z,
				open = Wagon.unlocked(outpost, quests),
			})
		end
	end
	return out
end

return table.freeze(WagonList)

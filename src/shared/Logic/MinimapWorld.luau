--!strict
-- The minimap of the open world (audit R01 minimapa P1, P2, P7; owner 2026-12-17 "S3"): the pure part of the HUD
-- minimap (UI/Screens/Hud/Minimap) while the prototype is on (Data/WorldLayout):
--   * which open maps lie within reach of the disc (their land layers stay built and only move: no rebuild, no flash
--     when the region watcher changes character.location.map on a walk),
--   * a point of one map in another map's local studs (targets, party and bosses on the next map),
--   * the neighbours' names on the disc's edge (towards the nearest point of their square, with an 8-way arrow),
--   * the passes (ways from one region to the next) as `pass` symbols at the way's switch point,
--   * one budget for the edge arrows: at most MAX_ARROWS, the more important first, then the nearest.
-- With the prototype off (`on` false) nothing is in reach but the current map and no point crosses maps: the minimap
-- draws exactly as it always did. Pure (Lune); `on` nil = the running place (WorldLayout.proto, false in Lune).

local Maps = require("../Data/Maps")
local WorldLayout = require("../Data/WorldLayout")
local WorldRegions = require("./WorldRegions")

local MinimapWorld = {}

MinimapWorld.MAX_ARROWS = 5
-- studs past the disc's reach whose land is built ahead (so it is ready before it scrolls into view)
MinimapWorld.PREBUILD = 240
-- a neighbour is named on the edge while its square is within this many disc radii of the player
MinimapWorld.LABEL_REACH = 2.5
MinimapWorld.MAX_LABELS = 3
-- edge arrows: the more important wins a place (then the nearer one)
MinimapWorld.PRIORITY = table.freeze({
	quest = 60,
	guide = 55,
	party = 40,
	boss = 30,
	outpost = 20,
	merchant = 10,
})

local function use(on: boolean?): boolean
	return if on == nil then WorldLayout.proto else on
end

export type Rect = { id: string, x0: number, z0: number, x1: number, z1: number }

-- The square of an open map in world studs (nil off the prototype or for a map outside the open world).
function MinimapWorld.rectOf(mapId: string, on: boolean?): Rect?
	if not use(on) then
		return nil
	end
	for _, sq in WorldRegions.squares(true) do
		if sq.id == mapId then
			return { id = sq.id, x0 = sq.cx - sq.hx, z0 = sq.cz - sq.hz, x1 = sq.cx + sq.hx, z1 = sq.cz + sq.hz }
		end
	end
	return nil
end

-- The nearest point of a rect to (x, z) and the distance to it (0 inside).
function MinimapWorld.nearestPoint(rect: Rect, x: number, z: number): (number, number, number)
	local px, pz = math.clamp(x, rect.x0, rect.x1), math.clamp(z, rect.z0, rect.z1)
	return px, pz, math.sqrt((px - x) ^ 2 + (pz - z) ^ 2)
end

-- The open maps whose square lies within `radius` studs of the world point (x, z), nearest first; the current map
-- always first. Off the prototype: just the current map.
function MinimapWorld.inRange(current: string, x: number, z: number, radius: number, on: boolean?): { string }
	local out = { current }
	if not use(on) or MinimapWorld.rectOf(current, true) == nil then
		return out
	end
	local found: { { id: string, d: number } } = {}
	for _, sq in WorldRegions.squares(true) do
		if sq.id ~= current then
			local rect = MinimapWorld.rectOf(sq.id, true) :: Rect
			local _, _, d = MinimapWorld.nearestPoint(rect, x, z)
			if d <= radius then
				table.insert(found, { id = sq.id, d = d })
			end
		end
	end
	table.sort(found, function(a, b): boolean
		if a.d ~= b.d then
			return a.d < b.d
		end
		return a.id < b.id
	end)
	for _, entry in found do
		table.insert(out, entry.id)
	end
	return out
end

-- A point in `fromMap`'s local studs (relative to its centre) in `toMap`'s local studs: the same map always, two
-- open maps only with the prototype on; nil otherwise (the caller keeps its old way: the exit towards it).
function MinimapWorld.toLocal(fromMap: string, x: number, z: number, toMap: string, on: boolean?): (number?, number?)
	if fromMap == toMap then
		return x, z
	end
	local layout = use(on)
	if not layout or not WorldLayout.isOpen(fromMap, true) or not WorldLayout.isOpen(toMap, true) then
		return nil, nil
	end
	local a, b = Maps.origin(fromMap, true), Maps.origin(toMap, true)
	if not a or not b then
		return nil, nil
	end
	return x + a.x - b.x, z + a.z - b.z
end

-- The 8-way arrow towards (dx, dy) on screen (y down), from the glyphs Roblox draws (U+2190-2199).
local ARROWS = { "→", "↘", "↓", "↙", "←", "↖", "↑", "↗" }
function MinimapWorld.arrowGlyph(dx: number, dy: number): string
	local angle = math.atan2(dy, dx) -- 0 = east, pi/2 = south (screen)
	local sector = math.floor((angle / (math.pi / 4)) + 0.5) % 8
	return ARROWS[sector + 1]
end

export type Label = { id: string, dx: number, dz: number, distance: number }

-- The neighbours to name on the disc's edge: other open maps whose square is within LABEL_REACH disc radii, nearest
-- first (at most MAX_LABELS), with the world direction from the player to the square's nearest point (inside the
-- square on a way's hysteresis: towards its centre).
function MinimapWorld.labels(current: string, x: number, z: number, discRadius: number, on: boolean?): { Label }
	local out: { Label } = {}
	if not use(on) or MinimapWorld.rectOf(current, true) == nil then
		return out
	end
	local reach = discRadius * MinimapWorld.LABEL_REACH
	for _, sq in WorldRegions.squares(true) do
		if sq.id ~= current then
			local rect = MinimapWorld.rectOf(sq.id, true) :: Rect
			local px, pz, d = MinimapWorld.nearestPoint(rect, x, z)
			if d <= reach then
				local dx, dz = px - x, pz - z
				if d < 1 then
					dx, dz = sq.cx - x, sq.cz - z
				end
				table.insert(out, { id = sq.id, dx = dx, dz = dz, distance = d })
			end
		end
	end
	table.sort(out, function(a, b): boolean
		if a.distance ~= b.distance then
			return a.distance < b.distance
		end
		return a.id < b.id
	end)
	while #out > MinimapWorld.MAX_LABELS do
		table.remove(out)
	end
	return out
end

export type Pass = { id: string, from: string, to: string, x: number, z: number, nameKey: string }

-- The passes of the open world: the walked ways from one region to the next (no city gate), as a symbol at the
-- point where the map changes (world studs). Empty off the prototype.
function MinimapWorld.passes(on: boolean?): { Pass }
	local out: { Pass } = {}
	if not use(on) then
		return out
	end
	for _, way in WorldLayout.PROTO_WAYS do
		local geo = WorldRegions.way(way.id, true)
		if way.gate == "" and geo then
			local x, z = WorldRegions.pointOn(geo, geo.switch)
			table.insert(
				out,
				{ id = way.id, from = way.from, to = way.to, x = x, z = z, nameKey = `minimap.pass.{way.id}` }
			)
		end
	end
	return out
end

export type Arrow = { key: string, kind: string, distance: number }

-- One budget for the edge arrows: at most `max` (MAX_ARROWS), by PRIORITY of the kind, then the nearer; returns the
-- set of keys that keep their arrow.
function MinimapWorld.pickArrows(list: { Arrow }, max: number?): { [string]: boolean }
	local sorted = table.clone(list)
	table.sort(sorted, function(a, b): boolean
		local pa, pb = MinimapWorld.PRIORITY[a.kind] or 0, MinimapWorld.PRIORITY[b.kind] or 0
		if pa ~= pb then
			return pa > pb
		end
		if a.distance ~= b.distance then
			return a.distance < b.distance
		end
		return a.key < b.key
	end)
	local keep: { [string]: boolean } = {}
	for i = 1, math.min(#sorted, max or MinimapWorld.MAX_ARROWS) do
		keep[sorted[i].key] = true
	end
	return keep
end

-- Whole metres of a distance in studs (one stud a metre, as the guide's diamond: Logic/GuidePointer.meters).
function MinimapWorld.meters(studs: number): number
	return math.max(0, math.floor(studs + 0.5))
end

return table.freeze(MinimapWorld)

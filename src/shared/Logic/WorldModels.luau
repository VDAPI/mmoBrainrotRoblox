--!strict
-- Where the open world's landmark models stand (Data/WorldModels): each placement resolved to a world point, a turn
-- (the city convention of Logic/ModelFrame) and, for a model on a walked way, its position along the way. Also the
-- world footprint of a model's collision (tests: off the roads' floors, the gates' clearance) and the clearings the
-- region generators keep free round the models (Logic/PassTerrain.clearings, Logic/MeadowsGen/Nature).
-- Pure; the layout is explicit (`on` nil = Data/WorldLayout.proto, false in Lune), and with the prototype off there is
-- no placement at all. Requires no terrain module (Logic/PassTerrain requires this one).

local ModelFrame = require("./ModelFrame")
local Passes = require("../Data/Terrain/Passes")
local TerrainLayers = require("./TerrainLayers")
local WorldLayout = require("../Data/WorldLayout")
local WorldModelsData = require("../Data/WorldModels")
local WorldWays = require("../Data/WorldWays")

local WorldModels = {}

export type Placement = WorldModelsData.Placement
export type Geo = WorldModelsData.Geo
export type Pad = WorldModelsData.Pad

-- A resolved placement: the world point of the model's Blender origin and its turn; on a way also the way position
-- `s` and the direction of travel there.
export type Place = ModelFrame.Place & { s: number?, dx: number?, dz: number? }

local function use(on: boolean?): boolean
	return if on == nil then WorldLayout.proto else on
end

local lines: { [string]: TerrainLayers.Line } = {}
local function wayLine(id: string): TerrainLayers.Line?
	local cached = lines[id]
	if cached then
		return cached
	end
	for _, way in WorldWays do
		if way.id == id then
			local line = TerrainLayers.line(way.pts)
			lines[id] = line
			return line
		end
	end
	return nil
end

-- The way position of { segment, t } (as Data/Terrain/Passes), or of the crossing of the way's pass river.
function WorldModels.wayPosition(id: string, at: { number }?, river: boolean?): number?
	local line = wayLine(id)
	if not line then
		return nil
	end
	if river then
		local shape = Passes[id]
		local r = shape and shape.river
		if not r then
			return nil
		end
		local rl = TerrainLayers.line(r.pts)
		local best, cross = math.huge, 0
		for k = 0, 400 do
			local x, z = TerrainLayers.pointAt(rl, rl.length * k / 400)
			local d, s = TerrainLayers.nearest(line, x, z)
			if d < best then
				best, cross = d, s
			end
		end
		return cross
	end
	if not at then
		return nil
	end
	local n = #line.pts
	local i = math.clamp(math.floor(at[1]), 1, n - 1)
	return line.along[i] + (line.along[i + 1] - line.along[i]) * math.clamp(at[2], 0, 1)
end

-- The turn (city convention) whose front (Blender -Y) looks from (x, z) to (tx, tz).
local function facing(x: number, z: number, tx: number, tz: number): number
	local fx, fz = tx - x, tz - z
	local len = math.max(1e-6, math.sqrt(fx * fx + fz * fz))
	return math.deg(math.atan2(-fx / len, -fz / len)) % 360
end

-- The placement in the world, nil when the layout has no open world (or the placement names an unknown way/map).
function WorldModels.resolve(p: Placement, on: boolean?): Place?
	if not use(on) then
		return nil
	end
	local way = p.way
	if way then
		local line = wayLine(way.id)
		local s = WorldModels.wayPosition(way.id, way.at, way.river)
		if not line or not s then
			return nil
		end
		local x, z, dx, dz = TerrainLayers.pointAt(line, s)
		-- the model's +Y along the way: sin rot = dx, cos rot = dz (ModelFrame.point of (0, 1))
		local rot = math.deg(math.atan2(dx, dz)) % 360
		local place: Place = { x = x, z = z, y = 0, rot = rot, s = s, dx = dx, dz = dz }
		local anchor = way.anchor
		if anchor then
			-- move the origin so the Blender point `anchor` stands on the way point
			local ax, az = ModelFrame.point(place, anchor[1], anchor[2])
			place.x, place.z = x - (ax - x), z - (az - z)
		end
		return place
	end
	local x, z
	if p.at then
		local offset = WorldLayout.offset(p.map, true)
		if not offset then
			return nil
		end
		x, z = offset.x + p.at.x, offset.z + p.at.z
	elseif p.world then
		x, z = p.world.x, p.world.z
	else
		return nil
	end
	local target = p.faceTo
	local rot = if target then facing(x, z, target[1], target[2]) else (p.rot or 0)
	return { x = x, z = z, y = 0, rot = rot }
end

-- Every placement under the layout (none with the prototype off), with its resolved place.
function WorldModels.active(on: boolean?): { { placement: Placement, place: Place, geo: Geo } }
	local out = {}
	if not use(on) then
		return out
	end
	for _, p in WorldModelsData.placements do
		local place = WorldModels.resolve(p, true)
		local geo = WorldModelsData.geo[p.model]
		if place and geo then
			table.insert(out, { placement = p, place = place, geo = geo })
		end
	end
	return out
end

-- The world point (x, z) of the Blender point (bx, by) of a placed model.
function WorldModels.point(place: Place, bx: number, by: number): (number, number)
	return ModelFrame.point(place, bx, by)
end

-- The world outline (x, z points) of every collision piece of a placed model, with its height range over the base
-- (Blender z). Boxes and ramps: 4 corners (turned by their yaw about their centre), cylinders: 12 points round.
function WorldModels.footprint(geo: Geo, place: Place): { { pts: { { number } }, z: { number } } }
	local out = {}
	for _, c in geo.collide do
		local pts: { { number } } = {}
		local zr: { number }
		if c.kind == "cyl" then
			for k = 0, 11 do
				local a = k * math.pi / 6
				local x, z = ModelFrame.point(place, c.c[1] + math.cos(a) * c.r, c.c[2] + math.sin(a) * c.r)
				table.insert(pts, { x, z })
			end
			zr = { c.z[1], c.z[2] }
		else
			local x0, x1, y0, y1 = c.x[1], c.x[2], math.min(c.y[1], c.y[2]), math.max(c.y[1], c.y[2])
			local cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
			local yaw = math.rad(c.yaw or 0)
			local cs, sn = math.cos(yaw), math.sin(yaw)
			for _, corner in { { x0, y0 }, { x1, y0 }, { x1, y1 }, { x0, y1 } } do
				-- Blender yaw: counter-clockwise from above about the box's centre
				local ux, uy = corner[1] - cx, corner[2] - cy
				local bx, by = cx + ux * cs - uy * sn, cy + ux * sn + uy * cs
				local x, z = ModelFrame.point(place, bx, by)
				table.insert(pts, { x, z })
			end
			zr = if c.kind == "ramp"
				then { c.base, math.max(c.z[1], c.z[2]) }
				else { math.min(c.z[1], c.z[2]), math.max(c.z[1], c.z[2]) }
		end
		table.insert(out, { pts = pts, z = zr })
	end
	return out
end

-- Clearings { x, z, r } (map-relative) round the models standing on `mapId`'s ground: the region generators keep
-- trees, rocks and props off them. Empty with the prototype off.
function WorldModels.clearings(mapId: string, on: boolean?): { { number } }
	local out: { { number } } = {}
	local offset = WorldLayout.offset(mapId, use(on))
	if not offset then
		return out
	end
	for _, entry in WorldModels.active(on) do
		local p = entry.placement
		local r = p.clear
		if r and p.map == mapId then
			table.insert(out, { entry.place.x - offset.x, entry.place.z - offset.z, r })
		end
	end
	return out
end

return WorldModels

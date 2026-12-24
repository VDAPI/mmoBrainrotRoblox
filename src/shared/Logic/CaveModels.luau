--!strict
-- The caves' Blender rooms (Data/CaveModels) as plain numbers: where every mesh, light, flame and collision box of a
-- map's placements stands, which Builds of the dressing they replace, and the map's light with them. Pure (Lune);
-- Util/CaveModels makes the instances. Map studs: x, y, z from the map's origin.
--
-- The frame: a model point (x, y, z) of Blender, scaled, is the offset (x, z, -y) turned by `rot` about +Y (the way
-- tools/maps/caveview.py drew what the owner accepted). Util/TownModels has the same point as (-x, z, y), half a turn
-- away, so a placement's yaw in ITS frame is `rot` + 180 (YAW): a turn, never a mirror image.

local CaveTerrain = require("./CaveTerrain")
local Data = require("../Data/CaveModels")

local CaveModels = {}

export type Look = { color: string, m: string }
-- A box standing on the map: centre, size along its own axes (x, up, z), yaw in degrees
export type Box = { x: number, y: number, z: number, sx: number, sy: number, sz: number, rot: number, model: string }

CaveModels.YAW = 180

function CaveModels.get(mapId: string): Data.Map?
	return Data.maps[mapId]
end

function CaveModels.model(name: string): Data.Model
	return assert(Data.models[name], name)
end

-- Yaw (degrees) of a placement in Util/TownModels' frame (a Blender point = (-x, z, y)).
function CaveModels.yaw(place: Data.Place): number
	return place.rot + CaveModels.YAW
end

-- 2026-12-24: what lies flat on the floor (rugs, rails, paving, moss: under FLAT.top studs high) stands FLAT.lift over it:
-- Roblox roughens the ground of rock, mud and slate by a fraction of a stud.
CaveModels.FLAT = { top = 1.2, lift = 0.25 }
local tops: { [string]: number } = {}
local function top(name: string): number
	local found = tops[name]
	if not found then
		found = -math.huge
		for _, mesh in CaveModels.model(name).meshes do
			found = math.max(found, mesh.c[3] + mesh.s[3] / 2)
		end
		tops[name] = found
	end
	return found
end

-- The map point of the model's Blender point.
function CaveModels.point(place: Data.Place, p: { number }): (number, number, number)
	local x, y, z = p[1] * place.s[1], p[2] * place.s[2], p[3] * place.s[3]
	if top(place.model) * place.s[3] < CaveModels.FLAT.top then
		z += CaveModels.FLAT.lift
	end
	local a = math.rad(place.rot)
	local c, s = math.cos(a), math.sin(a)
	return place.p[1] + x * c - y * s, place.p[2] + z, place.p[3] - x * s - y * c
end

-- Size of a mesh of the placement along the frame's x, y (up) and z.
function CaveModels.size(place: Data.Place, mesh: Data.Mesh): (number, number, number)
	local s, k = mesh.s, place.s
	return s[1] * k[1], s[3] * k[3], s[2] * k[2]
end

-- Colour and material of a mesh: the map's paint for its layer ("skala", "ciemna", "nalot"), else the model's own.
function CaveModels.look(map: Data.Map, place: Data.Place, mesh: Data.Mesh): Look
	local paint = if place.paint then map.paints[place.paint] else nil
	if paint then
		for key, look in paint do
			if mesh.part == key or string.sub(mesh.part, -#key - 1) == `_{key}` then
				return look
			end
		end
	end
	return { color = mesh.color, m = mesh.m }
end

-- Does the map's `replaces` list name this Build?
function CaveModels.replaces(map: Data.Map, name: string): boolean
	for _, entry in map.replaces do
		if string.sub(entry, -1) == "*" then
			if string.sub(name, 1, #entry - 1) == string.sub(entry, 1, -2) then
				return true
			end
		elseif entry == name then
			return true
		end
	end
	return false
end

-- The dressing's Builds without those the models stand for.
function CaveModels.skip(mapId: string, builds: { any }): { any }
	local map = Data.maps[mapId]
	if not map then
		return builds
	end
	local out = {}
	for _, build in builds do
		if not CaveModels.replaces(map, build.name) then
			table.insert(out, build)
		end
	end
	return out
end

-- The dressing's life points (particles) without the kinds the map's models leave out, with the models' own.
function CaveModels.life<T>(mapId: string, points: { T }): { T }
	local map = Data.maps[mapId]
	if not map or not (map.still or map.life) then
		return points
	end
	local still = map.still or {}
	local out = {}
	for _, point in points do
		local from: string? = (point :: any).build
		local gone = table.find(still, (point :: any).kind) ~= nil
			or from ~= nil and CaveModels.replaces({ replaces = still } :: any, from)
		if not gone then
			table.insert(out, point)
		end
	end
	for _, point in (map.life or {}) :: { any } do
		table.insert(out, point :: any)
	end
	return out
end

-- A soft light over the middle of every room (map studs), so the players and monsters fighting there read: the models'
-- own lights stand along the walls.
CaveModels.FILL = { range = 60, up = 0.6, top = 28 }
function CaveModels.fills(mapId: string): { { p: { number }, color: string, range: number, brightness: number } }
	local map, T = Data.maps[mapId], CaveTerrain.get(mapId)
	local out = {}
	local fill = map and map.fill
	if fill and T then
		local spec = CaveModels.FILL
		for _, room in T.rooms do
			local floor = T.floor(room.x, room.z) or 0
			table.insert(out, {
				p = { room.x, floor + math.min(room.h * spec.up, spec.top), room.z },
				color = fill.color,
				range = spec.range,
				brightness = fill.brightness,
			})
		end
	end
	return out
end

-- Is the whole box in the rock (no open floor under its middle, corners and sides)?
local function buried(T: CaveTerrain.Cave, box: Box): boolean
	local a = math.rad(box.rot)
	local c, s = math.cos(a), math.sin(a)
	for i = -1, 1 do
		for j = -1, 1 do
			local x, z = i * box.sx / 2, j * box.sz / 2
			local floor = T.floor(box.x + x * c + z * s, box.z - x * s + z * c)
			if floor and floor < box.y + box.sy / 2 then
				return false
			end
		end
	end
	return true
end

local solids: { [string]: { Box } } = {}

-- The invisible collision of a map's placements; boxes nobody can reach (inside the rock) are left out.
function CaveModels.solids(mapId: string): { Box }
	local cached = solids[mapId]
	if cached then
		return cached
	end
	local out: { Box } = {}
	local map, T = Data.maps[mapId], CaveTerrain.get(mapId)
	if map and T then
		for _, place in map.place do
			for _, b in CaveModels.model(place.model).collide do
				local x, y, z = CaveModels.point(place, { (b[1] + b[4]) / 2, (b[2] + b[5]) / 2, (b[3] + b[6]) / 2 })
				local box: Box = {
					x = x,
					y = y,
					z = z,
					sx = (b[4] - b[1]) * place.s[1],
					sy = (b[6] - b[3]) * place.s[3],
					sz = (b[5] - b[2]) * place.s[2],
					rot = place.rot,
					model = place.model,
				}
				if not buried(T, box) then
					table.insert(out, box)
				end
			end
		end
	end
	solids[mapId] = out
	return out
end

-- Studs from the map point to the box's side seen from above (0 inside).
function CaveModels.distance(box: Box, x: number, z: number): number
	local a = math.rad(box.rot)
	local c, s = math.cos(a), math.sin(a)
	local dx, dz = x - box.x, z - box.z
	local ox = math.max(math.abs(dx * c - dz * s) - box.sx / 2, 0)
	local oz = math.max(math.abs(dx * s + dz * c) - box.sz / 2, 0)
	return math.sqrt(ox * ox + oz * oz)
end

-- The map's light preset (Data/Maps `lighting`) with the models' own over it.
function CaveModels.lighting<T>(mapId: string, base: T): T
	local map = Data.maps[mapId]
	if not map then
		return base
	end
	local out = table.clone(base :: any)
	for key, value in map.light :: any do
		out[key] = value
	end
	return out :: any
end

return CaveModels

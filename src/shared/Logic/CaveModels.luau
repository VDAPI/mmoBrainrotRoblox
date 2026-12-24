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

-- The map point of the model's Blender point.
function CaveModels.point(place: Data.Place, p: { number }): (number, number, number)
	local x, y, z = p[1] * place.s[1], p[2] * place.s[2], p[3] * place.s[3]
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

-- 2026-12-24 (59 screenshots of the game): what the engine shows for the drawn colour. Bones, eggs, caps and paper of
-- SmoothPlastic stood flat beside the textured rock, and whatever is bright in a lit room burnt out to white: they take
-- a texture by the last words of their part, dyed cloth fades a little, and colours over KNEE give way to it.
local GRAIN: { [string]: string } = {
	bone = "Limestone",
	bone_d = "Limestone",
	kosc = "Limestone",
	tusk = "Limestone",
	tusk_d = "Limestone",
	pale = "Limestone",
	pale_d = "Limestone",
	cap = "Sand",
	cap2 = "Sand",
	comb = "Sand",
	egg = "Sand",
	jajo = "Sand",
	jajo_b = "Sand",
	wylinka = "Sand",
	scale = "Slate",
	paper = "Fabric",
	papier = "Fabric",
	plotno = "Fabric",
	pajeczyna = "Fabric",
	feather = "Fabric",
}
local BARE = { Neon = true, Glass = true, Ice = true, Snow = true } :: { [string]: boolean }
CaveModels.KNEE = 0.48 -- the brightness (highest channel) from which a colour is dimmed
local ABOVE = 0.32 -- the share kept of what is over it
local CLOTH = 0.82 -- the saturation of dyed cloth

function CaveModels.material(part: string, m: string): string
	if m ~= "SmoothPlastic" then
		return m
	end
	return GRAIN[part] or GRAIN[string.match(part, "([^_]+)$") or ""] or m
end

-- The colour (0..1 channels) shown for `r, g, b` on the material.
function CaveModels.tone(r: number, g: number, b: number, m: string): (number, number, number)
	if BARE[m] then
		return r, g, b
	end
	if m == "Fabric" then
		local grey = 0.3 * r + 0.59 * g + 0.11 * b
		r, g, b = grey + (r - grey) * CLOTH, grey + (g - grey) * CLOTH, grey + (b - grey) * CLOTH
	end
	local top = math.max(r, g, b)
	if top > CaveModels.KNEE then
		local k = (CaveModels.KNEE + (top - CaveModels.KNEE) * ABOVE) / top
		return r * k, g * k, b * k
	end
	return r, g, b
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
-- own lights stand along the walls. One light reaches 60 studs, so the great halls get three, round the middle.
CaveModels.FILL = { range = 60, up = 0.6, top = 28, great = 70, ring = 0.5 }
function CaveModels.fills(mapId: string): { { p: { number }, color: string, range: number, brightness: number } }
	local map, T = Data.maps[mapId], CaveTerrain.get(mapId)
	local out = {}
	local fill = map and map.fill
	if fill and T then
		local spec = CaveModels.FILL
		for _, room in T.rooms do
			local great = room.role ~= "niche" and room.r >= spec.great
			for k = 1, if great then 3 else 1 do
				local a = k * math.pi * 2 / 3
				local out3 = if great then room.r * spec.ring else 0
				local x, z = room.x + math.cos(a) * out3, room.z + math.sin(a) * out3
				local floor = T.floor(x, z) or T.floor(room.x, room.z) or 0
				table.insert(out, {
					p = { x, floor + math.min(room.h * spec.up, spec.top), z },
					color = fill.color,
					range = spec.range,
					brightness = fill.brightness * if great then 0.8 else 1,
				})
			end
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

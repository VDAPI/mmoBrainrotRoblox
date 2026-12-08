--!strict
-- Relief picture of a map's land (2026-12-08, owner: "mapa jest nadal kwadratowa na podglądzie M": the painted maps
-- show the old square regions). The world map and the minimap draw the land as it is built, from the same pure
-- terrain the server writes (Logic/MeadowsTerrain, Logic/RegionTerrain): every pixel gets the map's colour of its
-- surface material (Data/MapLooks.terrainColorsOf, softened over its neighbours so the dithered materials read as
-- mottled ground, not as noise), light from the north-west by its slope, water by its depth, and the cliffs and
-- mountains past the land's free edge (Logic/MapRim) toned to one dim stone grey under a dark outline, so the shape of the land,
-- its canyons, lakes and peaks read at a glance. Pure (Lune): the client spreads a job over frames
-- (UI/MapReliefState) and shows the bytes in an EditableImage; tools can render a whole map at once.
-- The picture is the square of the map's sketch (map-relative, centred; row 0 = north, -Z), RGBA bytes.
-- Two passes: 1 samples a grid one point wider than the picture on every side (height, surface colour, water depth,
-- distance to the edge; the material reads the slope behind the point, all it knows yet), 2 lights every pixel by
-- the heights round it and writes it.

local MapLooks = require("../Data/MapLooks")
local Maps = require("../Data/Maps")
local MeadowsTerrain = require("./MeadowsTerrain")
local RegionTerrain = require("./RegionTerrain")

local MapRelief = {}

-- What a relief needs from a terrain: one sample per point (height and the column record), the surface material of
-- a sampled column and the water over it.
export type Source = {
	sample: (x: number, z: number) -> (number, any),
	materialAt: (x: number, z: number, h: number, slope: number, info: any) -> string,
	waterOf: (h: number, info: any) -> number?,
}

export type Job = {
	mapId: string,
	size: number, -- pixels per side
	x0: number, -- map-relative north-west corner of the square
	z0: number,
	step: number, -- studs per pixel
	pixels: buffer, -- RGBA, size * size * 4 bytes, row by row from the north
	done: boolean,
	-- work in progress: pass 1 or 2 and the next point / pixel of it; the sampled grid ((size + 2)^2 points, the
	-- picture's pixels plus a border): heights, surface colours (RGB bytes), water depth, signed distance to the edge
	pass: number,
	cursor: number,
	source: Source,
	colors: { [string]: { number } },
	heights: buffer?,
	ground: buffer?,
	water: buffer?,
	rim: buffer?,
}

MapRelief.WORK = 16 -- points or pixels between two looks at the deadline (a phone: well under a millisecond)

-- Light from the north-west, 45 degrees up (map x east, z south): towards the light.
local LX, LY, LZ = -0.5, math.sqrt(0.5), -0.5
local EXAGGERATION = 2.4 -- slopes steepened for the light, so gentle hills still read at map scale
local AMBIENT = 0.42
local FLAT = AMBIENT + (1 - AMBIENT) * LY -- light of flat ground: brightness 1
local SHALLOW = { 0.33, 0.55, 0.73 }
local DEEP = { 0.14, 0.29, 0.47 }
local DEEP_AT = 8 -- studs of water for the deep colour
local EDGE_TONE = 0.72 -- the cliffs and mountains past the edge: their ground this much towards one stone grey (the
-- relief still shows their shape; snow, rock and grass patches there would only be noise)
local MOUNTAIN = { 0.5, 0.5, 0.49 }
local EDGE_DIM = 0.36 -- and darker by this much far from the edge
local EDGE_FADE = 36 -- studs past the edge where both are full
local OUTLINE = 0.68 -- brightness of the outline pixels along the edge
local TONE_LIFT, TONE_SPAN = 0.05, 0.88 -- tone curve: no pure black nor white under the map's symbols
local FALLBACK = { 0.42, 0.42, 0.42 }
local NO_RIM = -1e9

local function smoothstep(t: number): number
	local c = math.clamp(t, 0, 1)
	return c * c * (3 - 2 * c)
end

local function rgb(hex: string): { number }
	local h = string.gsub(hex, "#", "")
	return {
		(tonumber(string.sub(h, 1, 2), 16) or 0) / 255,
		(tonumber(string.sub(h, 3, 4), 16) or 0) / 255,
		(tonumber(string.sub(h, 5, 6), 16) or 0) / 255,
	}
end

-- The terrain of a map with a height function the relief can read (the Meadows and the shaped regions), else nil.
function MapRelief.source(mapId: string): Source?
	if mapId == "meadows" then
		return {
			sample = MeadowsTerrain.sample,
			materialAt = MeadowsTerrain.materialAt,
			waterOf = MeadowsTerrain.waterOf,
		}
	end
	local region = RegionTerrain.get(mapId)
	if region then
		return { sample = region.sample, materialAt = region.materialAt, waterOf = region.waterOf }
	end
	return nil
end

function MapRelief.has(mapId: string): boolean
	return Maps.get(mapId) ~= nil and MapRelief.source(mapId) ~= nil
end

-- The square a relief covers: map-relative north-west corner and side (the sketch's square, centred on the map).
function MapRelief.frame(mapId: string): (number, number, number)
	local map = Maps.get(mapId)
	local side = if map then math.max(map.size.x, map.size.z) else 0
	return -side / 2, -side / 2, side
end

-- A relief of `size` pixels per side for `mapId`, nothing rendered yet (nil for a map without a terrain to read).
function MapRelief.new(mapId: string, size: number): Job?
	local source = MapRelief.source(mapId)
	if not source or not Maps.get(mapId) or size < 2 then
		return nil
	end
	local x0, z0, side = MapRelief.frame(mapId)
	local colors = {}
	for material, hex in MapLooks.terrainColorsOf(mapId) do
		colors[material] = rgb(hex)
	end
	local points = (size + 2) * (size + 2)
	return {
		mapId = mapId,
		size = size,
		x0 = x0,
		z0 = z0,
		step = side / size,
		pixels = buffer.create(size * size * 4),
		done = false,
		pass = 1,
		cursor = 0,
		source = source,
		colors = colors,
		heights = buffer.create(points * 4),
		ground = buffer.create(points * 3),
		water = buffer.create(points * 4),
		rim = buffer.create(points * 4),
	}
end

-- Pass 1: the grid point `p` (row-major over size + 2 columns; point (1, 1) is pixel (0, 0)).
local function samplePoint(job: Job, p: number)
	local n = job.size + 2
	local gi, gj = p % n, p // n
	local step = job.step
	local x = job.x0 + (gi - 0.5) * step
	local z = job.z0 + (gj - 0.5) * step
	local source = job.source
	local heights = job.heights :: buffer
	local h, info = source.sample(x, z)
	buffer.writef32(heights, p * 4, h)
	-- the slope behind the point (left and up are sampled already): enough for rock on cliffs and steep slopes
	local gx = if gi > 0 then (h - buffer.readf32(heights, (p - 1) * 4)) / step else 0
	local gz = if gj > 0 then (h - buffer.readf32(heights, (p - n) * 4)) / step else 0
	local base = job.colors[source.materialAt(x, z, h, math.sqrt(gx * gx + gz * gz), info)] or FALLBACK
	local ground = job.ground :: buffer
	buffer.writeu8(ground, p * 3, math.floor(base[1] * 255 + 0.5))
	buffer.writeu8(ground, p * 3 + 1, math.floor(base[2] * 255 + 0.5))
	buffer.writeu8(ground, p * 3 + 2, math.floor(base[3] * 255 + 0.5))
	local surface = source.waterOf(h, info)
	buffer.writef32(job.water :: buffer, p * 4, if surface and surface > h then surface - h else 0)
	buffer.writef32(job.rim :: buffer, p * 4, if type(info.rim) == "number" then math.max(info.rim, NO_RIM) else NO_RIM)
end

-- Pixel noise (0..1), the same for a pixel every time: a faint grain so flat colour does not look printed.
local function grain(i: number, j: number): number
	local v = math.sin(i * 12.9898 + j * 78.233) * 43758.5453
	return v - math.floor(v)
end

local KERNEL = {
	{ -1, -1, 1 },
	{ 0, -1, 2 },
	{ 1, -1, 1 },
	{ -1, 0, 2 },
	{ 0, 0, 4 },
	{ 1, 0, 2 },
	{ -1, 1, 1 },
	{ 0, 1, 2 },
	{ 1, 1, 1 },
}

-- Pass 2: pixel `q` (row-major over size columns).
local function shadePixel(job: Job, q: number)
	local size = job.size
	local n = size + 2
	local i, j = q % size, q // size
	local p = (j + 1) * n + (i + 1)
	local heights = job.heights :: buffer
	local ground = job.ground :: buffer
	local water = job.water :: buffer
	local depth = buffer.readf32(water, p * 4)
	local rim = buffer.readf32(job.rim :: buffer, p * 4)
	local edge = if rim > 0 then smoothstep(rim / EDGE_FADE) else 0
	local r, g, b
	if depth > 0 then
		local t = smoothstep(depth / DEEP_AT)
		r = SHALLOW[1] + (DEEP[1] - SHALLOW[1]) * t
		g = SHALLOW[2] + (DEEP[2] - SHALLOW[2]) * t
		b = SHALLOW[3] + (DEEP[3] - SHALLOW[3]) * t
	else
		-- the ground's colour softened over its dry neighbours (3 x 3, centre-weighted)
		local sr, sg, sb, sw = 0, 0, 0, 0
		for _, k in KERNEL do
			local o = p + k[2] * n + k[1]
			if buffer.readf32(water, o * 4) <= 0 then
				local w = k[3]
				sr += buffer.readu8(ground, o * 3) * w
				sg += buffer.readu8(ground, o * 3 + 1) * w
				sb += buffer.readu8(ground, o * 3 + 2) * w
				sw += w
			end
		end
		r, g, b = sr / sw / 255, sg / sw / 255, sb / sw / 255
		if edge > 0 then
			local k = EDGE_TONE * edge
			r, g, b = r + (MOUNTAIN[1] - r) * k, g + (MOUNTAIN[2] - g) * k, b + (MOUNTAIN[3] - b) * k
		end
		local step = job.step
		local gx = (buffer.readf32(heights, (p + 1) * 4) - buffer.readf32(heights, (p - 1) * 4)) / (2 * step)
		local gz = (buffer.readf32(heights, (p + n) * 4) - buffer.readf32(heights, (p - n) * 4)) / (2 * step)
		local nx, nz = -gx * EXAGGERATION, -gz * EXAGGERATION
		local dot = (nx * LX + LY + nz * LZ) / math.sqrt(nx * nx + 1 + nz * nz)
		local light = math.clamp((AMBIENT + (1 - AMBIENT) * math.max(dot, 0)) / FLAT, 0.42, 1.32)
		r, g, b = r * light, g * light, b * light
	end
	-- past the free edge: the cliffs and mountains go dark (grey above); the edge itself gets an outline
	if edge > 0 then
		local dim = 1 - EDGE_DIM * edge
		r, g, b = r * dim, g * dim, b * dim
	end
	if math.abs(rim) < job.step * 0.75 then
		r, g, b = r * OUTLINE, g * OUTLINE, b * OUTLINE
	end
	local noise = 0.97 + 0.06 * grain(i, j)
	local o = q * 4
	local pixels = job.pixels
	buffer.writeu8(pixels, o, math.clamp(math.floor((TONE_LIFT + TONE_SPAN * r * noise) * 255 + 0.5), 0, 255))
	buffer.writeu8(pixels, o + 1, math.clamp(math.floor((TONE_LIFT + TONE_SPAN * g * noise) * 255 + 0.5), 0, 255))
	buffer.writeu8(pixels, o + 2, math.clamp(math.floor((TONE_LIFT + TONE_SPAN * b * noise) * 255 + 0.5), 0, 255))
	buffer.writeu8(pixels, o + 3, 255)
end

-- Renders until `deadline` (os.clock()) or the end; true once the picture is whole. Safe to call again and again.
function MapRelief.step(job: Job, deadline: number): boolean
	if job.done then
		return true
	end
	local points = (job.size + 2) * (job.size + 2)
	local pixels = job.size * job.size
	local work = 0
	while true do
		work += 1
		if work % MapRelief.WORK == 0 and os.clock() >= deadline then
			return false
		end
		if job.pass == 1 then
			samplePoint(job, job.cursor)
			job.cursor += 1
			if job.cursor >= points then
				job.pass, job.cursor = 2, 0
			end
		else
			shadePixel(job, job.cursor)
			job.cursor += 1
			if job.cursor >= pixels then
				break
			end
		end
	end
	job.heights, job.ground, job.water, job.rim = nil, nil, nil, nil
	job.done = true
	return true
end

-- Share of the work done (0..1): pass 1 is nearly all of it.
function MapRelief.progress(job: Job): number
	if job.done then
		return 1
	end
	local points = (job.size + 2) * (job.size + 2)
	if job.pass == 1 then
		return 0.95 * job.cursor / points
	end
	return 0.95 + 0.05 * job.cursor / (job.size * job.size)
end

-- The whole picture at once (tools, tests), nil for a map without a terrain to read.
function MapRelief.render(mapId: string, size: number): buffer?
	local job = MapRelief.new(mapId, size)
	if not job then
		return nil
	end
	MapRelief.step(job, math.huge)
	return job.pixels
end

return MapRelief

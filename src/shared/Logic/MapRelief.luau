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
-- S3 painted map (audit R01 mapa-okno P2, style C "chłodny zmierzch"): the materials get the map paint
-- (Data/MapLooks.mapPaintOf), the light is warm on the north-west slopes and a navy dusk in the shadows, forests get
-- embossed crowns, the high peaks snow caps, water a light foam along the shore and a wave line off it, coasts and the
-- land's outline an ink line, the whole a soft mottle and paper grain (all deterministic hash noise of the position).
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
	-- work in progress: pass 1 or 2 and the next point / pixel of it; the sampled grid ((size + 2 * BORDER)^2 points, the
	-- picture's pixels plus a border): heights, surface colours (RGB bytes), water depth, signed distance to the edge
	pass: number,
	cursor: number,
	source: Source,
	colors: { [string]: { number } },
	heights: buffer?,
	ground: buffer?,
	water: buffer?,
	rim: buffer?,
	forest: buffer?, -- S3: 1 where the material is a forest floor
	snow: number, -- S3: studs high where the snow caps start
}

MapRelief.WORK = 16 -- points or pixels between two looks at the deadline (a phone: well under a millisecond)

-- S3 painted map: the sampled grid reaches BORDER points past the picture on every side (the softened ground reads two
-- points round a pixel, the wave line off a shore three).
local BORDER = 3

-- Light from the north-west, 45 degrees up (map x east, z south): towards the light.
local LX, LY, LZ = -0.5, math.sqrt(0.5), -0.5
local EXAGGERATION = 2.4 -- slopes steepened for the light, so gentle hills still read at map scale
local AMBIENT = 0.42
local FLAT = AMBIENT + (1 - AMBIENT) * LY -- light of flat ground: brightness 1
local SHADOW_TINT = 0.5 -- the darkest slopes this much towards the navy shadow colour (soft, never black)
local LIGHT_TINT = 0.55 -- the brightest slopes this much towards the warm light colour
local DEEP_AT = 8 -- studs of water for the deep colour
local EDGE_TONE = 0.7 -- the cliffs and mountains past the edge: their ground this much towards the mountain slate
local EDGE_DIM = 0.22 -- and darker by this much far from the edge
local EDGE_FADE = 36 -- studs past the edge where both are full
local RIM_SOFT = 0.4 -- and their slopes this much gentler for the light
local SNOW_SOFT = 16 -- studs of the snow caps' soft lower edge (their height: Data/MapLooks.reliefSnowOf)
local INK = 0.78 -- the land's outline: this much towards the ink colour, its soft shadow outside a quarter of that
local COAST_INK = 0.42 -- dry pixels along water
local FOAM, WAVE = 0.55, 0.3 -- shore foam on the water's first pixel, the wave line three pixels off the shore
local FOREST_TEX = 0.2 -- light and shade of the forest crowns (where leafy ground dominates)
local CROWN = 11 -- studs per crown cell
local MOTTLE, MOTTLE_CELL = 0.07, 46 -- painted unevenness of the ground: share, studs per cell
local PAPER, PAPER_CELL = 0.035, 150 -- paper blotches
local GRAIN = 0.05 -- paper grain per pixel
local VIGNETTE = 0.22 -- darker towards the picture's border, only past the land's edge
local TONE_LIFT, TONE_SPAN = 0.05, 0.88 -- tone curve: no pure black nor white under the map's symbols
local FALLBACK = { 0.42, 0.42, 0.42 }
local NO_RIM = -1e9
local FOREST: { [string]: boolean } = { LeafyGrass = true }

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

local PAL = MapLooks.relief
local SHALLOW, DEEP, FOAM_C = rgb(PAL.shallow), rgb(PAL.deep), rgb(PAL.foam)
local SHADOW, LIGHT = rgb(PAL.shadow), rgb(PAL.light)
local MOUNTAIN, SNOW, INK_C = rgb(PAL.mountain), rgb(PAL.snow), rgb(PAL.ink)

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
	for material, hex in MapLooks.mapPaintOf(mapId) do
		colors[material] = rgb(hex)
	end
	local n = size + 2 * BORDER
	local points = n * n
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
		forest = buffer.create(points),
		snow = MapLooks.reliefSnowOf(mapId),
	}
end

-- Pass 1: the grid point `p` (row-major over size + 2 * BORDER columns; point (BORDER, BORDER) is pixel (0, 0)).
local function samplePoint(job: Job, p: number)
	local n = job.size + 2 * BORDER
	local gi, gj = p % n, p // n
	local step = job.step
	local x = job.x0 + (gi - BORDER + 0.5) * step
	local z = job.z0 + (gj - BORDER + 0.5) * step
	local source = job.source
	local heights = job.heights :: buffer
	local h, info = source.sample(x, z)
	buffer.writef32(heights, p * 4, h)
	-- the slope behind the point (left and up are sampled already): enough for rock on cliffs and steep slopes
	local gx = if gi > 0 then (h - buffer.readf32(heights, (p - 1) * 4)) / step else 0
	local gz = if gj > 0 then (h - buffer.readf32(heights, (p - n) * 4)) / step else 0
	local material = source.materialAt(x, z, h, math.sqrt(gx * gx + gz * gz), info)
	local base = job.colors[material] or FALLBACK
	local ground = job.ground :: buffer
	buffer.writeu8(ground, p * 3, math.floor(base[1] * 255 + 0.5))
	buffer.writeu8(ground, p * 3 + 1, math.floor(base[2] * 255 + 0.5))
	buffer.writeu8(ground, p * 3 + 2, math.floor(base[3] * 255 + 0.5))
	buffer.writeu8(job.forest :: buffer, p, if FOREST[material] then 1 else 0)
	local surface = source.waterOf(h, info)
	buffer.writef32(job.water :: buffer, p * 4, if surface and surface > h then surface - h else 0)
	buffer.writef32(job.rim :: buffer, p * 4, if type(info.rim) == "number" then math.max(info.rim, NO_RIM) else NO_RIM)
end

-- Hash of a lattice cell (0..1), the same every time (no randomness per frame or per render).
local function hash(i: number, j: number): number
	local v = math.sin(i * 12.9898 + j * 78.233) * 43758.5453
	return v - math.floor(v)
end

-- Smooth value noise (0..1) at (x, z) in cells.
local function noise(x: number, z: number): number
	local ix, iz = math.floor(x), math.floor(z)
	local fx, fz = x - ix, z - iz
	fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
	local a = hash(ix, iz)
	local b = hash(ix + 1, iz)
	local c = hash(ix, iz + 1)
	local d = hash(ix + 1, iz + 1)
	local top = a + (b - a) * fx
	return top + (c + (d - c) * fx - top) * fz
end

-- The softened ground: centre, the 8 round it and 4 two points away (centre-weighted), dry points only.
local KERNEL = {
	{ 0, 0, 4 },
	{ -1, 0, 2 },
	{ 1, 0, 2 },
	{ 0, -1, 2 },
	{ 0, 1, 2 },
	{ -1, -1, 1 },
	{ 1, -1, 1 },
	{ -1, 1, 1 },
	{ 1, 1, 1 },
	{ -2, 0, 1 },
	{ 2, 0, 1 },
	{ 0, -2, 1 },
	{ 0, 2, 1 },
}

local function mix(r: number, g: number, b: number, c: { number }, k: number): (number, number, number)
	return r + (c[1] - r) * k, g + (c[2] - g) * k, b + (c[3] - b) * k
end

-- Pass 2: pixel `q` (row-major over size columns).
local function shadePixel(job: Job, q: number)
	local size = job.size
	local n = size + 2 * BORDER
	local i, j = q % size, q // size
	local p = (j + BORDER) * n + (i + BORDER)
	local heights = job.heights :: buffer
	local ground = job.ground :: buffer
	local water = job.water :: buffer
	local step = job.step
	local depth = buffer.readf32(water, p * 4)
	local rim = buffer.readf32(job.rim :: buffer, p * 4)
	local edge = if rim > 0 then smoothstep(rim / EDGE_FADE) else 0
	-- map-relative position of the pixel (the painted textures sit on the land, not on the picture)
	local x = job.x0 + (i + 0.5) * step
	local z = job.z0 + (j + 0.5) * step
	local r, g, b
	if depth > 0 then
		local t = smoothstep(depth / DEEP_AT)
		r, g, b = mix(SHALLOW[1], SHALLOW[2], SHALLOW[3], DEEP, t)
		-- foam on the first pixel off the shore, a faint wave line three pixels out
		local wet = function(o: number): boolean
			return buffer.readf32(water, o * 4) > 0
		end
		if not (wet(p - 1) and wet(p + 1) and wet(p - n) and wet(p + n)) then
			r, g, b = mix(r, g, b, FOAM_C, FOAM)
		elseif
			wet(p - 2)
			and wet(p + 2)
			and wet(p - 2 * n)
			and wet(p + 2 * n)
			and not (wet(p - 3) and wet(p + 3) and wet(p - 3 * n) and wet(p + 3 * n))
		then
			r, g, b = mix(r, g, b, FOAM_C, WAVE)
		end
		-- a calm sheen across the water
		local sheen = (noise(x / 60, z / 18) - 0.5) * 0.08
		r, g, b = r * (1 + sheen), g * (1 + sheen), b * (1 + sheen)
	else
		-- the ground's colour softened over its dry neighbours; the share of forest among them
		local forest = job.forest :: buffer
		local sr, sg, sb, sw, sf = 0, 0, 0, 0, 0
		local coast = false
		for _, k in KERNEL do
			local o = p + k[2] * n + k[1]
			if buffer.readf32(water, o * 4) <= 0 then
				local w = k[3]
				sr += buffer.readu8(ground, o * 3) * w
				sg += buffer.readu8(ground, o * 3 + 1) * w
				sb += buffer.readu8(ground, o * 3 + 2) * w
				sf += buffer.readu8(forest, o) * w
				sw += w
			elseif k[3] == 2 then
				coast = true -- a direct neighbour is water
			end
		end
		r, g, b = sr / sw / 255, sg / sw / 255, sb / sw / 255
		-- painted unevenness: a broad, soft mottle of the ground
		local m = (noise(x / MOTTLE_CELL, z / MOTTLE_CELL) - 0.5) * 2 * MOTTLE
		r, g, b = r * (1 + m), g * (1 + m * 0.8), b * (1 + m * 0.5)
		-- forest crowns: an embossed noise (lit on the north-west side of every crown) where leafy ground dominates
		local woods = smoothstep((sf / sw - 0.4) / 0.4)
		if woods > 0 then
			local cx, cz = x / CROWN, z / CROWN
			local crown = noise(cx, cz)
			local lit = crown - noise(cx + 0.28, cz + 0.28)
			local f = 1 + woods * FOREST_TEX * (lit * 2.2 + (crown - 0.5) * 0.8) - woods * 0.08
			r, g, b = r * f, g * f, b * f
		end
		local h = buffer.readf32(heights, p * 4)
		if edge > 0 then
			r, g, b = mix(r, g, b, MOUNTAIN, EDGE_TONE * edge)
		end
		-- snow caps on the high peaks, their lower edge broken by the noise
		local snow = smoothstep((h - job.snow) / SNOW_SOFT + (noise(x / 30, z / 30) - 0.5) * 0.9)
		if snow > 0 then
			r, g, b = mix(r, g, b, SNOW, snow)
		end
		-- light from the north-west: warm on the lit slopes, the navy of a dusk shadow on the others
		local gx = (buffer.readf32(heights, (p + 1) * 4) - buffer.readf32(heights, (p - 1) * 4)) / (2 * step)
		local gz = (buffer.readf32(heights, (p + n) * 4) - buffer.readf32(heights, (p - n) * 4)) / (2 * step)
		if edge > 0 then
			-- the rough mountains past the edge: a wider, gentler slope (broad painted masses, not crumpled paper)
			local wx = (buffer.readf32(heights, (p + 2) * 4) - buffer.readf32(heights, (p - 2) * 4)) / (4 * step)
			local wz = (buffer.readf32(heights, (p + 2 * n) * 4) - buffer.readf32(heights, (p - 2 * n) * 4))
				/ (4 * step)
			local k = edge * RIM_SOFT
			gx, gz = (gx + (wx - gx) * edge) * (1 - k), (gz + (wz - gz) * edge) * (1 - k)
		end
		local nx, nz = -gx * EXAGGERATION, -gz * EXAGGERATION
		local dot = (nx * LX + LY + nz * LZ) / math.sqrt(nx * nx + 1 + nz * nz)
		local light = math.clamp((AMBIENT + (1 - AMBIENT) * math.max(dot, 0)) / FLAT, 0.42, 1.32)
		if light < 1 then
			local k = (1 - light) / 0.58
			r, g, b = mix(r * light, g * light, b * light, SHADOW, SHADOW_TINT * k)
		else
			local k = (light - 1) / 0.32
			local lr, lg, lb = r * light, g * light, b * light
			r, g, b =
				lr * (1 + (LIGHT[1] - 1) * LIGHT_TINT * k),
				lg * (1 + (LIGHT[2] - 1) * LIGHT_TINT * k),
				lb * (1 + (LIGHT[3] - 1) * LIGHT_TINT * k)
		end
		if coast then
			r, g, b = mix(r, g, b, INK_C, COAST_INK)
		end
	end
	-- past the free edge: the mountains a little darker, the picture's border darker still (a vignette)
	if edge > 0 then
		local u, v = (i + 0.5) / size * 2 - 1, (j + 0.5) / size * 2 - 1
		local far = smoothstep((math.max(math.abs(u), math.abs(v)) - 0.7) / 0.3)
		local dim = 1 - EDGE_DIM * edge - VIGNETTE * far * edge
		r, g, b = r * dim, g * dim, b * dim
	end
	-- the land's outline in ink, a soft shadow of it on the outer side
	local line = math.abs(rim)
	if line < step * 0.8 then
		r, g, b = mix(r, g, b, INK_C, INK)
	elseif rim > 0 and rim < step * 2.2 then
		r, g, b = mix(r, g, b, INK_C, INK * 0.25)
	end
	-- paper: soft blotches and a fine grain
	local paper = 1 + (noise(x / PAPER_CELL + 17, z / PAPER_CELL) - 0.5) * 2 * PAPER + (hash(i, j) - 0.5) * GRAIN
	local o = q * 4
	local pixels = job.pixels
	buffer.writeu8(pixels, o, math.clamp(math.floor((TONE_LIFT + TONE_SPAN * r * paper) * 255 + 0.5), 0, 255))
	buffer.writeu8(pixels, o + 1, math.clamp(math.floor((TONE_LIFT + TONE_SPAN * g * paper) * 255 + 0.5), 0, 255))
	buffer.writeu8(pixels, o + 2, math.clamp(math.floor((TONE_LIFT + TONE_SPAN * b * paper) * 255 + 0.5), 0, 255))
	buffer.writeu8(pixels, o + 3, 255)
end

-- Renders until `deadline` (os.clock()) or the end; true once the picture is whole. Safe to call again and again.
function MapRelief.step(job: Job, deadline: number): boolean
	if job.done then
		return true
	end
	local points = (job.size + 2 * BORDER) * (job.size + 2 * BORDER)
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
	job.heights, job.ground, job.water, job.rim, job.forest = nil, nil, nil, nil, nil
	job.done = true
	return true
end

-- Share of the work done (0..1): pass 1 is nearly all of it.
function MapRelief.progress(job: Job): number
	if job.done then
		return 1
	end
	local points = (job.size + 2 * BORDER) * (job.size + 2 * BORDER)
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

--!strict
-- Preview of the map relief (Logic/MapRelief) as the world map and the minimap draw it, without Studio (S3 painted
-- map, audit R01 mapa-okno P2). Run from the repository root:
--   lune run tools/maps/relief_png.luau <outDir> [size] [tag]
-- Writes <outDir>/<map>-<tag>.ppm for every region (size px a side, default 512), the same with the generator's sketch
-- on top (<map>-<tag>-sketch.ppm, roads, buildings, walls drawn roughly as UI/MapSketch does over a relief), and
-- <outDir>/world-<tag>.ppm: the regions placed by Data/WorldLayout.PROTO_OFFSETS (open world on) on a dusk-blue
-- ground, the city as a stone square. tools/maps/relief_png.py turns them into PNG.

local fs = require("@lune/fs")
local process = require("@lune/process")

local Maps = require("../../src/shared/Data/Maps")
local MapRelief = require("../../src/shared/Logic/MapRelief")
local WorldGen = require("../../src/shared/Logic/WorldGen")
local WorldLayout = require("../../src/shared/Data/WorldLayout")

local args = process.args
local outDir = args[1] or "relief-out"
local size = math.floor(tonumber(args[2]) or 512)
local tag = args[3] or "after"
if not fs.isDir(outDir) then
	fs.writeDir(outDir)
end

local REGIONS = { "meadows", "duskwood", "ashen", "frostpeak" }

local function ppm(path: string, w: number, h: number, rgba: buffer)
	local out = buffer.create(w * h * 3)
	for p = 0, w * h - 1 do
		buffer.writeu8(out, p * 3, buffer.readu8(rgba, p * 4))
		buffer.writeu8(out, p * 3 + 1, buffer.readu8(rgba, p * 4 + 1))
		buffer.writeu8(out, p * 3 + 2, buffer.readu8(rgba, p * 4 + 2))
	end
	fs.writeFile(path, `P6\n{w} {h}\n255\n` .. buffer.tostring(out))
end

-- Rough sketch overlay (mirrors the over-relief kinds of UI/MapSketch: road with a dark casing, roofs, walls).
local function hex(h: string): (number, number, number)
	return tonumber(string.sub(h, 2, 3), 16) or 0,
		tonumber(string.sub(h, 4, 5), 16) or 0,
		tonumber(string.sub(h, 6, 7), 16) or 0
end
local STYLE: { [string]: { fill: string, alpha: number, casing: string? } } = {
	path = { fill = "#BE9A5C", alpha = 0.95, casing = "#4A3420" },
	bridge = { fill = "#B08250", alpha = 1, casing = "#3A2818" },
	building = { fill = "#4B3A35", alpha = 1, casing = "#1E1612" },
	wall = { fill = "#8E8C88", alpha = 1, casing = "#2A2824" },
	plaza = { fill = "#A79E86", alpha = 0.55 },
	forest = { fill = "#1C3226", alpha = 0.3 },
	field = { fill = "#B49A5A", alpha = 0.3 },
	garden = { fill = "#4E6E36", alpha = 0.3 },
	ruins = { fill = "#7E7B76", alpha = 0.6, casing = "#3A3834" },
	arena = { fill = "#A79E86", alpha = 0.6, casing = "#3A3834" },
	ritual = { fill = "#5A3A6E", alpha = 0.5 },
	elderTree = { fill = "#3B2A1F", alpha = 1 },
}
local LAND = {
	hill = true,
	floor = true,
	water = true,
	marsh = true,
	ravine = true,
	ravineWall = true,
	quarry = true,
	quarryMid = true,
	quarryDeep = true,
	lava = true,
	plateau = true,
	cliff = true,
	basin = true,
	crack = true,
	dune = true,
	mesa = true,
	crag = true,
	drylake = true,
	ice = true,
	glacier = true,
	moraine = true,
	crevasse = true,
	ridge = true,
	spire = true,
}

local function blend(pixels: buffer, w: number, i: number, j: number, r: number, g: number, b: number, a: number)
	if i < 0 or j < 0 or i >= w or j >= w then
		return
	end
	local o = (j * w + i) * 4
	buffer.writeu8(pixels, o, math.floor(buffer.readu8(pixels, o) * (1 - a) + r * a + 0.5))
	buffer.writeu8(pixels, o + 1, math.floor(buffer.readu8(pixels, o + 1) * (1 - a) + g * a + 0.5))
	buffer.writeu8(pixels, o + 2, math.floor(buffer.readu8(pixels, o + 2) * (1 - a) + b * a + 0.5))
end

-- Fills a rotated rectangle (centre cx, cz, sides w x h, angle deg) in pixel space.
local function rect(
	pixels: buffer,
	w: number,
	cx: number,
	cz: number,
	rw: number,
	rh: number,
	deg: number,
	color: string,
	a: number
)
	local r, g, b = hex(color)
	local rad = math.rad(deg)
	local c, s = math.cos(rad), math.sin(rad)
	local reach = math.ceil(math.sqrt(rw * rw + rh * rh) / 2) + 1
	for j = math.floor(cz - reach), math.ceil(cz + reach) do
		for i = math.floor(cx - reach), math.ceil(cx + reach) do
			local dx, dz = i + 0.5 - cx, j + 0.5 - cz
			local u, v = dx * c + dz * s, -dx * s + dz * c
			if math.abs(u) <= rw / 2 and math.abs(v) <= rh / 2 then
				blend(pixels, w, i, j, r, g, b, a)
			end
		end
	end
end

local function disc(pixels: buffer, w: number, cx: number, cz: number, rad: number, color: string, a: number)
	local r, g, b = hex(color)
	for j = math.floor(cz - rad), math.ceil(cz + rad) do
		for i = math.floor(cx - rad), math.ceil(cx + rad) do
			local dx, dz = i + 0.5 - cx, j + 0.5 - cz
			if dx * dx + dz * dz <= rad * rad then
				blend(pixels, w, i, j, r, g, b, a)
			end
		end
	end
end

local function drawSketch(mapId: string, pixels: buffer, w: number)
	local gen = WorldGen.get(mapId)
	if not gen then
		return
	end
	local x0, z0, side = MapRelief.frame(mapId)
	local scale = w / side
	local shapes = {}
	for _, shape in gen.sketch() do
		local kind = shape.c
		if not LAND[kind] and string.sub(kind, 1, 7) ~= "ground:" and STYLE[kind] then
			table.insert(shapes, shape)
		end
	end
	local order = {
		forest = 1,
		field = 1,
		garden = 2,
		plaza = 3,
		path = 4,
		bridge = 5,
		ruins = 5,
		arena = 5,
		building = 6,
		wall = 7,
	}
	table.sort(shapes, function(a, b)
		return (order[a.c] or 4) < (order[b.c] or 4)
	end)
	local function px(x: number, z: number): (number, number)
		return (x - x0) * scale, (z - z0) * scale
	end
	-- two passes: the casings of every line first, so a road's fill joins over its crossings
	for pass = 1, 2 do
		for _, shape in shapes do
			local st = STYLE[shape.c]
			if shape.t == "line" and shape.p then
				local width = math.max(2, (shape.w or 4) * scale)
				local p = shape.p
				for k = 1, #p - 3, 2 do
					local ax, az = px(p[k], p[k + 1])
					local bx, bz = px(p[k + 2], p[k + 3])
					local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
					local deg = math.deg(math.atan2(bz - az, bx - ax))
					if pass == 1 and st.casing then
						rect(pixels, w, (ax + bx) / 2, (az + bz) / 2, len + width + 2, width + 2, deg, st.casing, 0.8)
					elseif pass == 2 then
						rect(pixels, w, (ax + bx) / 2, (az + bz) / 2, len + width, width, deg, st.fill, st.alpha)
					end
				end
			elseif pass == 2 and shape.t == "rect" and shape.x then
				local cx, cz = px(shape.x, shape.z)
				local rw, rh = math.max(1, shape.w * scale), math.max(1, shape.h * scale)
				if st.casing then
					rect(pixels, w, cx, cz, rw + 2, rh + 2, -(shape.r or 0), st.casing, 0.85)
				end
				rect(pixels, w, cx, cz, rw, rh, -(shape.r or 0), st.fill, st.alpha)
			elseif pass == 2 and shape.t == "circle" and shape.x then
				local cx, cz = px(shape.x, shape.z)
				disc(pixels, w, cx, cz, shape.r * scale, st.fill, st.alpha)
			end
		end
	end
end

local reliefs: { [string]: buffer } = {}
for _, mapId in REGIONS do
	local started = os.clock()
	local pixels = assert(MapRelief.render(mapId, size), mapId)
	reliefs[mapId] = pixels
	ppm(`{outDir}/{mapId}-{tag}.ppm`, size, size, pixels)
	local sketched = buffer.create(size * size * 4)
	buffer.copy(sketched, 0, pixels)
	drawSketch(mapId, sketched, size)
	ppm(`{outDir}/{mapId}-{tag}-sketch.ppm`, size, size, sketched)
	print(
		string.format(
			"%-10s %4d px  %.2f s  (%.1f us/px)",
			mapId,
			size,
			os.clock() - started,
			(os.clock() - started) / (size * size) * 1e6
		)
	)
end

-- The world: every region at its prototype offset (centre), same studs per pixel as the meadows picture.
local _, _, meadowsSide = MapRelief.frame("meadows")
local spp = meadowsSide / size -- studs per pixel
local minX, minZ, maxX, maxZ = math.huge, math.huge, -math.huge, -math.huge
local placed = {}
local function addBox(id: string, cx: number, cz: number, side: number)
	minX, minZ = math.min(minX, cx - side / 2), math.min(minZ, cz - side / 2)
	maxX, maxZ = math.max(maxX, cx + side / 2), math.max(maxZ, cz + side / 2)
	table.insert(placed, { id = id, cx = cx, cz = cz, side = side })
end
local city = assert(Maps.get("city"))
addBox("city", 0, 0, math.max(city.size.x, city.size.z))
for _, mapId in REGIONS do
	local off = assert(WorldLayout.offset(mapId, true))
	local _, _, side = MapRelief.frame(mapId)
	addBox(mapId, off.x, off.z, side)
end
local margin = 60
local W = math.ceil((maxX - minX + 2 * margin) / spp)
local H = math.ceil((maxZ - minZ + 2 * margin) / spp)
local world = buffer.create(W * H * 4)
local BG = { 0x1B, 0x22, 0x33 }
for p = 0, W * H - 1 do
	buffer.writeu8(world, p * 4, BG[1])
	buffer.writeu8(world, p * 4 + 1, BG[2])
	buffer.writeu8(world, p * 4 + 2, BG[3])
	buffer.writeu8(world, p * 4 + 3, 255)
end
for _, box in placed do
	local left = math.floor((box.cx - box.side / 2 - minX + margin) / spp)
	local top = math.floor((box.cz - box.side / 2 - minZ + margin) / spp)
	local n = math.floor(box.side / spp)
	local src = reliefs[box.id]
	local srcSize = size
	for j = 0, n - 1 do
		for i = 0, n - 1 do
			local o = ((top + j) * W + (left + i)) * 4
			if left + i >= 0 and left + i < W and top + j >= 0 and top + j < H then
				if src then
					local si = math.min(srcSize - 1, math.floor(i / n * srcSize))
					local sj = math.min(srcSize - 1, math.floor(j / n * srcSize))
					local so = (sj * srcSize + si) * 4
					-- the relief's dimmed rim mountains overlap neighbours: keep the brighter (the land) pixel
					local r, g, b = buffer.readu8(src, so), buffer.readu8(src, so + 1), buffer.readu8(src, so + 2)
					local cr, cg, cb = buffer.readu8(world, o), buffer.readu8(world, o + 1), buffer.readu8(world, o + 2)
					if r + g + b > cr + cg + cb then
						buffer.writeu8(world, o, r)
						buffer.writeu8(world, o + 1, g)
						buffer.writeu8(world, o + 2, b)
					end
				else
					buffer.writeu8(world, o, 0x7E)
					buffer.writeu8(world, o + 1, 0x7B)
					buffer.writeu8(world, o + 2, 0x76)
				end
			end
		end
	end
end
ppm(`{outDir}/world-{tag}.ppm`, W, H, world)
print(`world {W} x {H} px, {spp} studs/px`)

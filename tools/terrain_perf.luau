--!strict
-- 2026-12-24 (perf/teren): how long the height functions' terrains take, map by map, and a fingerprint of every voxel
-- they write. No Studio: the voxels of every block the server's writers write (World/TerrainWriter's loop with each
-- map's own margins, tops and seams) are worked out and thrown away; Terrain:WriteVoxels itself is not measured.
--   lune run tools/terrain_perf.luau                    every map: blocks, columns, seconds by phase
--   lune run tools/terrain_perf.luau ashen meadows      only these (city, meadows, duskwood, ashen, frostpeak, coast,
--                                                       the lands, passes, filler, caves or a cave's / dungeon's id)
--   ... every=8                                         every 8th block only (seconds scaled up to the whole map)
--   ... layers                                          a region's cost by layer: the seconds saved by leaving each out,
--                                                       and the noise calls by their seed (which layer asks for them)
--   ... hash                                            instead of seconds: sha256 over the material and the exact
--                                                       occupancy of every cell and over every value of 4000 columns
--                                                       off the grid. The same lines before and after a change of the
--                                                       terrain's code mean the same world (compare two checkouts).
-- Seconds are the quickest of three runs (one run when every block is asked for). Studio runs the interpreter: LUNE_LUAU_JIT=false in front of the command gives
-- its proportions (Lune compiles to machine code otherwise, about three times as fast).
-- Phases: setup (profiles, grids: once per server), tops (the block's height), columns (height, water, record), paint
-- and fill (material, cells).

local process = require("@lune/process")
local serde = require("@lune/serde")

local only: { string } = {}
local every = 1
local wantHash, wantLayers = false, false
for _, arg in process.args do
	local n = string.match(arg, "^every=(%d+)$")
	if n then
		every = tonumber(n) or 1
	elseif arg == "hash" then
		wantHash = true
	elseif arg == "layers" then
		wantLayers = true
	else
		table.insert(only, arg)
	end
end

-- noise calls by seed, counted before the terrain modules take the function
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local noiseCalls: { [number]: number } = {}
if wantLayers then
	local fbm = TerrainLayers.fbm
	local open = TerrainLayers :: any
	open.fbm = function(x: number, z: number, scale: number, seed: number, octaves: number?): number
		noiseCalls[seed] = (noiseCalls[seed] or 0) + 1
		return fbm(x, z, scale, seed, octaves)
	end
end

local Areas = require("../src/shared/Data/Areas")
local CaveShapes = require("../src/shared/Data/CaveShapes")
local CaveTerrain = require("../src/shared/Logic/CaveTerrain")
local FillerTerrain = require("../src/shared/Logic/FillerTerrain")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Maps = require("../src/shared/Data/Maps")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local PassGap = require("../src/shared/Logic/PassGap")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Shapes = require("../src/shared/Data/Terrain")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local WorldFiller = require("../src/shared/Logic/WorldFiller")
local WorldSeam = require("../src/shared/Logic/WorldSeam")

local BLOCK, VOXEL = 64, 4

type Block = { x: number, z: number, nx: number, nz: number }
type Job = {
	id: string,
	blocks: { Block },
	bottom: number,
	top: number,
	topOf: ((b: Block) -> number)?,
	voxels: any,
	-- the height and the record of a column (nil: the job has only voxels)
	sample: ((x: number, z: number) -> (number, any))?,
	paint: ((x: number, z: number, h: number, slope: number, info: any) -> string)?,
	reach: number,
}

-- World/TerrainWriter.write's blocks
local function squareBlocks(half: number, margin: number, clip: any): { Block }
	local out: { Block } = {}
	local from, to = -half - margin, half + margin
	for bx = from, to - 1, BLOCK do
		for bz = from, to - 1, BLOCK do
			local x1, z1, x2, z2 = bx, bz, bx + BLOCK, bz + BLOCK
			if clip then
				local a1, b1, a2, b2 = clip(bx, bz, BLOCK)
				if a1 == nil then
					continue
				end
				x1, z1, x2, z2 = a1, b1, a2, b2
			end
			if x2 > x1 and z2 > z1 then
				table.insert(out, { x = x1, z = z1, nx = (x2 - x1) // VOXEL, nz = (z2 - z1) // VOXEL })
			end
		end
	end
	return out
end

-- the writer asks for the top of the whole block, also of a clipped one
local function squareTop(half: number, margin: number, top: (x: number, z: number, side: number) -> number)
	local from = -half - margin
	return function(b: Block): number
		return top(from + (b.x - from) // BLOCK * BLOCK, from + (b.z - from) // BLOCK * BLOCK, BLOCK)
	end
end

local jobs: { { id: string, group: string, make: () -> { Job } } } = {}
local function job(id: string, group: string, make: () -> { Job })
	table.insert(jobs, { id = id, group = group, make = make })
end

job("city", "city", function()
	local half = 600
	return {
		{
			id = "city",
			blocks = squareBlocks(half, 64, WorldSeam.blockClip("city")),
			bottom = -16,
			top = 64,
			topOf = squareTop(half, 64, assert(TownTerrain.blockTop)),
			voxels = TownTerrain.voxels,
			sample = function(x: number, z: number): (number, any)
				return TownTerrain.heightAt(x, z), nil
			end,
			reach = half,
		} :: Job,
	}
end)

job("meadows", "meadows", function()
	local half = MeadowsTerrain.HALF
	return {
		{
			id = "meadows",
			blocks = squareBlocks(half, 64, WorldSeam.blockClip("meadows")),
			bottom = -24,
			top = 48,
			topOf = squareTop(half, 64, MeadowsTerrain.blockTop),
			voxels = MeadowsTerrain.voxels,
			sample = MeadowsTerrain.sample,
			paint = MeadowsTerrain.materialAt,
			reach = half,
		} :: Job,
	}
end)

for _, id in { "duskwood", "ashen", "frostpeak", "coast" } do
	job(id, id, function()
		local T = assert(RegionTerrain.get(id))
		local w = T.shape.writer
		return {
			{
				id = id,
				blocks = squareBlocks(T.HALF, w.margin, WorldSeam.blockClip(id)),
				bottom = w.bottom,
				top = w.top,
				topOf = if T.rim then squareTop(T.HALF, w.margin, T.blockTop) else nil,
				voxels = T.voxels,
				sample = T.sample,
				paint = T.materialAt,
				reach = T.HALF,
			} :: Job,
		}
	end)
end

for _, land in Lands.active() do
	job(land.id, "lands", function()
		local L = assert(LandTerrain.get(land.id))
		local mx, mz = L.hx + 64, L.hz + 64
		local half = math.max(L.hx, L.hz)
		local seam = WorldSeam.blockClip(land.id)
		-- World/LandWriter's clip
		local function clip(x0: number, z0: number, side: number): (number?, number, number, number)
			local x1, z1, x2, z2 = x0, z0, x0 + side, z0 + side
			if seam then
				local a1, b1, a2, b2 = seam(x0, z0, side)
				if a1 == nil then
					return nil, 0, 0, 0
				end
				x1, z1, x2, z2 = a1, b1, a2, b2
			end
			x1, z1, x2, z2 = math.max(x1, -mx), math.max(z1, -mz), math.min(x2, mx), math.min(z2, mz)
			if x2 <= x1 or z2 <= z1 then
				return nil, 0, 0, 0
			end
			return x1, z1, x2, z2
		end
		return {
			{
				id = land.id,
				blocks = squareBlocks(half, 64, clip),
				bottom = -24,
				top = 48,
				topOf = squareTop(half, 64, L.blockTop),
				voxels = L.voxels,
				sample = L.sample,
				paint = L.materialAt,
				reach = math.min(L.hx, L.hz),
			} :: Job,
		}
	end)
end

job("passes", "passes", function()
	local out: { Job } = {}
	for _, gap in PassGap.all() do
		local r = gap.rect
		local blocks: { Block } = {}
		for bx = r.x0, r.x1 - 1, BLOCK do
			for bz = r.z0, r.z1 - 1, BLOCK do
				local w, d = math.min(BLOCK, r.x1 - bx), math.min(BLOCK, r.z1 - bz)
				table.insert(blocks, { x = bx, z = bz, nx = w // VOXEL, nz = d // VOXEL })
			end
		end
		table.insert(
			out,
			{
				id = `pass {gap.pass.id}`,
				blocks = blocks,
				bottom = PassGap.BOTTOM,
				top = 64,
				topOf = function(b: Block): number
					return gap.blockTop(b.x, b.z, b.nx * VOXEL, b.nz * VOXEL)
				end,
				voxels = gap.voxels,
				reach = 0,
			} :: Job
		)
	end
	return out
end)

job("filler", "filler", function()
	local filler = FillerTerrain.get()
	local rects = table.clone(WorldFiller.written())
	for _, list in { WorldFiller.blocked(), filler.strips } do
		for _, r in list do
			table.insert(rects, r)
		end
	end
	local x1, z1, x2, z2 = WorldFiller.bounds()
	x1, z1 = math.floor(x1 / BLOCK) * BLOCK, math.floor(z1 / BLOCK) * BLOCK
	local n = BLOCK // VOXEL
	local blocks: { Block } = {}
	for bx = x1, x2 - 1, BLOCK do
		for bz = z1, z2 - 1, BLOCK do
			local inside = false
			for _, r in rects do
				if bx >= r.x1 and bx + BLOCK <= r.x2 and bz >= r.z1 and bz + BLOCK <= r.z2 then
					inside = true
					break
				end
			end
			local any = false
			local fills = if inside then nil else filler.fillsIn(bx, bz, bx + BLOCK, bz + BLOCK)
			if fills then
				for i = 1, n do
					for k = 1, n do
						if fills(bx + VOXEL * (i - 0.5), bz + VOXEL * (k - 0.5)) then
							any = true
							break
						end
					end
					if any then
						break
					end
				end
			end
			if any then
				table.insert(blocks, { x = bx, z = bz, nx = n, nz = n })
			end
		end
	end
	return {
		{
			id = "filler",
			blocks = blocks,
			bottom = FillerTerrain.BOTTOM,
			top = FillerTerrain.BOTTOM,
			topOf = function(b: Block): number
				return filler.blockTop(b.x, b.z, BLOCK, BLOCK)
			end,
			voxels = filler.voxels,
			reach = 0,
		} :: Job,
	}
end)

local caveIds: { string } = {}
for id in CaveShapes.byMap do
	table.insert(caveIds, id)
end
table.sort(caveIds)
for _, id in caveIds do
	job(id, "caves", function()
		local C = assert(CaveTerrain.get(id))
		local margin = 32 -- World/CaveTerrainWriter.margin
		while (C.HALF + margin) % 4 ~= 0 do
			margin += 1
		end
		return {
			{
				id = id,
				blocks = squareBlocks(C.HALF, margin, nil),
				bottom = C.BOTTOM,
				top = C.TOP,
				voxels = C.voxels,
				sample = function(x: number, z: number): (number, any)
					local c = C.column(x, z)
					return c.floor, c
				end,
				reach = C.HALF,
			} :: Job,
		}
	end)
end

local function wanted(id: string, group: string): boolean
	return #only == 0 or table.find(only, id) ~= nil or table.find(only, group) ~= nil
end

local function topFor(j: Job, b: Block): number
	return if j.topOf then math.max(j.top, j.topOf(b)) else j.top
end

local ORIGIN = Maps.byId.city -- (the maps' data stands before the first job is timed)
assert(ORIGIN and Areas.byMap.ashen)

-- Fingerprint ----------------------------------------------------------------------------------------------------

local function describe(value: any): string
	if type(value) == "table" then
		local keys: { string } = {}
		for k in value do
			table.insert(keys, k)
		end
		table.sort(keys)
		local parts = {}
		for _, k in keys do
			table.insert(parts, `{k}={describe(value[k])}`)
		end
		return `\{{table.concat(parts, ",")}\}`
	elseif type(value) == "number" then
		return string.format("%.17g", value)
	end
	return tostring(value)
end

local function fingerprint(j: Job): (string, string)
	local ids: { [string]: number } = {}
	local count = 0
	local sums: { string } = {}
	for bi, b in j.blocks do
		if bi % every ~= 0 and every > 1 then
			continue
		end
		local ny = (topFor(j, b) - j.bottom) // VOXEL
		local v = j.voxels(b.x, b.z, b.nx, b.nz, j.bottom, ny)
		local buf = buffer.create(b.nx * ny * b.nz * 9)
		local at = 0
		local names: { string } = {}
		for i = 1, b.nx do
			for y = 1, ny do
				local mats, occ = v.materials[i][y], v.occupancy[i][y]
				assert(#mats == b.nz and #occ == b.nz)
				for k = 1, b.nz do
					local m = mats[k]
					local id = ids[m]
					if not id then
						count += 1
						id = count
						ids[m] = id
						table.insert(names, m)
					end
					buffer.writeu8(buf, at, id)
					buffer.writef64(buf, at + 1, occ[k])
					at += 9
				end
			end
		end
		table.insert(sums, serde.hash("sha256", `{b.x},{b.z},{ny},{table.concat(names, ",")}`))
		table.insert(sums, serde.hash("sha256", buf))
	end
	local columns = "-"
	local sample = j.sample
	if sample then
		local rows: { string } = {}
		local s = 12345
		local function rnd(): number
			s = (s * 16807) % 2147483647
			return s / 2147483647
		end
		for _ = 1, 4000 do
			local x, z = (rnd() * 2.2 - 1.1) * j.reach, (rnd() * 2.2 - 1.1) * j.reach
			local h, info = sample(x, z)
			local row = `{describe(h)} {describe(info)}`
			if j.paint then
				row ..= j.paint(x, z, h, rnd() * 1.4, info)
			end
			table.insert(rows, row)
		end
		columns = serde.hash("sha256", table.concat(rows, "\n"))
	end
	return serde.hash("sha256", table.concat(sums)), columns
end

-- Seconds ---------------------------------------------------------------------------------------------------------

local function pad(text: string, width: number): string
	return string.rep(" ", math.max(0, width - #text)) .. text
end

-- The quickest of three runs (the machine is shared with other work). A whole map is run once, block after block as the
-- writer does: consecutive blocks share two rows of columns (TerrainLayers.voxels), which a repeat would hide.
local function best(fn: () -> ()): number
	local least = math.huge
	for _ = 1, if every == 1 then 1 else 3 do
		local t = os.clock()
		fn()
		least = math.min(least, os.clock() - t)
	end
	return least
end

local function measure(j: Job): { number }
	local tops, columns, cells, blocks, points = 0, 0, 0, 0, 0
	for bi, b in j.blocks do
		if bi % every ~= 0 and every > 1 then
			continue
		end
		local top = 0
		tops += best(function()
			top = topFor(j, b)
		end)
		local ny = (top - j.bottom) // VOXEL
		local sample = j.sample
		if sample and not wantLayers then
			-- the same columns `voxels` asks for (its ring included), on their own
			local record = {}
			columns += best(function()
				for i = 0, b.nx + 1 do
					for k = 0, b.nz + 1 do
						(sample :: any)(b.x + VOXEL * (i - 0.5), b.z + VOXEL * (k - 0.5), record)
					end
				end
			end)
		end
		cells += best(function()
			j.voxels(b.x, b.z, b.nx, b.nz, j.bottom, ny)
		end)
		blocks += 1
		points += b.nx * b.nz
	end
	local scale = #j.blocks / math.max(blocks, 1)
	return { tops * scale, columns * scale, cells * scale, #j.blocks, points * scale }
end

local grand = 0
if not wantHash then
	print(`{pad("map", 24)} blocks  columns   setup    tops columns   paint   TOTAL  us/column`)
end
for _, entry in jobs do
	if not wanted(entry.id, entry.group) then
		continue
	end
	local started = os.clock()
	local list = entry.make()
	local setup = os.clock() - started
	for _, j in list do
		if wantHash then
			local voxels, columns = fingerprint(j)
			print(`{j.id} {#j.blocks} voxels {voxels} columns {columns}`)
			continue
		end
		local m = measure(j)
		local total = m[1] + m[3]
		grand += total + setup
		print(
			string.format(
				"%s %6d %8d %7.2f %7.2f %7.2f %7.2f %7.2f %8.1f",
				pad(j.id, 24),
				m[4],
				m[5],
				setup,
				m[1],
				m[2],
				m[3] - m[2],
				total + setup,
				total / math.max(m[5], 1) * 1e6
			)
		)
		setup = 0
	end
	local shape = Shapes.byMap[entry.id]
	local areas = Areas.byMap[entry.id]
	if wantLayers and shape and areas and entry.id ~= "meadows" and entry.id ~= "city" then
		local base = list[1]
		local calls: { { number } } = {}
		for seed, n in noiseCalls do
			table.insert(calls, { seed - shape.seed, n })
		end
		table.sort(calls, function(a, b)
			return a[2] > b[2]
		end)
		print("  noise calls by seed offset (millions, this run's blocks):")
		for i = 1, math.min(14, #calls) do
			print(string.format("    +%d: %.2f", calls[i][1], calls[i][2] / 1e6))
		end
		local whole = measure(base)
		local full = whole[1] + whole[3]
		local function without(name: string, change: (s: any) -> (), open: boolean?)
			local s = table.clone(shape) :: any
			change(s)
			local ok, T = pcall(RegionTerrain.new, s, areas, { open = open ~= false })
			if not ok then
				print(`    {name}: cannot be left out ({T})`)
				return
			end
			local copy = table.clone(base)
			copy.voxels = T.voxels
			copy.sample = T.sample
			local w = T.shape.writer
			copy.topOf = if T.rim then squareTop(T.HALF, w.margin, T.blockTop) else nil
			local m = measure(copy)
			print(string.format("    %-14s %6.2f s", name, full - m[1] - m[3]))
		end
		print(string.format("  seconds saved without a layer (of %.2f):", full))
		without("passes", function() end, false)
		for _, name in { "dunes", "mesas", "spires", "cracks", "drylakes", "lava", "peaks", "glaciers", "crevasses" } do
			if (shape :: any)[name] then
				without(name, function(s)
					s[name] = nil
				end)
			end
		end
		for _, name in { "ridges", "plateaus", "gorges", "flats", "hills", "zones", "patches", "materialRules" } do
			without(name, function(s)
				s[name] = {}
			end)
		end
		without("rim noise", function(s)
			if s.rim then
				s.rim = table.clone(s.rim)
				s.rim.wobble = { amp = 0, scale = s.rim.wobble.scale }
			end
		end)
		without("rim", function(s)
			s.rim = nil
		end)
	end
end
if not wantHash then
	print(string.format("%s %.2f s", pad("together", 24), grand))
end

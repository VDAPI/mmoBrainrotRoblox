--!strict
-- 2026-12-24 (perf/budowa): the edge between the ground that stands and the ground the background build has not written
-- yet. The regions are walked into with no portal, so while they are being built nothing but air lies past the gates;
-- World/BuildGuard stands invisible walls on these outlines until the ground behind them is there:
--   * `standing(maps)`: round the terrain the startup build wrote (the city and the Meadows, as one shape),
--   * `coming(map)`: round the terrain one late map will write.
-- Both from the maps' own writes (the square, the margin, WorldSeam.blockClip), so the walls stand where the ground ends:
-- on the standing side of the edge, up to CELL studs before it. World segments { ax, az, bx, bz } along the axes.
-- Pure (tests/buildpace.spec).

local Maps = require("../Data/Maps")
local Steps = require("./Steps")
local WorldFiller = require("./WorldFiller")
local WorldSeam = require("./WorldSeam")

local BuiltEdge = {}

BuiltEdge.CELL = 16
BuiltEdge.BLOCK = 64 -- as World/TerrainWriter

export type Rect = { x1: number, z1: number, x2: number, z2: number }
-- a written block's rectangle and the whole block it was cut from (map-relative corner)
export type Block = { x1: number, z1: number, x2: number, z2: number, bx: number, bz: number }

-- The world rectangles an open map's TerrainWriter.write fills (one per block it does not skip).
function BuiltEdge.written(mapId: string): { Block }
	local out: { Block } = {}
	local def, at = Maps.get(mapId), Maps.origin(mapId)
	if not def or not at then
		return out
	end
	local B = BuiltEdge.BLOCK
	local far = def.size.x / 2 + WorldFiller.MARGIN
	local clip = WorldSeam.blockClip(mapId)
	for bx = -far, far - 1, B do
		for bz = -far, far - 1, B do
			local x1: number?, z1, x2, z2 = bx, bz, bx + B, bz + B
			if clip then
				x1, z1, x2, z2 = clip(bx, bz, B)
			end
			if x1 then
				local b = { x1 = at.x + x1, z1 = at.z + z1, x2 = at.x + x2, z2 = at.z + z2, bx = bx, bz = bz }
				table.insert(out, b)
			end
		end
	end
	return out
end

-- Outline of the cells covered by `rects`: `whole` counts a cell only when all of it is covered, else any part of it.
local function outline(rects: { Rect }, whole: boolean): { { number } }
	local C = BuiltEdge.CELL
	local area: { [number]: { [number]: number } } = {}
	local i1, i2, k1, k2 = math.huge, -math.huge, math.huge, -math.huge
	for _, r in rects do
		Steps.pause()
		for i = math.floor(r.x1 / C), math.ceil(r.x2 / C) - 1 do
			local column = area[i]
			if not column then
				column = {}
				area[i] = column
			end
			local w = math.min(r.x2, (i + 1) * C) - math.max(r.x1, i * C)
			for k = math.floor(r.z1 / C), math.ceil(r.z2 / C) - 1 do
				local d = math.min(r.z2, (k + 1) * C) - math.max(r.z1, k * C)
				column[k] = (column[k] or 0) + w * d
				k1, k2 = math.min(k1, k), math.max(k2, k)
			end
			i1, i2 = math.min(i1, i), math.max(i2, i)
		end
	end
	local out: { { number } } = {}
	if #rects == 0 then
		return out
	end
	local need = if whole then C * C else 1
	local function on(i: number, k: number): boolean
		local column = area[i]
		return column ~= nil and (column[k] or 0) >= need
	end
	for i = i1, i2 + 1 do
		Steps.pause()
		local start: number? = nil
		for k = k1, k2 + 1 do
			local edge = on(i - 1, k) ~= on(i, k)
			if edge and not start then
				start = k
			elseif not edge and start then
				table.insert(out, { i * C, start * C, i * C, k * C })
				start = nil
			end
		end
	end
	for k = k1, k2 + 1 do
		Steps.pause()
		local start: number? = nil
		for i = i1, i2 + 1 do
			local edge = on(i, k - 1) ~= on(i, k)
			if edge and not start then
				start = i
			elseif not edge and start then
				table.insert(out, { start * C, k * C, i * C, k * C })
				start = nil
			end
		end
	end
	return out
end

function BuiltEdge.standing(maps: { string }): { { number } }
	local rects: { any } = {}
	for _, id in maps do
		for _, r in BuiltEdge.written(id) do
			table.insert(rects, r)
		end
	end
	return outline(rects, true)
end

function BuiltEdge.coming(mapId: string): { { number } }
	return outline(BuiltEdge.written(mapId) :: { any }, false)
end

-- Where the margins of two late maps meet corner to corner both write (WorldSeam.blockClip leaves such a block whole):
-- a few columns past both maps' cliffs. The map later in the alphabet has them (they were built in that order until
-- 2026-12-24); a map built after it writes them back: these parts of `later`'s blocks (World/RegionLayout).
function BuiltEdge.shared(mapId: string, later: string): { Block }
	local out: { Block } = {}
	local theirs = BuiltEdge.written(later)
	for _, own in BuiltEdge.written(mapId) do
		Steps.pause()
		for _, b in theirs do
			local x1, z1 = math.max(own.x1, b.x1), math.max(own.z1, b.z1)
			local x2, z2 = math.min(own.x2, b.x2), math.min(own.z2, b.z2)
			if x1 < x2 and z1 < z2 then
				table.insert(out, { x1 = x1, z1 = z1, x2 = x2, z2 = z2, bx = b.bx, bz = b.bz })
			end
		end
	end
	return out
end

return BuiltEdge

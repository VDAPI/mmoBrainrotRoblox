--!strict
-- Seams of the open world (S1 prototype, Data/WorldLayout): where the squares of two walked-between maps touch (the
-- city's east edge x 600 = the Meadows' west edge). Pure; every function takes the layout explicitly (`on`, nil = the
-- live flag), so the tests build the prototype in Lune. With the prototype off every answer is "nothing": no skipped
-- terrain block, no gap in a boundary, every wall kept whole.
--
--   * terrain: every map's TerrainWriter writes its square plus a margin (the horizon is not a cliff). Next to an open
--     neighbour the margin would overwrite the neighbour's edge (the later build wins), so a margin block lying in an
--     open neighbour's square is cut back to the seam (`blockClip`): each map writes exactly its own side of it. The
--     blocks are 64 studs and do not all meet the seam on a block edge (the city's run -664 + 64 k, past 600 at 616),
--     so a block is cut on the 4-stud voxel grid: nothing is left unwritten and no cell is written twice along it.
--     S2: squares a little apart (Duskwood and Ashen 148 studs, Ashen and the Meadows 116) would both write their
--     margins over the gap between them; each writes only up to the gap's middle line (`split`), the walked passes'
--     strips (Logic/PassGap) fill what is left between the two writes.
--   * invisible walls: the square's boundary walls (World/Build.boundary) open where a way (Data/WorldWays) crosses
--     the edge (`edgeGaps`); a region's rim walls (Logic/MapRim) are clipped off the neighbour's square (`clipWalls`).

local Lands = require("../Data/Lands")
local Maps = require("../Data/Maps")
local WorldLayout = require("../Data/WorldLayout")
local WorldWays = require("../Data/WorldWays")

local WorldSeam = {}

WorldSeam.GAP_PAD = 4 -- a boundary gap is the way's floor plus this on each side

export type Square = { id: string, x: number, z: number, hx: number, hz: number } -- world centre, half sides (lands: a rectangle)
export type Gap = { side: string, from: number, to: number } -- along the edge, map-relative (z on east/west, x else)

local function use(on: boolean?): boolean
	return if on == nil then WorldLayout.proto else on
end

-- World square of an open map under the layout (nil when the map is not part of the continuous world). S4: a land of
-- the open world (Data/Lands, by its id) has its square too: the maps' margins stop at its edge like at a map's.
function WorldSeam.square(mapId: string, on: boolean?): Square?
	local layout = use(on)
	local land = Lands.get(mapId)
	if land then
		return if layout then { id = land.id, x = land.x, z = land.z, hx = land.hx, hz = land.hz } else nil
	end
	if not WorldLayout.isOpen(mapId, layout) then
		return nil
	end
	local def = Maps.byId[mapId]
	if not def then
		return nil
	end
	local at = WorldLayout.offset(mapId, layout) or { x = def.offset.x, z = def.offset.z }
	return { id = mapId, x = at.x, z = at.z, hx = def.size.x / 2, hz = def.size.x / 2 }
end

-- The other open maps' squares (S4: and the lands').
local function neighbours(mapId: string, on: boolean): { Square }
	local out: { Square } = {}
	for _, id in WorldLayout.PROTO_OPEN do
		if id ~= mapId then
			local sq = WorldSeam.square(id, on)
			if sq then
				table.insert(out, sq)
			end
		end
	end
	for _, land in Lands.active(on) do
		if land.id ~= mapId then
			table.insert(out, { id = land.id, x = land.x, z = land.z, hx = land.hx, hz = land.hz })
		end
	end
	return out
end

-- S2: where the terrain of two open squares facing each other across a gap (or touching) is split: the axis that
-- separates them ("x": one east of the other, "z": one north of the other) and the world line on it (the middle of
-- the gap on the 4-stud grid, the same from both sides). nil when they do not face each other (corner to corner).
export type Split = { axis: string, at: number }
local function splitSquares(a: Square, b: Square): Split?
	local overX = math.min(a.x + a.hx, b.x + b.hx) - math.max(a.x - a.hx, b.x - b.hx)
	local overZ = math.min(a.z + a.hz, b.z + b.hz) - math.max(a.z - a.hz, b.z - b.hz)
	local axis: string, lo: number, hi: number
	if overZ > 0 and overX <= 0 then
		axis = "x"
		local first = if a.x < b.x then a else b
		local second = if a.x < b.x then b else a
		lo, hi = first.x + first.hx, second.x - second.hx
	elseif overX > 0 and overZ <= 0 then
		axis = "z"
		local first = if a.z < b.z then a else b
		local second = if a.z < b.z then b else a
		lo, hi = first.z + first.hz, second.z - second.hz
	else
		return nil
	end
	return { axis = axis, at = math.floor((lo + hi) / 2 / 4 + 0.5) * 4 }
end

-- The split between two open maps under the layout (nil when either is not open or they do not face each other).
function WorldSeam.split(aId: string, bId: string, on: boolean?): Split?
	local layout = use(on)
	local a, b = WorldSeam.square(aId, layout), WorldSeam.square(bId, layout)
	if not a or not b then
		return nil
	end
	return splitSquares(a, b)
end

-- Strict overlap of two world rectangles (touching edges do not overlap).
local function _overlaps(ax1: number, az1: number, ax2: number, az2: number, sq: Square): boolean
	return ax1 < sq.x + sq.hx and ax2 > sq.x - sq.hx and az1 < sq.z + sq.hz and az2 > sq.z - sq.hz
end

-- For a map's terrain writer: (x0, z0, side) map-relative block -> the part of it to write (x1, z1, x2, z2, map-relative
-- studs on the 4-stud grid) or nil to skip it. A block of the map's own square is written whole; a margin block is cut
-- back off every open neighbour square that covers it across (the seam's column belongs to the neighbour), dropped
-- when nothing is left. Where a neighbour covers a margin block only in a corner (past both squares, no one walks
-- there) the block stays whole. nil when nothing is clipped (prototype off, map not open, no neighbour).
export type ClipFn = (x0: number, z0: number, side: number) -> (number?, number, number, number)
function WorldSeam.blockClip(mapId: string, on: boolean?): ClipFn?
	local layout = use(on)
	local own = WorldSeam.square(mapId, layout)
	if not own then
		return nil
	end
	local others = neighbours(mapId, layout)
	if #others == 0 then
		return nil
	end
	local ox, oz, hx, hz = own.x, own.z, own.hx, own.hz
	local splits: { [string]: Split } = {}
	for _, sq in others do
		local split = splitSquares(own, sq)
		if split then
			splits[sq.id] = split
		end
	end
	return function(x0: number, z0: number, side: number): (number?, number, number, number)
		local x1, z1, x2, z2 = x0, z0, x0 + side, z0 + side
		if x1 >= -hx and x2 <= hx and z1 >= -hz and z2 <= hz then
			return x1, z1, x2, z2 -- the map's own square is always written whole
		end
		for _, sq in others do
			-- the neighbour's square in this map's coordinates, grown to the split line on the side facing this map
			-- (S2: the gap between the squares is shared at its middle; touching squares split on their edge)
			local n1, n2 = sq.x - sq.hx - ox, sq.x + sq.hx - ox
			local m1, m2 = sq.z - sq.hz - oz, sq.z + sq.hz - oz
			local split = splits[sq.id]
			if split and split.axis == "x" then
				if sq.x > ox then
					n1 = math.min(n1, split.at - ox)
				else
					n2 = math.max(n2, split.at - ox)
				end
			elseif split and split.axis == "z" then
				if sq.z > oz then
					m1 = math.min(m1, split.at - oz)
				else
					m2 = math.max(m2, split.at - oz)
				end
			end
			if x1 < n2 and x2 > n1 and z1 < m2 and z2 > m1 then
				if m1 <= z1 and m2 >= z2 then
					-- covers the block's whole depth: keep the side away from it
					if n1 > x1 then
						x2 = math.min(x2, n1)
					else
						x1 = math.max(x1, n2)
					end
				elseif n1 <= x1 and n2 >= x2 then
					if m1 > z1 then
						z2 = math.min(z2, m1)
					else
						z1 = math.max(z1, m2)
					end
				end
			end
		end
		-- on the voxel grid (the squares' edges are), nothing left = skip
		x1, z1 = math.ceil(x1 / 4) * 4, math.ceil(z1 / 4) * 4
		x2, z2 = math.floor(x2 / 4) * 4, math.floor(z2 / 4) * 4
		if x2 <= x1 or z2 <= z1 then
			return nil, 0, 0, 0
		end
		return x1, z1, x2, z2
	end
end

-- Where the ways of the layout cross the edge of a map's square: gaps { side, from, to } in map-relative studs along
-- the edge (east / west: z, north / south: x), each the way's floor plus GAP_PAD on both sides. `ways` defaults to
-- Data/WorldWays.
-- Owner 2026-12-17 (Szepczące Łąki round the city): where another open square (a land, the Meadows) touches the edge,
-- the whole shared span is a gap too: the neighbour's ground runs on from the map's edge (Logic/LandTerrain's seams,
-- the Meadows' west seam), so the city's square walls stand only where nothing is walked past them.
function WorldSeam.edgeGaps(mapId: string, on: boolean?, ways: { WorldWays.Way }?): { Gap }
	local out: { Gap } = {}
	local layout = use(on)
	local sq = WorldSeam.square(mapId, layout)
	if not sq then
		return out
	end
	local hx, hz = sq.hx, sq.hz
	for _, n in neighbours(mapId, layout) do
		local zLo, zHi = math.max(sq.z - hz, n.z - n.hz) - sq.z, math.min(sq.z + hz, n.z + n.hz) - sq.z
		local xLo, xHi = math.max(sq.x - hx, n.x - n.hx) - sq.x, math.min(sq.x + hx, n.x + n.hx) - sq.x
		if n.x - n.hx == sq.x + hx and zHi > zLo then
			table.insert(out, { side = "east", from = zLo, to = zHi })
		elseif n.x + n.hx == sq.x - hx and zHi > zLo then
			table.insert(out, { side = "west", from = zLo, to = zHi })
		elseif n.z - n.hz == sq.z + hz and xHi > xLo then
			table.insert(out, { side = "south", from = xLo, to = xHi })
		elseif n.z + n.hz == sq.z - hz and xHi > xLo then
			table.insert(out, { side = "north", from = xLo, to = xHi })
		end
	end
	for _, way in ways or WorldWays do
		if way.from ~= mapId and way.to ~= mapId then
			continue
		end
		local pad = way.half + WorldSeam.GAP_PAD
		for i = 1, #way.pts - 1 do
			local ax, az = way.pts[i][1] - sq.x, way.pts[i][2] - sq.z
			local bx, bz = way.pts[i + 1][1] - sq.x, way.pts[i + 1][2] - sq.z
			-- vertical edges (x = +-h): the crossing's z; horizontal edges (z = +-h): the crossing's x
			local function cross(side: string, a: number, b: number, e: number, ua: number, ub: number, h: number)
				if (a - e) * (b - e) < 0 or (b == e and a ~= e) then
					local c = ua + (ub - ua) * (e - a) / (b - a)
					if math.abs(c) <= h then
						table.insert(out, { side = side, from = c - pad, to = c + pad })
					end
				end
			end
			cross("east", ax, bx, hx, az, bz, hz)
			cross("west", ax, bx, -hx, az, bz, hz)
			cross("south", az, bz, hz, ax, bx, hx)
			cross("north", az, bz, -hz, ax, bx, hx)
		end
	end
	return out
end

-- The pieces of an edge [lo, hi] left between the gaps of one side (pieces shorter than half a stud are dropped).
function WorldSeam.wallPieces(lo: number, hi: number, gaps: { Gap }, side: string): { { number } }
	local cuts: { { number } } = {}
	for _, g in gaps do
		if g.side == side and g.to > lo and g.from < hi then
			table.insert(cuts, { math.max(lo, g.from), math.min(hi, g.to) })
		end
	end
	table.sort(cuts, function(a, b)
		return a[1] < b[1]
	end)
	local out: { { number } } = {}
	local at = lo
	for _, c in cuts do
		if c[1] - at >= 0.5 then
			table.insert(out, { at, c[1] })
		end
		at = math.max(at, c[2])
	end
	if hi - at >= 0.5 then
		table.insert(out, { at, hi })
	end
	return out
end

-- Liang-Barsky: the parameter interval [t0, t1] of segment a -> b inside the rectangle, nil when it misses.
local function inside(
	ax: number,
	az: number,
	bx: number,
	bz: number,
	x1: number,
	z1: number,
	x2: number,
	z2: number
): (number?, number)
	local dx, dz = bx - ax, bz - az
	local t0, t1 = 0, 1
	for _, c in { { -dx, ax - x1 }, { dx, x2 - ax }, { -dz, az - z1 }, { dz, z2 - az } } do
		local p, q = c[1], c[2]
		if p == 0 then
			if q < 0 then
				return nil, 0
			end
		else
			local r = q / p
			if p < 0 then
				t0 = math.max(t0, r)
			else
				t1 = math.min(t1, r)
			end
		end
	end
	if t0 >= t1 then
		return nil, 0
	end
	return t0, t1
end

-- A region's rim walls (map-relative segments { ax, az, bx, bz }, Logic/MapRim `walls`) without their parts in an open
-- neighbour's square (there the neighbour's own ground and walls hold the players). Unchanged when nothing is open.
function WorldSeam.clipWalls(mapId: string, segments: { { number } }, on: boolean?): { { number } }
	local layout = use(on)
	local own = WorldSeam.square(mapId, layout)
	if not own then
		return segments
	end
	local others = neighbours(mapId, layout)
	if #others == 0 then
		return segments
	end
	local list = segments
	for _, sq in others do
		local x1, z1 = sq.x - sq.hx - own.x, sq.z - sq.hz - own.z
		local x2, z2 = sq.x + sq.hx - own.x, sq.z + sq.hz - own.z
		local kept: { { number } } = {}
		for _, seg in list do
			local ax, az, bx, bz = seg[1], seg[2], seg[3], seg[4]
			local t0, t1 = inside(ax, az, bx, bz, x1, z1, x2, z2)
			if not t0 then
				table.insert(kept, seg)
				continue
			end
			local function at(t: number): (number, number)
				return ax + (bx - ax) * t, az + (bz - az) * t
			end
			if t0 > 1e-6 then
				local px, pz = at(t0)
				table.insert(kept, { ax, az, px, pz })
			end
			if t1 < 1 - 1e-6 then
				local qx, qz = at(t1)
				table.insert(kept, { qx, qz, bx, bz })
			end
		end
		list = kept
	end
	return list
end

-- Owner 2026-12-17 (Szepczące Łąki round the city): world segments { ax, az, bx, bz, ... } (a pass's invisible walls)
-- without their parts over a land's rectangle (Data/Lands): there the land's own ground, rim and walls hold the
-- players (the Wolf Gorge's walls stop at the city's edge and start again at Duskwood's). Extra fields are kept.
function WorldSeam.clipOffLands(segments: { { number } }, on: boolean?): { { number } }
	local list = segments
	for _, land in Lands.active(use(on)) do
		local x1, z1, x2, z2 = land.x - land.hx, land.z - land.hz, land.x + land.hx, land.z + land.hz
		local kept: { { number } } = {}
		for _, seg in list do
			local ax, az, bx, bz = seg[1], seg[2], seg[3], seg[4]
			local t0, t1 = inside(ax, az, bx, bz, x1, z1, x2, z2)
			if not t0 then
				table.insert(kept, seg)
				continue
			end
			local function piece(ta: number, tb: number)
				local copy = table.clone(seg)
				copy[1], copy[2] = ax + (bx - ax) * ta, az + (bz - az) * ta
				copy[3], copy[4] = ax + (bx - ax) * tb, az + (bz - az) * tb
				table.insert(kept, copy)
			end
			if t0 > 1e-6 then
				piece(0, t0)
			end
			if t1 < 1 - 1e-6 then
				piece(t1, 1)
			end
		end
		list = kept
	end
	return list
end

return WorldSeam

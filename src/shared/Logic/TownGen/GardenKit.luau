--!strict
-- 2026-12-23 (old city props out, the owner's rated Blender models in): where the gardens' and yards' big models fit
-- (Logic/TownGen/Gardens): a footprint inside its plot off the fence, the kept circles and the other things, the
-- nearest such spot to a wanted one, and the lines of a formal garden's clipped hedge just inside the plot. All in the
-- plot's own space (Fill.localPoly). Pure.

local Fill = require("./Fill")
local KitSeat = require("../KitSeat")
local TownGeom = require("../TownGeom")

type Vec2 = { number }

local GardenKit = {}

-- A footprint { x0, x1, z0, z1 } in the model's frame (front local -Z).
export type Box = { number }
export type Spot = { x: number, z: number, rot: number }

-- the models' ground plates (Data/Kit: a turn of 180 swaps the art's sides, so each is taken by its longer side)
GardenKit.WASHING = { -5.85, 5.85, -3.55, 3.55 } :: Box
GardenKit.HENHOUSE = { -5.9, 5.9, -5.25, 5.25 } :: Box
GardenKit.BEDS = { -5.5, 5.5, -4.5, 4.5 } :: Box
GardenKit.APPLETREE = { -4, 4, -4, 4 } :: Box

-- a hedge's line runs INSET inside the plot's outline (its leaves are HEDGE_HALF to each side, its sod 2.46)
GardenKit.INSET = 2.2
GardenKit.HEDGE_HALF = 0.95
GardenKit.HEDGE = 8 -- a module's length ...
GardenKit.HEDGE_MOST = 12.5 -- ... stretched to at most this (KitSeat.STRETCH_MAX allows 12.8; ten meshes each)
GardenKit.HEDGE_LEAST = 8 * KitSeat.STRETCH_MIN
-- a plot whose middle is nearer than NARROW to its edges has one row, along its longest side, NARROW_INSET inside it
GardenKit.NARROW = 4.5
GardenKit.NARROW_INSET = 1.2
GardenKit.GAP = 4 -- the way in through a hedge's side

-- Local (lx, lz) of a thing at (x, z) turned `rot` degrees (Roblox: +X -> (cos, -sin), +Z -> (sin, cos)).
function GardenKit.point(x: number, z: number, rot: number, lx: number, lz: number): (number, number)
	local r = math.rad(rot)
	local c, s = math.cos(r), math.sin(r)
	return x + lx * c + lz * s, z - lx * s + lz * c
end

-- The points of a footprint: a grid of 5 x 5 with its corners.
function GardenKit.samples(box: Box, x: number, z: number, rot: number): { Vec2 }
	local out: { Vec2 } = {}
	for i = 0, 4 do
		for j = 0, 4 do
			local px, pz =
				GardenKit.point(x, z, rot, box[1] + (box[2] - box[1]) * i / 4, box[3] + (box[4] - box[3]) * j / 4)
			table.insert(out, { px, pz })
		end
	end
	return out
end

-- Distance from (px, pz) to the footprint of a thing at (x, z) turned `rot` (0 inside).
function GardenKit.boxDist(box: Box, x: number, z: number, rot: number, px: number, pz: number): number
	local r = math.rad(rot)
	local c, s = math.cos(r), math.sin(r)
	local dx, dz = px - x, pz - z
	local lx, lz = dx * c - dz * s, dx * s + dz * c
	local ox = math.max(box[1] - lx, lx - box[2], 0)
	local oz = math.max(box[3] - lz, lz - box[4], 0)
	return math.sqrt(ox * ox + oz * oz)
end

-- Whether the footprint lies in `poly` at least `margin` off its edges and off every circle { x, z, r } of `keep`.
function GardenKit.fits(
	poly: { Vec2 },
	keep: { { number } },
	box: Box,
	x: number,
	z: number,
	rot: number,
	margin: number
): boolean
	-- its middle first (most spots fail there), then its corners
	local mx, mz = GardenKit.point(x, z, rot, (box[1] + box[2]) / 2, (box[3] + box[4]) / 2)
	local least = math.min(box[2] - box[1], box[4] - box[3]) / 2 + margin
	if not TownGeom.inPoly(poly, mx, mz) or TownGeom.edgeDist(poly, mx, mz) < least then
		return false
	end
	for i = 1, 2 do
		for j = 3, 4 do
			local px, pz = GardenKit.point(x, z, rot, box[i], box[j])
			if not TownGeom.inPoly(poly, px, pz) or TownGeom.edgeDist(poly, px, pz) < margin then
				return false
			end
		end
	end
	for _, k in keep do
		if GardenKit.boxDist(box, x, z, rot, k[1], k[2]) < k[3] then
			return false
		end
	end
	-- a corner of the plot may reach into the footprint between its corners
	for _, v in poly do
		if GardenKit.boxDist(box, x, z, rot, v[1], v[2]) < margin then
			return false
		end
	end
	return true
end

-- The fitting spot nearest to (x, z), at most `reach` from it, turned along the plot's edge direction `along` (degrees,
-- Fill.longestEdge) or across it, its front to the side of (fx, fz). `level(spot)` (optional): the ground will do.
function GardenKit.nearest(
	poly: { Vec2 },
	keep: { { number } },
	box: Box,
	x: number,
	z: number,
	reach: number,
	along: number,
	margin: number,
	front: Vec2,
	level: ((spot: Spot) -> boolean)?
): Spot?
	local step = 1.5
	local n = math.floor(reach / step)
	local tries: { { number } } = {}
	for i = -n, n do
		for j = -n, n do
			local d = i * i + j * j
			if d <= n * n and TownGeom.inPoly(poly, x + i * step, z + j * step) then
				table.insert(tries, { d, x + i * step, z + j * step, #tries })
			end
		end
	end
	table.sort(tries, function(a, b)
		if a[1] ~= b[1] then
			return a[1] < b[1]
		end
		return a[4] < b[4]
	end)
	for _, t in tries do
		for _, turn in { 0, 90 } do
			local rot = -along + turn
			local fx, fz = TownGeom.front(rot)
			if fx * (front[1] - t[2]) + fz * (front[2] - t[3]) < 0 then
				rot += 180
			end
			local spot: Spot = { x = t[2], z = t[3], rot = rot % 360 }
			if GardenKit.fits(poly, keep, box, spot.x, spot.z, spot.rot, margin) and (not level or level(spot)) then
				return spot
			end
		end
	end
	return nil
end

-- The parts of the segment { ax, az, bx, bz } where `free` holds (looked at every half stud), each at least `least`
-- long.
function GardenKit.cut(seg: { number }, least: number, free: (x: number, z: number) -> boolean): { { number } }
	local dx, dz = seg[3] - seg[1], seg[4] - seg[2]
	local len = math.sqrt(dx * dx + dz * dz)
	local n = math.max(1, math.ceil(len / 0.5))
	local out: { { number } } = {}
	local from: number? = nil
	for i = 0, n + 1 do
		local t = i / n
		local ok = i <= n and free(seg[1] + dx * t, seg[2] + dz * t)
		if ok and not from then
			from = t
		elseif not ok and from then
			local to = (i - 1) / n
			if (to - from) * len >= least then
				table.insert(out, { seg[1] + dx * from, seg[2] + dz * from, seg[1] + dx * to, seg[2] + dz * to })
			end
			from = nil
		end
	end
	return out
end

-- The outline without its hardly bent and doubled corners (a hedge's side runs through them).
local function plain(poly: { Vec2 }): { Vec2 }
	local pts = table.clone(poly)
	local again = true
	while again and #pts > 3 do
		again = false
		for i = 1, #pts do
			local a, v, b = pts[(i - 2) % #pts + 1], pts[i], pts[i % #pts + 1]
			if TownGeom.segDist(a[1], a[2], b[1], b[2], v[1], v[2]) < 0.5 then
				table.remove(pts, i)
				again = true
				break
			end
		end
	end
	return pts
end

-- The hedge modules of a formal garden: segments { ax, az, bx, bz } just inside the outline of `poly`, side by side in
-- rows without a break (each HEDGE_LEAST..HEDGE_MOST long), butted at the corners, off the `clear` circles and what `blocked` tells (a street, a lamp). Every side
-- long enough has a way in in its middle; when none is, the longest stays open.
function GardenKit.hedge(
	poly: { Vec2 },
	clear: { { number } },
	blocked: ((x: number, z: number) -> boolean)?
): { { number } }
	local pts = plain(poly)
	local n = #pts
	local ix, iz = Fill.innerPoint(poly)
	local narrow = TownGeom.edgeDist(poly, ix, iz) < GardenKit.NARROW
	local inset, half = if narrow then GardenKit.NARROW_INSET else GardenKit.INSET, GardenKit.HEDGE_HALF
	-- each side's line moved inside
	local lines: { { number } } = {} -- { x, z, ux, uz, length }
	for i, a in pts do
		local b = pts[i % n + 1]
		local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		local ux, uz = (b[1] - a[1]) / len, (b[2] - a[2]) / len
		local nx, nz = -uz, ux
		local mx, mz = (a[1] + b[1]) / 2, (a[2] + b[2]) / 2
		if not TownGeom.inPoly(poly, mx + nx * 0.6, mz + nz * 0.6) then
			nx, nz = -nx, -nz
		end
		table.insert(lines, { a[1] + nx * inset, a[2] + nz * inset, ux, uz, len })
	end
	-- how far along line `p` it meets line `q` (nil: next to parallel)
	local function meet(p: { number }, q: { number }): number?
		local det = p[3] * q[4] - p[4] * q[3]
		if math.abs(det) < 0.05 then
			return nil
		end
		return ((q[1] - p[1]) * q[4] - (q[2] - p[2]) * q[3]) / det
	end
	local function free(x: number, z: number): boolean
		if not TownGeom.inPoly(poly, x, z) or TownGeom.edgeDist(poly, x, z) < inset - 0.55 then
			return false
		end
		if blocked and blocked(x, z) then
			return false
		end
		for _, k in clear do
			if (x - k[1]) ^ 2 + (z - k[2]) ^ 2 < (k[3] + half) ^ 2 then
				return false
			end
		end
		return true
	end
	local runs: { { number } } = {}
	for i, l in lines do
		local before, after = lines[(i - 2) % n + 1], lines[i % n + 1]
		-- a corner: this side reaches over the end of the side before it, the next one over this side's end
		local t0 = math.max((meet(l, before) or 0) - half, -half)
		local t1 = math.min((meet(l, after) or l[5]) - half + 0.1, l[5] + half)
		if t1 - t0 > 1 then
			local seg = { l[1] + l[3] * t0, l[2] + l[4] * t0, l[1] + l[3] * t1, l[2] + l[4] * t1 }
			for _, run in GardenKit.cut(seg, 2.5, free) do
				table.insert(runs, run)
			end
		end
	end
	local function length(r: { number }): number
		return math.sqrt((r[3] - r[1]) ^ 2 + (r[4] - r[2]) ^ 2)
	end
	local out: { { number } } = {}
	local function row(ax: number, az: number, bx: number, bz: number)
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		if len < GardenKit.HEDGE_LEAST then
			-- a stub between two sides: the shortest module over its middle
			local k = GardenKit.HEDGE_LEAST / len / 2
			local mx, mz = (ax + bx) / 2, (az + bz) / 2
			local dx, dz = (bx - ax) * k, (bz - az) * k
			ax, az, bx, bz = mx - dx, mz - dz, mx + dx, mz + dz
			len = GardenKit.HEDGE_LEAST
		end
		local count = math.ceil(len / GardenKit.HEDGE_MOST)
		for k = 0, count - 1 do
			local t, u = k / count, (k + 1) / count
			table.insert(out, { ax + (bx - ax) * t, az + (bz - az) * t, ax + (bx - ax) * u, az + (bz - az) * u })
		end
	end
	if narrow then
		local long: { number }? = nil
		for _, run in runs do
			if long == nil or length(run) > length(long) then
				long = run
			end
		end
		if long then
			row(long[1], long[2], long[3], long[4])
		end
		return out
	end
	local gate = 2 * GardenKit.HEDGE_LEAST + GardenKit.GAP
	local open = 0
	local longest, best = 0, 0
	for i, r in runs do
		local len = length(r)
		if len > best then
			longest, best = i, len
		end
		if len >= gate then
			open += 1
		end
	end
	for i, r in runs do
		local len = length(r)
		if len >= gate then
			local f = (len - GardenKit.GAP) / 2 / len
			local dx, dz = r[3] - r[1], r[4] - r[2]
			row(r[1], r[2], r[1] + dx * f, r[2] + dz * f)
			row(r[3] - dx * f, r[4] - dz * f, r[3], r[4])
		elseif open > 0 or i ~= longest then
			row(r[1], r[2], r[3], r[4])
		end
	end
	return out
end

return GardenKit

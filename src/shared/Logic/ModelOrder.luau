--!strict
-- In which order the landmark models of the open world are placed (World/WorldModelWriter) while its regions are still
-- being built: each as soon as no later step writes the ground it stands on, the one nearest to a player first
-- (2026-12-26: they used to come minutes after the regions, all at the end, and the first players saw bare plazas). The
-- finished world is the same in any order: models that share ground keep the order of Data/WorldModels, since a pad and
-- a base height read what the models before them left. Pure (tests/modelorder.spec).

local WorldModels = require("./WorldModels")

local ModelOrder = {}

export type Point = { x: number, z: number }
export type Rect = { x1: number, z1: number, x2: number, z2: number }
-- a circle round everything a model reads or writes
export type Spot = { x: number, z: number, r: number }

-- studs past the numbers of the data: a voxel on each side of a written region and its rounding to the grid
local EDGE = 12

-- The ground a placed model reads and writes: its box, samples, pads, relief and holes (an entry of WorldModels.active).
function ModelOrder.spot(entry: any): Spot
	local place, geo, p = entry.place, entry.geo, entry.placement
	local r = 0
	local function reach(bx: number, by: number, more: number)
		local x, z = WorldModels.point(place, bx, by)
		r = math.max(r, math.sqrt((x - place.x) ^ 2 + (z - place.z) ^ 2) + more)
	end
	local lo, hi = geo.box.min, geo.box.max
	if not geo.piece then
		for _, bx in { lo[1], hi[1] } do
			for _, by in { lo[2], hi[2] } do
				reach(bx, by, 0)
			end
		end
	else
		reach(0, 0, math.sqrt((hi[1] - lo[1]) ^ 2 + (hi[2] - lo[2]) ^ 2))
	end
	for _, s in (p.ground.samples or {}) :: { { number } } do
		reach(s[1], s[2], 0)
	end
	for _, pad in p.pads do
		reach(pad.x, pad.y, pad.rOut)
	end
	for _, hole in (p.holes or {}) :: { any } do
		reach(hole.x, hole.y, math.max(hole.rx, hole.ry) * math.sqrt(2))
	end
	local relief = geo.relief
	if relief then
		local w, d = (relief.nx - 1) * relief.step, (#relief.z // relief.nx - 1) * relief.step
		reach(relief.x + w / 2, relief.y + d / 2, math.sqrt(w * w + d * d) / 2)
	end
	return { x = place.x, z = place.z, r = r + EDGE }
end

-- For every spot the earlier ones that share ground with it.
function ModelOrder.after(spots: { Spot }): { { number } }
	local out = {}
	for i, a in spots do
		local list = {}
		for j = 1, i - 1 do
			local b = spots[j]
			if (a.x - b.x) ^ 2 + (a.z - b.z) ^ 2 < (a.r + b.r) ^ 2 then
				table.insert(list, j)
			end
		end
		out[i] = list
	end
	return out
end

local function gap(p: Point, r: Rect): number
	local dx = math.max(r.x1 - p.x, 0, p.x - r.x2)
	local dz = math.max(r.z1 - p.z, 0, p.z - r.z2)
	return math.sqrt(dx * dx + dz * dz)
end

-- Whether a step still to come (`unbuilt`: the ground each will write) reaches the spot.
function ModelOrder.waits(spot: Spot, unbuilt: { Rect }): boolean
	for _, rect in unbuilt do
		if gap(spot, rect) < spot.r then
			return true
		end
	end
	return false
end

-- The spot to place next and its distance to the nearest of `from` (nil: none can be placed yet). `done`: the placed
-- ones by index.
function ModelOrder.next(
	spots: { Spot },
	after: { { number } },
	done: { [number]: boolean },
	unbuilt: { Rect },
	from: { Point }
): (number?, number)
	local best: number?, bestDistance = nil, math.huge
	for i, spot in spots do
		if done[i] or ModelOrder.waits(spot, unbuilt) then
			continue
		end
		local free = true
		for _, j in after[i] do
			free = free and done[j] == true
		end
		if not free then
			continue
		end
		local d = math.huge
		for _, p in from do
			d = math.min(d, math.max(0, math.sqrt((p.x - spot.x) ^ 2 + (p.z - spot.z) ^ 2) - spot.r))
		end
		if best == nil or d < bestDistance then
			best, bestDistance = i, d
		end
	end
	return best, bestDistance
end

return ModelOrder

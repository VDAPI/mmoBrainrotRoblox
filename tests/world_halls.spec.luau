--!strict
-- 2026-12-23: the Blender sets inside the tunnel ways' halls (Data/WorldModels role "hall", Data/Terrain/Tunnels
-- Hall.model): their collision stays inside the hall, leaves the walked line and the monster groups' places free, and
-- closes off every pit cut for them (Hall.shafts), so nobody ends in the glow at its bottom.

local ModelFrame = require("../src/shared/Logic/ModelFrame")
local Test = require("./Test")
local TunnelWay = require("../src/shared/Logic/TunnelWay")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local WALK_H = 10 -- studs over the floor kept free along the walked line (a mounted player with room to spare)
local WALK = 7 -- half its width
local FLOOR = 1.2 -- a piece this low is a floor or a kerb, stepped onto

local halls: { { entry: any, t: TunnelWay.Tunnel, hall: TunnelWay.Hall } } = {}
for _, entry in WorldModels.active(true) do
	local p = entry.placement
	if p.role == "hall" then
		local t = assert(TunnelWay.get(assert(p.tunnel, p.id)), p.id)
		for _, hall in t.halls do
			if hall.model == p.model then
				table.insert(halls, { entry = entry, t = t, hall = hall })
			end
		end
	end
end

-- Distance from (x, z) to the outline of the polygon `pts` (0 inside it).
local function distance(pts: { { number } }, x: number, z: number): number
	local inside = false
	local best = math.huge
	local j = #pts
	for i = 1, #pts do
		local a, b = pts[i], pts[j]
		if (a[2] > z) ~= (b[2] > z) and x < (b[1] - a[1]) * (z - a[2]) / (b[2] - a[2]) + a[1] then
			inside = not inside
		end
		local ex, ez = b[1] - a[1], b[2] - a[2]
		local k = math.clamp(((x - a[1]) * ex + (z - a[2]) * ez) / math.max(1e-9, ex * ex + ez * ez), 0, 1)
		best = math.min(best, math.sqrt((a[1] + ex * k - x) ^ 2 + (a[2] + ez * k - z) ^ 2))
		j = i
	end
	return if inside then 0 else best
end

-- How near a wall of the model (a piece between the floor and `high` studs over it) comes to the world point.
local function nearest(entry: any, x: number, z: number, high: number): number
	local best = math.huge
	for _, piece in WorldModels.footprint(entry.geo, entry.place) do
		if piece.z[2] > FLOOR and piece.z[1] < high then
			best = math.min(best, distance(piece.pts, x, z))
		end
	end
	return best
end

describe("World models inside the tunnel halls", function()
	it("keep their collision inside the hall and under its roof", function()
		for _, h in halls do
			for _, piece in WorldModels.footprint(h.entry.geo, h.entry.place) do
				local x, z = 0, 0
				for _, pt in piece.pts do
					x += pt[1] / #piece.pts
					z += pt[2] / #piece.pts
				end
				local r = math.sqrt((x - h.hall.x) ^ 2 + (z - h.hall.z) ^ 2)
				expect({ h.entry.placement.id, r <= h.hall.r + 1, piece.z[1] < h.hall.h }).toEqual({
					h.entry.placement.id,
					true,
					true,
				})
			end
		end
	end)

	it("leave the walked line free from mouth to mouth", function()
		for _, h in halls do
			local id = h.entry.placement.id
			for s = h.hall.s - h.hall.r - 6, h.hall.s + h.hall.r + 6, 2 do
				local x, z = TunnelWay.pointAt(h.t, s)
				expect({ id, s, nearest(h.entry, x, z, WALK_H) >= WALK }).toEqual({ id, s, true })
			end
		end
	end)

	it("leave the monster groups' places free", function()
		for _, h in halls do
			local id = h.entry.placement.id
			for i, g in h.t.shape.groups do
				local x, z, dx, dz = TunnelWay.pointAt(h.t, g.s)
				x, z = x - dz * g.side, z + dx * g.side
				if (x - h.hall.x) ^ 2 + (z - h.hall.z) ^ 2 < h.hall.r ^ 2 then
					local room = math.min(g.radius or 6, 10)
					expect({ id, i, nearest(h.entry, x, z, WALK_H) >= room }).toEqual({ id, i, true })
				end
			end
		end
	end)

	it("close off their pits: a wall on every edge a player could step over, a ladder up from the bottom", function()
		for _, h in halls do
			local id = h.entry.placement.id
			if #h.hall.shafts == 0 then
				continue
			end
			local ladders = 0
			for _, c in h.entry.geo.collide do
				if c.kind == "truss" and c.z[1] < -4 and c.z[2] > 2 then
					ladders += 1
				end
			end
			expect({ id, ladders >= 1 }).toEqual({ id, true })
			local function open(x: number, z: number): boolean
				return TunnelWay.shaftDepth(h.t, x, z, function()
					return true
				end) > 0
			end
			-- every stud of the floor beside the pit: no walkable neighbour without a wall between
			for x = math.floor(h.hall.x - h.hall.r), h.hall.x + h.hall.r do
				for z = math.floor(h.hall.z - h.hall.r), h.hall.z + h.hall.r do
					if (x - h.hall.x) ^ 2 + (z - h.hall.z) ^ 2 > (h.hall.r - 3) ^ 2 or open(x, z) then
						continue
					end
					for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
						if open(x + d[1], z + d[2]) then
							local bx, by = ModelFrame.toLocal(h.entry.place, x + d[1] / 2, z + d[2] / 2)
							expect({
								id,
								math.floor(bx),
								math.floor(by),
								nearest(h.entry, x + d[1] / 2, z + d[2] / 2, 4) <= 1.8,
							}).toEqual({ id, math.floor(bx), math.floor(by), true })
						end
					end
				end
			end
		end
	end)
end)

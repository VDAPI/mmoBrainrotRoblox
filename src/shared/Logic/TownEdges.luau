--!strict
-- miasto R30 (2026-12-24, art/zespol/miasto/zielen-miejska v1; the critic: "the paving ends in a blurred line on the
-- grass"): where the clumps of grass and loose paving stones stand along the paved streets' edges, by rule like the
-- street furniture. `tools/town_edges.luau` runs `place` on the finished plan and writes Data/Town/edges.luau; the
-- game only reads the data (Logic/TownGen/Edges). A clump stands where paving meets lawn, on level open ground, off
-- the lamps, signs, NPCs and furniture, with uneven gaps and never the flowering one twice in a row. Pure.

local Furniture = require("./TownGen/Furniture")
local Rng = require("./Rng")
local MerchantMeadow = require("../Data/Town/merchantMeadow")
local Town = require("../Data/Town")
local TownGeom = require("./TownGeom")
local TownSigns = require("./TownSigns")
local TownTerrain = require("./TownTerrain")

export type Clump = { kind: string, x: number, z: number, rot: number }

local TownEdges = {}

TownEdges.GAP = { 6, 18 } -- studs between two clumps of a run ...
TownEdges.BREAK = { 28, 60 } -- ... and now and then a stretch without any
-- On the ways out of the gates, the first sight of the city, they stand in heaps scattered across the edge:
TownEdges.OUT_STEP = { 6.5, 11 } -- studs between the middles of two heaps
TownEdges.OUT_REACH = { along = 2.4, onto = -1, off = 3.6 } -- how far a clump lies from the heap's middle on the edge
TownEdges.OUT_FULL = 62 -- studs from the gate with full heaps; past them one or two clumps, twice as far apart
TownEdges.OUT_APART = 1.5 -- the least between two clumps of a heap
TownEdges.HALF = 2.4 -- half a clump's length along the edge
TownEdges.LEVEL = 0.4 -- the most the ground varies under it

local PAVED: { [string]: boolean } = { Cobblestone = true, Pavement = true, Limestone = true }

local function round1(v: number): number
	return math.floor(v * 10 + 0.5) / 10
end

local function surface(x: number, z: number): string
	return TownTerrain.materialAt(x, z, TownTerrain.heightAt(x, z), 0)
end

-- Runs of clumps, each along one side of a street.
function TownEdges.place(city: any): { { Clump } }
	local points: { { number } } = {} -- { x, z, distance to keep }
	for _, spot in Town.allNpcSpots() do
		table.insert(points, { spot.x, spot.z, 4 })
	end
	for _, sign in TownSigns.list() do
		table.insert(points, { sign.x, sign.z, 3.5 })
	end
	for _, lamp in city.lamps do
		table.insert(points, { lamp.x, lamp.z, 3 })
	end
	for _, lamp in MerchantMeadow.lamps do
		table.insert(points, { lamp[1], lamp[2], 2.4 })
	end
	for _, p in city.furniture do
		table.insert(points, { p.x, p.z, Furniture.KINDS[p.kind].r + 2 })
	end
	-- beyond the wall (TownTerrain.isOpen ends at it): off the wall's foot, the moat and the drawbridges
	local function openOutside(x: number, z: number): boolean
		if TownGeom.inPoly(city.wall, x, z) or TownGeom.edgeDist(city.wall, x, z) < 8 then
			return false
		end
		for _, road in city.outside.roads do
			local b = road.bridge
			if (x - b.x) ^ 2 + (z - b.z) ^ 2 < (b.len / 2 + 2) ^ 2 then
				return false
			end
		end
		return true
	end
	local function fits(x: number, z: number, nx: number, nz: number, out: boolean): boolean
		for _, p in points do
			if (x - p[1]) ^ 2 + (z - p[2]) ^ 2 < p[3] ^ 2 then
				return false
			end
		end
		local low, high = math.huge, -math.huge
		for _, along in { -TownEdges.HALF, 0, TownEdges.HALF } do
			local ax, az = x - nz * along, z + nx * along
			if not (if out then openOutside(ax, az) else TownTerrain.isOpen(ax, az, 0.8)) then
				return false
			end
			local beyond = surface(ax + nx, az + nz)
			if out then
				if PAVED[beyond] then
					return false
				end
			elseif not PAVED[surface(ax - nx * 0.9, az - nz * 0.9)] or beyond ~= TownTerrain.LAWN then
				return false
			end
			for _, out in { -0.9, 0.9 } do
				local h = TownTerrain.heightAt(ax + nx * out, az + nz * out)
				low, high = math.min(low, h), math.max(high, h)
			end
		end
		return high - low <= TownEdges.LEVEL
	end

	-- miasto R40 (2026-12-25): the paved ways out of the gates too
	local ways: { { id: string, pts: { { number } }, w: number, out: boolean } } = {}
	for _, street in city.streets do
		table.insert(ways, { id = street.id, pts = street.pts, w = street.w, out = false })
	end
	for i, way in TownTerrain.waysOut do
		table.insert(ways, { id = `out{i}`, pts = way.pts, w = way.w, out = true })
	end

	local runs: { { Clump } } = {}
	for _, street in ways do
		for _, side in { 1, -1 } do
			local rng = Rng.new(Rng.seedOf(`edge:{street.id}:{side}`))
			local run: { Clump } = {}
			local done = 0 -- studs of the way behind this stretch
			local wait, last = Rng.float(rng, 2, if street.out then 5 else 12), ""
			local function put(x: number, z: number, nx: number, nz: number, askew: number)
				local kind = if last == "B" or Rng.chance(rng, if street.out then 0.85 else 0.7)
					then (if Rng.chance(rng, 0.6) then "A" else "C")
					else "B"
				last = kind
				-- the stones (front, local -Z) to the paving, a little askew
				local rot = math.deg(math.atan2(nx, nz)) + Rng.float(rng, -askew, askew)
				table.insert(run, {
					kind = kind,
					x = round1(x),
					z = round1(z),
					rot = math.floor(rot + 0.5) % 360,
				})
			end
			-- a heap round (x, z) on the edge: 2-4 clumps where they fit
			local function heap(x: number, z: number, nx: number, nz: number, most: number)
				local reach = TownEdges.OUT_REACH
				local from, want = #run, Rng.int(rng, math.min(2, most - 1), most)
				for _ = 1, 24 do
					if #run - from >= want then
						break
					end
					local along = Rng.float(rng, -reach.along, reach.along)
					local off = Rng.float(rng, reach.onto, reach.off)
					local cx, cz = x - nz * along + nx * off, z + nx * along + nz * off
					local free = true
					for k = from + 1, #run do
						free = free and (run[k].x - cx) ^ 2 + (run[k].z - cz) ^ 2 >= TownEdges.OUT_APART ^ 2
					end
					if free and fits(cx, cz, nx, nz, true) then
						put(cx, cz, nx, nz, 40)
					end
				end
			end
			for i = 1, #street.pts - 1 do
				local a, b = street.pts[i], street.pts[i + 1]
				local dx, dz = b[1] - a[1], b[2] - a[2]
				local len = math.sqrt(dx * dx + dz * dz)
				if len < 1 then
					continue
				end
				dx, dz = dx / len, dz / len
				local nx, nz = -dz * side, dx * side
				while wait <= len do
					local x, z = a[1] + dx * wait, a[2] + dz * wait
					local half = street.w / 2
					if street.out then
						local thin = done + wait > TownEdges.OUT_FULL
						-- now and then a heap out in the grass
						local from = half + (if Rng.chance(rng, 0.3) then 2.5 else 0)
						heap(x + nx * from, z + nz * from, nx, nz, if thin then 2 else 4)
						wait += Rng.float(rng, TownEdges.OUT_STEP[1], TownEdges.OUT_STEP[2]) * (if thin then 1.5 else 1)
						continue
					end
					local off = half + Rng.float(rng, -0.1, 0.35)
					x, z = x + nx * off, z + nz * off
					if fits(x, z, nx, nz, false) then
						put(x, z, nx, nz, 9)
						if Rng.chance(rng, 0.35) then
							wait += Rng.float(rng, TownEdges.BREAK[1], TownEdges.BREAK[2])
						else
							wait += Rng.float(rng, TownEdges.GAP[1], TownEdges.GAP[2])
						end
					else
						wait += 2
					end
				end
				wait -= len
				done += len
			end
			if #run > 0 then
				table.insert(runs, run)
			end
		end
	end
	return runs
end

return TownEdges

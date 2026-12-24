--!strict
-- miasto R30 (2026-12-24, art/zespol/miasto/zielen-miejska v1; the critic: "the paving ends in a blurred line on the
-- grass"): where the clumps of grass and loose paving stones stand along the paved streets' edges, by rule like the
-- street furniture. `tools/town_edges.luau` runs `place` on the finished plan and writes Data/Town/edges.luau; the
-- game only reads the data (Logic/TownGen/Edges). A clump stands where paving meets lawn, on level open ground, off
-- the lamps, signs, NPCs and furniture, with uneven gaps and never the flowering one twice in a row. Pure.

local Furniture = require("./TownGen/Furniture")
local Rng = require("./Rng")
local Town = require("../Data/Town")
local TownSigns = require("./TownSigns")
local TownTerrain = require("./TownTerrain")

export type Clump = { kind: string, x: number, z: number, rot: number }

local TownEdges = {}

TownEdges.GAP = { 6, 18 } -- studs between two clumps of a run ...
TownEdges.BREAK = { 28, 60 } -- ... and now and then a stretch without any
TownEdges.HALF = 1.8 -- half a clump's length along the edge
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
	for _, p in city.furniture do
		table.insert(points, { p.x, p.z, Furniture.KINDS[p.kind].r + 2 })
	end
	local function fits(x: number, z: number, nx: number, nz: number): boolean
		for _, p in points do
			if (x - p[1]) ^ 2 + (z - p[2]) ^ 2 < p[3] ^ 2 then
				return false
			end
		end
		local low, high = math.huge, -math.huge
		for _, along in { -TownEdges.HALF, 0, TownEdges.HALF } do
			local ax, az = x - nz * along, z + nx * along
			if not TownTerrain.isOpen(ax, az, 0.8) then
				return false
			end
			if not PAVED[surface(ax - nx * 0.9, az - nz * 0.9)] or surface(ax + nx, az + nz) ~= TownTerrain.LAWN then
				return false
			end
			for _, out in { -0.7, 0.7 } do
				local h = TownTerrain.heightAt(ax + nx * out, az + nz * out)
				low, high = math.min(low, h), math.max(high, h)
			end
		end
		return high - low <= TownEdges.LEVEL
	end

	local runs: { { Clump } } = {}
	for _, street in city.streets do
		for _, side in { 1, -1 } do
			local rng = Rng.new(Rng.seedOf(`edge:{street.id}:{side}`))
			local run: { Clump } = {}
			local wait, last = Rng.float(rng, 2, 12), ""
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
					local off = street.w / 2 + Rng.float(rng, -0.1, 0.35)
					local x = a[1] + dx * wait + nx * off
					local z = a[2] + dz * wait + nz * off
					if fits(x, z, nx, nz) then
						local kind = if last == "B" or Rng.chance(rng, 0.7)
							then (if Rng.chance(rng, 0.6) then "A" else "C")
							else "B"
						last = kind
						-- the stones (front, local -Z) to the paving, a little askew
						local rot = math.deg(math.atan2(nx, nz)) + Rng.float(rng, -9, 9)
						table.insert(run, {
							kind = kind,
							x = round1(x),
							z = round1(z),
							rot = math.floor(rot + 0.5) % 360,
						})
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
			end
			if #run > 0 then
				table.insert(runs, run)
			end
		end
	end
	return runs
end

return TownEdges

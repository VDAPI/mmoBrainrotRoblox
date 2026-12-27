--!strict
-- miasto R31 (2026-12-24, the critic: "a bare green slope under the cathedral", "a smooth mound at the Iglica"): boulders
-- with small stones and bushes on the steep ground inside the walls. By rule from the finished city: a spot yields to
-- everything that stands there, the streets, ramps, water and terrace walls. tools/town_slopes.luau writes the result
-- to Data/Town/slopes.luau; Logic/TownGen/Slopes draws it. Pure.

local ModelFrame = require("./ModelFrame")
local Rng = require("./Rng")
local Town = require("../Data/Town")
local TownGeom = require("./TownGeom")
local TownSigns = require("./TownSigns")
local TownTerrain = require("./TownTerrain")

export type Item = { kind: string, x: number, z: number, y: number, rot: number, s: number }

local TownSlopes = {}

TownSlopes.STEP = 5 -- studs between the spots tried
TownSlopes.STEEP = 0.55 -- rise per stud from which ground counts as a slope
TownSlopes.CLEAR = 2.6 -- free ground round an item, from anything standing
TownSlopes.BOULDER, TownSlopes.BUSH = 0.34, 0.26 -- shares of the spots; the rest stays grass
-- the banks in full view, set thicker: { x0, z0, x1, z1 } (the cathedral's, over its gardens; the mage's isle by the bridge)
TownSlopes.THICK = { { -128, -76, -76, 76 }, { -130, -235, 0, -200 } }
TownSlopes.THICK_BY = 1.6
-- miasto R32 (the critic: "loosely strewn boulders and equal bushes"): on the banks in full view the boulders come in
-- outcrops, the bushes between them: a patch of `OUTCROP` studs is rock where its noise is over `ROCKY`
TownSlopes.OUTCROP, TownSlopes.ROCKY = 15, 0.56

-- miasto R43 (the critic: "a cone on a lawn"): the scree at the foot of the Great Forge's rock: { x0, z0, x1, z1 }, boulders
-- alone, on level ground too, the biggest sunk by a third
TownSlopes.SCREE = { -270, -450, -168, -360 }
TownSlopes.SCREE_SHARE = 0.3

local function inScree(x: number, z: number): boolean
	local r = TownSlopes.SCREE
	return x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4]
end

local function thick(x: number, z: number): number
	for _, r in TownSlopes.THICK do
		if x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4] then
			return TownSlopes.THICK_BY
		end
	end
	return 1
end

local function steepness(x: number, z: number): number
	local dx = TownTerrain.heightAt(x + 2, z) - TownTerrain.heightAt(x - 2, z)
	local dz = TownTerrain.heightAt(x, z + 2) - TownTerrain.heightAt(x, z - 2)
	return math.sqrt(dx * dx + dz * dz) / 4
end

-- what stands in the city (`builds` = Logic/TownGen.all): { x, z, reach }, in squares of 16 studs
local function standing(builds: { any }): (x: number, z: number, r: number) -> boolean
	local cells: { [string]: { { number } } } = {}
	local function put(x: number, z: number, r: number)
		local key = `{x // 16},{z // 16}`
		local cell = cells[key] or {}
		cells[key] = cell
		table.insert(cell, { x, z, r })
	end
	for _, b in builds do
		if b.tag ~= "slope" then
			local r = math.rad(b.at.rot)
			local c, s = math.cos(r), math.sin(r)
			local function at(p: { number }): (number, number)
				return b.at.x + p[1] * c + p[3] * s, b.at.z - p[1] * s + p[3] * c
			end
			for _, slot in b.bp.kits do
				local x, z = at(slot.p)
				put(x, z, 1.5)
			end
			for _, piece in b.bp.pieces do
				local x, z = at(piece.p)
				local short, long = piece.size[1], piece.size[3]
				if short > long then
					short, long = long, short
				end
				if long < 5 then
					put(x, z, long / 2)
				else
					-- a hedge, a fence, a wall: points along it
					local col = if piece.size[1] > piece.size[3] then 1 else 3
					local ax, az = piece.r[col], piece.r[col + 6]
					local n = math.ceil(long / 3)
					for i = 0, n do
						local d = (i / n - 0.5) * (long - math.min(short, long))
						local px, pz = at({ piece.p[1] + ax * d, 0, piece.p[3] + az * d })
						put(px, pz, math.min(short / 2, 8))
					end
				end
			end
		end
	end
	return function(x, z, r)
		for cx = x // 16 - 1, x // 16 + 1 do
			for cz = z // 16 - 1, z // 16 + 1 do
				local cell: { { number } } = cells[`{cx},{cz}`] or {}
				for _, o in cell do
					if (o[1] - x) ^ 2 + (o[2] - z) ^ 2 < (o[3] + r) ^ 2 then
						return true
					end
				end
			end
		end
		return false
	end
end

-- The Blender models' floors, steps and walls near a height: bushes on the bank under the Square of the Four Paths grew up
-- through its paving and on its stairs (owner 2026-12-27).
local function inModel(x: number, z: number, h: number, r: number): boolean
	for _, model in Town.models do
		local geo = Town.geo(model.model)
		if not geo or (model.x - x) ^ 2 + (model.z - z) ^ 2 > 110 ^ 2 then
			continue
		end
		local bx, by = ModelFrame.toLocal(model, x, z)
		for _, solid: any in geo.collide do
			if model.y + solid.z[2] < h - 0.5 then
				continue
			end
			if solid.r then
				if (bx - solid.c[1]) ^ 2 + (by - solid.c[2]) ^ 2 < (solid.r + r) ^ 2 then
					return true
				end
			else
				local dx = math.max(solid.x[1] - bx, bx - solid.x[2], 0)
				local dy = math.max(solid.y[1] - by, by - solid.y[2], 0)
				if dx * dx + dy * dy < r * r then
					return true
				end
			end
		end
	end
	return false
end

local function onPaving(city: any, x: number, z: number, r: number): boolean
	for _, p in city.paving do
		if p.poly then
			if p.mat ~= "Ground" and (TownGeom.inPoly(p.poly, x, z) or TownGeom.edgeDist(p.poly, x, z) < r) then
				return true
			end
		elseif TownGeom.lineDist(p.pts, x, z) < p.w / 2 + r then
			return true
		end
	end
	return false
end

function TownSlopes.place(city: any, builds: { any }): { Item }
	local taken = standing(builds)
	local people: { { number } } = {}
	for _, spot in Town.allNpcSpots() do
		table.insert(people, { spot.x, spot.z, 7 })
	end
	for _, sign in TownSigns.list() do
		table.insert(people, { sign.x, sign.z, 6 })
	end
	local rng = Rng.new(Rng.seedOf("slopes2"))
	local out: { Item } = {}
	local step = TownSlopes.STEP
	for i = -92, 92 do
		for k = -98, 98 do
			-- drawn for every spot, so a change of the plan moves only what it touches
			local x = i * step + Rng.float(rng, -1.4, 1.4)
			local z = k * step + Rng.float(rng, -1.4, 1.4)
			local roll, rot, size = Rng.float(rng, 0, 1), Rng.int(rng, 0, 359), Rng.float(rng, 0, 1)
			local scree = inScree(x, z)
			if scree then
				roll = if roll < TownSlopes.SCREE_SHARE then 0 else 1
			end
			roll /= thick(x, z)
			if roll > TownSlopes.BOULDER + TownSlopes.BUSH or not TownTerrain.insideWalls(x, z) then
				continue
			end
			local steep = steepness(x, z)
			local clear = TownSlopes.CLEAR
			if
				(steep < TownSlopes.STEEP and not scree)
				or TownTerrain.rampAt(x, z)
				or not TownTerrain.isOpen(x, z, clear)
			then
				continue
			end
			local free = TownTerrain.water(x, z, 8) > 3 and not taken(x, z, clear)
			for _, p in people do
				free = free and (x - p[1]) ^ 2 + (z - p[2]) ^ 2 >= p[3] ^ 2
			end
			for _, street in city.streets do
				free = free and TownGeom.lineDist(street.pts, x, z) >= street.w / 2 + clear
			end
			for _, w in city.retaining do
				free = free and TownGeom.lineDist({ w.a, w.b }, x, z) >= clear
			end
			for _, dx in { -clear, clear } do
				free = free and not TownTerrain.rampAt(x + dx, z) and not TownTerrain.rampAt(x, z + dx)
			end
			-- (a bush reaches farther than a boulder's foot)
			free = free
				and not onPaving(city, x, z, clear)
				and not inModel(x, z, TownTerrain.heightAt(x, z), clear + 0.6)
			if not free then
				continue
			end
			local boulder = roll < TownSlopes.BOULDER
			if thick(x, z) > 1 then
				boulder = TownTerrain.noise(x / TownSlopes.OUTCROP, z / TownSlopes.OUTCROP, 41) > TownSlopes.ROCKY
			end
			-- the steeper, the bigger: a high bank reads as rock
			local s = if boulder then 0.6 + size * 0.45 + math.clamp(steep - 0.6, 0, 1) * 0.6 else 1.35 + size * 0.75
			if scree then
				s *= 0.8 + size * size * 0.9
			end
			-- into the slope: the downhill side must not hang
			local sink = math.min(steep, 1.2) * s * (if boulder then 0.8 else 0.55) + (if scree then s * 0.6 else 0)
			table.insert(out, {
				kind = if boulder then "boulder" else "bush",
				x = math.round(x * 10) / 10,
				z = math.round(z * 10) / 10,
				y = math.round((TownTerrain.heightAt(x, z) - sink) * 10) / 10,
				rot = rot,
				s = math.round(s * 100) / 100,
			})
		end
	end
	return out
end

return TownSlopes
